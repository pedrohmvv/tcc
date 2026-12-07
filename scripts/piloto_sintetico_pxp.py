"""
piloto_sintetico_pxp.py — Piloto de positivos sintéticos de TREINO produto × produto (ADR-0022)
================================================================================================

Módulo auxiliar fora da numeração 01–06. Compara três caminhos do Dataset Generator para gerar
POSITIVOS de treino do adaptador produto × produto: (1) `extend`, (2) `generate` ancorado em
produtos reais do treino e (3) híbrido (`extend` com base de sementes + saída filtrada do braço 2).

Só positivos, só treino. Validação, teste, amostra cega e TAIL nunca são gerados nem rotulados
(ADR-0004); aqui eles só servem de lista de textos proibidos (vazamento). Não chama modelo, não lê
chave, não importa `dharma-ai`: a chamada paga é do executor, fora do repositório, rodado pelo
autor no próprio terminal.

Subcomandos (todos gravam FORA do repositório, em `--base`):
  preparar         pool da B2 consolidada, hold-out, sementes, entradas dos braços 1 e 2, limites
  preparar-braco3  base do híbrido a partir dos sobreviventes do braço 2
  avaliar          filtros determinísticos, métricas e gates de um braço (sem LLM e sem juiz)
  planilha         conferência cega (40 itens, 2 sessões de 20)
  apurar           conta a conferência do autor
  decidir          aplica a regra de decisão pré-registrada

Uso: `uv run python scripts/piloto_sintetico_pxp.py preparar --base ~/tcc-generator-teste/piloto`
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from rapidfuzz.distance import OSA
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

_RAIZ = Path(__file__).resolve().parents[1]
_DIR = Path(__file__).resolve().parent
_TOL = 1e-9
FAIXAS = ("A", "B", "C")
BRACOS = ("braco1", "braco2", "braco3")
# Braços cujo lado A é a âncora real do treino (só o lado B é gerado). `b2p` é o B2′ do lote final.
BRACOS_ANCORADOS = frozenset({"braco2", "b2p"})
CAMPOS_POSITIVO = ("positivo", "descricao", "nova_descricao", "variacao")
CLASSES = (
    "abreviacao",
    "descritivas",
    "digitacao",
    "ordem",
    "so_caixa_acento",
    "substituicao",
    "unidade",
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


def _g() -> Any:  # checagem de vazamento, sha, saída fora do repositório (teste de fluxo)
    return _carregar("teste_fluxo_generator.py")


def _e() -> Any:  # leitura dos exemplos do extend no formato do template
    return _carregar("teste_fluxo_extend.py")


def _ft() -> Any:  # template e formatação do prompt (única fonte)
    return _carregar("05_finetuning.py")


def _c03() -> Any:  # B2 consolidada, tamanhos, títulos da TAIL
    return _g()._helpers_03()


def _o() -> Any:  # orquestração (seed derivada, gravação atômica)
    return _carregar("piloto_sintetico_orquestracao.py")


VazamentoError = _g().VazamentoError


# ════════════════════════════════════════════════════════════════════════════════════════════
# Normalização e medidas
# ════════════════════════════════════════════════════════════════════════════════════════════
_APOSTROFO = re.compile(r"['’‘`´]")
_UNIDADE = re.compile(r"^\d|^(g|gr|grs|kg|ml|l|lt|lts|un|und|unid|x)$")


def normalizar(texto: object) -> str:
    """Minúsculas, sem acento, apóstrofo removido sem quebrar o token, resto da pontuação vira
    espaço (`Rock's` -> `rocks`; `Coca-Cola` -> `coca cola`)."""
    bruto = "" if texto is None or (isinstance(texto, float) and math.isnan(texto)) else str(texto)
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", bruto) if not unicodedata.combining(c)
    )
    sem_apostrofo = _APOSTROFO.sub("", sem_acento.casefold())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_apostrofo).split())


def tokens(texto: object) -> list[str]:
    return normalizar(texto).split()


def sim_tok(a: object, b: object) -> float:
    """Jaccard dos conjuntos de tokens normalizados."""
    ta, tb = set(tokens(a)), set(tokens(b))
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 1.0


def sim_car(a: object, b: object) -> float:
    """`SequenceMatcher.ratio` das strings normalizadas."""
    return float(SequenceMatcher(None, normalizar(a), normalizar(b)).ratio())


def faixa(a: object, b: object, cfg_faixas: Mapping[str, float]) -> str:
    """A (muito distante), B (intermediária), C (próxima) ou D (trivial: só caixa/acento/ordem)."""
    st = sim_tok(a, b)
    if st >= 1.0 - _TOL:
        return "D"
    if st < cfg_faixas["a_sim_tok_max"] or sim_car(a, b) < cfg_faixas["a_sim_car_max"]:
        return "A"
    if st < cfg_faixas["b_sim_tok_max"]:
        return "B"
    return "C"


def _subsequencia(curto: str, longo: str) -> bool:
    it = iter(longo)
    return all(c in it for c in curto)


def _abreviacao(x: str, y: str) -> bool:
    curto, longo = (x, y) if len(x) <= len(y) else (y, x)
    if len(curto) < 2 or curto == longo:
        return False
    return longo.startswith(curto) or (
        curto[0] == longo[0] and len(curto) < len(longo) and _subsequencia(curto, longo)
    )


def casa_token(x: str, outros: Iterable[str]) -> bool:
    """`x` aparece no outro lado: igual, abreviação (prefixo ou subsequência com a mesma inicial)
    ou digitação (distância OSA <= 1 entre tokens de 4+ letras; transposição conta 1)."""
    for y in outros:
        if x == y or _abreviacao(x, y):
            return True
        if min(len(x), len(y)) >= 4 and OSA.distance(x, y) <= 1:
            return True
    return False


def classes_ruido(a: object, b: object) -> list[str]:
    """Classes de ruído entre os dois lados (heurística determinística, sem exclusividade)."""
    na, nb = normalizar(a), normalizar(b)
    if na == nb:
        return ["so_caixa_acento"]
    ta, tb = na.split(), nb.split()
    classes: set[str] = set()
    if set(ta) == set(tb):
        classes.add("ordem")
    unid_a = " ".join(t for t in ta if _UNIDADE.match(t))
    unid_b = " ".join(t for t in tb if _UNIDADE.match(t))
    if unid_a != unid_b:
        classes.add("unidade")
    sobra_a = {t for t in set(ta) - set(tb) if not _UNIDADE.match(t)}
    sobra_b = {t for t in set(tb) - set(ta) if not _UNIDADE.match(t)}
    for x in sorted(sobra_a):
        for y in sorted(sobra_b):
            if _abreviacao(x, y):
                classes.add("abreviacao")
            elif min(len(x), len(y)) >= 4 and OSA.distance(x, y) <= 2:
                classes.add("digitacao")
            else:
                continue
            sobra_a.discard(x)
            sobra_b.discard(y)
            break
    if sobra_a and sobra_b:
        classes.add("substituicao")
    if bool(sobra_a) != bool(sobra_b) or (sobra_a and sobra_b and len(sobra_a) != len(sobra_b)):
        classes.add("descritivas")
    return sorted(classes)


# ════════════════════════════════════════════════════════════════════════════════════════════
# Vocabulário (raridade) e regras de SKU — conferem o `A` sem LLM
# ════════════════════════════════════════════════════════════════════════════════════════════
class Vocabulario:
    """Frequência de documento dos tokens nos produtos do treino (proxy de marca/linha)."""

    def __init__(self, df: Mapping[str, int], n: int, df_raro: float) -> None:
        if n < 1:
            raise ValueError("vocabulário vazio")
        self.df = dict(df)
        self.n = int(n)
        self.df_raro = float(df_raro)

    @classmethod
    def de_textos(cls, textos: Iterable[object], df_raro: float) -> Vocabulario:
        contagem: Counter[str] = Counter()
        n = 0
        for texto in textos:
            contagem.update(set(tokens(texto)))
            n += 1
        return cls(contagem, n, df_raro)

    def raro(self, token: str) -> bool:
        return self.df.get(token, 0) / self.n <= self.df_raro + _TOL

    def frequencia(self, token: str) -> int:
        return self.df.get(token, 0)


def _elegivel(token: str) -> bool:
    return len(token) >= 3 and not token[0].isdigit()


def _curto_longo(a: object, b: object) -> tuple[list[str], list[str]]:
    ta, tb = tokens(a), tokens(b)
    return (ta, tb) if len(ta) <= len(tb) else (tb, ta)


def marca_ok(a: object, b: object, vocab: Vocabulario) -> bool:
    """Pelo menos um token raro do lado mais curto casa no outro lado (exato, abreviação ou
    digitação). Na B2 passa em 97,6% dos positivos reais (proxy fraco: protege de marca trocada)."""
    curto, longo = _curto_longo(a, b)
    raros = [t for t in curto if _elegivel(t) and vocab.raro(t)]
    return any(casa_token(t, longo) for t in raros)


def token_mais_raro(a: object, b: object, vocab: Vocabulario) -> str | None:
    curto, _ = _curto_longo(a, b)
    candidatos = [t for t in curto if _elegivel(t)]
    if not candidatos:
        return None
    return min(candidatos, key=vocab.frequencia)  # empate: o primeiro do texto


def mais_raro_preservado(a: object, b: object, vocab: Vocabulario) -> bool:
    """O token mais raro do lado curto casa no outro (87,9% dos positivos B2; 52% dos negativos)."""
    raro = token_mais_raro(a, b, vocab)
    _, longo = _curto_longo(a, b)
    return raro is not None and casa_token(raro, longo)


def tamanhos(texto: object) -> frozenset[Any]:
    """Tamanhos do texto em unidade-base (g/ml), pelo `tokens_numericos` do 03 (0,9L == 900ML)."""
    return frozenset(_c03().tokens_numericos("" if texto is None else str(texto)))


def tamanho_ok(a: object, b: object) -> bool:
    """Os dois lados têm tamanho e os conjuntos são iguais (nenhum número novo)."""
    ta = tamanhos(a)
    return bool(ta) and ta == tamanhos(b)


def _referencia_tamanho(ancora: object, und_val: object, und_med: object) -> frozenset[Any]:
    ref = tamanhos(ancora)
    if not ref and und_val is not None and und_med is not None:
        try:
            valor = float(str(und_val))
        except ValueError:
            return ref
        if not math.isnan(valor):
            ref = tamanhos(f"{valor:g}{und_med}")
    return ref


def tamanho_ok_ancora(gerado: object, ancora: object, und_val: object, und_med: object) -> bool:
    """O lado gerado tem o tamanho exato da âncora (do texto ou, sem ele, de und_val/und_med)."""
    ref = _referencia_tamanho(ancora, und_val, und_med)
    return bool(ref) and tamanhos(gerado) == ref


def _grupo_do_lado(toks: Sequence[str], palavras: Sequence[str]) -> set[str]:
    achadas: set[str] = set()
    for w in palavras:
        for t in toks:
            if t == w or (len(t) >= 3 and _abreviacao(t, w) and len(t) < len(w)):
                achadas.add(w)
                break
    return achadas


def _presencas(toks: Sequence[str], presenca: Mapping[str, Sequence[str]]) -> list[tuple[str, str]]:
    marcas = {m: tipo for tipo, lista in presenca.items() for m in lista}
    return [
        (marcas[t], toks[i + 1])
        for i, t in enumerate(toks[:-1])
        if t in marcas and i + 1 < len(toks)
    ]


def conflito_variante(a: object, b: object, lexico: Mapping[str, Any]) -> bool:
    """Variante incompatível entre os lados (léxico versionado, sem LLM).

    Grupo exclusivo (sabor, teor, ...): conflito se cada lado tem uma palavra do grupo que o
    outro não tem (abreviação conta: `choc` = chocolate). Ausência num lado não é conflito
    (informação ausente). Presença: `com`/`c` x `sem`/`s` seguidos do mesmo termo.
    """
    ta, tb = tokens(a), tokens(b)
    for palavras in lexico.get("grupos", {}).values():
        ga, gb = _grupo_do_lado(ta, palavras), _grupo_do_lado(tb, palavras)
        if ga and gb and (ga - gb) and (gb - ga):
            return True
    presenca = lexico.get("presenca", {})
    if presenca:
        pa, pb = _presencas(ta, presenca), _presencas(tb, presenca)
        for tipo_a, termo_a in pa:
            for tipo_b, termo_b in pb:
                if tipo_a != tipo_b and (termo_a == termo_b or casa_token(termo_a, [termo_b])):
                    return True
    return False


# ════════════════════════════════════════════════════════════════════════════════════════════
# Pool, hold-out e sementes
# ════════════════════════════════════════════════════════════════════════════════════════════
def anotar_pool(pool: pd.DataFrame, cfg: Mapping[str, Any]) -> pd.DataFrame:
    """Acrescenta sim_tok, sim_car, faixa, classes de ruído e conflito de variante a cada par."""
    pool = pool.copy()
    a, b = pool["descricao_a"].tolist(), pool["descricao_b"].tolist()
    pool["sim_tok"] = [sim_tok(x, y) for x, y in zip(a, b, strict=True)]
    pool["sim_car"] = [sim_car(x, y) for x, y in zip(a, b, strict=True)]
    pool["faixa"] = [faixa(x, y, cfg["faixas"]) for x, y in zip(a, b, strict=True)]
    pool["classes"] = [classes_ruido(x, y) for x, y in zip(a, b, strict=True)]
    pool["conflito"] = [
        conflito_variante(x, y, cfg["lexico_variante"]) for x, y in zip(a, b, strict=True)
    ]
    return pool


def separar_holdout(
    pool: pd.DataFrame, fracao: float, seed: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold-out estratificado por faixa (A, B, C e D) e sementes (A, B e C do restante).

    Pares com conflito de variante ficam fora dos dois. O resultado não depende da ordem das
    linhas (ordena por `id_par` e sorteia por faixa com semente derivada).
    """
    if not 0 < fracao < 1:
        raise ValueError(f"fração do hold-out fora de (0, 1): {fracao!r}")
    base = pool[~pool["conflito"].astype(bool)].sort_values("id_par").reset_index(drop=True)
    escolhidos: list[str] = []
    for f in sorted(base["faixa"].unique()):
        grupo = base[base["faixa"] == f]
        k = int(round(fracao * len(grupo)))
        rng = np.random.default_rng(_o().seed_derivada(seed, "holdout", f))
        if k:
            pos = rng.choice(len(grupo), size=k, replace=False)
            escolhidos.extend(grupo.iloc[np.sort(pos)]["id_par"])
    no_holdout = base["id_par"].isin(set(escolhidos))
    holdout = base[no_holdout].reset_index(drop=True)
    sementes = base[~no_holdout & (base["faixa"] != "D")].reset_index(drop=True)
    return holdout, sementes


