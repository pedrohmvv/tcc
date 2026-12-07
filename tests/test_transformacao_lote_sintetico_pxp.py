"""
test_transformacao_lote_sintetico_pxp.py — Camada 2: config, preparação, avaliação e consolidação
do lote final de positivos sintéticos produto × produto (ADR-0022, emenda de 2026-12-01).

Ponta a ponta num repositório falso em `tmp_path`, com o `preparar` do piloto gerando a base de
referência e um GERADOR FALSO no lugar do Dataset Generator (a `executar_rotacoes` real roda com um
`gerar_fn` local). Nada chama rede, modelo ou chave. Textos inventados.
"""

import hashlib
import importlib.util
import json
import os
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml
from test_transformacao_piloto_sintetico_pxp import (
    PROIBIDO,
    SEGREDO,
    _cfg_teste,
    _gerar_extend,
    _pool,
    _produtos,
)

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lt = _load("lote_sintetico_pxp.py")
p = lt._p()  # o MESMO objeto que o módulo do lote usa (os monkeypatch valem para ele)
o = p._o()
ft = p._ft()
CONFIG_LOTE = os.path.join(_ROOT, "configs", "lote_final_sintetico_pxp.yaml")
PRECOS = {"entrada": 1.0, "cache": 0.5, "saida": 2.0}
ARQUIVOS_PILOTO = (
    "sementes.parquet",
    "holdout.parquet",
    "limites.json",
    "tipos.json",
    "ancoras.parquet",
    "excluidos_conflito.parquet",
)


