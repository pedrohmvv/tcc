#!/usr/bin/env python3
"""
04_baselines.py — Baselines clássicos e zero-shot (spec 002)
================================================================

Spec: specs/002-baselines-classicos/requirements.md
ADRs: 0002 (LLaMA 3.2 3B), 0006 (blocagem TF-IDF/BM25), 0008 (McNemar)

Objetivo:
    Estabelecer o piso de comparação obrigatório antes de qualquer modelo
    especializado: TF-IDF, BM25, Levenshtein, Jaccard, embeddings genéricos
    e LLaMA 3.2 3B zero-shot, todos sobre o mesmo conjunto de teste e com o
    mesmo harness de avaliação (reutilizado pelas specs 003/004).

Entradas (só leitura):
    dados/processados/{produtos_limpos,validacao_pxp,teste_pxp}.parquet (spec 001)
    resultados/metricas/{limiares_pxp,teste_pxp_resumo}.csv
    configs/{avaliacao,blocagem_pxp}.yaml
    dados/brutos/tail/ (cópia local da TAIL; fora do git, uso só local; ADR-0013)

Saídas (em resultados/, ignorado pelo git; ver docstring de cada `executar_*`):
    predicoes/produto_produto_{validacao,teste,tail_benchmark}_{metodo}.parquet
    metricas/{limiares_pxp,validacao_pxp_por_estrato}.csv
    metricas/baselines_pxp_{por_estrato,ponderado}.csv
    metricas/tail_benchmark_{metricas,mcnemar}.csv
    configs/congelamento_avaliacao.json (versionado: o registro só vale se for commitado)

Status: baselines lexicais produto × produto (TF-IDF, BM25, Levenshtein, Jaccard) implementados.
Pendentes: embeddings genéricos (T11), LLaMA zero-shot (T12, depende de GPU) e a fatia produto ×
dicionário (inclui o baseline "ALTA atual", ADR-0011).

Ordem de uso (nada do teste é lido antes do congelamento):
    uv run python scripts/04_baselines.py                    # validação: limiares
    uv run python scripts/04_baselines.py --congelar --data AAAA-MM-DD   # uma vez, só com aval
    uv run python scripts/04_baselines.py --teste            # predições e métricas
    uv run python scripts/04_baselines.py --tail             # benchmark externo (exploratório)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import logging
import os
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from rapidfuzz.distance import Levenshtein
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

SEED = 42
DADOS_PROCESSADOS = Path("dados/processados")
RESULTADOS_METRICAS = Path("resultados/metricas")
RESULTADOS_PREDICOES = Path("resultados/predicoes")
CONFIG_AVALIACAO = Path("configs/avaliacao.yaml")
# Versionado (fora de `resultados/`, que o git ignora): o registro só vale como congelamento se
# for commitado. Criado uma vez, depois do código do 04 pronto e antes de qualquer número do teste.
REGISTRO_CONGELAMENTO = Path("configs/congelamento_avaliacao.json")

BASELINES = ("tfidf", "bm25", "levenshtein", "jaccard", "embeddings_genericos", "llama_zero_shot")
METODOS_LEXICOS = ("tfidf", "bm25", "levenshtein", "jaccard")


def _carregar_script(nome_arquivo: str) -> ModuleType:
    """Carrega outro script numerado para reaproveitar normalização e tokenização (sem duplicar)."""
    spec = importlib.util.spec_from_file_location(
        nome_arquivo, Path(__file__).resolve().parent / nome_arquivo
    )
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


normalizar_texto = _carregar_script("01_coleta_dados.py").normalizar_texto
tokenizar = _carregar_script("02_analise_exploratoria.py").tokenizar
construcao = _carregar_script("03_construcao_dataset.py")  # atribuir_estratos: regra única (T9b)
harness = _carregar_script("harness_avaliacao.py")


# ── Pontuadores lexicais produto × produto (spec 002, RF1) — T9a ─────────────────────────────────
# Cada um recebe `pares` com `descricao_a` e `descricao_b` e devolve um score por linha (maior =
# mais parecido), na ordem das linhas. O limiar vem da validação, nunca daqui (ADR-0013 item 6).


def _tokens(texto: str) -> list[str]:
    """Os mesmos tokens da blocagem (03): maiúsculas, sem acento, números decimais inteiros."""
    return tokenizar(texto, normalizar=True)


def _textos(pares: pd.DataFrame) -> tuple[list[str], list[str]]:
    faltam = [c for c in ("descricao_a", "descricao_b") if c not in pares.columns]
    if faltam:
        raise ValueError(f"pares sem as colunas {faltam}.")
    a, b = pares["descricao_a"].tolist(), pares["descricao_b"].tolist()
    if not all(isinstance(t, str) for t in (*a, *b)):
        raise ValueError("descricao_a e descricao_b devem ser texto (sem ausentes).")
    return a, b


def pontuar_jaccard(pares: pd.DataFrame) -> np.ndarray:
    """Jaccard dos conjuntos de tokens normalizados (os mesmos tokens da blocagem)."""
    textos_a, textos_b = _textos(pares)
    scores = []
    for a, b in zip(textos_a, textos_b, strict=True):
        tokens_a, tokens_b = set(_tokens(a)), set(_tokens(b))
        if not tokens_a or not tokens_b:
            raise ValueError("descrição sem tokens: o Jaccard não é definido.")
        scores.append(len(tokens_a & tokens_b) / len(tokens_a | tokens_b))
    return np.array(scores, dtype=float)


def pontuar_levenshtein(pares: pd.DataFrame) -> np.ndarray:
    """Levenshtein normalizado (1 - distância / maior tamanho) sobre o texto normalizado."""
    textos_a, textos_b = _textos(pares)
    scores = []
    for a, b in zip(textos_a, textos_b, strict=True):
        norm_a, norm_b = normalizar_texto(a), normalizar_texto(b)
        if not norm_a or not norm_b:
            raise ValueError("descrição vazia: o Levenshtein normalizado não é definido.")
        scores.append(Levenshtein.normalized_similarity(norm_a, norm_b))
    return np.array(scores, dtype=float)


def pontuar_tfidf(pares: pd.DataFrame, corpus: Sequence[str]) -> np.ndarray:
    """Cosseno TF-IDF com vocabulário e IDF só do `corpus` (como na blocagem, ADR-0006)."""
    textos_a, textos_b = _textos(pares)
    if len(corpus) == 0:
        raise ValueError("corpus vazio: o TF-IDF não tem vocabulário.")
    vetorizador = TfidfVectorizer(analyzer=_tokens).fit(corpus)
    if not textos_a:
        return np.empty(0, dtype=float)
    # Linhas com norma L2 1 (ou 0, fora do vocabulário): o produto linha a linha é o cosseno.
    produto = vetorizador.transform(textos_a).multiply(vetorizador.transform(textos_b))
    return np.asarray(produto.sum(axis=1), dtype=float).ravel()


def _bm25_direcional(bm25: BM25Okapi, consulta: list[str], documento: list[str]) -> float:
    """BM25 Okapi da `consulta` contra um `documento` qualquer (IDF e tamanho médio do corpus)."""
    contagem = Counter(documento)
    total = 0.0
    for termo in consulta:
        idf = bm25.idf.get(termo)
        if not idf:
            continue
        tf = contagem.get(termo, 0)
        normalizador = bm25.k1 * (1 - bm25.b + bm25.b * len(documento) / bm25.avgdl)
        total += idf * tf * (bm25.k1 + 1) / (tf + normalizador)
    return total


def pontuar_bm25(pares: pd.DataFrame, corpus: Sequence[str]) -> np.ndarray:
    """BM25 Okapi simetrizado: média das duas direções, com IDF e tamanho médio do `corpus`."""
    textos_a, textos_b = _textos(pares)
    if len(corpus) == 0:
        raise ValueError("corpus vazio: o BM25 não tem estatística de coleção.")
    bm25 = BM25Okapi([_tokens(t) for t in corpus])
    scores = []
    for a, b in zip(textos_a, textos_b, strict=True):
        tokens_a, tokens_b = _tokens(a), _tokens(b)
        scores.append(
            (
                _bm25_direcional(bm25, tokens_a, tokens_b)
                + _bm25_direcional(bm25, tokens_b, tokens_a)
            )
            / 2
        )
    return np.array(scores, dtype=float)


def pontuar_pares_lexico(
    metodo: str, pares: pd.DataFrame, corpus: Sequence[str] | None = None
) -> np.ndarray:
    """Despacha para o pontuador lexical; `tfidf` e `bm25` exigem `corpus`."""
    if metodo not in METODOS_LEXICOS:
        raise ValueError(f"método não lexical ou desconhecido: {metodo!r} ({METODOS_LEXICOS}).")
    if metodo == "jaccard":
        return pontuar_jaccard(pares)
    if metodo == "levenshtein":
        return pontuar_levenshtein(pares)
    if corpus is None:
        raise ValueError(f"{metodo} exige `corpus` (vocabulário e IDF vêm dele).")
    return pontuar_tfidf(pares, corpus) if metodo == "tfidf" else pontuar_bm25(pares, corpus)


# ── Validação ponderada dentro da blocagem congelada (P2 do autor) — T9b ─────────────────
# A validação vem do pool (top-100 de três métodos) e não segue a distribuição da blocagem
# congelada (TF-IDF, k=20, entre lojas). Restringe-se aos pares dentro dela e repondera-se pela
# população de cada estrato (N_h = pares únicos do top-k no estrato; dado de desenho, sem rótulo).
# Os pesos nunca olham o rótulo (ADR-0004); o rótulo só entra em `y_true`.

COLUNAS_VALIDACAO_PONDERADA = ["id_par", "id_a", "id_b", "y_true", "score_tfidf", "estrato", "peso"]


class ValidacaoPonderada(NamedTuple):
    """Pares da validação dentro da blocagem, com estrato e peso, e o que ficou de fora."""

    pares: pd.DataFrame  # COLUNAS_VALIDACAO_PONDERADA
    populacao: dict[str, float]  # N_h de todos os estratos do top-k, inclusive os sem par
    estratos_sem_par: list[str]  # estratos da população sem nenhum par na validação
    n_fora_da_blocagem: int
    n_match_fora_da_blocagem: int


def _exigir_colunas(tabela: pd.DataFrame, colunas: Sequence[str], nome: str) -> None:
    faltam = [c for c in colunas if c not in tabela.columns]
    if faltam:
        raise ValueError(f"{nome} sem as colunas {faltam}.")


def _chaves_nao_ordenadas(tabela: pd.DataFrame) -> pd.DataFrame:
    a, c = tabela["id_a"].to_numpy(), tabela["id_b"].to_numpy()
    return pd.DataFrame({"id_a": np.where(a < c, a, c), "id_b": np.where(a < c, c, a)})


def montar_validacao_ponderada(
    validacao: pd.DataFrame,
    candidatos: pd.DataFrame,
    universo: pd.DataFrame,
    faixas: list[float],
    score_minimo_digito_divergente: float,
) -> ValidacaoPonderada:
    """Restringe a validação ao top-k congelado, atribui estrato e peso a cada par.

    `candidatos`: pares únicos do top-k (`id_a` < `id_b`, `score`), entre lojas. `validacao`: lê só
    `id_par`, `id_a`, `id_b` e `rotulo` (`match`/`nao_match`). Falha alto se `candidatos` ou
    `validacao` tiverem par duplicado (não ordenado), `candidatos` não vier com `id_a` < `id_b`,
    o rótulo não for binário ou nenhum par da validação cair dentro da blocagem.
    """
    _exigir_colunas(validacao, ["id_par", "id_a", "id_b", "rotulo"], "validacao")
    _exigir_colunas(candidatos, ["id_a", "id_b", "score"], "candidatos")
    if (candidatos["id_a"] >= candidatos["id_b"]).any():
        raise ValueError("candidatos deve vir com id_a < id_b (um par único, não ordenado).")
    if candidatos.duplicated(["id_a", "id_b"]).any():
        raise ValueError("candidatos com par duplicado.")
    rotulos_invalidos = sorted(set(validacao["rotulo"]) - {"match", "nao_match"})
    if rotulos_invalidos:
        raise ValueError(f"rotulo da validação deve ser match ou nao_match: {rotulos_invalidos}.")

    chaves = _chaves_nao_ordenadas(validacao)
    if chaves.duplicated().any():
        raise ValueError("validacao com par duplicado (mesmo par com os ids em qualquer ordem).")

    estrato_do_candidato = construcao.atribuir_estratos(
        candidatos, universo, faixas, score_minimo_digito_divergente
    )
    populacao = {str(e): float(n) for e, n in estrato_do_candidato.value_counts().items()}
    referencia = candidatos.assign(estrato=estrato_do_candidato.to_numpy())[
        ["id_a", "id_b", "score", "estrato"]
    ].rename(columns={"score": "score_tfidf"})

    unidos = pd.concat([validacao.reset_index(drop=True), chaves.add_suffix("_k")], axis=1).merge(
        referencia.rename(columns={"id_a": "id_a_k", "id_b": "id_b_k"}),
        on=["id_a_k", "id_b_k"],
        how="left",
        validate="many_to_one",
    )
    dentro = unidos["estrato"].notna().to_numpy()
    y_true = (unidos["rotulo"] == "match").to_numpy()
    n_fora = int((~dentro).sum())
    n_match_fora = int((y_true & ~dentro).sum())
    if not dentro.any():
        raise ValueError("nenhum par da validação está dentro da blocagem congelada.")

    pares = unidos.loc[dentro].reset_index(drop=True)
    pesos, sem_par = harness.pesos_da_validacao(pares["estrato"].to_numpy(), populacao)
    pares = pares.assign(y_true=(pares["rotulo"] == "match").to_numpy(), peso=pesos)[
        COLUNAS_VALIDACAO_PONDERADA
    ]
    return ValidacaoPonderada(pares, populacao, sem_par, n_fora, n_match_fora)


def resumir_validacao_por_estrato(v: ValidacaoPonderada) -> pd.DataFrame:
    """Por estrato da população: populacao, n_validacao, n_match_validacao e peso_por_par."""
    por_estrato = v.pares.groupby("estrato").agg(
        n_validacao=("y_true", "size"), n_match_validacao=("y_true", "sum")
    )
    linhas = []
    for estrato in sorted(v.populacao):
        n = int(por_estrato["n_validacao"].get(estrato, 0))
        n_match = int(por_estrato["n_match_validacao"].get(estrato, 0))
        linhas.append(
            {
                "estrato": estrato,
                "populacao": v.populacao[estrato],
                "n_validacao": n,
                "n_match_validacao": n_match,
                "peso_por_par": v.populacao[estrato] / n if n else float("nan"),
            }
        )
    return pd.DataFrame(linhas)


# ── Validação: scores, limiar e ICs (P2 do autor) — T10a ────────────────────────────────
# Roda ANTES do congelamento e não lê o teste nem a TAIL: só a validação e a blocagem congelada.
# O limiar sai daqui, nunca do teste (ADR-0013 item 6); o teste só é pontuado na T10b, depois do
# registro de congelamento.

COLUNAS_LIMIARES = [
    "metodo", "n_pares", "n_match", "n_fora_da_blocagem", "n_match_fora_da_blocagem",
    "limiar_ponderado", "f1_ponderado", "precisao_ponderada", "recall_ponderado",
    "pr_auc_ponderada", "limiar_ic_baixo", "limiar_ic_alto", "pr_auc_ic_baixo", "pr_auc_ic_alto",
    "limiar_sem_pesos", "f1_sem_pesos",
]  # fmt: skip


def _tabela_predicao(
    ids: pd.Series, metodo: str, conjunto: str, score: np.ndarray, limiar: float, hash_config: str
) -> pd.DataFrame:
    """Tabela de predições p×p no contrato do harness: `predicao = score >= limiar`."""
    return pd.DataFrame(
        {
            "id_par": ids.to_numpy(),
            "fatia": "produto_produto",
            "conjunto": conjunto,
            "metodo": metodo,
            "score": score,
            "tem_predicao": True,
            "limiar": limiar,
            "predicao": score >= limiar,
            "hash_config": hash_config,
        }
    )


def _gravar_csv(tabela: pd.DataFrame, caminho: Path) -> None:
    """Grava o CSV por troca atômica (arquivo temporário e `os.replace`)."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        tabela.to_csv(temporario, index=False)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def executar_validacao(
    diretorio_processados: Path = DADOS_PROCESSADOS,
    diretorio_predicoes: Path = RESULTADOS_PREDICOES,
    diretorio_metricas: Path = RESULTADOS_METRICAS,
    caminho_config_avaliacao: Path = CONFIG_AVALIACAO,
    caminho_config_blocagem: Path | None = None,
) -> pd.DataFrame:
    """Pontua a validação dentro da blocagem, escolhe o limiar de cada método e grava.

    Lê `produtos_limpos.parquet` e `validacao_pxp.parquet` (nada mais). Para cada método da config:
    score de cada par, limiar que maximiza o F1 ponderado (P2), PR-AUC ponderada, IC bootstrap
    estratificado do limiar e da PR-AUC, e o limiar sem pesos como sensibilidade pré-registrada.
    Grava `produto_produto_validacao_{metodo}.parquet` (contrato do harness), `limiares_pxp.csv` e
    `validacao_pxp_por_estrato.csv`. Tudo é calculado e validado antes da primeira gravação, e cada
    arquivo é gravado por troca atômica: se algo falhar antes, nada é criado nem alterado. Falha
    alto se faltar insumo, se um método não tiver pontuador, se não houver `match` dentro da
    blocagem ou se o TF-IDF do pontuador divergir do score da blocagem.
    """
    cfg = harness.carregar_config_avaliacao(caminho_config_avaliacao)
    sem_pontuador = [m for m in cfg["metodos"] if m not in METODOS_LEXICOS]
    if sem_pontuador:
        raise ValueError(f"métodos sem pontuador lexical na validação (T10a): {sem_pontuador}")
    cfg_blocagem = construcao.carregar_config_pxp(
        caminho_config_blocagem or construcao.CONFIG_BLOCAGEM_PXP
    )
    faixas = cfg_blocagem["faixas"]
    minimo = cfg_blocagem["score_minimo_digito_divergente"]
    if (
        cfg_blocagem["metodo"] is None
        or cfg_blocagem["k"] is None
        or faixas is None
        or minimo is None
    ):
        raise ValueError("config da blocagem p×p sem método, k, faixas ou mínimo congelados")

    caminho_produtos = diretorio_processados / "produtos_limpos.parquet"
    caminho_validacao = diretorio_processados / "validacao_pxp.parquet"
    for caminho in (caminho_produtos, caminho_validacao):
        if not caminho.is_file():
            raise FileNotFoundError(f"{caminho} não existe")
    universo = construcao.deduplicar_por_texto_e_loja(pd.read_parquet(caminho_produtos))
    validacao = pd.read_parquet(caminho_validacao)

    ranking = construcao.ranquear_entre_lojas(universo, cfg_blocagem["metodo"], cfg_blocagem["k"])
    candidatos = construcao.pares_unicos_do_ranking(ranking)
    v = montar_validacao_ponderada(validacao, candidatos, universo, faixas, minimo)
    pares = v.pares.merge(
        validacao[["id_par", "descricao_a", "descricao_b"]], on="id_par", validate="one_to_one"
    )
    n_match = int(pares["y_true"].sum())
    if n_match == 0:
        raise ValueError("nenhum match dentro da blocagem: o limiar não é identificável")

    corpus = universo["descricao"].tolist()
    y_true, pesos = pares["y_true"].to_numpy(), pares["peso"].to_numpy()
    estratos = pares["estrato"].to_numpy()
    hash_config = harness.hash_insumo(caminho_config_avaliacao)
    ids = pares["id_par"].tolist()
    linhas, predicoes = [], {}
    for metodo in cfg["metodos"]:
        score = pontuar_pares_lexico(metodo, pares, corpus)
        if metodo == "tfidf" and not np.allclose(score, pares["score_tfidf"], rtol=0, atol=1e-9):
            raise ValueError(
                "TF-IDF do pontuador diverge do score da blocagem: o estrato deixaria de ter o "
                "mesmo significado para o baseline"
            )
        escolha = harness.escolher_limiar(y_true, score, pesos)
        sem_pesos = harness.escolher_limiar(y_true, score)
        opcoes = {"n_boot": cfg["n_boot"], "seed": cfg["seed"], "nivel": cfg["nivel"]}
        limiar_ic = harness.ic_limiar(y_true, score, pesos, estratos, **opcoes)
        pr_ic = harness.ic_pr_auc_ponderada(y_true, score, pesos, estratos, **opcoes)
        linhas.append(
            {
                "metodo": metodo,
                "n_pares": len(pares),
                "n_match": n_match,
                "n_fora_da_blocagem": v.n_fora_da_blocagem,
                "n_match_fora_da_blocagem": v.n_match_fora_da_blocagem,
                "limiar_ponderado": escolha.limiar,
                "f1_ponderado": escolha.f1,
                "precisao_ponderada": escolha.precisao,
                "recall_ponderado": escolha.recall,
                "pr_auc_ponderada": harness.pr_auc_ponderada(y_true, score, pesos),
                "limiar_ic_baixo": limiar_ic[0],
                "limiar_ic_alto": limiar_ic[1],
                "pr_auc_ic_baixo": pr_ic[0],
                "pr_auc_ic_alto": pr_ic[1],
                "limiar_sem_pesos": sem_pesos.limiar,
                "f1_sem_pesos": sem_pesos.f1,
            }
        )
        predicao = _tabela_predicao(
            pares["id_par"], metodo, "validacao", score, escolha.limiar, hash_config
        )
        harness.validar_predicoes(predicao, ids)
        predicoes[metodo] = predicao

    tabela = pd.DataFrame(linhas)[COLUNAS_LIMIARES]
    por_estrato = resumir_validacao_por_estrato(v)
    for metodo, predicao in predicoes.items():
        caminho = harness.caminho_predicoes(
            diretorio_predicoes, "produto_produto", "validacao", metodo
        )
        harness.gravar_predicoes(predicao, ids, caminho)
    _gravar_csv(tabela, diretorio_metricas / "limiares_pxp.csv")
    _gravar_csv(por_estrato, diretorio_metricas / "validacao_pxp_por_estrato.csv")
    logger.info("validação: %d pares dentro da blocagem, %d match", len(pares), n_match)
    return tabela


