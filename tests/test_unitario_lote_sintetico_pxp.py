"""
test_unitario_lote_sintetico_pxp.py — Camada 1: filtros posteriores e consolidação do lote final
de positivos sintéticos produto × produto (ADR-0022, emenda de 2026-12-01).

Textos inventados (nenhum vem da validação, do teste ou da TAIL). Nada aqui chama o gerador. O que
se testa: o artefato de catálogo (`|`/"categoria"), os cortes posteriores (`sim_tok` < 0,10 e
`sim_car` >= 0,90), a deduplicação entre fontes (par sem orientação, cosseno >= 0,9, prioridade
configurável), a exclusão de texto gerado igual a produto real do treino e a consolidação dos
sobreviventes do piloto (682 -> 662 -> 645 -> 543 na base real, se ela existir nesta máquina).
"""

import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lt = _load("lote_sintetico_pxp.py")

CFG = {
    "limiar_quase_duplicata": 0.9,
    "cortes": {"sim_tok_minimo": 0.10, "sim_car_maximo": 0.90},
    "prioridade_fontes": ["braco2", "braco1", "braco3"],
}


def _par(fonte: str, item: str, a: str, b: str, **extra) -> dict:
    return {
        "fonte": fonte,
        "braco": fonte,
        "item": item,
        "descricao_a": a,
        "descricao_b": b,
        **extra,
    }


# ── artefato de catálogo ────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "texto",
    [
        "Dove Original barra de banho 90 g | Categoria: sabonetes",
        "Vinho Tinto Risca 750ml — Categoria: Vinho",
        "Chá Preto Leão, categoria chá, 16g",
        "Mãe Terra grãos de chia 150 g | Sementes",
        "Biscoito Maisena 175 g (CATEGORIAS: biscoitos)",
    ],
)
def test_tem_artefato_pega_barra_e_categoria(texto):
    assert lt.tem_artefato(texto)


@pytest.mark.parametrize(
    "texto",
    ["Queijo Categórico Zumbauco 200g", "Biscoito Maisena Piraque 175g", "", None],
)
def test_tem_artefato_nao_pega_palavra_parecida(texto):
    assert not lt.tem_artefato(texto)


def test_artefato_so_olha_o_lado_gerado():
    df = pd.DataFrame(
        [
            # braço 2: a âncora (lado A) é real; um `|` nela não é artefato do gerador
            _par("braco2", "x1", "Sabonete Zumbauco | Lavanda 90g", "SAB ZUMBAUCO LAVANDA 90G"),
            _par("braco2", "x2", "Sabonete Zumbauco Lavanda 90g", "Zumbauco 90 g | Categoria"),
            # extend: os dois lados são gerados
            _par("braco1", "x3", "Sabonete Zumbauco 90g | Sabonetes", "SAB ZUMBAUCO 90G"),
        ]
    )
    marcado = lt.marcar_artefato(df)
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "x1": None,
        "x2": "artefato",
        "x3": "artefato",
    }


# ── cortes posteriores (limiares exatos) ───────────────────────────────────────────────────────
def test_cortes_posteriores_limiares_exatos():
    df = pd.DataFrame(
        [
            _par("braco1", "t_igual", "a", "b", sim_tok=0.10, sim_car=0.50),
            _par("braco1", "t_abaixo", "a", "b", sim_tok=0.0999, sim_car=0.50),
            _par("braco1", "c_igual", "a", "b", sim_tok=0.50, sim_car=0.90),
            _par("braco1", "c_abaixo", "a", "b", sim_tok=0.50, sim_car=0.8999),
        ]
    )
    marcado = lt.cortes_posteriores(df, CFG["cortes"])
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "t_igual": None,
        "t_abaixo": "sim_tok_extremo",
        "c_igual": "quase_trivial",
        "c_abaixo": None,
    }


def test_cortes_posteriores_calcula_as_medidas_se_faltarem():
    df = pd.DataFrame(
        [
            _par("braco1", "longe", "Leite Zumbauco 1L", "Detergente Ypiranha Limao 500ml"),
            _par(
                "braco1",
                "perto",
                "Biscoito Zumbauco Chocolate 104g",
                "biscoito zumbauco chocolat 104g",
            ),
        ]
    )
    marcado = lt.cortes_posteriores(df, CFG["cortes"])
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "longe": "sim_tok_extremo",
        "perto": "quase_trivial",
    }


