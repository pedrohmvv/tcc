"""
test_transformacao_fragilidade_teste_pxp.py — Camada 2: diagnóstico da fragilidade do teste.

Em memória, com pares inventados. Confere n_eff de Kish, F1 ponderado, a influência de um par, o
intervalo por tipo, a comparação da ablação e as contagens por estrato da validação.
"""

import importlib.util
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


d = _load("diagnostico_fragilidade_teste_pxp.py")


def test_kish_pesos_iguais_dao_n():
    assert d.kish_neff(np.ones(10)) == pytest.approx(10.0)


def test_kish_um_peso_dominante_dah_perto_de_um():
    assert d.kish_neff(np.array([1000.0, 1.0, 1.0])) == pytest.approx(1.0, abs=0.01)


def test_kish_vazio_dah_nan():
    assert np.isnan(d.kish_neff(np.array([])))


def test_f1_ponderado_confere_com_a_conta_a_mao():
    y = np.array([True, True, False, False])
    p = np.array([True, False, True, False])
    w = np.array([2.0, 1.0, 3.0, 4.0])
    # tp=2, fp=3, fn=1 -> 2*2 / (2*2 + 3 + 1)
    assert d.f1_ponderado(y, p, w) == pytest.approx(4 / 8)


def test_f1_ponderado_sem_nenhum_positivo_dah_nan():
    y = np.array([False, False])
    assert np.isnan(d.f1_ponderado(y, np.array([False, False]), np.ones(2)))


def _cenario():
    ids = np.array(["a", "b", "c", "d", "e"])
    est = np.array(["x", "x", "y", "y", "y"])
    y = np.array([True, True, False, False, False])
    p = np.array([True, False, True, False, False])  # TP, FN, FP, TN, TN
    w = np.array([1.0, 1.0, 10.0, 1.0, 5.0])
    return ids, est, y, p, w


def test_influencia_classifica_os_tipos_e_ordena_por_modulo():
    ids, est, y, p, w = _cenario()
    inf = d.influencia_por_par(ids, est, y, p, w)
    tipos = dict(zip(inf["id_par"], inf["tipo"], strict=True))
    assert tipos == {"a": "TP", "b": "FN", "c": "FP", "d": "TN", "e": "TN"}
    assert inf["delta_f1"].abs().is_monotonic_decreasing
    # corrigir o FP de peso 10: tp=1, fp=0, fn=1 -> F1 = 2 / 3
    linha = inf[inf["id_par"] == "c"].iloc[0]
    assert linha["f1_com_predicao_invertida"] == pytest.approx(2 / 3)


def test_intervalo_por_tipo_aponta_o_par_do_extremo():
    ids, est, y, p, w = _cenario()
    base = d.f1_ponderado(y, p, w)
    inf = d.influencia_por_par(ids, est, y, p, w)
    iv = d.intervalo_por_tipo(inf, base).set_index("tipo")
    assert iv.loc["FP", "id_par_do_maximo"] == "c"
    assert iv.loc["FP", "f1_maximo"] == pytest.approx(2 / 3)
    # um alarme falso hipotético no TN de peso 5 derruba mais que o de peso 1
    assert iv.loc["TN", "id_par_do_minimo"] == "e"
    assert iv.loc["TN", "f1_minimo"] < base


def test_ablacao_neutraliza_o_erro_observado_mais_influente():
    ids, est, y, p, w = _cenario()
    pa = np.array([True, False, False, False, False])  # a ablação acerta o par c
    r = d.comparar_ablacao(ids, est, y, p, pa, w).set_index("cenario")
    assert r.loc["observado", "delta_f1"] > 0
    neutro = r.loc["ablacao_com_a_predicao_do_principal_no_erro_mais_influente"]
    assert neutro["id_par_neutralizado"] == "c"
    assert neutro["f1_ablacao"] == pytest.approx(neutro["f1_principal"])
    assert neutro["delta_f1"] == pytest.approx(0.0)


def test_resumo_neff_dois_escopos():
    _, _, y, p, w = _cenario()
    r = d.resumo_neff(y, p, w, "m").set_index("escopo")
    assert r.loc["todos_os_pares", "n_pares"] == 5
    assert r.loc["pares_com_rotulo_ou_predicao_match", "n_pares"] == 3  # a, b, c
    assert r.loc["todos_os_pares", "fracao_peso_maior"] == pytest.approx(10 / 18)


def test_validacao_por_estrato_conta_e_pesa():
    est = np.array(["x", "x", "x", "y"])
    y = np.array([True, True, False, False])
    p = np.array([True, False, True, False])
    out = d.validacao_por_estrato(est, y, p, {"x": 300.0, "y": 50.0, "z": 9.0}).set_index("estrato")
    assert (out.loc["x", "tp"], out.loc["x", "fp"], out.loc["x", "fn"]) == (1, 1, 1)
    assert out.loc["x", "peso_por_par"] == pytest.approx(100.0)
    assert out.loc["x", "positivos_estimados_na_populacao"] == pytest.approx(200.0)
    assert out.loc["x", "fp_ponderados"] == pytest.approx(100.0)
    assert out.loc["y", "tn"] == 1
    assert out.loc["z", "n_validacao"] == 0  # estrato da população sem par na validação


def test_wilson_zero_em_72_dah_limite_superior_de_cerca_de_5_por_cento():
    baixo, alto = d.intervalo_wilson(0, 72)
    assert baixo == pytest.approx(0.0, abs=1e-12)
    assert alto == pytest.approx(0.0507, abs=0.0005)


def test_wilson_confere_com_a_conta_a_mao():
    baixo, alto = d.intervalo_wilson(76, 81)
    assert baixo == pytest.approx(0.8635, abs=0.0005)
    assert alto == pytest.approx(0.9733, abs=0.0005)


def test_wilson_recusa_proporcao_invalida():
    with pytest.raises(ValueError):
        d.intervalo_wilson(5, 0)
    with pytest.raises(ValueError):
        d.intervalo_wilson(6, 5)


def test_recall_blocagem_com_wilson_mantem_o_recall_e_acrescenta_o_intervalo():
    import pandas as pd

    recall = pd.DataFrame({"metodo": ["tfidf"], "k": [20], "n_positivos": [81], "n_acertos": [76]})
    saida = d.recall_blocagem_com_wilson(recall)
    assert saida["recall"].iloc[0] == pytest.approx(76 / 81)
    assert saida["wilson_baixo"].iloc[0] < saida["recall"].iloc[0] < saida["wilson_alto"].iloc[0]
