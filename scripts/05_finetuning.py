#!/usr/bin/env python3
"""
05_finetuning.py — Cross-Encoder na plataforma Dharma-AI (spec 003)
===================================================================

Spec: specs/003-finetuning-cross-encoder/requirements.md
ADRs: 0001 (Cross-Encoder), 0002/0021/0025 (modelo-base: Qwen3.5-2B desde 2026-12-01, antes
      Llama-3.2-3B; revision fixada),
      0003 (LoRA bf16, sem quantização), 0019 (SFT com rótulo-letra A/B,
      score = P(A)), 0020 (registro de execução; o ClearML saiu do payload em 2026-12-01),
      0021 (execução e dados)

Objetivo:
    Dois adaptadores LoRA (produto x produto, principal; produto x dicionário,
    secundário) treinados por SFT `HFLanguage` na plataforma Dharma-AI. Este
    script NÃO treina nem infere localmente: monta e submete os payloads a
    partir do YAML de cada adaptador, acompanha as tasks e importa as
    predições no contrato do harness (`metodo = cross_encoder_lora`).

Bloco 1 (implementado, testável em CPU, sem rede):
    template e letras, config, ambiente, payload de treino e de inferência,
    censura, allowlist de chaves, cliente HTTP com transporte injetável,
    submissão, acompanhamento e score por amostragem.
    Sem dependência de `dharma-ai`, `torch`, `clearml` nem `requests`.

Bloco 2 (implementado, testável em CPU, sem rede nem `dharma-ai`):
    `exportar`: partições do 03 -> quatro datasets `instruction` (SFT com `train`/`validation`;
    validação de inferência com os pares dentro da blocagem congelada; teste e TAIL, sem rótulo),
    com asserts de vazamento, ids pelo hash do conteúdo e manifesto.
    `importar`: saída da inferência (parquet local) -> predições no contrato do harness; a
    validação escolhe o limiar (regra P2 do harness); teste e TAIL recusam rodar sem registro.
    `congelar-limiar`: registro de congelamento do limiar de cada método (`cross_encoder_lora`,
    `llama_zero_shot`), encadeado ao registro da avaliação sem alterá-lo.

Bloco 3 (plataforma; testado com transporte, serviço e SDK falsos):
    `subir` (ambiente isolado com `dharma-ai`): relê e confere os datasets exportados, recusa
    `dataset_id` existente antes de enviar qualquer um, registra `subida_{adaptador}.json`.
    `preparar-upload`: pasta por dataset no layout do upload do webapp (sem rede).
    `registrar`: registra os datasets enviados no catálogo da Samsara (`/v1/datasets/ai-dataset`).
    `payload`, `submeter`, `retomar`, `predizer [--enviar]`: montam o payload só do YAML, gravam a
    versão censurada (sem segredo nem infraestrutura) e, ao enviar, passam pelo dry run da API e
    gravam o registro de execução `execucao_{adaptador}_{rotulo}_{task_id}.json` (ADR-0020).
    `acompanhar`: espera o estado terminal e anota no registro estado, tier e versão da
    biblioteca. `baixar` (ambiente isolado com `dharma-ai`): saída da inferência para um parquet
    local que o `importar` lê. `exportar-run` (sem rede): curvas do `trainer_state.json` do run.

Acesso à Samsara (desde 2026-11-24): só pelo proxy Keycloak (VPN), `Authorization: Bearer
<chave>:<grupo>`, `info_spec.priority` em todo envio e payload sem monitor ClearML (contrato da
skill `dharma-samsara-api` v0.3.0, poc-template dev 1aa0cf7). A chave vem do login no navegador
(o autor digita) e é relida a cada chamada (`SAMSARA_API_KEY` ou `$SAMSARA_PROXY_DIR/broker.key`).

Ablação (spec 004 RF3; plano de 2026-12-01):
    `--ablacao sem_sintetico` ou `sem_tail` em `exportar`, `subir`, `payload`, `submeter`,
    `retomar`, `predizer`, `importar`, `congelar-limiar` e `exportar-run`. A variante é a config do
    adaptador mais o overlay restrito `configs/finetuning_<adaptador>_ablacao_<v>.yaml` (só
    `model_id_sufixo`, `run_name`, `fonte_sintetica.incluir` e `fonte_tail.incluir`). Os artefatos
    vão para `resultados/{treino,predicoes}/ablacao_<v>/` e
    `configs/congelamento_avaliacao_<adaptador>_<metodo>_<v>.json`, os caminhos
    que o 06 lê; o método continua `cross_encoder_lora` (o harness congelado não muda). Sem a
    opção, nada muda para o modelo principal.

Credenciais: só por variável de ambiente (nomes no YAML), em memória. `ambiente_opcional`
(só `hf_token`): ausente, a chave some do payload. `tokens-ab`: ids de A e B lidos do
`tokenizer.json` do Hub para `inferencia.allowed_token_ids` (sem rede).
O payload preenchido nunca é gravado; só a versão censurada (`censurar`).

Entradas (bloco 2):
    dados/processados/{treino,validacao,teste,componentes}_pxp.parquet (spec 001)
    dados/brutos/tail/pairs_to_label.csv (só os títulos, conferidos pelo MANIFEST)
    configs/finetuning_{pxp,pxd}.yaml, configs/template_prompt_{pxp,pxd}.yaml

Saídas (bloco 2, ver spec 003):
    dados/processados/plataforma/<dataset_id>/ (fora do git)
    resultados/treino/{manifesto_exportacao,limiar,importacao}_*.{json,csv}
    configs/congelamento_avaliacao_pxp_<metodo>.json
    resultados/treino/{payload,execucao,subida,registro_datasets,curvas,run}_*.{json,csv}
    resultados/predicoes/{fatia}_{conjunto}_{metodo}.parquet
    dados/processados/plataforma/saidas/<task_id>.parquet (saída baixada; fora do git)

Uso:
    uv run python scripts/05_finetuning.py exportar --adaptador pxp
    uv run python scripts/05_finetuning.py importar --adaptador pxp --conjunto validacao \
        --variante lora --saida <parquet>
    uv run python scripts/05_finetuning.py congelar-limiar --adaptador pxp --variante lora \
        --data AAAA-MM-DD
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import importlib.util
import io
import json
import logging
import math
import os
import re
import shutil
import string
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Literal, NamedTuple

import numpy as np
import pandas as pd
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

DADOS_PROCESSADOS = Path("dados/processados")
RESULTADOS_TREINO = Path("resultados/treino")
CONFIGS = Path("configs")

# ── constantes ──────────────────────────────────────────────────────────────────────────────────

ADAPTADORES = ("pxp", "pxd")
# Valores de `FATIAS` do harness (scripts/harness_avaliacao.py); não existe `produto_dicionario`.
FATIA_POR_ADAPTADOR = {"pxp": "produto_produto", "pxd": "produto_canonico"}

CENSURA = "********"
PASTA_INFERENCIAS = "tcc-em/inferencias"
LEITURAS_SCORE = ("amostragem", "logprob")

_SEGMENTO_SLUG = re.compile(r"[a-z0-9][a-z0-9._-]*")  # regra do ModelRef/DatasetRef da plataforma
_REVISAO_HF = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_ID_TASK = re.compile(r"[A-Za-z0-9._-]{1,128}")

# Chaves permitidas por seção do YAML (obrigatórias, opcionais).
_CHAVES_RAIZ = {
    "adaptador",
    "fatia",
    "template",
    "modelo",
    "plataforma",
    "ambiente",
    "dados",
    "saida",
    "treino",
    "inferencia",
}
# Opcionais na raiz: ausentes = comportamento anterior (nenhum id de dataset muda).
_CHAVES_RAIZ_OPCIONAIS = {"fonte_sintetica", "fonte_tail", "ambiente_opcional"}
_CHAVES_FONTE_TAIL = {"incluir"}
_CHAVES_FONTE_SINTETICA = {"caminho", "incluir", "teto"}
# Variáveis que podem faltar no ambiente (`ambiente_opcional`): ausente, a chave some do payload.
# Só o `hf_token` (Optional nos DTOs de treino e de inferência da v0.5.10; o worker pode já ter o
# token, D3). Storage e Samsara (URL do proxy e grupo) continuam obrigatórios (ADR-0021).
_AMBIENTE_OPCIONAVEL = frozenset({"hf_token"})

# Acesso à Samsara (desde 2026-11-24): só pelo proxy Keycloak, com `Authorization: Bearer
# <chave>:<grupo>`; o `X-Api-Key` e o login por senha saíram. Contrato da skill
# `dharma-samsara-api` v0.3.0 (poc-template, branch dev, 1aa0cf7, 2026-12-01). A chave nasce do
# login no navegador (o autor digita e-mail, senha e código) e dura 30-60 min na prática: o 05 a
# relê a cada chamada, da variável abaixo ou do arquivo que o login grava, e nunca a guarda.
VAR_CHAVE_SAMSARA = "SAMSARA_API_KEY"
VAR_PASTA_LOGIN_SAMSARA = "SAMSARA_PROXY_DIR"
ARQUIVO_CHAVE_SAMSARA = "broker.key"
_GRUPO_SAMSARA = re.compile(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*")
PRIORIDADES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

# Ablação (spec 004 RF3): variantes do adaptador por overlay restrito
# `configs/finetuning_<adaptador>_ablacao_<v>.yaml`. Os artefatos de cada variante ficam onde o
# script 06 os lê (`resultados/{treino,predicoes}/ablacao_<v>/`,
# `configs/congelamento_avaliacao_<adaptador>_<metodo>_<v>.json`), com o MESMO nome de método.
VARIANTES_ABLACAO = ("sem_sintetico", "sem_tail")
_CHAVES_OVERLAY = {"base", "ablacao", "sobrescreve"}
# Só isto muda entre as variantes: nomes (para não colidir na plataforma e no ClearML) e a fonte
# sintética. Hiperparâmetros, seeds, template, modelo, tier, inferência e dados ficam idênticos.
_SOBRESCRITAS_ABLACAO = {
    "saida": {"model_id_sufixo", "run_name"},
    "fonte_sintetica": {"incluir"},
    "fonte_tail": {"incluir"},
}
# Seções que existem só no overlay: a config do adaptador não as tem (o pxp não muda de byte) e o
# padrão vale quando ausentes. `fonte_tail.incluir: false` exclui as origens `tail_*` do treino.
_SECOES_SO_DO_OVERLAY = {"fonte_tail": {"incluir": True}}
_SOBRESCRITAS_OBRIGATORIAS = (("saida", "model_id_sufixo"), ("saida", "run_name"))
_CHAVES_MODELO = {"model_name", "revision", "torch_dtype"}
_CHAVES_PLATAFORMA = {"tier", "prioridade", "dharma_ai_branch", "dharma_ai_tag_esperada"}
# Sem ClearML: um run de produção com monitor ClearML falhou em `_verify_clearml_connection`
# (skill dharma-samsara-api, 2026-12-01); as curvas saem do `trainer_state.json` do checkpoint.
_CHAVES_AMBIENTE = {
    "organizacao",
    "bucket",
    "regiao",
    "root_prefix",
    "hf_token",
    "samsara_base_url",
    "samsara_grupo",
}
_CHAVES_DADOS = {
    "dataset_sft_prefixo",
    "dataset_validacao_prefixo",
    "dataset_teste_prefixo",
    "dataset_tail_prefixo",
}
_CHAVES_SAIDA = {"model_id_sufixo", "experiment_name", "run_name", "tags"}
_CHAVES_TREINO = {"seed", "data_seed", "lora", "hiperparametros", "checkpoint", "smoke"}
_CHAVES_LORA = ({"r", "lora_alpha", "lora_dropout", "bias", "target_modules"}, {"use_rslora"})
_CHAVES_SMOKE = {"max_steps", "eval_steps", "save_interval"}
_CHAVES_CHECKPOINT = (
    {
        "strategy",
        "save_interval",
        "load_best_model_at_end",
        "save_total_limit",
        "upload_to_storage",
    },
    {"delete_local_after_upload"},
)
_CHAVES_INFERENCIA = {
    "leitura_score",
    "k",
    "seed",
    "allowed_token_ids",
    "dharma_ai_branch_logprobs",
    "fracao_minima_validas",
    "maximo_invalidas_global",
    "batch_size",
    "max_model_len",
    "gpu_memory_utilization",
}
# `TrainingHyperparametersDto`: 10 campos obrigatórios (+ épocas ou max_steps) e extras que vão
# direto ao SFTConfig (sem validação na plataforma: erro de digitação só estoura na GPU, CD-11).
_HIPERPARAMETROS_OBRIGATORIOS = {
    "gradient_accumulation_steps",
    "learning_rate",
    "per_device_train_batch_size",
    "per_device_eval_batch_size",
    "weight_decay",
    "warmup_steps",
    "eval_strategy",
    "eval_steps",
    "logging_steps",
    "logging_strategy",
}
_HIPERPARAMETROS_PERMITIDOS = _HIPERPARAMETROS_OBRIGATORIOS | {
    "num_train_epochs",
    "max_steps",
    "bf16",
    "max_length",
    "gradient_checkpointing",
    "lr_scheduler_type",
    "metric_for_best_model",
    "greater_is_better",
    "report_to",
}
# `checkpoint_config` sobrescreve estas chaves de `training_hyperparameters` (trainer.py:1894-1911).
CHAVES_SOBRESCRITAS_PELO_CHECKPOINT = (
    "load_best_model_at_end",
    "save_total_limit",
    "save_strategy",
    "save_steps",
)

# Contrato do payload (apoio-dharma/referencia/02 §5-6 e 03 §3.1).
CHAVES_RAIZ_TREINO = frozenset(
    {
        "asset_name",
        "metadata",
        "info_spec",
        "hf_token",
        "model_configuration",
        "output_model_ref",
        "datasets_configuration",
        "storage_configuration",
        "monitor_configuration",
        "trainer_configuration",
    }
)
CHAVES_RAIZ_INFERENCIA = frozenset(
    {
        "asset_name",
        "metadata",
        "info_spec",
        "hf_token",
        "pipeline_configurations",
        "storage_configuration",
        "model_specifications",
        "defaults",
        "monitor_configuration",
    }
)
# A API aceita também `distributed_configuration` e `pipeline`; o TCC não usa. `priority` (LOW em
# todo envio do TCC: testes não furam a fila compartilhada) existe na API desde 2026-11.
CHAVES_INFO_SPEC = frozenset({"compute", "priority", "dharma_ai_branch"})
_CHAVES_PARAMETROS_PEFT = frozenset({"recipe", "peft_type", "configuration"})
_CHAVES_SPEC_PROIBIDAS = ("n", "questions", "pipeline")

ROTAS_SUBMISSAO = {"/v1/train/": "trainer", "/v1/inference-engine/": "inference_engine"}
# PENDING: admissão do escalonador antes da fila (samsara-api `task_models.py`).
ESTADOS_EM_ANDAMENTO = frozenset({"PENDING", "QUEUED", "RUNNING"})
ESTADOS_TERMINAIS = frozenset({"DONE", "FAILED", "CANCELED", "ABORTED"})

# conjunto do harness -> (chave do manifesto, split do dataset). Split sempre explícito: `None`
# concatena todos os splits em silêncio (CD-18).
CONJUNTOS_INFERENCIA = {
    "validacao": ("dataset_validacao_id", "validation"),
    "teste": ("dataset_teste_id", "test"),
    "tail_benchmark": ("dataset_tail_id", "test"),
}

Variante = Literal["lora", "zero_shot"]
Conjunto = Literal["validacao", "teste", "tail_benchmark"]
Transporte = Callable[[str, str, Mapping[str, str], bytes | None], tuple[int, bytes]]


# ── template e letras ───────────────────────────────────────────────────────────────────────────


def carregar_template(caminho: Path) -> dict[str, Any]:
    """Lê o template do prompt e valida letras e campos; `sha256` é o dos bytes do arquivo."""
    bruto = Path(caminho).read_bytes()
    t = yaml.safe_load(bruto)
    if not isinstance(t, dict):
        raise ValueError(f"template inválido (esperado mapa YAML): {caminho}")
    rotulos = t.get("rotulos")
    if not isinstance(rotulos, dict) or set(rotulos) != {"match", "nao_match"}:
        raise ValueError("template: `rotulos` deve ter exatamente `match` e `nao_match`.")
    letras = list(rotulos.values())
    if any(not isinstance(x, str) or len(x) != 1 or not x.isupper() for x in letras):
        raise ValueError("template: cada rótulo deve ser uma letra maiúscula.")
    if len(set(letras)) != 2:
        raise ValueError("template: as letras de `match` e `nao_match` devem ser distintas.")
    prompt = t.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("template: `prompt` ausente ou vazio.")
    campos = {nome for _, nome, _, _ in string.Formatter().parse(prompt) if nome is not None}
    if campos != {"descricao_a", "descricao_b"}:
        raise ValueError(
            f"template: `prompt` deve usar exatamente {{descricao_a}} e {{descricao_b}} "
            f"(achados: {sorted(campos)})."
        )
    return {
        "versao": t.get("versao"),
        "adaptador": t.get("adaptador"),
        "rotulos": dict(rotulos),
        "prompt": prompt,
        "sha256": hashlib.sha256(bruto).hexdigest(),
    }


def formatar_par(template: Mapping[str, Any], descricao_a: str, descricao_b: str) -> str:
    """Única função que monta o prompt (treino, validação, teste e inferência).

    Uma passada de `str.format`: chaves dentro das descrições não são reinterpretadas.
    """
    for nome, valor in (("descricao_a", descricao_a), ("descricao_b", descricao_b)):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"{nome} deve ser texto não vazio.")
    return str(template["prompt"]).format(descricao_a=descricao_a, descricao_b=descricao_b)


def rotulo_para_letra(template: Mapping[str, Any], rotulo: str) -> str:
    rotulos = template["rotulos"]
    if rotulo not in rotulos:
        raise ValueError(
            f"rótulo {rotulo!r} sem letra: só `match` e `nao_match` viram A/B "
            "(`incerto` fica fora do modelo, ver ADR de `incerto`)."
        )
    return str(rotulos[rotulo])


def letra_para_rotulo(template: Mapping[str, Any], letra: str) -> str:
    for rotulo, letra_do_rotulo in template["rotulos"].items():
        if letra_do_rotulo == letra:
            return str(rotulo)
    raise ValueError(f"letra {letra!r} fora de {sorted(template['rotulos'].values())}.")


# ── config ──────────────────────────────────────────────────────────────────────────────────────


def _eh_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _eh_numero(x: Any) -> bool:
    return isinstance(x, int | float) and not isinstance(x, bool)


def _secao(cfg: Mapping[str, Any], nome: str) -> Mapping[str, Any]:
    s = cfg.get(nome)
    if not isinstance(s, Mapping):
        raise ValueError(f"config: seção `{nome}` ausente ou não é um mapa.")
    return s


def _checar_chaves(
    secao: Mapping[str, Any],
    obrigatorias: set[str],
    opcionais: set[str] | None = None,
    *,
    onde: str,
) -> None:
    permitidas = obrigatorias | (opcionais or set())
    extras = sorted(set(secao) - permitidas)
    if extras:
        raise ValueError(f"config: chave desconhecida em `{onde}`: {extras}.")
    faltam = sorted(obrigatorias - set(secao))
    if faltam:
        raise ValueError(f"config: chave ausente em `{onde}`: {faltam}.")


def _exigir_int(
    secao: Mapping[str, Any], chave: str, onde: str, *, minimo: int | None = None
) -> int:
    v = secao[chave]
    if not _eh_int(v):
        raise ValueError(f"config: `{onde}.{chave}` deve ser inteiro (veio {type(v).__name__}).")
    if minimo is not None and v < minimo:
        raise ValueError(f"config: `{onde}.{chave}` deve ser inteiro >= {minimo} (veio {v}).")
    return int(v)


def _exigir_texto(secao: Mapping[str, Any], chave: str, onde: str) -> str:
    v = secao[chave]
    if not isinstance(v, str) or not v.strip() or v != v.strip():
        raise ValueError(
            f"config: `{onde}.{chave}` deve ser texto não vazio, sem espaços nas pontas."
        )
    return v


def _validar_slug(valor: str, onde: str) -> None:
    segmentos = valor.split("/")
    if not valor or any(not _SEGMENTO_SLUG.fullmatch(s) for s in segmentos):
        raise ValueError(
            f"config: `{onde}` deve ser slug de 1+ segmentos [a-z0-9][a-z0-9._-]* (veio {valor!r})."
        )


def _validar_token_ids(ids: Any, onde: str) -> None:
    if (
        not isinstance(ids, list)
        or len(ids) != 2
        or any(not _eh_int(i) or i < 0 for i in ids)
        or ids[0] == ids[1]
    ):
        raise ValueError(f"{onde}: deve ser lista de 2 inteiros >= 0 distintos (ids de A e B).")


def _validar_fonte_sintetica(bloco: Any) -> None:
    """Bloco opcional `fonte_sintetica` (ADR-0022, emenda de 2026-12-01; spec 003 RF3)."""
    if not isinstance(bloco, Mapping) or set(bloco) != _CHAVES_FONTE_SINTETICA:
        raise ValueError(
            f"config: fonte_sintetica deve ter exatamente {sorted(_CHAVES_FONTE_SINTETICA)}."
        )
    if not isinstance(bloco["caminho"], str) or not bloco["caminho"].strip():
        raise ValueError("config: fonte_sintetica.caminho deve ser texto não vazio.")
    if not isinstance(bloco["incluir"], bool):
        raise ValueError("config: fonte_sintetica.incluir deve ser true ou false.")
    if not _eh_int(bloco["teto"]) or bloco["teto"] < 0:
        raise ValueError("config: fonte_sintetica.teto deve ser inteiro >= 0.")


def _validar_fonte_tail(bloco: Any) -> None:
    """Bloco `fonte_tail` (só no overlay da ablação `sem_tail`; ADR-0013 item 5, spec 004 RF3)."""
    if not isinstance(bloco, Mapping) or set(bloco) != _CHAVES_FONTE_TAIL:
        raise ValueError(f"config: fonte_tail deve ter exatamente {sorted(_CHAVES_FONTE_TAIL)}.")
    if not isinstance(bloco["incluir"], bool):
        raise ValueError("config: fonte_tail.incluir deve ser true ou false.")


def validar_config(cfg: Any) -> None:
    """Valida o YAML de um adaptador; falha alto citando a chave. `revision` e
    `allowed_token_ids` podem ser nulos aqui: a montagem do payload é que os exige."""
    if not isinstance(cfg, Mapping):
        raise ValueError("config: o YAML deve ser um mapa.")
    extras = sorted(set(cfg) - _CHAVES_RAIZ - _CHAVES_RAIZ_OPCIONAIS)
    if extras:
        raise ValueError(f"config: chave desconhecida na raiz: {extras}.")
    if "fonte_sintetica" in cfg:
        _validar_fonte_sintetica(cfg["fonte_sintetica"])
    if "fonte_tail" in cfg:
        _validar_fonte_tail(cfg["fonte_tail"])
    if "ambiente_opcional" in cfg:
        opcional = cfg["ambiente_opcional"]
        if (
            not isinstance(opcional, list)
            or any(not isinstance(x, str) for x in opcional)
            or len(set(opcional)) != len(opcional)
            or not set(opcional) <= _AMBIENTE_OPCIONAVEL
        ):
            raise ValueError(
                "config: `ambiente_opcional` deve ser uma lista sem repetição com itens de "
                f"{sorted(_AMBIENTE_OPCIONAVEL)}."
            )
    faltam = sorted(_CHAVES_RAIZ - set(cfg))
    if faltam:
        raise ValueError(f"config: chave ausente na raiz: {faltam}.")

    adaptador = cfg["adaptador"]
    if adaptador not in ADAPTADORES:
        raise ValueError(f"config: `adaptador` deve ser um de {ADAPTADORES} (veio {adaptador!r}).")
    if cfg["fatia"] != FATIA_POR_ADAPTADOR[adaptador]:
        raise ValueError(
            f"config: `fatia` do adaptador {adaptador} deve ser {FATIA_POR_ADAPTADOR[adaptador]!r}."
        )
    if not isinstance(cfg["template"], str) or not cfg["template"].strip():
        raise ValueError("config: `template` deve ser o caminho do template YAML.")

    modelo = _secao(cfg, "modelo")
    if "quantization_config" in modelo:
        raise ValueError(
            "config: `modelo.quantization_config` é proibido (ADR-0003: bf16, sem 4-bit)."
        )
    _checar_chaves(modelo, _CHAVES_MODELO, onde="modelo")
    _exigir_texto(modelo, "model_name", "modelo")
    if modelo["torch_dtype"] != "bfloat16":
        raise ValueError("config: `modelo.torch_dtype` deve ser 'bfloat16' (ADR-0003).")
    rev = modelo["revision"]
    if rev is not None and not (isinstance(rev, str) and _REVISAO_HF.fullmatch(rev)):
        raise ValueError("config: `modelo.revision` deve ser nula ou um commit de 40 hex.")

    plataforma = _secao(cfg, "plataforma")
    _checar_chaves(plataforma, _CHAVES_PLATAFORMA, onde="plataforma")
    _exigir_texto(plataforma, "tier", "plataforma")
    if plataforma["prioridade"] not in PRIORIDADES:
        raise ValueError(f"config: `plataforma.prioridade` deve ser um de {PRIORIDADES}.")
    for chave in ("dharma_ai_branch", "dharma_ai_tag_esperada"):
        if plataforma[chave] is not None:
            _exigir_texto(plataforma, chave, "plataforma")

    ambiente = _secao(cfg, "ambiente")
    _checar_chaves(ambiente, _CHAVES_AMBIENTE, onde="ambiente")
    for chave in sorted(_CHAVES_AMBIENTE):
        _exigir_texto(ambiente, chave, "ambiente")

    dados = _secao(cfg, "dados")
    _checar_chaves(dados, _CHAVES_DADOS, onde="dados")
    for chave in sorted(_CHAVES_DADOS):
        _validar_slug(_exigir_texto(dados, chave, "dados"), f"dados.{chave}")

    saida = _secao(cfg, "saida")
    _checar_chaves(saida, _CHAVES_SAIDA, onde="saida")
    _validar_slug(_exigir_texto(saida, "model_id_sufixo", "saida"), "saida.model_id_sufixo")
    _exigir_texto(saida, "experiment_name", "saida")
    _exigir_texto(saida, "run_name", "saida")
    if not isinstance(saida["tags"], list) or any(not isinstance(t, str) for t in saida["tags"]):
        raise ValueError("config: `saida.tags` deve ser lista de textos.")

    _validar_treino(_secao(cfg, "treino"))
    _validar_inferencia(_secao(cfg, "inferencia"))


def _validar_treino(treino: Mapping[str, Any]) -> None:
    _checar_chaves(treino, _CHAVES_TREINO, onde="treino")
    _exigir_int(treino, "seed", "treino")
    _exigir_int(treino, "data_seed", "treino")

    lora = treino["lora"]
    if not isinstance(lora, Mapping):
        raise ValueError("config: `treino.lora` deve ser um mapa.")
    _checar_chaves(lora, *_CHAVES_LORA, onde="treino.lora")
    _exigir_int(lora, "r", "treino.lora", minimo=1)
    _exigir_int(lora, "lora_alpha", "treino.lora", minimo=1)
    if not _eh_numero(lora["lora_dropout"]) or not 0 <= lora["lora_dropout"] < 1:
        raise ValueError("config: `treino.lora.lora_dropout` deve estar em [0, 1).")
    alvos = lora["target_modules"]
    if not isinstance(alvos, list) or not alvos or any(not isinstance(a, str) for a in alvos):
        raise ValueError("config: `treino.lora.target_modules` deve ser lista de textos.")

    hp = treino["hiperparametros"]
    if not isinstance(hp, Mapping):
        raise ValueError("config: `treino.hiperparametros` deve ser um mapa.")
    sobrescritas = [c for c in CHAVES_SOBRESCRITAS_PELO_CHECKPOINT if c in hp]
    if sobrescritas:
        raise ValueError(
            f"config: {sobrescritas} em `hiperparametros` seriam sobrescritas pelo "
            "`checkpoint_config` da plataforma; declare em `treino.checkpoint`."
        )
    for chave in ("seed", "data_seed"):
        if chave in hp:
            raise ValueError(f"config: `{chave}` fica só em `treino.{chave}` (uma fonte).")
    extras = sorted(set(hp) - _HIPERPARAMETROS_PERMITIDOS)
    if extras:
        raise ValueError(
            f"config: hiperparâmetro desconhecido em `treino.hiperparametros`: {extras}."
        )
    faltam = sorted(_HIPERPARAMETROS_OBRIGATORIOS - set(hp))
    if faltam:
        raise ValueError(f"config: hiperparâmetro obrigatório ausente: {faltam}.")
    if not any(_eh_numero(hp.get(c)) and hp[c] > 0 for c in ("num_train_epochs", "max_steps")):
        raise ValueError(
            "config: informe `num_train_epochs` ou `max_steps` > 0 em `hiperparametros`."
        )
    if hp.get("bf16") is not True:
        raise ValueError("config: `hiperparametros.bf16` deve ser true (ADR-0003).")
    if hp.get("report_to") != "none":
        raise ValueError(
            "config: `hiperparametros.report_to` deve ser 'none' (sem ClearML na plataforma; as "
            "curvas saem do trainer_state.json)."
        )
    if hp["eval_strategy"] != "steps":
        raise ValueError(
            "config: `hiperparametros.eval_strategy` deve ser 'steps' (checkpoint por passos)."
        )
    eval_steps = _exigir_int(hp, "eval_steps", "treino.hiperparametros", minimo=1)

    ck = treino["checkpoint"]
    if not isinstance(ck, Mapping):
        raise ValueError("config: `treino.checkpoint` deve ser um mapa.")
    _checar_chaves(ck, *_CHAVES_CHECKPOINT, onde="treino.checkpoint")
    if ck["strategy"] != "steps":
        raise ValueError("config: `treino.checkpoint.strategy` deve ser 'steps'.")
    intervalo = _exigir_int(ck, "save_interval", "treino.checkpoint", minimo=1)
    if ck["load_best_model_at_end"] is not True:
        raise ValueError(
            "config: `treino.checkpoint.load_best_model_at_end` deve ser true (ADR-0019)."
        )
    if intervalo % eval_steps != 0:
        raise ValueError(
            f"config: `treino.checkpoint.save_interval` ({intervalo}) deve ser múltiplo de "
            f"`eval_steps` ({eval_steps}) (exigência da plataforma com best + steps)."
        )

    smoke = treino["smoke"]
    if not isinstance(smoke, Mapping):
        raise ValueError("config: `treino.smoke` deve ser um mapa.")
    _checar_chaves(smoke, _CHAVES_SMOKE, onde="treino.smoke")
    for chave in sorted(_CHAVES_SMOKE):
        _exigir_int(smoke, chave, "treino.smoke", minimo=1)
    if smoke["save_interval"] % smoke["eval_steps"] != 0:
        raise ValueError(
            "config: `treino.smoke.save_interval` deve ser múltiplo de `smoke.eval_steps`."
        )


def _validar_inferencia(inf: Mapping[str, Any]) -> None:
    _checar_chaves(inf, _CHAVES_INFERENCIA, onde="inferencia")
    if inf["leitura_score"] not in LEITURAS_SCORE:
        raise ValueError(f"config: `inferencia.leitura_score` deve ser um de {LEITURAS_SCORE}.")
    _exigir_int(inf, "k", "inferencia", minimo=1)
    _exigir_int(inf, "seed", "inferencia")
    if inf["allowed_token_ids"] is not None:
        _validar_token_ids(inf["allowed_token_ids"], "config: `inferencia.allowed_token_ids`")
    if inf["dharma_ai_branch_logprobs"] is not None:
        _exigir_texto(inf, "dharma_ai_branch_logprobs", "inferencia")
    f = inf["fracao_minima_validas"]
    if not _eh_numero(f) or not 0 < f <= 1:
        raise ValueError("config: `inferencia.fracao_minima_validas` deve estar em (0, 1].")
    m = inf["maximo_invalidas_global"]
    if not _eh_numero(m) or not 0 <= m <= 1:
        raise ValueError("config: `inferencia.maximo_invalidas_global` deve estar em [0, 1].")
    _exigir_int(inf, "batch_size", "inferencia", minimo=1)
    _exigir_int(inf, "max_model_len", "inferencia", minimo=1)
    g = inf["gpu_memory_utilization"]
    if not _eh_numero(g) or not 0 < g <= 1:
        raise ValueError("config: `inferencia.gpu_memory_utilization` deve estar em (0, 1].")


def carregar_config(caminho: Path) -> dict[str, Any]:
    cfg = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    validar_config(cfg)
    return dict(cfg)


def carregar_config_do_adaptador(adaptador: str, diretorio_configs: Path) -> dict[str, Any]:
    if adaptador not in ADAPTADORES:
        raise ValueError(f"adaptador deve ser um de {ADAPTADORES} (veio {adaptador!r}).")
    caminho = Path(diretorio_configs) / f"finetuning_{adaptador}.yaml"
    if not caminho.exists():
        raise FileNotFoundError(f"config do adaptador {adaptador} ainda não existe: {caminho}")
    cfg = carregar_config(caminho)
    if cfg["adaptador"] != adaptador:
        raise ValueError(
            f"{caminho} declara adaptador {cfg['adaptador']!r}, esperado {adaptador!r}."
        )
    return cfg


def _validar_ablacao(ablacao: str | None) -> None:
    if ablacao is not None and ablacao not in VARIANTES_ABLACAO:
        raise ValueError(f"ablacao deve ser uma de {VARIANTES_ABLACAO} (veio {ablacao!r}).")


def caminho_overlay(diretorio_configs: Path, adaptador: str, ablacao: str) -> Path:
    return Path(diretorio_configs) / f"finetuning_{adaptador}_ablacao_{ablacao}.yaml"


def carregar_config_da_variante(
    adaptador: str, ablacao: str | None, diretorio_configs: Path
) -> dict[str, Any]:
    """Config do adaptador (`ablacao=None`) ou da variante de ablação: a do adaptador com o
    overlay restrito aplicado. O overlay só muda `saida.model_id_sufixo`, `saida.run_name`
    (ambos obrigatórios e sem conter o nome da base, nem vice-versa), `fonte_sintetica.incluir` e
    `fonte_tail.incluir` (seção só do overlay: ausente, vale incluir=true);
    qualquer outra chave aborta. O resultado passa pela mesma `validar_config`."""
    if ablacao is None:
        return carregar_config_do_adaptador(adaptador, diretorio_configs)
    _validar_ablacao(ablacao)
    base = carregar_config_do_adaptador(adaptador, diretorio_configs)
    caminho = caminho_overlay(diretorio_configs, adaptador, ablacao)
    if not caminho.is_file():
        raise FileNotFoundError(f"overlay da ablação {ablacao!r} não existe: {caminho}")
    overlay = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    nome = caminho.name
    if not isinstance(overlay, Mapping) or set(overlay) != _CHAVES_OVERLAY:
        raise ValueError(f"{nome}: o overlay deve ter exatamente {sorted(_CHAVES_OVERLAY)}.")
    esperado = (CONFIGS / f"finetuning_{adaptador}.yaml").as_posix()
    if overlay["base"] != esperado:
        raise ValueError(f"{nome}: `base` deve ser {esperado!r} (veio {overlay['base']!r}).")
    if overlay["ablacao"] != ablacao:
        raise ValueError(f"{nome}: `ablacao` deve ser {ablacao!r} (veio {overlay['ablacao']!r}).")
    sobrescreve = overlay["sobrescreve"]
    permitido = ", ".join(f"{s}.{c}" for s in sorted(_SOBRESCRITAS_ABLACAO)
                          for c in sorted(_SOBRESCRITAS_ABLACAO[s]))  # fmt: skip
    if not isinstance(sobrescreve, Mapping) or not sobrescreve:
        raise ValueError(f"{nome}: `sobrescreve` deve ser um mapa com {permitido}.")
    cfg = copy.deepcopy(base)
    aplicados: set[tuple[str, str]] = set()
    for secao, campos in sobrescreve.items():
        chaves = _SOBRESCRITAS_ABLACAO.get(secao, set())
        if not isinstance(campos, Mapping) or not campos or not set(campos) <= chaves:
            raise ValueError(
                f"{nome}: o overlay não pode sobrescrever `{secao}` "
                f"{sorted(campos) if isinstance(campos, Mapping) else campos!r} (só {permitido})."
            )
        if secao not in cfg and secao in _SECOES_SO_DO_OVERLAY:
            cfg[secao] = copy.deepcopy(_SECOES_SO_DO_OVERLAY[secao])
        if not isinstance(cfg.get(secao), dict):
            raise ValueError(f"{nome}: a config do adaptador não tem a seção `{secao}`.")
        for campo, valor in campos.items():
            cfg[secao][campo] = valor
            aplicados.add((secao, campo))
    for secao, campo in _SOBRESCRITAS_OBRIGATORIAS:
        if (secao, campo) not in aplicados:
            raise ValueError(f"{nome}: a variante precisa de `{secao}.{campo}` próprio.")
        do_base, da_variante = str(base[secao][campo]), str(cfg[secao][campo])
        if do_base in da_variante or da_variante in do_base:
            raise ValueError(
                f"{nome}: `{secao}.{campo}` da variante ({da_variante!r}) e o da base "
                f"({do_base!r}): um contém o outro (ou são iguais), e o `importar` reconhece o "
                "adaptador pelo nome contido no `lora_path`."
            )
    validar_config(cfg)
    return cfg


# ── ambiente e segredos ─────────────────────────────────────────────────────────────────────────


class AmbienteIncompleto(ValueError):
    """Variáveis de ambiente ausentes. A mensagem lista só os NOMES, nunca valores."""


def resolver_ambiente(
    cfg: Mapping[str, Any], env: Mapping[str, str], *, exigir: bool
) -> dict[str, Any]:
    """Lê do `env` as variáveis que `cfg["ambiente"]` nomeia (o 05 nunca lê `.env`).

    `exigir=False` usa o placeholder `<NOME_DA_VARIAVEL>` no que faltar (pré-visualização) e marca
    `completo=False`. Chaves do resultado: nomes lógicos de `cfg["ambiente"]`, `completo` e
    `ausentes`. Variável listada em `cfg["ambiente_opcional"]` que falte vira `None` (a chave some
    do payload) e não conta como ausente.
    """
    nomes: Mapping[str, str] = cfg["ambiente"]
    opcionais = set(cfg.get("ambiente_opcional", ()))
    ausentes: list[str] = []
    mal_formadas: list[str] = []
    saida: dict[str, Any] = {}
    for logico in sorted(nomes):
        var = nomes[logico]
        valor = env.get(var)
        if (valor is None or valor == "") and logico in opcionais:
            saida[logico] = None
        elif valor is None or valor == "":
            ausentes.append(var)
            saida[logico] = f"<{var}>"
        elif valor != valor.strip():  # inclui U+00A0, já visto num .env (D8)
            mal_formadas.append(var)
            saida[logico] = f"<{var}>"
        else:
            saida[logico] = valor
    if mal_formadas:
        raise AmbienteIncompleto(
            f"Variáveis com espaço nas pontas (inclui U+00A0): {', '.join(sorted(mal_formadas))}."
        )
    if exigir and ausentes:
        raise AmbienteIncompleto(
            f"Variáveis de ambiente ausentes ou vazias: {', '.join(sorted(ausentes))}."
        )
    org_var = nomes["organizacao"]
    if org_var not in ausentes and not _SEGMENTO_SLUG.fullmatch(saida["organizacao"]):
        raise AmbienteIncompleto(f"A variável {org_var} deve ser um slug em minúsculas.")
    saida["completo"] = not ausentes
    saida["ausentes"] = sorted(ausentes)
    return saida


# ── payloads: helpers ───────────────────────────────────────────────────────────────────────────


def _hash_json(obj: Any) -> str:
    texto = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _exigir_revisao(cfg: Mapping[str, Any]) -> str:
    rev = cfg["modelo"]["revision"]
    if not (isinstance(rev, str) and _REVISAO_HF.fullmatch(rev)):
        raise ValueError(
            "modelo.revision deve ser o commit (40 hex) do Hub: sem ele a base muda entre o treino "
            "e a inferência (ADR-0021 item 1, CD-17)."
        )
    return rev


def _validar_manifesto(
    cfg: Mapping[str, Any], manifesto: Mapping[str, Any], chaves: Sequence[str]
) -> None:
    if manifesto.get("adaptador") != cfg["adaptador"]:
        raise ValueError(
            f"manifesto é do adaptador {manifesto.get('adaptador')!r}, "
            f"esperado {cfg['adaptador']!r}."
        )
    prefixos = {
        "dataset_sft_id": cfg["dados"]["dataset_sft_prefixo"],
        "dataset_validacao_id": cfg["dados"]["dataset_validacao_prefixo"],
        "dataset_teste_id": cfg["dados"]["dataset_teste_prefixo"],
        "dataset_tail_id": cfg["dados"]["dataset_tail_prefixo"],
    }
    for chave in chaves:
        valor = manifesto.get(chave)
        if not isinstance(valor, str) or not re.fullmatch(
            re.escape(prefixos[chave]) + r"-[0-9a-f]{8}", valor
        ):
            raise ValueError(f"manifesto.{chave} deve casar '{prefixos[chave]}-<8 hex>'.")
    sha = manifesto.get("template_sha256")
    if not (isinstance(sha, str) and _SHA256.fullmatch(sha)):
        raise ValueError("manifesto.template_sha256 deve ser um sha256 (64 hex).")


def _model_id(cfg: Mapping[str, Any], amb: Mapping[str, Any], *, smoke: bool) -> str:
    return f"{amb['organizacao']}/{cfg['saida']['model_id_sufixo']}" + ("-smoke" if smoke else "")


def _run_name(cfg: Mapping[str, Any], *, smoke: bool) -> str:
    return str(cfg["saida"]["run_name"]) + ("-smoke" if smoke else "")


def _bloco_storage(amb: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": "S3Storage",
        "credentials": {
            "bucket_name": amb["bucket"],
            "aws_region": amb["regiao"],
            "root_prefix": amb["root_prefix"],
        },
    }


def _bloco_monitor(
    cfg: Mapping[str, Any], *, experiment_name: str, run_name: str
) -> dict[str, Any]:
    """Sem monitor: um run de produção com ClearML falhou em `_verify_clearml_connection` (skill
    dharma-samsara-api, 2026-12-01). `observability_configuration.run_name` continua obrigatório
    (422 sem ele; vira o nome da task). Curvas: `trainer_state.json` do checkpoint."""
    return {
        "observability_configuration": {
            "experiment_name": experiment_name,
            "run_name": run_name,
            "tags": list(cfg["saida"]["tags"]),
        },
        "monitors": [],
        "ignore_monitor_errors": True,
        "destroy_on_first_error": False,
    }


def _bloco_hf_token(amb: Mapping[str, Any]) -> dict[str, Any]:
    """`hf_token` na raiz do payload, ou nada quando ele é opcional e não está no ambiente (o
    worker usa o próprio token; o smoke mostra se ele baixa o modelo gated)."""
    return {} if amb.get("hf_token") is None else {"hf_token": amb["hf_token"]}


def _info_spec(cfg: Mapping[str, Any], branch: str | None) -> dict[str, Any]:
    info: dict[str, Any] = {
        "compute": cfg["plataforma"]["tier"],
        "priority": cfg["plataforma"]["prioridade"],
    }
    if branch is not None:
        info["dharma_ai_branch"] = branch
    return info


# ── payload de treino ───────────────────────────────────────────────────────────────────────────


def montar_payload_treino(
    cfg: Mapping[str, Any],
    manifesto: Mapping[str, Any],
    amb: Mapping[str, Any],
    *,
    smoke: bool = False,
    retomar: bool = False,
) -> dict[str, Any]:
    """Payload de `POST /v1/train/` só a partir do YAML (pura: sem relógio nem I/O).

    Gabarito: apoio-dharma/referencia/03_treino.md §7. Não grava nada; o payload devolvido
    contém segredos e só deve ser gravado depois de `censurar`.
    """
    validar_config(cfg)
    cfg = copy.deepcopy(dict(cfg))
    revision = _exigir_revisao(cfg)
    _validar_manifesto(cfg, manifesto, ["dataset_sft_id"])
    treino = cfg["treino"]

    hp = dict(treino["hiperparametros"])
    hp["seed"] = treino["seed"]
    hp["data_seed"] = treino["data_seed"]
    ck = dict(treino["checkpoint"])
    if smoke:
        hp["max_steps"] = treino["smoke"]["max_steps"]
        hp["eval_steps"] = treino["smoke"]["eval_steps"]
        ck["save_interval"] = treino["smoke"]["save_interval"]

    model_id = _model_id(cfg, amb, smoke=smoke)
    run_name = _run_name(cfg, smoke=smoke)
    trainer: dict[str, Any] = {
        "trainer": "HFLanguage",
        "output_model_name": run_name,
        "output_path": "./models",
        # Como no payload verificado (skill dharma-samsara-api): a API prefixa com o usuário e o
        # modelo aparece em `GET /v1/models`; `revisions/checkpoint-N/trainer_state.json` fica ali.
        "blob_path_saved_model": f"models/{model_id}",
        "trainable_parameters": {
            "recipe": "peft",
            "peft_type": "Lora",
            "configuration": dict(treino["lora"]),
        },
        "assistant_only_loss_configuration": {"strategy": "prompt_completion", "strict": True},
        "count_dataset_tokens": True,
        "checkpoint_config": ck,
        "training_hyperparameters": hp,
    }
    if retomar:
        trainer["resume_config"] = {"from_model_id": model_id, "checkpoint": "latest"}

    metadata = {
        "tcc_config_sha256": _hash_json(cfg),
        "template_sha256": manifesto["template_sha256"],
        "adaptador": cfg["adaptador"],
        "seed": treino["seed"],
        "data_seed": treino["data_seed"],
        "dharma_ai_tag_esperada": cfg["plataforma"]["dharma_ai_tag_esperada"],
    }
    return {
        "asset_name": "trainer",
        "metadata": {k: v for k, v in metadata.items() if v is not None},
        "info_spec": _info_spec(cfg, cfg["plataforma"]["dharma_ai_branch"]),
        **_bloco_hf_token(amb),
        "model_configuration": {
            "model_type": "HFLanguageModel",
            "config": {
                "model_name": cfg["modelo"]["model_name"],
                "trust_remote_code": False,
                "torch_dtype": cfg["modelo"]["torch_dtype"],
                "revision": revision,
            },
        },
        "output_model_ref": {"model_id": model_id},
        "datasets_configuration": {
            "dataset_id": manifesto["dataset_sft_id"],
            "train_split": "train",
            "eval_split": "validation",
        },
        "storage_configuration": _bloco_storage(amb),
        "monitor_configuration": _bloco_monitor(
            cfg, experiment_name=cfg["saida"]["experiment_name"], run_name=run_name
        ),
        "trainer_configuration": trainer,
    }


# ── payload de inferência ───────────────────────────────────────────────────────────────────────


def montar_payload_inferencia(
    cfg: Mapping[str, Any],
    manifesto: Mapping[str, Any],
    amb: Mapping[str, Any],
    *,
    variante: str,
    conjunto: str,
    smoke: bool = False,
    rodada: int = 1,
) -> dict[str, Any]:
    """Payload de `POST /v1/inference-engine/`: uma spec por payload (o engine pula em silêncio
    uma spec repetida). `rodada` muda a pasta de saída (re-run na mesma chave é pulado, CD-23).

    O modo `logprob` é provisório até o PR de logprobs (D6) fixar a coluna de saída.
    """
    if variante not in ("lora", "zero_shot"):
        raise ValueError(f"variante deve ser 'lora' ou 'zero_shot' (veio {variante!r}).")
    if conjunto not in CONJUNTOS_INFERENCIA:
        raise ValueError(
            f"conjunto deve ser um de {sorted(CONJUNTOS_INFERENCIA)} (veio {conjunto!r})."
        )
    if not _eh_int(rodada) or rodada < 1:
        raise ValueError("rodada deve ser inteiro >= 1.")
    validar_config(cfg)
    cfg = copy.deepcopy(dict(cfg))
    revision = _exigir_revisao(cfg)
    chave_dataset, split_inferencia = CONJUNTOS_INFERENCIA[conjunto]
    _validar_manifesto(cfg, manifesto, [chave_dataset])
    inf = cfg["inferencia"]

    if inf["leitura_score"] == "logprob":
        branch = inf["dharma_ai_branch_logprobs"]
        if branch is None:
            raise ValueError(
                "inferencia.leitura_score='logprob' exige `dharma_ai_branch_logprobs` (PR D6)."
            )
        params: dict[str, Any] = {
            "temperature": 0,
            "max_tokens": 1,
            "logprobs": True,
            "top_logprobs": 20,
            "seed": inf["seed"],
        }
        num_samples = 1
    else:
        branch = cfg["plataforma"]["dharma_ai_branch"]
        if inf["allowed_token_ids"] is None:
            raise ValueError(
                "inferencia.allowed_token_ids não preenchido: conferir os ids de A e B no smoke."
            )
        _validar_token_ids(inf["allowed_token_ids"], "inferencia.allowed_token_ids")
        params = {
            "temperature": 1.0,
            "max_tokens": 1,
            "seed": inf["seed"],
            "allowed_token_ids": list(inf["allowed_token_ids"]),
        }
        num_samples = inf["k"]

    model_cfg: dict[str, Any] = {
        "model_name": cfg["modelo"]["model_name"],
        "dtype": cfg["modelo"]["torch_dtype"],
        "revision": revision,  # o manifesto do adaptador não guarda a revisão da base
        "max_model_len": inf["max_model_len"],
        "gpu_memory_utilization": inf["gpu_memory_utilization"],
    }
    spec: dict[str, Any] = {
        "dataset_id": manifesto[chave_dataset],
        "eval_split": split_inferencia,
        "model_configuration": model_cfg,
        "inference_params": params,
        "num_samples": num_samples,
    }
    if variante == "lora":
        # `enable_lora` como no payload verificado (o default do vLLM é false; só o caminho
        # `group_same_base_loras` o liga sozinho).
        model_cfg["enable_lora"] = True
        model_cfg["max_lora_rank"] = cfg["treino"]["lora"]["r"]
        spec["model_ref"] = {"model_id": _model_id(cfg, amb, smoke=smoke)}
    if smoke:
        spec["limit_dataset_rows"] = 10

    rotulo = f"{cfg['adaptador']}-{conjunto.replace('_', '-')}-{variante.replace('_', '-')}"
    rotulo += ("-smoke" if smoke else "") + f"-r{rodada}"
    hash8 = _hash_json(spec)[:8]
    run_name = f"{rotulo}-{hash8}"
    metadata = {
        "tcc_config_sha256": _hash_json(cfg),
        "template_sha256": manifesto["template_sha256"],
        "adaptador": cfg["adaptador"],
        "variante": variante,
        "conjunto": conjunto,
        "leitura_score": inf["leitura_score"],
        "k": num_samples,
        "seed": inf["seed"],
        "dharma_ai_tag_esperada": cfg["plataforma"]["dharma_ai_tag_esperada"],
    }
    return {
        "asset_name": "inference_engine",
        "metadata": {k: v for k, v in metadata.items() if v is not None},
        "info_spec": _info_spec(cfg, branch),
        **_bloco_hf_token(amb),
        "pipeline_configurations": {
            "folder_df_inferences": f"{PASTA_INFERENCIAS}/{run_name}",
            "file_name_df_inferences": "saida.parquet",
            "batch_size": inf["batch_size"],
            "warmup": {
                "number_of_warmup_samples": 0,
                "size_of_warmup_batch": 1,
                "warmup_answer_max_tokens": 1,
            },
        },
        "storage_configuration": _bloco_storage(amb),
        "defaults": {
            "use_dynamic_timeout": False,
            "timeout_seconds": 120,
            "inference_engine_max_attempts_per_inference": 4,
            "openai_client_max_retries": 0,
        },
        "monitor_configuration": _bloco_monitor(
            cfg, experiment_name=f"{cfg['saida']['experiment_name']}/inferencia", run_name=run_name
        ),
        "model_specifications": [spec],
    }


# ── censura e allowlist ─────────────────────────────────────────────────────────────────────────


def _chave_sensivel(chave: Any) -> bool:
    """Mesma regra do trainer (trainer.py:1224-1242): `token`/`hf_token` ou contém
    `access`, `secret` ou `key`."""
    c = str(chave).lower()
    return c in ("token", "hf_token") or any(p in c for p in ("access", "secret", "key"))


def censurar(payload: Any) -> Any:
    """Cópia do payload com todo valor de chave sensível trocado por `********`."""
    if isinstance(payload, Mapping):
        return {k: (CENSURA if _chave_sensivel(k) else censurar(v)) for k, v in payload.items()}
    if isinstance(payload, list | tuple):
        return [censurar(v) for v in payload]
    return copy.deepcopy(payload)


def _segredos_do_payload(payload: Any) -> list[str]:
    achados: list[str] = []
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            if _chave_sensivel(k):
                if isinstance(v, str) and v:
                    achados.append(v)
            else:
                achados.extend(_segredos_do_payload(v))
    elif isinstance(payload, list | tuple):
        for v in payload:
            achados.extend(_segredos_do_payload(v))
    return achados


def validar_chaves_payload(payload: Mapping[str, Any]) -> None:
    """Allowlist de chaves (a API rejeita ou ignora em silêncio o que sair do contrato, CD-11)."""
    asset = payload.get("asset_name")
    if asset == "trainer":
        permitidas = CHAVES_RAIZ_TREINO
    elif asset == "inference_engine":
        permitidas = CHAVES_RAIZ_INFERENCIA
    else:
        raise ValueError(f"asset_name {asset!r} fora de {{'trainer', 'inference_engine'}}.")
    extras = sorted(set(payload) - permitidas)
    if extras:
        raise ValueError(f"chave fora da allowlist na raiz do payload ({asset}): {extras}.")

    info = payload.get("info_spec")
    if not isinstance(info, Mapping) or "compute" not in info:
        raise ValueError("info_spec ausente ou sem `compute` (tier).")
    extras = sorted(set(info) - CHAVES_INFO_SPEC)
    if extras:
        raise ValueError(f"chave fora da allowlist em info_spec: {extras}.")

    monitor = payload.get("monitor_configuration")
    if not isinstance(monitor, Mapping):
        raise ValueError("monitor_configuration ausente (a API exige o `run_name` dele).")
    if monitor.get("monitors"):
        raise ValueError(
            "monitor no payload: a produção falha com ClearML (skill dharma-samsara-api, "
            "2026-12-01); use `monitors: []`."
        )
    obs = monitor.get("observability_configuration")
    if not isinstance(obs, Mapping) or not obs.get("run_name"):
        raise ValueError("observability_configuration.run_name ausente (a API devolve 422).")

    if asset == "trainer":
        tc = payload.get("trainer_configuration", {})
        extras = sorted(set(tc.get("trainable_parameters", {})) - _CHAVES_PARAMETROS_PEFT)
        if extras:
            raise ValueError(f"chave fora da allowlist em trainable_parameters: {extras}.")
        hp = tc.get("training_hyperparameters", {})
        sobrescritas = [c for c in CHAVES_SOBRESCRITAS_PELO_CHECKPOINT if c in hp]
        if sobrescritas:
            raise ValueError(f"{sobrescritas} em training_hyperparameters: use checkpoint_config.")
    else:
        for spec in payload.get("model_specifications", []):
            proibidas = [c for c in _CHAVES_SPEC_PROIBIDAS if c in spec]
            proibidas += [
                f"inference_params.{c}"
                for c in ("n", "questions")
                if c in spec.get("inference_params", {})
            ]
            if proibidas:
                raise ValueError(f"chave proibida em model_specifications[]: {proibidas}.")


# ── cliente Samsara, submissão e acompanhamento ─────────────────────────────────────────────────


class ErroPlataforma(RuntimeError):
    """Resposta inesperada da API (status, `detail`, JSON inválido).

    Nunca carrega a chave nem o payload.
    """

    def __init__(self, mensagem: str, status: int | None = None, detalhe: str | None = None):
        super().__init__(mensagem)
        self.status = status
        self.detalhe = detalhe


def transporte_urllib(timeout: float = 120.0) -> Transporte:
    """Transporte real (`urllib`, sem dependência nova). Não coberto por teste de unidade (rede)."""

    def enviar(
        metodo: str, url: str, cabecalhos: Mapping[str, str], corpo: bytes | None
    ) -> tuple[int, bytes]:
        if not url.startswith(("https://", "http://")):
            raise ValueError("URL deve começar com http:// ou https://.")
        req = urllib.request.Request(url, data=corpo, headers=dict(cabecalhos), method=metodo)  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()
        except urllib.error.URLError as exc:
            # Só o motivo: a exceção original pode carregar a URL com parâmetros.
            raise ErroPlataforma(
                f"falha de rede em {metodo}: {exc.reason} (o proxy da Samsara exige a VPN)."
            ) from None

    return enviar


def leitor_de_chave(env: Mapping[str, str]) -> Callable[[], str]:
    """Função que devolve a chave do proxy no momento da chamada: `SAMSARA_API_KEY`, se existir;
    senão o arquivo que o login no navegador grava (`$SAMSARA_PROXY_DIR/broker.key`, padrão
    `~/.dharma/samsara-proxy`). Lida a cada chamada porque o login a renova; nunca é impressa."""

    def ler() -> str:
        valor = env.get(VAR_CHAVE_SAMSARA)
        if valor:
            if valor != valor.strip():
                raise AmbienteIncompleto(
                    f"A variável {VAR_CHAVE_SAMSARA} tem espaço nas pontas (inclui U+00A0)."
                )
            return valor
        pasta = env.get(VAR_PASTA_LOGIN_SAMSARA) or str(Path.home() / ".dharma" / "samsara-proxy")
        arquivo = Path(pasta) / ARQUIVO_CHAVE_SAMSARA
        if not arquivo.is_file():
            raise AmbienteIncompleto(
                f"Sem login na Samsara: nem {VAR_CHAVE_SAMSARA} nem o arquivo de chave em "
                f"{VAR_PASTA_LOGIN_SAMSARA}. Com a VPN ligada, faça o login no navegador "
                "(browser_key.py login, skill dharma-samsara-api) e repita."
            )
        chave = arquivo.read_text(encoding="utf-8").strip()
        if not chave:
            raise AmbienteIncompleto("O arquivo de chave da Samsara está vazio: faça o login.")
        return chave

    return ler


class ClienteSamsara:
    """Cliente mínimo da API Samsara pelo proxy Keycloak, com transporte injetável.

    Cabeçalho `Authorization: Bearer <chave>:<grupo>` (o proxy injeta um token novo e age como o
    grupo). A chave não é guardada: `ler_chave()` a devolve a cada chamada. Num 401, relê a chave
    e repete UMA vez se ela mudou (outro terminal renovou o login); senão falha pedindo o login.
    Nunca abre navegador nem entra em laço. `repr` não expõe chave nem transporte. Classe simples
    (não `dataclass`): o teste carrega o módulo fora de `sys.modules`.
    """

    __slots__ = ("base_url", "grupo", "_ler_chave", "transporte", "_usadas")

    def __init__(
        self, base_url: str, grupo: str, ler_chave: Callable[[], str], transporte: Transporte
    ) -> None:
        base = base_url.rstrip("/")
        if not base.startswith(("https://", "http://")) or any(c.isspace() for c in base):
            raise ValueError("base_url inválida: use http(s):// sem espaços (inclui U+00A0).")
        if not isinstance(grupo, str) or not _GRUPO_SAMSARA.fullmatch(grupo):
            raise ValueError("grupo da Samsara inválido (ex.: segmentos separados por '/').")
        if not callable(ler_chave):
            raise ValueError("ler_chave deve ser uma função que devolve a chave do proxy.")
        self.base_url = base
        self.grupo = grupo
        self._ler_chave = ler_chave
        self.transporte = transporte
        self._usadas: list[str] = []

    def __repr__(self) -> str:
        return f"ClienteSamsara(base_url={self.base_url!r}, grupo={self.grupo!r})"

    def segredos(self) -> list[str]:
        """Chaves já usadas, nuas e compostas com o grupo (para censurar mensagens de erro)."""
        return [*self._usadas, *(f"{c}:{self.grupo}" for c in self._usadas)]

    def _chave(self) -> str:
        chave = self._ler_chave()
        if not isinstance(chave, str) or not chave or any(c.isspace() for c in chave):
            raise AmbienteIncompleto("chave da Samsara vazia ou com espaço: refaça o login.")
        if chave not in self._usadas:
            self._usadas.append(chave)
        return chave

    def _uma(self, metodo: str, url: str, chave: str, dados: bytes | None) -> tuple[int, bytes]:
        cabecalhos = {
            "Authorization": f"Bearer {chave}:{self.grupo}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        return self.transporte(metodo, url, cabecalhos, dados)

    def requisitar(
        self, metodo: str, rota: str, corpo: Mapping[str, Any] | None = None, params: str = ""
    ) -> tuple[int, Any]:
        url = self.base_url + rota + (f"?{params}" if params else "")
        dados = None if corpo is None else json.dumps(corpo).encode("utf-8")
        chave = self._chave()
        status, bruto = self._uma(metodo, url, chave, dados)
        if status == 401:
            nova = self._chave()
            if nova != chave:
                status, bruto = self._uma(metodo, url, nova, dados)
            if status == 401:
                raise ErroPlataforma(
                    f"{metodo} {rota} → HTTP 401: chave do proxy expirada ou inválida. Com a VPN "
                    "ligada, refaça o login no navegador (browser_key.py login) e repita o "
                    "comando; nada foi enviado com sucesso.",
                    401,
                )
        try:
            return status, json.loads(bruto.decode("utf-8")) if bruto else None
        except ValueError, UnicodeDecodeError:
            return status, None


def criar_cliente(
    amb: Mapping[str, Any],
    transporte: Transporte | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> ClienteSamsara:
    if not amb.get("completo"):
        raise AmbienteIncompleto(
            f"Variáveis de ambiente ausentes: {', '.join(amb.get('ausentes', []))}."
        )
    return ClienteSamsara(
        amb["samsara_base_url"],
        amb["samsara_grupo"],
        leitor_de_chave(os.environ if env is None else env),
        transporte or transporte_urllib(),
    )


def _resumir_detalhe(corpo: Any, segredos: Sequence[str], cliente: ClienteSamsara) -> str:
    """Resume o `detail` do erro: em lista (pydantic) só `loc` e `msg`, porque `input` ecoa o
    valor recebido (pode ser `hf_token`); depois troca segredos conhecidos e trunca."""
    detalhe = corpo.get("detail") if isinstance(corpo, Mapping) else None
    if isinstance(detalhe, list):
        partes = []
        for item in detalhe:
            if isinstance(item, Mapping):
                loc = ".".join(str(x) for x in item.get("loc", []))
                partes.append(f"{loc}: {item.get('msg', '')}".strip(": "))
            else:
                partes.append(str(item))
        texto = "; ".join(partes)
    elif detalhe is not None:
        texto = str(detalhe)
    else:
        texto = "sem detalhe na resposta"
    for segredo in sorted({*segredos, *cliente.segredos()}, key=len, reverse=True):
        if segredo:
            texto = texto.replace(segredo, CENSURA)
    return texto[:1000]


def submeter(
    cliente: ClienteSamsara,
    payload: Mapping[str, Any],
    *,
    rota: str = "/v1/train/",
    dry_run: bool = False,
) -> str | None:
    """`POST` do payload; devolve o task id (ou `None` no dry-run válido).

    Só treino e inferência (o Dataset Generator e o Model Evaluator ficam fora, D-5 e CD-24).
    Dry-run nas duas rotas devolve `{"dry_run": true, "valid": true}` (verificado em 2026-12-01
    pela skill dharma-samsara-api); por garantia, a resposta sem `dry_run: true` vira erro citando
    o id (a task pode ter sido enfileirada).
    """
    if rota not in ROTAS_SUBMISSAO:
        raise ValueError(f"rota {rota!r} fora de {sorted(ROTAS_SUBMISSAO)}.")
    asset = payload.get("asset_name")
    if asset is not None and asset != ROTAS_SUBMISSAO[rota]:
        raise ValueError(
            f"asset_name {asset!r} não casa com a rota {rota} ({ROTAS_SUBMISSAO[rota]})."
        )
    status, corpo = cliente.requisitar(
        "POST", rota, payload, params="dry_run=true" if dry_run else ""
    )
    if not 200 <= status < 300:
        detalhe = _resumir_detalhe(corpo, _segredos_do_payload(payload), cliente)
        raise ErroPlataforma(f"POST {rota} → HTTP {status}: {detalhe}", status, detalhe)
    if not isinstance(corpo, Mapping):
        raise ErroPlataforma(f"POST {rota} → HTTP {status}: resposta não é um objeto JSON.", status)
    id_task = corpo.get("task_id", corpo.get("id"))
    if dry_run:
        if corpo.get("dry_run") is not True:
            extra = (
                f" A resposta trouxe o id {id_task}: a task pode ter sido enfileirada."
                if id_task
                else ""
            )
            raise ErroPlataforma(
                f"POST {rota}?dry_run=true: a resposta não confirma dry_run.{extra}", status
            )
        if corpo.get("valid") is not True:
            detalhe = _resumir_detalhe(corpo, _segredos_do_payload(payload), cliente)
            raise ErroPlataforma(f"dry-run de {rota} inválido: {detalhe}", status, detalhe)
        return None
    if not isinstance(id_task, str | int) or isinstance(id_task, bool) or not str(id_task):
        raise ErroPlataforma(f"POST {rota} → HTTP {status}: resposta sem task_id.", status)
    return str(id_task)


def _validar_id_task(task_id: str) -> None:
    if not _ID_TASK.fullmatch(task_id):
        raise ValueError("task_id inválido (esperado letras, dígitos, '.', '_' ou '-').")


def acompanhar(
    cliente: ClienteSamsara,
    task_id: str,
    *,
    dormir: Callable[[float], Any] = time.sleep,
    intervalo: float = 10.0,
    max_espera: float = 86_400.0,
) -> dict[str, Any]:
    """Consulta `GET /v1/helpers/status/{id}` até um estado terminal e o devolve (inclusive os de
    falha: quem chama decide). `TimeoutError` quando a próxima espera passaria de `max_espera`."""
    _validar_id_task(task_id)
    decorrido = 0.0
    ultimo: str | None = None
    while True:
        status, corpo = cliente.requisitar("GET", f"/v1/helpers/status/{task_id}")
        if status != 200 or not isinstance(corpo, Mapping):
            detalhe = _resumir_detalhe(corpo, [], cliente)
            raise ErroPlataforma(f"GET status/{task_id} → HTTP {status}: {detalhe}", status)
        estado = str(corpo.get("status", "")).upper()
        if estado not in ESTADOS_EM_ANDAMENTO | ESTADOS_TERMINAIS:
            raise ErroPlataforma(f"estado desconhecido para a task {task_id}: {estado!r}.", status)
        if estado != ultimo:
            logger.info("task %s: %s", task_id, estado)
            ultimo = estado
        if estado in ESTADOS_TERMINAIS:
            return dict(corpo)
        if decorrido + intervalo > max_espera:
            raise TimeoutError(f"task {task_id} ainda em {estado} após {decorrido:.0f}s.")
        dormir(intervalo)
        decorrido += intervalo


# ── score por amostragem ────────────────────────────────────────────────────────────────────────


def pontuar_amostragem(
    saida: pd.DataFrame,
    ids_esperados: Sequence[str],
    *,
    k: int,
    fracao_minima: float,
    maximo_invalidas: float,
    letra_match: str = "A",
    letra_nao_match: str = "B",
) -> pd.DataFrame:
    """Score = fração de `A` entre as amostras válidas (ADR-0019, leitura por amostragem).

    Amostra válida: `error_message` vazio e `model_answer` exatamente uma das duas letras (sem
    `strip`: se o token decodificar com espaço, o import falha alto e o smoke resolve).
    `tem_predicao = n_validas >= ceil(fracao_minima * k)`; senão `score = NaN` (o harness só
    aceita NaN onde `tem_predicao` é falso). Id sem linha conta como K inválidas. Falha se
    houver id de fora, mais de K amostras, `sample_index` repetido ou fração global de
    inválidas acima de `maximo_invalidas`.
    """
    ids = [str(i) for i in ids_esperados]
    if not ids:
        raise ValueError("ids_esperados vazio.")
    if len(set(ids)) != len(ids):
        raise ValueError("ids_esperados com duplicata.")
    if not _eh_int(k) or k < 1:
        raise ValueError("k deve ser inteiro >= 1.")
    faltam = [c for c in ("id", "model_answer", "error_message") if c not in saida.columns]
    if faltam:
        raise ValueError(f"saída da inferência sem as colunas {faltam}.")
    df = saida.copy()
    df["id"] = df["id"].astype(str)
    if "sample_index" not in df.columns:
        if k != 1:
            raise ValueError("saída sem `sample_index` mas k > 1.")
        df["sample_index"] = 0
    fora = sorted(set(df["id"]) - set(ids))
    if fora:
        raise ValueError(f"ids fora do conjunto esperado (ex.: {fora[:5]}).")
    if df.duplicated(["id", "sample_index"]).any():
        raise ValueError("`sample_index` repetido para o mesmo id.")
    if (df.groupby("id").size() > k).any():
        raise ValueError(f"id com mais amostras que k={k}.")
    if ((df["sample_index"] < 0) | (df["sample_index"] >= k)).any():
        raise ValueError(f"`sample_index` fora de [0, k) com k={k}.")

    sem_erro = df["error_message"].isna() | (df["error_message"].astype(str).str.strip() == "")
    letras = [letra_match, letra_nao_match]
    valida = sem_erro & df["model_answer"].isin(letras)
    df["valida"] = valida
    df["eh_a"] = valida & (df["model_answer"] == letra_match)
    agg = df.groupby("id").agg(
        n_amostras=("id", "size"), n_validas=("valida", "sum"), n_a=("eh_a", "sum")
    )
    agg = agg.reindex(ids, fill_value=0).astype(int)

    invalidas = 1.0 - float(agg["n_validas"].sum()) / (k * len(ids))
    if invalidas > maximo_invalidas + 1e-12:
        raise ValueError(
            f"respostas inválidas: {invalidas:.1%} > limite {maximo_invalidas:.1%} "
            "(prompt, token ou template errados?)."
        )
    minimo = math.ceil(round(fracao_minima * k, 9))
    tem = (agg["n_validas"] >= minimo).to_numpy(dtype=bool)
    validas = agg["n_validas"].to_numpy(dtype=float)
    score = np.where(tem, agg["n_a"].to_numpy(dtype=float) / np.maximum(validas, 1.0), np.nan)
    saida_df = agg.copy()
    saida_df.insert(0, "id_par", agg.index.to_numpy())
    saida_df["score"] = score
    saida_df["tem_predicao"] = tem
    return saida_df.reset_index(drop=True)


# ── bloco 2: exportar, importar, limiar do modelo ───────────────────────────────────────────────
# Sem rede, sem credencial e sem a biblioteca `dharma-ai`. Reusa o harness e o 03/04 por
# importlib (leitura de funções), sem editá-los.

FATIA = "produto_produto"
METODO_POR_VARIANTE = {"lora": "cross_encoder_lora", "zero_shot": "llama_zero_shot"}
DIR_PLATAFORMA = DADOS_PROCESSADOS / "plataforma"
REGISTRO_AVALIACAO = CONFIGS / "congelamento_avaliacao.json"
RESULTADOS_PREDICOES = Path("resultados/predicoes")
DADOS_TAIL = Path("dados/brutos/tail")
BENCHMARK_TAIL = "pairs_to_label.csv"
N_TAIL_ESPERADO = 1200

COLUNAS_ALTA_PROIBIDAS = ("codg_item", "desc_ref", "match_score")  # ADR-0010/0011
COLUNAS_SFT_TREINO = ("id", "user", "assistant", "origem")
COLUNAS_SFT_VALIDACAO = ("id", "user", "assistant")
COLUNAS_SEM_ROTULO = ("id", "user")
SPLITS_POR_DATASET = {
    "sft": ("train", "validation"),
    "validacao": ("validation",),
    "teste": ("test",),
    "tail": ("test",),
}
CHAVE_MANIFESTO = {
    "sft": "dataset_sft_id",
    "validacao": "dataset_validacao_id",
    "teste": "dataset_teste_id",
    "tail": "dataset_tail_id",
}
PREFIXOS_NAO_ALTA = ("sint_", "tail_")
_SPLIT_NOME = re.compile(r"[a-z0-9][a-z0-9._-]*")
_ID_TAIL = re.compile(r"tail_\d{5}")

COLUNAS_LIMIAR = [
    "metodo", "n_pares", "n_match", "n_fora_da_blocagem", "n_match_fora_da_blocagem",
    "limiar_ponderado", "f1_ponderado", "precisao_ponderada", "recall_ponderado",
    "pr_auc_ponderada", "limiar_ic_baixo", "limiar_ic_alto", "pr_auc_ic_baixo", "pr_auc_ic_alto",
    "limiar_sem_pesos", "f1_sem_pesos", "hash_config", "n_sem_predicao", "n_scores_distintos",
    "maior_empate", "dataset_id", "sha256_saida",
]  # fmt: skip

_DESCRICOES_COLUNAS = {
    "id": "Identificador do par (id_par do TCC; texto, nunca número)",
    "user": "Par de descrições de produto no template de prompt versionado do TCC",
    "assistant": "Letra do rótulo: A (mesmo produto, na regra do adaptador) ou B (diferentes)",
    "origem": "Fonte do rótulo de treino (coluna `origem` do script 03)",
}
_DESCRICAO_DATASET = {
    "sft": (
        "Pares de produtos de supermercado (ALTA) e títulos de e-commerce (TAIL) para SFT do "
        "Cross-Encoder produto x produto: treino e validação, com rótulo em letra.",
        "Partições do script 03 do TCC (split por componente conexo antes de gerar pares); "
        "rótulos do autor (B2, validação) e regras documentadas (ADR-0015).",
    ),
    "validacao": (
        "Pares da validação produto x produto dentro da blocagem congelada, sem rótulo, só "
        "para pontuar na escolha do limiar.",
        "Subconjunto da validação do TCC (rótulo do autor, mantido localmente).",
    ),
    "teste": (
        "Teste produto x produto sem rótulo, só para pontuar.",
        "Teste anotado pelo autor; o gabarito não sobe à plataforma.",
    ),
    "tail": (
        "Benchmark externo da TAIL (títulos de e-commerce) sem rótulo, só para pontuar.",
        "Benchmark pairs_to_label.csv da TAIL; o gabarito não sobe à plataforma.",
    ),
}
_INSUMOS_DO_DATASET = {
    # `treino_sintetico` só entra no hash quando a fonte sintética é incluída (fica fora de `shas`).
    "sft": ("treino_pxp", "validacao_pxp", "treino_sintetico"),
    "validacao": ("validacao_pxp", "produtos_limpos", "blocagem_pxp"),
    "teste": ("teste_pxp",),
    "tail": ("pairs_to_label",),
}


class VazamentoDetectado(AssertionError):
    """Barreira crítica da exportação (ADR-0004/0010/0011/0015). `AssertionError` explícito: vale
    também com `python -O`."""


class ValidacaoDeInferencia(NamedTuple):
    """Pares da validação dentro da blocagem congelada (P2), com estrato, peso e rótulo."""

    pares: pd.DataFrame  # id_par, id_a, id_b, y_true, score_tfidf, estrato, peso, descricoes
    n_fora_da_blocagem: int
    n_match_fora_da_blocagem: int


_MODULOS: dict[str, ModuleType] = {}


def _script(nome: str) -> ModuleType:
    """Carrega outro script numerado uma vez (o 04 faz o mesmo), só para ler as funções dele."""
    if nome not in _MODULOS:
        spec = importlib.util.spec_from_file_location(nome, Path(__file__).resolve().parent / nome)
        assert spec is not None and spec.loader is not None
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _MODULOS[nome] = modulo
    return _MODULOS[nome]


def _harness() -> ModuleType:
    return _script("harness_avaliacao.py")


def _sha_bytes(caminho: Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def _gravar_texto_atomico(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        temporario.write_text(texto, encoding="utf-8")
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def _gravar_json_atomico(caminho: Path, obj: Any) -> None:
    _gravar_texto_atomico(
        caminho, json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


def _gravar_csv_atomico(caminho: Path, tabela: pd.DataFrame) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        tabela.to_csv(temporario, index=False)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


# ── leitura restrita das entradas ───────────────────────────────────────────────────────────────

_COLUNAS_PAR_SEM_ROTULO = ["id_par", "id_a", "id_b", "descricao_a", "descricao_b"]


def ler_teste_sem_rotulo(raiz: Path) -> pd.DataFrame:
    """Só `id_par`, ids e descrições do teste: o rótulo nunca é lido pelo script 05."""
    return pd.read_parquet(
        Path(raiz) / DADOS_PROCESSADOS / "teste_pxp.parquet", columns=_COLUNAS_PAR_SEM_ROTULO
    )


def ler_benchmark_tail(diretorio: Path) -> pd.DataFrame:
    """Títulos da TAIL (`id_par = tail_NNNNN` pela linha, como o 04) conferidos pelo MANIFEST.

    Só `title_a` e `title_b` (com `strip`) são lidos; o rótulo do benchmark não.
    """
    diretorio = Path(diretorio)
    manifest = diretorio / "MANIFEST.sha256"
    if not manifest.is_file():
        raise FileNotFoundError(f"{manifest} não existe: sem o MANIFEST não há conferência.")
    esperados: dict[str, str] = {}
    for linha in manifest.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            soma, nome = linha.split(maxsplit=1)
            esperados[nome.strip().lstrip("*")] = soma
    caminho = diretorio / BENCHMARK_TAIL
    if not caminho.is_file():
        raise FileNotFoundError(f"{caminho} não existe.")
    if esperados.get(BENCHMARK_TAIL) != _sha_bytes(caminho):
        raise ValueError(f"SHA-256 de {BENCHMARK_TAIL} difere do MANIFEST.sha256 (ou ausente).")
    bruto = pd.read_csv(
        caminho,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        usecols=["title_a", "title_b"],
    )
    return pd.DataFrame(
        {
            "id_par": [f"tail_{i:05d}" for i in range(len(bruto))],
            "descricao_a": bruto["title_a"].str.strip().to_numpy(),
            "descricao_b": bruto["title_b"].str.strip().to_numpy(),
        }
    )


def validacao_na_blocagem(raiz: Path) -> ValidacaoDeInferencia:
    """Os pares da validação dentro da blocagem congelada, recalculados com as funções do 03 e do
    04 (a primeira metade de `executar_validacao`), sem ler resultado nenhum.

    Se `produto_produto_validacao_tfidf.parquet` existir, os ids precisam ser os mesmos.
    """
    raiz = Path(raiz)
    construcao = _script("03_construcao_dataset.py")
    b04 = _script("04_baselines.py")
    cfg_b = construcao.carregar_config_pxp(raiz / CONFIGS / "blocagem_pxp.yaml")
    faixas, minimo = cfg_b["faixas"], cfg_b["score_minimo_digito_divergente"]
    if cfg_b["metodo"] is None or cfg_b["k"] is None or faixas is None or minimo is None:
        raise ValueError("config da blocagem p×p sem método, k, faixas ou mínimo congelados.")
    proc = raiz / DADOS_PROCESSADOS
    universo = construcao.deduplicar_por_texto_e_loja(
        pd.read_parquet(proc / "produtos_limpos.parquet")
    )
    validacao = pd.read_parquet(proc / "validacao_pxp.parquet")
    ranking = construcao.ranquear_entre_lojas(universo, cfg_b["metodo"], cfg_b["k"])
    candidatos = construcao.pares_unicos_do_ranking(ranking)
    v = b04.montar_validacao_ponderada(validacao, candidatos, universo, faixas, minimo)
    pares = v.pares.merge(
        validacao[["id_par", "descricao_a", "descricao_b"]], on="id_par", validate="one_to_one"
    )
    referencia = raiz / RESULTADOS_PREDICOES / f"{FATIA}_validacao_tfidf.parquet"
    if referencia.is_file():
        ids_ref = set(pd.read_parquet(referencia, columns=["id_par"])["id_par"])
        if ids_ref != set(pares["id_par"]):
            raise ValueError(
                "ids da validação recalculados diferem das predições do 04 "
                f"({len(set(pares['id_par']) ^ ids_ref)} em desacordo)."
            )
    return ValidacaoDeInferencia(pares, int(v.n_fora_da_blocagem), int(v.n_match_fora_da_blocagem))


def _validacao_de_inferencia(
    raiz: Path, fn: Callable[[Path], ValidacaoDeInferencia] | None
) -> ValidacaoDeInferencia:
    return (fn or validacao_na_blocagem)(Path(raiz))


# ── verificação de vazamento ────────────────────────────────────────────────────────────────────


def _exigir_ids_texto(serie: pd.Series, onde: str) -> None:
    if not all(isinstance(x, str) for x in serie):
        raise VazamentoDetectado(f"{onde}: ids devem ser texto (inteiro perde zero à esquerda).")
    if (serie == "").any():
        raise VazamentoDetectado(f"{onde}: id vazio.")
    if serie.duplicated().any():
        raise VazamentoDetectado(f"{onde}: id duplicado.")


def _exemplos(conjunto: set[str], n: int = 3) -> list[str]:
    return sorted(conjunto)[:n]


def _norm_caixa_espaco(texto: str) -> str:
    return " ".join(texto.split()).lower()


def _textos_dos_lados(df: pd.DataFrame, norm: Callable[[str], str]) -> set[str]:
    return {norm(str(t)) for t in pd.concat([df["descricao_a"], df["descricao_b"]])}


def verificar_vazamento(
    treino: pd.DataFrame,
    validacao: pd.DataFrame,
    teste: pd.DataFrame,
    componentes: pd.DataFrame,
    titulos_benchmark: Sequence[str] = (),
    normalizar_titulo: Callable[[str], str] | None = None,
) -> None:
    """Asserts de vazamento sobre as partições antes de qualquer exportação (`VazamentoDetectado`).

    Colunas da ALTA proibidas; `id_par` texto e disjunto entre partições; rótulo só
    `match`/`nao_match`; produtos da ALTA disjuntos e cada um na sua partição de
    `componentes_pxp`; `sint_`/`tail_` só no treino; nenhuma descrição da validação ou do teste
    (caixa e espaços) no treino; nenhum título do benchmark da TAIL (já normalizado por
    `titulos_benchmark`) no treino.
    """
    por_nome = {"treino": treino, "validacao": validacao, "teste": teste}
    for nome, df in por_nome.items():
        proibidas = [c for c in COLUNAS_ALTA_PROIBIDAS if c in df.columns]
        if proibidas:
            raise VazamentoDetectado(f"{nome}: colunas proibidas {proibidas} (ADR-0010/0011).")
        _exigir_ids_texto(df["id_par"], f"{nome}.id_par")
    for nome in ("treino", "validacao"):
        invalidos = sorted(set(por_nome[nome]["rotulo"]) - {"match", "nao_match"})
        if invalidos:
            raise VazamentoDetectado(
                f"{nome}: rótulo fora de match/nao_match: {invalidos} (`incerto` fica fora)."
            )

    nomes = list(por_nome)
    ids_par = {n: set(df["id_par"]) for n, df in por_nome.items()}
    for i, a in enumerate(nomes):
        for b in nomes[i + 1 :]:
            comuns = ids_par[a] & ids_par[b]
            if comuns:
                raise VazamentoDetectado(
                    f"id_par em {a} e {b}: {len(comuns)} (ex.: {_exemplos(comuns)})."
                )

    def lados(df: pd.DataFrame) -> set[str]:
        return {str(x) for x in pd.concat([df["id_a"], df["id_b"]])}

    produtos = {n: lados(df) for n, df in por_nome.items()}
    for nome in ("validacao", "teste"):
        sinteticos = {p for p in produtos[nome] if p.startswith(PREFIXOS_NAO_ALTA)}
        if sinteticos:
            raise VazamentoDetectado(
                f"{nome} com produto sintético ou da TAIL: {_exemplos(sinteticos)}."
            )
    alta = {
        "treino": {p for p in produtos["treino"] if not p.startswith(PREFIXOS_NAO_ALTA)},
        "validacao": produtos["validacao"],
        "teste": produtos["teste"],
    }
    for i, a in enumerate(nomes):
        for b in nomes[i + 1 :]:
            comuns = alta[a] & alta[b]
            if comuns:
                raise VazamentoDetectado(
                    f"produto da ALTA em {a} e {b}: {len(comuns)} (ex.: {_exemplos(comuns)})."
                )
    particao = componentes.set_index("id_produto")["particao"]
    for nome, conjunto in alta.items():
        fora = conjunto - set(particao.index)
        if fora:
            raise VazamentoDetectado(f"{nome}: produto fora de componentes_pxp: {_exemplos(fora)}.")
        erradas = particao.reindex(sorted(conjunto)) != nome
        if bool(erradas.any()):
            raise VazamentoDetectado(
                f"{nome}: produto em outra partição de componentes_pxp "
                f"({int(erradas.sum())}, ex.: {_exemplos(set(erradas[erradas].index))})."
            )

    textos_treino = _textos_dos_lados(treino, _norm_caixa_espaco)
    for nome in ("validacao", "teste"):
        comuns = _textos_dos_lados(por_nome[nome], _norm_caixa_espaco) & textos_treino
        if comuns:
            raise VazamentoDetectado(
                f"{len(comuns)} descrição(ões) da {nome} também aparecem no treino "
                "(texto repetido entre partições)."
            )
    if len(titulos_benchmark):
        norm = normalizar_titulo or _script("03_construcao_dataset.py").normalizar_titulo_tail
        proibidos = set(titulos_benchmark)
        no_treino = _textos_dos_lados(treino, norm) & proibidos
        if no_treino:
            raise VazamentoDetectado(
                f"{len(no_treino)} título(s) do benchmark da TAIL aparecem no treino (ADR-0013)."
            )


# ── montagem dos datasets no formato da plataforma ──────────────────────────────────────────────


def _prompts(template: Mapping[str, Any], df: pd.DataFrame) -> list[str]:
    return [formatar_par(template, a, b) for a, b in zip(df["descricao_a"], df["descricao_b"])]


def _tabela_sft(template: Mapping[str, Any], df: pd.DataFrame, *, com_origem: bool) -> pd.DataFrame:
    ordenado = df.sort_values("id_par").reset_index(drop=True)
    colunas: dict[str, Any] = {
        "id": ordenado["id_par"].astype(str).to_numpy(dtype=object),
        "user": _prompts(template, ordenado),
        "assistant": [rotulo_para_letra(template, r) for r in ordenado["rotulo"]],
    }
    if com_origem:
        colunas["origem"] = ordenado["origem"].astype(str).to_numpy(dtype=object)
    return pd.DataFrame(colunas)


def _tabela_sem_rotulo(template: Mapping[str, Any], df: pd.DataFrame) -> pd.DataFrame:
    ordenado = df.sort_values("id_par").reset_index(drop=True)
    return pd.DataFrame(
        {
            "id": ordenado["id_par"].astype(str).to_numpy(dtype=object),
            "user": _prompts(template, ordenado),
        }
    )


def id_do_dataset(prefixo: str, splits: Mapping[str, pd.DataFrame], metadata: Any) -> str:
    """`prefixo` + "-" + 8 hex do hash do conteúdo (splits e metadados): determinístico, e cada
    mudança nos dados gera id novo (a plataforma sobrescreve sem versão, ADR-0021 item 6)."""
    h = _harness()
    conteudo = {
        "prefixo": prefixo,
        "splits": {nome: h.hash_dataframe(df) for nome, df in sorted(splits.items())},
        "metadata": metadata,
    }
    return f"{prefixo}-{_hash_json(conteudo)[:8]}"


def _metadata(
    chave: str,
    cfg: Mapping[str, Any],
    template: Mapping[str, Any],
    colunas: Sequence[str],
    shas: Mapping[str, str],
    seed_particao: int,
) -> dict[str, Any]:
    descricao, coletado = _DESCRICAO_DATASET[chave]
    extra = {
        "adaptador": str(cfg["adaptador"]),
        "template_sha256": str(template["sha256"]),
        "ordem": "id_par crescente",
        "seed_particao": str(seed_particao),
    }
    extra.update({f"sha256_{n}": shas[n] for n in _INSUMOS_DO_DATASET[chave] if n in shas})
    return {
        "dataset_kind": "instruction",
        "description": descricao,
        "collected_how": coletado,
        "column_descriptions": {c: _DESCRICOES_COLUNAS[c] for c in colunas},
        "assistant_required": chave == "sft",
        "extra_metadata": extra,
    }


def verificar_datasets(
    datasets: Mapping[str, Mapping[str, Any]],
    template: Mapping[str, Any],
    *,
    n_tail_esperado: int = N_TAIL_ESPERADO,
    n_validacao_esperado: int | None = None,
) -> None:
    """Asserts sobre o que vai sair (`VazamentoDetectado`): colunas exatas, splits explícitos,
    ids texto e disjuntos, nenhum rótulo fora do SFT e domínio das letras."""
    letras = set(template["rotulos"].values())
    ids: dict[str, set[str]] = {}
    for chave, d in datasets.items():
        splits: Mapping[str, pd.DataFrame] = d["splits"]
        if tuple(sorted(splits)) != tuple(sorted(SPLITS_POR_DATASET[chave])):
            raise VazamentoDetectado(
                f"{chave}: splits {sorted(splits)} (esperado {list(SPLITS_POR_DATASET[chave])})."
            )
        for nome, df in splits.items():
            if not _SPLIT_NOME.fullmatch(nome):
                raise VazamentoDetectado(f"{chave}: nome de split inválido {nome!r}.")
            esperadas: Sequence[str]
            if chave == "sft":
                esperadas = COLUNAS_SFT_TREINO if nome == "train" else COLUNAS_SFT_VALIDACAO
            else:
                esperadas = COLUNAS_SEM_ROTULO
            if list(df.columns) != list(esperadas):
                raise VazamentoDetectado(
                    f"{chave}/{nome}: colunas {list(df.columns)} (esperado {list(esperadas)})."
                )
            _exigir_ids_texto(df["id"], f"{chave}/{nome}.id")
            if (df["user"].str.strip() == "").any():
                raise VazamentoDetectado(f"{chave}/{nome}: prompt vazio.")
            if "assistant" in df.columns and not set(df["assistant"]) <= letras:
                raise VazamentoDetectado(
                    f"{chave}/{nome}: assistant fora de {sorted(letras)} (`incerto` fica fora)."
                )
            ids[f"{chave}/{nome}"] = set(df["id"])
    independentes = ["sft/train", "sft/validation", "teste/test", "tail/test"]
    for i, a in enumerate(independentes):
        for b in independentes[i + 1 :]:
            comuns = ids[a] & ids[b]
            if comuns:
                raise VazamentoDetectado(f"id em {a} e {b}: {len(comuns)} ({_exemplos(comuns)}).")
    nao_val = ids["validacao/validation"] - ids["sft/validation"]
    if nao_val:
        raise VazamentoDetectado(
            "validação de inferência com id fora do split validation do SFT "
            f"({len(nao_val)}, ex.: {_exemplos(nao_val)})."
        )
    if (
        n_validacao_esperado is not None
        and len(ids["validacao/validation"]) != n_validacao_esperado
    ):
        raise VazamentoDetectado(
            f"validação de inferência com {len(ids['validacao/validation'])} ids; "
            f"esperado {n_validacao_esperado}."
        )
    tail_ids = ids["tail/test"]
    if len(tail_ids) != n_tail_esperado or any(not _ID_TAIL.fullmatch(i) for i in tail_ids):
        raise VazamentoDetectado(f"TAIL com {len(tail_ids)} ids (esperado {n_tail_esperado}).")


def montar_datasets(
    cfg: Mapping[str, Any],
    template: Mapping[str, Any],
    treino: pd.DataFrame,
    validacao: pd.DataFrame,
    teste: pd.DataFrame,
    tail: pd.DataFrame,
    validacao_inferencia: pd.DataFrame,
    shas: Mapping[str, str],
    *,
    seed_particao: int,
    n_tail_esperado: int = N_TAIL_ESPERADO,
    n_validacao_esperado: int | None = None,
) -> dict[str, dict[str, Any]]:
    """DataFrames das partições -> os quatro datasets (`sft`, `validacao`, `teste`, `tail`) com
    splits, metadados e id. Pura (sem disco); roda `verificar_datasets` antes de devolver.

    `teste`, `tail` e `validacao_inferencia` só precisam de `id_par`, `descricao_a`, `descricao_b`:
    o rótulo nunca chega a eles (nem é lido).
    """
    splits_por_chave: dict[str, dict[str, pd.DataFrame]] = {
        "sft": {
            "train": _tabela_sft(template, treino, com_origem=True),
            "validation": _tabela_sft(template, validacao, com_origem=False),
        },
        "validacao": {"validation": _tabela_sem_rotulo(template, validacao_inferencia)},
        "teste": {"test": _tabela_sem_rotulo(template, teste)},
        "tail": {"test": _tabela_sem_rotulo(template, tail)},
    }
    datasets: dict[str, dict[str, Any]] = {}
    for chave, splits in splits_por_chave.items():
        colunas = list(COLUNAS_SFT_TREINO if chave == "sft" else COLUNAS_SEM_ROTULO)
        prefixo = cfg["dados"][f"dataset_{chave if chave != 'sft' else 'sft'}_prefixo"]
        metadata = _metadata(chave, cfg, template, colunas, shas, seed_particao)
        datasets[chave] = {
            "prefixo": prefixo,
            "splits": splits,
            "metadata": metadata,
            "id": id_do_dataset(prefixo, splits, metadata),
        }
    verificar_datasets(
        datasets,
        template,
        n_tail_esperado=n_tail_esperado,
        n_validacao_esperado=n_validacao_esperado,
    )
    return datasets


def _pasta_do_dataset(dataset_id: str) -> str:
    return dataset_id.replace("/", "__")


def montar_manifesto(
    adaptador: str,
    template: Mapping[str, Any],
    datasets: Mapping[str, Mapping[str, Any]],
    validacao_inferencia: pd.DataFrame,
    insumos: Mapping[str, str],
    contagens: Mapping[str, Any],
) -> dict[str, Any]:
    """Manifesto que o Bloco 1 consome (`adaptador`, `dataset_*_id`, `template_sha256`) mais as
    contagens e shas para conferir a exportação."""
    h = _harness()
    manifesto: dict[str, Any] = {
        "versao": 1,
        "adaptador": adaptador,
        "template_sha256": template["sha256"],
    }
    detalhes: dict[str, Any] = {}
    for chave, d in datasets.items():
        manifesto[CHAVE_MANIFESTO[chave]] = d["id"]
        detalhes[d["id"]] = {
            "diretorio": (DIR_PLATAFORMA / _pasta_do_dataset(d["id"])).as_posix(),
            "splits": {
                nome: {"linhas": len(df), "sha256": h.hash_dataframe(df)}
                for nome, df in sorted(d["splits"].items())
            },
            "colunas": {nome: list(df.columns) for nome, df in sorted(d["splits"].items())},
            "metadata_sha256": _hash_json(d["metadata"]),
        }
    ids = sorted(validacao_inferencia["id_par"])
    manifesto["datasets"] = detalhes
    manifesto["ids_validacao"] = {
        "n": len(ids),
        "sha256": hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest(),
    }
    manifesto["insumos"] = dict(insumos)
    manifesto["contagens"] = dict(contagens)
    return manifesto


def _conteudo_do_metadata(d: Mapping[str, Any]) -> str:
    return (
        json.dumps({"dataset_id": d["id"], **d["metadata"]}, indent=2, sort_keys=True,
                   ensure_ascii=False) + "\n"
    )  # fmt: skip


def _conferir_dataset_existente(final: Path, d: Mapping[str, Any]) -> None:
    """Mesmo id = mesmo conteúdo. Se o disco difere do esperado, o id deixou de ser imutável."""
    h = _harness()
    pasta_splits = final / "splits"
    existentes = (
        sorted(p.stem for p in pasta_splits.glob("*.parquet")) if pasta_splits.exists() else []
    )
    if existentes != sorted(d["splits"]):
        raise FileExistsError(f"{final} existe com splits diferentes: {existentes}.")
    for nome, df in d["splits"].items():
        if h.hash_dataframe(pd.read_parquet(pasta_splits / f"{nome}.parquet")) != h.hash_dataframe(
            df
        ):
            raise FileExistsError(f"{final}/{nome} existe com conteúdo diferente (id é imutável).")
    meta = final / "metadata_tcc.json"
    if not meta.is_file() or meta.read_text(encoding="utf-8") != _conteudo_do_metadata(d):
        raise FileExistsError(f"{meta} existe com conteúdo diferente (id é imutável).")


def gravar_datasets(raiz: Path, datasets: Mapping[str, Mapping[str, Any]]) -> None:
    """Grava cada dataset em `dados/processados/plataforma/<id>/splits/<split>.parquet` mais
    `metadata_tcc.json`. Tudo vai antes para uma pasta de preparo; só depois cada pasta final
    entra por `os.replace`. Falha no preparo não deixa nada. Dataset já existente e idêntico é
    mantido; divergente aborta (`FileExistsError`)."""
    base = Path(raiz) / DIR_PLATAFORMA
    base.mkdir(parents=True, exist_ok=True)
    preparo = base / f".preparo-{os.getpid()}"
    shutil.rmtree(preparo, ignore_errors=True)
    try:
        for d in datasets.values():
            pasta = preparo / _pasta_do_dataset(d["id"])
            (pasta / "splits").mkdir(parents=True)
            for nome, df in d["splits"].items():
                df.to_parquet(pasta / "splits" / f"{nome}.parquet", index=False)
            (pasta / "metadata_tcc.json").write_text(_conteudo_do_metadata(d), encoding="utf-8")
        for d in datasets.values():
            final = base / _pasta_do_dataset(d["id"])
            if final.exists():
                _conferir_dataset_existente(final, d)
                continue
            os.replace(preparo / _pasta_do_dataset(d["id"]), final)
    finally:
        shutil.rmtree(preparo, ignore_errors=True)


PREFIXO_TAIL = "tail_"


def excluir_fonte_tail(treino: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Remove do treino as linhas de origem `tail_*` (ablação `sem_tail`). Confere por origem E por
    id (`id_a`/`id_b` com prefixo `tail_`): se divergirem, ou se não houver nenhuma linha `tail_*`,
    aborta. Devolve o treino sem a TAIL e `{"n_excluidas", "por_origem"}` para o manifesto."""
    origem = treino["origem"].astype(str).str.startswith(PREFIXO_TAIL)
    por_id = treino["id_a"].astype(str).str.startswith(PREFIXO_TAIL) | (
        treino["id_b"].astype(str).str.startswith(PREFIXO_TAIL)
    )
    if not bool((origem == por_id).all()):
        raise ValueError("fonte_tail: origem `tail_*` e ids `tail_` do treino divergem.")
    if not bool(origem.any()):
        raise ValueError("fonte_tail.incluir=false, mas o treino não tem linhas `tail_*`.")
    removidas = treino.loc[origem, "origem"].value_counts()
    resumo = {
        "n_excluidas": int(origem.sum()),
        "por_origem": {str(k): int(v) for k, v in sorted(removidas.items())},
    }
    return treino.loc[~origem].reset_index(drop=True), resumo


