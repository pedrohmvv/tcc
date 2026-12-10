#!/usr/bin/env python3
"""
06_avaliacao_exportacao.py — Avaliação final e exportação para LaTeX (spec 004)
=================================================================================

Spec: specs/004-avaliacao-e-ablacao/requirements.md
Plano: specs/004-avaliacao-e-ablacao/plano-harness.md
ADRs: 0008 (McNemar), 0013, 0014, 0018 (adjudicação), 0019, 0020

Objetivo:
    Consolidar as predições já congeladas (baselines lexicais do 04 e, quando existirem,
    `cross_encoder_lora` e `llama_zero_shot` do 05), compará-las no teste produto × produto com o
    harness congelado (McNemar, ΔF1 ponderado com IC, relato por estrato, sensibilidades), e
    exportar toda tabela e figura de resultado para `latex/tcc_artigo/`. Nenhum número entra à mão
    no `.tex`; nenhuma métrica é reimplementada aqui (só funções de `harness_avaliacao.py`).

Entradas (só leitura):
    configs/{avaliacao,exportacao_resultados}.yaml, configs/congelamento_avaliacao.json
    configs/congelamento_avaliacao_pxp_{metodo}.json (um por método do 05, quando existir)
    dados/processados/teste_pxp.parquet, resultados/metricas/{teste_pxp_resumo,limiares_pxp,
        validacao_pxp_por_estrato,kappa_reteste_pxp,tail_benchmark_*}.csv
    resultados/predicoes/produto_produto_{teste,tail_benchmark}_{metodo}.parquet
    resultados/treino/{limiar_pxp_{metodo},curvas_pxp_{task},run_pxp_{task}}.{csv,json}
    dados/brutos/tail/ (só para recalcular a TAIL com o modelo; fora do git)

Saídas (allowlist fechada; nunca apaga arquivo):
    latex/tcc_artigo/tabelas/tab_*.tex, latex/tcc_artigo/figuras/fig_*.{png,tex}
    resultados/metricas/avaliacao_*.csv, resultados/relatorios/exportacao_06.json

Fases (por dependência de dado): 1 = só baselines; 2 = `cross_encoder_lora`/`llama_zero_shot`
(entram sozinhos quando o registro por método e as predições existirem, sem mudar código);
3 = ablação (só com variantes presentes; senão nada é gerado). A fatia produto × dicionário
(T15) não tem teste nem adaptador: o 06 a registra como ausente e não gera arquivo dela.

Viés: o 06 nunca escolhe limiar nem método olhando o teste. Usa os limiares congelados, recusa
rodar se um registro de congelamento não bater (inclusive `configs/congelamento_exportacao.json`,
obrigatório assim que existir predição de modelo no teste ou na TAIL), escolhe a referência
pelo F1 da VALIDAÇÃO e a grade do pipeline progressivo vem fixa de
`configs/exportacao_resultados.yaml`.

Uso:
    uv run python scripts/06_avaliacao_exportacao.py [--raiz DIR]
"""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import logging
import os
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _carregar_script(nome_arquivo: str) -> ModuleType:
    """Carrega outro script numerado (sem duplicar código), como o 04 e o 05 fazem."""
    spec = importlib.util.spec_from_file_location(
        nome_arquivo, Path(__file__).resolve().parent / nome_arquivo
    )
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


baselines = _carregar_script("04_baselines.py")
harness = baselines.harness  # a MESMA instância do 04 (classes e exceções compartilhadas)
construcao = baselines.construcao
eda = _carregar_script("02_analise_exploratoria.py")
escapar_latex = eda.escapar_latex
# Baseline externo `gpt-6-luna` (spec 002 RF6): o validador do contrato do parquet e o hash do
# pré-registro vêm do script auxiliar, sem duplicar código (o sha dele entra no registro da
# exportação).
luna = _carregar_script("baseline_llm_luna.py")

# ── Constantes: caminhos (relativos à raiz), vocabulário e allowlist de saídas ───────────────────
FATIA = "produto_produto"
ADAPTADOR = "pxp"
CONFIG_AVALIACAO = Path("configs/avaliacao.yaml")
CONFIG_EXPORTACAO = Path("configs/exportacao_resultados.yaml")
REGISTRO_AVALIACAO = Path("configs/congelamento_avaliacao.json")
REGISTRO_EXPORTACAO = Path("configs/congelamento_exportacao.json")
# Registro e pré-registro do Luna: FORA do padrão `congelamento_avaliacao_pxp_*`, que
# `descobrir_metodos` trata como método do harness (e recusa sufixo fora de `METODOS_VALIDOS`).
REGISTRO_LUNA = Path("configs/congelamento_baseline_externo_pxp_gpt_6_luna.json")
CONFIG_LUNA = Path("configs/baseline_llm_luna.yaml")
SCRIPT_06 = Path("scripts/06_avaliacao_exportacao.py")
TESTE = Path("dados/processados/teste_pxp.parquet")
# Classificação manual dos erros do LoRA (apêndice C): insumos privados do autor, ignorados pelo git
# (`dados/processados/*`). Só o `.tex` gerado é versionado.
ANOTACOES_ERROS = Path("dados/processados/anotacoes_erros_lora_pxp.csv")
TAXONOMIA_ERROS = Path("dados/processados/taxonomia_erros_lora_pxp.csv")
METRICAS = Path("resultados/metricas")
PREDICOES = Path("resultados/predicoes")
TREINO = Path("resultados/treino")
RELATORIOS = Path("resultados/relatorios")
DADOS_TAIL = Path("dados/brutos/tail")
LATEX_TABELAS = Path("latex/tcc_artigo/tabelas")
LATEX_FIGURAS = Path("latex/tcc_artigo/figuras")
RESUMO_TESTE = METRICAS / "teste_pxp_resumo.csv"
LIMIARES = METRICAS / "limiares_pxp.csv"
VALIDACAO_POR_ESTRATO = METRICAS / "validacao_pxp_por_estrato.csv"
KAPPA = METRICAS / "kappa_reteste_pxp.csv"
TAIL_METRICAS_04 = METRICAS / "tail_benchmark_metricas.csv"
TAIL_MCNEMAR_04 = METRICAS / "tail_benchmark_mcnemar.csv"
N_TAIL = 1200

METODOS_ORDEM = (
    "cross_encoder_lora",
    "llama_zero_shot",
    "gpt_6_luna",
    "tfidf",
    "bm25",
    "levenshtein",
    "jaccard",
)
NOMES_METODOS = {
    "cross_encoder_lora": "Cross-Encoder (LoRA)",
    # Nome interno "llama_zero_shot" é histórico (ADR-0002, Llama 3.2 3B); o modelo real, desde
    # o ADR-0025, é o Qwen/Qwen3.5-2B (confirmado no `model_id` de toda saída de inferência).
    # Corrigido em 2026-12-03: o nome de exibição tinha ficado "LLaMA zero-shot" por engano.
    "llama_zero_shot": "Qwen zero-shot",
    "gpt_6_luna": "GPT-6 Luna (zero-shot)",
    "tfidf": "TF-IDF",
    "bm25": "BM25",
    "levenshtein": "Levenshtein",
    "jaccard": "Jaccard",
    "embeddings_genericos": "Embeddings genéricos",
}
# Nomes nas tabelas e legendas (LaTeX); os rótulos das figuras do matplotlib usam NOMES_METODOS.
NOMES_METODOS_TEX = {
    **NOMES_METODOS,
    "llama_zero_shot": "Qwen \\textit{zero-shot}",
    "gpt_6_luna": "GPT-6 Luna (\\textit{zero-shot})",
}
NOMES_EXTERNOS_TAIL = {
    "gemini_weighted": "Gemini (TAIL)",
    "gpt_weighted": "GPT (TAIL)",
    "deepseek_weighted": "DeepSeek (TAIL)",
    "tfidf_palavra": "TF-IDF palavra (TAIL)",
    "tfidf_caractere": "TF-IDF caractere (TAIL)",
}
NOMES_ESTRATOS = {
    "digito_divergente": "dígito divergente",
    "texto_identico": "texto idêntico",
}
NOMES_VERSAO = {"com_adjudicacao": "com adjudicação", "sem_adjudicacao": "sem adjudicação"}
NOMES_ESCOPO = {"todos_os_estratos": "todos os estratos", "score_minimo_0_5": "score $\\geq$ 0,5"}
NOMES_VERSAO_TAIL = {"completo": "conjunto completo", "sem_pares_de_sufixo": "sem pares de sufixo"}
# Rótulo de exibição das variantes da ablação (o nome do dado, nos CSVs, não muda).
NOMES_VARIANTE_ABLACAO = {
    "sem_tail": "sem os dados da TAIL",
    "sem_sintetico": "sem os positivos sintéticos",
}
CATEGORIAS_ERRO = ("unidade", "abreviacao", "outro")
NOMES_CATEGORIA_ERRO = {
    "unidade": "unidade ou tamanho divergente",
    "abreviacao": "abreviação",
    "outro": "outro (marca, categoria ou sem heurística)",
}

TABELAS = (
    "tab_composicao_teste_pxp",
    "tab_kappa_reteste_pxp",
    "tab_resultados_teste_pxp",
    "tab_teste_por_estrato_pxp",
    "tab_sensibilidade_teste_pxp",
    "tab_mcnemar_pxp",
    "tab_mcnemar_luna_zero_shot_pxp",
    "tab_mcnemar_por_estrato_pxp",
    "tab_limiares_validacao_pxp",
    "tab_validacao_por_estrato_pxp",
    "tab_execucao_treino_pxp",
    "tab_pipeline_progressivo_pxp",
    "tab_taxonomia_erros_pxp",
    "tab_exemplos_erros_pxp",
    "tab_tail_metricas",
    "tab_tail_mcnemar",
    "tab_ablacao_pxp",
)
FIGURAS = (
    "fig_f1_ic_pxp",
    "fig_delta_f1_pxp",
    "fig_pipeline_progressivo_pxp",
    "fig_curvas_treino_pxp",
)
CSVS = (
    "avaliacao_pxp_ponderado",
    "avaliacao_pxp_por_estrato",
    "avaliacao_pxp_mcnemar",
    "avaliacao_pxp_mcnemar_luna_zero_shot",
    "avaliacao_pxp_mcnemar_por_estrato",
    "avaliacao_pxp_pipeline",
    "avaliacao_pxp_erros",
    "avaliacao_tail_metricas",
    "avaliacao_tail_mcnemar",
    "avaliacao_pxp_ablacao",
)
RELATORIO = "exportacao_06"
# Arquivos de `tabelas/` e `figuras/` que NÃO são do 06 (EDA do 02, recall do 03, qualitativos e
# qualitativos). Nenhum nome da allowlist pode colidir com eles (teste).
NOMES_PROTEGIDOS = frozenset(
    {
        "tab_heterogeneidade_exemplos", "tab_comprimento_descricoes", "tab_ngramas",
        "tab_vocabulario", "tab_formas_unidade", "tab_exemplos_ruido", "fig_comprimento_descricoes",
        "fig_jaccard_lojas", "tab_recall_blocagem", "tab_recall_blocagem_pxp",
        "tab_criterios_selecao_slm", "tab_cronograma_execucao", "fig_pipeline",
        "tab_inferencia_local_pxp", "tab_custo_computacional_pxp",
    }
)  # fmt: skip


# ── Formatação numérica PT-BR e tabelas booktabs (funções puras: dado -> texto) ──────────────────

TRACO = "--"
NOTA_TRACO = "--: não se aplica ou indefinido (denominador zero)"
NOTA_TRACO_OBSERVACAO = "--: sem observação"  # coluna Observação dos exemplos de erro


def _ausente(x: object) -> bool:
    return x is None or (isinstance(x, float | np.floating) and bool(np.isnan(x)))


def fmt_num(x: object, casas: int = 3) -> str:
    """Decimal com vírgula e milhar com ponto; negativo como `$-$0,052`; NaN como `--`.

    `-0,000` vira `0,000`.
    """
    if _ausente(x):
        return TRACO
    valor = round(float(x), casas)  # type: ignore[arg-type]
    if valor == 0:
        valor = 0.0
    texto = f"{abs(valor):,.{casas}f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"$-${texto}" if valor < 0 else texto


def fmt_ic(baixo: object, alto: object, casas: int = 3) -> str:
    if _ausente(baixo) or _ausente(alto):
        return TRACO
    return f"[{fmt_num(baixo, casas)}; {fmt_num(alto, casas)}]"


def fmt_com_ic(x: object, baixo: object, alto: object, casas: int = 3) -> str:
    if _ausente(x):
        return TRACO
    return f"{fmt_num(x, casas)} {fmt_ic(baixo, alto, casas)}"


def fmt_p(p: object) -> str:
    if _ausente(p):
        return TRACO
    return "$<$ 0,001" if float(p) < 0.001 else fmt_num(p, 3)  # type: ignore[arg-type]


def fmt_int(n: object) -> str:
    """Inteiro com ponto de milhar (`1.200`); ausente como `--`."""
    if _ausente(n):
        return TRACO
    return f"{int(round(float(n))):,}".replace(",", ".")  # type: ignore[arg-type]


def fmt_pct(x: object, casas: int = 1) -> str:
    if _ausente(x):
        return TRACO
    return f"{float(x) * 100:.{casas}f}".replace(".", ",") + "\\%"  # type: ignore[arg-type]


def nome_metodo(metodo: str) -> str:
    return NOMES_METODOS_TEX.get(metodo, escapar_latex(metodo))


def nome_estrato(estrato: str) -> str:
    """`[0.00, 0.50)` -> `[0,00; 0,50)`; os nomes textuais viram português."""
    if estrato in NOMES_ESTRATOS:
        return NOMES_ESTRATOS[estrato]
    if estrato.startswith("["):
        # entre chaves: um `[` no começo da célula, logo depois de `\\`, seria lido como argumento
        # opcional da quebra de linha
        return "{" + escapar_latex(estrato.replace(".", ",").replace(", ", "; ")) + "}"
    return escapar_latex(estrato)


LINHA_MEIA = ("meio",)


def linha(*celulas: str) -> tuple[str, ...]:
    return ("linha", *celulas)


def sublinha(texto: str) -> tuple[str, ...]:
    return ("sub", texto)


def _corpo(linhas: Sequence[tuple[str, ...]], n_colunas: int) -> list[str]:
    saida: list[str] = []
    for item in linhas:
        if item[0] == "meio":
            saida.append("\\midrule")
        elif item[0] == "sub":
            if saida and saida[-1] != "\\midrule":
                saida.append("\\addlinespace[3pt]")
            saida.append(f"\\multicolumn{{{n_colunas}}}{{l}}{{\\textit{{{item[1]}}}}} \\\\")
        else:
            if len(item) - 1 != n_colunas:
                raise ValueError(f"linha com {len(item) - 1} células; a tabela tem {n_colunas}.")
            saida.append(" & ".join(item[1:]) + " \\\\")
    return saida


def cabecalho_gerado(proveniencia: str) -> str:
    return (
        "% Gerado automaticamente por scripts/06_avaliacao_exportacao.py — não editar à mão.\n"
        f"% {proveniencia}\n"
    )


