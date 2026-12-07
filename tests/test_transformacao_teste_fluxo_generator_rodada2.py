"""
test_transformacao_teste_fluxo_generator_rodada2.py — Camada 2: preparação e avaliação da rodada 2
do teste de fluxo do Dataset Generator (mesmos documentos da rodada 1; instrução com exemplos da B2;
positivo e negativo por exemplo). Fontes sintéticas em `tmp_path`; nada lê `dados/` do projeto.
"""

import importlib.util
import json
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
PROIBIDOS = {
    "validacao": "alfa beta gama delta",
    "teste": "epsilon zeta eta teta",
    "amostra_cega": "iota kappa lambda mu",
    "bench": "nu xi omicron pi",
}


def _cfg2(**mud) -> dict:
    with open(
        os.path.join(_ROOT, "configs", "teste_fluxo_generator_rodada2.yaml"), encoding="utf-8"
    ) as f:
        cfg = yaml.safe_load(f)
    cfg["documentos_por_instrucao"] = 3
    cfg["fontes"] = {
        "treino": "treino.parquet",
        "validacao": "val.parquet",
        "teste": "teste.parquet",
        "amostra_cega": "cega.csv",
        "tail": "tail",
        "b2": "b2.csv",
    }
    cfg["exemplos_b2"] = {
        **cfg["exemplos_b2"],
        "n_positivos": 3,
        "n_negativos_b2": 2,
        "n_negativos_tamanho": 2,
    }
    cfg.update(mud)
    return cfg


def _cfg1() -> dict:
    cfg = _cfg2()
    for k in ("exemplos_b2", "campos_saida", "metas"):
        del cfg[k]
    cfg["fontes"].pop("b2")
    cfg["instrucoes"] = {"c1": "instrucao um", "c2": "instrucao dois"}
    return cfg


def _produtos(n=40) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_produto": [f"p{i:03d}" for i in range(n)],
            "descricao": [f"produto marca{i:03d} sabor{i:03d} item{i:03d}" for i in range(n)],
        }
    )


def _b2() -> pd.DataFrame:
    linhas = [
        (
            f"p{i}",
            f"produto{i} marca{i} tipo{i} sabor{i} 500g",
            f"prod{i} marca{i} tp{i} sabor{i} 500g",
            "match",
        )
        for i in range(8)
    ]
    linhas += [
        (
            f"n{i}",
            f"creme item{i} sulminas queijo{i} 1200g",
            f"creme item{i} quata queijo{i} 1200g",
            "nao_match",
        )
        for i in range(6)
    ]
    return pd.DataFrame(linhas, columns=["id_par", "descricao_a", "descricao_b", "rotulo"])