# ── Teste: só pontuar, depois do congelamento (P2; ADR-0013 item 6) — T10b ───────────────
# Recusa rodar sem registro de congelamento válido. O limiar vem do `limiares_pxp.csv` congelado
# (da validação), nunca do teste. O rótulo do teste não entra no cálculo do score.


def _caminho_relativo_a(arquivo: Path, raiz: Path) -> str:
    try:
        return arquivo.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError as falha:
        raise harness.CongelamentoViolado(
            f"insumo fora da raiz do congelamento: {arquivo}"
        ) from falha


def _exigir_no_registro(usados: Sequence[Path], registro: Path, raiz: Path) -> None:
    registrados = set(harness.caminhos_congelados(registro).values())
    for usado in usados:
        relativo = _caminho_relativo_a(usado, raiz)
        if relativo not in registrados:
            raise harness.CongelamentoViolado(
                f"insumo usado mas fora do registro de congelamento: {relativo}"
            )


def executar_teste(
    diretorio_processados: Path = DADOS_PROCESSADOS,
    diretorio_predicoes: Path = RESULTADOS_PREDICOES,
    diretorio_metricas: Path = RESULTADOS_METRICAS,
    caminho_config_avaliacao: Path = CONFIG_AVALIACAO,
    caminho_registro: Path = REGISTRO_CONGELAMENTO,
    raiz: Path = Path("."),
) -> pd.DataFrame:
    """Pontua o teste p×p com os limiares congelados e grava as predições de cada método.

    Antes de abrir o teste: `verificar_congelamento` (todo insumo registrado igual ao do registro) e
    a conferência de que a config, o `limiares_pxp.csv`, o `produtos_limpos.parquet` e o
    `teste_pxp.parquet` usados constam do registro. Só lê `descricao_a` e `descricao_b` do teste
    para pontuar (o rótulo nunca entra), com o universo de produtos como corpus. Grava
    `produto_produto_teste_{metodo}.parquet` e recusa (`FileExistsError`, nada alterado) se algum
    já existir: um número do teste, uma vez. Devolve `metodo`, `n_pares`, `limiar`.
    """
    harness.verificar_congelamento(caminho_registro, raiz)
    caminho_limiares = diretorio_metricas / "limiares_pxp.csv"
    caminho_produtos = diretorio_processados / "produtos_limpos.parquet"
    caminho_teste = diretorio_processados / "teste_pxp.parquet"
    _exigir_no_registro(
        (caminho_config_avaliacao, caminho_limiares, caminho_produtos, caminho_teste),
        caminho_registro,
        raiz,
    )

    cfg = harness.carregar_config_avaliacao(caminho_config_avaliacao)
    sem_pontuador = [m for m in cfg["metodos"] if m not in METODOS_LEXICOS]
    if sem_pontuador:
        raise ValueError(f"métodos sem pontuador lexical no teste (T10b): {sem_pontuador}")
    destinos = {
        m: harness.caminho_predicoes(diretorio_predicoes, "produto_produto", "teste", m)
        for m in cfg["metodos"]
    }
    existentes = [str(d) for d in destinos.values() if d.exists()]
    if existentes:
        raise FileExistsError(f"predições do teste já existem (um número, uma vez): {existentes}")

    limiares = pd.read_csv(caminho_limiares)
    faltam = [m for m in cfg["metodos"] if m not in set(limiares["metodo"])]
    if faltam:
        raise ValueError(f"limiar congelado ausente para os métodos {faltam} em {caminho_limiares}")
    limiar_de = dict(zip(limiares["metodo"], limiares["limiar_ponderado"].astype(float)))

    teste = pd.read_parquet(caminho_teste)
    _exigir_colunas(teste, ["id_par", "descricao_a", "descricao_b"], "teste")
    pares = teste[["descricao_a", "descricao_b"]]  # o rótulo nunca entra no cálculo do score
    universo = construcao.deduplicar_por_texto_e_loja(pd.read_parquet(caminho_produtos))
    corpus = universo["descricao"].tolist()
    hash_config = harness.hash_insumo(caminho_config_avaliacao)
    ids = teste["id_par"].tolist()

    predicoes, linhas = {}, []
    for metodo in cfg["metodos"]:
        score = pontuar_pares_lexico(metodo, pares, corpus)
        predicao = _tabela_predicao(
            teste["id_par"], metodo, "teste", score, limiar_de[metodo], hash_config
        )
        harness.validar_predicoes(predicao, ids)
        predicoes[metodo] = predicao
        linhas.append({"metodo": metodo, "n_pares": len(teste), "limiar": limiar_de[metodo]})
    for metodo, predicao in predicoes.items():
        harness.gravar_predicoes(predicao, ids, destinos[metodo])
    logger.info("teste: %d pares pontuados por %d métodos", len(teste), len(predicoes))
    return pd.DataFrame(linhas)