def montar_tabela(
    *,
    legenda: str,
    rotulo: str,
    alinhamento: str,
    cabecalho: Sequence[str],
    linhas: Sequence[tuple[str, ...]],
    fonte: str,
    proveniencia: str,
    tamanho: str = "\\small",
    nota: str = "",
) -> str:
    """Uma `table` booktabs. Legenda, fonte (só a origem) e nota já vêm em LaTeX; células já
    formatadas e escapadas."""
    n = len(cabecalho)
    partes = [
        cabecalho_gerado(proveniencia),
        "\\begin{table}[htbp]\n\\centering\n",
        f"\\caption{{{legenda}}}\n\\label{{{rotulo}}}\n{tamanho}\n",
        f"\\begin{{tabular}}{{{alinhamento}}}\n\\toprule\n",
        " & ".join(cabecalho) + " \\\\\n\\midrule\n",
        "\n".join(_corpo(linhas, n)) + "\n",
        "\\bottomrule\n\\end{tabular}\n\\vspace{2mm}\n",
        f"\\fonte{{{fonte}}}\n{_linha_nota(nota)}\\end{{table}}\n",
    ]
    return "".join(partes)


def _linha_nota(nota: str) -> str:
    return f"\\nota{{{nota}}}\n" if nota else ""


def montar_figura_tex(
    *, nome_png: str, legenda: str, rotulo: str, fonte: str, proveniencia: str, largura: str = "0.8"
) -> str:
    """Wrapper `.tex` da figura, no padrão do script 02."""
    return (
        cabecalho_gerado(proveniencia)
        + "\\begin{figure}[htbp]\n\\centering\n"
        + f"\\caption{{{legenda}}}\n\\label{{{rotulo}}}\n"
        + f"\\includegraphics[width={largura}\\textwidth]{{{nome_png}}}\n"
        + f"\\vspace{{2mm}}\n\\fonte{{{fonte}}}\n\\end{{figure}}\n"
    )


def juntar_tabelas(tabelas: Sequence[str]) -> str:
    """Várias `table` no mesmo arquivo; o cabeçalho de geração só aparece uma vez no topo."""
    if not tabelas:
        raise ValueError("nenhuma tabela para juntar.")
    cabecalho = "".join(tabelas[0].splitlines(keepends=True)[:2])
    corpos = ["".join(t.splitlines(keepends=True)[2:]) for t in tabelas]
    return cabecalho + "\n".join(corpos)


def ordenar_metodos(metodos: Sequence[str]) -> list[str]:
    """Ordem fixa por constante (nunca por resultado); o desconhecido vai ao fim, alfabético."""
    conhecidos = [m for m in METODOS_ORDEM if m in metodos]
    return conhecidos + sorted(m for m in metodos if m not in METODOS_ORDEM)


# ── Config do 06, guardas de congelamento e leitura validada das predições ───────────────────────

_CHAVES_EXPORTACAO = {"pipeline_progressivo", "curvas", "ablacao"}


def carregar_config_exportacao(caminho: Path) -> dict[str, Any]:
    """Lê e valida `configs/exportacao_resultados.yaml`; erros citam o caminho."""

    def erro(mensagem: str) -> ValueError:
        return ValueError(f"{caminho}: {mensagem}")

    if not caminho.is_file():
        raise erro("arquivo não existe")
    try:
        bruto = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except yaml.YAMLError as falha:
        raise erro(f"YAML inválido ({falha})") from falha
    if not isinstance(bruto, dict) or set(bruto) != _CHAVES_EXPORTACAO:
        raise erro(f"as chaves devem ser exatamente {sorted(_CHAVES_EXPORTACAO)}")
    pipeline, curvas, ablacao = (bruto[c] for c in ("pipeline_progressivo", "curvas", "ablacao"))
    if not isinstance(pipeline, dict) or set(pipeline) != {"grade_gate", "estratos_sempre_slm"}:
        raise erro("pipeline_progressivo exige grade_gate e estratos_sempre_slm")
    grade = pipeline["grade_gate"]
    ok_grade = isinstance(grade, list) and grade and len(set(grade)) == len(grade)
    if not ok_grade or any(
        isinstance(g, bool) or not isinstance(g, int | float) or not 0 < g <= 1 for g in grade
    ):
        raise erro("grade_gate deve ser lista não vazia, sem repetição, de números em (0, 1]")
    if not isinstance(pipeline["estratos_sempre_slm"], list) or any(
        not isinstance(e, str) for e in pipeline["estratos_sempre_slm"]
    ):
        raise erro("estratos_sempre_slm deve ser lista de textos")
    if not isinstance(curvas, dict) or set(curvas) != {"task_id"}:
        raise erro("curvas exige task_id (texto ou null)")
    task = curvas["task_id"]
    if task is not None and not (
        isinstance(task, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,128}", task)
    ):
        raise erro("curvas.task_id deve ser null ou um id sem barra")
    if not isinstance(ablacao, dict) or set(ablacao) != {"variantes"}:
        raise erro("ablacao exige variantes")
    variantes = ablacao["variantes"]
    if not isinstance(variantes, list) or any(
        not (isinstance(v, str) and re.fullmatch(r"[a-z0-9_]+", v)) for v in variantes
    ):
        raise erro("ablacao.variantes deve ser lista de nomes [a-z0-9_]+")
    return {
        "grade_gate": [float(g) for g in grade],
        "estratos_sempre_slm": list(pipeline["estratos_sempre_slm"]),
        "task_id": task,
        "variantes": list(variantes),
    }


def _relativo(raiz: Path, caminho: Path) -> str:
    return caminho.relative_to(raiz).as_posix() if caminho.is_absolute() else caminho.as_posix()


def verificar_registro_da_avaliacao(raiz: Path) -> None:
    """Antes de abrir qualquer rótulo, predição ou métrica: o registro inteiro confere, e os
    insumos que o 06 usa estão nele (`baselines._exigir_no_registro`)."""
    registro = raiz / REGISTRO_AVALIACAO
    harness.verificar_congelamento(registro, raiz)
    usados = [raiz / CONFIG_AVALIACAO, raiz / TESTE, raiz / RESUMO_TESTE, raiz / LIMIARES]
    baselines._exigir_no_registro(usados, registro, raiz)


def ha_resultado_de_modelo(
    raiz: Path, metodos: Sequence[str], lexicais: Sequence[str], variantes: Sequence[str]
) -> bool:
    """Existe predição do teste ou da TAIL de método do 05 (ou de variante de ablação)?
    Só confere se o arquivo existe; não abre nenhum."""
    for metodo in metodos:
        if metodo in lexicais:
            continue
        for conjunto in ("teste", "tail_benchmark"):
            if harness.caminho_predicoes(raiz / PREDICOES, FATIA, conjunto, metodo).is_file():
                return True
    return any(
        harness.caminho_predicoes(
            raiz / PREDICOES / f"ablacao_{v}", FATIA, conjunto, "cross_encoder_lora"
        ).is_file()
        for v in variantes
        for conjunto in ("teste", "tail_benchmark")
    )


def verificar_registro_da_exportacao(raiz: Path, *, obrigatorio: bool) -> bool:
    """Congelamento das decisões do 06 (config, script, config de avaliação e registro da
    avaliação). Se o registro existe, tudo confere ou o 06 recusa; se não existe, só é aceitável
    enquanto não há resultado de modelo (`obrigatorio` falso). Devolve se está congelado."""
    registro = raiz / REGISTRO_EXPORTACAO
    if not registro.is_file():
        if obrigatorio:
            raise harness.CongelamentoViolado(
                f"{REGISTRO_EXPORTACAO} não existe, e há predição de modelo no teste ou na TAIL: "
                "congele as decisões do 06 antes de ler qualquer resultado do modelo "
                "(harness.registrar_congelamento)."
            )
        logger.warning("%s não existe: decisões do 06 não congeladas.", REGISTRO_EXPORTACAO)
        return False
    harness.verificar_congelamento(registro, raiz)
    congelados = set(harness.caminhos_congelados(registro).values())
    exigidos = {
        SCRIPT_06.as_posix(), CONFIG_EXPORTACAO.as_posix(), CONFIG_AVALIACAO.as_posix(),
        REGISTRO_AVALIACAO.as_posix(),
    }  # fmt: skip
    faltam = sorted(exigidos - congelados)
    if faltam:
        raise harness.CongelamentoViolado(
            f"{REGISTRO_EXPORTACAO.name} não cobre os insumos do 06: {faltam}"
        )
    return True


def caminho_registro_do_metodo(raiz: Path, metodo: str, variante: str | None = None) -> Path:
    sufixo = f"_{variante}" if variante else ""
    return raiz / "configs" / f"congelamento_avaliacao_{ADAPTADOR}_{metodo}{sufixo}.json"


def caminho_limiar_do_metodo(raiz: Path, metodo: str, variante: str | None = None) -> Path:
    pasta = TREINO / f"ablacao_{variante}" if variante else TREINO
    return raiz / pasta / f"limiar_{ADAPTADOR}_{metodo}.csv"


def verificar_registro_do_metodo(raiz: Path, metodo: str, variante: str | None = None) -> None:
    """Registro por método do 05: confere todos os insumos e exige que ele encadeie o registro da
    avaliação e cubra o CSV do limiar que o 06 vai ler."""
    registro = caminho_registro_do_metodo(raiz, metodo, variante)
    harness.verificar_congelamento(registro, raiz)
    congelados = set(harness.caminhos_congelados(registro).values())
    exigidos = {
        REGISTRO_AVALIACAO.as_posix(),
        caminho_limiar_do_metodo(raiz, metodo, variante).relative_to(raiz).as_posix(),
    }
    faltam = sorted(exigidos - congelados)
    if faltam:
        raise harness.CongelamentoViolado(
            f"registro de {registro.name} não cobre os insumos usados pelo 06: {faltam}"
        )


def descobrir_metodos(raiz: Path, cfg: Mapping[str, Any], variantes: Sequence[str]) -> list[str]:
    """Lexicais de `avaliacao.yaml` mais os métodos com registro próprio do 05, em ordem fixa.

    Registro com sufixo desconhecido é erro; os registros de ablação (`cross_encoder_lora_{v}` com
    `v` na config) são de outra fase e ficam de fora desta lista.
    """
    lexicais = list(cfg["metodos"])
    prefixo = f"congelamento_avaliacao_{ADAPTADOR}_"
    extras: list[str] = []
    for arquivo in sorted((raiz / "configs").glob(f"{prefixo}*.json")):
        sufixo = arquivo.stem.removeprefix(prefixo)
        if sufixo.startswith("cross_encoder_lora_") and (
            sufixo.removeprefix("cross_encoder_lora_") in variantes
        ):
            continue
        if sufixo not in harness.METODOS_VALIDOS or sufixo in lexicais:
            raise ValueError(f"registro {arquivo.name}: método {sufixo!r} não reconhecido.")
        extras.append(sufixo)
    return ordenar_metodos([*lexicais, *extras])


def ler_predicoes_conferidas(
    caminho: Path,
    ids: Sequence[str],
    metodo: str,
    conjunto: str,
    hash_esperado: str,
    limiar_esperado: float,
) -> pd.DataFrame:
    """Predições pelo contrato do harness, mais as conferências que o 06 faz de propósito:
    fatia, conjunto e método do arquivo, `hash_config` e `limiar` iguais aos congelados.
    Devolve indexado por `id_par`."""
    predicoes = harness.ler_predicoes(caminho, list(ids))
    for coluna, esperado in (("fatia", FATIA), ("conjunto", conjunto), ("metodo", metodo)):
        if (predicoes[coluna] != esperado).any():
            raise ValueError(f"{caminho.name}: {coluna} deve ser {esperado!r}.")
    if (predicoes["hash_config"] != hash_esperado).any():
        raise ValueError(f"{caminho.name}: hash_config difere do congelado para {metodo!r}.")
    if not np.allclose(
        predicoes["limiar"].to_numpy(dtype=float), limiar_esperado, rtol=0, atol=1e-12
    ):
        raise ValueError(f"{caminho.name}: limiar difere do limiar congelado de {metodo!r}.")
    return predicoes.set_index("id_par")


class ReferenciaDoMetodo(NamedTuple):
    """`hash_config`, `limiar` e `prova` (texto de proveniência) de um método."""

    hash_config: str
    limiar: float
    prova: str


def referencia_do_metodo(
    raiz: Path,
    metodo: str,
    lexicais: Sequence[str],
    limiares: pd.DataFrame,
    variante: str | None = None,
) -> ReferenciaDoMetodo:
    if metodo in lexicais and variante is None:
        linha_ = limiares[limiares["metodo"] == metodo]
        if len(linha_) != 1:
            raise ValueError(f"limiar congelado ausente ou duplicado para {metodo!r}.")
        hash_config = harness.hash_insumo(raiz / CONFIG_AVALIACAO)
        limiar = float(linha_["limiar_ponderado"].iloc[0])
        prova = f"{metodo} hash_config {hash_config[:12]}"
    else:
        verificar_registro_do_metodo(raiz, metodo, variante)
        csv = caminho_limiar_do_metodo(raiz, metodo, variante)
        tabela = pd.read_csv(csv)
        if len(tabela) != 1 or tabela["metodo"].iloc[0] != metodo:
            raise ValueError(f"{csv.name}: deve ter exatamente uma linha de {metodo!r}.")
        hash_config = str(tabela["hash_config"].iloc[0])
        limiar = float(tabela["limiar_ponderado"].iloc[0])
        registro = harness.hash_insumo(caminho_registro_do_metodo(raiz, metodo, variante))
        rotulo = metodo if variante is None else f"{metodo}[{variante}]"
        prova = f"{rotulo} registro {registro[:12]} hash_config {hash_config[:12]}"
    return ReferenciaDoMetodo(hash_config, limiar, prova)


def carregar_predicoes(
    raiz: Path,
    metodos: Sequence[str],
    lexicais: Sequence[str],
    limiares: pd.DataFrame,
    conjunto: str,
    ids: Sequence[str],
) -> tuple[dict[str, pd.DataFrame], dict[str, str], dict[str, ReferenciaDoMetodo]]:
    """Predições de cada método para um conjunto. Método sem arquivo é pulado com aviso (nunca
    inventado); violação de congelamento, ids, hash ou limiar levanta exceção.
    Devolve (predições, ignorados -> motivo, referências)."""
    predicoes: dict[str, pd.DataFrame] = {}
    ignorados: dict[str, str] = {}
    referencias: dict[str, ReferenciaDoMetodo] = {}
    for metodo in metodos:
        referencia = referencia_do_metodo(raiz, metodo, lexicais, limiares)
        caminho = harness.caminho_predicoes(raiz / PREDICOES, FATIA, conjunto, metodo)
        if not caminho.is_file():
            ignorados[metodo] = f"sem predições de {conjunto} ({caminho.name})"
            logger.warning("%s: %s; pulado.", metodo, ignorados[metodo])
            continue
        predicoes[metodo] = ler_predicoes_conferidas(
            caminho, ids, metodo, conjunto, referencia.hash_config, referencia.limiar
        )
        referencias[metodo] = referencia
    return predicoes, ignorados, referencias


