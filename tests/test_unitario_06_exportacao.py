"""
test_unitario_06_exportacao.py — Camadas 1 e 2: cálculo e formatação do script 06, em memória.

Os números são conferidos contra as funções do harness chamadas direto (o 06 não reimplementa
métrica), e os formatos contra casos escritos à mão. Os builders do teste sintético vêm do teste de
integração do 06, para não duplicar a fixture.
"""

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_TESTS = Path(os.path.dirname(__file__))


def _load(path: Path, nome: str):
    spec = importlib.util.spec_from_file_location(nome, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


integ = _load(_TESTS / "test_integracao_06_exportacao.py", "integ06")
s06 = integ.s06
h = s06.harness
CFG = {"seed": 42, "n_boot": 30, "nivel": 0.95, "metodos": ["tfidf", "bm25"]}


# ── formatação ──────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("valor", "casas", "esperado"),
    [
        (0.8123, 3, "0,812"),
        (-0.0523, 3, "$-$0,052"),
        (-0.0004, 3, "0,000"),  # nunca "-0,000"
        (0.0, 3, "0,000"),
        (float("nan"), 3, "--"),
        (None, 3, "--"),
        (1.0, 1, "1,0"),
        (12.5, 1, "12,5"),
    ],
)
def test_fmt_num_usa_virgula_e_trata_sinal_e_ausente(valor, casas, esperado):
    assert s06.fmt_num(valor, casas) == esperado


def test_fmt_ic_p_int_e_pct():
    assert s06.fmt_ic(0.701, 0.889) == "[0,701; 0,889]"
    assert s06.fmt_ic(float("nan"), 0.9) == "--"
    assert s06.fmt_com_ic(0.8, -0.1, 0.9) == "0,800 [$-$0,100; 0,900]"
    assert s06.fmt_com_ic(float("nan"), 0.1, 0.2) == "--"
    assert s06.fmt_p(0.0004) == "$<$ 0,001"
    assert s06.fmt_p(0.0312) == "0,031"
    assert s06.fmt_p(float("nan")) == "--"
    assert s06.fmt_int(1200) == "1.200" and s06.fmt_int(7.0) == "7"
    assert s06.fmt_int(float("nan")) == "--"
    assert s06.fmt_pct(0.321) == "32,1\\%" and s06.fmt_pct(None) == "--"


def test_nome_do_estrato_protege_o_colchete_inicial_e_traduz_os_textuais():
    assert s06.nome_estrato("[0.90, 1.00]") == "{[0,90; 1,00]}"
    assert s06.nome_estrato("[0.00, 0.50)") == "{[0,00; 0,50)}"
    assert s06.nome_estrato("digito_divergente") == "dígito divergente"
    assert s06.nome_estrato("novo_estrato") == "novo\\_estrato"


def test_ordem_dos_metodos_e_fixa_e_o_desconhecido_vai_ao_fim():
    entrada = ["jaccard", "zeta", "tfidf", "cross_encoder_lora", "alfa", "bm25"]
    esperado = ["cross_encoder_lora", "tfidf", "bm25", "jaccard", "alfa", "zeta"]
    assert s06.ordenar_metodos(entrada) == esperado
    assert s06.ordenar_metodos(entrada[::-1]) == esperado  # independe da ordem de entrada


def test_tabela_booktabs_tem_estrutura_cabecalho_e_fonte():
    tex = s06.montar_tabela(
        legenda="Legenda",
        rotulo="tab:x",
        alinhamento="lr",
        cabecalho=["A", "B"],
        linhas=[s06.sublinha("bloco"), s06.linha("x", "1"), s06.LINHA_MEIA, s06.linha("y", "2")],
        fonte="Fonte",
        proveniencia="Insumos: abc",
    )
    linhas = tex.splitlines()
    assert linhas[0].startswith("% Gerado automaticamente por scripts/06_avaliacao_exportacao.py")
    assert linhas[1] == "% Insumos: abc"
    for trecho in ("\\toprule", "\\midrule", "\\bottomrule", "\\caption{Legenda}", "\\label{tab:x}",
                   "\\fonte{Fonte}", "\\multicolumn{2}{l}{\\textit{bloco}} \\\\"):  # fmt: skip
        assert trecho in tex
    with pytest.raises(ValueError, match="células"):
        s06.montar_tabela(
            legenda="L", rotulo="r", alinhamento="lr", cabecalho=["A", "B"],
            linhas=[s06.linha("só uma")], fonte="F", proveniencia="p",
        )  # fmt: skip


