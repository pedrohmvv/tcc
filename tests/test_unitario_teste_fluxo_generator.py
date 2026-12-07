"""
test_unitario_teste_fluxo_generator.py — Camada 1: config, documento e checagem de vazamento do
teste de fluxo do Dataset Generator (emenda de 2026-11-25 ao ADR-0013).

O módulo só prepara e confere a ENTRADA (nada chama o modelo). Os dois pontos críticos são o teto
da emenda (30 documentos, 3 exemplos) e a checagem de vazamento: texto proibido (validação, teste,
amostra cega, benchmark da TAIL) idêntico depois de normalizado, ou com cosseno TF-IDF >= 0,9,
tem que ABORTAR. Textos inventados; sem I/O de disco além do `tmp_path` da config.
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


g = _load("teste_fluxo_generator.py")
construcao = _load("03_construcao_dataset.py")

CONFIG_REAL = os.path.join(_ROOT, "configs", "teste_fluxo_generator.yaml")


def _cfg() -> dict:
    with open(CONFIG_REAL, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _escrever(tmp_path, cfg: dict):
    caminho = tmp_path / "cfg.yaml"
    caminho.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return caminho


def _proibidos(**fontes: list[str]) -> pd.DataFrame:
    base = {
        "validacao": ["Arroz Tio Joao 5kg"],
        "teste": ["Feijao Carioca Camil 1kg"],
        "amostra_cega": ["Cafe Pilao 500g"],
        "benchmark_tail": ["oleo de soja liza 900ml"],
    }
    base.update(fontes)
    linhas = [(t, f) for f, ts in base.items() for t in ts]
    return pd.DataFrame(linhas, columns=["texto", "fonte"])


# --------------------------------------------------------------------------------------------
# carregar_config
# --------------------------------------------------------------------------------------------
class TestCarregarConfig:
    def test_config_versionada_e_valida(self):
        cfg = g.carregar_config(CONFIG_REAL)
        assert cfg["seed"] == 20261125
        assert cfg["strict_context"] is True
        n_total = cfg["documentos_por_instrucao"] * len(cfg["instrucoes"])
        assert n_total == 30

    def test_constantes_da_emenda(self):
        assert g.TETO_DOCUMENTOS == 30
        assert g.TETO_EXEMPLOS == 3
        assert g.MIN_CHARS_GENERATOR == 50

    @pytest.mark.parametrize(
        "campo, valor",
        [
            ("documentos_por_instrucao", 16),  # 16 x 2 = 32 > 30
            ("documentos_por_instrucao", 0),
            ("exemplos_por_documento", 4),
            ("exemplos_por_documento", 0),
            ("limiar_quase_duplicata", 0),
            ("limiar_quase_duplicata", 1.01),
            ("strict_context", False),
            ("piloto_por_instrucao", 4),
            ("piloto_por_instrucao", 0),
            ("seed", "42"),
            ("teto_custo_usd", 0),
            ("tamanho_lote", 0),
        ],
    )
    def test_valor_invalido_aborta(self, tmp_path, campo, valor):
        cfg = _cfg()
        cfg[campo] = valor
        with pytest.raises(ValueError, match=campo):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_chave_desconhecida_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["split"] = False
        with pytest.raises(ValueError, match="split"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_chave_obrigatoria_ausente_aborta(self, tmp_path):
        cfg = _cfg()
        del cfg["instrucoes"]
        with pytest.raises(ValueError, match="instrucoes"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_instrucao_vazia_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["instrucoes"]["c1_sku"] = "   "
        with pytest.raises(ValueError, match="instrucoes"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_nome_de_variavel_vazio_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["variaveis_ambiente"]["chave"] = ""
        with pytest.raises(ValueError, match="variaveis_ambiente"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_nao_aceita_valor_de_segredo_na_config(self, tmp_path):
        cfg = _cfg()
        cfg["api_key"] = "sk-segredo"
        with pytest.raises(ValueError, match="api_key"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_nao_altera_o_arquivo(self, tmp_path):
        caminho = _escrever(tmp_path, _cfg())
        antes = caminho.read_bytes()
        g.carregar_config(caminho)
        assert caminho.read_bytes() == antes


# --------------------------------------------------------------------------------------------
# montar_documento
# --------------------------------------------------------------------------------------------
class TestMontarDocumento:
    PREFIXO = "Descrição do produto, como registrada no cupom fiscal de um supermercado: "

    def test_descricao_curta_com_prefixo_chega_a_50(self):
        doc = g.montar_documento("Arroz 5kg", self.PREFIXO)
        assert len(doc.strip()) >= g.MIN_CHARS_GENERATOR
        assert doc.endswith("Arroz 5kg")

    def test_normaliza_espacos_internos(self):
        doc = g.montar_documento("  Arroz   Tio  Joao\t5kg ", self.PREFIXO)
        assert doc == self.PREFIXO + "Arroz Tio Joao 5kg"

    def test_prefixo_vazio_e_descricao_curta_aborta(self):
        with pytest.raises(ValueError, match="50"):
            g.montar_documento("Arroz 5kg", "")

    def test_descricao_vazia_aborta(self):
        with pytest.raises(ValueError, match="vazia"):
            g.montar_documento("    ", self.PREFIXO)


# --------------------------------------------------------------------------------------------
# textos_proibidos
# --------------------------------------------------------------------------------------------
class TestTextosProibidos:
    def _fontes(self):
        validacao = pd.DataFrame({"descricao_a": ["A val"], "descricao_b": ["B val"]})
        teste = pd.DataFrame({"descricao_a": ["A teste"], "descricao_b": ["B teste"]})
        cega = pd.DataFrame({"id_produto": ["x"], "descricao": ["Cega 1"]})
        return validacao, teste, cega, ["titulo bench"]

    def test_rotula_as_quatro_fontes(self):
        out = g.textos_proibidos(*self._fontes())
        assert set(out["fonte"]) == {"validacao", "teste", "amostra_cega", "benchmark_tail"}
        assert len(out) == 2 + 2 + 1 + 1

    def test_fonte_vazia_aborta(self):
        validacao, teste, cega, bench = self._fontes()
        with pytest.raises(ValueError, match="teste"):
            g.textos_proibidos(validacao, teste.iloc[0:0], cega, bench)
        with pytest.raises(ValueError, match="benchmark"):
            g.textos_proibidos(validacao, teste, cega, [])

    def test_coluna_ausente_aborta(self):
        validacao, teste, cega, bench = self._fontes()
        with pytest.raises(ValueError, match="descricao_b"):
            g.textos_proibidos(validacao.drop(columns="descricao_b"), teste, cega, bench)
        with pytest.raises(ValueError, match="descricao"):
            g.textos_proibidos(validacao, teste, cega.drop(columns="descricao"), bench)

    def test_descarta_textos_vazios_mas_nao_fonte_inteira(self):
        validacao, teste, cega, bench = self._fontes()
        cega = pd.DataFrame({"id_produto": ["x", "y"], "descricao": ["Cega 1", ""]})
        out = g.textos_proibidos(validacao, teste, cega, bench)
        assert (out["fonte"] == "amostra_cega").sum() == 1


# --------------------------------------------------------------------------------------------
# checar_vazamento / exigir_sem_vazamento
# --------------------------------------------------------------------------------------------
class TestChecarVazamento:
    def test_identico_exato_e_achado_como_identico(self):
        ach = g.checar_vazamento(["Arroz Tio Joao 5kg"], _proibidos(), 0.9)
        assert len(ach) == 1
        assert ach.iloc[0]["motivo"] == "identico"
        assert ach.iloc[0]["fonte"] == "validacao"

    def test_identico_so_por_caixa_acento_e_pontuacao(self):
        ach = g.checar_vazamento(["CAFÉ PILÃO, 500G."], _proibidos(), 0.9)
        assert len(ach) == 1
        assert ach.iloc[0]["motivo"] == "identico"
        assert ach.iloc[0]["fonte"] == "amostra_cega"

    @pytest.mark.parametrize(
        "fonte, proibido",
        [
            ("validacao", "Arroz Tio Joao 5kg"),
            ("teste", "Feijao Carioca Camil 1kg"),
            ("amostra_cega", "Cafe Pilao 500g"),
            ("benchmark_tail", "oleo de soja liza 900ml"),
        ],
    )
    def test_vazamento_de_cada_fonte_e_atribuido_a_ela(self, fonte, proibido):
        ach = g.checar_vazamento([proibido], _proibidos(), 0.9)
        assert list(ach["fonte"]) == [fonte]

    def test_quase_duplicata_acima_do_limiar(self):
        # "arroz tio joao 5kg" + 1 token a mais: cosseno alto com o texto proibido.
        ach = g.checar_vazamento(["arroz tio joao 5kg tipo 1"], _proibidos(), 0.5)
        assert len(ach) == 1
        assert ach.iloc[0]["motivo"] == "quase_duplicata"
        assert ach.iloc[0]["cosseno"] >= 0.5

    def test_limite_do_limiar_e_inclusivo(self):
        textos = ["arroz tio joao 5kg tipo 1"]
        c = float(g.checar_vazamento(textos, _proibidos(), 0.01).iloc[0]["cosseno"])
        assert 0 < c < 1
        # exatamente no cosseno medido: achado (>=); um pouco acima: não achado
        assert len(g.checar_vazamento(textos, _proibidos(), c)) == 1
        assert len(g.checar_vazamento(textos, _proibidos(), min(1.0, c + 1e-6))) == 0

    def test_limiar_padrao_0_9_separa_perto_de_longe(self):
        longe = g.checar_vazamento(["leite integral italac 1l"], _proibidos(), 0.9)
        assert longe.empty

    def test_sem_relacao_nao_acha_nada(self):
        assert g.checar_vazamento(["sabao em po omo 800g"], _proibidos(), 0.9).empty

    def test_achado_traz_o_proibido_que_o_causou(self):
        ach = g.checar_vazamento(["Cafe Pilao 500g"], _proibidos(), 0.9)
        assert ach.iloc[0]["texto_proibido"] == "Cafe Pilao 500g"

    @pytest.mark.parametrize("limiar", [0, -0.1, 1.5])
    def test_limiar_fora_de_0_1_aborta(self, limiar):
        with pytest.raises(ValueError, match="limiar"):
            g.checar_vazamento(["x"], _proibidos(), limiar)

    def test_proibidos_vazio_aborta(self):
        with pytest.raises(ValueError, match="proibidos"):
            g.checar_vazamento(["x"], _proibidos().iloc[0:0], 0.9)

    def test_entrada_vazia_devolve_quadro_vazio_com_colunas(self):
        ach = g.checar_vazamento([], _proibidos(), 0.9)
        assert ach.empty
        assert {"texto", "motivo", "fonte", "texto_proibido", "cosseno"} <= set(ach.columns)

    def test_equivale_ao_helper_do_03_numa_fonte(self):
        bench = [
            "arroz branco agulhinha tio joao tipo 1 pacote com 5kg novo",
            "feijao carioca camil tipo 1 pacote com 1kg",
            "oleo de soja liza garrafa pet de 900ml",
        ]
        tail = [
            "Arroz Branco Agulhinha Tio Joao Tipo 1 Pacote com 5kg Novo",  # idêntico
            "arroz branco agulhinha tio joao tipo 1 pacote com 5kg novo extra",  # quase-duplicata
            "feijao preto camil tipo 1 pacote com 1kg",  # parecido, abaixo do limiar
            "sabao em po omo lavagem perfeita caixa com 800g",  # sem relação
            "oleo de soja liza garrafa pet de 900ml lata",  # quase-duplicata
        ]
        grupos = pd.Series({t: f"g{i}" for i, t in enumerate(tail)}, name="grupo")
        _, exclusoes = construcao.excluir_grupos_quase_duplicatas(grupos, bench, 0.9)
        proib = pd.DataFrame({"texto": bench, "fonte": "benchmark_tail"})
        meus = g.checar_vazamento(tail, proib, 0.9)
        assert set(meus["texto"]) == set(exclusoes["titulo"])
        assert len(exclusoes) >= 2  # o fixture exercita o caso positivo


class TestExigirSemVazamento:
    def test_vazio_passa(self):
        g.exigir_sem_vazamento(g.checar_vazamento(["sabao omo 800g"], _proibidos(), 0.9))

    @pytest.mark.parametrize(
        "proibido",
        [
            "Arroz Tio Joao 5kg",
            "Feijao Carioca Camil 1kg",
            "Cafe Pilao 500g",
            "oleo de soja liza 900ml",
        ],
    )
    def test_um_achado_em_qualquer_fonte_aborta(self, proibido):
        ach = g.checar_vazamento([proibido], _proibidos(), 0.9)
        with pytest.raises(g.VazamentoError):
            g.exigir_sem_vazamento(ach)

    def test_mensagem_traz_contagem_por_fonte_e_limita_exemplos(self):
        textos = [f"arroz tio joao {i}kg" for i in range(1, 9)] + ["Arroz Tio Joao 5kg"]
        proib = _proibidos(
            validacao=["Arroz Tio Joao 5kg"] + [f"arroz tio joao {i}kg" for i in range(1, 9)]
        )
        ach = g.checar_vazamento(textos, proib, 0.9)
        with pytest.raises(g.VazamentoError) as exc:
            g.exigir_sem_vazamento(ach)
        msg = str(exc.value)
        assert "validacao" in msg
        assert msg.count("arroz tio joao") <= 5 + 1  # no máximo 5 exemplos


# --------------------------------------------------------------------------------------------
# Avaliação pelo autor (sem LLM como juiz): métricas objetivas, planilha cega, apuração
# --------------------------------------------------------------------------------------------
def _pares(*linhas):
    return pd.DataFrame(linhas, columns=["grupo", "original", "variacao"])


class TestMetricasVariedade:
    def test_identica_e_duplicata_entre_irmas(self):
        pares = _pares(
            ("d1", "Arroz Tio Joao 5kg", "arroz tio joao 5kg"),  # idêntica ao original
            ("d1", "Arroz Tio Joao 5kg", "arroz tio joao 5 kg"),
            ("d1", "Arroz Tio Joao 5kg", "ARROZ TIO JOAO 5 KG"),  # idêntica à irmã anterior
            ("d2", "Feijao Preto 1kg", "feijao pt 1kg"),
        )
        m = g.metricas_variedade(pares)
        assert m["n"] == 4
        assert m["taxa_identica_ao_original"] == pytest.approx(1 / 4)
        # a 3ª repete a 2ª dentro do mesmo documento: 1 de 4 é duplicata entre irmãs
        assert m["taxa_duplicata_irma"] == pytest.approx(1 / 4)

    def test_irmas_de_documentos_diferentes_nao_contam_como_duplicata(self):
        pares = _pares(("d1", "a b c", "a b d"), ("d2", "x y z", "a b d"))
        assert g.metricas_variedade(pares)["taxa_duplicata_irma"] == 0

    def test_jaccard_e_tokens_novos_com_valores_conhecidos(self):
        # original {a,b,c,d}; variação {a,b,e}: interseção 2, união 5; novos 1 de 3
        m = g.metricas_variedade(_pares(("d1", "a b c d", "a b e")))
        assert m["jaccard"]["mediana"] == pytest.approx(2 / 5)
        assert m["tokens_novos"]["mediana"] == pytest.approx(1 / 3)

    def test_tamanho_preservado_com_unidade_equivalente(self):
        m = g.metricas_variedade(
            _pares(
                ("d1", "Suco Uva 900ML", "suco uva 0,9L"),  # mesmo tamanho (unidade-base)
                ("d2", "Suco Uva 900ML", "suco uva 1L"),  # tamanho mudou
            )
        )
        assert m["tamanho_preservado"] == pytest.approx(1 / 2)

    def test_razao_de_edicao_identica_vale_1(self):
        m = g.metricas_variedade(_pares(("d1", "arroz 5kg", "arroz 5kg")))
        assert m["razao_edicao"]["mediana"] == 1.0

    def test_vazio_aborta(self):
        with pytest.raises(ValueError, match="vazio"):
            g.metricas_variedade(_pares())

    def test_colunas_ausentes_abortam(self):
        with pytest.raises(ValueError, match="original"):
            g.metricas_variedade(pd.DataFrame({"grupo": ["d"], "variacao": ["x"]}))


class TestPlanilhaCega:
    def _geradas(self):
        linhas = [
            (f"c{c}", f"d{c}{i}", f"Produto {c}{i} 1kg", f"prod {c}{i} 1kg v{k}")
            for c in (1, 2)
            for i in range(8)
            for k in range(3)
        ]
        return pd.DataFrame(linhas, columns=["instrucao", "grupo", "original", "variacao"])

    def _parteA(self):
        return pd.DataFrame(
            {
                "original": [f"Orig A{i} 2kg" for i in range(30)],
                "variacao": [f"orig a{i} 2kg" for i in range(30)],
            }
        )

    def test_planilha_nao_revela_a_fonte_e_chave_revela(self):
        plan, chave = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=1)
        assert list(plan.columns) == [
            "item",
            "original",
            "variacao",
            "marca_ok",
            "tamanho_ok",
            "variante_ok",
            "inventou",
        ]
        assert set(chave["fonte"]) == {"gerada", "parte_a"}
        assert set(chave.columns) >= {"item", "fonte", "instrucao"}
        assert plan["item"].is_unique and set(plan["item"]) == set(chave["item"])
        assert (plan[["marca_ok", "tamanho_ok", "variante_ok", "inventou"]] == "").all().all()

    def test_mesma_semente_mesma_planilha(self):
        a, _ = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=1)
        b, _ = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=1)
        pd.testing.assert_frame_equal(a, b)

    def test_semente_diferente_embaralha_diferente(self):
        a, _ = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=1)
        b, _ = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=2)
        assert list(a["variacao"]) != list(b["variacao"])

    def test_quantidades_por_fonte(self):
        _, chave = g.montar_planilha_cega(self._geradas(), self._parteA(), seed=1)
        cont = chave.groupby(["fonte", "instrucao"], dropna=False).size()
        assert cont[("gerada", "c1")] == 20 and cont[("gerada", "c2")] == 15
        assert cont[("parte_a", "")] == 10

    def test_sem_geradas_aborta(self):
        with pytest.raises(ValueError, match="vazio"):
            g.montar_planilha_cega(self._geradas().iloc[0:0], self._parteA(), seed=1)


class TestApurarConferencia:
    def test_conta_por_fonte_e_compara_com_limiares(self):
        chave = pd.DataFrame(
            {
                "item": [1, 2, 3, 4],
                "fonte": ["gerada", "gerada", "gerada", "parte_a"],
                "instrucao": ["c1_sku"] * 3 + [""],
            }
        )
        plan = pd.DataFrame(
            {
                "item": [1, 2, 3, 4],
                "marca_ok": ["s", "s", "n", "s"],
                "tamanho_ok": ["s", "s", "s", "s"],
                "variante_ok": ["s", "s", "s", "s"],
                "inventou": ["n", "n", "s", "n"],
            }
        )
        lim = {"preserva_minimo": 0.9, "duplicata_maxima": 0.1, "invencao_maxima": 0.05}
        r = g.apurar_conferencia(plan, chave, lim)
        c1 = r["gerada/c1_sku"]
        assert c1["n"] == 3
        assert c1["marca_ok"] == pytest.approx(2 / 3)
        assert c1["inventou"] == pytest.approx(1 / 3)
        assert c1["atinge_preserva_minimo"] is False
        assert r["parte_a/"]["n"] == 1

    def test_celula_vazia_ou_invalida_aborta(self):
        chave = pd.DataFrame({"item": [1], "fonte": ["gerada"], "instrucao": ["c1_sku"]})
        plan = pd.DataFrame(
            {
                "item": [1],
                "marca_ok": [""],
                "tamanho_ok": ["s"],
                "variante_ok": ["s"],
                "inventou": ["n"],
            }
        )
        with pytest.raises(ValueError, match="marca_ok"):
            g.apurar_conferencia(plan, chave, {"preserva_minimo": 0.9})

    def test_interrogacao_nao_conta_como_s_nem_n(self):
        chave = pd.DataFrame({"item": [1, 2], "fonte": ["gerada"] * 2, "instrucao": ["c1_sku"] * 2})
        plan = pd.DataFrame(
            {
                "item": [1, 2],
                "marca_ok": ["s", "?"],
                "tamanho_ok": ["s", "s"],
                "variante_ok": ["s", "s"],
                "inventou": ["n", "n"],
            }
        )
        r = g.apurar_conferencia(plan, chave, {"preserva_minimo": 0.9})["gerada/c1_sku"]
        assert r["marca_ok"] == 1.0 and r["marca_ok_incertos"] == 1
