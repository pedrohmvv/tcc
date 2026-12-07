"""
test_unitario_lote_sintetico_teto_absurdo.py — Camada 1: gate Q2 do lote final (pares com
`sim_tok` < 0,20 limitados a 15% do conjunto final; o excesso é sorteado com a seed e cortado) e
teto de volume (3.000 pares; a prioridade das fontes decide quem fica). Textos inventados.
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


def _df(n_abs: int, n_ok: int) -> pd.DataFrame:
    linhas = [{"item": f"a{i}", "fonte": "b2p", "sim_tok": 0.15} for i in range(n_abs)]
    linhas += [{"item": f"o{i}", "fonte": "b2p", "sim_tok": 0.5} for i in range(n_ok)]
    df = pd.DataFrame(linhas)
    df["descarte"] = pd.Series([None] * len(df), dtype=object)
    return df


def test_teto_absurdo_nao_corta_se_cabe():
    df = lt.aplicar_teto_absurdo(_df(15, 85), 0.20, 0.15, seed=1)
    assert df["descarte"].isna().all()


def test_teto_absurdo_corta_o_excesso_e_fica_no_limite():
    df = lt.aplicar_teto_absurdo(_df(30, 85), 0.20, 0.15, seed=1)
    vivos = df[df["descarte"].isna()]
    assert (vivos["sim_tok"] < 0.20).mean() <= 0.15 + 1e-9
    assert (vivos["sim_tok"] < 0.20).sum() == 15  # floor(0,15 x 85 / 0,85)
    assert set(df.loc[df["descarte"].notna(), "descarte"]) == {"teto_absurdo"}
    assert (df.loc[df["descarte"].notna(), "sim_tok"] < 0.20).all()


def test_teto_absurdo_estavel_pela_seed():
    a = lt.aplicar_teto_absurdo(_df(30, 85), 0.20, 0.15, seed=7)
    b = lt.aplicar_teto_absurdo(_df(30, 85), 0.20, 0.15, seed=7)
    assert a["descarte"].tolist() == b["descarte"].tolist()


def test_teto_de_volume_segue_a_prioridade():
    df = pd.DataFrame(
        {
            "item": ["x1", "y1", "x2", "y2"],
            "fonte": ["b1p", "braco2", "b1p", "braco2"],
            "sim_tok": [0.5] * 4,
        }
    )
    df["descarte"] = pd.Series([None] * 4, dtype=object)
    marcado = lt.aplicar_teto_volume(df, 3, ["braco2", "b1p"])
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "y1": None,
        "y2": None,
        "x1": None,
        "x2": "acima_do_volume",
    }


# ── P5: gravação do treino sintético (contrato de colunas, ids, ordem A/B, asserts finais) ─────
import pytest  # noqa: E402

p = lt._p()
COLUNAS = [
    "id_par", "id_a", "descricao_a", "und_val_a", "und_med_a", "id_b", "descricao_b",
    "und_val_b", "und_med_b", "tipo_par", "origem", "rotulo",
]  # fmt: skip
CFG_GRAVAR = {
    "seed": 20261201,
    "volume_maximo": 3000,
    "teto_absurdo": {"sim_tok": 0.20, "fracao_maxima": 0.15},
    "limiar_quase_duplicata": 0.9,
}
SEM_PROIBIDOS = pd.DataFrame({"texto": ["Texto Proibido Omega Teste 750ml"], "fonte": ["teste"]})


def _produtos_treino() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_produto": [f"alta{i:03d}" for i in range(40)],
            "descricao": [f"Biscoito Zumbauco Kappa{i} Pacote 200g" for i in range(40)],
            "und_val": 200.0,
            "und_med": "G",
        }
    )


def _final(n_anc: int = 20, n_ext: int = 20) -> pd.DataFrame:
    linhas = [
        {
            "fonte": "b2p" if i % 2 else "braco2",
            "item": f"anc_{i:03d}",
            "unidade": "b2p_l000",
            "id_ancora": f"alta{i:03d}",
            "descricao_a": f"Biscoito Zumbauco Kappa{i} Pacote 200g",
            "descricao_b": f"BISC ZUMB KAPPA{i} 200G",
            "sim_tok": 0.4,
        }
        for i in range(n_anc)
    ]
    linhas += [
        {
            "fonte": "b1p" if i % 2 else "braco1",
            "item": f"ext_{i:03d}",
            "unidade": "b1p_r000",
            "id_ancora": None,
            "descricao_a": f"Cafe Torrado Ypiranha Lambda{i} 500g",
            "descricao_b": f"CAFE YPIRANHA LAMBDA{i} 0,5KG",
            "sim_tok": 0.4,
        }
        for i in range(n_ext)
    ]
    df = pd.DataFrame(linhas)
    df["descarte"] = pd.Series([None] * len(df), dtype=object)
    return df


def _gravar(df, **kw):
    args = {"cfg": CFG_GRAVAR, "produtos_treino": _produtos_treino(), "proibidos": SEM_PROIBIDOS}
    args.update(kw)
    return lt.montar_treino_sintetico(df, **args)


def test_treino_sintetico_tem_o_contrato_exato():
    treino, linhagem = _gravar(_final())
    assert list(treino.columns) == COLUNAS
    assert set(treino["origem"]) == {"sintetico_gerador"}
    assert set(treino["rotulo"]) == {"match"}
    assert set(treino["tipo_par"]) == {"produto_produto"}
    assert treino["id_par"].str.startswith("sint_ger_").all() and treino["id_par"].is_unique
    assert treino["und_val_a"].dtype == float
    assert list(linhagem.columns)[:4] == ["id_par", "fonte", "unidade", "item"]
    assert len(linhagem) == len(treino) == 40


def test_lado_real_mantem_id_alta_e_lado_gerado_herda_a_unidade():
    treino, linhagem = _gravar(_final())
    junto = treino.merge(linhagem, on="id_par")
    anc = junto[junto["item"].str.startswith("anc_")]
    for _, r in anc.iterrows():
        ids = {r["id_a"], r["id_b"]}
        assert sum(i.startswith("alta") for i in ids) == 1
        assert sum(i.startswith("sint_ger_") for i in ids) == 1
        assert (r["und_val_a"], r["und_med_a"]) == (200.0, "G") == (r["und_val_b"], r["und_med_b"])
    ext = junto[junto["item"].str.startswith("ext_")]
    assert (
        ext["id_a"].str.startswith("sint_ger_").all()
        and ext["id_b"].str.startswith("sint_ger_").all()
    )
    assert set(ext["und_med_a"]) == {"G"} and set(ext["und_val_a"]) == {500.0}


def test_ids_e_ordem_estaveis_pela_seed_e_ordem_sorteada():
    a, _ = _gravar(_final())
    b, _ = _gravar(_final().iloc[::-1].reset_index(drop=True))
    pd.testing.assert_frame_equal(
        a.sort_values("id_par").reset_index(drop=True),
        b.sort_values("id_par").reset_index(drop=True),
    )
    gerado_em_a = a["id_a"].str.startswith("sint_ger_") & a["id_b"].str.startswith("alta")
    real_em_a = a["id_a"].str.startswith("alta")
    assert gerado_em_a.any() and real_em_a.any()  # a âncora cai dos dois lados


def test_vazamento_injetado_aborta():
    df = _final()
    df.loc[0, "descricao_b"] = "Texto Proibido Omega Teste 750ml"
    with pytest.raises(p.VazamentoError):
        _gravar(df)


def test_volume_acima_do_teto_aborta():
    with pytest.raises(ValueError, match="volume"):
        _gravar(_final(), cfg={**CFG_GRAVAR, "volume_maximo": 10})


def test_fracao_abaixo_de_0_20_acima_do_teto_aborta():
    df = _final()
    df.loc[:10, "sim_tok"] = 0.15
    with pytest.raises(ValueError, match="0,20"):
        _gravar(df)


def test_tamanho_divergente_aborta():
    df = _final()
    df.loc[25, "descricao_b"] = "CAFE YPIRANHA LAMBDA5 1KG"
    with pytest.raises(ValueError, match="tamanho"):
        _gravar(df)


def test_descartados_e_fontes_excluidas_ficam_fora():
    df = _final()
    df.loc[0, "descarte"] = "artefato"
    treino, linhagem = _gravar(df, fontes_excluidas=["braco1"])
    assert "anc_000" not in set(linhagem["item"])
    assert "braco1" not in set(linhagem["fonte"])
    assert len(treino) == 40 - 1 - 10
