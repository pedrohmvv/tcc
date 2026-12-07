"""
comparar_inferencia_local_pxp.py — comparação pré-registrada das variantes locais no TESTE p×p.

Auxiliar, fora da numeração 01–06. Lê as predições (L0 da plataforma, L1, L1m, M16, M8, M4 e o
Luna) já gravadas e calcula, só com funções do harness (nada reimplementado): F1 ponderado com IC
estratificado, ΔF1 pareado contra o L1 com IC e McNemar exato, em `com_adjudicacao` (primário) e
`sem_adjudicacao` (sensibilidade). Critério H2 do pré-registro (seção 2): variante aceitável se
muda ≤ 3 decisões frente ao L1 E o limite inferior do IC 95% do ΔF1 ≥ −0,05.

Lê o rótulo do teste (via `carregar_teste` do 06), como o pré-registro autoriza para estas métricas.
Bootstrap: seed 42, n_boot 10.000, nível 0,95 (igual ao harness).

Uso: uv run python scripts/comparar_inferencia_local_pxp.py [--raiz .]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

SEED, N_BOOT, NIVEL = 42, 10_000, 0.95
MARGEM_DELTA_F1 = -0.05
MAX_DECISOES_TROCADAS = 3
PASTA = Path("resultados/predicoes")
METODOS = {
    "L0": PASTA / "produto_produto_teste_cross_encoder_lora.parquet",
    "L1": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_l1.parquet",
    "L1m": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_l1m.parquet",
    "M16": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_bf16.parquet",
    "M8": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_q8.parquet",
    "M4": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_q4.parquet",
    "Luna": PASTA / "externos/produto_produto_teste_gpt_6_luna.parquet",
}
REFERENCIA = "L1"


def _carregar(nome: str, arquivo: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nome, Path(__file__).parent / arquivo)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def comparar(raiz: Path) -> pd.DataFrame:
    harness = _carregar("harness_avaliacao_cmp", "harness_avaliacao.py")
    f06 = _carregar("avaliacao_exportacao_cmp", "06_avaliacao_exportacao.py")
    teste = f06.carregar_teste(raiz)
    predicoes = {m: pd.read_parquet(raiz / c).set_index("id_par") for m, c in METODOS.items()}
    linhas = []
    for versao in ("com_adjudicacao", "sem_adjudicacao"):
        do_teste = teste.versao(versao)
        ids = do_teste["id_par"].tolist()
        y = (do_teste["rotulo"] == "match").to_numpy()
        estratos = do_teste["estrato"].to_numpy()
        prev = {m: p.loc[ids, "predicao"].to_numpy(dtype=bool) for m, p in predicoes.items()}
        for metodo, previsto in prev.items():
            pond = harness.metricas_ponderadas(y, previsto, estratos, teste.populacao)
            baixo, alto = harness.ic_ponderado(
                y, previsto, estratos, teste.populacao,
                metrica="f1", n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
            )  # fmt: skip
            bruto = harness.metricas_binarias(y, previsto)
            linha = {
                "versao": versao,
                "metodo": metodo,
                "n_pares": len(ids),
                "precisao_ponderada": pond["precisao"],
                "recall_ponderado": pond["recall"],
                "f1_ponderado": pond["f1"],
                "f1_ic_baixo": baixo,
                "f1_ic_alto": alto,
            }
            for metrica in ("precisao", "recall"):
                m_baixo, m_alto = harness.ic_ponderado(
                    y, previsto, estratos, teste.populacao,
                    metrica=metrica, n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
                )  # fmt: skip
                linha[f"{metrica}_ic_baixo"], linha[f"{metrica}_ic_alto"] = m_baixo, m_alto
            linha |= {
                "precisao_bruta": bruto["precisao"], "recall_bruto": bruto["recall"],
                "f1_bruto": bruto["f1"], "tp": bruto["tp"], "fp": bruto["fp"],
                "fn": bruto["fn"], "tn": bruto["tn"],
            }  # fmt: skip
            if metodo != REFERENCIA:
                ref = prev[REFERENCIA]
                delta, (d_baixo, d_alto) = harness.diferenca_ponderada_ic(
                    y, previsto, ref, estratos, teste.populacao,
                    metrica="f1", n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
                )  # fmt: skip
                mc = harness.mcnemar_exato(y, previsto, ref)
                trocadas = int((previsto != ref).sum())
                linha |= {
                    "delta_f1_vs_L1": delta, "delta_ic_baixo": d_baixo, "delta_ic_alto": d_alto,
                    "mcnemar_b": mc.b, "mcnemar_c": mc.c, "mcnemar_p": mc.pvalor,
                    "decisoes_trocadas_vs_L1": trocadas,
                }  # fmt: skip
                if metodo in {"L1m", "M16", "M8", "M4"}:
                    linha["h2_aceitavel"] = bool(
                        trocadas <= MAX_DECISOES_TROCADAS and d_baixo >= MARGEM_DELTA_F1
                    )
            linhas.append(linha)
    return pd.DataFrame(linhas)


def principal(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path("."))
    raiz = ap.parse_args(argv).raiz
    tabela = comparar(raiz)
    destino = raiz / "resultados/inferencia_local/comparacao_teste_completa.csv"
    if destino.exists():
        raise SystemExit(f"{destino} já existe; não sobrescrevo.")
    recursos = raiz / "resultados/inferencia_local/recursos_teste.csv"
    if (
        recursos.is_file()
    ):  # memória, tempo, CPU e GPU das variantes locais (L0 e Luna ficam vazios)
        tabela = tabela.merge(
            pd.read_csv(recursos).drop(columns=["n_pares"]),
            left_on="metodo", right_on="variante", how="left",
        ).drop(columns=["variante"])  # fmt: skip
    tabela.to_csv(destino, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20, "display.precision", 4):
        print(tabela[tabela["versao"] == "com_adjudicacao"].dropna(axis=1, how="all").T.to_string())
    print(json.dumps({"saida": str(destino), "seed": SEED, "n_boot": N_BOOT}))
    return 0


if __name__ == "__main__":
    np.random.seed(SEED)
    raise SystemExit(principal())
