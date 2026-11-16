"""
test_unitario_harness_estatistica.py — Camada 1: McNemar e bootstrap do harness (T4).

Golden sintético (ADR-0008; spec 004 RF1 e RF7): McNemar exato contra a binomial calculada no papel
e propriedades do bootstrap (determinismo, n_h fixo por estrato, cluster inteiro). Lógica pura, sem
I/O de disco; nenhum rótulo da ALTA ou da TAIL.
"""

import importlib.util
import math
import os
from collections import Counter

import numpy as np
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h = _load("harness_avaliacao.py")


def _caso(b: int, c: int, ambos_certos: int = 0, ambos_errados: int = 0):
    """Monta (y_true, pred_a, pred_b) com b pares só-A-acerta, c só-B-acerta e os concordantes."""
    y_true = [True] * (b + c + ambos_certos + ambos_errados)
    pred_a = [True] * b + [False] * c + [True] * ambos_certos + [False] * ambos_errados
    pred_b = [False] * b + [True] * c + [True] * ambos_certos + [False] * ambos_errados
    return y_true, pred_a, pred_b


# ── McNemar exato ────────────────────────────────────────────────────────────────────────────────


def test_mcnemar_b8_c2_bate_com_a_binomial_do_papel():
    # n = 10 discordantes, p = 0,5: P(X <= 2) = (1 + 10 + 45) / 1024; bilateral = 112 / 1024.
    r = h.mcnemar_exato(*_caso(b=8, c=2, ambos_certos=5, ambos_errados=3))
    assert (r.b, r.c) == (8, 2)
    assert r.pvalor == pytest.approx(112 / 1024)


def test_mcnemar_simetrico_em_b_e_c():
    ab = h.mcnemar_exato(*_caso(b=8, c=2))
    ba = h.mcnemar_exato(*_caso(b=2, c=8))
    assert ab.pvalor == pytest.approx(ba.pvalor)
    assert (ba.b, ba.c) == (2, 8)


def test_mcnemar_b_igual_c_da_pvalor_um():
    assert h.mcnemar_exato(*_caso(b=4, c=4)).pvalor == pytest.approx(1.0)


def test_mcnemar_sem_discordantes_da_pvalor_um_e_nao_nan():
    r = h.mcnemar_exato(*_caso(b=0, c=0, ambos_certos=3, ambos_errados=2))
    assert (r.b, r.c) == (0, 0)
    assert r.pvalor == 1.0


def test_mcnemar_discordancia_total_de_um_lado():
    # b = 6, c = 0: bilateral = 2 / 2**6 = 1/32.
    assert h.mcnemar_exato(*_caso(b=6, c=0)).pvalor == pytest.approx(2 / 64)


def test_mcnemar_pvalor_nunca_passa_de_um():
    for b, c in [(1, 0), (3, 2), (5, 5), (0, 1)]:
        assert 0.0 <= h.mcnemar_exato(*_caso(b=b, c=c)).pvalor <= 1.0


def test_mcnemar_conta_acerto_contra_a_verdade_nao_predicao_igual():
    # Verdade negativa: A prevê False (acerta), B prevê True (erra): é um b, não um c.
    r = h.mcnemar_exato([False], [False], [True])
    assert (r.b, r.c) == (1, 0)


@pytest.mark.parametrize(
    ("y_true", "a", "b"),
    [
        ([True, False], [True], [True, False]),
        ([], [], []),
        ([True, None], [True, False], [True, False]),
    ],
)
def test_mcnemar_entrada_invalida_falha_alto(y_true, a, b):
    with pytest.raises(ValueError):
        h.mcnemar_exato(y_true, a, b)


def test_mcnemar_por_estrato_conta_n_b_c_de_cada_estrato():
    y_true = [True, True, True, False, False, True]
    pred_a = [True, True, False, False, True, True]
    pred_b = [True, False, False, True, True, True]
    estratos = ["x", "x", "x", "y", "y", "z"]
    # x: p0 igual (ambos certos); p1 só A acerta (b); p2 ambos errados -> n=3, b=1, c=0.
    # y: p3 só A acerta (b); p4 ambos errados (verdade False, ambos True) -> n=2, b=1, c=0.
    # z: p5 ambos certos -> n=1, b=0, c=0.
    tabela = h.mcnemar_por_estrato(y_true, pred_a, pred_b, estratos).set_index("estrato")
    assert list(tabela.columns) == ["n", "b", "c"]
    assert tabela.loc["x"].tolist() == [3, 1, 0]
    assert tabela.loc["y"].tolist() == [2, 1, 0]
    assert tabela.loc["z"].tolist() == [1, 0, 0]


def test_mcnemar_por_estrato_soma_dos_estratos_bate_com_o_total():
    y_true, pred_a, pred_b = _caso(b=5, c=3, ambos_certos=4, ambos_errados=2)
    estratos = ["u", "v"] * 7
    tabela = h.mcnemar_por_estrato(y_true, pred_a, pred_b, estratos)
    total = h.mcnemar_exato(y_true, pred_a, pred_b)
    assert tabela["b"].sum() == total.b
    assert tabela["c"].sum() == total.c
    assert tabela["n"].sum() == len(y_true)


