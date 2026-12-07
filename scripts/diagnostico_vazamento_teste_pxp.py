#!/usr/bin/env python3
"""
diagnostico_vazamento_teste_pxp.py — vazamento lexical entre o teste e o treino (D6, relatório F6)
==================================================================================================

Diagnóstico **posterior e descritivo**: não altera nenhuma métrica, partição nem rótulo, e não
edita o script 03 (congelado). Config versionada em `configs/diagnostico_vazamento_teste_pxp.yaml`.

Definição de «quase duplicado»: a máxima similaridade de cosseno TF-IDF de cada descrição do teste
com as descrições de treino (pares reais e positivos sintéticos). O vocabulário e o IDF são
ajustados só no treino. Um par do teste tem «lado acima do limiar» se qualquer das duas descrições
chega ao limiar. Reporta:

- a fração dos pares do teste com algum lado acima de cada limiar (0,9 e 0,7);
- o desempenho **bruto e descritivo** (sem pesos, sem IC, sem teste de hipótese) do modelo final
  (Cross-Encoder LoRA, limiar da validação) nos pares com lado acima do limiar principal e nos
  demais;
- o recorte inverso para os sintéticos: fração das descrições sintéticas com cosseno ≥ limiar
  contra as descrições do teste (a afirmação «nenhum com 0,9 ou mais» do texto).

Uso:
    uv run python scripts/diagnostico_vazamento_teste_pxp.py [--raiz .]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

log = logging.getLogger("diagnostico_vazamento_teste_pxp")

CONFIG = Path("configs/diagnostico_vazamento_teste_pxp.yaml")
_LOTE = 2000
COLUNAS_RESUMO = [
    "limiar", "n_pares", "n_pares_lado_acima", "fracao_pares_lado_acima",
    "n_descricoes_teste", "n_descricoes_acima", "fracao_descricoes_acima",
    "n_descricoes_sinteticas", "n_sinteticas_acima_do_teste", "fracao_sinteticas_acima_do_teste",
]  # fmt: skip
COLUNAS_DESEMPENHO = [
    "grupo", "n", "n_match", "tp", "fp", "fn", "tn", "n_erros", "acuracia", "precisao", "recall",
    "f1",
]  # fmt: skip


def _tokenizar(texto: str) -> list[str]:
    script = Path(__file__).parent / "02_analise_exploratoria.py"
    spec = importlib.util.spec_from_file_location("eda02", script)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return list(modulo.tokenizar(texto, normalizar=True))


def maxima_similaridade(
    consultas: list[str], referencia: list[str], vetorizador: TfidfVectorizer
) -> np.ndarray:
    """Para cada consulta, o maior cosseno TF-IDF contra `referencia` (vetores já normalizados)."""
    if not referencia:
        raise ValueError("referência vazia")
    matriz_ref = vetorizador.transform(referencia).T.tocsc()
    saida = np.zeros(len(consultas))
    for ini in range(0, len(consultas), _LOTE):
        bloco = vetorizador.transform(consultas[ini : ini + _LOTE])
        produto = (bloco @ matriz_ref).tocsr()
        saida[ini : ini + _LOTE] = produto.max(axis=1).toarray().ravel()
    return saida


def _descricoes(df: pd.DataFrame) -> list[str]:
    return sorted(set(df["descricao_a"]) | set(df["descricao_b"]))


def desempenho(grupo: str, rotulo_match: np.ndarray, previsto: np.ndarray) -> dict[str, Any]:
    """Contagens e razões brutas; razão sem denominador fica `NaN` (nunca 0 por padrão)."""
    y, p = rotulo_match.astype(bool), previsto.astype(bool)
    tp, fp = int((y & p).sum()), int((~y & p).sum())
    fn, tn = int((y & ~p).sum()), int((~y & ~p).sum())

    def razao(a: float, b: float) -> float:
        return a / b if b else float("nan")

    prec, rec = razao(tp, tp + fp), razao(tp, tp + fn)
    f1 = razao(2 * tp, 2 * tp + fp + fn)
    return {
        "grupo": grupo, "n": len(y), "n_match": int(y.sum()), "tp": tp, "fp": fp, "fn": fn,
        "tn": tn, "n_erros": fp + fn, "acuracia": razao(tp + tn, len(y)), "precisao": prec,
        "recall": rec, "f1": f1,
    }  # fmt: skip


def diagnosticar(
    teste: pd.DataFrame,
    predicoes: pd.DataFrame,
    treino: pd.DataFrame,
    sinteticos: pd.DataFrame,
    cfg: Mapping[str, Any],
    tokenizador: Any = _tokenizar,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Devolve (resumo por limiar, desempenho por grupo, tabela por par). Sem I/O."""
    np.random.seed(int(cfg["seed"]))
    principal = float(cfg["limiar_principal"])
    textos_treino = _descricoes(treino)
    vetorizador = TfidfVectorizer(analyzer=tokenizador)
    vetorizador.fit(textos_treino)  # vocabulário e IDF só do treino

    sim_a = maxima_similaridade(teste["descricao_a"].tolist(), textos_treino, vetorizador)
    sim_b = maxima_similaridade(teste["descricao_b"].tolist(), textos_treino, vetorizador)
    sim_par = np.maximum(sim_a, sim_b)
    textos_teste = _descricoes(teste)
    sim_teste = maxima_similaridade(textos_teste, textos_treino, vetorizador)
    sim_sint = maxima_similaridade(_descricoes(sinteticos), textos_teste, vetorizador)

    pred = predicoes.set_index("id_par")
    if not pred["tem_predicao"].all():
        raise ValueError("há pares do teste sem predição do modelo final")
    previsto = pred.loc[teste["id_par"], "predicao"].to_numpy(dtype=bool)
    match = (teste["rotulo"] == "match").to_numpy()

    pares = pd.DataFrame(
        {
            "id_par": teste["id_par"].to_numpy(),
            "sim_max_a": sim_a,
            "sim_max_b": sim_b,
            "sim_max_par": sim_par,
            "rotulo": teste["rotulo"].to_numpy(),
            "previsto_match": previsto,
            "erro": previsto != match,
        }
    )
    linhas = []
    for limiar in cfg["limiares"]:
        acima = sim_par >= float(limiar)
        linhas.append(
            {
                "limiar": float(limiar),
                "n_pares": len(teste),
                "n_pares_lado_acima": int(acima.sum()),
                "fracao_pares_lado_acima": float(acima.mean()),
                "n_descricoes_teste": len(textos_teste),
                "n_descricoes_acima": int((sim_teste >= float(limiar)).sum()),
                "fracao_descricoes_acima": float((sim_teste >= float(limiar)).mean()),
                "n_descricoes_sinteticas": len(sim_sint),
                "n_sinteticas_acima_do_teste": int((sim_sint >= float(limiar)).sum()),
                "fracao_sinteticas_acima_do_teste": float((sim_sint >= float(limiar)).mean()),
            }
        )
    acima_p = sim_par >= principal
    desemp = pd.DataFrame(
        [
            desempenho(f"lado_acima_{principal:g}", match[acima_p], previsto[acima_p]),
            desempenho(f"demais_{principal:g}", match[~acima_p], previsto[~acima_p]),
            desempenho("todos", match, previsto),
        ]
    )
    return pd.DataFrame(linhas)[COLUNAS_RESUMO], desemp[COLUNAS_DESEMPENHO], pares


