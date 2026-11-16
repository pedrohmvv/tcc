"""
test_unitario_harness_estratificado.py — Camada 1/2: estimador estratificado do teste p×p (T2).

Decisão P1 do autor (2026-11-16): relato por estrato como resultado principal, mais a estimativa
ponderada pós-estratificada (w_h = N_h / n_h, N_h = n_sorteados_h / prob_inclusao_h) com IC
bootstrap estratificado; o efeito é o ΔF1 ponderado com IC; sempre com e sem `autor_adjudicacao`
(ADR-0018). Golden calculado no papel; fixtures em memória no esquema de `teste_pxp.parquet` e de
`teste_pxp_resumo.csv`, com ids e rótulos inventados.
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


h = _load("harness_avaliacao.py")


# ── Fixtures no esquema de teste_pxp / teste_pxp_resumo ─────────────────────────────────────────


def _teste() -> pd.DataFrame:
    # "alto": 4 pares (2 match, 2 nao_match; 1 match adjudicado), prob 0,5.
    # "baixo": 3 pares (1 match, 2 nao_match), prob 0,1.
    return pd.DataFrame(
        {
            "id_par": ["p1", "p2", "p3", "p4", "p5", "p6", "p7"],
            "rotulo": [
                "match",
                "match",
                "nao_match",
                "nao_match",
                "match",
                "nao_match",
                "nao_match",
            ],
            "fonte_rotulo": ["autor_primeira_passada"] * 7,
            "estrato": ["alto"] * 4 + ["baixo"] * 3,
            "prob_inclusao": [0.5] * 4 + [0.1] * 3,
        }
    ).assign(
        fonte_rotulo=lambda d: d["fonte_rotulo"].where(d["id_par"] != "p2", "autor_adjudicacao")
    )


def _resumo() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "estrato": ["alto", "baixo"],
            "n_sorteados": [5, 3],  # alto: 1 `incerto` ficou fora
            "n_incerto_excluido": [1, 0],
            "n_final": [4, 3],
            "n_match": [2, 1],
            "n_nao_match": [2, 2],
            "n_autor_adjudicacao": [1, 0],
        }
    )


# N_alto = 5 / 0,5 = 10; N_baixo = 3 / 0,1 = 30.
POPULACAO = {"alto": 10.0, "baixo": 30.0}


def test_populacao_do_teste_e_n_sorteados_sobre_prob_inclusao():
    pop = h.populacao_do_teste(_teste(), _resumo())
    assert pop == pytest.approx(POPULACAO)


def test_populacao_estrato_ausente_do_resumo_falha_alto():
    with pytest.raises(ValueError):
        h.populacao_do_teste(_teste(), _resumo().iloc[:1])


def test_populacao_estrato_do_resumo_ausente_do_teste_falha_alto():
    with pytest.raises(ValueError):
        h.populacao_do_teste(_teste()[lambda d: d["estrato"] == "alto"], _resumo())


@pytest.mark.parametrize(
    ("coluna", "valor"),
    [("n_final", 5), ("n_match", 3), ("n_autor_adjudicacao", 0)],
)
def test_populacao_com_contagem_divergente_do_resumo_falha_alto(coluna, valor):
    resumo = _resumo()
    resumo.loc[0, coluna] = valor
    with pytest.raises(ValueError, match=coluna):
        h.populacao_do_teste(_teste(), resumo)


def test_populacao_com_prob_inclusao_nao_constante_no_estrato_falha_alto():
    teste = _teste()
    teste.loc[0, "prob_inclusao"] = 0.4
    with pytest.raises(ValueError, match="prob_inclusao"):
        h.populacao_do_teste(teste, _resumo())


def test_pesos_sao_n_h_da_populacao_sobre_n_h_da_amostra():
    pesos = h.pesos_pos_estratificados(_teste()["estrato"], POPULACAO)
    assert pesos.tolist() == pytest.approx([2.5] * 4 + [10.0] * 3)
    assert pesos.sum() == pytest.approx(sum(POPULACAO.values()))


def test_sem_adjudicacao_remove_so_os_adjudicados_e_os_pesos_sobem():
    sem = h.sem_adjudicacao(_teste())
    assert len(sem) == 6
    assert "p2" not in set(sem["id_par"])
    assert "autor_adjudicacao" not in set(sem["fonte_rotulo"])
    pesos = h.pesos_pos_estratificados(sem["estrato"], POPULACAO)
    assert pesos[:3].tolist() == pytest.approx([10 / 3] * 3)  # alto agora tem 3 pares
    assert pesos.sum() == pytest.approx(40.0)  # a população representada não muda


def test_sem_adjudicacao_sem_a_coluna_falha_alto():
    with pytest.raises(ValueError):
        h.sem_adjudicacao(_teste().drop(columns="fonte_rotulo"))


def test_pesos_estrato_fora_da_populacao_ou_populacao_sem_amostra_falham_alto():
    with pytest.raises(ValueError):
        h.pesos_pos_estratificados(["alto", "novo"], POPULACAO)
    with pytest.raises(ValueError):
        h.pesos_pos_estratificados(["alto", "alto"], POPULACAO)  # "baixo" sem nenhum par


def test_restringir_estratos_corta_teste_e_populacao_juntos():
    teste, pop = h.restringir_estratos(_teste(), POPULACAO, manter=["alto"])
    assert set(teste["estrato"]) == {"alto"}
    assert pop == {"alto": 10.0}
    with pytest.raises(ValueError):
        h.restringir_estratos(_teste(), POPULACAO, manter=["alto", "inexistente"])


# ── Golden à mão ─────────────────────────────────────────────────────────────────────────────────
# Populações: alto = 8 (n_h = 4, peso 2), baixo = 30 (n_h = 3, peso 10).
#   alto : verdade [1,1,0,0], predição [1,0,1,0] -> tp 1, fn 1, fp 1, tn 1
#   baixo: verdade [0,0,1],   predição [1,0,1]   -> tp 1, fn 0, fp 1, tn 1
Y_TRUE = [True, True, False, False, False, False, True]
Y_PRED = [True, False, True, False, True, False, True]
ESTRATOS = ["alto"] * 4 + ["baixo"] * 3
POP_GOLDEN = {"alto": 8.0, "baixo": 30.0}


def test_relato_por_estrato_do_golden():
    tabela = h.metricas_por_estrato(Y_TRUE, Y_PRED, ESTRATOS).set_index("estrato")
    assert list(h.metricas_por_estrato(Y_TRUE, Y_PRED, ESTRATOS).columns) == [
        "estrato", "n", "n_match", "tp", "fp", "fn", "tn",
        "precisao", "recall", "f1", "especificidade",
    ]  # fmt: skip
    alto, baixo = tabela.loc["alto"], tabela.loc["baixo"]
    assert (alto["n"], alto["n_match"], alto["tp"], alto["fp"], alto["fn"], alto["tn"]) == (
        4, 2, 1, 1, 1, 1,
    )  # fmt: skip
    assert alto["f1"] == pytest.approx(0.5)
    assert alto["especificidade"] == pytest.approx(0.5)
    assert (baixo["tp"], baixo["fp"], baixo["fn"], baixo["tn"]) == (1, 1, 0, 1)
    assert baixo["recall"] == pytest.approx(1.0)
    assert baixo["f1"] == pytest.approx(2 / 3)


def test_estrato_sem_positivo_tem_recall_nan_e_especificidade_definida():
    tabela = h.metricas_por_estrato([False, False, False], [True, False, False], ["d"] * 3)
    linha = tabela.set_index("estrato").loc["d"]
    assert math.isnan(linha["recall"])
    assert linha["f1"] == 0.0
    assert linha["especificidade"] == pytest.approx(2 / 3)


def test_metricas_ponderadas_do_golden():
    # Ponderado: tp 2+10 = 12; fp 2+10 = 12; fn 2+0 = 2; tn 2+10 = 12.
    m = h.metricas_ponderadas(Y_TRUE, Y_PRED, ESTRATOS, POP_GOLDEN)
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == pytest.approx((12, 12, 2, 12))
    assert m["precisao"] == pytest.approx(0.5)
    assert m["recall"] == pytest.approx(12 / 14)
    assert m["f1"] == pytest.approx(24 / 38)


def test_metricas_ponderadas_com_populacao_igual_a_amostra_equivalem_as_nao_ponderadas():
    pop = {"alto": 4.0, "baixo": 3.0}
    ponderado = h.metricas_ponderadas(Y_TRUE, Y_PRED, ESTRATOS, pop)
    simples = h.metricas_binarias(Y_TRUE, Y_PRED)
    assert ponderado == pytest.approx(simples)


def test_o_peso_do_estrato_grande_domina_a_metrica_ponderada():
    # Um único falso positivo no estrato de peso 10 pesa 5x o de peso 2.
    base = h.metricas_ponderadas(Y_TRUE, Y_PRED, ESTRATOS, POP_GOLDEN)
    pior = list(Y_PRED)
    pior[3] = True  # novo FP no estrato "alto" (peso 2)
    pior2 = list(Y_PRED)
    pior2[5] = True  # novo FP no estrato "baixo" (peso 10)
    assert h.metricas_ponderadas(Y_TRUE, pior, ESTRATOS, POP_GOLDEN)["fp"] == base["fp"] + 2
    assert h.metricas_ponderadas(Y_TRUE, pior2, ESTRATOS, POP_GOLDEN)["fp"] == base["fp"] + 10


# ── IC e efeito ──────────────────────────────────────────────────────────────────────────────────


def _amostra_grande():
    estratos = np.array(["alto"] * 100 + ["baixo"] * 100)
    y_true = np.array([i % 2 == 0 for i in range(100)] + [i < 5 for i in range(100)])
    perfeita = y_true.copy()
    ruim = y_true.copy()
    ruim[::5] = ~ruim[::5]  # 20% de erros
    return y_true, perfeita, ruim, estratos, {"alto": 500.0, "baixo": 20_000.0}


def test_ic_ponderado_e_deterministico_e_contem_a_estimativa_pontual():
    y_true, _, ruim, estratos, pop = _amostra_grande()
    a = h.ic_ponderado(y_true, ruim, estratos, pop, n_boot=500, seed=1)
    assert a == h.ic_ponderado(y_true, ruim, estratos, pop, n_boot=500, seed=1)
    assert a != h.ic_ponderado(y_true, ruim, estratos, pop, n_boot=500, seed=2)
    ponto = h.metricas_ponderadas(y_true, ruim, estratos, pop)["f1"]
    assert a[0] <= ponto <= a[1]


def test_ic_ponderado_de_classificador_perfeito_e_degenerado_em_um():
    y_true, perfeita, _, estratos, pop = _amostra_grande()
    assert h.ic_ponderado(y_true, perfeita, estratos, pop, n_boot=200, seed=0) == (1.0, 1.0)


@pytest.mark.parametrize("metrica", ["precisao", "recall"])
def test_ic_ponderado_aceita_precisao_e_recall(metrica):
    y_true, _, ruim, estratos, pop = _amostra_grande()
    baixo, alto = h.ic_ponderado(y_true, ruim, estratos, pop, metrica=metrica, n_boot=200, seed=0)
    assert 0.0 <= baixo <= alto <= 1.0


def test_ic_ponderado_metrica_desconhecida_falha_alto():
    y_true, _, ruim, estratos, pop = _amostra_grande()
    with pytest.raises(ValueError):
        h.ic_ponderado(y_true, ruim, estratos, pop, metrica="acuracia", n_boot=10, seed=0)


def test_diferenca_ponderada_perfeito_contra_ruim_e_positiva_com_ic_acima_de_zero():
    y_true, perfeita, ruim, estratos, pop = _amostra_grande()
    delta, (baixo, alto) = h.diferenca_ponderada_ic(
        y_true, perfeita, ruim, estratos, pop, n_boot=500, seed=3
    )
    pontual = (
        h.metricas_ponderadas(y_true, perfeita, estratos, pop)["f1"]
        - h.metricas_ponderadas(y_true, ruim, estratos, pop)["f1"]
    )
    assert delta == pytest.approx(pontual)
    assert delta > 0
    assert 0 < baixo <= delta <= alto


def test_diferenca_ponderada_e_antissimetrica_em_a_e_b():
    y_true, perfeita, ruim, estratos, pop = _amostra_grande()
    ab, _ = h.diferenca_ponderada_ic(y_true, perfeita, ruim, estratos, pop, n_boot=50, seed=0)
    ba, _ = h.diferenca_ponderada_ic(y_true, ruim, perfeita, estratos, pop, n_boot=50, seed=0)
    assert ab == pytest.approx(-ba)


def test_diferenca_ponderada_de_predicoes_iguais_e_zero_degenerada():
    y_true, _, ruim, estratos, pop = _amostra_grande()
    assert h.diferenca_ponderada_ic(y_true, ruim, ruim, estratos, pop, n_boot=100, seed=0) == (
        0.0,
        (0.0, 0.0),
    )