def test_juntar_tabelas_mantem_um_unico_cabecalho_de_geracao():
    uma = s06.montar_tabela(
        legenda="L1", rotulo="r1", alinhamento="l", cabecalho=["A"], linhas=[s06.linha("x")],
        fonte="F", proveniencia="p1",
    )  # fmt: skip
    outra = uma.replace("r1", "r2").replace("L1", "L2")
    junto = s06.juntar_tabelas([uma, outra])
    assert junto.count("Gerado automaticamente") == 1
    assert junto.count("\\begin{table}") == 2 and "tab" not in junto.splitlines()[0]
    with pytest.raises(ValueError):
        s06.juntar_tabelas([])


def _anotacoes(**sobrepor):
    base = {
        "n": 1, "id_par": "p1", "tipo": "FP",
        "descricao_a": "LEITE_UHT 100% & CIA #1 $2 {x} ~ ^", "descricao_b": "a\\b",
        "score": 0.9844, "categoria_autor": "T1", "observacao_autor": "",
    }  # fmt: skip
    return pd.DataFrame([{**base, **sobrepor}])


def test_escape_latex_de_texto_vindo_do_dado_e_da_observacao_em_exemplos():
    tex = s06.tab_exemplos(_anotacoes(observacao_autor="50% & #1 {y}"), "Insumos: x")
    assert (
        "LEITE\\_UHT 100\\% \\& CIA \\#1 \\$2 \\{x\\} \\textasciitilde{} \\textasciicircum{}" in tex
    )
    assert "a\\textbackslash{}b" in tex and "50\\% \\& \\#1 \\{y\\}" in tex
    corpo = [linha for linha in tex.splitlines() if linha.startswith("1 & FP")][0]
    assert "_" not in corpo.replace("\\_", "") and "%" not in corpo.replace("\\%", "")
    assert "0,9844" in corpo and "T1" in corpo  # vírgula decimal, categoria só pelo código


def test_exemplos_sem_observacao_mostra_traco_e_e_longtable_com_fonte():
    tex = s06.tab_exemplos(_anotacoes(), "Insumos: x")
    assert " & -- \\\\" in tex
    assert "\\begin{longtable}" in tex and "\\endfirsthead" in tex and "\\endhead" in tex
    assert tex.index("\\caption") < tex.index("\\toprule") < tex.index("\\fonte{")
    assert tex.startswith("% Gerado automaticamente por scripts/06_avaliacao_exportacao.py")


def test_taxonomia_manual_conta_por_codigo_mostra_zero_e_totaliza():
    anot = pd.concat(
        [
            _anotacoes(id_par="a", tipo="FP", categoria_autor="T1"),
            _anotacoes(id_par="b", tipo="FP", categoria_autor="T1"),
            _anotacoes(id_par="c", tipo="FN", categoria_autor="T3"),
        ],
        ignore_index=True,
    )
    taxonomia = pd.DataFrame(
        {"codigo": ["T1", "T2", "T3"], "nome": ["Variante", "Marca ou linha", "Atributo ausente"]}
    )
    tex = s06.tab_taxonomia(anot, taxonomia, "Insumos: x")
    assert "T1 & Variante & 2 & 0 & 2 \\\\" in tex
    assert "T2 & Marca ou linha & 0 & 0 & 0 \\\\" in tex
    assert "T3 & Atributo ausente & 0 & 1 & 1 \\\\" in tex
    assert "Total & 2 & 1 & 3 \\\\" in tex
    assert "3 pares" in tex and "2 falsos positivos e 1 falsos negativos" in tex