def _sha(caminho: Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def _produtos_lote() -> pd.DataFrame:
    """Produtos da fixture do piloto + âncoras curtas em caixa alta (direção "expandir")."""
    extra = pd.DataFrame(
        {
            "id_produto": [f"x{i:04d}" for i in range(30)],
            "descricao": [f"KAPPAX{i} LAMBDAX{i} 500G" for i in range(30)],
            "loja": "loja_z",
            "und_val": 500.0,
            "und_med": "G",
        }
    )
    return pd.concat([_produtos(), extra], ignore_index=True)


def _cfg_lote_teste(raiz: Path, base_piloto: Path) -> dict:
    with open(CONFIG_LOTE, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["herda"] = {
        "config": "configs/piloto.yaml",
        "sha256": _sha(raiz / "configs" / "piloto.yaml"),
    }
    cfg["piloto"] = {
        "base": str(base_piloto),
        "sha256_entrada": {n: _sha(base_piloto / "entrada" / n) for n in ARQUIVOS_PILOTO},
    }
    cfg["b2p"].update(lotes=2, documentos_por_lote=5, exemplos_no_documento=2, teto_usd=5.0)
    cfg["b1p"].update(rotacoes=3, teto_usd=5.0)
    cfg["volume_maximo"] = 3000
    return cfg


@pytest.fixture
def lote(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    (raiz / "configs").mkdir(parents=True)
    (raiz / "dados" / "processados").mkdir(parents=True)
    shutil.copy(os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml"), raiz / "configs")
    _produtos_lote().to_parquet(raiz / "dados" / "processados" / "produtos_treino_pxp.parquet")
    cfg_piloto = raiz / "configs" / "piloto.yaml"
    cfg_piloto.write_text(yaml.safe_dump(_cfg_teste(), allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(p, "carregar_pool_b2", lambda raiz, cfg: (_pool(), {"positivos": 80}))
    monkeypatch.setattr(p._g(), "_commit_git", lambda raiz: {"head": "teste", "dirty": False})
    monkeypatch.setenv("TCC_GERADOR_API_KEY", SEGREDO)
    proibidos = pd.DataFrame({"texto": [PROIBIDO], "fonte": ["validacao"]})
    base_piloto = tmp_path / "piloto"
    p.preparar(cfg_piloto, base_piloto, raiz, proibidos=proibidos)
    cfg_lote = raiz / "configs" / "lote.yaml"
    cfg_lote.write_text(
        yaml.safe_dump(_cfg_lote_teste(raiz, base_piloto), allow_unicode=True), encoding="utf-8"
    )
    return {
        "raiz": raiz,
        "cfg": cfg_lote,
        "base": tmp_path / "lote_final",
        "base_piloto": base_piloto,
        "proibidos": proibidos,
    }


def _reescrever_cfg(lote, **mudancas) -> None:
    cfg = yaml.safe_load(lote["cfg"].read_text(encoding="utf-8"))
    for chave, valor in mudancas.items():
        secao, _, campo = chave.partition("__")
        if campo:
            cfg[secao][campo] = valor
        else:
            cfg[secao] = valor
    lote["cfg"].write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")


def _pro(lote) -> dict:
    """As duas formas da checagem de vazamento do `consolidar --final` (gravar e exportar)."""
    return {"proibidos": lote["proibidos"], "proibidos_exportar": lote["proibidos"]}


# ── config ──────────────────────────────────────────────────────────────────────────────────────
def test_config_real_do_lote_carrega_e_herda_o_piloto():
    cfg = lt.carregar_config_lote(CONFIG_LOTE)
    assert cfg["seed"] == 20261201
    assert cfg["lexico_variante"]  # herdado do piloto
    assert cfg["b2p"]["exemplos_por_documento"] == 1
    assert cfg["b2p"]["documentos_por_lote"] == 20
    assert cfg["b1p"]["exemplos_por_rotacao"] == 6
    assert "a unidade pode ser escrita" not in cfg["b1p"]["custom_instructions_base"]
    textos = [d["texto"] for lista in cfg["b2p"]["diretivas"].values() for d in lista]
    for removida in ("descrição de e-commerce", "erro de digitação", "acrescente a categoria"):
        assert not any(removida in t for t in textos), removida


@pytest.mark.parametrize(
    "mudanca, erro",
    [
        ({"seed": None}, "seed"),
        ({"herda__sha256": "0" * 64}, "sha256"),
        ({"b2p__strict_context": False}, "strict_context"),
        ({"b2p__fracao_abreviar": 0.83}, "inteiro"),
        ({"prioridade_fontes": ["braco2", "braco1", "b2p", "b1p"]}, "prioridade"),
        ({"b2p__proporcao_faixas": {"A": 0.5, "B": 0.3, "C": 0.2}}, "diretiva"),
    ],
)
def test_config_invalida_aborta(lote, mudanca, erro):
    if "seed" in mudanca:
        cfg = yaml.safe_load(lote["cfg"].read_text(encoding="utf-8"))
        del cfg["seed"]
        lote["cfg"].write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    else:
        _reescrever_cfg(lote, **mudanca)
    with pytest.raises(ValueError, match=erro):
        lt.carregar_config_lote(lote["cfg"], lote["raiz"])


def test_config_b2p_sem_diretiva_neutra_numa_faixa_aborta(lote):
    cfg = yaml.safe_load(lote["cfg"].read_text(encoding="utf-8"))
    cfg["b2p"]["diretivas"]["B"] = [
        d for d in cfg["b2p"]["diretivas"]["B"] if d["direcao"] != "neutra"
    ]
    lote["cfg"].write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="neutra"):
        lt.carregar_config_lote(lote["cfg"], lote["raiz"])


# ── preparar-lote ──────────────────────────────────────────────────────────────────────────────
def test_preparar_lote_grava_entradas_e_respeita_o_desenho(lote):
    m = lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])
    entrada = lote["base"] / "entrada"
    for nome in (
        "b2p_lotes.json",
        "b1p_rotacoes.json",
        "ancoras_b2p.parquet",
        "parametros_execucao.json",
        "manifesto.json",
        *ARQUIVOS_PILOTO[:4],
    ):
        assert (entrada / nome).exists(), nome
    # sementes, hold-out, limites e tipos são os do piloto, byte a byte
    for nome in ARQUIVOS_PILOTO[:4]:
        assert _sha(entrada / nome) == _sha(lote["base_piloto"] / "entrada" / nome)
    lotes = json.loads((entrada / "b2p_lotes.json").read_text(encoding="utf-8"))
    assert [len(x["documentos"]) for x in lotes] == [5, 5]
    for x in lotes:
        direcoes = [p.direcao_da_ancora(d["descricao"]) for d in x["documentos"]]
        assert direcoes.count("abreviar") == 4 and direcoes.count("expandir") == 1
    ids = {d["id_produto"] for x in lotes for d in x["documentos"]}
    piloto_anc = set(
        pd.read_parquet(lote["base_piloto"] / "entrada" / "ancoras.parquet")["id_produto"]
    )
    pool = _pool()
    assert not ids & piloto_anc
    assert not ids & (set(pool["id_a"]) | set(pool["id_b"]))
    rots = json.loads((entrada / "b1p_rotacoes.json").read_text(encoding="utf-8"))
    assert len(rots) == 3 and all(r["n_unidades"] == 6 for r in rots)
    par = json.loads((entrada / "parametros_execucao.json").read_text(encoding="utf-8"))
    assert par["exemplos_por_documento"] == 1 and par["strict_context"] is True
    assert set(par["tetos_usd"]) == {"b2p", "b1p"}
    assert par["arquivos"] == {"b2p": "b2p_lotes.json", "b1p": "b1p_rotacoes.json"}
    assert par["modos"] == {"b2p": "generate", "b1p": "extend"}
    assert m["checagem_final"] == 0
    assert m["sha256"]["b2p_lotes.json"] == _sha(entrada / "b2p_lotes.json")
    assert m["sha256"]["config_arquivo"] == _sha(lote["cfg"])


def test_preparar_lote_estavel_pela_seed(lote, tmp_path):
    lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])
    outra = tmp_path / "lote2"
    lt.preparar_lote(lote["cfg"], outra, lote["raiz"], proibidos=lote["proibidos"])
    for nome in ("b2p_lotes.json", "b1p_rotacoes.json"):
        assert (lote["base"] / "entrada" / nome).read_bytes() == (
            outra / "entrada" / nome
        ).read_bytes()


def test_preparar_lote_aborta_se_sha_das_sementes_diverge(lote):
    sementes = lote["base_piloto"] / "entrada" / "sementes.parquet"
    pd.read_parquet(sementes).iloc[:-1].to_parquet(sementes, index=False)
    with pytest.raises(ValueError, match="sha256"):
        lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])


