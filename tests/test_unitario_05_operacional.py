"""
test_unitario_05_operacional.py — Camada 1: ajustes do 05 para o dia em que a VPN sair (plano de
2026-12-01, `docs/plano_treino_vpn_2026-12-01.md`).

1. `hf_token` opcional (`ambiente_opcional`): o worker pode já ter o token do Hugging Face (D3, não
   confirmado). Ausente, o `hf_token` some do payload; presente, vai como antes. Só ele pode ser
   opcional (DTOs da v0.5.10: `hf_token: Optional`); o restante do ambiente segue obrigatório.
2. Overlay da ablação (spec 004 RF3; desenho da Entrega 2): a variante `sem_sintetico` herda TUDO
   da config do adaptador e só pode mudar `saida.model_id_sufixo`, `saida.run_name` e
   `fonte_sintetica.incluir` (hiperparâmetros, seeds, template e validação idênticos).
3. Ids das letras no tokenizer real (`tokens-ab`): lidos do `model.vocab` do `tokenizer.json`.
"""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest
import yaml
from test_unitario_05_finetuning import _ROOT, f

OVERLAY = "finetuning_pxp_ablacao_sem_sintetico.yaml"
CAMPOS_DA_VARIANTE = (
    ("saida", "model_id_sufixo"),
    ("saida", "run_name"),
    ("fonte_sintetica", "incluir"),
)


@pytest.fixture
def cfg():
    return f.carregar_config(_ROOT / "configs" / "finetuning_pxp.yaml")


@pytest.fixture
def cfg_pronta(cfg):
    cfg["modelo"]["revision"] = "0" * 40
    cfg["inferencia"]["allowed_token_ids"] = [32, 33]
    return cfg


# ── config real: só os campos operacionais autorizados ──────────────────────────────────────────


# ── hf_token opcional ───────────────────────────────────────────────────────────────────────────


# ── overlay da ablação ──────────────────────────────────────────────────────────────────────────


def _sem_campos_da_variante(cfg: dict) -> dict:
    copia = copy.deepcopy(cfg)
    for secao, campo in CAMPOS_DA_VARIANTE:
        copia[secao].pop(campo)
    return copia


def test_overlay_real_so_muda_os_tres_campos_permitidos():
    configs = _ROOT / "configs"
    base = f.carregar_config_do_adaptador("pxp", configs)
    variante = f.carregar_config_da_variante("pxp", "sem_sintetico", configs)
    assert variante["fonte_sintetica"]["incluir"] is False
    for secao, campo in CAMPOS_DA_VARIANTE:
        assert variante[secao][campo] != base[secao][campo], campo
    # hiperparâmetros, seeds, template, modelo, tier, inferência e dados: idênticos
    assert _sem_campos_da_variante(variante) == _sem_campos_da_variante(base)


def test_sem_ablacao_e_a_propria_config_do_adaptador():
    configs = _ROOT / "configs"
    assert f.carregar_config_da_variante("pxp", None, configs) == f.carregar_config_do_adaptador(
        "pxp", configs
    )


def _configs_com_overlay(tmp_path: Path, mutar=None) -> Path:
    configs = tmp_path / "configs"
    configs.mkdir(parents=True)
    shutil.copy(_ROOT / "configs" / "finetuning_pxp.yaml", configs)
    overlay = yaml.safe_load((_ROOT / "configs" / OVERLAY).read_text("utf-8"))
    if mutar is not None:
        mutar(overlay)
    (configs / OVERLAY).write_text(yaml.safe_dump(overlay, allow_unicode=True), "utf-8")
    return configs


@pytest.mark.parametrize(
    "secao, campos",
    [
        ("treino", {"seed": 7}),
        ("treino", {"hiperparametros": {"learning_rate": 0.001}}),
        ("saida", {"experiment_name": "outro"}),
        ("saida", {"tags": ["x"]}),
        ("inferencia", {"k": 8}),
        ("modelo", {"revision": "1" * 40}),
        ("fonte_sintetica", {"caminho": "outro.parquet"}),
        ("fonte_tail", {"outra": 1}),
    ],
)
def test_overlay_recusa_qualquer_campo_fora_dos_tres(tmp_path, secao, campos):
    def mutar(o):
        o["sobrescreve"].setdefault(secao, {}).update(campos)

    configs = _configs_com_overlay(tmp_path, mutar)
    with pytest.raises(ValueError, match="não pode sobrescrever"):
        f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


