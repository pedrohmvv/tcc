"""
test_transformacao_teste_fluxo_extend.py — Camada 2: preparação e avaliação do teste de fluxo do
`extend` (base de pares da B2, saída em `tmp_path`). Fontes sintéticas; nada lê `dados/` do projeto.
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


e = _load("teste_fluxo_extend.py")
ft = _load("05_finetuning.py")
CONFIG = os.path.join(_ROOT, "configs", "teste_fluxo_extend.yaml")
TEMPLATE = os.path.join(_ROOT, "configs", "template_prompt_pxp.yaml")
PROIBIDOS = {
    "validacao": "alfa beta gama delta",
    "teste": "epsilon zeta eta teta",
    "amostra_cega": "iota kappa lambda mu",
    "bench": "nu xi omicron pi",
}


def _cfg(**mud) -> dict:
    with open(CONFIG, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg.update(
        {
            "n_match": 4,
            "n_nao_match": 4,
            "sample_size": 4,
            "analysis_sample_size": 2,
            "piloto_exemplos": 2,
            "tamanho_lote": 3,
            "n_lotes": 2,
            "template": "template.yaml",
            "fontes": {
                "validacao": "val.parquet",
                "teste": "teste.parquet",
                "amostra_cega": "cega.csv",
                "tail": "tail",
                "b2": "b2.csv",
            },
        }
    )
    cfg.update(mud)
    return cfg


def _b2() -> pd.DataFrame:
    linhas = [
        (
            f"p{i}",
            f"produto{i} marca{i} tipo{i} sabor{i} 500g",
            f"prod{i} marca{i} tp{i} sabor{i} 500g",
            "match",
        )
        for i in range(10)
    ]
    linhas += [
        (
            f"n{i}",
            f"creme item{i} sulminas queijo{i} 1200g",
            f"creme item{i} quata queijo{i} 1200g",
            "nao_match",
        )
        for i in range(10)
    ]
    return pd.DataFrame(linhas, columns=["id_par", "descricao_a", "descricao_b", "rotulo"])


@pytest.fixture
def repo(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    (raiz / "tail").mkdir(parents=True)
    (raiz / "tail" / "MANIFEST.sha256").write_text("x  y\n", encoding="utf-8")
    (raiz / "dados" / "processados").mkdir(parents=True)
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
            "id_par": [f"t{i}" for i in range(3)] + [f"q{i}" for i in range(30)],
            "id_a": [f"a{i}" for i in range(33)],
            "descricao_a": [f"iogurte lote{i} danone morango 1kg" for i in range(3)]
            + [f"Produto Original {i} 1kg" for i in range(30)],
            "descricao_b": [f"iogurte lote{i} danone morango 5kg" for i in range(3)]
            + [f"prod orig {i} 1kg" for i in range(30)],
            "origem": ["neg_tamanho"] * 3 + ["pos_abreviacao"] * 30,
        }
    )
    pa.to_parquet(raiz / e._g().PARTE_A)
    shutil.copy(TEMPLATE, raiz / "template.yaml")
    gm = e._g()  # o mesmo módulo que `e` usa: é nele que o benchmark e o commit são trocados
    monkeypatch.setattr(gm, "carregar_titulos_benchmark", lambda _d: [PROIBIDOS["bench"]])
    monkeypatch.setattr(gm, "_commit_git", lambda _r: {"head": "h", "dirty": False})
    return raiz


class TestPrepararExtend:
    def test_grava_tres_arquivos_fora_do_repo(self, repo, tmp_path):
        saida = tmp_path / "fora" / "extend" / "entrada"
        e.preparar_extend(_cfg(), saida, raiz=repo)
        assert sorted(p.name for p in saida.iterdir()) == [
            "base_extend.parquet",
            "manifesto_entrada.json",
            "parametros_execucao.json",
        ]

    def test_base_gravada_no_formato_do_template_e_balanceada(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        e.preparar_extend(_cfg(), saida, raiz=repo)
        base = pd.read_parquet(saida / "base_extend.parquet")
        t = ft.carregar_template(repo / "template.yaml")
        assert len(base) == 8 and base["rotulo"].value_counts().to_dict() == {
            "match": 4,
            "nao_match": 4,
        }
        for r in base.itertuples():
            assert r.user == ft.formatar_par(t, r.descricao_a, r.descricao_b)
            assert r.assistant == ft.rotulo_para_letra(t, r.rotulo)

    def test_manifesto_so_tem_ids_e_hashes_nunca_texto(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        m = e.preparar_extend(_cfg(), saida, raiz=repo)
        bruto = (saida / "manifesto_entrada.json").read_text(encoding="utf-8")
        base = pd.read_parquet(saida / "base_extend.parquet")
        for texto in [*base["descricao_a"], *base["descricao_b"]]:
            assert texto not in bruto
        assert m["checagem_final"] == 0 and m["n_base"] == 8
        assert m["sha256"]["base"] == e._g().sha256_arquivo(saida / "base_extend.parquet")
        assert m["sha256"]["template"] == ft.carregar_template(repo / "template.yaml")["sha256"]
        assert sorted(m["ids"]) == ["match", "nao_match"] and len(m["ids"]["match"]) == 4
        assert m["tetos"] == {"base": 40, "gerados": 60}

    def test_parametros_levam_a_instrucao_e_nunca_valores_de_variavel(
        self, repo, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("TCC_GERADOR_API_KEY", "valor-secreto-123")
        saida = tmp_path / "fora" / "entrada"
        e.preparar_extend(_cfg(), saida, raiz=repo)
        bruto = (saida / "parametros_execucao.json").read_text(encoding="utf-8")
        assert "valor-secreto-123" not in bruto
        par = json.loads(bruto)
        assert par["custom_instructions"] == _cfg()["custom_instructions"]
        assert par["system_fixo"] == _cfg()["system_fixo"] and par["fixed_system"] is True
        assert par["supports_temperature"] is False and par["letras"] == {
            "match": "A",
            "nao_match": "B",
        }
        assert par["variaveis_ambiente"]["chave"] == "TCC_GERADOR_API_KEY"
        assert par["tamanho_lote"] == 3 and par["n_lotes"] == 2 and par["piloto_exemplos"] == 2

    def test_saida_dentro_do_repositorio_aborta_sem_gravar(self, repo):
        with pytest.raises(ValueError, match="repositório"):
            e.preparar_extend(_cfg(), repo / "dados" / "processados" / "x", raiz=repo)
        assert not (repo / "dados" / "processados" / "x").exists()

    def test_recusa_sobrescrever(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        e.preparar_extend(_cfg(), saida, raiz=repo)
        with pytest.raises(FileExistsError):
            e.preparar_extend(_cfg(), saida, raiz=repo)

    def test_fonte_proibida_vazia_aborta_sem_gravar(self, repo, tmp_path, monkeypatch):
        monkeypatch.setattr(e._g(), "carregar_titulos_benchmark", lambda _d: [])
        saida = tmp_path / "fora" / "entrada"
        with pytest.raises(ValueError, match="benchmark"):
            e.preparar_extend(_cfg(), saida, raiz=repo)
        assert not saida.exists()

    def test_par_que_vaza_nunca_chega_a_base_gravada(self, repo, tmp_path):
        b2 = _b2()
        b2.loc[0, "descricao_a"] = PROIBIDOS["teste"].upper()
        b2.to_csv(repo / "b2.csv", sep=";", index=False)
        saida = tmp_path / "fora" / "entrada"
        m = e.preparar_extend(_cfg(), saida, raiz=repo)
        assert "p0" not in set(pd.read_parquet(saida / "base_extend.parquet")["id_par"])
        assert "p0" not in m["ids"]["match"]

    def test_candidatos_insuficientes_aborta_sem_gravar(self, repo, tmp_path):
        saida = tmp_path / "fora" / "entrada"
        with pytest.raises(ValueError, match="candidatos"):
            e.preparar_extend(_cfg(n_match=11), saida, raiz=repo)
        assert not saida.exists()

    def test_mesma_semente_mesmos_ids(self, repo, tmp_path):
        a = e.preparar_extend(_cfg(), tmp_path / "a" / "entrada", raiz=repo)
        b = e.preparar_extend(_cfg(), tmp_path / "b" / "entrada", raiz=repo)
        assert a["ids"] == b["ids"]

    def test_teto_de_40_vale_na_preparacao(self, repo, tmp_path):
        with pytest.raises(ValueError, match="teto"):
            e.preparar_extend(
                _cfg(n_match=21, n_nao_match=20), tmp_path / "x" / "entrada", raiz=repo
            )


def _user(a: str, b: str) -> str:
    return ft.formatar_par(ft.carregar_template(TEMPLATE_PATH), a, b)


from pathlib import Path  # noqa: E402

TEMPLATE_PATH = Path(TEMPLATE)
SIST = _cfg()["system_fixo"]


def _ex(a: str, b: str, letra: str, sistema: str = SIST) -> dict:
    return {"system": sistema, "user": _user(a, b), "assistant": letra}


def _gerados_padrao() -> list[dict]:
    """6 positivos (A) bem diferentes da base e 4 negativos (B); todos de formato válido."""
    pos = [
        (f"gerado{i} frango{i} congelado{i} 300g", f"ger{i} frango{i} cong{i} 300g")
        for i in range(6)
    ]
    neg = [(f"suco item{i} uvaz 1l", f"suco item{i} laranja 2l") for i in range(4)]
    return [_ex(a, b, "A") for a, b in pos] + [_ex(a, b, "B") for a, b in neg]


@pytest.fixture
def prontas(repo, tmp_path):
    """Base preparada + pasta `saida/` com os exemplos 'gerados' (o executor real grava assim)."""
    raiz_extend = tmp_path / "fora" / "extend"
    e.preparar_extend(_cfg(), raiz_extend / "entrada", raiz=repo)
    (raiz_extend / "saida").mkdir()

    def gravar(exemplos, nome="gerados_lote1.json"):
        (raiz_extend / "saida" / nome).write_text(
            json.dumps(exemplos, ensure_ascii=False), encoding="utf-8"
        )

    gravar(_gerados_padrao())
    return raiz_extend, gravar, repo


class TestAvaliarExtend:
    def test_grava_metricas_planilha_e_chave(self, prontas):
        base, _, repo = prontas
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        for nome in ("metricas.json", "planilha_cega.csv", "chave_cega.csv"):
            assert (base / "saida" / nome).exists()
        plan = pd.read_csv(
            base / "saida" / "planilha_cega.csv", sep=";", dtype=str, keep_default_na=False
        )
        chave = pd.read_csv(
            base / "saida" / "chave_cega.csv", sep=";", dtype=str, keep_default_na=False
        )
        assert list(plan.columns) == ["item", "original", "variacao", "mesmo_sku", "plausivel"]
        assert set(chave["tipo"]) == {"positivo", "negativo"} and set(chave["fonte"]) == {
            "gerada",
            "parte_a",
        }
        assert (plan[["mesmo_sku", "plausivel"]] == "").all().all()
        assert r["itens_planilha"] == 10 + 6  # todos os gerados + 6 da parte A

    def test_planilha_nao_revela_o_rotulo_gerado(self, prontas):
        base, _, repo = prontas
        e.avaliar_extend(base, _cfg(), raiz=repo)
        cab = (base / "saida" / "planilha_cega.csv").read_text(encoding="utf-8").splitlines()[0]
        assert all(
            p not in cab for p in ("tipo", "fonte", "rotulo", "positivo", "negativo", "letra")
        )

    def test_formato_e_balanco_de_rotulos(self, prontas):
        base, gravar, repo = prontas
        gravar(
            _gerados_padrao()
            + [
                _ex("a b 1kg", "c d 1kg", "Sim"),
                {"system": SIST, "user": "texto solto", "assistant": "A"},
            ]
        )
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        assert r["formato"]["n"] == 12 and r["formato"]["validos"] == 10
        assert r["formato"]["letra_invalida"] == 1 and r["formato"]["fora_do_template"] == 1
        assert r["balanco"]["fracao_a"] == pytest.approx(0.6) and r["balanco"]["n_a"] == 6

    def test_copia_da_base_em_tres_niveis(self, prontas):
        base, gravar, repo = prontas
        b = pd.read_parquet(base / "entrada" / "base_extend.parquet")
        a0, b0 = b.loc[0, "descricao_a"], b.loc[0, "descricao_b"]
        exemplos = _gerados_padrao() + [
            _ex(b0.upper(), a0, "A"),  # par idêntico, ordem trocada
            _ex(a0, "uma coisa totalmente outra 77g", "B"),  # um lado idêntico
        ]
        gravar(exemplos)
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        c = r["copia_da_base"]
        assert c["par_identico"] == 1
        assert c["pares_com_lado_identico"] == 2 and c["de"] == 12

    def test_vazamento_da_saida_e_reportado(self, prontas):
        base, gravar, repo = prontas
        gravar(_gerados_padrao() + [_ex("ALFA beta gama delta", "outro x 9g", "B")])
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        assert r["vazamento_saida"]["n"] == 1 and r["vazamento_saida"]["por_fonte"] == {
            "validacao": 1
        }
        assert r["metas_atingidas"]["vazamento_saida_zero"] is False

    def test_sem_vazamento_a_meta_vale(self, prontas):
        base, _, repo = prontas
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        assert (
            r["vazamento_saida"]["n"] == 0 and r["metas_atingidas"]["vazamento_saida_zero"] is True
        )

    def test_diversidade_interna_conta_descricao_a_repetida(self, prontas):
        base, gravar, repo = prontas
        gravar(
            _gerados_padrao()
            + [_ex("gerado0 frango0 congelado0 300g", "outra forma 1 x 300g", "A")]
        )
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        assert r["diversidade_interna"]["quase_duplicadas"] == 2  # a original e a repetida

    def test_metas_e_filtro_estao_no_resultado(self, prontas):
        base, _, repo = prontas
        r = e.avaliar_extend(base, _cfg(), raiz=repo)
        assert {
            "formato_valido",
            "fracao_a",
            "par_identico",
            "texto_identico",
            "vazamento_saida_zero",
            "positivos",
        } <= set(r["metas_atingidas"])
        assert set(r["metas_atingidas"]["positivos"]) == {
            "identica",
            "jaccard",
            "tokens_novos",
            "tamanho",
        }
        assert set(r["rendimento_filtro"]) == {"extend/positivo", "extend/negativo"}
        gravado = json.loads((base / "saida" / "metricas.json").read_text(encoding="utf-8"))
        assert gravado["rendimento_filtro"] == r["rendimento_filtro"]
        assert {"extend_a", "extend_b", "b2_positivos", "parte_a"} <= set(gravado)

    def test_nao_sobrescreve_planilha_preenchida(self, prontas):
        base, _, repo = prontas
        e.avaliar_extend(base, _cfg(), raiz=repo)
        with pytest.raises(FileExistsError):
            e.avaliar_extend(base, _cfg(), raiz=repo)

    def test_base_dentro_do_repositorio_aborta(self, prontas):
        _, _, repo = prontas
        with pytest.raises(ValueError, match="repositório"):
            e.avaliar_extend(repo / "extend", _cfg(), raiz=repo)

    def test_sem_arquivo_de_gerados_aborta(self, prontas):
        base, _, repo = prontas
        for arq in (base / "saida").glob("gerados_*.json"):
            arq.unlink()
        with pytest.raises(ValueError, match="gerados"):
            e.avaliar_extend(base, _cfg(), raiz=repo)

    def test_nenhum_par_valido_aborta(self, prontas):
        base, gravar, repo = prontas
        gravar([_ex("a b 1kg", "c d 1kg", "Sim")])
        with pytest.raises(ValueError, match="válido"):
            e.avaliar_extend(base, _cfg(), raiz=repo)

    def test_junta_varios_arquivos_de_lote(self, prontas):
        base, gravar, repo = prontas
        gravar(_gerados_padrao()[:3], "gerados_piloto.json")
        gravar(_gerados_padrao()[3:], "gerados_lote1.json")
        assert e.avaliar_extend(base, _cfg(), raiz=repo)["formato"]["n"] == 10


class TestApurarExtend:
    def _preenche(self, base, errar_um_a=False):
        arq = base / "saida" / "planilha_cega.csv"
        plan = pd.read_csv(arq, sep=";", dtype=str, keep_default_na=False)
        chave = pd.read_csv(
            base / "saida" / "chave_cega.csv", sep=";", dtype=str, keep_default_na=False
        )
        junto = plan.merge(chave, on="item")
        plan["mesmo_sku"] = ["s" if t == "positivo" else "n" for t in junto["tipo"]]
        plan["plausivel"] = "s"
        if errar_um_a:
            plan.loc[junto.index[junto["tipo"] == "positivo"][0], "mesmo_sku"] = "n"
        plan.to_csv(arq, sep=";", index=False)

    def test_concordancia_total(self, prontas):
        base, _, repo = prontas
        e.avaliar_extend(base, _cfg(), raiz=repo)
        self._preenche(base)
        r = e.apurar_extend(base, _cfg(), raiz=repo)
        assert (base / "saida" / "apuracao.json").exists()
        assert all(v["concorda"] == 1.0 and v["atinge_mesmo_sku_minimo"] for v in r.values())
        assert {"gerada/extend/positivo", "gerada/extend/negativo"} <= set(r)

    def test_julgamento_contra_o_rotulo_gerado_derruba_a_taxa(self, prontas):
        base, _, repo = prontas
        e.avaliar_extend(base, _cfg(), raiz=repo)
        self._preenche(base, errar_um_a=True)
        r = e.apurar_extend(base, _cfg(), raiz=repo)
        assert min(v["concorda"] for k, v in r.items() if k.endswith("/positivo")) < 1.0

    def test_planilha_em_branco_aborta(self, prontas):
        base, _, repo = prontas
        e.avaliar_extend(base, _cfg(), raiz=repo)
        with pytest.raises(ValueError, match="mesmo_sku"):
            e.apurar_extend(base, _cfg(), raiz=repo)
