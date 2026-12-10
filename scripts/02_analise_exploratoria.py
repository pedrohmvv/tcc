#!/usr/bin/env python3
"""
02_analise_exploratoria.py — Análise exploratória da base ALTA (spec 001)
===========================================================================

Spec: specs/001-construcao-dataset-ground-truth/requirements.md
ADRs: 0006 (blocagem TF-IDF/BM25), 0007 (escopo do dicionário), 0011, 0012,
      0013, 0014 (produto × produto é a fatia principal; o dicionário, a secundária)

Objetivo:
    Caracterizar a base real de produtos coletados (heterogeneidade de
    descrições, cobertura do dicionário canônico, distribuição por fonte/
    localização) para embasar as decisões de blocagem e amostragem do
    conjunto de teste anotado manualmente.

Entradas:
    dados/processados/{produtos_limpos,dicionario_limpo}.parquet
        (base limpa gravada pelo script 01 — toda a EDA a descreve; ADR-0012)
    dados/brutos/todos_mercados_*.csv
        (só para `match_score`, sobre os brutos deduplicados pelo critério C1;
         uso (a) do ADR-0011)

Saídas:
    resultados/metricas/estatisticas_descritivas.csv    (tarefa 1.1.1)
    resultados/metricas/distribuicoes_categoricas.csv   (tarefa 1.1.1)
    resultados/metricas/taxonomia_ruido.csv              (tarefa 1.1.2)
    resultados/metricas/distribuicao_match_score.csv     (tarefa 1.1.3, ADR-0010)
    resultados/metricas/{comprimento_descricoes,ngramas,vocabulario,jaccard_lojas,
                         inversoes_ordem,formas_unidade,unidade_estruturada,exemplos_ruido,
                         candidatos_heterogeneidade}.csv (EDA textual)
    latex/tcc_artigo/tabelas/tab_*.tex  e  latex/tcc_artigo/figuras/fig_*.{png,tex}
    resultados/figuras/distribuicao_source.png           (tarefa 1.1.5)

Status: tarefa 1.1 (spec 001) implementada. Falta 1.1.7 — leitura e
interpretação dos números pelo autor (docs/plano_desenvolvimento.md).

Uso:
    uv run python scripts/02_analise_exploratoria.py
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, TypedDict

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402


class ContagensBasicas(TypedDict):
    """Contagens básicas exigidas por `main.tex` §4.7 (spec 001, tarefa 1.1.1)."""

    total_registros: int
    total_entradas_dicionario: int
    product_id_distintos: int
    descricoes_distintas: int
    numero_estabelecimentos: int
    taxa_sobreposicao_lojas: float
    distribuicao_source: dict[str, int]
    distribuicao_location: dict[str, int]
    distribuicao_estado: dict[str, int]


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

SEED = 42
DADOS_BRUTOS = Path("dados/brutos")
DADOS_PROCESSADOS = Path("dados/processados")
CONFIG_EDA = Path("configs/eda.yaml")
RESULTADOS_METRICAS = Path("resultados/metricas")
RESULTADOS_FIGURAS = Path("resultados/figuras")
LATEX_TABELAS = Path("latex/tcc_artigo/tabelas")
LATEX_FIGURAS = Path("latex/tcc_artigo/figuras")


def extrair_estado(location: str) -> str:
    """Extrai a sigla do estado do campo `location` (formato "UF, Cidade, Loja")."""
    if "," not in location:
        raise ValueError(f"location sem o formato esperado 'UF, Cidade, Loja': {location!r}")
    return location.split(",", 1)[0].strip()


# ── Taxonomia de ruído de PDV (spec 001, tarefa 1.1.2) ──────────────────────
#
# Quatro dimensões vêm de docs/protocolo_anotacao.md §3.2 (casos de MATCH):
# abreviação, inversão de ordem, unidade, tipografia. "Inversão de ordem" só
# é detectável comparando um par de descrições do mesmo produto (requer
# blocagem — tarefa 1.2) e por isso fica fora desta caracterização de
# descrição única; as outras três são heurísticas de regex validadas contra
# amostra real da base (ver diário de pesquisa).

_UNIDADE_COLADA_RE = re.compile(r"\d(?:ml|gr|kg|un|g|l)\b", re.IGNORECASE)
# Quantidade seguida de unidade, com ou sem espaço (definição do notebook 02_eda, §4.3): mais larga
# que `_UNIDADE_COLADA_RE`, que exige a unidade colada ao número.
_UNIDADE_NO_TEXTO_RE = re.compile(r"\d\s?(?:ml|gr|kg|und|un|lt|g|l)\b", re.IGNORECASE)
_CARACTERES_ACENTUADOS = set("áàâãéèêíìóòôõúùçÁÀÂÃÉÈÊÍÌÓÒÔÕÚÙÇ")
_ABREVIATURA_RE = re.compile(r"\b[A-Za-z]{1,3}/|\b[A-Za-z]{2,}\.")


def tem_unidade_colada(description: str) -> bool:
    """Detecta quantidade colada à unidade sem espaço (ex.: "92G", "660ml")."""
    return bool(_UNIDADE_COLADA_RE.search(description))


def esta_em_caixa_alta(description: str) -> bool:
    """Descrição inteiramente em maiúsculas — convenção de PDV que varia por loja."""
    letras = [c for c in description if c.isalpha()]
    return bool(letras) and all(c.isupper() for c in letras)


def esta_sem_acentuacao(description: str) -> bool:
    """Descrição sem nenhum caractere acentuado — indício de normalização/ruído de PDV."""
    tem_letra = any(c.isalpha() for c in description)
    tem_acento = any(c in _CARACTERES_ACENTUADOS for c in description)
    return tem_letra and not tem_acento


def normalizar_para_comparacao(texto: str) -> str:
    """Uppercase e remove acentos — comparação tolerante à variação de PDV."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sem_acento.upper().strip()


_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÿ0-9]+(?:[.,][0-9]+)?")


def tokenizar(texto: str, normalizar: bool = False) -> list[str]:
    """Tokeniza uma descrição, preservando números decimais (`1,35`, `0.9`) como um único token.

    `normalizar=True` aplica `normalizar_para_comparacao` antes de tokenizar
    (uppercase, sem acento) — usado para vocabulário/n-gramas comparáveis
    entre lojas; `normalizar=False` preserva o texto original, para exibir
    exemplos reais ao leitor.
    """
    texto_para_tokenizar = normalizar_para_comparacao(texto) if normalizar else texto
    return _TOKEN_RE.findall(texto_para_tokenizar)


def tem_abreviatura(description: str) -> bool:
    """Detecta marcas de abreviação/truncamento ("C/", "S/", "aprox.", "und.")."""
    return bool(_ABREVIATURA_RE.search(description))


class RuidoPDV(TypedDict):
    """Contagem de descrições por tipo de ruído de PDV (spec 001, tarefa 1.1.2)."""

    unidade_colada: int
    caixa_alta: int
    sem_acentuacao: int
    abreviatura: int


class DistribuicaoMatchScore(TypedDict):
    """Distribuição descritiva de `match_score` (spec 001, tarefa 1.1.3).

    ADR-0010: `match_score` só é lido aqui, e só para esta caracterização
    descritiva do estado atual do matching heurístico do ALTA — nunca como
    rótulo de anotação, supervisão distante ou treino.
    """

    contagem: int
    media: float
    desvio_padrao: float
    minimo: float
    maximo: float
    p25: float
    mediana: float
    p75: float