def test_hiperparametro_float_sai_com_virgula_sem_arredondar_alem_do_necessario():
    assert s06._fmt_hiperparametro(0.0002) == "0,0002"
    assert s06._fmt_hiperparametro(0.05) == "0,05"
    assert s06._fmt_hiperparametro(16) == "16" and s06._fmt_hiperparametro("none") == "none"
    run = {"hiperparametros": {"learning_rate": 0.0002, "lora_lora_dropout": 0.05, "lora_r": 16}}
    tex = s06.tab_execucao(run, "Insumos: x")
    assert "learning\\_rate & 0,0002" in tex and "lora\\_lora\\_dropout & 0,05" in tex
    assert "." not in "".join(  # nenhum ponto decimal nas células de valor
        linha.split("&", 1)[1]
        for linha in tex.splitlines()
        if linha.startswith(("learning", "lora"))
    )


# ── config do 06 ────────────────────────────────────────────────────────────────────────────────

_YAML_OK = integ.CONFIG_EXPORTACAO


def _cfg_exp(tmp_path, texto):
    caminho = tmp_path / "exp.yaml"
    caminho.write_text(texto)
    return caminho


def test_carregar_config_exportacao_valida(tmp_path):
    cfg = s06.carregar_config_exportacao(_cfg_exp(tmp_path, _YAML_OK))
    assert cfg == {
        "grade_gate": [0.5, 0.9], "estratos_sempre_slm": ["digito_divergente"],
        "task_id": None, "variantes": ["sem_tail"],
    }  # fmt: skip


def test_config_exportacao_recusa_chave_invalida(tmp_path):
    for ruim, esperado in (
        (_YAML_OK.replace("[0.5, 0.9]", "[]"), "grade_gate"),
        (_YAML_OK.replace("[0.5, 0.9]", "[0.5, 0.5]"), "grade_gate"),
        (_YAML_OK.replace("[0.5, 0.9]", "[1.5]"), "grade_gate"),
        (_YAML_OK.replace("task_id: null", "task_id: ../x"), "task_id"),
        (_YAML_OK + "extra: 1\n", "chaves"),
        (_YAML_OK.replace("[sem_tail]", "[Sem-Tail]"), "variantes"),
    ):
        with pytest.raises(ValueError, match=esperado):
            s06.carregar_config_exportacao(_cfg_exp(tmp_path, ruim))
    with pytest.raises(ValueError, match="não existe"):
        s06.carregar_config_exportacao(tmp_path / "nao.yaml")


# ── allowlist ───────────────────────────────────────────────────────────────────────────────────


def test_allowlist_nao_colide_com_arquivos_de_outra_origem():
    nomes_06 = set(s06.TABELAS) | set(s06.FIGURAS)
    assert not nomes_06 & s06.NOMES_PROTEGIDOS
    assert len(set(s06.TABELAS)) == len(s06.TABELAS)


def test_todo_arquivo_de_latex_do_repo_e_do_06_ou_esta_na_lista_protegida():
    raiz = _TESTS.parent / "latex/tcc_artigo"
    if not raiz.is_dir():
        pytest.skip("latex/tcc_artigo ausente")
    existentes = {
        p.stem
        for pasta in ("tabelas", "figuras")
        for p in (raiz / pasta).glob("*")
        if p.suffix in {".tex", ".png"} and p.stem != "brasao_ufpb"
    }
    desconhecidos = existentes - s06.NOMES_PROTEGIDOS - set(s06.TABELAS) - set(s06.FIGURAS)
    assert not desconhecidos, f"arquivo novo em latex/ sem dono definido: {sorted(desconhecidos)}"


def test_gravar_recusa_nome_fora_da_allowlist_e_colisao(tmp_path):
    ruim = s06.Saidas()
    ruim.tabelas["tab_estatisticas_descritivas"] = "x"
    with pytest.raises(ValueError, match="fora da allowlist"):
        s06.gravar_saidas(tmp_path, ruim, {})
    colide = s06.Saidas()
    colide.csvs["qualquer"] = pd.DataFrame()
    with pytest.raises(ValueError, match="allowlist"):
        s06.gravar_saidas(tmp_path, colide, {})
    assert not any(tmp_path.iterdir())  # nada foi criado