def test_cortes_nao_alteram_a_entrada():
    df = pd.DataFrame([_par("braco1", "x", "a", "b", sim_tok=0.05, sim_car=0.5)])
    copia = df.copy()
    lt.cortes_posteriores(df, CFG["cortes"])
    pd.testing.assert_frame_equal(df, copia)


# ── deduplicação entre fontes ──────────────────────────────────────────────────────────────────
_LONGO_A = "Biscoito Recheado Zumbauco Chocolate Branco Morango Pacote Familia Tradicional 104g"
_LONGO_B = "BISC RECH ZUMBAUCO CHOC BCO MOR PCT FAM TRAD 104G"


def _pares_dedup() -> pd.DataFrame:
    return pd.DataFrame(
        [
            _par("braco1", "b1_igual", _LONGO_A, _LONGO_B),
            _par("braco2", "b2_igual", _LONGO_A, _LONGO_B),
            _par("braco3", "b3_trocado", _LONGO_B, _LONGO_A),
            _par("braco3", "b3_quase", _LONGO_A + " Novo", _LONGO_B),
            _par("braco1", "b1_outro", "Cachaca Ouro Ypiranha 965ml", "CACH YPIRANHA OURO 965ML"),
            _par("braco3", "b3_outro", "Detergente Limpol Limao 500ml", "DET LIMPOL LIMAO 500ML"),
        ]
    )


def test_deduplicar_entre_fontes_respeita_a_prioridade():
    marcado = lt.deduplicar_entre_fontes(_pares_dedup(), CFG["prioridade_fontes"], 0.9)
    descarte = marcado.set_index("item")["descarte"].to_dict()
    assert descarte["b2_igual"] is None  # braço 2 tem prioridade
    assert descarte["b1_igual"] == "duplicata_entre_fontes"  # idêntica
    assert descarte["b3_trocado"] == "duplicata_entre_fontes"  # lados trocados
    assert descarte["b3_quase"] == "duplicata_entre_fontes"  # cosseno >= 0,9
    assert descarte["b1_outro"] is None and descarte["b3_outro"] is None


def test_deduplicar_prioridade_configuravel():
    marcado = lt.deduplicar_entre_fontes(_pares_dedup(), ["braco1", "braco2", "braco3"], 0.9)
    descarte = marcado.set_index("item")["descarte"].to_dict()
    assert descarte["b1_igual"] is None
    assert descarte["b2_igual"] == "duplicata_entre_fontes"


def test_deduplicar_fonte_fora_da_prioridade_aborta():
    df = _pares_dedup().assign(fonte="desconhecida")
    with pytest.raises(ValueError, match="prioridade"):
        lt.deduplicar_entre_fontes(df, CFG["prioridade_fontes"], 0.9)


def test_deduplicar_ignora_linhas_ja_descartadas():
    df = _pares_dedup()
    df["descarte"] = pd.Series([None] * len(df), dtype=object)
    df.loc[df["item"] == "b2_igual", "descarte"] = "artefato"
    marcado = lt.deduplicar_entre_fontes(df, CFG["prioridade_fontes"], 0.9)
    descarte = marcado.set_index("item")["descarte"].to_dict()
    assert descarte["b2_igual"] == "artefato"  # mantém o motivo anterior
    assert descarte["b1_igual"] is None  # passa a ser a primeira cópia viva


# ── contra o treino real (texto gerado normalizado) ────────────────────────────────────────────
def test_contra_treino_real_tira_texto_gerado_igual_a_produto_real():
    treino = ["Biscoito Zumbauco Chocolate 104g", "Cachaça Ouro YPIRANHA 965ml"]
    df = pd.DataFrame(
        [
            # braço 2: âncora real em A (sempre é produto do treino) e lado gerado novo -> fica
            _par(
                "braco2", "ancora_comum", "Biscoito Zumbauco Chocolate 104g", "BISC ZUMB CHOC 104G"
            ),
            # braço 2: o lado gerado repete um produto real (caixa e acento não contam) -> sai
            _par(
                "braco2",
                "gerado_real",
                "Cachaca Ypiranha Ouro 965 ml",
                "cachaca ouro ypiranha 965ML",
            ),
            # extend: qualquer lado igual a produto real -> sai
            _par("braco1", "extend_real", "Biscoito Zumbauco Chocolate 104g", "BISC ZUMB 104G"),
            _par("braco1", "extend_novo", "Biscoito Zumbauco Morango 104g", "BISC ZUMB MOR 104G"),
        ]
    )
    marcado = lt.contra_treino_real(df, treino)
    assert marcado.set_index("item")["descarte"].to_dict() == {
        "ancora_comum": None,
        "gerado_real": "igual_treino_real",
        "extend_real": "igual_treino_real",
        "extend_novo": None,
    }