def caracterizar_match_score(df_produtos: pd.DataFrame) -> DistribuicaoMatchScore:
    """Caracteriza a distribuição de `match_score` (ADR-0010: contexto, nunca rótulo)."""
    serie = df_produtos["match_score"]
    return {
        "contagem": int(serie.count()),
        "media": float(serie.mean()),
        "desvio_padrao": float(serie.std()),
        "minimo": float(serie.min()),
        "maximo": float(serie.max()),
        "p25": float(serie.quantile(0.25)),
        "mediana": float(serie.quantile(0.5)),
        "p75": float(serie.quantile(0.75)),
    }


_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def formatar_decimal(valor: float, casas: int = 1) -> str:
    """Decimal com vírgula (`38,7`), como o texto do TCC; nada é arredondado além de `casas`."""
    return f"{valor:.{casas}f}".replace(".", ",")


def formatar_inteiro(valor: float) -> str:
    """Inteiro com ponto de milhar (`13.846`), como o texto do TCC."""
    return f"{int(round(float(valor))):,}".replace(",", ".")


class _FormatadorVirgula(mticker.ScalarFormatter):
    """Mesmo número de casas em todos os rótulos do eixo, com vírgula decimal (`0,05`, `0,10`)."""

    def __call__(self, x: float, pos: int | None = None) -> str:
        return super().__call__(x, pos).replace(".", ",")


def _eixo_com_virgula(eixo: Any) -> None:
    """Rótulos numéricos de um eixo ou barra de cor com vírgula decimal e casas fixas por eixo."""
    eixo.set_major_formatter(_FormatadorVirgula(useOffset=False))


def escapar_latex(texto: str) -> str:
    """Escapa caracteres especiais do LaTeX (`AGENTS.md` §4: preservar escapes)."""
    return "".join(_LATEX_ESCAPES.get(caractere, caractere) for caractere in texto)


class ComparacaoComprimentos(TypedDict):
    """Estatísticas descritivas de comprimento, bruto vs. dicionário (spec 001, EDA textual)."""

    caracteres_bruto: dict[str, float]
    caracteres_dicionario: dict[str, float]
    tokens_bruto: dict[str, float]
    tokens_dicionario: dict[str, float]


def comparar_comprimentos(
    df_produtos: pd.DataFrame, df_dicionario: pd.DataFrame
) -> ComparacaoComprimentos:
    """Compara o comprimento (caracteres e tokens) das descrições brutas com o dicionário.

    Evidencia a diferença de granularidade descritiva entre a base de PDV e
    o dicionário canônico (`main.tex`, "Variação de granularidade descritiva
    entre lojas").
    """
    caracteres_bruto = df_produtos["description"].str.len()
    caracteres_dicionario = df_dicionario["desc_alim"].str.len()
    tokens_bruto = df_produtos["description"].map(lambda texto: len(tokenizar(texto)))
    tokens_dicionario = df_dicionario["desc_alim"].map(lambda texto: len(tokenizar(texto)))
    return {
        "caracteres_bruto": caracteres_bruto.describe().to_dict(),
        "caracteres_dicionario": caracteres_dicionario.describe().to_dict(),
        "tokens_bruto": tokens_bruto.describe().to_dict(),
        "tokens_dicionario": tokens_dicionario.describe().to_dict(),
    }


_STOPWORDS_NGRAMAS = {"DE", "DA", "DO", "DOS", "DAS", "E", "COM", "EM", "C"}


def _marcas_de_ruido(descricao: str) -> list[str]:
    marcas = []
    if tem_unidade_colada(descricao):
        marcas.append("unidade colada")
    if esta_em_caixa_alta(descricao):
        marcas.append("caixa alta")
    if esta_sem_acentuacao(descricao):
        marcas.append("sem acentuação")
    if tem_abreviatura(descricao):
        marcas.append("abreviatura")
    return marcas


def _contem_subsequencia(tokens: list[str], ngrama: tuple[str, ...]) -> bool:
    tamanho = len(ngrama)
    return any(tuple(tokens[i : i + tamanho]) == ngrama for i in range(len(tokens) - tamanho + 1))


def contar_ngramas(
    df_produtos: pd.DataFrame, n: int, top_k: int = 10, seed: int = SEED
) -> list[dict[str, object]]:
    """Top-k n-gramas (tokens normalizados, sem stopwords mínimas) nas descrições de PDV.

    Cada linha traz uma descrição real que contém o n-grama (amostra
    determinística via `seed`) e quais detectores de ruído já existentes
    (spec 001, 1.1.2) disparam nessa descrição — não inventa exemplo novo,
    reaproveita os detectores já testados.
    """
    tokens_por_descricao = df_produtos["description"].map(
        lambda texto: [
            token for token in tokenizar(texto, normalizar=True) if token not in _STOPWORDS_NGRAMAS
        ]
    )
    contador: Counter[tuple[str, ...]] = Counter()
    for tokens in tokens_por_descricao:
        for i in range(len(tokens) - n + 1):
            contador[tuple(tokens[i : i + n])] += 1

    resultado: list[dict[str, object]] = []
    for ngrama, contagem in contador.most_common(top_k):
        mascara = tokens_por_descricao.map(
            lambda tokens, ng=ngrama: _contem_subsequencia(tokens, ng)
        )
        candidatos = df_produtos.loc[mascara, "description"]
        exemplo = str(candidatos.sample(1, random_state=seed).iloc[0]) if len(candidatos) else ""
        resultado.append(
            {
                "ngrama": " ".join(ngrama),
                "contagem": contagem,
                "exemplo": exemplo,
                "marca_ruido": ", ".join(_marcas_de_ruido(exemplo)) if exemplo else "-",
            }
        )
    return resultado


def _bloco_tabela_ngramas(titulo: str, label: str, linhas: list[dict[str, object]]) -> str:
    corpo = "\n".join(
        f"{escapar_latex(str(linha['ngrama']))} & "
        f"{formatar_inteiro(linha['contagem'])} & "  # type: ignore[arg-type]
        f"{escapar_latex(str(linha['marca_ruido']))} & {escapar_latex(str(linha['exemplo']))} \\\\"
        for linha in linhas
    )
    return (
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        f"\\caption{{{titulo}}}\n"
        f"\\label{{{label}}}\n"
        "\\small\n"
        "\\resizebox{\\textwidth}{!}{%\n"
        "\\begin{tabular}{lrll}\n"
        "\\toprule\n"
        "N-grama & Contagem & Ruído & Exemplo real \\\\\n"
        "\\midrule\n"
        f"{corpo}\n"
        "\\bottomrule\n"
        "\\end{tabular}%\n"
        "}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{table}\n"
    )


def gerar_tabela_ngramas_tex(
    unigramas: list[dict[str, object]],
    bigramas: list[dict[str, object]],
    trigramas: list[dict[str, object]],
    caminho: Path,
) -> None:
    """Escreve as três tabelas de n-gramas mais frequentes (EDA textual, item 2)."""
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        + _bloco_tabela_ngramas("Unigramas mais frequentes", "tab:ngramas-unigramas", unigramas)
        + "\n"
        + _bloco_tabela_ngramas("Bigramas mais frequentes", "tab:ngramas-bigramas", bigramas)
        + "\n"
        + _bloco_tabela_ngramas("Trigramas mais frequentes", "tab:ngramas-trigramas", trigramas)
    )
    caminho.write_text(conteudo, encoding="utf-8")


class Vocabulario(TypedDict):
    """Métricas de vocabulário e dispersão lexical (spec 001, EDA textual, item 4)."""

    tipos_brutos: int
    tipos_normalizados: int
    hapax: int
    dis_legomena: int
    tokens_exclusivos_uma_loja: int
    tokens_exclusivos_uma_loja_freq_min2: int
    vocabulario_dicionario: int
    tokens_dicionario_presentes_na_base: int
    fracao_cobertura_dicionario: float
    fracao_oov_bruto: float


