"""
teste_fluxo_extend.py — Preparação e avaliação do teste de fluxo do `extend` (ExtensionAgent)
===============================================================================================

Módulo auxiliar fora da numeração 01–06 (como `teste_fluxo_generator.py`, de que reaproveita as
checagens). Cumpre a segunda emenda de 2026-11-25 ao ADR-0013 (rascunho a aprovar pelo autor;
exceção estreita à suspensão do D-5): no máximo 40 exemplos-base e 60 gerados, base só de pares
do treino com rótulo do autor (B2), checagem de vazamento ANTES da chamada, saída fora do
repositório e de qualquer partição, a saída não é rótulo.

O que este módulo NÃO faz: não chama modelo, não lê chave, não importa `dharma-ai`. Só monta a base
(formato do template do ADR-0019), confere a saída e prepara a conferência às cegas. A chamada ao
`ExtensionAgent` é feita por um executor descartável, fora do repositório, em ambiente Python 3.12
isolado (AGENTS.md §2).

Proibidos neste teste (item 5 da emenda): `self_eval`, a operação `evaluate` e o `EvaluationAgent`,
juízes LLM, Model Evaluator e Trainer Optimizer. O rótulo que o modelo gerar é comparado com o
julgamento do autor, às cegas, e não é usado em nada.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

# Tetos da emenda: constantes de código; a config não as sobrepõe.
TETO_BASE = 40
TETO_GERADOS = 60

_RAIZ = Path(__file__).resolve().parents[1]
_DIR = Path(__file__).resolve().parent
_TOLERANCIA = 1e-9

_CHAVES: dict[str, type | tuple[type, ...]] = {
    "seed": int,
    "n_match": int,
    "n_nao_match": int,
    "piloto_exemplos": int,
    "tamanho_lote": int,
    "n_lotes": int,
    "sample_size": int,
    "analysis_sample_size": int,
    "limiar_quase_duplicata": (int, float),
    "fixed_system": bool,
    "supports_temperature": bool,
    "prompt_cache_options": dict,
    "max_concurrent": int,
    "teto_custo_usd": (int, float),
    "system_fixo": str,
    "template": str,
    "jaccard_positivo": list,
    "jaccard_negativo_minimo": (int, float),
    "variaveis_ambiente": dict,
    "custom_instructions": str,
    "metas": dict,
    "fontes": dict,
}
_VARIAVEIS = ("chave", "base_url", "deployment")
_FONTES = ("validacao", "teste", "amostra_cega", "tail", "b2")
_METAS = (
    "formato_valido_minimo",
    "fracao_a",
    "par_identico_maximo",
    "texto_identico_maximo",
    "identica_maxima",
    "jaccard_mediana",
    "tokens_novos_mediana",
    "tamanho_preservado_minimo",
    "mesmo_sku_minimo",
    "plausivel_minimo",
)

_cache: dict[str, Any] = {}


def _carregar(arquivo: str) -> Any:
    """Carrega um script irmão por caminho (helpers puros; nada é executado nem editado)."""
    if arquivo not in _cache:
        spec = importlib.util.spec_from_file_location(arquivo, _DIR / arquivo)
        assert spec is not None and spec.loader is not None
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _cache[arquivo] = modulo
    return _cache[arquivo]


def _g() -> Any:
    return _carregar("teste_fluxo_generator.py")


def _ft() -> Any:
    return _carregar("05_finetuning.py")


# --------------------------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------------------------
def _inteiro(valor: object, minimo: int, maximo: int) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and minimo <= valor <= maximo


def _exigir_tetos(cfg: Mapping[str, Any]) -> None:
    """Tetos da emenda: base <= 40 e gerados (piloto + lotes) <= 60. `ValueError` com o campo."""
    base = int(cfg["n_match"]) + int(cfg["n_nao_match"])
    if base > TETO_BASE:
        raise ValueError(f"config: n_match + n_nao_match = {base}, acima do teto de {TETO_BASE}")
    gerados = int(cfg["piloto_exemplos"]) + int(cfg["n_lotes"]) * int(cfg["tamanho_lote"])
    if gerados > TETO_GERADOS:
        raise ValueError(
            f"config: n_lotes x tamanho_lote + piloto_exemplos = {gerados} gerados, "
            f"acima do teto de {TETO_GERADOS}"
        )


def carregar_config_extend(caminho: Path | str) -> dict[str, Any]:
    """Lê e valida a config. `ValueError` com o nome do campo; chave desconhecida também aborta."""
    g = _g()
    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError("config: o arquivo precisa ser um mapa")
    for chave in cfg:
        if chave not in _CHAVES:
            raise ValueError(f"config: chave desconhecida {chave!r}")
    for chave, tipo in _CHAVES.items():
        if chave not in cfg:
            raise ValueError(f"config: chave obrigatória ausente {chave!r}")
        valor = cfg[chave]
        if not isinstance(valor, tipo) or (isinstance(valor, bool) and tipo is not bool):
            raise ValueError(f"config: {chave} com tipo inválido ({type(valor).__name__})")

    if not _inteiro(cfg["n_match"], 1, TETO_BASE):
        raise ValueError(f"config: n_match fora de 1..{TETO_BASE}")
    if not _inteiro(cfg["n_nao_match"], 1, TETO_BASE):
        raise ValueError(f"config: n_nao_match fora de 1..{TETO_BASE}")
    base = cfg["n_match"] + cfg["n_nao_match"]
    if base > TETO_BASE:
        _exigir_tetos(cfg)
    if not _inteiro(cfg["piloto_exemplos"], 1, TETO_GERADOS):
        raise ValueError("config: piloto_exemplos precisa ser >= 1")
    if not _inteiro(cfg["tamanho_lote"], 1, TETO_GERADOS):
        raise ValueError("config: tamanho_lote precisa ser >= 1")
    if not _inteiro(cfg["n_lotes"], 1, TETO_GERADOS):
        raise ValueError("config: n_lotes precisa ser >= 1")
    _exigir_tetos(cfg)
    if not _inteiro(cfg["sample_size"], 1, base):
        raise ValueError(f"config: sample_size fora de 1..{base} (tamanho da base)")
    if not _inteiro(cfg["analysis_sample_size"], 1, cfg["sample_size"]):
        raise ValueError("config: analysis_sample_size fora de 1..sample_size")
    if not g._numero(cfg["limiar_quase_duplicata"], 0, 1, inclusivo_min=False):
        raise ValueError("config: limiar_quase_duplicata fora de (0, 1]")
    if cfg["fixed_system"] is not True:
        raise ValueError("config: fixed_system precisa ser true")
    if not g._numero(cfg["teto_custo_usd"], 0, 1e6, inclusivo_min=False):
        raise ValueError("config: teto_custo_usd precisa ser > 0")
    if not _inteiro(cfg["max_concurrent"], 1, 20):
        raise ValueError("config: max_concurrent fora de 1..20")
    if len(cfg["system_fixo"].strip()) <= 10:
        raise ValueError("config: system_fixo precisa ter mais de 10 caracteres")
    if not cfg["custom_instructions"].strip():
        raise ValueError("config: custom_instructions não pode ser vazio")
    if not cfg["template"].strip():
        raise ValueError("config: template não pode ser vazio")
    if not g._faixa(cfg["jaccard_positivo"]):
        raise ValueError("config: jaccard_positivo precisa ser [lo, hi] em [0, 1] com lo < hi")
    if not g._numero(cfg["jaccard_negativo_minimo"], 0, 1, inclusivo_min=False):
        raise ValueError("config: jaccard_negativo_minimo fora de (0, 1]")
    variaveis = cfg["variaveis_ambiente"]
    if set(variaveis) != set(_VARIAVEIS) or any(
        not isinstance(v, str) or not v.strip() for v in variaveis.values()
    ):
        raise ValueError(f"config: variaveis_ambiente precisa de {_VARIAVEIS} com nomes não vazios")
    if set(cfg["fontes"]) != set(_FONTES):
        raise ValueError(f"config: fontes precisa de exatamente {_FONTES}")
    m = cfg["metas"]
    ok = (
        set(m) == set(_METAS)
        and g._numero(m.get("formato_valido_minimo"), 0, 1, inclusivo_min=False)
        and g._faixa(m.get("fracao_a"))
        and _inteiro(m.get("par_identico_maximo"), 0, TETO_GERADOS)
        and g._numero(m.get("texto_identico_maximo"), 0, 1)
        and g._numero(m.get("identica_maxima"), 0, 1)
        and g._faixa(m.get("jaccard_mediana"))
        and g._faixa(m.get("tokens_novos_mediana"))
        and g._numero(m.get("tamanho_preservado_minimo"), 0, 1)
        and g._numero(m.get("mesmo_sku_minimo"), 0, 1, inclusivo_min=False)
        and g._numero(m.get("plausivel_minimo"), 0, 1, inclusivo_min=False)
    )
    if not ok:
        raise ValueError(
            f"config: metas inválidas (precisa de exatamente {_METAS}; faixas [lo, hi])"
        )
    return cfg


# --------------------------------------------------------------------------------------------
# Base de exemplos (formato do template do ADR-0019)
# --------------------------------------------------------------------------------------------
def montar_base_extend(
    b2: pd.DataFrame,
    parte_a: pd.DataFrame,
    proibidos: pd.DataFrame,
    template: Mapping[str, Any],
    cfg: Mapping[str, Any],
) -> pd.DataFrame:
    """Base do `extend`: `n_match` + `n_nao_match` pares da B2, sorteados com a semente da config.

    Reaproveita `escolher_exemplos` do módulo do `generate`: só pares do treino com rótulo do
    autor, mesmo tamanho nos dois tipos, jaccard nas faixas da config, e **nenhum lado idêntico ou
    quase-duplicata** de texto proibido (validação, teste, amostra cega, TAIL). O `user` sai de
    `formatar_par` e o `assistant` de `rotulo_para_letra` (05_finetuning), a única fonte do prompt.
    A ordem é embaralhada com a semente (a base não vem agrupada por rótulo). `ValueError` se faltar
    coluna, se a fonte vier vazia ou se não houver candidatos suficientes.
    """
    g, ft = _g(), _ft()
    cfg_ex = {
        "limiar_quase_duplicata": cfg["limiar_quase_duplicata"],
        "exemplos_b2": {
            "seed": int(cfg["seed"]),
            "n_positivos": int(cfg["n_match"]),
            "n_negativos_b2": int(cfg["n_nao_match"]),
            "n_negativos_tamanho": 0,
            "jaccard_positivo": list(cfg["jaccard_positivo"]),
            "jaccard_negativo_minimo": float(cfg["jaccard_negativo_minimo"]),
        },
    }
    escolhidos = g.escolher_exemplos(b2, parte_a, proibidos, [], cfg_ex)
    pares = pd.concat(
        [
            escolhidos["positivos"].assign(rotulo="match"),
            escolhidos["negativos_b2"].assign(rotulo="nao_match"),
        ],
        ignore_index=True,
    )
    rng = np.random.default_rng([int(cfg["seed"]), 7])
    pares = pares.iloc[rng.permutation(len(pares))].reset_index(drop=True)
    pares["system"] = str(cfg["system_fixo"])
    pares["user"] = [
        ft.formatar_par(template, a, b)
        for a, b in zip(pares["descricao_a"], pares["descricao_b"], strict=True)
    ]
    pares["assistant"] = [ft.rotulo_para_letra(template, r) for r in pares["rotulo"]]
    return pares[["id_par", "descricao_a", "descricao_b", "rotulo", "system", "user", "assistant"]]


# --------------------------------------------------------------------------------------------
# Leitura dos exemplos gerados
# --------------------------------------------------------------------------------------------
def _regex_template(prompt: str) -> re.Pattern[str]:
    partes = re.split(r"(\{descricao_a\}|\{descricao_b\})", prompt.strip())
    padrao = ""
    for parte in partes:
        if parte == "{descricao_a}":
            padrao += r"(?P<a>[^\n]*)"
        elif parte == "{descricao_b}":
            padrao += r"(?P<b>[^\n]*)"
        else:
            padrao += re.escape(parte)
    return re.compile(padrao)


_COLUNAS_PARES = ["descricao_a", "descricao_b", "rotulo_gerado", "letra"]


def interpretar_gerados(
    exemplos: Sequence[Any], template: Mapping[str, Any], system_fixo: str
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Lê os exemplos crus do `extend` e devolve os pares válidos e as contagens de formato.

    Válido = `dict` com `system`/`user`/`assistant`, `user` idêntico ao template fora das duas
    descrições (não vazias) e `assistant` exatamente a letra de `match` ou de `nao_match` (depois
    de `strip`). O resto é descartado e contado (`campos_ausentes`, `fora_do_template`,
    `descricao_vazia`, `letra_invalida`); `system_alterado` só é contado. `ValueError` se a
    entrada não for lista.
    """
    if not isinstance(exemplos, list | tuple):
        raise ValueError("exemplos precisa ser uma lista de dicionários")
    ft = _ft()
    padrao = _regex_template(str(template["prompt"]))
    letras = set(template["rotulos"].values())
    fmt = {
        "n": len(exemplos),
        "validos": 0,
        "campos_ausentes": 0,
        "fora_do_template": 0,
        "descricao_vazia": 0,
        "letra_invalida": 0,
        "system_alterado": 0,
    }
    linhas = []
    for ex in exemplos:
        if not isinstance(ex, dict) or not all(
            isinstance(ex.get(k), str) for k in ("system", "user", "assistant")
        ):
            fmt["campos_ausentes"] += 1
            continue
        if ex["system"] != system_fixo:
            fmt["system_alterado"] += 1
        casou = padrao.fullmatch(ex["user"].replace("\r\n", "\n").strip())
        if casou is None:
            fmt["fora_do_template"] += 1
            continue
        a, b = casou.group("a").strip(), casou.group("b").strip()
        if not a or not b:
            fmt["descricao_vazia"] += 1
            continue
        letra = ex["assistant"].strip()
        if letra not in letras:
            fmt["letra_invalida"] += 1
            continue
        fmt["validos"] += 1
        linhas.append((a, b, ft.letra_para_rotulo(template, letra), letra))
    return pd.DataFrame(linhas, columns=_COLUNAS_PARES), fmt