# ── Métricas dos baselines no teste (P1 do autor; ADR-0018) — T10c ───────────────────────
# Só depois do congelamento e da T10b (as predições do teste já existem). É a primeira vez que o
# rótulo do teste é lido, e só para medir. Relato por estrato como resultado principal, mais a
# estimativa ponderada com IC estratificado, sempre com e sem `autor_adjudicacao`, e a
# sensibilidade pré-registrada só com os estratos de score >= 0,5 (sem a faixa mais baixa).

ESTRATOS_SCORE_BAIXO = (
    "[0.00, 0.50)",
)  # faixa abaixo de 0,5: sai na sensibilidade de score >= 0,5
VERSOES_ADJUDICACAO = ("com_adjudicacao", "sem_adjudicacao")
ESCOPOS = ("todos_os_estratos", "score_minimo_0_5")
COLUNAS_BASELINES_POR_ESTRATO = [
    "versao", "metodo", "estrato", "n", "n_match", "tp", "fp", "fn", "tn",
    "precisao", "recall", "f1", "especificidade",
]  # fmt: skip
COLUNAS_BASELINES_PONDERADO = [
    "versao", "escopo", "metodo", "n_pares", "tp", "fp", "fn", "tn", "precisao", "recall", "f1",
    "precisao_ic_baixo", "precisao_ic_alto", "recall_ic_baixo", "recall_ic_alto",
    "f1_ic_baixo", "f1_ic_alto", "precisao_bruta", "recall_bruto", "f1_bruto",
]  # fmt: skip


