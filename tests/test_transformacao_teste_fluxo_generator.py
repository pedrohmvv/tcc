"""
test_transformacao_teste_fluxo_generator.py — Camada 2: sorteio da entrada, manifesto e CLI
`preparar` do teste de fluxo do Dataset Generator (emenda de 2026-11-25 ao ADR-0013).

Fontes sintéticas, escritas para o teste; nada lê `dados/` do projeto. O benchmark da TAIL é
substituído por monkeypatch (o helper real confere o MANIFEST.sha256 de `dados/brutos/tail`).
"""

import importlib.util
import json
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


g = _load("teste_fluxo_generator.py")

PREFIXO = "Descrição do produto, como registrada no cupom fiscal de um supermercado: "


def _cfg(**mudancas) -> dict:
    cfg = {
        "seed": 7,
        "documentos_por_instrucao": 3,
        "piloto_por_instrucao": 1,
        "exemplos_por_documento": 3,
        "limiar_quase_duplicata": 0.9,
        "prefixo_documento": PREFIXO,
        "strict_context": True,
        "max_concurrent": 2,
        "tamanho_lote": 7,
        "prompt_cache_options": {"mode": "explicit"},
        "supports_temperature": True,
        "variaveis_ambiente": {"chave": "K", "base_url": "U", "deployment": "D"},
        "teto_custo_usd": 2.0,
        "limiares_decisao": {"preserva_minimo": 0.9},
        "instrucoes": {"c1": "instrucao um", "c2": "instrucao dois"},
        "fontes": {
            "treino": "treino.parquet",
            "validacao": "val.parquet",
            "teste": "teste.parquet",
            "amostra_cega": "cega.csv",
            "tail": "tail",
        },
    }
    cfg.update(mudancas)
    return cfg


def _produtos(n: int = 40, **extras) -> pd.DataFrame:
    # descrições distintas e sem sobreposição lexical entre si (um token único por linha)
    quadro = pd.DataFrame(
        {
            "id_produto": [f"p{i:03d}" for i in range(n)],
            "descricao": [f"produto marca{i:03d} sabor{i:03d} item{i:03d}" for i in range(n)],
        }
    )
    for k, v in extras.items():
        quadro[k] = v
    return quadro


def _proibidos(textos: list[str] | None = None) -> pd.DataFrame:
    base = {
        "validacao": ["alfa beta gama delta"],
        "teste": ["epsilon zeta eta teta"],
        "amostra_cega": ["iota kappa lambda mu"],
        "benchmark_tail": ["nu xi omicron pi"],
    }
    linhas = [(t, f) for f, ts in base.items() for t in ts]
    linhas += [(t, "validacao") for t in (textos or [])]
    return pd.DataFrame(linhas, columns=["texto", "fonte"])