def medir_vocabulario(df_produtos: pd.DataFrame, df_dicionario: pd.DataFrame) -> Vocabulario:
    """Mede tamanho de vocabulário, hapax/dis legomena, dispersão entre lojas e cobertura canônica.

    Sustenta o argumento de baixo recurso/especificidade de domínio: quanto
    do vocabulário é raro (hapax), exclusivo de uma única loja, ou fora do
    vocabulário do dicionário canônico (OOV).
    """
    tokens_brutos_por_descricao = df_produtos["description"].map(
        lambda texto: tokenizar(texto, normalizar=False)
    )
    tokens_normalizados_por_descricao = df_produtos["description"].map(
        lambda texto: tokenizar(texto, normalizar=True)
    )

    vocab_bruto: set[str] = set()
    for tokens in tokens_brutos_por_descricao:
        vocab_bruto.update(tokens)

    vocab_normalizado: Counter[str] = Counter()
    for tokens in tokens_normalizados_por_descricao:
        vocab_normalizado.update(tokens)

    hapax = sum(1 for frequencia in vocab_normalizado.values() if frequencia == 1)
    dis_legomena = sum(1 for frequencia in vocab_normalizado.values() if frequencia == 2)

    pares_token_fonte = (
        df_produtos.assign(_token=tokens_normalizados_por_descricao)[["source", "_token"]]
        .explode("_token")
        .dropna()
    )
    fontes_por_token = pares_token_fonte.groupby("_token")["source"].nunique()
    tokens_exclusivos = fontes_por_token[fontes_por_token == 1].index
    tokens_freq_min2 = {token for token, freq in vocab_normalizado.items() if freq >= 2}
    exclusivos_freq_min2 = sum(1 for token in tokens_exclusivos if token in tokens_freq_min2)

    vocab_dicionario: set[str] = set()
    for entrada in df_dicionario["desc_alim"]:
        vocab_dicionario.update(tokenizar(str(entrada), normalizar=True))

    presentes_na_base = vocab_dicionario & set(vocab_normalizado)
    fracao_cobertura = len(presentes_na_base) / len(vocab_dicionario) if vocab_dicionario else 0.0
    fracao_oov = 1 - (len(presentes_na_base) / len(vocab_normalizado)) if vocab_normalizado else 0.0

    return {
        "tipos_brutos": len(vocab_bruto),
        "tipos_normalizados": len(vocab_normalizado),
        "hapax": hapax,
        "dis_legomena": dis_legomena,
        "tokens_exclusivos_uma_loja": len(tokens_exclusivos),
        "tokens_exclusivos_uma_loja_freq_min2": exclusivos_freq_min2,
        "vocabulario_dicionario": len(vocab_dicionario),
        "tokens_dicionario_presentes_na_base": len(presentes_na_base),
        "fracao_cobertura_dicionario": fracao_cobertura,
        "fracao_oov_bruto": fracao_oov,
    }


def calcular_jaccard_entre_lojas(df_produtos: pd.DataFrame) -> pd.DataFrame:
    """Matriz de similaridade de Jaccard do vocabulário normalizado entre lojas (`source`).

    Mede a dispersão lexical entre lojas (spec 001, EDA textual, item 4):
    quanto menor a similaridade, mais cada rede usa um vocabulário próprio.
    """
    tokens_normalizados = df_produtos["description"].map(
        lambda texto: set(tokenizar(texto, normalizar=True))
    )
    vocab_por_loja = (
        df_produtos.assign(_tokens=tokens_normalizados)
        .groupby("source")["_tokens"]
        .apply(lambda grupos: set().union(*grupos))
    )
    fontes = sorted(vocab_por_loja.index)
    matriz = pd.DataFrame(index=fontes, columns=fontes, dtype=float)
    for fonte_a in fontes:
        for fonte_b in fontes:
            uniao = vocab_por_loja[fonte_a] | vocab_por_loja[fonte_b]
            intersecao = vocab_por_loja[fonte_a] & vocab_por_loja[fonte_b]
            matriz.loc[fonte_a, fonte_b] = len(intersecao) / len(uniao) if uniao else 0.0
    return matriz


def gerar_tabela_vocabulario_tex(vocabulario: Vocabulario, caminho: Path) -> None:
    """Escreve a tabela LaTeX de métricas de vocabulário do PDV (EDA textual, item 4).

    Só o vocabulário do PDV: as medidas contra o dicionário canônico continuam em
    `vocabulario.csv`, mas não vão para o texto (ADR-0023).
    """
    linhas_por_metrica: list[tuple[str, str]] = [
        ("Tipos (bruto, sensível a caixa/acento)", "tipos_brutos"),
        ("Tipos (normalizado)", "tipos_normalizados"),
        ("\\textit{Hapax legomena} (frequência 1)", "hapax"),
        ("\\textit{Dis legomena} (frequência 2)", "dis_legomena"),
        ("Tokens exclusivos de uma rede", "tokens_exclusivos_uma_loja"),
        (
            "Tokens exclusivos de uma rede, com frequência $\\geq$ 2",
            "tokens_exclusivos_uma_loja_freq_min2",
        ),
    ]
    linhas_tabela = "\n".join(
        f"{rotulo} & {formatar_inteiro(vocabulario[chave])} \\\\"  # type: ignore[literal-required]
        for rotulo, chave in linhas_por_metrica
    )
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\caption{Vocabulário e dispersão lexical entre redes}\n"
        "\\label{tab:vocabulario}\n"
        "\\small\n"
        "\\begin{tabular}{lr}\n"
        "\\toprule\n"
        "Métrica & Valor \\\\\n"
        "\\midrule\n"
        f"{linhas_tabela}\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{table}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


def anonimizar_redes(matriz: pd.DataFrame) -> pd.DataFrame:
    """Troca os nomes das redes por «Rede A», «Rede B»… na ordem alfabética dos nomes originais.

    Decisão do autor (2026-12-09, parecer item P54): a figura não identifica as redes. O CSV
    `jaccard_lojas.csv` mantém os nomes originais; só o rótulo da figura muda. A ordem das linhas e
    colunas segue a da matriz recebida.
    """
    nomes = sorted(set(matriz.index) | set(matriz.columns))
    if len(nomes) > 26:
        raise ValueError("anonimizar_redes suporta no máximo 26 redes (A–Z)")
    rotulos = {nome: f"Rede {chr(ord('A') + i)}" for i, nome in enumerate(nomes)}
    return matriz.rename(index=rotulos, columns=rotulos)


def gerar_figura_jaccard(matriz: pd.DataFrame, caminho: Path) -> None:
    """Gera o heatmap de Jaccard do vocabulário entre redes (anonimizadas, só triângulo inferior).

    A matriz é simétrica e a diagonal vale 1 por construção; por isso a figura mostra só os pares
    abaixo da diagonal (parecer, item P54, 2026-12-09). O CSV `jaccard_lojas.csv` segue completo.
    """
    matriz = anonimizar_redes(matriz)
    # A primeira linha e a última coluna não têm nenhuma célula abaixo da diagonal.
    matriz = matriz.iloc[1:, :-1]
    valores = matriz.to_numpy(dtype=float)
    n_linhas, n_colunas = valores.shape
    abaixo = np.tril(np.ones((n_linhas, n_colunas), dtype=bool), k=0)
    maximo = float(np.nanmax(valores[abaixo])) if abaixo.any() else 1.0
    vmax = float(np.ceil(round(maximo / 0.05, 9)) * 0.05)
    fig, ax = plt.subplots(figsize=(6.3, 5.4))
    im = ax.imshow(np.ma.masked_where(~abaixo, valores), cmap="viridis", vmin=0, vmax=vmax)
    ax.set_xticks(range(n_colunas))
    ax.set_xticklabels(matriz.columns, rotation=45, ha="right")
    ax.set_yticks(range(n_linhas))
    ax.set_yticklabels(matriz.index)
    for i in range(n_linhas):
        for j in range(n_colunas):
            if not abaixo[i, j]:
                continue
            ax.text(
                j,
                i,
                formatar_decimal(float(valores[i, j]), 2),
                ha="center",
                va="center",
                color="white" if valores[i, j] < vmax / 2 else "black",
                fontsize=10,
            )
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    barra = fig.colorbar(im, ax=ax, label="Jaccard")
    _eixo_com_virgula(barra.ax.yaxis)
    fig.tight_layout()
    fig.savefig(caminho, dpi=300)
    plt.close(fig)