def executar_metricas_teste(
    diretorio_processados: Path = DADOS_PROCESSADOS,
    diretorio_predicoes: Path = RESULTADOS_PREDICOES,
    diretorio_metricas: Path = RESULTADOS_METRICAS,
    caminho_config_avaliacao: Path = CONFIG_AVALIACAO,
    caminho_registro: Path = REGISTRO_CONGELAMENTO,
    raiz: Path = Path("."),
) -> dict[str, pd.DataFrame]:
    """Métricas dos baselines no teste p×p: por estrato e ponderadas, com e sem adjudicação.

    Recusa sem registro de congelamento válido, e exige que a config, o `teste_pxp.parquet` e o
    `teste_pxp_resumo.csv` usados constem do registro. Lê as predições da T10b (contrato do
    harness, `hash_config` igual ao da config atual, ids iguais aos do teste). Grava
    `baselines_pxp_por_estrato.csv` e `baselines_pxp_ponderado.csv` e recusa (`FileExistsError`,
    nada alterado) se algum já existir. Devolve `{"por_estrato": ..., "ponderado": ...}`.
    """
    harness.verificar_congelamento(caminho_registro, raiz)
    caminho_teste = diretorio_processados / "teste_pxp.parquet"
    caminho_resumo = diretorio_metricas / "teste_pxp_resumo.csv"
    _exigir_no_registro(
        (caminho_config_avaliacao, caminho_teste, caminho_resumo), caminho_registro, raiz
    )
    cfg = harness.carregar_config_avaliacao(caminho_config_avaliacao)
    sem_pontuador = [m for m in cfg["metodos"] if m not in METODOS_LEXICOS]
    if sem_pontuador:
        raise ValueError(f"métodos sem pontuador lexical nas métricas (T10c): {sem_pontuador}")
    destinos = {
        "por_estrato": diretorio_metricas / "baselines_pxp_por_estrato.csv",
        "ponderado": diretorio_metricas / "baselines_pxp_ponderado.csv",
    }
    existentes = [str(d) for d in destinos.values() if d.exists()]
    if existentes:
        raise FileExistsError(f"métricas do teste já existem (um número, uma vez): {existentes}")

    teste = pd.read_parquet(caminho_teste)
    _exigir_colunas(
        teste, ["id_par", "rotulo", "fonte_rotulo", "estrato", "prob_inclusao"], "teste"
    )
    invalidos = sorted(set(teste["rotulo"]) - {"match", "nao_match"})
    if invalidos:
        raise ValueError(f"rotulo do teste final deve ser match ou nao_match: {invalidos}")
    populacao = harness.populacao_do_teste(teste, pd.read_csv(caminho_resumo))

    ids = teste["id_par"].tolist()
    hash_config = harness.hash_insumo(caminho_config_avaliacao)
    previsto_por_metodo: dict[str, pd.Series] = {}
    for metodo in cfg["metodos"]:
        caminho = harness.caminho_predicoes(diretorio_predicoes, "produto_produto", "teste", metodo)
        if not caminho.is_file():
            raise FileNotFoundError(f"predições do teste de {metodo!r} não existem: {caminho}")
        lido = harness.ler_predicoes(caminho, ids)
        if (lido["hash_config"] != hash_config).any():
            raise ValueError(f"hash_config das predições de {metodo!r} difere da config atual")
        previsto_por_metodo[metodo] = lido.set_index("id_par")["predicao"]

    opcoes = {"n_boot": cfg["n_boot"], "seed": cfg["seed"], "nivel": cfg["nivel"]}
    manter_score_minimo = [e for e in populacao if e not in ESTRATOS_SCORE_BAIXO]
    por_estrato, ponderado = [], []
    for versao in VERSOES_ADJUDICACAO:
        do_teste = teste if versao == "com_adjudicacao" else harness.sem_adjudicacao(teste)
        for escopo in ESCOPOS:
            if escopo == "todos_os_estratos":
                recorte, populacao_escopo = do_teste, populacao
            else:
                recorte, populacao_escopo = harness.restringir_estratos(
                    do_teste, populacao, manter_score_minimo
                )
            y_true = (recorte["rotulo"] == "match").to_numpy()
            estratos = recorte["estrato"].to_numpy()
            for metodo in cfg["metodos"]:
                previsto = previsto_por_metodo[metodo].loc[recorte["id_par"]].to_numpy(dtype=bool)
                pond = harness.metricas_ponderadas(y_true, previsto, estratos, populacao_escopo)
                bruto = harness.metricas_binarias(y_true, previsto)
                linha = {"versao": versao, "escopo": escopo, "metodo": metodo}
                linha |= {"n_pares": len(recorte)}
                linha |= {k: pond[k] for k in ("tp", "fp", "fn", "tn", "precisao", "recall", "f1")}
                for metrica in ("precisao", "recall", "f1"):
                    baixo, alto = harness.ic_ponderado(
                        y_true, previsto, estratos, populacao_escopo, metrica=metrica, **opcoes
                    )
                    linha[f"{metrica}_ic_baixo"], linha[f"{metrica}_ic_alto"] = baixo, alto
                linha |= {
                    "precisao_bruta": bruto["precisao"],
                    "recall_bruto": bruto["recall"],
                    "f1_bruto": bruto["f1"],
                }
                ponderado.append(linha)
                if escopo == "todos_os_estratos":
                    relato = harness.metricas_por_estrato(y_true, previsto, estratos)
                    por_estrato.append(relato.assign(versao=versao, metodo=metodo))

    tabelas = {
        "por_estrato": pd.concat(por_estrato, ignore_index=True)[COLUNAS_BASELINES_POR_ESTRATO],
        "ponderado": pd.DataFrame(ponderado)[COLUNAS_BASELINES_PONDERADO],
    }
    for nome, caminho in destinos.items():
        _gravar_csv(tabelas[nome], caminho)
    logger.info("métricas do teste gravadas em %s", diretorio_metricas)
    return tabelas