# ── cálculo: igual ao harness chamado direto ────────────────────────────────────────────────────


def _teste() -> s06.Teste:
    tabela = integ._teste()
    resumo = integ._resumo(tabela)
    populacao = h.populacao_do_teste(tabela, resumo)
    return s06.Teste(tabela, resumo, populacao)


def _predicoes(teste, **por_metodo):
    """`por_metodo`: nome -> (vetor de score, limiar[, tem])."""
    saida = {}
    for nome, valores in por_metodo.items():
        score, limiar, *resto = valores
        tabela = integ._predicao(teste.ids, nome, np.asarray(score, dtype=float), limiar, "hc",
                                 *resto)  # fmt: skip
        saida[nome] = tabela.set_index("id_par")
    return saida


def test_calcular_teste_confere_com_o_harness_chamado_direto():
    teste = _teste()
    score = np.round(np.random.default_rng(3).random(len(teste.ids)), 2)
    predicoes = _predicoes(teste, tfidf=(score, 0.5))
    saida = s06.calcular_teste(teste, predicoes, CFG)
    y = (teste.tabela["rotulo"] == "match").to_numpy()
    previsto = score >= 0.5
    estratos = teste.tabela["estrato"].to_numpy()
    direto = h.metricas_ponderadas(y, previsto, estratos, teste.populacao)
    linha = (
        saida["ponderado"]
        .query("versao == 'com_adjudicacao' and escopo == 'todos_os_estratos'")
        .iloc[0]
    )
    assert linha["f1"] == direto["f1"] and linha["precisao"] == direto["precisao"]
    ic = h.ic_ponderado(y, previsto, estratos, teste.populacao, metrica="f1",
                        n_boot=30, seed=42, nivel=0.95)  # fmt: skip
    assert (linha["f1_ic_baixo"], linha["f1_ic_alto"]) == ic
    assert len(saida["ponderado"]) == 4 and len(saida["por_estrato"]) == 2 * len(integ.ESTRATOS)
    # sensibilidade de score >= 0,5 tira só o estrato mais baixo
    baixo = saida["ponderado"].query("versao == 'com_adjudicacao' and escopo == 'score_minimo_0_5'")
    assert baixo["n_pares"].iloc[0] == len(teste.ids) - integ.N_POR_ESTRATO
    # sem adjudicação tira exatamente os adjudicados
    sem = saida["ponderado"].query("versao == 'sem_adjudicacao' and escopo == 'todos_os_estratos'")
    adj = int((teste.tabela["fonte_rotulo"] == "autor_adjudicacao").sum())
    assert sem["n_pares"].iloc[0] == len(teste.ids) - adj


def test_sem_predicao_conta_como_nao_positivo_no_calculo():
    teste = _teste()
    n = len(teste.ids)
    tem = np.ones(n, dtype=bool)
    tem[:5] = False
    predicoes = _predicoes(teste, tfidf=(np.ones(n), 0.5, tem))  # scores saturados em 1,0
    linha = s06.calcular_teste(teste, predicoes, CFG)["ponderado"].iloc[0]
    assert linha["n_sem_predicao"] == 5
    assert linha["tp_bruto"] + linha["fp_bruto"] == n - 5  # só quem tem predição é positivo


def test_comparacoes_conferem_com_mcnemar_e_delta_do_harness():
    teste = _teste()
    rng = np.random.default_rng(5)
    predicoes = _predicoes(
        teste, tfidf=(rng.random(len(teste.ids)), 0.5), bm25=(rng.random(len(teste.ids)), 0.5)
    )
    saida = s06.calcular_comparacoes(teste, predicoes, "tfidf", CFG)
    linha = saida["mcnemar"].query("versao == 'com_adjudicacao'").iloc[0]
    y = (teste.tabela["rotulo"] == "match").to_numpy()
    a = predicoes["tfidf"]["predicao"].to_numpy()
    b = predicoes["bm25"]["predicao"].to_numpy()
    mc = h.mcnemar_exato(y, a, b)
    assert (linha["b"], linha["c"], linha["pvalor"]) == (mc.b, mc.c, mc.pvalor)
    delta, ic = h.diferenca_ponderada_ic(y, a, b, teste.tabela["estrato"].to_numpy(),
                                         teste.populacao, metrica="f1", n_boot=30, seed=42,
                                         nivel=0.95)  # fmt: skip
    assert linha["delta_f1"] == delta
    assert (linha["delta_f1_ic_baixo"], linha["delta_f1_ic_alto"]) == ic
    por_estrato = saida["mcnemar_estrato"].query("versao == 'com_adjudicacao'")
    assert por_estrato["b"].sum() == mc.b and por_estrato["c"].sum() == mc.c
    assert set(saida["mcnemar"]["comparado"]) == {"bm25"}  # a referência não se compara consigo


