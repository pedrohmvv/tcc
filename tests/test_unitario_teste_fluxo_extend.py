"""
test_unitario_teste_fluxo_extend.py — Camada 1: base, formato e config do teste de fluxo do `extend`
(ExtensionAgent; segunda emenda de 2026-11-25 ao ADR-0013).

O `extend` parte de exemplos `system`/`user`/`assistant`. A base aqui é de pares rotulados do
treino no formato do template do ADR-0019, e o ponto crítico é o mesmo da emenda anterior:
nenhum par da base pode vir da validação, do teste, da amostra cega ou da TAIL (nem
quase-duplicata). Textos inventados.
"""

import importlib.util
import os

import pandas as pd
import pytest
import yaml

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


e = _load("teste_fluxo_extend.py")
g = _load("teste_fluxo_generator.py")
ft = _load("05_finetuning.py")
CONFIG = os.path.join(_ROOT, "configs", "teste_fluxo_extend.yaml")
TEMPLATE = os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml")


def _cfg(**mud) -> dict:
    with open(CONFIG, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg.update(mud)
    return cfg


def _escrever(tmp_path, cfg):
    caminho = tmp_path / "cfg.yaml"
    caminho.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return caminho


def _template():
    from pathlib import Path

    return ft.carregar_template(Path(TEMPLATE))


def _b2(n_pos=8, n_neg=8, extra=None) -> pd.DataFrame:
    linhas = [
        (
            f"p{i}",
            f"produto{i} marca{i} tipo{i} sabor{i} 500g",
            f"prod{i} marca{i} tp{i} sabor{i} 500g",
            "match",
        )
        for i in range(n_pos)
    ]
    linhas += [
        (
            f"n{i}",
            f"creme item{i} sulminas queijo{i} 1200g",
            f"creme item{i} quata queijo{i} 1200g",
            "nao_match",
        )
        for i in range(n_neg)
    ]
    linhas += extra or []
    return pd.DataFrame(linhas, columns=["id_par", "descricao_a", "descricao_b", "rotulo"])


def _parte_a() -> pd.DataFrame:
    return pd.DataFrame(
        [("t0", "iogurte a danone 1kg", "iogurte a danone 5kg", "neg_tamanho")],
        columns=["id_par", "descricao_a", "descricao_b", "origem"],
    )


def _proibidos(extra=None) -> pd.DataFrame:
    base = {
        "validacao": ["alfa beta gama delta"],
        "teste": ["epsilon zeta eta teta"],
        "amostra_cega": ["iota kappa lambda mu"],
        "benchmark_tail": ["nu xi omicron pi"],
    }
    linhas = [(t, f) for f, ts in base.items() for t in ts] + (extra or [])
    return pd.DataFrame(linhas, columns=["texto", "fonte"])


def _cfg_base(**mud) -> dict:
    return _cfg(**{"n_match": 3, "n_nao_match": 3, "sample_size": 4, **mud})


class TestConfigExtend:
    def test_config_versionada_e_valida(self):
        cfg = e.carregar_config_extend(CONFIG)
        assert cfg["fixed_system"] is True and cfg["supports_temperature"] is False
        assert cfg["n_match"] + cfg["n_nao_match"] == 40
        assert cfg["piloto_exemplos"] + cfg["n_lotes"] * cfg["tamanho_lote"] == 33

    def test_constantes_da_emenda(self):
        assert e.TETO_BASE == 40 and e.TETO_GERADOS == 60

    @pytest.mark.parametrize(
        "mud, campo",
        [
            ({"n_match": 21, "n_nao_match": 20}, "n_match"),  # 41 de base
            ({"n_match": 0}, "n_match"),
            ({"n_nao_match": 0}, "n_nao_match"),
            ({"n_lotes": 6}, "n_lotes"),  # 3 + 60 = 63 gerados
            ({"tamanho_lote": 0}, "tamanho_lote"),
            ({"piloto_exemplos": 0}, "piloto_exemplos"),
            ({"sample_size": 41}, "sample_size"),
            ({"analysis_sample_size": 11}, "analysis_sample_size"),
            ({"fixed_system": False}, "fixed_system"),
            ({"system_fixo": "curto"}, "system_fixo"),
            ({"custom_instructions": "   "}, "custom_instructions"),
            ({"limiar_quase_duplicata": 0}, "limiar_quase_duplicata"),
            ({"limiar_quase_duplicata": 1.2}, "limiar_quase_duplicata"),
            ({"teto_custo_usd": 0}, "teto_custo_usd"),
            ({"seed": "x"}, "seed"),
            ({"supports_temperature": "nao"}, "supports_temperature"),
            ({"jaccard_positivo": [0.9, 0.4]}, "jaccard_positivo"),
            ({"jaccard_negativo_minimo": 1.5}, "jaccard_negativo_minimo"),
        ],
    )
    def test_valor_invalido_aborta(self, tmp_path, mud, campo):
        with pytest.raises(ValueError, match=campo):
            e.carregar_config_extend(_escrever(tmp_path, _cfg(**mud)))

    def test_exatamente_60_gerados_passa(self, tmp_path):
        cfg = _cfg(piloto_exemplos=10, n_lotes=5, tamanho_lote=10)  # 10 + 50
        assert e.carregar_config_extend(_escrever(tmp_path, cfg))["n_lotes"] == 5

    def test_chave_desconhecida_e_segredo_abortam(self, tmp_path):
        with pytest.raises(ValueError, match="split"):
            e.carregar_config_extend(_escrever(tmp_path, _cfg(split=False)))
        with pytest.raises(ValueError, match="api_key"):
            e.carregar_config_extend(_escrever(tmp_path, _cfg(api_key="sk-x")))

    def test_chave_obrigatoria_ausente_aborta(self, tmp_path):
        cfg = _cfg()
        del cfg["custom_instructions"]
        with pytest.raises(ValueError, match="custom_instructions"):
            e.carregar_config_extend(_escrever(tmp_path, cfg))

    def test_metas_invalidas_abortam(self, tmp_path):
        cfg = _cfg()
        cfg["metas"]["fracao_a"] = [0.7, 0.3]
        with pytest.raises(ValueError, match="metas"):
            e.carregar_config_extend(_escrever(tmp_path, cfg))

    def test_fontes_precisam_ser_exatas(self, tmp_path):
        cfg = _cfg()
        cfg["fontes"].pop("b2")
        with pytest.raises(ValueError, match="fontes"):
            e.carregar_config_extend(_escrever(tmp_path, cfg))


class TestMontarBase:
    def test_balanceada_e_com_o_formato_do_template(self):
        base = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        assert list(base["rotulo"].value_counts().sort_index()) == [3, 3]
        assert set(base.columns) == {
            "id_par",
            "descricao_a",
            "descricao_b",
            "rotulo",
            "system",
            "user",
            "assistant",
        }
        t = _template()
        for r in base.itertuples():
            assert r.user == ft.formatar_par(t, r.descricao_a, r.descricao_b)
            assert r.assistant == ft.rotulo_para_letra(t, r.rotulo)
            assert r.assistant in {"A", "B"}
            assert r.system == _cfg()["system_fixo"]

    def test_match_vira_a_e_nao_match_vira_b(self):
        base = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        assert set(base.loc[base["rotulo"] == "match", "assistant"]) == {"A"}
        assert set(base.loc[base["rotulo"] == "nao_match", "assistant"]) == {"B"}

    def test_mesma_semente_mesma_base_semente_outra_muda(self):
        a = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        b = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        c = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base(seed=1))
        assert list(a["id_par"]) == list(b["id_par"])
        assert list(a["id_par"]) != list(c["id_par"])

    def test_nao_depende_da_ordem_das_linhas(self):
        a = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        b = e.montar_base_extend(
            _b2().sample(frac=1, random_state=2), _parte_a(), _proibidos(), _template(), _cfg_base()
        )
        assert list(a["id_par"]) == list(b["id_par"])

    def test_base_embaralhada_nao_vem_agrupada_por_rotulo(self):
        base = e.montar_base_extend(_b2(), _parte_a(), _proibidos(), _template(), _cfg_base())
        assert list(base["rotulo"]) != sorted(
            base["rotulo"]
        )  # não é "todos os match e depois os nao_match"

    @pytest.mark.parametrize("lado", ["descricao_a", "descricao_b"])
    @pytest.mark.parametrize(
        "proibido",
        [
            "alfa beta gama delta",
            "epsilon zeta eta teta",
            "iota kappa lambda mu",
            "nu xi omicron pi",
        ],
    )
    def test_par_que_vaza_de_qualquer_fonte_e_lado_nunca_entra(self, lado, proibido):
        b2 = _b2(4, 4)
        b2.loc[0, lado] = proibido.upper()  # idêntico depois de normalizado
        base = e.montar_base_extend(b2, _parte_a(), _proibidos(), _template(), _cfg_base())
        assert "p0" not in set(base["id_par"])
        with pytest.raises(ValueError, match="candidatos"):
            e.montar_base_extend(b2, _parte_a(), _proibidos(), _template(), _cfg_base(n_match=4))

    def test_candidatos_insuficientes_aborta(self):
        with pytest.raises(ValueError, match="candidatos"):
            e.montar_base_extend(_b2(2, 8), _parte_a(), _proibidos(), _template(), _cfg_base())

    def test_nao_altera_as_entradas(self):
        b2, pa, prob = _b2(), _parte_a(), _proibidos()
        copias = (b2.copy(), pa.copy(), prob.copy())
        e.montar_base_extend(b2, pa, prob, _template(), _cfg_base())
        for original, copia in zip((b2, pa, prob), copias, strict=True):
            pd.testing.assert_frame_equal(original, copia)


