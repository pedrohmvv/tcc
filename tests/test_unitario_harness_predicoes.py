"""
test_unitario_harness_predicoes.py — Camada 1: contrato do arquivo de predições (T6).

Uma tabela por método × fatia × conjunto. O arquivo nunca carrega rótulo nem colunas do matcher ALTA
(ADR-0010/0011) e o conjunto de ids tem de ser idêntico ao conjunto avaliado, sem faltas, extras ou
duplicatas. Lógica pura, sem I/O de disco; ids e scores inventados.
"""

import importlib.util
import os
from pathlib import Path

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

IDS = ["a1", "a2", "a3", "a4"]
SCORES = [0.9, 0.5, 0.4, 0.1]


def _pred(
    ids=IDS, scores=SCORES, limiar=0.5, metodo="tfidf", conjunto="teste", fatia="produto_produto"
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_par": ids,
            "fatia": fatia,
            "conjunto": conjunto,
            "metodo": metodo,
            "score": scores,
            "tem_predicao": True,
            "limiar": limiar,
            "predicao": [s >= limiar for s in scores],
            "hash_config": "abc123",
        }
    )


def _invalida(df: pd.DataFrame, ids=IDS) -> None:
    with pytest.raises(ValueError):
        h.validar_predicoes(df, ids)


def test_predicao_valida_passa_e_nao_devolve_nada():
    assert h.validar_predicoes(_pred(), IDS) is None


def test_score_igual_ao_limiar_conta_como_positivo():
    # a2 tem score 0,5 = limiar: predicao True (>=), como em _pred.
    assert bool(_pred().loc[1, "predicao"]) is True
    h.validar_predicoes(_pred(), IDS)


def test_ordem_das_linhas_nao_importa():
    h.validar_predicoes(_pred().iloc[::-1], IDS)


@pytest.mark.parametrize("coluna", ["rotulo", "codg_item", "desc_ref", "match_score", "extra"])
def test_coluna_extra_ou_proibida_falha_alto(coluna):
    df = _pred()
    df[coluna] = 1
    with pytest.raises(ValueError, match=coluna):
        h.validar_predicoes(df, IDS)


@pytest.mark.parametrize("coluna", list(h.COLUNAS_PREDICAO))
def test_coluna_faltando_falha_alto(coluna):
    _invalida(_pred().drop(columns=coluna))


def test_ids_faltando_extras_ou_duplicados_falham_alto():
    _invalida(_pred().iloc[:3])  # falta a4
    _invalida(_pred(), ids=IDS[:3])  # a4 sobrando
    _invalida(pd.concat([_pred(), _pred().iloc[[0]]], ignore_index=True))  # a1 duplicado


@pytest.mark.parametrize(
    ("coluna", "valor"),
    [("fatia", "outra"), ("conjunto", "treino"), ("metodo", "xgboost")],
)
def test_valor_fora_do_vocabulario_fechado_falha_alto(coluna, valor):
    df = _pred()
    df[coluna] = valor
    _invalida(df)


@pytest.mark.parametrize("coluna", ["fatia", "conjunto", "metodo", "hash_config"])
def test_arquivo_com_dois_valores_na_mesma_coluna_falha_alto(coluna):
    df = _pred()
    df.loc[0, coluna] = "produto_canonico" if coluna == "fatia" else "teste_pxd"
    if coluna == "metodo":
        df.loc[0, coluna] = "bm25"
    if coluna == "hash_config":
        df.loc[0, coluna] = "outro"
    _invalida(df)


def test_hash_config_vazio_falha_alto():
    df = _pred()
    df["hash_config"] = ""
    _invalida(df)


def test_score_nan_so_vale_sem_predicao():
    df = _pred()
    df.loc[0, "score"] = float("nan")
    _invalida(df)  # tem_predicao=True com score NaN
    df.loc[0, "tem_predicao"] = False
    df.loc[0, "predicao"] = False
    h.validar_predicoes(df, IDS)  # cobertura do ALTA atual: sem predição conta como falha à parte
    df.loc[0, "predicao"] = True
    _invalida(df)  # sem predição não pode prever positivo


def test_score_infinito_falha_alto():
    df = _pred()
    df.loc[0, "score"] = float("inf")
    _invalida(df)


def test_limiar_nao_uniforme_ou_nan_falha_alto():
    df = _pred()
    df.loc[0, "limiar"] = 0.6
    _invalida(df)
    df = _pred()
    df["limiar"] = float("nan")
    _invalida(df)


def test_predicao_inconsistente_com_score_e_limiar_falha_alto():
    df = _pred()
    df.loc[0, "predicao"] = False  # score 0,9 >= 0,5
    _invalida(df)


@pytest.mark.parametrize("coluna", ["tem_predicao", "predicao"])
def test_coluna_booleana_com_outro_tipo_falha_alto(coluna):
    df = _pred()
    df[coluna] = df[coluna].map({True: "sim", False: "nao"})
    _invalida(df)


def test_caminho_segue_a_convencao_do_nome():
    caminho = h.caminho_predicoes(Path("resultados/predicoes"), "produto_produto", "teste", "bm25")
    assert caminho == Path("resultados/predicoes/produto_produto_teste_bm25.parquet")


@pytest.mark.parametrize(
    "args",
    [
        ("../x", "teste", "bm25"),
        ("produto_produto", "treino", "bm25"),
        ("produto_produto", "teste", "a/b"),
    ],
)
def test_caminho_com_nome_invalido_falha_alto(args):
    with pytest.raises(ValueError):
        h.caminho_predicoes(Path("resultados/predicoes"), *args)