def carregar_externo_luna(
    raiz: Path, ids: Sequence[str]
) -> tuple[pd.DataFrame, ReferenciaDoMetodo, bool] | None:
    """Baseline externo `gpt-6-luna` no TESTE (spec 002 RF6), fora do vocabulário do harness.

    `None` se não há predição (pulado, como método sem arquivo). Com predição, exige o registro de
    congelamento íntegro (que cubra a avaliação, o pré-registro e o script auxiliar) e confere
    `hash_config` e `limiar` contra o pré-registro: regra P2 (CSV congelado) ou a priori. Valida o
    parquet pelo contrato do harness (`validar_predicoes_externas`). Devolve (predições indexadas
    por `id_par`, referência de proveniência, se o limiar veio da validação)."""
    caminho = luna.caminho_predicoes(raiz, "teste")
    if not caminho.is_file():
        logger.info("%s: sem predições do teste (%s); pulado.", luna.METODO, caminho.name)
        return None
    registro = raiz / REGISTRO_LUNA
    if not registro.is_file():
        raise harness.CongelamentoViolado(
            f"{REGISTRO_LUNA} não existe, e há predição do teste do {luna.METODO}: congele antes "
            "de ler o resultado (`baseline_llm_luna.py congelar`)."
        )
    harness.verificar_congelamento(registro, raiz)
    congelados = set(harness.caminhos_congelados(registro).values())
    exigidos = {REGISTRO_AVALIACAO.as_posix(), CONFIG_LUNA.as_posix(), luna.SCRIPT.as_posix()}
    faltam = sorted(exigidos - congelados)
    if faltam:
        raise harness.CongelamentoViolado(f"{REGISTRO_LUNA.name} não cobre: {faltam}")
    cfg = luna.carregar_config(raiz / CONFIG_LUNA)
    template = luna.carregar_template_conferido(raiz, cfg)
    hash_config = luna.hash_config(cfg, template, str(cfg["modo"]))
    usa_validacao = cfg["regra_limiar"] == "validacao_p2"
    if usa_validacao:
        if luna.LIMIAR_CSV.as_posix() not in congelados:
            raise harness.CongelamentoViolado(f"{REGISTRO_LUNA.name} não cobre {luna.LIMIAR_CSV}")
        tabela = pd.read_csv(raiz / luna.LIMIAR_CSV)
        if len(tabela) != 1 or tabela["metodo"].iloc[0] != luna.METODO:
            raise ValueError(f"{luna.LIMIAR_CSV.name}: deve ter exatamente uma linha do Luna.")
        if str(tabela["hash_config"].iloc[0]) != hash_config:
            raise ValueError(f"{luna.LIMIAR_CSV.name}: hash_config difere do pré-registro.")
        limiar = float(tabela["limiar_ponderado"].iloc[0])
    else:
        limiar = float(cfg["limiar_a_priori"])
    predicoes = pd.read_parquet(caminho)
    luna.validar_predicoes_externas(predicoes, list(ids))
    for coluna, esperado in (("fatia", FATIA), ("conjunto", "teste")):
        if (predicoes[coluna] != esperado).any():
            raise ValueError(f"{caminho.name}: {coluna} deve ser {esperado!r}.")
    if (predicoes["hash_config"] != hash_config).any():
        raise ValueError(f"{caminho.name}: hash_config difere do pré-registro do Luna.")
    if not np.allclose(predicoes["limiar"].to_numpy(dtype=float), limiar, rtol=0, atol=1e-12):
        raise ValueError(f"{caminho.name}: limiar difere do limiar pré-registrado.")
    registro_sha = harness.hash_insumo(registro)
    prova = f"{luna.METODO} registro {registro_sha[:12]} hash_config {hash_config[:12]}"
    return (
        predicoes.set_index("id_par"),
        ReferenciaDoMetodo(hash_config, limiar, prova),
        usa_validacao,
    )


class Teste:
    """Teste p×p carregado e conferido contra o resumo congelado."""

    def __init__(self, tabela: pd.DataFrame, resumo: pd.DataFrame, populacao: dict[str, float]):
        self.tabela = tabela
        self.resumo = resumo
        self.populacao = populacao

    @property
    def ids(self) -> list[str]:
        return self.tabela["id_par"].tolist()

    def versao(self, versao: str) -> pd.DataFrame:
        return self.tabela if versao == "com_adjudicacao" else harness.sem_adjudicacao(self.tabela)


def carregar_teste(raiz: Path) -> Teste:
    tabela = pd.read_parquet(raiz / TESTE)
    obrigatorias = ["id_par", "descricao_a", "descricao_b", "rotulo", "fonte_rotulo", "estrato"]
    faltam = [c for c in [*obrigatorias, "prob_inclusao"] if c not in tabela.columns]
    if faltam:
        raise ValueError(f"teste sem as colunas {faltam}.")
    invalidos = sorted(set(tabela["rotulo"]) - {"match", "nao_match"})
    if invalidos:
        raise ValueError(f"rotulo do teste final deve ser match ou nao_match: {invalidos}")
    resumo = pd.read_csv(raiz / RESUMO_TESTE)
    populacao = harness.populacao_do_teste(tabela, resumo)
    return Teste(tabela, resumo, populacao)


# ── Cálculo (sem I/O): só funções do harness; nenhuma métrica reimplementada aqui ────────────────

VERSOES = baselines.VERSOES_ADJUDICACAO
ESCOPOS = baselines.ESCOPOS
ESTRATOS_SCORE_BAIXO = baselines.ESTRATOS_SCORE_BAIXO
COLUNAS_PONDERADO = [
    *baselines.COLUNAS_BASELINES_PONDERADO,
    "tp_bruto", "fp_bruto", "fn_bruto", "tn_bruto", "n_sem_predicao",
]  # fmt: skip
COLUNAS_MCNEMAR = [
    "versao", "referencia", "comparado", "n_pares", "b", "c", "pvalor",
    "delta_f1", "delta_f1_ic_baixo", "delta_f1_ic_alto",
]  # fmt: skip
COLUNAS_MCNEMAR_ESTRATO = ["versao", "referencia", "comparado", "estrato", "n", "b", "c"]
COLUNAS_PIPELINE = [
    "versao", "gate", "limiar_gate", "n_pares", "n_resolvidos", "fracao_resolvida_ponderada",
    "precisao_gate", "precisao_gate_ic_baixo", "precisao_gate_ic_alto", "slm", "f1_pipeline",
    "f1_pipeline_ic_baixo", "f1_pipeline_ic_alto", "f1_slm", "delta_f1", "delta_f1_ic_baixo",
    "delta_f1_ic_alto",
]  # fmt: skip
COLUNAS_ERROS = ["metodo", "categoria", "tipo", "n"]
COLUNAS_EXEMPLOS = ["metodo", "categoria", "tipo", "id_par", "descricao_a", "descricao_b"]
COLUNAS_ANOTACAO_ERROS = (
    "n", "id_par", "tipo", "descricao_a", "descricao_b", "score", "categoria_autor",
    "observacao_autor",
)  # fmt: skip
COLUNAS_TAXONOMIA_ERROS = ("codigo", "nome")
COLUNAS_ABLACAO = [
    "versao", "variante", "n_pares", "f1", "f1_ic_baixo", "f1_ic_alto", "delta_f1_vs_completo",
    "delta_f1_ic_baixo", "delta_f1_ic_alto", "b", "c", "pvalor",
]  # fmt: skip


def _opcoes(cfg: Mapping[str, Any]) -> dict[str, Any]:
    return {"n_boot": cfg["n_boot"], "seed": cfg["seed"], "nivel": cfg["nivel"]}


def _previsto(predicoes: Mapping[str, pd.DataFrame], metodo: str, ids: Sequence[str]) -> np.ndarray:
    return predicoes[metodo].loc[list(ids), "predicao"].to_numpy(dtype=bool)


def calcular_teste(
    teste: Teste, predicoes: Mapping[str, pd.DataFrame], cfg: Mapping[str, Any]
) -> dict[str, pd.DataFrame]:
    """P1 do autor: relato por estrato, estimativa ponderada com IC estratificado, com e sem
    `autor_adjudicacao` (ADR-0018) e a sensibilidade de score >= 0,5. Mesmo laço do 04
    (`executar_metricas_teste`), para qualquer método; `tem_predicao` falso conta como negativo."""
    opcoes = _opcoes(cfg)
    manter = [e for e in teste.populacao if e not in ESTRATOS_SCORE_BAIXO]
    metodos = ordenar_metodos(list(predicoes))
    por_estrato: list[pd.DataFrame] = []
    ponderado: list[dict[str, Any]] = []
    for versao in VERSOES:
        do_teste = teste.versao(versao)
        for escopo in ESCOPOS:
            if escopo == "todos_os_estratos":
                recorte, populacao = do_teste, teste.populacao
            else:
                recorte, populacao = harness.restringir_estratos(do_teste, teste.populacao, manter)
            y = (recorte["rotulo"] == "match").to_numpy()
            estratos = recorte["estrato"].to_numpy()
            ids = recorte["id_par"].tolist()
            for metodo in metodos:
                previsto = _previsto(predicoes, metodo, ids)
                sem_pred = int((~predicoes[metodo].loc[ids, "tem_predicao"]).sum())
                pond = harness.metricas_ponderadas(y, previsto, estratos, populacao)
                bruto = harness.metricas_binarias(y, previsto)
                bruta = harness.contar_confusao(y, previsto)
                linha_ = {"versao": versao, "escopo": escopo, "metodo": metodo, "n_pares": len(ids)}
                linha_ |= {k: pond[k] for k in ("tp", "fp", "fn", "tn", "precisao", "recall", "f1")}
                for metrica in ("precisao", "recall", "f1"):
                    baixo, alto = harness.ic_ponderado(
                        y, previsto, estratos, populacao, metrica=metrica, **opcoes
                    )
                    linha_[f"{metrica}_ic_baixo"], linha_[f"{metrica}_ic_alto"] = baixo, alto
                linha_ |= {
                    "precisao_bruta": bruto["precisao"],
                    "recall_bruto": bruto["recall"],
                    "f1_bruto": bruto["f1"],
                    "tp_bruto": bruta.tp,
                    "fp_bruto": bruta.fp,
                    "fn_bruto": bruta.fn,
                    "tn_bruto": bruta.tn,
                    "n_sem_predicao": sem_pred,
                }
                ponderado.append(linha_)
                if escopo == "todos_os_estratos":
                    relato = harness.metricas_por_estrato(y, previsto, estratos)
                    por_estrato.append(relato.assign(versao=versao, metodo=metodo))
    return {
        "ponderado": pd.DataFrame(ponderado)[COLUNAS_PONDERADO],
        "por_estrato": pd.concat(por_estrato, ignore_index=True)[
            baselines.COLUNAS_BASELINES_POR_ESTRATO
        ],
    }


# Lexicais cujo score de validação fica em [0, 1] (TF-IDF: cosseno; Jaccard: interseção sobre
# união; Levenshtein: similaridade normalizada). BM25 fica de fora: o score é ilimitado (na
# validação, o limiar ponderado chega a ~21,8), incompatível com a grade fixa do gate do pipeline
# progressivo (`grade_gate` em `configs/exportacao_resultados.yaml`, pensada para 0–1). Corrigido
# em 2026-12-03: antes, "o melhor lexical" podia escolher o BM25 por uma margem de ruído na
# validação e todo par passava trivialmente do limiar, resolvendo ~94% dos pares do teste como
# match com ~3% de precisão.
LEXICAIS_ESCALA_01 = ("tfidf", "jaccard", "levenshtein")


def melhor_lexical(
    limiares: pd.DataFrame, lexicais: Sequence[str], presentes: Sequence[str]
) -> str:
    """Melhor lexical pelo F1 ponderado da VALIDAÇÃO (nunca do teste); empate: ordem da config."""
    melhor: str | None = None
    melhor_f1 = -1.0
    for metodo in lexicais:
        if metodo not in presentes:
            continue
        f1_val = float(limiares.loc[limiares["metodo"] == metodo, "f1_ponderado"].iloc[0])
        if f1_val > melhor_f1:
            melhor, melhor_f1 = metodo, f1_val
    if melhor is None:
        raise ValueError("nenhum método lexical com predições do teste.")
    return melhor


def escolher_referencia(
    presentes: Sequence[str], lexicais: Sequence[str], limiares: pd.DataFrame
) -> str:
    """Referência (A) do McNemar: o `cross_encoder_lora` se existir; senão o melhor lexical."""
    if "cross_encoder_lora" in presentes:
        return "cross_encoder_lora"
    return melhor_lexical(limiares, lexicais, presentes)


def calcular_comparacoes(
    teste: Teste, predicoes: Mapping[str, pd.DataFrame], referencia: str, cfg: Mapping[str, Any]
) -> dict[str, pd.DataFrame]:
    """McNemar exato (sem pesos, n = pares do teste) e ΔF1 ponderado com IC estratificado
    pareado, da referência contra cada outro método; com e sem adjudicação."""
    opcoes = _opcoes(cfg)
    linhas: list[dict[str, Any]] = []
    por_estrato: list[pd.DataFrame] = []
    for versao in VERSOES:
        do_teste = teste.versao(versao)
        ids = do_teste["id_par"].tolist()
        y = (do_teste["rotulo"] == "match").to_numpy()
        estratos = do_teste["estrato"].to_numpy()
        a = _previsto(predicoes, referencia, ids)
        for metodo in ordenar_metodos(list(predicoes)):
            if metodo == referencia:
                continue
            b = _previsto(predicoes, metodo, ids)
            mc = harness.mcnemar_exato(y, a, b)
            delta, (baixo, alto) = harness.diferenca_ponderada_ic(
                y, a, b, estratos, teste.populacao, metrica="f1", **opcoes
            )
            linhas.append(
                {
                    "versao": versao,
                    "referencia": referencia,
                    "comparado": metodo,
                    "n_pares": len(ids),
                    "b": mc.b,
                    "c": mc.c,
                    "pvalor": mc.pvalor,
                    "delta_f1": delta,
                    "delta_f1_ic_baixo": baixo,
                    "delta_f1_ic_alto": alto,
                }  # fmt: skip
            )
            contagens = harness.mcnemar_por_estrato(y, a, b, estratos)
            por_estrato.append(
                contagens.assign(versao=versao, referencia=referencia, comparado=metodo)
            )
    mc_estrato = (
        pd.concat(por_estrato, ignore_index=True)[COLUNAS_MCNEMAR_ESTRATO]
        if por_estrato
        else pd.DataFrame(columns=COLUNAS_MCNEMAR_ESTRATO)
    )
    return {"mcnemar": pd.DataFrame(linhas, columns=COLUNAS_MCNEMAR), "mcnemar_estrato": mc_estrato}


def calcular_pipeline(
    teste: Teste,
    predicoes: Mapping[str, pd.DataFrame],
    gate: str,
    slm: str | None,
    grade: Sequence[float],
    estratos_sempre_slm: Sequence[str],
    cfg: Mapping[str, Any],
) -> pd.DataFrame:
    """Pipeline progressivo pós-hoc (spec 004 RF4) sobre as saídas já geradas.

    Par com score do gate >= limiar (e fora de `estratos_sempre_slm`) é aceito como `match` sem o
    SLM; o resto vai ao `slm`. A grade é fixa (nenhum ponto é escolhido no teste). Sem `slm`, só
    a fração resolvida e a precisão do gate nos resolvidos."""
    opcoes = _opcoes(cfg)
    linhas: list[dict[str, Any]] = []
    for versao in VERSOES:
        do_teste = teste.versao(versao)
        ids = do_teste["id_par"].tolist()
        y = (do_teste["rotulo"] == "match").to_numpy()
        estratos = do_teste["estrato"].to_numpy()
        pesos = harness.pesos_pos_estratificados(estratos, teste.populacao)
        pontos = predicoes[gate].loc[ids]
        score = pontos["score"].to_numpy(dtype=float)
        tem = pontos["tem_predicao"].to_numpy(dtype=bool)
        sempre_slm = np.isin(estratos, list(estratos_sempre_slm))
        previsto_slm = _previsto(predicoes, slm, ids) if slm else None
        for limiar in grade:
            resolvido = tem & ~sempre_slm & (np.nan_to_num(score, nan=-1.0) >= limiar)

            def precisao_gate(idx: np.ndarray, r: np.ndarray = resolvido) -> float:
                return harness.precisao(harness.contar_confusao(y[idx], r[idx], pesos[idx]))

            linha_: dict[str, Any] = {
                "versao": versao, "gate": gate, "limiar_gate": limiar, "n_pares": len(ids),
                "n_resolvidos": int(resolvido.sum()),
                "fracao_resolvida_ponderada": float(pesos[resolvido].sum() / pesos.sum()),
                "precisao_gate": precisao_gate(np.arange(len(ids))),
                "slm": slm,
            }  # fmt: skip
            baixo, alto = harness.ic_bootstrap(precisao_gate, len(ids), estratos=estratos, **opcoes)
            linha_["precisao_gate_ic_baixo"], linha_["precisao_gate_ic_alto"] = baixo, alto
            if previsto_slm is not None:
                pipeline = resolvido | previsto_slm
                f1_pipe = harness.metricas_ponderadas(y, pipeline, estratos, teste.populacao)["f1"]
                f1_slm = harness.metricas_ponderadas(y, previsto_slm, estratos, teste.populacao)[
                    "f1"
                ]
                ic_pipe = harness.ic_ponderado(
                    y, pipeline, estratos, teste.populacao, metrica="f1", **opcoes
                )
                delta, ic_delta = harness.diferenca_ponderada_ic(
                    y, pipeline, previsto_slm, estratos, teste.populacao, metrica="f1", **opcoes
                )
                linha_ |= {
                    "f1_pipeline": f1_pipe, "f1_pipeline_ic_baixo": ic_pipe[0],
                    "f1_pipeline_ic_alto": ic_pipe[1], "f1_slm": f1_slm, "delta_f1": delta,
                    "delta_f1_ic_baixo": ic_delta[0], "delta_f1_ic_alto": ic_delta[1],
                }  # fmt: skip
            linhas.append(linha_)
    return pd.DataFrame(linhas, columns=COLUNAS_PIPELINE)