def test_um_so_metodo_devolve_comparacoes_vazias_com_as_colunas():
    teste = _teste()
    predicoes = _predicoes(teste, tfidf=(np.zeros(len(teste.ids)), 0.5))
    saida = s06.calcular_comparacoes(teste, predicoes, "tfidf", CFG)
    assert saida["mcnemar"].empty and list(saida["mcnemar"].columns) == s06.COLUNAS_MCNEMAR
    assert s06.tab_mcnemar(saida["mcnemar"], "tfidf", CFG, "p") is None
    assert s06.tab_mcnemar_estrato(saida["mcnemar_estrato"], integ.ESTRATOS, "tfidf", "p") is None


def test_melhor_lexical_usa_a_validacao_e_desempata_pela_ordem_da_config():
    limiares = pd.DataFrame(
        [
            {"metodo": "tfidf", "f1_ponderado": 0.50},
            {"metodo": "bm25", "f1_ponderado": 0.70},
            {"metodo": "jaccard", "f1_ponderado": 0.70},
        ]
    )
    todos = ["tfidf", "bm25", "jaccard"]
    assert s06.melhor_lexical(limiares, todos, todos) == "bm25"  # empate: o primeiro da config
    assert s06.melhor_lexical(limiares, ["jaccard", "bm25", "tfidf"], todos) == "jaccard"
    assert s06.melhor_lexical(limiares, todos, ["tfidf", "jaccard"]) == "jaccard"
    with pytest.raises(ValueError, match="nenhum método lexical"):
        s06.melhor_lexical(limiares, todos, [])
    assert s06.escolher_referencia(["cross_encoder_lora", "tfidf"], todos, limiares) == (
        "cross_encoder_lora"
    )
    assert s06.escolher_referencia(["tfidf", "bm25"], todos, limiares) == "bm25"


# ── pipeline progressivo ────────────────────────────────────────────────────────────────────────


def test_pipeline_empate_no_limiar_vai_para_o_gate_e_digito_divergente_vai_ao_slm():
    teste = _teste()
    n = len(teste.ids)
    # gate com score exatamente igual ao limiar da grade em todos os pares
    predicoes = _predicoes(
        teste, tfidf=(np.full(n, 0.5), 0.5), cross_encoder_lora=(np.zeros(n), 0.6)
    )
    saida = s06.calcular_pipeline(
        teste, predicoes, "tfidf", "cross_encoder_lora", [0.5, 0.9], ["digito_divergente"], CFG
    )
    na_grade = saida.query("versao == 'com_adjudicacao' and limiar_gate == 0.5").iloc[0]
    assert na_grade["n_resolvidos"] == n - integ.N_POR_ESTRATO  # `>=`: empate resolve; dígito não
    assert 0 < na_grade["fracao_resolvida_ponderada"] < 1
    assert saida.query("limiar_gate == 0.9")["n_resolvidos"].eq(0).all()  # nada acima de 0,9
    assert saida.query("limiar_gate == 0.9")["precisao_gate"].isna().all()  # sem resolvido: NaN
    # F1 do pipeline com tudo resolvido como match é o do "sempre positivo" fora do dígito
    assert na_grade["f1_pipeline"] > na_grade["f1_slm"] == 0.0


