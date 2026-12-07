"""
teste_fluxo_generator.py — Preparação e checagem da ENTRADA do teste de fluxo do Dataset Generator
===================================================================================================

Módulo auxiliar fora da numeração 01–06 (como `harness_avaliacao.py`). Cumpre a emenda de
2026-11-25 ao ADR-0013 (exceção estreita à suspensão do D-5): no máximo 30 documentos da partição
de treino, até 3 exemplos por documento, entrada checada contra vazamento ANTES de qualquer
chamada, saída fora do repositório e de qualquer partição.

O que este módulo NÃO faz: não chama modelo nenhum, não lê chave, não importa `dharma-ai` nem
`torch`. Só sorteia (semente fixa), checa vazamento e grava a entrada, o manifesto e os parâmetros
numa pasta FORA do repositório. A chamada ao Generator é feita por um executor descartável, fora
do repositório, num ambiente Python 3.12 isolado (AGENTS.md §2).

Proibidos neste teste (item 5 da emenda): `self_eval`, a operação `evaluate`, juízes LLM, Model
Evaluator e Trainer Optimizer. Os textos gerados não são rótulo e não entram em partição alguma.

Uso: `python scripts/teste_fluxo_generator.py preparar --saida ~/tcc-generator-teste/entrada`
(lê só `dados/processados/` e `dados/brutos/tail`; nunca escreve em `dados/`).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

# Teto da emenda (item 2). Constantes de código: a config não as sobrepõe.
TETO_DOCUMENTOS = 30
TETO_EXEMPLOS = 3
# O agente descarta em silêncio documentos com menos de 50 caracteres
# (dharma-ai dev@3de43489 synthetic_data_agent.py, `len(document.strip()) >= 50`).
MIN_CHARS_GENERATOR = 50

_RAIZ = Path(__file__).resolve().parents[1]
_TOLERANCIA_COSSENO = 1e-9  # mesmo valor do 03: vetores idênticos dão 0,9999999999999999
_LOTE_COSSENO = 2000
_FONTES = ("validacao", "teste", "amostra_cega", "benchmark_tail")
_COLUNAS_ACHADOS = ["texto", "motivo", "fonte", "texto_proibido", "cosseno"]

# Colunas que a saída (a entrada do Generator) pode ter; o resto da fonte nunca sai (ADR-0011).
COLUNAS_SAIDA = ["ordem", "instrucao", "piloto", "id_produto", "descricao", "documento"]
# Se a fonte de produtos trouxer alguma destas, ela não é uma lista só de produtos: aborta.
COLUNAS_ROTULO = ("rotulo", "fonte_rotulo", "estrato", "prob_inclusao", "origem", "tipo_par")

_CHAVES_CONFIG: dict[str, type | tuple[type, ...]] = {
    "seed": int,
    "documentos_por_instrucao": int,
    "piloto_por_instrucao": int,
    "exemplos_por_documento": int,
    "limiar_quase_duplicata": (int, float),
    "prefixo_documento": str,
    "strict_context": bool,
    "max_concurrent": int,
    "tamanho_lote": int,
    "prompt_cache_options": dict,
    "supports_temperature": bool,
    "variaveis_ambiente": dict,
    "teto_custo_usd": (int, float),
    "limiares_decisao": dict,
    "instrucoes": dict,
    "fontes": dict,
}
_VARIAVEIS = ("chave", "base_url", "deployment")
_FONTES_CONFIG = ("treino", "validacao", "teste", "amostra_cega", "tail")
# Chaves só da rodada 2 (instrução com exemplos da B2 e negativo difícil); opcionais na rodada 1.
_CHAVES_OPCIONAIS: dict[str, type | tuple[type, ...]] = {
    "exemplos_b2": dict,
    "campos_saida": dict,
    "metas": dict,
    "modelos_documento": dict,
}
_MARCADORES_INSTRUCAO = ("exemplos_positivos", "exemplos_negativos")
_RE_MARCADOR = re.compile(r"\{([A-Za-z_]\w*)\}")  # `{nome}`; chaves de JSON (`{"a": 1}`) não casam


def _marcadores(texto: str) -> list[str]:
    return _RE_MARCADOR.findall(texto)


def _numero(valor: object, minimo: float, maximo: float, inclusivo_min: bool = True) -> bool:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    return (minimo <= valor if inclusivo_min else minimo < valor) and valor <= maximo


def _faixa(valor: object) -> bool:
    return (
        isinstance(valor, list)
        and len(valor) == 2
        and _numero(valor[0], 0, 1)
        and _numero(valor[1], 0, 1)
        and valor[0] < valor[1]
    )


def _validar_rodada2(cfg: Mapping[str, Any]) -> None:
    for chave, tipo in _CHAVES_OPCIONAIS.items():
        if chave in cfg and not isinstance(cfg[chave], tipo):
            raise ValueError(f"config: {chave} com tipo inválido")
    usados = {m for texto in cfg["instrucoes"].values() for m in _marcadores(texto)}
    for nome in sorted(usados - set(_MARCADORES_INSTRUCAO)):
        raise ValueError(f"config: instrucoes com marcador desconhecido {{{nome}}}")
    if usados and "exemplos_b2" not in cfg:
        raise ValueError("config: instrucoes usam marcadores de exemplos, falta exemplos_b2")
    if "exemplos_b2" in cfg:
        e = cfg["exemplos_b2"]
        ok = (
            isinstance(e.get("seed"), int)
            and not isinstance(e.get("seed"), bool)
            and all(
                isinstance(e.get(k), int) and not isinstance(e.get(k), bool) and 0 <= e[k] <= 8
                for k in ("n_positivos", "n_negativos_b2", "n_negativos_tamanho")
            )
            and e.get("n_positivos", 0) >= 1
            and _faixa(e.get("jaccard_positivo"))
            and _numero(e.get("jaccard_negativo_minimo"), 0, 1, inclusivo_min=False)
        )
        if not ok:
            raise ValueError(
                "config: exemplos_b2 inválido (seed int; n_positivos 1..8; n_negativos_* 0..8; "
                "jaccard_positivo [lo, hi] em [0, 1]; jaccard_negativo_minimo em (0, 1])"
            )
    if "campos_saida" in cfg:
        c = cfg["campos_saida"]
        if set(c) != set(cfg["instrucoes"]) or any(
            not isinstance(v, list)
            or not v
            or any(not isinstance(x, str) for x in v)
            or "descricao_original" not in v
            for v in c.values()
        ):
            raise ValueError(
                "config: campos_saida precisa de uma lista (com descricao_original) por instrução"
            )
    if "modelos_documento" in cfg:
        md = cfg["modelos_documento"]
        if set(md) != set(cfg["instrucoes"]) or any(
            not isinstance(v, str) or "{descricao}" not in v for v in md.values()
        ):
            raise ValueError(
                "config: modelos_documento precisa de um texto por instrução, com {descricao}"
            )
        for texto in md.values():
            for nome in sorted(set(_marcadores(texto)) - {*_MARCADORES_INSTRUCAO, "descricao"}):
                raise ValueError(f"config: modelos_documento com marcador desconhecido {{{nome}}}")
        if "exemplos_b2" not in cfg:
            raise ValueError("config: modelos_documento exige exemplos_b2")
    if "metas" in cfg:
        m = cfg["metas"]
        ok = (
            _numero(m.get("identica_maxima"), 0, 1)
            and _faixa(m.get("jaccard_mediana"))
            and _faixa(m.get("tokens_novos_mediana"))
            and _numero(m.get("tamanho_preservado_minimo"), 0, 1)
            and _numero(m.get("mesmo_sku_minimo"), 0, 1, inclusivo_min=False)
            and _numero(m.get("plausivel_minimo"), 0, 1, inclusivo_min=False)
        )
        if not ok:
            raise ValueError("config: metas inválidas (faixas [lo, hi] e limites em [0, 1])")


class VazamentoError(RuntimeError):
    """Documento de entrada coincide com texto proibido (validação, teste, amostra cega, TAIL)."""


_03: Any = None


def _helpers_03() -> Any:
    """Carrega o script 03 só para reaproveitar helpers puros (nada é executado nem editado)."""
    global _03
    if _03 is None:
        caminho = Path(__file__).resolve().parent / "03_construcao_dataset.py"
        spec = importlib.util.spec_from_file_location("construcao_03", caminho)
        assert spec is not None and spec.loader is not None
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _03 = modulo
    return _03


def _normalizar(texto: object) -> str:
    return str(_helpers_03().normalizar_titulo_tail(texto))


# --------------------------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------------------------
def carregar_config(caminho: Path | str) -> dict[str, Any]:
    """Lê e valida a config. `ValueError` com o nome do campo; chave desconhecida também aborta."""
    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError("config: o arquivo precisa ser um mapa")
    for chave in cfg:
        if chave not in _CHAVES_CONFIG and chave not in _CHAVES_OPCIONAIS:
            raise ValueError(f"config: chave desconhecida {chave!r}")
    for chave, tipo in _CHAVES_CONFIG.items():
        if chave not in cfg:
            raise ValueError(f"config: chave obrigatória ausente {chave!r}")
        valor = cfg[chave]
        if not isinstance(valor, tipo) or (isinstance(valor, bool) and tipo is not bool):
            raise ValueError(f"config: {chave} com tipo inválido ({type(valor).__name__})")

    instrucoes = cfg["instrucoes"]
    if not instrucoes or any(
        not isinstance(k, str) or not isinstance(v, str) or not v.strip()
        for k, v in instrucoes.items()
    ):
        raise ValueError("config: instrucoes precisa de textos não vazios")
    por_instrucao = cfg["documentos_por_instrucao"]
    if por_instrucao < 1 or por_instrucao * len(instrucoes) > TETO_DOCUMENTOS:
        raise ValueError(
            f"config: documentos_por_instrucao x instrucoes fora de 1..{TETO_DOCUMENTOS} "
            "(teto da emenda de 2026-11-25)"
        )
    if not 1 <= cfg["exemplos_por_documento"] <= TETO_EXEMPLOS:
        raise ValueError(f"config: exemplos_por_documento fora de 1..{TETO_EXEMPLOS}")
    if not 1 <= cfg["piloto_por_instrucao"] <= min(3, por_instrucao):
        raise ValueError(
            "config: piloto_por_instrucao fora de 1..3 (e <= documentos por instrução)"
        )
    if not 0 < cfg["limiar_quase_duplicata"] <= 1:
        raise ValueError("config: limiar_quase_duplicata fora de (0, 1]")
    if cfg["strict_context"] is not True:
        raise ValueError("config: strict_context precisa ser true (item 6 da emenda)")
    if cfg["teto_custo_usd"] <= 0:
        raise ValueError("config: teto_custo_usd precisa ser > 0")
    if cfg["tamanho_lote"] < 1 or cfg["max_concurrent"] < 1:
        raise ValueError("config: tamanho_lote e max_concurrent precisam ser >= 1")
    variaveis = cfg["variaveis_ambiente"]
    if set(variaveis) != set(_VARIAVEIS) or any(
        not isinstance(v, str) or not v.strip() for v in variaveis.values()
    ):
        raise ValueError(f"config: variaveis_ambiente precisa de {_VARIAVEIS} com nomes não vazios")
    if set(cfg["fontes"]) not in (set(_FONTES_CONFIG), {*_FONTES_CONFIG, "b2"}):
        raise ValueError(f"config: fontes precisa de {_FONTES_CONFIG} (e, opcional, b2)")
    _validar_rodada2(cfg)
    return cfg


# --------------------------------------------------------------------------------------------
# Documento
# --------------------------------------------------------------------------------------------
def montar_documento(descricao: str, prefixo: str) -> str:
    """`prefixo` + descrição com espaços normalizados; >= 50 caracteres (senão o agente o pula)."""
    limpa = " ".join(str(descricao).split())
    if not limpa:
        raise ValueError("descrição vazia")
    documento = prefixo + limpa
    if len(documento.strip()) < MIN_CHARS_GENERATOR:
        raise ValueError(
            f"documento com {len(documento.strip())} caracteres: o Generator pula documentos "
            f"com menos de {MIN_CHARS_GENERATOR}; aumente o prefixo"
        )
    return documento


# --------------------------------------------------------------------------------------------
# Vazamento
# --------------------------------------------------------------------------------------------
def textos_proibidos(
    validacao: pd.DataFrame,
    teste: pd.DataFrame,
    amostra_cega: pd.DataFrame,
    titulos_benchmark: Sequence[str],
) -> pd.DataFrame:
    """Todos os textos proibidos, com a `fonte`. Fonte vazia ou sem coluna aborta."""

    def lados(quadro: pd.DataFrame, nome: str) -> list[str]:
        for coluna in ("descricao_a", "descricao_b"):
            if coluna not in quadro.columns:
                raise ValueError(f"{nome}: coluna {coluna} ausente")
        return [*quadro["descricao_a"].tolist(), *quadro["descricao_b"].tolist()]

    if "descricao" not in amostra_cega.columns:
        raise ValueError("amostra_cega: coluna descricao ausente")
    brutos = {
        "validacao": lados(validacao, "validacao"),
        "teste": lados(teste, "teste"),
        "amostra_cega": amostra_cega["descricao"].tolist(),
        "benchmark_tail": list(titulos_benchmark),
    }
    linhas: list[tuple[str, str]] = []
    for fonte in _FONTES:
        textos = [str(t) for t in brutos[fonte] if isinstance(t, str) and t.strip()]
        if not textos:
            raise ValueError(f"fonte proibida vazia: {fonte} (sem ela a checagem não vale)")
        linhas.extend((t, fonte) for t in textos)
    return pd.DataFrame(linhas, columns=["texto", "fonte"])


def checar_vazamento(textos: Sequence[str], proibidos: pd.DataFrame, limiar: float) -> pd.DataFrame:
    """Achados: texto idêntico (normalizado) ou cosseno TF-IDF de palavras >= `limiar` (inclusivo).

    Mesmo critério do benchmark da TAIL (D2): normalização de `normalizar_titulo_tail`,
    `TfidfVectorizer(lowercase=False, token_pattern=r"\\S+")`, tolerância 1e-9. Quadro vazio =
    sem vazamento. `ValueError` se o limiar sair de (0, 1] ou se `proibidos` vier vazio.
    """
    if not 0 < limiar <= 1:
        raise ValueError(f"limiar fora de (0, 1]: {limiar!r}")
    if proibidos.empty:
        raise ValueError("proibidos vazio: sem textos proibidos a checagem não vale")
    textos = list(textos)
    if not textos:
        return pd.DataFrame(columns=_COLUNAS_ACHADOS)
    proibidos = proibidos.reset_index(drop=True)
    norm_entrada = [_normalizar(t) for t in textos]
    norm_proibidos = [_normalizar(t) for t in proibidos["texto"]]
    primeiro_igual: dict[str, int] = {}
    for i, norm in enumerate(norm_proibidos):
        if norm:
            primeiro_igual.setdefault(norm, i)

    vetor = TfidfVectorizer(lowercase=False, token_pattern=r"\S+")
    matriz = vetor.fit_transform([*norm_entrada, *norm_proibidos])
    entrada_m = matriz[: len(textos)]
    proibidos_m = matriz[len(textos) :].T.tocsc()
    maximo = np.zeros(len(textos))
    melhor = np.zeros(len(textos), dtype=int)
    for inicio in range(0, len(textos), _LOTE_COSSENO):
        bloco = (entrada_m[inicio : inicio + _LOTE_COSSENO] @ proibidos_m).toarray()
        maximo[inicio : inicio + _LOTE_COSSENO] = bloco.max(axis=1)
        melhor[inicio : inicio + _LOTE_COSSENO] = bloco.argmax(axis=1)

    linhas = []
    for i, texto in enumerate(textos):
        if norm_entrada[i] and norm_entrada[i] in primeiro_igual:
            j = primeiro_igual[norm_entrada[i]]
            linhas.append(
                (texto, "identico", proibidos.at[j, "fonte"], proibidos.at[j, "texto"], 1.0)
            )
        elif maximo[i] >= limiar - _TOLERANCIA_COSSENO:
            j = int(melhor[i])
            linhas.append(
                (
                    texto,
                    "quase_duplicata",
                    proibidos.at[j, "fonte"],
                    proibidos.at[j, "texto"],
                    float(maximo[i]),
                )
            )
    return pd.DataFrame(linhas, columns=_COLUNAS_ACHADOS)


def exigir_sem_vazamento(achados: pd.DataFrame) -> None:
    """`VazamentoError` se houver algum achado; a mensagem traz a contagem e até 5 exemplos."""
    if achados.empty:
        return
    contagem = achados.groupby(["fonte", "motivo"]).size()
    resumo = ", ".join(f"{fonte}/{motivo}={n}" for (fonte, motivo), n in contagem.items())
    exemplos = "; ".join(repr(t) for t in achados["texto"].head(5))
    raise VazamentoError(
        f"{len(achados)} documento(s) de entrada coincidem com texto proibido ({resumo}). "
        f"Exemplos: {exemplos}"
    )


# --------------------------------------------------------------------------------------------
# Sorteio
# --------------------------------------------------------------------------------------------
def sortear_documentos(
    produtos: pd.DataFrame, proibidos: pd.DataFrame, cfg: Mapping[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sorteia até 30 documentos de treino (semente da config) e checa vazamento duas vezes.

    Deduplica pelo texto normalizado, tira do universo (pré-filtro) o que bate com texto proibido
    (devolvido em `exclusoes`), sorteia com `numpy.random.default_rng(seed)`, atribui instrução e
    piloto e chama `exigir_sem_vazamento` na amostra final. O resultado só tem `COLUNAS_SAIDA`
    e não depende da ordem das linhas de entrada.
    """
    for coluna in ("id_produto", "descricao"):
        if coluna not in produtos.columns:
            raise ValueError(f"produtos: coluna {coluna} ausente")
    presentes = [c for c in COLUNAS_ROTULO if c in produtos.columns]
    if presentes:
        raise ValueError(f"produtos com coluna de rótulo {presentes}: a fonte só pode ter produtos")
    if produtos.empty:
        raise ValueError("produtos vazio: sem fonte de treino não há o que sortear")
    nomes = list(cfg["instrucoes"])
    por_instrucao = int(cfg["documentos_por_instrucao"])
    n_total = por_instrucao * len(nomes)
    if not 1 <= n_total <= TETO_DOCUMENTOS:
        raise ValueError(f"{n_total} documentos fora do teto de {TETO_DOCUMENTOS} da emenda")

    base = produtos[["id_produto", "descricao"]].dropna().astype(str)
    base = base.assign(_norm=base["descricao"].map(_normalizar))
    base = base[base["_norm"] != ""].sort_values(["id_produto"], kind="stable")
    base = base.drop_duplicates("_norm", keep="first").reset_index(drop=True)

    achados = checar_vazamento(
        base["descricao"].tolist(), proibidos, float(cfg["limiar_quase_duplicata"])
    )
    exclusoes = achados.rename(columns={"texto": "descricao"})
    candidatos = base[~base["descricao"].isin(set(achados["texto"]))].reset_index(drop=True)
    if len(candidatos) < n_total:
        raise ValueError(
            f"só {len(candidatos)} candidatos depois do pré-filtro; a config pede {n_total}"
        )

    rng = np.random.default_rng(int(cfg["seed"]))
    escolhidos = candidatos.iloc[rng.permutation(len(candidatos))[:n_total]].reset_index(drop=True)
    escolhidos["ordem"] = np.arange(1, n_total + 1)
    escolhidos["instrucao"] = [nomes[i // por_instrucao] for i in range(n_total)]
    posicao = escolhidos.groupby("instrucao").cumcount()
    escolhidos["piloto"] = posicao < int(cfg["piloto_por_instrucao"])
    escolhidos["documento"] = [
        montar_documento(d, str(cfg["prefixo_documento"])) for d in escolhidos["descricao"]
    ]
    entrada = escolhidos[COLUNAS_SAIDA].reset_index(drop=True)
    exigir_sem_vazamento(  # guarda redundante de propósito: confere a amostra final
        checar_vazamento(
            entrada["descricao"].tolist(), proibidos, float(cfg["limiar_quase_duplicata"])
        )
    )
    return entrada, exclusoes.reset_index(drop=True)


# --------------------------------------------------------------------------------------------
# Manifesto
# --------------------------------------------------------------------------------------------
def sha256_arquivo(caminho: Path | str) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def montar_manifesto(
    entrada: pd.DataFrame,
    exclusoes: pd.DataFrame,
    cfg: Mapping[str, Any],
    shas: Mapping[str, str],
    commit: Mapping[str, Any],
    data: str | None = None,
) -> dict[str, Any]:
    """Manifesto da entrada: semente, ids (nunca o texto), hashes, commit e exclusões contadas."""
    por_instrucao = {
        nome: [str(i) for i in bloco.sort_values("ordem")["id_produto"]]
        for nome, bloco in entrada.groupby("instrucao", sort=False)
    }
    contagem = (
        {f"{f}/{m}": int(n) for (f, m), n in exclusoes.groupby(["fonte", "motivo"]).size().items()}
        if not exclusoes.empty
        else {}
    )
    return {
        "emenda": "ADR-0013, emenda de 2026-11-25 (teste de fluxo; D-5 continua suspenso)",
        "data": data or datetime.date.today().isoformat(),
        "seed": int(cfg["seed"]),
        "n_total": int(len(entrada)),
        "limiar_quase_duplicata": float(cfg["limiar_quase_duplicata"]),
        "ids_por_instrucao": por_instrucao,
        "ids_piloto": [str(i) for i in entrada.loc[entrada["piloto"], "id_produto"]],
        "sha256": dict(shas),
        "commit": dict(commit),
        "exclusoes_pre_filtro": contagem,
        "checagem_final": 0,  # `sortear_documentos` aborta se a checagem final achar algo
    }


# --------------------------------------------------------------------------------------------
# Rodada 2: exemplos reais (B2 e parte A) na instrução
# --------------------------------------------------------------------------------------------
def _jaccard(a: str, b: str) -> float:
    ta, tb = set(_normalizar(a).split()), set(_normalizar(b).split())
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 1.0


def escolher_exemplos(
    b2: pd.DataFrame,
    parte_a: pd.DataFrame,
    proibidos: pd.DataFrame,
    textos_entrada: Sequence[str],
    cfg: Mapping[str, Any],
) -> dict[str, pd.DataFrame]:
    """Sorteia (semente de `exemplos_b2`) os pares-exemplo que vão na instrução da rodada 2.

    `positivos`: `match` da B2, mesmo tamanho, texto diferente e Jaccard na faixa;
    `negativos_b2`: `nao_match` da B2, mesmo tamanho, parecido (Jaccard mínimo);
    `negativos_tamanho`: `neg_tamanho` da parte A (outro tamanho, certo por regra).
    Pares com qualquer lado idêntico ou quase-duplicata de texto proibido (validação, teste, amostra
    cega, TAIL), ou igual a um documento de entrada, nunca entram; `VazamentoError` se um escapar.
    `ValueError` se faltar coluna, se a fonte vier vazia ou se não houver candidatos suficientes.
    """
    conf = cfg["exemplos_b2"]
    for coluna in ("id_par", "descricao_a", "descricao_b", "rotulo"):
        if coluna not in b2.columns:
            raise ValueError(f"b2: coluna {coluna} ausente")
    for coluna in ("id_par", "descricao_a", "descricao_b", "origem"):
        if coluna not in parte_a.columns:
            raise ValueError(f"parte_a: coluna {coluna} ausente")
    if b2.empty or parte_a.empty:
        raise ValueError("b2 ou parte_a vazio: sem fonte não há exemplos")
    limiar = float(cfg["limiar_quase_duplicata"])
    bloqueados = {_normalizar(t) for t in textos_entrada}
    tamanho = _helpers_03().tokens_numericos

    def limpo(quadro: pd.DataFrame) -> pd.DataFrame:
        quadro = quadro.sort_values("id_par", kind="stable").reset_index(drop=True)
        textos = [*quadro["descricao_a"], *quadro["descricao_b"]]
        vazados = set(checar_vazamento(textos, proibidos, limiar)["texto"])
        ruim = [
            a in vazados
            or b in vazados
            or _normalizar(a) in bloqueados
            or _normalizar(b) in bloqueados
            for a, b in zip(quadro["descricao_a"], quadro["descricao_b"], strict=True)
        ]
        return quadro[~pd.Series(ruim, index=quadro.index)]

    def filtrar(quadro: pd.DataFrame, regra: Any) -> pd.DataFrame:
        manter = [
            bool(regra(str(a), str(b)))
            for a, b in zip(quadro["descricao_a"], quadro["descricao_b"], strict=True)
        ]
        return quadro[pd.Series(manter, index=quadro.index)]

    lo, hi = conf["jaccard_positivo"]
    minimo = float(conf["jaccard_negativo_minimo"])

    def regra_positivo(a: str, b: str) -> bool:
        ta, tb = tamanho(a), tamanho(b)
        return (
            _normalizar(a) != _normalizar(b)
            and bool(ta)
            and ta == tb
            and lo - _TOLERANCIA_COSSENO <= _jaccard(a, b) <= hi + _TOLERANCIA_COSSENO
        )

    def regra_negativo_b2(a: str, b: str) -> bool:
        ta, tb = tamanho(a), tamanho(b)
        return (
            _normalizar(a) != _normalizar(b)
            and bool(ta)
            and ta == tb
            and _jaccard(a, b) >= minimo - _TOLERANCIA_COSSENO
        )

    def regra_negativo_tamanho(a: str, b: str) -> bool:
        ta, tb = tamanho(a), tamanho(b)
        return bool(ta) and bool(tb) and ta != tb and _jaccard(a, b) >= minimo - _TOLERANCIA_COSSENO

    colunas = ["id_par", "descricao_a", "descricao_b"]
    pedidos = (
        ("positivos", limpo(b2[b2["rotulo"] == "match"]), regra_positivo, conf["n_positivos"]),
        (
            "negativos_b2",
            limpo(b2[b2["rotulo"] == "nao_match"]),
            regra_negativo_b2,
            conf["n_negativos_b2"],
        ),
        (
            "negativos_tamanho",
            limpo(parte_a[parte_a["origem"] == "neg_tamanho"]),
            regra_negativo_tamanho,
            conf["n_negativos_tamanho"],
        ),
    )
    resultado: dict[str, pd.DataFrame] = {}
    for indice, (nome, candidatos, regra, quantos) in enumerate(pedidos):
        candidatos = filtrar(candidatos, regra).reset_index(drop=True)
        if len(candidatos) < quantos:
            raise ValueError(
                f"{nome}: só {len(candidatos)} candidatos depois dos filtros; pede {quantos}"
            )
        rng = np.random.default_rng([int(conf["seed"]), indice])
        pos = np.sort(rng.choice(len(candidatos), size=quantos, replace=False)) if quantos else []
        resultado[nome] = candidatos.iloc[pos][colunas].reset_index(drop=True).astype(str)
    todos = [t for q in resultado.values() for t in (*q["descricao_a"], *q["descricao_b"])]
    exigir_sem_vazamento(checar_vazamento(todos, proibidos, limiar))  # guarda redundante
    return resultado


def montar_instrucao(
    modelo: str, exemplos: Mapping[str, pd.DataFrame], deixar: Sequence[str] = ()
) -> str:
    """Preenche `{exemplos_positivos}` e `{exemplos_negativos}` do modelo de instrução.

    Troca por `str.replace` (nunca `format`: a instrução pode ter chaves de JSON). `ValueError` se o
    marcador for desconhecido ou se a instrução pedir um tipo de exemplo que não há.
    """

    def linhas(*quadros: pd.DataFrame) -> str:
        pares = pd.concat(quadros, ignore_index=True)
        return "\n".join(
            f"  - {a} ~ {b}"
            for a, b in zip(pares["descricao_a"], pares["descricao_b"], strict=True)
        )

    fontes = {
        "exemplos_positivos": [exemplos["positivos"]],
        "exemplos_negativos": [exemplos["negativos_b2"], exemplos["negativos_tamanho"]],
    }
    texto = modelo
    for nome in dict.fromkeys(_marcadores(modelo)):
        if nome in deixar:
            continue
        if nome not in fontes:
            raise ValueError(f"marcador desconhecido {{{nome}}} na instrução")
        if sum(len(q) for q in fontes[nome]) == 0:
            raise ValueError(f"instrução pede {nome}, mas não há exemplos")
        texto = texto.replace("{" + nome + "}", linhas(*fontes[nome]))
    return texto


def montar_documento_com_exemplos(
    modelo: str, exemplos: Mapping[str, pd.DataFrame], descricao: str
) -> str:
    """Documento da rodada 2: exemplos reais antes de `Descrição do produto a variar: <descrição>`.

    O plano do Generator resume a instrução e perde os exemplos concretos; o documento, não. Por
    isso os exemplos vão nele. `ValueError` se a descrição for vazia ou o texto tiver menos de
    `MIN_CHARS_GENERATOR` caracteres (o agente pula documentos curtos em silêncio).
    """
    limpa = " ".join(str(descricao).split())
    if not limpa:
        raise ValueError("descrição vazia")
    texto = montar_instrucao(modelo, exemplos, deixar=("descricao",)).replace("{descricao}", limpa)
    if len(texto.strip()) < MIN_CHARS_GENERATOR:
        raise ValueError(
            f"documento com {len(texto.strip())} caracteres: o Generator pula documentos com "
            f"menos de {MIN_CHARS_GENERATOR}"
        )
    return texto


_UNIDADES_PALAVRA = frozenset(
    {
        "g",
        "gr",
        "grama",
        "gramas",
        "kg",
        "kilo",
        "quilo",
        "ml",
        "l",
        "lt",
        "litro",
        "litros",
        "un",
        "und",
    }
)


def _palavras(tokens: set[str]) -> set[str]:
    """Palavras reais de um texto normalizado: com letra, sem dígito e que não sejam unidade."""
    return {
        t
        for t in tokens
        if any(c.isalpha() for c in t)
        and not any(c.isdigit() for c in t)
        and t not in _UNIDADES_PALAVRA
    }


def aplicar_filtro(
    geradas: pd.DataFrame, textos_exemplo: set[str] | frozenset[str]
) -> dict[str, dict[str, Any]]:
    """Rendimento de um filtro determinístico (sem LLM) por `instrucao/tipo`, regra a regra.

    Positivo: diferente do original, não repetir irmã do mesmo documento, mesmo tamanho
    (`tokens_numericos`), não ser cópia de exemplo e ser mais que reordenação (conjunto de palavras
    diferente do original). Negativo: diferente do original, não repetir irmã, ter palavra nova ou
    tamanho diferente nos dois lados (só então é um outro SKU detectável sem juízo), não ser cópia.
    As contagens são cumulativas (`apos_<regra>`). Só mede o que passaria; não rotula nada.
    """
    if geradas.empty:
        raise ValueError("geradas vazio: nada a filtrar")
    tamanho = _helpers_03().tokens_numericos
    resultado: dict[str, dict[str, Any]] = {}
    for (instrucao, tipo), bloco in geradas.groupby(["instrucao", "tipo"], sort=True):
        bloco = bloco.reset_index(drop=True)
        norm_o = [_normalizar(t) for t in bloco["original"]]
        norm_v = [_normalizar(t) for t in bloco["variacao"]]
        tok_o = [set(t.split()) for t in norm_o]
        tok_v = [set(t.split()) for t in norm_v]
        tam_o = [tamanho(str(t)) for t in bloco["original"]]
        tam_v = [tamanho(str(t)) for t in bloco["variacao"]]
        vistos: dict[str, set[str]] = {}
        duplicata = []
        for grupo, texto in zip(bloco["grupo"], norm_v, strict=True):
            anteriores = vistos.setdefault(str(grupo), set())
            duplicata.append(texto in anteriores)
            anteriores.add(texto)
        copia = [t in textos_exemplo for t in norm_v]
        diferente = [a != b for a, b in zip(norm_o, norm_v, strict=True)]
        if tipo == "positivo":
            regras = [
                ("diferente_do_original", diferente),
                ("nao_duplicata_irma", [not d for d in duplicata]),
                ("tamanho_preservado", [a == b for a, b in zip(tam_o, tam_v, strict=True)]),
                ("nao_copia_de_exemplo", [not c for c in copia]),
                ("mais_que_reordenacao", [a != b for a, b in zip(tok_o, tok_v, strict=True)]),
            ]
        else:
            outro = [
                bool(_palavras(v) - _palavras(o)) or (bool(to) and bool(tv) and to != tv)
                for o, v, to, tv in zip(tok_o, tok_v, tam_o, tam_v, strict=True)
            ]
            regras = [
                ("diferente_do_original", diferente),
                ("nao_duplicata_irma", [not d for d in duplicata]),
                ("outro_sku_detectavel", outro),
                ("nao_copia_de_exemplo", [not c for c in copia]),
            ]
        vivos = [True] * len(bloco)
        contagens: dict[str, Any] = {"n": int(len(bloco))}
        for nome, passou in regras:
            vivos = [a and b for a, b in zip(vivos, passou, strict=True)]
            contagens[f"apos_{nome}"] = int(sum(vivos))
        contagens["aprovadas"] = int(sum(vivos))
        contagens["rendimento"] = contagens["aprovadas"] / len(bloco)
        resultado[f"{str(instrucao).split('_')[0]}/{tipo}"] = contagens
    return resultado


def avaliar_metas(metricas: Mapping[str, Any], metas: Mapping[str, Any]) -> dict[str, bool]:
    """Compara as métricas de um grupo com as metas pré-registradas (limites inclusivos)."""
    t = _TOLERANCIA_COSSENO

    def dentro(valor: float, faixa: Sequence[float]) -> bool:
        return bool(faixa[0] - t <= valor <= faixa[1] + t)

    return {
        "identica": bool(metricas["taxa_identica_ao_original"] <= metas["identica_maxima"] + t),
        "jaccard": dentro(metricas["jaccard"]["mediana"], metas["jaccard_mediana"]),
        "tokens_novos": dentro(metricas["tokens_novos"]["mediana"], metas["tokens_novos_mediana"]),
        "tamanho": bool(metricas["tamanho_preservado"] >= metas["tamanho_preservado_minimo"] - t),
    }


# --------------------------------------------------------------------------------------------
# Avaliação pelo autor (sem LLM como juiz): métricas objetivas, planilha cega, apuração
# --------------------------------------------------------------------------------------------
PARTE_A = "dados/processados/pares_treino_auto_pxp.parquet"
_COLUNAS_CONFERENCIA = ("marca_ok", "tamanho_ok", "variante_ok", "inventou")
_COLUNAS_PLANILHA = ["item", "original", "variacao", *_COLUNAS_CONFERENCIA]


def _resumo(valores: Sequence[float]) -> dict[str, float]:
    q1, mediana, q3 = np.percentile(np.asarray(valores, dtype=float), [25, 50, 75])
    return {"q1": float(q1), "mediana": float(mediana), "q3": float(q3)}


def metricas_variedade(pares: pd.DataFrame, limiar: float = 0.9) -> dict[str, Any]:
    """Métricas objetivas de variedade de `variacao` frente a `original` (colunas `grupo`,
    `original`, `variacao`). Nada aqui julga qualidade: é só distância entre textos.

    `taxa_duplicata_irma`: variação idêntica (normalizada) a uma irmã anterior do mesmo grupo;
    `taxa_quase_duplicata_irma`: não idêntica, mas com cosseno TF-IDF >= `limiar` com uma irmã
    anterior. `tamanho_preservado` usa `tokens_numericos` do 03 (proxy: 900ML e 0,9L são iguais).
    """
    import difflib

    for coluna in ("grupo", "original", "variacao"):
        if coluna not in pares.columns:
            raise ValueError(f"pares: coluna {coluna} ausente (original, variacao, grupo)")
    if pares.empty:
        raise ValueError("pares vazio: nada a medir")
    pares = pares.reset_index(drop=True)
    norm_o = [_normalizar(t) for t in pares["original"]]
    norm_v = [_normalizar(t) for t in pares["variacao"]]
    tokens_o = [set(t.split()) for t in norm_o]
    tokens_v = [set(t.split()) for t in norm_v]
    jaccard = [
        len(a & b) / len(a | b) if (a | b) else 1.0 for a, b in zip(tokens_o, tokens_v, strict=True)
    ]
    novos = [len(b - a) / len(b) if b else 0.0 for a, b in zip(tokens_o, tokens_v, strict=True)]
    edicao = [
        difflib.SequenceMatcher(None, a, b).ratio() for a, b in zip(norm_o, norm_v, strict=True)
    ]
    tamanho = _helpers_03().tokens_numericos
    preservado = [
        tamanho(str(a)) == tamanho(str(b))
        for a, b in zip(pares["original"], pares["variacao"], strict=True)
    ]

    matriz = TfidfVectorizer(lowercase=False, token_pattern=r"\S+").fit_transform(norm_v)
    duplicata = quase = 0
    for _, posicoes in pares.groupby("grupo", sort=False).indices.items():
        ordem = sorted(int(i) for i in posicoes)
        for k, i in enumerate(ordem):
            anteriores = ordem[:k]
            if any(norm_v[i] == norm_v[j] for j in anteriores):
                duplicata += 1
            elif anteriores:
                cos = (matriz[i] @ matriz[anteriores].T).toarray().max()
                quase += int(cos >= limiar - _TOLERANCIA_COSSENO)
    n = len(pares)
    return {
        "n": n,
        "taxa_identica_ao_original": sum(a == b for a, b in zip(norm_o, norm_v, strict=True)) / n,
        "taxa_duplicata_irma": duplicata / n,
        "taxa_quase_duplicata_irma": quase / n,
        "jaccard": _resumo(jaccard),
        "razao_edicao": _resumo(edicao),
        "tokens_novos": _resumo(novos),
        "tamanho_preservado": sum(preservado) / n,
    }


def montar_planilha_cega(
    geradas: pd.DataFrame,
    parte_a: pd.DataFrame,
    seed: int,
    n_por_instrucao: Sequence[int] = (20, 15),
    n_parte_a: int = 10,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Planilha embaralhada para a conferência às cegas e a chave (item, fonte, instrucao).

    `geradas`: `instrucao`, `grupo`, `original`, `variacao`; `parte_a`: `original`, `variacao`.
    As instruções (em ordem alfabética) recebem `n_por_instrucao`; a planilha não indica a fonte.
    """
    if geradas.empty or parte_a.empty:
        raise ValueError("geradas ou parte_a vazio: nada a conferir")
    rng = np.random.default_rng(int(seed))
    partes: list[pd.DataFrame] = []
    nomes = sorted(geradas["instrucao"].unique())
    if len(nomes) > len(n_por_instrucao):
        raise ValueError("n_por_instrucao precisa de um valor por instrução")
    for nome, quantos in zip(nomes, n_por_instrucao, strict=False):
        bloco = geradas[geradas["instrucao"] == nome].sort_values(["grupo", "variacao"])
        pos = np.sort(rng.choice(len(bloco), size=min(quantos, len(bloco)), replace=False))
        partes.append(
            bloco.iloc[pos][["original", "variacao"]].assign(fonte="gerada", instrucao=nome)
        )
    base_a = parte_a.sort_values(["original", "variacao"]).reset_index(drop=True)
    pos_a = np.sort(rng.choice(len(base_a), size=min(n_parte_a, len(base_a)), replace=False))
    partes.append(
        base_a.iloc[pos_a][["original", "variacao"]].assign(fonte="parte_a", instrucao="")
    )
    todos = pd.concat(partes, ignore_index=True)
    todos = todos.iloc[rng.permutation(len(todos))].reset_index(drop=True)
    todos["item"] = np.arange(1, len(todos) + 1)
    planilha = todos.assign(**dict.fromkeys(_COLUNAS_CONFERENCIA, ""))[_COLUNAS_PLANILHA]
    return planilha, todos[["item", "fonte", "instrucao"]]


def apurar_conferencia(
    planilha: pd.DataFrame, chave: pd.DataFrame, limiares: Mapping[str, float]
) -> dict[str, dict[str, Any]]:
    """Conta a conferência do autor por `fonte/instrucao`. Células válidas: s, n ou ?.

    A taxa de cada coluna ignora os `?` (contados em `<coluna>_incertos`). `atinge_*` compara com
    os limiares pré-registrados; a leitura nunca vira rótulo nem decisão (só ADR decide).
    """
    for coluna in _COLUNAS_CONFERENCIA:
        if coluna not in planilha.columns:
            raise ValueError(f"planilha: coluna {coluna} ausente")
        valores = planilha[coluna].astype(str).str.strip().str.lower()
        if not valores.isin(["s", "n", "?"]).all():
            raise ValueError(f"planilha: {coluna} tem célula vazia ou fora de s/n/?")
        planilha = planilha.assign(**{coluna: valores})
    junto = planilha.merge(chave, on="item", how="inner", validate="one_to_one")
    if len(junto) != len(planilha):
        raise ValueError("planilha e chave não casam em `item`")
    resultado: dict[str, dict[str, Any]] = {}
    for (fonte, instrucao), bloco in junto.groupby(["fonte", "instrucao"], sort=True):
        r: dict[str, Any] = {"n": int(len(bloco))}
        for coluna in _COLUNAS_CONFERENCIA:
            sim, nao = int((bloco[coluna] == "s").sum()), int((bloco[coluna] == "n").sum())
            r[coluna] = sim / (sim + nao) if sim + nao else float("nan")
            r[f"{coluna}_incertos"] = int((bloco[coluna] == "?").sum())
        preserva = min(r["marca_ok"], r["tamanho_ok"], r["variante_ok"])
        if "preserva_minimo" in limiares:
            r["atinge_preserva_minimo"] = bool(preserva >= limiares["preserva_minimo"])
        if "invencao_maxima" in limiares:
            r["atinge_invencao_maxima"] = bool(r["inventou"] <= limiares["invencao_maxima"])
        resultado[f"{fonte}/{instrucao}"] = r
    return resultado


# --------------------------------------------------------------------------------------------
# Preparação (E/S) e CLI
# --------------------------------------------------------------------------------------------
def carregar_titulos_benchmark(diretorio_tail: Path) -> list[str]:
    """Títulos normalizados do benchmark da TAIL (confere o MANIFEST.sha256 pelo helper do 03)."""
    c = _helpers_03()
    return list(c.titulos_do_benchmark(c.ler_fontes_tail(diretorio_tail)["benchmark"]))


def _commit_git(raiz: Path) -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(raiz), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        return {"head": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}
    except OSError, subprocess.CalledProcessError:
        return {"head": "desconhecido", "dirty": None}


def _saida_valida(saida: Path, raiz: Path) -> Path:
    destino = saida.expanduser().resolve()
    if destino == raiz or raiz in destino.parents:
        raise ValueError(f"saída dentro do repositório ({destino}): a emenda exige saída fora dele")
    return destino


def _carregar_proibidos(fontes: Mapping[str, Path]) -> pd.DataFrame:
    """Lê validação, teste, amostra cega e benchmark da TAIL (só leitura) e junta os proibidos."""
    return textos_proibidos(
        pd.read_parquet(fontes["validacao"]),
        pd.read_parquet(fontes["teste"]),
        pd.read_csv(fontes["amostra_cega"], sep=";", dtype=str, keep_default_na=False),
        carregar_titulos_benchmark(fontes["tail"]),
    )


def preparar(cfg: Mapping[str, Any], saida: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Sorteia, checa e grava `entrada.parquet`, o manifesto e os parâmetros de execução.

    Só lê `cfg["fontes"]` (relativas a `raiz`). Recusa saída dentro do repositório e recusa
    sobrescrever. Não lê chave nem chama modelo.
    """
    raiz = Path(raiz).resolve()
    destino = _saida_valida(Path(saida), raiz)
    arquivos = {
        n: destino / n
        for n in ("entrada.parquet", "manifesto_entrada.json", "parametros_execucao.json")
    }
    existentes = [n for n, p in arquivos.items() if p.exists()]
    if existentes:
        raise FileExistsError(f"{existentes} já existe(m) em {destino}: não sobrescrevo")

    fontes = {k: raiz / v for k, v in cfg["fontes"].items()}
    produtos = pd.read_parquet(fontes["treino"])
    proibidos = _carregar_proibidos(fontes)
    entrada, exclusoes = sortear_documentos(produtos, proibidos, cfg)

    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    entrada.to_parquet(arquivos["entrada.parquet"], index=False)
    shas = {
        "entrada": sha256_arquivo(arquivos["entrada.parquet"]),
        "treino": sha256_arquivo(fontes["treino"]),
        "validacao": sha256_arquivo(fontes["validacao"]),
        "teste": sha256_arquivo(fontes["teste"]),
        "amostra_cega": sha256_arquivo(fontes["amostra_cega"]),
        "tail_manifest": sha256_arquivo(fontes["tail"] / "MANIFEST.sha256"),
        "config": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    manifesto = montar_manifesto(entrada, exclusoes, cfg, shas, _commit_git(raiz))
    arquivos["manifesto_entrada.json"].write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    parametros = {  # nunca valores de variáveis de ambiente: só os nomes
        chave: cfg[chave]
        for chave in (
            "instrucoes",
            "exemplos_por_documento",
            "piloto_por_instrucao",
            "prefixo_documento",
            "strict_context",
            "tamanho_lote",
            "max_concurrent",
            "prompt_cache_options",
            "supports_temperature",
            "variaveis_ambiente",
            "teto_custo_usd",
            "limiares_decisao",
        )
    }
    arquivos["parametros_execucao.json"].write_text(
        json.dumps(parametros, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifesto


def _ler_geradas(base: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """Junta `saida/geradas_<instrucao>_<lote>.parquet` ao texto de origem da entrada.

    Devolve linhas `instrucao, grupo, original, variacao, tipo` (`tipo` = positivo ou negativo). O
    positivo vem de `variacao` (rodada 1 e instruções só de positivo) ou de `positivo` (quando há
    `negativo`). O modelo às vezes devolve o campo com outro nome (`nova_descricao`) ou vazio: se
    `variacao` falta e `nova_descricao` existe, ela é usada (só nome de campo; a contagem é
    declarada); a linha que continuar sem texto é descartada (também contada). Nunca entra "nan".
    """
    entrada = pd.read_parquet(base / "entrada" / "entrada.parquet")
    original = dict(zip(entrada["id_produto"].astype(str), entrada["descricao"], strict=True))
    blocos = []
    ajustes = {"variacao_via_nova_descricao": 0, "descartadas_sem_variacao": 0}
    for arquivo in sorted((base / "saida").glob("geradas_*.parquet")):
        casou = re.fullmatch(r"geradas_(.+)_(piloto|lote\d+)\.parquet", arquivo.name)
        if casou is None:
            raise ValueError(f"nome de saída inesperado: {arquivo.name}")
        quadro = pd.read_parquet(arquivo)
        colunas = list(quadro.columns)
        com_par = "negativo" in colunas and "positivo" in colunas
        coluna_pos = "positivo" if com_par else "variacao"
        for coluna in (coluna_pos, "source_document_id"):
            if coluna not in colunas:
                raise ValueError(f"{arquivo.name}: coluna {coluna} ausente; tem {colunas}")
        ids = quadro["source_document_id"].astype(str)
        texto = quadro[coluna_pos].astype("string")
        faltando = texto.isna() | (texto.str.strip() == "")
        if "nova_descricao" in colunas:
            alternativa = quadro["nova_descricao"].astype("string")
            usa = faltando & alternativa.notna() & (alternativa.str.strip() != "")
            texto = texto.mask(usa, alternativa)
            ajustes["variacao_via_nova_descricao"] += int(usa.sum())
            faltando = texto.isna() | (texto.str.strip() == "")
        ajustes["descartadas_sem_variacao"] += int(faltando.sum())
        manter = ~faltando
        blocos.append(
            pd.DataFrame(
                {
                    "instrucao": casou.group(1),
                    "grupo": ids[manter],
                    "original": ids[manter].map(original),
                    "variacao": texto[manter].astype(str),
                    "tipo": "positivo",
                }
            )
        )
        if com_par:
            neg = quadro["negativo"].astype("string")
            sem_neg = neg.isna() | (neg.str.strip() == "")
            ajustes["descartadas_sem_negativo"] = ajustes.get("descartadas_sem_negativo", 0) + int(
                sem_neg.sum()
            )
            blocos.append(
                pd.DataFrame(
                    {
                        "instrucao": casou.group(1),
                        "grupo": ids[~sem_neg],
                        "original": ids[~sem_neg].map(original),
                        "variacao": neg[~sem_neg].astype(str),
                        "tipo": "negativo",
                    }
                )
            )
    if not blocos:
        raise ValueError(f"nenhum geradas_*.parquet em {base / 'saida'}")
    junto = pd.concat(blocos, ignore_index=True)
    if junto["original"].isna().any():
        raise ValueError("source_document_id fora da entrada")
    return junto, ajustes


def _amostra_parte_a(raiz: Path, n: int, seed: int) -> pd.DataFrame:
    """Amostra (semente) dos positivos `pos_*` da parte A: `grupo`, `original`, `variacao`."""
    toda = pd.read_parquet(raiz / PARTE_A)
    pos = toda[toda["origem"].str.startswith("pos_")]
    if pos.empty:
        raise ValueError("parte A sem positivos pos_*")
    rng = np.random.default_rng(int(seed))
    amostra = pos.iloc[np.sort(rng.choice(len(pos), size=min(n, len(pos)), replace=False))]
    return pd.DataFrame(
        {
            "grupo": amostra["id_a"].astype(str).to_numpy(),
            "original": amostra["descricao_a"].to_numpy(),
            "variacao": amostra["descricao_b"].to_numpy(),
        }
    )


def avaliar(base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ) -> dict[str, Any]:
    """Métricas objetivas e planilha cega a partir de `<base>/entrada` e `<base>/saida`.

    Grava `metricas.json`, `planilha_cega.csv` e `chave_cega.csv` em `<base>/saida` (fora do
    repositório; recusa sobrescrever a planilha, que o autor preenche). A parte A de comparação
    é uma amostra, com a mesma semente e o mesmo tamanho, dos positivos `pos_*` do treino.
    """
    raiz = Path(raiz).resolve()
    base = _saida_valida(Path(base), raiz)
    destino = base / "saida"
    if (destino / "planilha_cega.csv").exists():
        raise FileExistsError("planilha_cega.csv já existe: não sobrescrevo a conferência do autor")
    geradas, formato = _ler_geradas(base)
    geradas = geradas[geradas["tipo"] == "positivo"].reset_index(drop=True)
    parte_a = _amostra_parte_a(raiz, len(geradas), int(cfg["seed"]))
    limiar = float(cfg["limiar_quase_duplicata"])
    metricas = {
        str(nome).split("_")[0]: metricas_variedade(bloco, limiar)
        for nome, bloco in geradas.groupby("instrucao", sort=True)
    }
    metricas["parte_a"] = metricas_variedade(parte_a, limiar)
    metricas["formato"] = formato  # ajustes de nome de campo e linhas descartadas: ficam declarados
    planilha, chave = montar_planilha_cega(geradas, parte_a, seed=int(cfg["seed"]))
    (destino / "metricas.json").write_text(
        json.dumps(metricas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    planilha.to_csv(destino / "planilha_cega.csv", sep=";", index=False)
    chave.to_csv(destino / "chave_cega.csv", sep=";", index=False)
    return {"metricas": metricas, "formato": formato, "itens_planilha": int(len(planilha))}


def apurar(base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ) -> dict[str, dict[str, Any]]:
    """Conta a planilha preenchida pelo autor e grava `apuracao.json` ao lado dela."""
    base = _saida_valida(Path(base), Path(raiz).resolve())
    destino = base / "saida"
    ler = {"sep": ";", "dtype": str, "keep_default_na": False}
    planilha = pd.read_csv(destino / "planilha_cega.csv", **ler)
    chave = pd.read_csv(destino / "chave_cega.csv", **ler)
    planilha["item"] = planilha["item"].astype(int)
    chave["item"] = chave["item"].astype(int)
    resultado = apurar_conferencia(planilha, chave, cfg["limiares_decisao"])
    (destino / "apuracao.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return resultado


_PARAMETROS_R2 = (
    "instrucoes",
    "exemplos_por_documento",
    "piloto_por_instrucao",
    "prefixo_documento",
    "strict_context",
    "tamanho_lote",
    "max_concurrent",
    "prompt_cache_options",
    "supports_temperature",
    "variaveis_ambiente",
    "teto_custo_usd",
    "limiares_decisao",
    "campos_saida",
    "metas",
)


def preparar_rodada2(
    cfg: Mapping[str, Any], saida: Path, entrada_anterior: Path, raiz: Path = _RAIZ
) -> dict[str, Any]:
    """Prepara a rodada 2: os MESMOS documentos da rodada 1, instruções com exemplos da B2.

    Confere o SHA-256 da entrada anterior e refaz a checagem de vazamento dos documentos (as fontes
    proibidas podem ter mudado). Grava `entrada.parquet`, `exemplos_b2.json` (textos; só fora do
    repositório), `manifesto_entrada.json` (ids e hashes, nunca texto) e `parametros_execucao.json`
    (com a instrução final). Recusa saída dentro do repositório e sobrescrita; nada é gravado se
    algo falhar antes. Não lê chave nem chama modelo.
    """
    raiz = Path(raiz).resolve()
    destino = _saida_valida(Path(saida), raiz)
    nomes_arquivos = (
        "entrada.parquet",
        "exemplos_b2.json",
        "manifesto_entrada.json",
        "parametros_execucao.json",
    )
    existentes = [n for n in nomes_arquivos if (destino / n).exists()]
    if existentes:
        raise FileExistsError(f"{existentes} já existe(m) em {destino}: não sobrescrevo")

    anterior = Path(entrada_anterior).expanduser()
    manifesto_ant = json.loads((anterior / "manifesto_entrada.json").read_text(encoding="utf-8"))
    sha_ant = sha256_arquivo(anterior / "entrada.parquet")
    if sha_ant != manifesto_ant["sha256"]["entrada"]:
        raise ValueError("SHA-256 da entrada anterior difere do manifesto: arquivo alterado")
    base = pd.read_parquet(anterior / "entrada.parquet").sort_values("ordem")
    nomes = list(cfg["instrucoes"])
    por_instrucao = int(cfg["documentos_por_instrucao"])
    if len(base) != por_instrucao * len(nomes):
        raise ValueError(
            f"a entrada anterior tem {len(base)} documentos; a config pede "
            f"{por_instrucao} x {len(nomes)}"
        )

    fontes = {k: raiz / v for k, v in cfg["fontes"].items()}
    proibidos = _carregar_proibidos(fontes)
    limiar = float(cfg["limiar_quase_duplicata"])
    exigir_sem_vazamento(checar_vazamento(base["descricao"].tolist(), proibidos, limiar))

    posicao = np.arange(len(base))
    entrada = pd.DataFrame(
        {
            "ordem": np.arange(1, len(base) + 1),
            "instrucao": [nomes[i // por_instrucao] for i in posicao],
            "id_produto": base["id_produto"].astype(str).to_numpy(),
            "descricao": base["descricao"].to_numpy(),
        }
    )
    entrada["piloto"] = entrada.groupby("instrucao").cumcount() < int(cfg["piloto_por_instrucao"])

    b2 = pd.read_csv(fontes["b2"], sep=";", dtype=str, keep_default_na=False)
    parte_a = pd.read_parquet(raiz / PARTE_A)
    exemplos = escolher_exemplos(b2, parte_a, proibidos, entrada["descricao"].tolist(), cfg)
    modelos = cfg.get("modelos_documento")
    entrada["documento"] = [
        montar_documento_com_exemplos(modelos[i], exemplos, d)
        if modelos
        else montar_documento(d, str(cfg["prefixo_documento"]))
        for i, d in zip(entrada["instrucao"], entrada["descricao"], strict=True)
    ]
    entrada = entrada[COLUNAS_SAIDA].reset_index(drop=True)
    instrucoes = {
        nome: montar_instrucao(texto, exemplos) for nome, texto in cfg["instrucoes"].items()
    }

    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    entrada.to_parquet(destino / "entrada.parquet", index=False)
    (destino / "exemplos_b2.json").write_text(
        json.dumps(
            {k: v.to_dict("records") for k, v in exemplos.items()}, indent=2, ensure_ascii=False
        )
        + "\n",
        encoding="utf-8",
    )
    shas = {
        "entrada": sha256_arquivo(destino / "entrada.parquet"),
        "treino": sha256_arquivo(fontes["treino"]),
        "validacao": sha256_arquivo(fontes["validacao"]),
        "teste": sha256_arquivo(fontes["teste"]),
        "amostra_cega": sha256_arquivo(fontes["amostra_cega"]),
        "tail_manifest": sha256_arquivo(fontes["tail"] / "MANIFEST.sha256"),
        "b2": sha256_arquivo(fontes["b2"]),
        "parte_a": sha256_arquivo(raiz / PARTE_A),
        "config": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    manifesto = montar_manifesto(
        entrada, pd.DataFrame(columns=["fonte", "motivo"]), cfg, shas, _commit_git(raiz)
    )
    manifesto.update(
        rodada=2,
        entrada_anterior_sha256=sha_ant,
        exemplos={
            "sha256": sha256_arquivo(destino / "exemplos_b2.json"),
            "ids": {k: [str(i) for i in v["id_par"]] for k, v in exemplos.items()},
        },
    )
    (destino / "manifesto_entrada.json").write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    parametros = {chave: cfg[chave] for chave in _PARAMETROS_R2}
    parametros["instrucoes"] = instrucoes  # com os exemplos; fica só fora do repositório
    parametros["rodada"] = 2
    (destino / "parametros_execucao.json").write_text(
        json.dumps(parametros, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifesto


def montar_planilha_cega_r2(
    geradas: pd.DataFrame,
    parte_a: pd.DataFrame,
    seed: int,
    n_positivos: Sequence[int] = (15, 12),
    n_negativos: int = 12,
    n_parte_a: int = 6,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Planilha cega da rodada 2 (`mesmo_sku` e `plausivel`) e chave (item, fonte, instrucao, tipo).

    Mistura positivos e negativos gerados e positivos da parte A, embaralhados: a planilha não diz
    qual é qual nem se o par deveria ser do mesmo SKU. `geradas`: `instrucao`, `grupo`, `original`,
    `variacao`, `tipo`; `parte_a`: `original`, `variacao`. As instruções entram em ordem alfabética.
    """
    if geradas.empty or parte_a.empty:
        raise ValueError("geradas ou parte_a vazio: nada a conferir")
    rng = np.random.default_rng(int(seed))
    nomes = sorted(geradas["instrucao"].unique())
    if len(nomes) > len(n_positivos):
        raise ValueError("n_positivos precisa de um valor por instrução")

    def amostra(bloco: pd.DataFrame, quantos: int) -> pd.DataFrame:
        bloco = bloco.sort_values(["grupo", "variacao"])
        pos = np.sort(rng.choice(len(bloco), size=min(quantos, len(bloco)), replace=False))
        return bloco.iloc[pos][["original", "variacao"]]

    partes = []
    for nome, quantos in zip(nomes, n_positivos, strict=False):
        do_nome = geradas[geradas["instrucao"] == nome]
        partes.append(
            amostra(do_nome[do_nome["tipo"] == "positivo"], quantos).assign(
                fonte="gerada", instrucao=nome, tipo="positivo"
            )
        )
        negativos = do_nome[do_nome["tipo"] == "negativo"]
        if not negativos.empty:
            partes.append(
                amostra(negativos, n_negativos).assign(
                    fonte="gerada", instrucao=nome, tipo="negativo"
                )
            )
    a = parte_a.assign(
        grupo=parte_a.get("grupo", pd.Series(range(len(parte_a)), index=parte_a.index))
    )
    partes.append(amostra(a, n_parte_a).assign(fonte="parte_a", instrucao="", tipo="positivo"))
    todos = pd.concat(partes, ignore_index=True)
    todos = todos.iloc[rng.permutation(len(todos))].reset_index(drop=True)
    todos["item"] = np.arange(1, len(todos) + 1)
    planilha = todos.assign(mesmo_sku="", plausivel="")[
        ["item", "original", "variacao", "mesmo_sku", "plausivel"]
    ]
    return planilha, todos[["item", "fonte", "instrucao", "tipo"]]


def apurar_conferencia_r2(
    planilha: pd.DataFrame, chave: pd.DataFrame, metas: Mapping[str, float]
) -> dict[str, dict[str, Any]]:
    """Conta a conferência da rodada 2 por `fonte/instrucao/tipo`. Células válidas: s, n ou ?.

    `concorda` = fração em que o seu julgamento (`mesmo_sku`) bate com o tipo pretendido: `s` para
    positivo, `n` para negativo (os `?` ficam fora e são contados). `plausivel` = fração `s`.
    """
    for coluna in ("mesmo_sku", "plausivel"):
        if coluna not in planilha.columns:
            raise ValueError(f"planilha: coluna {coluna} ausente")
        valores = planilha[coluna].astype(str).str.strip().str.lower()
        if not valores.isin(["s", "n", "?"]).all():
            raise ValueError(f"planilha: {coluna} tem célula vazia ou fora de s/n/?")
        planilha = planilha.assign(**{coluna: valores})
    junto = planilha.merge(chave, on="item", how="inner", validate="one_to_one")
    if len(junto) != len(planilha):
        raise ValueError("planilha e chave não casam em `item`")
    resultado: dict[str, dict[str, Any]] = {}
    for (fonte, instrucao, tipo), bloco in junto.groupby(["fonte", "instrucao", "tipo"], sort=True):
        esperado = "s" if tipo == "positivo" else "n"
        certo = int((bloco["mesmo_sku"] == esperado).sum())
        errado = int(bloco["mesmo_sku"].isin({"s", "n"} - {esperado}).sum())
        plaus_s, plaus_n = (
            int((bloco["plausivel"] == "s").sum()),
            int((bloco["plausivel"] == "n").sum()),
        )
        r: dict[str, Any] = {
            "n": int(len(bloco)),
            "concorda": certo / (certo + errado) if certo + errado else float("nan"),
            "mesmo_sku_incertos": int((bloco["mesmo_sku"] == "?").sum()),
            "plausivel": plaus_s / (plaus_s + plaus_n) if plaus_s + plaus_n else float("nan"),
            "plausivel_incertos": int((bloco["plausivel"] == "?").sum()),
        }
        if "mesmo_sku_minimo" in metas:
            r["atinge_mesmo_sku_minimo"] = bool(r["concorda"] >= metas["mesmo_sku_minimo"])
        if "plausivel_minimo" in metas:
            r["atinge_plausivel_minimo"] = bool(r["plausivel"] >= metas["plausivel_minimo"])
        resultado[f"{fonte}/{instrucao}/{tipo}"] = r
    return resultado


def avaliar_rodada2(base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ) -> dict[str, Any]:
    """Métricas objetivas, metas e planilha cega da rodada 2 (`<base>/entrada` e `<base>/saida`).

    Compara os positivos de cada instrução com os positivos `match` da B2 (referência) e com uma
    amostra da parte A; os negativos têm métricas próprias (sem meta). Grava `metricas.json`,
    `planilha_cega.csv` e `chave_cega.csv` em `<base>/saida`; recusa sobrescrever a planilha.
    """
    raiz = Path(raiz).resolve()
    base = _saida_valida(Path(base), raiz)
    destino = base / "saida"
    if (destino / "planilha_cega.csv").exists():
        raise FileExistsError("planilha_cega.csv já existe: não sobrescrevo a conferência do autor")
    geradas, formato = _ler_geradas(base)
    limiar = float(cfg["limiar_quase_duplicata"])
    positivos = geradas[geradas["tipo"] == "positivo"]
    metricas: dict[str, Any] = {}
    for nome, bloco in positivos.groupby("instrucao", sort=True):
        metricas[str(nome).split("_")[0]] = metricas_variedade(bloco, limiar)
    for nome, bloco in geradas[geradas["tipo"] == "negativo"].groupby("instrucao", sort=True):
        metricas[f"{str(nome).split('_')[0]}_negativo"] = metricas_variedade(bloco, limiar)
    b2 = pd.read_csv(raiz / cfg["fontes"]["b2"], sep=";", dtype=str, keep_default_na=False)
    match = b2[b2["rotulo"] == "match"]
    metricas["b2_positivos"] = metricas_variedade(
        pd.DataFrame(
            {
                "grupo": match["id_par"].to_numpy(),
                "original": match["descricao_a"].to_numpy(),
                "variacao": match["descricao_b"].to_numpy(),
            }
        ),
        limiar,
    )
    parte_a = _amostra_parte_a(raiz, len(positivos), int(cfg["seed"]))
    metricas["parte_a"] = metricas_variedade(parte_a, limiar)
    metas = {
        str(nome).split("_")[0]: avaliar_metas(metricas[str(nome).split("_")[0]], cfg["metas"])
        for nome in sorted(positivos["instrucao"].unique())
    }
    arq_ex = base / "entrada" / "exemplos_b2.json"
    textos_ex: set[str] = set()
    if arq_ex.exists():
        for lista in json.loads(arq_ex.read_text(encoding="utf-8")).values():
            textos_ex |= {
                _normalizar(t) for p in lista for t in (p["descricao_a"], p["descricao_b"])
            }
    copia = {
        "n": int(geradas["variacao"].map(_normalizar).isin(textos_ex).sum()),
        "de": int(len(geradas)),
    }
    metricas["formato"] = formato
    metricas["metas_atingidas"] = metas
    metricas["copia_de_exemplo"] = copia
    rendimento = aplicar_filtro(geradas, textos_ex)
    metricas["rendimento_filtro"] = rendimento
    planilha, chave = montar_planilha_cega_r2(geradas, parte_a, seed=int(cfg["seed"]))
    (destino / "metricas.json").write_text(
        json.dumps(metricas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    planilha.to_csv(destino / "planilha_cega.csv", sep=";", index=False)
    chave.to_csv(destino / "chave_cega.csv", sep=";", index=False)
    return {
        "metricas": {
            k: v
            for k, v in metricas.items()
            if k not in ("formato", "metas_atingidas", "copia_de_exemplo", "rendimento_filtro")
        },
        "formato": formato,
        "metas_atingidas": metas,
        "copia_de_exemplo": copia,
        "rendimento_filtro": rendimento,
        "itens_planilha": int(len(planilha)),
    }


def apurar_rodada2(
    base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ
) -> dict[str, dict[str, Any]]:
    """Conta a planilha da rodada 2 preenchida pelo autor e grava `apuracao.json` ao lado dela."""
    base = _saida_valida(Path(base), Path(raiz).resolve())
    destino = base / "saida"
    ler = {"sep": ";", "dtype": str, "keep_default_na": False}
    planilha = pd.read_csv(destino / "planilha_cega.csv", **ler)
    chave = pd.read_csv(destino / "chave_cega.csv", **ler)
    planilha["item"] = planilha["item"].astype(int)
    chave["item"] = chave["item"].astype(int)
    resultado = apurar_conferencia_r2(planilha, chave, cfg["metas"])
    (destino / "apuracao.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return resultado


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1] if __doc__ else None)
    sub = ap.add_subparsers(dest="comando", required=True)
    cfg1 = _RAIZ / "configs" / "teste_fluxo_generator.yaml"
    cfg2 = _RAIZ / "configs" / "teste_fluxo_generator_rodada2.yaml"
    p = sub.add_parser("preparar", help="rodada 1: sorteia, checa vazamento e grava a entrada")
    p.add_argument("--config", type=Path, default=cfg1)
    p.add_argument("--saida", type=Path, default=Path("~/tcc-generator-teste/entrada"))
    p2 = sub.add_parser(
        "preparar-rodada2", help="rodada 2: mesmos documentos, instrução com exemplos da B2"
    )
    p2.add_argument("--config", type=Path, default=cfg2)
    p2.add_argument("--saida", type=Path, default=Path("~/tcc-generator-teste/rodada2/entrada"))
    p2.add_argument("--entrada-anterior", type=Path, default=Path("~/tcc-generator-teste/entrada"))
    for nome, ajuda, config, base in (
        ("avaliar", "rodada 1: métricas e planilha cega", cfg1, "~/tcc-generator-teste"),
        ("apurar", "rodada 1: conta a planilha preenchida", cfg1, "~/tcc-generator-teste"),
        (
            "avaliar-rodada2",
            "rodada 2: métricas, metas e planilha",
            cfg2,
            "~/tcc-generator-teste/rodada2",
        ),
        (
            "apurar-rodada2",
            "rodada 2: conta a planilha preenchida",
            cfg2,
            "~/tcc-generator-teste/rodada2",
        ),
    ):
        q = sub.add_parser(nome, help=ajuda)
        q.add_argument("--config", type=Path, default=config)
        q.add_argument("--base", type=Path, default=Path(base))
    args = ap.parse_args(argv)
    cfg = carregar_config(args.config)
    if args.comando in ("avaliar", "avaliar-rodada2"):
        funcao = avaliar if args.comando == "avaliar" else avaliar_rodada2
        r = funcao(args.base, cfg)
        print(f"planilha cega com {r['itens_planilha']} itens; métricas em saida/metricas.json")
        if "metas_atingidas" in r:
            print(
                "metas atingidas (objetivas):", json.dumps(r["metas_atingidas"], ensure_ascii=False)
            )
            print("cópia de exemplo:", r["copia_de_exemplo"])
            for grupo, v in r["rendimento_filtro"].items():
                print(f"filtro determinístico {grupo}: {v['aprovadas']}/{v['n']} aprovadas")
        return 0
    if args.comando in ("apurar", "apurar-rodada2"):
        funcao = apurar if args.comando == "apurar" else apurar_rodada2
        print(json.dumps(funcao(args.base, cfg), indent=2, ensure_ascii=False))
        return 0
    if args.comando == "preparar-rodada2":
        m = preparar_rodada2(cfg, args.saida, args.entrada_anterior)
        ids = m["exemplos"]["ids"]
        print(
            f"rodada 2 pronta: {m['n_total']} documentos (os mesmos da rodada 1), exemplos "
            f"{ {k: len(v) for k, v in ids.items()} }, checagem final 0"
        )
        return 0
    manifesto = preparar(cfg, args.saida)
    print(
        f"entrada pronta: {manifesto['n_total']} documentos, seed {manifesto['seed']}, "
        f"exclusões do pré-filtro {manifesto['exclusoes_pre_filtro']}, checagem final 0"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
