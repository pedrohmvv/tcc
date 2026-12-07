"""
test_integracao_05_fonte_sintetica.py — Camada 3: fonte sintética opcional no `exportar` do 05
(ADR-0022, emenda de 2026-12-01; spec 003 RF3).

O PRIMEIRO teste é a garantia exigida pelo autor: sem o bloco `fonte_sintetica`, ou com
`incluir: false`, a exportação é idêntica à de hoje (mesmos `dataset_id`, mesmo manifesto, nenhum
arquivo a mais). Depois: com o sintético, id novo e origem contada; contrato inválido aborta; a
ordem é concatenar -> `verificar_vazamento` -> `verificar_sintetico_sem_quase_duplicata`, e a
checagem contra validação, teste e TAIL usa só textos (nenhum rótulo é lido). Partições mínimas
inventadas (`particoes_05` do conftest, com 4 negativos a mais).
"""

import json

import pandas as pd
import pytest
import yaml
from test_integracao_05_finetuning import _montar_raiz, _vi, f

COLUNAS = [
    "id_par", "id_a", "descricao_a", "und_val_a", "und_med_a", "id_b", "descricao_b",
    "und_val_b", "und_med_b", "tipo_par", "origem", "rotulo",
]  # fmt: skip
SINT = "dados/processados/treino_sintetico_pxp.parquet"


@pytest.fixture
def particoes(particoes_05):
    """`particoes_05` com 4 negativos a mais no treino (3/9 de `match`), para a fração de `match`
    com o sintético somado ficar abaixo de 0,55 nos testes que não são sobre ela."""
    extra = pd.DataFrame(
        [
            (f"ee000000000{i}", "p_t2", "p_t3", "ARROZ T JOAO 1 KG", "ARROZ TIO JOAO 5KG",
             "neg_tamanho", "nao_match")
            for i in range(4)
        ],
        columns=list(particoes_05["treino"].columns),
    )  # fmt: skip
    return {**particoes_05, "treino": pd.concat([particoes_05["treino"], extra], ignore_index=True)}


def _sintetico(linhas=None) -> pd.DataFrame:
    linhas = linhas or [
        # âncora real do treino (p_t4) num lado, texto gerado no outro
        ("sint_ger_000000000001", "p_t4", "FEIJAO CARIOCA 1KG", "sint_ger_aaaaaaaaaaa1",
         "FEIJ CARIOCA PCT 1KG"),
    ]  # fmt: skip
    return pd.DataFrame(
        [
            {
                "id_par": i,
                "id_a": a,
                "descricao_a": da,
                "und_val_a": 1.0,
                "und_med_a": "KG",
                "id_b": b,
                "descricao_b": db,
                "und_val_b": 1.0,
                "und_med_b": "KG",
                "tipo_par": "produto_produto",
                "origem": "sintetico_gerador",
                "rotulo": "match",
            }
            for i, a, da, b, db in linhas
        ],
        columns=COLUNAS,
    )


def _com_bloco(raiz, incluir: bool, teto: int = 3000, sint: pd.DataFrame | None = None) -> None:
    caminho = raiz / "configs" / "finetuning_pxp.yaml"
    cfg = yaml.safe_load(caminho.read_text("utf-8"))
    cfg["fonte_sintetica"] = {"caminho": SINT, "incluir": incluir, "teto": teto}
    caminho.write_text(yaml.safe_dump(cfg), "utf-8")
    (_sintetico() if sint is None else sint).to_parquet(raiz / SINT, index=False)


def _exportar(raiz, p):
    vi = _vi(p)
    return f.exportar("pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: vi, n_tail_esperado=3)


def _arquivos(raiz) -> set[str]:
    return {
        str(x.relative_to(raiz))
        for x in raiz.rglob("*")
        if x.is_file() and "treino_sintetico" not in x.name and x.name != "finetuning_pxp.yaml"
    }


# ── 1º: sem o bloco ou com incluir: false, nada muda ───────────────────────────────────────────
def test_ids_identicos_sem_o_bloco_e_com_incluir_false(tmp_path, particoes):
    raiz0 = _montar_raiz(tmp_path / "sem_bloco", particoes)
    m0 = _exportar(raiz0, particoes)
    raiz1 = _montar_raiz(tmp_path / "incluir_false", particoes)
    _com_bloco(raiz1, incluir=False)
    m1 = _exportar(raiz1, particoes)
    for chave in f.CHAVE_MANIFESTO.values():
        assert m1[chave] == m0[chave], chave
    assert m1 == m0  # manifesto idêntico (nenhum campo a mais)
    assert _arquivos(raiz1) == _arquivos(raiz0)  # nenhum arquivo a mais


# ── com o sintético ─────────────────────────────────────────────────────────────────────────────
def test_com_sintetico_id_sft_novo_e_origem_contada(tmp_path, particoes):
    raiz = _montar_raiz(tmp_path, particoes)
    m0 = _exportar(raiz, particoes)
    _com_bloco(raiz, incluir=True)
    m1 = _exportar(raiz, particoes)
    assert m1["dataset_sft_id"] != m0["dataset_sft_id"]
    for chave in ("dataset_validacao_id", "dataset_teste_id", "dataset_tail_id"):
        assert m1[chave] == m0[chave]
    assert m1["contagens"]["treino_por_origem"]["sintetico_gerador"] == 1
    assert m1["fonte_sintetica"]["n"] == 1 and len(m1["fonte_sintetica"]["sha256"]) == 64
    treino = pd.read_parquet(
        raiz / "dados/processados/plataforma" / m1["dataset_sft_id"].replace("/", "__")
        / "splits" / "train.parquet"
    )  # fmt: skip
    assert "sintetico_gerador" in set(treino["origem"])
    # os dois manifestos da ablação ficam registrados
    res = raiz / "resultados" / "treino"
    for m in (m0, m1):
        copia = res / f"manifesto_exportacao_pxp_{m['dataset_sft_id'].rsplit('-', 1)[1]}.json"
        assert json.loads(copia.read_text("utf-8")) == m


@pytest.mark.parametrize(
    "mutacao, erro",
    [
        (lambda s: s.assign(rotulo="nao_match"), "rotulo"),
        (lambda s: s.assign(origem="pos_ruido"), "origem"),
        (lambda s: s.assign(id_par="000000000099"), "sint_ger_"),
        (lambda s: s.drop(columns=["und_med_b"]), "colunas"),
        (lambda s: s.assign(id_par="aa0000000001"), "sint_ger_|id_par"),
    ],
)
def test_contrato_invalido_aborta(tmp_path, particoes, mutacao, erro):
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True, sint=mutacao(_sintetico()))
    with pytest.raises(ValueError, match=erro):
        _exportar(raiz, particoes)
    assert not (raiz / "dados/processados/plataforma").exists()  # nada gravado


