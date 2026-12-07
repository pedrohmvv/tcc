"""
inferencia_local_pxp.py — inferência local do modelo final (Qwen3.5-2B + LoRA `pxp`) e quantização.

Script auxiliar, FORA da numeração 01–06 (molde: `scripts/baseline_llm_luna.py`). Plano:
`docs/plano_inferencia_local_quantizacao_2026-12-06.md`; pré-registro (versão 0, rascunho):
`docs/preregistro_inferencia_local_2026-12-06.md`. Nada aqui treina, submete job ou fala com a
plataforma; o treino e a inferência oficiais continuam na Dharma-AI (ADR-0021).

Estado (2026-12-06): núcleo sem backend (score, contrato, aceitação, custo) mais backends reais
sobre bibliotecas existentes: `BackendTransformers` (transformers + PEFT, MPS/CPU) e `BackendMLX`
(mlx-lm), com `converter_para_mlx` (bf16 ou quantização). Os imports pesados são preguiçosos, e o
tokenizador e o backend entram por injeção, para os testes unitários usarem um falso. llama.cpp
(GGUF) fica de reserva, sem código até ser preciso. A matemática estatística usa `scipy`.
CLI: `verificar-ambiente`, `fumaca` (só validação), `mesclar`, `converter`, `inferir`, `gravar`.
O teste só abre depois de a seção 7 do pré-registro ter a linha de aprovação do autor.
Conteúdo:

  * matemática do pré-registro: score P(A) entre os tokens 32 e 33, massa de A+B, ruído binomial da
    leitura por amostragem do L0 (K = 64) e fórmulas de custo;
  * barreira de rótulo, ids do prompt (gerados uma vez com o tokenizador do HF), registro por par
    em JSONL só-acrescenta, pontuação e contrato do parquet externo;
  * relatório de equivalência L0 × L1 (precondição de tudo; critérios PROPOSTOS no pré-registro).

Regras que protegem a avaliação (valem porque protegem o resultado): limiar 0,890625 congelado e
aplicado a priori; nenhuma variante é escolhida olhando o teste; o rótulo nunca entra na inferência.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import plistlib
import re
import sys
import time
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import expit, logsumexp
from scipy.stats import binom, binomtest, pearsonr, spearmanr

# ── constantes do experimento (fonte de cada uma no pré-registro, seção 1) ─────────────────────

# "A" e "B" no tokenizer da revisão 15852e8c… (vocab.json)
IDS_AB: tuple[int, int] = (32, 33)
# 57/64, regra P2 da validação (resultados/treino/limiar_pxp_cross_encoder_lora.csv)
LIMIAR_CONGELADO: float = 0.890625
# o L0 lê o score por fração de 64 amostras (configs/finetuning_pxp.yaml, `inferencia.k`)
K_AMOSTRAS_L0: int = 64
# `</think>` no tokenizer da revisão fixada (tokenizer_config.json); o prompt termina em
# `</think>` seguido de uma quebra dupla de linha
ID_THINK_FECHA: int = 248069

FATIA = "produto_produto"
CONJUNTOS = ("validacao", "teste")
PASTA_PREDICOES = Path("resultados/predicoes/externos")
COLUNAS_ENVIADAS = ("id_par", "descricao_a", "descricao_b")
COLUNAS_PREDICAO = (
    "id_par", "fatia", "conjunto", "metodo", "score", "tem_predicao", "limiar", "predicao",
    "hash_config",
)  # fmt: skip
# um método por variante, todos FORA de `METODOS_VALIDOS` do harness (plano b; pré-registro 1)
METODOS_DAS_VARIANTES: dict[str, str] = {
    "L1": "cross_encoder_lora_local_l1",
    "L1m": "cross_encoder_lora_local_l1m",
    "M16": "cross_encoder_lora_local_mlx_bf16",
    "M8": "cross_encoder_lora_local_mlx_q8",
    "M4": "cross_encoder_lora_local_mlx_q4",
    "G8": "cross_encoder_lora_local_gguf_q8",
    "G4": "cross_encoder_lora_local_gguf_q4",
}
# critérios PROPOSTOS de aceitação de H1 (pré-registro, seção 2; valem só com a aprovação do autor)
MAX_PVALORES_EXTREMOS = 2  # pares com p-valor binomial < 0,001
LIMITE_PVALOR_EXTREMO = 0.001
MAX_RAZAO_DIFERENCA = 1.25
MIN_MASSA_AB = 0.99
NIVEL_IC_DECISOES = 0.99


class ErroInferenciaLocal(RuntimeError):
    """Violação de uma regra do pré-registro (barreira de rótulo, contrato, hash, ids)."""


# ── o 05 e o harness (carregados uma vez, só para ler funções; não são editados) ───────────────

_MODULOS: dict[str, ModuleType] = {}


def f05() -> ModuleType:
    """O script 05 (fonte única de `formatar_par` e `carregar_template`)."""
    if "05" not in _MODULOS:
        caminho = Path(__file__).resolve().parent / "05_finetuning.py"
        spec = importlib.util.spec_from_file_location("f05_inferencia_local", caminho)
        assert spec is not None and spec.loader is not None
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _MODULOS["05"] = modulo
    return _MODULOS["05"]


def harness() -> ModuleType:
    """O harness congelado (a mesma instância do 05 e do 06)."""
    return f05()._harness()  # type: ignore[no-any-return]


# ── score e massa (scipy.special: estáveis para logits enormes) ─────────────────────────────────


def score_ab(logit_a, logit_b):
    """P(A) = softmax só entre os tokens A e B = expit(la - lb).

    Estável para diferenças enormes (sem overflow nem NaN). Aceita escalares e vetores.
    """
    score = expit(np.asarray(logit_a, dtype=float) - np.asarray(logit_b, dtype=float))
    return float(score) if np.ndim(score) == 0 else score


def massa_ab(logits, ids: Sequence[int] = IDS_AB) -> float:
    """Massa de probabilidade de A e B no softmax do VOCABULÁRIO INTEIRO (sanidade do prompt).

    Perto de 1 quando o modelo responde uma das letras; perto de 0 quando o prompt está errado.
    """
    logits = np.asarray(logits, dtype=float)
    if logits.ndim != 1:
        raise ValueError("logits deve ser um vetor com o vocabulário inteiro.")
    ia, ib = ids
    if not (0 <= ia < logits.size and 0 <= ib < logits.size):
        raise ValueError(f"ids {tuple(ids)} fora do vocabulário de {logits.size} entradas.")
    return float(np.exp(logsumexp(logits[[ia, ib]]) - logsumexp(logits)))


# ── ruído binomial da leitura por amostragem do L0 ──────────────────────────────────────────────
# Modelo (suposição a confirmar no vLLM, pré-registro seção 2): com `allowed_token_ids`, a contagem
# de A em K amostras do L0 ~ Binomial(K, p_i), com p_i = score exato do L1. Distribuição, caudas e
# p-valor vêm do scipy.stats; só o intervalo Poisson-binomial é nosso (o scipy não tem).


def _exigir_probabilidade(p: float) -> None:
    if not (0.0 <= p <= 1.0) or math.isnan(p):
        raise ValueError(f"probabilidade fora de [0, 1]: {p!r}.")


def _vetor_de_probabilidades(probs: Sequence[float]) -> np.ndarray:
    vetor = np.asarray(probs, dtype=float)
    if vetor.ndim != 1 or vetor.size == 0:
        raise ValueError("probs deve ser um vetor não vazio.")
    if np.any(np.isnan(vetor)) or np.any(vetor < 0.0) or np.any(vetor > 1.0):
        raise ValueError("probabilidade fora de [0, 1].")
    return vetor


def contagem_minima(limiar: float, n: int) -> int:
    """Menor k em 0..n com k/n >= limiar, na mesma aritmética de ponto flutuante do 06.

    `ceil(limiar * n)` erra quando o produto sai com ruído (0,7 * 10 = 7,000000000000001).
    """
    if n < 1:
        raise ValueError("n deve ser >= 1.")
    if not (0.0 <= limiar <= 1.0):
        raise ValueError(f"limiar fora de [0, 1]: {limiar!r}.")
    k = math.ceil(limiar * n)
    while k > 0 and (k - 1) / n >= limiar:
        k -= 1
    while k / n < limiar:
        k += 1
    return k


def pvalor_binomial_bilateral(k: int, n: int, p: float) -> float:
    """p-valor exato bilateral (`scipy.stats.binomtest`: soma das probabilidades <= à de `k`)."""
    if n < 1 or not (0 <= k <= n):
        raise ValueError(f"k deve estar em 0..{n}.")
    _exigir_probabilidade(p)
    return float(binomtest(k, n, p, alternative="two-sided").pvalue)


def diferenca_esperada(probs: Sequence[float], n: int) -> float:
    """Média, sobre os pares, de E|Bin(n, p)/n - p|: a diferença L0 × L1 esperada só pelo ruído."""
    if n < 1:
        raise ValueError("n deve ser >= 1.")
    p = _vetor_de_probabilidades(probs)[:, None]
    k = np.arange(n + 1)[None, :]
    pmf = binom.pmf(k, n, p)  # (pares, n + 1)
    return float(np.mean(np.sum(pmf * np.abs(k / n - p), axis=1)))


def probabilidades_de_discordancia(probs: Sequence[float], limiar: float, n: int) -> list[float]:
    """Por par: chance de o L0 (contagem >= kmin) decidir diferente do L1 (p >= limiar).

    É a cauda do lado que contradiz a decisão do L1 (cdf/sf do scipy, sem `1 - cauda`).
    """
    kmin = contagem_minima(limiar, n)
    p = _vetor_de_probabilidades(probs)
    abaixo = binom.cdf(kmin - 1, n, p)  # P(contagem < kmin): o L0 discorda de um L1 "match"
    acima = binom.sf(kmin - 1, n, p)  # P(contagem >= kmin): o L0 discorda de um L1 "não-match"
    return [float(x) for x in np.where(p >= limiar, abaixo, acima)]


def decisoes_diferentes_esperadas(probs: Sequence[float], limiar: float, n: int) -> float:
    """Número esperado de pares em que o L0 decide diferente do L1 (soma das probabilidades)."""
    return float(sum(probabilidades_de_discordancia(probs, limiar, n)))


def intervalo_poisson_binomial(probs: Sequence[float], nivel: float = 0.99) -> tuple[int, int]:
    """Intervalo central (inteiros) da soma de Bernoullis independentes com probabilidades `probs`.

    limite inferior = menor k com cdf(k) >= (1 - nivel) / 2; superior = menor k com
    cdf(k) >= 1 - (1 - nivel) / 2. A pmf sai por convolução exata (sem biblioteca equivalente
    nas dependências do projeto).
    """
    if not (0.0 < nivel < 1.0):
        raise ValueError(f"nivel deve estar em (0, 1): {nivel!r}.")
    pmf = np.array([1.0])
    for p in _vetor_de_probabilidades(probs):
        pmf = np.convolve(pmf, [1.0 - p, p])
    cdf = np.cumsum(pmf)
    cauda = (1.0 - nivel) / 2.0
    return int(np.argmax(cdf >= cauda)), int(np.argmax(cdf >= 1.0 - cauda))


# ── custo (unidade: US$ por 1.000 pares; preços e tarifa são PARÂMETROS, nunca valores únicos) ──


def custo_luna_por_mil_pares(
    tokens_entrada: float, tokens_saida: float, n_pares: int, preco_in: float, preco_out: float
) -> float:
    """US$ por 1.000 pares, dados os TOTAIS medidos (todas as execuções) e o preço por 1M tokens."""
    if n_pares < 1:
        raise ValueError("n_pares deve ser >= 1.")
    if min(tokens_entrada, tokens_saida, preco_in, preco_out) < 0:
        raise ValueError("tokens e preços não podem ser negativos.")
    return (tokens_entrada * preco_in + tokens_saida * preco_out) / 1e6 / n_pares * 1000.0


def energia_por_par_wh(potencia_incremental_w: float, tempo_por_par_s: float) -> float:
    """Wh por par: potência acima da linha de base ociosa x tempo por par."""
    if potencia_incremental_w < 0 or tempo_por_par_s < 0:
        raise ValueError("potência e tempo não podem ser negativos.")
    return potencia_incremental_w * tempo_por_par_s / 3600.0


def _exigir_tarifa_e_cambio(tarifa_brl_por_kwh: float, cambio_brl_por_usd: float) -> None:
    if tarifa_brl_por_kwh <= 0 or cambio_brl_por_usd <= 0:
        raise ValueError("tarifa e câmbio devem ser positivos.")


def custo_energia_por_mil_pares_usd(
    potencia_incremental_w: float,
    tempo_por_par_s: float,
    tarifa_brl_por_kwh: float,
    cambio_brl_por_usd: float,
) -> float:
    """US$ por 1.000 pares só pela energia (parcela marginal do custo local)."""
    _exigir_tarifa_e_cambio(tarifa_brl_por_kwh, cambio_brl_por_usd)
    kwh_por_par = energia_por_par_wh(potencia_incremental_w, tempo_por_par_s) / 1000.0
    return kwh_por_par * 1000.0 * tarifa_brl_por_kwh / cambio_brl_por_usd


def energia_maxima_para_empate_kwh(
    custo_luna_usd_por_par: float, tarifa_brl_por_kwh: float, cambio_brl_por_usd: float
) -> float:
    """E* = energia local máxima por par (kWh) para o custo de energia empatar com o do Luna."""
    _exigir_tarifa_e_cambio(tarifa_brl_por_kwh, cambio_brl_por_usd)
    if custo_luna_usd_por_par < 0:
        raise ValueError("o custo do Luna não pode ser negativo.")
    return custo_luna_usd_por_par * cambio_brl_por_usd / tarifa_brl_por_kwh


def ponto_de_equilibrio(
    custo_fixo_usd: float, custo_luna_por_par: float, custo_local_por_par: float
) -> float | None:
    """Volume de pares em que o custo fixo do local se paga; `None` se o local não é mais barato."""
    if custo_fixo_usd < 0:
        raise ValueError("o custo fixo não pode ser negativo.")
    economia = custo_luna_por_par - custo_local_por_par
    if economia <= 0:
        return None
    return custo_fixo_usd / economia


# ── barreira de rótulo e ids do prompt ──────────────────────────────────────────────────────────


def exigir_so_descricoes(pares: pd.DataFrame) -> pd.DataFrame:
    """Só `id_par`, `descricao_a`, `descricao_b` (nunca `rotulo` nem nada além), nessa ordem."""
    if set(pares.columns) != set(COLUNAS_ENVIADAS) or len(pares.columns) != len(COLUNAS_ENVIADAS):
        raise ErroInferenciaLocal(
            f"os pares devem ter exatamente as colunas {list(COLUNAS_ENVIADAS)} "
            f"(achadas: {sorted(map(str, pares.columns))}): o rótulo nunca entra na inferência."
        )
    if pares["id_par"].duplicated().any():
        raise ErroInferenciaLocal("id_par duplicado nos pares.")
    return pares[list(COLUNAS_ENVIADAS)].reset_index(drop=True)


def _como_lista_de_ids(bruto: Any) -> list[int]:
    """Normaliza o retorno do `apply_chat_template` (lista, tensor, ou dict/BatchEncoding)."""
    if hasattr(bruto, "keys"):
        bruto = bruto["input_ids"]
    if hasattr(bruto, "tolist"):
        bruto = bruto.tolist()
    if isinstance(bruto, (list, tuple)) and len(bruto) == 1 and isinstance(bruto[0], (list, tuple)):
        bruto = bruto[0]
    ids = [int(i) for i in bruto]
    if not ids:
        raise ErroInferenciaLocal("o tokenizador devolveu um prompt vazio.")
    return ids


def ids_do_prompt(tokenizador: Any, prompt: str) -> list[int]:
    """Ids do prompt pelo chat template do HF, com thinking desligado (bloco vazio fechado).

    Gerados UMA vez aqui e passados idênticos a todos os backends: a divergência de tokenização é
    o risco nº 1 de a reprodução falhar sem erro visível (plano j).
    """
    bruto = tokenizador.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True,
        tokenize=True,
        enable_thinking=False,
    )
    return _como_lista_de_ids(bruto)


def conferir_fim_do_prompt(
    ids: Sequence[int], tokenizador: Any, id_think_fim: int = ID_THINK_FECHA
) -> None:
    """O prompt tem de terminar em `</think>` + quebra dupla de linha; senão a letra não é o
    primeiro token gerado e o score não significa P(A)."""
    ok = len(ids) >= 2 and ids[-2] == id_think_fim and tokenizador.decode([ids[-1]]) == "\n\n"
    if not ok:
        fim = list(ids[-3:])
        raise ErroInferenciaLocal(
            f"fim do prompt inesperado (últimos ids {fim}): esperado `</think>` "
            f"({id_think_fim}) seguido de uma quebra dupla de linha."
        )


def sha256_ids(ids: Sequence[int]) -> str:
    return hashlib.sha256(json.dumps([int(i) for i in ids]).encode("utf-8")).hexdigest()


def preparar_ids(
    pares: pd.DataFrame, template: Mapping[str, Any], tokenizador: Any
) -> pd.DataFrame:
    """Barreira de rótulo + prompt pela função única do 05 + ids + conferência do fim do prompt."""
    limpos = exigir_so_descricoes(pares)
    linhas = []
    for linha in limpos.itertuples(index=False):
        prompt = f05().formatar_par(template, linha.descricao_a, linha.descricao_b)
        ids = ids_do_prompt(tokenizador, prompt)
        conferir_fim_do_prompt(ids, tokenizador)
        linhas.append(
            {
                "id_par": linha.id_par,
                "ids": ids,
                "n_tokens_entrada": len(ids),
                "sha256_ids": sha256_ids(ids),
            }
        )
    return pd.DataFrame(linhas, columns=["id_par", "ids", "n_tokens_entrada", "sha256_ids"])


# ── registro por par, JSONL só-acrescenta e retomada ────────────────────────────────────────────


def _exigir_variante(variante: str) -> str:
    if variante not in METODOS_DAS_VARIANTES:
        raise ErroInferenciaLocal(
            f"variante {variante!r} desconhecida (válidas: {sorted(METODOS_DAS_VARIANTES)})."
        )
    return METODOS_DAS_VARIANTES[variante]


def registro_de_logits(
    logits: Sequence[float],
    *,
    id_par: str,
    conjunto: str,
    variante: str,
    ids: Sequence[int],
    hash_execucao: str,
    t_inicio: float,
    t_fim: float,
) -> dict[str, Any]:
    """Um registro por par a partir dos logits do VOCABULÁRIO INTEIRO do 1º token gerado.

    Sem rótulo e sem texto: só identificação, hashes, logits, score, massa e tempo.
    """
    _exigir_variante(variante)
    if t_fim < t_inicio:
        raise ValueError("t_fim anterior a t_inicio.")
    v = np.asarray(logits, dtype=float)
    ia, ib = IDS_AB
    lse = float(logsumexp(v))
    return {
        "id_par": id_par,
        "conjunto": conjunto,
        "variante": variante,
        "n_tokens_entrada": len(ids),
        "sha256_ids": sha256_ids(ids),
        "logit_a": float(v[ia]),
        "logit_b": float(v[ib]),
        "lp_a": float(v[ia] - lse),
        "lp_b": float(v[ib] - lse),
        "score": float(score_ab(v[ia], v[ib])),
        "massa_ab": massa_ab(v),
        "token_top": int(np.argmax(v)),
        "t_inicio": float(t_inicio),
        "t_fim": float(t_fim),
        "latencia_s": float(t_fim - t_inicio),
        "hash_execucao": hash_execucao,
    }


def ler_jsonl(caminho: Path) -> list[dict[str, Any]]:
    if not Path(caminho).is_file():
        return []
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    return [json.loads(linha) for linha in linhas if linha.strip()]


def anexar_jsonl(caminho: Path, registro: Mapping[str, Any]) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with Path(caminho).open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, sort_keys=True, ensure_ascii=False) + "\n")


def hash_execucao(parametros: Mapping[str, Any]) -> str:
    """Identifica a configuração de uma execução (variante, limiar, hashes dos insumos, dtype…)."""
    texto = json.dumps(parametros, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _da_execucao(
    registros: Sequence[Mapping[str, Any]], variante: str, conjunto: str
) -> list[Mapping[str, Any]]:
    return [r for r in registros if r["variante"] == variante and r["conjunto"] == conjunto]


def ids_pendentes(
    registros: Sequence[Mapping[str, Any]],
    ids: Sequence[str],
    variante: str,
    conjunto: str,
    hash_exec: str,
) -> list[str]:
    """Ids ainda sem registro nesta variante e conjunto. Recusa retomar com outro hash."""
    feitos = _da_execucao(registros, variante, conjunto)
    if any(r["hash_execucao"] != hash_exec for r in feitos):
        raise ErroInferenciaLocal(
            "retomada recusada: há registros desta variante e conjunto com outro hash_execucao "
            "(configuração diferente); use outro arquivo."
        )
    ja = {r["id_par"] for r in feitos}
    return [i for i in ids if i not in ja]


# ── pontuação e contrato do parquet externo ─────────────────────────────────────────────────────


def pontuar(
    registros: Sequence[Mapping[str, Any]], ids: Sequence[str], variante: str, conjunto: str
) -> pd.DataFrame:
    """Um score por id, na ordem dos ids. Falha alto: id faltando, duplicado, de fora ou NaN."""
    feitos = _da_execucao(registros, variante, conjunto)
    por_id: dict[str, float] = {}
    for r in feitos:
        if r["id_par"] in por_id:
            raise ErroInferenciaLocal(f"id_par duplicado nos registros: {r['id_par']!r}.")
        score = r["score"]
        if score is None or not math.isfinite(float(score)) or not (0.0 <= float(score) <= 1.0):
            raise ErroInferenciaLocal(f"score inválido para {r['id_par']!r}: {score!r}.")
        por_id[r["id_par"]] = float(score)
    esperados = list(ids)
    faltam = [i for i in esperados if i not in por_id]
    sobram = [i for i in por_id if i not in set(esperados)]
    if faltam:
        raise ErroInferenciaLocal(
            f"{len(faltam)} id(s) faltando nos registros (ex.: {faltam[0]!r})."
        )
    if sobram:
        raise ErroInferenciaLocal(f"{len(sobram)} id(s) fora do conjunto (ex.: {sobram[0]!r}).")
    return pd.DataFrame(
        {
            "id_par": esperados,
            "score": [por_id[i] for i in esperados],
            "tem_predicao": [True] * len(esperados),
        }
    )


def tabela_predicoes(
    pontuados: pd.DataFrame, conjunto: str, variante: str, limiar: float, hash_cfg: str
) -> pd.DataFrame:
    """Contrato de 9 colunas do harness; `predicao = score >= limiar` (limiar a priori)."""
    if conjunto not in CONJUNTOS:
        raise ValueError(f"conjunto deve ser um de {CONJUNTOS}.")
    metodo = _exigir_variante(variante)
    tem = pontuados["tem_predicao"].to_numpy(dtype=bool)
    score = pontuados["score"].to_numpy(dtype=float)
    return pd.DataFrame(
        {
            "id_par": pontuados["id_par"].to_numpy(),
            "fatia": FATIA,
            "conjunto": conjunto,
            "metodo": metodo,
            "score": score,
            "tem_predicao": tem,
            "limiar": float(limiar),
            "predicao": tem & (score >= limiar),
            "hash_config": hash_cfg,
        }
    )[list(COLUNAS_PREDICAO)]


def validar_predicoes_locais(predicoes: pd.DataFrame, ids: Sequence[str]) -> None:
    """Contrato do harness para métodos FORA de `METODOS_VALIDOS`: confere que `metodo` é de uma
    variante local e valida o resto com o próprio `harness.validar_predicoes`."""
    locais = set(METODOS_DAS_VARIANTES.values())
    achados = set(predicoes["metodo"].unique())
    if len(achados) != 1 or not achados <= locais:
        raise ValueError(f"metodo {sorted(achados)} fora das variantes locais {sorted(locais)}.")
    harness().validar_predicoes(predicoes.assign(metodo="llama_zero_shot"), ids)


def caminho_predicoes(raiz: Path, conjunto: str, variante: str) -> Path:
    if conjunto not in CONJUNTOS:
        raise ValueError(f"conjunto deve ser um de {CONJUNTOS}.")
    metodo = _exigir_variante(variante)
    return Path(raiz) / PASTA_PREDICOES / f"{FATIA}_{conjunto}_{metodo}.parquet"


def gravar_predicoes_locais(predicoes: pd.DataFrame, ids: Sequence[str], caminho: Path) -> None:
    """Valida e grava ordenado por id_par; nunca sobrescreve (um número, uma vez)."""
    validar_predicoes_locais(predicoes, ids)
    caminho = Path(caminho)
    if caminho.exists():
        raise FileExistsError(f"{caminho} já existe (um número, uma vez).")
    tabela = predicoes[list(COLUNAS_PREDICAO)].sort_values("id_par").reset_index(drop=True)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        tabela.to_parquet(temporario, index=False)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


# ── equivalência L0 × L1 (precondição de tudo; critérios PROPOSTOS, pré-registro seção 2) ───────


def _correlacao(x: np.ndarray, y: np.ndarray, metodo: str) -> float | None:
    """Pearson ou Spearman (scipy; Spearman com postos médios nos empates). Sem variação: None."""
    if np.std(x) == 0 or np.std(y) == 0:
        return None
    teste = pearsonr if metodo == "pearson" else spearmanr
    return float(teste(x, y).statistic)


def equivalencia(
    l0: pd.DataFrame,
    l1: pd.DataFrame,
    massas: pd.DataFrame,
    limiar: float,
    k: int,
    *,
    adaptador_difere_do_base: bool,
) -> dict[str, Any]:
    """Compara o L0 (fração de K amostras, `id_par` e `score`) com o L1 (P(A) exato) e a massa de
    A+B (`id_par` e `massa_ab`). Os insumos são alinhados por `id_par`, nunca pela ordem."""
    conjuntos = [set(d["id_par"]) for d in (l0, l1, massas)]
    comprimentos = [len(d) for d in (l0, l1, massas)]
    if not (conjuntos[0] == conjuntos[1] == conjuntos[2]) or len(set(comprimentos)) != 1:
        raise ErroInferenciaLocal("os ids do L0, do L1 e das massas não são os mesmos (e únicos).")
    ordem = sorted(conjuntos[0])
    s0 = l0.set_index("id_par")["score"].loc[ordem].to_numpy(dtype=float)
    p = l1.set_index("id_par")["score"].loc[ordem].to_numpy(dtype=float)
    massa = massas.set_index("id_par")["massa_ab"].loc[ordem].to_numpy(dtype=float)

    contagens = s0 * k
    if np.any(np.abs(contagens - np.round(contagens)) > 1e-9):
        raise ErroInferenciaLocal(
            f"o score do L0 deve ser múltiplo de 1/{k} (fração de {k} amostras)."
        )
    contagens_int = np.round(contagens).astype(int)

    pvalores = [
        pvalor_binomial_bilateral(int(c), k, float(pi))
        for c, pi in zip(contagens_int, p, strict=True)
    ]
    n_extremos = int(sum(pv < LIMITE_PVALOR_EXTREMO for pv in pvalores))

    dif = np.abs(s0 - p)
    dif_obs = float(np.mean(dif))
    dif_esp = diferenca_esperada(p.tolist(), k)
    razao = (1.0 if dif_obs == 0 else math.inf) if dif_esp == 0 else dif_obs / dif_esp

    kmin = contagem_minima(limiar, k)
    decisoes_obs = int(np.sum((contagens_int >= kmin) != (p >= limiar)))
    qs = probabilidades_de_discordancia(p.tolist(), limiar, k)
    ic = intervalo_poisson_binomial(qs, NIVEL_IC_DECISOES)

    criterios = {
        "pvalores_extremos": bool(n_extremos <= MAX_PVALORES_EXTREMOS),
        "razao_diferenca": bool(razao <= MAX_RAZAO_DIFERENCA),
        "decisoes_no_ic": bool(ic[0] <= decisoes_obs <= ic[1]),
        "massa_ab": bool(float(np.min(massa)) >= MIN_MASSA_AB),
        "adaptador_difere_do_base": bool(adaptador_difere_do_base),
    }
    return {
        "n_pares": len(ordem),
        "n_pvalor_menor_que_0_001": n_extremos,
        "dif_media_obs": dif_obs,
        "dif_max_obs": float(np.max(dif)),
        "dif_media_esp": dif_esp,
        "razao_dif": float(razao),
        "decisoes_obs": decisoes_obs,
        "decisoes_esp": float(sum(qs)),
        "decisoes_ic99": ic,
        "pearson": _correlacao(s0, p, "pearson"),
        "spearman": _correlacao(s0, p, "spearman"),
        "massa_minima": float(np.min(massa)),
        "adaptador_difere_do_base": bool(adaptador_difere_do_base),
        "criterios": criterios,
        "aceita_h1": bool(all(criterios.values())),
    }


# ── adaptador: chaves e layout (Python puro, só lê o cabeçalho do safetensors) ──────────────────

PREFIXO_PEFT = "base_model.model."
SUFIXOS_LORA = (".lora_A.weight", ".lora_B.weight")


def chaves_do_adaptador(caminho: Path) -> list[str]:
    """Nomes dos tensores do `adapter_model.safetensors`, lidos só do cabeçalho (sem carregar)."""
    with Path(caminho).open("rb") as arquivo:
        tamanho = int.from_bytes(arquivo.read(8), "little")
        cabecalho = json.loads(arquivo.read(tamanho))
    return [k for k in cabecalho if k != "__metadata__"]


def modulos_do_adaptador(chaves: Sequence[str]) -> list[str]:
    """Caminhos dos módulos que o adaptador altera (sem o prefixo do PEFT nem o sufixo LoRA)."""
    modulos: dict[str, None] = {}
    for chave in chaves:
        sufixo = next((s for s in SUFIXOS_LORA if chave.endswith(s)), None)
        if sufixo is None or not chave.startswith(PREFIXO_PEFT):
            raise ErroInferenciaLocal(f"chave de adaptador fora do padrão PEFT/LoRA: {chave!r}.")
        modulos[chave[len(PREFIXO_PEFT) : -len(sufixo)]] = None
    return list(modulos)


def layout_do_adaptador(chaves: Sequence[str]) -> str:
    """`multimodal` (`model.language_model.layers…`, checkpoint treinado sobre o ForConditional-
    Generation) ou `texto` (`model.layers…`). Carregar a base com a classe errada faz o PEFT
    ignorar o adaptador SEM erro (o modelo roda como a base): por isso o layout é conferido."""
    modulos = modulos_do_adaptador(chaves)
    multimodal = any(m.startswith("model.language_model.layers.") for m in modulos)
    texto = any(m.startswith("model.layers.") for m in modulos)
    if multimodal == texto:
        raise ErroInferenciaLocal("layout do adaptador não identificado (nem um, nem outro).")
    return "multimodal" if multimodal else "texto"


def comparar_modulos(
    esperados: Sequence[str], achados: Sequence[str]
) -> tuple[list[str], list[str]]:
    """(faltam no modelo, sobram no modelo): o adaptador só vale se os dois conjuntos coincidem."""
    e, a = set(esperados), set(achados)
    return sorted(e - a), sorted(a - e)


# ── backends reais (importação preguiçosa: o módulo importa sem torch nem mlx) ──────────────────


def _memoria_pico_mb_mps() -> float | None:
    import torch

    if not torch.backends.mps.is_available():
        return None
    return float(torch.mps.driver_allocated_memory()) / 1e6


class BackendTransformers:
    """transformers + PEFT. Devolve os logits do VOCABULÁRIO INTEIRO do 1º token gerado.

    Carrega a base com a classe que casa com o layout do adaptador, aplica o adaptador com
    `PeftModel.from_pretrained` e confere que ele realmente entrou (módulos, `lora_B` não nulo).
    `use_cache=False` e `logits_to_keep=1`: só o último token vira logits (nada de gerar texto).
    """

    def __init__(
        self,
        base: Path,
        adaptador: Path | None = None,
        *,
        dispositivo: str = "mps",
        dtype: str = "bfloat16",
        autocast_adapter_dtype: bool = True,
    ) -> None:
        import torch
        import transformers

        self._torch = torch
        self.dispositivo = dispositivo
        self.dtype = dtype
        self.autocast_adapter_dtype = autocast_adapter_dtype
        self.adaptador = adaptador
        self.layout: str | None = None
        self.modulos_esperados: list[str] = []
        tipo = getattr(torch, dtype)
        if adaptador is not None:
            chaves = chaves_do_adaptador(Path(adaptador) / "adapter_model.safetensors")
            self.layout = layout_do_adaptador(chaves)
            self.modulos_esperados = modulos_do_adaptador(chaves)
        classe = (
            transformers.Qwen3_5ForCausalLM
            if self.layout == "texto"
            else transformers.Qwen3_5ForConditionalGeneration
        )
        modelo: Any = classe.from_pretrained(str(base), dtype=tipo)
        if adaptador is not None:
            from peft import PeftModel

            modelo = PeftModel.from_pretrained(
                modelo, str(adaptador), autocast_adapter_dtype=autocast_adapter_dtype
            )
        self.modelo = modelo.to(dispositivo).eval()
        self.diagnostico = self._conferir_adaptador() if adaptador is not None else None

    def _conferir_adaptador(self) -> dict[str, Any]:
        """Falha alto se o adaptador não entrou como esperado."""
        achados, b_zerados = [], []
        for nome, modulo in self.modelo.named_modules():
            if hasattr(modulo, "lora_A") and "default" in modulo.lora_A:
                achados.append(nome[len(PREFIXO_PEFT) :] if nome.startswith(PREFIXO_PEFT) else nome)
                if float(modulo.lora_B["default"].weight.abs().sum()) == 0.0:
                    b_zerados.append(nome)
        faltam, sobram = comparar_modulos(self.modulos_esperados, achados)
        if faltam or sobram or b_zerados:
            raise ErroInferenciaLocal(
                f"adaptador não aplicado como esperado: {len(faltam)} módulo(s) faltando "
                f"(ex.: {faltam[:1]}), {len(sobram)} a mais (ex.: {sobram[:1]}), "
                f"{len(b_zerados)} com lora_B nulo."
            )
        return {"n_modulos": len(achados), "layout": self.layout}

    def logits(self, ids: Sequence[int], *, sem_adaptador: bool = False) -> np.ndarray:
        torch = self._torch
        entrada = torch.tensor([list(ids)], device=self.dispositivo)
        with torch.inference_mode():
            if sem_adaptador:
                with self.modelo.disable_adapter():
                    saida = self.modelo(input_ids=entrada, use_cache=False, logits_to_keep=1)
            else:
                saida = self.modelo(input_ids=entrada, use_cache=False, logits_to_keep=1)
        return saida.logits[0, -1].float().cpu().numpy()

    def memoria_pico_mb(self) -> float | None:
        return _memoria_pico_mb_mps() if self.dispositivo == "mps" else None

    def mesclar_e_salvar(
        self, destino: Path, tokenizador: Any, dtype_salvo: str | None = None
    ) -> None:
        """Funde o LoRA nos pesos (`merge_and_unload`, no dtype carregado) e grava o modelo e o
        tokenizador; `dtype_salvo` converte DEPOIS da fusão (fundir em float32, gravar bf16)."""
        if self.adaptador is None:
            raise ErroInferenciaLocal("não há adaptador para mesclar.")
        mesclado = self.modelo.merge_and_unload()
        if dtype_salvo is not None:
            mesclado = mesclado.to(getattr(self._torch, dtype_salvo))
        Path(destino).mkdir(parents=True, exist_ok=True)
        mesclado.save_pretrained(str(destino))
        tokenizador.save_pretrained(str(destino))


class BackendMLX:
    """mlx-lm (modelo já convertido, mesclado e, se for o caso, quantizado). Batch 1."""

    def __init__(self, caminho: Path) -> None:
        import mlx.core as mx
        from mlx_lm import load

        self._mx = mx
        self.caminho = Path(caminho)
        self.modelo = load(str(caminho))[0]

    def logits(self, ids: Sequence[int]) -> np.ndarray:
        mx = self._mx
        saida = self.modelo(mx.array([list(ids)]))
        ultimo = saida[0, -1].astype(mx.float32)
        mx.eval(ultimo)
        return np.array(ultimo)

    def memoria_pico_mb(self) -> float:
        return float(self._mx.get_peak_memory()) / 1e6


def converter_para_mlx(
    origem: Path, destino: Path, *, bits: int | None = None, grupo: int = 64
) -> None:
    """`mlx_lm.convert`: bf16 se `bits` for None; senão quantiza (afim, grupos de `grupo`)."""
    from mlx_lm import convert

    if bits is None:
        convert(str(origem), str(destino), dtype="bfloat16")
    else:
        convert(
            str(origem),
            str(destino),
            dtype="bfloat16",  # sem isto o mlx-lm carrega em float32 e só a quantização difere
            quantize=True,
            q_bits=bits,
            q_group_size=grupo,
        )


# ── execução: um registro por par, retomável ────────────────────────────────────────────────────


def inferir(
    backend: Any,
    ids_por_par: pd.DataFrame,
    *,
    conjunto: str,
    variante: str,
    caminho_jsonl: Path,
    hash_exec: str,
    relogio: Any = None,
) -> int:
    """Roda os pares ainda sem registro e acrescenta um JSONL por par. Devolve quantos rodou.

    `ids_por_par` vem de `preparar_ids` (já passou pela barreira de rótulo). O relógio é
    monotônico; o `backend.logits` devolve numpy, o que força a sincronização da GPU antes de t_fim.
    """
    relogio = relogio or time.perf_counter
    registros = ler_jsonl(caminho_jsonl)
    pendentes = set(
        ids_pendentes(registros, list(ids_por_par["id_par"]), variante, conjunto, hash_exec)
    )
    n = 0
    for linha in ids_por_par.itertuples(index=False):
        if linha.id_par not in pendentes:
            continue
        t0 = relogio()
        logits = backend.logits(linha.ids)
        t1 = relogio()
        registro = registro_de_logits(
            logits,
            id_par=linha.id_par,
            conjunto=conjunto,
            variante=variante,
            ids=linha.ids,
            hash_execucao=hash_exec,
            t_inicio=t0,
            t_fim=t1,
        )
        anexar_jsonl(caminho_jsonl, registro)
        n += 1
    return n


# ── energia: powermetrics (plist) → potência incremental por par ────────────────────────────────
#
# `sudo powermetrics -f plist --samplers cpu_power,gpu_power -i 1000` imprime um plist por amostra,
# separados por NUL. As chaves (`processor.cpu_power`/`gpu_power`/`ane_power`/`combined_power`, em
# mW) foram escritas de memória do formato do macOS: o parser falha alto listando as chaves que
# achou, e a 1ª medição real (a de 3 s do roteiro) as confirma antes de qualquer uso. O
# powermetrics diz que os valores são ESTIMADOS: tudo aqui é estimativa, não medida de tomada.


def _potencias_do_plist(registro: Mapping[str, Any]) -> dict[str, float]:
    proc = registro.get("processor", {})
    achadas = {
        nome: float(proc[chave]) / 1000.0  # mW → W
        for nome, chave in (
            ("cpu", "cpu_power"),
            ("gpu", "gpu_power"),
            ("ane", "ane_power"),
            ("total", "combined_power"),
        )
        if chave in proc
    }
    if "total" not in achadas:
        raise ErroInferenciaLocal(
            "plist do powermetrics sem `processor.combined_power`; chaves de `processor`: "
            f"{sorted(proc)[:20]}."
        )
    return achadas


def ler_powermetrics(caminho: Path) -> pd.DataFrame:
    """Uma linha por amostra: instante FINAL (epoch s), duração (s) e potências (W)."""
    linhas = []
    for pedaco in Path(caminho).read_bytes().split(b"\x00"):
        if not pedaco.strip():
            continue
        registro = plistlib.loads(pedaco)
        carimbo = registro["timestamp"]
        fim = (carimbo if carimbo.tzinfo else carimbo.replace(tzinfo=UTC)).timestamp()
        duracao = float(registro["elapsed_ns"]) / 1e9
        linhas.append({"fim_s": fim, "duracao_s": duracao} | _potencias_do_plist(registro))
    if not linhas:
        raise ErroInferenciaLocal(f"nenhuma amostra de powermetrics em {caminho}.")
    return pd.DataFrame(linhas).sort_values("fim_s").reset_index(drop=True)


def _media_ponderada(amostras: pd.DataFrame, coluna: str) -> float:
    return float(np.average(amostras[coluna], weights=amostras["duracao_s"]))


def energia_da_janela(
    amostras: pd.DataFrame,
    inicio: float,
    fim: float,
    n_pares: int,
    *,
    inicio_processo: float | None = None,
    margem_s: float = 5.0,
) -> dict[str, Any]:
    """Potência média DENTRO da janela de inferência menos a média em repouso (antes e depois,
    longe da janela por `margem_s`). Só entram amostras inteiras dentro de cada trecho."""
    ini_amostra = amostras["fim_s"] - amostras["duracao_s"]
    dentro = amostras[(ini_amostra >= inicio) & (amostras["fim_s"] <= fim)]
    # o repouso de antes termina quando o PROCESSO começou (a carga do modelo não é repouso)
    corte_antes = (inicio if inicio_processo is None else inicio_processo) - margem_s
    repouso = amostras[(amostras["fim_s"] <= corte_antes) | (ini_amostra >= fim + margem_s)]
    if dentro.empty:
        raise ErroInferenciaLocal("nenhuma amostra inteira dentro da janela de inferência.")
    if len(repouso) < 10:
        raise ErroInferenciaLocal(
            f"só {len(repouso)} amostra(s) de repouso (precisa de >= 10): meça o repouso antes e "
            "depois, como no roteiro."
        )
    duracao = fim - inicio
    p_janela = _media_ponderada(dentro, "total")
    p_repouso = _media_ponderada(repouso, "total")
    incremental = max(p_janela - p_repouso, 0.0)
    return {
        "n_pares": n_pares,
        "duracao_s": duracao,
        "tempo_por_par_s": duracao / n_pares,
        "n_amostras_janela": len(dentro),
        "n_amostras_repouso": len(repouso),
        "potencia_janela_w": p_janela,
        "potencia_repouso_w": p_repouso,
        "potencia_incremental_w": incremental,
        "energia_por_par_wh": energia_por_par_wh(incremental, duracao / n_pares),
        "cobertura_da_janela": float(dentro["duracao_s"].sum() / duracao),
    }


def gravar_janela(
    caminho: Path, *, inicio: float, fim: float, n_pares: int, variante: str, conjunto: str,
    memoria_pico_mb: float | None, inicio_processo: float | None = None,
) -> None:  # fmt: skip
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    corpo = {
        "variante": variante,
        "conjunto": conjunto,
        "n_pares": n_pares,
        "processo_inicio_epoch_s": inicio if inicio_processo is None else inicio_processo,
        "inicio_epoch_s": inicio,
        "fim_epoch_s": fim,
        "inicio_iso": datetime.fromtimestamp(inicio, UTC).isoformat(),
        "fim_iso": datetime.fromtimestamp(fim, UTC).isoformat(),
        "memoria_pico_mb": memoria_pico_mb,
    }
    caminho.write_text(json.dumps(corpo, indent=2), encoding="utf-8")


def executar_energia(args: argparse.Namespace) -> dict[str, Any]:
    janela = json.loads(Path(args.janela).read_text(encoding="utf-8"))
    r = energia_da_janela(
        ler_powermetrics(args.powermetrics),
        janela["inicio_epoch_s"], janela["fim_epoch_s"], janela["n_pares"],
        inicio_processo=janela.get("processo_inicio_epoch_s"),
    )  # fmt: skip
    r |= {"variante": janela["variante"], "conjunto": janela["conjunto"]}
    destino = Path(args.janela).with_name(f"energia_{janela['conjunto']}_{janela['variante']}.json")
    destino.write_text(json.dumps(r, indent=2), encoding="utf-8")
    return r


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────

BASE_PADRAO = Path("~/tcc-local-inferencia/base")
ADAPTADOR_PADRAO = Path("~/tcc-local-inferencia/adaptador_final/weights")
MESCLADO_PADRAO = Path("~/tcc-local-inferencia/mesclado")
PASTA_SAIDA = Path("resultados/inferencia_local")
PREREGISTRO = Path("docs/preregistro_inferencia_local_2026-12-06.md")
TEMPLATE = Path("configs/template_prompt_pxp.yaml")
SHA_ADAPTADOR_FINAL = "ff90bf2b5a922054ea50b6ff95f546401fadce593dded70b2c7c88f8d5fa2fde"
SEED_FUMACA = 20261206
_APROVADO = re.compile(r"^Autor: \*\*aprovado em \d{4}-\d{2}-\d{2}", re.MULTILINE)


def sha256_arquivo(caminho: Path) -> str:
    resumo = hashlib.sha256()
    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            resumo.update(bloco)
    return resumo.hexdigest()


def exigir_preregistro_aprovado(raiz: Path) -> None:
    """O teste só é tocado depois de o autor registrar a aprovação na seção 7 do pré-registro."""
    caminho = Path(raiz) / PREREGISTRO
    if not caminho.is_file() or not _APROVADO.search(caminho.read_text(encoding="utf-8")):
        raise ErroInferenciaLocal(
            "o teste está bloqueado: o pré-registro não tem a linha "
            "`Autor: **aprovado em AAAA-MM-DD**` na seção 7."
        )


def pares_da_validacao(raiz: Path) -> pd.DataFrame:
    vi = f05().validacao_na_blocagem(Path(raiz))
    return exigir_so_descricoes(vi.pares[list(COLUNAS_ENVIADAS)])


def pares_do_teste(raiz: Path) -> pd.DataFrame:
    bruto = f05().ler_teste_sem_rotulo(Path(raiz))
    return exigir_so_descricoes(bruto[list(COLUNAS_ENVIADAS)])


def _tokenizador(base: Path) -> Any:
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(str(Path(base).expanduser()))


def _template(raiz: Path) -> dict[str, Any]:
    return f05().carregar_template(Path(raiz) / TEMPLATE)


def _versoes() -> dict[str, str]:
    import importlib.metadata as md

    nomes = ("torch", "transformers", "peft", "mlx", "mlx-lm", "safetensors", "scipy", "numpy")
    achadas = {}
    for nome in nomes:
        try:
            achadas[nome] = md.version(nome)
        except md.PackageNotFoundError:
            achadas[nome] = "ausente"
    achadas["python"] = sys.version.split()[0]
    return achadas


def verificar_ambiente(raiz: Path, base: Path, adaptador: Path) -> dict[str, Any]:
    """Confere versões, dispositivo, tokenizador (ids de A e B, fim do prompt) e o adaptador."""
    base, adaptador = Path(base).expanduser(), Path(adaptador).expanduser()
    tok = _tokenizador(base)
    ids_ab = tuple(tok.convert_tokens_to_ids(["A", "B"]))
    if ids_ab != IDS_AB:
        raise ErroInferenciaLocal(f"ids de A e B no tokenizador: {ids_ab}; esperado {IDS_AB}.")
    exemplo = ids_do_prompt(tok, "exemplo")
    conferir_fim_do_prompt(exemplo, tok)
    chaves = chaves_do_adaptador(adaptador / "adapter_model.safetensors")
    sha = sha256_arquivo(adaptador / "adapter_model.safetensors")
    info: dict[str, Any] = {
        "versoes": _versoes(),
        "ids_ab": list(ids_ab),
        "layout_do_adaptador": layout_do_adaptador(chaves),
        "n_modulos_do_adaptador": len(modulos_do_adaptador(chaves)),
        "sha256_adaptador": sha,
        "adaptador_e_o_final": sha == SHA_ADAPTADOR_FINAL,
        "sha256_template": sha256_arquivo(Path(raiz) / TEMPLATE),
    }
    import torch

    info["mps"] = bool(torch.backends.mps.is_available())
    return info


def _l0_da_validacao(raiz: Path) -> dict[str, float]:
    caminho = (
        Path(raiz) / "resultados/predicoes/produto_produto_validacao_cross_encoder_lora.parquet"
    )
    tabela = pd.read_parquet(caminho, columns=["id_par", "score"])
    return {str(i): float(s) for i, s in zip(tabela["id_par"], tabela["score"], strict=True)}


def fumaca(
    raiz: Path,
    base: Path,
    adaptador: Path,
    *,
    n: int,
    dispositivo: str,
    dtype: str,
    altos_a_partir_de: float | None = None,
) -> dict[str, Any]:
    """T6: n pares da VALIDAÇÃO (nunca o teste): o adaptador entrou, muda a saída, a massa está em
    {A, B}, e o score local bate com o do L0 dentro do ruído binomial do L0 (K = 64)."""
    raiz, base, adaptador = Path(raiz), Path(base).expanduser(), Path(adaptador).expanduser()
    pares = pares_da_validacao(raiz)
    sorteio = np.random.default_rng(SEED_FUMACA).choice(len(pares), size=n, replace=False)
    l0 = _l0_da_validacao(raiz)
    escolhidos = set(sorteio.tolist())
    if (
        altos_a_partir_de is not None
    ):  # pares em que o L0 já mostra A (só o score do L0, sem rótulo)
        escolhidos |= {
            i for i, id_par in enumerate(pares["id_par"].astype(str))
            if l0.get(id_par, 0.0) >= altos_a_partir_de
        }  # fmt: skip
    amostra = pares.iloc[sorted(escolhidos)].reset_index(drop=True)
    ids_df = preparar_ids(amostra, _template(raiz), _tokenizador(base))
    backend = BackendTransformers(base, adaptador, dispositivo=dispositivo, dtype=dtype)
    sufixo = f"n{n}" + (f"_l0ge{altos_a_partir_de}" if altos_a_partir_de is not None else "")
    caminho = Path(raiz) / PASTA_SAIDA / "fumaca" / f"logits_{adaptador.parent.name}_{sufixo}.jsonl"
    hash_exec = hash_execucao(
        {
            "fumaca": True,
            "dispositivo": dispositivo,
            "dtype": dtype,
            "n": n,
            "seed": SEED_FUMACA,
            "altos": altos_a_partir_de,
            "sha_adaptador": sha256_arquivo(adaptador / "adapter_model.safetensors"),
        }
    )
    inferir(
        backend, ids_df, conjunto="validacao", variante="L1", caminho_jsonl=caminho,
        hash_exec=hash_exec,
    )  # fmt: skip
    linhas = []
    for r in ler_jsonl(caminho):
        if r["hash_execucao"] != hash_exec:
            continue
        ids = ids_df.loc[ids_df["id_par"] == r["id_par"], "ids"].iloc[0]
        sem = backend.logits(ids, sem_adaptador=True)
        diff_ab = abs((r["logit_a"] - r["logit_b"]) - float(sem[IDS_AB[0]] - sem[IDS_AB[1]]))
        s_l0 = l0.get(r["id_par"])
        linha = {
            "id_par": r["id_par"], "score_l1": r["score"], "score_l0": s_l0,
            "massa_ab": r["massa_ab"], "latencia_s": r["latencia_s"],
            "n_tokens": r["n_tokens_entrada"], "adaptador_muda_logit_ab_em": diff_ab,
        }  # fmt: skip
        if s_l0 is not None:
            linha["pvalor_l0"] = pvalor_binomial_bilateral(
                round(s_l0 * K_AMOSTRAS_L0), K_AMOSTRAS_L0, r["score"]
            )
        linhas.append(linha)
    resumo = {
        "n": len(linhas),
        "pares": linhas,
        "massa_ab_minima": min(x["massa_ab"] for x in linhas),
        "adaptador_muda_logit_ab_min": min(x["adaptador_muda_logit_ab_em"] for x in linhas),
        "latencia_media_s": float(np.mean([x["latencia_s"] for x in linhas])),
        "memoria_pico_mb": backend.memoria_pico_mb(),
        "diagnostico_adaptador": backend.diagnostico,
        "versoes": _versoes(),
    }
    destino = Path(raiz) / PASTA_SAIDA / "fumaca" / f"resumo_{adaptador.parent.name}_{sufixo}.json"
    destino.write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    return resumo


def mesclar(raiz: Path, base: Path, adaptador: Path, destino: Path) -> Path:
    """Funde o LoRA em float32 na CPU (a fusão mais fiel) e grava em `destino` em bfloat16."""
    base, adaptador, destino = (Path(x).expanduser() for x in (base, adaptador, destino))
    if destino.exists() and any(destino.iterdir()):
        raise ErroInferenciaLocal(f"{destino} já existe e não está vazio.")
    backend = BackendTransformers(base, adaptador, dispositivo="cpu", dtype="float32")
    backend.mesclar_e_salvar(destino, _tokenizador(base), dtype_salvo="bfloat16")
    return destino


def _backend_da_variante(variante: str, args: argparse.Namespace) -> Any:
    _exigir_variante(variante)
    if variante == "L1":
        return BackendTransformers(
            Path(args.base).expanduser(), Path(args.adaptador).expanduser(),
            dispositivo=args.dispositivo, dtype=args.dtype,
        )  # fmt: skip
    if variante == "L1m":
        return BackendTransformers(
            Path(args.mesclado).expanduser(), None, dispositivo=args.dispositivo, dtype=args.dtype
        )
    if variante in {"M16", "M8", "M4"}:
        return BackendMLX(Path(args.mlx_dir).expanduser())
    raise ErroInferenciaLocal(f"variante {variante} ainda sem backend implementado.")


def impressao_digital_da_pasta(pasta: Path) -> str:
    """sha256 de todos os `*.safetensors` e do `config.json`, em ordem: identifica um modelo
    mesclado ou convertido (um MLX quantizado não tem outro rótulo que o amarre aos pesos)."""
    pasta = Path(pasta)
    arquivos = sorted(pasta.glob("*.safetensors")) + [pasta / "config.json"]
    resumo = hashlib.sha256()
    for arquivo in arquivos:
        if not arquivo.is_file():
            raise ErroInferenciaLocal(f"{arquivo} não existe; a pasta do modelo está incompleta.")
        resumo.update(arquivo.name.encode() + b"\0" + sha256_arquivo(arquivo).encode())
    return resumo.hexdigest()


def _pasta_do_modelo(variante: str, args: argparse.Namespace) -> Path | None:
    if variante == "L1m":
        return Path(args.mesclado).expanduser()
    if variante in {"M16", "M8", "M4"}:
        if args.mlx_dir is None:
            raise ErroInferenciaLocal(f"a variante {variante} exige --mlx-dir.")
        return Path(args.mlx_dir).expanduser()
    return None


def _hash_da_variante(variante: str, args: argparse.Namespace) -> str:
    pasta = _pasta_do_modelo(variante, args)
    return hash_execucao(
        {
            "variante": variante,
            "limiar": LIMIAR_CONGELADO,
            "dtype": args.dtype,
            "dispositivo": args.dispositivo,
            "sha_adaptador": sha256_arquivo(
                Path(args.adaptador).expanduser() / "adapter_model.safetensors"
            ),
            "sha_template": sha256_arquivo(Path(args.raiz) / TEMPLATE),
            "modelo_local": impressao_digital_da_pasta(pasta) if pasta else None,
        }
    )


def _pares_do_conjunto(raiz: Path, conjunto: str) -> pd.DataFrame:
    if conjunto == "teste":
        exigir_preregistro_aprovado(raiz)
        return pares_do_teste(raiz)
    return pares_da_validacao(raiz)


def executar_inferir(args: argparse.Namespace) -> int:
    inicio_processo = time.time()
    raiz = Path(args.raiz)
    pares = _pares_do_conjunto(raiz, args.conjunto)
    ids_df = preparar_ids(pares, _template(raiz), _tokenizador(args.base))
    caminho = raiz / PASTA_SAIDA / f"logits_{args.conjunto}_{args.variante}.jsonl"
    hash_exec = _hash_da_variante(args.variante, args)
    backend = _backend_da_variante(args.variante, args)  # a carga do modelo fica fora da janela
    inicio = time.time()
    n = inferir(
        backend,
        ids_df,
        conjunto=args.conjunto,
        variante=args.variante,
        caminho_jsonl=caminho,
        hash_exec=hash_exec,
    )
    fim = time.time()
    if n:
        gravar_janela(
            raiz / PASTA_SAIDA / "energia" / f"janela_{args.conjunto}_{args.variante}.json",
            inicio=inicio, fim=fim, n_pares=n, variante=args.variante, conjunto=args.conjunto,
            memoria_pico_mb=backend.memoria_pico_mb(), inicio_processo=inicio_processo,
        )  # fmt: skip
    return n


def executar_gravar(args: argparse.Namespace) -> Path:
    raiz = Path(args.raiz)
    pares = _pares_do_conjunto(raiz, args.conjunto)
    ids = sorted(pares["id_par"].astype(str))
    caminho = raiz / PASTA_SAIDA / f"logits_{args.conjunto}_{args.variante}.jsonl"
    hash_exec = _hash_da_variante(args.variante, args)
    pontuados = pontuar(ler_jsonl(caminho), ids, args.variante, args.conjunto)
    tabela = tabela_predicoes(pontuados, args.conjunto, args.variante, LIMIAR_CONGELADO, hash_exec)
    destino = caminho_predicoes(raiz, args.conjunto, args.variante)
    gravar_predicoes_locais(tabela, ids, destino)
    return destino


def _argumentos(argv: Sequence[str]) -> argparse.Namespace:
    pai = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    pai.add_argument("--raiz", type=Path, default=Path("."))
    pai.add_argument("--base", type=Path, default=BASE_PADRAO)
    pai.add_argument("--adaptador", type=Path, default=ADAPTADOR_PADRAO)
    pai.add_argument("--mesclado", type=Path, default=MESCLADO_PADRAO)
    pai.add_argument("--dispositivo", default="mps")
    pai.add_argument("--dtype", default="bfloat16")
    sub = pai.add_subparsers(dest="comando", required=True)
    sub.add_parser("verificar-ambiente")
    f = sub.add_parser("fumaca", help="n pares da validação (nunca o teste)")
    f.add_argument("--n", type=int, default=5)
    f.add_argument("--altos-a-partir-de", type=float, default=None, metavar="SCORE_L0")
    sub.add_parser("mesclar", help="funde o LoRA (float32, CPU) em --mesclado")
    c = sub.add_parser("converter", help="mesclado → MLX (bits 16, 8 ou 4)")
    c.add_argument("--bits", type=int, choices=(16, 8, 4), required=True)
    c.add_argument("--destino", type=Path, required=True)
    e = sub.add_parser("energia", help="powermetrics (plist) + janela da inferência → W e Wh/par")
    e.add_argument("--powermetrics", type=Path, required=True)
    e.add_argument("--janela", type=Path, required=True)
    for nome in ("inferir", "gravar"):
        q = sub.add_parser(nome)
        q.add_argument("--conjunto", choices=CONJUNTOS, required=True)
        q.add_argument("--variante", choices=sorted(METODOS_DAS_VARIANTES), required=True)
        q.add_argument("--mlx-dir", type=Path, default=None)
    return pai.parse_args(argv)


def principal(argv: Sequence[str] | None = None) -> int:
    args = _argumentos(sys.argv[1:] if argv is None else argv)
    raiz = Path(args.raiz)
    try:
        if args.comando == "verificar-ambiente":
            print(json.dumps(verificar_ambiente(raiz, args.base, args.adaptador), indent=2))
        elif args.comando == "fumaca":
            r = fumaca(raiz, args.base, args.adaptador, n=args.n, dispositivo=args.dispositivo,
                       dtype=args.dtype,
                       altos_a_partir_de=args.altos_a_partir_de)  # fmt: skip
            print(json.dumps({k: v for k, v in r.items() if k != "pares"}, indent=2))
            for x in r["pares"]:
                print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()})
        elif args.comando == "mesclar":
            print(mesclar(raiz, args.base, args.adaptador, args.mesclado))
        elif args.comando == "converter":
            bits = None if args.bits == 16 else args.bits
            converter_para_mlx(Path(args.mesclado).expanduser(), args.destino.expanduser(),
                               bits=bits)  # fmt: skip
        elif args.comando == "inferir":
            print(f"{executar_inferir(args)} par(es) novo(s).")
        elif args.comando == "gravar":
            print(executar_gravar(args))
        elif args.comando == "energia":
            print(json.dumps(executar_energia(args), indent=2))
    except ErroInferenciaLocal as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
