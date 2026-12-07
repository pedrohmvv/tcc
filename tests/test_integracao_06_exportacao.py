"""
test_integracao_06_exportacao.py — Camada 3: o script 06 ponta a ponta, com dados falsos.

Árvore sintética em `tmp_path` (configs, teste de 36 pares em 6 estratos, predições no contrato do
harness, registros de congelamento criados por `harness.registrar_congelamento`). Nada aqui lê os
dados reais do projeto.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))


def _load(filename: str):
    spec = importlib.util.spec_from_file_location(filename, _ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s06 = _load("06_avaliacao_exportacao.py")
h = s06.harness

ESTRATOS = [
    "[0.00, 0.50)", "[0.50, 0.70)", "[0.70, 0.90)", "[0.90, 1.00]", "digito_divergente",
    "texto_identico",
]  # fmt: skip
N_POR_ESTRATO = 6
LEXICAIS = ["tfidf", "bm25"]
CONFIG_AVALIACAO = "seed: 42\nn_boot: 40\nnivel: 0.95\nmetodos: [tfidf, bm25]\n"
CONFIG_EXPORTACAO = """\
pipeline_progressivo:
  grade_gate: [0.5, 0.9]
  estratos_sempre_slm: [digito_divergente]
curvas:
  task_id: null
ablacao:
  variantes: [sem_tail]
