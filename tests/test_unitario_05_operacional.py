"""
test_unitario_05_operacional.py — Camada 1: ajustes do 05 para o dia em que a VPN sair (plano de
2026-12-01, `docs/plano_treino_vpn_2026-12-01.md`).

1. `hf_token` opcional (`ambiente_opcional`): o worker pode já ter o token do Hugging Face (D3, não
   confirmado). Ausente, o `hf_token` some do payload; presente, vai como antes. Só ele pode ser
   opcional (DTOs da v0.5.10: `hf_token: Optional`); storage e Samsara seguem obrigatórios.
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
from test_unitario_05_finetuning import _ROOT, AMBIENTE, MANIFESTO, f

SEM_HF = {k: v for k, v in AMBIENTE.items() if k != "HF_TOKEN"}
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


def test_config_real_traz_os_campos_operacionais_do_plano(cfg):
    assert cfg["plataforma"]["tier"] == "h100-x1"  # GPU confirmada pelo autor em 2026-12-01
    assert cfg["ambiente_opcional"] == ["hf_token"]
    rev = cfg["modelo"]["revision"]  # vem do Hub, pelo autor; nunca inventada
    assert rev is None or (isinstance(rev, str) and len(rev) == 40)
    assert cfg["plataforma"]["dharma_ai_tag_esperada"] is None  # até a Dharma responder (D1)
    assert (
        cfg["fonte_sintetica"]["incluir"] is True
    )  # o modelo principal é COM sintético (2026-12-01)


# ── hf_token opcional ───────────────────────────────────────────────────────────────────────────


def test_hf_token_opcional_ausente_nao_bloqueia_e_some_dos_dois_payloads(cfg_pronta):
    amb = f.resolver_ambiente(cfg_pronta, SEM_HF, exigir=True)
    assert amb["completo"] is True and amb["hf_token"] is None and amb["ausentes"] == []
    treino = f.montar_payload_treino(cfg_pronta, MANIFESTO, amb)
    inferencia = f.montar_payload_inferencia(
        cfg_pronta, MANIFESTO, amb, variante="lora", conjunto="teste"
    )
    for payload in (treino, inferencia):
        assert "hf_token" not in payload
        f.validar_chaves_payload(payload)


def test_hf_token_presente_continua_indo_no_payload(cfg_pronta):
    amb = f.resolver_ambiente(cfg_pronta, AMBIENTE, exigir=True)
    assert f.montar_payload_treino(cfg_pronta, MANIFESTO, amb)["hf_token"] == AMBIENTE["HF_TOKEN"]


def test_previa_sem_hf_token_opcional_nao_usa_placeholder(cfg):
    amb = f.resolver_ambiente(cfg, {}, exigir=False)
    assert amb["hf_token"] is None and "HF_TOKEN" not in amb["ausentes"]
    assert amb["samsara_grupo"] == "<SAMSARA_GROUP_ID>"  # os outros seguem obrigatórios


def test_hf_token_opcional_com_espaco_nas_pontas_continua_recusado(cfg):
    with pytest.raises(f.AmbienteIncompleto, match="HF_TOKEN"):
        f.resolver_ambiente(cfg, {**AMBIENTE, "HF_TOKEN": " hf_x"}, exigir=True)


def test_sem_a_chave_opcional_o_hf_token_volta_a_ser_obrigatorio(cfg):
    del cfg["ambiente_opcional"]
    with pytest.raises(f.AmbienteIncompleto, match="HF_TOKEN"):
        f.resolver_ambiente(cfg, SEM_HF, exigir=True)


@pytest.mark.parametrize(
    "valor",
    [["samsara_grupo"], ["samsara_base_url"], ["nao_existe"], "hf_token", ["hf_token"] * 2],
)
def test_ambiente_opcional_so_aceita_o_hf_token(cfg, valor):
    cfg["ambiente_opcional"] = valor
    with pytest.raises(ValueError, match="ambiente_opcional"):
        f.validar_config(cfg)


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


def test_cli_repassa_a_ablacao_e_o_zero_shot_nao_a_aceita_no_parser(monkeypatch):
    chamadas = []
    nomes = ("exportar", "importar", "congelar_limiar", "subir", "submeter_run", "exportar_run",
             "registrar_datasets", "preparar_upload")  # fmt: skip
    for nome in nomes:
        monkeypatch.setattr(
            f, nome, lambda *a, _n=nome, **k: chamadas.append((_n, a, k)) or ("x", "y")
        )
    monkeypatch.setattr(f, "_commit_git", lambda raiz=None: "abc")
    v = ["--ablacao", "sem_sintetico"]
    f.main(["exportar", "--adaptador", "pxp", *v])
    f.main(["subir", "--adaptador", "pxp", "--dataset", "sft", *v])
    f.main(["submeter", "--adaptador", "pxp", "--smoke", *v])
    f.main(["predizer", "--adaptador", "pxp", "--variante", "lora", "--conjunto", "validacao",
            "--enviar", *v])  # fmt: skip
    f.main(["importar", "--adaptador", "pxp", "--variante", "lora", "--conjunto", "teste",
            "--saida", "s.parquet", *v])  # fmt: skip
    f.main(["congelar-limiar", "--adaptador", "pxp", "--variante", "lora", "--data",
            "2026-12-05", *v])  # fmt: skip
    f.main(["exportar-run", "--adaptador", "pxp", "--task-id", "ab12",
            "--trainer-state", "trainer_state.json", *v])  # fmt: skip
    f.main(["registrar", "--adaptador", "pxp", "--dataset", "sft", *v])
    f.main(["preparar-upload", "--adaptador", "pxp", "--dataset", "sft", *v])
    assert [k["ablacao"] for _, _, k in chamadas] == ["sem_sintetico"] * 9
    for comando in ("acompanhar", "baixar"):  # acham o registro pelo task id
        with pytest.raises(SystemExit):
            f.main([comando, "--adaptador", "pxp", "--task-id", "T1", *v])
    with pytest.raises(SystemExit):  # variante desconhecida
        f.main(["exportar", "--adaptador", "pxp", "--ablacao", "sem_xyz"])


def test_cli_tokens_ab_imprime_os_ids(tmp_path, monkeypatch, capsys):
    vocab = {"A": 32, "B": 33}
    caminho = _tokenizer(tmp_path, {"model": {"type": "BPE", "vocab": vocab}})
    monkeypatch.chdir(_ROOT)
    f.main(["tokens-ab", "--adaptador", "pxp", "--tokenizer", str(caminho)])
    saida = capsys.readouterr().out
    assert "inferencia.allowed_token_ids: [32, 33]" in saida