COLUNAS_SINTETICOS = [
    "id_par_sintetico", "lado_sintetico", "descricao_sintetica", "sim_max", "id_par_teste",
    "lado_teste", "descricao_teste", "rotulo_teste", "previsto_match", "modelo_acertou",
    "outro_lado_sintetico", "outro_lado_teste", "sim_outro_lado", "mesmo_par",
]  # fmt: skip


def sinteticos_proximos_do_teste(
    teste: pd.DataFrame,
    predicoes: pd.DataFrame,
    treino: pd.DataFrame,
    sinteticos: pd.DataFrame,
    cfg: Mapping[str, Any],
    tokenizador: Any = _tokenizar,
) -> pd.DataFrame:
    """Descrições sintéticas com cosseno >= limiar principal contra o teste, e o par do teste a que
    se parecem (só descritivo). `mesmo_par`: o outro lado do sintético também chega ao limiar
    contra o outro lado do par do teste, ou seja, o positivo sintético reproduz o par do teste."""
    limiar = float(cfg["limiar_principal"])
    vetorizador = TfidfVectorizer(analyzer=tokenizador)
    vetorizador.fit(_descricoes(treino))  # mesmo vocabulário do diagnóstico principal
    pred = predicoes.set_index("id_par")
    textos_teste = _descricoes(teste)
    matriz_teste = vetorizador.transform(textos_teste)

    def cos(x: str, y: str) -> float:
        return float((vetorizador.transform([x]) @ vetorizador.transform([y]).T).toarray()[0, 0])

    linhas: list[dict[str, Any]] = []
    for _, par in sinteticos.iterrows():
        for lado, outro in (("a", "b"), ("b", "a")):
            texto = str(par[f"descricao_{lado}"])
            sims = (vetorizador.transform([texto]) @ matriz_teste.T).toarray().ravel()
            if sims.max() < limiar:
                continue
            proximo = textos_teste[int(sims.argmax())]
            for _, t in teste.iterrows():
                for lado_t, outro_t in (("a", "b"), ("b", "a")):
                    if t[f"descricao_{lado_t}"] != proximo:
                        continue
                    previsto = bool(pred.loc[t["id_par"], "predicao"])
                    sim_outro = cos(str(par[f"descricao_{outro}"]), str(t[f"descricao_{outro_t}"]))
                    linhas.append(
                        {
                            "id_par_sintetico": par["id_par"], "lado_sintetico": lado,
                            "descricao_sintetica": texto, "sim_max": float(sims.max()),
                            "id_par_teste": t["id_par"], "lado_teste": lado_t,
                            "descricao_teste": proximo, "rotulo_teste": t["rotulo"],
                            "previsto_match": previsto,
                            "modelo_acertou": previsto == (t["rotulo"] == "match"),
                            "outro_lado_sintetico": str(par[f"descricao_{outro}"]),
                            "outro_lado_teste": str(t[f"descricao_{outro_t}"]),
                            "sim_outro_lado": sim_outro, "mesmo_par": sim_outro >= limiar,
                        }
                    )  # fmt: skip
    return pd.DataFrame(linhas, columns=COLUNAS_SINTETICOS)


