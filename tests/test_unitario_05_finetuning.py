"""
test_unitario_05_finetuning.py — Camada 1: lógica pura do script 05 (spec 003), sem disco de dados.

Template, config, payload de treino e de inferência, censura de segredos, cliente HTTP falso,
acompanhamento e leitura do score por amostragem. Nada de rede, GPU, `torch` ou `dharma-ai`.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))


def _load(filename: str):
    spec = importlib.util.spec_from_file_location(filename, _ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


f = _load("05_finetuning.py")

# Valores sentinela: se algum aparecer no payload censurado, o teste falha.
SEGREDOS = {
    "HF_TOKEN": "hf_SEGREDO_TESTE_123",
    "SAMSARA_API_KEY": "samsara_SEGREDO_TESTE",
}
AMBIENTE = {
    **SEGREDOS,
    "DHARMA_ORG": "orgteste",
    "DHARMA_S3_BUCKET": "bucket-teste",
    "DHARMA_S3_REGION": "us-east-2",
    "DHARMA_S3_ROOT_PREFIX": "teams/t/projects/p",
    "SAMSARA_BASE_URL": "https://samsara.exemplo",
    "SAMSARA_GROUP_ID": "grupo/ciencia",
}
MANIFESTO = {
    "adaptador": "pxp",
    "dataset_sft_id": "tcc-em-pxp-sft-abcd1234",
    "dataset_validacao_id": "tcc-em-pxp-validacao-12345678",
    "dataset_teste_id": "tcc-em-pxp-teste-ef567890",
    "dataset_tail_id": "tcc-em-pxp-tail-9abcdef0",
    "template_sha256": "a" * 64,
}


@pytest.fixture
def cfg():
    return f.carregar_config(_ROOT / "configs" / "finetuning_pxp.yaml")


@pytest.fixture
def cfg_pronta(cfg):
    """Config com os campos que o autor ainda precisa preencher (revisão, ids dos tokens)."""
    cfg["modelo"]["revision"] = "0" * 40
    cfg["inferencia"]["allowed_token_ids"] = [32, 33]
    return cfg


# ── template e letras ──────────────────────────────────────────────────────────────────────────


def test_template_real_tem_as_duas_letras_e_hash():
    t = f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")
    assert t["rotulos"] == {"match": "A", "nao_match": "B"}
    assert "{descricao_a}" in t["prompt"] and "{descricao_b}" in t["prompt"]
    assert len(t["sha256"]) == 64


def test_formatar_par_usa_so_as_duas_descricoes_e_aceita_chaves_no_texto():
    t = f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")
    texto = f.formatar_par(t, "ARROZ {X} 1KG", "arroz 1 kg")
    assert "ARROZ {X} 1KG" in texto and "arroz 1 kg" in texto
    assert texto.rstrip().endswith("Answer with the letter of one option only.")
    assert f.formatar_par(t, "a", "b") == f.formatar_par(t, "a", "b")  # determinístico


def test_rotulo_letra_ida_e_volta_e_rotulo_invalido_falha():
    t = f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")
    assert f.rotulo_para_letra(t, "match") == "A"
    assert f.rotulo_para_letra(t, "nao_match") == "B"
    assert f.letra_para_rotulo(t, "A") == "match"
    with pytest.raises(ValueError, match="incerto"):
        f.rotulo_para_letra(t, "incerto")
    with pytest.raises(ValueError):
        f.letra_para_rotulo(t, "C")


# ── config ──────────────────────────────────────────────────────────────────────────────────────


def test_config_real_carrega_com_os_ids_das_letras_e_a_revisao_ainda_por_preencher(cfg):
    assert cfg["adaptador"] == "pxp"
    # ids de A e B vêm do tokenizer.json do Qwen3.5-2B (05 tokens-ab): nulos até o autor preencher
    ids = cfg["inferencia"]["allowed_token_ids"]  # `A` = 32 e `B` = 33 no tokenizer do Qwen3.5-2B
    assert ids is None or (len(ids) == 2 and ids[0] != ids[1])
    assert cfg["modelo"]["model_name"] == "Qwen/Qwen3.5-2B"
    # `revision` é o commit do Hub, preenchido pelo autor (nunca inventado): nula ou 40 hex
    rev = cfg["modelo"]["revision"]
    assert rev is None or (isinstance(rev, str) and len(rev) == 40)
    assert cfg["treino"]["seed"] == 42 and cfg["treino"]["data_seed"] == 42


@pytest.mark.parametrize(
    "mutacao, trecho",
    [
        (lambda c: c.update(chave_estranha=1), "chave_estranha"),
        (lambda c: c["treino"].update(seed="42"), "seed"),
        (
            lambda c: c["treino"]["hiperparametros"].update(load_best_model_at_end=True),
            "checkpoint",
        ),
        (lambda c: c["treino"]["hiperparametros"].update(save_total_limit=2), "checkpoint"),
        (lambda c: c["treino"]["checkpoint"].update(save_interval=150), "múltiplo"),
        (lambda c: c["modelo"].update(quantization_config={}), "quantization_config"),
        (lambda c: c["inferencia"].update(leitura_score="outra"), "leitura_score"),
        (lambda c: c["inferencia"].update(k=0), "k"),
        (lambda c: c["plataforma"].update(prioridade="URGENTE"), "prioridade"),
        (lambda c: c["plataforma"].pop("prioridade"), "prioridade"),
        (lambda c: c["treino"]["hiperparametros"].update(report_to="clearml"), "report_to"),
        (lambda c: c["treino"]["hiperparametros"].pop("report_to"), "report_to"),
        (lambda c: c["ambiente"].update(clearml_access_key="CLEARML_ACCESS_KEY"), "clearml"),
    ],
)
def test_config_invalida_falha_alto(cfg, tmp_path, mutacao, trecho):
    import yaml

    mutacao(cfg)
    caminho = tmp_path / "c.yaml"
    caminho.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    with pytest.raises(ValueError, match=trecho):
        f.carregar_config(caminho)


def test_adaptador_pxd_ainda_nao_tem_config(tmp_path):
    with pytest.raises(FileNotFoundError, match="pxd"):
        f.carregar_config_do_adaptador("pxd", _ROOT / "configs")


# ── ambiente e segredos ─────────────────────────────────────────────────────────────────────────


def test_ambiente_incompleto_lista_so_os_nomes_das_variaveis(cfg):
    # HF_TOKEN é opcional na config real (ambiente_opcional); o grupo da Samsara não
    env = {k: v for k, v in AMBIENTE.items() if k != "SAMSARA_GROUP_ID"}
    with pytest.raises(f.AmbienteIncompleto) as exc:
        f.resolver_ambiente(cfg, env, exigir=True)
    assert "SAMSARA_GROUP_ID" in str(exc.value)
    assert not any(v in str(exc.value) for v in AMBIENTE.values())


def test_ambiente_sem_exigir_usa_placeholder_e_marca_incompleto(cfg):
    amb = f.resolver_ambiente(cfg, {}, exigir=False)
    assert amb["completo"] is False
    assert amb["samsara_grupo"] == "<SAMSARA_GROUP_ID>"


def test_config_real_nao_tem_clearml_nem_chave_da_samsara(cfg):
    # 2026-12-01: sem ClearML no payload; a chave do proxy não é variável do YAML (relida a cada
    # chamada de SAMSARA_API_KEY ou do arquivo do login)
    nomes = set(cfg["ambiente"].values())
    assert not any(n.startswith("CLEARML_") for n in nomes)
    assert "SAMSARA_API_KEY" not in nomes and "SAMSARA_PUBLIC_KEY" not in nomes
    assert cfg["ambiente"]["samsara_grupo"] == "SAMSARA_GROUP_ID"
    assert cfg["plataforma"]["prioridade"] == "LOW"
    assert cfg["treino"]["hiperparametros"]["report_to"] == "none"


# ── payload de treino ───────────────────────────────────────────────────────────────────────────


def _treino(cfg, **kw):
    amb = f.resolver_ambiente(cfg, AMBIENTE, exigir=True)
    return f.montar_payload_treino(cfg, MANIFESTO, amb, **kw)


def test_payload_treino_segue_o_contrato_validado(cfg_pronta):
    p = _treino(cfg_pronta)
    assert set(p) <= f.CHAVES_RAIZ_TREINO
    # branch nula = tag de produção; priority LOW em todo envio (skill dharma-samsara-api)
    assert p["info_spec"] == {"compute": "h100-x1", "priority": "LOW"}
    mc = p["model_configuration"]
    assert mc["model_type"] == "HFLanguageModel"
    assert mc["config"]["model_name"] == "Qwen/Qwen3.5-2B"
    assert mc["config"]["revision"] == "0" * 40
    assert mc["config"]["torch_dtype"] == "bfloat16"
    assert "quantization_config" not in mc["config"]
    assert p["datasets_configuration"] == {
        "dataset_id": "tcc-em-pxp-sft-abcd1234",
        "train_split": "train",
        "eval_split": "validation",
    }
    assert p["output_model_ref"] == {"model_id": "orgteste/tcc-em/qwen35-2b-pxp-lora-s42"}
    assert "model_ref" not in mc["config"]  # nenhum adaptador parte de outro
    tc = p["trainer_configuration"]
    assert tc["trainer"] == "HFLanguage"
    assert tc["assistant_only_loss_configuration"] == {
        "strategy": "prompt_completion",
        "strict": True,
    }
    hp = tc["training_hyperparameters"]
    assert hp["seed"] == 42 and hp["data_seed"] == 42 and hp["bf16"] is True
    assert "load_best_model_at_end" not in hp and "save_total_limit" not in hp
    assert tc["checkpoint_config"]["load_best_model_at_end"] is True
    assert tc["trainable_parameters"]["recipe"] == "peft"
    assert tc["trainable_parameters"]["configuration"]["r"] == 16
    assert tc["blob_path_saved_model"] == "models/orgteste/tcc-em/qwen35-2b-pxp-lora-s42"
    assert hp["report_to"] == "none"


def test_payload_treino_com_branch_inclui_info_spec(cfg_pronta):
    cfg_pronta["plataforma"]["dharma_ai_branch"] = "feat/logprobs"
    assert _treino(cfg_pronta)["info_spec"]["dharma_ai_branch"] == "feat/logprobs"


def test_payload_treino_recusa_revisao_ausente(cfg):
    cfg["modelo"]["revision"] = None  # o YAML real já traz o commit; aqui prova-se a recusa
    with pytest.raises(ValueError, match="revision"):
        _treino(cfg)


def test_smoke_reduz_passos_e_muda_o_id_de_saida(cfg_pronta):
    p = _treino(cfg_pronta, smoke=True)
    hp = p["trainer_configuration"]["training_hyperparameters"]
    assert hp["max_steps"] == 20 and hp["eval_steps"] == 10
    assert p["trainer_configuration"]["checkpoint_config"]["save_interval"] == 10
    assert p["output_model_ref"]["model_id"].endswith("-smoke")
    assert p["monitor_configuration"]["observability_configuration"]["run_name"].endswith("-smoke")


def test_retomar_reenvia_com_resume_config_e_o_mesmo_output(cfg_pronta):
    base = _treino(cfg_pronta)
    p = _treino(cfg_pronta, retomar=True)
    rc = p["trainer_configuration"]["resume_config"]
    assert rc == {"from_model_id": base["output_model_ref"]["model_id"], "checkpoint": "latest"}
    assert p["output_model_ref"] == base["output_model_ref"]


@pytest.mark.parametrize("smoke", [False, True])
def test_payload_sem_monitor_e_com_run_name(cfg_pronta, smoke):
    # um run de produção com monitor ClearML falhou (skill dharma-samsara-api, 2026-12-01)
    for p in (
        _treino(cfg_pronta, smoke=smoke),
        _inferencia(cfg_pronta, variante="lora", conjunto="teste", smoke=smoke),
    ):
        m = p["monitor_configuration"]
        assert m["monitors"] == []
        assert m["ignore_monitor_errors"] is True and m["destroy_on_first_error"] is False
        assert m["observability_configuration"]["run_name"]  # 422 sem ele
        assert "clearml" not in json.dumps(p).lower()


def test_validar_chaves_recusa_monitor_e_run_name_ausente(cfg_pronta):
    p = _treino(cfg_pronta)
    p["monitor_configuration"]["monitors"] = [{"monitor": "ClearMLMonitor"}]
    with pytest.raises(ValueError, match="monitors"):
        f.validar_chaves_payload(p)
    p = _treino(cfg_pronta)
    del p["monitor_configuration"]["observability_configuration"]["run_name"]
    with pytest.raises(ValueError, match="run_name"):
        f.validar_chaves_payload(p)
    p = _treino(cfg_pronta)
    del p["monitor_configuration"]
    with pytest.raises(ValueError, match="monitor_configuration"):
        f.validar_chaves_payload(p)


def test_payload_censurado_nao_contem_nenhum_segredo(cfg_pronta):
    p = _treino(cfg_pronta)
    assert SEGREDOS["HF_TOKEN"] in json.dumps(p)  # o payload real tem
    texto = json.dumps(f.censurar(p))
    for segredo in SEGREDOS.values():
        assert segredo not in texto
    assert "********" in texto


def test_validar_chaves_rejeita_raiz_e_info_spec_fora_da_allowlist(cfg_pronta):
    p = _treino(cfg_pronta)
    f.validar_chaves_payload(p)
    with pytest.raises(ValueError, match="mlflow_configuration"):
        f.validar_chaves_payload({**p, "mlflow_configuration": {}})
    p["info_spec"]["team"] = "x"
    with pytest.raises(ValueError, match="team"):
        f.validar_chaves_payload(p)


# ── payload de inferência ───────────────────────────────────────────────────────────────────────


def _inferencia(cfg, **kw):
    amb = f.resolver_ambiente(cfg, AMBIENTE, exigir=True)
    return f.montar_payload_inferencia(cfg, MANIFESTO, amb, **kw)


def test_inferencia_teste_lora_le_o_dataset_sem_rotulo_e_pede_k_amostras(cfg_pronta):
    p = _inferencia(cfg_pronta, variante="lora", conjunto="teste")
    assert p["asset_name"] == "inference_engine"
    spec = p["model_specifications"][0]
    assert spec["dataset_id"] == "tcc-em-pxp-teste-ef567890"
    assert spec["eval_split"] == "test"  # split explícito: None concatenaria todos (CD-18)
    assert spec["model_ref"] == {"model_id": "orgteste/tcc-em/qwen35-2b-pxp-lora-s42"}
    assert spec["model_configuration"]["max_lora_rank"] == 16
    assert spec["model_configuration"]["enable_lora"] is True  # como no payload verificado
    assert spec["num_samples"] == 64
    assert p["info_spec"]["priority"] == "LOW"
    ip = spec["inference_params"]
    assert ip["max_tokens"] == 1 and ip["temperature"] == 1.0
    assert ip["allowed_token_ids"] == [32, 33] and isinstance(ip["seed"], int)


def test_inferencia_validacao_le_o_dataset_proprio_sem_rotulo(cfg_pronta):
    spec = _inferencia(cfg_pronta, variante="lora", conjunto="validacao")["model_specifications"][0]
    assert spec["dataset_id"] == "tcc-em-pxp-validacao-12345678"  # não o dataset SFT (5.906 pares)
    assert spec["eval_split"] == "validation"


def test_inferencia_tail_le_o_dataset_da_tail_no_split_test(cfg_pronta):
    p = _inferencia(cfg_pronta, variante="lora", conjunto="tail_benchmark")
    spec = p["model_specifications"][0]
    assert spec["dataset_id"] == "tcc-em-pxp-tail-9abcdef0" and spec["eval_split"] == "test"
    assert "tail_benchmark" not in p["pipeline_configurations"]["folder_df_inferences"]


def test_inferencia_zero_shot_nao_tem_adaptador_nem_max_lora_rank(cfg_pronta):
    spec = _inferencia(cfg_pronta, variante="zero_shot", conjunto="teste")["model_specifications"][
        0
    ]
    assert "model_ref" not in spec
    assert "max_lora_rank" not in spec["model_configuration"]
    assert "enable_lora" not in spec["model_configuration"]
    assert spec["model_configuration"]["model_name"] == "Qwen/Qwen3.5-2B"


def test_inferencia_recusa_tokens_nao_preenchidos(cfg_pronta):
    cfg_pronta["inferencia"]["allowed_token_ids"] = None
    with pytest.raises(ValueError, match="allowed_token_ids"):
        _inferencia(cfg_pronta, variante="lora", conjunto="teste")


def test_inferencia_logprob_exige_a_branch_do_pr(cfg_pronta):
    cfg_pronta["inferencia"]["leitura_score"] = "logprob"
    with pytest.raises(ValueError, match="dharma_ai_branch_logprobs"):
        _inferencia(cfg_pronta, variante="lora", conjunto="teste")
    cfg_pronta["inferencia"]["dharma_ai_branch_logprobs"] = "feat/logprobs"
    p = _inferencia(cfg_pronta, variante="lora", conjunto="teste")
    spec = p["model_specifications"][0]
    assert p["info_spec"]["dharma_ai_branch"] == "feat/logprobs"
    assert spec["num_samples"] == 1
    assert spec["inference_params"]["logprobs"] is True
    assert spec["inference_params"]["top_logprobs"] == 20
    assert spec["inference_params"]["temperature"] == 0


def test_inferencia_variante_e_conjunto_invalidos(cfg_pronta):
    with pytest.raises(ValueError):
        _inferencia(cfg_pronta, variante="x", conjunto="teste")
    with pytest.raises(ValueError):
        _inferencia(cfg_pronta, variante="lora", conjunto="tail")


# ── cliente HTTP falso, submissão e acompanhamento ──────────────────────────────────────────────


class Transporte:
    """Grava as chamadas e devolve respostas enfileiradas (status, corpo)."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def __call__(self, metodo, url, cabecalhos, corpo):
        self.chamadas.append((metodo, url, dict(cabecalhos), corpo))
        status, dado = self.respostas.pop(0)
        return status, json.dumps(dado).encode()