def test_pipeline_sem_slm_so_tem_a_parte_do_gate():
    teste = _teste()
    predicoes = _predicoes(teste, tfidf=(np.linspace(0, 1, len(teste.ids)), 0.5))
    saida = s06.calcular_pipeline(teste, predicoes, "tfidf", None, [0.7], [], CFG)
    assert saida["f1_pipeline"].isna().all() and saida["slm"].isna().all()
    assert (saida["fracao_resolvida_ponderada"] > 0).all()
    tex = s06.tab_pipeline(saida, CFG, "p")
    assert tex is not None and tex.count("\\begin{table}") == 1  # só a tabela do gate


# ── taxonomia de erro ───────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("a", "b", "categoria"),
    [
        ("ARROZ TIO JOAO 1KG", "ARROZ TIO JOAO 5KG", "unidade"),
        ("ARROZ 900ML", "ARROZ 0,9L", "outro"),  # mesmo tamanho depois de normalizar
        ("FEIJAO C/ CALDO 500G", "FEIJAO CARIOCA 500G", "abreviacao"),
        ("DETERGENTE YPE", "DETERGENTE LIMPOL", "outro"),
    ],
)
def test_classificar_erro_por_heuristica(a, b, categoria):
    assert s06.classificar_erro(a, b) == categoria


def test_erros_contam_fp_e_fn_e_dao_um_exemplo_deterministico():
    teste = _teste()
    n = len(teste.ids)
    predicoes = _predicoes(teste, tfidf=(np.ones(n), 0.5))  # tudo previsto positivo
    saida = s06.calcular_erros(teste, predicoes, ["tfidf"])
    y = (teste.tabela["rotulo"] == "match").to_numpy()
    fp = saida["erros"].query("tipo == 'FP'")["n"].sum()
    assert fp == int((~y).sum()) and saida["erros"].query("tipo == 'FN'")["n"].sum() == 0
    exemplos = saida["exemplos"]
    assert set(exemplos["tipo"]) == {"FP"} and exemplos["categoria"].is_unique
    # o exemplo é o de menor id_par da categoria (determinístico)
    por_categoria = {c: g["id_par"].min() for c, g in exemplos.groupby("categoria")}
    assert por_categoria == exemplos.set_index("categoria")["id_par"].to_dict()
    again = s06.calcular_erros(teste, predicoes, ["tfidf"])
    pd.testing.assert_frame_equal(again["exemplos"], exemplos)


# ── TAIL (cálculo; o golden real só roda onde os dados locais existem) ───────────────────────────


def _tail_sintetico(n=40):
    rng = np.random.default_rng(11)
    titulos = [f"produto {i % 25} tipo {i % 3}" for i in range(n)]
    quadro = pd.DataFrame(
        {
            "title_a": titulos,
            "title_b": [f"produto {(i * 7) % 25} tipo {i % 3} extra" for i in range(n)],
            "y_true": rng.random(n) < 0.3,
        }
    )
    for nome in s06.baselines.PREDICOES_TAIL:
        quadro[nome] = rng.random(n) < 0.3
    for nome in s06.baselines.SIMILARIDADES_TAIL:
        quadro[nome] = rng.random(n)
    return quadro


def test_calcular_tail_gera_as_duas_tabelas_no_esquema_do_04(monkeypatch):
    monkeypatch.setattr(s06.baselines, "PUBLICADOS_TAIL", {})  # sem o golden real
    tail = _tail_sintetico()
    ids = [f"tail_{i:05d}" for i in range(len(tail))]
    rng = np.random.default_rng(2)
    tabela = integ._predicao(
        ids, "tfidf", rng.random(len(ids)), 0.5, "hc", conjunto="tail_benchmark"
    )
    predicoes = {"tfidf": tabela.set_index("id_par")}
    saida = s06.calcular_tail(tail, predicoes, CFG)
    assert list(saida["metricas"].columns) == s06.baselines.COLUNAS_TAIL_METRICAS
    assert list(saida["mcnemar"].columns) == s06.baselines.COLUNAS_TAIL_MCNEMAR
    assert set(saida["metricas"]["versao"]) == set(s06.baselines.VERSOES_TAIL)
    assert set(saida["metricas"]["origem"]) == {"tcc", "tail"}
    # o recálculo é determinístico
    pd.testing.assert_frame_equal(
        s06.calcular_tail(tail, predicoes, CFG)["metricas"], saida["metricas"]
    )
    tex = s06.tab_tail_metricas(saida["metricas"], CFG, "p")
    assert "exploratório" in tex and "TF-IDF" in tex and "Gemini (TAIL)" in tex
    tex_mc = s06.tab_tail_mcnemar(saida["mcnemar"], saida["metricas"], CFG, "p")
    assert tex_mc.count("\\begin{table}") == 2