def _sha(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def executar(raiz: Path, cfg_caminho: Path = CONFIG) -> dict[str, Any]:
    cfg = yaml.safe_load((raiz / cfg_caminho).read_text(encoding="utf-8"))
    teste = pd.read_parquet(raiz / cfg["teste"])
    predicoes = pd.read_parquet(raiz / cfg["predicoes_teste"])
    treino = pd.concat([pd.read_parquet(raiz / c) for c in cfg["treino"]], ignore_index=True)
    sinteticos = pd.read_parquet(raiz / cfg["sinteticos"])
    resumo, desemp, pares = diagnosticar(teste, predicoes, treino, sinteticos, cfg)
    proximos = sinteticos_proximos_do_teste(teste, predicoes, treino, sinteticos, cfg)
    for chave, tabela in (
        ("saida_resumo", resumo), ("saida_desempenho", desemp), ("saida_pares", pares),
        ("saida_sinteticos", proximos),
    ):  # fmt: skip
        destino = raiz / cfg[chave]
        destino.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(destino, index=False)
    registro = {
        "script_sha256": _sha(Path(__file__)),
        "config_sha256": _sha(raiz / cfg_caminho),
        "seed": cfg["seed"],
        "insumos": {
            c: _sha(raiz / c) for c in [cfg["teste"], cfg["predicoes_teste"], *cfg["treino"]]
        },
    }
    (raiz / cfg["saida_registro"]).write_text(
        json.dumps(registro, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"resumo": resumo, "desempenho": desemp}


def principal(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path("."))
    args = ap.parse_args(argv)
    saida = executar(args.raiz)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(saida["resumo"].to_string(index=False))
        print(saida["desempenho"].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