class TestSortearDocumentos:
    def test_mesma_semente_mesmos_ids(self):
        a, _ = g.sortear_documentos(_produtos(), _proibidos(), _cfg())
        b, _ = g.sortear_documentos(_produtos(), _proibidos(), _cfg())
        assert list(a["id_produto"]) == list(b["id_produto"])

    def test_semente_diferente_outros_ids(self):
        a, _ = g.sortear_documentos(_produtos(), _proibidos(), _cfg(seed=7))
        b, _ = g.sortear_documentos(_produtos(), _proibidos(), _cfg(seed=8))
        assert list(a["id_produto"]) != list(b["id_produto"])

    def test_nao_depende_da_ordem_das_linhas(self):
        base = _produtos()
        a, _ = g.sortear_documentos(base, _proibidos(), _cfg())
        b, _ = g.sortear_documentos(base.sample(frac=1, random_state=1), _proibidos(), _cfg())
        assert list(a["id_produto"]) == list(b["id_produto"])

    def test_tamanho_instrucoes_e_piloto(self):
        out, _ = g.sortear_documentos(_produtos(), _proibidos(), _cfg())
        assert len(out) == 6
        assert list(out["instrucao"]) == ["c1"] * 3 + ["c2"] * 3
        assert list(out["ordem"]) == [1, 2, 3, 4, 5, 6]
        assert out["id_produto"].is_unique
        piloto = out[out["piloto"]]
        assert list(piloto["ordem"]) == [1, 4]  # o piloto é o prefixo de cada instrução

    def test_teto_de_30_na_config_do_sorteio(self):
        cfg = _cfg(documentos_por_instrucao=16)  # 2 x 16 = 32
        with pytest.raises(ValueError, match="teto"):
            g.sortear_documentos(_produtos(100), _proibidos(), cfg)

    def test_trinta_documentos_passam(self):
        out, _ = g.sortear_documentos(
            _produtos(100), _proibidos(), _cfg(documentos_por_instrucao=15)
        )
        assert len(out) == 30

    def test_menos_candidatos_que_o_pedido_aborta(self):
        with pytest.raises(ValueError, match="candidatos"):
            g.sortear_documentos(_produtos(4), _proibidos(), _cfg())

    def test_fonte_vazia_aborta(self):
        with pytest.raises(ValueError, match="vazio"):
            g.sortear_documentos(_produtos().iloc[0:0], _proibidos(), _cfg())

    def test_coluna_obrigatoria_ausente_aborta(self):
        with pytest.raises(ValueError, match="id_produto"):
            g.sortear_documentos(_produtos().drop(columns="id_produto"), _proibidos(), _cfg())

    @pytest.mark.parametrize("coluna", ["rotulo", "fonte_rotulo", "estrato", "origem"])
    def test_fonte_com_coluna_de_rotulo_aborta(self, coluna):
        with pytest.raises(ValueError, match="rótulo"):
            g.sortear_documentos(_produtos(**{coluna: "x"}), _proibidos(), _cfg())

    def test_saida_so_tem_as_colunas_da_allowlist(self):
        fonte = _produtos(und_val=1.0, loja="L", componente="c", texto_normalizado="t")
        out, _ = g.sortear_documentos(fonte, _proibidos(), _cfg())
        assert list(out.columns) == g.COLUNAS_SAIDA
        for proibida in ("und_val", "loja", "componente", "rotulo"):
            assert proibida not in out.columns

    def test_produto_com_texto_proibido_nunca_e_sorteado_e_vai_para_exclusoes(self):
        fonte = _produtos(40)
        fonte.loc[0, "descricao"] = "ALFA, beta gama delta!"  # idêntico (normalizado) à validação
        fonte.loc[1, "descricao"] = "epsilon zeta eta teta"  # idêntico ao teste
        fonte.loc[2, "descricao"] = "iota kappa lambda mu"  # idêntico à amostra cega
        fonte.loc[3, "descricao"] = "nu xi omicron pi"  # idêntico ao benchmark
        for seed in range(20):  # nenhuma semente pode sorteá-los
            out, excl = g.sortear_documentos(
                fonte, _proibidos(), _cfg(seed=seed, documentos_por_instrucao=15)
            )
            assert not {"p000", "p001", "p002", "p003"} & set(out["id_produto"])
        assert set(excl["fonte"]) == {"validacao", "teste", "amostra_cega", "benchmark_tail"}
        assert len(excl) == 4

    def test_quase_duplicata_do_proibido_e_excluida(self):
        fonte = _produtos(40)
        fonte.loc[0, "descricao"] = "alfa beta gama delta"  # idêntico: vai para o pré-filtro
        proib = _proibidos(["linha um dois tres quatro cinco seis sete oito nove dez"])
        fonte.loc[1, "descricao"] = "linha um dois tres quatro cinco seis sete oito nove dez onze"
        out, excl = g.sortear_documentos(fonte, proib, _cfg(documentos_por_instrucao=15))
        assert "p001" not in set(out["id_produto"])
        assert "quase_duplicata" in set(excl["motivo"])

    def test_texto_duplicado_no_treino_e_sorteado_uma_vez(self):
        fonte = _produtos(40)
        fonte.loc[5, "descricao"] = fonte.loc[4, "descricao"].upper()  # mesmo texto normalizado
        out, _ = g.sortear_documentos(fonte, _proibidos(), _cfg(documentos_por_instrucao=15))
        normalizados = out["descricao"].map(g._normalizar)
        assert normalizados.is_unique
        assert len(out) == 30

    def test_documento_tem_pelo_menos_50_caracteres(self):
        fonte = _produtos(40)
        fonte["descricao"] = [f"arroz {i}kg" for i in range(40)]
        out, _ = g.sortear_documentos(fonte, _proibidos(), _cfg())
        assert (out["documento"].str.strip().str.len() >= g.MIN_CHARS_GENERATOR).all()

    def test_checagem_final_aborta_se_o_prefiltro_falhar(self, monkeypatch):
        """Guarda redundante: se o pré-filtro deixasse passar um vazamento, a final aborta."""
        chamadas = {"n": 0}
        original = g.checar_vazamento

        def so_a_final_acha(textos, proibidos, limiar):
            chamadas["n"] += 1
            if chamadas["n"] == 1:  # pré-filtro "falha" e não acha nada
                return original([], proibidos, limiar)
            return original([textos[0]] + ["alfa beta gama delta"], proibidos, limiar)

        monkeypatch.setattr(g, "checar_vazamento", so_a_final_acha)
        with pytest.raises(g.VazamentoError):
            g.sortear_documentos(_produtos(), _proibidos(), _cfg())

    def test_nao_altera_as_entradas(self):
        fonte, prob = _produtos(), _proibidos()
        f0, p0 = fonte.copy(), prob.copy()
        g.sortear_documentos(fonte, prob, _cfg())
        pd.testing.assert_frame_equal(fonte, f0)
        pd.testing.assert_frame_equal(prob, p0)