# ── Predições salvas da TAIL (benchmark externo, ADR-0013 item 6; spec 002 RF5) — T8 ───
# Só leitura da cópia local curada (`dados/brutos/tail`, fora do git, uso só local). As predições
# nunca servem de rótulo de treino (ADR-0013 item 7).

DADOS_BRUTOS_TAIL = Path("dados/brutos/tail")
BENCHMARK_TAIL = "pairs_to_label.csv"
# nome do baseline externo -> (arquivo, coluna de predição). O vínculo "sem sufixo = Gemini" é
# inferência por eliminação (os outros dois arquivos trazem o nome do modelo): não verificada com
# a TAIL. O golden test é o que confirma, pelo TP/FP/FN publicado.
PREDICOES_TAIL = {
    "gemini_weighted": ("pairs_normalized.csv", "weighted_pred"),
    "gpt_weighted": ("pairs_normalized_openai_gpt5.4mini.csv", "weighted_pred"),
    "deepseek_weighted": ("pairs_normalized_deepseek.csv", "weighted_pred"),
    "tfidf_palavra": ("baseline_predictions.csv", "pred_tfidf_word"),
    "tfidf_caractere": ("baseline_predictions.csv", "pred_tfidf_char"),
}
SIMILARIDADES_TAIL = {
    "sim_tfidf_palavra": ("baseline_predictions.csv", "sim_tfidf_word"),
    "sim_tfidf_caractere": ("baseline_predictions.csv", "sim_tfidf_char"),
}
# TP/FP/FN publicados (spec 002 RF5), com o benchmark de 1.200 pares e 30 positivos.
PUBLICADOS_TAIL = {
    "gemini_weighted": (20, 1, 10),
    "gpt_weighted": (13, 15, 17),
    "deepseek_weighted": (16, 26, 14),
    "tfidf_palavra": (20, 17, 10),
    "tfidf_caractere": (19, 18, 11),
}


def _ler_manifest(diretorio: Path) -> dict[str, str]:
    manifest = diretorio / "MANIFEST.sha256"
    if not manifest.is_file():
        raise FileNotFoundError(f"{manifest} não existe: sem o MANIFEST não há conferência.")
    esperados: dict[str, str] = {}
    for linha in manifest.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            soma, nome = linha.split(maxsplit=1)
            esperados[nome.strip().lstrip("*")] = soma
    return esperados


def _csv_tail(diretorio: Path, nome: str, esperados: dict[str, str]) -> pd.DataFrame:
    """Lê um CSV da TAIL como texto, depois de conferir existência e SHA-256 contra o MANIFEST."""
    caminho = diretorio / nome
    if not caminho.is_file():
        raise FileNotFoundError(f"{caminho} não existe.")
    if nome not in esperados:
        raise ValueError(f"{nome} não consta no MANIFEST.sha256 de {diretorio}.")
    if hashlib.sha256(caminho.read_bytes()).hexdigest() != esperados[nome]:
        raise ValueError(f"SHA-256 de {nome} difere do MANIFEST.sha256: arquivo alterado.")
    return pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def _coluna_zero_um(quadro: pd.DataFrame, coluna: str, nome: str, o_que: str) -> np.ndarray:
    valores = quadro[coluna].str.strip()
    invalidos = sorted(set(valores) - {"0", "1"})
    if invalidos:
        raise ValueError(f"{o_que} {coluna!r} de {nome} deve ser 0 ou 1; achei {invalidos[:5]}.")
    return (valores == "1").to_numpy(dtype=bool)