def _cliente(*respostas, chaves=("chave_secreta_x",)):
    """Cliente com transporte falso; `chaves` é a sequência que o leitor devolve a cada leitura
    (a última se repete), para simular o login renovado por outro terminal."""
    t = Transporte(*respostas)
    fila = list(chaves)

    def ler():
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return f.ClienteSamsara("https://samsara.exemplo/", "grupo/ciencia", ler, t), t


def test_submeter_faz_post_com_bearer_chave_e_grupo_e_devolve_task_id(cfg_pronta):
    cliente, t = _cliente((200, {"task_id": "abc"}))
    assert f.submeter(cliente, {"asset_name": "trainer"}) == "abc"
    metodo, url, cab, corpo = t.chamadas[0]
    assert (metodo, url) == ("POST", "https://samsara.exemplo/v1/train/")
    # proxy Keycloak: Bearer <chave>:<grupo>; o X-Api-Key saiu em 2026-11-24
    assert cab["Authorization"] == "Bearer chave_secreta_x:grupo/ciencia"
    assert "X-Api-Key" not in cab
    assert json.loads(corpo) == {"asset_name": "trainer"}


def test_401_rele_a_chave_e_repete_uma_vez_se_ela_mudou():
    cliente, t = _cliente(
        (401, {"detail": "expirada"}), (200, {"task_id": "abc"}), chaves=("velha", "nova")
    )
    assert f.submeter(cliente, {"asset_name": "trainer"}) == "abc"
    assert [c[2]["Authorization"] for c in t.chamadas] == [
        "Bearer velha:grupo/ciencia",
        "Bearer nova:grupo/ciencia",
    ]