ORIGEM_SINTETICA = "sintetico_gerador"
PREFIXO_ID_SINTETICO = "sint_ger_"
FRACAO_MATCH_MAXIMA_COM_SINTETICO = 0.55  # plano §8: a fração de `match` do treino fica <= ~0,51
LIMIAR_QUASE_DUPLICATA_SINTETICO = 0.9  # o mesmo critério do ADR-0022 item 5
COLUNAS_TREINO_SINTETICO = (
    "id_par", "id_a", "descricao_a", "und_val_a", "und_med_a", "id_b", "descricao_b",
    "und_val_b", "und_med_b", "tipo_par", "origem", "rotulo",
)  # fmt: skip


def ler_treino_sintetico(caminho: Path, treino: pd.DataFrame, teto: int) -> pd.DataFrame:
    """Lê e valida `treino_sintetico_pxp.parquet` (só positivos de treino, ADR-0022): colunas do
    contrato, `origem = sintetico_gerador`, `rotulo = match`, `id_par` com prefixo `sint_ger_`,
    único e disjunto do treino, volume <= `teto` e fração de `match` do treino somado <= 0,55."""
    sint = pd.read_parquet(caminho)
    if list(sint.columns) != list(COLUNAS_TREINO_SINTETICO):
        raise ValueError(
            f"treino sintético: colunas {list(sint.columns)} diferem do contrato "
            f"{list(COLUNAS_TREINO_SINTETICO)}."
        )
    if set(sint["origem"]) != {ORIGEM_SINTETICA}:
        raise ValueError(f"treino sintético: origem deve ser só {ORIGEM_SINTETICA!r}.")
    if set(sint["rotulo"]) != {"match"}:
        raise ValueError(
            "treino sintético: rotulo deve ser só 'match' (o gerador não faz negativos)."
        )
    ids = sint["id_par"].astype(str)
    if not ids.str.startswith(PREFIXO_ID_SINTETICO).all():
        raise ValueError(
            f"treino sintético: todo id_par deve começar com {PREFIXO_ID_SINTETICO!r}."
        )
    if not ids.is_unique or set(ids) & set(treino["id_par"].astype(str)):
        raise ValueError("treino sintético: id_par repetido ou já presente no treino.")
    if len(sint) > int(teto):
        raise ValueError(f"treino sintético: {len(sint)} pares acima do teto de {teto}.")
    n_match = int((treino["rotulo"] == "match").sum()) + len(sint)
    fracao = n_match / (len(treino) + len(sint))
    if fracao > FRACAO_MATCH_MAXIMA_COM_SINTETICO + 1e-9:
        raise ValueError(f"treino com sintético: fração de match {fracao:.3f} acima de 0,55.")
    return sint.reset_index(drop=True)