def gerar_figura_jaccard_tex(caminho: Path, nome_arquivo_png: str) -> None:
    """Escreve o wrapper LaTeX da figura de Jaccard entre lojas."""
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{figure}[htbp]\n"
        "\\centering\n"
        "\\caption{Similaridade de Jaccard do vocabulário entre redes}\n"
        "\\label{fig:jaccard-lojas}\n"
        f"\\includegraphics[width=0.8\\textwidth]{{{nome_arquivo_png}}}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{figure}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


_FORMA_UNIDADE_RE = re.compile(r"\d(ml|gr|kg|und|un|lt|g|l)\b", re.IGNORECASE)
_CANONICAL_POR_FORMA = {
    "g": "grama",
    "gr": "grama",
    "ml": "mililitro",
    "kg": "quilograma",
    "l": "litro",
    "lt": "litro",
    "un": "unidade",
    "und": "unidade",
}


def contar_formas_de_unidade(df_produtos: pd.DataFrame) -> list[dict[str, object]]:
    """Conta grafias distintas (surface forms) de cada unidade de medida colada à quantidade.

    Evidencia a "representação alternativa de unidades de medida" citada em
    `main.tex` (ex.: grama grafado como g/G/GR/gr; reusa o mesmo padrão de
    `tem_unidade_colada`, mas aqui captura e conta a grafia observada em vez
    de só detectar presença).
    """
    contador: Counter[str] = Counter()
    for descricao in df_produtos["description"]:
        for correspondencia in _FORMA_UNIDADE_RE.finditer(str(descricao)):
            contador[correspondencia.group(1)] += 1

    return [
        {
            "unidade_canonica": _CANONICAL_POR_FORMA.get(forma.lower(), forma.lower()),
            "forma": forma,
            "contagem": contagem,
        }
        for forma, contagem in contador.most_common()
    ]


def _tokens_e_chave_multiconjunto(df_produtos: pd.DataFrame) -> pd.DataFrame:
    """`df_produtos` com colunas auxiliares `_chave` (multiconjunto ordenado) e `_ordem`."""
    tokens_por_descricao = df_produtos["description"].map(
        lambda texto: tokenizar(texto, normalizar=True)
    )
    return df_produtos.assign(
        _chave=tokens_por_descricao.map(lambda tokens: " ".join(sorted(tokens))),
        _ordem=tokens_por_descricao.map(lambda tokens: " ".join(tokens)),
    )


def detectar_inversoes_de_ordem(df_produtos: pd.DataFrame) -> dict[str, object]:
    """Taxa de grupos com o mesmo multiconjunto de tokens em ordem diferente entre lojas.

    Fecha a lacuna deixada em aberto na tarefa 1.1.2: a inversão de ordem só
    é observável comparando um par de descrições do mesmo produto, o que
    não exige a blocagem da tarefa 1.2 — basta agrupar pelo multiconjunto
    de tokens normalizados. Descrições idênticas repetidas em lojas
    diferentes (mesma ordem) não contam como inversão.
    """
    df_aux = _tokens_e_chave_multiconjunto(df_produtos)
    agrupado = df_aux.groupby("_chave").agg(
        n_ordens_distintas=("_ordem", "nunique"), n_fontes_distintas=("source", "nunique")
    )

    grupos_com_inversao = agrupado[
        (agrupado["n_ordens_distintas"] > 1) & (agrupado["n_fontes_distintas"] > 1)
    ]
    total_grupos = len(agrupado)
    taxa = len(grupos_com_inversao) / total_grupos if total_grupos else 0.0
    return {
        "grupos_totais": total_grupos,
        "grupos_com_inversao_entre_lojas": len(grupos_com_inversao),
        "taxa_inversao_entre_lojas": taxa,
    }


def _linhas_com_inversao(df_produtos: pd.DataFrame) -> pd.DataFrame:
    """Linhas de `df_produtos` (com `_chave`/`_ordem`) cujo grupo tem inversão entre lojas."""
    df_aux = _tokens_e_chave_multiconjunto(df_produtos)
    agrupado = df_aux.groupby("_chave").agg(
        n_ordens_distintas=("_ordem", "nunique"), n_fontes_distintas=("source", "nunique")
    )
    chaves_com_inversao = agrupado[
        (agrupado["n_ordens_distintas"] > 1) & (agrupado["n_fontes_distintas"] > 1)
    ].index
    return df_aux[df_aux["_chave"].isin(chaves_com_inversao)]


def _amostrar_ate(serie: pd.Series, n: int, seed: int) -> list[str]:
    if len(serie) == 0:
        return []
    return serie.sample(min(n, len(serie)), random_state=seed).tolist()


def selecionar_exemplos_ruido(
    df_produtos: pd.DataFrame, seed: int = SEED, n_por_tipo: int = 3
) -> list[dict[str, object]]:
    """Seleciona exemplos reais por tipo de ruído citado em `main.tex` (EDA textual, item 3).

    Reaproveita os detectores já testados (1.1.2) e o agrupamento por
    multiconjunto de tokens (inversão) — não inventa exemplo novo nem
    critério de detecção novo. `descricao_b` fica vazio para os tipos que
    não formam par (abreviação, tipografia).
    """
    exemplos: list[dict[str, object]] = []

    candidatos_abreviatura = df_produtos.loc[
        df_produtos["description"].map(tem_abreviatura), "description"
    ]
    for descricao in _amostrar_ate(candidatos_abreviatura, n_por_tipo, seed):
        exemplos.append({"tipo": "abreviação", "descricao_a": descricao, "descricao_b": ""})

    mascara_tipografia = df_produtos["description"].map(
        lambda texto: esta_sem_acentuacao(texto) or esta_em_caixa_alta(texto)
    )
    candidatos_tipografia = df_produtos.loc[mascara_tipografia, "description"]
    for descricao in _amostrar_ate(candidatos_tipografia, n_por_tipo, seed):
        exemplos.append({"tipo": "tipografia", "descricao_a": descricao, "descricao_b": ""})

    formas_por_unidade: dict[str, set[str]] = {}
    for linha in contar_formas_de_unidade(df_produtos):
        formas_por_unidade.setdefault(str(linha["unidade_canonica"]), set()).add(
            str(linha["forma"])
        )
    unidades_com_variacao = [
        unidade for unidade, formas in formas_por_unidade.items() if len(formas) > 1
    ]
    for unidade in unidades_com_variacao[:n_por_tipo]:
        forma_a, forma_b = sorted(formas_por_unidade[unidade])[:2]
        padrao_a = re.compile(rf"\d{re.escape(forma_a)}\b")
        padrao_b = re.compile(rf"\d{re.escape(forma_b)}\b")
        candidatos_a = df_produtos.loc[
            df_produtos["description"].map(lambda t, p=padrao_a: bool(p.search(t))), "description"
        ]
        candidatos_b = df_produtos.loc[
            df_produtos["description"].map(lambda t, p=padrao_b: bool(p.search(t))), "description"
        ]
        if len(candidatos_a) and len(candidatos_b):
            exemplos.append(
                {
                    "tipo": "unidade",
                    "descricao_a": candidatos_a.sample(1, random_state=seed).iloc[0],
                    "descricao_b": candidatos_b.sample(1, random_state=seed).iloc[0],
                }
            )

    df_inversao = _linhas_com_inversao(df_produtos)
    for _, grupo in list(df_inversao.groupby("_chave"))[:n_por_tipo]:
        ordens_distintas = grupo["_ordem"].unique()
        linha_a = grupo[grupo["_ordem"] == ordens_distintas[0]].sample(1, random_state=seed)
        linha_b = grupo[grupo["_ordem"] == ordens_distintas[1]].sample(1, random_state=seed)
        exemplos.append(
            {
                "tipo": "inversão",
                "descricao_a": linha_a["description"].iloc[0],
                "descricao_b": linha_b["description"].iloc[0],
            }
        )

    return exemplos


