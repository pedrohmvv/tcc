"""
harness_avaliacao.py — Harness de avaliação congelado (specs 002 e 004)
=======================================================================

Módulo auxiliar fora da numeração 01–06: escrito uma vez e reutilizado sem duplicação pelos scripts
04, 05 e 06 (spec 002, RNF; skill avaliacao-baselines). Não conhece nenhum método nem lê os
conjuntos de dados: a única E/S é o contrato do arquivo de predições, a config de avaliação e o
registro de congelamento. Sem dependência pesada. Não toca nas colunas do matcher ALTA
(ADR-0010/0011).

Status: T1 a T7 implementadas (contagens, estimador estratificado, limiar, McNemar e bootstrap,
Recall@K/MRR, contrato de predições, congelamento por hash).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple, TypedDict

import numpy as np
import pandas as pd
import yaml
from scipy.stats import binomtest

_NAN = float("nan")


class Confusao(NamedTuple):
    """Matriz de confusão binária. Com pesos, os campos são somas de pesos (float)."""

    tp: float
    fp: float
    fn: float
    tn: float


def _como_booleano(valores: object, nome: str) -> np.ndarray:
    """Converte para array 1-D de bool; qualquer coisa que não seja booleano de verdade falha."""
    arr = np.asarray(valores)
    if arr.ndim != 1:
        raise ValueError(f"{nome} deve ser unidimensional (ndim={arr.ndim}).")
    if arr.dtype == bool:
        return arr
    if arr.dtype == object and all(isinstance(v, bool | np.bool_) for v in arr):
        return arr.astype(bool)
    raise ValueError(
        f"{nome} deve conter só booleanos (dtype={arr.dtype}); converta rótulos e scores antes: "
        "o harness não adivinha a classe positiva."
    )


def _validar_pesos(pesos: object, n: int) -> np.ndarray:
    try:
        w = np.asarray(pesos, dtype=float)
    except (TypeError, ValueError) as erro:
        raise ValueError(f"pesos não numéricos: {erro}") from erro
    if w.ndim != 1 or len(w) != n:
        raise ValueError(f"pesos devem ter {n} elementos (recebidos shape={w.shape}).")
    if not np.all(np.isfinite(w)):
        raise ValueError("pesos devem ser finitos.")
    if np.any(w < 0):
        raise ValueError("pesos não podem ser negativos.")
    return w


def contar_confusao(
    y_true: Sequence[bool] | np.ndarray,
    y_pred: Sequence[bool] | np.ndarray,
    pesos: Sequence[float] | np.ndarray | None = None,
) -> Confusao:
    """TP/FP/FN/TN (opcionalmente ponderados). Falha alto em entrada inválida."""
    real = _como_booleano(y_true, "y_true")
    previsto = _como_booleano(y_pred, "y_pred")
    if len(real) != len(previsto):
        raise ValueError(
            f"y_true ({len(real)}) e y_pred ({len(previsto)}) têm tamanhos diferentes."
        )
    if len(real) == 0:
        raise ValueError("entrada vazia: não há o que avaliar.")
    if pesos is None:
        return Confusao(
            tp=int(np.sum(real & previsto)),
            fp=int(np.sum(~real & previsto)),
            fn=int(np.sum(real & ~previsto)),
            tn=int(np.sum(~real & ~previsto)),
        )
    w = _validar_pesos(pesos, len(real))
    return Confusao(
        tp=float(w[real & previsto].sum()),
        fp=float(w[~real & previsto].sum()),
        fn=float(w[real & ~previsto].sum()),
        tn=float(w[~real & ~previsto].sum()),
    )


def _razao(numerador: float, denominador: float) -> float:
    return numerador / denominador if denominador > 0 else _NAN


def precisao(c: Confusao) -> float:
    """TP / (TP + FP); NaN (nunca 0 silencioso) se não houve predição positiva."""
    return _razao(c.tp, c.tp + c.fp)


def recall(c: Confusao) -> float:
    """TP / (TP + FN); NaN se não há positivo verdadeiro."""
    return _razao(c.tp, c.tp + c.fn)


def f1(c: Confusao) -> float:
    """2TP / (2TP + FP + FN); NaN só se o denominador for zero."""
    return _razao(2 * c.tp, 2 * c.tp + c.fp + c.fn)


def metricas_binarias(
    y_true: Sequence[bool] | np.ndarray,
    y_pred: Sequence[bool] | np.ndarray,
    pesos: Sequence[float] | np.ndarray | None = None,
) -> dict[str, float]:
    """Contagens e P/R/F1 num único dicionário (chaves: tp, fp, fn, tn, precisao, recall, f1)."""
    c = contar_confusao(y_true, y_pred, pesos)
    return {
        "tp": c.tp,
        "fp": c.fp,
        "fn": c.fn,
        "tn": c.tn,
        "precisao": precisao(c),
        "recall": recall(c),
        "f1": f1(c),
    }


# ── T4: McNemar e bootstrap (ADR-0008; spec 004 RF1 e RF7) ─────────────────────────────────────


class ResultadoMcNemar(NamedTuple):
    """b = pares em que só A acerta; c = pares em que só B acerta; p-valor exato bilateral."""

    b: int
    c: int
    pvalor: float


def _acertos(y_true: object, pred_a: object, pred_b: object) -> tuple[np.ndarray, np.ndarray]:
    """Vetores de acerto (predição == verdade) de A e de B, validados e do mesmo tamanho."""
    real = _como_booleano(y_true, "y_true")
    a = _como_booleano(pred_a, "pred_a")
    b = _como_booleano(pred_b, "pred_b")
    if not len(real) == len(a) == len(b):
        raise ValueError(
            f"tamanhos diferentes: y_true={len(real)}, pred_a={len(a)}, pred_b={len(b)}."
        )
    if len(real) == 0:
        raise ValueError("entrada vazia: não há o que comparar.")
    return a == real, b == real


def _pvalor_exato(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    return float(binomtest(min(b, c), n, 0.5, alternative="two-sided").pvalue)


def mcnemar_exato(
    y_true: Sequence[bool] | np.ndarray,
    pred_a: Sequence[bool] | np.ndarray,
    pred_b: Sequence[bool] | np.ndarray,
) -> ResultadoMcNemar:
    """McNemar exato (binomial) sobre os pares discordantes, sem pesos."""
    acerta_a, acerta_b = _acertos(y_true, pred_a, pred_b)
    b = int(np.sum(acerta_a & ~acerta_b))
    c = int(np.sum(~acerta_a & acerta_b))
    return ResultadoMcNemar(b=b, c=c, pvalor=_pvalor_exato(b, c))


def mcnemar_por_estrato(
    y_true: Sequence[bool] | np.ndarray,
    pred_a: Sequence[bool] | np.ndarray,
    pred_b: Sequence[bool] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
) -> pd.DataFrame:
    """Contagens n, b e c por estrato (colunas: estrato, n, b, c), em ordem alfabética."""
    acerta_a, acerta_b = _acertos(y_true, pred_a, pred_b)
    rotulos = np.asarray(estratos)
    if rotulos.ndim != 1 or len(rotulos) != len(acerta_a):
        raise ValueError(f"estratos deve ter {len(acerta_a)} elementos.")
    tabela = pd.DataFrame(
        {
            "estrato": rotulos,
            "b": acerta_a & ~acerta_b,
            "c": ~acerta_a & acerta_b,
        }
    )
    return (
        tabela.groupby("estrato", sort=True)
        .agg(n=("b", "size"), b=("b", "sum"), c=("c", "sum"))
        .astype(int)
        .reset_index()
    )


def _membros_por_rotulo(rotulos: object, n: int, nome: str) -> list[np.ndarray]:
    """Índices de cada rótulo distinto (ordem de primeira aparição)."""
    arr = np.asarray(rotulos)
    if arr.ndim != 1 or len(arr) != n:
        raise ValueError(f"{nome} deve ter {n} elementos (recebidos shape={arr.shape}).")
    codigos, unicos = pd.factorize(arr)
    ordem = np.argsort(codigos, kind="stable")
    fim = np.cumsum(np.bincount(codigos, minlength=len(unicos)))
    return np.split(ordem, fim[:-1])


def reamostrar_indices(
    n: int,
    rng: np.random.Generator,
    *,
    estratos: Sequence[object] | np.ndarray | None = None,
    grupos: Sequence[object] | np.ndarray | None = None,
) -> np.ndarray:
    """Uma reamostra bootstrap: simples, estratificada (n_h fixo) ou por cluster inteiro."""
    if n < 1:
        raise ValueError("n deve ser pelo menos 1.")
    if estratos is not None and grupos is not None:
        raise ValueError("estratos e grupos não podem ser usados juntos.")
    if estratos is not None:
        membros = _membros_por_rotulo(estratos, n, "estratos")
        return np.concatenate([rng.choice(m, size=len(m), replace=True) for m in membros])
    if grupos is not None:
        membros = _membros_por_rotulo(grupos, n, "grupos")
        sorteados = rng.integers(0, len(membros), size=len(membros))
        return np.concatenate([membros[i] for i in sorteados])
    return rng.integers(0, n, size=n)


def ic_bootstrap(
    estatistica: Callable[[np.ndarray], float],
    n: int,
    *,
    estratos: Sequence[object] | np.ndarray | None = None,
    grupos: Sequence[object] | np.ndarray | None = None,
    n_boot: int = 10_000,
    seed: int,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """IC percentil: `estatistica` recebe os índices de cada reamostra e devolve um float."""
    if n_boot < 1:
        raise ValueError("n_boot deve ser pelo menos 1.")
    if not 0.0 < nivel < 1.0:
        raise ValueError("nivel deve estar em (0, 1).")
    rng = np.random.default_rng(seed)
    replicas = np.array(
        [
            estatistica(reamostrar_indices(n, rng, estratos=estratos, grupos=grupos))
            for _ in range(n_boot)
        ],
        dtype=float,
    )
    definidas = replicas[~np.isnan(replicas)]
    if len(definidas) == 0:
        return (_NAN, _NAN)
    alfa = (1.0 - nivel) / 2.0
    baixo, alto = np.quantile(definidas, [alfa, 1.0 - alfa])
    return (float(baixo), float(alto))


# ── T5: Recall@K e MRR pós-reranqueamento (ADR-0006; skill avaliacao-baselines) ────────


class ResultadoRanking(NamedTuple):
    """Recall@K (micro, por par positivo), acerto@K (por consulta) e MRR; contagens à parte."""

    por_k: pd.DataFrame  # colunas: k, recall, acerto
    mrr: float
    n_consultas_com_positivo: int
    n_consultas_sem_positivo: int
    n_positivos: int
    n_positivos_fora_da_blocagem: int


def _validar_colunas(tabela: pd.DataFrame, colunas: list[str], nome: str) -> None:
    faltam = [c for c in colunas if c not in tabela.columns]
    if faltam:
        raise ValueError(f"{nome} sem as colunas {faltam}.")


def _validar_ks(ks: Sequence[int]) -> list[int]:
    if len(ks) == 0:
        raise ValueError("ks não pode ser vazio.")
    for k in ks:
        if isinstance(k, bool) or not isinstance(k, int | np.integer) or k < 1:
            raise ValueError(f"cada k deve ser um inteiro >= 1 (recebido {k!r}).")
    return sorted({int(k) for k in ks})


def avaliar_ranking(
    candidatos: pd.DataFrame,
    positivos: pd.DataFrame,
    ks: Sequence[int],
) -> ResultadoRanking:
    """Recall@K e MRR sobre a lista reordenada pelo score, com empate pessimista.

    `candidatos`: id_consulta, id_candidato, score (a lista que a blocagem devolveu, reordenada
    pelo método avaliado). `positivos`: id_consulta, id_candidato (todos os `match` conhecidos,
    inclusive os que a blocagem não devolveu: esses contam como perda, o teto da blocagem).
    """
    _validar_colunas(candidatos, ["id_consulta", "id_candidato", "score"], "candidatos")
    _validar_colunas(positivos, ["id_consulta", "id_candidato"], "positivos")
    ks_validos = _validar_ks(ks)
    chaves = ["id_consulta", "id_candidato"]
    if candidatos.duplicated(chaves).any():
        raise ValueError("candidatos tem pares (id_consulta, id_candidato) duplicados.")
    if positivos.duplicated(chaves).any():
        raise ValueError("positivos tem pares (id_consulta, id_candidato) duplicados.")
    scores = pd.to_numeric(candidatos["score"], errors="coerce").to_numpy(dtype=float)
    if not np.all(np.isfinite(scores)):
        raise ValueError("score deve ser numérico e finito em todos os candidatos.")

    scores_por_consulta = {
        consulta: grupo.to_numpy(dtype=float)
        for consulta, grupo in pd.Series(scores, index=candidatos["id_consulta"]).groupby(level=0)
    }
    score_do_par = {
        (q, c): sc
        for q, c, sc in zip(candidatos["id_consulta"], candidatos["id_candidato"], scores)
    }
    # Posto pessimista: quantos candidatos da consulta têm score >= ao do positivo (ele incluído).
    postos: dict[object, list[float]] = {}
    fora = 0
    for q, c in zip(positivos["id_consulta"], positivos["id_candidato"]):
        sc = score_do_par.get((q, c))
        if sc is None:
            fora += 1
            postos.setdefault(q, []).append(np.inf)
        else:
            postos.setdefault(q, []).append(float(np.sum(scores_por_consulta[q] >= sc)))

    n_positivos = len(positivos)
    com_positivo = set(postos)
    sem_positivo = len(set(candidatos["id_consulta"]) - com_positivo)
    if n_positivos == 0:
        por_k = pd.DataFrame({"k": ks_validos, "recall": _NAN, "acerto": _NAN})
        return ResultadoRanking(por_k, _NAN, 0, sem_positivo, 0, 0)

    todos = np.array([p for lista in postos.values() for p in lista])
    melhores = np.array([min(lista) for lista in postos.values()])
    por_k = pd.DataFrame(
        {
            "k": ks_validos,
            "recall": [float(np.mean(todos <= k)) for k in ks_validos],
            "acerto": [float(np.mean(melhores <= k)) for k in ks_validos],
        }
    )
    mrr = float(np.mean(1.0 / melhores))  # 1/inf = 0 para o positivo fora da blocagem
    return ResultadoRanking(por_k, mrr, len(com_positivo), sem_positivo, n_positivos, fora)


# ── T6: contrato do arquivo de predições e config de avaliação ──────────────────────────────────

COLUNAS_PREDICAO = (
    "id_par",
    "fatia",
    "conjunto",
    "metodo",
    "score",
    "tem_predicao",
    "limiar",
    "predicao",
    "hash_config",
)
COLUNAS_PROIBIDAS = ("rotulo", "codg_item", "desc_ref", "match_score")
FATIAS = ("produto_produto", "produto_canonico")
CONJUNTOS = ("validacao", "teste", "tail_benchmark", "teste_pxd", "amostra_cega")
METODOS_VALIDOS = (
    "tfidf",
    "bm25",
    "levenshtein",
    "jaccard",
    "embeddings_genericos",
    "llama_zero_shot",
    # Descongelamento pontual de 2026-11-25 (ADR-0019 item 7): só este nome foi acrescentado.
    "cross_encoder_lora",
)
_CHAVES_CONFIG = ("seed", "n_boot", "nivel", "metodos")


class ConfigAvaliacao(TypedDict):
    seed: int
    n_boot: int
    nivel: float
    metodos: list[str]


def _valor_unico(predicoes: pd.DataFrame, coluna: str, vocabulario: Sequence[str] | None) -> None:
    valores = predicoes[coluna].unique()
    if len(valores) != 1:
        raise ValueError(f"{coluna} deve ter um único valor por arquivo (há {len(valores)}).")
    valor = valores[0]
    if vocabulario is not None and valor not in vocabulario:
        raise ValueError(f"{coluna}={valor!r} fora do vocabulário {list(vocabulario)}.")
    if vocabulario is None and not (isinstance(valor, str) and valor.strip()):
        raise ValueError(f"{coluna} deve ser um texto não vazio.")


def validar_predicoes(predicoes: pd.DataFrame, ids_esperados: Sequence[str]) -> None:
    """Contrato do arquivo de predições; falha alto (ValueError) em qualquer violação."""
    colunas = list(predicoes.columns)
    proibidas = [c for c in colunas if c in COLUNAS_PROIBIDAS]
    if proibidas:
        raise ValueError(f"colunas proibidas no arquivo de predições: {proibidas} (ADR-0010/0011).")
    extras = [c for c in colunas if c not in COLUNAS_PREDICAO]
    if extras:
        raise ValueError(f"colunas fora do contrato: {extras}.")
    faltam = [c for c in COLUNAS_PREDICAO if c not in colunas]
    if faltam:
        raise ValueError(f"colunas faltando: {faltam}.")

    if predicoes["id_par"].duplicated().any():
        raise ValueError("id_par duplicado no arquivo de predições.")
    esperados = list(ids_esperados)
    if len(set(esperados)) != len(esperados) or not esperados:
        raise ValueError("ids_esperados deve ser não vazio e sem duplicatas.")
    presentes = set(predicoes["id_par"])
    if presentes != set(esperados):
        sem = len(set(esperados) - presentes)
        sobra = len(presentes - set(esperados))
        raise ValueError(f"ids diferentes do conjunto avaliado: {sem} faltando, {sobra} sobrando.")

    _valor_unico(predicoes, "fatia", FATIAS)
    _valor_unico(predicoes, "conjunto", CONJUNTOS)
    _valor_unico(predicoes, "metodo", METODOS_VALIDOS)
    _valor_unico(predicoes, "hash_config", None)

    for coluna in ("tem_predicao", "predicao"):
        if not pd.api.types.is_bool_dtype(predicoes[coluna]) or predicoes[coluna].isna().any():
            raise ValueError(f"{coluna} deve ser booleana, sem ausentes.")
    tem = predicoes["tem_predicao"].to_numpy(dtype=bool)
    previsto = predicoes["predicao"].to_numpy(dtype=bool)

    if not pd.api.types.is_numeric_dtype(predicoes["score"]) or pd.api.types.is_bool_dtype(
        predicoes["score"]
    ):
        raise ValueError("score deve ser numérico.")
    score = predicoes["score"].to_numpy(dtype=float)
    if np.isinf(score).any():
        raise ValueError("score não pode ser infinito.")
    if np.isnan(score[tem]).any():
        raise ValueError("score NaN só é permitido onde tem_predicao é falso.")
    if previsto[~tem].any():
        raise ValueError("sem predição (tem_predicao falso) não pode prever positivo.")

    if not pd.api.types.is_numeric_dtype(predicoes["limiar"]):
        raise ValueError("limiar deve ser numérico.")
    limiar = predicoes["limiar"].to_numpy(dtype=float)
    if not np.all(np.isfinite(limiar)) or len(np.unique(limiar)) != 1:
        raise ValueError("limiar deve ser finito e único em todas as linhas.")
    if np.any(previsto[tem] != (score[tem] >= limiar[0])):
        raise ValueError("predicao inconsistente com score >= limiar.")


def caminho_predicoes(diretorio: Path, fatia: str, conjunto: str, metodo: str) -> Path:
    """`{diretorio}/{fatia}_{conjunto}_{metodo}.parquet`, com os três nomes validados."""
    for nome, valor, vocabulario in (
        ("fatia", fatia, FATIAS),
        ("conjunto", conjunto, CONJUNTOS),
        ("metodo", metodo, METODOS_VALIDOS),
    ):
        if valor not in vocabulario:
            raise ValueError(f"{nome}={valor!r} fora do vocabulário {list(vocabulario)}.")
    return diretorio / f"{fatia}_{conjunto}_{metodo}.parquet"


def gravar_predicoes(predicoes: pd.DataFrame, ids_esperados: Sequence[str], caminho: Path) -> None:
    """Valida e grava ordenado por id_par; tudo ou nada (nada é criado nem alterado se falhar)."""
    validar_predicoes(predicoes, ids_esperados)
    tabela = predicoes[list(COLUNAS_PREDICAO)].sort_values("id_par").reset_index(drop=True)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        tabela.to_parquet(temporario, index=False)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def ler_predicoes(caminho: Path, ids_esperados: Sequence[str]) -> pd.DataFrame:
    """Lê e revalida contra o conjunto esperado."""
    predicoes = pd.read_parquet(caminho)
    validar_predicoes(predicoes, ids_esperados)
    return predicoes


def _inteiro(valor: object) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def carregar_config_avaliacao(caminho: Path) -> ConfigAvaliacao:
    """Lê e valida `configs/avaliacao.yaml`; erros citam o caminho do YAML."""

    def erro(mensagem: str) -> ValueError:
        return ValueError(f"{caminho}: {mensagem}")

    if not caminho.is_file():
        raise erro("arquivo não existe")
    try:
        bruto = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except yaml.YAMLError as falha:
        raise erro(f"YAML inválido ({falha})") from falha
    if not isinstance(bruto, dict):
        raise erro("o YAML deve ser um mapeamento de chaves")
    desconhecidas = sorted(set(bruto) - set(_CHAVES_CONFIG))
    if desconhecidas:
        raise erro(f"chaves desconhecidas: {desconhecidas}")
    faltam = [c for c in _CHAVES_CONFIG if c not in bruto]
    if faltam:
        raise erro(f"chaves obrigatórias faltando: {faltam}")

    seed, n_boot, nivel, metodos = (bruto[c] for c in _CHAVES_CONFIG)
    if not _inteiro(seed):
        raise erro(f"seed deve ser inteiro (recebido {seed!r})")
    if not _inteiro(n_boot) or n_boot < 1:
        raise erro(f"n_boot deve ser inteiro >= 1 (recebido {n_boot!r})")
    if isinstance(nivel, bool) or not isinstance(nivel, int | float) or not 0 < nivel < 1:
        raise erro(f"nivel deve estar em (0, 1) (recebido {nivel!r})")
    if not isinstance(metodos, list) or not metodos:
        raise erro("metodos deve ser uma lista não vazia")
    if len(set(metodos)) != len(metodos):
        raise erro(f"metodos com repetição: {metodos}")
    invalidos = [m for m in metodos if m not in METODOS_VALIDOS]
    if invalidos:
        raise erro(f"metodos fora do vocabulário {list(METODOS_VALIDOS)}: {invalidos}")
    return {"seed": seed, "n_boot": n_boot, "nivel": float(nivel), "metodos": list(metodos)}


# ── T2: estimador estratificado do teste p×p (P1 do autor; ADR-0018) ────────────────────────────

ADJUDICACAO = "autor_adjudicacao"
_METRICAS_PONDERAVEIS = {"precisao": precisao, "recall": recall, "f1": f1}


def _exigir_colunas(tabela: pd.DataFrame, colunas: Sequence[str], nome: str) -> None:
    faltam = [c for c in colunas if c not in tabela.columns]
    if faltam:
        raise ValueError(f"{nome} sem as colunas {faltam}.")


def populacao_do_teste(teste: pd.DataFrame, resumo: pd.DataFrame) -> dict[str, float]:
    """N_h = n_sorteados_h / prob_inclusao_h, conferido contra `teste_pxp_resumo.csv`.

    Falha alto se os estratos, as contagens finais (n_final, n_match, n_autor_adjudicacao) ou a
    constância de `prob_inclusao` dentro de cada estrato não baterem com o resumo.
    """
    _exigir_colunas(teste, ["estrato", "rotulo", "fonte_rotulo", "prob_inclusao"], "teste")
    _exigir_colunas(
        resumo, ["estrato", "n_sorteados", "n_final", "n_match", "n_autor_adjudicacao"], "resumo"
    )
    if resumo["estrato"].duplicated().any():
        raise ValueError("resumo com estrato duplicado.")
    if set(teste["estrato"]) != set(resumo["estrato"]):
        raise ValueError(
            f"estratos do teste {sorted(set(teste['estrato']))} diferem dos do resumo "
            f"{sorted(set(resumo['estrato']))}."
        )
    populacao: dict[str, float] = {}
    for linha in resumo.itertuples(index=False):
        estrato = str(linha.estrato)
        do_estrato = teste[teste["estrato"] == estrato]
        observado = {
            "n_final": len(do_estrato),
            "n_match": int((do_estrato["rotulo"] == "match").sum()),
            "n_autor_adjudicacao": int((do_estrato["fonte_rotulo"] == ADJUDICACAO).sum()),
        }
        for coluna, valor in observado.items():
            if int(getattr(linha, coluna)) != valor:
                raise ValueError(
                    f"{coluna} do resumo ({getattr(linha, coluna)}) difere do teste ({valor}) "
                    f"no estrato {estrato!r}."
                )
        probs = do_estrato["prob_inclusao"].to_numpy(dtype=float)
        if not np.allclose(probs, probs[0], rtol=1e-12, atol=0) or not 0 < probs[0] <= 1:
            raise ValueError(f"prob_inclusao deve ser única e em (0, 1] no estrato {estrato!r}.")
        if int(linha.n_sorteados) < 1:
            raise ValueError(f"n_sorteados deve ser >= 1 no estrato {estrato!r}.")
        populacao[estrato] = float(linha.n_sorteados) / float(probs[0])
    return populacao


def pesos_pos_estratificados(
    estratos: Sequence[str] | np.ndarray, populacao: dict[str, float]
) -> np.ndarray:
    """Peso de cada par: N_h / n_h, com n_h contado na amostra recebida (absorve exclusões)."""
    rotulos = np.asarray(estratos)
    if rotulos.ndim != 1 or len(rotulos) == 0:
        raise ValueError("estratos deve ser unidimensional e não vazio.")
    if set(rotulos.tolist()) != set(populacao):
        raise ValueError(
            f"estratos da amostra {sorted(set(rotulos.tolist()))} diferem dos da população "
            f"{sorted(populacao)}: um estrato sem par não pode ser estimado."
        )
    if any(not np.isfinite(v) or v <= 0 for v in populacao.values()):
        raise ValueError("a população de cada estrato deve ser finita e positiva.")
    contagem = pd.Series(rotulos).value_counts()
    return np.array([populacao[e] / contagem[e] for e in rotulos], dtype=float)


def sem_adjudicacao(teste: pd.DataFrame) -> pd.DataFrame:
    """Remove os pares com `fonte_rotulo == "autor_adjudicacao"` (ADR-0018, versão "sem")."""
    _exigir_colunas(teste, ["fonte_rotulo"], "teste")
    return teste[teste["fonte_rotulo"] != ADJUDICACAO].reset_index(drop=True)


def restringir_estratos(
    teste: pd.DataFrame, populacao: dict[str, float], manter: Sequence[str]
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Mantém só os estratos pedidos, no teste e na população (sensibilidade de score >= 0,5)."""
    _exigir_colunas(teste, ["estrato"], "teste")
    desconhecidos = [e for e in manter if e not in populacao]
    if desconhecidos:
        raise ValueError(f"estratos fora da população: {desconhecidos}.")
    teste_filtrado = teste[teste["estrato"].isin(list(manter))].reset_index(drop=True)
    return teste_filtrado, {e: populacao[e] for e in manter}


