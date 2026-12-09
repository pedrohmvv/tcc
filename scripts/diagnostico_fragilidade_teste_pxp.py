#!/usr/bin/env python3
"""
diagnostico_fragilidade_teste_pxp.py — quão pesado é um único par no teste (parecer 2026-12-08)
================================================================================================

Diagnóstico **posterior e descritivo**: não altera nenhuma métrica, partição, rótulo nem limiar, e
não edita nenhum script nem config congelados (03, 04, 06, harness, `avaliacao.yaml`). Lê só
predições e partições já gravadas. Config versionada em
`configs/diagnostico_fragilidade_teste_pxp.yaml`. Nada aqui escolhe limiar, método ou checkpoint.

Responde a cinco perguntas do parecer (itens A1, I1, I2, A4 e P13 do relatório de 2026-12-09):

1. **Tamanho efetivo da amostra (Kish).** `n_eff = (Σw)² / Σw²`, com `w` = peso `N_h / n_h` de cada
   par (o mesmo do script 06). Reportado em dois escopos: os 290 pares e os pares que entram no
   F1 (rótulo match ou predição match). Medida de diagnóstico, não de inferência.
2. **Influência de cada par no F1 ponderado.** Para cada par, o F1 ponderado se a predição dele
   fosse invertida, e o intervalo que um único par produz por tipo (FP, FN, TP e TN hipotético).
3. **A ablação sem TAIL e o erro pesado.** Se o erro observado de maior influência do modelo
   principal é um par em que a ablação acerta, e quanto vale o ΔF1 da ablação quando a predição
   desse par é igualada à do principal.
4. **Validação por estrato (A1).** Desempenho bruto do modelo principal em cada estrato da
   validação, com a massa ponderada de falsos positivos e a estimativa grosseira de positivos por
   estrato. Os estratos e pesos vêm do mesmo código da validação (`04_baselines.py`).
5. **Intervalo de Wilson do recall da blocagem (P13).** Para cada método e `k` de
   `recall_blocagem_pxp.csv`, o intervalo de Wilson de 95% de `n_acertos / n_positivos`. É só uma
   coluna a mais; o recall e a escolha de `k` (congelada em 2026-11-03) não mudam.

Uso:
    uv run python scripts/diagnostico_fragilidade_teste_pxp.py [--raiz .]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import logging
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
import yaml

log = logging.getLogger("diagnostico_fragilidade_teste_pxp")

CONFIG = Path("configs/diagnostico_fragilidade_teste_pxp.yaml")
_AQUI = Path(__file__).parent


def _carregar_script(nome: str, apelido: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(apelido, _AQUI / nome)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def kish_neff(pesos: np.ndarray) -> float:
    """Tamanho efetivo de Kish: (Σw)² / Σw². Vazio ou soma zero dá `NaN`."""
    w = np.asarray(pesos, dtype=float)
    soma_quadrados = float((w**2).sum())
    return float(w.sum() ** 2 / soma_quadrados) if soma_quadrados > 0 else float("nan")


def f1_ponderado(y: np.ndarray, p: np.ndarray, w: np.ndarray) -> float:
    """F1 com pesos: 2·TP / (2·TP + FP + FN), contagens somadas com o peso de cada par."""
    y, p = np.asarray(y, dtype=bool), np.asarray(p, dtype=bool)
    tp = float(w[y & p].sum())
    fp = float(w[~y & p].sum())
    fn = float(w[y & ~p].sum())
    denominador = 2 * tp + fp + fn
    return 2 * tp / denominador if denominador > 0 else float("nan")


def influencia_por_par(
    ids: np.ndarray, estratos: np.ndarray, y: np.ndarray, p: np.ndarray, w: np.ndarray
) -> pd.DataFrame:
    """F1 ponderado que sairia se a predição de cada par fosse invertida, e a variação."""
    y, p = np.asarray(y, dtype=bool), np.asarray(p, dtype=bool)
    base = f1_ponderado(y, p, w)
    linhas = []
    for i in range(len(y)):
        invertida = p.copy()
        invertida[i] = ~invertida[i]
        f1_invertido = f1_ponderado(y, invertida, w)
        tipo = ("TP" if p[i] else "FN") if y[i] else ("FP" if p[i] else "TN")
        linhas.append(
            {
                "id_par": ids[i], "estrato": estratos[i], "peso": float(w[i]),
                "rotulo_match": bool(y[i]), "predicao_match": bool(p[i]), "tipo": tipo,
                "f1_com_predicao_invertida": f1_invertido, "delta_f1": f1_invertido - base,
            }
        )  # fmt: skip
    return pd.DataFrame(linhas).sort_values("delta_f1", key=np.abs, ascending=False)


def intervalo_por_tipo(influencia: pd.DataFrame, f1_observado: float) -> pd.DataFrame:
    """Para cada tipo de resultado (TP, FP, FN, TN), o F1 se UM par desse tipo mudasse de predição.

    FP e FN: corrigir um erro observado. TP: perder um acerto. TN: um alarme falso hipotético, que
    o teste não observou. `f1_minimo` e `f1_maximo` valem para um par por vez, nunca para vários.
    """
    linhas = []
    for tipo in ("FP", "FN", "TP", "TN"):
        d = influencia[influencia["tipo"] == tipo]
        if d.empty:
            continue
        mais_baixo = d.loc[d["f1_com_predicao_invertida"].idxmin()]
        mais_alto = d.loc[d["f1_com_predicao_invertida"].idxmax()]
        linhas.append(
            {
                "tipo": tipo, "n_pares": len(d), "f1_observado": f1_observado,
                "f1_minimo": float(mais_baixo["f1_com_predicao_invertida"]),
                "id_par_do_minimo": mais_baixo["id_par"],
                "estrato_do_minimo": mais_baixo["estrato"],
                "f1_maximo": float(mais_alto["f1_com_predicao_invertida"]),
                "id_par_do_maximo": mais_alto["id_par"],
                "estrato_do_maximo": mais_alto["estrato"],
            }
        )  # fmt: skip
    return pd.DataFrame(linhas)


def resumo_neff(y: np.ndarray, p: np.ndarray, w: np.ndarray, modelo: str) -> pd.DataFrame:
    """`n_eff` de Kish nos 290 pares e nos pares que entram no F1 (y ou ŷ = match)."""
    y, p = np.asarray(y, dtype=bool), np.asarray(p, dtype=bool)
    entra = y | p
    linhas = [
        ("todos_os_pares", len(w), kish_neff(w), float(w.max() / w.sum())),
        ("pares_com_rotulo_ou_predicao_match", int(entra.sum()), kish_neff(w[entra]),
         float(w[entra].max() / w[entra].sum())),
    ]  # fmt: skip
    return pd.DataFrame(
        [
            {"modelo": modelo, "escopo": e, "n_pares": n, "n_eff_kish": k, "fracao_peso_maior": f}
            for e, n, k, f in linhas
        ]
    )


def comparar_ablacao(
    ids: np.ndarray,
    estratos: np.ndarray,
    y: np.ndarray,
    p_principal: np.ndarray,
    p_ablacao: np.ndarray,
    w: np.ndarray,
) -> pd.DataFrame:
    """ΔF1 da ablação e o mesmo ΔF1 com o erro observado mais influente do principal igualado.

    Linhas: observado; e ablação com a predição do principal no par de maior influência entre os
    erros observados (FP ou FN) do principal. Se a ablação acerta esse par, a segunda linha mostra
    quanto do ΔF1 observado se deve a ele.
    """
    y = np.asarray(y, dtype=bool)
    pp, pa = np.asarray(p_principal, dtype=bool), np.asarray(p_ablacao, dtype=bool)
    f1_p, f1_a = f1_ponderado(y, pp, w), f1_ponderado(y, pa, w)
    influencia = influencia_por_par(ids, estratos, y, pp, w)
    top = influencia[influencia["tipo"].isin(["FP", "FN"])].iloc[0]  # o erro observado mais pesado
    i_top = int(np.flatnonzero(ids == top["id_par"])[0])
    pa_igual = pa.copy()
    pa_igual[i_top] = pp[i_top]
    f1_a_igual = f1_ponderado(y, pa_igual, w)
    linhas = [
        ("observado", "", f1_p, f1_a, f1_a - f1_p),
        ("ablacao_com_a_predicao_do_principal_no_erro_mais_influente", str(top["id_par"]),
         f1_p, f1_a_igual, f1_a_igual - f1_p),
    ]  # fmt: skip
    resumo = pd.DataFrame(
        linhas,
        columns=["cenario", "id_par_neutralizado", "f1_principal", "f1_ablacao", "delta_f1"],
    )
    resumo["n_pares_discordantes"] = int((pp != pa).sum())
    resumo["peso_do_par_mais_influente"] = float(w[i_top])
    resumo["tipo_do_par_no_principal"] = str(top["tipo"])
    resumo["predicao_ablacao_no_par"] = bool(pa[i_top])
    resumo["predicao_principal_no_par"] = bool(pp[i_top])
    return resumo


def validacao_por_estrato(
    estratos: np.ndarray,
    y: np.ndarray,
    p: np.ndarray,
    populacao: dict[str, float],
) -> pd.DataFrame:
    """Contagens brutas por estrato da validação e as massas ponderadas (descritivas)."""
    y, p, est = np.asarray(y, dtype=bool), np.asarray(p, dtype=bool), np.asarray(estratos)
    linhas = []
    for estrato in sorted(populacao):
        m = est == estrato
        n = int(m.sum())
        tp, fp = int((y & p & m).sum()), int((~y & p & m).sum())
        fn, tn = int((y & ~p & m).sum()), int((~y & ~p & m).sum())
        peso = populacao[estrato] / n if n else float("nan")
        linhas.append(
            {
                "estrato": estrato, "populacao": populacao[estrato], "n_validacao": n,
                "n_match": tp + fn, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "recall_bruto": tp / (tp + fn) if tp + fn else float("nan"),
                "precisao_bruta": tp / (tp + fp) if tp + fp else float("nan"),
                "peso_por_par": peso,
                "positivos_estimados_na_populacao": (tp + fn) * peso if n else float("nan"),
                "fp_ponderados": fp * peso if n else float("nan"),
                "fn_ponderados": fn * peso if n else float("nan"),
            }
        )  # fmt: skip
    return pd.DataFrame(linhas)


def intervalo_wilson(acertos: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Intervalo de Wilson (escore) de uma proporção `acertos / n`, com `z` bilateral de 95%."""
    if n <= 0 or not 0 <= acertos <= n:
        raise ValueError(f"proporção inválida: {acertos}/{n}")
    p = acertos / n
    denominador = 1 + z**2 / n
    centro = (p + z**2 / (2 * n)) / denominador
    meia = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denominador
    return float(max(0.0, centro - meia)), float(min(1.0, centro + meia))


