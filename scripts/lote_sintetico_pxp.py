"""
lote_sintetico_pxp.py — Lote final de positivos sintéticos de TREINO produto × produto
======================================================================================

Módulo auxiliar fora da numeração 01–06 (ADR-0022, emenda de 2026-12-01). Reaproveita os
sobreviventes do piloto e prepara, avalia e consolida o lote final sem braço vencedor (B2′ =
`generate` revisto, B1′ = `extend` revisto). Os filtros desta camada são POSTERIORES ao resultado
do piloto e estão declarados como tais na emenda.

Só positivos, só treino. Validação, teste, amostra cega e TAIL nunca são gerados nem rotulados
(ADR-0004 e 0013); aqui eles só servem de lista de textos proibidos. Não chama modelo, não lê
chave, não importa `dharma-ai`: a chamada paga é do executor, fora do repositório, rodado pelo
autor no próprio terminal. As medidas, as regras de SKU e os filtros do piloto vêm de
`piloto_sintetico_pxp.py`, que não muda de comportamento.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

_RAIZ = Path(__file__).resolve().parents[1]
_DIR = Path(__file__).resolve().parent
_TOL = 1e-9
BRACOS_PILOTO = ("braco1", "braco2", "braco3")
# Fontes cujo lado A é a âncora real do treino (só o lado B é gerado).
FONTES_ANCORADAS = frozenset({"braco2", "b2p"})
PALAVRAS_ARTEFATO = frozenset({"categoria", "categorias"})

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


def _p() -> Any:  # medidas, regras de SKU e filtros do piloto
    return _carregar("piloto_sintetico_pxp.py")


BRACOS_LOTE = ("b2p", "b1p")
MODOS = {"b2p": "generate", "b1p": "extend"}
ARQUIVOS_LOTE = {"b2p": "b2p_lotes.json", "b1p": "b1p_rotacoes.json"}


# ════════════════════════════════════════════════════════════════════════════════════════════
# Filtros posteriores (emenda de 2026-12-01, item 3)
# ════════════════════════════════════════════════════════════════════════════════════════════
def lados_gerados(fonte: str) -> tuple[str, ...]:
    """Colunas escritas pelo gerador: só o lado B nas fontes ancoradas; os dois no `extend`."""
    return ("descricao_b",) if fonte in FONTES_ANCORADAS else ("descricao_a", "descricao_b")


def _sem_descarte(df: pd.DataFrame) -> pd.DataFrame:
    df = df.reset_index(drop=True).copy()
    if "descarte" not in df.columns:
        df["descarte"] = pd.Series([None] * len(df), dtype=object)
    else:
        df["descarte"] = df["descarte"].astype(object).where(df["descarte"].notna(), None)
    return df


def _marcar(df: pd.DataFrame, motivo: str, mascara: Iterable[bool]) -> pd.DataFrame:
    """Marca `motivo` nas linhas ainda vivas em que a máscara é verdadeira."""
    for i, marcar in zip(df.index, mascara, strict=True):
        if marcar and df.at[i, "descarte"] is None:
            df.at[i, "descarte"] = motivo
    return df


def tem_artefato(texto: object) -> bool:
    """Artefato de catálogo: `|` ou a palavra "categoria(s)" (caixa e acento não contam)."""
    if not isinstance(texto, str):
        return False
    return "|" in texto or any(t in PALAVRAS_ARTEFATO for t in _p().tokens(texto))


def marcar_artefato(df: pd.DataFrame) -> pd.DataFrame:
    """`descarte = artefato` se algum lado GERADO tem artefato de catálogo."""
    df = _sem_descarte(df)
    mascara = [
        any(tem_artefato(df.at[i, c]) for c in lados_gerados(str(df.at[i, "fonte"])))
        for i in df.index
    ]
    return _marcar(df, "artefato", mascara)


def _medidas(df: pd.DataFrame) -> pd.DataFrame:
    p = _p()
    for coluna, funcao in (("sim_tok", p.sim_tok), ("sim_car", p.sim_car)):
        calculada = [
            funcao(a, b) for a, b in zip(df["descricao_a"], df["descricao_b"], strict=True)
        ]
        if coluna in df.columns:
            df[coluna] = df[coluna].astype(float).where(df[coluna].notna(), pd.Series(calculada))
        else:
            df[coluna] = calculada
    return df


def cortes_posteriores(df: pd.DataFrame, cortes: Mapping[str, float]) -> pd.DataFrame:
    """`sim_tok` < `sim_tok_minimo` (extremo) e `sim_car` >= `sim_car_maximo` (quase trivial)."""
    df = _medidas(_sem_descarte(df))
    minimo, maximo = float(cortes["sim_tok_minimo"]), float(cortes["sim_car_maximo"])
    df = _marcar(df, "sim_tok_extremo", (df["sim_tok"] < minimo - _TOL).tolist())
    return _marcar(df, "quase_trivial", (df["sim_car"] >= maximo - _TOL).tolist())


def deduplicar_entre_fontes(
    df: pd.DataFrame, prioridade: Sequence[str], limiar: float
) -> pd.DataFrame:
    """Quase-duplicata entre fontes e lotes: par sem orientação com cosseno TF-IDF de tokens
    (o mesmo critério do filtro interno do piloto) >= `limiar` a um par já mantido. A ordem de
    exame segue `prioridade` (a fonte que vem antes fica com o par) e, dentro da fonte, a ordem das
    linhas. Linhas já descartadas não entram no exame e mantêm o motivo."""
    df = _sem_descarte(df)
    ordem_fonte = {f: k for k, f in enumerate(prioridade)}
    fora = sorted(set(df["fonte"].astype(str)) - set(ordem_fonte))
    if fora:
        raise ValueError(f"fontes fora da prioridade: {fora}")
    vivos = [i for i in df.index if df.at[i, "descarte"] is None]
    vivos.sort(key=lambda i: (ordem_fonte[str(df.at[i, "fonte"])], i))
    if len(vivos) < 2:
        return df
    p = _p()
    chaves = [p.texto_par(df.at[i, "descricao_a"], df.at[i, "descricao_b"]) for i in vivos]
    matriz = TfidfVectorizer(lowercase=False, token_pattern=r"\S+").fit_transform(chaves)
    mantidos: list[int] = []
    for pos, i in enumerate(vivos):
        if mantidos:
            cos = float((matriz[pos] @ matriz[mantidos].T).toarray().max())
            igual = any(chaves[pos] == chaves[m] for m in mantidos)
            if igual or cos >= float(limiar) - _TOL:
                df.at[i, "descarte"] = "duplicata_entre_fontes"
                continue
        mantidos.append(pos)
    return df


def contra_treino_real(df: pd.DataFrame, textos_treino: Iterable[object]) -> pd.DataFrame:
    """`descarte = igual_treino_real` se um lado GERADO, normalizado, é igual a um produto real do
    treino. A âncora (lado A das fontes ancoradas) é sempre real e não conta."""
    df = _sem_descarte(df)
    p = _p()
    reais = {p.normalizar(t) for t in textos_treino} - {""}
    mascara = [
        any(p.normalizar(df.at[i, c]) in reais for c in lados_gerados(str(df.at[i, "fonte"])))
        for i in df.index
    ]
    return _marcar(df, "igual_treino_real", mascara)


# ════════════════════════════════════════════════════════════════════════════════════════════
# Consolidação
# ════════════════════════════════════════════════════════════════════════════════════════════
ETAPAS_CONSOLIDACAO = (
    ("sem_duplicata", "duplicata_entre_fontes"),
    ("sem_artefato", "artefato"),
    ("sem_sim_tok_extremo", "sim_tok_extremo"),
    ("sem_quase_trivial", "quase_trivial"),
    ("sem_igual_treino_real", "igual_treino_real"),
)


def consolidar(
    df: pd.DataFrame, cfg: Mapping[str, Any], textos_treino: Iterable[object] | None = None
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Aplica, nesta ordem, deduplicação entre fontes, artefato, `sim_tok` extremo, quase trivial
    e (se `textos_treino` vier) texto gerado igual a produto real. Devolve todas as linhas com
    `descarte` e as contagens por etapa e por fonte."""
    marcado = deduplicar_entre_fontes(
        df, cfg["prioridade_fontes"], float(cfg["limiar_quase_duplicata"])
    )
    marcado = marcar_artefato(marcado)
    marcado = cortes_posteriores(marcado, cfg["cortes"])
    etapas = list(ETAPAS_CONSOLIDACAO[:4])
    if textos_treino is not None:
        marcado = contra_treino_real(marcado, textos_treino)
        etapas.append(ETAPAS_CONSOLIDACAO[4])
    vivos = len(marcado)
    contagem_etapas = {"sobreviventes": int(vivos)}
    for nome, motivo in etapas:
        vivos -= int((marcado["descarte"] == motivo).sum())
        contagem_etapas[nome] = int(vivos)
    por_fonte: dict[str, dict[str, int]] = {}
    for fonte, grupo in marcado.groupby("fonte", sort=True):
        linha = {"sobreviventes": int(len(grupo))}
        linha.update({motivo: int((grupo["descarte"] == motivo).sum()) for _, motivo in etapas})
        linha["final"] = int(grupo["descarte"].isna().sum())
        por_fonte[str(fonte)] = linha
    return marcado, {"etapas": contagem_etapas, "por_fonte": por_fonte}


