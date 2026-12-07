"""
test_integracao_05_ablacao.py — Camada 3: o 2º SFT da ablação (sem sintético) pelo 05, em
`tmp_path`, com transporte, serviço e SDK falsos (spec 004 RF3; plano de 2026-12-01).

A variante `sem_sintetico` herda a config do adaptador por um overlay restrito
(`configs/finetuning_pxp_ablacao_sem_sintetico.yaml`) e grava tudo nos caminhos que o script 06 já
lê para a ablação (`_carregar_ablacao`, `caminho_limiar_do_metodo`, `caminho_registro_do_metodo`):
- manifesto, limiar, importação, payloads e registros em `resultados/treino/ablacao_sem_sintetico/`;
- predições em `resultados/predicoes/ablacao_sem_sintetico/`, com `metodo = cross_encoder_lora`
  (nenhum nome de método novo: o harness congelado não muda);
- registro do limiar em `configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_sintetico.json`.

O que se garante: a variante nunca toca nos arquivos do modelo principal (SFT 1, com sintético),
nomes de `model_id`/`run_name` próprios, a saída de um adaptador não passa pelo outro e o
contrato bate com o 06 (verificado chamando o próprio 06).
"""

from __future__ import annotations

import json
import shutil

import pandas as pd
import pytest
from test_integracao_05_finetuning import (
    _ROOT,
    AMBIENTE,
    DRY_OK,
    LORA,
    MOMENTO,
    TAIL,
    TESTE,
    VAL,
    ServicoFalso,
    Transporte,
    _config_pronta,
    _load,
    _montar_raiz,
    _saida,
    _sem_segredo_nem_infra,
    _trainer_state,
    _vi,
    f,
    h,
)
from test_integracao_05_fonte_sintetica import _com_bloco, particoes  # noqa: F401 (fixture)

V = "sem_sintetico"
OVERLAY = f"finetuning_pxp_ablacao_{V}.yaml"
LORA_V = "orgteste/tcc-em/qwen35-2b-pxp-semsint-lora-s42"  # sufixo do overlay real
PASTA_T = f"resultados/treino/ablacao_{V}"
PASTA_P = f"resultados/predicoes/ablacao_{V}"
PRED = "produto_produto_{}_cross_encoder_lora.parquet"
REGISTRO_V = f"configs/congelamento_avaliacao_pxp_cross_encoder_lora_{V}.json"
REGISTRO_BASE = "configs/congelamento_avaliacao_pxp_cross_encoder_lora.json"


@pytest.fixture
def ctx(tmp_path, particoes):  # noqa: F811
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True)  # a config do adaptador leva o sintético, como a real
    shutil.copy(_ROOT / "configs" / OVERLAY, raiz / "configs")
    vi = _vi(particoes)
    kw = {"raiz": raiz, "validacao_na_blocagem_fn": lambda r: vi, "n_tail_esperado": 3}
    base = f.exportar("pxp", **kw)
    variante = f.exportar("pxp", ablacao=V, **kw)
    return {"raiz": raiz, "vi": vi, "base": base, "var": variante, "tmp": tmp_path}


def _importar(ctx, conjunto, saida, *, ablacao=V, variante="lora"):
    return f.importar(
        "pxp", conjunto, variante, saida, raiz=ctx["raiz"], ablacao=ablacao,
        validacao_na_blocagem_fn=lambda r: ctx["vi"],
    )  # fmt: skip


def _saida_de(ctx, chave, split, n_a, nome, *, lora=LORA_V, manifesto="var"):
    return _saida(ctx["raiz"], ctx[manifesto], chave, split, n_a, ctx["tmp"] / nome, lora=lora)


def _cadeia(ctx, *, ablacao=V, lora=LORA_V, prefixo="v"):
    """Validação -> congelar -> teste -> TAIL, para a variante (ou para a base, `ablacao=None`)."""
    manifesto = "var" if ablacao else "base"
    val = _saida_de(ctx, "dataset_validacao_id", "validation", VAL, f"{prefixo}_val.parquet",
                    lora=lora, manifesto=manifesto)  # fmt: skip
    _importar(ctx, "validacao", val, ablacao=ablacao)
    registro = f.congelar_limiar("pxp", "lora", "2026-12-05", raiz=ctx["raiz"], ablacao=ablacao)
    teste = _saida_de(ctx, "dataset_teste_id", "test", TESTE, f"{prefixo}_teste.parquet",
                      lora=lora, manifesto=manifesto)  # fmt: skip
    _importar(ctx, "teste", teste, ablacao=ablacao)
    tail = _saida_de(ctx, "dataset_tail_id", "test", TAIL, f"{prefixo}_tail.parquet",
                     lora=lora, manifesto=manifesto)  # fmt: skip
    _importar(ctx, "tail_benchmark", tail, ablacao=ablacao)
    return registro


