"""
test_transformacao_piloto_sintetico_pxp.py — Camada 3: o piloto de positivos sintéticos de ponta a
ponta num repositório falso em `tmp_path` (ADR-0022).

`preparar` -> executor FALSO (a orquestração real com um `gerar_fn` local, sem rede) -> `avaliar`
(braços 1, 2 e 3) -> planilha cega -> apuração -> decisão. O pool da B2 é falso (a composição do
03 é exercitada na base real, fora dos testes) e os textos proibidos são passados prontos. Confere
também as recusas: saída dentro do repositório, sobrescrita, e nenhum segredo em arquivo gravado.
"""

import importlib.util
import json
import os
import shutil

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
o = _load("piloto_sintetico_orquestracao.py")
ft = _load("05_finetuning.py")

PRECOS = {"entrada": 1.0, "cache": 0.5, "saida": 2.0}
SEGREDO = "valor-secreto-xyz-987"
PROIBIDO = "Texto Proibido Validacao Omega 750ml"


def _pool() -> pd.DataFrame:
    linhas = []
    for i in range(80):
        k = i % 4
        if k == 0:
            a, b = f"Produto{i} Marca{i} 100g", f"PRODUTO{i} MARCA{i} 100G"
        elif k == 1:
            a, b = (
                f"PROD{i} MRC{i} 100G",
                f"Biscoito Recheado Produto{i} Marca{i} Pacote Grande 100g",
            )
        elif k == 2:
            a, b = f"Produto{i} Marca{i} Tipo 100g", f"Marca{i} Produto{i} Tipo Lata Grande 100g"
        else:
            a, b = (
                f"Produto{i} Marca{i} Tipo Sabor 100g",
                f"Produto{i} Marca{i} Tipo Sabor Pote 100g",
            )
        linhas.append((f"par{i:03d}", f"pa{i}", f"pb{i}", a, b, 100.0, "G", 100.0, "G"))
    return pd.DataFrame(
        linhas,
        columns=[
            "id_par", "id_a", "id_b", "descricao_a", "descricao_b",
            "und_val_a", "und_med_a", "und_val_b", "und_med_b",
        ],
    )  # fmt: skip


def _produtos() -> pd.DataFrame:
    comuns = ["Arroz Branco Tipo Comum", "Feijao Carioca Comum", "Biscoito Recheado Comum"]
    linhas = []
    for i in range(300):
        linhas.append((f"c{i:04d}", f"{comuns[i % 3]} Linha{i % 7} {100 + i % 5}g", "loja_x"))
    for i in range(40):
        linhas.append((f"k{i:04d}", f"Produto Ancora Kappa{i} Sabor Lambda{i} 500g", "loja_y"))
    df = pd.DataFrame(linhas, columns=["id_produto", "descricao", "loja"])
    df["und_val"] = 500.0
    df["und_med"] = "G"
    return df


