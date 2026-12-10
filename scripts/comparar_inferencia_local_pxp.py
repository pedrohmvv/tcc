"""
comparar_inferencia_local_pxp.py — comparação pré-registrada das variantes locais no TESTE p×p.

Auxiliar, fora da numeração 01–06. Lê as predições (L0 da plataforma, L1, L1m, M16, M8, M4 e o
Luna) já gravadas e calcula, só com funções do harness (nada reimplementado): F1 ponderado com IC
estratificado, ΔF1 pareado contra o L1 com IC e McNemar exato, em `com_adjudicacao` (primário) e
`sem_adjudicacao` (sensibilidade). Critério H2 do pré-registro (seção 2): variante aceitável se
muda ≤ 3 decisões frente ao L1 E o limite inferior do IC 95% do ΔF1 ≥ −0,05.

Lê o rótulo do teste (via `carregar_teste` do 06), como o pré-registro autoriza para estas métricas.
Bootstrap: seed 42, n_boot 10.000, nível 0,95 (igual ao harness).

Também gera, sem recalcular nada, as duas tabelas LaTeX do texto (D20, D22): a da inferência local
(`tab_inferencia_local_pxp.tex`, a partir do CSV completo e dos registros de energia) e a de custo
(`tab_custo_computacional_pxp.tex`, a partir de `configs/custo_computacional.yaml` e dos
registros de execução). Linha de preço em dólar sem `fonte` e `acessado_em` é omitida (D21).

Uso: uv run python scripts/comparar_inferencia_local_pxp.py [--raiz .] [--so-tex]
  --so-tex  só gera os `.tex` a partir do CSV completo já gravado (não recalcula nem lê o rótulo).
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import logging
import math
from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
import yaml

log = logging.getLogger(__name__)

SEED, N_BOOT, NIVEL = 42, 10_000, 0.95
MARGEM_DELTA_F1 = -0.05
MAX_DECISOES_TROCADAS = 3
PASTA = Path("resultados/predicoes")
METODOS = {
    "L0": PASTA / "produto_produto_teste_cross_encoder_lora.parquet",
    "L1": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_l1.parquet",
    "L1m": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_l1m.parquet",
    "M16": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_bf16.parquet",
    "M8": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_q8.parquet",
    "M4": PASTA / "externos/produto_produto_teste_cross_encoder_lora_local_mlx_q4.parquet",
    "Luna": PASTA / "externos/produto_produto_teste_gpt_6_luna.parquet",
}
REFERENCIA = "L1"
CSV_COMPLETO = Path("resultados/inferencia_local/comparacao_teste_completa.csv")
PASTA_ENERGIA = Path("resultados/inferencia_local/energia")
CONFIG_CUSTO = Path("configs/custo_computacional.yaml")
TEX_INFERENCIA = Path("latex/tcc_artigo/tabelas/tab_inferencia_local_pxp.tex")
TEX_CUSTO = Path("latex/tcc_artigo/tabelas/tab_custo_computacional_pxp.tex")
VARIANTES_LOCAIS = {
    "L1": "L1 (PyTorch)",
    "M16": "M16 (MLX)",
    "M8": "M8 (MLX)",
    "M4": "M4 (MLX)",
}
SCRIPT = "scripts/comparar_inferencia_local_pxp.py"
TRACO = "--"


def _carregar(nome: str, arquivo: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nome, Path(__file__).parent / arquivo)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def comparar(raiz: Path) -> pd.DataFrame:
    harness = _carregar("harness_avaliacao_cmp", "harness_avaliacao.py")
    f06 = _carregar("avaliacao_exportacao_cmp", "06_avaliacao_exportacao.py")
    teste = f06.carregar_teste(raiz)
    predicoes = {m: pd.read_parquet(raiz / c).set_index("id_par") for m, c in METODOS.items()}
    linhas = []
    for versao in ("com_adjudicacao", "sem_adjudicacao"):
        do_teste = teste.versao(versao)
        ids = do_teste["id_par"].tolist()
        y = (do_teste["rotulo"] == "match").to_numpy()
        estratos = do_teste["estrato"].to_numpy()
        prev = {m: p.loc[ids, "predicao"].to_numpy(dtype=bool) for m, p in predicoes.items()}
        for metodo, previsto in prev.items():
            pond = harness.metricas_ponderadas(y, previsto, estratos, teste.populacao)
            baixo, alto = harness.ic_ponderado(
                y, previsto, estratos, teste.populacao,
                metrica="f1", n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
            )  # fmt: skip
            bruto = harness.metricas_binarias(y, previsto)
            linha = {
                "versao": versao,
                "metodo": metodo,
                "n_pares": len(ids),
                "precisao_ponderada": pond["precisao"],
                "recall_ponderado": pond["recall"],
                "f1_ponderado": pond["f1"],
                "f1_ic_baixo": baixo,
                "f1_ic_alto": alto,
            }
            for metrica in ("precisao", "recall"):
                m_baixo, m_alto = harness.ic_ponderado(
                    y, previsto, estratos, teste.populacao,
                    metrica=metrica, n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
                )  # fmt: skip
                linha[f"{metrica}_ic_baixo"], linha[f"{metrica}_ic_alto"] = m_baixo, m_alto
            linha |= {
                "precisao_bruta": bruto["precisao"], "recall_bruto": bruto["recall"],
                "f1_bruto": bruto["f1"], "tp": bruto["tp"], "fp": bruto["fp"],
                "fn": bruto["fn"], "tn": bruto["tn"],
            }  # fmt: skip
            if metodo != REFERENCIA:
                ref = prev[REFERENCIA]
                delta, (d_baixo, d_alto) = harness.diferenca_ponderada_ic(
                    y, previsto, ref, estratos, teste.populacao,
                    metrica="f1", n_boot=N_BOOT, seed=SEED, nivel=NIVEL,
                )  # fmt: skip
                mc = harness.mcnemar_exato(y, previsto, ref)
                trocadas = int((previsto != ref).sum())
                linha |= {
                    "delta_f1_vs_L1": delta, "delta_ic_baixo": d_baixo, "delta_ic_alto": d_alto,
                    "mcnemar_b": mc.b, "mcnemar_c": mc.c, "mcnemar_p": mc.pvalor,
                    "decisoes_trocadas_vs_L1": trocadas,
                }  # fmt: skip
                if metodo in {"L1m", "M16", "M8", "M4"}:
                    linha["h2_aceitavel"] = bool(
                        trocadas <= MAX_DECISOES_TROCADAS and d_baixo >= MARGEM_DELTA_F1
                    )
            linhas.append(linha)
    return pd.DataFrame(linhas)


_F06: ModuleType | None = None


def _f06() -> ModuleType:
    """O 06, só para os formatadores (`fmt_*`, `escapar_latex`); carregado uma vez."""
    global _F06
    if _F06 is None:
        _F06 = _carregar("avaliacao_exportacao_cmp", "06_avaliacao_exportacao.py")
    return _F06


def _cabecalho(proveniencia: str) -> str:
    return f"% Gerado automaticamente por {SCRIPT} — não editar à mão.\n% {proveniencia}\n"


def _montar_tabela(
    *,
    legenda: str,
    rotulo: str,
    alinhamento: str,
    cabecalho: list[str],
    corpo: list[str],
    fonte: str,
    proveniencia: str,
    tamanho: str = "\\small",
    nota: str = "",
) -> str:
    """`table` booktabs; `corpo` já vem em LaTeX (linhas `a & b \\\\` e `\\midrule`)."""
    return (
        _cabecalho(proveniencia)
        + "\\begin{table}[htbp]\n\\centering\n"
        + f"\\caption{{{legenda}}}\n\\label{{{rotulo}}}\n{tamanho}\n"
        + f"\\begin{{tabular}}{{{alinhamento}}}\n\\toprule\n"
        + " & ".join(cabecalho)
        + " \\\\\n\\midrule\n"
        + "\n".join(corpo)
        + "\n\\bottomrule\n\\end{tabular}\n\\vspace{2mm}\n"
        + f"\\fonte{{{fonte}}}\n"
        + (f"\\nota{{{nota}}}\n" if nota else "")
        + "\\end{table}\n"
    )


def _sim_nao(valor: object) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return TRACO
    return "sim" if bool(valor) else "não"


def tabela_inferencia_local_tex(completa: pd.DataFrame, energia: Mapping[str, float]) -> str:
    """Tabela da inferência local (L1, M16, M8, M4), `com_adjudicacao` (versão primária).

    `completa` é o CSV completo do comparador; `energia` mapeia variante → energia incremental por
    par em Wh. Nada é recalculado: só formatado (vírgula decimal, negativo em modo matemático).
    """
    f = _f06()
    base = completa[completa["versao"] == "com_adjudicacao"].set_index("metodo")
    corpo = []
    for variante, nome in VARIANTES_LOCAIS.items():
        if variante not in base.index:
            raise ValueError(f"variante {variante} ausente do CSV completo (com_adjudicacao)")
        r = base.loc[variante]
        wh = energia.get(variante)
        corpo.append(
            " & ".join(
                [
                    nome,
                    f.fmt_num(r["f1_ponderado"], 3),
                    f.fmt_com_ic(r["delta_f1_vs_L1"], r["delta_ic_baixo"], r["delta_ic_alto"], 4),
                    f.fmt_int(r["decisoes_trocadas_vs_L1"]),
                    _sim_nao(r.get("h2_aceitavel")),
                    f.fmt_num(r["memoria_pico_gb"], 2),
                    f.fmt_num(r["tempo_por_par_s"], 3),
                    f.fmt_num(None if wh is None else wh * 1000, 3),
                ]
            )
            + " \\\\"
        )
    return _montar_tabela(
        legenda=(
            "Inferência local do modelo final no teste (290 pares): "
            "variação do F1 contra o L1 e recursos"
        ),
        rotulo="tab:inferencia-local-pxp",
        alinhamento="lrrrcrr@{\\hspace{6pt}}r",
        cabecalho=[
            "Variante",
            "F1 pond.",
            "$\\Delta$F1 [IC 95\\%]",
            "Trocas",
            "Aceit.",
            "Mem. (GB)",
            "s/par",
            "mWh/par",
        ],
        corpo=corpo,
        fonte="Elaborado pelo autor a partir das predições e das medições locais",
        nota=(
            "Apple M4; energia incremental estimada por \\textit{powermetrics}. "
            "--: não se aplica (o L1 é a referência)"
        ),
        proveniencia=f"Fonte: {CSV_COMPLETO} e {PASTA_ENERGIA}/energia_teste_*.json.",
        tamanho="\\footnotesize\\setlength{\\tabcolsep}{3pt}",
    )


def carregar_custo(caminho: Path) -> dict[str, Any]:
    """Lê o YAML de custo; falha cedo se faltar uma das três seções."""
    cfg = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    for chave in ("execucoes_plataforma", "luna", "precos"):
        if chave not in cfg:
            raise ValueError(f"{caminho}: seção `{chave}` ausente")
    return cfg  # type: ignore[no-any-return]


def _data_iso(valor: object) -> dt.date | None:
    if isinstance(valor, dt.datetime):
        return valor.date()
    if isinstance(valor, dt.date):
        return valor
    if isinstance(valor, str):
        try:
            return dt.date.fromisoformat(valor.strip())
        except ValueError:
            return None
    return None


def precos_validos(precos: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Linhas de preço com valor, fonte e data de acesso; as demais são omitidas (D21)."""
    validos: list[dict[str, Any]] = []
    for linha in precos:
        valor = linha.get("valor_usd")
        fonte = linha.get("fonte")
        data = _data_iso(linha.get("acessado_em"))
        ok_valor = (
            isinstance(valor, int | float) and not isinstance(valor, bool) and valor >= 0
        )  # fmt: skip
        texto_fonte = fonte.strip() if isinstance(fonte, str) else ""
        if not (ok_valor and texto_fonte and data is not None and linha.get("rotulo")):
            log.warning("preço %r omitido: sem valor, fonte ou data de acesso", linha.get("id"))
            continue
        validos.append({**linha, "fonte": texto_fonte, "acessado_em": data})
    return validos