def texto_par(a: object, b: object) -> str:
    """Par normalizado e sem orientação (os lados ordenados), para cluster e quase-duplicata."""
    return " || ".join(sorted([normalizar(a), normalizar(b)]))


def atribuir_clusters(sementes: pd.DataFrame, k: int, seed: int) -> np.ndarray:
    """KMeans sobre TF-IDF de n-gramas de caracteres do par normalizado (seed fixa)."""
    textos = [texto_par(a, b) for a, b in zip(sementes["descricao_a"], sementes["descricao_b"])]
    k = max(1, min(int(k), len(textos)))
    matriz = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(textos)
    return np.asarray(KMeans(n_clusters=k, n_init=10, random_state=int(seed)).fit_predict(matriz))


def sortear_sementes(
    sementes: pd.DataFrame,
    composicao: Mapping[str, int],
    rng: np.random.Generator,
    uso: dict[str, int],
    permitido: Callable[[str], bool] | None = None,
) -> list[str]:
    """Sorteia `composicao[faixa]` sementes por faixa: clusters distintos e uso balanceado.

    Cada escolha minimiza `uso + 1,5 x (cluster já usado neste sorteio)`; o empate é sorteado. Se
    a faixa não tiver candidatos suficientes, completa com as outras faixas. `uso` é atualizado.
    """
    cluster = dict(zip(sementes["id_par"], sementes["cluster"], strict=True))
    por_faixa = {
        f: sorted(i for i in g["id_par"] if permitido is None or permitido(i))
        for f, g in sementes.groupby("faixa")
    }
    escolhidos: list[str] = []
    usados: set[Any] = set()

    def escolher(candidatos: Sequence[str]) -> bool:
        disponiveis = [i for i in candidatos if i not in escolhidos]
        if not disponiveis:
            return False

        def custo(i: str) -> float:
            return uso.get(i, 0) + (1.5 if cluster[i] in usados else 0.0)

        menor = min(custo(i) for i in disponiveis)
        melhores = [i for i in disponiveis if custo(i) == menor]
        i = melhores[int(rng.integers(len(melhores)))]
        escolhidos.append(i)
        usados.add(cluster[i])
        uso[i] = uso.get(i, 0) + 1
        return True

    faltam = 0
    for f, n in composicao.items():
        for _ in range(int(n)):
            if not escolher(por_faixa.get(f, [])):
                faltam += 1
    todos = sorted(i for lista in por_faixa.values() for i in lista)
    for _ in range(faltam):
        if not escolher(todos):
            break
    return escolhidos


def plano_faixas(n: int, proporcao: Mapping[str, float], seed: int) -> list[str]:
    """Lista de `n` faixas-alvo na proporção (maiores restos), embaralhada com a seed."""
    cotas = {f: n * float(p) for f, p in proporcao.items()}
    base = {f: int(math.floor(c)) for f, c in cotas.items()}
    resto = n - sum(base.values())
    for f in sorted(cotas, key=lambda f: (-(cotas[f] - base[f]), f))[:resto]:
        base[f] += 1
    lista = [f for f in proporcao for _ in range(base[f])]
    rng = np.random.default_rng(_o().seed_derivada(seed, "plano_faixas", n))
    return [lista[i] for i in rng.permutation(len(lista))]


def tipos_do_treino(produtos: pd.DataFrame, n: int) -> list[str]:
    """Palavras de tipo (proxy de categoria): as primeiras palavras mais comuns do treino."""
    contagem: Counter[str] = Counter()
    for texto in produtos["descricao"]:
        toks = tokens(texto)
        if toks and toks[0].isalpha() and len(toks[0]) >= 4:
            contagem[toks[0]] += 1
    return [t for t, _ in sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))[: int(n)]]


def tipo_proxy(a: object, b: object, tipos: Sequence[str]) -> str:
    """Primeira palavra de tipo de um dos lados (abreviação única conta); senão `outro`."""
    conjunto = set(tipos)
    lados = (tokens(a), tokens(b))
    for toks in lados:
        for t in toks:
            if t in conjunto:
                return t
    for toks in lados:
        for t in toks:
            if len(t) >= 3:
                casam = [w for w in tipos if _abreviacao(t, w) and len(t) < len(w)]
                if len(casam) == 1:
                    return casam[0]
    return "outro"


def marca_proxy(a: object, b: object, vocab: Vocabulario) -> str:
    raro = token_mais_raro(a, b, vocab)
    return raro if raro is not None else "sem_token"


def direcao_da_ancora(descricao: str) -> str:
    """Âncora em caixa alta ou curta (até 30 caracteres) -> expandir; senão -> abreviar."""
    letras = "".join(c for c in str(descricao) if c.isalpha())
    return "expandir" if (letras.isupper() or len(str(descricao).strip()) <= 30) else "abreviar"


def escolher_diretiva(
    cfg: Mapping[str, Any],
    f: str,
    direcao: str | None,
    rng: np.random.Generator,
    diretivas: Mapping[str, Any] | None = None,
) -> str:
    """Diretiva da faixa `f` compatível com a direção (ou neutra). `diretivas` substitui a lista
    global da config (lista própria de um braço do lote final)."""
    lista = (cfg["diretivas"] if diretivas is None else diretivas)[f]
    candidatas = [d for d in lista if direcao is None or d["direcao"] in (direcao, "neutra")]
    candidatas = candidatas or list(lista)
    return str(candidatas[int(rng.integers(len(candidatas)))]["texto"])