def gerar_tabela_exemplos_ruido_tex(exemplos: list[dict[str, object]], caminho: Path) -> None:
    """Escreve a tabela LaTeX de exemplos reais por tipo de ruído (EDA textual, item 3).

    Candidata a fundamentar a Tabela de heterogeneidade da Introdução — o
    autor decide depois se algum exemplo migra para lá.
    """
    # Nos tipos com uma só descrição (abreviação, tipografia) a célula da descrição ocupa as duas
    # colunas, em vez de deixar a "Descrição B" vazia.
    coluna_mesclada = ">{\\raggedright\\arraybackslash}p{123mm}"
    linhas_tabela = "\n".join(
        (
            f"{escapar_latex(str(exemplo['tipo']))} & "
            f"\\multicolumn{{2}}{{{coluna_mesclada}}}"
            f"{{{escapar_latex(str(exemplo['descricao_a']))}}} \\\\"
            if not str(exemplo["descricao_b"]).strip()
            else f"{escapar_latex(str(exemplo['tipo']))} & "
            f"{escapar_latex(str(exemplo['descricao_a']))} & "
            f"{escapar_latex(str(exemplo['descricao_b']))} \\\\"
        )
        for exemplo in exemplos
    )
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\caption{Exemplos reais por tipo de ruído de PDV}\n"
        "\\label{tab:exemplos-ruido}\n"
        "\\footnotesize\n"
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{23mm}"
        ">{\\raggedright\\arraybackslash}p{60.5mm}"
        ">{\\raggedright\\arraybackslash}p{60.5mm}}\n"
        "\\toprule\n"
        "Tipo de ruído & Descrição A & Descrição B \\\\\n"
        "\\midrule\n"
        f"{linhas_tabela}\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\nota{Em abreviação e tipografia o ruído aparece dentro de uma só descrição, que ocupa "
        "as duas colunas}\n"
        "\\end{table}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


def gerar_tabela_formas_unidade_tex(formas: list[dict[str, object]], caminho: Path) -> None:
    """Escreve a tabela LaTeX de grafias de unidade de medida (EDA textual, item 5)."""
    linhas_tabela = "\n".join(
        f"{escapar_latex(str(linha['unidade_canonica']))} & "
        f"\\texttt{{{escapar_latex(str(linha['forma']))}}} & "
        f"{formatar_inteiro(linha['contagem'])} \\\\"  # type: ignore[arg-type]
        for linha in formas
    )
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\caption{Grafias observadas por unidade de medida}\n"
        "\\label{tab:formas-unidade}\n"
        "\\small\n"
        "\\begin{tabular}{llr}\n"
        "\\toprule\n"
        "Unidade & Grafia & Contagem \\\\\n"
        "\\midrule\n"
        f"{linhas_tabela}\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{table}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


def _casas(chave: str) -> int:
    """Mínimo e máximo de contagens saem sem casa decimal; as demais estatísticas, com uma."""
    return 0 if chave in ("min", "max") else 1


def gerar_tabela_comprimentos_tex(comparacao: ComparacaoComprimentos, caminho: Path) -> None:
    """Escreve a tabela LaTeX de comprimento das descrições do PDV (EDA textual, item 1).

    Só as colunas do PDV; as do dicionário seguem em `comprimento_descricoes.csv`, fora do texto.
    """
    linhas_por_metrica = [
        ("Média", "mean"),
        ("Desvio-padrão", "std"),
        ("Mediana", "50%"),
        ("Mínimo", "min"),
        ("Máximo", "max"),
    ]
    linhas_tabela = "\n".join(
        f"{rotulo} & {formatar_decimal(comparacao['caracteres_bruto'][chave], _casas(chave))} & "
        f"{formatar_decimal(comparacao['tokens_bruto'][chave], _casas(chave))} \\\\"
        for rotulo, chave in linhas_por_metrica
    )
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\caption{Comprimento das descrições do PDV}\n"
        "\\label{tab:comprimento-descricoes}\n"
        "\\small\n"
        "\\begin{tabular}{lrr}\n"
        "\\toprule\n"
        "Estatística & Caracteres & Tokens \\\\\n"
        "\\midrule\n"
        f"{linhas_tabela}\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{table}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


def gerar_figura_comprimentos(df_produtos: pd.DataFrame, caminho: Path) -> None:
    """Gera os histogramas de comprimento (caracteres e tokens) das descrições do PDV."""
    caracteres = df_produtos["description"].str.len()
    tokens = df_produtos["description"].map(lambda texto: len(tokenizar(texto)))

    fig, (ax_caracteres, ax_tokens) = plt.subplots(1, 2, figsize=(6.3, 2.6))

    ax_caracteres.hist(caracteres, bins=np.arange(0, caracteres.max() + 5, 5), density=True)
    ax_caracteres.set_xlabel("Caracteres")
    ax_caracteres.set_ylabel("Densidade")
    _eixo_com_virgula(ax_caracteres.yaxis)

    ax_tokens.hist(tokens, bins=np.arange(tokens.min() - 0.5, tokens.max() + 1.5, 1), density=True)
    ax_tokens.set_xlabel("Tokens")
    ax_tokens.set_ylabel("Densidade")
    _eixo_com_virgula(ax_tokens.yaxis)

    fig.tight_layout()
    fig.savefig(caminho, dpi=300)
    plt.close(fig)


def gerar_figura_comprimentos_tex(caminho: Path, nome_arquivo_png: str) -> None:
    """Escreve o wrapper LaTeX (`figure` + `\\includegraphics`) da figura de comprimentos."""
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{figure}[htbp]\n"
        "\\centering\n"
        "\\caption{Comprimento das descrições do PDV}\n"
        "\\label{fig:comprimento-descricoes}\n"
        f"\\includegraphics[width=0.8\\textwidth]{{{nome_arquivo_png}}}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA}\n"
        "\\end{figure}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


_TAMANHO_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s?(kg|gr|ml|lt|und|un|g|l)\b", re.IGNORECASE)
_UNIDADE_BASE = {
    "kg": (1000.0, "g"),
    "g": (1.0, "g"),
    "gr": (1.0, "g"),
    "l": (1000.0, "ml"),
    "lt": (1000.0, "ml"),
    "ml": (1.0, "ml"),
    "un": (1.0, "un"),
    "und": (1.0, "un"),
}
COLUNAS_CANDIDATOS_SKU = [
    "id_par",
    "supermercado_a",
    "supermercado_b",
    "source_a",
    "source_b",
    "tamanho",
    "tokens_comuns",
]


def extrair_tamanho(descricao: str) -> tuple[float, str] | None:
    """Primeira quantidade com unidade da descrição, em unidade base (g, ml ou un).

    `1L`, `1000ML` e `0,9L`/`900ML` dão o mesmo valor, para comparar tamanhos entre lojas.
    Devolve `None` quando a descrição não traz quantidade com unidade.
    """
    correspondencia = _TAMANHO_RE.search(descricao)
    if correspondencia is None:
        return None
    fator, base = _UNIDADE_BASE[correspondencia.group(2).lower()]
    valor = float(correspondencia.group(1).replace(",", ".")) * fator
    return round(valor, 3), base


