"""
test_unitario_teste_fluxo_generator_rodada2.py — Camada 1: rodada 2 do teste de fluxo do Dataset
Generator (instrução com exemplos reais da B2 e negativo difícil; emenda de 2026-11-25).

A rodada 1 gerou variações quase idênticas ao original ou genéricas. Na rodada 2 a instrução leva
regras de variação e exemplos reais de pares (positivos e negativos) do treino. O ponto crítico é o
mesmo da rodada 1: nenhum exemplo colocado na instrução pode vir da validação, do teste, da amostra
cega ou da TAIL (nem quase-duplicata), nem coincidir com um documento de entrada. Textos inventados.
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
CONFIG_R2 = os.path.join(_ROOT, "configs", "teste_fluxo_generator_rodada2.yaml")


def _cfg() -> dict:
    with open(CONFIG_R2, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _escrever(tmp_path, cfg):
    caminho = tmp_path / "cfg2.yaml"
    caminho.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return caminho


def _b2(n_pos=7, n_neg=5, extra=None) -> pd.DataFrame:
    linhas = []
    for i in range(n_pos):  # Jaccard 3/7 = 0,43; mesmo tamanho
        linhas.append(
            (
                f"p{i}",
                f"produto{i} marca{i} tipo{i} sabor{i} 500g",
                f"prod{i} marca{i} tp{i} sabor{i} 500g",
                "match",
            )
        )
    for i in range(n_neg):  # outro produto, mesmo tamanho, Jaccard 4/6 = 0,67
        linhas.append(
            (
                f"n{i}",
                f"creme item{i} sulminas queijo{i} 1200g",
                f"creme item{i} quata queijo{i} 1200g",
                "nao_match",
            )
        )
    linhas += extra or []
    return pd.DataFrame(linhas, columns=["id_par", "descricao_a", "descricao_b", "rotulo"])


def _parte_a(n=4) -> pd.DataFrame:
    linhas = [
        (
            f"t{i}",
            f"iogurte lote{i} danone morango 1kg",
            f"iogurte lote{i} danone morango 5kg",
            "neg_tamanho",
        )
        for i in range(n)
    ]
    linhas += [("pos0", "arroz a b c", "arroz a b d", "pos_ordem")]  # nunca é negativo
    return pd.DataFrame(linhas, columns=["id_par", "descricao_a", "descricao_b", "origem"])


def _proibidos(extra=None) -> pd.DataFrame:
    base = {
        "validacao": ["alfa beta gama delta"],
        "teste": ["epsilon zeta eta teta"],
        "amostra_cega": ["iota kappa lambda mu"],
        "benchmark_tail": ["nu xi omicron pi"],
    }
    linhas = [(t, f) for f, ts in base.items() for t in ts] + (extra or [])
    return pd.DataFrame(linhas, columns=["texto", "fonte"])


def _cfg_ex(**mud) -> dict:
    cfg = _cfg()
    cfg["exemplos_b2"] = {
        **cfg["exemplos_b2"],
        "n_positivos": 3,
        "n_negativos_b2": 2,
        "n_negativos_tamanho": 2,
        **mud,
    }
    return cfg


class TestConfigRodada2:
    def test_config_versionada_e_valida(self):
        cfg = g.carregar_config(CONFIG_R2)
        assert list(cfg["instrucoes"]) == ["c3_positivos_b2", "c4_positivo_negativo"]
        assert cfg["supports_temperature"] is False
        assert cfg["campos_saida"]["c4_positivo_negativo"] == [
            "descricao_original",
            "positivo",
            "negativo",
        ]
        assert cfg["documentos_por_instrucao"] * len(cfg["instrucoes"]) == 30
        assert cfg["metas"]["tamanho_preservado_minimo"] == 1.0

    def test_rodada_1_continua_valida(self):
        g.carregar_config(os.path.join(_ROOT, "configs", "teste_fluxo_generator.yaml"))

    @pytest.mark.parametrize(
        "chave, valor",
        [
            ("n_positivos", 0),
            ("n_positivos", 9),
            ("n_negativos_b2", -1),
            ("jaccard_positivo", [0.9, 0.4]),
            ("jaccard_positivo", [0.4]),
            ("jaccard_negativo_minimo", 1.5),
            ("seed", "x"),
        ],
    )
    def test_exemplos_b2_invalido_aborta(self, tmp_path, chave, valor):
        cfg = _cfg()
        cfg["exemplos_b2"][chave] = valor
        with pytest.raises(ValueError, match="exemplos_b2"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_campos_saida_precisa_cobrir_exatamente_as_instrucoes(self, tmp_path):
        cfg = _cfg()
        del cfg["campos_saida"]["c4_positivo_negativo"]
        with pytest.raises(ValueError, match="campos_saida"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_placeholder_desconhecido_na_instrucao_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["instrucoes"]["c3_positivos_b2"] += "\n{exemplos_segredo}"
        with pytest.raises(ValueError, match="exemplos_segredo"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_teto_de_30_continua_valendo(self, tmp_path):
        cfg = _cfg()
        cfg["documentos_por_instrucao"] = 16
        with pytest.raises(ValueError, match="documentos_por_instrucao"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_meta_fora_de_faixa_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["metas"]["jaccard_mediana"] = [0.8, 0.5]
        with pytest.raises(ValueError, match="metas"):
            g.carregar_config(_escrever(tmp_path, cfg))


class TestEscolherExemplos:
    def test_devolve_as_tres_listas_com_as_quantidades_da_config(self):
        ex = g.escolher_exemplos(_b2(), _parte_a(), _proibidos(), [], _cfg_ex())
        assert len(ex["positivos"]) == 3
        assert len(ex["negativos_b2"]) == 2
        assert len(ex["negativos_tamanho"]) == 2
        assert list(ex["positivos"].columns) == ["id_par", "descricao_a", "descricao_b"]

    def test_mesma_semente_mesmos_exemplos_semente_outra_muda(self):
        a = g.escolher_exemplos(_b2(), _parte_a(), _proibidos(), [], _cfg_ex())
        b = g.escolher_exemplos(_b2(), _parte_a(), _proibidos(), [], _cfg_ex())
        c = g.escolher_exemplos(_b2(), _parte_a(), _proibidos(), [], _cfg_ex(seed=1))
        assert list(a["positivos"]["id_par"]) == list(b["positivos"]["id_par"])
        assert list(a["positivos"]["id_par"]) != list(c["positivos"]["id_par"])

    def test_nao_depende_da_ordem_das_linhas(self):
        a = g.escolher_exemplos(_b2(), _parte_a(), _proibidos(), [], _cfg_ex())
        b = g.escolher_exemplos(
            _b2().sample(frac=1, random_state=3), _parte_a(), _proibidos(), [], _cfg_ex()
        )
        assert list(a["positivos"]["id_par"]) == list(b["positivos"]["id_par"])

    def test_positivo_so_com_match_mesmo_tamanho_e_jaccard_na_faixa(self):
        extra = [
            ("x1", "agua mineral lote 500ml", "agua mineral lote 500ml", "match"),  # idêntico
            ("x2", "cafe forte marca 250g", "cafe forte marca 500g", "match"),  # tamanho mudou
            ("x3", "a b c d e f 1kg", "q r s t u v 1kg", "match"),  # Jaccard ~0,08
            ("x4", "chá limão leão 290ml", "chá limão leão lata 290ml", "nao_match"),  # não é match
        ]
        ex = g.escolher_exemplos(
            _b2(7, 5, extra), _parte_a(), _proibidos(), [], _cfg_ex(n_positivos=7)
        )
        assert set(ex["positivos"]["id_par"]) == {f"p{i}" for i in range(7)}

    def test_negativo_b2_so_nao_match_de_mesmo_tamanho_e_parecido(self):
        extra = [
            ("y1", "sabao omo 1kg", "sabao ype 5kg", "nao_match"),  # tamanho diferente: não é da B2
            ("y2", "a b c d 1kg", "w x y z 1kg", "nao_match"),  # nada parecido
        ]
        ex = g.escolher_exemplos(
            _b2(7, 5, extra), _parte_a(), _proibidos(), [], _cfg_ex(n_negativos_b2=5)
        )
        assert set(ex["negativos_b2"]["id_par"]) == {f"n{i}" for i in range(5)}

    def test_negativo_de_tamanho_vem_so_de_neg_tamanho_e_tem_tamanho_diferente(self):
        ex = g.escolher_exemplos(
            _b2(), _parte_a(), _proibidos(), [], _cfg_ex(n_negativos_tamanho=4)
        )
        assert set(ex["negativos_tamanho"]["id_par"]) == {f"t{i}" for i in range(4)}
        assert "pos0" not in set(ex["negativos_tamanho"]["id_par"])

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
    def test_exemplo_que_vaza_de_qualquer_fonte_e_excluido(self, lado, proibido):
        b2 = _b2(7, 5)
        b2.loc[0, lado] = proibido.upper()  # idêntico depois de normalizar
        ex = g.escolher_exemplos(b2, _parte_a(), _proibidos(), [], _cfg_ex(n_positivos=6))
        assert "p0" not in set(ex["positivos"]["id_par"])
        with pytest.raises(ValueError, match="candidatos"):
            g.escolher_exemplos(b2, _parte_a(), _proibidos(), [], _cfg_ex(n_positivos=7))

    def test_quase_duplicata_de_proibido_tambem_e_excluida(self):
        b2 = _b2(7, 5)
        # par válido (mesmo tamanho, Jaccard 6/14 = 0,43) com um lado quase igual a um proibido
        b2.loc[1, "descricao_a"] = "luz sol lua mar rio ceu terra fogo vento neve 500g"
        b2.loc[1, "descricao_b"] = "luz sol lua mar rio xxx1 yyy1 zzz1 500g"
        proib = _proibidos([("luz sol lua mar rio ceu terra fogo vento neve", "teste")])
        sem = g.escolher_exemplos(b2, _parte_a(), _proibidos(), [], _cfg_ex(n_positivos=7))
        assert "p1" in set(sem["positivos"]["id_par"])  # controle: sem o proibido o par entra
        com = g.escolher_exemplos(b2, _parte_a(), proib, [], _cfg_ex(n_positivos=6))
        assert "p1" not in set(com["positivos"]["id_par"])
        with pytest.raises(ValueError, match="candidatos"):
            g.escolher_exemplos(b2, _parte_a(), proib, [], _cfg_ex(n_positivos=7))

    def test_exemplo_igual_a_documento_de_entrada_e_excluido(self):
        b2 = _b2(7, 5)
        entrada = [b2.loc[2, "descricao_b"].upper()]
        ex = g.escolher_exemplos(b2, _parte_a(), _proibidos(), entrada, _cfg_ex(n_positivos=6))
        assert "p2" not in set(ex["positivos"]["id_par"])

    def test_candidatos_insuficientes_aborta(self):
        with pytest.raises(ValueError, match="candidatos"):
            g.escolher_exemplos(_b2(2, 5), _parte_a(), _proibidos(), [], _cfg_ex(n_positivos=3))

    def test_coluna_ausente_aborta(self):
        with pytest.raises(ValueError, match="rotulo"):
            g.escolher_exemplos(
                _b2().drop(columns="rotulo"), _parte_a(), _proibidos(), [], _cfg_ex()
            )

    def test_b2_vazia_aborta(self):
        with pytest.raises(ValueError, match="vazio"):
            g.escolher_exemplos(_b2().iloc[0:0], _parte_a(), _proibidos(), [], _cfg_ex())

    def test_nao_altera_as_entradas(self):
        b2, pa = _b2(), _parte_a()
        b0, p0 = b2.copy(), pa.copy()
        g.escolher_exemplos(b2, pa, _proibidos(), [], _cfg_ex())
        pd.testing.assert_frame_equal(b2, b0)
        pd.testing.assert_frame_equal(pa, p0)


class TestMontarInstrucao:
    def _ex(self):
        pos = pd.DataFrame(
            {
                "id_par": ["p"],
                "descricao_a": ["Vinho Tinto 750ml"],
                "descricao_b": ["VINHO TTO 750ML"],
            }
        )
        neg = pd.DataFrame(
            {"id_par": ["n"], "descricao_a": ["Creme A 1kg"], "descricao_b": ["Creme B 1kg"]}
        )
        neg2 = pd.DataFrame(
            {"id_par": ["t"], "descricao_a": ["Iogurte 1kg"], "descricao_b": ["Iogurte 5kg"]}
        )
        return {"positivos": pos, "negativos_b2": neg, "negativos_tamanho": neg2}

    def test_preenche_os_dois_marcadores(self):
        texto = g.montar_instrucao("P:\n{exemplos_positivos}\nN:\n{exemplos_negativos}", self._ex())
        assert "Vinho Tinto 750ml ~ VINHO TTO 750ML" in texto
        assert "Creme A 1kg ~ Creme B 1kg" in texto and "Iogurte 1kg ~ Iogurte 5kg" in texto
        assert "{" not in texto

    def test_instrucao_sem_marcador_de_negativo_nao_exige_negativos(self):
        ex = self._ex()
        ex["negativos_b2"] = ex["negativos_b2"].iloc[0:0]
        ex["negativos_tamanho"] = ex["negativos_tamanho"].iloc[0:0]
        assert "VINHO TTO" in g.montar_instrucao("{exemplos_positivos}", ex)

    def test_marcador_sem_exemplos_aborta(self):
        ex = self._ex()
        ex["positivos"] = ex["positivos"].iloc[0:0]
        with pytest.raises(ValueError, match="exemplos_positivos"):
            g.montar_instrucao("{exemplos_positivos}", ex)

    def test_marcador_desconhecido_aborta(self):
        with pytest.raises(ValueError, match="exemplos_x"):
            g.montar_instrucao("{exemplos_x}", self._ex())

    def test_nao_usa_format_e_aguenta_chaves_de_json(self):
        assert '{"a": 1}' in g.montar_instrucao('{"a": 1} {exemplos_positivos}', self._ex())


class TestMetas:
    METAS = {
        "identica_maxima": 0.15,
        "jaccard_mediana": [0.50, 0.79],
        "tokens_novos_mediana": [0.10, 0.30],
        "tamanho_preservado_minimo": 1.0,
    }

    def _m(self, **mud):
        base = {
            "taxa_identica_ao_original": 0.10,
            "jaccard": {"mediana": 0.60},
            "tokens_novos": {"mediana": 0.20},
            "tamanho_preservado": 1.0,
        }
        base.update(mud)
        return base

    def test_tudo_dentro_da_meta(self):
        assert all(g.avaliar_metas(self._m(), self.METAS).values())

    def test_cada_meta_falha_isoladamente(self):
        r = g.avaliar_metas(self._m(taxa_identica_ao_original=0.40), self.METAS)
        assert r["identica"] is False and r["jaccard"] is True
        assert g.avaliar_metas(self._m(jaccard={"mediana": 1.0}), self.METAS)["jaccard"] is False
        assert (
            g.avaliar_metas(self._m(tokens_novos={"mediana": 0.0}), self.METAS)["tokens_novos"]
            is False
        )
        assert g.avaliar_metas(self._m(tamanho_preservado=0.97), self.METAS)["tamanho"] is False

    def test_limites_sao_inclusivos(self):
        m = self._m(
            taxa_identica_ao_original=0.15,
            jaccard={"mediana": 0.79},
            tokens_novos={"mediana": 0.10},
        )
        assert all(g.avaliar_metas(m, self.METAS).values())


class TestModelosDocumento:
    """Os exemplos precisam chegar ao prompt de cada documento (o plano os descarta)."""

    def test_config_versionada_tem_modelo_por_instrucao_com_descricao(self):
        cfg = g.carregar_config(CONFIG_R2)
        assert set(cfg["modelos_documento"]) == set(cfg["instrucoes"])
        assert all("{descricao}" in m for m in cfg["modelos_documento"].values())

    def test_modelo_sem_descricao_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["modelos_documento"]["c3_positivos_b2"] = "so exemplos {exemplos_positivos}"
        with pytest.raises(ValueError, match="modelos_documento"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_marcador_desconhecido_no_modelo_aborta(self, tmp_path):
        cfg = _cfg()
        cfg["modelos_documento"]["c3_positivos_b2"] += " {segredo}"
        with pytest.raises(ValueError, match="segredo"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_chaves_do_modelo_precisam_cobrir_as_instrucoes(self, tmp_path):
        cfg = _cfg()
        del cfg["modelos_documento"]["c4_positivo_negativo"]
        with pytest.raises(ValueError, match="modelos_documento"):
            g.carregar_config(_escrever(tmp_path, cfg))

    def test_montar_instrucao_deixa_marcador_pedido_intacto(self):
        pos = pd.DataFrame({"id_par": ["p"], "descricao_a": ["A 1kg"], "descricao_b": ["B 1kg"]})
        vazio = pos.iloc[0:0]
        ex = {"positivos": pos, "negativos_b2": vazio, "negativos_tamanho": vazio}
        texto = g.montar_instrucao("{exemplos_positivos} | {descricao}", ex, deixar=("descricao",))
        assert "A 1kg ~ B 1kg" in texto and texto.endswith("{descricao}")
        with pytest.raises(ValueError, match="descricao"):
            g.montar_instrucao("{exemplos_positivos} | {descricao}", ex)

    def test_montar_documento_com_exemplos_poe_a_descricao_no_fim(self):
        pos = pd.DataFrame({"id_par": ["p"], "descricao_a": ["A 1kg"], "descricao_b": ["B 1kg"]})
        vazio = pos.iloc[0:0]
        ex = {"positivos": pos, "negativos_b2": vazio, "negativos_tamanho": vazio}
        doc = g.montar_documento_com_exemplos(
            "Exemplos:\n{exemplos_positivos}\n\nDescrição do produto a variar: {descricao}",
            ex,
            "  Arroz  5kg ",
        )
        assert "A 1kg ~ B 1kg" in doc and doc.endswith("Descrição do produto a variar: Arroz 5kg")

    def test_documento_curto_aborta(self):
        pos = pd.DataFrame({"id_par": ["p"], "descricao_a": ["a"], "descricao_b": ["b"]})
        ex = {"positivos": pos, "negativos_b2": pos.iloc[0:0], "negativos_tamanho": pos.iloc[0:0]}
        with pytest.raises(ValueError, match="50"):
            g.montar_documento_com_exemplos("{descricao}", ex, "x")


class TestFiltroDeterministico:
    """Regras objetivas (sem LLM) para dizer quantos exemplos gerados seriam aproveitáveis."""

    def _g(self, linhas):
        return pd.DataFrame(linhas, columns=["instrucao", "grupo", "original", "variacao", "tipo"])

    def test_positivo_cada_regra_remove_o_que_deve(self):
        orig = "Bala Bubbaloo Blueberry 82,5g"
        quadro = self._g(
            [
                (
                    "c3",
                    "d1",
                    orig,
                    "BALA BUBBALOO BLUEBERRY 82,5G.",
                    "positivo",
                ),  # só caixa/pontuação
                ("c3", "d1", orig, "Bubbaloo Bala Blueberry 82,5g", "positivo"),  # só reordenação
                (
                    "c3",
                    "d1",
                    orig,
                    "Bubbaloo Bala Blueberry 82,5g",
                    "positivo",
                ),  # duplicata da irmã
                ("c3", "d1", orig, "Bala Bubbaloo Blueberry 100g", "positivo"),  # tamanho mudou
                ("c3", "d1", orig, "Bala Bubbaloo Blueberry Sabor 82,5g", "positivo"),  # passa tudo
                (
                    "c3",
                    "d1",
                    orig,
                    "Bala Bubbaloo Blueberry Gum 82,5g",
                    "positivo",
                ),  # cópia de exemplo
            ]
        )
        r = g.aplicar_filtro(quadro, {g._normalizar("Bala Bubbaloo Blueberry Gum 82,5g")})[
            "c3/positivo"
        ]
        assert r["n"] == 6
        assert r["apos_diferente_do_original"] == 5
        assert r["apos_nao_duplicata_irma"] == 4
        assert r["apos_tamanho_preservado"] == 3  # sai só a de 100g
        assert r["apos_nao_copia_de_exemplo"] == 2
        assert (
            r["apos_mais_que_reordenacao"] == 1
        )  # a reordenação pura sai; fica a que acrescenta "Sabor"
        assert r["aprovadas"] == 1 and r["rendimento"] == pytest.approx(1 / 6)

    def test_negativo_subconjunto_do_original_nao_conta_como_outro_sku(self):
        quadro = self._g(
            [
                ("c4", "d1", "Kiwi Importado 230g", "Kiwi 230g", "negativo"),  # só perdeu palavra
                (
                    "c4",
                    "d2",
                    "Kiwi Importado 230g",
                    "Kiwi Importado",
                    "negativo",
                ),  # só perdeu o tamanho
                (
                    "c4",
                    "d3",
                    "Kiwi Importado 230g",
                    "Kiwi Gold Zespri 230g",
                    "negativo",
                ),  # token novo
                (
                    "c4",
                    "d4",
                    "Kiwi Importado 230g",
                    "Kiwi Importado 500g",
                    "negativo",
                ),  # tamanho diferente
            ]
        )
        r = g.aplicar_filtro(quadro, set())["c4/negativo"]
        assert r["apos_outro_sku_detectavel"] == 2 and r["aprovadas"] == 2

    def test_grupos_separados_por_instrucao_e_tipo(self):
        quadro = self._g(
            [
                ("c3_x", "d1", "a b 1kg", "a b c 1kg", "positivo"),
                ("c4_y", "d1", "a b 1kg", "a b d 1kg", "positivo"),
                ("c4_y", "d1", "a b 1kg", "q r 1kg", "negativo"),
            ]
        )
        assert set(g.aplicar_filtro(quadro, set())) == {"c3/positivo", "c4/positivo", "c4/negativo"}

    def test_duplicata_so_vale_dentro_do_mesmo_documento(self):
        quadro = self._g(
            [
                ("c3", "d1", "a b 1kg", "a b c 1kg", "positivo"),
                ("c3", "d2", "x y 1kg", "x y c 1kg", "positivo"),
            ]
        )
        assert g.aplicar_filtro(quadro, set())["c3/positivo"]["apos_nao_duplicata_irma"] == 2

    def test_vazio_aborta(self):
        with pytest.raises(ValueError, match="vazio"):
            g.aplicar_filtro(self._g([]), set())

    def test_nao_altera_a_entrada(self):
        quadro = self._g([("c3", "d1", "a b 1kg", "a b c 1kg", "positivo")])
        antes = quadro.copy()
        g.aplicar_filtro(quadro, set())
        pd.testing.assert_frame_equal(quadro, antes)


class TestFiltroNegativoIgnoraUnidade:
    def test_separar_ou_escrever_a_unidade_de_outro_jeito_nao_e_outro_sku(self):
        quadro = pd.DataFrame(
            [
                ("c4", "d1", "Kiwi Importado 230g", "Kiwi Importado 230 g", "negativo"),
                ("c4", "d2", "Kiwi Importado 230g", "Kiwi Importado 230 gramas", "negativo"),
                ("c4", "d3", "Kiwi Importado 230g", "Kiwi Gold 230g", "negativo"),  # palavra nova
            ],
            columns=["instrucao", "grupo", "original", "variacao", "tipo"],
        )
        r = g.aplicar_filtro(quadro, set())["c4/negativo"]
        assert r["apos_outro_sku_detectavel"] == 1 and r["aprovadas"] == 1
