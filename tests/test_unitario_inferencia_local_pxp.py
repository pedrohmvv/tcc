"""
test_unitario_inferencia_local_pxp.py — T2 do plano de inferência local e quantização
(`docs/plano_inferencia_local_quantizacao_2026-12-06.md`).

Camada 1 (unitário puro, AGENTS.md §3): sem disco, sem rede, sem torch, sem MLX. Fixa o contrato do
módulo `scripts/inferencia_local_pxp.py` ANTES de ele existir (RED). Cobre só a matemática do
pré-registro (`docs/preregistro_inferencia_local_2026-12-06.md`):

  * score = P(A) renormalizado entre os tokens 32 e 33, estável para logits grandes;
  * massa de A+B no vocabulário inteiro (sanidade do prompt);
  * ruído binomial da leitura por amostragem do L0 (K = 64): p-valor exato, diferença esperada e
    número esperado de decisões diferentes no limiar, com intervalo Poisson-binomial;
  * fórmulas de custo (Luna por token, energia local por par, energia de empate, equilíbrio).

Toda referência numérica abaixo é calculada à mão ou por força bruta com `math.comb`, nunca pelo
próprio módulo testado. Os valores do projeto (limiar 0,890625, K = 64, ids 32 e 33, tokens e
preços do Luna) vêm de `resultados/treino/limiar_pxp_cross_encoder_lora.csv`,
`configs/finetuning_pxp.yaml` e `docs/custo_computacional_lora_vs_luna_2026-12-06.md`.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

_RAIZ = Path(__file__).resolve().parent.parent
_SCRIPT = _RAIZ / "scripts" / "inferencia_local_pxp.py"

LIMIAR = 0.890625  # 57/64, congelado na validação (P2)
K = 64
KMIN = 57


@pytest.fixture(scope="module")
def M():
    """O módulo sob teste, carregado do arquivo. Falha com mensagem clara enquanto não existir."""
    if not _SCRIPT.exists():
        pytest.fail(f"RED: {_SCRIPT.relative_to(_RAIZ)} ainda não existe (T3).", pytrace=False)
    spec = importlib.util.spec_from_file_location("inferencia_local_pxp", _SCRIPT)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


# ── referências independentes (força bruta) ─────────────────────────────────────────────────────


def _pmf(n: int, p: float) -> list[float]:
    return [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]


def _cauda_superior(n: int, p: float, kmin: int) -> float:
    return sum(_pmf(n, p)[kmin:])


# ── constantes do experimento ───────────────────────────────────────────────────────────────────


def test_constantes_do_experimento_batem_com_o_congelado(M):
    assert tuple(M.IDS_AB) == (32, 33)  # A e B no tokenizer da revisão 15852e8c…
    assert M.LIMIAR_CONGELADO == LIMIAR
    assert M.K_AMOSTRAS_L0 == K


# ── score = P(A) renormalizado entre A e B ──────────────────────────────────────────────────────


def test_score_com_logits_iguais_e_meio(M):
    assert M.score_ab(3.2, 3.2) == pytest.approx(0.5)


def test_score_e_o_softmax_de_dois_tokens(M):
    # 1 / (1 + e^-1), calculado à mão
    assert M.score_ab(2.0, 1.0) == pytest.approx(0.7310585786300049, rel=1e-12)


def test_score_e_simetrico_trocando_a_por_b(M):
    for a, b in [(0.3, -1.2), (10.0, 9.5), (-4.0, 2.0)]:
        assert M.score_ab(a, b) + M.score_ab(b, a) == pytest.approx(1.0, abs=1e-12)


def test_score_so_depende_da_diferenca_dos_logits(M):
    assert M.score_ab(101.0, 100.0) == pytest.approx(M.score_ab(1.0, 0.0), rel=1e-12)


@pytest.mark.parametrize("a,b,esperado", [(800.0, 0.0, 1.0), (0.0, 800.0, 0.0), (1e4, 1e4, 0.5)])
def test_score_nao_estoura_com_logits_enormes(M, a, b, esperado):
    s = M.score_ab(a, b)
    assert not math.isnan(s)
    assert s == pytest.approx(esperado, abs=1e-12)


def test_score_aceita_vetores_e_preserva_o_formato(M):
    a = np.array([2.0, 0.0, -3.0])
    b = np.array([1.0, 0.0, 3.0])
    s = M.score_ab(a, b)
    assert np.asarray(s).shape == (3,)
    assert np.allclose(s, [0.7310585786300049, 0.5, 1 / (1 + math.exp(6.0))])


# ── massa de A+B no vocabulário inteiro ─────────────────────────────────────────────────────────


def test_massa_com_vocabulario_uniforme_e_dois_sobre_v(M):
    assert M.massa_ab(np.zeros(100)) == pytest.approx(2 / 100)


def test_massa_vai_a_um_quando_a_letra_domina(M):
    logits = np.zeros(300)
    logits[32] = 1000.0
    assert M.massa_ab(logits) == pytest.approx(1.0, abs=1e-12)


def test_massa_vai_a_zero_quando_outro_token_domina_sem_nan(M):
    logits = np.zeros(300)
    logits[7] = 1e4
    m = M.massa_ab(logits)
    assert not math.isnan(m)
    assert m == pytest.approx(0.0, abs=1e-12)


def test_massa_usa_so_os_ids_32_e_33_por_padrão(M):
    logits = np.zeros(300)
    logits[32] = math.log(3.0)  # exp = 3
    logits[33] = math.log(5.0)  # exp = 5; os outros 298 valem 1 cada
    assert M.massa_ab(logits) == pytest.approx(8.0 / (8.0 + 298.0))


# ── limiar em contagem de amostras ──────────────────────────────────────────────────────────────


def test_contagem_minima_do_limiar_congelado_e_57_de_64(M):
    assert M.contagem_minima(LIMIAR, K) == KMIN


@pytest.mark.parametrize(
    "limiar,n,esperado",
    [
        (0.5, 64, 32),
        (1.0, 64, 64),
        (0.0, 64, 0),
        (0.7, 10, 7),  # 0.7*10 = 7.000000000000001 em float: ceil ingênuo daria 8
        (0.3, 10, 3),
        (0.9, 10, 9),
    ],
)
def test_contagem_minima_e_o_menor_k_com_k_sobre_n_maior_ou_igual_ao_limiar(M, limiar, n, esperado):
    assert M.contagem_minima(limiar, n) == esperado
    # propriedade que define a função, conferida na mesma aritmética do 06
    assert esperado / n >= limiar
    assert esperado == 0 or (esperado - 1) / n < limiar


# ── p-valor binomial exato, bilateral ───────────────────────────────────────────────────────────


def test_pvalor_no_centro_da_distribuicao_e_um(M):
    p = M.pvalor_binomial_bilateral(32, 64, 0.5)
    assert p == pytest.approx(1.0, abs=1e-9)
    assert p <= 1.0


def test_pvalor_de_3_em_10_com_p_meio_e_352_sobre_1024(M):
    # P(X<=3) + P(X>=7) = 2 * (1+10+45+120) / 1024 = 0,34375
    assert M.pvalor_binomial_bilateral(3, 10, 0.5) == pytest.approx(0.34375, rel=1e-12)


def test_pvalor_dos_extremos_com_p_meio_e_duas_vezes_a_cauda(M):
    esperado = 2 * 0.5**64
    assert M.pvalor_binomial_bilateral(64, 64, 0.5) == pytest.approx(esperado, rel=1e-9)
    assert M.pvalor_binomial_bilateral(0, 64, 0.5) == pytest.approx(esperado, rel=1e-9)


@pytest.mark.parametrize(
    "k,n,p,esperado", [(0, 64, 0.0, 1.0), (64, 64, 1.0, 1.0), (1, 64, 0.0, 0.0)]
)
def test_pvalor_com_p_degenerado(M, k, n, p, esperado):
    assert M.pvalor_binomial_bilateral(k, n, p) == pytest.approx(esperado, abs=1e-15)


def test_pvalor_bate_com_a_definicao_por_forca_bruta(M):
    n, p = 64, 0.9
    pmf = _pmf(n, p)
    for k in (40, 50, 57, 60, 64):
        ref = sum(x for x in pmf if x <= pmf[k] * (1 + 1e-7))
        assert M.pvalor_binomial_bilateral(k, n, p) == pytest.approx(min(ref, 1.0), rel=1e-6)


# ── diferença esperada |L0 − L1| ────────────────────────────────────────────────────────────────


def test_diferenca_esperada_com_p_degenerado_e_zero(M):
    assert M.diferenca_esperada([0.0, 1.0, 0.0], K) == pytest.approx(0.0, abs=1e-15)


def test_diferenca_esperada_de_n_2_p_meio_e_um_quarto(M):
    # X em {0,1,2} com 1/4, 1/2, 1/4; |X/2 - 1/2| = 1/2, 0, 1/2  =>  E = 1/4
    assert M.diferenca_esperada([0.5], 2) == pytest.approx(0.25, rel=1e-12)


def test_diferenca_esperada_e_a_media_dos_pares(M):
    assert M.diferenca_esperada([0.5, 0.0], 2) == pytest.approx(0.125, rel=1e-12)


def test_diferenca_esperada_bate_com_a_definicao_por_forca_bruta(M):
    probs = [0.02, 0.3, 0.5, 0.91, 0.99]
    ref = np.mean([sum(q * abs(k / K - p) for k, q in enumerate(_pmf(K, p))) for p in probs])
    assert M.diferenca_esperada(probs, K) == pytest.approx(ref, rel=1e-9)


# ── decisões diferentes esperadas no limiar ─────────────────────────────────────────────────────


def test_decisoes_esperadas_com_p_degenerado_e_zero(M):
    assert M.decisoes_diferentes_esperadas([0.0, 1.0], LIMIAR, K) == pytest.approx(0.0, abs=1e-15)


def test_decisoes_esperadas_p_muito_baixo_quase_nao_discorda(M):
    assert M.decisoes_diferentes_esperadas([0.5], LIMIAR, K) < 1e-6


def test_decisoes_esperadas_bate_com_a_cauda_binomial_por_forca_bruta(M):
    probs = [0.50, 0.85, 0.89, 0.95, 0.99]  # abaixo e acima do limiar de 0,890625
    ref = 0.0
    for p in probs:
        q = _cauda_superior(K, p, KMIN)  # P(L0 diz match)
        ref += (1 - q) if p >= LIMIAR else q  # chance de o L0 discordar da decisão do L1
    assert M.decisoes_diferentes_esperadas(probs, LIMIAR, K) == pytest.approx(ref, rel=1e-9)


def test_decisao_do_l1_no_limiar_exato_e_match(M):
    # p == limiar conta como match (>=); o L0 discorda quando a contagem fica abaixo de 57
    esperado = 1 - _cauda_superior(K, LIMIAR, KMIN)
    assert M.decisoes_diferentes_esperadas([LIMIAR], LIMIAR, K) == pytest.approx(esperado, rel=1e-9)


# ── intervalo Poisson-binomial da contagem de discordâncias ─────────────────────────────────────


def test_intervalo_sem_incerteza_e_um_ponto(M):
    assert M.intervalo_poisson_binomial([0.0, 0.0, 0.0], 0.99) == (0, 0)
    assert M.intervalo_poisson_binomial([1.0, 1.0], 0.99) == (2, 2)


def test_intervalo_de_duas_moedas_justas_cobre_0_a_2(M):
    # pmf = [1/4, 1/2, 1/4]; cdf(0) = 0,25 >= 0,005; cdf(1) = 0,75 < 0,995; cdf(2) = 1
    assert M.intervalo_poisson_binomial([0.5, 0.5], 0.99) == (0, 2)


def test_intervalo_bate_com_a_binomial_quando_todas_as_probabilidades_sao_iguais(M):
    n, p, nivel = 40, 0.1, 0.99
    pmf = _pmf(n, p)
    cdf = np.cumsum(pmf)
    cauda = (1 - nivel) / 2
    lo = int(np.argmax(cdf >= cauda))
    hi = int(np.argmax(cdf >= 1 - cauda))
    assert M.intervalo_poisson_binomial([p] * n, nivel) == (lo, hi)


def test_intervalo_contem_a_esperanca(M):
    probs = [0.1, 0.2, 0.3, 0.05, 0.6, 0.0, 1.0]
    lo, hi = M.intervalo_poisson_binomial(probs, 0.99)
    assert lo <= sum(probs) <= hi


# ── custo ───────────────────────────────────────────────────────────────────────────────────────


def test_custo_luna_por_mil_pares_com_os_totais_medidos(M):
    # 870 chamadas = 290 pares x 3 execuções; 75.534 tokens de entrada, 3.480 de saída
    # (75534*1,10 + 3480*6,60)/1e6/290*1000 = 0,365708...
    c = M.custo_luna_por_mil_pares(75_534, 3_480, 290, 1.10, 6.60)
    assert c == pytest.approx(0.365708, rel=1e-5)


def test_custo_luna_no_segundo_cenario_de_preco(M):
    # (75534*0,10 + 3480*0,50)/1e6/290*1000 = 0,032046...
    c = M.custo_luna_por_mil_pares(75_534, 3_480, 290, 0.10, 0.50)
    assert c == pytest.approx(0.032046, rel=1e-4)


def test_custo_luna_com_preco_zero_e_zero(M):
    assert M.custo_luna_por_mil_pares(75_534, 3_480, 290, 0.0, 0.0) == 0.0


def test_energia_por_par_em_wh(M):
    # 10 W durante 36 s = 360 J = 0,1 Wh
    assert M.energia_por_par_wh(10.0, 36.0) == pytest.approx(0.1, rel=1e-12)


def test_custo_local_por_mil_pares_pela_energia(M):
    # 20 W x 1 s = 20 J/par = 5,5556e-6 kWh; x1000 = 5,5556e-3 kWh; x1,0 R$/kWh ÷ 5,0 R$/US$
    c = M.custo_energia_por_mil_pares_usd(
        potencia_incremental_w=20.0,
        tempo_por_par_s=1.0,
        tarifa_brl_por_kwh=1.0,
        cambio_brl_por_usd=5.0,
    )
    assert c == pytest.approx(20.0 / 3.6e6 * 1000 * 1.0 / 5.0, rel=1e-12)
    assert c == pytest.approx(1.1111e-3, rel=1e-3)


def test_energia_maxima_para_empatar_com_o_luna(M):
    # E* = c_Luna(US$/par) x câmbio / tarifa = 0,001 x 5 / 0,8 = 0,00625 kWh por par
    e = M.energia_maxima_para_empate_kwh(0.001, tarifa_brl_por_kwh=0.8, cambio_brl_por_usd=5.0)
    assert e == pytest.approx(0.00625, rel=1e-12)


def test_energia_de_empate_e_coerente_com_o_custo_por_energia(M):
    c_luna_par = 0.000365708
    e = M.energia_maxima_para_empate_kwh(c_luna_par, 0.9, 5.4)  # kWh por par
    # gastando exatamente E* por par (potência x tempo), o custo local por 1000 pares = Luna
    custo = M.custo_energia_por_mil_pares_usd(
        potencia_incremental_w=e * 3.6e6,  # 1 s por par
        tempo_por_par_s=1.0,
        tarifa_brl_por_kwh=0.9,
        cambio_brl_por_usd=5.4,
    )
    assert custo == pytest.approx(c_luna_par * 1000, rel=1e-9)


def test_ponto_de_equilibrio_e_fixo_sobre_a_diferenca_de_custo(M):
    # fixo US$ 3,00; Luna 0,0004/par; local 0,0001/par => N* = 3 / 0,0003 = 10.000 pares
    assert M.ponto_de_equilibrio(3.0, 0.0004, 0.0001) == pytest.approx(10_000.0, rel=1e-12)


@pytest.mark.parametrize("luna,local", [(0.0004, 0.0004), (0.0004, 0.0009)])
def test_ponto_de_equilibrio_nao_existe_se_o_local_nao_e_mais_barato(M, luna, local):
    assert M.ponto_de_equilibrio(3.0, luna, local) is None


def test_probabilidades_de_discordancia_somam_o_numero_esperado_de_decisoes(M):
    probs = [0.0, 0.5, 0.85, 0.89, LIMIAR, 0.95, 1.0]
    por_par = M.probabilidades_de_discordancia(probs, LIMIAR, K)
    assert len(por_par) == len(probs)
    assert all(0.0 <= q <= 1.0 for q in por_par)
    assert sum(por_par) == pytest.approx(
        M.decisoes_diferentes_esperadas(probs, LIMIAR, K), rel=1e-12
    )
