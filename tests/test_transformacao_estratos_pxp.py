"""
test_transformacao_estratos_pxp.py — Camada 2: regra de estrato dos pares produto × produto (T9b).

A regra que estratifica o teste (spec 001, RF1 "1b") passa a ser uma função única, usada também
para atribuir estrato aos pares da validação (P2 do autor, 2026-11-16): texto idêntico > tamanho
divergente com score >= mínimo > faixa do score. Em memória, com produtos inventados.
"""

import importlib.util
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


construcao = _load("03_construcao_dataset.py")

FAIXAS = [0.0, 0.5, 0.7, 0.9, 1.0]
MINIMO = 0.5


def _universo(*produtos: tuple[str, str, str]) -> pd.DataFrame:
    """(id_produto, id_texto, descricao); a loja não entra na regra de estrato."""
    return pd.DataFrame(
        [(i, t, d, "X") for i, t, d in produtos],
        columns=["id_produto", "id_texto", "descricao", "loja"],
    )


def _atribuir(pares: list[tuple[str, str, float]], universo, faixas=FAIXAS, minimo=MINIMO):
    quadro = pd.DataFrame(pares, columns=["id_a", "id_b", "score"])
    return construcao.atribuir_estratos(quadro, universo, faixas, minimo)


UNIVERSO = _universo(
    ("a1", "t1", "ARROZ MARCA X 1KG"),
    ("a2", "t2", "ARROZ MARCA X 5KG"),  # tamanho diferente de a1
    ("b1", "t3", "OLEO SOJA 900ML"),
    ("b2", "t4", "OLEO SOJA 0,9L"),  # mesmo tamanho de b1, em outra unidade
    ("c1", "t5", "SUCO UVA INTEGRAL"),
    ("c2", "t5", "SUCO UVA INTEGRAL"),  # mesmo texto normalizado (mesmo id_texto)
    ("d1", "t6", "BISCOITO RECHEADO"),
    ("d2", "t7", "BISCOITO RECHEADO MORANGO"),
)


def test_texto_identico_vence_qualquer_score():
    r = _atribuir([("c1", "c2", 0.10), ("c1", "c2", 1.0)], UNIVERSO)
    assert r.tolist() == ["texto_identico", "texto_identico"]


def test_texto_identico_vence_o_digito_divergente():
    universo = _universo(("u1", "t9", "ARROZ 1KG"), ("u2", "t9", "ARROZ 1KG"))
    assert _atribuir([("u1", "u2", 0.9)], universo).tolist() == ["texto_identico"]


def test_digito_divergente_exige_score_no_minimo_inclusive():
    r = _atribuir([("a1", "a2", 0.5), ("a1", "a2", 0.4999), ("a1", "a2", 0.95)], UNIVERSO)
    assert r.tolist() == ["digito_divergente", "[0.00, 0.50)", "digito_divergente"]


def test_unidade_equivalente_nao_e_digito_divergente():
    # 900ML = 0,9L depois de normalizar: cai na faixa do score, não no estrato de dígito.
    assert _atribuir([("b1", "b2", 0.8)], UNIVERSO).tolist() == ["[0.70, 0.90)"]


def test_faixas_com_limites_fechados_a_esquerda_e_ultimo_fechado_nos_dois_lados():
    scores = [0.0, 0.4999, 0.5, 0.6999, 0.7, 0.8999, 0.9, 1.0]
    r = _atribuir([("d1", "d2", s) for s in scores], UNIVERSO)
    assert r.tolist() == [
        "[0.00, 0.50)", "[0.00, 0.50)", "[0.50, 0.70)", "[0.50, 0.70)",
        "[0.70, 0.90)", "[0.70, 0.90)", "[0.90, 1.00]", "[0.90, 1.00]",
    ]  # fmt: skip


def test_faixas_da_config_valem_e_nao_um_conjunto_fixo():
    r = _atribuir(
        [("d1", "d2", 0.2), ("d1", "d2", 0.3), ("d1", "d2", 1.0)], UNIVERSO, [0, 0.3, 1.0]
    )
    assert r.tolist() == ["[0.00, 0.30)", "[0.30, 1.00]", "[0.30, 1.00]"]


def test_devolve_serie_alinhada_ao_indice_e_nao_altera_a_entrada():
    pares = pd.DataFrame(
        {"id_a": ["a1", "d1"], "id_b": ["a2", "d2"], "score": [0.9, 0.2]}, index=[10, 20]
    )
    antes = pares.copy()
    r = construcao.atribuir_estratos(pares, UNIVERSO, FAIXAS, MINIMO)
    assert isinstance(r, pd.Series)
    assert r.index.tolist() == [10, 20]
    pd.testing.assert_frame_equal(pares, antes)


def test_o_estrato_de_cada_par_nao_depende_da_ordem_das_linhas():
    pares = [("a1", "a2", 0.9), ("d1", "d2", 0.2), ("c1", "c2", 0.4), ("b1", "b2", 0.75)]
    direto = _atribuir(pares, UNIVERSO).tolist()
    invertido = _atribuir(pares[::-1], UNIVERSO).tolist()
    assert invertido == direto[::-1]


def test_id_fora_do_universo_falha_alto_nomeando_o_id():
    with pytest.raises(ValueError, match="zzz"):
        _atribuir([("a1", "zzz", 0.5)], UNIVERSO)


@pytest.mark.parametrize("score", [float("nan"), float("inf")])
def test_score_nao_finito_falha_alto(score):
    with pytest.raises(ValueError):
        _atribuir([("a1", "a2", score)], UNIVERSO)


def test_faixas_invalidas_falham_alto():
    with pytest.raises(ValueError):
        _atribuir([("a1", "a2", 0.5)], UNIVERSO, [0.0, 0.9, 0.5, 1.0])


def test_pares_vazios_devolvem_serie_vazia():
    r = construcao.atribuir_estratos(
        pd.DataFrame({"id_a": [], "id_b": [], "score": []}), UNIVERSO, FAIXAS, MINIMO
    )
    assert len(r) == 0
