"""
test_transformacao_validacao_ponderada.py — Camada 2: validação dentro da blocagem, ponderada (T9b).

Decisão P2 do autor (2026-11-16): o limiar só vem da validação restrita aos pares dentro da
blocagem congelada (TF-IDF, k=20, entre lojas) e reponderada pela população de cada estrato
(dado de desenho, sem rótulo). Em memória, com produtos e pares inventados.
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


b = _load("04_baselines.py")

FAIXAS = [0.0, 0.5, 0.7, 0.9, 1.0]
MINIMO = 0.5

UNIVERSO = pd.DataFrame(
    [(f"p{i}", f"t{i}", f"PRODUTO {chr(64 + i)}", "X" if i % 2 else "Y") for i in range(1, 13)],
    columns=["id_produto", "id_texto", "descricao", "loja"],
)
# Top-k: 6 pares únicos. N_h: [0.90,1.00] = 1; [0.70,0.90) = 2; [0.00,0.50) = 3.
CANDIDATOS = pd.DataFrame(
    [
        ("p1", "p2", 0.90),
        ("p3", "p4", 0.80),
        ("p5", "p6", 0.80),
        ("p7", "p8", 0.30),
        ("p10", "p9", 0.20),  # "p10" < "p9" na ordem de strings
        ("p11", "p12", 0.10),
    ],
    columns=["id_a", "id_b", "score"],
)


def _validacao(*linhas: tuple[str, str, str]) -> pd.DataFrame:
    return pd.DataFrame(
        [(f"v{i}", a, c, r) for i, (a, c, r) in enumerate(linhas)],
        columns=["id_par", "id_a", "id_b", "rotulo"],
    )


VALIDACAO = _validacao(
    ("p1", "p2", "match"),  # dentro, [0.90, 1.00]
    ("p3", "p4", "match"),  # dentro, [0.70, 0.90)
    ("p5", "p6", "nao_match"),  # dentro, [0.70, 0.90)
    ("p7", "p8", "nao_match"),  # dentro, [0.00, 0.50)
    ("p9", "p10", "nao_match"),  # dentro, [0.00, 0.50)
    ("p2", "p9", "nao_match"),  # fora da blocagem
    ("p1", "p11", "match"),  # fora da blocagem
)


def _montar(validacao=VALIDACAO, candidatos=CANDIDATOS):
    return b.montar_validacao_ponderada(validacao, candidatos, UNIVERSO, FAIXAS, MINIMO)


def test_so_os_pares_dentro_da_blocagem_ficam_com_as_colunas_do_contrato():
    v = _montar()
    assert list(v.pares.columns) == b.COLUNAS_VALIDACAO_PONDERADA
    assert sorted(v.pares["id_par"]) == ["v0", "v1", "v2", "v3", "v4"]
    assert v.pares["y_true"].dtype == bool


def test_fora_da_blocagem_e_contado_a_parte_com_os_match_perdidos():
    v = _montar()
    assert v.n_fora_da_blocagem == 2
    assert v.n_match_fora_da_blocagem == 1


def test_estrato_e_score_vem_dos_candidatos_nao_da_validacao():
    v = _montar().pares.set_index("id_par")
    assert v.loc["v0", "estrato"] == "[0.90, 1.00]"
    assert v.loc["v1", "estrato"] == "[0.70, 0.90)"
    assert v.loc["v3", "estrato"] == "[0.00, 0.50)"
    assert v.loc["v0", "score_tfidf"] == pytest.approx(0.90)
    assert v.loc["v4", "score_tfidf"] == pytest.approx(0.20)


def test_populacao_e_a_contagem_de_pares_unicos_do_topk_por_estrato():
    v = _montar()
    assert v.populacao == {"[0.90, 1.00]": 1.0, "[0.70, 0.90)": 2.0, "[0.00, 0.50)": 3.0}


def test_peso_e_n_h_sobre_n_da_validacao_no_estrato():
    # [0.00, 0.50): N = 3 e 2 pares na validação -> 1,5. [0.70, 0.90): 2 / 2 = 1. [0.90, 1.00]: 1.
    pesos = _montar().pares.set_index("id_par")["peso"]
    assert pesos.to_dict() == pytest.approx({"v0": 1.0, "v1": 1.0, "v2": 1.0, "v3": 1.5, "v4": 1.5})


def test_os_pesos_somam_a_populacao_dos_estratos_presentes():
    v = _montar()
    assert v.pares["peso"].sum() == pytest.approx(sum(v.populacao.values()))


def test_os_pesos_e_o_estrato_nao_dependem_do_rotulo():
    invertida = VALIDACAO.assign(
        rotulo=VALIDACAO["rotulo"].map({"match": "nao_match", "nao_match": "match"})
    )
    a = _montar().pares.set_index("id_par")
    c = _montar(invertida).pares.set_index("id_par")
    assert (a["estrato"] == c["estrato"]).all()
    assert (a["peso"] == c["peso"]).all()
    assert (a["y_true"] != c["y_true"]).all()


def test_par_da_validacao_com_ids_invertidos_ainda_casa_com_o_candidato():
    invertida = _validacao(("p4", "p3", "match"))
    assert _montar(invertida).pares["id_par"].tolist() == ["v0"]


def test_estrato_da_populacao_sem_par_na_validacao_e_listado_e_fica_fora_dos_pesos():
    so_alto = _validacao(("p1", "p2", "match"), ("p3", "p4", "nao_match"))
    v = _montar(so_alto)
    assert v.estratos_sem_par == ["[0.00, 0.50)"]
    assert v.pares["peso"].sum() == pytest.approx(1.0 + 2.0)


def test_sem_nenhum_par_dentro_da_blocagem_falha_alto():
    with pytest.raises(ValueError, match="blocagem"):
        _montar(_validacao(("p2", "p9", "match")))


def test_rotulo_nao_binario_falha_alto():
    with pytest.raises(ValueError, match="rotulo"):
        _montar(_validacao(("p1", "p2", "incerto")))


def test_par_duplicado_na_validacao_mesmo_com_ids_invertidos_falha_alto():
    with pytest.raises(ValueError, match="duplicado"):
        _montar(_validacao(("p3", "p4", "match"), ("p4", "p3", "match")))


def test_candidatos_duplicados_ou_fora_da_ordem_falham_alto():
    with pytest.raises(ValueError, match="duplicado"):
        _montar(candidatos=pd.concat([CANDIDATOS, CANDIDATOS.iloc[[0]]], ignore_index=True))
    fora_da_ordem = CANDIDATOS.assign(id_a=CANDIDATOS["id_b"], id_b=CANDIDATOS["id_a"])
    with pytest.raises(ValueError, match="id_a"):
        _montar(candidatos=fora_da_ordem)


def test_nao_altera_as_entradas():
    validacao, candidatos = VALIDACAO.copy(), CANDIDATOS.copy()
    _montar(validacao, candidatos)
    pd.testing.assert_frame_equal(validacao, VALIDACAO)
    pd.testing.assert_frame_equal(candidatos, CANDIDATOS)


# ── Resumo por estrato (a tabela que o autor precisa ver antes de ler qualquer resultado) ───────


def test_resumo_por_estrato_traz_populacao_n_match_e_peso_por_par():
    r = b.resumir_validacao_por_estrato(_montar()).set_index("estrato")
    assert list(b.resumir_validacao_por_estrato(_montar()).columns) == [
        "estrato", "populacao", "n_validacao", "n_match_validacao", "peso_por_par",
    ]  # fmt: skip
    baixo = r.loc["[0.00, 0.50)"]
    assert (baixo["populacao"], baixo["n_validacao"], baixo["n_match_validacao"]) == (3, 2, 0)
    assert baixo["peso_por_par"] == pytest.approx(1.5)
    assert r.loc["[0.70, 0.90)", "n_match_validacao"] == 1


def test_resumo_inclui_o_estrato_sem_par_com_peso_indefinido():
    v = _montar(_validacao(("p1", "p2", "match"), ("p3", "p4", "nao_match")))
    r = b.resumir_validacao_por_estrato(v).set_index("estrato")
    assert r.loc["[0.00, 0.50)", "n_validacao"] == 0
    assert pd.isna(r.loc["[0.00, 0.50)", "peso_por_par"])
