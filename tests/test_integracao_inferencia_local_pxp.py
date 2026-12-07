"""
test_integracao_inferencia_local_pxp.py — backends reais do plano de inferência local.

Usam as bibliotecas de verdade (torch, transformers, PEFT, mlx-lm) sobre um Qwen3.5 minúsculo de
pesos aleatórios criado na hora (CPU, ~0,3 M de parâmetros, sem rede nem pesos do projeto). O que
isto protege: o adaptador de fato altera a saída (o risco silencioso do PEFT), o layout errado
falha alto, o mesclado reproduz o não mesclado, o registro por par é retomável, e o MLX produz os
mesmos logits que o transformers. Pulam sozinhos se o grupo `inferencia-local` não estiver
instalado (`uv sync --group dev --group inferencia-local`).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")
peft = pytest.importorskip("peft")
safetensors_torch = pytest.importorskip("safetensors.torch")

_RAIZ = Path(__file__).resolve().parent.parent
_SCRIPT = _RAIZ / "scripts" / "inferencia_local_pxp.py"

IDS = [1, 5, 9, 33, 70, 12, 3, 8]
OUTROS_IDS = [4, 4, 100, 7, 32, 2]


@pytest.fixture(scope="module")
def M():
    spec = importlib.util.spec_from_file_location("inferencia_local_pxp_integracao", _SCRIPT)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _config_minuscula() -> transformers.Qwen3_5Config:
    texto = {
        "hidden_size": 64,
        "intermediate_size": 128,
        "num_hidden_layers": 4,
        "layer_types": ["linear_attention"] * 3 + ["full_attention"],
        "num_attention_heads": 4,
        "num_key_value_heads": 2,
        "head_dim": 16,
        "linear_key_head_dim": 8,
        "linear_value_head_dim": 8,
        "linear_num_key_heads": 2,
        "linear_num_value_heads": 2,
        "linear_conv_kernel_dim": 4,
        "full_attention_interval": 4,
        "vocab_size": 300,
        "max_position_embeddings": 512,
        "mtp_num_hidden_layers": 0,
        "eos_token_id": 5,
        "tie_word_embeddings": True,
        "rope_parameters": {
            "rope_type": "default",
            "rope_theta": 10000.0,
            "partial_rotary_factor": 0.25,
            "mrope_interleaved": True,
            "mrope_section": [1, 1, 2],
        },
    }
    visao = {
        "depth": 1,
        "hidden_size": 32,
        "intermediate_size": 64,
        "num_heads": 2,
        "out_hidden_size": 64,
    }
    return transformers.Qwen3_5Config(
        text_config=texto, vision_config=visao, tie_word_embeddings=True
    )


ALVOS = ["in_proj_z", "o_proj", "q_proj", "down_proj", "out_proj", "v_proj", "in_proj_qkv"]


@pytest.fixture(scope="module")
def pasta_base(tmp_path_factory) -> Path:
    torch.manual_seed(0)
    destino = tmp_path_factory.mktemp("base_minuscula")
    modelo = transformers.Qwen3_5ForConditionalGeneration(_config_minuscula())
    modelo.save_pretrained(str(destino))
    return destino


def _salvar_adaptador(pasta_base: Path, destino: Path, *, b_aleatorio: bool = True) -> Path:
    torch.manual_seed(1)
    base = transformers.Qwen3_5ForConditionalGeneration.from_pretrained(
        str(pasta_base), dtype=torch.float32
    )
    config = peft.LoraConfig(r=4, lora_alpha=8, target_modules=ALVOS, lora_dropout=0.0)
    com_lora = peft.get_peft_model(base, config)
    if b_aleatorio:
        for nome, parametro in com_lora.named_parameters():
            if "lora_B" in nome:
                torch.nn.init.normal_(parametro, std=0.5)
    com_lora.save_pretrained(str(destino))
    return destino


@pytest.fixture(scope="module")
def pasta_adaptador(pasta_base, tmp_path_factory) -> Path:
    return _salvar_adaptador(pasta_base, tmp_path_factory.mktemp("adaptador"))


@pytest.fixture(scope="module")
def backend_com(M, pasta_base, pasta_adaptador):
    return M.BackendTransformers(pasta_base, pasta_adaptador, dispositivo="cpu", dtype="float32")


@pytest.fixture(scope="module")
def backend_base(M, pasta_base):
    return M.BackendTransformers(pasta_base, None, dispositivo="cpu", dtype="float32")


# ── adaptador de fato aplicado ──────────────────────────────────────────────────────────────────


def test_layout_do_adaptador_e_multimodal(M, pasta_adaptador):
    chaves = M.chaves_do_adaptador(pasta_adaptador / "adapter_model.safetensors")
    assert M.layout_do_adaptador(chaves) == "multimodal"


def test_adaptador_entrou_e_muda_a_saida(backend_com, backend_base):
    assert backend_com.diagnostico["n_modulos"] > 0
    com = backend_com.logits(IDS)
    base = backend_base.logits(IDS)
    sem = backend_com.logits(IDS, sem_adaptador=True)
    assert com.shape == (300,)
    assert not np.allclose(com, base, atol=1e-3)  # o adaptador faz diferença
    np.testing.assert_allclose(sem, base, atol=1e-5)  # desligado, volta a ser a base


def test_logits_so_do_ultimo_token_igual_ao_forward_completo(backend_com):
    entrada = torch.tensor([IDS])
    with torch.inference_mode():
        completo = backend_com.modelo(input_ids=entrada, use_cache=False).logits[0, -1].numpy()
    np.testing.assert_allclose(backend_com.logits(IDS), completo, atol=1e-5)


def test_adaptador_com_chaves_trocadas_falha_alto(M, pasta_base, pasta_adaptador, tmp_path):
    """Chave que o PEFT não casa: ele só avisa e o lora_B fica zerado; o backend tem de recusar."""
    adulterado = tmp_path / "adulterado"
    adulterado.mkdir()
    for arquivo in pasta_adaptador.iterdir():
        (adulterado / arquivo.name).write_bytes(arquivo.read_bytes())
    pesos = safetensors_torch.load_file(str(adulterado / "adapter_model.safetensors"))
    trocados = {
        k.replace("layers.0.", "layers.99.") if "layers.0." in k else k: v for k, v in pesos.items()
    }
    safetensors_torch.save_file(trocados, str(adulterado / "adapter_model.safetensors"))
    with pytest.raises(M.ErroInferenciaLocal, match="não aplicado"):
        M.BackendTransformers(pasta_base, adulterado, dispositivo="cpu", dtype="float32")


def test_mesclado_reproduz_o_nao_mesclado(M, pasta_base, pasta_adaptador, tmp_path):
    local = M.BackendTransformers(pasta_base, pasta_adaptador, dispositivo="cpu", dtype="float32")
    esperado = local.logits(OUTROS_IDS)
    tokenizador = type("T", (), {"save_pretrained": lambda self, d: None})()
    local.mesclar_e_salvar(tmp_path / "mesclado", tokenizador)
    mesclado = M.BackendTransformers(
        tmp_path / "mesclado", None, dispositivo="cpu", dtype="float32"
    )
    np.testing.assert_allclose(mesclado.logits(OUTROS_IDS), esperado, atol=1e-4)


# ── registro por par com backend real, retomável ───────────────────────────────────────────────


def _ids_por_par() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_par": ["p1", "p2"],
            "ids": [IDS, OUTROS_IDS],
            "n_tokens_entrada": [len(IDS), len(OUTROS_IDS)],
            "sha256_ids": ["a", "b"],
        }
    )


def test_inferir_grava_um_registro_por_par_e_retoma(M, backend_com, tmp_path):
    caminho = tmp_path / "logits.jsonl"
    kwargs = dict(conjunto="validacao", variante="L1", caminho_jsonl=caminho, hash_exec="h1")
    assert M.inferir(backend_com, _ids_por_par(), **kwargs) == 2
    assert M.inferir(backend_com, _ids_por_par(), **kwargs) == 0  # nada a refazer
    registros = [json.loads(linha) for linha in caminho.read_text().splitlines()]
    assert [r["id_par"] for r in registros] == ["p1", "p2"]
    for r in registros:
        assert 0.0 <= r["score"] <= 1.0
        assert 0.0 < r["massa_ab"] <= 1.0
        assert r["latencia_s"] >= 0.0
    # o score do registro é o do backend, calculado a partir do vocabulário inteiro
    v = backend_com.logits(IDS)
    assert registros[0]["score"] == pytest.approx(float(M.score_ab(v[32], v[33])), abs=1e-6)


# ── MLX: mesmos logits que o transformers ───────────────────────────────────────────────────────


def _tokenizador_minusculo(destino: Path) -> None:
    from tokenizers import Tokenizer, models, pre_tokenizers

    vocabulario = {f"t{i}": i for i in range(300)}
    ferramenta = Tokenizer(models.WordLevel(vocabulario, unk_token="t0"))
    ferramenta.pre_tokenizer = pre_tokenizers.Whitespace()
    rapido = transformers.PreTrainedTokenizerFast(tokenizer_object=ferramenta, unk_token="t0")
    rapido.save_pretrained(str(destino))


@pytest.fixture(scope="module")
def pasta_mesclada(M, pasta_base, pasta_adaptador, tmp_path_factory) -> Path:
    destino = tmp_path_factory.mktemp("mesclado_mlx")
    local = M.BackendTransformers(pasta_base, pasta_adaptador, dispositivo="cpu", dtype="float32")
    local.mesclar_e_salvar(destino, type("T", (), {"save_pretrained": lambda self, d: None})())
    _tokenizador_minusculo(destino)
    return destino


def test_mlx_bf16_concorda_com_o_transformers(M, pasta_mesclada, tmp_path):
    pytest.importorskip("mlx_lm")
    local = M.BackendTransformers(pasta_mesclada, None, dispositivo="cpu", dtype="float32")
    esperado = local.logits(IDS)
    M.converter_para_mlx(pasta_mesclada, tmp_path / "mlx_bf16")
    obtido = M.BackendMLX(tmp_path / "mlx_bf16").logits(IDS)
    assert obtido.shape == esperado.shape
    # bf16 tem ~3 dígitos; o que importa é a ordem e a diferença A-B
    assert abs((obtido[32] - obtido[33]) - (esperado[32] - esperado[33])) < 0.1
    assert int(np.argmax(obtido)) == int(np.argmax(esperado))


def test_mlx_quantizado_roda_e_devolve_o_vocabulario_inteiro(M, pasta_mesclada, tmp_path):
    pytest.importorskip("mlx_lm")
    M.converter_para_mlx(pasta_mesclada, tmp_path / "mlx_q8", bits=8)
    logits = M.BackendMLX(tmp_path / "mlx_q8").logits(IDS)
    assert logits.shape == (300,)
    assert np.isfinite(logits).all()