def _vetores(
    y_true: object, y_pred: object, estratos: object
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    real = _como_booleano(y_true, "y_true")
    previsto = _como_booleano(y_pred, "y_pred")
    rotulos = np.asarray(estratos)
    if not len(real) == len(previsto) == len(rotulos):
        raise ValueError("y_true, y_pred e estratos devem ter o mesmo tamanho.")
    return real, previsto, rotulos


def metricas_por_estrato(
    y_true: Sequence[bool] | np.ndarray,
    y_pred: Sequence[bool] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
) -> pd.DataFrame:
    """Relato por estrato: n, n_match, tp, fp, fn, tn, precisao, recall, f1 e especificidade."""
    real, previsto, rotulos = _vetores(y_true, y_pred, estratos)
    linhas = []
    for estrato in pd.unique(rotulos):
        mascara = rotulos == estrato
        c = contar_confusao(real[mascara], previsto[mascara])
        linhas.append(
            {
                "estrato": estrato,
                "n": int(mascara.sum()),
                "n_match": c.tp + c.fn,
                "tp": c.tp,
                "fp": c.fp,
                "fn": c.fn,
                "tn": c.tn,
                "precisao": precisao(c),
                "recall": recall(c),
                "f1": f1(c),
                "especificidade": _razao(c.tn, c.tn + c.fp),
            }
        )
    return pd.DataFrame(linhas)


def metricas_ponderadas(
    y_true: Sequence[bool] | np.ndarray,
    y_pred: Sequence[bool] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
    populacao: dict[str, float],
) -> dict[str, float]:
    """P/R/F1 e contagens ponderadas pela população de cada estrato."""
    real, previsto, rotulos = _vetores(y_true, y_pred, estratos)
    return metricas_binarias(real, previsto, pesos_pos_estratificados(rotulos, populacao))


def _funcao_da_metrica(metrica: str) -> Callable[[Confusao], float]:
    if metrica not in _METRICAS_PONDERAVEIS:
        raise ValueError(f"metrica deve ser uma de {sorted(_METRICAS_PONDERAVEIS)}: {metrica!r}.")
    return _METRICAS_PONDERAVEIS[metrica]


def ic_ponderado(
    y_true: Sequence[bool] | np.ndarray,
    y_pred: Sequence[bool] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
    populacao: dict[str, float],
    *,
    metrica: str = "f1",
    n_boot: int = 10_000,
    seed: int,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """IC bootstrap estratificado (n_h fixo) de `precisao`, `recall` ou `f1` ponderados."""
    funcao = _funcao_da_metrica(metrica)
    real, previsto, rotulos = _vetores(y_true, y_pred, estratos)
    pesos = pesos_pos_estratificados(rotulos, populacao)

    def estatistica(idx: np.ndarray) -> float:
        return funcao(contar_confusao(real[idx], previsto[idx], pesos[idx]))

    return ic_bootstrap(
        estatistica, len(real), estratos=rotulos, n_boot=n_boot, seed=seed, nivel=nivel
    )


def diferenca_ponderada_ic(
    y_true: Sequence[bool] | np.ndarray,
    pred_a: Sequence[bool] | np.ndarray,
    pred_b: Sequence[bool] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
    populacao: dict[str, float],
    *,
    metrica: str = "f1",
    n_boot: int = 10_000,
    seed: int,
    nivel: float = 0.95,
) -> tuple[float, tuple[float, float]]:
    """Efeito: métrica ponderada de A menos a de B, com IC bootstrap estratificado pareado."""
    funcao = _funcao_da_metrica(metrica)
    real, previsto_a, rotulos = _vetores(y_true, pred_a, estratos)
    previsto_b = _como_booleano(pred_b, "pred_b")
    if len(previsto_b) != len(real):
        raise ValueError("pred_b deve ter o mesmo tamanho de y_true.")
    pesos = pesos_pos_estratificados(rotulos, populacao)

    def diferenca(idx: np.ndarray) -> float:
        a = funcao(contar_confusao(real[idx], previsto_a[idx], pesos[idx]))
        b = funcao(contar_confusao(real[idx], previsto_b[idx], pesos[idx]))
        return a - b

    pontual = diferenca(np.arange(len(real)))
    ic = ic_bootstrap(diferenca, len(real), estratos=rotulos, n_boot=n_boot, seed=seed, nivel=nivel)
    return pontual, ic


# ── T3: PR-AUC ponderada e limiar na validação (P2 do autor) ────────────────────────────────────


class LimiarEscolhido(NamedTuple):
    """Limiar que maximiza o F1 ponderado na validação; `predicao = score >= limiar`."""

    limiar: float
    f1: float
    precisao: float
    recall: float


class _CurvaPorLimiar(NamedTuple):
    limiares: np.ndarray  # scores distintos, do maior para o menor
    tp: np.ndarray  # peso acumulado de positivos com score >= limiar
    fp: np.ndarray  # peso acumulado de negativos com score >= limiar
    positivos: float  # peso total de positivos


def _curva_por_limiar(y_true: object, score: object, pesos: object | None) -> _CurvaPorLimiar:
    """Acumula TP/FP ponderados por limiar distinto (empates de score formam um só limiar)."""
    real = _como_booleano(y_true, "y_true")
    try:
        pontuacao = np.asarray(score, dtype=float)
    except (TypeError, ValueError) as erro:
        raise ValueError(f"score não numérico: {erro}") from erro
    if pontuacao.ndim != 1 or len(pontuacao) != len(real):
        raise ValueError("score deve ser unidimensional e do tamanho de y_true.")
    if len(real) == 0:
        raise ValueError("entrada vazia: não há o que avaliar.")
    if not np.all(np.isfinite(pontuacao)):
        raise ValueError("score deve ser finito (sem NaN nem infinito).")
    w = np.ones(len(real)) if pesos is None else _validar_pesos(pesos, len(real))
    unicos, inverso = np.unique(pontuacao, return_inverse=True)
    peso_pos = np.bincount(inverso, weights=w * real, minlength=len(unicos))
    peso_neg = np.bincount(inverso, weights=w * ~real, minlength=len(unicos))
    return _CurvaPorLimiar(
        limiares=unicos[::-1],
        tp=np.cumsum(peso_pos[::-1]),
        fp=np.cumsum(peso_neg[::-1]),
        positivos=float(w[real].sum()),
    )


def pr_auc_ponderada(
    y_true: Sequence[bool] | np.ndarray,
    score: Sequence[float] | np.ndarray,
    pesos: Sequence[float] | np.ndarray | None = None,
) -> float:
    """Average precision ponderada (soma de (R_n - R_{n-1}) * P_n sobre limiares distintos).

    Empates de score formam um único limiar. NaN se não há positivo com peso.
    """
    curva = _curva_por_limiar(y_true, score, pesos)
    if curva.positivos <= 0:
        return _NAN
    previstos = curva.tp + curva.fp
    com_peso = previstos > 0
    precisoes = np.where(com_peso, curva.tp / np.where(com_peso, previstos, 1.0), 0.0)
    recalls = curva.tp / curva.positivos
    ganho = np.diff(recalls, prepend=0.0)
    return float(np.sum(ganho * precisoes))


def escolher_limiar(
    y_true: Sequence[bool] | np.ndarray,
    score: Sequence[float] | np.ndarray,
    pesos: Sequence[float] | np.ndarray | None = None,
) -> LimiarEscolhido:
    """Limiar (um dos scores observados) de maior F1 ponderado; empate: o maior limiar."""
    curva = _curva_por_limiar(y_true, score, pesos)
    if curva.positivos <= 0:
        raise ValueError("validação sem positivo com peso: o limiar não é identificável.")
    fn = curva.positivos - curva.tp
    denominador = 2 * curva.tp + curva.fp + fn
    f1s = np.where(denominador > 0, 2 * curva.tp / np.where(denominador > 0, denominador, 1.0), 0.0)
    # Limiares em ordem decrescente: o primeiro dentro da tolerância é o maior dos empatados.
    melhor = int(np.argmax(f1s >= f1s.max() - 1e-12))
    c = Confusao(
        tp=float(curva.tp[melhor]),
        fp=float(curva.fp[melhor]),
        fn=float(fn[melhor]),
        tn=0.0,
    )
    return LimiarEscolhido(
        limiar=float(curva.limiares[melhor]),
        f1=float(f1s[melhor]),
        precisao=precisao(c),
        recall=recall(c),
    )


def pesos_da_validacao(
    estratos: Sequence[str] | np.ndarray, populacao: dict[str, float]
) -> tuple[np.ndarray, list[str]]:
    """Pesos N_h / n_h na validação; estratos da população sem nenhum par saem e são listados."""
    rotulos = np.asarray(estratos)
    presentes = set(rotulos.tolist())
    fora = sorted(presentes - set(populacao))
    if fora:
        raise ValueError(f"estratos da validação fora da população: {fora}.")
    ausentes = sorted(set(populacao) - presentes)
    populacao_presente = {e: v for e, v in populacao.items() if e in presentes}
    return pesos_pos_estratificados(rotulos, populacao_presente), ausentes


def _ic_da_validacao(
    funcao: Callable[[np.ndarray, np.ndarray, np.ndarray], float],
    y_true: object,
    score: object,
    pesos: object,
    estratos: object,
    n_boot: int,
    seed: int,
    nivel: float,
) -> tuple[float, float]:
    real = _como_booleano(y_true, "y_true")
    pontuacao = np.asarray(score, dtype=float)
    w = _validar_pesos(pesos, len(real))
    rotulos = np.asarray(estratos)
    if len(pontuacao) != len(real) or len(rotulos) != len(real):
        raise ValueError("y_true, score e estratos devem ter o mesmo tamanho.")

    def estatistica(idx: np.ndarray) -> float:
        try:
            return funcao(real[idx], pontuacao[idx], w[idx])
        except ValueError:  # réplica sem positivo: o limiar não é identificável
            return _NAN

    return ic_bootstrap(
        estatistica, len(real), estratos=rotulos, n_boot=n_boot, seed=seed, nivel=nivel
    )


def ic_limiar(
    y_true: Sequence[bool] | np.ndarray,
    score: Sequence[float] | np.ndarray,
    pesos: Sequence[float] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
    *,
    n_boot: int = 10_000,
    seed: int,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """IC bootstrap estratificado do limiar escolhido (réplicas sem positivo são ignoradas)."""
    return _ic_da_validacao(
        lambda y, sc, w: escolher_limiar(y, sc, w).limiar,
        y_true, score, pesos, estratos, n_boot, seed, nivel,
    )  # fmt: skip


def ic_pr_auc_ponderada(
    y_true: Sequence[bool] | np.ndarray,
    score: Sequence[float] | np.ndarray,
    pesos: Sequence[float] | np.ndarray,
    estratos: Sequence[str] | np.ndarray,
    *,
    n_boot: int = 10_000,
    seed: int,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """IC bootstrap estratificado da PR-AUC ponderada."""
    return _ic_da_validacao(pr_auc_ponderada, y_true, score, pesos, estratos, n_boot, seed, nivel)


# ── T7: congelamento do harness por hash ────────────────────────────────────────────────────────

_VERSAO_REGISTRO = 1
_NA_HASH = "\x00NA"  # ausente != texto vazio no hash do conteúdo
_SHA256 = re.compile(r"[0-9a-f]{64}")


class CongelamentoViolado(ValueError):
    """Um insumo congelado mudou, sumiu, ou o registro de congelamento não existe/é inválido."""


def hash_dataframe(df: pd.DataFrame) -> str:
    """SHA-256 do conteúdo (colunas, ordem das linhas e valores), estável entre parquets."""
    texto = df.to_csv(index=False, float_format="%.17g", na_rep=_NA_HASH, lineterminator="\n")
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def hash_insumo(caminho: Path) -> str:
    """SHA-256 dos bytes; para `.parquet`, do conteúdo (o parquet varia por metadado)."""
    if caminho.suffix == ".parquet":
        return hash_dataframe(pd.read_parquet(caminho))
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def _caminho_relativo(relativo: str) -> Path:
    caminho = Path(relativo)
    if caminho.is_absolute() or ".." in caminho.parts or not relativo:
        raise ValueError(f"caminho de insumo deve ser relativo e sem '..': {relativo!r}")
    return caminho


def registrar_congelamento(
    raiz: Path, insumos: Mapping[str, str], destino: Path, congelado_em: str
) -> None:
    """Grava o registro (nome -> caminho relativo a `raiz` + SHA-256); nunca sobrescreve."""
    if not insumos:
        raise ValueError("insumos não pode ser vazio.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", congelado_em):
        raise ValueError(f"congelado_em deve ser AAAA-MM-DD (recebido {congelado_em!r}).")
    datetime.date.fromisoformat(congelado_em)  # ValueError se o dia/mês não existir
    if destino.exists():
        raise FileExistsError(f"{destino} já existe: o congelamento é um ato único.")
    entradas = {}
    for nome, relativo in insumos.items():
        arquivo = raiz / _caminho_relativo(relativo)
        if not arquivo.is_file():
            raise FileNotFoundError(f"insumo {nome!r} não existe: {relativo}")
        entradas[nome] = {"caminho": relativo, "sha256": hash_insumo(arquivo)}
    registro = {"versao": _VERSAO_REGISTRO, "congelado_em": congelado_em, "insumos": entradas}
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(f".{destino.name}.tmp")
    try:
        temporario.write_text(
            json.dumps(registro, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.link(temporario, destino)  # falha se `destino` surgiu no meio: nunca sobrescreve
    finally:
        temporario.unlink(missing_ok=True)


def _ler_registro(registro: Path) -> dict[str, dict[str, str]]:
    if not registro.is_file():
        raise CongelamentoViolado("harness não congelado: o registro de congelamento não existe.")
    try:
        bruto = json.loads(registro.read_text(encoding="utf-8"))
    except (OSError, ValueError) as falha:
        raise CongelamentoViolado(f"registro de congelamento ilegível: {falha}") from falha
    if not isinstance(bruto, dict) or bruto.get("versao") != _VERSAO_REGISTRO:
        raise CongelamentoViolado(f"registro inválido: esperado versao {_VERSAO_REGISTRO}.")
    insumos = bruto.get("insumos")
    if not isinstance(bruto.get("congelado_em"), str) or not isinstance(insumos, dict):
        raise CongelamentoViolado("registro inválido: faltam congelado_em ou insumos.")
    if not insumos:
        raise CongelamentoViolado("registro inválido: nenhum insumo registrado.")
    for nome, entrada in insumos.items():
        ok = (
            isinstance(entrada, dict)
            and isinstance(entrada.get("caminho"), str)
            and isinstance(entrada.get("sha256"), str)
            and _SHA256.fullmatch(entrada["sha256"]) is not None
        )
        if not ok:
            raise CongelamentoViolado(f"registro inválido: entrada {nome!r} malformada.")
    return insumos


def verificar_congelamento(registro: Path, raiz: Path) -> None:
    """Recusa (CongelamentoViolado) se o registro faltar ou algum insumo divergir; lista todos."""
    divergencias = []
    for nome, entrada in _ler_registro(registro).items():
        try:
            arquivo = raiz / _caminho_relativo(entrada["caminho"])
        except ValueError as falha:
            divergencias.append(f"insumo {nome!r}: {falha}")
            continue
        if not arquivo.is_file():
            divergencias.append(f"insumo {nome!r} ({entrada['caminho']}): ausente")
            continue
        atual = hash_insumo(arquivo)
        if atual != entrada["sha256"]:
            divergencias.append(
                f"insumo {nome!r} ({entrada['caminho']}): SHA-256 mudou "
                f"({entrada['sha256'][:12]}… -> {atual[:12]}…)"
            )
    if divergencias:
        raise CongelamentoViolado(
            "harness congelado, mas houve mudança depois do congelamento:\n"
            + "\n".join(divergencias)
        )


def caminhos_congelados(registro: Path) -> dict[str, str]:
    """Mapa nome -> caminho relativo registrado (valida o formato; não confere os hashes)."""
    return {nome: entrada["caminho"] for nome, entrada in _ler_registro(registro).items()}