def test_preparar_lote_recusa_repositorio_e_sobrescrita(lote):
    with pytest.raises(ValueError, match="repositório"):
        lt.preparar_lote(lote["cfg"], lote["raiz"] / "x", lote["raiz"], proibidos=lote["proibidos"])
    lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])
    with pytest.raises(FileExistsError):
        lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])


def test_preparar_lote_aborta_se_ancora_vazar(lote):
    pro = pd.DataFrame({"texto": ["KAPPAX7 LAMBDAX7 500G"], "fonte": ["teste"]})
    m = lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=pro)
    lotes = json.loads((lote["base"] / "entrada" / "b2p_lotes.json").read_text(encoding="utf-8"))
    textos = {d["descricao"] for x in lotes for d in x["documentos"]}
    assert "KAPPAX7 LAMBDAX7 500G" not in textos  # o pré-filtro tirou a âncora que vaza
    assert m["checagem_final"] == 0


# ── execução com gerador FALSO, avaliar-lote e consolidar ──────────────────────────────────────
def _gerar_b2p(lote_unidade):
    exemplos = []
    for k, d in enumerate(lote_unidade["documentos"]):
        desc = d["descricao"]
        if k == 0:
            positivo = desc  # trivial (só caixa) -> descartado pelos filtros do piloto
        elif k == 1:
            positivo = "PCT " + desc.upper() + " | Categoria: biscoitos"  # artefato
        else:
            positivo = "PCT " + desc.upper().replace("SABOR ", "").replace("PRODUTO ", "")
        exemplos.append({"source_document_id": d["id_produto"], "positivo": positivo})
    uso = {"input": 3000, "cached_input": 0, "output": 800, "reasoning": 0}
    return {"exemplos": exemplos, "uso": uso, "info": {"obs": f"cliente {SEGREDO}"}}


