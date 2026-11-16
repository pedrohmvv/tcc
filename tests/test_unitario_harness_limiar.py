"""
test_unitario_harness_limiar.py — Camada 1: PR-AUC ponderada e limiar na validação (T3).

Decisão P2 do autor (2026-11-16): o limiar só vem da validação (restrita aos pares dentro da
blocagem congelada e reponderada pela população de cada estrato) e maximiza o F1 ponderado, com a
mesma regra para todos os métodos. A validação tem só 25 `match` em 5.906 pares, então a PR-AUC e o
IC do limiar são reportados junto. Golden calculado no papel; dados inventados; lógica pura.
"""

import importlib.util
import math
import os

import numpy as np
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h = _load("harness_avaliacao.py")

SCORE = [0.9, 0.8, 0.7, 0.6]
Y = [True, False, True, False]


# ── PR-AUC ponderada ─────────────────────────────────────────────────────────────────────────────


def test_pr_auc_do_caso_base_calculada_no_papel():
    # Limiares: 0,9 -> P 1, R 1/2; 0,8 -> P 1/2, R 1/2; 0,7 -> P 2/3, R 1; 0,6 -> P 1/2, R 1.
    # AP = 1/2 * 1 + 0 + 1/2 * 2/3 + 0 = 5/6.
    assert h.pr_auc_ponderada(Y, SCORE) == pytest.approx(5 / 6)


def test_pr_auc_ordem_perfeita_e_pior_ordem():
    assert h.pr_auc_ponderada([True, True, False, False], SCORE) == pytest.approx(1.0)
    # Positivos por último: 1/2 * 1/3 + 1/2 * 1/2 = 5/12.
    assert h.pr_auc_ponderada([False, False, True, True], SCORE) == pytest.approx(5 / 12)


def test_pr_auc_empate_total_vira_um_unico_limiar_e_da_a_prevalencia():
    assert h.pr_auc_ponderada([True, False, False, True], [0.5] * 4) == pytest.approx(0.5)


def test_pr_auc_nao_depende_da_ordem_das_linhas():
    ordem = [2, 0, 3, 1]
    y = [Y[i] for i in ordem]
    s = [SCORE[i] for i in ordem]
    assert h.pr_auc_ponderada(y, s) == pytest.approx(5 / 6)


def test_pr_auc_ponderada_pelo_peso_do_negativo():
    # Positivo (peso 3) abaixo do negativo (peso 1): AP = 1 * P(0,8) = 3 / (3 + 1).
    assert h.pr_auc_ponderada([False, True], [0.9, 0.8], [1.0, 3.0]) == pytest.approx(0.75)


def test_pr_auc_sem_positivo_e_nan_e_nao_zero():
    assert math.isnan(h.pr_auc_ponderada([False, False], [0.9, 0.1]))
    assert math.isnan(h.pr_auc_ponderada([True, False], [0.9, 0.1], [0.0, 1.0]))


@pytest.mark.parametrize(
    ("y", "score", "pesos"),
    [
        ([True], [0.5, 0.4], None),
        ([], [], None),
        ([True, False], [float("nan"), 0.1], None),
        ([True, False], [float("inf"), 0.1], None),
        ([True, False], [0.9, 0.1], [1.0, -1.0]),
        (["match", "nao_match"], [0.9, 0.1], None),
    ],
)
def test_pr_auc_entrada_invalida_falha_alto(y, score, pesos):
    with pytest.raises(ValueError):
        h.pr_auc_ponderada(y, score, pesos)


# ── Limiar ───────────────────────────────────────────────────────────────────────────────────────


def test_limiar_do_caso_base_maximiza_o_f1():
    # F1 por limiar: 0,9 -> 2/3; 0,8 -> 1/2; 0,7 -> 4/5; 0,6 -> 2/3.
    r = h.escolher_limiar(Y, SCORE)
    assert r.limiar == 0.7
    assert r.f1 == pytest.approx(0.8)
    assert r.precisao == pytest.approx(2 / 3)
    assert r.recall == pytest.approx(1.0)


def test_limiar_e_um_score_observado_e_cumpre_o_contrato_score_maior_ou_igual():
    r = h.escolher_limiar(Y, SCORE)
    assert r.limiar in SCORE
    predicao = np.array(SCORE) >= r.limiar
    assert predicao.tolist() == [True, True, True, False]


