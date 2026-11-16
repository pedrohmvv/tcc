"""
test_transformacao_pares_unicos_pxp.py — Camada 2: pares únicos do ranking entre lojas (T9b).

O conjunto de candidatos da blocagem (pares não ordenados, um por par, com o maior score) é a
população de cada estrato (N_h) e o universo do sorteio do teste. A junção sai do
`sortear_pares_teste` para uma função única, usada também pela validação ponderada. Em memória,
com ids e scores inventados.
"""

import importlib.util
import os

import numpy as np
import pandas as pd
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


construcao = _load("03_construcao_dataset.py")


def _ranking(*linhas: tuple[str, str, float]) -> pd.DataFrame:
    return pd.DataFrame(linhas, columns=["id_produto", "id_candidato", "score"])


def test_par_listado_nos_dois_sentidos_conta_uma_vez_com_id_a_menor_que_id_b():
    r = construcao.pares_unicos_do_ranking(_ranking(("b", "a", 0.7), ("a", "b", 0.7)))
    assert r.to_dict("records") == [{"id_a": "a", "id_b": "b", "score": 0.7}]


def test_o_maior_dos_scores_dos_dois_sentidos_vale():
    r = construcao.pares_unicos_do_ranking(_ranking(("a", "b", 0.60), ("b", "a", 0.75)))
    assert r["score"].tolist() == [0.75]


def test_score_e_arredondado_a_12_casas_e_ruido_de_ponto_flutuante_nao_separa_pares():
    r = construcao.pares_unicos_do_ranking(
        _ranking(("a", "b", 0.123456789012345), ("b", "a", 0.123456789012346))
    )
    assert r["score"].tolist() == [0.123456789012]


def test_ordenado_por_id_a_e_id_b_com_indice_reiniciado():
    r = construcao.pares_unicos_do_ranking(
        _ranking(("c", "d", 0.1), ("a", "z", 0.2), ("a", "b", 0.3), ("d", "c", 0.1))
    )
    assert list(zip(r["id_a"], r["id_b"], strict=True)) == [("a", "b"), ("a", "z"), ("c", "d")]
    assert r.index.tolist() == [0, 1, 2]


def test_colunas_do_contrato_e_nada_alem_delas():
    r = construcao.pares_unicos_do_ranking(_ranking(("a", "b", 0.5)).assign(rank=1, metodo="tfidf"))
    assert list(r.columns) == ["id_a", "id_b", "score"]


def test_nao_depende_da_ordem_das_linhas_e_nao_altera_a_entrada():
    ranking = _ranking(("a", "b", 0.4), ("c", "a", 0.9), ("b", "a", 0.45), ("d", "c", 0.2))
    antes = ranking.copy()
    direto = construcao.pares_unicos_do_ranking(ranking)
    invertido = construcao.pares_unicos_do_ranking(ranking.iloc[::-1])
    pd.testing.assert_frame_equal(direto, invertido)
    pd.testing.assert_frame_equal(ranking, antes)


def test_ranking_vazio_devolve_tabela_vazia_com_as_colunas():
    r = construcao.pares_unicos_do_ranking(_ranking())
    assert list(r.columns) == ["id_a", "id_b", "score"]
    assert len(r) == 0


@pytest.mark.parametrize("score", [float("nan"), float("inf")])
def test_score_nao_finito_falha_alto(score):
    with pytest.raises(ValueError):
        construcao.pares_unicos_do_ranking(_ranking(("a", "b", score)))


@pytest.mark.parametrize("coluna", ["id_produto", "id_candidato", "score"])
def test_coluna_faltando_falha_alto(coluna):
    with pytest.raises(ValueError, match=coluna):
        construcao.pares_unicos_do_ranking(_ranking(("a", "b", 0.5)).drop(columns=coluna))


def test_equivale_a_formula_antiga_do_sorteio_em_um_ranking_aleatorio():
    # A fórmula que estava embutida em `sortear_pares_teste`, reescrita aqui só para comparar.
    rng = np.random.default_rng(0)
    ids = [f"p{i:03d}" for i in range(40)]
    linhas = [(a, b, float(rng.uniform(0, 1))) for a, b in rng.choice(ids, size=(300, 2)) if a != b]
    ranking = _ranking(*linhas)
    a, b = ranking["id_produto"].to_numpy(), ranking["id_candidato"].to_numpy()
    antiga = (
        pd.DataFrame(
            {
                "id_a": np.where(a < b, a, b),
                "id_b": np.where(a < b, b, a),
                "score": ranking["score"].round(12).to_numpy(),
            }
        )
        .groupby(["id_a", "id_b"], as_index=False)["score"]
        .max()
        .sort_values(["id_a", "id_b"], kind="stable")
        .reset_index(drop=True)
    )
    pd.testing.assert_frame_equal(construcao.pares_unicos_do_ranking(ranking), antiga)