def _executar(lote, braco, gerar):
    base = lote["base"]
    arquivo = "b2p_lotes.json" if braco == "b2p" else "b1p_rotacoes.json"
    unidades = json.loads((base / "entrada" / arquivo).read_text(encoding="utf-8"))
    orc = o.Orcamento(teto_usd=5.0)
    o.executar_rotacoes(unidades, gerar, orc, base / braco, PRECOS, "amostra", segredos=[SEGREDO])
    o.executar_rotacoes(unidades, gerar, orc, base / braco, PRECOS, "completo", segredos=[SEGREDO])


def _ate_avaliacao(lote):
    lt.preparar_lote(lote["cfg"], lote["base"], lote["raiz"], proibidos=lote["proibidos"])
    template = ft.carregar_template(lote["raiz"] / "configs" / "template_prompt_pxp.yaml")
    _executar(lote, "b2p", _gerar_b2p)
    _executar(lote, "b1p", _gerar_extend(template, "b1p"))
    r2 = lt.avaliar_lote(
        lote["cfg"], lote["base"], "b2p", lote["raiz"], proibidos=lote["proibidos"]
    )
    r1 = lt.avaliar_lote(
        lote["cfg"], lote["base"], "b1p", lote["raiz"], proibidos=lote["proibidos"]
    )
    return r2, r1


def test_avaliar_lote_filtra_mede_custo_e_grava(lote):
    r2, r1 = _ate_avaliacao(lote)
    aval = lote["base"] / "avaliacao"
    for braco, r in (("b2p", r2), ("b1p", r1)):
        assert (aval / f"relatorio_{braco}.json").exists()
        uteis = pd.read_parquet(aval / f"uteis_{braco}.parquet")
        assert len(uteis) == r["uteis"] > 0
        assert set(uteis["fonte"]) == {braco}
        assert r["custo_usd"] > 0 and r["custo_por_util"] == pytest.approx(
            r["custo_usd"] / r["uteis"]
        )
        assert (
            r["c_central"]
            == lt.carregar_config_lote(lote["cfg"], lote["raiz"])["custo_central_por_util"][braco]
        )
        assert isinstance(r["recalcular"], bool)
        assert "gates" not in r and "monitoramento" in r
    assert r2["descartes"].get("trivial", 0) == 2  # o 1º documento de cada lote
    assert r2["posteriores"]["artefato"] == 2  # o 2º documento de cada lote
    assert r1["descartes"].get("vazamento", 0) >= 1  # o gerador falso devolveu o texto proibido
    uteis = pd.read_parquet(aval / "uteis_b1p.parquet")
    assert PROIBIDO not in set(uteis["descricao_a"]) | set(uteis["descricao_b"])


def test_avaliar_lote_sinaliza_recalculo_pelo_custo(lote):
    _reescrever_cfg(lote, custo_central_por_util={"b2p": 1e-9, "b1p": 1e-9})
    r2, r1 = _ate_avaliacao(lote)
    assert r2["recalcular"] is True and r1["recalcular"] is True


def _sobreviventes_piloto_falsos(base_piloto: Path) -> None:
    """Sobreviventes falsos do piloto: o braço 2 ancorado em produtos reais da fixture."""
    aval = base_piloto / "avaliacao"
    aval.mkdir(parents=True, exist_ok=True)
    for braco, k0 in (("braco1", 0), ("braco2", 100), ("braco3", 200)):
        linhas = []
        for k in range(4):
            if braco == "braco2":
                i = 30 + k  # Kappa30..33 (âncora real: produtos k0030..k0033 da fixture)
                a = f"Produto Ancora Kappa{i} Sabor Lambda{i} 500g"
                b, ancora = f"PROD ANC KAPPA{i} LAMBDA{i} 500G", f"k{i:04d}"
            else:
                a = f"Biscoito Omega{k0 + k} Zeta{k0 + k} Pacote 200g"
                b, ancora = f"BISC OMEGA{k0 + k} 200G", None
            linhas.append(
                {
                    "item": f"{braco}_{k}",
                    "braco": braco,
                    "id_ancora": ancora,
                    "descricao_a": a,
                    "descricao_b": b,
                    "faixa": "A",
                }
            )
        pd.DataFrame(linhas).to_parquet(aval / f"sobreviventes_{braco}.parquet", index=False)