class TestManifesto:
    def _manifesto(self, **kw):
        entrada, excl = g.sortear_documentos(_produtos(), _proibidos(), _cfg())
        return entrada, g.montar_manifesto(
            entrada,
            excl,
            _cfg(),
            {"entrada": "abc"},
            {"head": "h", "dirty": False},
            data="2026-11-25",
            **kw,
        )

    def test_nao_contem_texto_dos_produtos(self):
        entrada, m = self._manifesto()
        bruto = json.dumps(m, ensure_ascii=False)
        for texto in entrada["descricao"]:
            assert texto not in bruto
        assert "Descrição do produto" not in bruto

    def test_tem_seed_ids_shas_e_checagem_final(self):
        entrada, m = self._manifesto()
        assert m["seed"] == 7
        assert m["n_total"] == 6
        assert m["checagem_final"] == 0
        assert m["ids_por_instrucao"]["c1"] == list(
            entrada[entrada["instrucao"] == "c1"]["id_produto"]
        )
        assert m["sha256"] == {"entrada": "abc"}
        assert m["ids_piloto"] == list(entrada[entrada["piloto"]]["id_produto"])

    def test_mesmo_conteudo_mesmo_json(self):
        _, a = self._manifesto()
        _, b = self._manifesto()
        assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


class TestPreparar:
    @pytest.fixture
    def repo(self, tmp_path, monkeypatch):
        raiz = tmp_path / "repo"
        (raiz / "tail").mkdir(parents=True)
        (raiz / "tail" / "MANIFEST.sha256").write_text("x  y\n", encoding="utf-8")
        _produtos(40).to_parquet(raiz / "treino.parquet")
        pares = pd.DataFrame({"descricao_a": ["alfa beta gama delta"], "descricao_b": ["outro x"]})
        pares.to_parquet(raiz / "val.parquet")
        pd.DataFrame(
            {"descricao_a": ["epsilon zeta eta teta"], "descricao_b": ["outro y"]}
        ).to_parquet(raiz / "teste.parquet")
        (raiz / "cega.csv").write_text(
            "id_produto;descricao\nz1;iota kappa lambda mu\n", encoding="utf-8"
        )
        monkeypatch.setattr(g, "carregar_titulos_benchmark", lambda _d: ["nu xi omicron pi"])
        monkeypatch.setattr(g, "_commit_git", lambda _r: {"head": "h", "dirty": False})
        return raiz

    def test_grava_os_tres_arquivos_fora_do_repo(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        m = g.preparar(_cfg(), saida, raiz=repo)
        assert sorted(p.name for p in saida.iterdir()) == [
            "entrada.parquet",
            "manifesto_entrada.json",
            "parametros_execucao.json",
        ]
        assert m["n_total"] == 6
        gravado = json.loads((saida / "manifesto_entrada.json").read_text(encoding="utf-8"))
        assert gravado["sha256"]["entrada"] == g.sha256_arquivo(saida / "entrada.parquet")
        assert gravado["sha256"]["treino"] == g.sha256_arquivo(repo / "treino.parquet")

    def test_parametros_so_tem_nomes_de_variavel_nunca_valores(self, repo, tmp_path, monkeypatch):
        monkeypatch.setenv("K", "valor-secreto-123")
        saida = tmp_path / "fora" / "entrada"
        g.preparar(_cfg(), saida, raiz=repo)
        for arq in saida.glob("*.json"):
            assert "valor-secreto-123" not in arq.read_text(encoding="utf-8")
        par = json.loads((saida / "parametros_execucao.json").read_text(encoding="utf-8"))
        assert par["variaveis_ambiente"] == {"chave": "K", "base_url": "U", "deployment": "D"}

    def test_saida_dentro_do_repositorio_aborta(self, repo):
        with pytest.raises(ValueError, match="repositório"):
            g.preparar(_cfg(), repo / "dados" / "processados" / "x", raiz=repo)
        assert not (repo / "dados").exists()

    def test_recusa_sobrescrever(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        g.preparar(_cfg(), saida, raiz=repo)
        with pytest.raises(FileExistsError):
            g.preparar(_cfg(), saida, raiz=repo)

    def test_fonte_proibida_vazia_aborta_sem_gravar(self, repo, tmp_path, monkeypatch):
        monkeypatch.setattr(g, "carregar_titulos_benchmark", lambda _d: [])
        saida = tmp_path / "fora" / "entrada"
        with pytest.raises(ValueError, match="benchmark"):
            g.preparar(_cfg(), saida, raiz=repo)
        assert not saida.exists()

    def test_vazamento_no_treino_nunca_chega_a_entrada(self, repo, tmp_path):
        treino = _produtos(40)
        treino.loc[0, "descricao"] = "alfa beta gama delta"
        treino.to_parquet(repo / "treino.parquet")
        saida = tmp_path / "fora" / "entrada"
        g.preparar(_cfg(documentos_por_instrucao=15), saida, raiz=repo)
        entrada = pd.read_parquet(saida / "entrada.parquet")
        assert "p000" not in set(entrada["id_produto"])
        m = json.loads((saida / "manifesto_entrada.json").read_text(encoding="utf-8"))
        assert m["exclusoes_pre_filtro"] == {"validacao/identico": 1}

    def test_main_recusa_saida_no_repositorio_real(self):
        raiz = Path(g.__file__).resolve().parents[1]
        with pytest.raises(ValueError, match="repositório"):
            g.preparar(
                g.carregar_config(raiz / "configs" / "teste_fluxo_generator.yaml"),
                raiz / "resultados" / "x",
            )


class TestAvaliar:
    @pytest.fixture
    def base(self, tmp_path):
        """Pasta no formato do executor: entrada/ e saida/ fora do repositório, mais a parte A."""
        raiz = tmp_path / "repo"
        (raiz / "dados" / "processados").mkdir(parents=True)
        pos = pd.DataFrame(
            {
                "id_a": [f"a{i}" for i in range(40)],
                "descricao_a": [f"Produto Original {i} 1kg" for i in range(40)],
                "descricao_b": [f"prod orig {i} 1kg" for i in range(40)],
                "origem": ["pos_abreviacao"] * 40,
                "rotulo": ["match"] * 40,
            }
        )
        neg = pos.assign(origem="neg_tamanho", rotulo="nao_match")
        pd.concat([pos, neg]).to_parquet(raiz / g.PARTE_A)
        base = tmp_path / "tcc-generator-teste"
        (base / "entrada").mkdir(parents=True)
        (base / "saida").mkdir()
        entrada, _ = g.sortear_documentos(
            _produtos(40), _proibidos(), _cfg(documentos_por_instrucao=15)
        )
        entrada.to_parquet(base / "entrada" / "entrada.parquet")
        for instr, bloco in entrada.groupby("instrucao"):
            linhas = [
                {
                    "source_document_id": r.id_produto,
                    "descricao_original": r.descricao,
                    "variacao": f"{r.descricao} v{k}",
                    "source_text": r.documento,
                }
                for r in bloco.itertuples()
                for k in range(3)
            ]
            pd.DataFrame(linhas).to_parquet(base / "saida" / f"geradas_{instr}_lote1.parquet")
        return base, raiz

    def test_grava_metricas_planilha_e_chave_fora_do_repo(self, base):
        pasta, raiz = base
        r = g.avaliar(pasta, _cfg(), raiz=raiz)
        saida = pasta / "saida"
        for nome in ("metricas.json", "planilha_cega.csv", "chave_cega.csv"):
            assert (saida / nome).exists()
        assert {"c1", "c2", "parte_a"} <= set(r["metricas"])
        assert r["metricas"]["c1"]["n"] == 45

    def test_planilha_nao_traz_a_fonte(self, base):
        pasta, raiz = base
        g.avaliar(pasta, _cfg(), raiz=raiz)
        cabecalho = (
            (pasta / "saida" / "planilha_cega.csv").read_text(encoding="utf-8").splitlines()[0]
        )
        assert "fonte" not in cabecalho and "instrucao" not in cabecalho

    def test_nao_sobrescreve_planilha_ja_preenchida(self, base):
        pasta, raiz = base
        g.avaliar(pasta, _cfg(), raiz=raiz)
        with pytest.raises(FileExistsError):
            g.avaliar(pasta, _cfg(), raiz=raiz)

    def test_base_dentro_do_repositorio_aborta(self, base):
        _, raiz = base
        with pytest.raises(ValueError, match="repositório"):
            g.avaliar(raiz / "dados" / "x", _cfg(), raiz=raiz)

    def test_coluna_variacao_ausente_aborta_dizendo_as_colunas(self, base):
        pasta, raiz = base
        arq = next((pasta / "saida").glob("geradas_c1_*.parquet"))
        pd.read_parquet(arq).rename(columns={"variacao": "outra"}).to_parquet(arq)
        with pytest.raises(ValueError, match="variacao"):
            g.avaliar(pasta, _cfg(), raiz=raiz)

    def test_apurar_le_a_planilha_preenchida(self, base):
        pasta, raiz = base
        g.avaliar(pasta, _cfg(), raiz=raiz)
        arq = pasta / "saida" / "planilha_cega.csv"
        plan = pd.read_csv(arq, sep=";", dtype=str, keep_default_na=False)
        for coluna, valor in (
            ("marca_ok", "s"),
            ("tamanho_ok", "s"),
            ("variante_ok", "s"),
            ("inventou", "n"),
        ):
            plan[coluna] = valor
        plan.to_csv(arq, sep=";", index=False)
        r = g.apurar(pasta, _cfg())
        assert r["gerada/c1"]["marca_ok"] == 1.0
        assert (pasta / "saida" / "apuracao.json").exists()

    def test_apurar_com_planilha_em_branco_aborta(self, base):
        pasta, raiz = base
        g.avaliar(pasta, _cfg(), raiz=raiz)
        with pytest.raises(ValueError, match="marca_ok"):
            g.apurar(pasta, _cfg())


class TestFormatoVariavelDaSaida:
    """O modelo às vezes devolve o campo com outro nome (`nova_descricao`) ou vazio."""

    @pytest.fixture
    def base(self, tmp_path):
        raiz = tmp_path / "repo"
        (raiz / "dados" / "processados").mkdir(parents=True)
        pos = pd.DataFrame(
            {
                "id_a": [f"a{i}" for i in range(40)],
                "descricao_a": [f"Produto Original {i} 1kg" for i in range(40)],
                "descricao_b": [f"prod orig {i} 1kg" for i in range(40)],
                "origem": ["pos_ordem"] * 40,
                "rotulo": ["match"] * 40,
            }
        )
        pos.to_parquet(raiz / g.PARTE_A)
        base = tmp_path / "tcc-generator-teste"
        (base / "entrada").mkdir(parents=True)
        (base / "saida").mkdir()
        entrada, _ = g.sortear_documentos(
            _produtos(40), _proibidos(), _cfg(documentos_por_instrucao=15)
        )
        entrada.to_parquet(base / "entrada" / "entrada.parquet")
        for instr, bloco in entrada.groupby("instrucao"):
            linhas = [
                {"source_document_id": r.id_produto, "variacao": f"{r.descricao} v{k}"}
                for r in bloco.itertuples()
                for k in range(3)
            ]
            quadro = pd.DataFrame(linhas)
            if instr == "c2":  # 3 linhas com o campo trocado e 1 linha vazia nos dois campos
                quadro["nova_descricao"] = None
                quadro.loc[[0, 1, 2], "nova_descricao"] = quadro.loc[[0, 1, 2], "variacao"] + " nd"
                quadro.loc[[0, 1, 2], "variacao"] = None
                quadro.loc[3, "variacao"] = ""
            quadro.to_parquet(base / "saida" / f"geradas_{instr}_lote1.parquet")
        return base, raiz

    def test_aproveita_nova_descricao_e_descarta_vazias_declarando_as_contagens(self, base):
        pasta, raiz = base
        r = g.avaliar(pasta, _cfg(), raiz=raiz)
        assert r["formato"]["variacao_via_nova_descricao"] == 3
        assert r["formato"]["descartadas_sem_variacao"] == 1
        assert r["metricas"]["c2"]["n"] == 45 - 1
        gravado = json.loads((pasta / "saida" / "metricas.json").read_text(encoding="utf-8"))
        assert gravado["formato"] == r["formato"]

    def test_nunca_entra_nan_nem_vazio_na_planilha(self, base):
        pasta, raiz = base
        g.avaliar(pasta, _cfg(), raiz=raiz)
        plan = pd.read_csv(
            pasta / "saida" / "planilha_cega.csv", sep=";", dtype=str, keep_default_na=False
        )
        assert not plan["variacao"].str.lower().isin(["nan", "none", ""]).any()

    def test_sem_nova_descricao_o_comportamento_nao_muda(self, base):
        pasta, raiz = base
        for arq in (pasta / "saida").glob("geradas_c2_*.parquet"):
            q = pd.read_parquet(arq).drop(columns="nova_descricao")
            q["variacao"] = q["variacao"].fillna("x y z").replace("", "x y z")
            q.to_parquet(arq)
        r = g.avaliar(pasta, _cfg(), raiz=raiz)
        assert r["formato"] == {"variacao_via_nova_descricao": 0, "descartadas_sem_variacao": 0}