# ── Reamostragem ─────────────────────────────────────────────────────────────────────────────────


def test_reamostra_simples_tem_n_indices_dentro_do_intervalo():
    idx = h.reamostrar_indices(50, np.random.default_rng(1))
    assert len(idx) == 50
    assert idx.min() >= 0 and idx.max() < 50


def test_reamostra_estratificada_mantem_n_h_em_cada_estrato():
    estratos = ["a", "a", "a", "b", "b"]
    for seed in range(40):
        idx = h.reamostrar_indices(5, np.random.default_rng(seed), estratos=estratos)
        assert len(idx) == 5
        assert sum(i in (0, 1, 2) for i in idx) == 3
        assert sum(i in (3, 4) for i in idx) == 2


def test_reamostra_por_cluster_leva_o_cluster_inteiro_ou_nada():
    grupos = [0, 0, 1, 1, 1, 2]
    for seed in range(60):
        idx = h.reamostrar_indices(6, np.random.default_rng(seed), grupos=grupos)
        cont = Counter(idx.tolist())
        assert cont[0] == cont[1]
        assert cont[2] == cont[3] == cont[4]


def test_reamostra_por_cluster_sorteia_clusters_e_o_tamanho_pode_variar():
    grupos = [0, 0, 1, 1, 1, 2]
    tamanhos = {
        len(h.reamostrar_indices(6, np.random.default_rng(s), grupos=grupos)) for s in range(80)
    }
    assert len(tamanhos) > 1


def test_reamostra_e_deterministica_com_a_mesma_seed():
    a = h.reamostrar_indices(30, np.random.default_rng(7), estratos=["a", "b", "c"] * 10)
    b = h.reamostrar_indices(30, np.random.default_rng(7), estratos=["a", "b", "c"] * 10)
    assert a.tolist() == b.tolist()


def test_reamostra_com_estratos_e_grupos_juntos_falha_alto():
    with pytest.raises(ValueError):
        h.reamostrar_indices(
            4, np.random.default_rng(0), estratos=list("aabb"), grupos=[0, 0, 1, 1]
        )


@pytest.mark.parametrize("campo", ["estratos", "grupos"])
def test_reamostra_com_tamanho_errado_falha_alto(campo):
    with pytest.raises(ValueError):
        h.reamostrar_indices(5, np.random.default_rng(0), **{campo: [0, 1, 2]})


# ── IC por bootstrap ─────────────────────────────────────────────────────────────────────────────


def test_ic_de_estatistica_constante_e_degenerado():
    assert h.ic_bootstrap(lambda idx: 0.42, 20, n_boot=200, seed=1) == (0.42, 0.42)


def test_ic_e_deterministico_com_a_mesma_seed_e_muda_com_outra():
    x = np.arange(100, dtype=float)

    def media(idx):
        return float(x[idx].mean())

    a = h.ic_bootstrap(media, 100, n_boot=500, seed=3)
    assert a == h.ic_bootstrap(media, 100, n_boot=500, seed=3)
    assert a != h.ic_bootstrap(media, 100, n_boot=500, seed=4)


def test_ic_da_media_contem_a_estimativa_pontual_e_tem_largura_razoavel():
    x = np.arange(100, dtype=float)
    baixo, alto = h.ic_bootstrap(lambda idx: float(x[idx].mean()), 100, n_boot=2000, seed=0)
    assert baixo <= x.mean() <= alto
    assert 0 < alto - baixo < 15  # erro-padrão ~ 2,9; IC95% ~ ±5,7


def test_ic_estratificado_trava_a_contagem_por_estrato_e_o_simples_nao():
    estratos = np.array(["a"] * 10 + ["b"] * 90)

    def fracao_a(idx):
        return float(np.mean(estratos[idx] == "a"))

    estrat = h.ic_bootstrap(fracao_a, 100, estratos=estratos, n_boot=300, seed=2)
    simples = h.ic_bootstrap(fracao_a, 100, n_boot=300, seed=2)
    assert estrat == (0.1, 0.1)
    assert simples[0] < 0.1 < simples[1]


def test_ic_estatistica_sempre_nan_devolve_nan_nan():
    baixo, alto = h.ic_bootstrap(lambda idx: float("nan"), 10, n_boot=50, seed=0)
    assert math.isnan(baixo) and math.isnan(alto)


def test_ic_ignora_replicas_nan_e_usa_as_definidas():
    chamadas = {"n": 0}

    def alterna(idx):
        chamadas["n"] += 1
        return float("nan") if chamadas["n"] % 2 else 1.0

    assert h.ic_bootstrap(alterna, 10, n_boot=100, seed=0) == (1.0, 1.0)


@pytest.mark.parametrize(
    "kwargs",
    [{"n_boot": 0}, {"n_boot": -5}, {"nivel": 0.0}, {"nivel": 1.0}, {"nivel": 1.5}],
)
def test_ic_parametros_invalidos_falham_alto(kwargs):
    with pytest.raises(ValueError):
        h.ic_bootstrap(lambda idx: 0.0, 10, seed=0, **{"n_boot": 10, **kwargs})