def test_consolidar_piloto_e_final(lote):
    _sobreviventes_piloto_falsos(lote["base_piloto"])
    r_piloto = lt.consolidar_arquivos(lote["cfg"], lote["base"], lote["raiz"], final=False)
    assert r_piloto["etapas"]["sobreviventes"] == 12
    assert (lote["base"] / "consolidado" / "consolidado_piloto.parquet").exists()
    _ate_avaliacao(lote)
    r_final = lt.consolidar_arquivos(
        lote["cfg"], lote["base"], lote["raiz"], final=True, **_pro(lote)
    )
    assert set(r_final["por_fonte"]) == {"braco1", "braco2", "braco3", "b2p", "b1p"}
    final = pd.read_parquet(lote["base"] / "consolidado" / "consolidado_final.parquet")
    vivos = final[final["descarte"].isna()]
    assert len(vivos) == r_final["final"]
    assert (vivos["sim_tok"] < 0.20).mean() <= 0.15 + 1e-9


def test_consolidar_final_corta_volume_acima_do_teto(lote):
    _sobreviventes_piloto_falsos(lote["base_piloto"])
    _ate_avaliacao(lote)
    _reescrever_cfg(lote, volume_maximo=5)
    r = lt.consolidar_arquivos(lote["cfg"], lote["base"], lote["raiz"], final=True, **_pro(lote))
    assert r["final"] == 5
    final = pd.read_parquet(lote["base"] / "consolidado" / "consolidado_final.parquet")
    vivos = final[final["descarte"].isna()]
    # a prioridade decide quem fica: os 4 do braço 2, depois 1 do braço 1
    assert vivos["fonte"].value_counts().to_dict() == {"braco2": 4, "braco1": 1}


def test_nenhum_segredo_em_arquivo_do_lote(lote):
    _ate_avaliacao(lote)
    for arq in lote["base"].rglob("*"):
        if arq.is_file():
            assert SEGREDO.encode() not in arq.read_bytes(), arq


# ── P5: gravar-treino (exige Q3 aprovado; grava no repositório falso e cópia fora dele) ────────
def _ate_consolidado_final(lote):
    _sobreviventes_piloto_falsos(lote["base_piloto"])
    _ate_avaliacao(lote)
    return lt.consolidar_arquivos(lote["cfg"], lote["base"], lote["raiz"], final=True, **_pro(lote))


def _decisao_q3(lote, status="aprovado", excluidas=()):
    conf = lote["base"] / "conferencia2"
    conf.mkdir(parents=True, exist_ok=True)
    (conf / "decisao_q3.json").write_text(
        json.dumps({"status": status, "fontes_excluidas": list(excluidas)}), encoding="utf-8"
    )


def test_gravar_treino_exige_q3_aprovado(lote):
    _ate_consolidado_final(lote)
    with pytest.raises(FileNotFoundError, match="apurar2"):
        lt.gravar_treino_arquivos(lote["cfg"], lote["base"], lote["raiz"], lote["proibidos"])
    _decisao_q3(lote, status="reprovado")
    with pytest.raises(ValueError, match="Q3"):
        lt.gravar_treino_arquivos(lote["cfg"], lote["base"], lote["raiz"], lote["proibidos"])


