"""
test_unitario_harness_ranking.py — Camada 1: Recall@K e MRR do harness (T5).

Definições do ADR-0006 e da skill avaliacao-baselines: Recall@K mede se o match verdadeiro está
entre os k primeiros da lista reordenada pelo método avaliado, com o teto da blocagem dentro do
denominador (positivo que a blocagem não devolveu é perda); MRR é a posição do match verdadeiro
nessa lista. Golden sintético, calculado no papel; lógica pura, sem I/O de disco.
"""

import importlib.util
import math
import os

import pandas as pd
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h = _load("harness_avaliacao.py")


def _candidatos(linhas):
    return pd.DataFrame(linhas, columns=["id_consulta", "id_candidato", "score"])


def _positivos(linhas):
    return pd.DataFrame(linhas, columns=["id_consulta", "id_candidato"])


# Q1: positivo p1 em 1º. Q2: positivo p2 em 2º. Q3: positivo q9 que a blocagem não devolveu.
# Q4: sem positivo conhecido (só candidatos).
CANDIDATOS = _candidatos(
    [
        ("q1", "p1", 0.9), ("q1", "p2", 0.8), ("q1", "p3", 0.1),
        ("q2", "p1", 0.9), ("q2", "p2", 0.8), ("q2", "p3", 0.1),
        ("q3", "p1", 0.9), ("q3", "p2", 0.5),
        ("q4", "p1", 0.7), ("q4", "p2", 0.2),
    ]
)  # fmt: skip
POSITIVOS = _positivos([("q1", "p1"), ("q2", "p2"), ("q3", "q9")])


def _recall(r, k):
    return r.por_k.set_index("k").loc[k, "recall"]


def _acerto(r, k):
    return r.por_k.set_index("k").loc[k, "acerto"]


def test_recall_e_acerto_por_k_do_caso_base():
    r = h.avaliar_ranking(CANDIDATOS, POSITIVOS, ks=[1, 2, 3])
    assert list(r.por_k.columns) == ["k", "recall", "acerto"]
    assert _recall(r, 1) == pytest.approx(1 / 3)
    assert _recall(r, 2) == pytest.approx(2 / 3)
    assert _recall(r, 3) == pytest.approx(2 / 3)  # q3 nunca chega: é o teto da blocagem
    assert _acerto(r, 1) == pytest.approx(1 / 3)
    assert _acerto(r, 3) == pytest.approx(2 / 3)


def test_mrr_do_caso_base_conta_zero_para_o_positivo_fora_da_blocagem():
    # (1/1 + 1/2 + 0) / 3
    assert h.avaliar_ranking(CANDIDATOS, POSITIVOS, ks=[1]).mrr == pytest.approx(0.5)


def test_contagens_a_parte():
    r = h.avaliar_ranking(CANDIDATOS, POSITIVOS, ks=[1])
    assert r.n_consultas_com_positivo == 3
    assert r.n_consultas_sem_positivo == 1  # q4: não entra em nenhum denominador
    assert r.n_positivos == 3
    assert r.n_positivos_fora_da_blocagem == 1


def test_consulta_sem_positivo_nao_altera_recall_nem_mrr():
    sem_q4 = CANDIDATOS[CANDIDATOS["id_consulta"] != "q4"]
    com = h.avaliar_ranking(CANDIDATOS, POSITIVOS, ks=[1, 2])
    sem = h.avaliar_ranking(sem_q4, POSITIVOS, ks=[1, 2])
    assert com.mrr == sem.mrr
    assert com.por_k.equals(sem.por_k)


def test_varios_positivos_recall_e_por_par_e_acerto_e_por_consulta():
    # Uma consulta, 4 candidatos, positivos em 1º e 3º.
    cand = _candidatos([("q", "a", 0.9), ("q", "b", 0.8), ("q", "c", 0.7), ("q", "d", 0.1)])
    pos = _positivos([("q", "a"), ("q", "c")])
    r = h.avaliar_ranking(cand, pos, ks=[1, 2, 3])
    assert _recall(r, 1) == pytest.approx(1 / 2)
    assert _recall(r, 2) == pytest.approx(1 / 2)
    assert _recall(r, 3) == pytest.approx(1.0)
    assert _acerto(r, 1) == 1.0  # o melhor positivo já está em 1º
    assert r.mrr == pytest.approx(1.0)  # MRR usa o primeiro positivo


def test_empate_e_pessimista_o_positivo_fica_atras_dos_empatados():
    cand = _candidatos([("q", "p", 0.5), ("q", "n", 0.5), ("q", "m", 0.1)])
    r = h.avaliar_ranking(cand, _positivos([("q", "p")]), ks=[1, 2])
    assert _recall(r, 1) == 0.0
    assert _recall(r, 2) == 1.0
    assert r.mrr == pytest.approx(0.5)


def test_resultado_nao_depende_da_ordem_das_linhas():
    embaralhado = CANDIDATOS.sample(frac=1.0, random_state=0)
    a = h.avaliar_ranking(CANDIDATOS, POSITIVOS, ks=[1, 2, 3])
    b = h.avaliar_ranking(embaralhado, POSITIVOS.iloc[::-1], ks=[1, 2, 3])
    assert a.mrr == b.mrr
    assert a.por_k.equals(b.por_k)


def test_positivo_de_consulta_sem_nenhum_candidato_conta_como_perda():
    r = h.avaliar_ranking(CANDIDATOS, _positivos([("q1", "p1"), ("q7", "x")]), ks=[1])
    assert r.n_consultas_com_positivo == 2
    assert r.n_positivos_fora_da_blocagem == 1
    assert _recall(r, 1) == pytest.approx(1 / 2)


def test_sem_nenhum_positivo_metricas_sao_nan_e_nao_zero():
    r = h.avaliar_ranking(CANDIDATOS, _positivos([]), ks=[1])
    assert math.isnan(r.mrr)
    assert math.isnan(_recall(r, 1))
    assert r.n_consultas_com_positivo == 0


@pytest.mark.parametrize(
    ("candidatos", "positivos", "ks"),
    [
        (_candidatos([("q", "a", 0.9), ("q", "a", 0.8)]), _positivos([("q", "a")]), [1]),  # dup.
        (_candidatos([("q", "a", float("nan"))]), _positivos([("q", "a")]), [1]),  # score NaN
        (_candidatos([("q", "a", 0.9)]), _positivos([("q", "a"), ("q", "a")]), [1]),  # dup. pos.
        (_candidatos([("q", "a", 0.9)]), _positivos([("q", "a")]), [0]),  # k inválido
        (_candidatos([("q", "a", 0.9)]), _positivos([("q", "a")]), []),  # sem k
    ],
)
def test_entrada_invalida_falha_alto(candidatos, positivos, ks):
    with pytest.raises(ValueError):
        h.avaliar_ranking(candidatos, positivos, ks=ks)


def test_colunas_faltando_falham_alto():
    with pytest.raises(ValueError):
        h.avaliar_ranking(CANDIDATOS.drop(columns="score"), POSITIVOS, ks=[1])