def test_401_com_a_mesma_chave_para_sem_repetir_e_pede_o_login():
    cliente, t = _cliente((401, {"detail": "x"}), (200, {"task_id": "nao-deveria"}))
    with pytest.raises(f.ErroPlataforma, match="login") as exc:
        f.submeter(cliente, {"asset_name": "trainer"})
    assert len(t.chamadas) == 1 and exc.value.status == 401
    assert "chave_secreta_x" not in str(exc.value)


def test_401_depois_da_chave_nova_nao_entra_em_laco():
    cliente, t = _cliente(
        (401, {}), (401, {}), (200, {"task_id": "x"}), chaves=("velha", "nova", "outra")
    )
    with pytest.raises(f.ErroPlataforma, match="401"):
        f.submeter(cliente, {"asset_name": "trainer"})
    assert len(t.chamadas) == 2  # uma releitura, uma nova tentativa, e para


def test_403_nao_e_tratado_como_login_e_mostra_o_detail_censurado():
    detalhe = {"detail": {"code": "permission_denied", "message": "tier h100-x1 negado"}}
    cliente, t = _cliente((403, detalhe))
    with pytest.raises(f.ErroPlataforma, match="permission_denied") as exc:
        f.submeter(cliente, {"asset_name": "trainer"})
    assert len(t.chamadas) == 1 and exc.value.status == 403


def test_erro_que_ecoa_a_chave_composta_sai_censurado():
    cliente, _ = _cliente((422, {"detail": "bearer chave_secreta_x:grupo/ciencia inválido"}))
    with pytest.raises(f.ErroPlataforma) as exc:
        f.submeter(cliente, {"asset_name": "trainer"})
    assert "chave_secreta_x" not in str(exc.value)


def test_leitor_de_chave_prefere_a_variavel_e_depois_le_o_arquivo_do_login(tmp_path):
    assert f.leitor_de_chave({"SAMSARA_API_KEY": "da-variavel"})() == "da-variavel"
    (tmp_path / "broker.key").write_text("do-arquivo\n", encoding="utf-8")
    ler = f.leitor_de_chave({"SAMSARA_PROXY_DIR": str(tmp_path)})
    assert ler() == "do-arquivo"
    (tmp_path / "broker.key").write_text("renovada", encoding="utf-8")
    assert ler() == "renovada"  # relida a cada chamada: o login renova o arquivo
    env = {"SAMSARA_API_KEY": "da-variavel", "SAMSARA_PROXY_DIR": str(tmp_path)}
    assert f.leitor_de_chave(env)() == "da-variavel"


def test_leitor_de_chave_sem_login_ou_com_espaco_falha_sem_mostrar_valor(tmp_path):
    with pytest.raises(f.AmbienteIncompleto, match="login"):
        f.leitor_de_chave({"SAMSARA_PROXY_DIR": str(tmp_path)})()
    (tmp_path / "broker.key").write_text("  \n", encoding="utf-8")
    with pytest.raises(f.AmbienteIncompleto, match="vazio"):
        f.leitor_de_chave({"SAMSARA_PROXY_DIR": str(tmp_path)})()
    with pytest.raises(f.AmbienteIncompleto) as exc:
        f.leitor_de_chave({"SAMSARA_API_KEY": " segredo"})()
    assert "segredo" not in str(exc.value)


def test_cliente_recusa_chave_com_espaco_antes_de_enviar():
    t = Transporte()
    cliente = f.ClienteSamsara("https://x.exemplo", "g", lambda: "a b", t)
    with pytest.raises(f.AmbienteIncompleto):
        cliente.requisitar("GET", "/v1/version")
    assert t.chamadas == []


def test_dry_run_valida_sem_enfileirar():
    cliente, t = _cliente((200, {"dry_run": True, "valid": True}))
    assert f.submeter(cliente, {"asset_name": "trainer"}, dry_run=True) is None
    assert t.chamadas[0][1].endswith("/v1/train/?dry_run=true")
    cliente, _ = _cliente((200, {"dry_run": True, "valid": False}))
    with pytest.raises(f.ErroPlataforma):
        f.submeter(cliente, {"asset_name": "trainer"}, dry_run=True)


def test_erro_422_mostra_o_detail_mas_nunca_a_chave_nem_o_payload():
    cliente, _ = _cliente((422, {"detail": "campo desconhecido: x"}))
    with pytest.raises(f.ErroPlataforma) as exc:
        f.submeter(cliente, {"hf_token": "hf_SEGREDO_TESTE_123"})
    msg = str(exc.value)
    assert "422" in msg and "campo desconhecido" in msg
    assert "chave_secreta_x" not in msg and "hf_SEGREDO_TESTE_123" not in msg