def ler_predicoes_tail(diretorio: Path = DADOS_BRUTOS_TAIL, n_esperado: int = 1200) -> pd.DataFrame:
    """Benchmark e predições salvas da TAIL alinhados por linha, conferidos pelo MANIFEST.

    Colunas: `title_a`, `title_b`, `y_true` (bool, rótulo com `strip()`), uma coluna booleana por
    baseline externo (`PREDICOES_TAIL`) e as similaridades TF-IDF da TAIL (`SIMILARIDADES_TAIL`).
    Falha alto se o diretório ou o MANIFEST faltarem, se algum SHA-256 divergir, se o número de
    linhas for diferente de `n_esperado`, se os títulos ou os rótulos não baterem linha a linha
    com o benchmark, ou se uma predição não for 0/1. Nunca escreve no diretório.
    """
    if not diretorio.is_dir():
        raise FileNotFoundError(f"diretório da TAIL não existe: {diretorio}")
    esperados = _ler_manifest(diretorio)

    benchmark = _csv_tail(diretorio, BENCHMARK_TAIL, esperados)
    faltam = [c for c in ("title_a", "title_b", "label") if c not in benchmark.columns]
    if faltam:
        raise ValueError(f"{BENCHMARK_TAIL} sem as colunas {faltam}.")
    if len(benchmark) != n_esperado:
        raise ValueError(f"{BENCHMARK_TAIL} tem {len(benchmark)} linhas; esperado {n_esperado}.")
    titulos_a = benchmark["title_a"].str.strip()
    titulos_b = benchmark["title_b"].str.strip()
    y_true = _coluna_zero_um(benchmark, "label", BENCHMARK_TAIL, "rótulo")

    saida = pd.DataFrame(
        {"title_a": benchmark["title_a"], "title_b": benchmark["title_b"], "y_true": y_true}
    )
    lidos: dict[str, pd.DataFrame] = {}

    def do_arquivo(nome: str) -> pd.DataFrame:
        if nome in lidos:
            return lidos[nome]
        quadro = _csv_tail(diretorio, nome, esperados)
        ausentes = [c for c in ("title_a", "title_b", "label") if c not in quadro.columns]
        if ausentes:
            raise ValueError(f"{nome} sem as colunas {ausentes}.")
        if len(quadro) != n_esperado:
            raise ValueError(f"{nome} tem {len(quadro)} linhas; esperado {n_esperado}.")
        if not (
            (quadro["title_a"].str.strip().to_numpy() == titulos_a.to_numpy()).all()
            and (quadro["title_b"].str.strip().to_numpy() == titulos_b.to_numpy()).all()
        ):
            raise ValueError(f"títulos de {nome} não batem linha a linha com o benchmark.")
        if not (_coluna_zero_um(quadro, "label", nome, "rótulo") == y_true).all():
            raise ValueError(f"rótulo de {nome} difere do benchmark ({BENCHMARK_TAIL}).")
        lidos[nome] = quadro
        return quadro

    for baseline, (nome, coluna) in PREDICOES_TAIL.items():
        quadro = do_arquivo(nome)
        if coluna not in quadro.columns:
            raise ValueError(f"{nome} sem a coluna {coluna!r}.")
        saida[baseline] = _coluna_zero_um(quadro, coluna, nome, "predição")
    for similaridade, (nome, coluna) in SIMILARIDADES_TAIL.items():
        quadro = do_arquivo(nome)
        if coluna not in quadro.columns:
            raise ValueError(f"{nome} sem a coluna {coluna!r}.")
        try:
            saida[similaridade] = pd.to_numeric(quadro[coluna].str.strip()).to_numpy(dtype=float)
        except ValueError as falha:
            raise ValueError(f"{coluna!r} de {nome} não é numérica: {falha}") from falha
    return saida


# ── Benchmark externo da TAIL (ADR-0013 item 6; spec 002 RF5; spec 004 RF7) — T13 ────────
# Exploratório, só produto × produto, sem blocagem (os pares já são dados). O limiar é o da
# validação do TCC (congelado), nunca o do benchmark. Só depois do congelamento. O golden test
# tem de reproduzir os TP/FP/FN publicados ANTES de qualquer número novo. Nada da TAIL é versionado.

VERSOES_TAIL = ("completo", "sem_pares_de_sufixo")
# Sensibilidade pré-registrada (spec 004 RF7), definida antes de ver qualquer resultado: um par "só
# difere por sufixo" se, nos tokens normalizados, o título mais curto tem no máximo
# `SUFIXO_MAX_TOKENS_FINAIS` token fora do prefixo comum, e o prefixo comum tem pelo menos
# `SUFIXO_MIN_PREFIXO_TOKENS` tokens. Definição do Claude, a confirmar pelo autor.
SUFIXO_MAX_TOKENS_FINAIS = 1
SUFIXO_MIN_PREFIXO_TOKENS = 2
COLUNAS_TAIL_METRICAS = [
    "versao", "origem", "baseline", "limiar", "n_pares", "n_positivos", "tp", "fp", "fn", "tn",
    "precisao", "recall", "f1", "precisao_ic_baixo", "precisao_ic_alto", "recall_ic_baixo",
    "recall_ic_alto", "f1_ic_baixo", "f1_ic_alto", "pr_auc", "pr_auc_ic_baixo", "pr_auc_ic_alto",
]  # fmt: skip
COLUNAS_TAIL_MCNEMAR = [
    "versao", "baseline_tcc", "baseline_tail", "b", "c", "pvalor",
    "delta_f1", "delta_f1_ic_baixo", "delta_f1_ic_alto",
]  # fmt: skip


def _prefixo_comum(a: list[str], b: list[str]) -> int:
    n = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        n += 1
    return n


def pares_so_sufixo(titulos_a: Sequence[str], titulos_b: Sequence[str]) -> np.ndarray:
    """Marca os pares que só diferem por sufixo (definição pré-registrada acima)."""
    if len(titulos_a) != len(titulos_b):
        raise ValueError("titulos_a e titulos_b devem ter o mesmo tamanho.")
    marcados = []
    for a, b in zip(titulos_a, titulos_b, strict=True):
        tokens_a, tokens_b = _tokens(a), _tokens(b)
        comum = _prefixo_comum(tokens_a, tokens_b)
        fora_do_prefixo = min(len(tokens_a), len(tokens_b)) - comum
        marcados.append(
            comum >= SUFIXO_MIN_PREFIXO_TOKENS and fora_do_prefixo <= SUFIXO_MAX_TOKENS_FINAIS
        )
    return np.array(marcados, dtype=bool)


def clusters_de_titulos(titulos_a: Sequence[str], titulos_b: Sequence[str]) -> np.ndarray:
    """Cluster de cada linha: componente conexo do grafo de títulos (uma aresta por linha).

    Duas linhas que compartilham um título, direta ou transitivamente, caem no mesmo cluster. É
    uma partição das linhas (nenhuma linha tem os dois títulos em clusters diferentes), com ids
    inteiros por ordem de primeira aparição. Usa os textos como vêm, com `strip()`.
    """
    if len(titulos_a) != len(titulos_b):
        raise ValueError("titulos_a e titulos_b devem ter o mesmo tamanho.")
    n = len(titulos_a)
    if n == 0:
        return np.empty(0, dtype=int)
    codigos, _ = pd.factorize(pd.Series([t.strip() for t in (*titulos_a, *titulos_b)]))
    lado_a, lado_b = codigos[:n], codigos[n:]
    tamanho = int(codigos.max()) + 1
    grafo = coo_matrix((np.ones(n), (lado_a, lado_b)), shape=(tamanho, tamanho))
    _, componente = connected_components(grafo, directed=False)
    return np.asarray(pd.factorize(componente[lado_a])[0], dtype=int)


def _percentis(replicas: np.ndarray, nivel: float) -> tuple[float, float]:
    definidas = replicas[~np.isnan(replicas)]
    if len(definidas) == 0:
        return (float("nan"), float("nan"))
    alfa = (1.0 - nivel) / 2.0
    baixo, alto = np.quantile(definidas, [alfa, 1.0 - alfa])
    return (float(baixo), float(alto))