def test_calcular_tail_recusa_se_o_golden_publicado_nao_for_reproduzido():
    tail = _tail_sintetico()  # com os PUBLICADOS_TAIL reais, o dado sintético não bate
    ids = [f"tail_{i:05d}" for i in range(len(tail))]
    tabela = integ._predicao(ids, "tfidf", np.zeros(len(ids)), 0.5, "hc", conjunto="tail_benchmark")
    with pytest.raises(ValueError, match="golden da TAIL não reproduzido"):
        s06.calcular_tail(tail, {"tfidf": tabela.set_index("id_par")}, CFG)


def test_tail_dos_csvs_do_04_valida_o_esquema(tmp_path):
    assert s06.ler_tail_dos_csvs_do_04(tmp_path) is None  # ausente: sem tabela vazia
    pasta = tmp_path / "resultados/metricas"
    pasta.mkdir(parents=True)
    pd.DataFrame(columns=s06.baselines.COLUNAS_TAIL_METRICAS).to_csv(
        pasta / "tail_benchmark_metricas.csv", index=False
    )
    pd.DataFrame(columns=["a"]).to_csv(pasta / "tail_benchmark_mcnemar.csv", index=False)
    with pytest.raises(ValueError, match="esquema do 04"):
        s06.ler_tail_dos_csvs_do_04(tmp_path)


# ── descoberta de métodos e proveniência ────────────────────────────────────────────────────────


def test_descobrir_metodos_junta_lexicais_e_registros_do_05_em_ordem_fixa(tmp_path):
    configs = tmp_path / "configs"
    configs.mkdir()
    for nome in ("llama_zero_shot", "cross_encoder_lora", "cross_encoder_lora_sem_tail"):
        (configs / f"congelamento_avaliacao_pxp_{nome}.json").write_text("{}")
    achados = s06.descobrir_metodos(tmp_path, {"metodos": ["bm25", "tfidf"]}, ["sem_tail"])
    assert achados == ["cross_encoder_lora", "llama_zero_shot", "tfidf", "bm25"]
    (configs / "congelamento_avaliacao_pxp_metodo_novo.json").write_text("{}")
    with pytest.raises(ValueError, match="não reconhecido"):
        s06.descobrir_metodos(tmp_path, {"metodos": ["tfidf"]}, [])


def test_registro_de_ablacao_fora_da_config_e_recusado(tmp_path):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json").write_text(
        "{}"
    )
    with pytest.raises(ValueError, match="não reconhecido"):
        s06.descobrir_metodos(tmp_path, {"metodos": ["tfidf"]}, ["outra"])


def test_figuras_sao_png_e_deterministicas():
    ponderado = pd.DataFrame(
        [
            {
                "versao": v,
                "escopo": "todos_os_estratos",
                "metodo": m,
                "f1": 0.5,
                "f1_ic_baixo": 0.4,
                "f1_ic_alto": 0.6,
            }  # fmt: skip
            for v in s06.VERSOES
            for m in ("tfidf", "bm25")
        ]
    )
    primeira = s06.figura_f1_ic(ponderado, "95")
    assert primeira[:4] == b"\x89PNG" and s06.figura_f1_ic(ponderado, "95") == primeira


def test_score_da_classificacao_manual_compara_com_4_casas_e_trata_ausente():
    nan = float("nan")
    assert not s06._score_diverge(0.9844, 0.984375)  # arredondamento do CSV
    assert s06._score_diverge(0.9844, 0.9500)
    assert not s06._score_diverge(nan, nan)  # par sem predição: sem score dos dois lados
    assert s06._score_diverge(nan, 0.5) and s06._score_diverge(0.5, nan)