# ── consolidação do piloto ─────────────────────────────────────────────────────────────────────
def _gravar_piloto(base: Path, pares: pd.DataFrame) -> None:
    aval = base / "avaliacao"
    aval.mkdir(parents=True)
    for braco, grupo in pares.groupby("braco"):
        grupo.drop(columns=["fonte"]).to_parquet(
            aval / f"sobreviventes_{braco}.parquet", index=False
        )


def test_consolidar_piloto_encadeia_as_etapas_e_le_so_a_avaliacao(tmp_path):
    pares = pd.DataFrame(
        [
            _par("braco2", "b2_0", _LONGO_A, _LONGO_B, sim_tok=0.4, sim_car=0.6),
            _par("braco1", "b1_dup", _LONGO_B, _LONGO_A, sim_tok=0.4, sim_car=0.6),
            _par(
                "braco1",
                "b1_art",
                "Sabonete Ypiranha 90g",
                "Ypiranha 90 g | Categoria",
                sim_tok=0.3,
                sim_car=0.6,
            ),
            _par(
                "braco3",
                "b3_ext",
                "Leite Limpol 1L",
                "Detergente Zumbauco 1L",
                sim_tok=0.05,
                sim_car=0.4,
            ),
            _par(
                "braco3",
                "b3_triv",
                "Arroz Ypiranha Tipo 1 5kg",
                "arroz ypiranha tipo1 5kg",
                sim_tok=0.5,
                sim_car=0.95,
            ),
            _par(
                "braco3",
                "b3_ok",
                "Feijao Zumbauco Carioca 1kg",
                "FEIJ ZUMB CARIOCA 1KG",
                sim_tok=0.4,
                sim_car=0.6,
            ),
        ]
    )
    _gravar_piloto(tmp_path, pares)
    final, contagens = lt.consolidar_piloto(tmp_path, CFG)
    assert not (tmp_path / "entrada").exists()
    assert sorted(final["item"]) == ["b2_0", "b3_ok"]
    assert set(final["fonte"]) == {"braco2", "braco3"}
    assert contagens["etapas"] == {
        "sobreviventes": 6,
        "sem_duplicata": 5,
        "sem_artefato": 4,
        "sem_sim_tok_extremo": 3,
        "sem_quase_trivial": 2,
    }
    assert contagens["por_fonte"]["braco1"] == {
        "sobreviventes": 2,
        "duplicata_entre_fontes": 1,
        "artefato": 1,
        "sim_tok_extremo": 0,
        "quase_trivial": 0,
        "final": 0,
    }


def test_consolidar_piloto_sem_avaliacao_aborta(tmp_path):
    with pytest.raises(FileNotFoundError):
        lt.consolidar_piloto(tmp_path, CFG)


_PILOTO_REAL = Path.home() / "tcc-generator-teste" / "piloto_sintetico"


@pytest.mark.skipif(
    not (_PILOTO_REAL / "avaliacao" / "sobreviventes_braco1.parquet").exists(),
    reason="saídas do piloto (fora do repositório) não existem nesta máquina",
)
def test_consolidar_piloto_real_reproduz_682_662_645_543():
    final, contagens = lt.consolidar_piloto(_PILOTO_REAL, CFG)
    assert contagens["etapas"] == {
        "sobreviventes": 682,
        "sem_duplicata": 662,
        "sem_artefato": 645,
        "sem_sim_tok_extremo": 635,
        "sem_quase_trivial": 543,
    }
    assert {f: c["duplicata_entre_fontes"] for f, c in contagens["por_fonte"].items()} == {
        "braco1": 6,
        "braco2": 3,
        "braco3": 11,
    }
    assert {f: c["quase_trivial"] for f, c in contagens["por_fonte"].items()} == {
        "braco1": 12,
        "braco2": 76,
        "braco3": 4,
    }
    assert final["faixa"].value_counts().to_dict() == {"A": 351, "B": 157, "C": 35}
    assert len(final) == 543 and final["descarte"].isna().all()