def _fmt_minutos(minutos: float) -> str:
    """Minutos com uma casa, vírgula e arredondamento meio para cima (18,25 → 18,3)."""
    valor = Decimal(repr(round(minutos, 6))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{valor}".replace(".", ",")


def _minutos(registro: Mapping[str, Any]) -> float:
    def instante(chave: str) -> dt.datetime:
        return dt.datetime.fromisoformat(str(registro[chave]).replace("Z", "+00:00"))

    return (instante("terminou_em") - instante("enviado_em")).total_seconds() / 60


def _fonte_custo(validos: list[dict[str, Any]]) -> str:
    """Nota de fonte da tabela de custo; leva as URLs dos preços (a célula é estreita)."""
    nota = "Elaborado pelo autor a partir dos registros de execução e de importação"
    urls = sorted({p["fonte"] for p in validos if str(p["fonte"]).startswith("http")})
    if urls:
        nota += ". Preços: " + "; ".join(f"\\url{{{u}}}" for u in urls)
    return nota


def tabela_custo_tex(cfg: Mapping[str, Any], raiz: Path) -> str:
    """Tabela de custo: tempo na plataforma, tokens do Luna e (só com fonte) preços em dólar."""
    f = _f06()
    celula_origem = "\\raggedright\\arraybackslash"
    corpo = ["\\multicolumn{3}{l}{\\textit{Modelo final na plataforma (1 GPU H100 80 GB)}} \\\\"]
    for ex in cfg["execucoes_plataforma"]:
        registro = json.loads((raiz / ex["registro"]).read_text(encoding="utf-8"))
        corpo.append(
            f"{f.escapar_latex(ex['rotulo'])} & {_fmt_minutos(_minutos(registro))} min & "
            "registro de execução \\\\"
        )
    lu = cfg["luna"]
    imp = json.loads((raiz / lu["importacao"]).read_text(encoding="utf-8"))
    n = imp["n_chamadas"]
    corpo += [
        "\\midrule",
        f"\\multicolumn{{3}}{{l}}{{\\textit{{{f.escapar_latex(lu['rotulo'])}}}}} \\\\",
        f"Chamadas & {f.fmt_int(n)} & registro de importação \\\\",
        f"Tokens de entrada & {f.fmt_int(imp['prompt_tokens_medio'] * n)} & "
        "registro de importação \\\\",
        f"Tokens de saída & {f.fmt_int(imp['completion_tokens_medio'] * n)} & "
        "registro de importação \\\\",
        f"Latência média por chamada & {f.fmt_num(imp['latencia_media_s'], 2)} s & "
        "registro de importação \\\\",
    ]
    validos = precos_validos(cfg["precos"])
    if validos:
        corpo += ["\\midrule", "\\multicolumn{3}{l}{\\textit{Preços de referência (US\\$)}} \\\\"]
        for p in validos:
            rotulo_origem = f.escapar_latex(str(p.get("origem") or p["fonte"]))
            origem = f"{rotulo_origem}, acesso em {p['acessado_em']:%d/%m/%Y}"
            corpo.append(
                f"{f.escapar_latex(p['rotulo'])} & {f.fmt_num(p['valor_usd'], 2)} & {origem} \\\\"
            )
    return _montar_tabela(
        legenda="Custo computacional do modelo final e do \\textit{baseline} externo",
        rotulo="tab:custo-computacional-pxp",
        alinhamento=f"lr>{{{celula_origem}}}p{{4.2cm}}",
        cabecalho=["Item", "Valor", "Origem"],
        corpo=corpo,
        fonte=_fonte_custo(validos),
        proveniencia=f"Fonte: {CONFIG_CUSTO} e os registros nele indicados.",
    )


def energia_por_variante(raiz: Path) -> dict[str, float]:
    """Energia incremental por par (Wh) de cada variante local, dos registros de energia."""
    saida = {}
    for variante in VARIANTES_LOCAIS:
        arquivo = raiz / PASTA_ENERGIA / f"energia_teste_{variante}.json"
        saida[variante] = float(
            json.loads(arquivo.read_text(encoding="utf-8"))["energia_por_par_wh"]
        )
    return saida


def gerar_tex(raiz: Path) -> list[Path]:
    """Grava as duas tabelas `.tex` a partir do CSV completo já gravado e do YAML de custo."""
    completa = pd.read_csv(raiz / CSV_COMPLETO)
    destinos = {
        raiz / TEX_INFERENCIA: tabela_inferencia_local_tex(completa, energia_por_variante(raiz)),
        raiz / TEX_CUSTO: tabela_custo_tex(carregar_custo(raiz / CONFIG_CUSTO), raiz),
    }
    for caminho, conteudo in destinos.items():
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(conteudo, encoding="utf-8")
    return list(destinos)


def principal(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path("."))
    ap.add_argument(
        "--so-tex", action="store_true", help="só gera os .tex a partir do CSV completo"
    )
    args = ap.parse_args(argv)
    raiz = args.raiz
    if args.so_tex:
        for caminho in gerar_tex(raiz):
            print(json.dumps({"saida": str(caminho)}))
        return 0
    tabela = comparar(raiz)
    destino = raiz / CSV_COMPLETO
    if destino.exists():
        raise SystemExit(f"{destino} já existe; não sobrescrevo.")
    recursos = raiz / "resultados/inferencia_local/recursos_teste.csv"
    if (
        recursos.is_file()
    ):  # memória, tempo, CPU e GPU das variantes locais (L0 e Luna ficam vazios)
        tabela = tabela.merge(
            pd.read_csv(recursos).drop(columns=["n_pares"]),
            left_on="metodo", right_on="variante", how="left",
        ).drop(columns=["variante"])  # fmt: skip
    tabela.to_csv(destino, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20, "display.precision", 4):
        print(tabela[tabela["versao"] == "com_adjudicacao"].dropna(axis=1, how="all").T.to_string())
    print(json.dumps({"saida": str(destino), "seed": SEED, "n_boot": N_BOOT}))
    for caminho in gerar_tex(raiz):
        print(json.dumps({"saida": str(caminho)}))
    return 0


if __name__ == "__main__":
    np.random.seed(SEED)
    raise SystemExit(principal())