def test_submissao_aceita_id_no_lugar_de_task_id():
    cliente, _ = _cliente((200, {"id": "zzz"}))
    assert f.submeter(cliente, {}) == "zzz"


def test_rota_de_inferencia():
    cliente, t = _cliente((200, {"task_id": "i1"}))
    f.submeter(cliente, {"asset_name": "inference_engine"}, rota="/v1/inference-engine/")
    assert t.chamadas[0][1].endswith("/v1/inference-engine/")


def test_acompanhar_espera_o_estado_terminal_e_respeita_o_limite():
    cliente, t = _cliente(
        (200, {"status": "PENDING"}),  # admissão do escalonador (samsara-api task_models.py)
        (200, {"status": "QUEUED"}),
        (200, {"status": "RUNNING"}),
        (200, {"status": "DONE"}),
    )
    esperas: list[float] = []
    final = f.acompanhar(cliente, "abc", dormir=esperas.append, intervalo=10, max_espera=100)
    assert final["status"] == "DONE" and esperas == [10, 10, 10]
    assert t.chamadas[0][1].endswith("/v1/helpers/status/abc")

    cliente, _ = _cliente(*[(200, {"status": "RUNNING"})] * 20)
    with pytest.raises(TimeoutError):
        f.acompanhar(cliente, "abc", dormir=lambda s: None, intervalo=10, max_espera=30)


@pytest.mark.parametrize("estado", ["FAILED", "CANCELED", "ABORTED"])
def test_estados_terminais_de_falha_sao_devolvidos(estado):
    cliente, _ = _cliente((200, {"status": estado, "message": "x"}))
    assert f.acompanhar(cliente, "abc", dormir=lambda s: None)["status"] == estado


def test_rota_de_log_inexistente_saiu_do_script():
    # `/v1/helpers/log/{id}` só existe no README do samsara-api; o log fica no webapp
    assert not hasattr(f, "ler_log")


def test_status_com_erro_http_mostra_o_detail_censurado():
    cliente, _ = _cliente((404, {"detail": "task não encontrada"}))
    with pytest.raises(f.ErroPlataforma, match="não encontrada"):
        f.acompanhar(cliente, "abc", dormir=lambda s: None)


# ── score por amostragem ────────────────────────────────────────────────────────────────────────


def _saida(linhas):
    return pd.DataFrame(linhas, columns=["id", "sample_index", "model_answer", "error_message"])


def test_score_e_a_fracao_de_a_entre_as_amostras_validas():
    k = 4
    s = _saida(
        [("p1", i, r, None) for i, r in enumerate("AAAB")]
        + [("p2", i, r, None) for i, r in enumerate("BBBB")]
    )
    r = f.pontuar_amostragem(s, ["p1", "p2"], k=k, fracao_minima=0.9, maximo_invalidas=0.5)
    assert r.set_index("id_par").loc["p1", "score"] == pytest.approx(0.75)
    assert r.set_index("id_par").loc["p2", "score"] == 0.0
    assert r["tem_predicao"].all()


def test_amostra_invalida_nao_conta_e_poucas_validas_tiram_a_predicao():
    s = _saida(
        [("p1", 0, "A", None), ("p1", 1, "texto livre", None), ("p1", 2, "A", "timeout")]
        + [("p2", i, "B", None) for i in range(4)]
    )
    r = f.pontuar_amostragem(s, ["p1", "p2"], k=4, fracao_minima=0.9, maximo_invalidas=0.9)
    p1 = r.set_index("id_par").loc["p1"]
    assert p1["n_validas"] == 1 and not p1["tem_predicao"] and np.isnan(p1["score"])


def test_id_sem_nenhuma_linha_fica_sem_predicao():
    s = _saida([("p1", i, "A", None) for i in range(4)])
    r = f.pontuar_amostragem(s, ["p1", "p2"], k=4, fracao_minima=0.9, maximo_invalidas=0.6)
    assert not r.set_index("id_par").loc["p2", "tem_predicao"]


def test_importacao_falha_se_a_saida_tiver_id_de_fora_ou_muita_resposta_invalida():
    s = _saida([("p1", 0, "A", None), ("intruso", 0, "A", None)])
    with pytest.raises(ValueError, match="intruso|fora"):
        f.pontuar_amostragem(s, ["p1"], k=1, fracao_minima=1.0, maximo_invalidas=0.5)
    s = _saida([("p1", i, "talvez", None) for i in range(4)])
    with pytest.raises(ValueError, match="inválid"):
        f.pontuar_amostragem(s, ["p1"], k=4, fracao_minima=0.5, maximo_invalidas=0.05)


def test_mais_amostras_que_k_por_id_falha():
    s = _saida([("p1", i, "A", None) for i in range(5)])
    with pytest.raises(ValueError, match="k"):
        f.pontuar_amostragem(s, ["p1"], k=4, fracao_minima=0.5, maximo_invalidas=0.5)


# ── casos adicionais do plano do bloco 1 ────────────────────────────────────────────────────────


def _grava(cfg, tmp_path):
    import yaml

    caminho = tmp_path / "c.yaml"
    caminho.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return caminho


def test_template_com_campo_extra_ou_faltando_e_recusado(tmp_path):
    import yaml

    base = yaml.safe_load((_ROOT / "configs" / "template_prompt_pxp.yaml").read_text("utf-8"))
    for prompt in ("{descricao_a} {descricao_b} {extra}", "só {descricao_a}"):
        caminho = tmp_path / "t.yaml"
        caminho.write_text(yaml.safe_dump({**base, "prompt": prompt}), encoding="utf-8")
        with pytest.raises(ValueError, match="descricao_a"):
            f.carregar_template(caminho)


def test_formatar_par_nao_reinterpreta_marcador_dentro_da_descricao():
    t = f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")
    texto = f.formatar_par(t, "x {descricao_b} y", "OUTRO")
    assert "x {descricao_b} y" in texto and texto.count("OUTRO") == 1
    with pytest.raises(ValueError, match="descricao_a"):
        f.formatar_par(t, "  ", "b")


@pytest.mark.parametrize(
    "mutacao, trecho",
    [
        (lambda c: c["treino"]["hiperparametros"].update(save_strategy="steps"), "checkpoint"),
        (lambda c: c["treino"]["hiperparametros"].update(save_steps=100), "checkpoint"),
        (lambda c: c["treino"]["hiperparametros"].update(seed=1), "seed"),
        (lambda c: c["treino"]["hiperparametros"].update(learning_rte=1e-4), "learning_rte"),
        (lambda c: c["treino"].update(seed=True), "seed"),
        (lambda c: c.update(fatia="produto_dicionario"), "fatia"),
        (lambda c: c["saida"].update(model_id_sufixo="TCC/Llama"), "model_id_sufixo"),
        (lambda c: c["modelo"].update(revision="main"), "revision"),
        (lambda c: c["inferencia"].update(allowed_token_ids=[1, 1]), "allowed_token_ids"),
    ],
)
def test_config_invalida_casos_adicionais(cfg, tmp_path, mutacao, trecho):
    mutacao(cfg)
    with pytest.raises(ValueError, match=trecho):
        f.carregar_config(_grava(cfg, tmp_path))


def test_ambiente_valor_com_nbsp_e_organizacao_fora_do_slug_sao_recusados(cfg):
    env = {**AMBIENTE, "SAMSARA_BASE_URL": " https://samsara.exemplo"}
    with pytest.raises(f.AmbienteIncompleto) as exc:
        f.resolver_ambiente(cfg, env, exigir=True)
    assert "SAMSARA_BASE_URL" in str(exc.value) and "samsara.exemplo" not in str(exc.value)
    with pytest.raises(f.AmbienteIncompleto, match="DHARMA_ORG"):
        f.resolver_ambiente(cfg, {**AMBIENTE, "DHARMA_ORG": "Org Teste"}, exigir=True)


