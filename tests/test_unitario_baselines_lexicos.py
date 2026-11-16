"""
test_unitario_baselines_lexicos.py — Camada 1: pontuadores lexicais produto × produto (T9a).

Os quatro baselines clássicos (spec 002, RF1) transformam um par em um score; o limiar vem da
validação. Golden calculado no papel, com descrições inventadas (nada da ALTA nem da TAIL). Os
tokens são os da blocagem (`tokenizar(normalizar=True)`), então a comparação é tolerante a caixa e
acento. Lógica pura, sem I/O de disco.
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


b = _load("04_baselines.py")


def _pares(*duplas: tuple[str, str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_par": [f"p{i}" for i in range(len(duplas))],
            "descricao_a": [a for a, _ in duplas],
            "descricao_b": [c for _, c in duplas],
        }
    )


def _um(funcao, a: str, c: str, *args) -> float:
    return float(funcao(_pares((a, c)), *args)[0])


# ── Jaccard ──────────────────────────────────────────────────────────────────────────────────────


def test_jaccard_identico_disjunto_e_parcial_a_mao():
    r = b.pontuar_jaccard(
        _pares(
            ("ARROZ BRANCO TIPO UM", "ARROZ BRANCO TIPO UM"),
            ("ARROZ BRANCO TIPO UM", "ARROZ INTEGRAL TIPO UM"),  # 3 em comum, 5 no total
            ("ARROZ BRANCO", "FEIJAO PRETO"),
        )
    )
    assert r.tolist() == pytest.approx([1.0, 3 / 5, 0.0])


def test_jaccard_ignora_caixa_acento_e_repeticao():
    assert _um(b.pontuar_jaccard, "arroz brânco", "ARROZ BRANCO") == 1.0
    assert _um(b.pontuar_jaccard, "A A B", "A B") == 1.0  # conjuntos, não sacolas


def test_jaccard_e_simetrico_e_nao_depende_da_ordem_das_linhas():
    ida = _pares(("ARROZ BRANCO TIPO UM", "ARROZ TIPO DOIS"), ("OLEO SOJA", "OLEO MILHO"))
    volta = ida.rename(columns={"descricao_a": "descricao_b", "descricao_b": "descricao_a"})
    assert b.pontuar_jaccard(ida).tolist() == pytest.approx(b.pontuar_jaccard(volta).tolist())
    assert b.pontuar_jaccard(ida.iloc[::-1]).tolist() == pytest.approx(
        b.pontuar_jaccard(ida).tolist()[::-1]
    )


def test_jaccard_sem_tokens_falha_alto():
    with pytest.raises(ValueError):
        b.pontuar_jaccard(_pares(("", "ARROZ")))
    with pytest.raises(ValueError):
        b.pontuar_jaccard(_pares((" ", "---")))


# ── Levenshtein ──────────────────────────────────────────────────────────────────────────────────


def test_levenshtein_a_mao():
    assert _um(b.pontuar_levenshtein, "KITTEN", "SITTING") == pytest.approx(1 - 3 / 7)
    assert _um(b.pontuar_levenshtein, "ABC", "ABD") == pytest.approx(2 / 3)
    assert _um(b.pontuar_levenshtein, "ARROZ", "ARROZ") == 1.0
    assert _um(b.pontuar_levenshtein, "ABC", "XYZ") == 0.0


def test_levenshtein_ignora_caixa_e_acento_e_e_simetrico():
    assert _um(b.pontuar_levenshtein, "açúcar", "ACUCAR") == 1.0
    assert _um(b.pontuar_levenshtein, "KITTEN", "SITTING") == pytest.approx(
        _um(b.pontuar_levenshtein, "SITTING", "KITTEN")
    )


def test_levenshtein_texto_vazio_falha_alto():
    with pytest.raises(ValueError):
        b.pontuar_levenshtein(_pares(("", "ARROZ")))


# ── TF-IDF ───────────────────────────────────────────────────────────────────────────────────────


def test_tfidf_a_mao_com_idf_suavizado_e_norma_l2():
    # corpus ["A B", "A C"]: idf(A) = 1; idf(B) = idf(C) = 1 + ln(3/2).
    # cos("A B", "A C") = 1 * 1 / (1 + idf(B)^2).
    idf_b = 1 + math.log(1.5)
    esperado = 1 / (1 + idf_b**2)
    assert _um(b.pontuar_tfidf, "A B", "A C", ["A B", "A C"]) == pytest.approx(esperado)


CORPUS = [
    "ARROZ BRANCO TIPO UM",
    "ARROZ INTEGRAL TIPO UM",
    "FEIJAO CARIOCA TIPO UM",
    "OLEO DE SOJA",
]


def test_tfidf_identico_vale_um_e_disjunto_vale_zero():
    r = b.pontuar_tfidf(
        _pares(("ARROZ BRANCO", "ARROZ BRANCO"), ("ARROZ BRANCO", "OLEO DE SOJA")), CORPUS
    )
    assert r.tolist() == pytest.approx([1.0, 0.0])


def test_tfidf_ordena_por_semelhanca_lexical():
    mesmo_arroz = _um(b.pontuar_tfidf, "ARROZ BRANCO TIPO UM", "ARROZ INTEGRAL TIPO UM", CORPUS)
    outro_produto = _um(b.pontuar_tfidf, "ARROZ BRANCO TIPO UM", "FEIJAO CARIOCA TIPO UM", CORPUS)
    assert mesmo_arroz > outro_produto > 0.0


def test_tfidf_so_com_tokens_fora_do_vocabulario_da_zero_e_nao_nan():
    assert _um(b.pontuar_tfidf, "XYZ", "WWW", CORPUS) == 0.0


def test_tfidf_e_simetrico_e_nao_depende_da_ordem_das_linhas():
    ida = _pares(("ARROZ BRANCO", "ARROZ INTEGRAL"), ("OLEO DE SOJA", "FEIJAO CARIOCA"))
    volta = ida.rename(columns={"descricao_a": "descricao_b", "descricao_b": "descricao_a"})
    assert b.pontuar_tfidf(ida, CORPUS).tolist() == pytest.approx(
        b.pontuar_tfidf(volta, CORPUS).tolist()
    )
    assert b.pontuar_tfidf(ida.iloc[::-1], CORPUS).tolist() == pytest.approx(
        b.pontuar_tfidf(ida, CORPUS).tolist()[::-1]
    )


def test_tfidf_com_corpus_vazio_falha_alto():
    with pytest.raises(ValueError):
        b.pontuar_tfidf(_pares(("A", "B")), [])


# ── BM25 ─────────────────────────────────────────────────────────────────────────────────────────

CORPUS_BM25 = ["A B", "C D", "E F"]  # N = 3, tamanho médio 2, df = 1 em cada termo


def test_bm25_a_mao_media_das_duas_direcoes():
    # idf = ln((3 - 1 + 0,5) / (1 + 0,5)); k1 = 1,5; b = 0,75; avgdl = 2.
    idf = math.log(2.5 / 1.5)
    q_a_doc_ab = idf * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 2 / 2))  # consulta "A" no doc "A B"
    q_ab_doc_a = idf * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 1 / 2))  # consulta "A B" no doc "A"
    esperado = (q_a_doc_ab + q_ab_doc_a) / 2
    assert _um(b.pontuar_bm25, "A", "A B", CORPUS_BM25) == pytest.approx(esperado)


def test_bm25_e_simetrico_por_construcao():
    ida = _um(b.pontuar_bm25, "A", "A B", CORPUS_BM25)
    volta = _um(b.pontuar_bm25, "A B", "A", CORPUS_BM25)
    assert ida == pytest.approx(volta)


def test_bm25_disjunto_e_termo_fora_do_corpus_dao_zero():
    assert _um(b.pontuar_bm25, "A B", "C D", CORPUS_BM25) == 0.0
    assert _um(b.pontuar_bm25, "XYZ", "XYZ", CORPUS_BM25) == 0.0


def test_bm25_ordena_por_semelhanca_lexical():
    identico = _um(b.pontuar_bm25, "A B", "A B", CORPUS_BM25)
    parcial = _um(b.pontuar_bm25, "A B", "A", CORPUS_BM25)
    assert identico > parcial > 0.0


def test_bm25_nao_depende_da_ordem_das_linhas():
    pares = _pares(("A B", "A"), ("C D", "C D"), ("E", "F"))
    esperado = b.pontuar_bm25(pares, CORPUS_BM25).tolist()
    assert b.pontuar_bm25(pares.iloc[::-1], CORPUS_BM25).tolist() == pytest.approx(esperado[::-1])


def test_bm25_com_corpus_vazio_falha_alto():
    with pytest.raises(ValueError):
        b.pontuar_bm25(_pares(("A", "B")), [])


# ── Contrato comum e despacho ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("metodo", list(b.METODOS_LEXICOS))
def test_pontuador_devolve_um_float_finito_por_linha_na_ordem_das_linhas(metodo):
    pares = _pares(("ARROZ BRANCO", "ARROZ INTEGRAL"), ("OLEO DE SOJA", "OLEO DE SOJA"))
    r = b.pontuar_pares_lexico(metodo, pares, CORPUS)
    assert isinstance(r, np.ndarray) and r.shape == (2,) and r.dtype == float
    assert np.all(np.isfinite(r))
    assert r[1] >= r[0]  # texto idêntico nunca perde para um par diferente


def test_despacho_equivale_a_chamada_direta():
    pares = _pares(("ARROZ BRANCO", "ARROZ INTEGRAL"))
    assert b.pontuar_pares_lexico("jaccard", pares).tolist() == b.pontuar_jaccard(pares).tolist()
    assert b.pontuar_pares_lexico("tfidf", pares, CORPUS).tolist() == pytest.approx(
        b.pontuar_tfidf(pares, CORPUS).tolist()
    )


@pytest.mark.parametrize("metodo", ["tfidf", "bm25"])
def test_tfidf_e_bm25_sem_corpus_falham_alto(metodo):
    with pytest.raises(ValueError):
        b.pontuar_pares_lexico(metodo, _pares(("A", "B")))


@pytest.mark.parametrize("metodo", ["llama_zero_shot", "embeddings_genericos", "xgboost", ""])
def test_metodo_nao_lexical_falha_alto(metodo):
    with pytest.raises(ValueError):
        b.pontuar_pares_lexico(metodo, _pares(("A", "B")), CORPUS)


@pytest.mark.parametrize("coluna", ["descricao_a", "descricao_b"])
def test_coluna_faltando_falha_alto(coluna):
    with pytest.raises(ValueError):
        b.pontuar_jaccard(_pares(("A", "B")).drop(columns=coluna))


def test_sem_linhas_devolve_vetor_vazio():
    vazio = _pares(("A", "B")).iloc[:0]
    for metodo in b.METODOS_LEXICOS:
        assert b.pontuar_pares_lexico(metodo, vazio, CORPUS).shape == (0,)
