"""
test_integracao_04_metricas_teste.py — Camada 3: métricas dos baselines no teste (T10c).

Golden à mão num teste de 12 pares em 3 estratos (ids e rótulos inventados), em `tmp_path`.
P1 do autor: relato por estrato, estimativa ponderada com IC estratificado, sempre com e sem
`autor_adjudicacao` (ADR-0018) e a sensibilidade de score >= 0,5. Só roda com registro de
congelamento válido; é a primeira leitura do rótulo do teste, depois das predições da T10b.

População (N_h = n_sorteados / prob_inclusao): A = 4 / 0,001 = 4000, B = 5 / 0,01 = 500 e
C = 4 / 0,02 = 200. Pesos com adjudicação: A 1000, B 125, C 50; sem adjudicação, C passa a 200 / 3.
"""

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))
METODOS = ["tfidf", "bm25", "levenshtein", "jaccard"]
CAMINHOS = {
    "config": "avaliacao.yaml",
    "teste": "processados/teste_pxp.parquet",
    "resumo": "resultados/metricas/teste_pxp_resumo.csv",
}


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")
h = b.harness

IDS = [f"{e}{i}" for e in "abc" for i in range(4)]
ESTRATOS = ["[0.00, 0.50)"] * 4 + ["[0.50, 0.70)"] * 4 + ["[0.70, 0.90)"] * 4
ROTULOS = ["nao_match"] * 4 + ["match", "match", "nao_match", "nao_match"] + [
    "match", "match", "match", "nao_match",
]  # fmt: skip
PREDICAO = [True, False, False, False] + [True, False, True, False] + [True, True, False, False]


def _montar(raiz: Path, *, congelar: bool = True, rotulos=None, versoes_bm25_todas_falsas=True):
    (raiz / "processados").mkdir(parents=True)
    (raiz / "resultados" / "metricas").mkdir(parents=True)
    teste = pd.DataFrame(
        {
            "id_par": IDS,
            "rotulo": rotulos or ROTULOS,
            "fonte_rotulo": [
                "autor_adjudicacao" if i == "c0" else "autor_primeira_passada" for i in IDS
            ],
            "estrato": ESTRATOS,
            "prob_inclusao": [0.001] * 4 + [0.01] * 4 + [0.02] * 4,
        }
    )
    teste.to_parquet(raiz / CAMINHOS["teste"])
    pd.DataFrame(
        {
            "estrato": ["[0.00, 0.50)", "[0.50, 0.70)", "[0.70, 0.90)"],
            "n_sorteados": [4, 5, 4],
            "n_incerto_excluido": [0, 1, 0],
            "n_final": [4, 4, 4],
            "n_match": [0, 2, 3],
            "n_nao_match": [4, 2, 1],
            "n_autor_adjudicacao": [0, 0, 1],
        }
    ).to_csv(raiz / CAMINHOS["resumo"], index=False)
    (raiz / CAMINHOS["config"]).write_text(
        f"seed: 7\nn_boot: 30\nnivel: 0.9\nmetodos: [{', '.join(METODOS)}]\n", encoding="utf-8"
    )
    hash_config = h.hash_insumo(raiz / CAMINHOS["config"])
    pred_dir = raiz / "resultados" / "predicoes"
    for metodo in METODOS:
        previsto = np.array(PREDICAO) if metodo != "bm25" else np.zeros(12, dtype=bool)
        tabela = b._tabela_predicao(
            pd.Series(IDS), metodo, "teste", previsto.astype(float), 0.5, hash_config
        )
        h.gravar_predicoes(
            tabela, IDS, h.caminho_predicoes(pred_dir, "produto_produto", "teste", metodo)
        )
    registro = raiz / "congelamento.json"
    if congelar:
        h.registrar_congelamento(raiz, CAMINHOS, registro, congelado_em="2026-11-16")
    return registro


def _rodar(raiz: Path, registro: Path):
    return b.executar_metricas_teste(
        raiz / "processados",
        raiz / "resultados" / "predicoes",
        raiz / "resultados" / "metricas",
        raiz / CAMINHOS["config"],
        registro,
        raiz,
    )


def _linha(tabela, **chaves):
    achadas = tabela
    for coluna, valor in chaves.items():
        achadas = achadas[achadas[coluna] == valor]
    assert len(achadas) == 1, chaves
    return achadas.iloc[0]