def classificar_erro(descricao_a: str, descricao_b: str) -> str:
    """Heurística automática e declarada, não um julgamento: tamanho divergente (módulo 03),
    abreviação em algum lado (módulo 02) ou `outro` (marca, categoria e o que não tem heurística:
    a classificação fina é manual)."""
    if construcao.divergencia_numerica(descricao_a, descricao_b):
        return "unidade"
    if eda.tem_abreviatura(descricao_a) or eda.tem_abreviatura(descricao_b):
        return "abreviacao"
    return "outro"


def calcular_erros(
    teste: Teste, predicoes: Mapping[str, pd.DataFrame], metodos: Sequence[str]
) -> dict[str, pd.DataFrame]:
    """Taxonomia dos erros (FP e FN) no teste completo, com um exemplo real por categoria e tipo
    (o de menor `id_par`, para ser determinístico)."""
    tabela = teste.tabela.sort_values("id_par").reset_index(drop=True)
    y = (tabela["rotulo"] == "match").to_numpy()
    ids = tabela["id_par"].tolist()
    categorias = [
        classificar_erro(a, b) for a, b in zip(tabela["descricao_a"], tabela["descricao_b"])
    ]
    resumo: list[dict[str, Any]] = []
    exemplos: list[dict[str, Any]] = []
    for metodo in metodos:
        previsto = _previsto(predicoes, metodo, ids)
        for tipo, mascara in (("FP", previsto & ~y), ("FN", ~previsto & y)):
            for categoria in CATEGORIAS_ERRO:
                dessa = [i for i in range(len(ids)) if mascara[i] and categorias[i] == categoria]
                resumo.append(
                    {"metodo": metodo, "categoria": categoria, "tipo": tipo, "n": len(dessa)}
                )
                if dessa:
                    i = dessa[0]
                    exemplos.append(
                        {
                            "metodo": metodo,
                            "categoria": categoria,
                            "tipo": tipo,
                            "id_par": ids[i],
                            "descricao_a": tabela["descricao_a"].iloc[i],
                            "descricao_b": tabela["descricao_b"].iloc[i],
                        }  # fmt: skip
                    )
    return {
        "erros": pd.DataFrame(resumo, columns=COLUNAS_ERROS),
        "exemplos": pd.DataFrame(exemplos, columns=COLUNAS_EXEMPLOS),
    }


def calcular_tail(
    tail: pd.DataFrame, predicoes: Mapping[str, pd.DataFrame], cfg: Mapping[str, Any]
) -> dict[str, pd.DataFrame]:
    """TAIL exploratória (spec 004 RF7) para os métodos do TCC com predições, mais os baselines
    externos. Mesmo cálculo do 04 (`executar_tail`), reaproveitando suas funções: golden TP/FP/FN
    publicado antes de qualquer número, IC por cluster com réplicas pareadas entre métodos,
    McNemar exato contra cada externo, versões `completo` e `sem_pares_de_sufixo`."""
    y_true = tail["y_true"].to_numpy(dtype=bool)
    for nome, esperado in baselines.PUBLICADOS_TAIL.items():
        c = harness.contar_confusao(y_true, tail[nome].to_numpy(dtype=bool))
        if (c.tp, c.fp, c.fn) != tuple(esperado):
            raise ValueError(
                f"golden da TAIL não reproduzido para {nome!r}: o harness deu "
                f"{(c.tp, c.fp, c.fn)}, publicado {tuple(esperado)}. Nada foi calculado."
            )
    ids = [f"tail_{i:05d}" for i in range(len(tail))]
    titulos_a = tail["title_a"].str.strip().tolist()
    titulos_b = tail["title_b"].str.strip().tolist()
    metodos = ordenar_metodos(list(predicoes))
    previstos: dict[str, np.ndarray] = {}
    scores: dict[str, np.ndarray] = {}
    origem: dict[str, str] = {}
    limiar: dict[str, float] = {}
    for metodo in metodos:
        pontos = predicoes[metodo].loc[ids]
        previstos[metodo] = pontos["predicao"].to_numpy(dtype=bool)
        # sem predição: score -1 (nunca previsto positivo), como o 05 faz na validação
        scores[metodo] = np.where(
            pontos["tem_predicao"].to_numpy(dtype=bool), pontos["score"].to_numpy(dtype=float), -1.0
        )
        origem[metodo], limiar[metodo] = "tcc", float(pontos["limiar"].iloc[0])
    for nome in baselines.PREDICOES_TAIL:
        previstos[nome] = tail[nome].to_numpy(dtype=bool)
        origem[nome], limiar[nome] = "tail", float("nan")
        if nome in baselines._SIMILARIDADE_DA_TAIL:
            scores[nome] = tail[baselines._SIMILARIDADE_DA_TAIL[nome]].to_numpy(dtype=float)

    clusters = baselines.clusters_de_titulos(titulos_a, titulos_b)
    so_sufixo = baselines.pares_so_sufixo(titulos_a, titulos_b)
    linhas: list[dict[str, Any]] = []
    linhas_mc: list[dict[str, Any]] = []
    for versao in baselines.VERSOES_TAIL:
        manter = np.ones(len(tail), dtype=bool) if versao == "completo" else ~so_sufixo
        y = y_true[manter]
        prev = {nome: p[manter] for nome, p in previstos.items()}
        sc = {nome: s[manter] for nome, s in scores.items()}
        ic_metricas, ic_pr = baselines._replicas_por_cluster(
            y, clusters[manter], prev, sc, cfg["n_boot"], cfg["seed"]
        )
        for nome, previsto in prev.items():
            c = harness.contar_confusao(y, previsto)
            linha_: dict[str, Any] = {
                "versao": versao, "origem": origem[nome], "baseline": nome, "limiar": limiar[nome],
                "n_pares": len(y), "n_positivos": int(y.sum()),
                "tp": c.tp, "fp": c.fp, "fn": c.fn, "tn": c.tn,
                "precisao": harness.precisao(c), "recall": harness.recall(c), "f1": harness.f1(c),
            }  # fmt: skip
            for metrica in ("precisao", "recall", "f1"):
                baixo, alto = baselines._percentis(ic_metricas[nome][metrica], cfg["nivel"])
                linha_[f"{metrica}_ic_baixo"], linha_[f"{metrica}_ic_alto"] = baixo, alto
            if nome in sc:
                linha_["pr_auc"] = harness.pr_auc_ponderada(y, sc[nome])
                linha_["pr_auc_ic_baixo"], linha_["pr_auc_ic_alto"] = baselines._percentis(
                    ic_pr[nome], cfg["nivel"]
                )
            else:
                linha_["pr_auc"] = linha_["pr_auc_ic_baixo"] = linha_["pr_auc_ic_alto"] = float(
                    "nan"
                )
            linhas.append(linha_)
        for nosso in metodos:
            for externo in baselines.PREDICOES_TAIL:
                mc = harness.mcnemar_exato(y, prev[nosso], prev[externo])
                f1_nosso = harness.f1(harness.contar_confusao(y, prev[nosso]))
                f1_externo = harness.f1(harness.contar_confusao(y, prev[externo]))
                baixo, alto = baselines._percentis(
                    ic_metricas[nosso]["f1"] - ic_metricas[externo]["f1"], cfg["nivel"]
                )
                linhas_mc.append(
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
                    }  # fmt: skip
                )
    return {
        "metricas": pd.DataFrame(linhas)[baselines.COLUNAS_TAIL_METRICAS],
        "mcnemar": pd.DataFrame(linhas_mc)[baselines.COLUNAS_TAIL_MCNEMAR],
    }


def ler_tail_dos_csvs_do_04(raiz: Path) -> dict[str, pd.DataFrame] | None:
    """Fase 1 da TAIL: as duas tabelas do 04, validadas, sem recalcular. `None` se não existirem."""
    caminhos = {"metricas": raiz / TAIL_METRICAS_04, "mcnemar": raiz / TAIL_MCNEMAR_04}
    if not all(c.is_file() for c in caminhos.values()):
        return None
    colunas = {
        "metricas": baselines.COLUNAS_TAIL_METRICAS,
        "mcnemar": baselines.COLUNAS_TAIL_MCNEMAR,
    }
    saida: dict[str, pd.DataFrame] = {}
    for nome, caminho in caminhos.items():
        tabela = pd.read_csv(caminho)
        if list(tabela.columns) != colunas[nome]:
            raise ValueError(f"{caminho.name}: colunas fora do esquema do 04.")
        saida[nome] = tabela
    return saida


def calcular_ablacao(
    teste: Teste,
    completo: pd.DataFrame,
    variantes: Mapping[str, pd.DataFrame],
    cfg: Mapping[str, Any],
) -> pd.DataFrame:
    """Fase 3: cada variante (sem augmentation, sem negativos difíceis, sem TAIL) contra o
    `cross_encoder_lora` completo no mesmo teste: F1 ponderado com IC, ΔF1 com IC e McNemar."""
    opcoes = _opcoes(cfg)
    linhas: list[dict[str, Any]] = []
    for versao in VERSOES:
        do_teste = teste.versao(versao)
        ids = do_teste["id_par"].tolist()
        y = (do_teste["rotulo"] == "match").to_numpy()
        estratos = do_teste["estrato"].to_numpy()
        pleno = completo.loc[ids, "predicao"].to_numpy(dtype=bool)
        for nome, tabela in variantes.items():
            previsto = tabela.loc[ids, "predicao"].to_numpy(dtype=bool)
            f1_variante = harness.metricas_ponderadas(y, previsto, estratos, teste.populacao)["f1"]
            baixo, alto = harness.ic_ponderado(
                y, previsto, estratos, teste.populacao, metrica="f1", **opcoes
            )
            delta, ic = harness.diferenca_ponderada_ic(
                y, previsto, pleno, estratos, teste.populacao, metrica="f1", **opcoes
            )
            mc = harness.mcnemar_exato(y, previsto, pleno)
            linhas.append(
                {
                    "versao": versao,
                    "variante": nome,
                    "n_pares": len(ids),
                    "f1": f1_variante,
                    "f1_ic_baixo": baixo,
                    "f1_ic_alto": alto,
                    "delta_f1_vs_completo": delta,
                    "delta_f1_ic_baixo": ic[0],
                    "delta_f1_ic_alto": ic[1],
                    "b": mc.b,
                    "c": mc.c,
                    "pvalor": mc.pvalor,
                }  # fmt: skip
            )
    return pd.DataFrame(linhas, columns=COLUNAS_ABLACAO)


# ── Construtores de .tex (DataFrame -> texto; sem I/O) ───────────────────────────────────────────


def _nivel_ic(cfg: Mapping[str, Any]) -> str:
    return f"{cfg['nivel'] * 100:.0f}"


def _replicas_ic(cfg: Mapping[str, Any]) -> str:
    return f"{fmt_int(cfg['n_boot'])} réplicas, semente {cfg['seed']}"


def texto_ic(cfg: Mapping[str, Any]) -> str:
    """Nota do IC, só com valores de `avaliacao.yaml` (nada digitado)."""
    return f"IC \\textit{{bootstrap}} percentil de {_nivel_ic(cfg)}\\% ({_replicas_ic(cfg)})"


def _eh_lexico_ou_modelo(nome: str) -> str:
    return NOMES_METODOS_TEX.get(nome) or NOMES_EXTERNOS_TAIL.get(nome) or escapar_latex(nome)


def tab_composicao(teste: Teste, prov: str) -> str:
    resumo = teste.resumo
    linhas = [
        linha(
            nome_estrato(str(r.estrato)),
            fmt_int(r.n_sorteados),
            fmt_int(r.n_incerto_excluido),
            fmt_int(r.n_final),
            fmt_int(r.n_match),
            fmt_int(r.n_autor_adjudicacao),
            fmt_int(teste.populacao[str(r.estrato)]),
        )  # fmt: skip
        for r in resumo.itertuples(index=False)
    ]
    total = [
        fmt_int(resumo[c].sum())
        for c in ("n_sorteados", "n_incerto_excluido", "n_final", "n_match", "n_autor_adjudicacao")
    ]
    linhas += [LINHA_MEIA, linha("Total", *total, fmt_int(sum(teste.populacao.values())))]
    return montar_tabela(
        legenda="Composição do teste por estrato de score",
        rotulo="tab:composicao-teste-pxp",
        alinhamento="lrrrrrr",
        cabecalho=[
            "Estrato",
            "Sorteados",
            "Incertos excl.",
            "Pares finais",
            "\\textit{Match}",
            "Adjudicados",
            "$N_h$",
        ],  # fmt: skip
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "$N_h$ = sorteados / probabilidade de inclusão (pares únicos da blocagem congelada no "
            "estrato); adjudicados = rótulo \\texttt{autor\\_adjudicacao}"
        ),
        proveniencia=prov,
        tamanho="\\small\\setlength{\\tabcolsep}{4pt}",
    )


def tab_kappa(kappa: pd.DataFrame, prov: str) -> str:
    linhas = [
        linha(
            fmt_num(r.kappa_3_classes),
            fmt_num(r.kappa_binario),
            fmt_pct(r.concordancia_3_classes),
            fmt_pct(r.concordancia_binaria),
            fmt_int(r.n_pares),
            fmt_int(r.n_binario),
            fmt_int(r.intervalo_horas * 60),
        )  # fmt: skip
        for r in kappa.itertuples(index=False)
    ]
    return montar_tabela(
        legenda="Concordância intra-anotador do reteste ($\\kappa$ de Cohen)",
        rotulo="tab:kappa-reteste-pxp",
        alinhamento="rrrrrrr",
        cabecalho=[
            "$\\kappa_3$",
            "$\\kappa_2$",
            "Conc. 3",
            "Conc. 2",
            "$n_3$",
            "$n_2$",
            "Intervalo (min)",
        ],  # fmt: skip
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "Índice 3: três classes (\\textit{match}, \\textit{não-match}, "
            "\\textit{incerto}); índice 2: binário, sem os \\textit{incerto}; minutos entre as "
            "duas passagens. Reteste feito em intervalo muito inferior aos sete dias planejados "
            "(desvio declarado): mede sobretudo a consistência de curto prazo, um "
            "limite superior"
        ),
        proveniencia=prov,
        tamanho="\\footnotesize",
    )