def montar_documento_piloto(
    descricao: str, exemplos: Sequence[tuple[str, str]], diretiva: str
) -> str:
    """Texto do documento do braço 2: PRODUTO, exemplos de outros produtos e ESTILO-ALVO."""
    limpa = " ".join(str(descricao).split())
    if not limpa:
        raise ValueError("descrição vazia")
    linhas = [
        f"PRODUTO: {limpa}",
        "EXEMPLOS DE COMO LOJAS DIFERENTES ESCREVEM UM MESMO PRODUTO "
        "(são outros produtos; não copie marcas nem palavras deles):",
        *(f"- {' '.join(a.split())} || {' '.join(b.split())}" for a, b in exemplos),
        f"ESTILO-ALVO: {diretiva}",
    ]
    documento = "\n".join(linhas)
    if len(documento.strip()) < _g().MIN_CHARS_GENERATOR:
        raise ValueError("documento com menos de 50 caracteres: o Generator o pularia")
    return documento


def montar_custom_instructions(
    cfg: Mapping[str, Any], f: str, diretiva: str, tipos: Sequence[str], base: str | None = None
) -> str:
    """`custom_instructions` de uma rotação do extend: base (neutraliza OCR) + estilo + tipos.
    `base` substitui a `custom_instructions_base` global (instrução própria de um braço)."""
    return (
        str(cfg["custom_instructions_base"] if base is None else base).rstrip()
        + f"\nESTILO DESTA RODADA (faixa {f}): escreva um dos lados como uma loja real cadastra o "
        f"produto e o outro aplicando: {diretiva}."
        + "\nTIPOS DE PRODUTO DESTA RODADA (varie entre eles; não use os produtos dos exemplos): "
        + ", ".join(tipos)
        + "."
    )


# ════════════════════════════════════════════════════════════════════════════════════════════
# Filtros determinísticos
# ════════════════════════════════════════════════════════════════════════════════════════════
class ContextoFiltro:
    """O que os filtros precisam: vocabulário, léxico, textos proibidos e textos de sementes."""

    def __init__(
        self,
        vocab: Vocabulario,
        lexico: Mapping[str, Any],
        proibidos: pd.DataFrame,
        textos_sementes: Sequence[str],
        limiar: float,
    ) -> None:
        self.vocab = vocab
        self.lexico = lexico
        self.proibidos = proibidos
        self.textos_sementes = [t for t in textos_sementes if isinstance(t, str) and t.strip()]
        self.limiar = float(limiar)


def _lados_gerados(braco: str) -> tuple[str, ...]:
    return ("descricao_b",) if braco in BRACOS_ANCORADOS else ("descricao_a", "descricao_b")


def _marcados(textos: Sequence[str], referencia: pd.DataFrame, limiar: float) -> set[str]:
    if not textos or referencia.empty:
        return set()
    return set(_g().checar_vazamento(list(textos), referencia, limiar)["texto"])


def aplicar_filtros(pares: pd.DataFrame, ctx: ContextoFiltro) -> pd.DataFrame:
    """Aplica os filtros em ordem fixa e devolve os pares com `descarte` (None = sobrevive).

    Ordem: formato, cópia (de semente ou exemplo mostrado), contaminação (braço 2: token raro dos
    exemplos que a âncora não tem), trivial (só caixa/acento/ordem), SKU (tamanho, marca e
    variante), quase-duplicata interna (par com cosseno >= limiar a um par anterior) e vazamento
    (validação, teste, amostra cega e TAIL). Colunas: `braco`, `item`, `descricao_a`,
    `descricao_b`, `formato_ok`, `textos_exemplo`, `und_val_ancora`, `und_med_ancora`.
    """
    df = pares.reset_index(drop=True).copy()
    n = len(df)
    descarte: list[str | None] = [None] * n
    vivos = lambda: [i for i in range(n) if descarte[i] is None]  # noqa: E731

    def marcar(motivo: str, indices: Iterable[int]) -> None:
        for i in indices:
            if descarte[i] is None:
                descarte[i] = motivo

    marcar("formato", [i for i in range(n) if not bool(df.at[i, "formato_ok"])])

    sementes = pd.DataFrame({"texto": ctx.textos_sementes, "fonte": "semente"})
    textos_lados = {
        i: [str(df.at[i, c]) for c in _lados_gerados(str(df.at[i, "braco"]))] for i in vivos()
    }
    copiados = _marcados(
        sorted({t for ts in textos_lados.values() for t in ts}), sementes, ctx.limiar
    )
    marcar("copia", [i for i, ts in textos_lados.items() if any(t in copiados for t in ts)])

    contaminados = []
    for i in vivos():
        if str(df.at[i, "braco"]) not in BRACOS_ANCORADOS:
            continue
        ancora = tokens(df.at[i, "descricao_a"])
        exemplos = [t for texto in (df.at[i, "textos_exemplo"] or []) for t in tokens(texto)]
        novos = [
            t
            for t in tokens(df.at[i, "descricao_b"])
            if _elegivel(t) and ctx.vocab.raro(t) and not casa_token(t, ancora)
        ]
        if any(t in exemplos for t in novos):
            contaminados.append(i)
    marcar("contaminacao", contaminados)

    marcar(
        "trivial",
        [
            i
            for i in vivos()
            if sim_tok(df.at[i, "descricao_a"], df.at[i, "descricao_b"]) >= 1 - _TOL
        ],
    )

    def tamanho_do_item(i: int) -> bool:
        a, b = df.at[i, "descricao_a"], df.at[i, "descricao_b"]
        if str(df.at[i, "braco"]) in BRACOS_ANCORADOS:
            return tamanho_ok_ancora(b, a, df.at[i, "und_val_ancora"], df.at[i, "und_med_ancora"])
        return tamanho_ok(a, b)

    marcar("sku_tamanho", [i for i in vivos() if not tamanho_do_item(i)])
    marcar(
        "sku_marca",
        [
            i
            for i in vivos()
            if not marca_ok(df.at[i, "descricao_a"], df.at[i, "descricao_b"], ctx.vocab)
        ],
    )
    marcar(
        "sku_variante",
        [
            i
            for i in vivos()
            if conflito_variante(df.at[i, "descricao_a"], df.at[i, "descricao_b"], ctx.lexico)
        ],
    )

    restantes = vivos()
    if len(restantes) > 1:
        chaves = [texto_par(df.at[i, "descricao_a"], df.at[i, "descricao_b"]) for i in restantes]
        matriz = TfidfVectorizer(lowercase=False, token_pattern=r"\S+").fit_transform(chaves)
        mantidos: list[int] = []
        duplicados = []
        for pos, i in enumerate(restantes):
            if mantidos:
                cos = (matriz[pos] @ matriz[mantidos].T).toarray().max()
                igual = any(chaves[pos] == chaves[m] for m in mantidos)
                if igual or cos >= ctx.limiar - _TOL:
                    duplicados.append(i)
                    continue
            mantidos.append(pos)
        marcar("quase_duplicata", duplicados)

    textos_v = {i: [str(df.at[i, "descricao_a"]), str(df.at[i, "descricao_b"])] for i in vivos()}
    vazados = _marcados(
        sorted({t for ts in textos_v.values() for t in ts}), ctx.proibidos, ctx.limiar
    )
    marcar("vazamento", [i for i, ts in textos_v.items() if any(t in vazados for t in ts)])

    df["descarte"] = pd.Series(descarte, index=df.index, dtype=object)
    return df


def exigir_sem_vazamento_final(
    df: pd.DataFrame, ctx: ContextoFiltro, lados: Sequence[str] = ("descricao_a", "descricao_b")
) -> None:
    """Guarda final: aborta (`VazamentoError`) se algum sobrevivente casar com texto proibido."""
    textos = [str(t) for c in lados for t in df[c]]
    if textos:
        _g().exigir_sem_vazamento(_g().checar_vazamento(textos, ctx.proibidos, ctx.limiar))