"""
DESCRICOES = [
    ("ARROZ TIO JOAO 1KG", "ARROZ TIO JOAO 5KG"),
    ("FEIJAO C/ CALDO 500G", "FEIJAO CARIOCA 500G"),
    ("LEITE INTEGRAL 1L", "LEITE INTEGRAL 1L"),
    ("CERV SKOL LATA 350ML", "CERVEJA SKOL LATA 350ML"),
    ("DETERGENTE YPE 500ML", "DETERGENTE LIMPOL 500ML"),
    ("ACUCAR REFINADO 1KG", "ACUCAR REFINADO UNIAO 1KG"),
]


def _escrever(raiz: Path, relativo: str, texto: str) -> Path:
    caminho = raiz / relativo
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def _teste() -> pd.DataFrame:
    linhas = []
    for e, estrato in enumerate(ESTRATOS):
        for i in range(N_POR_ESTRATO):
            a, b = DESCRICOES[i]
            idx = e * N_POR_ESTRATO + i
            linhas.append(
                {
                    "id_par": f"p{idx:03d}",
                    "descricao_a": a,
                    "descricao_b": b,
                    "rotulo": "match" if (idx % 3 == 0) else "nao_match",
                    "fonte_rotulo": "autor_adjudicacao"
                    if idx % 7 == 0
                    else "autor_primeira_passada",
                    "estrato": estrato,
                    "prob_inclusao": 0.1,
                }
            )
    return pd.DataFrame(linhas)


def _resumo(teste: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for estrato in ESTRATOS:
        d = teste[teste["estrato"] == estrato]
        linhas.append(
            {
                "estrato": estrato,
                "n_sorteados": len(d) + 1,
                "n_incerto_excluido": 1,
                "n_final": len(d),
                "n_match": int((d["rotulo"] == "match").sum()),
                "n_nao_match": int((d["rotulo"] == "nao_match").sum()),
                "n_autor_adjudicacao": int((d["fonte_rotulo"] == "autor_adjudicacao").sum()),
            }
        )
    resumo = pd.DataFrame(linhas)
    # prob_inclusao = n_sorteados / N_h; escolhe N_h = 10 * n_sorteados
    return resumo


def _predicao(ids, metodo, score, limiar, hash_config, tem=None, conjunto="teste"):
    tem = np.ones(len(ids), dtype=bool) if tem is None else tem
    score = np.where(tem, score, np.nan)
    return pd.DataFrame(
        {
            "id_par": ids,
            "fatia": "produto_produto",
            "conjunto": conjunto,
            "metodo": metodo,
            "score": score,
            "tem_predicao": tem,
            "limiar": limiar,
            "predicao": tem & (np.nan_to_num(score, nan=-1.0) >= limiar),
            "hash_config": hash_config,
        }
    )


def _linha_limiar(metodo, limiar, hash_config=None):
    linha = {
        "metodo": metodo, "n_pares": 100, "n_match": 10, "n_fora_da_blocagem": 5,
        "n_match_fora_da_blocagem": 1, "limiar_ponderado": limiar,
        "f1_ponderado": 0.5 + limiar / 10,
        "precisao_ponderada": 0.6, "recall_ponderado": 0.5, "pr_auc_ponderada": 0.55,
        "limiar_ic_baixo": limiar - 0.1, "limiar_ic_alto": limiar + 0.1, "pr_auc_ic_baixo": 0.4,
        "pr_auc_ic_alto": 0.7, "limiar_sem_pesos": limiar, "f1_sem_pesos": 0.5,
    }  # fmt: skip
    if hash_config is not None:
        linha |= {"hash_config": hash_config, "n_sem_predicao": 2, "n_scores_distintos": 7,
                  "maior_empate": 3, "dataset_id": "d", "sha256_saida": "s"}  # fmt: skip
    return linha


def congelar_exportacao(raiz: Path) -> Path:
    """Registro das decisões do 06 (o script real é copiado para a árvore, que hasheia a cópia)."""
    (raiz / "scripts").mkdir(exist_ok=True)
    (raiz / "scripts/06_avaliacao_exportacao.py").write_bytes(
        (_ROOT / "scripts/06_avaliacao_exportacao.py").read_bytes()
    )
    destino = raiz / "configs/congelamento_exportacao.json"
    h.registrar_congelamento(
        raiz,
        {
            "script_06": "scripts/06_avaliacao_exportacao.py",
            "config_exportacao": "configs/exportacao_resultados.yaml",
            "config_avaliacao": "configs/avaliacao.yaml",
            "registro_avaliacao": "configs/congelamento_avaliacao.json",
        },
        destino,
        "2026-11-27",
    )
    return destino


def montar_arvore(
    raiz: Path,
    *,
    com_modelo: bool = False,
    so_registro_modelo: bool = False,
    exportacao_congelada: bool = True,
) -> dict:
    """Árvore mínima e coerente. Devolve o que os testes precisam para mexer nela."""
    _escrever(raiz, "configs/avaliacao.yaml", CONFIG_AVALIACAO)
    _escrever(raiz, "configs/exportacao_resultados.yaml", CONFIG_EXPORTACAO)
    teste = _teste()
    resumo = _resumo(teste)
    # N_h = n_sorteados / prob_inclusao: o harness reconstrói; basta prob constante por estrato
    (raiz / "dados/processados").mkdir(parents=True)
    teste.to_parquet(raiz / "dados/processados/teste_pxp.parquet", index=False)
    (raiz / "resultados/metricas").mkdir(parents=True)
    resumo.to_csv(raiz / "resultados/metricas/teste_pxp_resumo.csv", index=False)
    limiares = pd.DataFrame([_linha_limiar("tfidf", 0.5), _linha_limiar("bm25", 0.4)])
    limiares.to_csv(raiz / "resultados/metricas/limiares_pxp.csv", index=False)
    pd.DataFrame(
        {
            "estrato": ESTRATOS,
            "populacao": 60.0,
            "n_validacao": 5,
            "n_match_validacao": 1,
            "peso_por_par": 12.0,
        }  # fmt: skip
    ).to_csv(raiz / "resultados/metricas/validacao_pxp_por_estrato.csv", index=False)
    pd.DataFrame(
        [
            {
                "tipo_par": "produto_produto",
                "kappa_3_classes": 0.81,
                "kappa_binario": 0.9,
                "concordancia_3_classes": 0.9,
                "concordancia_binaria": 0.95,
                "n_pares": 150,
                "n_binario": 140,
                "intervalo_horas": 3.5,
                "intervalo_minimo_cumprido": False,
            }  # fmt: skip
        ]
    ).to_csv(raiz / "resultados/metricas/kappa_reteste_pxp.csv", index=False)

    ids = teste["id_par"].tolist()
    rng = np.random.default_rng(1)
    hash_av = h.hash_insumo(raiz / "configs/avaliacao.yaml")
    for metodo, limiar in (("tfidf", 0.5), ("bm25", 0.4)):
        score = np.round(rng.random(len(ids)), 2)
        h.gravar_predicoes(
            _predicao(ids, metodo, score, limiar, hash_av), ids,
            h.caminho_predicoes(raiz / "resultados/predicoes", "produto_produto", "teste", metodo),
        )  # fmt: skip
    insumos = {
        "config_avaliacao": "configs/avaliacao.yaml",
        "teste": "dados/processados/teste_pxp.parquet",
        "resumo_teste": "resultados/metricas/teste_pxp_resumo.csv",
        "limiares": "resultados/metricas/limiares_pxp.csv",
    }
    h.registrar_congelamento(
        raiz, insumos, raiz / "configs/congelamento_avaliacao.json", "2026-11-16"
    )

    if com_modelo or so_registro_modelo:
        adicionar_metodo(raiz, "cross_encoder_lora", 0.6, ids, com_predicoes=com_modelo)
    if com_modelo and exportacao_congelada:
        congelar_exportacao(raiz)
    return {"ids": ids, "teste": teste}


def gravar_classificacao_manual(
    raiz: Path, *, observacao: str = "obs & 5% de teste"
) -> pd.DataFrame:
    """Fixture da classificação manual do autor (apêndice C): um CSV por erro do LoRA no teste
    (FP com T1, FN com T3) e uma taxonomia com T2 sem nenhum par. Só dados sintéticos."""
    teste = pd.read_parquet(raiz / "dados/processados/teste_pxp.parquet").set_index("id_par")
    caminho = h.caminho_predicoes(
        raiz / "resultados/predicoes", "produto_produto", "teste", "cross_encoder_lora"
    )
    pred = pd.read_parquet(caminho).set_index("id_par")
    linhas = []
    for id_par in sorted(teste.index):
        previsto, real = bool(pred.loc[id_par, "predicao"]), teste.loc[id_par, "rotulo"] == "match"
        if previsto == real:
            continue
        linhas.append(
            {
                "n": len(linhas) + 1, "id_par": id_par, "tipo": "FP" if previsto else "FN",
                "descricao_a": teste.loc[id_par, "descricao_a"],
                "descricao_b": teste.loc[id_par, "descricao_b"],
                "score": round(float(pred.loc[id_par, "score"]), 4),
                "categoria_autor": "T1" if previsto else "T3",
                "observacao_autor": observacao if len(linhas) % 2 == 0 else "",
            }
        )  # fmt: skip
    anotacoes = pd.DataFrame(linhas)
    anotacoes.to_csv(raiz / "dados/processados/anotacoes_erros_lora_pxp.csv", sep=";", index=False)
    pd.DataFrame(
        {"codigo": ["T1", "T2", "T3"], "nome": ["Variante", "Marca_ou_linha", "Atributo ausente"]}
    ).to_csv(raiz / "dados/processados/taxonomia_erros_lora_pxp.csv", sep=";", index=False)
    return anotacoes


def adicionar_metodo(raiz, metodo, limiar, ids, *, com_predicoes=True, variante=None):
    rng = np.random.default_rng(7)
    hash_modelo = "h" + "0" * 15 + (variante or "")
    pasta_limiar = "resultados/treino" + (f"/ablacao_{variante}" if variante else "")
    (raiz / pasta_limiar).mkdir(parents=True, exist_ok=True)
    limiar_csv = f"{pasta_limiar}/limiar_pxp_{metodo}.csv"
    pd.DataFrame([_linha_limiar(metodo, limiar, hash_modelo)]).to_csv(
        raiz / limiar_csv, index=False
    )
    sufixo = f"_{variante}" if variante else ""
    h.registrar_congelamento(
        raiz,
        {"registro_avaliacao": "configs/congelamento_avaliacao.json", "limiar": limiar_csv},
        raiz / f"configs/congelamento_avaliacao_pxp_{metodo}{sufixo}.json",
        "2026-11-26",
    )
    if com_predicoes:
        tem = np.ones(len(ids), dtype=bool)
        tem[[3, 17]] = False
        score = np.round(rng.random(len(ids)), 1)  # saturado, com empates
        pasta = raiz / "resultados/predicoes" / (f"ablacao_{variante}" if variante else "")
        h.gravar_predicoes(
            _predicao(ids, metodo, score, limiar, hash_modelo, tem), ids,
            h.caminho_predicoes(pasta, "produto_produto", "teste", metodo),
        )  # fmt: skip
    if com_predicoes and metodo == "cross_encoder_lora" and variante is None:
        gravar_classificacao_manual(raiz)


def _snapshot(raiz: Path) -> dict[str, bytes]:
    return {
        p.relative_to(raiz).as_posix(): p.read_bytes()
        for p in sorted(raiz.rglob("*"))
        if p.is_file()
    }


def _saidas(raiz: Path) -> dict[str, bytes]:
    return {
        k: v
        for k, v in _snapshot(raiz).items()
        if k.startswith(("latex/", "resultados/relatorios/"))
        or k.startswith("resultados/metricas/avaliacao_")
    }  # noqa: E501


# ── ponta a ponta ───────────────────────────────────────────────────────────────────────────────


def test_ponta_a_ponta_so_baselines_gera_fase_1_e_declara_o_que_falta(tmp_path):
    montar_arvore(tmp_path)
    s06.executar(tmp_path)
    tabelas = {p.stem for p in (tmp_path / "latex/tcc_artigo/tabelas").glob("*.tex")}
    for nome in (
        "tab_composicao_teste_pxp", "tab_kappa_reteste_pxp", "tab_resultados_teste_pxp",
        "tab_teste_por_estrato_pxp", "tab_sensibilidade_teste_pxp", "tab_mcnemar_pxp",
        "tab_mcnemar_por_estrato_pxp", "tab_limiares_validacao_pxp",
        "tab_validacao_por_estrato_pxp",
        "tab_pipeline_progressivo_pxp",
    ):  # fmt: skip
        assert nome in tabelas, nome
    figuras = {p.name for p in (tmp_path / "latex/tcc_artigo/figuras").iterdir()}
    assert {"fig_f1_ic_pxp.png", "fig_f1_ic_pxp.tex", "fig_delta_f1_pxp.tex"} <= figuras
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert relatorio["metodos_avaliados"] == ["tfidf", "bm25"]
    assert relatorio["referencia_mcnemar"] in LEXICAIS
    for ausente in (
        "tab_tail_metricas", "tab_execucao_treino_pxp", "tab_ablacao_pxp",
        "tab_taxonomia_erros_pxp", "tab_exemplos_erros_pxp",
    ):  # fmt: skip
        assert ausente in relatorio["secoes_ausentes"]
    assert "ausente" in relatorio["fatia_produto_dicionario"]
    # nada vazio no PDF: sem tabela de p×d nem de ablação, nada gravado para elas
    assert not any("pxd" in n for n in tabelas) and "tab_ablacao_pxp" not in tabelas


def test_saida_e_identica_byte_a_byte_em_duas_execucoes(tmp_path):
    montar_arvore(tmp_path)
    s06.executar(tmp_path)
    primeira = _saidas(tmp_path)
    s06.executar(tmp_path)
    assert _saidas(tmp_path) == primeira
    assert len(primeira) > 20


def test_execucao_nao_altera_nenhuma_entrada_nem_grava_fora_da_allowlist(tmp_path):
    montar_arvore(tmp_path)
    antes = _snapshot(tmp_path)
    s06.executar(tmp_path)
    depois = _snapshot(tmp_path)
    novos = set(depois) - set(antes)
    assert {k: depois[k] for k in antes} == antes  # nenhum insumo mudou
    for caminho in novos:
        nome = Path(caminho).stem
        assert (
            caminho == "resultados/relatorios/exportacao_06.json"
            or nome in s06.TABELAS
            or nome in s06.FIGURAS
            or nome in s06.CSVS
        ), caminho


def test_com_modelo_entra_nas_tabelas_e_vira_a_referencia(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    s06.executar(tmp_path)
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert relatorio["metodos_avaliados"][0] == "cross_encoder_lora"
    assert relatorio["referencia_mcnemar"] == "cross_encoder_lora"
    resultados = (tmp_path / "latex/tcc_artigo/tabelas/tab_resultados_teste_pxp.tex").read_text()
    assert "Cross-Encoder (LoRA)" in resultados and "Sem pred." in resultados
    comparacoes = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_mcnemar.csv")
    assert set(comparacoes["comparado"]) == {"tfidf", "bm25"}
    assert set(comparacoes["referencia"]) == {"cross_encoder_lora"}
    pipeline = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_pipeline.csv")
    assert pipeline["slm"].eq("cross_encoder_lora").all() and pipeline["delta_f1"].notna().all()
    ponderado = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_ponderado.csv")
    ce = ponderado[
        (ponderado["metodo"] == "cross_encoder_lora")
        & (ponderado["versao"] == "com_adjudicacao")
        & (ponderado["escopo"] == "todos_os_estratos")
    ]
    assert ce["n_sem_predicao"].iloc[0] == 2


def test_metodo_com_registro_e_sem_predicao_do_teste_e_pulado_com_aviso(tmp_path):
    montar_arvore(tmp_path, so_registro_modelo=True)
    s06.executar(tmp_path)
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert relatorio["metodos_avaliados"] == ["tfidf", "bm25"]
    assert "cross_encoder_lora" in relatorio["metodos_ignorados"]
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_resultados_teste_pxp.tex").read_text()
    assert "Cross-Encoder" not in tex  # nunca inventado


def test_ids_que_nao_batem_falha_alto_e_nada_e_gravado(tmp_path):
    info = montar_arvore(tmp_path)
    caminho = h.caminho_predicoes(
        tmp_path / "resultados/predicoes", "produto_produto", "teste", "bm25"
    )
    tabela = pd.read_parquet(caminho)
    tabela.iloc[0, tabela.columns.get_loc("id_par")] = "intruso"
    tabela.to_parquet(caminho, index=False)
    with pytest.raises(ValueError, match="ids diferentes"):
        s06.executar(tmp_path)
    assert not (tmp_path / "latex").exists() and not (tmp_path / "resultados/relatorios").exists()
    assert info["ids"]


def test_insumo_congelado_alterado_recusa_e_preserva_o_tex_anterior(tmp_path):
    montar_arvore(tmp_path)
    s06.executar(tmp_path)
    antes = _saidas(tmp_path)
    limiares = tmp_path / "resultados/metricas/limiares_pxp.csv"
    limiares.write_text(limiares.read_text() + "\n")
    with pytest.raises(h.CongelamentoViolado, match="limiares"):
        s06.executar(tmp_path)
    assert _saidas(tmp_path) == antes


def test_registro_da_avaliacao_ausente_recusa(tmp_path):
    montar_arvore(tmp_path)
    (tmp_path / "configs/congelamento_avaliacao.json").unlink()
    with pytest.raises(h.CongelamentoViolado, match="não congelado"):
        s06.executar(tmp_path)


def test_registro_do_metodo_violado_recusa(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    limiar = tmp_path / "resultados/treino/limiar_pxp_cross_encoder_lora.csv"
    limiar.write_text(limiar.read_text() + "\n")
    with pytest.raises(h.CongelamentoViolado, match="limiar_pxp_cross_encoder_lora"):
        s06.executar(tmp_path)


def test_hash_config_ou_limiar_diferentes_do_congelado_recusam(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    caminho = h.caminho_predicoes(
        tmp_path / "resultados/predicoes", "produto_produto", "teste", "cross_encoder_lora"
    )
    tabela = pd.read_parquet(caminho)
    ids = tabela["id_par"].tolist()
    errada = tabela.assign(hash_config="outro-hash")
    h.gravar_predicoes(errada, ids, caminho)
    with pytest.raises(ValueError, match="hash_config difere"):
        s06.executar(tmp_path)
    tabela = tabela.assign(
        limiar=0.7, predicao=lambda d: d["tem_predicao"] & (d["score"].fillna(-1) >= 0.7)
    )
    h.gravar_predicoes(tabela, ids, caminho)
    with pytest.raises(ValueError, match="limiar difere"):
        s06.executar(tmp_path)


def test_predicao_com_tem_predicao_falso_conta_como_nao_positivo(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    s06.executar(tmp_path)
    por_estrato = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_por_estrato.csv")
    ce = por_estrato[
        (por_estrato["metodo"] == "cross_encoder_lora")
        & (por_estrato["versao"] == "com_adjudicacao")
    ]
    assert ce["n"].sum() == len(ESTRATOS) * N_POR_ESTRATO  # os dois pares sem predição estão lá
    assert (ce["tp"] + ce["fp"] + ce["fn"] + ce["tn"] == ce["n"]).all()


def test_so_um_metodo_nao_gera_mcnemar_e_declara_a_ausencia(tmp_path):
    montar_arvore(tmp_path)
    (tmp_path / "configs/avaliacao.yaml").write_text(
        "seed: 42\nn_boot: 40\nnivel: 0.95\nmetodos: [tfidf]\n"
    )
    # o hash da config mudou: o registro precisa ser refeito para esta variação do cenário
    (tmp_path / "configs/congelamento_avaliacao.json").unlink()
    h.registrar_congelamento(
        tmp_path,
        {
            "config_avaliacao": "configs/avaliacao.yaml",
            "teste": "dados/processados/teste_pxp.parquet",
            "resumo_teste": "resultados/metricas/teste_pxp_resumo.csv",
            "limiares": "resultados/metricas/limiares_pxp.csv",
        },
        tmp_path / "configs/congelamento_avaliacao.json", "2026-11-16",
    )  # fmt: skip
    caminho = h.caminho_predicoes(
        tmp_path / "resultados/predicoes", "produto_produto", "teste", "tfidf"
    )
    tabela = pd.read_parquet(caminho).assign(
        hash_config=h.hash_insumo(tmp_path / "configs/avaliacao.yaml")
    )
    h.gravar_predicoes(tabela, tabela["id_par"].tolist(), caminho)
    s06.executar(tmp_path)
    assert not (tmp_path / "latex/tcc_artigo/tabelas/tab_mcnemar_pxp.tex").exists()
    assert not (tmp_path / "latex/tcc_artigo/figuras/fig_delta_f1_pxp.png").exists()


def test_ablacao_so_aparece_com_variante_registrada_e_predicoes(tmp_path):
    info = montar_arvore(tmp_path, com_modelo=True)
    adicionar_metodo(tmp_path, "cross_encoder_lora", 0.55, info["ids"], variante="sem_tail")
    s06.executar(tmp_path)
    ablacao = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_ablacao.csv")
    assert set(ablacao["variante"]) == {"sem_tail"} and len(ablacao) == 2
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_ablacao_pxp.tex").read_text()
    assert "sem os dados da TAIL" in tex


def test_ablacao_com_uma_variante_presente_e_outra_ausente(tmp_path, monkeypatch):
    """`variantes: [sem_sintetico, sem_tail]` com só a `sem_tail` rodada: a tabela sai só com ela e
    a ausente aparece em `ablacao_variantes_ausentes` (plano sem TAIL, item "a confirmar")."""
    monkeypatch.setattr(
        sys.modules[__name__], "CONFIG_EXPORTACAO",
        CONFIG_EXPORTACAO.replace("[sem_tail]", "[sem_sintetico, sem_tail]"),
    )  # fmt: skip
    info = montar_arvore(tmp_path, com_modelo=True)
    adicionar_metodo(tmp_path, "cross_encoder_lora", 0.55, info["ids"], variante="sem_tail")
    s06.executar(tmp_path)
    ablacao = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_ablacao.csv")
    assert set(ablacao["variante"]) == {"sem_tail"}
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert list(relatorio["ablacao_variantes_ausentes"]) == ["sem_sintetico"]


def test_curvas_e_execucao_do_treino_viram_figura_e_tabela(tmp_path):
    montar_arvore(tmp_path)
    pasta = tmp_path / "resultados/treino"
    pasta.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "titulo": ["Loss"] * 5 + ["Optimizer"] * 2,
            "serie": ["train"] * 3 + ["val"] * 2 + ["learning_rate"] * 2,
            "passo": [1, 2, 3, 2, 3, 1, 2],
            "valor": [2.0, 1.0, 0.5, 1.2, 0.9, 2e-4, 1e-4],
        }
    ).to_csv(pasta / "curvas_pxp_ab12cd.csv", index=False)
    (pasta / "run_pxp_ab12cd.json").write_text(
        json.dumps(
            {
                "task_id_clearml": "ab12cd",
                "status": "completed",
                "versao_dharma_ai": "v0.5.10",
                "gpu_registrada": "NVIDIA H100 MIG 3g.40gb",
                "menor_loss_de_validacao": {"serie": "Loss/val", "passo": 3.0, "valor": 0.9},
                "hiperparametros": {"Args/learning_rate": 0.0002, "General/hf_token": "<omitido>"},
            }
        )
    )
    s06.executar(tmp_path)
    tex = (tmp_path / "latex/tcc_artigo/tabelas/tab_execucao_treino_pxp.tex").read_text()
    assert "v0.5.10" in tex and "H100" in tex and "0,9000" in tex and "learning\\_rate" in tex
    assert (tmp_path / "latex/tcc_artigo/figuras/fig_curvas_treino_pxp.png").read_bytes()[
        :4
    ] == b"\x89PNG"
    (pasta / "run_pxp_outro.json").write_text("{}")
    with pytest.raises(ValueError, match="curvas.task_id"):
        s06.executar(tmp_path)


def test_tabela_de_execucao_aceita_o_run_exportado_do_trainer_state():
    # formato do `05 exportar-run` desde 2026-12-01: task da Samsara, sem ClearML
    run = {
        "task_id": "T-samsara-1",
        "status": "DONE",
        "versao_dharma_ai": "0.5.10",
        "gpu_registrada": "h100-x1",
        "menor_loss_de_validacao": {"serie": "Loss/val", "passo": 400.0, "valor": 0.1234},
        "hiperparametros": {"learning_rate": 0.0002, "lora_r": 16},
    }
    tex = s06.tab_execucao(run, "Insumos: x")
    assert "T-samsara-1" in tex and "h100-x1" in tex and "0,1234" in tex
    assert "ClearML" not in tex and "trainer\\_state.json" in tex


def test_wrapper_da_figura_segue_o_padrao_do_02_com_png(tmp_path):
    montar_arvore(tmp_path)
    s06.executar(tmp_path)
    wrapper = (tmp_path / "latex/tcc_artigo/figuras/fig_f1_ic_pxp.tex").read_text()
    assert "\\includegraphics" in wrapper and "fig_f1_ic_pxp.png" in wrapper
    assert wrapper.startswith("% Gerado automaticamente por scripts/06_avaliacao_exportacao.py")
    assert not list((tmp_path / "latex").rglob("*.eps"))
    for tex in (tmp_path / "latex/tcc_artigo/tabelas").glob("*.tex"):
        texto = tex.read_text()
        assert "\\toprule" in texto and "\\fonte{" in texto and "Insumos:" in texto.splitlines()[1]


# ── congelamento das decisões do 06 ─────────────────────────────────────────────────────────────


def test_com_modelo_e_sem_registro_da_exportacao_recusa_antes_de_ler_a_predicao(tmp_path):
    montar_arvore(tmp_path, com_modelo=True, exportacao_congelada=False)
    with pytest.raises(h.CongelamentoViolado, match="congelamento_exportacao"):
        s06.executar(tmp_path)
    assert not (tmp_path / "latex").exists()


def test_com_modelo_e_registro_valido_marca_exportacao_congelada(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    s06.executar(tmp_path)
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert relatorio["exportacao_congelada"] is True


def test_so_baselines_sem_registro_da_exportacao_roda_e_declara_que_nao_esta_congelado(tmp_path):
    montar_arvore(tmp_path)
    s06.executar(tmp_path)
    relatorio = json.loads((tmp_path / "resultados/relatorios/exportacao_06.json").read_text())
    assert relatorio["exportacao_congelada"] is False


def test_registro_da_exportacao_existente_e_verificado_mesmo_so_com_baselines(tmp_path):
    montar_arvore(tmp_path)
    congelar_exportacao(tmp_path)
    s06.executar(tmp_path)  # confere
    yaml = tmp_path / "configs/exportacao_resultados.yaml"
    yaml.write_text(yaml.read_text().replace("[0.5, 0.9]", "[0.6, 0.9]"))
    with pytest.raises(h.CongelamentoViolado, match="exportacao_resultados"):
        s06.executar(tmp_path)


def test_alterar_o_script_06_depois_de_congelar_recusa(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    script = tmp_path / "scripts/06_avaliacao_exportacao.py"
    script.write_text(script.read_text() + "\n# mudou\n")
    with pytest.raises(h.CongelamentoViolado, match="06_avaliacao_exportacao"):
        s06.executar(tmp_path)


def test_registro_da_exportacao_que_nao_cobre_os_insumos_do_06_recusa(tmp_path):
    montar_arvore(tmp_path)
    h.registrar_congelamento(
        tmp_path,
        {"config_avaliacao": "configs/avaliacao.yaml"},
        tmp_path / "configs/congelamento_exportacao.json",
        "2026-11-27",
    )
    with pytest.raises(h.CongelamentoViolado, match="não cobre"):
        s06.executar(tmp_path)


def test_predicao_de_variante_de_ablacao_tambem_exige_o_registro_da_exportacao(tmp_path):
    info = montar_arvore(tmp_path, com_modelo=True)
    adicionar_metodo(tmp_path, "cross_encoder_lora", 0.55, info["ids"], variante="sem_tail")
    (tmp_path / "configs/congelamento_exportacao.json").unlink()
    with pytest.raises(h.CongelamentoViolado, match="congelamento_exportacao"):
        s06.executar(tmp_path)


# ── apêndice C: classificação manual dos erros do LoRA ─────────────────────────────────────────


def test_apendice_c_vem_da_classificacao_manual_e_nao_da_heuristica(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    anotacoes = pd.read_csv(
        tmp_path / "dados/processados/anotacoes_erros_lora_pxp.csv", sep=";", dtype=str
    )
    assert len(anotacoes) > 0
    s06.executar(tmp_path)
    pasta = tmp_path / "latex/tcc_artigo/tabelas"
    resumo = (pasta / "tab_taxonomia_erros_pxp.tex").read_text()
    n_fp, n_fn = (anotacoes["tipo"] == "FP").sum(), (anotacoes["tipo"] == "FN").sum()
    assert resumo.splitlines()[0].startswith("% Gerado automaticamente por scripts/06")
    assert "heurística" not in resumo and "outro (marca" not in resumo
    assert f"T1 & Variante & {n_fp} & 0 & {n_fp} \\\\" in resumo
    assert "T2 & Marca\\_ou\\_linha & 0 & 0 & 0 \\\\" in resumo  # categoria vazia aparece
    assert f"Total & {n_fp} & {n_fn} & {n_fp + n_fn} \\\\" in resumo
    pares = (pasta / "tab_exemplos_erros_pxp.tex").read_text()
    assert "\\begin{longtable}" in pares and "\\label{tab:exemplos-erros-pxp}" in pares
    assert "\\fonte{" in pares and "obs \\& 5\\% de teste" in pares
    assert pares.count("\\\\\n") >= len(anotacoes) + 3  # uma linha por erro, mais cabeçalhos
    for id_par in anotacoes["descricao_a"]:
        assert id_par.replace("_", "\\_") in pares


def test_apendice_c_sem_os_csvs_privados_para_com_erro_claro(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    (tmp_path / "dados/processados/anotacoes_erros_lora_pxp.csv").unlink()
    with pytest.raises(FileNotFoundError, match="insumos privados"):
        s06.executar(tmp_path)


def test_apendice_c_recusa_classificacao_que_nao_cobre_os_erros_do_lora(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    caminho = tmp_path / "dados/processados/anotacoes_erros_lora_pxp.csv"
    anotacoes = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    anotacoes.iloc[1:].to_csv(caminho, sep=";", index=False)
    with pytest.raises(ValueError, match="não cobre os erros"):
        s06.executar(tmp_path)


def test_apendice_c_recusa_categoria_fora_da_taxonomia_e_score_divergente(tmp_path):
    montar_arvore(tmp_path, com_modelo=True)
    caminho = tmp_path / "dados/processados/anotacoes_erros_lora_pxp.csv"
    original = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    ruim = original.copy()
    ruim.loc[0, "categoria_autor"] = "T9"
    ruim.to_csv(caminho, sep=";", index=False)
    with pytest.raises(ValueError, match="fora da taxonomia"):
        s06.executar(tmp_path)
    ruim = original.copy()
    ruim.loc[0, "score"] = "0.0001" if float(original.loc[0, "score"]) > 0.5 else "0.9999"
    ruim.to_csv(caminho, sep=";", index=False)
    with pytest.raises(ValueError, match="score"):
        s06.executar(tmp_path)


def test_apendice_c_nao_muda_nenhum_csv_de_metricas(tmp_path):
    # o CSV heurístico `avaliacao_pxp_erros` segue sendo gerado, igual ao de antes
    montar_arvore(tmp_path, com_modelo=True)
    s06.executar(tmp_path)
    erros = pd.read_csv(tmp_path / "resultados/metricas/avaliacao_pxp_erros.csv")
    assert list(erros.columns) == ["metodo", "categoria", "tipo", "n"]
    assert set(erros["categoria"]) == {"unidade", "abreviacao", "outro"}
