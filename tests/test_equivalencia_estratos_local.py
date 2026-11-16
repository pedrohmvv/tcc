"""
test_equivalencia_estratos_local.py — a função `atribuir_estratos` contra o teste REAL (T9b).

Prova a extração da regra de estrato sem rodar o `main()` do script 03 (nada é gravado): recalcula
o estrato dos 290 pares do `teste_pxp.parquet` e a população de cada estrato (N_h = pares únicos do
top-k congelado em cada estrato) e compara com o que o sorteio gravou (`estrato`, `prob_inclusao`,
`teste_pxp_resumo.csv`). Lê descrições reais da ALTA, só em memória e sem imprimi-las. Só roda onde
`dados/processados` existe; no CI pula com aviso explícito.
"""

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))
_ARQUIVOS = [
    _ROOT / "dados" / "processados" / "produtos_limpos.parquet",
    _ROOT / "dados" / "processados" / "teste_pxp.parquet",
    _ROOT / "resultados" / "metricas" / "teste_pxp_resumo.csv",
]

pytestmark = pytest.mark.skipif(
    not all(a.exists() for a in _ARQUIVOS),
    reason="EQUIVALÊNCIA DOS ESTRATOS NÃO VERIFICADA: faltam dados locais em dados/processados.",
)


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


construcao = _load("03_construcao_dataset.py")
harness = _load("harness_avaliacao.py")


@pytest.fixture(scope="module")
def cenario():
    cfg = construcao.carregar_config_pxp(construcao.CONFIG_BLOCAGEM_PXP)
    universo = construcao.deduplicar_por_texto_e_loja(
        pd.read_parquet(_ROOT / "dados" / "processados" / "produtos_limpos.parquet")
    )
    ranking = construcao.ranquear_entre_lojas(universo, cfg["metodo"], cfg["k"])
    pares = construcao.pares_unicos_do_ranking(ranking)
    pares["estrato"] = construcao.atribuir_estratos(
        pares, universo, cfg["faixas"], cfg["score_minimo_digito_divergente"]
    ).to_numpy()
    teste = pd.read_parquet(_ROOT / "dados" / "processados" / "teste_pxp.parquet")
    resumo = pd.read_csv(_ROOT / "resultados" / "metricas" / "teste_pxp_resumo.csv")
    return pares, teste, resumo


def test_estrato_dos_290_pares_do_teste_e_o_que_o_sorteio_gravou(cenario):
    pares, teste, _ = cenario
    teste = teste.assign(
        id_a_=np.minimum(teste["id_a"], teste["id_b"]),
        id_b_=np.maximum(teste["id_a"], teste["id_b"]),
    )
    junto = teste.merge(
        pares.rename(columns={"id_a": "id_a_", "id_b": "id_b_", "estrato": "estrato_novo"}),
        on=["id_a_", "id_b_"],
        how="left",
        validate="one_to_one",
    )
    assert junto["estrato_novo"].notna().all(), "par do teste fora do top-k congelado"
    assert (junto["estrato"] == junto["estrato_novo"]).all()


def test_populacao_de_cada_estrato_e_o_n_h_que_o_estimador_usa(cenario):
    pares, teste, resumo = cenario
    n_h = pares["estrato"].value_counts()
    populacao = harness.populacao_do_teste(teste, resumo)
    assert set(populacao) == set(n_h.index)
    for estrato, valor in populacao.items():
        assert valor == pytest.approx(n_h[estrato]), estrato