# ════════════════════════════════════════════════════════════════════════════════════════════
# Estatística, métricas, gates e decisão
# ════════════════════════════════════════════════════════════════════════════════════════════
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """IC de Wilson (95%) de uma proporção k/n."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centro - meia), min(1.0, centro + meia))


def entropia_normalizada(valores: Iterable[str], k: int) -> float:
    """Entropia de Shannon dividida por log(k) (0 = um valor só; 1 = uniforme em k valores)."""
    contagem = Counter(valores)
    total = sum(contagem.values())
    if total == 0 or k <= 1:
        return 0.0
    h = -sum((c / total) * math.log(c / total) for c in contagem.values())
    return float(h / math.log(k))


def anotar_metricas(
    df: pd.DataFrame, cfg: Mapping[str, Any], vocab: Vocabulario, tipos: Sequence[str]
) -> pd.DataFrame:
    """Colunas de métrica por par (distâncias, faixa, classes, token raro, tipo, marca)."""
    df = df.copy()
    a, b = df["descricao_a"].tolist(), df["descricao_b"].tolist()
    pares = list(zip(a, b, strict=True))
    df["sim_tok"] = [sim_tok(x, y) for x, y in pares]
    df["sim_car"] = [sim_car(x, y) for x, y in pares]
    df["faixa"] = [faixa(x, y, cfg["faixas"]) for x, y in pares]
    df["classes"] = [classes_ruido(x, y) for x, y in pares]
    df["mais_raro"] = [mais_raro_preservado(x, y, vocab) for x, y in pares]
    df["tipo"] = [tipo_proxy(x, y, tipos) for x, y in pares]
    df["marca_proxy"] = [marca_proxy(x, y, vocab) for x, y in pares]
    df["novidade"] = [1 - sim_tok(x, y) for x, y in pares]
    return df


def diversidade(df: pd.DataFrame, n_tipos: int) -> float:
    """D = média das entropias normalizadas de tipo, classes de ruído e faixa (A, B, C)."""
    if df.empty:
        return 0.0
    classes = [c for lista in df["classes"] for c in lista]
    return float(
        np.mean(
            [
                entropia_normalizada(df["tipo"], n_tipos + 1),
                entropia_normalizada(classes, len(CLASSES)),
                entropia_normalizada([f for f in df["faixa"] if f in FAIXAS], len(FAIXAS)),
            ]
        )
    )


def diversidade_bootstrap(
    df: pd.DataFrame, n_sub: int, n_tipos: int, bootstraps: int, seed: int
) -> list[float]:
    """D em `bootstraps` subamostras de tamanho `n_sub` (com reposição), seed fixa."""
    if df.empty or n_sub < 1:
        return []
    rng = np.random.default_rng(seed)
    base = df.reset_index(drop=True)
    return [
        diversidade(base.iloc[rng.integers(0, len(base), size=n_sub)], n_tipos)
        for _ in range(int(bootstraps))
    ]


def limites_do_holdout(holdout: pd.DataFrame, vocab: Vocabulario) -> dict[str, Any]:
    """Limites dependentes da distribuição real, calculados no hold-out SEM a faixa D (a saída
    também perde os triviais no filtro): medianas, fração A e o mínimo do flag de token raro."""
    nd = holdout[holdout["faixa"] != "D"]
    if nd.empty:
        raise ValueError("hold-out sem pares não triviais")
    flag = [
        mais_raro_preservado(a, b, vocab)
        for a, b in zip(nd["descricao_a"], nd["descricao_b"], strict=True)
    ]
    k, n = int(sum(flag)), len(flag)
    return {
        "n_holdout": int(len(holdout)),
        "n_nao_trivial": int(n),
        "mediana_sim_tok": float(nd["sim_tok"].median()),
        "mediana_sim_car": float(nd["sim_car"].median()),
        "fracao_faixa_a": float((nd["faixa"] == "A").mean()),
        "taxa_mais_raro": k / n,
        "g6_minimo": wilson(k, n)[0],
    }


def metricas_braco(
    filtrado: pd.DataFrame,
    cfg: Mapping[str, Any],
    limites: Mapping[str, Any],
    custo_usd: float | None,
    n_pedidos: int,
) -> dict[str, Any]:
    """Métricas e gates G1–G7 e G9 de um braço (o G10 vem da conferência, no `decidir`)."""
    n = int(len(filtrado))
    if n == 0:
        raise ValueError("braço sem exemplos brutos")
    conta = Counter(d for d in filtrado["descarte"] if d is not None)
    sobr = filtrado[filtrado["descarte"].isna()]
    gates_cfg = cfg["gates"]

    def taxa(*motivos: str) -> float:
        return sum(conta.get(m, 0) for m in motivos) / n

    m: dict[str, Any] = {
        "n_pedidos": int(n_pedidos),
        "n_brutos": n,
        "descartes": {k: int(v) for k, v in sorted(conta.items())},
        "taxas": {k: v / n for k, v in sorted(conta.items())},
        "sobreviventes": int(len(sobr)),
        "formato_valido": 1 - taxa("formato"),
        "copia": taxa("copia", "contaminacao"),
        "quase_duplicata": taxa("quase_duplicata"),
        "trivial": taxa("trivial"),
        "sku_descarte": taxa("sku_tamanho", "sku_marca", "sku_variante"),
        "custo_usd": custo_usd,
        "custo_por_sobrevivente": (custo_usd / len(sobr)) if custo_usd and len(sobr) else None,
    }
    if len(sobr):
        m.update(
            {
                "sim_tok": {
                    q: float(sobr["sim_tok"].quantile(v))
                    for q, v in (("p25", 0.25), ("mediana", 0.5), ("p75", 0.75))
                },
                "sim_car": {
                    q: float(sobr["sim_car"].quantile(v))
                    for q, v in (("p25", 0.25), ("mediana", 0.5), ("p75", 0.75))
                },
                "faixas": {f: float((sobr["faixa"] == f).mean()) for f in FAIXAS},
                "absurdo": float((sobr["sim_tok"] < gates_cfg["sim_tok_absurdo"]).mean()),
                "mais_raro": float(sobr["mais_raro"].mean()),
                "classes": dict(Counter(c for lista in sobr["classes"] for c in lista)),
                "tipos_distintos": int(sobr["tipo"].nunique()),
                "marcas_distintas": int(sobr["marca_proxy"].nunique()),
                "novidade_mediana": float(sobr["novidade"].median()),
                "comprimento_mediano": float(
                    sobr[["descricao_a", "descricao_b"]].map(len).stack().median()
                ),
            }
        )
    g: dict[str, bool] = {
        "G1": m["formato_valido"] >= gates_cfg["formato_valido_minimo"] - _TOL,
        "G2": m["copia"] <= gates_cfg["copia_maxima"] + _TOL,
        "G3": m["quase_duplicata"] <= gates_cfg["quase_duplicata_maxima"] + _TOL,
        "G4": m["trivial"] <= gates_cfg["trivial_maxima"] + _TOL,
        "G5": m["sku_descarte"] <= gates_cfg["sku_descarte_maximo"] + _TOL,
        "G9": m["sobreviventes"] >= gates_cfg["sobreviventes_minimo"],
    }
    if len(sobr):
        g["G6"] = m["mais_raro"] >= limites["g6_minimo"] - _TOL
        g["G7"] = bool(
            m["sim_tok"]["mediana"] <= limites["mediana_sim_tok"] + _TOL
            and m["sim_car"]["mediana"] <= limites["mediana_sim_car"] + _TOL
            and m["faixas"]["A"] >= gates_cfg["faixa_a_minima"] - _TOL
            and m["absurdo"] <= gates_cfg["absurdo_maximo"] + _TOL
        )
    else:
        g["G6"] = g["G7"] = False
    m["gates"] = {k: bool(g[k]) for k in sorted(g)}
    return m


def decidir(
    relatorios: Sequence[Mapping[str, Any]], apuracao: Mapping[str, Any], cfg: Mapping[str, Any]
) -> dict[str, Any]:
    """Regra pré-registrada: passa quem cumpre TODOS os gates (G1–G9 e a conferência G10); entre
    os que passam vence a maior diversidade (IC 95% bootstrap da diferença acima de 0); no
    empate, o menor custo por sobrevivente; custos a menos de 20% => o mais simples."""
    conf = cfg["gates"]["conferencia"]
    if int(apuracao.get("controles_s", 0)) < int(conf["controles_s_minimo"]):
        return {"status": "conferencia_invalida", "vencedor": None, "passam": [], "motivo": None}
    passam: list[Mapping[str, Any]] = []
    reprovacoes: dict[str, list[str]] = {}
    for r in relatorios:
        nome = str(r["braco"])
        falhas = [k for k, ok in r["gates"].items() if not ok]
        ap = apuracao.get(nome)
        if ap is None:
            falhas.append("G10_sem_conferencia")
        else:
            if int(ap["mesmo_sku_n"]) > int(conf["mesmo_sku_n_maximo"]):
                falhas.append("G10_mesmo_sku")
            if int(ap["plausivel_n"]) > int(conf["plausivel_n_maximo"]):
                falhas.append("G10_plausivel")
        if falhas:
            reprovacoes[nome] = falhas
        else:
            passam.append(r)
    nomes = sorted(str(r["braco"]) for r in passam)
    base = {"passam": nomes, "reprovacoes": reprovacoes}
    if not passam:
        return {**base, "status": "nenhum_passa", "vencedor": None, "motivo": None}
    if len(passam) == 1:
        return {**base, "status": "ok", "vencedor": nomes[0], "motivo": "unico"}
    medias = {str(r["braco"]): float(np.mean(r["diversidade_bootstrap"])) for r in passam}
    melhor = max(sorted(medias), key=lambda k: medias[k])
    boot = {str(r["braco"]): np.asarray(r["diversidade_bootstrap"], dtype=float) for r in passam}
    empatados = [melhor]
    for nome in sorted(medias):
        if nome == melhor:
            continue
        dif = boot[melhor] - boot[nome]
        if float(np.percentile(dif, 2.5)) <= 0:
            empatados.append(nome)
    if len(empatados) == 1:
        return {
            **base,
            "status": "ok",
            "vencedor": melhor,
            "motivo": "maior_diversidade",
            "diversidade": medias,
        }
    custos = {
        str(r["braco"]): float(r["custo_por_sobrevivente"] or math.inf)
        for r in passam
        if str(r["braco"]) in empatados
    }
    minimo = min(custos.values())
    proximos = [
        k
        for k, c in custos.items()
        if c <= minimo * (1 + cfg["decisao"]["custo_empate_relativo"]) + _TOL
    ]
    if len(proximos) == 1:
        return {
            **base,
            "status": "ok",
            "vencedor": proximos[0],
            "motivo": "menor_custo",
            "diversidade": medias,
        }
    ordem = list(cfg["decisao"]["simplicidade"])
    vencedor = sorted(proximos, key=lambda k: ordem.index(k) if k in ordem else len(ordem))[0]
    return {
        **base,
        "status": "ok",
        "vencedor": vencedor,
        "motivo": "simplicidade",
        "diversidade": medias,
    }


# ════════════════════════════════════════════════════════════════════════════════════════════
# Conferência cega
# ════════════════════════════════════════════════════════════════════════════════════════════
COLUNAS_PLANILHA = ["item", "produto_1", "produto_2", "mesmo_sku", "plausivel", "observacao"]


def _amostra_por_faixa(df: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    """`n` itens intercalando as faixas A, B, C (4 de cada para n = 12), completando se faltar."""
    df = df.sort_values("item").reset_index(drop=True)
    filas = {}
    for f in FAIXAS:
        g = df[df["faixa"] == f]
        filas[f] = list(g.iloc[rng.permutation(len(g))].index)
    ordem: list[int] = []
    while len(ordem) < n and any(filas.values()):
        for f in FAIXAS:
            if filas[f] and len(ordem) < n:
                ordem.append(filas[f].pop(0))
    if len(ordem) < n:
        raise ValueError(f"só {len(ordem)} sobreviventes para {n} itens de conferência")
    return df.loc[ordem].reset_index(drop=True)


def montar_planilha_conferencia(
    sobreviventes: Mapping[str, pd.DataFrame],
    holdout: pd.DataFrame,
    cfg: Mapping[str, Any],
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Planilha cega (sem braço nem origem; lados trocados ao acaso) e chave separada.

    Cada bloco de `bloco` itens tem 3 de cada braço e 1 controle real do hold-out, embaralhados
    dentro do bloco: as sessões 1–20 e 21–40 ficam balanceadas e quem parar no 30 tem 9/9/9/3.
    """
    conf = cfg["conferencia"]
    por_braco = int(conf["por_braco"])
    n_blocos = int(conf["controles"])
    if por_braco % n_blocos:
        raise ValueError("por_braco precisa ser múltiplo do número de blocos (controles)")
    passo = por_braco // n_blocos
    o = _o()
    amostras = {
        nome: _amostra_por_faixa(
            df, por_braco, np.random.default_rng(o.seed_derivada(seed, "conf", nome))
        )
        for nome, df in sorted(sobreviventes.items())
    }
    nd = holdout[holdout["faixa"] != "D"].sort_values("id_par").reset_index(drop=True)
    rng_c = np.random.default_rng(o.seed_derivada(seed, "conf", "controle"))
    controles = nd.iloc[np.sort(rng_c.choice(len(nd), size=n_blocos, replace=False))]
    controles = controles.iloc[rng_c.permutation(len(controles))].reset_index(drop=True)
    rng = np.random.default_rng(o.seed_derivada(seed, "conf", "ordem"))
    linhas: list[dict[str, Any]] = []
    for k in range(n_blocos):
        bloco: list[dict[str, Any]] = []
        for nome, amostra in amostras.items():
            for _, r in amostra.iloc[k * passo : (k + 1) * passo].iterrows():
                bloco.append(
                    {
                        "a": r["descricao_a"],
                        "b": r["descricao_b"],
                        "fonte": nome,
                        "faixa": r["faixa"],
                        "id": r["item"],
                    }
                )
        c = controles.iloc[k]
        bloco.append(
            {
                "a": c["descricao_a"],
                "b": c["descricao_b"],
                "fonte": "controle",
                "faixa": c["faixa"],
                "id": c["id_par"],
            }
        )
        linhas.extend(bloco[i] for i in rng.permutation(len(bloco)))
    planilha, chave = [], []
    for item, linha in enumerate(linhas, start=1):
        a, b = (linha["b"], linha["a"]) if rng.random() < 0.5 else (linha["a"], linha["b"])
        planilha.append(
            {
                "item": item,
                "produto_1": a,
                "produto_2": b,
                "mesmo_sku": "",
                "plausivel": "",
                "observacao": "",
            }
        )
        chave.append(
            {"item": item, "fonte": linha["fonte"], "faixa": linha["faixa"], "id": linha["id"]}
        )
    return pd.DataFrame(planilha, columns=COLUNAS_PLANILHA), pd.DataFrame(chave)