def _tokens_de_marca(descricao: str) -> set[str]:
    """Tokens candidatos a marca/variante: sem dígito e com ao menos 3 caracteres."""
    return {
        t
        for t in tokenizar(descricao, normalizar=True)
        if len(t) >= 3 and not any(c.isdigit() for c in t)
    }


def _listar_candidatos_mesmo_sku(df_produtos: pd.DataFrame, max_df: int) -> pd.DataFrame:
    """Todos os pares de lojas diferentes que podem ser o mesmo SKU escrito de formas diferentes.

    Heurística só para propor candidatos (o autor confirma o mérito): mesmo tamanho normalizado,
    ao menos 2 tokens raros em comum (frequência de documento <= `max_df`, indício de marca),
    texto normalizado diferente e multiconjunto de tokens diferente (descarta inversão pura).
    O bloqueio por tamanho e o índice invertido evitam comparar todos os pares.
    """
    base = (
        df_produtos[["description", "source"]]
        .assign(texto=lambda d: d["description"].map(normalizar_para_comparacao))
        .sort_values(["texto", "source", "description"], kind="stable")
        .drop_duplicates(["texto", "source"])
        .reset_index(drop=True)
    )
    marca_por_texto = {
        texto: _tokens_de_marca(descricao)
        for texto, descricao in zip(base["texto"], base["description"], strict=True)
    }
    frequencia_documento = Counter(t for tokens in marca_por_texto.values() for t in tokens)
    raros = {t for t, c in frequencia_documento.items() if c <= max_df}

    grupos: dict[tuple[float, str], list[int]] = defaultdict(list)
    for i, descricao in enumerate(base["description"]):
        tamanho = extrair_tamanho(descricao)
        if tamanho is not None:
            grupos[tamanho].append(i)

    linhas: dict[str, dict[str, object]] = {}
    for tamanho, indices in grupos.items():
        postagens: dict[str, list[int]] = defaultdict(list)
        for i in indices:
            for token in marca_por_texto[base.at[i, "texto"]] & raros:
                postagens[token].append(i)
        comuns: dict[tuple[int, int], set[str]] = defaultdict(set)
        for token, itens in postagens.items():
            for a, i in enumerate(itens):
                for j in itens[a + 1 :]:
                    if base.at[i, "source"] != base.at[j, "source"]:
                        comuns[(i, j)].add(token)
        for (i, j), tokens in comuns.items():
            texto_i, texto_j = base.at[i, "texto"], base.at[j, "texto"]
            if len(tokens) < 2 or texto_i == texto_j:
                continue
            if sorted(tokenizar(texto_i)) == sorted(tokenizar(texto_j)):
                continue
            a, b = sorted((i, j), key=lambda k: base.at[k, "source"])
            id_par = hashlib.sha1("||".join(sorted((texto_i, texto_j))).encode()).hexdigest()[:12]
            linhas.setdefault(
                id_par,
                {
                    "id_par": id_par,
                    "supermercado_a": base.at[a, "description"],
                    "supermercado_b": base.at[b, "description"],
                    "source_a": base.at[a, "source"],
                    "source_b": base.at[b, "source"],
                    "tamanho": f"{tamanho[0]:g} {tamanho[1]}",
                    "tokens_comuns": " ".join(sorted(tokens)),
                },
            )
    return (
        pd.DataFrame(list(linhas.values()), columns=COLUNAS_CANDIDATOS_SKU)
        .sort_values("id_par")
        .reset_index(drop=True)
    )


def _amostrar_candidatos(candidatos: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    if len(candidatos) <= n:
        return candidatos
    return candidatos.sample(n=n, random_state=seed).sort_values("id_par").reset_index(drop=True)


def selecionar_candidatos_mesmo_sku(
    df_produtos: pd.DataFrame, n: int = 20, seed: int = SEED, max_df: int = 50
) -> pd.DataFrame:
    """Amostra de até `n` pares candidatos a mesmo SKU entre lojas (determinística com `seed`)."""
    return _amostrar_candidatos(_listar_candidatos_mesmo_sku(df_produtos, max_df), n, seed)


def selecionar_exemplos_confirmados(
    candidatos: pd.DataFrame, confirmados: list[str]
) -> list[dict[str, str]]:
    """Pares que o autor confirmou como mesmo SKU (por `id_par`), no formato da tabela."""
    por_id = candidatos.set_index("id_par")
    desconhecidos = [i for i in confirmados if i not in por_id.index]
    if desconhecidos:
        raise ValueError(f"id_par confirmado(s) fora dos candidatos: {desconhecidos}")
    return [
        {
            "supermercado_a": str(por_id.at[i, "supermercado_a"]),
            "supermercado_b": str(por_id.at[i, "supermercado_b"]),
        }
        for i in confirmados
    ]


class ConfigEDA(TypedDict):
    seed: int
    n_candidatos_heterogeneidade: int
    heterogeneidade_confirmados: list[str]


def carregar_config_eda(caminho: Path) -> ConfigEDA:
    """Lê `configs/eda.yaml`; os `id_par` confirmados precisam vir entre aspas (texto)."""
    cfg = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    confirmados = cfg["heterogeneidade_confirmados"]
    if not isinstance(confirmados, list) or not all(isinstance(i, str) for i in confirmados):
        raise ValueError(
            f"heterogeneidade_confirmados em {caminho} deve ser uma lista de textos "
            "(coloque cada id_par entre aspas)"
        )
    return ConfigEDA(
        seed=int(cfg["seed"]),
        n_candidatos_heterogeneidade=int(cfg["n_candidatos_heterogeneidade"]),
        heterogeneidade_confirmados=confirmados,
    )


def gerar_figura_distribuicao_source(contagens: ContagensBasicas, caminho: Path) -> None:
    """Gera o gráfico de barras de registros por fonte/rede (spec 001, tarefa 1.1.5)."""
    distribuicao = contagens["distribuicao_source"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(list(distribuicao.keys()), list(distribuicao.values()))
    ax.set_xlabel("Fonte (rede)")
    ax.set_ylabel("Registros")
    ax.set_title("Distribuição de registros por fonte")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)


def gerar_tabela_heterogeneidade_tex(exemplos: list[dict[str, str]], caminho: Path) -> None:
    """Escreve a tabela LaTeX de pares do mesmo produto descritos de formas diferentes.

    Só recebe pares que o autor confirmou como mesmo SKU (ADR-0014); mantém o label
    consumido por `main.tex` via `\\input`.
    """
    linhas_tabela = "\n".join(
        f"{escapar_latex(exemplo['supermercado_a'])} & "
        f"{escapar_latex(exemplo['supermercado_b'])} \\\\"
        for exemplo in exemplos
    )
    conteudo = (
        "% Gerado automaticamente por scripts/02_analise_exploratoria.py — não editar à mão.\n"
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\caption{Exemplos do mesmo produto descrito de formas diferentes em lojas distintas}\n"
        "\\label{tab:heterogeneidade}\n"
        "\\small\n"
        "\\resizebox{\\textwidth}{!}{%\n"
        "\\begin{tabular}{ll}\n"
        "\\toprule\n"
        "\\textbf{Supermercado A} & \\textbf{Supermercado B} \\\\\n"
        "\\midrule\n"
        f"{linhas_tabela}\n"
        "\\bottomrule\n"
        "\\end{tabular}%\n"
        "}\n"
        "\\vspace{2mm}\n"
        "\\fonte{Elaborado pelo autor a partir de dados do projeto ALTA "
        "(pares conferidos pelo autor)}\n"
        "\\end{table}\n"
    )
    caminho.write_text(conteudo, encoding="utf-8")


def medir_unidade_estruturada(df_produtos: pd.DataFrame) -> dict[str, float | int]:
    """Ausência da unidade estruturada (`und_med`) e quanto dela se recupera pelo texto.

    Devolve o total de registros, quantos não têm `und_med`, a fração disso na base e, entre os
    ausentes, a fração cuja descrição traz quantidade com unidade (com ou sem espaço).
    """
    ausente = df_produtos["und_med"].isna()
    no_texto = df_produtos["description"].map(lambda d: bool(_UNIDADE_NO_TEXTO_RE.search(d)))
    n_ausentes = int(ausente.sum())
    return {
        "n_registros": len(df_produtos),
        "n_sem_und_med": n_ausentes,
        "fracao_sem_und_med": n_ausentes / len(df_produtos),
        "n_sem_und_med_com_unidade_no_texto": int((ausente & no_texto).sum()),
        "fracao_unidade_no_texto_entre_ausentes": (
            float((ausente & no_texto).sum() / n_ausentes) if n_ausentes else 0.0
        ),
    }


def caracterizar_ruido_pdv(df_produtos: pd.DataFrame) -> RuidoPDV:
    """Conta, por dimensão de ruído, quantas descrições brutas exibem o padrão."""
    descricoes = df_produtos["description"]
    return {
        "unidade_colada": int(descricoes.map(tem_unidade_colada).sum()),
        "caixa_alta": int(descricoes.map(esta_em_caixa_alta).sum()),
        "sem_acentuacao": int(descricoes.map(esta_sem_acentuacao).sum()),
        "abreviatura": int(descricoes.map(tem_abreviatura).sum()),
    }


def calcular_contagens_basicas(
    df_produtos: pd.DataFrame, df_dicionario: pd.DataFrame
) -> ContagensBasicas:
    """Calcula as contagens básicas da amostra.

    Não lê `codg_item`, `desc_ref` nem `match_score` — apenas os campos
    descritivos da coleta (ADR-0010 trata `match_score` à parte, tarefa 1.1.3).
    """
    estados = df_produtos["location"].map(extrair_estado)
    return {
        "total_registros": len(df_produtos),
        "total_entradas_dicionario": len(df_dicionario),
        "product_id_distintos": df_produtos["product_id"].nunique(),
        "descricoes_distintas": df_produtos["description"].nunique(),
        "numero_estabelecimentos": df_produtos["location"].nunique(),
        "taxa_sobreposicao_lojas": estimar_sobreposicao_entre_lojas(df_produtos),
        "distribuicao_source": df_produtos["source"].value_counts().to_dict(),
        "distribuicao_location": df_produtos["location"].value_counts().to_dict(),
        "distribuicao_estado": estados.value_counts().to_dict(),
    }


def estimar_sobreposicao_entre_lojas(df_produtos: pd.DataFrame) -> float:
    """Taxa ingênua de sobreposição de produtos entre lojas (`main.tex` §4.7).

    Mede a fração de descrições normalizadas (texto exato, sem blocagem)
    que aparecem em mais de uma fonte (`source`). **Isto subestima a
    sobreposição real de produtos**: o mesmo produto físico raramente tem
    texto idêntico entre lojas — é exatamente o problema de heterogeneidade
    que motiva este TCC. A blocagem da tarefa 1.2 (TF-IDF/BM25) dá uma
    estimativa melhor; este número é só o piso ingênuo exigido pela
    proposta antes da blocagem existir.
    """
    descricoes_normalizadas = df_produtos["description"].map(normalizar_para_comparacao)
    fontes_por_descricao = df_produtos.groupby(descricoes_normalizadas)["source"].nunique()
    if len(fontes_por_descricao) == 0:
        return 0.0
    return float((fontes_por_descricao > 1).sum() / len(fontes_por_descricao))


def carregar_produtos(diretorio_brutos: Path) -> pd.DataFrame:
    """Localiza e carrega o CSV de produtos coletados (ver `01_coleta_dados.py`)."""
    candidatos = sorted(diretorio_brutos.glob("todos_mercados_*.csv"))
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhum arquivo 'todos_mercados_*.csv' encontrado em {diretorio_brutos}/."
        )
    return pd.read_csv(candidatos[-1])


