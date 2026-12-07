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


def test_adaptador_pxd_ainda_nao_tem_config(tmp_path):
    with pytest.raises(FileNotFoundError, match="pxd"):
        f.carregar_config_do_adaptador("pxd", _ROOT / "configs")


# ── ambiente e segredos ─────────────────────────────────────────────────────────────────────────


# ── payload de treino ───────────────────────────────────────────────────────────────────────────


# ── payload de inferência ───────────────────────────────────────────────────────────────────────


# ── cliente HTTP falso, submissão e acompanhamento ──────────────────────────────────────────────


def test_rota_de_log_inexistente_saiu_do_script():
    # o log da tarefa fica no webapp da plataforma
    assert not hasattr(f, "ler_log")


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