@pytest.mark.parametrize("campo", ["model_id_sufixo", "run_name"])
def test_overlay_recusa_nome_igual_ou_que_contem_o_da_base(tmp_path, campo):
    """O `importar` aceita o adaptador se o sufixo aparece no `lora_path`: um nome que contém o
    outro deixaria a saída de uma variante passar como a da outra."""
    base = yaml.safe_load((_ROOT / "configs" / "finetuning_pxp.yaml").read_text("utf-8"))
    for novo in (base["saida"][campo], base["saida"][campo] + "-sint"):

        def mutar(o, novo=novo):
            o["sobrescreve"]["saida"][campo] = novo

        configs = _configs_com_overlay(tmp_path / novo.replace("/", "_"), mutar)
        with pytest.raises(ValueError, match="contém"):
            f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


@pytest.mark.parametrize("campo", ["model_id_sufixo", "run_name"])
def test_overlay_exige_os_dois_nomes_proprios(tmp_path, campo):
    configs = _configs_com_overlay(tmp_path, lambda o: o["sobrescreve"]["saida"].pop(campo))
    with pytest.raises(ValueError, match=campo):
        f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


@pytest.mark.parametrize(
    "mutar, erro",
    [
        (lambda o: o.update(base="configs/outra.yaml"), "base"),
        (lambda o: o.update(ablacao="sem_tail"), "ablacao"),  # overlay de outra variante
        (lambda o: o.update(extra=1), "exatamente"),
        (lambda o: o.pop("sobrescreve"), "exatamente"),
    ],
)
def test_overlay_com_cabecalho_invalido_aborta(tmp_path, mutar, erro):
    configs = _configs_com_overlay(tmp_path, mutar)
    with pytest.raises(ValueError, match=erro):
        f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


def test_variante_desconhecida_ou_overlay_ausente(tmp_path):
    with pytest.raises(ValueError, match="sem_sintetico"):
        f.carregar_config_da_variante("pxp", "sem_xyz", _ROOT / "configs")
    configs = tmp_path / "configs"
    configs.mkdir()
    shutil.copy(_ROOT / "configs" / "finetuning_pxp.yaml", configs)
    with pytest.raises(FileNotFoundError, match="ablacao"):
        f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


def test_overlay_que_quebra_a_config_e_validado_como_ela(tmp_path):
    configs = _configs_com_overlay(
        tmp_path, lambda o: o["sobrescreve"]["fonte_sintetica"].update(incluir="sim")
    )
    with pytest.raises(ValueError, match="incluir"):
        f.carregar_config_da_variante("pxp", "sem_sintetico", configs)


# ── ids das letras no tokenizer real ────────────────────────────────────────────────────────────


@pytest.fixture
def template():
    return f.carregar_template(_ROOT / "configs" / "template_prompt_pxp.yaml")


def _tokenizer(tmp_path: Path, conteudo) -> Path:
    caminho = tmp_path / "tokenizer.json"
    caminho.write_text(json.dumps(conteudo), "utf-8")
    return caminho


def test_ids_das_letras_vem_do_vocabulario_na_ordem_match_nao_match(tmp_path, template):
    vocab = {"!": 0, "A": 32, "B": 33, "ĠA": 362, "ĠB": 426}
    caminho = _tokenizer(tmp_path, {"model": {"type": "BPE", "vocab": vocab}, "added_tokens": []})
    r = f.ids_das_letras(caminho, template)
    assert r["allowed_token_ids"] == [32, 33] and r["letras"] == ["A", "B"]
    assert len(r["tokenizer_sha256"]) == 64 and r["tamanho_vocabulario"] == 5


@pytest.mark.parametrize(
    "conteudo, erro",
    [
        ({"model": {"type": "BPE", "vocab": {"A": 32, "ĠB": 426}}}, "token único"),
        ({"model": {"type": "WordPiece"}}, "model.vocab"),
        ([1, 2], "model.vocab"),
    ],
)
def test_tokenizer_sem_as_letras_ou_sem_vocabulario_aborta(tmp_path, template, conteudo, erro):
    with pytest.raises(ValueError, match=erro):
        f.ids_das_letras(_tokenizer(tmp_path, conteudo), template)


def test_tokenizer_que_nao_e_json_aborta(tmp_path, template):
    caminho = tmp_path / "tokenizer.json"
    caminho.write_text("não é json", "utf-8")
    with pytest.raises(ValueError, match="JSON"):
        f.ids_das_letras(caminho, template)


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────


def test_cli_tokens_ab_imprime_os_ids(tmp_path, monkeypatch, capsys):
    vocab = {"A": 32, "B": 33}
    caminho = _tokenizer(tmp_path, {"model": {"type": "BPE", "vocab": vocab}})
    monkeypatch.chdir(_ROOT)
    f.main(["tokens-ab", "--adaptador", "pxp", "--tokenizer", str(caminho)])
    saida = capsys.readouterr().out
    assert "inferencia.allowed_token_ids: [32, 33]" in saida
