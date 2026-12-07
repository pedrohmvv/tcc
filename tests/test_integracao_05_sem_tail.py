"""
test_integracao_05_sem_tail.py — Camada 3: o SFT da ablação "sem TAIL" pelo 05, em `tmp_path`, com
transporte falso (spec 004 RF3; plano de 2026-12-04, D1 a D8).

A variante `sem_tail` tira do treino as linhas de origem `tail_*` e mantém o sintético. O que se
garante: o manifesto do modelo principal não muda; validação, teste e TAIL de inferência têm os
mesmos ids; nenhum `tail_*` no SFT da variante; o resto do payload é idêntico ao do principal; e a
cadeia validação -> congelar -> teste grava onde o 06 lê.
"""

from __future__ import annotations

import json
import shutil

import pandas as pd
import pytest
from test_integracao_05_ablacao import PRED
from test_integracao_05_finetuning import (
    _ROOT,
    AMBIENTE,
    TAIL,
    TESTE,
    VAL,
    _config_pronta,
    _load,
    _montar_raiz,
    _saida,
    _vi,
    f,
    h,
)
from test_integracao_05_fonte_sintetica import _com_bloco, particoes  # noqa: F401 (fixture)

V = "sem_tail"
OVERLAY = f"finetuning_pxp_ablacao_{V}.yaml"
LORA_V = "orgteste/tcc-em/qwen35-2b-pxp-semtail-lora-s42"
PASTA_T = f"resultados/treino/ablacao_{V}"
PASTA_P = f"resultados/predicoes/ablacao_{V}"
REGISTRO_V = f"configs/congelamento_avaliacao_pxp_cross_encoder_lora_{V}.json"


@pytest.fixture
def ctx(tmp_path, particoes):  # noqa: F811
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True)  # a config real treina COM o sintético
    shutil.copy(_ROOT / "configs" / OVERLAY, raiz / "configs")
    vi = _vi(particoes)
    kw = {"raiz": raiz, "validacao_na_blocagem_fn": lambda r: vi, "n_tail_esperado": 3}
    base = f.exportar("pxp", **kw)
    padrao = (raiz / "resultados/treino/manifesto_exportacao_pxp.json").read_bytes()
    variante = f.exportar("pxp", ablacao=V, **kw)
    return {"raiz": raiz, "vi": vi, "base": base, "var": variante, "tmp": tmp_path,
            "padrao": padrao, "particoes": particoes, "kw": kw}  # fmt: skip


def _treino_do_sft(ctx, manifesto) -> pd.DataFrame:
    d = manifesto["datasets"][manifesto["dataset_sft_id"]]
    return pd.read_parquet(ctx["raiz"] / d["diretorio"] / "splits" / "train.parquet")


def test_sft_da_variante_nao_tem_tail_e_mantem_o_sintetico(ctx):
    base, var = ctx["base"], ctx["var"]
    treino_b, treino_v = _treino_do_sft(ctx, base), _treino_do_sft(ctx, var)
    assert treino_b["origem"].str.startswith("tail_").sum() == 2
    assert not treino_v["origem"].str.startswith("tail_").any()
    assert (treino_v["origem"] == "sintetico_gerador").sum() == 1
    assert len(treino_v) == len(treino_b) - 2
    assert set(treino_v["id"]) == set(treino_b["id"]) - {"bb0000000004", "bb0000000005"}
    contagens = var["contagens"]["treino_por_origem"]
    assert not any(k.startswith("tail_") for k in contagens)
    assert contagens["sintetico_gerador"] == 1
    assert var["fonte_tail"] == {
        "incluida": False,
        "n_excluidas": 2,
        "por_origem": {"tail_negativo": 1, "tail_variante": 1},
    }
    assert "fonte_tail" not in base and var["ablacao"] == V
    assert var["dataset_sft_id"] != base["dataset_sft_id"]


def test_validacao_teste_e_tail_sao_os_mesmos_e_o_manifesto_principal_nao_muda(ctx):
    raiz, base, var = ctx["raiz"], ctx["base"], ctx["var"]
    for chave in ("dataset_validacao_id", "dataset_teste_id", "dataset_tail_id"):
        assert var[chave] == base[chave]
    assert var["ids_validacao"] == base["ids_validacao"]
    padrao = raiz / "resultados/treino/manifesto_exportacao_pxp.json"
    assert f.exportar("pxp", ablacao=V, **ctx["kw"]) == var  # idempotente
    assert padrao.read_bytes() == ctx["padrao"]
    assert json.loads((raiz / PASTA_T / "manifesto_exportacao_pxp.json").read_text()) == var


