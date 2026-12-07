"""
test_unitario_lote_sintetico_conferencia2.py — Camada 1: 2ª conferência cega do lote final (Q3).

Planilha de 40 itens (36 gerados estratificados por fonte, 6/6/6 do piloto e 9/9 de B2′/B1′, com
pelo menos 8 abaixo de `sim_tok` 0,20, e 4 controles reais do hold-out), sem pista da fonte; e a
regra Q3: sessão inválida com menos de 3/4 controles certos, reprovação com mais de 3 `n` em
`mesmo_sku` ou mais de 4 em `plausivel`, e exclusão da fonte com 2 ou mais `n`. Textos inventados.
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


lt = _load("lote_sintetico_pxp.py")
FONTES = {"braco1": 6, "braco2": 6, "braco3": 6, "b2p": 9, "b1p": 9}
CFG = {
    "seed": 20261201,
    "conferencia2": {
        "por_fonte": FONTES,
        "controles": 4,
        "minimo_abaixo_de_0_20": 8,
        "mesmo_sku_n_maximo": 3,
        "plausivel_n_maximo": 4,
        "fonte_mesmo_sku_n_exclusao": 2,
        "controles_s_minimo": 3,
    },
}


def _final(n_por_fonte: int = 20, abs_por_fonte: int = 2) -> pd.DataFrame:
    linhas = []
    for fonte in FONTES:
        for k in range(n_por_fonte):
            linhas.append(
                {
                    "fonte": fonte,
                    "item": f"{fonte}_{k:03d}",
                    "descricao_a": f"Produto {fonte} Kappa{k} 200g",
                    "descricao_b": f"PROD KAPPA{k} 200G",
                    "sim_tok": 0.15 if k < abs_por_fonte else 0.5,
                    "faixa": "A",
                    "descarte": None,
                }
            )
    return pd.DataFrame(linhas)


def _holdout() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_par": [f"h{i:02d}" for i in range(12)],
            "descricao_a": [f"Real Holdout Zeta{i} 1L" for i in range(12)],
            "descricao_b": [f"REAL ZETA{i} 1L" for i in range(12)],
            "faixa": ["D" if i < 2 else "B" for i in range(12)],
        }
    )


def _planilha(excluir=()):
    return lt.montar_planilha_conferencia2(_final(), _holdout(), CFG, excluir_controles=excluir)


def test_composicao_6_6_6_9_9_mais_4_controles():
    planilha, chave = _planilha()
    assert len(planilha) == len(chave) == 40
    assert chave["fonte"].value_counts().to_dict() == {**FONTES, "controle": 4}
    controles = chave[chave["fonte"] == "controle"]["id"]
    assert set(controles) <= {f"h{i:02d}" for i in range(2, 12)}  # nunca a faixa D


def test_pelo_menos_8_abaixo_de_0_20():
    _, chave = _planilha()
    gerados = chave[chave["fonte"] != "controle"]
    assert (gerados["sim_tok"] < 0.20).sum() >= 8


def test_controles_da_1a_conferencia_nao_se_repetem():
    _, chave = _planilha(excluir=["h02", "h03", "h04", "h05"])
    controles = set(chave[chave["fonte"] == "controle"]["id"])
    assert not controles & {"h02", "h03", "h04", "h05"}


def test_planilha_sem_pista_da_fonte():
    planilha, _ = _planilha()
    assert list(planilha.columns) == [
        "item",
        "produto_1",
        "produto_2",
        "mesmo_sku",
        "plausivel",
        "observacao",
    ]
    assert planilha["item"].tolist() == list(range(1, 41))
    assert (planilha[["mesmo_sku", "plausivel", "observacao"]] == "").all().all()


def test_planilha_estavel_pela_seed():
    a, ca = _planilha()
    b, cb = _planilha()
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(ca, cb)


def test_fonte_com_menos_itens_que_a_cota_aborta():
    final = _final()
    final = final[~((final["fonte"] == "b1p") & (final["item"] > "b1p_004"))]
    with pytest.raises(ValueError, match="b1p"):
        lt.montar_planilha_conferencia2(final, _holdout(), CFG)


def test_poucos_itens_abaixo_de_0_20_aborta():
    with pytest.raises(ValueError, match="0,20"):
        lt.montar_planilha_conferencia2(_final(abs_por_fonte=1), _holdout(), CFG)


# ── apuração e regra Q3 ────────────────────────────────────────────────────────────────────────
def _respondida(n_por_fonte=None, plaus_n=0, controles_s=4, em_branco=0):
    planilha, chave = _planilha()
    planilha["mesmo_sku"] = "s"
    planilha["plausivel"] = "s"
    junto = planilha.merge(chave, on="item")
    for fonte, k in (n_por_fonte or {}).items():
        itens = junto[junto["fonte"] == fonte]["item"].tolist()[:k]
        planilha.loc[planilha["item"].isin(itens), "mesmo_sku"] = "n"
    gerados = junto[junto["fonte"] != "controle"]["item"].tolist()
    planilha.loc[planilha["item"].isin(gerados[-plaus_n:] if plaus_n else []), "plausivel"] = "n"
    controles = junto[junto["fonte"] == "controle"]["item"].tolist()
    planilha.loc[planilha["item"].isin(controles[controles_s:]), "mesmo_sku"] = "n"
    if em_branco:
        planilha.loc[planilha["item"].isin(gerados[:em_branco]), "mesmo_sku"] = ""
    return planilha, chave


def test_q3_aprovado_sem_exclusao():
    d = lt.decidir_q3(*_respondida(), CFG)
    assert d["status"] == "aprovado" and d["fontes_excluidas"] == []
    assert d["mesmo_sku_n"] == 0


def test_q3_fonte_com_2_n_sai_inteira_mas_o_lote_passa():
    d = lt.decidir_q3(*_respondida({"b2p": 2, "braco1": 1}), CFG)
    assert d["status"] == "aprovado"
    assert d["fontes_excluidas"] == ["b2p"]
    assert d["mesmo_sku_n"] == 3


def test_q3_reprova_com_mais_de_3_n():
    d = lt.decidir_q3(*_respondida({"b2p": 1, "braco1": 1, "braco2": 1, "b1p": 1}), CFG)
    assert d["status"] == "reprovado"


def test_q3_reprova_com_mais_de_4_nao_plausiveis():
    d = lt.decidir_q3(*_respondida(plaus_n=5), CFG)
    assert d["status"] == "reprovado"


def test_q3_sessao_invalida_com_menos_de_3_controles():
    d = lt.decidir_q3(*_respondida(controles_s=2), CFG)
    assert d["status"] == "sessao_invalida"


def test_q3_incompleta_com_item_gerado_em_branco():
    d = lt.decidir_q3(*_respondida(em_branco=1), CFG)
    assert d["status"] == "incompleta"
