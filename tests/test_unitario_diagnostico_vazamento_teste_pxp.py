"""Testes do diagnóstico de vazamento lexical do teste (D6): sem I/O de disco."""

import importlib.util
import os

import numpy as np
import pandas as pd
import pytest

_RAIZ = os.path.join(os.path.dirname(__file__), "..")


def _carregar():
    caminho = os.path.join(_RAIZ, "scripts", "diagnostico_vazamento_teste_pxp.py")
    spec = importlib.util.spec_from_file_location("diag_vazamento", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


diag = _carregar()
CFG = {"seed": 42, "limiar_principal": 0.9, "limiares": [0.9, 0.7]}


def _tok(texto: str) -> list[str]:
    return texto.upper().split()


def _par(i: str, a: str, b: str, rotulo: str) -> dict:
    return {"id_par": i, "descricao_a": a, "descricao_b": b, "rotulo": rotulo}


def _montar():
    sinteticos = pd.DataFrame(
        [_par("s1", "LEITE PIRACANINHA 1L", "LEITE PIRACANINHA 1 L", "match")]
    )
    real = pd.DataFrame([_par("t1", "ARROZ TIO JOAO 5KG", "ARROZ TIO JOAO 1KG", "nao_match")])
    treino = pd.concat([real, sinteticos], ignore_index=True)  # os sintéticos são parte do treino
    teste = pd.DataFrame(
        [
            _par("p1", "ARROZ TIO JOAO 5KG", "FEIJAO CAMIL 1KG", "match"),  # lado idêntico
            _par("p2", "LEITE PIRACANINHA 1L", "LEITE PIRACANINHA INTEGRAL", "match"),
            _par("p3", "SABAO OMO 1KG", "SABAO OMO LIQUIDO", "match"),  # nada em comum com o treino
        ]
    )
    pred = pd.DataFrame(
        {
            "id_par": ["p1", "p2", "p3"],
            "tem_predicao": [True, True, True],
            "predicao": [True, False, False],
        }
    )
    return teste, pred, treino, sinteticos


def test_maxima_similaridade_texto_identico_vale_um() -> None:
    from sklearn.feature_extraction.text import TfidfVectorizer

    v = TfidfVectorizer(analyzer=_tok).fit(["ARROZ TIO JOAO", "FEIJAO CAMIL"])
    s = diag.maxima_similaridade(["ARROZ TIO JOAO", "SABAO OMO"], ["ARROZ TIO JOAO"], v)
    assert s[0] == pytest.approx(1.0)
    assert s[1] == 0.0  # sem token em comum com o vocabulário do treino


def test_diagnosticar_conta_pares_com_lado_acima_e_separa_o_desempenho() -> None:
    teste, pred, treino, sint = _montar()
    resumo, desemp, pares = diag.diagnosticar(teste, pred, treino, sint, CFG, tokenizador=_tok)
    r = resumo[resumo["limiar"] == 0.9].iloc[0]
    # p1 (arroz) e p2 (leite, igual ao sintético do treino) têm um lado idêntico; p3 não
    assert r["n_pares_lado_acima"] == 2
    assert r["fracao_pares_lado_acima"] == pytest.approx(2 / 3)
    # sintético s1 coincide com uma descrição do teste: cosseno 1,0
    assert r["n_sinteticas_acima_do_teste"] >= 1
    acima = desemp[desemp["grupo"] == "lado_acima_0.9"].iloc[0]
    demais = desemp[desemp["grupo"] == "demais_0.9"].iloc[0]
    assert (acima["n"], acima["tp"], acima["fn"], acima["n_erros"]) == (2, 1, 1, 1)
    assert (demais["n"], demais["fn"], demais["n_erros"]) == (1, 1, 1)
    assert pares.set_index("id_par").loc["p3", "erro"]


def test_so_o_treino_define_o_vocabulario() -> None:
    """Descrição só do teste não pode puxar o IDF: sem token do treino, a similaridade é 0."""
    teste, pred, treino, sint = _montar()
    treino = treino.iloc[:1]  # sem o sintético de leite, os tokens de p2 saem do vocabulário
    _, _, pares = diag.diagnosticar(teste, pred, treino, sint, CFG, tokenizador=_tok)
    assert pares.set_index("id_par").loc["p2", "sim_max_par"] == 0.0


def test_sem_predicao_levanta() -> None:
    teste, pred, treino, sint = _montar()
    pred.loc[0, "tem_predicao"] = False
    with pytest.raises(ValueError):
        diag.diagnosticar(teste, pred, treino, sint, CFG, tokenizador=_tok)


def test_desempenho_razao_sem_denominador_e_nan() -> None:
    r = diag.desempenho("g", np.array([False, False]), np.array([False, False]))
    assert np.isnan(r["precisao"]) and np.isnan(r["f1"]) and r["acuracia"] == 1.0


def test_sinteticos_proximos_identifica_o_par_do_teste_e_se_o_modelo_acertou() -> None:
    teste, pred, treino, sint = _montar()
    r = diag.sinteticos_proximos_do_teste(teste, pred, treino, sint, CFG, tokenizador=_tok)
    # o sintético de leite coincide com o lado de p2 (match; o modelo previu não-match: erro)
    p2 = r[r["id_par_teste"] == "p2"]
    assert len(p2) >= 1 and not p2["modelo_acertou"].any()
    # o outro lado do sintético não chega ao limiar contra o outro lado do par do teste
    assert (p2["sim_outro_lado"] < 0.9).all()
    assert not p2["mesmo_par"].any()
