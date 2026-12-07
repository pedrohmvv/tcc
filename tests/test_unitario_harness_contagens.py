"""
test_unitario_harness_contagens.py — Camada 1: contagens e métricas binárias do harness (T1).

Golden sintético (spec 002 RNF; plano do harness, seção e): casos construídos à mão, com a resposta
calculada no papel. Lógica pura, sem I/O de disco; nenhum rótulo da ALTA ou da TAIL.
"""

import importlib.util
import math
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


h = _load("harness_avaliacao.py")

# Caso base, à mão: posições 0..7.
#   verdade  = [1, 1, 1, 0, 0, 0, 0, 1]
#   predição = [1, 1, 0, 1, 0, 0, 0, 1]
# TP = {0, 1, 7} = 3; FN = {2} = 1; FP = {3} = 1; TN = {4, 5, 6} = 3.
Y_TRUE = [True, True, True, False, False, False, False, True]
Y_PRED = [True, True, False, True, False, False, False, True]


def test_contar_confusao_caso_base():
    assert h.contar_confusao(Y_TRUE, Y_PRED) == h.Confusao(tp=3, fp=1, fn=1, tn=3)


def test_precisao_recall_f1_do_caso_base():
    c = h.contar_confusao(Y_TRUE, Y_PRED)
    assert h.precisao(c) == pytest.approx(0.75)
    assert h.recall(c) == pytest.approx(0.75)
    assert h.f1(c) == pytest.approx(0.75)


def test_metricas_binarias_devolve_contagens_e_metricas_juntas():
    m = h.metricas_binarias(Y_TRUE, Y_PRED)
    assert set(m) == {"tp", "fp", "fn", "tn", "precisao", "recall", "f1"}
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (3, 1, 1, 3)
    assert m["f1"] == pytest.approx(0.75)


def test_sem_predicao_positiva_precisao_e_nan_e_nao_zero():
    c = h.contar_confusao([True, False, True], [False, False, False])
    assert (c.tp, c.fp, c.fn, c.tn) == (0, 0, 2, 1)
    assert math.isnan(h.precisao(c))
    assert h.recall(c) == 0.0
    assert h.f1(c) == 0.0  # 2TP/(2TP+FP+FN) = 0/2: definido, não é NaN


def test_sem_positivo_verdadeiro_recall_e_nan_e_f1_depende_dos_falsos_positivos():
    # Como no estrato digito_divergente: 0 match. Predizer match é só erro.
    c = h.contar_confusao([False, False, False], [True, False, False])
    assert (c.tp, c.fp, c.fn, c.tn) == (0, 1, 0, 2)
    assert math.isnan(h.recall(c))
    assert h.precisao(c) == 0.0
    assert h.f1(c) == 0.0


def test_sem_positivo_verdadeiro_e_sem_predicao_positiva_tudo_indefinido():
    c = h.contar_confusao([False, False], [False, False])
    assert math.isnan(h.precisao(c))
    assert math.isnan(h.recall(c))
    assert math.isnan(h.f1(c))


def test_perfeito_e_invertido():
    y = [True, False, True, False]
    assert h.f1(h.contar_confusao(y, y)) == 1.0
    assert h.f1(h.contar_confusao(y, [not v for v in y])) == 0.0


def test_pesos_somam_pesos_em_vez_de_contar_pares():
    # verdade [1, 0], predição [1, 1], pesos [2, 10]: TP = 2, FP = 10.
    c = h.contar_confusao([True, False], [True, True], pesos=[2.0, 10.0])
    assert (c.tp, c.fp, c.fn, c.tn) == (2.0, 10.0, 0.0, 0.0)
    assert h.precisao(c) == pytest.approx(2 / 12)
    assert h.recall(c) == pytest.approx(1.0)


def test_pesos_unitarios_equivalem_a_sem_pesos():
    com = h.contar_confusao(Y_TRUE, Y_PRED, pesos=[1.0] * len(Y_TRUE))
    assert com == h.contar_confusao(Y_TRUE, Y_PRED)


def test_peso_zero_remove_o_par():
    c = h.contar_confusao([True, False], [True, True], pesos=[1.0, 0.0])
    assert (c.tp, c.fp) == (1.0, 0.0)


def test_aceita_numpy_e_pandas():
    y_true = pd.Series(Y_TRUE)
    y_pred = np.array(Y_PRED)
    assert h.contar_confusao(y_true, y_pred) == h.Confusao(tp=3, fp=1, fn=1, tn=3)


def test_resultado_nao_depende_da_ordem_dos_pares():
    ordem = [5, 2, 7, 0, 3, 6, 1, 4]
    y_true = [Y_TRUE[i] for i in ordem]
    y_pred = [Y_PRED[i] for i in ordem]
    assert h.contar_confusao(y_true, y_pred) == h.contar_confusao(Y_TRUE, Y_PRED)


@pytest.mark.parametrize(
    ("y_true", "y_pred", "pesos"),
    [
        ([True, False], [True], None),  # tamanhos diferentes
        ([], [], None),  # vazio
        ([True, False], [True, False], [1.0]),  # pesos com tamanho errado
        ([True, False], [True, False], [1.0, -1.0]),  # peso negativo
        ([True, False], [True, False], [1.0, float("nan")]),  # peso NaN
        ([True, False], [True, False], [1.0, float("inf")]),  # peso infinito
        ([True, False], [True, np.nan], None),  # predição não booleana (NaN)
        ([True, None], [True, False], None),  # rótulo ausente
    ],
)
def test_entrada_invalida_falha_alto(y_true, y_pred, pesos):
    with pytest.raises(ValueError):
        h.contar_confusao(y_true, y_pred, pesos=pesos)


def test_nao_aceita_strings_como_booleano():
    # "match"/"nao_match" precisam ser convertidos antes: o harness não adivinha o rótulo positivo.
    with pytest.raises(ValueError):
        h.contar_confusao(["match", "nao_match"], [True, False])