# ── exportar e subir ────────────────────────────────────────────────────────────────────────────


def test_exportar_da_variante_nao_toca_no_manifesto_do_modelo_principal(ctx):
    raiz = ctx["raiz"]
    padrao = raiz / "resultados/treino/manifesto_exportacao_pxp.json"
    antes = padrao.read_bytes()
    kw = {"raiz": raiz, "validacao_na_blocagem_fn": lambda r: ctx["vi"], "n_tail_esperado": 3}
    assert f.exportar("pxp", ablacao=V, **kw) == ctx["var"]  # idempotente
    assert padrao.read_bytes() == antes
    assert json.loads((raiz / PASTA_T / "manifesto_exportacao_pxp.json").read_text()) == ctx["var"]
    b, v = ctx["base"], ctx["var"]
    assert v["dataset_sft_id"] != b["dataset_sft_id"] and b["fonte_sintetica"]["incluida"] is True
    assert "fonte_sintetica" not in v
    for chave in ("dataset_validacao_id", "dataset_teste_id", "dataset_tail_id"):
        assert v[chave] == b[chave]  # mesma validação, teste e TAIL nas duas variantes
    # o principal (com sintético) arquiva uma cópia do manifesto pelo id do SFT; a variante não
    # deixa cópia nem outro manifesto ao lado do padrão
    id8 = b["dataset_sft_id"].rsplit("-", 1)[-1]
    assert sorted(p.name for p in (raiz / "resultados/treino").glob("manifesto_*")) == [
        "manifesto_exportacao_pxp.json",
        f"manifesto_exportacao_pxp_{id8}.json",
    ]


def test_subir_da_variante_envia_so_o_sft_e_registra_na_pasta_dela(ctx):
    ja_enviados = [ctx["base"][c] for c in ("dataset_validacao_id", "dataset_teste_id",
                                            "dataset_tail_id")]  # fmt: skip
    svc = ServicoFalso(existentes=ja_enviados)
    ids = f.subir("pxp", raiz=ctx["raiz"], env=AMBIENTE, servico=svc, ablacao=V,
                  datasets_escolhidos=["sft"], commit="c", agora=MOMENTO)  # fmt: skip
    assert ids == [ctx["var"]["dataset_sft_id"]] and list(svc.salvos) == ids
    assert (ctx["raiz"] / PASTA_T / "subida_pxp.json").is_file()
    assert not (ctx["raiz"] / "resultados/treino/subida_pxp.json").exists()
    assert f.subir("pxp", raiz=ctx["raiz"], env={}, so_verificar=True, ablacao=V) == [
        ctx["var"][c] for c in ("dataset_sft_id", "dataset_validacao_id", "dataset_teste_id",
                                "dataset_tail_id")
    ]  # fmt: skip


# ── payload, submeter, acompanhar ───────────────────────────────────────────────────────────────