def carregar_dicionario(diretorio_brutos: Path) -> pd.DataFrame:
    """Carrega o dicionário canônico ALTA."""
    return pd.read_csv(diretorio_brutos / "dicionario_canonico.csv", sep=";")


def carregar_base_limpa(diretorio_processados: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Carrega a base limpa gravada pelo script 01 (ADR-0012): produtos e dicionário."""
    return (
        pd.read_parquet(diretorio_processados / "produtos_limpos.parquet"),
        pd.read_parquet(diretorio_processados / "dicionario_limpo.parquet"),
    )


def _salvar_contagens_escalares(contagens: ContagensBasicas, caminho: Path) -> None:
    linhas = [
        {"metrica": "total_registros", "valor": contagens["total_registros"]},
        {
            "metrica": "total_entradas_dicionario",
            "valor": contagens["total_entradas_dicionario"],
        },
        {"metrica": "product_id_distintos", "valor": contagens["product_id_distintos"]},
        {"metrica": "descricoes_distintas", "valor": contagens["descricoes_distintas"]},
        {"metrica": "numero_estabelecimentos", "valor": contagens["numero_estabelecimentos"]},
        {
            "metrica": "taxa_sobreposicao_lojas",
            "valor": contagens["taxa_sobreposicao_lojas"],
        },
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_inversoes_ordem(resultado: dict[str, object], caminho: Path) -> None:
    linhas = [{"metrica": chave, "valor": valor} for chave, valor in resultado.items()]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_vocabulario(vocabulario: Vocabulario, caminho: Path) -> None:
    linhas = [{"metrica": chave, "valor": valor} for chave, valor in vocabulario.items()]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_ngramas(
    unigramas: list[dict[str, object]],
    bigramas: list[dict[str, object]],
    trigramas: list[dict[str, object]],
    caminho: Path,
) -> None:
    linhas = [
        {"n": n, **linha}
        for n, grupo in ((1, unigramas), (2, bigramas), (3, trigramas))
        for linha in grupo
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_comparacao_comprimentos(comparacao: ComparacaoComprimentos, caminho: Path) -> None:
    series: list[tuple[str, dict[str, float]]] = [
        ("caracteres_bruto", comparacao["caracteres_bruto"]),
        ("caracteres_dicionario", comparacao["caracteres_dicionario"]),
        ("tokens_bruto", comparacao["tokens_bruto"]),
        ("tokens_dicionario", comparacao["tokens_dicionario"]),
    ]
    linhas = [
        {"serie": nome_serie, "metrica": metrica, "valor": valor}
        for nome_serie, serie in series
        for metrica, valor in serie.items()
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_match_score(distribuicao: DistribuicaoMatchScore, caminho: Path) -> None:
    linhas = [
        {"metrica": "contagem", "valor": distribuicao["contagem"]},
        {"metrica": "media", "valor": distribuicao["media"]},
        {"metrica": "desvio_padrao", "valor": distribuicao["desvio_padrao"]},
        {"metrica": "minimo", "valor": distribuicao["minimo"]},
        {"metrica": "maximo", "valor": distribuicao["maximo"]},
        {"metrica": "p25", "valor": distribuicao["p25"]},
        {"metrica": "mediana", "valor": distribuicao["mediana"]},
        {"metrica": "p75", "valor": distribuicao["p75"]},
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_ruido_pdv(ruido: RuidoPDV, total_registros: int, caminho: Path) -> None:
    contagens_por_categoria: list[tuple[str, int]] = [
        ("unidade_colada", ruido["unidade_colada"]),
        ("caixa_alta", ruido["caixa_alta"]),
        ("sem_acentuacao", ruido["sem_acentuacao"]),
        ("abreviatura", ruido["abreviatura"]),
    ]
    linhas = [
        {"categoria": categoria, "contagem": contagem, "fracao": contagem / total_registros}
        for categoria, contagem in contagens_por_categoria
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def _salvar_distribuicoes(contagens: ContagensBasicas, caminho: Path) -> None:
    dimensoes: dict[str, dict[str, int]] = {
        "source": contagens["distribuicao_source"],
        "location": contagens["distribuicao_location"],
        "estado": contagens["distribuicao_estado"],
    }
    linhas = [
        {"dimensao": dimensao, "categoria": categoria, "contagem": contagem}
        for dimensao, distribuicao in dimensoes.items()
        for categoria, contagem in distribuicao.items()
    ]
    pd.DataFrame(linhas).to_csv(caminho, index=False)


def estatisticas_descritivas(
    diretorio_processados: Path,
    diretorio_brutos: Path = DADOS_BRUTOS,
    diretorio_saida: Path = RESULTADOS_METRICAS,
    diretorio_latex_tabelas: Path = LATEX_TABELAS,
    diretorio_figuras: Path = RESULTADOS_FIGURAS,
    diretorio_latex_figuras: Path = LATEX_FIGURAS,
    caminho_config: Path = CONFIG_EDA,
) -> ContagensBasicas:
    """Calcula e persiste as estatísticas descritivas da base limpa (spec 001; ADR-0012).

    `match_score` não existe na base limpa (ADR-0011): é lido dos brutos,
    deduplicados pelo mesmo critério C1 da limpeza, para cobrir os mesmos
    registros que o restante da EDA.
    """
    df_produtos, df_dicionario = carregar_base_limpa(diretorio_processados)
    brutos_deduplicados = carregar_produtos(diretorio_brutos).drop_duplicates(keep="first")
    contagens = calcular_contagens_basicas(df_produtos, df_dicionario)
    ruido = caracterizar_ruido_pdv(df_produtos)
    distribuicao_match_score = caracterizar_match_score(brutos_deduplicados)
    config = carregar_config_eda(caminho_config)
    candidatos_sku = _listar_candidatos_mesmo_sku(df_produtos, max_df=50)
    amostra_candidatos_sku = _amostrar_candidatos(
        candidatos_sku, config["n_candidatos_heterogeneidade"], config["seed"]
    )
    exemplos_heterogeneidade = selecionar_exemplos_confirmados(
        candidatos_sku, config["heterogeneidade_confirmados"]
    )
    comparacao_comprimentos = comparar_comprimentos(df_produtos, df_dicionario)
    unigramas = contar_ngramas(df_produtos, n=1, top_k=10)
    bigramas = contar_ngramas(df_produtos, n=2, top_k=10)
    trigramas = contar_ngramas(df_produtos, n=3, top_k=10)
    vocabulario = medir_vocabulario(df_produtos, df_dicionario)
    jaccard_lojas = calcular_jaccard_entre_lojas(df_produtos)
    inversoes_ordem = detectar_inversoes_de_ordem(df_produtos)
    formas_unidade = contar_formas_de_unidade(df_produtos)
    exemplos_ruido = selecionar_exemplos_ruido(df_produtos)
    unidade_estruturada = medir_unidade_estruturada(df_produtos)

    diretorio_saida.mkdir(parents=True, exist_ok=True)
    _salvar_contagens_escalares(contagens, diretorio_saida / "estatisticas_descritivas.csv")
    _salvar_distribuicoes(contagens, diretorio_saida / "distribuicoes_categoricas.csv")
    _salvar_ruido_pdv(ruido, contagens["total_registros"], diretorio_saida / "taxonomia_ruido.csv")
    _salvar_match_score(distribuicao_match_score, diretorio_saida / "distribuicao_match_score.csv")
    _salvar_comparacao_comprimentos(
        comparacao_comprimentos, diretorio_saida / "comprimento_descricoes.csv"
    )
    _salvar_ngramas(unigramas, bigramas, trigramas, diretorio_saida / "ngramas.csv")
    _salvar_vocabulario(vocabulario, diretorio_saida / "vocabulario.csv")
    jaccard_lojas.to_csv(diretorio_saida / "jaccard_lojas.csv")
    _salvar_inversoes_ordem(inversoes_ordem, diretorio_saida / "inversoes_ordem.csv")
    pd.DataFrame(formas_unidade).to_csv(diretorio_saida / "formas_unidade.csv", index=False)
    pd.DataFrame(exemplos_ruido).to_csv(diretorio_saida / "exemplos_ruido.csv", index=False)
    pd.DataFrame([unidade_estruturada]).to_csv(
        diretorio_saida / "unidade_estruturada.csv", index=False
    )
    amostra_candidatos_sku.to_csv(diretorio_saida / "candidatos_heterogeneidade.csv", index=False)

    diretorio_latex_tabelas.mkdir(parents=True, exist_ok=True)
    if exemplos_heterogeneidade:
        gerar_tabela_heterogeneidade_tex(
            exemplos_heterogeneidade, diretorio_latex_tabelas / "tab_heterogeneidade_exemplos.tex"
        )
    else:
        logger.warning(
            "Nenhum par confirmado em %s: a tabela de heterogeneidade não foi regenerada. "
            "Confira os candidatos em %s e liste os id_par.",
            caminho_config,
            diretorio_saida / "candidatos_heterogeneidade.csv",
        )
    gerar_tabela_comprimentos_tex(
        comparacao_comprimentos, diretorio_latex_tabelas / "tab_comprimento_descricoes.tex"
    )
    gerar_tabela_ngramas_tex(
        unigramas, bigramas, trigramas, diretorio_latex_tabelas / "tab_ngramas.tex"
    )
    gerar_tabela_vocabulario_tex(vocabulario, diretorio_latex_tabelas / "tab_vocabulario.tex")
    gerar_tabela_formas_unidade_tex(
        formas_unidade, diretorio_latex_tabelas / "tab_formas_unidade.tex"
    )
    gerar_tabela_exemplos_ruido_tex(
        exemplos_ruido, diretorio_latex_tabelas / "tab_exemplos_ruido.tex"
    )

    diretorio_figuras.mkdir(parents=True, exist_ok=True)
    gerar_figura_distribuicao_source(contagens, diretorio_figuras / "distribuicao_source.png")

    diretorio_latex_figuras.mkdir(parents=True, exist_ok=True)
    gerar_figura_comprimentos(
        df_produtos, diretorio_latex_figuras / "fig_comprimento_descricoes.png"
    )
    gerar_figura_comprimentos_tex(
        diretorio_latex_figuras / "fig_comprimento_descricoes.tex", "fig_comprimento_descricoes.png"
    )
    gerar_figura_jaccard(jaccard_lojas, diretorio_latex_figuras / "fig_jaccard_lojas.png")
    gerar_figura_jaccard_tex(
        diretorio_latex_figuras / "fig_jaccard_lojas.tex", "fig_jaccard_lojas.png"
    )

    logger.info(
        "EDA: %d registros, %d entradas no dicionário, %d pares de heterogeneidade confirmados. "
        "Estatísticas em %s, tabelas em %s, figuras em %s",
        contagens["total_registros"],
        contagens["total_entradas_dicionario"],
        len(exemplos_heterogeneidade),
        diretorio_saida,
        diretorio_latex_tabelas,
        diretorio_latex_figuras,
    )
    return contagens


def main() -> None:
    estatisticas_descritivas(
        DADOS_PROCESSADOS,
        DADOS_BRUTOS,
        RESULTADOS_METRICAS,
        LATEX_TABELAS,
        RESULTADOS_FIGURAS,
        LATEX_FIGURAS,
    )


if __name__ == "__main__":
    main()