def apurar_conferencia(planilha: pd.DataFrame, chave: pd.DataFrame) -> dict[str, Any]:
    """Conta `s`/`n`/`?` por fonte; células vazias = item não conferido (parar no 30 vale)."""
    for coluna in ("mesmo_sku", "plausivel"):
        valores = planilha[coluna].fillna("").astype(str).str.strip().str.lower()
        if not valores.isin(["s", "n", "?", ""]).all():
            raise ValueError(f"planilha: {coluna} com valor fora de s/n/? (ou vazio)")
        planilha = planilha.assign(**{coluna: valores})
    junto = planilha.merge(chave, on="item", how="inner", validate="one_to_one")
    if len(junto) != len(planilha):
        raise ValueError("planilha e chave não casam em `item`")
    resultado: dict[str, Any] = {}
    for fonte, bloco in junto.groupby("fonte", sort=True):
        conferidos = bloco[bloco["mesmo_sku"] != ""]
        resultado[str(fonte)] = {
            "n": int(len(bloco)),
            "conferidos": int(len(conferidos)),
            "mesmo_sku_s": int((conferidos["mesmo_sku"] == "s").sum()),
            "mesmo_sku_n": int((conferidos["mesmo_sku"] == "n").sum()),
            "mesmo_sku_incertos": int((conferidos["mesmo_sku"] == "?").sum()),
            "plausivel_n": int((conferidos["plausivel"] == "n").sum()),
            "plausivel_incertos": int((conferidos["plausivel"] == "?").sum()),
        }
    controle = resultado.get("controle", {"mesmo_sku_s": 0, "conferidos": 0})
    resultado["controles_s"] = int(controle["mesmo_sku_s"])
    resultado["controles_n"] = int(controle["conferidos"])
    return resultado


# ════════════════════════════════════════════════════════════════════════════════════════════
# Preparação (E/S): pool, rotações do extend, lotes do generate
# ════════════════════════════════════════════════════════════════════════════════════════════
def carregar_config(caminho: Path | str) -> dict[str, Any]:
    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError("config: o arquivo precisa ser um mapa")
    obrigatorias = (
        "seed", "holdout_fracao", "n_clusters", "df_raro", "n_tipos", "faixas",
        "proporcao_faixas", "composicao_base", "braco1", "braco2", "braco3", "diretivas",
        "custom_instructions_base", "system_fixo", "template", "lexico_variante",
        "limiar_quase_duplicata", "gates", "decisao", "conferencia", "variaveis_ambiente",
        "max_concurrent", "prompt_cache_options", "supports_temperature", "fontes",
    )  # fmt: skip
    faltam = [k for k in obrigatorias if k not in cfg]
    if faltam:
        raise ValueError(f"config: chaves ausentes {faltam}")
    if abs(sum(cfg["proporcao_faixas"].values()) - 1) > 1e-6:
        raise ValueError("config: proporcao_faixas precisa somar 1")
    if cfg["braco2"]["strict_context"] is not True:
        raise ValueError("config: braco2.strict_context precisa ser true")
    return cfg


def carregar_pool_b2(raiz: Path, cfg: Mapping[str, Any]) -> tuple[pd.DataFrame, dict[str, int]]:
    """Positivos da B2 consolidada (original + restante), como o 03 os ingere e deduplica, com os
    dois produtos na partição de treino de `componentes_pxp`. Só leitura; o 03 não roda."""
    c = _c03()
    f = {k: raiz / v for k, v in cfg["fontes"].items()}
    planilha = pd.read_csv(f["b2_planilha"], sep=";", dtype=str, keep_default_na=False)
    if f["b2_restante"].exists():
        planilha = c.consolidar_planilhas_b2(
            planilha, pd.read_csv(f["b2_restante"], sep=";", dtype=str, keep_default_na=False)
        )
    produtos = pd.read_parquet(f["produtos_treino"])
    ingeridos = c.ingerir_anotacao_b2(
        planilha, pd.read_csv(f["b2_pares"], dtype={"id_a": str, "id_b": str}), produtos
    )
    b2 = c.deduplicar_b2_por_texto(ingeridos)
    positivos = b2[b2["rotulo"] == "match"].reset_index(drop=True)
    particao = pd.read_parquet(f["componentes"]).set_index("id_produto")["particao"]
    no_treino = positivos["id_a"].map(particao).eq("treino") & positivos["id_b"].map(particao).eq(
        "treino"
    )
    contagem = {
        "b2_ingeridos": int(len(ingeridos)),
        "b2_dedup": int(len(b2)),
        "positivos": int(len(positivos)),
        "fora_do_treino": int((~no_treino).sum()),
    }
    return positivos[no_treino].reset_index(drop=True), contagem


def _registros_base(
    pares: pd.DataFrame, template: Mapping[str, Any], system: str
) -> list[dict[str, str]]:
    ft = _ft()
    letra = ft.rotulo_para_letra(template, "match")
    return [
        {"system": system, "user": ft.formatar_par(template, a, b), "assistant": letra}
        for a, b in zip(pares["descricao_a"], pares["descricao_b"], strict=True)
    ]


def _tipos_rotacao(
    tipos: Sequence[str],
    excluir: set[str],
    rng: np.random.Generator,
    k: int = 3,
    ja_usados: set[str] | None = None,
) -> list[str]:
    """`k` tipos fora de `excluir`. Com `ja_usados`, evita os já sorteados em rotações anteriores
    enquanto sobrarem pelo menos `k` (depois o ciclo recomeça) e atualiza o conjunto."""
    candidatos = [t for t in tipos if t not in excluir]
    if ja_usados is not None:
        novos = [t for t in candidatos if t not in ja_usados]
        if len(novos) < k:
            ja_usados.clear()
            novos = candidatos
        candidatos = novos
    pos = rng.choice(len(candidatos), size=min(k, len(candidatos)), replace=False)
    escolhidos = [candidatos[i] for i in sorted(pos)]
    if ja_usados is not None:
        ja_usados.update(escolhidos)
    return escolhidos


def _composicao_escalada(composicao: Sequence[int], total: int) -> dict[str, int]:
    soma = sum(composicao)
    cotas = {f: total * c / soma for f, c in zip(FAIXAS, composicao, strict=True)}
    base = {f: int(math.floor(v)) for f, v in cotas.items()}
    for f in sorted(cotas, key=lambda f: (-(cotas[f] - base[f]), f))[: total - sum(base.values())]:
        base[f] += 1
    return base