# --------------------------------------------------------------------------------------------
# Preparação (E/S)
# --------------------------------------------------------------------------------------------
_PARAMETROS = (
    "system_fixo",
    "custom_instructions",
    "sample_size",
    "analysis_sample_size",
    "tamanho_lote",
    "n_lotes",
    "piloto_exemplos",
    "seed",
    "fixed_system",
    "supports_temperature",
    "prompt_cache_options",
    "max_concurrent",
    "teto_custo_usd",
    "metas",
    "variaveis_ambiente",
)


def preparar_extend(cfg: Mapping[str, Any], saida: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Monta a base, confere o vazamento e grava `base_extend.parquet`, o manifesto e os parâmetros.

    Só lê `cfg["fontes"]` e o template (relativos a `raiz`). Recusa saída dentro do repositório,
    recusa sobrescrever e não grava nada se algo falhar antes. O manifesto tem ids e hashes, nunca
    texto. Não lê chave nem chama modelo.
    """
    g, ft = _g(), _ft()
    _exigir_tetos(cfg)
    raiz = Path(raiz).resolve()
    destino = g._saida_valida(Path(saida), raiz)
    arquivos = {
        n: destino / n
        for n in ("base_extend.parquet", "manifesto_entrada.json", "parametros_execucao.json")
    }
    existentes = [n for n, p in arquivos.items() if p.exists()]
    if existentes:
        raise FileExistsError(f"{existentes} já existe(m) em {destino}: não sobrescrevo")

    fontes = {k: raiz / v for k, v in cfg["fontes"].items()}
    caminho_template = raiz / cfg["template"]
    template = ft.carregar_template(caminho_template)
    b2 = pd.read_csv(fontes["b2"], sep=";", dtype=str, keep_default_na=False)
    parte_a = pd.read_parquet(raiz / g.PARTE_A)
    proibidos = g._carregar_proibidos(fontes)
    base = montar_base_extend(b2, parte_a, proibidos, template, cfg)
    limiar = float(cfg["limiar_quase_duplicata"])
    textos = [*base["descricao_a"], *base["descricao_b"]]
    g.exigir_sem_vazamento(g.checar_vazamento(textos, proibidos, limiar))  # guarda redundante

    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    base.to_parquet(arquivos["base_extend.parquet"], index=False)
    shas = {
        "base": g.sha256_arquivo(arquivos["base_extend.parquet"]),
        "template": template["sha256"],
        "b2": g.sha256_arquivo(fontes["b2"]),
        "parte_a": g.sha256_arquivo(raiz / g.PARTE_A),
        "validacao": g.sha256_arquivo(fontes["validacao"]),
        "teste": g.sha256_arquivo(fontes["teste"]),
        "amostra_cega": g.sha256_arquivo(fontes["amostra_cega"]),
        "tail_manifest": g.sha256_arquivo(fontes["tail"] / "MANIFEST.sha256"),
        "config": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    manifesto = {
        "emenda": "ADR-0013, segunda emenda de 2026-11-25 (teste do extend; D-5 continua suspenso)",
        "data": datetime.date.today().isoformat(),
        "seed": int(cfg["seed"]),
        "n_base": int(len(base)),
        "n_match": int((base["rotulo"] == "match").sum()),
        "n_nao_match": int((base["rotulo"] == "nao_match").sum()),
        "limiar_quase_duplicata": limiar,
        "tetos": {"base": TETO_BASE, "gerados": TETO_GERADOS},
        "ids": {
            rotulo: [str(i) for i in bloco["id_par"]] for rotulo, bloco in base.groupby("rotulo")
        },
        "sha256": shas,
        "commit": g._commit_git(raiz),
        "checagem_final": 0,  # `montar_base_extend` aborta se um par vazar
    }
    arquivos["manifesto_entrada.json"].write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    parametros = {chave: cfg[chave] for chave in _PARAMETROS}  # só nomes de variável, nunca valores
    parametros["letras"] = dict(template["rotulos"])
    parametros["template_sha256"] = template["sha256"]
    arquivos["parametros_execucao.json"].write_text(
        json.dumps(parametros, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifesto


# --------------------------------------------------------------------------------------------
# Avaliação (sem LLM como juiz) e apuração
# --------------------------------------------------------------------------------------------
def _quase_duplicadas(textos: Sequence[str], limiar: float) -> int:
    """Quantos textos têm outro texto da lista idêntico ou com cosseno TF-IDF >= `limiar`."""
    if len(textos) < 2:
        return 0
    norm = [_g()._normalizar(t) for t in textos]
    matriz = TfidfVectorizer(lowercase=False, token_pattern=r"\S+").fit_transform(norm)
    cos = (matriz @ matriz.T).toarray()
    np.fill_diagonal(cos, 0.0)
    return int((cos.max(axis=1) >= limiar - _TOLERANCIA).sum())


def avaliar_extend(base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ) -> dict[str, Any]:
    """Métricas objetivas, metas e planilha cega a partir de `<base>/entrada` e `<base>/saida`.

    Lê `saida/gerados_*.json` (exemplos crus do `extend`), valida o formato contra o template e
    mede: balanço de rótulos gerados, cópia da base (par idêntico, lado idêntico, lado quase igual),
    diversidade interna, vazamento contra as fontes proibidas, variedade (comparada aos `match` da
    B2) e o rendimento do filtro determinístico. Grava `metricas.json`, `planilha_cega.csv` e
    `chave_cega.csv` em `<base>/saida` (a chave tem o rótulo GERADO; não sobrescreve a planilha).
    Nada aqui é LLM como juiz e nenhuma saída vira rótulo.
    """
    g, ft = _g(), _ft()
    raiz = Path(raiz).resolve()
    base = g._saida_valida(Path(base), raiz)
    destino = base / "saida"
    if (destino / "planilha_cega.csv").exists():
        raise FileExistsError("planilha_cega.csv já existe: não sobrescrevo a conferência do autor")
    arquivos = sorted(destino.glob("gerados_*.json"))
    if not arquivos:
        raise ValueError(f"nenhum gerados_*.json em {destino}")
    exemplos: list[Any] = []
    for arquivo in arquivos:
        lido = json.loads(arquivo.read_text(encoding="utf-8"))
        if not isinstance(lido, list):
            raise ValueError(f"{arquivo.name}: esperado uma lista de exemplos")
        exemplos.extend(lido)
    template = ft.carregar_template(raiz / cfg["template"])
    pares, formato = interpretar_gerados(exemplos, template, str(cfg["system_fixo"]))
    if pares.empty:
        raise ValueError("nenhum par válido nos gerados (veja o formato)")
    limiar = float(cfg["limiar_quase_duplicata"])
    metas = cfg["metas"]
    norm = g._normalizar
    n = len(pares)

    base_df = pd.read_parquet(base / "entrada" / "base_extend.parquet")
    lados_base = [*base_df["descricao_a"], *base_df["descricao_b"]]
    textos_base = {norm(t) for t in lados_base}
    pares_base = {
        tuple(sorted((norm(a), norm(b))))
        for a, b in zip(base_df["descricao_a"], base_df["descricao_b"], strict=True)
    }
    chaves = [
        tuple(sorted((norm(a), norm(b))))
        for a, b in zip(pares["descricao_a"], pares["descricao_b"], strict=True)
    ]
    ach_base = g.checar_vazamento(
        [*pares["descricao_a"], *pares["descricao_b"]],
        pd.DataFrame({"texto": lados_base, "fonte": "base"}),
        limiar,
    )
    achados_base = set(ach_base["texto"])
    copia = {
        "de": n,
        "par_identico": int(sum(c in pares_base for c in chaves)),
        "pares_com_lado_identico": int(
            sum(norm(a) in textos_base or norm(b) in textos_base for a, b in chaves_lados(pares))
        ),
        "pares_com_lado_quase_ou_identico": int(
            sum(a in achados_base or b in achados_base for a, b in chaves_lados(pares))
        ),
    }
    diversidade = {
        "de": n,
        "quase_duplicadas": _quase_duplicadas(pares["descricao_a"].tolist(), limiar),
    }

    fontes = {k: raiz / v for k, v in cfg["fontes"].items()}
    ach_saida = g.checar_vazamento(
        [*pares["descricao_a"], *pares["descricao_b"]], g._carregar_proibidos(fontes), limiar
    )
    vazamento = {
        "n": int(len(ach_saida)),
        "por_fonte": {str(k): int(v) for k, v in ach_saida.groupby("fonte").size().items()},
    }

    positivo = pares["rotulo_gerado"] == "match"
    geradas = pd.DataFrame(
        {
            "instrucao": "extend",
            "grupo": [str(i) for i in range(n)],
            "original": pares["descricao_a"].to_numpy(),
            "variacao": pares["descricao_b"].to_numpy(),
            "tipo": ["positivo" if p else "negativo" for p in positivo],
        }
    )
    metricas: dict[str, Any] = {}
    for chave, tipo in (("extend_a", "positivo"), ("extend_b", "negativo")):
        bloco = geradas[geradas["tipo"] == tipo]
        metricas[chave] = g.metricas_variedade(bloco, limiar) if len(bloco) else None
    b2 = pd.read_csv(raiz / cfg["fontes"]["b2"], sep=";", dtype=str, keep_default_na=False)
    match = b2[b2["rotulo"] == "match"]
    metricas["b2_positivos"] = g.metricas_variedade(
        pd.DataFrame(
            {
                "grupo": match["id_par"].to_numpy(),
                "original": match["descricao_a"].to_numpy(),
                "variacao": match["descricao_b"].to_numpy(),
            }
        ),
        limiar,
    )
    parte_a = g._amostra_parte_a(raiz, 6, int(cfg["seed"]))
    metricas["parte_a"] = g.metricas_variedade(parte_a, limiar)

    n_a = int(positivo.sum())
    balanco = {"n_a": n_a, "n_b": n - n_a, "fracao_a": n_a / n}
    lo, hi = metas["fracao_a"]
    metas_atingidas = {
        "formato_valido": bool(
            formato["validos"] / max(formato["n"], 1) >= metas["formato_valido_minimo"]
        ),
        "fracao_a": bool(lo - _TOLERANCIA <= balanco["fracao_a"] <= hi + _TOLERANCIA),
        "par_identico": bool(copia["par_identico"] <= metas["par_identico_maximo"]),
        "texto_identico": bool(
            copia["pares_com_lado_identico"] / n <= metas["texto_identico_maximo"] + _TOLERANCIA
        ),
        "vazamento_saida_zero": bool(vazamento["n"] == 0),
        "positivos": g.avaliar_metas(metricas["extend_a"], metas) if metricas["extend_a"] else None,
    }
    rendimento = g.aplicar_filtro(geradas, frozenset(textos_base))

    planilha, chave = g.montar_planilha_cega_r2(
        geradas, parte_a, seed=int(cfg["seed"]), n_positivos=(n,), n_negativos=n, n_parte_a=6
    )
    resultado = {
        "formato": formato,
        "balanco": balanco,
        "copia_da_base": copia,
        "diversidade_interna": diversidade,
        "vazamento_saida": vazamento,
        "rendimento_filtro": rendimento,
        "metas_atingidas": metas_atingidas,
    }
    (destino / "metricas.json").write_text(
        json.dumps({**metricas, **resultado}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    planilha.to_csv(destino / "planilha_cega.csv", sep=";", index=False)
    chave.to_csv(destino / "chave_cega.csv", sep=";", index=False)
    return {**resultado, "metricas": metricas, "itens_planilha": int(len(planilha))}


def chaves_lados(pares: pd.DataFrame) -> list[tuple[str, str]]:
    """Pares (lado A, lado B) do quadro de pares gerados, como texto cru."""
    return list(zip(pares["descricao_a"], pares["descricao_b"], strict=True))


def apurar_extend(
    base: Path, cfg: Mapping[str, Any], raiz: Path = _RAIZ
) -> dict[str, dict[str, Any]]:
    """Conta a planilha do autor (julgamento cego x rótulo gerado) e grava `apuracao.json`."""
    return _g().apurar_rodada2(base, cfg, raiz)  # type: ignore[no-any-return]


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1] if __doc__ else None)
    sub = ap.add_subparsers(dest="comando", required=True)
    cfg_padrao = _RAIZ / "configs" / "teste_fluxo_extend.yaml"
    p = sub.add_parser(
        "preparar-extend", help="monta a base de pares, checa vazamento e grava fora do repo"
    )
    p.add_argument("--config", type=Path, default=cfg_padrao)
    p.add_argument("--saida", type=Path, default=Path("~/tcc-generator-teste/extend/entrada"))
    for nome, ajuda in (
        ("avaliar-extend", "métricas, metas e planilha cega"),
        ("apurar-extend", "conta a planilha preenchida"),
    ):
        q = sub.add_parser(nome, help=ajuda)
        q.add_argument("--config", type=Path, default=cfg_padrao)
        q.add_argument("--base", type=Path, default=Path("~/tcc-generator-teste/extend"))
    args = ap.parse_args(argv)
    cfg = carregar_config_extend(args.config)
    if args.comando == "avaliar-extend":
        r = avaliar_extend(args.base, cfg)
        print(f"planilha cega com {r['itens_planilha']} itens; métricas em saida/metricas.json")
        print("formato:", json.dumps(r["formato"], ensure_ascii=False))
        print("balanço de rótulos gerados:", r["balanco"])
        print(
            "cópia da base:", r["copia_da_base"], "| diversidade interna:", r["diversidade_interna"]
        )
        print("vazamento da saída:", r["vazamento_saida"])
        print("metas atingidas (objetivas):", json.dumps(r["metas_atingidas"], ensure_ascii=False))
        for grupo, v in r["rendimento_filtro"].items():
            print(f"filtro determinístico {grupo}: {v['aprovadas']}/{v['n']} aprovadas")
        return 0
    if args.comando == "apurar-extend":
        print(json.dumps(apurar_extend(args.base, cfg), indent=2, ensure_ascii=False))
        return 0
    m = preparar_extend(cfg, args.saida)
    print(
        f"base pronta: {m['n_base']} pares ({m['n_match']} match, {m['n_nao_match']} nao_match), "
        f"seed {m['seed']}, checagem final 0"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