def verificar_sintetico_sem_quase_duplicata(
    sintetico: pd.DataFrame,
    validacao: pd.DataFrame,
    teste: pd.DataFrame,
    tail: pd.DataFrame,
    limiar: float = LIMIAR_QUASE_DUPLICATA_SINTETICO,
) -> None:
    """`VazamentoDetectado` se algum texto do sintético é igual (normalizado) ou tem cosseno
    TF-IDF >= `limiar` com um texto da validação, do teste ou da TAIL. Usa SÓ as colunas de texto
    (`descricao_a`, `descricao_b`): nenhum rótulo é lido (ADR-0004 e ADR-0013)."""
    partes = []
    for nome, df in (("validacao", validacao), ("teste", teste), ("tail", tail)):
        for coluna in ("descricao_a", "descricao_b"):
            partes.append(pd.DataFrame({"texto": df[coluna].astype(str), "fonte": nome}))
    proibidos = pd.concat(partes, ignore_index=True)
    textos = [str(x) for c in ("descricao_a", "descricao_b") for x in sintetico[c]]
    achados = _script("teste_fluxo_generator.py").checar_vazamento(textos, proibidos, limiar)
    if len(achados):
        fontes = sorted(set(achados["fonte"])) if "fonte" in achados else []
        raise VazamentoDetectado(
            f"treino sintético com {len(achados)} quase-duplicata(s) (igual ou cosseno >= "
            f"{limiar}) de textos de {fontes} (ADR-0022 item 5)."
        )