def test_limiar_empate_de_f1_escolhe_o_maior_limiar():
    # y = [1, 0, 0, 1]: F1 em 0,9 e em 0,6 vale 2/3; a regra é a mais conservadora.
    r = h.escolher_limiar([True, False, False, True], SCORE)
    assert r.f1 == pytest.approx(2 / 3)
    assert r.limiar == 0.9


def test_limiar_muda_com_os_pesos():
    # Um negativo caro (peso 5) empurra o limiar de 0,7 para 0,9.
    assert h.escolher_limiar(Y, SCORE).limiar == 0.7
    assert h.escolher_limiar(Y, SCORE, [1.0, 5.0, 1.0, 1.0]).limiar == 0.9


def test_limiar_sem_positivo_falha_alto():
    with pytest.raises(ValueError):
        h.escolher_limiar([False, False], [0.9, 0.1])


def test_limiar_nao_depende_da_ordem_das_linhas():
    ordem = [3, 1, 0, 2]
    y = [Y[i] for i in ordem]
    s = [SCORE[i] for i in ordem]
    assert h.escolher_limiar(y, s) == h.escolher_limiar(Y, SCORE)


# ── Pesos da validação ───────────────────────────────────────────────────────────────────────────


def test_pesos_da_validacao_com_todos_os_estratos_igualam_a_funcao_do_teste():
    pop = {"a": 100.0, "b": 10.0}
    estratos = ["a", "a", "b"]
    pesos, ausentes = h.pesos_da_validacao(estratos, pop)
    assert ausentes == []
    assert pesos.tolist() == pytest.approx(h.pesos_pos_estratificados(estratos, pop).tolist())


def test_pesos_da_validacao_estrato_sem_par_sai_e_e_listado():
    pop = {"a": 100.0, "b": 10.0, "c": 5.0}
    pesos, ausentes = h.pesos_da_validacao(["a", "a", "b"], pop)
    assert ausentes == ["c"]
    assert pesos.tolist() == pytest.approx([50.0, 50.0, 10.0])


def test_pesos_da_validacao_estrato_fora_da_populacao_falha_alto():
    with pytest.raises(ValueError):
        h.pesos_da_validacao(["a", "x"], {"a": 100.0})


# ── ICs por bootstrap estratificado ──────────────────────────────────────────────────────────────


def _validacao_sintetica():
    rng = np.random.default_rng(0)
    n = 300
    estratos = np.array(["a"] * 200 + ["b"] * 100)
    y = np.zeros(n, dtype=bool)
    y[rng.choice(200, size=20, replace=False)] = True
    y[200 + rng.choice(100, size=10, replace=False)] = True
    score = np.where(y, rng.uniform(0.4, 1.0, n), rng.uniform(0.0, 0.7, n))
    pesos = np.where(estratos == "a", 50.0, 5.0)
    return y, score, pesos, estratos


def test_ic_limiar_e_deterministico_e_fica_dentro_da_faixa_dos_scores():
    y, score, pesos, estratos = _validacao_sintetica()
    a = h.ic_limiar(y, score, pesos, estratos, n_boot=200, seed=1)
    assert a == h.ic_limiar(y, score, pesos, estratos, n_boot=200, seed=1)
    assert a != h.ic_limiar(y, score, pesos, estratos, n_boot=200, seed=2)
    assert score.min() <= a[0] <= a[1] <= score.max()


def test_ic_pr_auc_contem_a_estimativa_pontual_e_e_deterministico():
    y, score, pesos, estratos = _validacao_sintetica()
    a = h.ic_pr_auc_ponderada(y, score, pesos, estratos, n_boot=300, seed=1)
    assert a == h.ic_pr_auc_ponderada(y, score, pesos, estratos, n_boot=300, seed=1)
    assert a[0] <= h.pr_auc_ponderada(y, score, pesos) <= a[1]


def test_ic_pr_auc_de_separacao_perfeita_e_degenerado_em_um():
    estratos = np.array(["a"] * 10 + ["b"] * 10)
    y = np.array([True] * 5 + [False] * 5 + [True] * 5 + [False] * 5)
    score = np.where(y, 0.9, 0.1)
    pesos = np.where(estratos == "a", 2.0, 3.0)
    assert h.ic_pr_auc_ponderada(y, score, pesos, estratos, n_boot=100, seed=0) == (1.0, 1.0)