def _replicas_por_cluster(
    y_true: np.ndarray,
    grupos: np.ndarray,
    previstos: Mapping[str, np.ndarray],
    scores: Mapping[str, np.ndarray],
    n_boot: int,
    seed: int,
) -> tuple[dict[str, dict[str, np.ndarray]], dict[str, np.ndarray]]:
    """Réplicas bootstrap por cluster, **as mesmas para todos os baselines** (pareadas).

    Devolve, por baseline, as réplicas de precisão, recall e F1 e, para os que têm score, as de
    PR-AUC. Compartilhar as reamostras é o que torna o IC do ΔF1 pareado e barato.
    """
    rng = np.random.default_rng(seed)
    metricas = {
        nome: {m: np.full(n_boot, np.nan) for m in ("precisao", "recall", "f1")}
        for nome in previstos
    }
    pr_auc = {nome: np.full(n_boot, np.nan) for nome in scores}
    for r in range(n_boot):
        idx = harness.reamostrar_indices(len(y_true), rng, grupos=grupos)
        y = y_true[idx]
        for nome, previsto in previstos.items():
            c = harness.contar_confusao(y, previsto[idx])
            metricas[nome]["precisao"][r] = harness.precisao(c)
            metricas[nome]["recall"][r] = harness.recall(c)
            metricas[nome]["f1"][r] = harness.f1(c)
        for nome, score in scores.items():
            pr_auc[nome][r] = harness.pr_auc_ponderada(y, score[idx])
    return metricas, pr_auc


_SIMILARIDADE_DA_TAIL = {
    "tfidf_palavra": "sim_tfidf_palavra",
    "tfidf_caractere": "sim_tfidf_caractere",
}


def executar_tail(
    diretorio_tail: Path = DADOS_BRUTOS_TAIL,
    diretorio_predicoes: Path = RESULTADOS_PREDICOES,
    diretorio_metricas: Path = RESULTADOS_METRICAS,
    caminho_config_avaliacao: Path = CONFIG_AVALIACAO,
    caminho_registro: Path = REGISTRO_CONGELAMENTO,
    raiz: Path = Path("."),
    n_esperado: int = 1200,
    publicados: Mapping[str, tuple[int, int, int]] = PUBLICADOS_TAIL,
) -> dict[str, pd.DataFrame]:
    """Pontua o benchmark da TAIL com os limiares congelados e compara com os baselines da TAIL.

    Ordem: congelamento válido (e config, `limiares_pxp.csv`, `MANIFEST.sha256` e
    `pairs_to_label.csv` no registro); leitura conferida pelo MANIFEST; **golden**: o harness tem
    de reproduzir `publicados` (TP/FP/FN) para cada baseline externo, ou nada é calculado; só então
    o score dos métodos do TCC. TF-IDF e BM25 usam os próprios títulos do benchmark como corpus
    (transdutivo, sem rótulo). Grava `produto_produto_tail_benchmark_{metodo}.parquet`,
    `tail_benchmark_metricas.csv` e `tail_benchmark_mcnemar.csv` (recusa se já existirem). IC por
    cluster (`clusters_de_titulos`), McNemar exato pareado contra cada baseline da TAIL, TP/FP/FN
    absolutos, nas versões `completo` e `sem_pares_de_sufixo`. Devolve `metricas` e `mcnemar`.
    """
    harness.verificar_congelamento(caminho_registro, raiz)
    caminho_limiares = diretorio_metricas / "limiares_pxp.csv"
    _exigir_no_registro(
        (
            caminho_config_avaliacao,
            caminho_limiares,
            diretorio_tail / "MANIFEST.sha256",
            diretorio_tail / BENCHMARK_TAIL,
        ),
        caminho_registro,
        raiz,
    )
    cfg = harness.carregar_config_avaliacao(caminho_config_avaliacao)
    sem_pontuador = [m for m in cfg["metodos"] if m not in METODOS_LEXICOS]
    if sem_pontuador:
        raise ValueError(f"métodos sem pontuador lexical no benchmark da TAIL: {sem_pontuador}")
    destinos_predicao = {
        m: harness.caminho_predicoes(diretorio_predicoes, "produto_produto", "tail_benchmark", m)
        for m in cfg["metodos"]
    }
    destinos_tabela = {
        "metricas": diretorio_metricas / "tail_benchmark_metricas.csv",
        "mcnemar": diretorio_metricas / "tail_benchmark_mcnemar.csv",
    }
    existentes = [
        str(d) for d in (*destinos_predicao.values(), *destinos_tabela.values()) if d.exists()
    ]
    if existentes:
        raise FileExistsError(f"resultados da TAIL já existem (um número, uma vez): {existentes}")

    limiares = pd.read_csv(caminho_limiares)
    faltam = [m for m in cfg["metodos"] if m not in set(limiares["metodo"])]
    if faltam:
        raise ValueError(f"limiar congelado ausente para os métodos {faltam} em {caminho_limiares}")
    limiar_de = dict(zip(limiares["metodo"], limiares["limiar_ponderado"].astype(float)))

    tail = ler_predicoes_tail(diretorio_tail, n_esperado)
    y_true = tail["y_true"].to_numpy(dtype=bool)
    for nome, esperado in publicados.items():
        c = harness.contar_confusao(y_true, tail[nome].to_numpy(dtype=bool))
        if (c.tp, c.fp, c.fn) != tuple(esperado):
            raise ValueError(
                f"golden da TAIL não reproduzido para {nome!r}: o harness deu TP/FP/FN = "
                f"{(c.tp, c.fp, c.fn)}, publicado {tuple(esperado)}. Nada foi calculado."
            )

    titulos_a = tail["title_a"].str.strip().tolist()
    titulos_b = tail["title_b"].str.strip().tolist()
    pares = pd.DataFrame({"descricao_a": titulos_a, "descricao_b": titulos_b})
    corpus = list(dict.fromkeys([*titulos_a, *titulos_b]))
    ids = pd.Series([f"tail_{i:05d}" for i in range(len(tail))])
    hash_config = harness.hash_insumo(caminho_config_avaliacao)

    previstos: dict[str, np.ndarray] = {}
    scores: dict[str, np.ndarray] = {}
    origem: dict[str, str] = {}
    limiar: dict[str, float] = {}
    predicoes = {}
    for metodo in cfg["metodos"]:
        score = pontuar_pares_lexico(metodo, pares, corpus)
        predicao = _tabela_predicao(
            ids, metodo, "tail_benchmark", score, limiar_de[metodo], hash_config
        )
        harness.validar_predicoes(predicao, ids.tolist())
        predicoes[metodo] = predicao
        previstos[metodo] = score >= limiar_de[metodo]
        scores[metodo], origem[metodo], limiar[metodo] = score, "tcc", limiar_de[metodo]
    for nome in PREDICOES_TAIL:
        previstos[nome] = tail[nome].to_numpy(dtype=bool)
        origem[nome], limiar[nome] = "tail", float("nan")
        if nome in _SIMILARIDADE_DA_TAIL:
            scores[nome] = tail[_SIMILARIDADE_DA_TAIL[nome]].to_numpy(dtype=float)

    clusters = clusters_de_titulos(titulos_a, titulos_b)
    so_sufixo = pares_so_sufixo(titulos_a, titulos_b)
    linhas, linhas_mcnemar = [], []
    for versao in VERSOES_TAIL:
        manter = np.ones(len(tail), dtype=bool) if versao == "completo" else ~so_sufixo
        y = y_true[manter]
        prev = {nome: p[manter] for nome, p in previstos.items()}
        sc = {nome: s[manter] for nome, s in scores.items()}
        ic_metricas, ic_pr = _replicas_por_cluster(
            y, clusters[manter], prev, sc, cfg["n_boot"], cfg["seed"]
        )
        for nome, previsto in prev.items():
            c = harness.contar_confusao(y, previsto)
            linha = {
                "versao": versao,
                "origem": origem[nome],
                "baseline": nome,
                "limiar": limiar[nome],
                "n_pares": len(y),
                "n_positivos": int(y.sum()),
                "tp": c.tp, "fp": c.fp, "fn": c.fn, "tn": c.tn,
                "precisao": harness.precisao(c),
                "recall": harness.recall(c),
                "f1": harness.f1(c),
            }  # fmt: skip
            for metrica in ("precisao", "recall", "f1"):
                baixo, alto = _percentis(ic_metricas[nome][metrica], cfg["nivel"])
                linha[f"{metrica}_ic_baixo"], linha[f"{metrica}_ic_alto"] = baixo, alto
            if nome in sc:
                linha["pr_auc"] = harness.pr_auc_ponderada(y, sc[nome])
                linha["pr_auc_ic_baixo"], linha["pr_auc_ic_alto"] = _percentis(
                    ic_pr[nome], cfg["nivel"]
                )
            else:
                linha["pr_auc"] = linha["pr_auc_ic_baixo"] = linha["pr_auc_ic_alto"] = float("nan")
            linhas.append(linha)
        for nosso in cfg["metodos"]:
            for externo in PREDICOES_TAIL:
                mc = harness.mcnemar_exato(y, prev[nosso], prev[externo])
                f1_nosso = harness.f1(harness.contar_confusao(y, prev[nosso]))
                f1_externo = harness.f1(harness.contar_confusao(y, prev[externo]))
                baixo, alto = _percentis(
                    ic_metricas[nosso]["f1"] - ic_metricas[externo]["f1"], cfg["nivel"]
                )
                linhas_mcnemar.append(
                    {
                        "versao": versao,
                        "baseline_tcc": nosso,
                        "baseline_tail": externo,
                        "b": mc.b,
                        "c": mc.c,
                        "pvalor": mc.pvalor,
                        "delta_f1": f1_nosso - f1_externo,
                        "delta_f1_ic_baixo": baixo,
                        "delta_f1_ic_alto": alto,
                    }
                )

    tabelas = {
        "metricas": pd.DataFrame(linhas)[COLUNAS_TAIL_METRICAS],
        "mcnemar": pd.DataFrame(linhas_mcnemar)[COLUNAS_TAIL_MCNEMAR],
    }
    for metodo, predicao in predicoes.items():
        harness.gravar_predicoes(predicao, ids.tolist(), destinos_predicao[metodo])
    for nome, caminho in destinos_tabela.items():
        _gravar_csv(tabelas[nome], caminho)
    logger.info("benchmark da TAIL: %d pares, %d métodos do TCC", len(tail), len(predicoes))
    return tabelas