def _pasta_treino(raiz: Path, ablacao: str | None) -> Path:
    """`resultados/treino/` do modelo principal ou `resultados/treino/ablacao_<v>/` (06)."""
    _validar_ablacao(ablacao)
    pasta = Path(raiz) / RESULTADOS_TREINO
    return pasta if ablacao is None else pasta / f"ablacao_{ablacao}"


def _pasta_predicoes(raiz: Path, ablacao: str | None) -> Path:
    """`resultados/predicoes/` ou `resultados/predicoes/ablacao_<v>/` (06 `_carregar_ablacao`)."""
    _validar_ablacao(ablacao)
    pasta = Path(raiz) / RESULTADOS_PREDICOES
    return pasta if ablacao is None else pasta / f"ablacao_{ablacao}"


def _caminho_manifesto(raiz: Path, adaptador: str, ablacao: str | None = None) -> Path:
    return _pasta_treino(raiz, ablacao) / f"manifesto_exportacao_{adaptador}.json"


def _metodo_da_variante(variante: str, ablacao: str | None) -> str:
    """Método do harness; a ablação só existe para o fine-tuned (o zero-shot não treina)."""
    if variante not in METODO_POR_VARIANTE:
        raise ValueError(f"variante deve ser uma de {sorted(METODO_POR_VARIANTE)}.")
    _validar_ablacao(ablacao)
    if ablacao is not None and variante != "lora":
        raise ValueError("a ablação só existe para o fine-tuned (`--variante lora`).")
    return METODO_POR_VARIANTE[variante]