def test_payload_da_variante_tem_model_id_run_name_e_dataset_proprios(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    base = f.preparar_run("pxp", "treino", raiz=raiz, env=AMBIENTE, exigir=True)
    var = f.preparar_run("pxp", "treino", raiz=raiz, env=AMBIENTE, exigir=True, ablacao=V)
    pb, pv = base.payload, var.payload
    assert pb["output_model_ref"]["model_id"] == LORA
    assert pv["output_model_ref"]["model_id"] == LORA_V
    assert pv["trainer_configuration"]["output_model_name"] == "qwen35-2b-pxp-semsint-lora-r16-s42"
    assert pv["datasets_configuration"]["dataset_id"] == ctx["var"]["dataset_sft_id"]
    # hiperparâmetros, LoRA, seeds e checkpoint idênticos (só os nomes e os dados mudam)
    for chave in ("training_hyperparameters", "trainable_parameters", "checkpoint_config"):
        assert pv["trainer_configuration"][chave] == pb["trainer_configuration"][chave]
    assert pv["model_configuration"] == pb["model_configuration"]
    caminho = f.gravar_payload_censurado(raiz, "pxp", var)
    assert caminho == raiz / PASTA_T / "payload_pxp_treino.json"
    assert not (raiz / "resultados/treino/payload_pxp_treino.json").exists()
    _sem_segredo_nem_infra(caminho.read_text("utf-8"))


def test_submeter_e_acompanhar_a_variante_gravam_o_registro_na_pasta_dela(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    t = Transporte(DRY_OK, (200, {"task_id": "TV1"}))
    assert f.submeter_run("pxp", "treino", raiz=raiz, env=AMBIENTE, transporte=t, agora=MOMENTO,
                          ablacao=V) == "TV1"  # fmt: skip
    destino = raiz / PASTA_T / "execucao_pxp_treino_TV1.json"
    registro = json.loads(destino.read_text("utf-8"))
    assert registro["ablacao"] == V and registro["hf_token_no_payload"] is True
    assert registro["tier"] == "h100-x1"
    assert list(registro["datasets"]) == [ctx["var"]["dataset_sft_id"]]
    manifesto = raiz / PASTA_T / "manifesto_exportacao_pxp.json"
    assert registro["manifesto_sha256"] == f._sha_bytes(manifesto)
    assert not list((raiz / "resultados/treino").glob("execucao_*"))
    t2 = Transporte((200, {"status": "DONE", "message": "ok"}))
    f.acompanhar_run("pxp", "TV1", raiz=raiz, env=AMBIENTE, transporte=t2,
                     dormir=lambda s: None, agora=MOMENTO)  # fmt: skip
    assert json.loads(destino.read_text("utf-8"))["status_final"] == "DONE"


def test_registro_sem_hf_token_no_ambiente_diz_que_o_token_nao_foi(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    env = {k: v for k, v in AMBIENTE.items() if k != "HF_TOKEN"}
    t = Transporte(DRY_OK, (200, {"task_id": "T7"}))
    f.submeter_run("pxp", "treino", raiz=raiz, env=env, transporte=t, agora=MOMENTO)
    assert "hf_token" not in json.loads(t.chamadas[1][2])
    registro = json.loads((raiz / "resultados/treino/execucao_pxp_treino_T7.json").read_text())
    assert registro["hf_token_no_payload"] is False and "ablacao" not in registro


def test_zero_shot_nao_tem_variante_de_ablacao(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    with pytest.raises(ValueError, match="ablação"):
        f.preparar_run("pxp", "inferencia", raiz=raiz, env=AMBIENTE, exigir=True,
                       variante="zero_shot", conjunto="teste", ablacao=V)  # fmt: skip
    with pytest.raises(ValueError, match="ablação"):
        f.congelar_limiar("pxp", "zero_shot", "2026-12-05", raiz=raiz, ablacao=V)
    with pytest.raises(ValueError, match="ablação"):
        _importar(ctx, "validacao", ctx["tmp"] / "x.parquet", variante="zero_shot")


def test_inferencia_da_variante_usa_o_adaptador_dela(ctx):
    raiz = ctx["raiz"]
    _config_pronta(raiz)
    run = f.preparar_run("pxp", "inferencia", raiz=raiz, env=AMBIENTE, exigir=True,
                         variante="lora", conjunto="validacao", ablacao=V)  # fmt: skip
    spec = run.payload["model_specifications"][0]
    assert spec["model_ref"]["model_id"] == LORA_V
    assert spec["dataset_id"] == ctx["base"]["dataset_validacao_id"]  # a mesma validação
    assert f.gravar_payload_censurado(raiz, "pxp", run).parent == raiz / PASTA_T


# ── importar, congelar e o contrato do 06 ───────────────────────────────────────────────────────


def test_cadeia_da_variante_grava_onde_o_06_le_e_nao_toca_no_principal(ctx):
    raiz = ctx["raiz"]
    registro = _cadeia(ctx)
    assert registro == raiz / REGISTRO_V
    insumos = json.loads(registro.read_text("utf-8"))["insumos"]
    assert insumos["config_ablacao"]["caminho"] == f"configs/{OVERLAY}"
    assert insumos["limiar"]["caminho"] == f"{PASTA_T}/limiar_pxp_cross_encoder_lora.csv"
    assert insumos["manifesto"]["caminho"] == f"{PASTA_T}/manifesto_exportacao_pxp.json"
    assert {"script_05", "config", "template", "registro_avaliacao"} <= set(insumos)
    for conjunto in ("validacao", "teste", "tail_benchmark"):
        pred = pd.read_parquet(raiz / PASTA_P / PRED.format(conjunto))
        assert set(pred["metodo"]) == {"cross_encoder_lora"}  # o mesmo nome: harness intocado
        assert not (raiz / "resultados/predicoes" / PRED.format(conjunto)).exists()
    assert not (raiz / REGISTRO_BASE).exists()
    assert not (raiz / "resultados/treino/limiar_pxp_cross_encoder_lora.csv").exists()

    # o próprio 06 aceita o registro, o limiar e as predições da variante
    seis = _load("06_avaliacao_exportacao.py")
    seis.verificar_registro_do_metodo(raiz, "cross_encoder_lora", V)
    assert seis.caminho_limiar_do_metodo(raiz, "cross_encoder_lora", V).is_file()
    assert seis.caminho_registro_do_metodo(raiz, "cross_encoder_lora", V) == raiz / REGISTRO_V
    ref = seis.referencia_do_metodo(raiz, "cross_encoder_lora", ["tfidf"], pd.DataFrame(), V)
    teste = seis.ler_predicoes_conferidas(
        raiz / PASTA_P / PRED.format("teste"), sorted(TESTE), "cross_encoder_lora", "teste",
        ref.hash_config, ref.limiar,
    )  # fmt: skip
    assert list(teste["predicao"]) == [True, False]


def test_base_e_variante_coexistem_com_hash_config_e_limiar_proprios(ctx):
    raiz = ctx["raiz"]
    _cadeia(ctx, ablacao=None, lora=LORA, prefixo="b")
    _cadeia(ctx)
    hb = pd.read_parquet(raiz / "resultados/predicoes" / PRED.format("teste"))["hash_config"]
    hv = pd.read_parquet(raiz / PASTA_P / PRED.format("teste"))["hash_config"]
    assert set(hb) != set(hv)  # adaptadores diferentes, hash diferente
    h.verificar_congelamento(raiz / REGISTRO_BASE, raiz)
    h.verificar_congelamento(raiz / REGISTRO_V, raiz)


def test_saida_de_um_adaptador_nao_passa_pelo_outro(ctx):
    da_base = _saida_de(ctx, "dataset_validacao_id", "validation", VAL, "b.parquet", lora=LORA)
    with pytest.raises(ValueError, match="não é o adaptador"):
        _importar(ctx, "validacao", da_base)  # saída do SFT 1 importada como a variante
    da_var = _saida_de(ctx, "dataset_validacao_id", "validation", VAL, "v.parquet")
    with pytest.raises(ValueError, match="não é o adaptador"):
        _importar(ctx, "validacao", da_var, ablacao=None)  # e o contrário


@pytest.mark.parametrize("arquivo", [f"configs/{OVERLAY}", "configs/finetuning_pxp.yaml"])
def test_overlay_ou_config_alterados_depois_do_registro_sao_recusados(ctx, arquivo):
    raiz = ctx["raiz"]
    val = _saida_de(ctx, "dataset_validacao_id", "validation", VAL, "val.parquet")
    _importar(ctx, "validacao", val)
    f.congelar_limiar("pxp", "lora", "2026-12-05", raiz=raiz, ablacao=V)
    alvo = raiz / arquivo
    alvo.write_text(alvo.read_text("utf-8") + "\n# alterado\n", "utf-8")
    teste = _saida_de(ctx, "dataset_teste_id", "test", TESTE, "teste.parquet")
    with pytest.raises(h.CongelamentoViolado, match="SHA-256"):
        _importar(ctx, "teste", teste)


def test_congelar_a_variante_depois_de_ler_o_teste_dela_e_recusado(ctx):
    raiz = ctx["raiz"]
    val = _saida_de(ctx, "dataset_validacao_id", "validation", VAL, "val.parquet")
    _importar(ctx, "validacao", val)
    (raiz / PASTA_P / PRED.format("teste")).write_bytes(b"x")
    with pytest.raises(ValueError, match="não congela nada"):
        f.congelar_limiar("pxp", "lora", "2026-12-05", raiz=raiz, ablacao=V)
    assert not (raiz / REGISTRO_V).exists()


# ── exportar-run ────────────────────────────────────────────────────────────────────────────────


def test_exportar_run_da_variante_grava_na_pasta_dela(tmp_path):
    estado = _trainer_state(tmp_path / "trainer_state.json")
    csv, js = f.exportar_run("pxp", "ab12cd", trainer_state=estado, raiz=tmp_path,
                             agora=MOMENTO, ablacao=V)  # fmt: skip
    assert csv.parent == js.parent == tmp_path / PASTA_T
    assert not list((tmp_path / "resultados/treino").glob("curvas_*"))