def _sem_predicao_total(tabela: pd.DataFrame) -> int:
    return int(tabela["n_sem_predicao"].max()) if len(tabela) else 0


def tab_resultados(ponderado: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str:
    todos = ponderado[ponderado["escopo"] == "todos_os_estratos"]
    com_sem_pred = bool((todos["n_sem_predicao"] > 0).any())
    cabecalho = ["Método", "TP", "FP", "FN", "Precisão", "Revocação", "F1 [IC]"]
    if com_sem_pred:
        cabecalho.append("Sem pred.")
    linhas: list[tuple[str, ...]] = []
    for versao in VERSOES:
        n_versao = int(todos[todos["versao"] == versao]["n_pares"].iloc[0])
        linhas.append(sublinha(f"{NOMES_VERSAO[versao]} ($n$ = {fmt_int(n_versao)})"))
        for metodo in ordenar_metodos(todos["metodo"].unique().tolist()):
            r = todos[(todos["versao"] == versao) & (todos["metodo"] == metodo)].iloc[0]
            celulas = [
                nome_metodo(metodo), fmt_int(r.tp_bruto), fmt_int(r.fp_bruto),
                fmt_int(r.fn_bruto), fmt_num(r.precisao), fmt_num(r.recall),
                fmt_com_ic(r.f1, r.f1_ic_baixo, r.f1_ic_alto),
            ]  # fmt: skip
            if com_sem_pred:
                celulas.append(fmt_int(r.n_sem_predicao))
            linhas.append(linha(*celulas))
    return montar_tabela(
        legenda="Desempenho no teste (estimativas ponderadas)",
        rotulo="tab:resultados-teste-pxp",
        alinhamento="l" + "r" * (len(cabecalho) - 1),
        cabecalho=cabecalho,
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "Precisão, revocação e F1 ponderados pelos estratos (peso $N_h/n_h$); TP, FP e FN são "
            f"contagens brutas; {texto_ic(cfg)}. Par sem predição conta como não-positivo"
        ),
        proveniencia=prov,
        tamanho="\\footnotesize",
    )


def tab_por_estrato(por_estrato: pd.DataFrame, ordem_estratos: Sequence[str], prov: str) -> str:
    tabelas: list[str] = []
    for versao in VERSOES:
        linhas: list[tuple[str, ...]] = []
        do_versao = por_estrato[por_estrato["versao"] == versao]
        for metodo in ordenar_metodos(do_versao["metodo"].unique().tolist()):
            linhas.append(sublinha(nome_metodo(metodo)))
            do_metodo = do_versao[do_versao["metodo"] == metodo].set_index("estrato")
            for estrato in ordem_estratos:
                if estrato not in do_metodo.index:
                    continue
                r = do_metodo.loc[estrato]
                linhas.append(
                    linha(
                        nome_estrato(estrato),
                        fmt_int(r["n"]),
                        fmt_int(r["n_match"]),
                        fmt_int(r["tp"]),
                        fmt_int(r["fp"]),
                        fmt_int(r["fn"]),
                        fmt_num(r["precisao"]),
                        fmt_num(r["recall"]),
                        fmt_num(r["f1"]),
                    )  # fmt: skip
                )
        sufixo = "com" if versao == "com_adjudicacao" else "sem"
        tabelas.append(
            montar_tabela(
                legenda=(f"Desempenho por estrato de score no teste, {NOMES_VERSAO[versao]}"),
                rotulo=f"tab:teste-por-estrato-pxp-{sufixo}",
                alinhamento="lrrrrrrrr",
                cabecalho=[
                    "Estrato",
                    "$n$",
                    "\\textit{Match}",
                    "TP",
                    "FP",
                    "FN",
                    "Precisão",
                    "Revocação",
                    "F1",
                ],
                linhas=linhas,
                fonte="Elaborado pelo autor",
                nota=f"Contagens e razões brutas dentro de cada estrato. {NOTA_TRACO}",
                proveniencia=prov,
                # 42 linhas: sem o aperto, a tabela passa da altura útil da página
                tamanho="\\footnotesize\\renewcommand{\\arraystretch}{0.95}",
            )
        )
    return juntar_tabelas(tabelas)


def tab_sensibilidade(ponderado: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str:
    linhas: list[tuple[str, ...]] = []
    for versao in VERSOES:
        for escopo in ESCOPOS:
            linhas.append(sublinha(f"{NOMES_VERSAO[versao]}, {NOMES_ESCOPO[escopo]}"))
            do_grupo = ponderado[(ponderado["versao"] == versao) & (ponderado["escopo"] == escopo)]
            for metodo in ordenar_metodos(do_grupo["metodo"].unique().tolist()):
                r = do_grupo[do_grupo["metodo"] == metodo].iloc[0]
                linhas.append(
                    linha(
                        nome_metodo(metodo),
                        fmt_int(r.n_pares),
                        fmt_com_ic(r.f1, r.f1_ic_baixo, r.f1_ic_alto),
                    )  # fmt: skip
                )
    return montar_tabela(
        legenda="Sensibilidade do F1 ponderado à adjudicação e à faixa de score mais baixa",
        rotulo="tab:sensibilidade-teste-pxp",
        alinhamento="lrr",
        cabecalho=["Método", "$n$", "F1 [IC]"],
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "Sensibilidades pré-registradas: sem os pares adjudicados pelo autor e só com estratos "
            f"de score $\\geq$ 0,5; {texto_ic(cfg)}"
        ),
        proveniencia=prov,
        tamanho="\\footnotesize",
    )


def tab_mcnemar(
    mc: pd.DataFrame,
    referencia: str,
    cfg: Mapping[str, Any],
    prov: str,
    rotulo: str = "tab:mcnemar-pxp",
) -> str | None:
    if mc.empty:
        return None
    comparados = list(dict.fromkeys(str(m) for m in mc["comparado"]))
    alvo = f"o {nome_metodo(comparados[0])}" if len(comparados) == 1 else "cada método"
    linhas: list[tuple[str, ...]] = []
    for versao in VERSOES:
        linhas.append(sublinha(NOMES_VERSAO[versao]))
        for r in mc[mc["versao"] == versao].itertuples(index=False):
            linhas.append(
                linha(
                    nome_metodo(str(r.comparado)),
                    fmt_int(r.b),
                    fmt_int(r.c),
                    fmt_p(r.pvalor),
                    fmt_com_ic(r.delta_f1, r.delta_f1_ic_baixo, r.delta_f1_ic_alto),
                )  # fmt: skip
            )
    return montar_tabela(
        legenda=(
            "McNemar exato e diferença de F1 ponderado no teste: "
            f"{nome_metodo(referencia)} contra {alvo}"
        ),
        rotulo=rotulo,
        alinhamento="lrrrr",
        cabecalho=["Comparado com", "$b$", "$c$", "$p$ (exato)", "$\\Delta$F1 [IC]"],
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            f"$b$: só {nome_metodo(referencia)} acerta; $c$: só o outro método acerta (pares não "
            "ponderados); $\\Delta$F1 = F1 ponderado da referência menos o do outro método, com "
            "IC \\textit{bootstrap} estratificado pareado, percentil de "
            f"{_nivel_ic(cfg)}\\% ({_replicas_ic(cfg)}). Sem correção para múltiplas comparações"
        ),
        proveniencia=prov,
    )


def tab_mcnemar_estrato(
    mce: pd.DataFrame, ordem_estratos: Sequence[str], referencia: str, prov: str
) -> str | None:
    if mce.empty:
        return None
    tabelas: list[str] = []
    for versao in VERSOES:
        linhas: list[tuple[str, ...]] = []
        do_versao = mce[mce["versao"] == versao]
        for metodo in ordenar_metodos(do_versao["comparado"].unique().tolist()):
            linhas.append(sublinha(f"contra {nome_metodo(metodo)}"))
            do_metodo = do_versao[do_versao["comparado"] == metodo].set_index("estrato")
            for estrato in ordem_estratos:
                if estrato in do_metodo.index:
                    r = do_metodo.loc[estrato]
                    linhas.append(
                        linha(
                            nome_estrato(estrato), fmt_int(r["n"]), fmt_int(r["b"]), fmt_int(r["c"])
                        )
                    )
        sufixo = "com" if versao == "com_adjudicacao" else "sem"
        tabelas.append(
            montar_tabela(
                legenda=(
                    f"Discordâncias do {nome_metodo(referencia)} por estrato, "
                    f"{NOMES_VERSAO[versao]}"
                ),
                rotulo=f"tab:mcnemar-por-estrato-pxp-{sufixo}",
                alinhamento="lrrr",
                cabecalho=["Estrato", "$n$", "$b$", "$c$"],
                linhas=linhas,
                fonte="Elaborado pelo autor",
                nota=f"$b$: só {nome_metodo(referencia)} acerta; $c$: só o outro método acerta",
                proveniencia=prov,
            )
        )
    return juntar_tabelas(tabelas)


def tab_limiares(limiares: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str:
    metodos = ordenar_metodos(limiares["metodo"].tolist())
    por_metodo = {m: limiares[limiares["metodo"] == m].iloc[0] for m in metodos}
    escolha = [
        linha(
            nome_metodo(m),
            fmt_com_ic(r.limiar_ponderado, r.limiar_ic_baixo, r.limiar_ic_alto),
            fmt_num(r.limiar_sem_pesos),
            fmt_int(r.get("n_sem_predicao")),
            fmt_int(r.get("n_scores_distintos")),
        )  # fmt: skip
        for m, r in por_metodo.items()
    ]
    qualidade = [
        linha(
            nome_metodo(m),
            fmt_num(r.f1_ponderado),
            fmt_num(r.precisao_ponderada),
            fmt_num(r.recall_ponderado),
            fmt_com_ic(r.pr_auc_ponderada, r.pr_auc_ic_baixo, r.pr_auc_ic_alto),
        )  # fmt: skip
        for m, r in por_metodo.items()
    ]
    nota_ic = f"com poucos positivos nos estratos de score alto, o IC é largo; {texto_ic(cfg)}"
    nota_limiar = (
        "Limiar de maior F1 ponderado na validação dentro da blocagem congelada (empate: o maior "
        f"limiar); {nota_ic}"
    )
    if "bm25" in por_metodo:
        nota_limiar += (
            "; o score do BM25 não tem limite superior, e por isso o seu limiar passa de 1"
        )
    nota_limiar += f". {NOTA_TRACO}"
    nota_qualidade = (
        f"Precisão, revocação e F1 ponderados pelos estratos (peso $N_h/n_h$); {nota_ic}"
    )
    return juntar_tabelas(
        [
            montar_tabela(
                legenda="Limiar escolhido na validação, com ponderação pelos estratos",
                rotulo="tab:limiares-validacao-pxp-limiar",
                alinhamento="lrrrr",
                cabecalho=[
                    "Método",
                    "Limiar [IC]",
                    "Limiar s/ pesos",
                    "Pares sem predição",
                    "Scores distintos",
                ],
                linhas=escolha,
                fonte="Elaborado pelo autor",
                nota=nota_limiar,
                proveniencia=prov,
                tamanho="\\footnotesize\\setlength{\\tabcolsep}{3pt}",
            ),
            montar_tabela(
                legenda="Desempenho ponderado na validação no limiar escolhido e PR-AUC",
                rotulo="tab:limiares-validacao-pxp-qualidade",
                alinhamento="lrrrr",
                cabecalho=["Método", "F1", "Precisão", "Revocação", "PR-AUC [IC]"],
                linhas=qualidade,
                fonte="Elaborado pelo autor",
                nota=nota_qualidade,
                proveniencia=prov,
                tamanho="\\footnotesize",
            ),
        ]
    )


def tab_validacao_estratos(validacao: pd.DataFrame, prov: str) -> str:
    linhas = [
        linha(
            nome_estrato(str(r.estrato)),
            fmt_int(r.populacao),
            fmt_int(r.n_validacao),
            fmt_int(r.n_match_validacao),
            fmt_num(r.peso_por_par, 2),
        )  # fmt: skip
        for r in validacao.itertuples(index=False)
    ]
    return montar_tabela(
        legenda="Estratos da validação dentro da blocagem congelada",
        rotulo="tab:validacao-por-estrato-pxp",
        alinhamento="lrrrr",
        cabecalho=["Estrato", "$N_h$", "$n$ validação", "\\textit{Match}", "Peso por par"],
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "Peso por par = $N_h/n_h$ (população do estrato dividida pelo número de pares da "
            "validação nele)"
        ),
        proveniencia=prov,
    )


_HIPERPARAMETROS_EXIBIDOS = (
    "learning_rate",
    "num_train_epochs",
    "batch",
    "seed",
    "lora",
    "max_seq",
)


def _fmt_hiperparametro(valor: object) -> str:
    """Valor de hiperparâmetro como texto LaTeX; float com vírgula decimal e sem zeros à direita
    (`0.0002` vira `0,0002`; nada é arredondado além de 10 algarismos significativos)."""
    if isinstance(valor, float):
        return f"{valor:.10g}".replace(".", ",")
    return escapar_latex(str(valor))


def tab_execucao(run: Mapping[str, Any], prov: str) -> str:
    menor = run.get("menor_loss_de_validacao")
    # `task_id` (Samsara; `exportar-run` lê o trainer_state.json desde 2026-12-01) ou, no formato
    # antigo, `task_id_clearml`
    task = run.get("task_id", run.get("task_id_clearml", ""))
    itens = [
        ("Task na plataforma", str(task)),
        ("Status", str(run.get("status", ""))),
        ("Versão da biblioteca", str(run.get("versao_dharma_ai", ""))),
        ("GPU registrada", str(run.get("gpu_registrada", ""))),
    ]
    if isinstance(menor, dict):
        itens.append(
            (
                "Menor perda de validação",
                f"{fmt_num(menor['valor'], 4)} (passo {fmt_int(menor['passo'])})",
            )
        )
    linhas = [
        linha(escapar_latex(k), v if k == "Menor perda de validação" else escapar_latex(v))
        for k, v in itens
    ]
    hiper = run.get("hiperparametros", {})
    for chave in sorted(hiper):
        if any(p in chave.lower() for p in _HIPERPARAMETROS_EXIBIDOS) and isinstance(
            hiper[chave], str | int | float
        ):
            linhas.append(linha(escapar_latex(chave), _fmt_hiperparametro(hiper[chave])))
    return montar_tabela(
        legenda="Execução do treino do adaptador na plataforma",
        rotulo="tab:execucao-treino-pxp",
        alinhamento="ll",
        cabecalho=["Item", "Valor"],
        linhas=linhas,
        fonte="Elaborado pelo autor a partir do registro de execução e do trainer\\_state.json "
        "do run",
        proveniencia=prov,
    )


