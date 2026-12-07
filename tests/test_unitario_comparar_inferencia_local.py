"""Testes dos geradores `.tex` do comparador da inferência local (F2, item 4; D20, D21, D22).

Cobrem só o que o comparador acrescentou: a tabela da inferência local, a de custo e a regra de
que preço em dólar sem `fonte` e `acessado_em` é omitido. O cálculo das métricas (que lê o rótulo
do teste) não é exercitado aqui; o CSV que ele grava é conferido por hash fora dos testes.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import logging
from pathlib import Path
from types import ModuleType
from typing import Any

import pandas as pd
import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]


def _carregar() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "comparar_inferencia_local_pxp_teste", RAIZ / "scripts/comparar_inferencia_local_pxp.py"
    )
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


cmp = _carregar()


def _preco(**mudancas: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "luna_entrada",
        "rotulo": "gpt-6-luna, entrada (por 1 milhão de tokens)",
        "valor_usd": 1.5,
        "fonte": "Página oficial de preços, seção X",
        "acessado_em": dt.date(2026, 12, 8),
    }
    base.update(mudancas)
    return base


# --- D21: preço sem fonte verificada é omitido ------------------------------------------------


def test_preco_completo_e_mantido_com_data_em_objeto_ou_texto() -> None:
    validos = cmp.precos_validos([_preco(), _preco(id="b", acessado_em="2026-12-09")])

    assert [p["id"] for p in validos] == ["luna_entrada", "b"]
    assert validos[1]["acessado_em"] == dt.date(2026, 12, 9)


@pytest.mark.parametrize(
    "mudanca",
    [
        {"fonte": None},
        {"fonte": ""},
        {"fonte": "   "},
        {"fonte": 7},
        {"acessado_em": None},
        {"acessado_em": "ontem"},
        {"acessado_em": "08/12/2026"},
        {"valor_usd": None},
        {"valor_usd": -1},
        {"valor_usd": "1,5"},
        {"valor_usd": True},
        {"rotulo": ""},
    ],
)
def test_preco_incompleto_e_omitido_com_aviso(
    mudanca: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        validos = cmp.precos_validos([_preco(**mudanca), _preco(id="ok")])

    assert [p["id"] for p in validos] == ["ok"]
    assert "omitido" in caplog.text


def test_preco_sem_as_chaves_de_fonte_e_data_e_omitido() -> None:
    sem_chaves = {"id": "x", "rotulo": "sem nada", "valor_usd": 2.0}

    assert cmp.precos_validos([sem_chaves]) == []


def test_config_versionada_so_tem_preco_com_fonte_e_data() -> None:
    cfg = cmp.carregar_custo(RAIZ / cmp.CONFIG_CUSTO)

    assert len(cmp.precos_validos(cfg["precos"])) == len(cfg["precos"])


def test_carregar_custo_exige_as_tres_secoes(tmp_path: Path) -> None:
    ruim = tmp_path / "custo.yaml"
    ruim.write_text(yaml.safe_dump({"execucoes_plataforma": [], "luna": {}}), encoding="utf-8")

    with pytest.raises(ValueError, match="precos"):
        cmp.carregar_custo(ruim)


# --- tabela de custo --------------------------------------------------------------------------


def _montar_insumos_de_custo(raiz: Path, precos: list[dict[str, Any]]) -> dict[str, Any]:
    (raiz / "registros").mkdir(parents=True)
    # 20 min 28 s -> 20,5; 18 min 15 s -> 18,25 -> 18,3 (meio para cima)
    for nome, ini, fim in [
        ("treino", "2026-12-03T04:35:43Z", "2026-12-03T04:56:11Z"),
        ("tail", "2026-12-03T19:21:04Z", "2026-12-03T19:39:19Z"),
    ]:
        (raiz / f"registros/{nome}.json").write_text(
            json.dumps({"enviado_em": ini, "terminou_em": fim}), encoding="utf-8"
        )
    (raiz / "registros/luna.json").write_text(
        json.dumps(
            {
                "n_chamadas": 870,
                "prompt_tokens_medio": 86.82068965517242,
                "completion_tokens_medio": 4.0,
                "latencia_media_s": 1.4527942528735633,
            }
        ),
        encoding="utf-8",
    )
    return {
        "execucoes_plataforma": [
            {"id": "treino", "rotulo": "Treino", "registro": "registros/treino.json"},
            {"id": "tail", "rotulo": "TAIL", "registro": "registros/tail.json"},
        ],
        "luna": {"rotulo": "Luna_x, teste", "importacao": "registros/luna.json"},
        "precos": precos,
    }


def test_tabela_de_custo_sem_preco_nao_tem_linha_em_dolar(tmp_path: Path) -> None:
    cfg = _montar_insumos_de_custo(tmp_path, [_preco(fonte=None)])

    tex = cmp.tabela_custo_tex(cfg, tmp_path)

    assert tex.startswith("% Gerado automaticamente por scripts/comparar_inferencia_local_pxp.py")
    assert r"\label{tab:custo-computacional-pxp}" in tex
    assert r"\fonte{" in tex
    assert "20,5 min" in tex and "18,3 min" in tex  # vírgula decimal, meio para cima
    assert "870" in tex and "75.534" in tex and "3.480" in tex and "1,45 s" in tex
    assert "Luna\\_x" in tex  # escape de LaTeX no rótulo
    assert "Preços" not in tex and "US" not in tex and "luna_entrada" not in tex
    assert "20.5" not in tex and "1.45" not in tex  # nada com ponto decimal


def test_tabela_de_custo_inclui_so_o_preco_com_fonte_e_data(tmp_path: Path) -> None:
    cfg = _montar_insumos_de_custo(
        tmp_path,
        [
            _preco(fonte="Fonte_A", rotulo="Preço A", valor_usd=1.1),
            _preco(id="sem_fonte", rotulo="Preço B", fonte=""),
            _preco(id="sem_data", rotulo="Preço C", acessado_em=None),
        ],
    )

    tex = cmp.tabela_custo_tex(cfg, tmp_path)

    assert "Preço A & 1,10 & Fonte\\_A, acesso em 08/12/2026" in tex
    assert "Preço B" not in tex and "Preço C" not in tex


def test_fmt_minutos_meio_para_cima() -> None:
    assert cmp._fmt_minutos(18.25) == "18,3"
    assert cmp._fmt_minutos(20.4667) == "20,5"
    assert cmp._fmt_minutos(0.04) == "0,0"


# --- tabela da inferência local ---------------------------------------------------------------


def _completa() -> pd.DataFrame:
    linhas = []
    for versao in ("com_adjudicacao", "sem_adjudicacao"):
        for metodo, f1, delta, trocas, h2 in [
            ("L0", 0.846, -0.001, 1, None),
            ("L1", 0.8473, None, None, None),
            ("M16", 0.8473, 0.0, 0, True),
            ("M8", 0.8409, -0.0064, 2, True),
            ("M4", 0.8256, -0.0217, 5, False),
        ]:
            linhas.append(
                {
                    "versao": versao,
                    "metodo": metodo,
                    "f1_ponderado": f1 if versao == "com_adjudicacao" else 0.1,
                    "delta_f1_vs_L1": delta,
                    "delta_ic_baixo": None if delta is None else delta - 0.01,
                    "delta_ic_alto": None if delta is None else delta + 0.01,
                    "decisoes_trocadas_vs_L1": trocas,
                    "h2_aceitavel": h2,
                    "memoria_pico_gb": 2.5,
                    "tempo_por_par_s": 0.1894,
                }
            )
    return pd.DataFrame(linhas)


def test_tabela_inferencia_local_formata_sem_recalcular() -> None:
    energia = {"L1": 0.00074, "M16": 0.0009, "M8": 0.00091, "M4": 0.00088}

    tex = cmp.tabela_inferencia_local_tex(_completa(), energia)

    assert tex.startswith("% Gerado automaticamente por scripts/comparar_inferencia_local_pxp.py")
    assert r"\label{tab:inferencia-local-pxp}" in tex and r"\fonte{" in tex
    linha_l1 = next(x for x in tex.splitlines() if x.startswith("L1 "))
    assert linha_l1.count("--") == 3  # ΔF1, trocas e veredito: o L1 é a referência
    assert "0,847" in linha_l1 and "0,740" in linha_l1  # F1 e mWh/par (Wh x 1000)
    linha_m8 = next(x for x in tex.splitlines() if x.startswith("M8 "))
    assert "$-$0,0064 [$-$0,0164; 0,0036]" in linha_m8  # 4 casas, negativo em modo matemático
    assert "& 2 & sim &" in linha_m8
    assert "& 5 & não &" in next(x for x in tex.splitlines() if x.startswith("M4 "))
    assert not any(x.startswith("L0 ") for x in tex.splitlines())  # só as variantes locais
    assert "0,100" not in tex  # usa só `com_adjudicacao`


def test_tabela_inferencia_local_exige_as_quatro_variantes() -> None:
    incompleta = _completa()
    incompleta = incompleta[incompleta["metodo"] != "M4"]

    with pytest.raises(ValueError, match="M4"):
        cmp.tabela_inferencia_local_tex(incompleta, {})


# --- geração ponta a ponta em tmp_path --------------------------------------------------------


def _montar_raiz(raiz: Path) -> None:
    (raiz / "configs").mkdir()
    (raiz / "resultados/inferencia_local/energia").mkdir(parents=True)
    cfg = _montar_insumos_de_custo(raiz, [])
    (raiz / "configs/custo_computacional.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    _completa().to_csv(raiz / cmp.CSV_COMPLETO, index=False)
    for variante in cmp.VARIANTES_LOCAIS:
        (raiz / cmp.PASTA_ENERGIA / f"energia_teste_{variante}.json").write_text(
            json.dumps({"energia_por_par_wh": 0.0009}), encoding="utf-8"
        )


def test_so_tex_grava_as_duas_tabelas_e_nao_toca_no_csv(tmp_path: Path) -> None:
    _montar_raiz(tmp_path)
    csv = tmp_path / cmp.CSV_COMPLETO
    antes = csv.read_bytes()

    assert cmp.principal(["--raiz", str(tmp_path), "--so-tex"]) == 0

    assert (tmp_path / cmp.TEX_INFERENCIA).read_text(encoding="utf-8").count("\\begin{table}") == 1
    assert (tmp_path / cmp.TEX_CUSTO).read_text(encoding="utf-8").count("\\begin{table}") == 1
    assert csv.read_bytes() == antes


def test_geracao_e_deterministica(tmp_path: Path) -> None:
    _montar_raiz(tmp_path)

    cmp.gerar_tex(tmp_path)
    primeira = (tmp_path / cmp.TEX_CUSTO).read_bytes(), (tmp_path / cmp.TEX_INFERENCIA).read_bytes()
    cmp.gerar_tex(tmp_path)
    segunda = (tmp_path / cmp.TEX_CUSTO).read_bytes(), (tmp_path / cmp.TEX_INFERENCIA).read_bytes()

    assert primeira == segunda
