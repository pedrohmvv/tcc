"""
test_golden_06_local.py — O 06 reproduz o que o 04 já gravou, só onde os dados locais existem.

O 06 recalcula as métricas dos baselines com o mesmo harness. Se o recálculo não reproduzir os CSVs
do 04 (mesma semente, mesmos pares), algo no 06 mudou o número, e a conduta é parar e relatar, nunca
ajustar o harness. Os dados (teste anotado, predições, TAIL) não vão para o git, então este teste
PULA com aviso no CI. Nenhum valor é impresso. Só leitura: nada é gravado no repositório.
"""

import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

_RAIZ = Path(os.path.join(os.path.dirname(__file__), "..")).resolve()


def _load(filename: str):
    spec = importlib.util.spec_from_file_location(filename, _RAIZ / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s06 = _load("06_avaliacao_exportacao.py")
h = s06.harness
b = s06.baselines

_TESTE = [
    s06.TESTE, s06.RESUMO_TESTE, s06.LIMIARES, s06.REGISTRO_AVALIACAO, s06.CONFIG_AVALIACAO,
    s06.METRICAS / "baselines_pxp_ponderado.csv", s06.METRICAS / "baselines_pxp_por_estrato.csv",
    s06.PREDICOES / "produto_produto_teste_tfidf.parquet",
]  # fmt: skip
_TAIL = [
    s06.DADOS_TAIL / "MANIFEST.sha256", s06.DADOS_TAIL / b.BENCHMARK_TAIL, s06.TAIL_METRICAS_04,
    *(s06.PREDICOES / f"produto_produto_tail_benchmark_{m}.parquet" for m in b.METODOS_LEXICOS),
]  # fmt: skip


def _faltam(caminhos):
    return [str(c) for c in caminhos if not (_RAIZ / c).exists()]


def _ordenado(tabela, chaves):
    return tabela.sort_values(chaves).reset_index(drop=True)


@pytest.mark.skipif(bool(_faltam(_TESTE)), reason=f"dados locais ausentes: {_faltam(_TESTE)}")
def test_06_reproduz_as_metricas_do_teste_gravadas_pelo_04():
    h.verificar_congelamento(_RAIZ / s06.REGISTRO_AVALIACAO, _RAIZ)
    cfg = h.carregar_config_avaliacao(_RAIZ / s06.CONFIG_AVALIACAO)
    teste = s06.carregar_teste(_RAIZ)
    limiares = pd.read_csv(_RAIZ / s06.LIMIARES)
    predicoes, _, _ = s06.carregar_predicoes(
        _RAIZ, ["tfidf"], cfg["metodos"], limiares, "teste", teste.ids
    )
    atual = s06.calcular_teste(teste, predicoes, cfg)  # n_boot e semente reais, um método
    chaves = ["versao", "escopo"]
    esperado_pond = pd.read_csv(_RAIZ / s06.METRICAS / "baselines_pxp_ponderado.csv")
    esperado_pond = esperado_pond[esperado_pond["metodo"] == "tfidf"]
    pd.testing.assert_frame_equal(
        _ordenado(atual["ponderado"][b.COLUNAS_BASELINES_PONDERADO], chaves),
        _ordenado(esperado_pond[b.COLUNAS_BASELINES_PONDERADO], chaves),
        check_exact=False, rtol=1e-12,
    )  # fmt: skip
    chaves = ["versao", "estrato"]
    esperado_est = pd.read_csv(_RAIZ / s06.METRICAS / "baselines_pxp_por_estrato.csv")
    esperado_est = esperado_est[esperado_est["metodo"] == "tfidf"]
    pd.testing.assert_frame_equal(
        _ordenado(atual["por_estrato"][b.COLUNAS_BASELINES_POR_ESTRATO], chaves),
        _ordenado(esperado_est[b.COLUNAS_BASELINES_POR_ESTRATO], chaves),
        check_exact=False, rtol=1e-12,
    )  # fmt: skip


@pytest.mark.skipif(bool(_faltam(_TAIL)), reason=f"dados locais ausentes: {_faltam(_TAIL)}")
def test_06_reproduz_as_estimativas_pontuais_da_tail_gravadas_pelo_04():
    h.verificar_congelamento(_RAIZ / s06.REGISTRO_AVALIACAO, _RAIZ)
    cfg = h.carregar_config_avaliacao(_RAIZ / s06.CONFIG_AVALIACAO)
    limiares = pd.read_csv(_RAIZ / s06.LIMIARES)
    ids = [f"tail_{i:05d}" for i in range(s06.N_TAIL)]
    predicoes, _, _ = s06.carregar_predicoes(
        _RAIZ, cfg["metodos"], cfg["metodos"], limiares, "tail_benchmark", ids
    )
    tail = b.ler_predicoes_tail(_RAIZ / s06.DADOS_TAIL, s06.N_TAIL)
    leve = {**cfg, "n_boot": 30}  # só as estimativas pontuais: o IC leva o n_boot de verdade
    atual = s06.calcular_tail(tail, predicoes, leve)["metricas"]
    esperado = pd.read_csv(_RAIZ / s06.TAIL_METRICAS_04)
    pontuais = [
        "versao", "origem", "baseline", "limiar", "n_pares", "n_positivos", "tp", "fp", "fn", "tn",
        "precisao", "recall", "f1", "pr_auc",
    ]  # fmt: skip
    chaves = ["versao", "origem", "baseline"]
    pd.testing.assert_frame_equal(
        _ordenado(atual[pontuais], chaves),
        _ordenado(esperado[pontuais], chaves),
        check_exact=False, rtol=1e-12,
    )  # fmt: skip