def test_payload_treino_campos_obrigatorios_da_plataforma_e_metadata(cfg_pronta):
    p = _treino(cfg_pronta)
    assert p["asset_name"] == "trainer"
    assert p["model_configuration"]["config"]["trust_remote_code"] is False
    assert p["trainer_configuration"]["output_model_name"] == "qwen35-2b-pxp-lora-r16-s42"
    md = p["metadata"]
    assert len(md["tcc_config_sha256"]) == 64
    assert md["template_sha256"] == MANIFESTO["template_sha256"]
    assert md["seed"] == 42 and md["adaptador"] == "pxp"


def test_payload_treino_e_deterministico_e_nao_muta_a_config(cfg_pronta):
    import copy

    antes = copy.deepcopy(cfg_pronta)
    assert _treino(cfg_pronta) == _treino(cfg_pronta)
    assert cfg_pronta == antes


def test_chave_da_samsara_nunca_entra_no_payload(cfg_pronta):
    chave = AMBIENTE["SAMSARA_API_KEY"]
    assert chave not in json.dumps(_treino(cfg_pronta))
    assert chave not in json.dumps(_inferencia(cfg_pronta, variante="lora", conjunto="teste"))


def test_censurar_nao_muta_o_original(cfg_pronta):
    p = _treino(cfg_pronta)
    f.censurar(p)
    assert p["hf_token"] == SEGREDOS["HF_TOKEN"]


def test_manifesto_de_outro_adaptador_ou_id_fora_do_padrao_e_recusado(cfg_pronta):
    amb = f.resolver_ambiente(cfg_pronta, AMBIENTE, exigir=True)
    with pytest.raises(ValueError, match="adaptador"):
        f.montar_payload_treino(cfg_pronta, {**MANIFESTO, "adaptador": "pxd"}, amb)
    with pytest.raises(ValueError, match="dataset_sft_id"):
        f.montar_payload_treino(cfg_pronta, {**MANIFESTO, "dataset_sft_id": "tcc-em-pxp-sft"}, amb)


def test_revisao_fora_de_40_hex_e_recusada_no_treino(cfg_pronta):
    cfg_pronta["modelo"]["revision"] = "main"
    with pytest.raises(ValueError, match="revision"):
        _treino(cfg_pronta)


def test_validar_chaves_rejeita_chave_sobrescrita_e_asset_desconhecido(cfg_pronta):
    p = _treino(cfg_pronta)
    p["trainer_configuration"]["training_hyperparameters"]["save_total_limit"] = 2
    with pytest.raises(ValueError, match="save_total_limit"):
        f.validar_chaves_payload(p)
    with pytest.raises(ValueError, match="asset_name"):
        f.validar_chaves_payload({"asset_name": "dataset_generator"})


@pytest.mark.parametrize("variante", ["lora", "zero_shot"])
def test_inferencia_manda_a_revisao_da_base_nas_duas_variantes(cfg_pronta, variante):
    p = _inferencia(cfg_pronta, variante=variante, conjunto="teste")
    assert p["model_specifications"][0]["model_configuration"]["revision"] == "0" * 40


def test_inferencia_recusa_revisao_nula(cfg):
    cfg["modelo"]["revision"] = None
    cfg["inferencia"]["allowed_token_ids"] = [32, 33]
    with pytest.raises(ValueError, match="revision"):
        _inferencia(cfg, variante="zero_shot", conjunto="teste")


def test_inferencia_pasta_de_saida_muda_com_a_rodada(cfg_pronta):
    pasta = [
        _inferencia(cfg_pronta, variante="lora", conjunto="teste", rodada=r)[
            "pipeline_configurations"
        ]["folder_df_inferences"]
        for r in (1, 2)
    ]
    assert pasta[0] != pasta[1]
    assert pasta[0].startswith("tcc-em/inferencias/pxp-teste-lora-r1-")


def test_inferencia_smoke_limita_linhas_e_usa_o_adaptador_smoke(cfg_pronta):
    p = _inferencia(cfg_pronta, variante="lora", conjunto="validacao", smoke=True)
    spec = p["model_specifications"][0]
    assert spec["limit_dataset_rows"] == 10
    assert spec["model_ref"]["model_id"].endswith("-smoke")


def test_validar_chaves_aceita_inferencia_e_recusa_n_maior_que_um(cfg_pronta):
    p = _inferencia(cfg_pronta, variante="lora", conjunto="teste")
    f.validar_chaves_payload(p)
    p["model_specifications"][0]["inference_params"]["n"] = 2
    with pytest.raises(ValueError, match="inference_params.n"):
        f.validar_chaves_payload(p)


def test_422_com_detail_em_lista_nao_ecoa_o_input_secreto():
    detalhe = [
        {"loc": ["body", "hf_token"], "msg": "campo inválido", "input": "hf_SEGREDO_TESTE_123"}
    ]
    cliente, _ = _cliente((422, {"detail": detalhe}))
    with pytest.raises(f.ErroPlataforma) as exc:
        f.submeter(cliente, {"hf_token": "hf_SEGREDO_TESTE_123"})
    msg = str(exc.value)
    assert "body.hf_token" in msg and "campo inválido" in msg
    assert "hf_SEGREDO_TESTE_123" not in msg


def test_dry_run_respondido_com_task_id_vira_erro_citando_o_id():
    cliente, _ = _cliente((200, {"task_id": "enfileirou-sem-querer"}))
    with pytest.raises(f.ErroPlataforma, match="enfileirou-sem-querer"):
        f.submeter(cliente, {"asset_name": "trainer"}, dry_run=True)


def test_rota_fora_da_allowlist_e_asset_que_nao_casa_com_a_rota():
    cliente, t = _cliente()
    with pytest.raises(ValueError, match="rota"):
        f.submeter(cliente, {}, rota="/v1/dataset-generator/")
    with pytest.raises(ValueError, match="asset_name"):
        f.submeter(cliente, {"asset_name": "inference_engine"}, rota="/v1/train/")
    assert t.chamadas == []


def test_estado_desconhecido_falha_cedo_e_task_id_invalido_e_recusado():
    cliente, _ = _cliente((200, {"status": "PAUSED"}))
    with pytest.raises(f.ErroPlataforma, match="PAUSED"):
        f.acompanhar(cliente, "abc", dormir=lambda s: None)
    cliente, t = _cliente()
    with pytest.raises(ValueError, match="task_id"):
        f.acompanhar(cliente, "../x", dormir=lambda s: None)
    with pytest.raises(ValueError, match="task_id"):
        f.acompanhar(cliente, "a b", dormir=lambda s: None)
    assert t.chamadas == []


def test_repr_do_cliente_nao_expoe_a_chave_e_entradas_ruins_sao_recusadas():
    cliente, _ = _cliente((200, {"status": "DONE"}))
    f.acompanhar(cliente, "abc", dormir=lambda s: None)
    assert "chave_secreta_x" not in repr(cliente)
    with pytest.raises(ValueError, match="base_url"):
        f.ClienteSamsara("\u00a0https://x.exemplo", "g", lambda: "k", Transporte())
    with pytest.raises(ValueError, match="grupo"):
        f.ClienteSamsara("https://x.exemplo", "", lambda: "k", Transporte())
    with pytest.raises(ValueError, match="grupo"):
        f.ClienteSamsara("https://x.exemplo", "g rupo", lambda: "k", Transporte())
    with pytest.raises(ValueError, match="ler_chave"):
        f.ClienteSamsara("https://x.exemplo", "g", "chave-em-texto", Transporte())


def test_k1_sem_sample_index_assume_zero():
    s = pd.DataFrame(
        [("p1", "A", None), ("p2", "B", None)], columns=["id", "model_answer", "error_message"]
    )
    r = f.pontuar_amostragem(s, ["p1", "p2"], k=1, fracao_minima=1.0, maximo_invalidas=0.0)
    assert list(r["score"]) == [1.0, 0.0]