def ler_sobreviventes_piloto(base_piloto: Path) -> pd.DataFrame:
    """Sobreviventes dos três braços do piloto (só `avaliacao/`), com `fonte` = braço."""
    aval = Path(base_piloto) / "avaliacao"
    partes = [
        pd.read_parquet(aval / f"sobreviventes_{b}.parquet").assign(fonte=b)
        for b in BRACOS_PILOTO
        if (aval / f"sobreviventes_{b}.parquet").exists()
    ]
    if not partes:
        raise FileNotFoundError(f"nenhum sobreviventes_braco*.parquet em {aval}")
    return pd.concat(partes, ignore_index=True)


def consolidar_piloto(
    base_piloto: Path, cfg: Mapping[str, Any], textos_treino: Iterable[object] | None = None
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Reaproveitamento do piloto (plano §1.2): 682 -> 662 -> 645 -> 635 -> 543 na base real."""
    marcado, contagens = consolidar(ler_sobreviventes_piloto(base_piloto), cfg, textos_treino)
    return marcado[marcado["descarte"].isna()].reset_index(drop=True), contagens


def filtrar_vazamento_global(
    df: pd.DataFrame, formas: Sequence[pd.DataFrame | None], limiar: float
) -> pd.DataFrame:
    """Vazamento sobre o conjunto consolidado INTEIRO (correção de 2026-12-01, aprovada pelo
    autor). O cosseno TF-IDF depende do conjunto em que o vetorizador é ajustado: um par que passa
    no filtro por braço pode cruzar o limiar quando todos os textos vivos entram juntos. Para cada
    forma de checagem (a do `gravar-treino` e a do `exportar` do 05), roda `checar_vazamento` com
    os textos vivos dos dois lados (com repetição, como as guardas fazem) e marca
    `vazamento_global` no par com qualquer lado achado; repete até nenhum par novo ser marcado."""
    df = _sem_descarte(df)
    g = _p()._g()
    while True:
        vivos = [i for i in df.index if df.at[i, "descarte"] is None]
        if not vivos:
            return df
        textos = [str(df.at[i, c]) for c in ("descricao_a", "descricao_b") for i in vivos]
        achados: set[str] = set()
        for proibidos in formas:
            if proibidos is not None and not proibidos.empty:
                achados |= set(g.checar_vazamento(textos, proibidos, float(limiar))["texto"])
        novos = [
            i
            for i in vivos
            if str(df.at[i, "descricao_a"]) in achados or str(df.at[i, "descricao_b"]) in achados
        ]
        if not novos:
            return df
        for i in novos:
            df.at[i, "descarte"] = "vazamento_global"


def proibidos_do_exportar(raiz: Path) -> pd.DataFrame:
    """Os textos que `verificar_sintetico_sem_quase_duplicata` do 05 usa: validação, teste (sem
    rótulo) e benchmark da TAIL, só `descricao_a` e `descricao_b`, lidos com as funções do 05."""
    ft = _p()._ft()
    raiz = Path(raiz)
    validacao = pd.read_parquet(raiz / ft.DADOS_PROCESSADOS / "validacao_pxp.parquet")
    teste = ft.ler_teste_sem_rotulo(raiz)
    tail = ft.ler_benchmark_tail(raiz / ft.DADOS_TAIL)
    partes = [
        pd.DataFrame({"texto": df[c].astype(str), "fonte": nome})
        for nome, df in (("validacao", validacao), ("teste", teste), ("tail", tail))
        for c in ("descricao_a", "descricao_b")
    ]
    return pd.concat(partes, ignore_index=True)


# ════════════════════════════════════════════════════════════════════════════════════════════
# Gates Q2 (teto de pares muito distantes) e teto de volume
# ════════════════════════════════════════════════════════════════════════════════════════════
def aplicar_teto_absurdo(
    df: pd.DataFrame, limiar: float, fracao_maxima: float, seed: int
) -> pd.DataFrame:
    """Q2: pares vivos com `sim_tok` < `limiar` ficam em no máximo `fracao_maxima` do conjunto
    final. O excesso é sorteado com a seed e marcado `teto_absurdo`."""
    df = _sem_descarte(df)
    vivos = [i for i in df.index if df.at[i, "descarte"] is None]
    absurdos = [i for i in vivos if float(df.at[i, "sim_tok"]) < float(limiar) - _TOL]
    resto = len(vivos) - len(absurdos)
    permitidos = int(math.floor(float(fracao_maxima) * resto / (1 - float(fracao_maxima)) + _TOL))
    if len(absurdos) <= permitidos:
        return df
    rng = np.random.default_rng(int(seed))
    manter = set(np.asarray(absurdos)[rng.choice(len(absurdos), size=permitidos, replace=False)])
    for i in absurdos:
        if i not in manter:
            df.at[i, "descarte"] = "teto_absurdo"
    return df


def aplicar_teto_volume(df: pd.DataFrame, maximo: int, prioridade: Sequence[str]) -> pd.DataFrame:
    """Teto de volume (ADR-0022): fica quem vem antes na prioridade das fontes e, dentro da fonte,
    na ordem das linhas; o resto é marcado `acima_do_volume`."""
    df = _sem_descarte(df)
    ordem = {f: k for k, f in enumerate(prioridade)}
    vivos = sorted(
        (i for i in df.index if df.at[i, "descarte"] is None),
        key=lambda i: (ordem.get(str(df.at[i, "fonte"]), len(ordem)), i),
    )
    for i in vivos[int(maximo) :]:
        df.at[i, "descarte"] = "acima_do_volume"
    return df


# ════════════════════════════════════════════════════════════════════════════════════════════
# Config do lote (pré-registro) — herda a config do piloto pelo sha
# ════════════════════════════════════════════════════════════════════════════════════════════
_OBRIGATORIAS_LOTE = (
    "seed", "herda", "piloto", "b2p", "b1p", "prioridade_fontes", "cortes", "teto_absurdo",
    "volume_maximo", "conferencia2", "monitoramento", "precos_inferidos_por_1m",
    "custo_central_por_util", "fator_recalculo", "falhas_seguidas_maximo", "orcamento",
)  # fmt: skip


def _sha256_arquivo(caminho: Path | str) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def _validar_diretivas(nome: str, secao: Mapping[str, Any], exige_neutra: bool) -> None:
    proporcao = secao["proporcao_faixas"]
    if abs(sum(proporcao.values()) - 1) > 1e-6:
        raise ValueError(f"config: {nome}.proporcao_faixas precisa somar 1")
    for f in proporcao:
        lista = secao["diretivas"].get(f) or []
        if not lista:
            raise ValueError(f"config: {nome} sem diretiva para a faixa {f}")
        if exige_neutra and not any(d["direcao"] == "neutra" for d in lista):
            raise ValueError(f"config: {nome} sem diretiva neutra na faixa {f} (âncoras expandir)")


def carregar_config_lote(caminho: Path | str, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Config do lote mesclada sobre a do piloto (cujo sha é conferido). Valida o desenho."""
    with open(caminho, encoding="utf-8") as f:
        lote = yaml.safe_load(f)
    if not isinstance(lote, dict):
        raise ValueError("config: o arquivo precisa ser um mapa")
    faltam = [k for k in _OBRIGATORIAS_LOTE if lote.get(k) is None]
    if faltam:
        raise ValueError(f"config: chaves ausentes {faltam}")
    herdada = Path(raiz) / lote["herda"]["config"]
    if _sha256_arquivo(herdada) != lote["herda"]["sha256"]:
        raise ValueError(f"config: sha256 de {lote['herda']['config']} difere do pré-registro")
    cfg: dict[str, Any] = {**_p().carregar_config(herdada), **lote}
    b2p, b1p = cfg["b2p"], cfg["b1p"]
    if b2p.get("strict_context") is not True:
        raise ValueError("config: b2p.strict_context precisa ser true")
    abreviar = float(b2p["fracao_abreviar"]) * int(b2p["documentos_por_lote"])
    if not 0 < float(b2p["fracao_abreviar"]) < 1 or abs(abreviar - round(abreviar)) > 1e-9:
        raise ValueError(
            "config: fracao_abreviar x documentos_por_lote precisa ser inteiro em (0, n)"
        )
    if int(b2p["exemplos_por_documento"]) < 1 or int(b1p["exemplos_por_rotacao"]) < 1:
        raise ValueError("config: exemplos por documento/rotação precisam ser >= 1")
    _validar_diretivas("b2p", b2p, exige_neutra=True)
    _validar_diretivas("b1p", b1p, exige_neutra=False)
    for f in b1p["proporcao_faixas"]:
        if f not in cfg["composicao_base"]:
            raise ValueError(f"config: composicao_base sem a faixa {f}")
    fontes = {*BRACOS_PILOTO, *BRACOS_LOTE}
    if set(cfg["prioridade_fontes"]) != fontes or len(cfg["prioridade_fontes"]) != len(fontes):
        raise ValueError(f"config: prioridade_fontes precisa listar {sorted(fontes)} uma vez")
    for b in BRACOS_LOTE:
        if not float(cfg[b]["teto_usd"]) > 0:
            raise ValueError(f"config: {b}.teto_usd precisa ser > 0")
    return cfg


def _base_piloto(cfg: Mapping[str, Any]) -> Path:
    return Path(str(cfg["piloto"]["base"])).expanduser()


def _conferir_entrada_piloto(cfg: Mapping[str, Any]) -> Path:
    """Confere o sha de cada arquivo da entrada do piloto listado no pré-registro."""
    entrada = _base_piloto(cfg) / "entrada"
    for nome, sha in cfg["piloto"]["sha256_entrada"].items():
        if not (entrada / nome).exists() or _sha256_arquivo(entrada / nome) != sha:
            raise ValueError(f"sha256 de {entrada / nome} difere do pré-registro do lote")
    return entrada


# ════════════════════════════════════════════════════════════════════════════════════════════
# preparar-lote (E/S, sem rede)
# ════════════════════════════════════════════════════════════════════════════════════════════
def _intercalar_por_lote(
    abreviar: pd.DataFrame, expandir: pd.DataFrame, n_abr: int, n_exp: int, lotes: int, seed: int
) -> pd.DataFrame:
    """Cada lote recebe `n_abr` âncoras "abreviar" e `n_exp` "expandir", embaralhadas com a seed."""
    o = _p()._o()
    partes = []
    for j in range(lotes):
        bloco = pd.concat(
            [
                abreviar.iloc[j * n_abr : (j + 1) * n_abr],
                expandir.iloc[j * n_exp : (j + 1) * n_exp],
            ],
            ignore_index=True,
        )
        rng = np.random.default_rng(o.seed_derivada(seed, "b2p", "ordem", j))
        partes.append(bloco.iloc[rng.permutation(len(bloco))])
    return pd.concat(partes, ignore_index=True)


def selecionar_ancoras_b2p(
    produtos: pd.DataFrame,
    excluir_ids: set[str],
    excluir_textos: set[str],
    proibidos: pd.DataFrame,
    cfg: Mapping[str, Any],
    vocab: Any,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Âncoras novas do B2′ por direção (com o critério e o pré-filtro de vazamento do piloto),
    intercaladas para cada lote ter a fração exata de "abreviar"."""
    p, o = _p(), _p()._o()
    b2p = cfg["b2p"]
    por_lote, lotes = int(b2p["documentos_por_lote"]), int(b2p["lotes"])
    n_abr = int(round(float(b2p["fracao_abreviar"]) * por_lote))
    n_exp = por_lote - n_abr
    seed = int(cfg["seed"])
    direcao = produtos["descricao"].map(lambda d: p.direcao_da_ancora(str(d)))
    escolhidas, contagem = {}, {}
    for nome, n in (("abreviar", n_abr * lotes), ("expandir", n_exp * lotes)):
        anc, cont = p.selecionar_ancoras(
            produtos[direcao == nome],
            excluir_ids,
            excluir_textos,
            proibidos,
            n,
            o.seed_derivada(seed, "b2p", nome),
            float(cfg["limiar_quase_duplicata"]),
            vocab,
        )
        if len(anc) < n:
            raise ValueError(f"b2p: só {len(anc)} âncoras '{nome}' para {n} pedidas")
        escolhidas[nome], contagem[nome] = anc, cont
    ordenadas = _intercalar_por_lote(
        escolhidas["abreviar"], escolhidas["expandir"], n_abr, n_exp, lotes, seed
    )
    return ordenadas, contagem


def preparar_lote(
    caminho_config: Path,
    base: Path,
    raiz: Path = _RAIZ,
    proibidos: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Entradas de B2′ e B1′ em `<base>/entrada`, com sementes, hold-out, limites e tipos copiados
    do piloto (sha conferido). Recusa saída no repositório e sobrescrita; vazamento aborta."""
    p = _p()
    g = p._g()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    destino = p._destino(base, raiz) / "entrada"
    if destino.exists() and any(destino.iterdir()):
        raise FileExistsError(f"{destino} já tem arquivos: não sobrescrevo")
    entrada_piloto = _conferir_entrada_piloto(cfg)
    limiar = float(cfg["limiar_quase_duplicata"])
    f = p._fontes(cfg, raiz)
    proibidos = p._carregar_proibidos(cfg, raiz) if proibidos is None else proibidos
    produtos = pd.read_parquet(f["produtos_treino"])
    vocab = p.Vocabulario.de_textos(produtos["descricao"], float(cfg["df_raro"]))
    tipos = json.loads((entrada_piloto / "tipos.json").read_text(encoding="utf-8"))
    template = p._ft().carregar_template(raiz / cfg["template"])
    sementes = pd.read_parquet(entrada_piloto / "sementes.parquet")
    holdout = pd.read_parquet(entrada_piloto / "holdout.parquet")
    conflitos = pd.read_parquet(entrada_piloto / "excluidos_conflito.parquet")
    anc_piloto = pd.read_parquet(entrada_piloto / "ancoras.parquet")
    pool = pd.concat([sementes, holdout, conflitos], ignore_index=True)
    excluir_ids = (
        set(pool["id_a"].astype(str))
        | set(pool["id_b"].astype(str))
        | set(anc_piloto["id_produto"].astype(str))
    )
    excluir_textos = {
        p.normalizar(t)
        for t in [*pool["descricao_a"], *pool["descricao_b"], *anc_piloto["descricao"]]
    }
    ancoras, cont_anc = selecionar_ancoras_b2p(
        produtos, excluir_ids, excluir_textos, proibidos, cfg, vocab
    )
    g.exigir_sem_vazamento(g.checar_vazamento(ancoras["descricao"].tolist(), proibidos, limiar))
    lotes = p.montar_lotes_generate(ancoras, sementes, cfg, vocab, "b2p")
    rotacoes = p.montar_rotacoes_extend(sementes, cfg, template, tipos, "b1p")
    textos_base = [t for r in rotacoes for t in r["textos_base"]]
    textos_docs = [t for x in lotes for d in x["documentos"] for t in d["textos_exemplo"]]
    g.exigir_sem_vazamento(g.checar_vazamento([*textos_base, *textos_docs], proibidos, limiar))

    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    for nome in ("sementes.parquet", "holdout.parquet", "limites.json", "tipos.json"):
        (destino / nome).write_bytes((entrada_piloto / nome).read_bytes())
    ancoras.to_parquet(destino / "ancoras_b2p.parquet", index=False)
    p._gravar_json(destino / "b2p_lotes.json", lotes)
    p._gravar_json(destino / "b1p_rotacoes.json", rotacoes)
    parametros = {
        "variaveis_ambiente": cfg["variaveis_ambiente"],
        "max_concurrent": cfg["max_concurrent"],
        "prompt_cache_options": cfg["prompt_cache_options"],
        "supports_temperature": cfg["supports_temperature"],
        "system_fixo": cfg["system_fixo"],
        "strict_context": cfg["b2p"]["strict_context"],
        "exemplos_por_documento": int(cfg["b2p"]["exemplos_por_documento"]),
        "tetos_usd": {b: float(cfg[b]["teto_usd"]) for b in BRACOS_LOTE},
        "arquivos": dict(ARQUIVOS_LOTE),
        "modos": dict(MODOS),
        "falhas_seguidas_maximo": int(cfg["falhas_seguidas_maximo"]),
        "letra_match": p._ft().rotulo_para_letra(template, "match"),
        "seed": int(cfg["seed"]),
    }
    p._gravar_json(destino / "parametros_execucao.json", parametros)
    arquivos = sorted(x.name for x in destino.iterdir() if x.is_file())
    direcoes = [p.direcao_da_ancora(str(d)) for d in ancoras["descricao"]]
    manifesto = {
        "adr": "ADR-0022, emenda de 2026-12-01 (lote final; só positivos de treino)",
        "data": datetime.date.today().isoformat(),
        "seed": int(cfg["seed"]),
        "contagens": {
            "ancoras_b2p": int(len(ancoras)),
            "ancoras_por_direcao": {k: direcoes.count(k) for k in ("abreviar", "expandir")},
            "selecao_ancoras": cont_anc,
            "lotes_b2p": len(lotes),
            "documentos_b2p": sum(len(x["documentos"]) for x in lotes),
            "rotacoes_b1p": len(rotacoes),
            "exemplos_b1p": sum(int(r["n_unidades"]) for r in rotacoes),
            "sementes": int(len(sementes)),
            "holdout": int(len(holdout)),
        },
        "sha256": {
            **{n: g.sha256_arquivo(destino / n) for n in arquivos},
            "config_arquivo": g.sha256_arquivo(caminho_config),
            "config_piloto": cfg["herda"]["sha256"],
            "template": template["sha256"],
            **{k: g.sha256_arquivo(v) for k, v in f.items() if v.is_file()},
        },
        "commit": g._commit_git(raiz),
        "checagem_final": 0,
    }
    p._gravar_json(destino / "manifesto.json", manifesto)
    return manifesto


# ════════════════════════════════════════════════════════════════════════════════════════════
# avaliar-lote (E/S, sem rede)
# ════════════════════════════════════════════════════════════════════════════════════════════
def _fracao_unidade(df: pd.DataFrame) -> float | None:
    if df.empty:
        return None
    return float(np.mean(["unidade" in list(c) for c in df["classes"]]))


def avaliar_lote(
    caminho_config: Path,
    base: Path,
    braco: str,
    raiz: Path = _RAIZ,
    proibidos: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Filtros do piloto + posteriores (artefato, cortes, igual a produto real), métricas de
    monitoramento e custo por par útil contra o central do plano. Grava em `<base>/avaliacao`."""
    if braco not in BRACOS_LOTE:
        raise ValueError(f"braço desconhecido: {braco!r} (use {BRACOS_LOTE})")
    p = _p()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    destino = p._destino(base, raiz)
    entrada, dir_braco = destino / "entrada", destino / braco
    template = p._ft().carregar_template(raiz / cfg["template"])
    produtos = pd.read_parquet(p._fontes(cfg, raiz)["produtos_treino"])
    vocab = p.Vocabulario.de_textos(produtos["descricao"], float(cfg["df_raro"]))
    tipos = json.loads((entrada / "tipos.json").read_text(encoding="utf-8"))
    limites = json.loads((entrada / "limites.json").read_text(encoding="utf-8"))
    sementes = pd.read_parquet(entrada / "sementes.parquet")
    textos_sementes = [*sementes["descricao_a"], *sementes["descricao_b"]]
    unidades = json.loads((entrada / ARQUIVOS_LOTE[braco]).read_text(encoding="utf-8"))
    feitas = [u for u in unidades if (dir_braco / f"saida_{u['id']}.json").exists()]
    if MODOS[braco] == "generate":
        brutos, info = p.pares_brutos_generate(unidades, dir_braco, braco)
        n_pedidos = sum(len(u["documentos"]) for u in feitas) * int(
            cfg[braco]["exemplos_por_documento"]
        )
    else:
        brutos, info = p.pares_brutos_extend(
            unidades, dir_braco, template, str(cfg["system_fixo"]), braco
        )
        n_pedidos = sum(int(u["n_unidades"]) for u in feitas)
    if brutos.empty:
        raise ValueError(f"{braco}: nenhuma saída encontrada em {dir_braco}")
    proibidos = p._carregar_proibidos(cfg, raiz) if proibidos is None else proibidos
    ctx = p.ContextoFiltro(
        vocab,
        cfg["lexico_variante"],
        proibidos,
        textos_sementes,
        float(cfg["limiar_quase_duplicata"]),
    )
    filtrado = p.aplicar_filtros(brutos, ctx)
    p.exigir_sem_vazamento_final(filtrado[filtrado["descarte"].isna()], ctx)
    filtrado = pd.concat(
        [
            p.anotar_metricas(filtrado[filtrado["descarte"].isna()], cfg, vocab, tipos),
            filtrado[filtrado["descarte"].notna()],
        ],
        ignore_index=True,
    )
    custo = p.custo_do_braco(dir_braco)
    metricas = p.metricas_braco(filtrado, cfg, limites, custo, n_pedidos)
    sobr = filtrado[filtrado["descarte"].isna()].drop(columns="descarte").assign(fonte=braco)
    post = cortes_posteriores(marcar_artefato(sobr), cfg["cortes"])
    post = contra_treino_real(post, produtos["descricao"])
    uteis = post[post["descarte"].isna()].reset_index(drop=True)
    n_uteis = int(len(uteis))
    c_central = float(cfg["custo_central_por_util"][braco])
    custo_util = (custo / n_uteis) if (custo is not None and n_uteis) else None
    razao = (custo_util / c_central) if custo_util is not None else None
    relatorio = {
        "braco": braco,
        "n_pedidos": metricas["n_pedidos"],
        "n_brutos": metricas["n_brutos"],
        "descartes": metricas["descartes"],
        "sobreviventes_filtros_piloto": metricas["sobreviventes"],
        "posteriores": {
            m: int((post["descarte"] == m).sum())
            for m in ("artefato", "sim_tok_extremo", "quase_trivial", "igual_treino_real")
        },
        "uteis": n_uteis,
        "custo_usd": custo,
        "custo_por_util": custo_util,
        "c_central": c_central,
        "razao_c": razao,
        "recalcular": bool(razao is not None and razao > float(cfg["fator_recalculo"]) + _TOL),
        "monitoramento": {
            **{
                k: metricas.get(k)
                for k in (
                    "quase_duplicata",
                    "trivial",
                    "sku_descarte",
                    "copia",
                    "formato_valido",
                    "sim_tok",
                    "sim_car",
                    "faixas",
                    "absurdo",
                    "mais_raro",
                    "tipos_distintos",
                    "marcas_distintas",
                )
            },  # fmt: skip
            "gates_do_piloto": metricas["gates"],
            "fracao_unidade_uteis": _fracao_unidade(uteis),
            "fracao_unidade_alvo_maxima": cfg["monitoramento"]["fracao_unidade_alvo_maxima"],
            "unidades_executadas": len(feitas),
        },
        "info_leitura": info,
        "data": datetime.date.today().isoformat(),
    }
    saida = destino / "avaliacao"
    saida.mkdir(parents=True, exist_ok=True, mode=0o700)
    colunas = [
        "item", "unidade", "braco", "fonte", "id_ancora", "descricao_a", "descricao_b",
        "und_val_ancora", "und_med_ancora", "faixa_alvo", "sim_tok", "sim_car", "faixa",
        "classes", "mais_raro", "tipo", "marca_proxy", "novidade",
    ]  # fmt: skip
    uteis[[c for c in colunas if c in uteis.columns]].to_parquet(
        saida / f"uteis_{braco}.parquet", index=False
    )
    descartes = pd.concat(
        [
            filtrado[filtrado["descarte"].notna()][
                ["item", "descricao_a", "descricao_b", "descarte"]
            ],
            post[post["descarte"].notna()][["item", "descricao_a", "descricao_b", "descarte"]],
        ],
        ignore_index=True,
    )
    descartes.to_parquet(saida / f"descartes_{braco}.parquet", index=False)
    p._gravar_json(saida / f"relatorio_{braco}.json", relatorio)
    return relatorio


# ════════════════════════════════════════════════════════════════════════════════════════════
# consolidar (E/S, sem rede)
# ════════════════════════════════════════════════════════════════════════════════════════════
def consolidar_arquivos(
    caminho_config: Path,
    base: Path,
    raiz: Path = _RAIZ,
    final: bool = False,
    proibidos: pd.DataFrame | None = None,
    proibidos_exportar: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Sem `final`: reaproveitamento do piloto. Com `final`: piloto + úteis de B2′ e B1′, com
    deduplicação entre fontes, filtros posteriores, Q2 e teto de volume. Grava em
    `<base>/consolidado` (derivado e determinístico: pode ser refeito)."""
    p = _p()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    destino = p._destino(base, raiz)
    df = ler_sobreviventes_piloto(_base_piloto(cfg))
    if final:
        partes = [df]
        for b in BRACOS_LOTE:
            arq = destino / "avaliacao" / f"uteis_{b}.parquet"
            if not arq.exists():
                raise FileNotFoundError(f"{arq} não existe: rode `avaliar-lote --braco {b}`")
            partes.append(pd.read_parquet(arq).assign(fonte=b))
        df = pd.concat(partes, ignore_index=True)
    produtos = pd.read_parquet(p._fontes(cfg, raiz)["produtos_treino"])
    marcado, contagens = consolidar(df, cfg, produtos["descricao"])
    if final:
        formas = [
            p._carregar_proibidos(cfg, raiz) if proibidos is None else proibidos,
            proibidos_do_exportar(raiz) if proibidos_exportar is None else proibidos_exportar,
        ]
        marcado = filtrar_vazamento_global(marcado, formas, float(cfg["limiar_quase_duplicata"]))
        contagens["etapas"]["sem_vazamento_global"] = int(marcado["descarte"].isna().sum())
        teto = cfg["teto_absurdo"]
        o = p._o()
        marcado = aplicar_teto_absurdo(
            marcado,
            float(teto["sim_tok"]),
            float(teto["fracao_maxima"]),
            o.seed_derivada(int(cfg["seed"]), "teto_absurdo"),
        )
        contagens["etapas"]["sem_teto_absurdo"] = int(marcado["descarte"].isna().sum())
        marcado = aplicar_teto_volume(marcado, int(cfg["volume_maximo"]), cfg["prioridade_fontes"])
        contagens["etapas"]["sem_acima_do_volume"] = int(marcado["descarte"].isna().sum())
        for fonte, linha in contagens["por_fonte"].items():
            grupo = marcado[marcado["fonte"] == fonte]
            linha["vazamento_global"] = int((grupo["descarte"] == "vazamento_global").sum())
            linha["teto_absurdo"] = int((grupo["descarte"] == "teto_absurdo").sum())
            linha["acima_do_volume"] = int((grupo["descarte"] == "acima_do_volume").sum())
            linha["final"] = int(grupo["descarte"].isna().sum())
    vivos = marcado[marcado["descarte"].isna()]
    contagens.update(
        {
            "final": int(len(vivos)),
            "faixas": {k: int(v) for k, v in vivos["faixa"].value_counts().sort_index().items()}
            if "faixa" in vivos
            else {},
            "fracao_abaixo_0_20": float((vivos["sim_tok"] < 0.20).mean()) if len(vivos) else None,
            "mediana_sim_tok": float(vivos["sim_tok"].median()) if len(vivos) else None,
            "mediana_sim_car": float(vivos["sim_car"].median()) if len(vivos) else None,
            "data": datetime.date.today().isoformat(),
        }
    )
    saida = destino / "consolidado"
    saida.mkdir(parents=True, exist_ok=True, mode=0o700)
    nome = "final" if final else "piloto"
    colunas = [c for c in marcado.columns if c not in ("textos_exemplo",)]
    marcado[colunas].to_parquet(saida / f"consolidado_{nome}.parquet", index=False)
    p._gravar_json(saida / f"relatorio_consolidacao_{nome}.json", contagens)
    return contagens


# ════════════════════════════════════════════════════════════════════════════════════════════
# 2ª conferência cega (P6, gate Q3)
# ════════════════════════════════════════════════════════════════════════════════════════════
def montar_planilha_conferencia2(
    final: pd.DataFrame,
    holdout: pd.DataFrame,
    cfg: Mapping[str, Any],
    excluir_controles: Iterable[str] = (),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Planilha cega de 40 itens (sem fonte; lados trocados ao acaso) e chave separada.

    Cotas por fonte de `conferencia2.por_fonte`; pelo menos `minimo_abaixo_de_0_20` gerados com
    `sim_tok` < 0,20, sorteados em rodízio entre as fontes; controles reais do hold-out (sem a
    faixa D e sem os já usados na 1ª conferência)."""
    p = _p()
    o = p._o()
    conf = cfg["conferencia2"]
    seed = int(cfg["seed"])
    vivos = _medidas(_sem_descarte(final))
    vivos = vivos[vivos["descarte"].isna()].sort_values("item").reset_index(drop=True)
    cotas = {str(f): int(n) for f, n in conf["por_fonte"].items()}
    filas_abs: dict[str, list[int]] = {}
    filas_ok: dict[str, list[int]] = {}
    for fonte, n in cotas.items():
        grupo = vivos[vivos["fonte"] == fonte]
        if len(grupo) < n:
            raise ValueError(f"fonte {fonte}: só {len(grupo)} itens para a cota de {n}")
        rng = np.random.default_rng(o.seed_derivada(seed, "conf2", fonte))
        idx = [int(i) for i in grupo.index[rng.permutation(len(grupo))]]
        filas_abs[fonte] = [i for i in idx if vivos.at[i, "sim_tok"] < 0.20 - _TOL]
        filas_ok[fonte] = [i for i in idx if vivos.at[i, "sim_tok"] >= 0.20 - _TOL]
    escolhidos: dict[str, list[int]] = {f: [] for f in cotas}
    minimo = int(conf["minimo_abaixo_de_0_20"])
    n_abs = 0
    while n_abs < minimo:
        avancou = False
        for fonte in cotas:
            if n_abs >= minimo:
                break
            if filas_abs[fonte] and len(escolhidos[fonte]) < cotas[fonte]:
                escolhidos[fonte].append(filas_abs[fonte].pop(0))
                n_abs += 1
                avancou = True
        if not avancou:
            raise ValueError(f"só {n_abs} itens com sim_tok < 0,20 para o mínimo de {minimo}")
    for fonte, n in cotas.items():
        resto = filas_ok[fonte] + filas_abs[fonte]
        escolhidos[fonte].extend(resto[: n - len(escolhidos[fonte])])
    linhas: list[dict[str, Any]] = [
        {
            "a": vivos.at[i, "descricao_a"],
            "b": vivos.at[i, "descricao_b"],
            "fonte": fonte,
            "id": vivos.at[i, "item"],
            "sim_tok": float(vivos.at[i, "sim_tok"]),
        }
        for fonte, idx in escolhidos.items()
        for i in idx
    ]
    excluir = {str(x) for x in excluir_controles}
    nd = holdout[(holdout["faixa"] != "D") & ~holdout["id_par"].astype(str).isin(excluir)]
    nd = nd.sort_values("id_par").reset_index(drop=True)
    n_ctrl = int(conf["controles"])
    if len(nd) < n_ctrl:
        raise ValueError(f"hold-out com só {len(nd)} controles disponíveis para {n_ctrl}")
    rng_c = np.random.default_rng(o.seed_derivada(seed, "conf2", "controle"))
    for _, c in nd.iloc[np.sort(rng_c.choice(len(nd), size=n_ctrl, replace=False))].iterrows():
        linhas.append(
            {
                "a": c["descricao_a"],
                "b": c["descricao_b"],
                "fonte": "controle",
                "id": c["id_par"],
                "sim_tok": p.sim_tok(c["descricao_a"], c["descricao_b"]),
            }
        )
    rng = np.random.default_rng(o.seed_derivada(seed, "conf2", "ordem"))
    planilha, chave = [], []
    for item, k in enumerate(rng.permutation(len(linhas)), start=1):
        linha = linhas[int(k)]
        a, b = (linha["b"], linha["a"]) if rng.random() < 0.5 else (linha["a"], linha["b"])
        planilha.append(
            {"item": item, "produto_1": a, "produto_2": b, "mesmo_sku": "", "plausivel": "",
             "observacao": ""}
        )  # fmt: skip
        chave.append(
            {"item": item, "fonte": linha["fonte"], "id": linha["id"], "sim_tok": linha["sim_tok"]}
        )
    return pd.DataFrame(planilha, columns=p.COLUNAS_PLANILHA), pd.DataFrame(chave)


def decidir_q3(
    planilha: pd.DataFrame, chave: pd.DataFrame, cfg: Mapping[str, Any]
) -> dict[str, Any]:
    """Regra Q3 pré-registrada: sessão inválida com menos de `controles_s_minimo` controles certos;
    incompleta com item gerado em branco; reprovado com `mesmo_sku = n` acima de
    `mesmo_sku_n_maximo` ou `plausivel = n` acima de `plausivel_n_maximo` nos gerados; a fonte
    com `fonte_mesmo_sku_n_exclusao` ou mais `n` em `mesmo_sku` sai inteira do conjunto final."""
    p = _p()
    conf = cfg["conferencia2"]
    apuracao = p.apurar_conferencia(planilha, chave)
    fontes = sorted(str(f) for f in chave["fonte"].unique() if f != "controle")
    por_fonte = {f: apuracao[f] for f in fontes if f in apuracao}
    total_n = sum(int(v["mesmo_sku_n"]) for v in por_fonte.values())
    plaus_n = sum(int(v["plausivel_n"]) for v in por_fonte.values())
    n_gerados = sum(int(v["n"]) for v in por_fonte.values())
    excluidas = sorted(
        f
        for f, v in por_fonte.items()
        if int(v["mesmo_sku_n"]) >= int(conf["fonte_mesmo_sku_n_exclusao"])
    )
    if int(apuracao["controles_s"]) < int(conf["controles_s_minimo"]):
        status = "sessao_invalida"
    elif any(int(v["conferidos"]) < int(v["n"]) for v in por_fonte.values()):
        status = "incompleta"
    elif total_n > int(conf["mesmo_sku_n_maximo"]) or plaus_n > int(conf["plausivel_n_maximo"]):
        status = "reprovado"
    else:
        status = "aprovado"
    return {
        "status": status,
        "fontes_excluidas": excluidas,
        "mesmo_sku_n": int(total_n),
        "plausivel_n": int(plaus_n),
        "n_gerados": int(n_gerados),
        "ic_wilson_erro_sku": list(p.wilson(total_n, n_gerados)),
        "controles_s": int(apuracao["controles_s"]),
        "controles_n": int(apuracao["controles_n"]),
        "por_fonte": por_fonte,
        "data": datetime.date.today().isoformat(),
    }


def gerar_planilha2(caminho_config: Path, base: Path, raiz: Path = _RAIZ) -> Path:
    """Planilha cega e chave da 2ª conferência em `<base>/conferencia2` (não sobrescreve)."""
    p = _p()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    destino = p._destino(base, raiz)
    conf = destino / "conferencia2"
    if (conf / "planilha_conferencia2.csv").exists():
        raise FileExistsError("planilha_conferencia2.csv já existe: não sobrescrevo")
    final = pd.read_parquet(destino / "consolidado" / "consolidado_final.parquet")
    holdout = pd.read_parquet(destino / "entrada" / "holdout.parquet")
    chave1 = _base_piloto(cfg) / "conferencia" / "chave_conferencia.csv"
    excluir: list[str] = []
    if chave1.exists():
        c1 = pd.read_csv(chave1, sep=";", dtype=str, keep_default_na=False)
        excluir = c1.loc[c1["fonte"] == "controle", "id"].tolist()
    planilha, chave = montar_planilha_conferencia2(final, holdout, cfg, excluir)
    conf.mkdir(parents=True, exist_ok=True, mode=0o700)
    planilha.to_csv(conf / "planilha_conferencia2.csv", sep=";", index=False)
    chave.to_csv(conf / "chave_conferencia2.csv", sep=";", index=False)
    return conf / "planilha_conferencia2.csv"


def apurar2_arquivos(caminho_config: Path, base: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Lê a planilha preenchida, aplica Q3 e grava `apuracao2.json` e `decisao_q3.json`."""
    p = _p()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    conf = p._destino(base, raiz) / "conferencia2"
    planilha = pd.read_csv(
        conf / "planilha_conferencia2.csv", sep=";", dtype=str, keep_default_na=False
    )
    planilha["item"] = planilha["item"].astype(int)
    chave = pd.read_csv(
        conf / "chave_conferencia2.csv", sep=";", dtype={"item": int}, keep_default_na=False
    )
    decisao = decidir_q3(planilha, chave, cfg)
    p._gravar_json(conf / "decisao_q3.json", decisao)
    return decisao


# ════════════════════════════════════════════════════════════════════════════════════════════
# Gravação do treino sintético (P5): contrato do treino, ids estáveis, asserts finais
# ════════════════════════════════════════════════════════════════════════════════════════════
COLUNAS_TREINO = [
    "id_par", "id_a", "descricao_a", "und_val_a", "und_med_a", "id_b", "descricao_b",
    "und_val_b", "und_med_b", "tipo_par", "origem", "rotulo",
]  # fmt: skip
ORIGEM = "sintetico_gerador"
PREFIXO_ID = "sint_ger_"
_MED_BASE = {"massa": "G", "volume": "ML"}


def _sha12(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def id_sintetico(texto: object) -> str:
    """`sint_ger_<sha12>` do texto normalizado (o mesmo texto dá sempre o mesmo id)."""
    return PREFIXO_ID + _sha12(_p().normalizar(texto))


def _und_do_texto(texto: object) -> tuple[float, str | None]:
    """Tamanho único do texto em unidade-base (G ou ML); sem tamanho ou com mais de um, NaN."""
    tams = _p().tamanhos(texto)
    if len(tams) != 1:
        return (math.nan, None)
    valor, dimensao = next(iter(tams))
    return (float(valor), _MED_BASE.get(str(dimensao)))


def _ab_trocado(seed: int, chave: str) -> bool:
    """Ordem A/B sorteada por par, estável pela seed e independente da ordem das linhas."""
    return bool(_p()._o().seed_derivada(seed, "ordem_ab", chave) % 2)


def montar_treino_sintetico(
    df: pd.DataFrame,
    cfg: Mapping[str, Any],
    produtos_treino: pd.DataFrame,
    proibidos: pd.DataFrame,
    fontes_excluidas: Iterable[str] = (),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Treino sintético (contrato de `treino_pxp.parquet`) e linhagem (fonte, unidade, item).

    Só linhas sem `descarte` e fora de `fontes_excluidas` (Q3). Nas fontes ancoradas o lado real
    mantém o id ALTA e o `und_*` da âncora, que o lado gerado herda; no `extend` os dois lados são
    `sint_ger_` e o `und_*` sai do texto. Asserts finais: vazamento residual 0 (aborta),
    tamanho preservado, `id_par` único, teto de volume e teto da fração com `sim_tok` < 0,20."""
    p = _p()
    excluidas = set(fontes_excluidas)
    base = _sem_descarte(df)
    base = base[base["descarte"].isna() & ~base["fonte"].astype(str).isin(excluidas)]
    base = _medidas(base.reset_index(drop=True))
    g = p._g()
    textos = [str(x) for c in ("descricao_a", "descricao_b") for x in base[c]]
    if textos:  # Q1 primeiro: vazamento residual aborta antes de qualquer outra checagem
        g.exigir_sem_vazamento(
            g.checar_vazamento(textos, proibidos, float(cfg["limiar_quase_duplicata"]))
        )
    und = produtos_treino.assign(id_produto=produtos_treino["id_produto"].astype(str)).set_index(
        "id_produto"
    )[["und_val", "und_med"]]
    seed = int(cfg["seed"])
    linhas, linhagem = [], []
    for _, r in base.iterrows():
        fonte, a, b = str(r["fonte"]), str(r["descricao_a"]), str(r["descricao_b"])
        if fonte in FONTES_ANCORADAS:
            id_anc = str(r["id_ancora"])
            if id_anc not in und.index:
                raise ValueError(f"âncora {id_anc} ({r['item']}) fora dos produtos do treino")
            uv, um = und.at[id_anc, "und_val"], und.at[id_anc, "und_med"]
            uv = math.nan if pd.isna(uv) else float(uv)
            um = None if pd.isna(um) else str(um)
            if not p.tamanho_ok_ancora(b, a, uv, um):
                raise ValueError(f"tamanho do lado gerado difere da âncora em {r['item']}")
            lado_a = (id_anc, a, uv, um)
            lado_b = (id_sintetico(b), b, uv, um)
        else:
            if not p.tamanho_ok(a, b):
                raise ValueError(f"tamanho difere entre os lados em {r['item']}")
            lado_a = (id_sintetico(a), a, *_und_do_texto(a))
            lado_b = (id_sintetico(b), b, *_und_do_texto(b))
        chave = p.texto_par(a, b)
        id_par = PREFIXO_ID + _sha12(chave)
        if _ab_trocado(seed, chave):
            lado_a, lado_b = lado_b, lado_a
        linhas.append(
            {
                "id_par": id_par,
                "id_a": lado_a[0],
                "descricao_a": lado_a[1],
                "und_val_a": lado_a[2],
                "und_med_a": lado_a[3],
                "id_b": lado_b[0],
                "descricao_b": lado_b[1],
                "und_val_b": lado_b[2],
                "und_med_b": lado_b[3],
                "tipo_par": "produto_produto",
                "origem": ORIGEM,
                "rotulo": "match",
            }
        )
        linhagem.append(
            {
                "id_par": id_par,
                "fonte": fonte,
                "unidade": r.get("unidade"),
                "item": r["item"],
                "faixa": r.get("faixa"),
                "sim_tok": float(r["sim_tok"]),
                "sim_car": float(r["sim_car"]),
            }
        )
    treino = pd.DataFrame(linhas, columns=COLUNAS_TREINO)
    treino["und_val_a"] = treino["und_val_a"].astype(float)
    treino["und_val_b"] = treino["und_val_b"].astype(float)
    lin = pd.DataFrame(linhagem)
    if not treino["id_par"].is_unique:
        raise ValueError(
            "id_par repetido no treino sintético (par duplicado escapou da deduplicação)"
        )
    if len(treino) > int(cfg["volume_maximo"]):
        raise ValueError(f"volume {len(treino)} acima do teto de {cfg['volume_maximo']}")
    teto = cfg["teto_absurdo"]
    if (
        len(lin)
        and (lin["sim_tok"] < float(teto["sim_tok"])).mean() > float(teto["fracao_maxima"]) + _TOL
    ):
        raise ValueError("fração de pares com sim_tok < 0,20 acima do teto (Q2)")
    return treino, lin


def gravar_treino_arquivos(
    caminho_config: Path,
    base: Path,
    raiz: Path = _RAIZ,
    proibidos: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Grava `dados/processados/treino_sintetico_pxp.parquet` (+ manifesto e linhagem, ignorados
    pelo git) e uma cópia fora do repositório em `<base>/treino`. Exige a decisão Q3 aprovada da
    2ª conferência e recusa sobrescrever."""
    p = _p()
    raiz = Path(raiz).resolve()
    cfg = carregar_config_lote(caminho_config, raiz)
    destino = p._destino(base, raiz)
    arq_q3 = destino / "conferencia2" / "decisao_q3.json"
    if not arq_q3.exists():
        raise FileNotFoundError(f"{arq_q3} não existe: rode `apurar2` antes de gravar")
    q3 = json.loads(arq_q3.read_text(encoding="utf-8"))
    if q3.get("status") != "aprovado":
        raise ValueError(f"Q3 não aprovado ({q3.get('status')!r}): nada é gravado")
    alvo = raiz / "dados" / "processados" / "treino_sintetico_pxp.parquet"
    copia = destino / "treino"
    if alvo.exists() or (copia / alvo.name).exists():
        raise FileExistsError(f"{alvo.name} já existe: não sobrescrevo")
    final = pd.read_parquet(destino / "consolidado" / "consolidado_final.parquet")
    final["descarte"] = final["descarte"].astype(object).where(final["descarte"].notna(), None)
    produtos = pd.read_parquet(p._fontes(cfg, raiz)["produtos_treino"])
    proibidos = p._carregar_proibidos(cfg, raiz) if proibidos is None else proibidos
    treino, linhagem = montar_treino_sintetico(
        final, cfg, produtos, proibidos, q3.get("fontes_excluidas", [])
    )
    copia.mkdir(parents=True, exist_ok=True, mode=0o700)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    treino.to_parquet(alvo, index=False)
    treino.to_parquet(copia / alvo.name, index=False)
    linhagem.to_csv(alvo.with_name("treino_sintetico_pxp_linhagem.csv"), sep=";", index=False)
    linhagem.to_csv(copia / "treino_sintetico_pxp_linhagem.csv", sep=";", index=False)
    g = p._g()
    manifesto = {
        "adr": "ADR-0022, emenda de 2026-12-01",
        "data": datetime.date.today().isoformat(),
        "n_pares": int(len(treino)),
        "por_fonte": {k: int(v) for k, v in linhagem["fonte"].value_counts().sort_index().items()},
        "fontes_excluidas_q3": list(q3.get("fontes_excluidas", [])),
        "fracao_abaixo_0_20": float((linhagem["sim_tok"] < 0.20).mean()) if len(linhagem) else 0.0,
        "sha256": {
            "treino_sintetico_pxp.parquet": g.sha256_arquivo(alvo),
            "treino_sintetico_pxp_linhagem.csv": g.sha256_arquivo(
                alvo.with_name("treino_sintetico_pxp_linhagem.csv")
            ),
            "config_lote": g.sha256_arquivo(caminho_config),
            "consolidado_final.parquet": g.sha256_arquivo(
                destino / "consolidado" / "consolidado_final.parquet"
            ),
            "decisao_q3.json": g.sha256_arquivo(arq_q3),
        },
        "checagem_final_vazamento": 0,
    }
    p._gravar_json(alvo.with_name("treino_sintetico_pxp_manifesto.json"), manifesto)
    p._gravar_json(copia / "treino_sintetico_pxp_manifesto.json", manifesto)
    return manifesto


# ════════════════════════════════════════════════════════════════════════════════════════════
# CLI
# ════════════════════════════════════════════════════════════════════════════════════════════
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "subcomando",
        choices=[
            "consolidar", "preparar-lote", "avaliar-lote", "planilha2", "apurar2", "gravar-treino",
        ],
    )  # fmt: skip
    ap.add_argument("--base", required=True, type=Path, help="pasta do lote, FORA do repositório")
    ap.add_argument(
        "--config", type=Path, default=_RAIZ / "configs" / "lote_final_sintetico_pxp.yaml"
    )
    ap.add_argument("--braco", choices=BRACOS_LOTE)
    ap.add_argument("--final", action="store_true", help="consolidar: piloto + B2′ + B1′")
    a = ap.parse_args(argv)
    resultado: Any
    if a.subcomando == "consolidar":
        resultado = consolidar_arquivos(a.config, a.base, final=a.final)
    elif a.subcomando == "preparar-lote":
        resultado = preparar_lote(a.config, a.base)
    elif a.subcomando == "planilha2":
        resultado = str(gerar_planilha2(a.config, a.base))
    elif a.subcomando == "apurar2":
        resultado = apurar2_arquivos(a.config, a.base)
    elif a.subcomando == "gravar-treino":
        resultado = gravar_treino_arquivos(a.config, a.base)
    else:
        if not a.braco:
            ap.error("avaliar-lote exige --braco")
        resultado = avaliar_lote(a.config, a.base, a.braco)
    print(json.dumps(resultado, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