def montar_rotacoes_extend(
    sementes: pd.DataFrame,
    cfg: Mapping[str, Any],
    template: Mapping[str, Any],
    tipos: Sequence[str],
    braco: str,
    extra: pd.DataFrame | None = None,
) -> list[dict[str, Any]]:
    """Rotações do `extend` (braço 1, ou 3 com `extra` = sobreviventes do braço 2).

    Cada rotação: 10 exemplos-base sorteados (clusters distintos, uso balanceado, peso da faixa-
    alvo), `custom_instructions` próprias (diretiva da faixa + 3 tipos de produto) e seed derivada.
    Opcionais na seção do braço (lote final; ausentes = comportamento do piloto):
    `proporcao_faixas`, `diretivas`, `custom_instructions_base` e `tipos_sem_repeticao`.
    """
    pb = cfg[braco]
    seed = int(cfg["seed"])
    o = _o()
    proporcao = pb.get("proporcao_faixas", cfg["proporcao_faixas"])
    plano = plano_faixas(int(pb["rotacoes"]), proporcao, o.seed_derivada(seed, braco))
    tipos_usados: set[str] | None = set() if pb.get("tipos_sem_repeticao") else None
    uso: dict[str, int] = {}
    uso_extra: dict[str, int] = {}
    por_id = sementes.set_index("id_par")
    rotacoes = []
    for i, f in enumerate(plano):
        rng = np.random.default_rng(o.seed_derivada(seed, braco, "rotacao", i))
        if extra is None:
            comp = dict(zip(FAIXAS, cfg["composicao_base"][f], strict=True))
            ids = sortear_sementes(sementes, comp, rng, uso)
            base = por_id.loc[ids, ["descricao_a", "descricao_b"]].reset_index()
        else:
            n_sem = int(pb["sementes_por_rotacao"])
            comp = _composicao_escalada(cfg["composicao_base"][f], n_sem)
            ids = sortear_sementes(sementes, comp, rng, uso)
            n_extra = int(pb["sample_size"]) - n_sem
            ids_extra = sortear_sementes(
                extra, {"A": n_extra // 2 + n_extra % 2, "B": n_extra // 2}, rng, uso_extra
            )
            base = pd.concat(
                [
                    por_id.loc[ids, ["descricao_a", "descricao_b"]].reset_index(),
                    extra.set_index("id_par")
                    .loc[ids_extra, ["descricao_a", "descricao_b"]]
                    .reset_index(),
                ],
                ignore_index=True,
            )
            ids = [*ids, *ids_extra]
        base = base.iloc[rng.permutation(len(base))].reset_index(drop=True)
        excluir = {
            tipo_proxy(a, b, tipos)
            for a, b in zip(base["descricao_a"], base["descricao_b"], strict=True)
        }
        diretiva = escolher_diretiva(cfg, f, None, rng, pb.get("diretivas"))
        rotacoes.append(
            {
                "id": f"{braco}_r{i:03d}",
                "braco": braco,
                "indice": i,
                "faixa_alvo": f,
                "seed": o.seed_derivada(seed, braco, "random", i),
                "n_unidades": int(pb["exemplos_por_rotacao"]),
                "sample_size": int(pb["sample_size"]),
                "analysis_sample_size": int(pb["analysis_sample_size"]),
                "ids_base": [str(x) for x in base["id_par"]],
                "base": _registros_base(base, template, str(cfg["system_fixo"])),
                "textos_base": [
                    t
                    for par in zip(base["descricao_a"], base["descricao_b"], strict=True)
                    for t in par
                ],
                "diretiva": diretiva,
                "custom_instructions": montar_custom_instructions(
                    cfg,
                    f,
                    diretiva,
                    _tipos_rotacao(tipos, excluir, rng, ja_usados=tipos_usados),
                    pb.get("custom_instructions_base"),
                ),
            }
        )
    return rotacoes


def selecionar_ancoras(
    produtos: pd.DataFrame,
    excluir_ids: set[str],
    excluir_textos: set[str],
    proibidos: pd.DataFrame,
    n: int,
    seed: int,
    limiar: float,
    vocab: Vocabulario,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Âncoras do braço 2: produtos do treino com tamanho no texto e ao menos um token raro (sem
    ele a regra de marca não confere o positivo), fora das sementes e do hold-out, sem texto
    proibido (pré-filtro + checagem final que aborta), proporcionais por loja, com seed."""
    base = (
        produtos[["id_produto", "descricao", "loja", "und_val", "und_med"]]
        .dropna(subset=["descricao"])
        .copy()
    )
    base["id_produto"] = base["id_produto"].astype(str)
    base["_norm"] = base["descricao"].map(normalizar)
    contagem = {"produtos": int(len(base))}
    base = base[
        (base["_norm"] != "")
        & ~base["id_produto"].isin(excluir_ids)
        & ~base["_norm"].isin(excluir_textos)
    ]
    base = base[[bool(tamanhos(d)) for d in base["descricao"]]]
    tem_raro = [any(_elegivel(t) and vocab.raro(t) for t in tokens(d)) for d in base["descricao"]]
    contagem["sem_token_raro"] = int(len(base) - sum(tem_raro))
    base = base[tem_raro]
    base = base.sort_values("id_produto").drop_duplicates("_norm").reset_index(drop=True)
    contagem["elegiveis_antes_vazamento"] = int(len(base))
    vazados = _marcados(base["descricao"].tolist(), proibidos, limiar)
    base = base[~base["descricao"].isin(vazados)].reset_index(drop=True)
    contagem["excluidos_vazamento"] = contagem["elegiveis_antes_vazamento"] - int(len(base))
    lojas = base["loja"].value_counts().sort_index()
    cotas = {lj: n * c / len(base) for lj, c in lojas.items()}
    alocado = {lj: int(math.floor(v)) for lj, v in cotas.items()}
    for lj in sorted(cotas, key=lambda k: (-(cotas[k] - alocado[k]), k))[
        : n - sum(alocado.values())
    ]:
        alocado[lj] += 1
    partes = []
    o = _o()
    for lj, k in sorted(alocado.items()):
        grupo = base[base["loja"] == lj]
        rng = np.random.default_rng(o.seed_derivada(seed, "ancoras", lj))
        partes.append(
            grupo.iloc[np.sort(rng.choice(len(grupo), size=min(k, len(grupo)), replace=False))]
        )
    escolhidas = pd.concat(partes, ignore_index=True)
    rng = np.random.default_rng(o.seed_derivada(seed, "ancoras", "ordem"))
    escolhidas = escolhidas.iloc[rng.permutation(len(escolhidas))].reset_index(drop=True)
    _g().exigir_sem_vazamento(
        _g().checar_vazamento(escolhidas["descricao"].tolist(), proibidos, limiar)
    )
    contagem["ancoras"] = int(len(escolhidas))
    return escolhidas.drop(columns="_norm"), contagem


def montar_lotes_generate(
    ancoras: pd.DataFrame,
    sementes: pd.DataFrame,
    cfg: Mapping[str, Any],
    vocab: Vocabulario,
    braco: str = "braco2",
) -> list[dict[str, Any]]:
    """Lotes do `generate`: instrução própria por lote; por documento, faixa-alvo, diretiva pela
    direção da âncora e 4 exemplos da faixa sem token raro em comum com a âncora.
    `braco` nomeia a seção da config, os ids e as seeds (padrão: o braço 2 do piloto). Opcionais
    na seção (lote final): `proporcao_faixas` e `diretivas`."""
    pb = cfg[braco]
    seed = int(cfg["seed"])
    o = _o()
    proporcao = pb.get("proporcao_faixas", cfg["proporcao_faixas"])
    plano = plano_faixas(len(ancoras), proporcao, o.seed_derivada(seed, braco))
    tokens_sem = {
        i: set(tokens(a)) | set(tokens(b))
        for i, a, b in zip(
            sementes["id_par"], sementes["descricao_a"], sementes["descricao_b"], strict=True
        )
    }
    por_id = sementes.set_index("id_par")
    uso: dict[str, int] = {}
    por_lote = int(pb["documentos_por_lote"])
    lotes: list[dict[str, Any]] = []
    for j in range(math.ceil(len(ancoras) / por_lote)):
        rng_l = np.random.default_rng(o.seed_derivada(seed, braco, "lote", j))
        instrucoes = pb["instrucoes"]
        documentos: list[dict[str, Any]] = []
        lote: dict[str, Any] = {
            "id": f"{braco}_l{j:03d}",
            "braco": braco,
            "indice": j,
            "instrucao": str(instrucoes[int(rng_l.integers(len(instrucoes)))]).strip(),
            "documentos": documentos,
        }
        for i in range(j * por_lote, min((j + 1) * por_lote, len(ancoras))):
            anc = ancoras.iloc[i]
            f = plano[i]
            rng = np.random.default_rng(o.seed_derivada(seed, braco, "doc", i))
            raros = {t for t in tokens(anc["descricao"]) if _elegivel(t) and vocab.raro(t)}

            def permitido(id_par: str, raros: set[str] = raros) -> bool:
                return not any(casa_token(r, tokens_sem[id_par]) for r in raros)

            ids = sortear_sementes(
                sementes, {f: int(pb["exemplos_no_documento"])}, rng, uso, permitido
            )
            exemplos = [
                (str(por_id.at[k, "descricao_a"]), str(por_id.at[k, "descricao_b"])) for k in ids
            ]
            diretiva = escolher_diretiva(
                cfg, f, direcao_da_ancora(str(anc["descricao"])), rng, pb.get("diretivas")
            )
            documentos.append(
                {
                    "id_produto": str(anc["id_produto"]),
                    "descricao": str(anc["descricao"]),
                    "und_val": None if pd.isna(anc["und_val"]) else float(anc["und_val"]),
                    "und_med": None if pd.isna(anc["und_med"]) else str(anc["und_med"]),
                    "faixa_alvo": f,
                    "diretiva": diretiva,
                    "ids_exemplos": ids,
                    "textos_exemplo": [t for par in exemplos for t in par],
                    "documento": montar_documento_piloto(str(anc["descricao"]), exemplos, diretiva),
                }
            )
        lote["n_unidades"] = len(documentos)
        lotes.append(lote)
    return lotes


def _fontes(cfg: Mapping[str, Any], raiz: Path) -> dict[str, Path]:
    return {k: raiz / v for k, v in cfg["fontes"].items()}


def _carregar_proibidos(cfg: Mapping[str, Any], raiz: Path) -> pd.DataFrame:
    f = _fontes(cfg, raiz)
    return _g()._carregar_proibidos(
        {k: f[k] for k in ("validacao", "teste", "amostra_cega", "tail")}
    )


def _sha_texto(objeto: Any) -> str:
    return hashlib.sha256(
        json.dumps(objeto, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def _gravar_json(caminho: Path, objeto: Any) -> None:
    _o().gravar_json(caminho, objeto)


def _destino(base: Path, raiz: Path) -> Path:
    return Path(_g()._saida_valida(Path(base), Path(raiz).resolve()))


def preparar(
    caminho_config: Path, base: Path, raiz: Path = _RAIZ, proibidos: pd.DataFrame | None = None
) -> dict[str, Any]:
    """Pool, hold-out, sementes, limites e entradas dos braços 1 e 2 em `<base>/entrada`.

    Recusa saída dentro do repositório e recusa sobrescrever. Pares do pool que casam com texto
    proibido saem antes (contados); qualquer texto proibido que reste aborta.
    """
    raiz = Path(raiz).resolve()
    cfg = carregar_config(caminho_config)
    destino = _destino(base, raiz) / "entrada"
    if destino.exists() and any(destino.iterdir()):
        raise FileExistsError(f"{destino} já tem arquivos: não sobrescrevo")
    g = _g()
    limiar = float(cfg["limiar_quase_duplicata"])
    f = _fontes(cfg, raiz)
    proibidos = _carregar_proibidos(cfg, raiz) if proibidos is None else proibidos
    produtos = pd.read_parquet(f["produtos_treino"])
    vocab = Vocabulario.de_textos(produtos["descricao"], float(cfg["df_raro"]))
    tipos = tipos_do_treino(produtos, int(cfg["n_tipos"]))
    template = _ft().carregar_template(raiz / cfg["template"])

    pool, contagem = carregar_pool_b2(raiz, cfg)
    vazados = _marcados([*pool["descricao_a"], *pool["descricao_b"]], proibidos, limiar)
    vaza = pool["descricao_a"].isin(vazados) | pool["descricao_b"].isin(vazados)
    contagem["pool_excluidos_vazamento"] = int(vaza.sum())
    pool = anotar_pool(pool[~vaza].reset_index(drop=True), cfg)
    contagem["pool_conflito_variante"] = int(pool["conflito"].sum())
    seed = int(cfg["seed"])
    holdout, sementes = separar_holdout(pool, float(cfg["holdout_fracao"]), seed)
    sementes = sementes.assign(cluster=atribuir_clusters(sementes, int(cfg["n_clusters"]), seed))
    g.exigir_sem_vazamento(
        g.checar_vazamento(
            [
                *sementes["descricao_a"],
                *sementes["descricao_b"],
                *holdout["descricao_a"],
                *holdout["descricao_b"],
            ],
            proibidos,
            limiar,
        )
    )
    limites = limites_do_holdout(holdout, vocab)

    rotacoes1 = montar_rotacoes_extend(sementes, cfg, template, tipos, "braco1")
    excluir_ids = set(pool["id_a"]) | set(pool["id_b"])
    excluir_textos = {normalizar(t) for t in [*pool["descricao_a"], *pool["descricao_b"]]}
    n_docs = int(cfg["braco2"]["lotes"]) * int(cfg["braco2"]["documentos_por_lote"])
    ancoras, cont_anc = selecionar_ancoras(
        produtos, excluir_ids, excluir_textos, proibidos, n_docs, seed, limiar, vocab
    )
    lotes2 = montar_lotes_generate(ancoras, sementes, cfg, vocab)

    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    colunas_pool = [
        "id_par",
        "id_a",
        "id_b",
        "descricao_a",
        "descricao_b",
        "und_val_a",
        "und_med_a",
        "und_val_b",
        "und_med_b",
        "sim_tok",
        "sim_car",
        "faixa",
        "classes",
        "conflito",
    ]
    holdout[colunas_pool].to_parquet(destino / "holdout.parquet", index=False)
    sementes[[*colunas_pool, "cluster"]].to_parquet(destino / "sementes.parquet", index=False)
    pool[pool["conflito"]][colunas_pool].to_parquet(
        destino / "excluidos_conflito.parquet", index=False
    )
    ancoras.to_parquet(destino / "ancoras.parquet", index=False)
    _gravar_json(destino / "braco1_rotacoes.json", rotacoes1)
    _gravar_json(destino / "braco2_lotes.json", lotes2)
    _gravar_json(destino / "limites.json", limites)
    _gravar_json(destino / "tipos.json", tipos)
    parametros = {
        "variaveis_ambiente": cfg["variaveis_ambiente"],
        "max_concurrent": cfg["max_concurrent"],
        "prompt_cache_options": cfg["prompt_cache_options"],
        "supports_temperature": cfg["supports_temperature"],
        "system_fixo": cfg["system_fixo"],
        "strict_context": cfg["braco2"]["strict_context"],
        "exemplos_por_documento": cfg["braco2"]["exemplos_por_documento"],
        "tetos_usd": {b: cfg[b]["teto_usd"] for b in BRACOS},
        "letra_match": _ft().rotulo_para_letra(template, "match"),
        "seed": seed,
    }
    _gravar_json(destino / "parametros_execucao.json", parametros)
    arquivos = sorted(p.name for p in destino.iterdir() if p.is_file())
    manifesto = {
        "adr": "ADR-0022 (piloto; só positivos de treino)",
        "data": datetime.date.today().isoformat(),
        "seed": seed,
        "contagens": {
            **contagem,
            **cont_anc,
            "pool_anotado": int(len(pool)),
            "holdout": int(len(holdout)),
            "sementes": int(len(sementes)),
            "faixas_pool": {
                k: int(v) for k, v in pool["faixa"].value_counts().sort_index().items()
            },
            "faixas_holdout": {
                k: int(v) for k, v in holdout["faixa"].value_counts().sort_index().items()
            },
            "faixas_sementes": {
                k: int(v) for k, v in sementes["faixa"].value_counts().sort_index().items()
            },
            "rotacoes_braco1": len(rotacoes1),
            "lotes_braco2": len(lotes2),
        },
        "sha256": {
            **{n: g.sha256_arquivo(destino / n) for n in arquivos},
            "config_arquivo": g.sha256_arquivo(caminho_config),
            "template": template["sha256"],
            **{k: g.sha256_arquivo(v) for k, v in f.items() if v.is_file()},
            "tail_manifest": g.sha256_arquivo(f["tail"] / "MANIFEST.sha256")
            if (f["tail"] / "MANIFEST.sha256").exists()
            else None,
        },
        "commit": g._commit_git(raiz),
        "checagem_final": 0,
    }
    _gravar_json(destino / "manifesto.json", manifesto)
    return manifesto


def preparar_braco3(caminho_config: Path, base: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Rotações do híbrido: 5 sementes + 5 sobreviventes do braço 2 (faixas A e B) por rotação."""
    raiz = Path(raiz).resolve()
    cfg = carregar_config(caminho_config)
    destino = _destino(base, raiz)
    alvo = destino / "entrada" / "braco3_rotacoes.json"
    if alvo.exists():
        raise FileExistsError(f"{alvo} já existe: não sobrescrevo")
    sobr2 = pd.read_parquet(destino / "avaliacao" / "sobreviventes_braco2.parquet")
    extra = (
        sobr2[sobr2["faixa"].isin(["A", "B"])]
        .rename(columns={"item": "id_par"})
        .reset_index(drop=True)
    )
    if extra.empty:
        raise ValueError("braço 2 sem sobreviventes nas faixas A e B: o híbrido não tem base")
    extra = extra.assign(cluster=range(len(extra)))
    sementes = pd.read_parquet(destino / "entrada" / "sementes.parquet")
    produtos = pd.read_parquet(_fontes(cfg, raiz)["produtos_treino"])
    tipos = tipos_do_treino(produtos, int(cfg["n_tipos"]))
    template = _ft().carregar_template(raiz / cfg["template"])
    rotacoes = montar_rotacoes_extend(sementes, cfg, template, tipos, "braco3", extra=extra)
    _gravar_json(alvo, rotacoes)
    manifesto_path = destino / "entrada" / "manifesto.json"
    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8"))
    manifesto["sha256"]["braco3_rotacoes.json"] = _g().sha256_arquivo(alvo)
    manifesto["contagens"]["rotacoes_braco3"] = len(rotacoes)
    manifesto["contagens"]["base_extra_braco3"] = int(len(extra))
    _gravar_json(manifesto_path, manifesto)
    return {"rotacoes": len(rotacoes), "base_extra": int(len(extra))}


# ════════════════════════════════════════════════════════════════════════════════════════════
# Avaliação de um braço (E/S)
# ════════════════════════════════════════════════════════════════════════════════════════════
def _positivo(registro: Mapping[str, Any]) -> tuple[str | None, str]:
    for campo in CAMPOS_POSITIVO:
        valor = registro.get(campo)
        if isinstance(valor, str):
            return valor, campo
    return None, ""


def formato_positivo_ok(texto: str | None) -> bool:
    if not isinstance(texto, str):
        return False
    limpo = texto.strip()
    return (
        8 <= len(limpo) <= 120
        and "\n" not in limpo
        and not limpo.startswith(("{", "["))
        and not limpo.endswith(("}", "]"))
    )


def pares_brutos_generate(
    lotes: Sequence[Mapping[str, Any]], dir_braco: Path, braco: str = "braco2"
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Pares (âncora, positivo) dos lotes já executados do braço 2; formato marcado por item."""
    docs = {d["id_produto"]: d for lote in lotes for d in lote["documentos"]}
    linhas: list[dict[str, Any]] = []
    info: Counter[str] = Counter()
    for lote in lotes:
        arq = dir_braco / f"saida_{lote['id']}.json"
        if not arq.exists():
            continue
        info["lotes"] += 1
        info["documentos"] += len(lote["documentos"])
        for k, ex in enumerate(json.loads(arq.read_text(encoding="utf-8"))["exemplos"]):
            doc = docs.get(str(ex.get("source_document_id")))
            if doc is None:
                info["sem_documento"] += 1
                continue
            texto, campo = _positivo(ex)
            if campo and campo != "positivo":
                info[f"campo_{campo}"] += 1
            linhas.append(
                {
                    "braco": braco,
                    "unidade": lote["id"],
                    "item": f"{lote['id']}_{k:03d}",
                    "id_ancora": doc["id_produto"],
                    "descricao_a": doc["descricao"],
                    "descricao_b": (texto or "").strip(),
                    "formato_ok": formato_positivo_ok(texto),
                    "textos_exemplo": list(doc["textos_exemplo"]),
                    "und_val_ancora": doc["und_val"],
                    "und_med_ancora": doc["und_med"],
                    "faixa_alvo": doc["faixa_alvo"],
                }
            )
    return pd.DataFrame(linhas), dict(info)


def pares_brutos_extend(
    rotacoes: Sequence[Mapping[str, Any]],
    dir_braco: Path,
    template: Mapping[str, Any],
    system: str,
    braco: str,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Pares dos exemplos do extend (formato do template, `assistant` = A); inválidos contam."""
    e = _e()
    letra = _ft().rotulo_para_letra(template, "match")
    linhas: list[dict[str, Any]] = []
    info: Counter[str] = Counter()
    for rot in rotacoes:
        arq = dir_braco / f"saida_{rot['id']}.json"
        if not arq.exists():
            continue
        info["rotacoes"] += 1
        exemplos = json.loads(arq.read_text(encoding="utf-8"))["exemplos"]
        pares, fmt = e.interpretar_gerados(exemplos, template, system)
        for chave, v in fmt.items():
            info[f"fmt_{chave}"] += int(v)
        validos = pares[pares["letra"] == letra].reset_index(drop=True)
        info["fmt_letra_b"] += int((pares["letra"] != letra).sum())
        for k, r in validos.iterrows():
            linhas.append(
                {
                    "braco": braco,
                    "unidade": rot["id"],
                    "item": f"{rot['id']}_{k:03d}",
                    "descricao_a": r["descricao_a"],
                    "descricao_b": r["descricao_b"],
                    "formato_ok": True,
                    "faixa_alvo": rot["faixa_alvo"],
                }
            )
        for k in range(int(fmt["n"]) - len(validos)):
            linhas.append(
                {
                    "braco": braco,
                    "unidade": rot["id"],
                    "item": f"{rot['id']}_inv{k:03d}",
                    "descricao_a": "",
                    "descricao_b": "",
                    "formato_ok": False,
                    "faixa_alvo": rot["faixa_alvo"],
                }
            )
    df = pd.DataFrame(linhas)
    if not df.empty:
        df["textos_exemplo"] = [[] for _ in range(len(df))]
        df["und_val_ancora"] = None
        df["und_med_ancora"] = None
        df["id_ancora"] = None
    return df, dict(info)


def custo_do_braco(dir_braco: Path) -> float | None:
    caminho = dir_braco / "registro_execucao.json"
    if not caminho.exists():
        return None
    etapas = json.loads(caminho.read_text(encoding="utf-8")).get("etapas", [])
    custos = [e.get("custo_usd") for e in etapas]
    if not custos or any(c is None for c in custos):
        return None
    return float(sum(custos))


def avaliar(
    caminho_config: Path,
    base: Path,
    braco: str,
    raiz: Path = _RAIZ,
    proibidos: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Filtros, métricas e gates de um braço; grava relatório, sobreviventes e descartes."""
    if braco not in BRACOS:
        raise ValueError(f"braço desconhecido: {braco!r}")
    raiz = Path(raiz).resolve()
    cfg = carregar_config(caminho_config)
    destino = _destino(base, raiz)
    entrada = destino / "entrada"
    dir_braco = destino / braco
    template = _ft().carregar_template(raiz / cfg["template"])
    f = _fontes(cfg, raiz)
    produtos = pd.read_parquet(f["produtos_treino"])
    vocab = Vocabulario.de_textos(produtos["descricao"], float(cfg["df_raro"]))
    tipos = json.loads((entrada / "tipos.json").read_text(encoding="utf-8"))
    limites = json.loads((entrada / "limites.json").read_text(encoding="utf-8"))
    sementes = pd.read_parquet(entrada / "sementes.parquet")
    textos_sementes = [*sementes["descricao_a"], *sementes["descricao_b"]]
    if braco == "braco2":
        unidades = json.loads((entrada / "braco2_lotes.json").read_text(encoding="utf-8"))
        brutos, info = pares_brutos_generate(unidades, dir_braco)
        n_pedidos = sum(
            len(u["documentos"]) for u in unidades if (dir_braco / f"saida_{u['id']}.json").exists()
        ) * int(cfg["braco2"]["exemplos_por_documento"])
    else:
        unidades = json.loads((entrada / f"{braco}_rotacoes.json").read_text(encoding="utf-8"))
        brutos, info = pares_brutos_extend(
            unidades, dir_braco, template, str(cfg["system_fixo"]), braco
        )
        n_pedidos = sum(
            int(u["n_unidades"]) for u in unidades if (dir_braco / f"saida_{u['id']}.json").exists()
        )
        if braco == "braco3":
            textos_sementes += [t for u in unidades for t in u["textos_base"]]
    if brutos.empty:
        raise ValueError(f"{braco}: nenhuma saída encontrada em {dir_braco}")
    proibidos = _carregar_proibidos(cfg, raiz) if proibidos is None else proibidos
    ctx = ContextoFiltro(
        vocab,
        cfg["lexico_variante"],
        proibidos,
        textos_sementes,
        float(cfg["limiar_quase_duplicata"]),
    )
    filtrado = aplicar_filtros(brutos, ctx)
    sobr = filtrado[filtrado["descarte"].isna()].reset_index(drop=True)
    exigir_sem_vazamento_final(sobr, ctx)
    filtrado = pd.concat(
        [
            anotar_metricas(filtrado[filtrado["descarte"].isna()], cfg, vocab, tipos),
            filtrado[filtrado["descarte"].notna()],
        ],
        ignore_index=True,
    )
    custo = custo_do_braco(dir_braco)
    metricas = metricas_braco(filtrado, cfg, limites, custo, n_pedidos)
    relatorio = {
        "braco": braco,
        **metricas,
        "info_leitura": info,
        "limites": limites,
        "data": datetime.date.today().isoformat(),
    }
    saida = destino / "avaliacao"
    saida.mkdir(parents=True, exist_ok=True, mode=0o700)
    sobr_m = filtrado[filtrado["descarte"].isna()].reset_index(drop=True)
    colunas = [
        "item",
        "unidade",
        "braco",
        "id_ancora",
        "descricao_a",
        "descricao_b",
        "faixa_alvo",
        "sim_tok",
        "sim_car",
        "faixa",
        "classes",
        "mais_raro",
        "tipo",
        "marca_proxy",
        "novidade",
    ]
    sobr_m[[c for c in colunas if c in sobr_m.columns]].to_parquet(
        saida / f"sobreviventes_{braco}.parquet", index=False
    )
    descartes = filtrado[filtrado["descarte"].notna()][
        ["item", "unidade", "descricao_a", "descricao_b", "descarte"]
    ]
    descartes.to_parquet(saida / f"descartes_{braco}.parquet", index=False)
    _gravar_json(saida / f"relatorio_{braco}.json", relatorio)
    return relatorio


# ════════════════════════════════════════════════════════════════════════════════════════════
# Planilha, apuração e decisão (E/S)
# ════════════════════════════════════════════════════════════════════════════════════════════
def gerar_planilha(caminho_config: Path, base: Path, raiz: Path = _RAIZ) -> Path:
    raiz = Path(raiz).resolve()
    cfg = carregar_config(caminho_config)
    destino = _destino(base, raiz)
    conf = destino / "conferencia"
    if (conf / "planilha_conferencia.csv").exists():
        raise FileExistsError(
            "planilha_conferencia.csv já existe: não sobrescrevo a sua conferência"
        )
    sobr = {
        b: pd.read_parquet(destino / "avaliacao" / f"sobreviventes_{b}.parquet")
        for b in BRACOS
        if (destino / "avaliacao" / f"sobreviventes_{b}.parquet").exists()
    }
    if not sobr:
        raise ValueError("nenhum braço avaliado: rode `avaliar` antes")
    holdout = pd.read_parquet(destino / "entrada" / "holdout.parquet")
    planilha, chave = montar_planilha_conferencia(sobr, holdout, cfg, int(cfg["seed"]))
    conf.mkdir(parents=True, exist_ok=True, mode=0o700)
    planilha.to_csv(conf / "planilha_conferencia.csv", sep=";", index=False)
    chave.to_csv(conf / "chave_conferencia.csv", sep=";", index=False)
    return conf / "planilha_conferencia.csv"


def apurar(base: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    destino = _destino(base, Path(raiz).resolve())
    conf = destino / "conferencia"
    planilha = pd.read_csv(
        conf / "planilha_conferencia.csv", sep=";", dtype=str, keep_default_na=False
    )
    chave = pd.read_csv(
        conf / "chave_conferencia.csv", sep=";", dtype={"item": int}, keep_default_na=False
    )
    planilha["item"] = planilha["item"].astype(int)
    resultado = apurar_conferencia(planilha, chave)
    _gravar_json(conf / "apuracao.json", resultado)
    return resultado


def decidir_arquivos(caminho_config: Path, base: Path, raiz: Path = _RAIZ) -> dict[str, Any]:
    """Recalcula a diversidade numa subamostra de tamanho comum e aplica `decidir`."""
    raiz = Path(raiz).resolve()
    cfg = carregar_config(caminho_config)
    destino = _destino(base, raiz)
    aval = destino / "avaliacao"
    relatorios, sobr = [], {}
    for b in BRACOS:
        if (aval / f"relatorio_{b}.json").exists():
            relatorios.append(
                json.loads((aval / f"relatorio_{b}.json").read_text(encoding="utf-8"))
            )
            sobr[b] = pd.read_parquet(aval / f"sobreviventes_{b}.parquet")
    if not relatorios:
        raise ValueError("nenhum relatório de braço")
    tamanhos_validos = [len(df) for df in sobr.values() if len(df)]
    n_sub = (
        min([*tamanhos_validos, int(cfg["decisao"]["n_subamostra_maximo"])])
        if tamanhos_validos
        else 0
    )
    o = _o()
    for r in relatorios:
        r["diversidade_bootstrap"] = diversidade_bootstrap(
            sobr[r["braco"]],
            n_sub,
            int(cfg["n_tipos"]),
            int(cfg["decisao"]["bootstraps"]),
            o.seed_derivada(int(cfg["seed"]), "bootstrap", r["braco"]),
        )
    apuracao = json.loads((destino / "conferencia" / "apuracao.json").read_text(encoding="utf-8"))
    decisao = {
        **decidir(relatorios, apuracao, cfg),
        "n_subamostra": n_sub,
        "data": datetime.date.today().isoformat(),
    }
    _gravar_json(destino / "decisao.json", decisao)
    return decisao


# ════════════════════════════════════════════════════════════════════════════════════════════
# CLI
# ════════════════════════════════════════════════════════════════════════════════════════════
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "subcomando",
        choices=["preparar", "preparar-braco3", "avaliar", "planilha", "apurar", "decidir"],
    )
    ap.add_argument("--base", required=True, type=Path, help="pasta do piloto, FORA do repositório")
    ap.add_argument("--config", type=Path, default=_RAIZ / "configs" / "piloto_sintetico_pxp.yaml")
    ap.add_argument("--braco", choices=BRACOS)
    a = ap.parse_args(argv)
    if a.subcomando == "preparar":
        resultado: Any = preparar(a.config, a.base)
    elif a.subcomando == "preparar-braco3":
        resultado = preparar_braco3(a.config, a.base)
    elif a.subcomando == "avaliar":
        if not a.braco:
            ap.error("avaliar exige --braco")
        r = avaliar(a.config, a.base, a.braco)
        resultado = {
            k: r[k]
            for k in ("braco", "n_brutos", "sobreviventes", "descartes", "gates", "custo_usd")
        }
    elif a.subcomando == "planilha":
        resultado = str(gerar_planilha(a.config, a.base))
    elif a.subcomando == "apurar":
        resultado = apurar(a.base)
    else:
        resultado = decidir_arquivos(a.config, a.base)
    print(json.dumps(resultado, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