class TestInterpretarGerados:
    SYS = "Diga se os dois produtos de supermercado são o mesmo SKU."

    def _ex(self, a="Arroz Tio Joao 5kg", b="ARROZ T JOAO 5KG", letra="A", sistema=None):
        t = _template()
        return {"system": sistema or self.SYS, "user": ft.formatar_par(t, a, b), "assistant": letra}

    def test_exemplo_valido(self):
        pares, fmt = e.interpretar_gerados(
            [self._ex(letra="A"), self._ex(letra="B")], _template(), self.SYS
        )
        assert list(pares["rotulo_gerado"]) == ["match", "nao_match"]
        assert pares.iloc[0]["descricao_a"] == "Arroz Tio Joao 5kg"
        assert fmt["n"] == 2 and fmt["validos"] == 2

    def test_letra_tolera_espaco_e_quebra_de_linha(self):
        pares, _ = e.interpretar_gerados([self._ex(letra=" B\n")], _template(), self.SYS)
        assert list(pares["rotulo_gerado"]) == ["nao_match"]

    @pytest.mark.parametrize("letra", ["Sim", "A.", "a", "C", "", "A B"])
    def test_letra_invalida_e_descartada_e_contada(self, letra):
        pares, fmt = e.interpretar_gerados([self._ex(letra=letra)], _template(), self.SYS)
        assert pares.empty and fmt["letra_invalida"] == 1 and fmt["validos"] == 0

    def test_pergunta_alterada_fica_fora_do_template(self):
        ex = self._ex()
        ex["user"] = ex["user"].replace("mesmo SKU", "mesmo produto")
        pares, fmt = e.interpretar_gerados([ex], _template(), self.SYS)
        assert pares.empty and fmt["fora_do_template"] == 1

    def test_descricao_vazia_e_descartada_e_contada(self):
        ex = self._ex()
        ex["user"] = ex["user"].replace("Produto B: ARROZ T JOAO 5KG", "Produto B: ")
        pares, fmt = e.interpretar_gerados([ex], _template(), self.SYS)
        assert pares.empty and fmt["descricao_vazia"] == 1

    def test_sistema_alterado_so_e_contado(self):
        pares, fmt = e.interpretar_gerados(
            [self._ex(sistema="outra frase de sistema")], _template(), self.SYS
        )
        assert len(pares) == 1 and fmt["system_alterado"] == 1

    def test_campo_ausente_e_contado(self):
        pares, fmt = e.interpretar_gerados(
            [{"system": self.SYS, "user": "x"}], _template(), self.SYS
        )
        assert pares.empty and fmt["campos_ausentes"] == 1

    def test_nao_dict_e_contado_como_campos_ausentes(self):
        pares, fmt = e.interpretar_gerados(["texto solto", 3], _template(), self.SYS)
        assert pares.empty and fmt["campos_ausentes"] == 2

    def test_lista_vazia_devolve_quadro_vazio_com_colunas(self):
        pares, fmt = e.interpretar_gerados([], _template(), self.SYS)
        assert pares.empty and {"descricao_a", "descricao_b", "rotulo_gerado"} <= set(pares.columns)
        assert fmt["n"] == 0

    def test_entrada_que_nao_e_lista_aborta(self):
        with pytest.raises(ValueError, match="lista"):
            e.interpretar_gerados({"system": "x"}, _template(), self.SYS)

    def test_descricao_com_chaves_e_dois_pontos_nao_quebra(self):
        pares, _ = e.interpretar_gerados(
            [self._ex(a="Suco {uva}: 1L", b="SUCO UVA: 1L")], _template(), self.SYS
        )
        assert pares.iloc[0]["descricao_a"] == "Suco {uva}: 1L"