def tab_pipeline(pipe: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str | None:
    if pipe.empty:
        return None
    com_slm = bool(pipe["slm"].notna().any())
    gate = str(pipe["gate"].iloc[0])
    gate_linhas: list[tuple[str, ...]] = []
    f1_linhas: list[tuple[str, ...]] = []
    for versao in VERSOES:
        gate_linhas.append(sublinha(NOMES_VERSAO[versao]))
        f1_linhas.append(sublinha(NOMES_VERSAO[versao]))
        for r in pipe[pipe["versao"] == versao].itertuples(index=False):
            gate_linhas.append(
                linha(
                    fmt_num(r.limiar_gate, 2),
                    f"{fmt_int(r.n_resolvidos)} de {fmt_int(r.n_pares)}",
                    fmt_pct(r.fracao_resolvida_ponderada),
                    fmt_com_ic(r.precisao_gate, r.precisao_gate_ic_baixo, r.precisao_gate_ic_alto),
                )  # fmt: skip
            )
            if com_slm:
                f1_linhas.append(
                    linha(
                        fmt_num(r.limiar_gate, 2),
                        fmt_com_ic(r.f1_pipeline, r.f1_pipeline_ic_baixo, r.f1_pipeline_ic_alto),
                        fmt_num(r.f1_slm),
                        fmt_com_ic(r.delta_f1, r.delta_f1_ic_baixo, r.delta_f1_ic_alto),
                    )  # fmt: skip
                )
    nota = (
        "Pares com score do filtro igual ou acima do limiar são aceitos como "
        "\\textit{match} sem o SLM (dígito divergente vai sempre ao SLM); grade fixa, sem "
        f"ponto escolhido no teste. Estimativas ponderadas pelos estratos; {texto_ic(cfg)}"
    )
    tabelas = [
        montar_tabela(
            legenda=f"Pipeline progressivo sobre {nome_metodo(gate)}: pares resolvidos sem o SLM",
            rotulo="tab:pipeline-progressivo-pxp-gate",
            alinhamento="lrrr",
            cabecalho=[
                "Limiar do filtro",
                "Resolvidos (amostra bruta)",
                "Fração resolvida (ponderada)",
                "Precisão do filtro [IC]",
            ],
            linhas=gate_linhas,
            fonte="Elaborado pelo autor",
            nota=nota
            + ". Os resolvidos são a contagem bruta da amostra de pares; a fração resolvida é "
            "ponderada pelos estratos e é a fração de chamadas ao SLM evitadas",
            proveniencia=prov,
            tamanho="\\footnotesize\\setlength{\\tabcolsep}{4pt}",
        )
    ]
    if com_slm:
        tabelas.append(
            montar_tabela(
                legenda="Pipeline progressivo: F1 do pipeline combinado contra o SLM sozinho",
                rotulo="tab:pipeline-progressivo-pxp-f1",
                alinhamento="lrrr",
                cabecalho=[
                    "Limiar do filtro",
                    "F1 do pipeline [IC]",
                    "F1 do SLM",
                    "$\\Delta$F1 [IC]",
                ],
                linhas=f1_linhas,
                fonte="Elaborado pelo autor",
                nota=nota,
                proveniencia=prov,
                tamanho="\\footnotesize",
            )
        )
    return juntar_tabelas(tabelas)


def ler_classificacao_manual_erros(raiz: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lê a classificação manual do autor para os erros do LoRA (apêndice C) e a taxonomia
    aprovada. Os dois CSVs são insumos privados (ignorados pelo git): sem eles o 06 para, em vez de
    voltar à heurística. Tudo é lido como texto; só `n` e `score` viram número."""
    faltam = [str(c) for c in (ANOTACOES_ERROS, TAXONOMIA_ERROS) if not (raiz / c).is_file()]
    if faltam:
        raise FileNotFoundError(
            f"classificação manual dos erros ausente: {', '.join(faltam)}. São insumos privados "
            "do autor (fora do git); sem eles as tabelas do apêndice C não são geradas."
        )
    leitura = {"sep": ";", "dtype": str, "keep_default_na": False, "encoding": "utf-8"}
    anotacoes = pd.read_csv(raiz / ANOTACOES_ERROS, **leitura)  # type: ignore[call-overload]
    taxonomia = pd.read_csv(raiz / TAXONOMIA_ERROS, **leitura)  # type: ignore[call-overload]
    for nome, tabela, colunas in (
        (ANOTACOES_ERROS, anotacoes, COLUNAS_ANOTACAO_ERROS),
        (TAXONOMIA_ERROS, taxonomia, COLUNAS_TAXONOMIA_ERROS),
    ):
        ausentes = [c for c in colunas if c not in tabela.columns]
        if ausentes:
            raise ValueError(f"{nome} sem as colunas {ausentes}.")
    anotacoes["n"] = anotacoes["n"].astype(int)
    # par sem predição não tem score: célula vazia vira NaN e a tabela mostra `--`
    anotacoes["score"] = pd.to_numeric(anotacoes["score"].replace("", np.nan))
    return anotacoes.sort_values("n").reset_index(drop=True), taxonomia


def _score_diverge(do_csv: float, da_predicao: float) -> bool:
    """O CSV guarda o score com 4 casas; vazio (NaN) só vale se a predição também não tem score."""
    if np.isnan(do_csv) or np.isnan(da_predicao):
        return bool(np.isnan(do_csv) != np.isnan(da_predicao))
    return abs(do_csv - da_predicao) > 6e-5


def validar_classificacao_manual(
    anotacoes: pd.DataFrame, taxonomia: pd.DataFrame, teste: Teste, predicao: pd.DataFrame
) -> None:
    """A classificação do autor precisa cobrir exatamente os erros (FP e FN) do LoRA no teste:
    mesmo conjunto de `id_par`, mesmo tipo e o mesmo score, e toda categoria na taxonomia."""
    codigos = taxonomia["codigo"].tolist()
    if len(set(codigos)) != len(codigos):
        raise ValueError(f"códigos repetidos na taxonomia: {codigos}.")
    invalidas = sorted(set(anotacoes["categoria_autor"]) - set(codigos))
    if invalidas:
        raise ValueError(f"categorias fora da taxonomia (ou vazias): {invalidas}.")
    if anotacoes["id_par"].duplicated().any():
        raise ValueError("id_par repetido na classificação manual dos erros.")
    ids = teste.ids
    y = (teste.tabela["rotulo"] == "match").to_numpy()
    previsto = _previsto({"m": predicao}, "m", ids)
    esperado = {
        ids[i]: "FP" if previsto[i] else "FN" for i in range(len(ids)) if previsto[i] != y[i]
    }
    dado = dict(zip(anotacoes["id_par"], anotacoes["tipo"], strict=True))
    if set(dado) != set(esperado):
        raise ValueError(
            "a classificação manual não cobre os erros do LoRA no teste: "
            f"faltam {sorted(set(esperado) - set(dado))}, "
            f"a mais {sorted(set(dado) - set(esperado))}."
        )
    trocados = sorted(i for i in dado if dado[i] != esperado[i])
    if trocados:
        raise ValueError(f"tipo (FP/FN) diferente do que o teste dá para: {trocados}.")
    divergentes = [
        i
        for i, sc in zip(anotacoes["id_par"], anotacoes["score"], strict=True)
        if _score_diverge(float(sc), float(predicao.loc[i, "score"]))
    ]
    if divergentes:
        raise ValueError(f"score da classificação manual difere das predições para: {divergentes}.")


def montar_longtabela(
    *,
    legenda: str,
    rotulo: str,
    alinhamento: str,
    cabecalho: Sequence[str],
    linhas: Sequence[tuple[str, ...]],
    fonte: str,
    proveniencia: str,
    tamanho: str = "\\footnotesize",
    nota: str = "",
) -> str:
    """Uma `longtable` booktabs (quebra de página), com cabeçalho repetido e "continua" no pé das
    páginas que não são a última. Legenda, fonte (só a origem) e nota já vêm em LaTeX; células já
    formatadas e escapadas. O tamanho fica num grupo."""
    n = len(cabecalho)
    cab = " & ".join(cabecalho) + " \\\\\n"
    return "".join(
        [
            cabecalho_gerado(proveniencia),
            f"\\begingroup\n{tamanho}\n\\begin{{longtable}}{{{alinhamento}}}\n",
            f"\\caption{{{legenda}}}\n\\label{{{rotulo}}} \\\\\n",
            f"\\toprule\n{cab}\\midrule\n\\endfirsthead\n",
            f"\\toprule\n{cab}\\midrule\n\\endhead\n",
            f"\\midrule\n\\multicolumn{{{n}}}{{r}}{{\\footnotesize\\textit{{continua}}}} \\\\\n"
            "\\bottomrule\n\\endfoot\n\\bottomrule\n\\endlastfoot\n",
            "\n".join(_corpo(linhas, n)) + "\n",
            "\\end{longtable}\n\\endgroup\n",
            f"\\fonte{{{fonte}}}\n{_linha_nota(nota)}",
        ]
    )


def tab_taxonomia(anotacoes: pd.DataFrame, taxonomia: pd.DataFrame, prov: str) -> str:
    """Resumo por categoria da classificação manual do autor (T1 a T9, em ordem de código;
    categoria sem nenhum par aparece com zero) e total."""
    linhas: list[tuple[str, ...]] = []
    for r in taxonomia.itertuples(index=False):
        do_codigo = anotacoes[anotacoes["categoria_autor"] == r.codigo]
        fp, fn = int((do_codigo["tipo"] == "FP").sum()), int((do_codigo["tipo"] == "FN").sum())
        linhas.append(
            linha(
                escapar_latex(str(r.codigo)),
                escapar_latex(str(r.nome)),
                fmt_int(fp),
                fmt_int(fn),
                fmt_int(fp + fn),
            )  # fmt: skip
        )
    total_fp, total_fn = (
        int((anotacoes["tipo"] == "FP").sum()),
        int((anotacoes["tipo"] == "FN").sum()),
    )
    linhas.append(("meio",))
    linhas.append(
        linha("", "Total", fmt_int(total_fp), fmt_int(total_fn), fmt_int(total_fp + total_fn))
    )
    return montar_tabela(
        legenda="Taxonomia manual dos erros do Cross-Encoder (LoRA) no teste",
        rotulo="tab:taxonomia-erros-pxp",
        alinhamento="llrrr",
        cabecalho=["Código", "Categoria", "Falsos positivos", "Falsos negativos", "Total"],
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=(
            "Classificação manual, feita pelo autor, dos "
            f"{fmt_int(total_fp + total_fn)} pares que o Cross-Encoder errou no teste "
            f"({fmt_int(total_fp)} falsos positivos e {fmt_int(total_fn)} falsos negativos)"
        ),
        proveniencia=prov,
    )


def tab_exemplos(anotacoes: pd.DataFrame, prov: str) -> str:
    """Os pares errados pelo LoRA, um por linha, com a categoria e a observação do autor. As
    descrições vêm dos dados e a observação é texto do autor; ambas só são escapadas."""
    linhas: list[tuple[str, ...]] = []
    for r in anotacoes.itertuples(index=False):
        observacao = str(r.observacao_autor).strip()
        linhas.append(
            linha(
                fmt_int(r.n),
                str(r.tipo),
                escapar_latex(str(r.descricao_a)),
                escapar_latex(str(r.descricao_b)),
                fmt_num(r.score, 4),
                escapar_latex(str(r.categoria_autor)),
                escapar_latex(observacao) if observacao else TRACO,
            )  # fmt: skip
        )
    return montar_longtabela(
        legenda="Pares errados pelo Cross-Encoder (LoRA) no teste, "
        "com a categoria e a observação do autor",
        rotulo="tab:exemplos-erros-pxp",
        alinhamento=(
            "rl>{\\raggedright\\arraybackslash}p{2.8cm}>{\\raggedright\\arraybackslash}p{2.8cm}"
            "rl>{\\raggedright\\arraybackslash}p{5.4cm}"
        ),
        cabecalho=["N.º", "Tipo", "Descrição A", "Descrição B", "Score", "Cat.", "Observação"],
        linhas=linhas,
        fonte="Elaborado pelo autor a partir do teste anotado",
        nota=(
            "Score: fração das 64 amostras em que o Cross-Encoder respondeu ``mesmo produto''. "
            f"Categorias na Tabela~\\ref{{tab:taxonomia-erros-pxp}}. {NOTA_TRACO_OBSERVACAO}"
        ),
        proveniencia=prov,
        tamanho="\\scriptsize\\setlength{\\tabcolsep}{3pt}",
    )


def tab_tail_metricas(metricas: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str:
    linhas: list[tuple[str, ...]] = []
    for versao in baselines.VERSOES_TAIL:
        linhas.append(sublinha(NOMES_VERSAO_TAIL[versao]))
        do_versao = metricas[metricas["versao"] == versao]
        tcc = ordenar_metodos(do_versao.loc[do_versao["origem"] == "tcc", "baseline"].tolist())
        externos = [n for n in baselines.PREDICOES_TAIL if n in set(do_versao["baseline"])]
        for grupo in (tcc, externos):
            if grupo is externos and tcc and externos:
                linhas.append(LINHA_MEIA)
            for nome in grupo:
                r = do_versao[do_versao["baseline"] == nome].iloc[0]
                linhas.append(
                    linha(
                        _eh_lexico_ou_modelo(nome),
                        fmt_int(r.tp),
                        fmt_int(r.fp),
                        fmt_int(r.fn),
                        fmt_num(r.precisao),
                        fmt_num(r.recall),
                        fmt_com_ic(r.f1, r.f1_ic_baixo, r.f1_ic_alto),
                        fmt_num(r.pr_auc),
                    )  # fmt: skip
                )
    return montar_tabela(
        legenda="Conjunto externo da TAIL (exploratório)",
        rotulo="tab:tail-metricas",
        alinhamento="lrrrrrrr",
        cabecalho=["Método", "TP", "FP", "FN", "Precisão", "Revocação", "F1 [IC]", "PR-AUC"],
        linhas=linhas,
        fonte=(
            "Elaborado pelo autor a partir do \\textit{benchmark} de pares do Mercado Livre da "
            "TAIL (1.200 pares, 30 positivos)"
        ),
        nota=(
            "Resultado exploratório, de outro domínio, sem blocagem; o limiar vem da validação do "
            f"TCC. IC \\textit{{bootstrap}} percentil de {_nivel_ic(cfg)}\\% por cluster de "
            f"títulos ({_replicas_ic(cfg)}). {NOTA_TRACO}"
        ),
        proveniencia=prov,
        tamanho="\\footnotesize\\setlength{\\tabcolsep}{4pt}",
    )


def tab_tail_mcnemar(
    mc: pd.DataFrame, metricas: pd.DataFrame, cfg: Mapping[str, Any], prov: str
) -> str:
    tabelas: list[str] = []
    for versao in baselines.VERSOES_TAIL:
        linhas: list[tuple[str, ...]] = []
        do_versao = mc[mc["versao"] == versao]
        n_positivos = metricas.loc[metricas["versao"] == versao, "n_positivos"].unique()
        if len(n_positivos) != 1:
            raise ValueError(f"n_positivos da TAIL ({versao}) não é único: {list(n_positivos)}.")
        for nosso in ordenar_metodos(do_versao["baseline_tcc"].unique().tolist()):
            linhas.append(sublinha(nome_metodo(nosso)))
            for r in do_versao[do_versao["baseline_tcc"] == nosso].itertuples(index=False):
                linhas.append(
                    linha(
                        _eh_lexico_ou_modelo(str(r.baseline_tail)),
                        fmt_int(r.b),
                        fmt_int(r.c),
                        fmt_p(r.pvalor),
                        fmt_com_ic(r.delta_f1, r.delta_f1_ic_baixo, r.delta_f1_ic_alto),
                    )  # fmt: skip
                )
        sufixo = "completo" if versao == "completo" else "sem-sufixo"
        tabelas.append(
            montar_tabela(
                legenda=(
                    "Conjunto externo da TAIL (exploratório): McNemar exato pareado contra as "
                    f"predições salvas da TAIL, {NOMES_VERSAO_TAIL[versao]}"
                ),
                rotulo=f"tab:tail-mcnemar-{sufixo}",
                alinhamento="lrrrr",
                cabecalho=["Comparado com", "$b$", "$c$", "$p$ (exato)", "$\\Delta$F1 [IC]"],
                linhas=linhas,
                fonte="Elaborado pelo autor",
                nota=(
                    "$b$: só o método do TCC acerta; $c$: só o \\textit{baseline} da TAIL acerta. "
                    f"Com {fmt_int(n_positivos[0])} positivos, só diferenças grandes são "
                    "distinguíveis; $\\Delta$F1 com IC \\textit{bootstrap} percentil de "
                    f"{_nivel_ic(cfg)}\\% por cluster de títulos ({_replicas_ic(cfg)})"
                ),
                proveniencia=prov,
                tamanho="\\footnotesize",
            )
        )
    return juntar_tabelas(tabelas)


def tab_ablacao(ablacao: pd.DataFrame, cfg: Mapping[str, Any], prov: str) -> str | None:
    if ablacao.empty:
        return None
    linhas: list[tuple[str, ...]] = []
    for versao in VERSOES:
        linhas.append(sublinha(NOMES_VERSAO[versao]))
        for r in ablacao[ablacao["versao"] == versao].itertuples(index=False):
            linhas.append(
                linha(
                    NOMES_VARIANTE_ABLACAO.get(
                        str(r.variante), escapar_latex(str(r.variante).replace("_", " "))
                    ),
                    fmt_com_ic(r.f1, r.f1_ic_baixo, r.f1_ic_alto),
                    fmt_com_ic(r.delta_f1_vs_completo, r.delta_f1_ic_baixo, r.delta_f1_ic_alto),
                    fmt_int(r.b),
                    fmt_int(r.c),
                    fmt_p(r.pvalor),
                )  # fmt: skip
            )
    return montar_tabela(
        legenda="Ablação do adaptador: treino sem os dados da TAIL",
        rotulo="tab:ablacao-pxp",
        alinhamento="lrrrrr",
        cabecalho=["Variante", "F1 [IC]", "$\\Delta$F1 vs. principal [IC]", "$b$", "$c$", "$p$"],
        linhas=linhas,
        fonte="Elaborado pelo autor",
        nota=f"$b$: só a variante acerta; $c$: só o modelo principal acerta; {texto_ic(cfg)}",
        proveniencia=prov,
        tamanho="\\footnotesize",
    )


# ── Figuras (bytes em memória; PNG determinístico) e wrappers ────────────────────────────────────


def _png(fig: Any) -> bytes:
    buffer = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buffer, format="png", dpi=300, metadata={"Software": None})
    plt.close(fig)
    return buffer.getvalue()


class _FormatadorVirgula(mticker.ScalarFormatter):
    """Mesmo número de casas em todos os rótulos do eixo, com vírgula decimal (`0,05`, `0,10`) e
    sinal de menos Unicode (`−0,2`)."""

    def __call__(self, x: float, pos: int | None = None) -> str:
        return super().__call__(x, pos).replace(".", ",").replace("-", "\u2212")


def _eixo_com_virgula(eixo: Any) -> None:
    """Rótulos numéricos do eixo com vírgula decimal, casas fixas por eixo e `−` para negativos."""
    eixo.set_major_formatter(_FormatadorVirgula(useOffset=False))


# Rótulo de exibição das séries de perda do trainer_state.json (o dado não muda).
NOMES_SERIES_CURVA = {("Loss", "train"): "Perda de treino", ("Loss", "val"): "Perda de validação"}


# A versão não se distingue só pela cor: o marcador também muda (círculo cheio x quadrado vazado),
# para a leitura em preto e branco.
COR_VERSAO = {"com_adjudicacao": "C0", "sem_adjudicacao": "C1"}
ESTILO_VERSAO: dict[str, dict[str, Any]] = {
    "com_adjudicacao": {"fmt": "o", "color": "C0", "markerfacecolor": "C0"},
    "sem_adjudicacao": {"fmt": "s", "color": "C1", "markerfacecolor": "none"},
}


def figura_f1_ic(ponderado: pd.DataFrame, nivel_ic: str) -> bytes:
    todos = ponderado[ponderado["escopo"] == "todos_os_estratos"]
    metodos = ordenar_metodos(todos["metodo"].unique().tolist())
    fig, ax = plt.subplots(figsize=(6.3, 1.2 + 0.6 * len(metodos)))
    posicoes = np.arange(len(metodos))
    for deslocamento, versao in ((-0.15, "com_adjudicacao"), (0.15, "sem_adjudicacao")):
        linhas_ = [
            todos[(todos["versao"] == versao) & (todos["metodo"] == m)].iloc[0] for m in metodos
        ]
        f1s = np.array([float(r.f1) for r in linhas_])
        baixo = f1s - np.array([float(r.f1_ic_baixo) for r in linhas_])
        alto = np.array([float(r.f1_ic_alto) for r in linhas_]) - f1s
        ax.errorbar(f1s, posicoes + deslocamento, xerr=[baixo, alto], capsize=3,
                    label=NOMES_VERSAO[versao], **ESTILO_VERSAO[versao])  # fmt: skip
    ax.set_yticks(posicoes)
    ax.set_yticklabels([NOMES_METODOS.get(m, m) for m in metodos])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel(f"F1 ponderado (IC {nivel_ic}% por bootstrap estratificado)")
    _eixo_com_virgula(ax.xaxis)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    return _png(fig)


def figura_delta_f1(mc: pd.DataFrame, nivel_ic: str) -> bytes:
    referencia = str(mc["referencia"].iloc[0])
    comparados = ordenar_metodos(mc["comparado"].unique().tolist())
    fig, ax = plt.subplots(figsize=(6.3, 1.2 + 0.6 * len(comparados)))
    posicoes = np.arange(len(comparados))
    for deslocamento, versao in ((-0.15, "com_adjudicacao"), (0.15, "sem_adjudicacao")):
        linhas_ = [
            mc[(mc["versao"] == versao) & (mc["comparado"] == m)].iloc[0] for m in comparados
        ]
        delta = np.array([float(r.delta_f1) for r in linhas_])
        baixo = delta - np.array([float(r.delta_f1_ic_baixo) for r in linhas_])
        alto = np.array([float(r.delta_f1_ic_alto) for r in linhas_]) - delta
        ax.errorbar(delta, posicoes + deslocamento, xerr=[baixo, alto], capsize=3,
                    label=NOMES_VERSAO[versao], **ESTILO_VERSAO[versao])  # fmt: skip
    ax.axvline(0.0, color="gray", linewidth=1)
    ax.set_yticks(posicoes)
    ax.set_yticklabels([NOMES_METODOS.get(m, m) for m in comparados])
    ax.invert_yaxis()
    ax.set_xlabel(
        f"$\\Delta$F1 ponderado: {NOMES_METODOS.get(referencia, referencia)} menos o método\n"
        f"IC {nivel_ic}% por bootstrap estratificado pareado"
    )
    _eixo_com_virgula(ax.xaxis)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    return _png(fig)


def figura_pipeline(pipe: pd.DataFrame) -> bytes:
    """Fração resolvida e precisão do filtro, com e sem pares adjudicados.

    As curvas das duas versões quase coincidem; a versão «sem adjudicação» é desenhada por baixo,
    com marcadores vazados e maiores, para que as quatro séries da legenda apareçam na figura
    (parecer de 2026-12-08, item P55). Cor = a versão (a mesma das Figs. 5 e 6); marcador e
    traço = o que se mede.
    """
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    estilo: dict[str, dict[str, Any]] = {
        "com_adjudicacao": {"markersize": 6, "markerfacecolor": None, "zorder": 3},
        "sem_adjudicacao": {"markersize": 12, "markerfacecolor": "none", "zorder": 2},
    }
    for versao in VERSOES:
        parte = pipe[pipe["versao"] == versao]
        cheio = estilo[versao]["markerfacecolor"] is None
        ax.plot(parte["limiar_gate"], parte["fracao_resolvida_ponderada"], marker="o",
                color=COR_VERSAO[versao], markersize=estilo[versao]["markersize"],
                markerfacecolor=COR_VERSAO[versao] if cheio else "none",
                zorder=estilo[versao]["zorder"],
                label=f"fração resolvida, {NOMES_VERSAO[versao]}")  # fmt: skip
        ax.plot(parte["limiar_gate"], parte["precisao_gate"], marker="s", linestyle="--",
                color=COR_VERSAO[versao], markersize=estilo[versao]["markersize"],
                markerfacecolor=COR_VERSAO[versao] if cheio else "none",
                zorder=estilo[versao]["zorder"],
                label=f"precisão do filtro, {NOMES_VERSAO[versao]}")  # fmt: skip
    ax.set_ylim(-0.04, 1.06)
    ax.set_xticks(sorted(pipe["limiar_gate"].unique()))
    ax.set_xlabel("Limiar do score do filtro")
    ax.set_ylabel("Fração ponderada")
    _eixo_com_virgula(ax.xaxis)
    _eixo_com_virgula(ax.yaxis)
    ax.legend(fontsize=9, loc="best", markerscale=0.6, labelspacing=0.8)
    return _png(fig)


# Treino fino; validação mais grossa e com marcador, para a leitura em preto e branco.
ESTILO_CURVA: dict[str, dict[str, Any]] = {
    "train": {"linewidth": 1.0},
    "val": {"linewidth": 1.8, "marker": "o", "markersize": 3.5},
}


def figura_curvas(curvas: pd.DataFrame, resumo: Mapping[str, Any]) -> bytes:
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    for (titulo, serie), parte in curvas.groupby(["titulo", "serie"], sort=True):
        if "loss" not in f"{titulo}/{serie}".lower():
            continue
        parte = parte.sort_values("passo")
        ax.plot(
            parte["passo"], parte["valor"],
            label=NOMES_SERIES_CURVA.get((titulo, serie), f"{titulo}/{serie}"),
            **ESTILO_CURVA.get(str(serie), {}),
        )  # fmt: skip
    menor = resumo.get("menor_loss_de_validacao")
    if isinstance(menor, dict):
        ax.axvline(
            float(menor["passo"]), color="gray", linestyle=":", label="menor perda de validação"
        )
    ax.set_xlabel("Passo")
    ax.set_ylabel("Perda")
    _eixo_com_virgula(ax.yaxis)
    ax.legend()
    return _png(fig)


# ── Execução do treino: localização do run e curvas ──────────────────────────────────────────────


def localizar_run(raiz: Path, task_id: str | None) -> tuple[Path, Path] | None:
    """Curvas e resumo do run final. Com `task_id` na config, ambos precisam existir; sem ele, usa
    o único `run_pxp_*.json`; vários sem `task_id` é erro (o vínculo não é automático)."""
    pasta = raiz / TREINO
    if task_id is None:
        achados = sorted(pasta.glob(f"run_{ADAPTADOR}_*.json"))
        if not achados:
            return None
        if len(achados) > 1:
            raise ValueError(
                f"{len(achados)} runs em {pasta}: defina curvas.task_id em {CONFIG_EXPORTACAO}."
            )
        task_id = achados[0].stem.removeprefix(f"run_{ADAPTADOR}_")
    csv = pasta / f"curvas_{ADAPTADOR}_{task_id}.csv"
    resumo = pasta / f"run_{ADAPTADOR}_{task_id}.json"
    for caminho in (csv, resumo):
        if not caminho.is_file():
            raise FileNotFoundError(f"{caminho} não existe.")
    return csv, resumo


def ler_curvas(caminho: Path) -> pd.DataFrame:
    curvas = pd.read_csv(caminho)
    if list(curvas.columns) != ["titulo", "serie", "passo", "valor"]:
        raise ValueError(f"{caminho.name}: colunas fora do formato do `exportar-run`.")
    if not curvas.apply(lambda r: "loss" in f"{r['titulo']}/{r['serie']}".lower(), axis=1).any():
        raise ValueError(f"{caminho.name}: nenhuma curva de perda.")
    return curvas


# ── Proveniência, escrita atômica e relatório ────────────────────────────────────────────────────


def montar_proveniencia(raiz: Path, referencias: Mapping[str, ReferenciaDoMetodo]) -> str:
    """Linha de proveniência dos `.tex`: hashes curtos do registro, das configs e de cada método.
    Sem data e sem caminho absoluto (a saída precisa ser a mesma byte a byte)."""
    partes = [
        f"congelamento_avaliacao.json {harness.hash_insumo(raiz / REGISTRO_AVALIACAO)[:12]}",
        f"avaliacao.yaml {harness.hash_insumo(raiz / CONFIG_AVALIACAO)[:12]}",
        f"exportacao_resultados.yaml {harness.hash_insumo(raiz / CONFIG_EXPORTACAO)[:12]}",
    ]
    partes += [referencias[m].prova for m in ordenar_metodos(list(referencias))]
    return "Insumos: " + "; ".join(partes)


class Saidas:
    """O que o 06 vai gravar: `.tex` de tabela, figuras (png, wrapper) e CSVs intermediários."""

    def __init__(self) -> None:
        self.tabelas: dict[str, str] = {}
        self.figuras: dict[str, tuple[bytes, str]] = {}
        self.csvs: dict[str, pd.DataFrame] = {}

    def nomes(self) -> list[str]:
        return sorted([*self.tabelas, *self.figuras, *self.csvs])


def validar_allowlist(saidas: Saidas) -> None:
    """Só nomes da allowlist; nenhum colide com arquivos do 02, do 03, qualitativos ou legado."""
    for nome in saidas.tabelas:
        if nome not in TABELAS:
            raise ValueError(f"tabela {nome!r} fora da allowlist do 06.")
    for nome in saidas.figuras:
        if nome not in FIGURAS:
            raise ValueError(f"figura {nome!r} fora da allowlist do 06.")
    for nome in saidas.csvs:
        if nome not in CSVS:
            raise ValueError(f"CSV {nome!r} fora da allowlist do 06.")
    colisao = (set(saidas.tabelas) | set(saidas.figuras)) & NOMES_PROTEGIDOS
    if colisao:
        raise ValueError(f"o 06 não pode gravar {sorted(colisao)}: arquivos de outra origem.")


def _gravar_bytes_atomico(caminho: Path, conteudo: bytes) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        temporario.write_bytes(conteudo)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def gravar_saidas(raiz: Path, saidas: Saidas, relatorio: Mapping[str, Any]) -> list[Path]:
    """Grava tudo por troca atômica, só depois de a allowlist e todo o conteúdo estarem prontos.
    Sobrescreve (a saída é determinística; o diff do git é a auditoria); nunca apaga arquivo."""
    validar_allowlist(saidas)
    texto_relatorio = json.dumps(relatorio, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    gravados: list[Path] = []
    for nome, conteudo in saidas.tabelas.items():
        destino = raiz / LATEX_TABELAS / f"{nome}.tex"
        _gravar_bytes_atomico(destino, conteudo.encode("utf-8"))
        gravados.append(destino)
    for nome, (png, wrapper) in saidas.figuras.items():
        _gravar_bytes_atomico(raiz / LATEX_FIGURAS / f"{nome}.png", png)
        destino = raiz / LATEX_FIGURAS / f"{nome}.tex"
        _gravar_bytes_atomico(destino, wrapper.encode("utf-8"))
        gravados.append(destino)
    for nome, tabela in saidas.csvs.items():
        destino = raiz / METRICAS / f"{nome}.csv"
        _gravar_bytes_atomico(destino, tabela.to_csv(index=False).encode("utf-8"))
        gravados.append(destino)
    destino = raiz / RELATORIOS / f"{RELATORIO}.json"
    _gravar_bytes_atomico(destino, texto_relatorio.encode("utf-8"))
    gravados.append(destino)
    return gravados


# ── Orquestração ─────────────────────────────────────────────────────────────────────────────────

FONTE_FIGURA = "Elaborado pelo autor a partir do teste anotado"
FONTE_CURVAS = "Elaborado pelo autor a partir do trainer\\_state.json do treino na plataforma"


def _carregar_ablacao(
    raiz: Path,
    teste: Teste,
    variantes: Sequence[str],
    lexicais: Sequence[str],
    limiares: pd.DataFrame,
) -> tuple[dict[str, pd.DataFrame], dict[str, ReferenciaDoMetodo], dict[str, str]]:
    presentes: dict[str, pd.DataFrame] = {}
    referencias: dict[str, ReferenciaDoMetodo] = {}
    ausentes: dict[str, str] = {}
    for variante in variantes:
        pasta = raiz / PREDICOES / f"ablacao_{variante}"
        caminho = harness.caminho_predicoes(pasta, FATIA, "teste", "cross_encoder_lora")
        registro = caminho_registro_do_metodo(raiz, "cross_encoder_lora", variante)
        if not caminho.is_file() or not registro.is_file():
            ausentes[variante] = "sem predições do teste ou sem registro de congelamento"
            continue
        referencia = referencia_do_metodo(raiz, "cross_encoder_lora", lexicais, limiares, variante)
        presentes[variante] = ler_predicoes_conferidas(
            caminho, teste.ids, "cross_encoder_lora", "teste", referencia.hash_config,
            referencia.limiar,
        )  # fmt: skip
        referencias[f"cross_encoder_lora[{variante}]"] = referencia
    return presentes, referencias, ausentes


def montar_saidas(raiz: Path) -> tuple[Saidas, dict[str, Any]]:
    """Calcula e formata tudo em memória. Falha alto (sem gravar nada) se um registro de
    congelamento, os ids, o `hash_config` ou o limiar de alguma predição não baterem."""
    cfg = harness.carregar_config_avaliacao(raiz / CONFIG_AVALIACAO)
    cfg_exp = carregar_config_exportacao(raiz / CONFIG_EXPORTACAO)
    verificar_registro_da_avaliacao(raiz)
    teste = carregar_teste(raiz)
    limiares = pd.read_csv(raiz / LIMIARES)
    lexicais = list(cfg["metodos"])
    metodos = descobrir_metodos(raiz, cfg, cfg_exp["variantes"])
    exportacao_congelada = verificar_registro_da_exportacao(
        raiz,
        obrigatorio=ha_resultado_de_modelo(raiz, metodos, lexicais, cfg_exp["variantes"]),
    )

    predicoes, ignorados, referencias = carregar_predicoes(
        raiz, metodos, lexicais, limiares, "teste", teste.ids
    )
    if not predicoes:
        raise ValueError("nenhum método com predições do teste: nada a avaliar.")
    # Baseline externo (Luna): só no teste, nunca na TAIL; entra pelas mesmas funções dos demais.
    externo_luna = carregar_externo_luna(raiz, teste.ids)
    referencias_teste = dict(referencias)
    if externo_luna is not None:
        predicoes[luna.METODO] = externo_luna[0]
        referencias_teste[luna.METODO] = externo_luna[1]
    ordem_estratos = [str(e) for e in teste.resumo["estrato"]]
    saidas = Saidas()
    ausentes: dict[str, str] = {}
    avisos: list[str] = []

    # ── teste p×p
    calculo = calcular_teste(teste, predicoes, cfg)
    saidas.csvs["avaliacao_pxp_ponderado"] = calculo["ponderado"]
    saidas.csvs["avaliacao_pxp_por_estrato"] = calculo["por_estrato"]
    referencia = escolher_referencia(list(predicoes), lexicais, limiares)
    comparacoes = calcular_comparacoes(teste, predicoes, referencia, cfg)
    saidas.csvs["avaliacao_pxp_mcnemar"] = comparacoes["mcnemar"]
    saidas.csvs["avaliacao_pxp_mcnemar_por_estrato"] = comparacoes["mcnemar_estrato"]
    # Gate do pipeline progressivo: só entre os lexicais de escala [0, 1] (ver LEXICAIS_ESCALA_01).
    candidatos_gate = [m for m in lexicais if m in LEXICAIS_ESCALA_01]
    gate = melhor_lexical(limiares, candidatos_gate, list(predicoes))
    slm = "cross_encoder_lora" if "cross_encoder_lora" in predicoes else None
    pipeline = calcular_pipeline(
        teste, predicoes, gate, slm, cfg_exp["grade_gate"], cfg_exp["estratos_sempre_slm"], cfg
    )
    saidas.csvs["avaliacao_pxp_pipeline"] = pipeline
    erros = calcular_erros(teste, predicoes, list(dict.fromkeys([gate, *([slm] if slm else [])])))
    saidas.csvs["avaliacao_pxp_erros"] = erros["erros"]

    prov_teste = montar_proveniencia(raiz, referencias_teste)
    saidas.tabelas["tab_composicao_teste_pxp"] = tab_composicao(teste, prov_teste)
    saidas.tabelas["tab_resultados_teste_pxp"] = tab_resultados(
        calculo["ponderado"], cfg, prov_teste
    )
    saidas.tabelas["tab_teste_por_estrato_pxp"] = tab_por_estrato(
        calculo["por_estrato"], ordem_estratos, prov_teste
    )
    saidas.tabelas["tab_sensibilidade_teste_pxp"] = tab_sensibilidade(
        calculo["ponderado"], cfg, prov_teste
    )
    for nome, tex in (
        ("tab_mcnemar_pxp", tab_mcnemar(comparacoes["mcnemar"], referencia, cfg, prov_teste)),
        (
            "tab_mcnemar_por_estrato_pxp",
            tab_mcnemar_estrato(
                comparacoes["mcnemar_estrato"], ordem_estratos, referencia, prov_teste
            ),
        ),
        ("tab_pipeline_progressivo_pxp", tab_pipeline(pipeline, cfg, prov_teste)),
    ):
        if tex is None:
            ausentes[nome] = "sem dados (por exemplo, um único método)"
        else:
            saidas.tabelas[nome] = tex
    # Luna × Qwen zero-shot (R1b): comparação própria; o Luna é a referência (ΔF1 = Luna − Qwen).
    if luna.METODO in predicoes and "llama_zero_shot" in predicoes:
        so_dois = {m: predicoes[m] for m in (luna.METODO, "llama_zero_shot")}
        mc_luna = calcular_comparacoes(teste, so_dois, luna.METODO, cfg)["mcnemar"]
        saidas.csvs["avaliacao_pxp_mcnemar_luna_zero_shot"] = mc_luna
        saidas.tabelas["tab_mcnemar_luna_zero_shot_pxp"] = str(
            tab_mcnemar(
                mc_luna, luna.METODO, cfg, prov_teste, rotulo="tab:mcnemar-luna-zero-shot-pxp"
            )
        )
    else:
        ausentes["tab_mcnemar_luna_zero_shot_pxp"] = "sem predições do Luna ou do Qwen zero-shot"
    if slm is None:
        for nome in ("tab_taxonomia_erros_pxp", "tab_exemplos_erros_pxp"):
            ausentes[nome] = (
                "sem predições do cross_encoder_lora (a classificação é dos erros dele)"
            )
    else:
        anotacoes_erros, taxonomia_erros = ler_classificacao_manual_erros(raiz)
        validar_classificacao_manual(anotacoes_erros, taxonomia_erros, teste, predicoes[slm])
        saidas.tabelas["tab_taxonomia_erros_pxp"] = tab_taxonomia(
            anotacoes_erros, taxonomia_erros, prov_teste
        )
        saidas.tabelas["tab_exemplos_erros_pxp"] = tab_exemplos(anotacoes_erros, prov_teste)

    # ── figuras do teste
    def figura(nome: str, png: bytes, legenda: str, rotulo: str, fonte: str = FONTE_FIGURA) -> None:
        wrapper = montar_figura_tex(
            nome_png=f"{nome}.png", legenda=legenda, rotulo=rotulo, fonte=fonte,
            proveniencia=prov_teste,
        )  # fmt: skip
        saidas.figuras[nome] = (png, wrapper)

    figura(
        "fig_f1_ic_pxp", figura_f1_ic(calculo["ponderado"], _nivel_ic(cfg)),
        "F1 ponderado no teste, com e sem pares adjudicados",
        "fig:f1-ic-pxp",
    )  # fmt: skip
    if not comparacoes["mcnemar"].empty:
        figura(
            "fig_delta_f1_pxp", figura_delta_f1(comparacoes["mcnemar"], _nivel_ic(cfg)),
            f"Diferença de F1 ponderado: {nome_metodo(referencia)} menos cada método",
            "fig:delta-f1-pxp",
        )  # fmt: skip
    figura(
        "fig_pipeline_progressivo_pxp", figura_pipeline(pipeline),
        f"Pipeline progressivo sobre {nome_metodo(gate)}: fração resolvida e precisão do filtro",
        "fig:pipeline-progressivo-pxp",
    )  # fmt: skip

    # ── Kappa, validação
    if (raiz / KAPPA).is_file():
        saidas.tabelas["tab_kappa_reteste_pxp"] = tab_kappa(pd.read_csv(raiz / KAPPA), prov_teste)
    else:
        ausentes["tab_kappa_reteste_pxp"] = f"{KAPPA} não existe"
    modelos_limiar = [m for m in referencias if m not in lexicais]
    tabelas_limiar = [limiares[limiares["metodo"].isin([m for m in referencias if m in lexicais])]]
    tabelas_limiar += [pd.read_csv(caminho_limiar_do_metodo(raiz, m)) for m in modelos_limiar]
    if externo_luna is not None and externo_luna[2]:  # limiar P2: o CSV congelado do Luna
        tabelas_limiar.append(pd.read_csv(raiz / luna.LIMIAR_CSV))
    saidas.tabelas["tab_limiares_validacao_pxp"] = tab_limiares(
        pd.concat(tabelas_limiar, ignore_index=True), cfg, prov_teste
    )
    if (raiz / VALIDACAO_POR_ESTRATO).is_file():
        saidas.tabelas["tab_validacao_por_estrato_pxp"] = tab_validacao_estratos(
            pd.read_csv(raiz / VALIDACAO_POR_ESTRATO), prov_teste
        )
    else:
        ausentes["tab_validacao_por_estrato_pxp"] = f"{VALIDACAO_POR_ESTRATO} não existe"

    # ── TAIL (exploratória)
    ids_tail = [f"tail_{i:05d}" for i in range(N_TAIL)]
    predicoes_tail, ignorados_tail, referencias_tail = carregar_predicoes(
        raiz, metodos, lexicais, limiares, "tail_benchmark", ids_tail
    )
    tail_tabelas: dict[str, pd.DataFrame] | None = None
    if any(m not in lexicais for m in predicoes_tail):
        try:
            baselines._exigir_no_registro(
                [
                    raiz / DADOS_TAIL / "MANIFEST.sha256",
                    raiz / DADOS_TAIL / baselines.BENCHMARK_TAIL,
                ],
                raiz / REGISTRO_AVALIACAO, raiz,
            )  # fmt: skip
            tail = baselines.ler_predicoes_tail(raiz / DADOS_TAIL, N_TAIL)
            tail_tabelas = calcular_tail(tail, predicoes_tail, cfg)
        except FileNotFoundError as falha:
            avisos.append(f"TAIL do modelo não recalculada (dados locais ausentes): {falha}")
    if tail_tabelas is None:
        tail_tabelas = ler_tail_dos_csvs_do_04(raiz)
    if tail_tabelas is None:
        for nome in ("tab_tail_metricas", "tab_tail_mcnemar"):
            ausentes[nome] = "sem benchmark da TAIL (nem CSVs do 04 nem predições)"
    else:
        saidas.csvs["avaliacao_tail_metricas"] = tail_tabelas["metricas"]
        saidas.csvs["avaliacao_tail_mcnemar"] = tail_tabelas["mcnemar"]
        prov_tail = montar_proveniencia(raiz, {**referencias, **referencias_tail})
        saidas.tabelas["tab_tail_metricas"] = tab_tail_metricas(
            tail_tabelas["metricas"], cfg, prov_tail
        )
        saidas.tabelas["tab_tail_mcnemar"] = tab_tail_mcnemar(
            tail_tabelas["mcnemar"], tail_tabelas["metricas"], cfg, prov_tail
        )

    # ── execução e curvas do treino
    run = localizar_run(raiz, cfg_exp["task_id"])
    if run is None:
        for nome in ("tab_execucao_treino_pxp", "fig_curvas_treino_pxp"):
            ausentes[nome] = "sem run exportado (`05 exportar-run`) em resultados/treino/"
    else:
        curvas = ler_curvas(run[0])
        resumo_run = json.loads(run[1].read_text(encoding="utf-8"))
        saidas.tabelas["tab_execucao_treino_pxp"] = tab_execucao(resumo_run, prov_teste)
        figura(
            "fig_curvas_treino_pxp", figura_curvas(curvas, resumo_run),
            "Curvas de perda do treino do adaptador",
            "fig:curvas-treino-pxp", FONTE_CURVAS,
        )  # fmt: skip

    # ── ablação (fase 3)
    variantes_pred, referencias_ablacao, ablacao_ausente = _carregar_ablacao(
        raiz, teste, cfg_exp["variantes"], lexicais, limiares
    )
    ablacao_gerada = False
    if variantes_pred and "cross_encoder_lora" in predicoes:
        ablacao = calcular_ablacao(teste, predicoes["cross_encoder_lora"], variantes_pred, cfg)
        saidas.csvs["avaliacao_pxp_ablacao"] = ablacao
        prov_ablacao = montar_proveniencia(raiz, {**referencias, **referencias_ablacao})
        tex = tab_ablacao(ablacao, cfg, prov_ablacao)
        if tex is not None:
            saidas.tabelas["tab_ablacao_pxp"] = tex
            ablacao_gerada = True
    if not ablacao_gerada:
        ausentes["tab_ablacao_pxp"] = (
            "ablação não executada (sem variantes com registro e predições)"
        )

    pxd = sorted((raiz / PREDICOES).glob("produto_canonico_*.parquet"))
    relatorio = {
        "metodos_avaliados": ordenar_metodos(list(predicoes)),
        "metodos_ignorados": {**ignorados, **{f"tail:{k}": v for k, v in ignorados_tail.items()}},
        "referencia_mcnemar": referencia,
        "metodos_externos": [luna.METODO] if externo_luna is not None else [],
        "gate_pipeline": gate,
        "secoes_ausentes": dict(sorted(ausentes.items())),
        "ablacao_variantes_ausentes": ablacao_ausente,
        "fatia_produto_dicionario": (
            "predições presentes, mas o cálculo da fatia ainda não está implementado (T15)"
            if pxd
            else "ausente (T15 bloqueada: sem teste produto x dicionário nem adaptador)"
        ),
        "avisos": avisos,
        "exportacao_congelada": exportacao_congelada,
        "insumos": prov_teste,
        "gerados": saidas.nomes(),
    }
    return saidas, relatorio


def executar(raiz: Path = Path(".")) -> list[Path]:
    """Calcula tudo em memória e só então grava (tudo ou nada na validação; troca atômica por
    arquivo). Devolve os arquivos gravados."""
    raiz = Path(raiz)
    saidas, relatorio = montar_saidas(raiz)
    gravados = gravar_saidas(raiz, saidas, relatorio)
    for nome, motivo in relatorio["secoes_ausentes"].items():
        logger.warning("%s ausente: %s", nome, motivo)
    logger.info(
        "06: %d arquivos gravados (%s)", len(gravados), ", ".join(relatorio["metodos_avaliados"])
    )
    return gravados


def _argumentos(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Script 06 (spec 004): consolida as predições congeladas e exporta tabelas "
        "e figuras de resultado para latex/tcc_artigo/. Exige o registro de congelamento válido."
    )
    parser.add_argument("--raiz", type=Path, default=Path("."), help="raiz do repositório")
    return parser.parse_args(list(argv))


def main(argv: Sequence[str] | None = None) -> None:
    args = _argumentos(sys.argv[1:] if argv is None else argv)
    executar(args.raiz)


if __name__ == "__main__":
    main()