def exportar(
    adaptador: str,
    *,
    raiz: Path = Path("."),
    ablacao: str | None = None,
    validacao_na_blocagem_fn: Callable[[Path], ValidacaoDeInferencia] | None = None,
    n_tail_esperado: int = N_TAIL_ESPERADO,
) -> dict[str, Any]:
    """Partições do 03 -> datasets `instruction` da plataforma (parquet local), com allowlist,
    asserts de vazamento, ids pelo hash do conteúdo e manifesto. Sem rede nem credencial.

    Antes de tudo confere o congelamento da avaliação (validação, teste e TAIL exportados são os
    congelados). O rótulo do teste e o da TAIL nunca são lidos. Com `ablacao`, usa a config da
    variante e grava o manifesto em `resultados/treino/ablacao_<v>/`: o manifesto do modelo
    principal não muda.
    """
    if adaptador != "pxp":
        raise NotImplementedError("exportar: só o adaptador pxp (o pxd depende do D-5).")
    raiz = Path(raiz)
    h = _harness()
    h.verificar_congelamento(raiz / REGISTRO_AVALIACAO, raiz)
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    template = carregar_template(raiz / cfg["template"])
    proc = raiz / DADOS_PROCESSADOS

    treino = pd.read_parquet(proc / "treino_pxp.parquet")
    resumo_tail: dict[str, Any] | None = None
    if not cfg.get("fonte_tail", {"incluir": True})["incluir"]:  # antes do sintético (teto 0,55)
        treino, resumo_tail = excluir_fonte_tail(treino)
    fonte = cfg.get("fonte_sintetica")
    sintetico: pd.DataFrame | None = None
    if fonte is not None and fonte["incluir"]:
        sintetico = ler_treino_sintetico(raiz / fonte["caminho"], treino, int(fonte["teto"]))
        treino = pd.concat([treino, sintetico.reindex(columns=treino.columns)], ignore_index=True)
    validacao = pd.read_parquet(proc / "validacao_pxp.parquet")
    teste = ler_teste_sem_rotulo(raiz)
    componentes = pd.read_parquet(proc / "componentes_pxp.parquet")
    tail = ler_benchmark_tail(raiz / DADOS_TAIL)
    vi = _validacao_de_inferencia(raiz, validacao_na_blocagem_fn)
    pares_vi = vi.pares[["id_par", "descricao_a", "descricao_b"]]

    norm = _script("03_construcao_dataset.py").normalizar_titulo_tail
    titulos = {norm(t) for t in pd.concat([tail["descricao_a"], tail["descricao_b"]])} - {""}
    verificar_vazamento(treino, validacao, teste, componentes, sorted(titulos), norm)
    if sintetico is not None:  # depois do verificar_vazamento; só textos, nenhum rótulo
        so_texto = ["id_par", "descricao_a", "descricao_b"]
        verificar_sintetico_sem_quase_duplicata(
            sintetico, validacao[so_texto], teste[so_texto], tail[so_texto]
        )

    limiares = raiz / "resultados" / "metricas" / "limiares_pxp.csv"
    n_esperado: int | None = None
    if limiares.is_file():
        n_esperado = int(pd.read_csv(limiares)["n_pares"].iloc[0])

    blocagem = raiz / CONFIGS / "blocagem_pxp.yaml"
    seed_particao = int(yaml.safe_load(blocagem.read_text(encoding="utf-8"))["seed"])
    shas = {
        "treino_pxp": h.hash_insumo(proc / "treino_pxp.parquet"),
        "validacao_pxp": h.hash_insumo(proc / "validacao_pxp.parquet"),
        "teste_pxp": h.hash_insumo(proc / "teste_pxp.parquet"),
        "componentes_pxp": h.hash_insumo(proc / "componentes_pxp.parquet"),
        "blocagem_pxp": _sha_bytes(blocagem),
        "pairs_to_label": _sha_bytes(raiz / DADOS_TAIL / BENCHMARK_TAIL),
        "manifest_tail": _sha_bytes(raiz / DADOS_TAIL / "MANIFEST.sha256"),
    }
    if (proc / "produtos_limpos.parquet").is_file():
        shas["produtos_limpos"] = h.hash_insumo(proc / "produtos_limpos.parquet")
    if sintetico is not None and fonte is not None:
        shas["treino_sintetico"] = h.hash_insumo(raiz / fonte["caminho"])

    datasets = montar_datasets(
        cfg,
        template,
        treino,
        validacao,
        teste,
        tail,
        pares_vi,
        shas,
        seed_particao=seed_particao,
        n_tail_esperado=n_tail_esperado,
        n_validacao_esperado=n_esperado,
    )
    contagens = {
        "treino_por_origem": {k: int(v) for k, v in treino["origem"].value_counts().items()},
        "treino_por_rotulo": {k: int(v) for k, v in treino["rotulo"].value_counts().items()},
        "validacao_por_rotulo": {k: int(v) for k, v in validacao["rotulo"].value_counts().items()},
        "validacao_dentro_da_blocagem": len(pares_vi),
        "validacao_fora_da_blocagem": vi.n_fora_da_blocagem,
    }
    manifesto = montar_manifesto(adaptador, template, datasets, pares_vi, shas, contagens)
    if sintetico is not None and fonte is not None:
        manifesto["fonte_sintetica"] = {
            "incluida": True,
            "caminho": fonte["caminho"],
            "sha256": shas["treino_sintetico"],
            "n": len(sintetico),
        }
    if resumo_tail is not None:
        manifesto["fonte_tail"] = {"incluida": False, **resumo_tail}
    if ablacao is not None:
        manifesto["ablacao"] = ablacao
    gravar_datasets(raiz, datasets)
    destino_manifesto = _caminho_manifesto(raiz, adaptador, ablacao)
    arquivar = sintetico is not None and ablacao is None  # só o fluxo antigo (troca no YAML)
    if arquivar:  # os dois manifestos ficam registrados pelo id do sft
        _arquivar_manifesto(destino_manifesto)
    _gravar_json_atomico(destino_manifesto, manifesto)
    if arquivar:
        _arquivar_manifesto(destino_manifesto)
    logger.info(
        "exportação: %s",
        {c: manifesto[CHAVE_MANIFESTO[c]] for c in CHAVE_MANIFESTO},
    )
    return manifesto


def _arquivar_manifesto(caminho: Path) -> None:
    """Cópia `manifesto_exportacao_<adaptador>_<id8 do sft>.json` (só na exportação com a fonte
    sintética): a exportação seguinte sobrescreve o manifesto padrão, a cópia fica."""
    if not caminho.is_file():
        return
    manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    id8 = str(manifesto["dataset_sft_id"]).rsplit("-", 1)[1]
    copia = caminho.with_name(f"{caminho.stem}_{id8}.json")
    if not copia.exists():
        _gravar_json_atomico(copia, manifesto)


# ── importar: leitura, proveniência e score ─────────────────────────────────────────────────────


def _ler_manifesto(raiz: Path, adaptador: str, ablacao: str | None = None) -> dict[str, Any]:
    caminho = _caminho_manifesto(raiz, adaptador, ablacao)
    if not caminho.is_file():
        opcao = f" --ablacao {ablacao}" if ablacao else ""
        raise FileNotFoundError(f"{caminho} não existe: rode `exportar{opcao}` antes.")
    manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(manifesto, dict):
        raise ValueError(f"{caminho}: manifesto inválido.")
    return manifesto


def hash_config_inferencia(
    cfg: Mapping[str, Any], template: Mapping[str, Any], model_id: str | None
) -> str:
    """`hash_config` das predições do modelo: leitura (K, semente, regra de `tem_predicao`),
    template, base (nome e revisão), adaptador e biblioteca. Igual nos três conjuntos do mesmo
    método (como o hash do `avaliacao.yaml` no 04): o teste exige o mesmo da validação."""
    inf = cfg["inferencia"]
    return _hash_json(
        {
            "leitura": inf["leitura_score"],
            "k": inf["k"],
            "seed": inf["seed"],
            "fracao_minima_validas": inf["fracao_minima_validas"],
            "maximo_invalidas_global": inf["maximo_invalidas_global"],
            "template_sha256": template["sha256"],
            "model_name": cfg["modelo"]["model_name"],
            "revision": cfg["modelo"]["revision"],
            "model_id": model_id,
            "dharma_ai_tag_esperada": cfg["plataforma"]["dharma_ai_tag_esperada"],
            "dharma_ai_branch": cfg["plataforma"]["dharma_ai_branch"],
        }
    )


def _vazio(x: Any) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or str(x).strip() == ""


def _conferir_parametros(serie: pd.Series, inf: Mapping[str, Any]) -> None:
    valores = serie.dropna().unique()
    if len(valores) != 1:
        raise ValueError("inference_params_canonical_json deve ter um único valor.")
    try:
        params = json.loads(valores[0])
    except ValueError as falha:
        raise ValueError("inference_params_canonical_json não é JSON.") from falha
    extra = params.get("extra_body") if isinstance(params, dict) else None
    for chave, esperado in (
        ("seed", inf["seed"]),
        ("temperature", 1.0),
        ("max_tokens", 1),
        ("allowed_token_ids", inf["allowed_token_ids"]),
    ):
        for fonte in (params, extra):
            if isinstance(fonte, dict) and chave in fonte and fonte[chave] != esperado:
                raise ValueError(
                    f"parâmetro de inferência {chave} = {fonte[chave]!r}; "
                    f"a config pede {esperado!r}."
                )


