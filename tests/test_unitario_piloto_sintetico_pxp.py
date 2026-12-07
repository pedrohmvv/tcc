"""
test_unitario_piloto_sintetico_pxp.py — Camada 1: medidas, faixas, regras de SKU, sementes,
sorteio dinâmico, filtros e decisão do piloto de positivos sintéticos produto × produto (ADR-0022).

Textos inventados (nenhum vem da validação, do teste ou da TAIL). O piloto gera só positivos de
treino; o que se testa aqui é o que é determinístico: as distâncias, a regra que confere o `A`
(tamanho, marca e variante), o hold-out que nunca vira semente, o sorteio estável pela seed, os
filtros (cópia, contaminação, trivial, quase-duplicata, vazamento) e a regra de decisão
pré-registrada.
"""

import importlib.util
import os

import numpy as np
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


p = _load("piloto_sintetico_pxp.py")
CONFIG = os.path.join(_ROOT, "configs", "piloto_sintetico_pxp.yaml")


def _cfg() -> dict:
    with open(CONFIG, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _vocab(extra=()):
    textos = [
        "Biscoito Recheado Chocolate Marca Comum 100g",
        "Biscoito Agua e Sal Marca Comum 200g",
        "Refrigerante Cola Marca Comum 2L",
        "Leite Integral Marca Comum 1L",
        "Cerveja Pilsen Marca Comum 350ml",
    ] * 60 + [
        "Biscoito Recheadinho Zumbauco Chocolate 104g",
        "Cachaca Ouro Ypiranha 965ml",
        "Tempero Sabor Amix Sem Pimenta 300g",
        *extra,
    ]
    return p.Vocabulario.de_textos(textos, df_raro=0.005)


# ── normalização e medidas ──────────────────────────────────────────────────────────────────────
def test_normalizar_junta_apostrofo_e_tira_acento_e_caixa():
    assert p.normalizar("Gin Rock's 995ml") == "gin rocks 995ml"
    assert p.normalizar("Água Sanitária DRAGÃO 2L") == "agua sanitaria dragao 2l"
    assert p.normalizar("Coca-Cola  Lata") == "coca cola lata"


def test_sim_tok_e_sim_car_ignoram_caixa_e_acento():
    assert p.sim_tok("AGUA SANITARIA DRAGAO 2L", "Água Sanitária Dragão 2L") == 1.0
    assert p.sim_car("AGUA SANITARIA DRAGAO 2L", "Água Sanitária Dragão 2L") == 1.0
    assert p.sim_tok("a b c d", "a b x y") == pytest.approx(2 / 6)


def test_faixas_pelas_duas_medidas():
    f = _cfg()["faixas"]
    assert p.faixa("Agua Sanitaria Dragao 2L", "AGUA SANITARIA DRAGAO 2L", f) == "D"
    assert p.faixa("Lasanha Seara 4 Queijos 600g", "Lasanha 4 Queijos Seara 600g", f) == "D"
    assert (
        p.faixa(
            "RECHEADINHO BAUDUCCO CHOC 104G",
            "Biscoito Recheio Chocolate Bauducco Recheadinho Pacote 104g",
            f,
        )
        == "A"
    )
    assert p.faixa("Aveia Nestle Flocos Finos 170g", "Aveia em Flocos Nestle 170g", f) == "B"
    assert p.faixa("Presunto Seara Fatiado 180g", "Presunto Cozido Fatiado Seara 180g", f) == "C"


def test_casa_token_abreviacao_prefixo_e_digitacao():
    assert p.casa_token("choc", ["chocolate"])
    assert p.casa_token("bisc", ["biscoito"])
    assert p.casa_token("eisenbanh", ["eisenbahn"])  # digitação: transposição (OSA = 1)
    assert p.casa_token("ypioca", ["ypiocas"])
    assert p.casa_token("tto", ["tinto"])  # subsequência com a mesma inicial
    assert not p.casa_token("nestle", ["garoto"])


def test_classes_de_ruido():
    assert "ordem" in p.classes_ruido(
        "Tempero Misto Dona Clara 100g", "Tempero Dona Clara Misto 100g"
    )
    assert "abreviacao" in p.classes_ruido("FANTA LAR PET 2,5L", "Refrigerante Fanta Laranja 2,5l")
    assert "unidade" in p.classes_ruido("51 ICE LIMAO 275 ML", "Aguardente Ice 51 Limao 275ml")
    assert "descritivas" in p.classes_ruido(
        "Oleo de Soja Vitaliv 900ml", "Oleo de Soja Vitaliv 900ml Pet"
    )
    assert p.classes_ruido("Agua de Coco 1L", "AGUA DE COCO 1L") == ["so_caixa_acento"]


# ── regras de SKU (conferem o `A` sem LLM) ──────────────────────────────────────────────────────
def test_tamanho_com_equivalencia_de_unidade():
    assert p.tamanho_ok("Refri Cola 1L", "Refrigerante Cola 1000ml")
    assert p.tamanho_ok("Leite 0,9L", "LEITE 900ML")
    assert not p.tamanho_ok("Refri Cola 1L", "Refrigerante Cola 900ml")
    assert not p.tamanho_ok("Refri Cola 1L", "Refrigerante Cola")  # sem tamanho não confere
    assert not p.tamanho_ok("Refri Cola 1L", "Refrigerante Cola 1L 2L")  # número novo


def test_tamanho_da_ancora_usa_und_quando_o_texto_nao_tem():
    assert p.tamanho_ok_ancora("Biscoito Zumbauco 104g", "Biscoito Zumbauco", 104, "G")
    assert not p.tamanho_ok_ancora("Biscoito Zumbauco 100g", "Biscoito Zumbauco", 104, "G")
    assert p.tamanho_ok_ancora("Cachaca 965ml", "Caninha 965ml", None, None)


def test_marca_ok_exige_um_token_raro_casado():
    v = _vocab()
    assert p.marca_ok("RECHEADINHO ZUMBAUCO CHOC 104G", "Biscoito Recheadinho Zumbauco 104g", v)
    assert not p.marca_ok(
        "Biscoito Zumbauco Chocolate 104g", "Biscoito Outramarca Chocolate 104g", v
    )


def test_mais_raro_preservado():
    v = _vocab(extra=("Cachaca Ouro Comum 1L",) * 5)  # cachaca e ouro comuns; ypiranha rara
    assert p.mais_raro_preservado("Cachaca Ouro Ypiranha 965ml", "CANINHA YPIRANHA OURO 965ML", v)
    assert not p.mais_raro_preservado("Cachaca Ouro Ypiranha 965ml", "Cachaca Ouro Marca 965ml", v)


def test_conflito_de_variante():
    lex = _cfg()["lexico_variante"]
    assert p.conflito_variante(
        "Tempero Sabor Amix Sem Pimenta 300g", "SABOR AMIX C PIMENTA 300G", lex
    )
    assert p.conflito_variante("Refri Cola Zero 2L", "Refri Cola Light 2L", lex)
    assert p.conflito_variante("Biscoito Morango 100g", "Biscoito Chocolate 100g", lex)
    assert not p.conflito_variante("Biscoito Chocolate 100g", "BISC CHOC 100G", lex)
    assert not p.conflito_variante("Refri Cola Zero 2L", "Refri Cola 2L", lex)  # não especificado
    assert not p.conflito_variante("Cafe com Leite 200g", "Cafe c Leite 200g", lex)


# ── pool, hold-out e sementes ───────────────────────────────────────────────────────────────────
def _pool(n=60):
    linhas = []
    for i in range(n):
        if i % 4 == 0:  # D
            a, b = f"Produto{i} Marca{i} 100g", f"PRODUTO{i} MARCA{i} 100G"
        elif i % 4 == 1:  # A
            a, b = (
                f"PROD{i} MRC{i} 100G",
                f"Biscoito Recheado Produto{i} Marca{i} Pacote Grande 100g",
            )
        elif i % 4 == 2:  # B
            a, b = f"Produto{i} Marca{i} Tipo 100g", f"Marca{i} Produto{i} Tipo Lata Grande 100g"
        else:  # C
            a, b = (
                f"Produto{i} Marca{i} Tipo Sabor 100g",
                f"Produto{i} Marca{i} Tipo Sabor Pote 100g",
            )
        linhas.append((f"par{i:03d}", f"a{i}", f"b{i}", a, b))
    return pd.DataFrame(linhas, columns=["id_par", "id_a", "id_b", "descricao_a", "descricao_b"])


def test_anotar_pool_e_holdout_estratificado_disjunto_e_estavel():
    cfg = _cfg()
    pool = p.anotar_pool(_pool(), cfg)
    assert set(pool["faixa"]) == {"A", "B", "C", "D"}
    h1, s1 = p.separar_holdout(pool, 0.15, seed=5)
    h2, s2 = p.separar_holdout(pool.sample(frac=1, random_state=3), 0.15, seed=5)
    assert list(h1["id_par"]) == list(h2["id_par"]) and list(s1["id_par"]) == list(s2["id_par"])
    assert not set(h1["id_par"]) & set(s1["id_par"])
    assert set(h1["faixa"]) == {"A", "B", "C", "D"}  # estratificado
    assert "D" not in set(s1["faixa"])  # trivial não vira semente
    assert len(h1) == pytest.approx(0.15 * len(pool), abs=4)


def test_conflito_de_variante_fica_fora_do_holdout_e_das_sementes():
    pool = _pool(20)
    pool.loc[1, ["descricao_a", "descricao_b"]] = [
        "Tempero Sabor Amix Sem Pimenta 300g",
        "SABOR AMIX C PIMENTA 300G",
    ]
    anotado = p.anotar_pool(pool, _cfg())
    h, s = p.separar_holdout(anotado, 0.15, seed=1)
    assert "par001" not in set(h["id_par"]) | set(s["id_par"])


def test_sorteio_um_por_cluster_uso_balanceado_e_estavel():
    sementes = pd.DataFrame(
        {
            "id_par": [f"s{i}" for i in range(30)],
            "faixa": ["A"] * 10 + ["B"] * 10 + ["C"] * 10,
            "cluster": [i % 5 for i in range(30)],
        }
    )
    uso1, uso2 = {}, {}
    escolhas1 = [
        p.sortear_sementes(sementes, {"A": 3, "B": 2}, np.random.default_rng(i), uso1)
        for i in range(10)
    ]
    escolhas2 = [
        p.sortear_sementes(sementes, {"A": 3, "B": 2}, np.random.default_rng(i), uso2)
        for i in range(10)
    ]
    assert escolhas1 == escolhas2
    for esc in escolhas1:
        assert len(esc) == len(set(esc)) == 5
        clusters_a = sementes.set_index("id_par").loc[esc[:3], "cluster"]
        assert clusters_a.nunique() == 3  # clusters distintos dentro da faixa
    usos_a = [uso1.get(f"s{i}", 0) for i in range(10)]
    assert sum(usos_a) == 30 and min(usos_a) >= 1
    assert max(usos_a) <= int(np.ceil(3 * 1.5))  # teto do plano: média x 1,5


def test_sorteio_respeita_exclusao():
    sementes = pd.DataFrame({"id_par": ["x", "y", "z"], "faixa": ["A"] * 3, "cluster": [0, 1, 2]})
    esc = p.sortear_sementes(
        sementes, {"A": 2}, np.random.default_rng(0), {}, permitido=lambda i: i != "x"
    )
    assert sorted(esc) == ["y", "z"]


def test_plano_de_faixas_respeita_proporcao_e_seed():
    plano = p.plano_faixas(30, {"A": 0.5, "B": 0.35, "C": 0.15}, seed=1)
    assert len(plano) == 30
    assert plano.count("A") == 15 and plano.count("B") in (10, 11) and plano.count("C") in (4, 5)
    assert plano == p.plano_faixas(30, {"A": 0.5, "B": 0.35, "C": 0.15}, seed=1)


def test_documento_tem_50_caracteres_e_exemplos_sem_token_raro_da_ancora():
    doc = p.montar_documento_piloto(
        "Leite 1L",
        [("BISC CHOC 100G", "Biscoito Chocolate 100g")],
        "escreva como cupom",
    )
    assert len(doc) >= 50
    assert "PRODUTO: Leite 1L" in doc and "BISC CHOC 100G || Biscoito Chocolate 100g" in doc
    assert "ESTILO-ALVO: escreva como cupom" in doc


def test_custom_instructions_mudam_por_rotacao_e_neutralizam_ocr():
    cfg = _cfg()
    a = p.montar_custom_instructions(cfg, "A", "diretiva um", ["biscoito", "cerveja", "sabao"])
    b = p.montar_custom_instructions(cfg, "B", "diretiva dois", ["vinho", "leite", "arroz"])
    assert a != b
    for texto in (a, b):
        assert "OCR" in texto and 'sempre a letra "A"' in texto
    assert "diretiva um" in a and "biscoito" in a


def test_estilo_da_ancora_decide_a_direcao():
    assert p.direcao_da_ancora("FANTA LAR PET 2,5L") == "expandir"
    assert p.direcao_da_ancora("Refrigerante Fanta Laranja Garrafa Pet 2,5l") == "abreviar"


# ── filtros determinísticos ─────────────────────────────────────────────────────────────────────
def _contexto(proibidos_textos=("Texto Proibido Do Teste 500g",), sementes_textos=()):
    v = _vocab(
        extra=(
            "Cerveja Lupulada Brahmix 350ml",
            "Vinho Tinto Casilleiro 750ml",
            *(["Vinho Tinto Comum 750ml"] * 10),  # vinho e tinto comuns; casilleiro raro
        )
    )
    proibidos = pd.DataFrame(
        {"texto": list(proibidos_textos), "fonte": ["teste"] * len(proibidos_textos)}
    )
    return p.ContextoFiltro(
        vocab=v,
        lexico=_cfg()["lexico_variante"],
        proibidos=proibidos,
        textos_sementes=list(sementes_textos),
        limiar=0.9,
    )


def _pares(linhas, braco="braco1"):
    base = {
        "braco": braco,
        "unidade": "r00",
        "formato_ok": True,
        "textos_exemplo": [[]] * len(linhas),
        "und_val_ancora": None,
        "und_med_ancora": None,
    }
    df = pd.DataFrame(linhas, columns=["descricao_a", "descricao_b"])
    for k, val in base.items():
        df[k] = val if not isinstance(val, list) else val
    df["item"] = [f"i{k}" for k in range(len(df))]
    return df


def test_filtro_cada_motivo_na_ordem():
    ctx = _contexto(sementes_textos=["Cerveja Lupulada Brahmix 350ml", "BRAHMIX LUPUL 350ML"])
    pares = _pares(
        [
            ("Vinho Tinto Casilleiro 750ml", "VINHO TTO CASILLEIRO 750ML"),  # sobrevive
            ("Cerveja Lupulada Brahmix 350ml", "CERV BRAHMIX 350ML"),  # cópia de semente
            ("Vinho Tinto Casilleiro 750ml", "VINHO TINTO CASILLEIRO 750ML"),  # trivial
            ("Vinho Tinto Casilleiro 750ml", "VINHO TTO CASILLEIRO 1L"),  # tamanho
            ("Vinho Tinto Casilleiro 750ml", "Vinho Tinto Outra 750ml"),  # marca
            ("Vinho Tinto Casilleiro 750ml", "VINHO BRANCO CASILLEIRO 750ML"),  # variante
            (
                "VINHO TTO CASILLEIRO 750ML",
                "Vinho Tinto Casilleiro 750ml",
            ),  # quase-dup (lados trocados)
            ("Texto Proibido Do Teste 500g", "TEXTO PROIBIDO TESTE 500G"),  # vazamento
        ]
    )
    pares.loc[1, "formato_ok"] = True
    r = p.aplicar_filtros(pares, ctx)
    assert list(r["descarte"]) == [
        None,
        "copia",
        "trivial",
        "sku_tamanho",
        "sku_marca",
        "sku_variante",
        "quase_duplicata",
        "vazamento",
    ]


def test_filtro_formato_e_primeiro():
    pares = _pares([("x", "y")])
    pares.loc[0, "formato_ok"] = False
    assert p.aplicar_filtros(pares, _contexto())["descarte"].tolist() == ["formato"]


def test_contaminacao_no_braco2():
    ctx = _contexto()
    pares = _pares([("Vinho Tinto Casilleiro 750ml", "VINHO CASILLEIRO BRAHMIX 750ML")], "braco2")
    pares["textos_exemplo"] = [["Cerveja Lupulada Brahmix 350ml"]]
    assert p.aplicar_filtros(pares, ctx)["descarte"].tolist() == ["contaminacao"]


def test_vazamento_residual_aborta():
    ctx = _contexto()
    sobreviventes = pd.DataFrame(
        {"descricao_a": ["Texto Proibido Do Teste 500g"], "descricao_b": ["outro 500g"]}
    )
    with pytest.raises(p.VazamentoError):
        p.exigir_sem_vazamento_final(sobreviventes, ctx, lados=("descricao_a", "descricao_b"))


# ── estatística, gates e decisão ────────────────────────────────────────────────────────────────
def test_wilson():
    lo, hi = p.wilson(20, 200)
    assert lo == pytest.approx(0.066, abs=0.001) and hi == pytest.approx(0.149, abs=0.001)


def test_entropia_normalizada():
    assert p.entropia_normalizada(["a", "a", "b", "b"], k=2) == pytest.approx(1.0)
    assert p.entropia_normalizada(["a"] * 5, k=3) == pytest.approx(0.0)


def _rel(nome, passa=True, d=0.5, custo=1.0, n=150):
    return {
        "braco": nome,
        "gates": {"G1": passa, "G2": True},
        "diversidade_bootstrap": [d] * 200,
        "custo_por_sobrevivente": custo / n,
        "sobreviventes": n,
    }


def _ap(nome, sku_n=0, plaus_n=0):
    return {nome: {"mesmo_sku_n": sku_n, "plausivel_n": plaus_n}}


def test_decidir_reprova_e_escolhe_maior_diversidade():
    cfg = _cfg()
    rels = [_rel("braco1", d=0.6), _rel("braco2", d=0.4), _rel("braco3", passa=False, d=0.9)]
    rels[0]["diversidade_bootstrap"] = list(np.linspace(0.58, 0.62, 200))
    rels[1]["diversidade_bootstrap"] = list(np.linspace(0.38, 0.42, 200))
    ap = {**_ap("braco1"), **_ap("braco2"), **_ap("braco3"), "controles_s": 4, "controles_n": 4}
    d = p.decidir(rels, ap, cfg)
    assert d["vencedor"] == "braco1" and d["passam"] == ["braco1", "braco2"]
    assert d["motivo"] == "maior_diversidade"


def test_decidir_empate_vai_ao_custo_e_depois_a_simplicidade():
    cfg = _cfg()
    ap = {**_ap("braco1"), **_ap("braco2"), "controles_s": 4, "controles_n": 4}
    rels = [_rel("braco1", custo=1.0), _rel("braco2", custo=2.0)]
    assert p.decidir(rels, ap, cfg)["vencedor"] == "braco1"
    rels = [_rel("braco1", custo=1.0), _rel("braco2", custo=1.1)]
    d = p.decidir(rels, ap, cfg)
    assert d["vencedor"] == "braco2" and d["motivo"] == "simplicidade"


def test_decidir_conferencia_reprova_e_controles_invalidam():
    cfg = _cfg()
    rels = [_rel("braco1"), _rel("braco2")]
    ap = {**_ap("braco1", sku_n=3), **_ap("braco2"), "controles_s": 4, "controles_n": 4}
    assert p.decidir(rels, ap, cfg)["vencedor"] == "braco2"
    ap = {**_ap("braco1"), **_ap("braco2"), "controles_s": 2, "controles_n": 4}
    assert p.decidir(rels, ap, cfg)["status"] == "conferencia_invalida"


def test_decidir_sem_aprovado_nao_tem_vencedor():
    cfg = _cfg()
    rels = [_rel("braco1", passa=False)]
    ap = {**_ap("braco1"), "controles_s": 4, "controles_n": 4}
    d = p.decidir(rels, ap, cfg)
    assert d["vencedor"] is None and d["status"] == "nenhum_passa"