# ── Congelamento e linha de comando — T10d ────────────────────────────────────────────────
# Os insumos que o registro de congelamento cobre (nome -> caminho relativo à raiz do repositório).
# O `congelar` roda uma vez, com o código do 04 completo e ANTES de qualquer número do teste ou da
# TAIL; nunca depois de ler resultado (recusa se já houver saída do teste).
INSUMOS_CONGELADOS = {
    "harness": "scripts/harness_avaliacao.py",
    "baselines": "scripts/04_baselines.py",
    "config_avaliacao": "configs/avaliacao.yaml",
    "config_blocagem": "configs/blocagem_pxp.yaml",
    "produtos_limpos": "dados/processados/produtos_limpos.parquet",
    "validacao": "dados/processados/validacao_pxp.parquet",
    "teste": "dados/processados/teste_pxp.parquet",
    "resumo_teste": "resultados/metricas/teste_pxp_resumo.csv",
    "limiares": "resultados/metricas/limiares_pxp.csv",
    "manifest_tail": "dados/brutos/tail/MANIFEST.sha256",
    "benchmark_tail": "dados/brutos/tail/pairs_to_label.csv",
}


_PADROES_DE_RESULTADO = (
    ("resultados/predicoes", "produto_produto_teste_*.parquet"),
    ("resultados/predicoes", "produto_produto_tail_benchmark_*.parquet"),
    ("resultados/metricas", "baselines_pxp_*.csv"),
    ("resultados/metricas", "tail_benchmark_*.csv"),
)


def _saidas_de_resultado(raiz: Path) -> list[Path]:
    """Saídas do teste ou da TAIL já existentes (as da validação não contam)."""
    return sorted(
        arquivo
        for diretorio, padrao in _PADROES_DE_RESULTADO
        for arquivo in (raiz / diretorio).glob(padrao)
    )


def congelar(
    raiz: Path = Path("."),
    caminho_registro: Path = REGISTRO_CONGELAMENTO,
    congelado_em: str = "",
    insumos: Mapping[str, str] = INSUMOS_CONGELADOS,
) -> None:
    """Registra o congelamento (SHA-256 de cada insumo). Recusa se já houver resultado do teste.

    Falha alto, sem gravar, se algum insumo faltar, se o registro já existir ou se existir qualquer
    saída do teste ou da TAIL (`produto_produto_teste_*`, `produto_produto_tail_benchmark_*`,
    `baselines_pxp_*`, `tail_benchmark_*`): congelar depois de ler um resultado não congela nada.
    """
    ja_lidos = _saidas_de_resultado(raiz)
    if ja_lidos:
        raise ValueError(
            "congelar depois de ler resultado do teste ou da TAIL não congela nada; saídas já "
            f"existentes: {[str(a.relative_to(raiz)) for a in ja_lidos]}"
        )
    harness.registrar_congelamento(raiz, insumos, caminho_registro, congelado_em)
    logger.info("congelamento registrado em %s (%d insumos)", caminho_registro, len(insumos))


def _argumentos(argv: Sequence[str]) -> argparse.Namespace:
    """Uma ação por vez: `acao` ∈ validacao (padrão), congelar, teste, tail."""
    parser = argparse.ArgumentParser(
        description="Baselines (spec 002). Sem flag, roda só a validação (limiares). O teste e a "
        "TAIL só rodam com a flag explícita e depois do congelamento."
    )
    grupo = parser.add_mutually_exclusive_group()
    for nome, ajuda in (
        ("validacao", "pontua a validação e escolhe os limiares (padrão; não lê o teste)"),
        (
            "congelar",
            "registra o congelamento (uma vez, antes de qualquer saída do teste); exige --data",
        ),
        ("teste", "pontua o teste p×p e calcula as métricas (exige o registro de congelamento)"),
        ("tail", "pontua o benchmark da TAIL (exige o registro de congelamento)"),
    ):
        grupo.add_argument(f"--{nome}", dest="acao", action="store_const", const=nome, help=ajuda)
    parser.add_argument("--data", help="com --congelar: data do congelamento, AAAA-MM-DD")
    parser.set_defaults(acao="validacao")
    args = parser.parse_args(list(argv))
    if args.acao == "congelar":
        if args.data is None:
            parser.error("--congelar exige --data AAAA-MM-DD")
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.data):
                raise ValueError
            datetime.date.fromisoformat(args.data)
        except ValueError:
            parser.error(f"--data deve ser uma data AAAA-MM-DD (recebido {args.data!r})")
    elif args.data is not None:
        parser.error("--data só vale junto com --congelar")
    return args


def rodar_llama_zero_shot(diretorio_processados: Path) -> None:
    """LLaMA 3.2 3B zero-shot (mesmo checkpoint-base do fine-tuning) — ADR-0002/0008."""
    raise NotImplementedError("Implementar conforme specs/002-baselines-classicos/requirements.md")


def main(argv: Sequence[str] = ()) -> None:
    """Sem flag: só a validação (limiares). `--congelar --data D`, `--teste` e `--tail` são ações
    explícitas, uma por vez; as duas últimas só rodam depois do congelamento."""
    args = _argumentos(argv)
    if args.acao == "validacao":
        executar_validacao()
    elif args.acao == "congelar":
        congelar(congelado_em=args.data)
    elif args.acao == "teste":
        executar_teste()
        executar_metricas_teste()
    else:
        executar_tail()


if __name__ == "__main__":
    main(sys.argv[1:])