def test_sample_index_repetido_e_ids_esperados_duplicados_falham():
    s = _saida([("p1", 0, "A", None), ("p1", 0, "B", None)])
    with pytest.raises(ValueError, match="repetido"):
        f.pontuar_amostragem(s, ["p1"], k=2, fracao_minima=0.5, maximo_invalidas=0.5)
    with pytest.raises(ValueError, match="duplicata"):
        f.pontuar_amostragem(s, ["p1", "p1"], k=2, fracao_minima=0.5, maximo_invalidas=0.5)


def test_saida_na_ordem_dos_ids_esperados_e_resposta_com_espaco_e_invalida():
    s = _saida([("p2", 0, "A", None), ("p1", 0, "B", None)])
    r = f.pontuar_amostragem(s, ["p1", "p2"], k=1, fracao_minima=1.0, maximo_invalidas=0.0)
    assert list(r["id_par"]) == ["p1", "p2"] and list(r["score"]) == [0.0, 1.0]
    assert r["tem_predicao"].dtype == bool
    s = _saida([("p1", 0, " A", None)])
    with pytest.raises(ValueError, match="inválid"):
        f.pontuar_amostragem(s, ["p1"], k=1, fracao_minima=1.0, maximo_invalidas=0.5)


# ── CLI (bloco 2 ainda não existe) ──────────────────────────────────────────────────────────────


def test_main_sem_subcomando_sai_com_erro_e_mensagem(capsys):
    with pytest.raises(SystemExit) as exc:
        f.main([])
    assert exc.value.code == 2
    assert "exportar-run" in capsys.readouterr().err  # lista os subcomandos


# ═════════════════════════════ bloco 2: exportar, importar e limiar ═════════════════════════════
# Camada 1: lógica pura (sem disco). Fixtures sintéticas em `conftest.py::particoes_05`.

import copy  # noqa: E402


@pytest.fixture
def template():
    return f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")


SHAS = {
    "treino_pxp": "1" * 64,
    "validacao_pxp": "2" * 64,
    "teste_pxp": "3" * 64,
    "blocagem_pxp": "4" * 64,
    "pairs_to_label": "5" * 64,
}


def _montar(cfg, template, p, **kw):
    kw.setdefault("n_tail_esperado", 3)
    return f.montar_datasets(
        cfg,
        template,
        p["treino"],
        p["validacao"],
        p["teste"],
        p["tail"],
        p["validacao_inferencia"],
        SHAS,
        seed_particao=42,
        **kw,
    )


def _norm_tail(texto):
    return " ".join(str(texto).lower().split())


def _vazamento(p, **kw):
    f.verificar_vazamento(
        p["treino"],
        p["validacao"],
        p["teste"],
        p["componentes"],
        kw.pop("titulos", []),
        _norm_tail,
    )


def test_datasets_tem_as_colunas_exatas_letras_e_origem_so_no_treino(cfg, template, particoes_05):
    d = _montar(cfg, template, particoes_05)
    assert list(d["sft"]["splits"]["train"].columns) == ["id", "user", "assistant", "origem"]
    assert list(d["sft"]["splits"]["validation"].columns) == ["id", "user", "assistant"]
    for chave, split in (("validacao", "validation"), ("teste", "test"), ("tail", "test")):
        assert list(d[chave]["splits"][split].columns) == ["id", "user"]  # sem rótulo
    train = d["sft"]["splits"]["train"].set_index("id")
    assert train.loc["aa0000000001", "assistant"] == "A"  # match
    assert train.loc["aa0000000002", "assistant"] == "B"  # nao_match
    assert set(d["sft"]["splits"]["validation"]["assistant"]) <= {"A", "B"}


def test_user_e_o_formatar_par_do_template_e_ids_continuam_texto(cfg, template, particoes_05):
    d = _montar(cfg, template, particoes_05)
    train = d["sft"]["splits"]["train"].set_index("id")
    linha = particoes_05["treino"].set_index("id_par").loc["aa0000000001"]
    esperado = f.formatar_par(template, linha["descricao_a"], linha["descricao_b"])
    assert train.loc["aa0000000001", "user"] == esperado
    ids = d["sft"]["splits"]["train"]["id"]
    assert "000000000007" in set(ids) and all(isinstance(i, str) for i in ids)
    assert list(ids) == sorted(ids)  # ordem por id_par


def test_montagem_e_deterministica_e_ids_passam_na_validacao_do_manifesto(
    cfg, template, particoes_05
):
    a = _montar(cfg, template, particoes_05)
    b = _montar(cfg, template, copy.deepcopy(particoes_05))
    assert {k: v["id"] for k, v in a.items()} == {k: v["id"] for k, v in b.items()}
    manifesto = {
        "adaptador": "pxp",
        "template_sha256": template["sha256"],
        **{f.CHAVE_MANIFESTO[k]: v["id"] for k, v in a.items()},
    }
    f._validar_manifesto(cfg, manifesto, list(f.CHAVE_MANIFESTO.values()))
    assert a["sft"]["id"].startswith("tcc-em-pxp-sft-")


def test_id_do_dataset_muda_com_um_caractere_e_so_com_o_proprio_conteudo(
    cfg, template, particoes_05
):
    base = _montar(cfg, template, particoes_05)
    p = copy.deepcopy(particoes_05)
    p["treino"].loc[0, "descricao_a"] = "ARROZ TIO JOAO 1KG."
    mudou = _montar(cfg, template, p)
    assert mudou["sft"]["id"] != base["sft"]["id"]
    # o teste não mudou: o id dele não depende do treino
    assert mudou["teste"]["id"] == base["teste"]["id"]
    assert mudou["tail"]["id"] == base["tail"]["id"]


def test_metadados_cobrem_toda_coluna_e_extra_metadata_so_tem_texto(cfg, template, particoes_05):
    d = _montar(cfg, template, particoes_05)
    for chave, ds in d.items():
        meta = ds["metadata"]
        colunas = {c for df in ds["splits"].values() for c in df.columns}
        assert colunas <= set(meta["column_descriptions"])
        assert meta["dataset_kind"] == "instruction"
        assert meta["assistant_required"] is (chave == "sft")
        assert all(
            isinstance(k, str) and isinstance(v, str) for k, v in meta["extra_metadata"].items()
        )
        assert meta["extra_metadata"]["template_sha256"] == template["sha256"]
        assert meta["description"] and meta["collected_how"]
    assert d["tail"]["metadata"]["extra_metadata"]["sha256_pairs_to_label"] == "5" * 64


def test_particoes_sem_vazamento_passam(particoes_05):
    _vazamento(particoes_05)


def _id_repetido(p):
    p["validacao"].loc[0, "id_par"] = p["treino"].loc[0, "id_par"]


def _produto_em_duas_particoes(p):
    p["validacao"].loc[0, "id_a"] = "p_t1"


def _produto_na_particao_errada(p):
    p["componentes"].loc[p["componentes"]["id_produto"] == "p_e1", "particao"] = "treino"


def _texto_da_validacao_no_treino(p):
    p["treino"].loc[1, "descricao_b"] = "leite  PIRACANJUBA 1l"  # caixa e espaços não escondem


def _texto_do_teste_no_treino(p):
    p["treino"].loc[0, "descricao_a"] = p["teste"].loc[0, "descricao_a"]


def _incerto_na_validacao(p):
    p["validacao"].loc[0, "rotulo"] = "incerto"


def _incerto_no_treino(p):
    p["treino"].loc[0, "rotulo"] = "incerto"


def _coluna_proibida_no_teste(p):
    p["teste"]["desc_ref"] = "x"


def _coluna_proibida_no_treino(p):
    p["treino"]["match_score"] = 0.5


def _sintetico_na_validacao(p):
    p["validacao"].loc[0, "id_b"] = "sint_p_v2_x"


def _tail_no_teste(p):
    p["teste"].loc[0, "id_a"] = "tail_zzz"


def _id_numerico(p):
    p["teste"]["id_par"] = [1, 2]