def ler_saida_da_inferencia(
    caminho: Path,
    esperado: pd.DataFrame,
    cfg: Mapping[str, Any],
    manifesto_dataset_id: str,
    variante: str,
    *,
    split: str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Lê a saída (parquet local) e confere a proveniência antes de pontuar.

    `esperado`: `id_par` e `user` (o prompt recalculado localmente). Falha alto se `id` não for
    texto, se faltar coluna, se vier `assistant` (dataset errado), se `dataset_id` não for o do
    manifesto, se `model`/`lora_path` forem incoerentes com a variante ou se o prompt da saída
    diferir do local. Devolve a saída normalizada (`model`) e a proveniência.

    No modo `ai.dataset` (padrão da biblioteca), a coluna `dataset_id` vem `<id>:<split>`
    (inference_engine.py, v0.5.10): com `split`, só esse sufixo é aceito além do id nu.
    """
    saida = pd.read_parquet(caminho)
    if "model" in saida.columns and "model_id" in saida.columns:
        raise ValueError("saída com `model` e `model_id` ao mesmo tempo.")
    if "model_id" in saida.columns:
        saida = saida.rename(columns={"model_id": "model"})
    faltam = [
        c
        for c in ("id", "model", "model_answer", "error_message", "dataset_id", "lora_path", "user")
        if c not in saida.columns
    ]
    if faltam:
        raise ValueError(f"saída da inferência sem as colunas {faltam}.")
    if "assistant" in saida.columns:
        raise ValueError(
            "saída com coluna `assistant`: o dataset de inferência não tem rótulo "
            "(dataset errado?)."
        )
    if not all(isinstance(x, str) for x in saida["id"]):
        raise ValueError("`id` da saída deve ser texto; número perde zero à esquerda.")
    datasets = set(saida["dataset_id"].astype(str))
    aceitos = {manifesto_dataset_id} | ({f"{manifesto_dataset_id}:{split}"} if split else set())
    if len(datasets) != 1 or not datasets <= aceitos:
        raise ValueError(
            f"dataset_id da saída {sorted(datasets)} difere do manifesto {manifesto_dataset_id!r}."
        )
    modelos = set(saida["model"].astype(str))
    if len(modelos) != 1:
        raise ValueError(f"saída com mais de um `model`: {sorted(modelos)}.")
    lora = {str(x) for x in saida["lora_path"] if not _vazio(x)}
    n_vazios = int(sum(_vazio(x) for x in saida["lora_path"]))
    lora_path: str | None = None
    if variante == "lora":
        if len(lora) != 1 or n_vazios:
            raise ValueError("variante lora exige um único `lora_path`, sempre preenchido.")
        lora_path = next(iter(lora))
        sufixo = str(cfg["saida"]["model_id_sufixo"])
        if sufixo not in lora_path or f"{sufixo}-smoke" in lora_path:
            raise ValueError(f"`lora_path` {lora_path!r} não é o adaptador {sufixo!r} do run real.")
    elif lora:
        raise ValueError("variante zero_shot não pode ter `lora_path` (adaptador carregado).")
    if "inference_params_canonical_json" in saida.columns:
        _conferir_parametros(saida["inference_params_canonical_json"], cfg["inferencia"])

    prompt_local = esperado.set_index("id_par")["user"]
    fora = set(saida["id"]) - set(prompt_local.index)
    if fora:
        raise ValueError(f"ids fora do conjunto esperado ({len(fora)}, ex.: {_exemplos(fora)}).")
    diferentes = saida["user"] != saida["id"].map(prompt_local)
    if bool(diferentes.any()):
        ids = set(saida.loc[diferentes, "id"])
        raise ValueError(
            f"prompt da saída difere do `formatar_par` local em {len(ids)} id(s) "
            f"(ex.: {_exemplos(ids)}): template ou dataset diferentes."
        )
    proveniencia = {
        "dataset_id": manifesto_dataset_id,
        "modelo": next(iter(modelos)),
        "lora_path": lora_path,
        "sha256_saida": _sha_bytes(caminho),
        "n_linhas_saida": len(saida),
    }
    return saida, proveniencia


def _conjunto_de_inferencia(
    raiz: Path,
    conjunto: str,
    template: Mapping[str, Any],
    vi: ValidacaoDeInferencia | None,
) -> pd.DataFrame:
    """`id_par` e `user` esperados de cada conjunto (mesma função do `exportar`)."""
    if conjunto == "validacao":
        assert vi is not None
        base = vi.pares[["id_par", "descricao_a", "descricao_b"]]
    elif conjunto == "teste":
        base = ler_teste_sem_rotulo(raiz)[["id_par", "descricao_a", "descricao_b"]]
    else:
        base = ler_benchmark_tail(Path(raiz) / DADOS_TAIL)
    tabela = base.sort_values("id_par").reset_index(drop=True)
    return pd.DataFrame(
        {"id_par": tabela["id_par"].astype(str), "user": _prompts(template, tabela)}
    )


def _exigir_no_registro(usados: Sequence[Path], registro: Path, raiz: Path) -> None:
    h = _harness()
    registrados = set(h.caminhos_congelados(registro).values())
    for usado in usados:
        try:
            relativo = Path(usado).resolve().relative_to(Path(raiz).resolve()).as_posix()
        except ValueError as falha:
            raise h.CongelamentoViolado(f"insumo fora da raiz do congelamento: {usado}") from falha
        if relativo not in registrados:
            raise h.CongelamentoViolado(
                f"insumo usado mas fora do registro de congelamento: {relativo}"
            )


def _caminhos_do_metodo(
    raiz: Path, adaptador: str, metodo: str, ablacao: str | None = None
) -> dict[str, Path]:
    """Limiar, registro, manifesto e configs do método; com `ablacao`, os caminhos que o 06 lê
    (`caminho_limiar_do_metodo`, `caminho_registro_do_metodo`) e o overlay da variante."""
    raiz = Path(raiz)
    sufixo = f"_{ablacao}" if ablacao else ""
    caminhos = {
        "limiar": _pasta_treino(raiz, ablacao) / f"limiar_{adaptador}_{metodo}.csv",
        "registro": raiz / CONFIGS / f"congelamento_avaliacao_{adaptador}_{metodo}{sufixo}.json",
        "manifesto": _caminho_manifesto(raiz, adaptador, ablacao),
        "config": raiz / CONFIGS / f"finetuning_{adaptador}.yaml",
    }
    if ablacao is not None:
        caminhos["config_ablacao"] = caminho_overlay(raiz / CONFIGS, adaptador, ablacao)
    return caminhos


def _guardas_de_congelamento(
    raiz: Path,
    adaptador: str,
    metodo: str,
    cfg: Mapping[str, Any],
    ablacao: str | None = None,
) -> None:
    """Antes de abrir qualquer saída do teste ou da TAIL: os dois registros válidos e os insumos
    usados dentro do registro do método."""
    h = _harness()
    c = _caminhos_do_metodo(raiz, adaptador, metodo, ablacao)
    if not c["registro"].is_file():
        raise h.CongelamentoViolado(
            f"limiar do modelo não congelado ({c['registro'].name} não existe): rode "
            "`congelar-limiar` depois de importar a validação."
        )
    h.verificar_congelamento(Path(raiz) / REGISTRO_AVALIACAO, Path(raiz))
    h.verificar_congelamento(c["registro"], Path(raiz))
    usados = [c["limiar"], c["manifesto"], c["config"], Path(raiz) / cfg["template"]]
    if "config_ablacao" in c:
        usados.append(c["config_ablacao"])
    _exigir_no_registro(usados, c["registro"], Path(raiz))


def _tabela_predicoes(
    pontuados: pd.DataFrame, conjunto: str, metodo: str, limiar: float, hash_config: str
) -> pd.DataFrame:
    tem = pontuados["tem_predicao"].to_numpy(dtype=bool)
    score = pontuados["score"].to_numpy(dtype=float)
    return pd.DataFrame(
        {
            "id_par": pontuados["id_par"].to_numpy(),
            "fatia": FATIA,
            "conjunto": conjunto,
            "metodo": metodo,
            "score": score,
            "tem_predicao": tem,
            "limiar": float(limiar),
            "predicao": tem & (score >= limiar),
            "hash_config": hash_config,
        }
    )


def _resumo_de_empates(pontuados: pd.DataFrame) -> tuple[int, int]:
    scores = pontuados.loc[pontuados["tem_predicao"], "score"]
    if scores.empty:
        return 0, 0
    contagem = scores.value_counts()
    return int(len(contagem)), int(contagem.max())


def escolher_limiar_do_modelo(
    pontuados: pd.DataFrame,
    vi: ValidacaoDeInferencia,
    cfg_avaliacao: Mapping[str, Any],
) -> tuple[Any, dict[str, Any]]:
    """Limiar na validação pela regra P2 do harness (F1 ponderado, empate: o maior limiar).

    Par sem predição entra na curva com score −1 (nunca é previsto positivo, como no teste).
    Devolve a escolha e as demais colunas do CSV do limiar. Aborta se não houver `match` dentro da
    blocagem ou se o limiar escolhido for negativo.
    """
    h = _harness()
    pares = vi.pares.sort_values("id_par").reset_index(drop=True)
    pontos = pontuados.set_index("id_par").loc[pares["id_par"]]
    tem = pontos["tem_predicao"].to_numpy(dtype=bool)
    curva = np.where(tem, pontos["score"].to_numpy(dtype=float), -1.0)
    y = pares["y_true"].to_numpy(dtype=bool)
    pesos = pares["peso"].to_numpy(dtype=float)
    estratos = pares["estrato"].to_numpy()
    if int(y.sum()) == 0:
        raise ValueError("nenhum match dentro da blocagem: o limiar não é identificável.")
    escolha = h.escolher_limiar(y, curva, pesos)
    if escolha.limiar < 0:
        raise ValueError(
            "limiar escolhido negativo: o ótimo prevê positivo para pares sem predição; "
            "refaça a inferência (muitas amostras inválidas)."
        )
    sem_pesos = h.escolher_limiar(y, curva)
    opcoes = {"n_boot": cfg_avaliacao["n_boot"], "seed": cfg_avaliacao["seed"],
              "nivel": cfg_avaliacao["nivel"]}  # fmt: skip
    limiar_ic = h.ic_limiar(y, curva, pesos, estratos, **opcoes)
    pr_ic = h.ic_pr_auc_ponderada(y, curva, pesos, estratos, **opcoes)
    distintos, maior = _resumo_de_empates(pontuados)
    colunas = {
        "n_pares": len(pares),
        "n_match": int(y.sum()),
        "n_fora_da_blocagem": vi.n_fora_da_blocagem,
        "n_match_fora_da_blocagem": vi.n_match_fora_da_blocagem,
        "limiar_ponderado": escolha.limiar,
        "f1_ponderado": escolha.f1,
        "precisao_ponderada": escolha.precisao,
        "recall_ponderado": escolha.recall,
        "pr_auc_ponderada": h.pr_auc_ponderada(y, curva, pesos),
        "limiar_ic_baixo": limiar_ic[0],
        "limiar_ic_alto": limiar_ic[1],
        "pr_auc_ic_baixo": pr_ic[0],
        "pr_auc_ic_alto": pr_ic[1],
        "limiar_sem_pesos": sem_pesos.limiar,
        "f1_sem_pesos": sem_pesos.f1,
        "n_sem_predicao": int((~tem).sum()),
        "n_scores_distintos": distintos,
        "maior_empate": maior,
    }
    return escolha, colunas


def importar(
    adaptador: str,
    conjunto: str,
    variante: str,
    caminho_saida: Path,
    *,
    raiz: Path = Path("."),
    ablacao: str | None = None,
    validacao_na_blocagem_fn: Callable[[Path], ValidacaoDeInferencia] | None = None,
) -> pd.DataFrame:
    """Saída da inferência -> predições no contrato do harness, casando `id` com `id_par`.

    `validacao`: escolhe o limiar (P2) e grava `limiar_{adaptador}_{metodo}.csv`; recusa se o
    método já foi congelado. `teste` e `tail_benchmark`: recusam rodar sem o registro de
    congelamento do método válido (antes de abrir a saída), usam o limiar congelado e nunca
    sobrescrevem predição existente (um número, uma vez). Com `ablacao`, tudo vai para as pastas
    `ablacao_<v>/` e o registro com sufixo `_<v>` que o 06 lê; o método continua o mesmo.
    """
    if conjunto not in CONJUNTOS_INFERENCIA:
        raise ValueError(f"conjunto deve ser um de {sorted(CONJUNTOS_INFERENCIA)}.")
    metodo = _metodo_da_variante(variante, ablacao)
    raiz = Path(raiz)
    h = _harness()
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    if cfg["inferencia"]["leitura_score"] != "amostragem":
        raise NotImplementedError("importar: só a leitura por amostragem (logprob depende do D6).")
    template = carregar_template(raiz / cfg["template"])
    manifesto = _ler_manifesto(raiz, adaptador, ablacao)
    chave, split = CONJUNTOS_INFERENCIA[conjunto]
    _validar_manifesto(cfg, manifesto, [chave])
    c = _caminhos_do_metodo(raiz, adaptador, metodo, ablacao)
    destino = h.caminho_predicoes(_pasta_predicoes(raiz, ablacao), FATIA, conjunto, metodo)
    saida_json = _pasta_treino(raiz, ablacao) / f"importacao_{adaptador}_{conjunto}_{metodo}.json"

    limiar_congelado: pd.Series | None = None
    if conjunto == "validacao":
        if c["registro"].exists():
            raise h.CongelamentoViolado(
                f"{c['registro'].name} já existe: o limiar de {metodo} está congelado."
            )
    else:
        _guardas_de_congelamento(raiz, adaptador, metodo, cfg, ablacao)
        if destino.exists():
            raise FileExistsError(f"{destino} já existe (um número do teste, uma vez).")
        limiar_congelado = pd.read_csv(c["limiar"]).iloc[0]

    if manifesto["template_sha256"] != template["sha256"]:
        raise ValueError("o template mudou depois da exportação: exporte de novo.")

    vi = (
        _validacao_de_inferencia(raiz, validacao_na_blocagem_fn)
        if conjunto == "validacao"
        else None
    )
    esperado = _conjunto_de_inferencia(raiz, conjunto, template, vi)
    ids = esperado["id_par"].tolist()
    entrada = manifesto["datasets"][manifesto[chave]]["splits"][split]["linhas"]
    if len(ids) != entrada:
        raise ValueError(f"{len(ids)} ids esperados, mas o manifesto exportou {entrada}.")
    if conjunto == "validacao":
        sha_ids = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()
        if sha_ids != manifesto["ids_validacao"]["sha256"]:
            raise ValueError("ids da validação diferem dos exportados (manifesto).")

    saida, prov = ler_saida_da_inferencia(
        Path(caminho_saida), esperado, cfg, manifesto[chave], variante, split=split
    )
    hash_config = hash_config_inferencia(cfg, template, prov["lora_path"])
    if limiar_congelado is not None and limiar_congelado["hash_config"] != hash_config:
        raise h.CongelamentoViolado(
            "hash_config da saída difere do hash congelado com o limiar "
            "(config, template, leitura ou adaptador mudaram)."
        )
    inf = cfg["inferencia"]
    colunas_saida = [
        x for x in ("id", "sample_index", "model_answer", "error_message") if x in saida
    ]
    pontuados = pontuar_amostragem(
        saida[colunas_saida],
        ids,
        k=inf["k"],
        fracao_minima=inf["fracao_minima_validas"],
        maximo_invalidas=inf["maximo_invalidas_global"],
        letra_match=template["rotulos"]["match"],
        letra_nao_match=template["rotulos"]["nao_match"],
    )
    distintos, maior = _resumo_de_empates(pontuados)
    resumo = {
        **prov,
        "adaptador": adaptador,
        "conjunto": conjunto,
        "metodo": metodo,
        "hash_config": hash_config,
        "leitura": inf["leitura_score"],
        "k": inf["k"],
        "seed": inf["seed"],
        "n_ids": len(ids),
        "n_sem_predicao": int((~pontuados["tem_predicao"]).sum()),
        "fracao_invalidas": 1.0 - float(pontuados["n_validas"].sum()) / (inf["k"] * len(ids)),
        "n_scores_distintos": distintos,
        "maior_empate": maior,
    }

    if conjunto == "validacao":
        assert vi is not None
        cfg_av = h.carregar_config_avaliacao(raiz / CONFIGS / "avaliacao.yaml")
        escolha, colunas = escolher_limiar_do_modelo(pontuados, vi, cfg_av)
        limiar = float(escolha.limiar)
        linha = {
            "metodo": metodo,
            **colunas,
            "hash_config": hash_config,
            "dataset_id": prov["dataset_id"],
            "sha256_saida": prov["sha256_saida"],
        }
        tabela_limiar = pd.DataFrame([linha])[COLUNAS_LIMIAR]
    else:
        assert limiar_congelado is not None
        limiar = float(limiar_congelado["limiar_ponderado"])
        tabela_limiar = None
    resumo["limiar"] = limiar

    predicoes = _tabela_predicoes(pontuados, conjunto, metodo, limiar, hash_config)
    h.validar_predicoes(predicoes, ids)  # nada é gravado se o contrato falhar
    h.gravar_predicoes(predicoes, ids, destino)
    if tabela_limiar is not None:
        _gravar_csv_atomico(c["limiar"], tabela_limiar)
    _gravar_json_atomico(saida_json, resumo)
    logger.info(
        "importação %s/%s: %d ids, %d sem predição, limiar %.4f",
        conjunto, metodo, len(ids), resumo["n_sem_predicao"], limiar,
    )  # fmt: skip
    return predicoes


def congelar_limiar(
    adaptador: str,
    variante: str,
    data: str,
    *,
    raiz: Path = Path("."),
    ablacao: str | None = None,
) -> Path:
    """Registra o congelamento do limiar de um método (SHA-256 dos insumos), sem tocar no
    registro da avaliação, que entra encadeado. Recusa se já houver predição do teste ou da TAIL
    do método. Nunca sobrescreve (`registrar_congelamento`). Com `ablacao`, o registro da variante
    (`..._<metodo>_<v>.json`) cobre também o overlay."""
    metodo = _metodo_da_variante(variante, ablacao)
    raiz = Path(raiz)
    h = _harness()
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    c = _caminhos_do_metodo(raiz, adaptador, metodo, ablacao)
    h.verificar_congelamento(raiz / REGISTRO_AVALIACAO, raiz)
    predicoes = _pasta_predicoes(raiz, ablacao)
    ja_lidos = [
        h.caminho_predicoes(predicoes, FATIA, conj, metodo) for conj in ("teste", "tail_benchmark")
    ]
    existentes = [p.name for p in ja_lidos if p.exists()]
    if existentes:
        raise ValueError(
            f"congelar depois de ler resultado do teste ou da TAIL não congela nada: {existentes}"
        )
    rel = lambda p: Path(p).relative_to(raiz).as_posix()  # noqa: E731
    insumos = {
        "registro_avaliacao": REGISTRO_AVALIACAO.as_posix(),
        "limiar": rel(c["limiar"]),
        "importacao_validacao": rel(
            _pasta_treino(raiz, ablacao) / f"importacao_{adaptador}_validacao_{metodo}.json"
        ),
        "predicoes_validacao": rel(predicoes / f"{FATIA}_validacao_{metodo}.parquet"),
        "manifesto": rel(c["manifesto"]),
        "config": rel(c["config"]),
        "template": str(cfg["template"]),
        "script_05": "scripts/05_finetuning.py",
    }  # fmt: skip
    if "config_ablacao" in c:
        insumos["config_ablacao"] = rel(c["config_ablacao"])
    h.registrar_congelamento(raiz, insumos, c["registro"], data)
    logger.info("limiar de %s congelado em %s", metodo, c["registro"])
    return c["registro"]


# ── plataforma: subir, payload, submeter, acompanhar, predizer, exportar-run ────────────────────
# `subir` e `exportar-run` rodam em ambiente isolado (biblioteca `dharma-ai`, SDK do ClearML): o
# import é tardio e, nos testes, entra um serviço ou módulo falso. Credenciais só do ambiente.

TIPOS_DE_RUN = ("treino", "inferencia")
ROTA_POR_TIPO = {"treino": "/v1/train/", "inferencia": "/v1/inference-engine/"}
_VARIAVEIS_DO_STORAGE = ("bucket", "regiao", "root_prefix")
_VARIAVEIS_DA_SAMSARA = ("samsara_base_url", "samsara_grupo")
# Valores que identificam a infraestrutura: nunca vão para arquivo versionado.
_LOGICOS_DE_INFRAESTRUTURA = ("bucket", "root_prefix", "samsara_base_url")
Relogio = Callable[[], datetime.datetime]


def _agora_utc() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


def _carimbo(agora: Relogio | None) -> str:
    return (agora or _agora_utc)().strftime("%Y-%m-%dT%H:%M:%SZ")


def _ambiente_parcial(
    cfg: Mapping[str, Any], env: Mapping[str, str], logicos: Sequence[str]
) -> dict[str, Any]:
    """Exige só as variáveis que o subcomando usa (as outras podem faltar)."""
    amb = resolver_ambiente(cfg, env, exigir=False)
    nomes = cfg["ambiente"]
    faltam = sorted(nomes[x] for x in logicos if nomes[x] in amb["ausentes"])
    if faltam:
        raise AmbienteIncompleto(f"Variáveis de ambiente ausentes ou vazias: {', '.join(faltam)}.")
    return amb


def _cliente_da_samsara(
    cfg: Mapping[str, Any], env: Mapping[str, str], transporte: Transporte | None
) -> ClienteSamsara:
    amb = _ambiente_parcial(cfg, env, _VARIAVEIS_DA_SAMSARA)
    return criar_cliente({**amb, "completo": True}, transporte, env=env)


# ── subir (ambiente isolado) ────────────────────────────────────────────────────────────────────


def _datasets_do_disco(
    raiz: Path, manifesto: Mapping[str, Any], cfg: Mapping[str, Any]
) -> dict[str, dict[str, Any]]:
    """Relê os datasets exportados e confere cada split, o metadado e o id contra o manifesto."""
    h = _harness()
    datasets: dict[str, dict[str, Any]] = {}
    for chave, chave_manifesto in CHAVE_MANIFESTO.items():
        ds_id = manifesto[chave_manifesto]
        detalhe = manifesto["datasets"][ds_id]
        pasta = Path(raiz) / detalhe["diretorio"]
        splits: dict[str, pd.DataFrame] = {}
        for nome, info in detalhe["splits"].items():
            arquivo = pasta / "splits" / f"{nome}.parquet"
            if not arquivo.is_file():
                raise FileNotFoundError(f"{arquivo} não existe: rode `exportar`.")
            df = pd.read_parquet(arquivo)
            if len(df) != info["linhas"] or h.hash_dataframe(df) != info["sha256"]:
                raise ValueError(f"{arquivo} difere do manifesto: exporte de novo.")
            splits[nome] = df
        meta = json.loads((pasta / "metadata_tcc.json").read_text(encoding="utf-8"))
        if meta.pop("dataset_id", None) != ds_id or _hash_json(meta) != detalhe["metadata_sha256"]:
            raise ValueError(f"{pasta}/metadata_tcc.json difere do manifesto: exporte de novo.")
        prefixo = cfg["dados"][f"dataset_{chave}_prefixo"]
        if id_do_dataset(prefixo, splits, meta) != ds_id:
            raise ValueError(f"id {ds_id} não corresponde ao conteúdo exportado.")
        datasets[chave] = {"id": ds_id, "prefixo": prefixo, "splits": splits, "metadata": meta}
    return datasets


class ServicoDeDatasets:
    """Contrato mínimo do que o `subir` usa do `ai.dataset` (substituível nos testes)."""

    def existe(self, dataset_id: str) -> bool:  # pragma: no cover - contrato
        raise NotImplementedError

    def salvar(
        self, dataset_id: str, splits: Mapping[str, pd.DataFrame], metadata: Mapping[str, Any]
    ) -> None:  # pragma: no cover - contrato
        raise NotImplementedError

    def carregar(self, dataset_id: str) -> pd.DataFrame:  # pragma: no cover - contrato
        raise NotImplementedError


def _servico_dharma(amb: Mapping[str, Any]) -> ServicoDeDatasets:
    """Adaptador real sobre `ai.dataset` (biblioteca `dharma-ai`, num ambiente efêmero).

    O 05 usa sintaxe do Python 3.14 (PEP 758), então o ambiente é o do projeto com a biblioteca
    por cima, sem tocar o uv.lock: `uv run --with "<dharma-ai[runtime] na tag>" python ...`.
    Não coberto por teste de unidade (rede e biblioteca externa). Credenciais da AWS pela cadeia
    padrão do boto3 (ambiente, perfil ou papel); aqui só bucket, região e prefixo.
    """
    try:
        dataset = importlib.import_module("ai.dataset")
        storage = importlib.import_module("ai.common.dto.storage")
        ref = importlib.import_module("ai.dataset.domain.dto.dataset_ref")
        meta = importlib.import_module("ai.dataset.domain.dto.metadata.instruction")
    except ImportError as falha:
        raise ImportError(
            "`subir` e `baixar` exigem a biblioteca dharma-ai por cima do ambiente do projeto "
            "(`uv run --with ...`), fora do uv.lock do TCC (ADR-0021)."
        ) from falha
    servico = dataset.DatasetService.create(
        storage.StorageConfigurationDto(
            name="S3Storage",
            credentials={
                "bucket_name": amb["bucket"],
                "aws_region": amb["regiao"],
                "root_prefix": amb["root_prefix"],
            },
        )
    )

    class _Real(ServicoDeDatasets):
        def existe(self, dataset_id: str) -> bool:
            return bool(servico.exists(ref.DatasetRef(dataset_id=dataset_id)))

        def salvar(
            self, dataset_id: str, splits: Mapping[str, pd.DataFrame], metadata: Mapping[str, Any]
        ) -> None:
            servico.save(
                ref.DatasetRef(dataset_id=dataset_id),
                dict(splits),
                meta.InstructionDatasetMetadata(**metadata),
            )

        def carregar(self, dataset_id: str) -> pd.DataFrame:
            # A saída da inferência é um ai.dataset sem split (split=None lê o dataset inteiro).
            return servico.load_dataframe(ref.DatasetRef(dataset_id=dataset_id))

    return _Real()


# ── baixar a saída da inferência (ambiente isolado) ─────────────────────────────────────────────

_ID_SAIDA_INVALIDO = re.compile(r"[^a-z0-9._-]+")
_EXTENSOES_DA_SAIDA = (".parquet", ".json")


def id_do_dataset_de_saida(pasta: str, arquivo: str) -> str:
    """Id do ai.dataset em que o inference engine grava a saída: os segmentos de
    `folder_df_inferences` mais o nome do arquivo sem extensão, cada um em slug. Porta de
    `_derive_dataset_id_from_output_path` (dharma-ai v0.5.10, inference_engine.py), mesma regra."""

    def slug(segmento: str) -> str:
        s = _ID_SAIDA_INVALIDO.sub("-", segmento.strip().lower()).strip("-") or "segment"
        return s if s[0].isalnum() else f"s{s}"

    tronco = arquivo
    for ext in _EXTENSOES_DA_SAIDA:
        if tronco.lower().endswith(ext):
            tronco = tronco[: -len(ext)]
            break
    if not tronco.strip():
        raise ValueError(f"nome de arquivo de saída sem base: {arquivo!r}.")
    return "/".join(slug(s) for s in [*pasta.split("/"), tronco] if s.strip())


def _achar_registro(raiz: Path, adaptador: str, task_id: str) -> Path:
    pasta = Path(raiz) / RESULTADOS_TREINO
    padrao = f"execucao_{adaptador}_*_{task_id}.json"
    achados = sorted([*pasta.glob(padrao), *pasta.glob(f"ablacao_*/{padrao}")])
    if len(achados) != 1:
        raise FileNotFoundError(
            f"registro de execução da task {task_id}: {len(achados)} arquivo(s) em {pasta}."
        )
    return achados[0]


def baixar(
    adaptador: str,
    task_id: str,
    *,
    raiz: Path = Path("."),
    env: Mapping[str, str] | None = None,
    servico: ServicoDeDatasets | None = None,
    agora: Relogio | None = None,
) -> Path:
    """Baixa a saída de uma task de inferência enviada pelo 05 para um parquet local (fora do
    git), que o `importar --saida` consome. A pasta e o arquivo vêm do payload censurado do
    registro de execução; o id do ai.dataset segue a regra da biblioteca. Não sobrescreve um
    download anterior e anota id, linhas e sha256 no registro. Roda no ambiente isolado (dharma-ai)
    com a credencial de leitura da AWS pela cadeia padrão do boto3."""
    _validar_id_task(task_id)
    raiz = Path(raiz)
    env = os.environ if env is None else env
    caminho_registro = _achar_registro(raiz, adaptador, task_id)
    registro = json.loads(caminho_registro.read_text(encoding="utf-8"))
    if registro.get("tipo") != "inferencia":
        raise ValueError(f"a task {task_id} não é de inferência (tipo {registro.get('tipo')!r}).")
    pc = registro["payload_censurado"]["pipeline_configurations"]
    pasta, arquivo = str(pc["folder_df_inferences"]), str(pc["file_name_df_inferences"])
    if "<" in pasta or "<" in arquivo:
        raise ValueError("a pasta de saída do registro está mascarada: não dá para derivar o id.")
    id_saida = id_do_dataset_de_saida(pasta, arquivo)
    destino = raiz / DADOS_PROCESSADOS / "plataforma" / "saidas" / f"{task_id}.parquet"
    if destino.exists():
        raise FileExistsError(f"{destino} já existe: a saída desta task já foi baixada.")
    cfg = carregar_config_do_adaptador(adaptador, raiz / CONFIGS)
    amb = _ambiente_parcial(cfg, env, _VARIAVEIS_DO_STORAGE)
    svc = servico or _servico_dharma(amb)
    saida = svc.carregar(id_saida)
    if not isinstance(saida, pd.DataFrame) or saida.empty:
        raise ValueError(f"a saída {id_saida} veio vazia.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(f".{destino.name}.tmp")
    try:
        saida.to_parquet(temporario, index=False)
        os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)
    registro["saida_baixada"] = {
        "dataset_id": id_saida,
        "linhas": len(saida),
        "sha256": _sha_bytes(destino),
        "baixado_em": _carimbo(agora),
    }
    _gravar_json_atomico(caminho_registro, registro)
    logger.info("saída da task %s baixada (%d linhas)", task_id, len(saida))
    return destino


def _commit_git(raiz: Path = Path(".")) -> str:
    """Commit atual (`+dirty` se a árvore tem mudança); `desconhecido` fora de um repositório."""
    try:
        commit = subprocess.run(  # noqa: S603
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            cwd=raiz, capture_output=True, text=True, check=True,
        ).stdout.strip()  # fmt: skip
        sujo = subprocess.run(  # noqa: S603
            ["git", "status", "--porcelain"],  # noqa: S607
            cwd=raiz, capture_output=True, text=True, check=True,
        ).stdout.strip()  # fmt: skip
    except OSError, subprocess.CalledProcessError:
        return "desconhecido"
    return commit + ("+dirty" if sujo else "")


def subir(
    adaptador: str,
    *,
    raiz: Path = Path("."),
    env: Mapping[str, str] | None = None,
    servico: ServicoDeDatasets | None = None,
    so_verificar: bool = False,
    datasets_escolhidos: Sequence[str] | None = None,
    commit: str = "desconhecido",
    agora: Relogio | None = None,
    ablacao: str | None = None,
) -> list[str]:
    """Envia os datasets exportados ao storage da plataforma, recusando `dataset_id` existente.

    Antes de qualquer envio relê os parquets, confere hashes e id contra o manifesto e repete os
    asserts de vazamento sobre o que vai subir. Verifica TODOS os ids no storage antes de salvar o
    primeiro (nada de envio parcial por colisão). `so_verificar`: só a parte local, sem rede.
    Registra `resultados/treino/subida_{adaptador}.json` (id, splits, shas, commit, horário).
    Com `ablacao`: manifesto e registro da variante; validação, teste e TAIL têm os mesmos ids do
    modelo principal, então só o SFT da variante sobe (`datasets_escolhidos=["sft"]`).
    """
    raiz = Path(raiz)
    env = os.environ if env is None else env
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    template = carregar_template(raiz / cfg["template"])
    manifesto = _ler_manifesto(raiz, adaptador, ablacao)
    if manifesto["template_sha256"] != template["sha256"]:
        raise ValueError("o template mudou depois da exportação: exporte de novo.")
    datasets = _datasets_do_disco(raiz, manifesto, cfg)
    tail_id = manifesto["dataset_tail_id"]
    verificar_datasets(
        datasets,
        template,
        n_tail_esperado=manifesto["datasets"][tail_id]["splits"]["test"]["linhas"],
        n_validacao_esperado=manifesto["ids_validacao"]["n"],
    )
    escolhidos = list(CHAVE_MANIFESTO) if not datasets_escolhidos else list(datasets_escolhidos)
    desconhecidos = sorted(set(escolhidos) - set(CHAVE_MANIFESTO))
    if desconhecidos:
        raise ValueError(f"dataset desconhecido {desconhecidos}; use {sorted(CHAVE_MANIFESTO)}.")
    ids = [datasets[c]["id"] for c in escolhidos]
    if so_verificar:
        logger.info("subir --so-verificar: %s conferidos localmente, nada enviado", ids)
        return ids

    amb = _ambiente_parcial(cfg, env, _VARIAVEIS_DO_STORAGE)
    svc = servico or _servico_dharma(amb)
    existentes = [i for i in ids if svc.existe(i)]
    if existentes:
        raise FileExistsError(
            f"dataset_id já existe no storage (id é imutável; exporte de novo para gerar outro): "
            f"{existentes}"
        )
    caminho = _pasta_treino(raiz, ablacao) / f"subida_{adaptador}.json"
    registro: dict[str, Any] = {"versao": 1, "adaptador": adaptador, "datasets": {}}
    if caminho.is_file():
        registro = json.loads(caminho.read_text(encoding="utf-8"))
    for chave in escolhidos:
        d = datasets[chave]
        metadata = copy.deepcopy(d["metadata"])
        metadata["extra_metadata"]["tcc_git_commit"] = commit
        metadata.pop("dataset_kind", None)  # a classe já é `instruction`
        splits = {n: df.reset_index(drop=True) for n, df in d["splits"].items()}
        svc.salvar(d["id"], splits, metadata)
        h = _harness()
        registro["datasets"][d["id"]] = {
            "enviado_em": _carimbo(agora),
            "commit": commit,
            "splits": {
                n: {"linhas": len(df), "sha256": h.hash_dataframe(df)} for n, df in splits.items()
            },
        }
        _gravar_json_atomico(caminho, registro)  # após cada dataset: uma falha não perde o resto
        logger.info("dataset %s enviado", d["id"])
    return ids


# ── preparar-upload: pasta no layout do upload do webapp ────────────────────────────────────────

PASTA_UPLOAD = "plataforma_upload"


def _arquivos_da_pasta_de_upload(
    raiz: Path, manifesto: Mapping[str, Any], dataset: Mapping[str, Any], commit: str
) -> dict[str, bytes]:
    """Conteúdo (caminho relativo -> bytes) da pasta de upload de um dataset.

    A tela confere o `metadata.json` contra a pasta (`splits`, `columns`, `row_count`, os campos
    que a biblioteca deriva ao salvar) e exige as MESMAS colunas em todo arquivo de dados. Por isso
    só as colunas presentes em todos os splits vão para a pasta (no SFT, `origem` existe só no
    treino e fica no manifesto local, que guarda a proveniência); os arquivos que já têm exatamente
    essas colunas são copiados byte a byte, e os demais são regravados sem alterar nenhuma linha.
    O `metadata.json` não leva `dataset_id`: o id é o nome da pasta.
    """
    origem = Path(raiz) / manifesto["datasets"][dataset["id"]]["diretorio"] / "splits"
    splits: Mapping[str, pd.DataFrame] = dataset["splits"]
    nomes = sorted(splits)
    comuns = [c for c in splits[nomes[0]].columns if all(c in splits[n].columns for n in nomes)]
    if "user" not in comuns:
        raise ValueError(f"dataset {dataset['id']}: nenhuma coluna `user` comum aos splits.")
    arquivos: dict[str, bytes] = {}
    for nome in nomes:
        if list(splits[nome].columns) == comuns:
            arquivos[f"splits/{nome}.parquet"] = (origem / f"{nome}.parquet").read_bytes()
        else:
            buffer = io.BytesIO()
            splits[nome][comuns].to_parquet(buffer, index=False)
            arquivos[f"splits/{nome}.parquet"] = buffer.getvalue()
    metadata = copy.deepcopy(dict(dataset["metadata"]))
    metadata["extra_metadata"]["tcc_git_commit"] = commit
    metadata["column_descriptions"] = {
        c: d for c, d in metadata["column_descriptions"].items() if c in comuns
    }
    if set(metadata["column_descriptions"]) != set(comuns):
        faltam = sorted(set(comuns) - set(metadata["column_descriptions"]))
        raise ValueError(f"dataset {dataset['id']}: colunas sem descrição: {faltam}.")
    metadata.update(
        schema_version=1,
        splits=nomes,
        columns=comuns,
        row_count=sum(len(splits[n]) for n in nomes),
    )
    texto = json.dumps(metadata, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    arquivos["metadata.json"] = texto.encode("utf-8")
    return arquivos


def preparar_upload(
    adaptador: str,
    *,
    raiz: Path = Path("."),
    datasets_escolhidos: Sequence[str] | None = None,
    commit: str = "desconhecido",
    ablacao: str | None = None,
) -> list[Path]:
    """Grava, sem rede, uma pasta por dataset no layout que a tela de upload do webapp pede:
    `<id>/splits/<split>.parquet` e `<id>/metadata.json` (o nome da pasta é o id do dataset, por
    isso o id tem um segmento só). Relê e confere tudo contra o manifesto e repete os asserts de
    vazamento, como o `subir`. Idempotente: pasta igual é mantida; diferente é recusada. O envio é
    do autor, pelo webapp; depois, `registrar`. Saída em `dados/processados/plataforma_upload/`
    (fora do git), com `ablacao_<v>/` para a variante."""
    raiz = Path(raiz)
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    template = carregar_template(raiz / cfg["template"])
    manifesto = _ler_manifesto(raiz, adaptador, ablacao)
    if manifesto["template_sha256"] != template["sha256"]:
        raise ValueError("o template mudou depois da exportação: exporte de novo.")
    datasets = _datasets_do_disco(raiz, manifesto, cfg)
    tail_id = manifesto["dataset_tail_id"]
    verificar_datasets(
        datasets,
        template,
        n_tail_esperado=manifesto["datasets"][tail_id]["splits"]["test"]["linhas"],
        n_validacao_esperado=manifesto["ids_validacao"]["n"],
    )
    escolhidos = list(CHAVE_MANIFESTO) if not datasets_escolhidos else list(datasets_escolhidos)
    desconhecidos = sorted(set(escolhidos) - set(CHAVE_MANIFESTO))
    if desconhecidos:
        raise ValueError(f"dataset desconhecido {desconhecidos}; use {sorted(CHAVE_MANIFESTO)}.")
    base = raiz / DADOS_PROCESSADOS / PASTA_UPLOAD
    if ablacao is not None:
        base = base / f"ablacao_{ablacao}"
    planejado: dict[Path, dict[str, bytes]] = {}
    for chave in escolhidos:
        d = datasets[chave]
        if "/" in d["id"]:
            raise ValueError(
                f"id {d['id']!r} tem '/': o webapp usa o nome da pasta como id; use prefixo de "
                "um segmento só em `dados.*_prefixo`."
            )
        planejado[base / d["id"]] = _arquivos_da_pasta_de_upload(raiz, manifesto, d, commit)
    for pasta, arquivos in planejado.items():  # confere tudo antes de gravar qualquer uma
        if pasta.exists():
            existentes = {
                str(p.relative_to(pasta)): p.read_bytes() for p in pasta.rglob("*") if p.is_file()
            }
            if existentes != arquivos:
                raise FileExistsError(
                    f"{pasta} já existe e difere do que seria gravado (apague a pasta ou exporte "
                    "de novo); nada foi alterado."
                )
    for pasta, arquivos in planejado.items():
        for relativo, conteudo in arquivos.items():
            destino = pasta / relativo
            destino.parent.mkdir(parents=True, exist_ok=True)
            temporario = destino.with_name(f".{destino.name}.tmp")
            try:
                temporario.write_bytes(conteudo)
                os.replace(temporario, destino)
            finally:
                temporario.unlink(missing_ok=True)
        logger.info("pasta de upload %s pronta", pasta.name)
    return list(planejado)


# ── registrar os datasets no catálogo da Samsara ────────────────────────────────────────────────

ROTA_REGISTRO_DATASET = "/v1/datasets/ai-dataset"


def registrar_datasets(
    adaptador: str,
    *,
    raiz: Path = Path("."),
    env: Mapping[str, str] | None = None,
    transporte: Transporte | None = None,
    datasets_escolhidos: Sequence[str] | None = None,
    agora: Relogio | None = None,
    ablacao: str | None = None,
) -> list[str]:
    """Registra no catálogo (`POST /v1/datasets/ai-dataset`, `backend: S3Storage`) os datasets
    que o `subir` gravou no storage. O treino da API lê o dataset direto do storage pelo id; o
    registro serve ao catálogo e ao webapp (skill dharma-samsara-api, regra 7). 409 = já
    registrado (ok). Grava `registro_datasets_{adaptador}.json` só com ids e estado."""
    raiz = Path(raiz)
    env = os.environ if env is None else env
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    manifesto = _ler_manifesto(raiz, adaptador, ablacao)
    escolhidos = list(CHAVE_MANIFESTO) if not datasets_escolhidos else list(datasets_escolhidos)
    desconhecidos = sorted(set(escolhidos) - set(CHAVE_MANIFESTO))
    if desconhecidos:
        raise ValueError(f"dataset desconhecido {desconhecidos}; use {sorted(CHAVE_MANIFESTO)}.")
    amb = _ambiente_parcial(cfg, env, (*_VARIAVEIS_DO_STORAGE, *_VARIAVEIS_DA_SAMSARA))
    cliente = criar_cliente({**amb, "completo": True}, transporte, env=env)
    caminho = _pasta_treino(raiz, ablacao) / f"registro_datasets_{adaptador}.json"
    registro: dict[str, Any] = {"versao": 1, "adaptador": adaptador, "datasets": {}}
    if caminho.is_file():
        registro = json.loads(caminho.read_text(encoding="utf-8"))
    ids: list[str] = []
    for chave in escolhidos:
        ds_id = manifesto[CHAVE_MANIFESTO[chave]]
        corpo = {
            "ai_dataset_id": ds_id,
            "bucket": amb["bucket"],
            "region": amb["regiao"],
            "root_prefix": amb["root_prefix"],
            "backend": "S3Storage",
            "name": ds_id,
            "description": f"TCC entity matching, adaptador {adaptador}, dataset {chave}.",
        }
        status, resposta = cliente.requisitar("POST", ROTA_REGISTRO_DATASET, corpo)
        if status not in (200, 201, 409):
            detalhe = mascarar_infraestrutura(_resumir_detalhe(resposta, [], cliente), cfg, amb)
            raise ErroPlataforma(
                f"POST {ROTA_REGISTRO_DATASET} ({ds_id}) → HTTP {status}: {detalhe}",
                status,
                detalhe,
            )
        registro["datasets"][ds_id] = {
            "estado": "ja_registrado" if status == 409 else "registrado",
            "http": status,
            "registrado_em": _carimbo(agora),
        }
        _gravar_json_atomico(caminho, registro)
        ids.append(ds_id)
        logger.info("dataset %s: %s", ds_id, registro["datasets"][ds_id]["estado"])
    return ids


# ── payload, submissão e acompanhamento ─────────────────────────────────────────────────────────


class RunPreparado(NamedTuple):
    cfg: dict[str, Any]
    manifesto: dict[str, Any]
    amb: dict[str, Any]
    payload: dict[str, Any]
    rotulo: str
    tipo: str
    ablacao: str | None = None


def _rotulo_do_run(
    tipo: str,
    *,
    smoke: bool,
    retomar: bool,
    variante: str | None,
    conjunto: str | None,
    rodada: int,
) -> str:
    if tipo == "treino":
        return "treino" + ("-smoke" if smoke else "") + ("-retomada" if retomar else "")
    assert variante is not None and conjunto is not None
    nome = f"{conjunto.replace('_', '-')}-{variante.replace('_', '-')}"
    return f"{nome}{'-smoke' if smoke else ''}-r{rodada}"


def preparar_run(
    adaptador: str,
    tipo: str,
    *,
    raiz: Path,
    env: Mapping[str, str],
    exigir: bool,
    smoke: bool = False,
    retomar: bool = False,
    variante: str | None = None,
    conjunto: str | None = None,
    rodada: int = 1,
    ablacao: str | None = None,
) -> RunPreparado:
    """Monta e valida (allowlist de chaves) o payload de treino ou de inferência. Com `ablacao`,
    a config (nomes próprios) e o manifesto (SFT próprio) são os da variante."""
    if tipo not in TIPOS_DE_RUN:
        raise ValueError(f"tipo deve ser um de {TIPOS_DE_RUN}.")
    if tipo == "inferencia" and (variante is None or conjunto is None):
        raise ValueError("inferência exige variante e conjunto.")
    if tipo == "inferencia":
        assert variante is not None
        _metodo_da_variante(variante, ablacao)
    _validar_ablacao(ablacao)
    raiz = Path(raiz)
    cfg = carregar_config_da_variante(adaptador, ablacao, raiz / CONFIGS)
    template = carregar_template(raiz / cfg["template"])
    manifesto = _ler_manifesto(raiz, adaptador, ablacao)
    if manifesto["template_sha256"] != template["sha256"]:
        raise ValueError("o template mudou depois da exportação: exporte de novo.")
    amb = resolver_ambiente(cfg, env, exigir=exigir)
    if tipo == "treino":
        payload = montar_payload_treino(cfg, manifesto, amb, smoke=smoke, retomar=retomar)
    else:
        assert variante is not None and conjunto is not None
        payload = montar_payload_inferencia(
            cfg, manifesto, amb, variante=variante, conjunto=conjunto, smoke=smoke, rodada=rodada
        )
    validar_chaves_payload(payload)
    rotulo = _rotulo_do_run(
        tipo, smoke=smoke, retomar=retomar, variante=variante, conjunto=conjunto, rodada=rodada
    )
    return RunPreparado(cfg, manifesto, amb, payload, rotulo, tipo, ablacao)


def mascarar_infraestrutura(obj: Any, cfg: Mapping[str, Any], amb: Mapping[str, Any]) -> Any:
    """Troca por `<NOME_DA_VARIAVEL>` o que identifica a infraestrutura (bucket, prefixo, URL do
    proxy, organização) nos valores de texto. `censurar` já cobre as chaves de segredo."""
    nomes = cfg["ambiente"]
    trocas = [
        (str(amb[x]), f"<{nomes[x]}>")
        for x in _LOGICOS_DE_INFRAESTRUTURA
        if isinstance(amb.get(x), str) and amb[x] and not amb[x].startswith("<")
    ]
    trocas.sort(key=lambda par: len(par[0]), reverse=True)
    org = amb.get("organizacao")
    padrao = (
        re.compile(rf"(?<![A-Za-z0-9._-]){re.escape(org)}/")
        if isinstance(org, str) and org and not org.startswith("<")
        else None
    )

    def texto(valor: str) -> str:
        for original, marcador in trocas:
            valor = valor.replace(original, marcador)
        return padrao.sub(f"<{nomes['organizacao']}>/", valor) if padrao else valor

    def rec(o: Any) -> Any:
        if isinstance(o, Mapping):
            return {k: rec(v) for k, v in o.items()}
        if isinstance(o, list | tuple):
            return [rec(v) for v in o]
        return texto(o) if isinstance(o, str) else o

    return rec(obj)


def payload_versionavel(payload: Any, cfg: Mapping[str, Any], amb: Mapping[str, Any]) -> Any:
    return mascarar_infraestrutura(censurar(payload), cfg, amb)


def gravar_payload_censurado(raiz: Path, adaptador: str, run: RunPreparado) -> Path:
    """Grava a versão versionável do payload (sem segredo nem infraestrutura). Falha se algum
    segredo do payload real aparecer no texto."""
    versionavel = payload_versionavel(run.payload, run.cfg, run.amb)
    texto = json.dumps(versionavel, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if any(segredo in texto for segredo in _segredos_do_payload(run.payload)):
        raise ValueError("segredo do payload apareceu na versão censurada: nada foi gravado.")
    caminho = _pasta_treino(raiz, run.ablacao) / f"payload_{adaptador}_{run.rotulo}.json"
    _gravar_texto_atomico(caminho, texto)
    return caminho


def _registro_de_execucao(
    adaptador: str, run: RunPreparado, task_id: str, rota: str, smoke: bool, retomar: bool,
    manifesto_sha256: str, agora: Relogio | None,
) -> dict[str, Any]:  # fmt: skip
    versionavel = payload_versionavel(run.payload, run.cfg, run.amb)
    chaves = (
        ["dataset_sft_id"]
        if run.tipo == "treino"
        else [CONJUNTOS_INFERENCIA[run.payload["metadata"]["conjunto"]][0]]
    )
    manifesto = run.manifesto
    extras: dict[str, Any] = {} if run.ablacao is None else {"ablacao": run.ablacao}
    return {
        **extras,
        "versao": 1,
        "adaptador": adaptador,
        "tipo": run.tipo,
        "rotulo": run.rotulo,
        "rota": rota,
        "task_id": task_id,
        "enviado_em": _carimbo(agora),
        "smoke": smoke,
        "retomada": retomar,
        "tier": run.cfg["plataforma"]["tier"],
        "prioridade": run.payload["info_spec"]["priority"],
        "dharma_ai_tag_esperada": run.cfg["plataforma"]["dharma_ai_tag_esperada"],
        "dharma_ai_branch": run.payload["info_spec"].get("dharma_ai_branch"),
        "revision": run.cfg["modelo"]["revision"],
        # Sem `hf_token` no payload o worker baixa o modelo com o token dele (D3, ambiente_opcional)
        "hf_token_no_payload": "hf_token" in run.payload,
        "seed": run.cfg["treino"]["seed"],
        "data_seed": run.cfg["treino"]["data_seed"],
        "template_sha256": manifesto["template_sha256"],
        "manifesto_sha256": manifesto_sha256,
        "datasets": {manifesto[c]: manifesto["datasets"][manifesto[c]]["splits"] for c in chaves},
        "payload_censurado_sha256": _hash_json(versionavel),
        "payload_censurado": versionavel,
        "dry_run_valido": True,  # todo envio passa antes pelo dry run (submeter_run)
        # preenchidos pelo `acompanhar`: o que a plataforma registrou no status da task
        "status_final": None,
        "versoes_logadas": None,
        "tier_executado": None,
    }


def submeter_run(
    adaptador: str,
    tipo: str,
    *,
    raiz: Path = Path("."),
    env: Mapping[str, str] | None = None,
    transporte: Transporte | None = None,
    smoke: bool = False,
    retomar: bool = False,
    variante: str | None = None,
    conjunto: str | None = None,
    rodada: int = 1,
    dry_run: bool = False,
    agora: Relogio | None = None,
    ablacao: str | None = None,
) -> str | None:
    """Valida e envia o payload; devolve o task id (`None` no dry-run) e grava o registro.

    A versão censurada do payload é gravada antes do envio. Todo envio (treino, retomada e
    inferência) passa antes pelo dry run da API (`?dry_run=true`, verificado nas duas rotas em
    2026-12-01); `dry_run=True` para nele. Nunca grava segredo. Com `ablacao`, payload e registro
    ficam em `resultados/treino/ablacao_<v>/`.
    """
    raiz = Path(raiz)
    env = os.environ if env is None else env
    run = preparar_run(
        adaptador, tipo, raiz=raiz, env=env, exigir=True, smoke=smoke, retomar=retomar,
        variante=variante, conjunto=conjunto, rodada=rodada, ablacao=ablacao,
    )  # fmt: skip
    gravar_payload_censurado(raiz, adaptador, run)
    cliente = criar_cliente(run.amb, transporte, env=env)
    rota = ROTA_POR_TIPO[tipo]
    submeter(cliente, run.payload, rota=rota, dry_run=True)
    if dry_run:
        logger.info("dry-run de %s válido; nada enfileirado", rota)
        return None
    task_id = submeter(cliente, run.payload, rota=rota)
    assert task_id is not None
    _validar_id_task(task_id)
    registro = _registro_de_execucao(
        adaptador, run, task_id, rota, smoke, retomar,
        _sha_bytes(_caminho_manifesto(raiz, adaptador, run.ablacao)), agora,
    )  # fmt: skip
    destino = _pasta_treino(raiz, run.ablacao) / f"execucao_{adaptador}_{run.rotulo}_{task_id}.json"
    try:
        _gravar_json_atomico(destino, registro)
    except OSError as falha:
        raise ErroPlataforma(
            f"a task {task_id} foi enviada, mas o registro de execução falhou: {falha}"
        ) from falha
    logger.info("task %s enviada (%s)", task_id, run.rotulo)
    return task_id


def _atualizar_registro(
    raiz: Path, adaptador: str, task_id: str, campos: Mapping[str, Any]
) -> Path | None:
    # o task id é único na plataforma: acha o registro do modelo principal ou de uma variante
    try:
        caminho = _achar_registro(raiz, adaptador, task_id)
    except FileNotFoundError as falha:
        logger.warning("%s; nada atualizado", falha)
        return None
    registro = json.loads(caminho.read_text(encoding="utf-8"))
    registro.update(campos)
    _gravar_json_atomico(caminho, registro)
    return caminho


def acompanhar_run(
    adaptador: str,
    task_id: str,
    *,
    raiz: Path = Path("."),
    env: Mapping[str, str] | None = None,
    transporte: Transporte | None = None,
    dormir: Callable[[float], Any] = time.sleep,
    intervalo: float = 10.0,
    max_espera: float = 86_400.0,
    agora: Relogio | None = None,
) -> dict[str, Any]:
    """Espera o estado terminal da task e anota no registro de execução (se existir) o que a
    plataforma registrou: estado, tier em que rodou, versão da biblioteca (`metadata` do payload
    guardado na task) e a mensagem de erro. Bucket, prefixo e URL do proxy são mascarados."""
    env = os.environ if env is None else env
    cfg = carregar_config_do_adaptador(adaptador, Path(raiz) / CONFIGS)
    cliente = _cliente_da_samsara(cfg, env, transporte)
    final = acompanhar(cliente, task_id, dormir=dormir, intervalo=intervalo, max_espera=max_espera)
    campos = _campos_do_status(final, cfg, env, cliente, agora)
    _atualizar_registro(raiz, adaptador, task_id, campos)
    return final


def _campos_do_status(
    final: Mapping[str, Any],
    cfg: Mapping[str, Any],
    env: Mapping[str, str],
    cliente: ClienteSamsara,
    agora: Relogio | None,
) -> dict[str, Any]:
    """Campos do status terminal que vão para o registro versionado (sem segredo nem infra)."""
    amb = resolver_ambiente(cfg, env, exigir=False)

    def limpo(valor: Any) -> str | None:
        if valor is None or valor == "":
            return None
        texto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
        for segredo in sorted(cliente.segredos(), key=len, reverse=True):
            texto = texto.replace(segredo, CENSURA)
        return str(mascarar_infraestrutura(texto, cfg, amb))[:500]

    payload = final.get("payload")
    metadata = payload.get("metadata") if isinstance(payload, Mapping) else None
    versao = metadata.get("dharma_ai_version") if isinstance(metadata, Mapping) else None
    branch = final.get("dharma_ai_branch")
    return {
        "status_final": str(final.get("status", "")).upper(),
        "terminou_em": _carimbo(agora),
        "tier_executado": final.get("compute"),
        "versoes_logadas": (
            {"dharma_ai_version": versao, "dharma_ai_branch": branch}
            if versao is not None or branch is not None
            else None
        ),
        "mensagem_final": limpo(final.get("message")),
        "erro_final": limpo(final.get("error_detail")),
    }


# ── exportar-run (curvas do trainer_state.json; sem ClearML) ────────────────────────────────────


def _param_omitido(chave: str, valor: Any) -> bool:
    """Parâmetro que não deve ir para um arquivo versionado: segredo, URL ou infraestrutura."""
    c = chave.lower()
    if _chave_sensivel(chave) or any(p in c for p in ("token", "password", "bucket", "prefix")):
        return True
    if any(p in c for p in ("host", "server", "uri", "url", "endpoint")):
        return True
    return isinstance(valor, str) and "://" in valor


# (chave do log_history do Trainer do HF, título, série) das curvas exportadas
_CURVAS_DO_TRAINER = (
    ("loss", "Loss", "train"),
    ("eval_loss", "Loss", "val"),
    ("learning_rate", "Optimizer", "learning_rate"),
)


def _hiperparametros_do_registro(registro: Mapping[str, Any] | None) -> dict[str, Any]:
    """Hiperparâmetros e LoRA do payload censurado do registro (só escalares, sem infra)."""
    if registro is None:
        return {}
    tc = registro.get("payload_censurado", {}).get("trainer_configuration", {})
    pares = list(tc.get("training_hyperparameters", {}).items())
    pares += [
        (f"lora_{k}", v)
        for k, v in tc.get("trainable_parameters", {}).get("configuration", {}).items()
    ]
    return {
        str(k): ("<omitido>" if _param_omitido(str(k), v) else v)
        for k, v in sorted(pares)
        if isinstance(v, str | int | float | bool)
    }


def exportar_run(
    adaptador: str,
    task_id: str,
    *,
    trainer_state: Path,
    raiz: Path = Path("."),
    agora: Relogio | None = None,
    ablacao: str | None = None,
) -> tuple[Path, Path]:
    """Curvas de perda e de learning rate do `trainer_state.json` do run (baixado do checkpoint em
    `models/<model_id>/revisions/checkpoint-N/` pelo autor) ->
    `resultados/treino/curvas_{adaptador}_{task_id}.csv` e `run_{adaptador}_{task_id}.json`.
    Sem ClearML (a produção falha com o monitor; skill dharma-samsara-api, 2026-12-01). `task_id`
    é o da Samsara; estado, versão da biblioteca e tier vêm do registro de execução (anotados pelo
    `acompanhar`). Sem segredo, URL, bucket nem linha de dado. Com `ablacao`, grava em
    `resultados/treino/ablacao_<v>/`. Sem rede.
    """
    _validar_id_task(task_id)
    _validar_ablacao(ablacao)
    trainer_state = Path(trainer_state)
    try:
        estado = json.loads(trainer_state.read_text(encoding="utf-8"))
    except ValueError as falha:
        raise ValueError(f"{trainer_state.name} não é JSON (use o trainer_state.json).") from falha
    historico = estado.get("log_history") if isinstance(estado, dict) else None
    if not isinstance(historico, list):
        raise ValueError(f"{trainer_state.name} sem `log_history`: não é um trainer_state.json.")
    linhas: list[dict[str, Any]] = []
    for item in historico:
        if not isinstance(item, Mapping) or not _eh_int(item.get("step")):
            continue
        for chave, titulo, serie in _CURVAS_DO_TRAINER:
            valor = item.get(chave)
            if (
                isinstance(valor, int | float)
                and not isinstance(valor, bool)
                and math.isfinite(valor)
            ):
                linhas.append(
                    {"titulo": titulo, "serie": serie, "passo": item["step"], "valor": valor}
                )
    curvas = pd.DataFrame(linhas, columns=["titulo", "serie", "passo", "valor"])
    if not (curvas["titulo"] == "Loss").any():
        raise ValueError(f"{trainer_state.name}: nenhuma perda (`loss`/`eval_loss`) no histórico.")

    validacao = curvas[(curvas["titulo"] == "Loss") & (curvas["serie"] == "val")]
    menor = None
    if not validacao.empty:
        linha = validacao.loc[validacao["valor"].idxmin()]
        menor = {
            "serie": "Loss/val",
            "passo": float(linha["passo"]),
            "valor": float(linha["valor"]),
        }
    try:
        registro: dict[str, Any] | None = json.loads(
            _achar_registro(raiz, adaptador, task_id).read_text(encoding="utf-8")
        )
    except FileNotFoundError:
        logger.warning("task %s sem registro de execução: estado e versão ficam nulos", task_id)
        registro = None
    reg = registro or {}
    versoes = reg.get("versoes_logadas") or {}
    melhor = estado.get("best_model_checkpoint")
    resumo = {
        "versao": 2,
        "adaptador": adaptador,
        "task_id": task_id,
        "fonte_curvas": "trainer_state.json",
        "trainer_state_sha256": _sha_bytes(trainer_state),
        "status": reg.get("status_final"),
        "versao_dharma_ai": versoes.get("dharma_ai_version"),
        "gpu_registrada": reg.get("tier_executado"),
        "menor_loss_de_validacao": menor,
        # só o nome da pasta: o caminho completo é do pod (pode trazer prefixo do storage)
        "melhor_checkpoint": Path(str(melhor)).name if melhor else None,
        "melhor_metrica": estado.get("best_metric"),
        "passos_totais": estado.get("global_step"),
        "pontos_por_serie": {
            f"{t}/{s}": int(n) for (t, s), n in curvas.groupby(["titulo", "serie"]).size().items()
        },
        "hiperparametros": _hiperparametros_do_registro(registro),
        "exportado_em": _carimbo(agora),
    }
    pasta = _pasta_treino(raiz, ablacao)
    caminho_csv = pasta / f"curvas_{adaptador}_{task_id}.csv"
    caminho_json = pasta / f"run_{adaptador}_{task_id}.json"
    _gravar_csv_atomico(caminho_csv, curvas.sort_values(["titulo", "serie", "passo"]))
    _gravar_json_atomico(caminho_json, resumo)
    return caminho_csv, caminho_json


# ── tokens-ab: ids das letras no tokenizer real (D10) ───────────────────────────────────────────


def ids_das_letras(caminho_tokenizer: Path, template: Mapping[str, Any]) -> dict[str, Any]:
    """Ids das letras do template (`match`, depois `nao_match`) no `model.vocab` do
    `tokenizer.json` do Hub, para `inferencia.allowed_token_ids`. Estar no vocabulário como
    entrada própria prova que cada letra é UM token; que ela é também o primeiro token da resposta
    (depois do cabeçalho do assistente) o smoke confirma. Sem rede: o arquivo vem do autor."""
    caminho = Path(caminho_tokenizer)
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except ValueError as falha:
        raise ValueError(f"{caminho.name} não é JSON: use o tokenizer.json do Hub.") from falha
    modelo = dados.get("model") if isinstance(dados, dict) else None
    vocab = modelo.get("vocab") if isinstance(modelo, dict) else None
    if not isinstance(vocab, dict) or not vocab:
        raise ValueError(
            f"{caminho.name} sem `model.vocab`: use o tokenizer.json do Hub (BPE do Llama 3)."
        )
    letras = [str(template["rotulos"]["match"]), str(template["rotulos"]["nao_match"])]
    faltam = [letra for letra in letras if letra not in vocab]
    if faltam:
        raise ValueError(
            f"letra(s) {faltam} fora do vocabulário como token único: o score por amostragem "
            "exige um token por letra (ADR-0019)."
        )
    ids = [int(vocab[letra]) for letra in letras]
    _validar_token_ids(ids, "ids das letras")
    return {
        "allowed_token_ids": ids,
        "letras": letras,
        "tokenizer_sha256": _sha_bytes(caminho),
        "tamanho_vocabulario": len(vocab),
    }


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────

SUBCOMANDOS = (
    "exportar",
    "subir",
    "payload",
    "submeter",
    "acompanhar",
    "retomar",
    "predizer",
    "importar",
    "congelar-limiar",
    "exportar-run",
    "tokens-ab",
    "registrar",
    "baixar",
    "preparar-upload",
)
# Subcomandos que aceitam `--ablacao <v>` (`acompanhar` e `baixar` acham o registro pelo task id).
_COM_ABLACAO = (
    "exportar",
    "subir",
    "registrar",
    "preparar-upload",
    "payload",
    "submeter",
    "retomar",
    "predizer",
    "importar",
    "congelar-limiar",
    "exportar-run",
)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Script 05: Cross-Encoder na plataforma Dharma-AI (spec 003). `subir` e "
        "`baixar` rodam em ambiente isolado (dharma-ai); `submeter`, `retomar`, `acompanhar`, "
        "`registrar` e `predizer --enviar` falam com a Samsara pelo proxy (VPN e login); os "
        "demais, sem rede."
    )
    sub = p.add_subparsers(dest="comando")
    for nome in SUBCOMANDOS:
        sp = sub.add_parser(nome)
        sp.add_argument("--adaptador", choices=ADAPTADORES, required=True)
        if nome in ("importar", "congelar-limiar", "predizer"):
            sp.add_argument("--variante", choices=sorted(METODO_POR_VARIANTE), required=True)
        if nome in ("importar", "predizer"):
            sp.add_argument("--conjunto", choices=sorted(CONJUNTOS_INFERENCIA), required=True)
        if nome == "importar":
            sp.add_argument("--saida", type=Path, required=True, help="parquet da inferência")
        if nome == "congelar-limiar":
            sp.add_argument("--data", required=True, help="AAAA-MM-DD")
        if nome == "subir":
            sp.add_argument("--so-verificar", action="store_true", help="só a parte local")
        if nome in ("subir", "registrar", "preparar-upload"):
            sp.add_argument("--dataset", action="append", choices=sorted(CHAVE_MANIFESTO))
        if nome in ("payload", "submeter", "retomar", "predizer"):
            sp.add_argument("--smoke", action="store_true")
        if nome in ("submeter", "retomar", "predizer"):
            sp.add_argument(
                "--dry-run", action="store_true", help="só o dry run da API (nada enfileirado)"
            )
        if nome == "predizer":
            sp.add_argument("--rodada", type=int, default=1)
            sp.add_argument("--enviar", action="store_true", help="envia (sem: só grava o payload)")
        if nome in ("acompanhar", "exportar-run", "baixar"):
            sp.add_argument("--task-id", required=True, help="id da task na Samsara")
        if nome == "exportar-run":
            sp.add_argument(
                "--trainer-state", type=Path, required=True,
                help="trainer_state.json do checkpoint do run (baixado do storage)",
            )  # fmt: skip
        if nome == "acompanhar":
            sp.add_argument("--intervalo", type=float, default=10.0)
            sp.add_argument("--max-espera", type=float, default=86_400.0)
        if nome in _COM_ABLACAO:
            sp.add_argument(
                "--ablacao",
                choices=VARIANTES_ABLACAO,
                default=None,
                help="variante da ablação (configs/finetuning_<adaptador>_ablacao_<v>.yaml)",
            )
        if nome == "tokens-ab":
            sp.add_argument("--tokenizer", type=Path, required=True, help="tokenizer.json do Hub")
    return p


def main(argv: Sequence[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.comando is None:
        parser.error("informe um subcomando (" + ", ".join(SUBCOMANDOS) + ").")
    raiz = Path(".")
    a = args.adaptador
    v = getattr(args, "ablacao", None)
    if args.comando == "exportar":
        exportar(a, ablacao=v)
    elif args.comando == "importar":
        importar(a, args.conjunto, args.variante, args.saida, ablacao=v)
    elif args.comando == "congelar-limiar":
        congelar_limiar(a, args.variante, args.data, ablacao=v)
    elif args.comando == "subir":
        subir(a, so_verificar=args.so_verificar, datasets_escolhidos=args.dataset,
              commit=_commit_git(raiz), ablacao=v)  # fmt: skip
    elif args.comando == "payload":
        run = preparar_run(
            a, "treino", raiz=raiz, env=os.environ, exigir=False, smoke=args.smoke, ablacao=v
        )
        print(gravar_payload_censurado(raiz, a, run))
    elif args.comando in ("submeter", "retomar"):
        task_id = submeter_run(
            a, "treino", smoke=args.smoke, retomar=args.comando == "retomar",
            dry_run=getattr(args, "dry_run", False), ablacao=v,
        )  # fmt: skip
        if task_id:
            print(task_id)
    elif args.comando == "predizer":
        if args.enviar or args.dry_run:
            task_id = submeter_run(
                a, "inferencia", smoke=args.smoke, variante=args.variante,
                conjunto=args.conjunto, rodada=args.rodada, dry_run=args.dry_run, ablacao=v,
            )  # fmt: skip
            if task_id:
                print(task_id)
        else:
            run = preparar_run(
                a, "inferencia", raiz=raiz, env=os.environ, exigir=False, smoke=args.smoke,
                variante=args.variante, conjunto=args.conjunto, rodada=args.rodada, ablacao=v,
            )  # fmt: skip
            print(gravar_payload_censurado(raiz, a, run))
    elif args.comando == "acompanhar":
        final = acompanhar_run(
            a, args.task_id, intervalo=args.intervalo, max_espera=args.max_espera
        )
        print(final.get("status"))
    elif args.comando == "tokens-ab":
        cfg = carregar_config_do_adaptador(a, raiz / CONFIGS)
        r = ids_das_letras(args.tokenizer, carregar_template(raiz / cfg["template"]))
        print(json.dumps(r, ensure_ascii=False, indent=2))
        print(f"inferencia.allowed_token_ids: {r['allowed_token_ids']}  # confirmar no smoke")
    elif args.comando == "preparar-upload":
        for pasta in preparar_upload(
            a, datasets_escolhidos=args.dataset, commit=_commit_git(raiz), ablacao=v
        ):
            print(pasta)
    elif args.comando == "registrar":
        for ds_id in registrar_datasets(a, datasets_escolhidos=args.dataset, ablacao=v):
            print(ds_id)
    elif args.comando == "baixar":
        print(baixar(a, args.task_id))
    else:  # exportar-run
        csv, resumo = exportar_run(a, args.task_id, trainer_state=args.trainer_state, ablacao=v)
        print(csv)
        print(resumo)


if __name__ == "__main__":
    main()
