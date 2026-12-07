"""
test_unitario_lote_sintetico_vazamento_global.py — Camada 1: filtro de vazamento sobre o conjunto
consolidado inteiro (correção aprovada pelo autor em 2026-12-01, depois que a guarda do
`gravar-treino` abortou com 2 quase-duplicatas do teste que o filtro por braço não pegou).

O cosseno TF-IDF depende do conjunto em que o vetorizador é ajustado; por isso o filtro roda sobre
TODOS os textos vivos, em cada forma de checagem (a do `gravar-treino` e a do `exportar` do 05),
até nenhum par novo ser marcado. Textos inventados.
"""

import importlib.util
import os

import pandas as pd

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lt = _load("lote_sintetico_pxp.py")
g = lt._p()._g()


def _df(linhas) -> pd.DataFrame:
    df = pd.DataFrame(linhas, columns=["fonte", "item", "descricao_a", "descricao_b"])
    df["descarte"] = pd.Series([None] * len(df), dtype=object)
    return df


def _proibidos(textos, fonte="teste") -> pd.DataFrame:
    return pd.DataFrame({"texto": list(textos), "fonte": fonte})


def _base():
    return _df(
        [
            ("b1p", "ok1", "Cafe Torrado Ypiranha Lambda 500g", "CAFE YPIRANHA LAMBDA 500G"),
            ("b1p", "vaza", "Refrigerante Zumbauco Laranja Garrafa 2L", "ZUMBAUCO LARANJA 2LT"),
            ("b2p", "ok2", "Biscoito Kappa Omicron Pacote 200g", "BISC KAPPA OMICRON 200G"),
            ("braco2", "ancora", "Detergente Limpol Neutro 500ml", "DET LIMPOL NEUTRO 500ML"),
        ]
    )


def test_texto_igual_a_proibido_marca_o_par():
    pro = _proibidos(["refrigerante zumbauco laranja garrafa 2l"])
    marcado = lt.filtrar_vazamento_global(_base(), [pro], 0.9)
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "ok1": None,
        "vaza": "vazamento_global",
        "ok2": None,
        "ancora": None,
    }


def test_qualquer_lado_conta_inclusive_a_ancora():
    pro = _proibidos(["Detergente Limpol Neutro 500ml"])
    marcado = lt.filtrar_vazamento_global(_base(), [pro], 0.9)
    assert marcado.set_index("item").at["ancora", "descarte"] == "vazamento_global"


def test_achado_so_na_segunda_forma_tambem_marca():
    forma_gravar = _proibidos(["Texto Sem Relacao Nenhuma 1kg"])
    forma_exportar = _proibidos(["CAFE YPIRANHA LAMBDA 500G"], fonte="tail")
    marcado = lt.filtrar_vazamento_global(_base(), [forma_gravar, forma_exportar], 0.9)
    assert marcado.set_index("item").at["ok1", "descarte"] == "vazamento_global"


def test_linhas_ja_descartadas_ficam_como_estavam():
    df = _base()
    df.loc[df["item"] == "vaza", "descarte"] = "artefato"
    pro = _proibidos(["Refrigerante Zumbauco Laranja Garrafa 2L"])
    marcado = lt.filtrar_vazamento_global(df, [pro], 0.9)
    assert marcado.set_index("item").at["vaza", "descarte"] == "artefato"


def test_depois_do_filtro_nenhuma_forma_acha_nada_nos_vivos():
    formas = [
        _proibidos(["Refrigerante Zumbauco Laranja Garrafa 2L", "Biscoito Kappa Omicron 200g"]),
        _proibidos(["CAFE YPIRANHA LAMBDA 500 G"], fonte="tail"),
    ]
    marcado = lt.filtrar_vazamento_global(_base(), formas, 0.9)
    vivos = marcado[marcado["descarte"].isna()]
    textos = [*vivos["descricao_a"], *vivos["descricao_b"]]
    for pro in formas:
        assert g.checar_vazamento(textos, pro, 0.9).empty


def test_nao_altera_a_entrada():
    df = _base()
    copia = df.copy()
    lt.filtrar_vazamento_global(df, [_proibidos(["Detergente Limpol Neutro 500ml"])], 0.9)
    pd.testing.assert_frame_equal(df, copia)