@pytest.mark.parametrize(
    "mutacao, trecho",
    [
        (_id_repetido, "id_par em"),
        (_produto_em_duas_particoes, "produto da ALTA em"),
        (_produto_na_particao_errada, "outra partição"),
        (_texto_da_validacao_no_treino, "validacao também aparecem no treino"),
        (_texto_do_teste_no_treino, "teste também aparecem no treino"),
        (_incerto_na_validacao, "incerto"),
        (_incerto_no_treino, "incerto"),
        (_coluna_proibida_no_teste, "desc_ref"),
        (_coluna_proibida_no_treino, "match_score"),
        (_sintetico_na_validacao, "sintético"),
        (_tail_no_teste, "sintético ou da TAIL"),
        (_id_numerico, "texto"),
    ],
)
def test_vazamento_aborta_com_vazamento_detectado(particoes_05, mutacao, trecho):
    p = copy.deepcopy(particoes_05)
    mutacao(p)
    with pytest.raises(f.VazamentoDetectado, match=trecho):
        _vazamento(p)


def test_titulo_do_benchmark_no_treino_aborta(particoes_05):
    with pytest.raises(f.VazamentoDetectado, match="benchmark"):
        _vazamento(particoes_05, titulos=["tenis nike air max"])
    _vazamento(particoes_05, titulos=["algo que nao esta no treino"])


def test_vazamento_detectado_vale_com_python_O():
    assert issubclass(f.VazamentoDetectado, AssertionError)
    assert f.VazamentoDetectado.__mro__[1] is AssertionError  # raise explícito, não `assert`


def test_rotulo_nos_datasets_sem_rotulo_e_split_fora_do_padrao_abortam(cfg, template, particoes_05):
    d = _montar(cfg, template, particoes_05)
    d["teste"]["splits"]["test"] = d["teste"]["splits"]["test"].assign(assistant="A")
    with pytest.raises(f.VazamentoDetectado, match="colunas"):
        f.verificar_datasets(d, template, n_tail_esperado=3)
    d = _montar(cfg, template, particoes_05)
    d["tail"]["splits"]["Test"] = d["tail"]["splits"].pop("test")
    with pytest.raises(f.VazamentoDetectado, match="split"):
        f.verificar_datasets(d, template, n_tail_esperado=3)
    d = _montar(cfg, template, particoes_05)
    d["tail"]["splits"]["None"] = d["tail"]["splits"].pop("test")
    with pytest.raises(f.VazamentoDetectado):
        f.verificar_datasets(d, template, n_tail_esperado=3)


def test_interseccao_de_ids_entre_datasets_e_contagem_da_tail_abortam(cfg, template, particoes_05):
    with pytest.raises(f.VazamentoDetectado, match="TAIL"):
        _montar(cfg, template, particoes_05, n_tail_esperado=1200)
    with pytest.raises(f.VazamentoDetectado, match="validação de inferência"):
        _montar(cfg, template, particoes_05, n_validacao_esperado=1129)
    p = copy.deepcopy(particoes_05)
    p["validacao_inferencia"] = p["validacao_inferencia"].assign(id_par=["cc0000000001", "zz"])
    with pytest.raises(f.VazamentoDetectado, match="fora do split validation"):
        _montar(cfg, template, p)


def test_letra_fora_de_a_b_no_sft_aborta(cfg, template, particoes_05):
    d = _montar(cfg, template, particoes_05)
    d["sft"]["splits"]["train"].loc[0, "assistant"] = "C"
    with pytest.raises(f.VazamentoDetectado, match="assistant"):
        f.verificar_datasets(d, template, n_tail_esperado=3)


# ── hash_config ─────────────────────────────────────────────────────────────────────────────────


def test_hash_config_estavel_e_sensivel_a_cada_campo(cfg, template):
    base = f.hash_config_inferencia(cfg, template, "org/tcc-em/m")
    assert base == f.hash_config_inferencia(copy.deepcopy(cfg), template, "org/tcc-em/m")
    assert len(base) == 64
    for caminho, valor in (
        (("inferencia", "k"), 32),
        (("inferencia", "seed"), 1),
        (("inferencia", "fracao_minima_validas"), 0.5),
        (("inferencia", "maximo_invalidas_global"), 0.5),
        (("modelo", "revision"), "1" * 40),
        (("plataforma", "dharma_ai_branch"), "feat/x"),
    ):
        c = copy.deepcopy(cfg)
        c[caminho[0]][caminho[1]] = valor
        assert f.hash_config_inferencia(c, template, "org/tcc-em/m") != base, caminho
    assert f.hash_config_inferencia(cfg, template, "org/tcc-em/outro") != base
    assert f.hash_config_inferencia(cfg, template, None) != base
    assert f.hash_config_inferencia(cfg, {**template, "sha256": "f" * 64}, "org/tcc-em/m") != base


# ── limiar do modelo ────────────────────────────────────────────────────────────────────────────

CFG_AV = {"n_boot": 50, "seed": 7, "nivel": 0.9}


def _vi(y, estratos=None, pesos=None):
    n = len(y)
    pares = pd.DataFrame(
        {
            "id_par": [f"v{i:02d}" for i in range(n)],
            "y_true": y,
            "estrato": estratos or ["a"] * n,
            "peso": pesos or [1.0] * n,
        }
    )
    return f.ValidacaoDeInferencia(pares, 10, 2)


def _pontuados(vi, scores, tem=None):
    n = len(vi.pares)
    tem = tem if tem is not None else [True] * n
    return pd.DataFrame(
        {
            "id_par": vi.pares["id_par"],
            "score": [s if t else float("nan") for s, t in zip(scores, tem)],
            "tem_predicao": tem,
        }
    )


def test_limiar_do_modelo_e_o_do_harness_na_mesma_entrada():
    h = f._harness()
    vi = _vi([True, True, False, False, False, True], pesos=[1, 2, 3, 1, 1, 1])
    scores = [0.9, 0.6, 0.7, 0.2, 0.1, 0.3]
    escolha, colunas = f.escolher_limiar_do_modelo(_pontuados(vi, scores), vi, CFG_AV)
    esperado = h.escolher_limiar(
        vi.pares["y_true"].to_numpy(), scores, vi.pares["peso"].to_numpy(dtype=float)
    )
    assert escolha.limiar == esperado.limiar
    assert colunas["limiar_ponderado"] == esperado.limiar and colunas["n_match"] == 3
    assert colunas["n_fora_da_blocagem"] == 10 and colunas["n_sem_predicao"] == 0
    assert colunas["limiar_ic_baixo"] <= colunas["limiar_ic_alto"]


def test_scores_saturados_em_0_e_1_dao_limiar_valido_e_registram_o_empate():
    vi = _vi([True, True, False, False, True, False])
    escolha, colunas = f.escolher_limiar_do_modelo(
        _pontuados(vi, [1.0, 1.0, 1.0, 0.0, 0.0, 0.0]), vi, CFG_AV
    )
    assert escolha.limiar in (0.0, 1.0)
    assert colunas["n_scores_distintos"] == 2 and colunas["maior_empate"] == 3


def test_par_sem_predicao_conta_como_nao_positivo_na_curva():
    vi = _vi([True, True, False, False])
    escolha, colunas = f.escolher_limiar_do_modelo(
        _pontuados(vi, [0.9, 0.8, 0.1, 0.1], tem=[True, False, True, True]), vi, CFG_AV
    )
    assert colunas["n_sem_predicao"] == 1
    assert escolha.recall == pytest.approx(0.5)  # o match sem predição nunca é recuperado


def test_limiar_negativo_ou_validacao_sem_match_sao_recusados():
    vi = _vi([True, False])
    with pytest.raises(ValueError, match="negativo"):
        f.escolher_limiar_do_modelo(_pontuados(vi, [0.0, 0.0], tem=[False, False]), vi, CFG_AV)
    vi = _vi([False, False])
    with pytest.raises(ValueError, match="match"):
        f.escolher_limiar_do_modelo(_pontuados(vi, [0.1, 0.2]), vi, CFG_AV)


def test_tabela_de_predicoes_passa_no_harness_com_nan_so_sem_predicao():
    h = f._harness()
    ids = ["p1", "p2", "p3"]
    pont = pd.DataFrame(
        {"id_par": ids, "score": [0.9, float("nan"), 0.2], "tem_predicao": [True, False, True]}
    )
    t = f._tabela_predicoes(pont, "teste", "cross_encoder_lora", 0.5, "h" * 64)
    h.validar_predicoes(t, ids)
    assert list(t["predicao"]) == [True, False, False]
    assert t["limiar"].nunique() == 1 and t["metodo"].iloc[0] == "cross_encoder_lora"


