"""
test_unitario_harness_congelamento.py — Camada 1: hash de conteúdo do congelamento (T7).

Congelar o harness significa que nenhuma linha dele, da config de avaliação nem dos insumos muda
sem um novo registro justificado (skill avaliacao-baselines; plano do harness, seção g). O hash de
um DataFrame precisa ser estável entre gravações do parquet, que varia por metadado (spec 001,
CA-1b-07). Lógica pura, sem I/O de disco; dados inventados.
"""

import importlib.util
import os
import re

import pandas as pd

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h = _load("harness_avaliacao.py")


def _df() -> pd.DataFrame:
    return pd.DataFrame(
        {"id_par": ["a", "b", "c"], "score": [0.1, 0.25, 0.9], "rotulo": ["x", "y", "x"]}
    )


def test_hash_e_sha256_hexadecimal_e_deterministico():
    assert re.fullmatch(r"[0-9a-f]{64}", h.hash_dataframe(_df()))
    assert h.hash_dataframe(_df()) == h.hash_dataframe(_df())


def test_mudar_uma_celula_muda_o_hash():
    outro = _df()
    outro.loc[1, "score"] = 0.26
    assert h.hash_dataframe(outro) != h.hash_dataframe(_df())


def test_mudar_a_ordem_das_colunas_ou_o_nome_muda_o_hash():
    base = h.hash_dataframe(_df())
    assert h.hash_dataframe(_df()[["score", "id_par", "rotulo"]]) != base
    assert h.hash_dataframe(_df().rename(columns={"score": "escore"})) != base


def test_mudar_a_ordem_das_linhas_muda_o_hash():
    assert h.hash_dataframe(_df().iloc[::-1].reset_index(drop=True)) != h.hash_dataframe(_df())


def test_o_indice_nao_entra_no_hash():
    assert h.hash_dataframe(_df().set_axis([10, 20, 30])) == h.hash_dataframe(_df())


def test_string_e_object_com_o_mesmo_texto_dao_o_mesmo_hash():
    como_string = _df().astype({"id_par": "string", "rotulo": "string"})
    assert h.hash_dataframe(como_string) == h.hash_dataframe(_df())


def test_float_sem_perda_de_precisao_entra_no_hash():
    a = pd.DataFrame({"v": [0.1 + 0.2]})  # 0.30000000000000004
    b = pd.DataFrame({"v": [0.3]})
    assert h.hash_dataframe(a) != h.hash_dataframe(b)


def test_ausente_difere_de_texto_vazio():
    a = pd.DataFrame({"t": ["x", None]})
    b = pd.DataFrame({"t": ["x", ""]})
    assert h.hash_dataframe(a) != h.hash_dataframe(b)