def test_exportar_sem_ablacao_continua_igual_com_a_tail(ctx):
    """Prova de não regressão no caminho do principal: com a TAIL e sem `fonte_tail` na config."""
    assert "fonte_tail" not in f.carregar_config_da_variante("pxp", None, ctx["raiz"] / "configs")
    assert _treino_do_sft(ctx, ctx["base"])["origem"].str.startswith("tail_").sum() == 2
    assert f.exportar("pxp", **ctx["kw"]) == ctx["base"]


def test_preparar_upload_da_variante_vai_para_a_pasta_dela(ctx):
    raiz = ctx["raiz"]
    pastas = f.preparar_upload("pxp", raiz=raiz, datasets_escolhidos=["sft"], commit="c",
                               ablacao=V)  # fmt: skip
    assert [p.parent.name for p in pastas] == [f"ablacao_{V}"]
    assert pastas[0].name == ctx["var"]["dataset_sft_id"]


def test_payload_da_variante_so_muda_nomes_e_dados(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    base = f.preparar_run("pxp", "treino", raiz=raiz, env=AMBIENTE, exigir=True)
    var = f.preparar_run("pxp", "treino", raiz=raiz, env=AMBIENTE, exigir=True, ablacao=V)
    pb, pv = base.payload, var.payload
    assert pv["output_model_ref"]["model_id"] == LORA_V != pb["output_model_ref"]["model_id"]
    assert pv["trainer_configuration"]["output_model_name"] == "qwen35-2b-pxp-semtail-lora-r16-s42"
    assert pv["datasets_configuration"]["dataset_id"] == ctx["var"]["dataset_sft_id"]
    for chave in ("training_hyperparameters", "trainable_parameters", "checkpoint_config"):
        assert pv["trainer_configuration"][chave] == pb["trainer_configuration"][chave]
    assert pv["model_configuration"] == pb["model_configuration"]
    caminho = f.gravar_payload_censurado(raiz, "pxp", var)
    assert caminho == raiz / PASTA_T / "payload_pxp_treino.json"


def test_cadeia_da_variante_grava_onde_o_06_le(ctx):
    raiz = ctx["raiz"]
    val = _saida(raiz, ctx["var"], "dataset_validacao_id", "validation", VAL,
                 ctx["tmp"] / "v.parquet", lora=LORA_V)  # fmt: skip
    f.importar("pxp", "validacao", "lora", val, raiz=raiz, ablacao=V,
               validacao_na_blocagem_fn=lambda r: ctx["vi"])  # fmt: skip
    registro = f.congelar_limiar("pxp", "lora", "2026-12-08", raiz=raiz, ablacao=V)
    assert registro == raiz / REGISTRO_V
    insumos = json.loads(registro.read_text("utf-8"))["insumos"]
    assert insumos["config_ablacao"]["caminho"] == f"configs/{OVERLAY}"
    assert insumos["manifesto"]["caminho"] == f"{PASTA_T}/manifesto_exportacao_pxp.json"
    teste = _saida(raiz, ctx["var"], "dataset_teste_id", "test", TESTE, ctx["tmp"] / "t.parquet",
                   lora=LORA_V)  # fmt: skip
    f.importar("pxp", "teste", "lora", teste, raiz=raiz, ablacao=V,
               validacao_na_blocagem_fn=lambda r: ctx["vi"])  # fmt: skip
    pred = pd.read_parquet(raiz / PASTA_P / PRED.format("teste"))
    assert set(pred["metodo"]) == {"cross_encoder_lora"}
    seis = _load("06_avaliacao_exportacao.py")
    seis.verificar_registro_do_metodo(raiz, "cross_encoder_lora", V)
    assert seis.caminho_registro_do_metodo(raiz, "cross_encoder_lora", V) == raiz / REGISTRO_V
    h.verificar_congelamento(raiz / REGISTRO_V, raiz)
    assert not (raiz / "resultados/predicoes" / PRED.format("teste")).exists()
    assert TAIL  # o conjunto da TAIL de inferência é o mesmo (conferido em ids acima)