def test_gravar_treino_grava_contrato_copia_e_nao_sobrescreve(lote):
    r = _ate_consolidado_final(lote)
    _decisao_q3(lote, excluidas=["braco3"])
    m = lt.gravar_treino_arquivos(lote["cfg"], lote["base"], lote["raiz"], lote["proibidos"])
    alvo = lote["raiz"] / "dados" / "processados" / "treino_sintetico_pxp.parquet"
    treino = pd.read_parquet(alvo)
    assert list(treino.columns) == lt.COLUNAS_TREINO
    assert len(treino) == m["n_pares"] == r["final"] - r["por_fonte"]["braco3"]["final"]
    assert "braco3" not in m["por_fonte"]
    assert (
        lote["base"] / "treino" / "treino_sintetico_pxp.parquet"
    ).read_bytes() == alvo.read_bytes()
    assert m["sha256"]["treino_sintetico_pxp.parquet"] == _sha(alvo)
    with pytest.raises(FileExistsError):
        lt.gravar_treino_arquivos(lote["cfg"], lote["base"], lote["raiz"], lote["proibidos"])
    for arq in [*lote["base"].rglob("*"), *(lote["raiz"] / "dados").rglob("*")]:
        if arq.is_file():
            assert SEGREDO.encode() not in arq.read_bytes(), arq


# ── P6: planilha2 -> preenchimento -> apurar2 -> gravar-treino ─────────────────────────────────
def test_conferencia2_ponta_a_ponta_ate_o_treino(lote):
    _ate_consolidado_final(lote)
    cfg = yaml.safe_load(lote["cfg"].read_text(encoding="utf-8"))
    cfg["conferencia2"].update(
        por_fonte={"braco1": 1, "braco2": 1, "braco3": 1, "b2p": 1, "b1p": 1},
        minimo_abaixo_de_0_20=0,
    )
    lote["cfg"].write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    caminho = lt.gerar_planilha2(lote["cfg"], lote["base"], lote["raiz"])
    with pytest.raises(FileExistsError):
        lt.gerar_planilha2(lote["cfg"], lote["base"], lote["raiz"])
    planilha = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    assert len(planilha) == 9
    texto = caminho.read_text(encoding="utf-8")
    assert not any(f in texto for f in ("braco", "b2p", "b1p", "controle"))  # sem pista
    planilha["mesmo_sku"] = "s"
    planilha["plausivel"] = "s"
    planilha.to_csv(caminho, sep=";", index=False)
    d = lt.apurar2_arquivos(lote["cfg"], lote["base"], lote["raiz"])
    assert d["status"] == "aprovado" and d["controles_s"] == 4
    m = lt.gravar_treino_arquivos(lote["cfg"], lote["base"], lote["raiz"], lote["proibidos"])
    assert m["n_pares"] > 0 and m["fontes_excluidas_q3"] == []


# ── correção de 2026-12-01: vazamento sobre o conjunto consolidado inteiro ─────────────────────
def test_consolidar_final_tira_par_que_vaza_no_conjunto_inteiro(lote):
    _sobreviventes_piloto_falsos(lote["base_piloto"])
    _ate_avaliacao(lote)
    limpo = lt.consolidar_arquivos(
        lote["cfg"], lote["base"], lote["raiz"], final=True, **_pro(lote)
    )
    assert limpo["etapas"]["sem_vazamento_global"] == limpo["etapas"]["sem_igual_treino_real"]
    # um texto do conjunto final passa a ser proibido (só na forma do exportar)
    final = pd.read_parquet(lote["base"] / "consolidado" / "consolidado_final.parquet")
    alvo = final[final["descarte"].isna()].iloc[0]
    exp = pd.DataFrame({"texto": [alvo["descricao_b"]], "fonte": ["teste"]})
    r = lt.consolidar_arquivos(
        lote["cfg"], lote["base"], lote["raiz"], final=True,
        proibidos=lote["proibidos"], proibidos_exportar=exp,
    )  # fmt: skip
    assert r["final"] == limpo["final"] - 1
    assert r["por_fonte"][alvo["fonte"]]["vazamento_global"] == 1
    final = pd.read_parquet(lote["base"] / "consolidado" / "consolidado_final.parquet")
    assert final.set_index("item").at[alvo["item"], "descarte"] == "vazamento_global"