@pytest.fixture
def repo(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    (raiz / "tail").mkdir(parents=True)
    (raiz / "tail" / "MANIFEST.sha256").write_text("x  y\n", encoding="utf-8")
    (raiz / "dados" / "processados").mkdir(parents=True)
    _produtos().to_parquet(raiz / "treino.parquet")
    pd.DataFrame({"descricao_a": [PROIBIDOS["validacao"]], "descricao_b": ["outro x"]}).to_parquet(
        raiz / "val.parquet"
    )
    pd.DataFrame({"descricao_a": [PROIBIDOS["teste"]], "descricao_b": ["outro y"]}).to_parquet(
        raiz / "teste.parquet"
    )
    (raiz / "cega.csv").write_text(
        f"id_produto;descricao\nz1;{PROIBIDOS['amostra_cega']}\n", encoding="utf-8"
    )
    _b2().to_csv(raiz / "b2.csv", sep=";", index=False)
    pa = pd.DataFrame(
        {
            "id_par": [f"t{i}" for i in range(4)] + [f"q{i}" for i in range(40)],
            "id_a": [f"a{i}" for i in range(44)],
            "descricao_a": [f"iogurte lote{i} danone morango 1kg" for i in range(4)]
            + [f"Produto Original {i} 1kg" for i in range(40)],
            "descricao_b": [f"iogurte lote{i} danone morango 5kg" for i in range(4)]
            + [f"prod orig {i} 1kg" for i in range(40)],
            "origem": ["neg_tamanho"] * 4 + ["pos_abreviacao"] * 40,
        }
    )
    pa.to_parquet(raiz / g.PARTE_A)
    monkeypatch.setattr(g, "carregar_titulos_benchmark", lambda _d: [PROIBIDOS["bench"]])
    monkeypatch.setattr(g, "_commit_git", lambda _r: {"head": "h", "dirty": False})
    return raiz


@pytest.fixture
def rodada1(repo, tmp_path):
    saida = tmp_path / "fora" / "entrada"
    g.preparar(_cfg1(), saida, raiz=repo)
    return saida


class TestPrepararRodada2:
    def test_grava_quatro_arquivos_fora_do_repo(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        assert sorted(p.name for p in saida.iterdir()) == [
            "entrada.parquet",
            "exemplos_b2.json",
            "manifesto_entrada.json",
            "parametros_execucao.json",
        ]

    def test_mesmos_documentos_da_rodada_1_com_instrucoes_novas(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        antes = pd.read_parquet(rodada1 / "entrada.parquet")
        depois = pd.read_parquet(saida / "entrada.parquet")
        assert list(depois["id_produto"]) == list(antes["id_produto"])
        assert list(depois["instrucao"]) == ["c3_positivos_b2"] * 3 + ["c4_positivo_negativo"] * 3
        assert list(depois.columns) == g.COLUNAS_SAIDA
        assert depois["piloto"].sum() == 2
        assert (depois["documento"].str.len() >= g.MIN_CHARS_GENERATOR).all()

    def test_instrucao_final_traz_exemplos_e_o_parametros_nao_tem_marcador(
        self, repo, rodada1, tmp_path
    ):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        par = json.loads((saida / "parametros_execucao.json").read_text(encoding="utf-8"))
        ex = json.loads((saida / "exemplos_b2.json").read_text(encoding="utf-8"))
        for texto in par["instrucoes"].values():
            assert "{exemplos_" not in texto
        primeiro = ex["positivos"][0]
        assert (
            f"{primeiro['descricao_a']} ~ {primeiro['descricao_b']}"
            in par["instrucoes"]["c3_positivos_b2"]
        )
        assert "~" in par["instrucoes"]["c4_positivo_negativo"]
        assert par["campos_saida"]["c4_positivo_negativo"] == [
            "descricao_original",
            "positivo",
            "negativo",
        ]
        assert (
            par["supports_temperature"] is False
            and par["metas"]["tamanho_preservado_minimo"] == 1.0
        )

    def test_manifesto_so_tem_ids_e_hashes_nunca_texto(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        bruto = (saida / "manifesto_entrada.json").read_text(encoding="utf-8")
        ex = json.loads((saida / "exemplos_b2.json").read_text(encoding="utf-8"))
        textos = [
            t for q in ex.values() for par in q for t in (par["descricao_a"], par["descricao_b"])
        ]
        assert textos and not any(t in bruto for t in textos)
        for d in pd.read_parquet(saida / "entrada.parquet")["descricao"]:
            assert d not in bruto
        m = json.loads(bruto)
        assert m["rodada"] == 2 and m["checagem_final"] == 0
        assert m["exemplos"]["sha256"] == g.sha256_arquivo(saida / "exemplos_b2.json")
        assert m["entrada_anterior_sha256"] == g.sha256_arquivo(rodada1 / "entrada.parquet")
        assert set(m["exemplos"]["ids"]) == {"positivos", "negativos_b2", "negativos_tamanho"}

    def test_exemplos_nunca_coincidem_com_documento_nem_com_proibido(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        ex = json.loads((saida / "exemplos_b2.json").read_text(encoding="utf-8"))
        textos = {
            g._normalizar(t)
            for q in ex.values()
            for p in q
            for t in (p["descricao_a"], p["descricao_b"])
        }
        docs = {g._normalizar(d) for d in pd.read_parquet(saida / "entrada.parquet")["descricao"]}
        assert not textos & docs and not textos & {g._normalizar(v) for v in PROIBIDOS.values()}

    def test_mesma_semente_mesmos_exemplos(self, repo, rodada1, tmp_path):
        a, b = tmp_path / "a" / "entrada", tmp_path / "b" / "entrada"
        g.preparar_rodada2(_cfg2(), a, rodada1, raiz=repo)
        g.preparar_rodada2(_cfg2(), b, rodada1, raiz=repo)
        assert (a / "exemplos_b2.json").read_text() == (b / "exemplos_b2.json").read_text()

    def test_saida_dentro_do_repositorio_aborta(self, repo, rodada1):
        with pytest.raises(ValueError, match="repositório"):
            g.preparar_rodada2(_cfg2(), repo / "rodada2", rodada1, raiz=repo)

    def test_recusa_sobrescrever(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        with pytest.raises(FileExistsError):
            g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)

    def test_entrada_anterior_adulterada_aborta(self, repo, rodada1, tmp_path):
        df = pd.read_parquet(rodada1 / "entrada.parquet")
        df.loc[0, "descricao"] = "texto adulterado qualquer"
        df.to_parquet(rodada1 / "entrada.parquet")
        with pytest.raises(ValueError, match="SHA-256"):
            g.preparar_rodada2(_cfg2(), tmp_path / "x" / "entrada", rodada1, raiz=repo)

    def test_documento_da_rodada_1_que_passou_a_vazar_aborta(self, repo, rodada1, tmp_path):
        doc = pd.read_parquet(rodada1 / "entrada.parquet").loc[0, "descricao"]
        pd.DataFrame({"descricao_a": [doc], "descricao_b": ["outro x"]}).to_parquet(
            repo / "val.parquet"
        )
        saida = tmp_path / "x" / "entrada"
        with pytest.raises(g.VazamentoError):
            g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        assert not saida.exists()

    def test_quantidade_de_documentos_diferente_da_config_aborta(self, repo, rodada1, tmp_path):
        with pytest.raises(ValueError, match="documentos"):
            g.preparar_rodada2(
                _cfg2(documentos_por_instrucao=4), tmp_path / "x" / "entrada", rodada1, raiz=repo
            )

    def test_sem_candidatos_suficientes_de_exemplo_aborta_sem_gravar(self, repo, rodada1, tmp_path):
        cfg = _cfg2()
        cfg["exemplos_b2"]["n_negativos_tamanho"] = 5  # só há 4 neg_tamanho
        saida = tmp_path / "x" / "entrada"
        with pytest.raises(ValueError, match="candidatos"):
            g.preparar_rodada2(cfg, saida, rodada1, raiz=repo)
        assert not saida.exists()


def _geradas(tmp_path, repo, rodada1, formato="ok"):
    base = tmp_path / "fora" / "rodada2"
    g.preparar_rodada2(_cfg2(), base / "entrada", rodada1, raiz=repo)
    (base / "saida").mkdir()
    entrada = pd.read_parquet(base / "entrada" / "entrada.parquet")
    for instr, bloco in entrada.groupby("instrucao"):
        linhas = []
        for r in bloco.itertuples():
            for k in range(3):
                linha = {"source_document_id": r.id_produto, "descricao_original": r.descricao}
                if instr.startswith("c3"):
                    linha["variacao"] = f"{r.descricao.upper()} v{k}"
                else:
                    linha["positivo"] = f"{r.descricao} abrev{k}"
                    linha["negativo"] = f"outro produto {r.id_produto} {k} 1kg"
                linhas.append(linha)
        quadro = pd.DataFrame(linhas)
        if formato == "negativo_vazio" and instr.startswith("c4"):
            quadro.loc[0, "negativo"] = None
        quadro.to_parquet(base / "saida" / f"geradas_{instr}_lote1.parquet")
    return base


class TestAvaliarRodada2:
    def test_metricas_metas_planilha_e_chave(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        r = g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        saida = base / "saida"
        for nome in ("metricas.json", "planilha_cega.csv", "chave_cega.csv"):
            assert (saida / nome).exists()
        m = r["metricas"]
        assert {"c3", "c4", "c4_negativo", "b2_positivos", "parte_a"} <= set(m)
        assert m["c3"]["n"] == 9 and m["c4"]["n"] == 9 and m["c4_negativo"]["n"] == 9
        assert set(r["metas_atingidas"]) == {"c3", "c4"}
        assert set(r["metas_atingidas"]["c3"]) == {"identica", "jaccard", "tokens_novos", "tamanho"}
        plan = pd.read_csv(saida / "planilha_cega.csv", sep=";", dtype=str, keep_default_na=False)
        chave = pd.read_csv(saida / "chave_cega.csv", sep=";", dtype=str, keep_default_na=False)
        assert list(plan.columns) == ["item", "original", "variacao", "mesmo_sku", "plausivel"]
        assert {"tipo", "fonte", "instrucao"} <= set(chave.columns)
        assert set(chave["tipo"]) == {"positivo", "negativo"} and set(chave["fonte"]) == {
            "gerada",
            "parte_a",
        }
        assert not plan["variacao"].str.lower().isin(["nan", "none", ""]).any()
        assert (plan[["mesmo_sku", "plausivel"]] == "").all().all()

    def test_planilha_nao_revela_positivo_ou_negativo(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        cab = (base / "saida" / "planilha_cega.csv").read_text(encoding="utf-8").splitlines()[0]
        assert (
            "tipo" not in cab
            and "fonte" not in cab
            and "negativo" not in cab
            and "positivo" not in cab
        )

    def test_negativo_vazio_e_descartado_e_declarado(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1, formato="negativo_vazio")
        r = g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        assert r["formato"]["descartadas_sem_negativo"] == 1
        assert r["metricas"]["c4_negativo"]["n"] == 8

    def test_nao_sobrescreve_planilha_preenchida(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        with pytest.raises(FileExistsError):
            g.avaliar_rodada2(base, _cfg2(), raiz=repo)

    def test_base_dentro_do_repositorio_aborta(self, repo):
        with pytest.raises(ValueError, match="repositório"):
            g.avaliar_rodada2(repo / "rodada2", _cfg2(), raiz=repo)


class TestApurarRodada2:
    def _preenche(self, base, errar_um_positivo=False):
        arq = base / "saida" / "planilha_cega.csv"
        plan = pd.read_csv(arq, sep=";", dtype=str, keep_default_na=False)
        chave = pd.read_csv(
            base / "saida" / "chave_cega.csv", sep=";", dtype=str, keep_default_na=False
        )
        junto = plan.merge(chave, on="item")
        plan["mesmo_sku"] = ["s" if t == "positivo" else "n" for t in junto["tipo"]]
        plan["plausivel"] = "s"
        if errar_um_positivo:
            plan.loc[junto.index[junto["tipo"] == "positivo"][0], "mesmo_sku"] = "n"
        plan.to_csv(arq, sep=";", index=False)

    def test_concordancia_total(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        self._preenche(base)
        r = g.apurar_rodada2(base, _cfg2(), raiz=repo)
        assert (base / "saida" / "apuracao.json").exists()
        for grupo in r.values():
            assert grupo["concorda"] == 1.0 and grupo["atinge_mesmo_sku_minimo"] is True
        assert any(k.endswith("/negativo") for k in r) and any(k.endswith("/positivo") for k in r)

    def test_positivo_marcado_como_outro_sku_derruba_a_taxa(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        self._preenche(base, errar_um_positivo=True)
        r = g.apurar_rodada2(base, _cfg2(), raiz=repo)
        assert min(v["concorda"] for k, v in r.items() if k.endswith("/positivo")) < 1.0

    def test_planilha_em_branco_aborta(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        with pytest.raises(ValueError, match="mesmo_sku"):
            g.apurar_rodada2(base, _cfg2(), raiz=repo)

    def test_interrogacao_nao_conta_nem_a_favor_nem_contra(self):
        chave = pd.DataFrame(
            {
                "item": [1, 2],
                "fonte": ["gerada"] * 2,
                "instrucao": ["c3"] * 2,
                "tipo": ["positivo"] * 2,
            }
        )
        plan = pd.DataFrame({"item": [1, 2], "mesmo_sku": ["s", "?"], "plausivel": ["s", "s"]})
        r = g.apurar_conferencia_r2(plan, chave, {"mesmo_sku_minimo": 0.9, "plausivel_minimo": 0.9})
        grupo = r["gerada/c3/positivo"]
        assert grupo["concorda"] == 1.0 and grupo["mesmo_sku_incertos"] == 1 and grupo["n"] == 2


class TestExemplosNoDocumento:
    def test_documento_de_cada_instrucao_leva_os_exemplos_certos_e_a_descricao_no_fim(
        self, repo, rodada1, tmp_path
    ):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        ent = pd.read_parquet(saida / "entrada.parquet")
        ex = json.loads((saida / "exemplos_b2.json").read_text(encoding="utf-8"))
        pos = ex["positivos"][0]
        neg = ex["negativos_b2"][0]
        for r in ent.itertuples():
            assert r.documento.endswith(f"Descrição do produto a variar: {r.descricao}")
            assert f"{pos['descricao_a']} ~ {pos['descricao_b']}" in r.documento
            tem_neg = f"{neg['descricao_a']} ~ {neg['descricao_b']}" in r.documento
            assert tem_neg == r.instrucao.startswith("c4")  # negativos só no documento do c4

    def test_sem_modelos_documento_cai_no_prefixo_da_rodada_1(self, repo, rodada1, tmp_path):
        cfg = _cfg2()
        del cfg["modelos_documento"]
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(cfg, saida, rodada1, raiz=repo)
        ent = pd.read_parquet(saida / "entrada.parquet")
        assert ent["documento"].str.startswith(cfg["prefixo_documento"]).all()

    def test_documentos_nao_entram_no_manifesto(self, repo, rodada1, tmp_path):
        saida = tmp_path / "fora" / "rodada2" / "entrada"
        g.preparar_rodada2(_cfg2(), saida, rodada1, raiz=repo)
        bruto = (saida / "manifesto_entrada.json").read_text(encoding="utf-8")
        for doc in pd.read_parquet(saida / "entrada.parquet")["documento"]:
            assert doc[:40] not in bruto


class TestCopiaDeExemplo:
    def test_conta_saida_igual_a_texto_de_exemplo(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        ex = json.loads((base / "entrada" / "exemplos_b2.json").read_text(encoding="utf-8"))
        texto = ex["positivos"][0]["descricao_b"]
        arq = next((base / "saida").glob("geradas_c3_*.parquet"))
        q = pd.read_parquet(arq)
        q.loc[0, "variacao"] = texto.upper()  # igual depois de normalizado
        q.to_parquet(arq)
        r = g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        assert r["copia_de_exemplo"]["n"] == 1
        assert r["copia_de_exemplo"]["de"] == 27  # 9 positivos c3 + 9 + 9 do c4
        gravado = json.loads((base / "saida" / "metricas.json").read_text(encoding="utf-8"))
        assert gravado["copia_de_exemplo"]["n"] == 1

    def test_sem_copia_vale_zero(self, repo, rodada1, tmp_path):
        base = _geradas(tmp_path, repo, rodada1)
        assert g.avaliar_rodada2(base, _cfg2(), raiz=repo)["copia_de_exemplo"]["n"] == 0


class TestRendimentoDoFiltro:
    def test_avaliar_rodada2_traz_o_rendimento_por_grupo_e_grava_no_json(
        self, repo, rodada1, tmp_path
    ):
        base = _geradas(tmp_path, repo, rodada1)
        r = g.avaliar_rodada2(base, _cfg2(), raiz=repo)
        assert set(r["rendimento_filtro"]) == {"c3/positivo", "c4/positivo", "c4/negativo"}
        assert r["rendimento_filtro"]["c3/positivo"]["n"] == 9
        gravado = json.loads((base / "saida" / "metricas.json").read_text(encoding="utf-8"))
        assert gravado["rendimento_filtro"] == r["rendimento_filtro"]