# ── P2: parâmetros opcionais do módulo do piloto (nome do braço, diretivas, faixas, tipos) ─────
import json  # noqa: E402

import numpy as np  # noqa: E402
import yaml  # noqa: E402

p = _load("piloto_sintetico_pxp.py")
_CONFIG_PILOTO = os.path.join(_ROOT, "configs", "piloto_sintetico_pxp.yaml")
_FRASE_UNIDADE = "a unidade pode ser escrita de outro jeito equivalente"

_DIR_B2P = {
    "A": [
        {"direcao": "abreviar", "texto": "escreva como cupom fiscal de PDV"},
        {"direcao": "abreviar", "texto": "escreva como etiqueta de atacado"},
        {"direcao": "neutra", "texto": "troque o nome do tipo por um sinônimo"},
    ],
    "B": [
        {"direcao": "abreviar", "texto": "abrevie duas ou três palavras"},
        {"direcao": "neutra", "texto": "escreva a marca como lojas costumam grafar"},
    ],
}
_DIR_B1P = {
    "A": [{"direcao": "neutra", "texto": "troque o tipo por sinônimo"}],
    "B": [{"direcao": "neutra", "texto": "mude a ordem das palavras"}],
}


def _cfg_lote() -> dict:
    with open(_CONFIG_PILOTO, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["b2p"] = {
        "documentos_por_lote": 20,
        "exemplos_no_documento": 2,
        "instrucoes": ["Instrução única do lote, com o campo positivo."],
        "proporcao_faixas": {"A": 0.6, "B": 0.4},
        "diretivas": _DIR_B2P,
    }
    cfg["b1p"] = {
        "rotacoes": 8,
        "exemplos_por_rotacao": 6,
        "sample_size": 10,
        "analysis_sample_size": 5,
        "proporcao_faixas": {"A": 0.6, "B": 0.4},
        "diretivas": _DIR_B1P,
        "custom_instructions_base": "CONTEXTO: pares do mesmo produto; resposta A.",
        "tipos_sem_repeticao": True,
    }
    return cfg


def _sementes(n: int = 30) -> pd.DataFrame:
    faixas = ["A", "B", "C"]
    return pd.DataFrame(
        {
            "id_par": [f"s{i:03d}" for i in range(n)],
            "descricao_a": [f"Biscoito Semente{i} Omicron{i} 100g" for i in range(n)],
            "descricao_b": [f"BISC SEMENTE{i} OMICRON{i} 100G" for i in range(n)],
            "faixa": [faixas[i % 3] for i in range(n)],
            "cluster": [i % 5 for i in range(n)],
        }
    )


def _ancoras(n: int) -> pd.DataFrame:
    # metade longa em caixa mista (abreviar), metade curta em caixa alta (expandir)
    desc = [
        f"Biscoito Recheado Ancora Kappa{i} Sabor Morango Pacote 500g"
        if i % 2
        else f"BISC KAPPA{i} 500G"
        for i in range(n)
    ]
    return pd.DataFrame(
        {
            "id_produto": [f"k{i:03d}" for i in range(n)],
            "descricao": desc,
            "loja": "loja_y",
            "und_val": 500.0,
            "und_med": "G",
        }
    )


def _vocab_lote():
    textos = [*_ancoras(45)["descricao"], *_sementes()["descricao_a"]]
    return p.Vocabulario.de_textos(textos + ["Arroz Comum Tipo 1 1kg"] * 5000, df_raro=0.005)


def test_lotes_generate_com_nome_de_braco_e_20_documentos():
    lotes = p.montar_lotes_generate(_ancoras(45), _sementes(), _cfg_lote(), _vocab_lote(), "b2p")
    assert [lote["id"] for lote in lotes] == ["b2p_l000", "b2p_l001", "b2p_l002"]
    assert [len(lote["documentos"]) for lote in lotes] == [20, 20, 5]
    assert {lote["braco"] for lote in lotes} == {"b2p"}
    docs = [d for lote in lotes for d in lote["documentos"]]
    assert {d["faixa_alvo"] for d in docs} <= {"A", "B"}
    textos = {d["texto"] for lista in _DIR_B2P.values() for d in lista}
    assert {d["diretiva"] for d in docs} <= textos  # nenhuma diretiva fora da lista do braço
    neutras = {d["texto"] for lista in _DIR_B2P.values() for d in lista if d["direcao"] == "neutra"}
    expandir = [d for d in docs if p.direcao_da_ancora(d["descricao"]) == "expandir"]
    assert expandir and all(d["diretiva"] in neutras for d in expandir)


def test_lotes_generate_estaveis_pela_seed():
    a = p.montar_lotes_generate(_ancoras(45), _sementes(), _cfg_lote(), _vocab_lote(), "b2p")
    b = p.montar_lotes_generate(_ancoras(45), _sementes(), _cfg_lote(), _vocab_lote(), "b2p")
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _tipos_da_rotacao(custom: str) -> list[str]:
    linha = [x for x in custom.splitlines() if x.startswith("TIPOS DE PRODUTO")][0]
    return linha.split("): ", 1)[1].rstrip(".").split(", ")


def test_rotacoes_extend_revistas_b1p():
    tipos = [f"tipo{i:02d}" for i in range(24)]
    template = p._ft().carregar_template(os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml"))
    rots = p.montar_rotacoes_extend(_sementes(), _cfg_lote(), template, tipos, "b1p")
    assert len(rots) == 8 and {r["id"][:6] for r in rots} == {"b1p_r0"}
    assert all(r["n_unidades"] == 6 and len(r["base"]) == 10 for r in rots)
    assert {r["faixa_alvo"] for r in rots} <= {"A", "B"}
    assert {r["diretiva"] for r in rots} <= {d["texto"] for v in _DIR_B1P.values() for d in v}
    assert all(_FRASE_UNIDADE not in r["custom_instructions"] for r in rots)
    assert all(r["custom_instructions"].startswith("CONTEXTO: pares") for r in rots)
    usados = [t for r in rots for t in _tipos_da_rotacao(r["custom_instructions"])]
    assert len(usados) == 24 and len(set(usados)) == 24  # sem repetir enquanto houver tipos


def test_rotacoes_tipos_voltam_a_circular_quando_acabam():
    tipos = [f"tipo{i:02d}" for i in range(7)]
    template = p._ft().carregar_template(os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml"))
    rots = p.montar_rotacoes_extend(_sementes(), _cfg_lote(), template, tipos, "b1p")
    blocos = [_tipos_da_rotacao(r["custom_instructions"]) for r in rots]
    assert all(len(b) == 3 for b in blocos)
    assert len(set(blocos[0] + blocos[1])) == 6  # as duas primeiras não se repetem


def test_filtros_tratam_b2p_como_braco_ancorado():
    vocab = _vocab_lote()
    ctx = p.ContextoFiltro(vocab, {}, pd.DataFrame({"texto": [], "fonte": []}), [], 0.9)
    base = {
        "descricao_a": "Biscoito Recheado Ancora Kappa1 Sabor Morango Pacote 500g",
        "descricao_b": "BISC KAPPA1 OMICRON3 MOR 500G",  # OMICRON3 vem do exemplo
        "formato_ok": True,
        "textos_exemplo": ["Biscoito Semente3 Omicron3 100g"],
        "und_val_ancora": 500.0,
        "und_med_ancora": "G",
    }
    df = pd.DataFrame(
        [{**base, "braco": "b2p", "item": "x"}, {**base, "braco": "b1p", "item": "y"}]
    )
    marcado = p.aplicar_filtros(df, ctx).set_index("item")["descarte"].to_dict()
    assert marcado["x"] == "contaminacao"
    assert marcado["y"] != "contaminacao"
    assert p._lados_gerados("b2p") == ("descricao_b",)
    assert p._lados_gerados("b1p") == ("descricao_a", "descricao_b")


def test_escolher_diretiva_aceita_lista_do_braco():
    rng = np.random.default_rng(0)
    texto = p.escolher_diretiva(_cfg_lote(), "B", "expandir", rng, _DIR_B2P)
    assert texto == "escreva a marca como lojas costumam grafar"