def test_parametros_de_inferencia_divergentes_sao_recusados(cfg):
    ok = json.dumps({"seed": cfg["inferencia"]["seed"], "temperature": 1.0, "max_tokens": 1})
    f._conferir_parametros(pd.Series([ok, ok]), cfg["inferencia"])
    ruim = json.dumps({"seed": 1, "temperature": 1.0})
    with pytest.raises(ValueError, match="seed"):
        f._conferir_parametros(pd.Series([ruim]), cfg["inferencia"])
    with pytest.raises(ValueError, match="único"):
        f._conferir_parametros(pd.Series([ok, ruim]), cfg["inferencia"])


# ── CLI do bloco 2 ──────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "argv",
    [
        ["importar", "--adaptador", "pxp"],  # faltam --conjunto, --variante e --saida
        [
            "importar",
            "--adaptador",
            "pxp",
            "--conjunto",
            "tail",
            "--variante",
            "lora",
            "--saida",
            "x",
        ],
        ["congelar-limiar", "--adaptador", "pxp", "--variante", "lora"],  # falta --data
        ["congelar-limiar", "--adaptador", "pxp", "--variante", "outra", "--data", "2026-11-26"],
    ],
)
def test_cli_do_bloco_2_exige_os_argumentos(argv):
    with pytest.raises(SystemExit) as exc:
        f.main(argv)
    assert exc.value.code == 2


def test_cli_importar_e_congelar_limiar_despacham_para_as_funcoes(monkeypatch, tmp_path):
    chamadas = []
    monkeypatch.setattr(f, "importar", lambda *a, **k: chamadas.append(("importar", a)))
    monkeypatch.setattr(f, "congelar_limiar", lambda *a, **k: chamadas.append(("congelar", a)))
    monkeypatch.setattr(f, "exportar", lambda *a, **k: chamadas.append(("exportar", a)))
    saida = tmp_path / "s.parquet"
    f.main(["importar", "--adaptador", "pxp", "--conjunto", "teste", "--variante", "lora",
            "--saida", str(saida)])  # fmt: skip
    f.main(["congelar-limiar", "--adaptador", "pxp", "--variante", "zero_shot",
            "--data", "2026-11-26"])  # fmt: skip
    f.main(["exportar", "--adaptador", "pxp"])
    assert chamadas == [
        ("importar", ("pxp", "teste", "lora", saida)),
        ("congelar", ("pxp", "zero_shot", "2026-11-26")),
        ("exportar", ("pxp",)),
    ]


@pytest.mark.parametrize(
    "argv",
    [
        ["acompanhar", "--adaptador", "pxp"],  # falta --task-id
        ["exportar-run", "--adaptador", "pxp"],  # falta --task-id
        ["predizer", "--adaptador", "pxp", "--variante", "lora"],  # falta --conjunto
        ["subir", "--adaptador", "pxp", "--dataset", "outro"],
    ],
)
def test_cli_da_plataforma_exige_os_argumentos(argv):
    with pytest.raises(SystemExit) as exc:
        f.main(argv)
    assert exc.value.code == 2


def test_cli_da_plataforma_despacha_para_as_funcoes(monkeypatch, tmp_path, capsys):
    chamadas = []
    rec = lambda nome: lambda *a, **k: chamadas.append((nome, a, k))  # noqa: E731
    monkeypatch.setattr(f, "subir", rec("subir"))
    monkeypatch.setattr(
        f,
        "acompanhar_run",
        lambda *a, **k: chamadas.append(("acompanhar", a, k)) or {"status": "DONE"},
    )
    monkeypatch.setattr(
        f,
        "exportar_run",
        lambda *a, **k: (
            chamadas.append(("exportar_run", a, k)) or (tmp_path / "c.csv", tmp_path / "r.json")
        ),
    )
    monkeypatch.setattr(
        f, "submeter_run", lambda *a, **k: chamadas.append(("submeter", a, k)) or "T1"
    )
    monkeypatch.setattr(f, "_commit_git", lambda raiz=None: "abc")
    f.main(["subir", "--adaptador", "pxp", "--so-verificar", "--dataset", "teste"])
    f.main(["submeter", "--adaptador", "pxp", "--smoke", "--dry-run"])
    f.main(["retomar", "--adaptador", "pxp"])
    f.main(["predizer", "--adaptador", "pxp", "--variante", "lora", "--conjunto", "teste",
            "--enviar", "--rodada", "2"])  # fmt: skip
    f.main(["acompanhar", "--adaptador", "pxp", "--task-id", "T1"])
    f.main(["exportar-run", "--adaptador", "pxp", "--task-id", "ab12",
            "--trainer-state", str(tmp_path / "trainer_state.json")])  # fmt: skip
    monkeypatch.setattr(f, "registrar_datasets", lambda *a, **k: chamadas.append(
        ("registrar", a, k)) or ["tcc-em-pxp-sft-abcd1234"])  # fmt: skip
    monkeypatch.setattr(f, "baixar", lambda *a, **k: chamadas.append(("baixar", a, k)) or "s.pq")
    f.main(["registrar", "--adaptador", "pxp", "--dataset", "sft"])
    f.main(["baixar", "--adaptador", "pxp", "--task-id", "I9"])
    f.main(["predizer", "--adaptador", "pxp", "--variante", "lora", "--conjunto", "teste",
            "--dry-run"])  # fmt: skip
    por_nome = {n: (a, k) for n, a, k in chamadas}
    assert por_nome["subir"][1] == {
        "so_verificar": True,
        "datasets_escolhidos": ["teste"],
        "commit": "abc",
        "ablacao": None,  # sem `--ablacao`: o modelo principal
    }
    sub = [(a, k) for n, a, k in chamadas if n == "submeter"]
    assert sub[0] == (
        ("pxp", "treino"), {"smoke": True, "retomar": False, "dry_run": True, "ablacao": None}
    )  # fmt: skip
    assert sub[1][1]["retomar"] is True and sub[1][1]["dry_run"] is False
    assert sub[2] == (
        ("pxp", "inferencia"),
        {"smoke": False, "variante": "lora", "conjunto": "teste", "rodada": 2,
         "dry_run": False, "ablacao": None},
    )  # fmt: skip
    assert sub[3][1]["dry_run"] is True  # `predizer --dry-run` sem `--enviar`: só o dry run
    assert por_nome["acompanhar"][0] == ("pxp", "T1")
    assert por_nome["exportar_run"][0] == ("pxp", "ab12")
    assert por_nome["exportar_run"][1]["trainer_state"] == tmp_path / "trainer_state.json"
    assert por_nome["registrar"][1] == {"datasets_escolhidos": ["sft"], "ablacao": None}
    assert por_nome["baixar"][0] == ("pxp", "I9")
    assert "T1" in capsys.readouterr().out


def test_prefixos_dos_datasets_tem_um_segmento_so(cfg):
    # o upload do webapp usa o nome da pasta como id do dataset (sem "/")
    assert all("/" not in cfg["dados"][c] for c in cfg["dados"])


def test_lora_cobre_as_camadas_hibridas_do_qwen35_e_nao_toca_a_torre_de_visao(cfg):
    # Qwen3.5-2B: 18 camadas Gated DeltaNet (in_proj_qkv, in_proj_z, out_proj) e 6 de atenção
    # completa (q/k/v/o_proj); o MLP é denso. Só os nomes do Llama deixariam 18 camadas sem LoRA.
    alvos = set(cfg["treino"]["lora"]["target_modules"])
    assert {"in_proj_qkv", "in_proj_z", "out_proj"} <= alvos  # atenção linear
    assert {"q_proj", "k_proj", "v_proj", "o_proj"} <= alvos  # atenção completa
    assert {"gate_proj", "up_proj", "down_proj"} <= alvos  # MLP
    assert not alvos & {"qkv", "proj", "linear_fc1", "linear_fc2"}  # torre de visão