def test_teto_estourado_aborta(tmp_path, particoes):
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True, teto=0)
    with pytest.raises(ValueError, match="teto"):
        _exportar(raiz, particoes)


def test_fracao_de_match_acima_de_0_55_aborta(tmp_path, particoes):
    linhas = [
        (
            f"sint_ger_00000000000{i}",
            "p_t4",
            "FEIJAO CARIOCA 1KG",
            f"sint_ger_aaaaaaaaaaa{i}",
            f"FEIJ CARIOCA VAR{i} 1KG",
        )
        for i in range(5)
    ]  # fmt: skip  (8 de 14 = 0,571 > 0,55)
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True, sint=_sintetico(linhas))
    with pytest.raises(ValueError, match="0,55"):
        _exportar(raiz, particoes)


# ── vazamento: ordem e só textos ────────────────────────────────────────────────────────────────
def test_texto_da_validacao_aborta_primeiro_no_verificar_vazamento(tmp_path, particoes):
    linhas = [("sint_ger_000000000001", "p_t4", "FEIJAO CARIOCA 1KG", "sint_ger_aaaaaaaaaaa1",
               "LEITE PIRACANJUBA 1L")]  # fmt: skip
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True, sint=_sintetico(linhas))
    with pytest.raises(f.VazamentoDetectado) as erro:
        _exportar(raiz, particoes)
    assert "quase-duplicata" not in str(erro.value)  # pegou no verificar_vazamento, antes


@pytest.mark.parametrize(
    "texto",
    ["CAFE PILAO TRADICIONAL 500 G.", "300ml Branca Caneca"],  # teste e TAIL (ordem trocada)
)
def test_quase_duplicata_do_teste_ou_da_tail_aborta(tmp_path, particoes, texto):
    linhas = [("sint_ger_000000000001", "p_t4", "FEIJAO CARIOCA 1KG", "sint_ger_aaaaaaaaaaa1",
               texto)]  # fmt: skip
    raiz = _montar_raiz(tmp_path, particoes)
    _com_bloco(raiz, incluir=True, sint=_sintetico(linhas))
    with pytest.raises(f.VazamentoDetectado, match="quase-duplicata"):
        _exportar(raiz, particoes)
    assert not (raiz / "dados/processados/plataforma").exists()


def test_checagem_de_quase_duplicata_usa_so_textos():
    so_texto = pd.DataFrame(
        {"id_par": ["x"], "descricao_a": ["CAFE PILAO 500G"], "descricao_b": ["OLEO SOYA 900ML"]}
    )
    f.verificar_sintetico_sem_quase_duplicata(_sintetico(), so_texto, so_texto, so_texto)
    with pytest.raises(f.VazamentoDetectado, match="quase-duplicata"):
        f.verificar_sintetico_sem_quase_duplicata(
            _sintetico().assign(descricao_b="CAFE PILAO 500G"), so_texto, so_texto, so_texto
        )


# ── config ──────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "bloco, erro",
    [
        ({"caminho": SINT, "incluir": True, "teto": 3000, "extra": 1}, "fonte_sintetica"),
        ({"caminho": SINT, "incluir": "sim", "teto": 3000}, "incluir"),
        ({"caminho": SINT, "incluir": True, "teto": -1}, "teto"),
        ({"incluir": True, "teto": 3000}, "fonte_sintetica"),
    ],
)
def test_bloco_invalido_na_config_aborta(bloco, erro):
    cfg = yaml.safe_load(open("configs/finetuning_pxp.yaml", encoding="utf-8"))
    cfg["fonte_sintetica"] = bloco
    with pytest.raises(ValueError, match=erro):
        f.validar_config(cfg)


def test_config_real_traz_o_bloco_ligado():
    cfg = f.carregar_config_do_adaptador("pxp", f.Path("configs"))
    assert cfg["fonte_sintetica"]["incluir"] is True  # decisão do autor, 2026-12-01
    assert cfg["fonte_sintetica"]["teto"] == 3000