def recall_blocagem_com_wilson(recall: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta o intervalo de Wilson ao recall por par da blocagem (uma linha por método e k)."""
    linhas = []
    for r in recall.itertuples(index=False):
        baixo, alto = intervalo_wilson(int(r.n_acertos), int(r.n_positivos))
        linhas.append(
            {
                "metodo": r.metodo,
                "k": int(r.k),
                "recall": int(r.n_acertos) / int(r.n_positivos),
                "n_acertos": int(r.n_acertos),
                "n_positivos": int(r.n_positivos),
                "wilson_baixo": baixo,
                "wilson_alto": alto,
            }
        )
    return pd.DataFrame(linhas)


def _sha(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def _juntar_predicao(base: pd.DataFrame, caminho: Path) -> np.ndarray:
    predicoes = pd.read_parquet(caminho)
    if predicoes["id_par"].duplicated().any() or not predicoes["tem_predicao"].all():
        raise ValueError(f"{caminho}: id_par duplicado ou par sem predição")
    unidos = base[["id_par"]].merge(predicoes[["id_par", "predicao"]], on="id_par", how="left")
    if unidos["predicao"].isna().any():
        raise ValueError(f"{caminho}: faltam predições para pares da base")
    return unidos["predicao"].to_numpy(dtype=bool)


def executar(raiz: Path, cfg_caminho: Path = CONFIG) -> dict[str, pd.DataFrame]:
    cfg = yaml.safe_load((raiz / cfg_caminho).read_text(encoding="utf-8"))
    harness = _carregar_script("harness_avaliacao.py", "harness_diag")
    construcao = _carregar_script("03_construcao_dataset.py", "construcao_diag")
    baselines = _carregar_script("04_baselines.py", "baselines_diag")

    # --- teste: pesos como no script 06 (N_h / n_h sobre os pares finais) -------------------
    teste = pd.read_parquet(raiz / cfg["teste"]).reset_index(drop=True)
    resumo_teste = pd.read_csv(raiz / cfg["resumo_teste"])
    populacao = harness.populacao_do_teste(teste, resumo_teste)
    w = harness.pesos_pos_estratificados(teste["estrato"].to_numpy(), populacao)
    y = (teste["rotulo"] == "match").to_numpy()
    ids, estratos = teste["id_par"].to_numpy(), teste["estrato"].to_numpy()
    p_principal = _juntar_predicao(teste, raiz / cfg["predicoes_teste_principal"])
    p_ablacao = _juntar_predicao(teste, raiz / cfg["predicoes_teste_ablacao_sem_tail"])

    neff = pd.concat(
        [
            resumo_neff(y, p_principal, w, "cross_encoder_lora"),
            resumo_neff(y, p_ablacao, w, "ablacao_sem_tail"),
        ],
        ignore_index=True,
    )
    influencia = influencia_por_par(ids, estratos, y, p_principal, w)
    influencia_ablacao = influencia_por_par(ids, estratos, y, p_ablacao, w)
    intervalo = intervalo_por_tipo(influencia, f1_ponderado(y, p_principal, w))
    intervalo_ablacao = intervalo_por_tipo(influencia_ablacao, f1_ponderado(y, p_ablacao, w))
    intervalo.insert(0, "modelo", "cross_encoder_lora")
    intervalo_ablacao.insert(0, "modelo", "ablacao_sem_tail")
    intervalo = pd.concat([intervalo, intervalo_ablacao], ignore_index=True)
    ablacao = comparar_ablacao(ids, estratos, y, p_principal, p_ablacao, w)
    f1_obs = f1_ponderado(y, p_principal, w)
    log.info("F1 ponderado do principal: %.6f (n=%d)", f1_obs, len(y))

    # --- validação: estratos pelo mesmo código do script 04 (A1) ----------------------------
    cfg_blocagem = construcao.carregar_config_pxp(raiz / cfg["config_blocagem"])
    universo = construcao.deduplicar_por_texto_e_loja(pd.read_parquet(raiz / cfg["produtos"]))
    ranking = construcao.ranquear_entre_lojas(universo, cfg_blocagem["metodo"], cfg_blocagem["k"])
    candidatos = construcao.pares_unicos_do_ranking(ranking)
    validacao = pd.read_parquet(raiz / cfg["validacao"])
    v = baselines.montar_validacao_ponderada(
        validacao,
        candidatos,
        universo,
        cfg_blocagem["faixas"],
        cfg_blocagem["score_minimo_digito_divergente"],
    )
    pares_v = v.pares.reset_index(drop=True)
    p_val = _juntar_predicao(pares_v, raiz / cfg["predicoes_validacao_principal"])
    a1 = validacao_por_estrato(
        pares_v["estrato"].to_numpy(), pares_v["y_true"].to_numpy(), p_val, v.populacao
    )

    wilson = recall_blocagem_com_wilson(pd.read_csv(raiz / cfg["recall_blocagem"]))

    saidas = {
        "saida_neff": neff,
        "saida_influencia": influencia,
        "saida_influencia_ablacao": influencia_ablacao,
        "saida_intervalo": intervalo,
        "saida_ablacao": ablacao,
        "saida_validacao_por_estrato": a1,
        "saida_recall_blocagem_wilson": wilson,
    }
    for chave, tabela in saidas.items():
        destino = raiz / cfg[chave]
        destino.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(destino, index=False)
    insumos = [
        cfg[c]
        for c in (
            "teste", "resumo_teste", "validacao", "produtos", "config_blocagem", "recall_blocagem",
            "predicoes_teste_principal", "predicoes_teste_ablacao_sem_tail",
            "predicoes_validacao_principal",
        )
    ]  # fmt: skip
    registro: dict[str, Any] = {
        "script_sha256": _sha(Path(__file__)),
        "config_sha256": _sha(raiz / cfg_caminho),
        "seed": cfg["seed"],
        "f1_ponderado_principal": f1_obs,
        "insumos": {c: _sha(raiz / c) for c in insumos},
    }
    (raiz / cfg["saida_registro"]).write_text(
        json.dumps(registro, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "neff": neff, "intervalo": intervalo, "ablacao": ablacao, "a1": a1, "wilson": wilson,
    }  # fmt: skip


def principal(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path("."))
    args = ap.parse_args(argv)
    saida = executar(args.raiz)
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(saida["neff"].to_string(index=False))
        print(saida["intervalo"].to_string(index=False))
        print(saida["ablacao"].to_string(index=False))
        print(saida["a1"].to_string(index=False))
        print(saida["wilson"].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