def test_grava_as_duas_tabelas_com_as_colunas_do_contrato(tmp_path):
    registro = _montar(tmp_path)
    r = _rodar(tmp_path, registro)
    met = tmp_path / "resultados" / "metricas"
    assert list(r["por_estrato"].columns) == b.COLUNAS_BASELINES_POR_ESTRATO
    assert list(r["ponderado"].columns) == b.COLUNAS_BASELINES_PONDERADO
    assert list(pd.read_csv(met / "baselines_pxp_por_estrato.csv").columns) == (
        b.COLUNAS_BASELINES_POR_ESTRATO
    )
    assert list(pd.read_csv(met / "baselines_pxp_ponderado.csv").columns) == (
        b.COLUNAS_BASELINES_PONDERADO
    )
    # 2 versões x 4 métodos x (3 estratos) e 2 versões x 2 escopos x 4 métodos.
    assert len(r["por_estrato"]) == 2 * 4 * 3 and len(r["ponderado"]) == 2 * 2 * 4


def test_relato_por_estrato_com_adjudicacao_a_mao(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["por_estrato"]
    base = {"versao": "com_adjudicacao", "metodo": "tfidf"}
    a = _linha(r, estrato="[0.00, 0.50)", **base)
    assert (a["n"], a["n_match"], a["tp"], a["fp"], a["fn"], a["tn"]) == (4, 0, 0, 1, 0, 3)
    assert np.isnan(a["recall"]) and a["f1"] == 0.0 and a["especificidade"] == pytest.approx(0.75)
    bb = _linha(r, estrato="[0.50, 0.70)", **base)
    assert (bb["tp"], bb["fp"], bb["fn"], bb["tn"]) == (1, 1, 1, 1)
    assert bb["f1"] == pytest.approx(0.5)
    c = _linha(r, estrato="[0.70, 0.90)", **base)
    assert (c["n"], c["tp"], c["fp"], c["fn"], c["tn"]) == (4, 2, 0, 1, 1)


def test_sem_adjudicacao_tira_o_par_adjudicado_do_estrato(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["por_estrato"]
    c = _linha(r, versao="sem_adjudicacao", metodo="tfidf", estrato="[0.70, 0.90)")
    assert (c["n"], c["n_match"], c["tp"], c["fn"], c["tn"]) == (3, 2, 1, 1, 1)
    a = _linha(r, versao="sem_adjudicacao", metodo="tfidf", estrato="[0.00, 0.50)")
    assert a["n"] == 4  # estrato sem adjudicado não muda


def test_ponderado_com_adjudicacao_todos_os_estratos_a_mao(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["ponderado"]
    p = _linha(r, versao="com_adjudicacao", escopo="todos_os_estratos", metodo="tfidf")
    # tp = 125 + 2 * 50; fp = 1000 + 125; fn = 125 + 50; tn = 3000 + 125 + 50.
    assert (p["tp"], p["fp"], p["fn"], p["tn"]) == pytest.approx((225, 1125, 175, 3175))
    assert p["precisao"] == pytest.approx(225 / 1350)
    assert p["recall"] == pytest.approx(225 / 400)
    assert p["f1"] == pytest.approx(450 / 1750)
    assert p["n_pares"] == 12


def test_ponderado_sem_adjudicacao_recalcula_os_pesos_e_mantem_a_populacao(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["ponderado"]
    p = _linha(r, versao="sem_adjudicacao", escopo="todos_os_estratos", metodo="tfidf")
    c_peso = 200 / 3
    assert p["tp"] == pytest.approx(125 + c_peso)
    assert p["fn"] == pytest.approx(125 + c_peso)
    assert p["tn"] == pytest.approx(3000 + 125 + c_peso)
    assert p["f1"] == pytest.approx(2 * (125 + c_peso) / (2 * (125 + c_peso) + 1125 + 125 + c_peso))
    assert p["n_pares"] == 11
    assert p["tp"] + p["fp"] + p["fn"] + p["tn"] == pytest.approx(4700)  # população intacta


def test_sensibilidade_de_score_minimo_tira_so_o_estrato_baixo(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["ponderado"]
    p = _linha(r, versao="com_adjudicacao", escopo="score_minimo_0_5", metodo="tfidf")
    assert (p["tp"], p["fp"], p["fn"], p["tn"]) == pytest.approx((225, 125, 175, 175))
    assert p["precisao"] == pytest.approx(225 / 350)
    assert p["f1"] == pytest.approx(450 / 750)
    assert p["n_pares"] == 8


def test_metricas_brutas_sao_as_dos_pares_sem_peso(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["ponderado"]
    p = _linha(r, versao="com_adjudicacao", escopo="todos_os_estratos", metodo="tfidf")
    # sem peso: tp 3, fp 2, fn 2 -> P = 3/5, R = 3/5, F1 = 6 / 10.
    assert (p["precisao_bruta"], p["recall_bruto"], p["f1_bruto"]) == pytest.approx((0.6, 0.6, 0.6))


def test_metodo_que_nunca_prediz_positivo_tem_precisao_nan_e_recall_zero(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["ponderado"]
    p = _linha(r, versao="com_adjudicacao", escopo="todos_os_estratos", metodo="bm25")
    assert np.isnan(p["precisao"]) and p["recall"] == 0.0 and p["f1"] == 0.0


def test_ics_sao_ordenados_quando_definidos_e_deterministicos(tmp_path):
    a = _rodar(tmp_path / "a", _montar(tmp_path / "a"))["ponderado"]
    c = _rodar(tmp_path / "c", _montar(tmp_path / "c"))["ponderado"]
    pd.testing.assert_frame_equal(a, c)
    for metrica in ("precisao", "recall", "f1"):
        definidos = a[a[f"{metrica}_ic_baixo"].notna()]
        assert (definidos[f"{metrica}_ic_baixo"] <= definidos[f"{metrica}_ic_alto"]).all()


def test_sem_registro_de_congelamento_recusa_e_nao_grava(tmp_path):
    registro = _montar(tmp_path, congelar=False)
    with pytest.raises(h.CongelamentoViolado):
        _rodar(tmp_path, registro)
    assert list((tmp_path / "resultados" / "metricas").glob("baselines_*")) == []


@pytest.mark.parametrize("faltante", ["config", "teste", "resumo"])
def test_insumo_usado_mas_fora_do_registro_recusa(tmp_path, faltante):
    registro = _montar(tmp_path, congelar=False)
    parcial = {k: v for k, v in CAMINHOS.items() if k != faltante}
    h.registrar_congelamento(tmp_path, parcial, registro, congelado_em="2026-11-16")
    with pytest.raises(h.CongelamentoViolado, match=CAMINHOS[faltante].split("/")[-1]):
        _rodar(tmp_path, registro)
    assert list((tmp_path / "resultados" / "metricas").glob("baselines_*")) == []


def test_predicao_do_teste_ausente_recusa_sem_gravar(tmp_path):
    registro = _montar(tmp_path)
    (tmp_path / "resultados" / "predicoes" / "produto_produto_teste_jaccard.parquet").unlink()
    with pytest.raises(FileNotFoundError, match="jaccard"):
        _rodar(tmp_path, registro)
    assert list((tmp_path / "resultados" / "metricas").glob("baselines_*")) == []


def test_predicao_feita_com_outra_config_recusa(tmp_path):
    registro = _montar(tmp_path)
    caminho = h.caminho_predicoes(
        tmp_path / "resultados" / "predicoes", "produto_produto", "teste", "tfidf"
    )
    tabela = pd.read_parquet(caminho).assign(hash_config="0" * 64)
    caminho.unlink()
    h.gravar_predicoes(tabela, IDS, caminho)
    with pytest.raises(ValueError, match="hash_config"):
        _rodar(tmp_path, registro)


def test_rotulo_incerto_no_teste_recusa(tmp_path):
    rotulos = list(ROTULOS)
    rotulos[0] = "incerto"
    registro = _montar(tmp_path, rotulos=rotulos)
    with pytest.raises(ValueError, match="rotulo"):
        _rodar(tmp_path, registro)
    assert list((tmp_path / "resultados" / "metricas").glob("baselines_*")) == []


def test_saida_existente_recusa_sem_alterar_nada(tmp_path):
    registro = _montar(tmp_path)
    existente = tmp_path / "resultados" / "metricas" / "baselines_pxp_ponderado.csv"
    existente.write_text("resultado anterior", encoding="utf-8")
    with pytest.raises(FileExistsError):
        _rodar(tmp_path, registro)
    assert existente.read_text(encoding="utf-8") == "resultado anterior"
    assert not (tmp_path / "resultados" / "metricas" / "baselines_pxp_por_estrato.csv").exists()


def test_nao_altera_os_insumos(tmp_path):
    registro = _montar(tmp_path)
    antes = {p.name: p.read_bytes() for p in (tmp_path / "processados").iterdir()}
    _rodar(tmp_path, registro)
    assert {p.name: p.read_bytes() for p in (tmp_path / "processados").iterdir()} == antes
