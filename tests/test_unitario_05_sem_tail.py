"""
test_unitario_05_sem_tail.py — Camada 1/2: a ablação `sem_tail` do adaptador pxp no 05 (spec 004
RF3; plano de 2026-12-04, decisões D1 a D8). CPU, sem rede, sem I/O de dados reais.
"""

from __future__ import annotations

import copy
import shutil

import pandas as pd
import pytest
import yaml
from test_unitario_05_finetuning import _ROOT, f

V = "sem_tail"
OVERLAY = f"finetuning_pxp_ablacao_{V}.yaml"


def _treino(linhas) -> pd.DataFrame:
    return pd.DataFrame(
        linhas, columns=["id_par", "id_a", "id_b", "descricao_a", "descricao_b", "origem", "rotulo"]
    )


def _com_tail() -> pd.DataFrame:
    return _treino(
        [
            ("a1", "p1", "p2", "X", "Y", "autor_b2", "match"),
            ("a2", "p1", "p3", "X", "Z", "neg_tamanho", "nao_match"),
            ("t1", "tail_1", "tail_2", "A", "B", "tail_variante", "match"),
            ("t2", "tail_3", "tail_4", "C", "D", "tail_negativo", "nao_match"),
            ("t3", "tail_5", "tail_6", "E", "F", "tail_negativo", "nao_match"),
            ("t4", "tail_7", "tail_8", "G", "H", "tail_nf", "match"),
        ]
    )


def test_variante_sem_tail_esta_registrada():
    assert V in f.VARIANTES_ABLACAO and "sem_sintetico" in f.VARIANTES_ABLACAO


def test_excluir_fonte_tail_remove_so_as_linhas_tail_e_conta_por_origem():
    treino, resumo = f.excluir_fonte_tail(_com_tail())
    assert list(treino["id_par"]) == ["a1", "a2"]
    assert list(treino.index) == [0, 1]
    assert resumo == {
        "n_excluidas": 4,
        "por_origem": {"tail_negativo": 2, "tail_nf": 1, "tail_variante": 1},
    }


def test_excluir_fonte_tail_nao_mexe_no_original():
    original = _com_tail()
    antes = original.copy()
    f.excluir_fonte_tail(original)
    pd.testing.assert_frame_equal(original, antes)


def test_excluir_fonte_tail_recusa_origem_e_id_divergentes():
    t = _com_tail()
    t.loc[t["id_par"] == "t1", ["id_a", "id_b"]] = ["p9", "p8"]  # origem `tail_*`, ids da ALTA
    with pytest.raises(ValueError, match="divergem"):
        f.excluir_fonte_tail(t)
    t2 = _com_tail()
    t2.loc[t2["id_par"] == "a1", "id_b"] = "tail_9"  # id da TAIL em linha de outra origem
    with pytest.raises(ValueError, match="divergem"):
        f.excluir_fonte_tail(t2)


def test_excluir_fonte_tail_recusa_treino_sem_tail():
    with pytest.raises(ValueError, match="não tem linhas"):
        f.excluir_fonte_tail(_com_tail().iloc[:2])


def test_overlay_real_exclui_a_tail_e_mantem_o_sintetico_e_o_resto_identico():
    configs = _ROOT / "configs"
    base = f.carregar_config_do_adaptador("pxp", configs)
    variante = f.carregar_config_da_variante("pxp", V, configs)
    assert "fonte_tail" not in base  # a config base não muda de byte
    assert variante["fonte_tail"] == {"incluir": False}
    assert variante["fonte_sintetica"] == base["fonte_sintetica"]  # continua incluindo o sintético
    assert variante["fonte_sintetica"]["incluir"] is True
    assert variante["saida"]["model_id_sufixo"] != base["saida"]["model_id_sufixo"]
    assert variante["saida"]["run_name"] != base["saida"]["run_name"]
    sem_nomes = lambda c: {  # noqa: E731
        k: ({s: v for s, v in c[k].items() if s not in ("model_id_sufixo", "run_name")}
            if k == "saida" else c[k])
        for k in c if k != "fonte_tail"
    }  # fmt: skip
    assert sem_nomes(variante) == sem_nomes(base)  # hiperparâmetros, seeds, template, modelo...


def test_nomes_da_variante_nao_colidem_com_a_base_nem_com_sem_sintetico():
    configs = _ROOT / "configs"
    nomes = {
        n: f.carregar_config_da_variante("pxp", n, configs)["saida"]["model_id_sufixo"]
        for n in (None, "sem_sintetico", "sem_tail")
    }
    for a in nomes:
        for b in nomes:
            if a != b:
                assert nomes[a] not in nomes[b], (a, b)  # o `importar` casa pelo nome no lora_path


def _overlay_alterado(tmp_path, mutar):
    configs = tmp_path / "configs"
    configs.mkdir(parents=True)
    shutil.copy(_ROOT / "configs" / "finetuning_pxp.yaml", configs)
    overlay = yaml.safe_load((_ROOT / "configs" / OVERLAY).read_text("utf-8"))
    mutar(overlay)
    (configs / OVERLAY).write_text(yaml.safe_dump(overlay, allow_unicode=True), "utf-8")
    return configs


@pytest.mark.parametrize(
    "bloco, erro",
    [
        ({"incluir": "nao"}, "incluir"),
        ({"incluir": False, "extra": 1}, "exatamente|sobrescrever"),
        ({}, "sobrescrever"),
    ],
)
def test_fonte_tail_invalida_no_overlay_e_recusada(tmp_path, bloco, erro):
    configs = _overlay_alterado(tmp_path, lambda o: o["sobrescreve"].update(fonte_tail=bloco))
    with pytest.raises(ValueError, match=erro):
        f.carregar_config_da_variante("pxp", V, configs)


def test_validar_config_aceita_fonte_tail_e_recusa_formato_errado():
    cfg = f.carregar_config_do_adaptador("pxp", _ROOT / "configs")
    f.validar_config({**cfg, "fonte_tail": {"incluir": False}})
    for ruim in ({"incluir": 0}, {"incluir": True, "x": 1}, [], None):
        with pytest.raises(ValueError, match="fonte_tail"):
            f.validar_config({**cfg, "fonte_tail": ruim})


def test_fonte_tail_nao_entra_na_config_do_modelo_principal():
    configs = _ROOT / "configs"
    assert f.carregar_config_da_variante("pxp", None, configs) == f.carregar_config_do_adaptador(
        "pxp", configs
    )
    assert "fonte_tail" not in copy.deepcopy(f.carregar_config_do_adaptador("pxp", configs))


def test_cli_aceita_a_ablacao_sem_tail(monkeypatch):
    chamadas = []
    monkeypatch.setattr(f, "exportar", lambda *a, **k: chamadas.append((a, k)))
    f.main(["exportar", "--adaptador", "pxp", "--ablacao", V])
    assert chamadas[0][1]["ablacao"] == V