def _cfg_teste() -> dict:
    with open(os.path.join(_ROOT, "configs", "piloto_sintetico_pxp.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["n_clusters"] = 3
    cfg["braco1"].update(rotacoes=4, exemplos_por_rotacao=6)
    cfg["braco2"].update(lotes=2, documentos_por_lote=6, exemplos_no_documento=2)
    cfg["braco3"].update(rotacoes=3, exemplos_por_rotacao=6)
    cfg["conferencia"].update(por_braco=4, controles=4, bloco=4)
    cfg["gates"]["sobreviventes_minimo"] = 5
    cfg["decisao"]["bootstraps"] = 20
    return cfg


@pytest.fixture
def repo(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    (raiz / "configs").mkdir(parents=True)
    (raiz / "dados" / "processados").mkdir(parents=True)
    shutil.copy(os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml"), raiz / "configs")
    _produtos().to_parquet(raiz / "dados" / "processados" / "produtos_treino_pxp.parquet")
    caminho_cfg = raiz / "configs" / "piloto.yaml"
    caminho_cfg.write_text(yaml.safe_dump(_cfg_teste(), allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(p, "carregar_pool_b2", lambda raiz, cfg: (_pool(), {"positivos": 80}))
    monkeypatch.setattr(p._g(), "_commit_git", lambda raiz: {"head": "teste", "dirty": False})
    monkeypatch.setenv("TCC_GERADOR_API_KEY", SEGREDO)
    proibidos = pd.DataFrame({"texto": [PROIBIDO], "fonte": ["validacao"]})
    return {"raiz": raiz, "cfg": caminho_cfg, "base": tmp_path / "piloto", "proibidos": proibidos}


def _par_extend(k: int, braco: str) -> tuple[str, str]:
    return (
        f"Biscoito Sabor{k}{braco[-1]} Zeta{k}{braco[-1]} 100g",
        f"BISC SAB{k} ZETA{k}{braco[-1]} 100G",
    )


def _gerar_extend(template, braco):
    contador = {"k": 0}

    def gerar(rot):
        exemplos = []
        for _ in range(rot["n_unidades"]):
            k = contador["k"]
            contador["k"] += 1
            a, b = (PROIBIDO, "OMEGA PROIBIDO 750ML") if k == 1 else _par_extend(k, braco)
            exemplos.append(
                {
                    "system": rot["base"][0]["system"],
                    "user": ft.formatar_par(template, a, b),
                    "assistant": "A",
                }
            )
        exemplos.append({"system": "x", "user": "fora do template", "assistant": "A"})
        uso = {"input": 2000, "cached_input": 0, "output": 500, "reasoning": 0}
        return {"exemplos": exemplos, "uso": uso, "info": {"obs": f"cliente {SEGREDO}"}}

    return gerar


def _gerar_generate(rot):
    exemplos = []
    for d in rot["documentos"]:
        desc = d["descricao"]
        exemplos.append(
            {
                "source_document_id": d["id_produto"],
                "positivo": "PCT " + desc.upper().replace("SABOR ", ""),
            }
        )
        exemplos.append(
            {"source_document_id": d["id_produto"], "positivo": desc.upper()}
        )  # trivial
    uso = {"input": 3000, "cached_input": 0, "output": 800, "reasoning": 0}
    return {"exemplos": exemplos, "uso": uso}


def _executar(repo, braco, gerar):
    base = repo["base"]
    arquivo = "braco2_lotes.json" if braco == "braco2" else f"{braco}_rotacoes.json"
    unidades = json.loads((base / "entrada" / arquivo).read_text(encoding="utf-8"))
    orc = o.Orcamento(teto_usd=5.0)
    o.executar_rotacoes(unidades, gerar, orc, base / braco, PRECOS, "amostra", segredos=[SEGREDO])
    o.executar_rotacoes(unidades, gerar, orc, base / braco, PRECOS, "completo", segredos=[SEGREDO])


def _pipeline_ate_avaliacao(repo):
    cfg, base, raiz, pro = repo["cfg"], repo["base"], repo["raiz"], repo["proibidos"]
    p.preparar(cfg, base, raiz, proibidos=pro)
    template = ft.carregar_template(raiz / "configs" / "template_prompt_pxp.yaml")
    _executar(repo, "braco1", _gerar_extend(template, "braco1"))
    _executar(repo, "braco2", _gerar_generate)
    r1 = p.avaliar(cfg, base, "braco1", raiz, proibidos=pro)
    r2 = p.avaliar(cfg, base, "braco2", raiz, proibidos=pro)
    p.preparar_braco3(cfg, base, raiz)
    _executar(repo, "braco3", _gerar_extend(template, "braco3"))
    r3 = p.avaliar(cfg, base, "braco3", raiz, proibidos=pro)
    return r1, r2, r3


def test_preparar_grava_entradas_fora_do_repositorio(repo):
    m = p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=repo["proibidos"])
    entrada = repo["base"] / "entrada"
    for nome in (
        "braco1_rotacoes.json",
        "braco2_lotes.json",
        "limites.json",
        "manifesto.json",
        "parametros_execucao.json",
        "holdout.parquet",
        "sementes.parquet",
    ):
        assert (entrada / nome).exists(), nome
    holdout = pd.read_parquet(entrada / "holdout.parquet")
    sementes = pd.read_parquet(entrada / "sementes.parquet")
    assert not set(holdout["id_par"]) & set(sementes["id_par"])
    rot = json.loads((entrada / "braco1_rotacoes.json").read_text(encoding="utf-8"))
    assert len(rot) == 4 and all(len(r["base"]) == 10 for r in rot)
    assert len({r["custom_instructions"] for r in rot}) >= 2  # instrução dinâmica (4 tipos aqui)
    assert not set(holdout["id_par"]) & {i for r in rot for i in r["ids_base"]}
    lotes = json.loads((entrada / "braco2_lotes.json").read_text(encoding="utf-8"))
    docs = [d for lote in lotes for d in lote["documentos"]]
    assert len(docs) == 12 and all(len(d["documento"]) >= 50 for d in docs)
    assert len({d["id_produto"] for d in docs}) == 12  # cada âncora uma vez
    assert m["sha256"]["braco1_rotacoes.json"] == p._g().sha256_arquivo(
        entrada / "braco1_rotacoes.json"
    )
    par = json.loads((entrada / "parametros_execucao.json").read_text(encoding="utf-8"))
    assert par["variaveis_ambiente"]["chave"] == "TCC_GERADOR_API_KEY"


def test_preparar_estavel_pela_seed(repo, tmp_path):
    p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=repo["proibidos"])
    outra = tmp_path / "piloto2"
    p.preparar(repo["cfg"], outra, repo["raiz"], proibidos=repo["proibidos"])
    for nome in ("braco1_rotacoes.json", "braco2_lotes.json", "limites.json"):
        assert (repo["base"] / "entrada" / nome).read_bytes() == (
            outra / "entrada" / nome
        ).read_bytes()


def test_preparar_recusa_saida_no_repositorio_e_sobrescrita(repo):
    with pytest.raises(ValueError, match="repositório"):
        p.preparar(repo["cfg"], repo["raiz"] / "saida", repo["raiz"], proibidos=repo["proibidos"])
    p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=repo["proibidos"])
    with pytest.raises(FileExistsError):
        p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=repo["proibidos"])


def test_preparar_aborta_se_ancora_vazar(repo, monkeypatch):
    pro = pd.DataFrame({"texto": ["Produto Ancora Kappa3 Sabor Lambda3 500g"], "fonte": ["teste"]})
    m = p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=pro)  # pré-filtro tira
    assert m["contagens"]["excluidos_vazamento"] == 1
    lotes = json.loads((repo["base"] / "entrada" / "braco2_lotes.json").read_text(encoding="utf-8"))
    assert "Produto Ancora Kappa3 Sabor Lambda3 500g" not in {
        d["descricao"] for lote in lotes for d in lote["documentos"]
    }


def test_ponta_a_ponta_avaliacao_planilha_apuracao_decisao(repo):
    r1, r2, r3 = _pipeline_ate_avaliacao(repo)
    assert r1["descartes"].get("vazamento", 0) >= 1  # o item proibido foi descartado
    assert r1["descartes"].get("formato", 0) >= 4  # um exemplo fora do template por rotação
    assert r2["descartes"].get("trivial", 0) >= 1
    for r in (r1, r2, r3):
        assert r["sobreviventes"] >= 5 and set(r["gates"]) >= {"G1", "G2", "G5", "G7", "G9"}
        assert r["custo_usd"] is not None

    caminho = p.gerar_planilha(repo["cfg"], repo["base"], repo["raiz"])
    planilha = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    assert list(planilha.columns) == p.COLUNAS_PLANILHA and len(planilha) == 16
    assert (
        not planilha.apply(lambda c: c.str.contains("braco|controle|sint", case=False)).any().any()
    )
    with pytest.raises(FileExistsError):
        p.gerar_planilha(repo["cfg"], repo["base"], repo["raiz"])

    chave = pd.read_csv(caminho.parent / "chave_conferencia.csv", sep=";")
    for k in range(4):  # cada bloco de 4 tem 1 de cada braço e 1 controle
        bloco = chave.iloc[k * 4 : (k + 1) * 4]
        assert sorted(bloco["fonte"]) == ["braco1", "braco2", "braco3", "controle"]
    planilha["mesmo_sku"] = "s"
    planilha["plausivel"] = "s"
    planilha.loc[planilha.index[-1], ["mesmo_sku", "plausivel"]] = ""  # parou antes do fim
    planilha.to_csv(caminho, sep=";", index=False)
    ap = p.apurar(repo["base"], repo["raiz"])
    assert sum(v["conferidos"] for v in ap.values() if isinstance(v, dict)) == 15

    d = p.decidir_arquivos(repo["cfg"], repo["base"], repo["raiz"])
    assert d["status"] in {"ok", "nenhum_passa", "conferencia_invalida"}
    assert (repo["base"] / "decisao.json").exists()


def test_nenhum_segredo_em_arquivo_do_piloto(repo):
    _pipeline_ate_avaliacao(repo)
    for arquivo in repo["base"].rglob("*"):
        if arquivo.is_file() and arquivo.suffix in {".json", ".csv"}:
            assert SEGREDO not in arquivo.read_text(encoding="utf-8"), arquivo


# ── P2 do lote final: os parâmetros opcionais não mudam o comportamento padrão ─────────────────
# sha256 gerados ANTES da parametrização (2026-12-01), com a config do piloto e esta fixture.
_SHA_FIXTURE = {
    "braco1_rotacoes.json": "58224b83484e81e687d94374d9022973f46fde0c3280a0819913041bec8fb416",
    "braco2_lotes.json": "b9e39be658695c57c24291a88070f28a54773234349d6a79d7f3f00043a8c893",
    "limites.json": "aabdfbd0ab2ea5aa24e7edf6d493155a27146fa7a43775387b4dbad3dcf6df71",
}


def test_preparar_do_piloto_mantem_os_mesmos_bytes(repo):
    p.preparar(repo["cfg"], repo["base"], repo["raiz"], proibidos=repo["proibidos"])
    for nome, sha in _SHA_FIXTURE.items():
        assert p._g().sha256_arquivo(repo["base"] / "entrada" / nome) == sha, nome


_PILOTO_REAL = os.path.join(
    os.path.expanduser("~"), "tcc-generator-teste", "piloto_sintetico", "entrada", "manifesto.json"
)


# O piloto foi preparado a partir do `treino_pxp.parquet` de 2026-11-22 (sha abaixo). Em
# 2026-12-02 o treino foi reconstruído com mais anotação da B2 (outros positivos reais entram no
# pool, nas sementes e na retenção), então a preparação deixa de reproduzir o manifesto a partir
# dos dados de hoje. Os 1.139 sintéticos gerados não mudam. O treino antigo está arquivado em
# `dados/processados/arquivo/treino_pxp_2026-11-22_antes_triagem_b2.parquet`.
_SHA_TREINO_DO_PILOTO = "baaea34ce9ebc41baab233c5503ac98145f5e7c65b07810ebb362e3f78a5ffd1"


def _treino_e_o_do_piloto() -> bool:
    caminho = os.path.join(_ROOT, "dados", "processados", "treino_pxp.parquet")
    if not os.path.exists(caminho):
        return False
    import hashlib

    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest() == _SHA_TREINO_DO_PILOTO


@pytest.mark.skipif(
    not os.path.exists(_PILOTO_REAL)
    or not os.path.exists(
        os.path.join(_ROOT, "dados", "processados", "produtos_treino_pxp.parquet")
    )
    or not _treino_e_o_do_piloto(),
    reason="entrada real do piloto ausente, ou o treino mudou desde o piloto (2026-12-02)",
)
def test_preparar_real_reproduz_o_manifesto_do_piloto(tmp_path):
    p.preparar(os.path.join(_ROOT, "configs", "piloto_sintetico_pxp.yaml"), tmp_path / "piloto")
    with open(_PILOTO_REAL, encoding="utf-8") as f:
        esperado = json.load(f)["sha256"]
    for nome in (
        "braco1_rotacoes.json",
        "braco2_lotes.json",
        "limites.json",
        "tipos.json",
        "sementes.parquet",
        "holdout.parquet",
        "ancoras.parquet",
    ):
        assert p._g().sha256_arquivo(tmp_path / "piloto" / "entrada" / nome) == esperado[nome], nome
