"""
test_integracao_06_luna.py — o 06 lendo o baseline externo `gpt-6-luna` (spec 002 RF6).

Usa a árvore sintética do teste de integração do 06. O Luna entra só no teste, fora de
`METODOS_VALIDOS`, com registro próprio (nome fora do padrão `congelamento_avaliacao_pxp_*`).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

_TESTS = Path(__file__).resolve().parent
_ROOT = _TESTS.parent

pytestmark = pytest.mark.skipif(
    not (_ROOT / "configs" / "baseline_llm_luna.yaml").exists(),
    reason="a config do baseline externo não é pública",
)


def _load(caminho: Path, nome: str):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


integ = _load(_TESTS / "test_integracao_06_exportacao.py", "integ06_luna")
s06 = integ.s06
h = s06.harness
luna = s06.luna


def config_luna(**sobrepor):
    cfg = yaml.safe_load((_ROOT / "configs" / "baseline_llm_luna.yaml").read_text(encoding="utf-8"))
    cfg["chamada"]["max_completion_tokens"] = 1
    cfg.update({"modo": "c", "regra_limiar": "a_priori"})
    cfg.update(sobrepor)
    return cfg


def montar(raiz: Path, *, regra: str = "a_priori", gravar_predicao: bool = True, **extra) -> dict:
    """Árvore com LoRA e Qwen zero-shot; o Luna congelado e (opcionalmente) com predições."""
    arvore = integ.montar_arvore(raiz, com_modelo=True)
    ids = arvore["ids"]
    integ.adicionar_metodo(raiz, "llama_zero_shot", 0.5, ids)
    cfg = config_luna(regra_limiar=regra, **extra)
    (raiz / luna.CONFIG).write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    shutil.copy(_ROOT / "configs/template_prompt_pxp.yaml", raiz / "configs")
    (raiz / "scripts").mkdir(exist_ok=True)
    shutil.copy(_ROOT / "scripts/baseline_llm_luna.py", raiz / "scripts")
    template = luna.carregar_template_conferido(raiz, cfg)
    hash_cfg = luna.hash_config(cfg, template, str(cfg["modo"]))
    insumos = {
        "registro_avaliacao": "configs/congelamento_avaliacao.json",
        "config": luna.CONFIG.as_posix(),
        "template": cfg["template"],
        "script": luna.SCRIPT.as_posix(),
    }
    limiar = float(cfg["limiar_a_priori"])
    if regra == "validacao_p2":
        limiar = 0.42
        csv = raiz / luna.LIMIAR_CSV
        csv.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([integ._linha_limiar(luna.METODO, limiar, hash_cfg)]).to_csv(csv, index=False)
        insumos["limiar"] = luna.LIMIAR_CSV.as_posix()
    h.registrar_congelamento(raiz, insumos, raiz / s06.REGISTRO_LUNA, "2026-12-05")
    if gravar_predicao:
        rng = np.random.default_rng(3)
        score = np.round(rng.random(len(ids)), 2)
        pont = pd.DataFrame({"id_par": ids, "score": score, "tem_predicao": True})
        pred = luna.tabela_predicoes(pont, "teste", limiar, hash_cfg)
        luna.gravar_predicoes_externas(pred, ids, luna.caminho_predicoes(raiz, "teste"))
    return {"ids": ids, "hash": hash_cfg, "cfg": cfg}


def relatorio(raiz: Path) -> dict:
    return json.loads((raiz / "resultados/relatorios/exportacao_06.json").read_text())


def test_luna_entra_nas_tabelas_do_teste_e_no_mcnemar_contra_o_lora(tmp_path):
    montar(tmp_path)
    s06.executar(tmp_path)
    rel = relatorio(tmp_path)
    assert rel["metodos_externos"] == ["gpt_6_luna"]
    assert (
        "gpt_6_luna" in rel["metodos_avaliados"]
        and rel["referencia_mcnemar"] == "cross_encoder_lora"
    )
    assert (
        rel["metodos_avaliados"].index("gpt_6_luna")
        == rel["metodos_avaliados"].index("llama_zero_shot") + 1
    )  # ordem fixa por constante
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_resultados_teste_pxp.tex").read_text()
    assert "GPT-6 Luna (zero-shot)" in tex and "gpt_6_luna registro" in tex
    mc = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_mcnemar.csv")
    assert "gpt_6_luna" in set(mc["comparado"]) and set(mc["referencia"]) == {"cross_encoder_lora"}
    ponderado = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_ponderado.csv")
    assert (ponderado["metodo"] == "gpt_6_luna").any()


def test_luna_contra_qwen_zero_shot_tem_csv_e_tabela_proprios(tmp_path):
    montar(tmp_path)
    s06.executar(tmp_path)
    mc = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_mcnemar_luna_zero_shot.csv")
    assert set(mc["referencia"]) == {"gpt_6_luna"} and set(mc["comparado"]) == {"llama_zero_shot"}
    assert set(mc["versao"]) == {"com_adjudicacao", "sem_adjudicacao"}
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_mcnemar_luna_zero_shot_pxp.tex").read_text()
    assert (
        "tab:mcnemar-luna-zero-shot-pxp" in tex and "GPT-6 Luna" in tex and "Qwen zero-shot" in tex
    )
    principal = (tmp_path / "latex/tcc_artigo/tabelas/tab_mcnemar_pxp.tex").read_text()
    assert principal.count("tab:mcnemar-pxp") == 1  # rótulos LaTeX distintos, sem colisão


def test_sem_predicao_do_luna_nada_muda_e_declara_a_ausencia(tmp_path):
    montar(tmp_path, gravar_predicao=False)
    s06.executar(tmp_path)
    rel = relatorio(tmp_path)
    assert rel["metodos_externos"] == [] and "gpt_6_luna" not in rel["metodos_avaliados"]
    assert "tab_mcnemar_luna_zero_shot_pxp" in rel["secoes_ausentes"]
    assert not (tmp_path / "latex/tcc_artigo/tabelas/tab_mcnemar_luna_zero_shot_pxp.tex").exists()


def test_o_luna_nunca_entra_na_tail(tmp_path):
    montar(tmp_path)
    s06.executar(tmp_path)
    rel = relatorio(tmp_path)
    assert not any("gpt_6_luna" in chave for chave in rel["metodos_ignorados"])
    assert (tmp_path / "resultados/predicoes/externos").is_dir()  # fora do glob dos métodos


def test_predicao_do_luna_sem_registro_recusa_e_nada_e_gravado(tmp_path):
    montar(tmp_path)
    (tmp_path / s06.REGISTRO_LUNA).unlink()
    with pytest.raises(h.CongelamentoViolado, match="congele antes"):
        s06.executar(tmp_path)
    assert not (tmp_path / "latex/tcc_artigo/tabelas").exists()


def test_config_do_luna_alterada_depois_de_congelar_recusa(tmp_path):
    montar(tmp_path)
    caminho = tmp_path / luna.CONFIG
    caminho.write_text(caminho.read_text() + "\n# mexeu depois\n", encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado, match="SHA-256 mudou"):
        s06.executar(tmp_path)


def test_script_auxiliar_alterado_depois_de_congelar_recusa(tmp_path):
    montar(tmp_path)
    alvo = tmp_path / luna.SCRIPT
    alvo.write_text(alvo.read_text() + "\n# mexeu depois\n", encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado, match="SHA-256 mudou"):
        s06.executar(tmp_path)


def test_registro_do_luna_que_nao_cobre_o_preregistro_recusa(tmp_path):
    montar(tmp_path)
    (tmp_path / s06.REGISTRO_LUNA).unlink()
    h.registrar_congelamento(
        tmp_path,
        {"registro_avaliacao": "configs/congelamento_avaliacao.json"},
        tmp_path / s06.REGISTRO_LUNA,
        "2026-12-05",
    )
    with pytest.raises(h.CongelamentoViolado, match="não cobre"):
        s06.executar(tmp_path)


def test_hash_config_da_predicao_diferente_do_preregistro_recusa(tmp_path):
    info = montar(tmp_path)
    caminho = luna.caminho_predicoes(tmp_path, "teste")
    tabela = pd.read_parquet(caminho)
    tabela["hash_config"] = "outro" + "0" * 59
    tabela.to_parquet(caminho, index=False)
    with pytest.raises(ValueError, match="hash_config"):
        s06.executar(tmp_path)
    assert info["hash"] != "outro" + "0" * 59


def test_limiar_da_predicao_diferente_do_preregistro_recusa(tmp_path):
    montar(tmp_path)
    caminho = luna.caminho_predicoes(tmp_path, "teste")
    tabela = pd.read_parquet(caminho)
    tabela["limiar"] = 0.3
    tabela["predicao"] = tabela["tem_predicao"] & (tabela["score"] >= 0.3)
    tabela.to_parquet(caminho, index=False)
    with pytest.raises(ValueError, match="limiar"):
        s06.executar(tmp_path)


def test_predicao_com_metodo_errado_ou_ids_diferentes_recusa(tmp_path):
    montar(tmp_path)
    caminho = luna.caminho_predicoes(tmp_path, "teste")
    tabela = pd.read_parquet(caminho)
    tabela.assign(metodo="tfidf").to_parquet(caminho, index=False)
    with pytest.raises(ValueError, match="metodo"):
        s06.executar(tmp_path)
    tabela.iloc[:-1].to_parquet(caminho, index=False)
    with pytest.raises(ValueError, match="ids"):
        s06.executar(tmp_path)


def test_regra_p2_usa_o_csv_congelado_e_entra_na_tabela_de_limiares(tmp_path):
    montar(tmp_path, regra="validacao_p2")
    s06.executar(tmp_path)
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_limiares_validacao_pxp.tex").read_text()
    assert "GPT-6 Luna" in tex
    pred = pd.read_parquet(luna.caminho_predicoes(tmp_path, "teste"))
    assert pred["limiar"].iloc[0] == pytest.approx(0.42)


def test_a_priori_nao_entra_na_tabela_de_limiares(tmp_path):
    montar(tmp_path, regra="a_priori")
    s06.executar(tmp_path)
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_limiares_validacao_pxp.tex").read_text()
    assert "GPT-6 Luna" not in tex


def test_regra_p2_com_csv_fora_do_registro_recusa(tmp_path):
    montar(tmp_path, regra="validacao_p2")
    (tmp_path / s06.REGISTRO_LUNA).unlink()
    h.registrar_congelamento(
        tmp_path,
        {
            "registro_avaliacao": "configs/congelamento_avaliacao.json",
            "config": luna.CONFIG.as_posix(),
            "script": luna.SCRIPT.as_posix(),
        },
        tmp_path / s06.REGISTRO_LUNA,
        "2026-12-05",
    )
    with pytest.raises(h.CongelamentoViolado, match="não cobre"):
        s06.executar(tmp_path)


def test_saida_com_luna_e_identica_byte_a_byte_em_duas_execucoes(tmp_path):
    montar(tmp_path)
    s06.executar(tmp_path)
    primeira = integ._saidas(tmp_path)
    s06.executar(tmp_path)
    assert primeira == integ._saidas(tmp_path) and primeira


def test_o_registro_do_luna_nao_derruba_a_descoberta_de_metodos(tmp_path):
    montar(tmp_path)
    cfg = h.carregar_config_avaliacao(tmp_path / "configs/avaliacao.yaml")
    metodos = s06.descobrir_metodos(tmp_path, cfg, ["sem_tail"])
    assert "gpt_6_luna" not in metodos  # o Luna não é método do harness
    assert s06.REGISTRO_LUNA.name.startswith("congelamento_baseline_externo_")
