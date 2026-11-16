"""
test_integracao_04_tail.py — Camada 3: benchmark externo da TAIL no script 04 (T13).

Usa uma TAIL sintética de 12 pares (títulos inventados) em `tmp_path`: nunca lê a cópia real nem
escreve nela. Exploratório, só produto × produto, sem blocagem. O limiar é o da validação
(congelado), o golden tem de passar antes de qualquer número, e o IC é por cluster de títulos.
"""

import hashlib
import importlib.util
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))
METODOS = ["tfidf", "bm25", "levenshtein", "jaccard"]
LIMIARES = {"tfidf": 0.3, "bm25": 1.0, "levenshtein": 0.5, "jaccard": 0.3}
BOM = "﻿"
N = 12


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")
h = b.harness

# ── Pares sintéticos ────────────────────────────────────────────────────────────────────────────
# Linhas 0-3 positivas. 0 e 1 só diferem por sufixo (título B = título A + "azul"); 2 e 3 não.
# Linhas 10 e 11 compartilham o título A (um cluster de 2 linhas); as demais são clusters de 1.
TITULOS_A = [f"colar prata modelo {i} tamanho grande" for i in range(N)]
TITULOS_A[11] = TITULOS_A[10]
TITULOS_B = (
    [f"colar prata modelo {i} tamanho grande azul" for i in range(2)]
    + [f"colar prata m{i} tam grande" for i in range(2, 4)]
    + [f"pingente dourado peca {i} outro tipo" for i in range(4, N)]
)
Y = [1, 1, 1, 1] + [0] * 8


def _bits(posicoes: list[int]) -> list[str]:
    return ["1" if i in posicoes else "0" for i in range(N)]


EXTERNOS = {  # coluna do arquivo da TAIL -> posições previstas positivas
    "gemini_weighted": [0, 1, 4],
    "gpt_weighted": [0, 1, 2, 3],
    "deepseek_weighted": [4, 5, 6],
    "tfidf_palavra": [0],
    "tfidf_caractere": [0, 1, 2, 4, 5],
}
PUBLICADOS = {  # TP/FP/FN contados à mão a partir de Y e EXTERNOS
    "gemini_weighted": (2, 1, 2),
    "gpt_weighted": (4, 0, 0),
    "deepseek_weighted": (0, 3, 4),
    "tfidf_palavra": (1, 0, 3),
    "tfidf_caractere": (3, 2, 1),
}
SIM = {
    "sim_tfidf_palavra": [0.9, 0.5, 0.4, 0.3] + [0.1] * 8,
    "sim_tfidf_caractere": [0.95, 0.9, 0.8, 0.5, 0.7, 0.6] + [0.2] * 6,
}


def _csv(colunas: dict[str, list[str]]) -> str:
    return BOM + pd.DataFrame(colunas).to_csv(index=False)


def _arquivos_tail() -> dict[str, str]:
    base = {"title_a": TITULOS_A, "title_b": TITULOS_B}
    rotulos = [str(v) for v in Y]
    meta = {"candidate_label": ["m"] * N, "similarity_score": ["0.5"] * N}
    llm = lambda pos: _csv({**base, **meta, "label": rotulos, "weighted_pred": _bits(pos)})  # noqa: E731
    return {
        "pairs_to_label.csv": _csv({**base, **meta, "label": rotulos}),
        "pairs_normalized.csv": llm(EXTERNOS["gemini_weighted"]),
        "pairs_normalized_openai_gpt5.4mini.csv": llm(EXTERNOS["gpt_weighted"]),
        "pairs_normalized_deepseek.csv": llm(EXTERNOS["deepseek_weighted"]),
        "baseline_predictions.csv": _csv(
            {
                **base,
                "label": rotulos,
                "pred_tfidf_word": _bits(EXTERNOS["tfidf_palavra"]),
                "pred_tfidf_char": _bits(EXTERNOS["tfidf_caractere"]),
                "sim_tfidf_word": [str(x) for x in SIM["sim_tfidf_palavra"]],
                "sim_tfidf_char": [str(x) for x in SIM["sim_tfidf_caractere"]],
            }
        ),
    }


CAMINHOS = {
    "config": "avaliacao.yaml",
    "limiares": "resultados/metricas/limiares_pxp.csv",
    "manifest": "tail/MANIFEST.sha256",
    "benchmark": "tail/pairs_to_label.csv",
}


def _montar(raiz: Path, *, congelar: bool = True):
    (raiz / "tail").mkdir(parents=True)
    (raiz / "resultados" / "metricas").mkdir(parents=True)
    arquivos = _arquivos_tail()
    for nome, texto in arquivos.items():
        (raiz / "tail" / nome).write_bytes(texto.encode("utf-8"))
    (raiz / "tail" / "MANIFEST.sha256").write_text(
        "\n".join(
            f"{hashlib.sha256(t.encode('utf-8')).hexdigest()}  {n}" for n, t in arquivos.items()
        )
        + "\n",
        encoding="utf-8",
    )
    pd.DataFrame({"metodo": METODOS, "limiar_ponderado": [LIMIARES[m] for m in METODOS]}).to_csv(
        raiz / CAMINHOS["limiares"], index=False
    )
    (raiz / CAMINHOS["config"]).write_text(
        f"seed: 7\nn_boot: 40\nnivel: 0.9\nmetodos: [{', '.join(METODOS)}]\n", encoding="utf-8"
    )
    registro = raiz / "congelamento.json"
    if congelar:
        h.registrar_congelamento(raiz, CAMINHOS, registro, congelado_em="2026-11-16")
    return registro


def _rodar(raiz: Path, registro: Path, **kw):
    kw.setdefault("n_esperado", N)
    kw.setdefault("publicados", PUBLICADOS)
    return b.executar_tail(
        raiz / "tail",
        raiz / "resultados" / "predicoes",
        raiz / "resultados" / "metricas",
        raiz / CAMINHOS["config"],
        registro,
        raiz,
        **kw,
    )


def _nada_gravado(raiz: Path) -> bool:
    pred = raiz / "resultados" / "predicoes"
    met = raiz / "resultados" / "metricas"
    return not (pred.exists() and list(pred.glob("*tail*"))) and not list(met.glob("tail_*"))


def _linha(tabela, **chaves):
    achadas = tabela
    for coluna, valor in chaves.items():
        achadas = achadas[achadas[coluna] == valor]
    assert len(achadas) == 1, chaves
    return achadas.iloc[0]


# ── Funções puras: sufixo e cluster ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("a", "c", "esperado"),
    [
        ("colar prata modelo 1", "colar prata modelo 1 azul", True),  # um é prefixo do outro
        ("colar prata modelo 1 grande", "colar prata modelo 1 azul", True),  # 1 token final difere
        ("colar prata modelo 1 grande tam", "colar prata modelo 1 azul claro", False),  # 2 tokens
        ("colar prata", "pingente prata", False),  # sem prefixo comum
        ("colar", "colar azul", False),  # prefixo comum de 1 token (< 2)
        ("COLAR Prata Modelo", "colar prata modelo", True),  # caixa não conta
        ("colar prata", "colar prata", True),  # idênticos: só difere por nada
    ],
)
def test_pares_so_sufixo_da_definicao_pre_registrada(a, c, esperado):
    assert bool(b.pares_so_sufixo([a], [c])[0]) is esperado
    assert bool(b.pares_so_sufixo([c], [a])[0]) is esperado  # simétrico


def test_pares_so_sufixo_devolve_um_booleano_por_linha_e_valida_tamanhos():
    r = b.pares_so_sufixo(["a b c", "x y z"], ["a b c d", "w y z"])
    assert r.dtype == bool and r.tolist() == [True, False]
    with pytest.raises(ValueError):
        b.pares_so_sufixo(["a"], ["b", "c"])


def test_clusters_juntam_linhas_que_compartilham_titulo_direta_ou_transitivamente():
    a = ["t1", "t2", "t3", "t4", "t9"]
    c = ["t2", "t5", "t5", "t6", "t7"]
    # t1-t2, t2-t5, t3-t5 formam um cluster; t4-t6 outro; t9-t7 outro.
    cl = b.clusters_de_titulos(a, c)
    assert cl[0] == cl[1] == cl[2]
    assert len({cl[0], cl[3], cl[4]}) == 3
    assert cl.tolist() == [0, 0, 0, 1, 2]  # ids por ordem de primeira aparição


def test_clusters_sao_uma_particao_das_linhas_e_ignoram_espacos_nas_pontas():
    cl = b.clusters_de_titulos(["a ", " b"], [" b", "c"])
    assert cl.tolist() == [0, 0]
    assert b.clusters_de_titulos(["x"], ["y"]).tolist() == [0]


# ── executar_tail ────────────────────────────────────────────────────────────────────────────────


def test_grava_predicoes_dos_metodos_do_tcc_e_as_duas_tabelas(tmp_path):
    registro = _montar(tmp_path)
    _rodar(tmp_path, registro)
    ids = [f"tail_{i:05d}" for i in range(N)]
    for metodo in METODOS:
        caminho = h.caminho_predicoes(
            tmp_path / "resultados" / "predicoes", "produto_produto", "tail_benchmark", metodo
        )
        lido = h.ler_predicoes(caminho, ids)
        assert (lido["conjunto"] == "tail_benchmark").all()
        assert (lido["limiar"] == LIMIARES[metodo]).all()
    met = tmp_path / "resultados" / "metricas"
    assert list(pd.read_csv(met / "tail_benchmark_metricas.csv").columns) == b.COLUNAS_TAIL_METRICAS
    assert list(pd.read_csv(met / "tail_benchmark_mcnemar.csv").columns) == b.COLUNAS_TAIL_MCNEMAR


def test_baselines_da_tail_reproduzem_tp_fp_fn_absolutos_a_mao(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["metricas"]
    for nome, (tp, fp, fn) in PUBLICADOS.items():
        linha = _linha(r, versao="completo", origem="tail", baseline=nome)
        assert (linha["tp"], linha["fp"], linha["fn"]) == (tp, fp, fn)
        assert linha["tn"] == N - 4 - fp and linha["n_positivos"] == 4 and linha["n_pares"] == N
        assert math.isnan(linha["limiar"])  # "como publicado": o limiar é o da TAIL
    g = _linha(r, versao="completo", origem="tail", baseline="gemini_weighted")
    assert (g["precisao"], g["recall"], g["f1"]) == pytest.approx((2 / 3, 0.5, 4 / 7))


def test_metodos_do_tcc_usam_o_limiar_da_validacao_e_batem_com_as_predicoes_gravadas(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["metricas"]
    for metodo in METODOS:
        linha = _linha(r, versao="completo", origem="tcc", baseline=metodo)
        assert linha["limiar"] == LIMIARES[metodo]
        caminho = h.caminho_predicoes(
            tmp_path / "resultados" / "predicoes", "produto_produto", "tail_benchmark", metodo
        )
        lido = pd.read_parquet(caminho).sort_values("id_par")
        c = h.contar_confusao(np.array(Y, dtype=bool), lido["predicao"].to_numpy(dtype=bool))
        assert (linha["tp"], linha["fp"], linha["fn"], linha["tn"]) == (c.tp, c.fp, c.fn, c.tn)


def test_score_do_tcc_usa_os_titulos_do_benchmark_como_corpus(tmp_path):
    _rodar(tmp_path, _montar(tmp_path))
    pares = pd.DataFrame({"descricao_a": TITULOS_A, "descricao_b": TITULOS_B})
    corpus = list(dict.fromkeys([*TITULOS_A, *TITULOS_B]))
    caminho = h.caminho_predicoes(
        tmp_path / "resultados" / "predicoes", "produto_produto", "tail_benchmark", "tfidf"
    )
    lido = pd.read_parquet(caminho).sort_values("id_par")
    assert lido["score"].to_numpy() == pytest.approx(b.pontuar_tfidf(pares, corpus))


def test_pr_auc_so_existe_onde_ha_score(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["metricas"]
    for metodo in METODOS:
        assert not math.isnan(_linha(r, versao="completo", origem="tcc", baseline=metodo)["pr_auc"])
    for nome in ("tfidf_palavra", "tfidf_caractere"):
        assert not math.isnan(_linha(r, versao="completo", origem="tail", baseline=nome)["pr_auc"])
    for nome in ("gemini_weighted", "gpt_weighted", "deepseek_weighted"):
        assert math.isnan(_linha(r, versao="completo", origem="tail", baseline=nome)["pr_auc"])


def test_sensibilidade_sem_pares_de_sufixo_tira_as_linhas_marcadas(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))["metricas"]
    linha = _linha(r, versao="sem_pares_de_sufixo", origem="tail", baseline="gpt_weighted")
    # as linhas 0 e 1 (positivas, só sufixo) saem: restam 10 pares e 2 positivos.
    assert (linha["n_pares"], linha["n_positivos"]) == (10, 2)
    assert (linha["tp"], linha["fp"], linha["fn"]) == (2, 0, 0)


def test_ics_por_cluster_sao_ordenados_e_deterministicos(tmp_path):
    a = _rodar(tmp_path / "a", _montar(tmp_path / "a"))["metricas"]
    c = _rodar(tmp_path / "c", _montar(tmp_path / "c"))["metricas"]
    pd.testing.assert_frame_equal(a, c)
    for metrica in ("precisao", "recall", "f1", "pr_auc"):
        ok = a[a[f"{metrica}_ic_baixo"].notna()]
        assert (ok[f"{metrica}_ic_baixo"] <= ok[f"{metrica}_ic_alto"]).all()


def test_mcnemar_pareado_de_cada_metodo_do_tcc_contra_cada_baseline_da_tail(tmp_path):
    r = _rodar(tmp_path, _montar(tmp_path))
    mc = r["mcnemar"]
    assert len(mc) == 2 * len(METODOS) * len(PUBLICADOS)
    linha = _linha(mc, versao="completo", baseline_tcc="tfidf", baseline_tail="gpt_weighted")
    caminho = h.caminho_predicoes(
        tmp_path / "resultados" / "predicoes", "produto_produto", "tail_benchmark", "tfidf"
    )
    nosso = pd.read_parquet(caminho).sort_values("id_par")["predicao"].to_numpy(dtype=bool)
    gpt = np.array([i in EXTERNOS["gpt_weighted"] for i in range(N)])
    esperado = h.mcnemar_exato(np.array(Y, dtype=bool), nosso, gpt)
    assert (linha["b"], linha["c"]) == (esperado.b, esperado.c)
    assert linha["pvalor"] == pytest.approx(esperado.pvalor)
    f1_nosso = h.f1(h.contar_confusao(np.array(Y, dtype=bool), nosso))
    f1_gpt = h.f1(h.contar_confusao(np.array(Y, dtype=bool), gpt))
    assert linha["delta_f1"] == pytest.approx(f1_nosso - f1_gpt)
    assert linha["delta_f1_ic_baixo"] <= linha["delta_f1_ic_alto"]


def test_golden_divergente_recusa_antes_de_qualquer_calculo(tmp_path):
    registro = _montar(tmp_path)
    errado = {**PUBLICADOS, "gpt_weighted": (3, 0, 1)}
    with pytest.raises(ValueError, match="golden"):
        _rodar(tmp_path, registro, publicados=errado)
    assert _nada_gravado(tmp_path)


def test_sem_registro_de_congelamento_recusa(tmp_path):
    registro = _montar(tmp_path, congelar=False)
    with pytest.raises(h.CongelamentoViolado):
        _rodar(tmp_path, registro)
    assert _nada_gravado(tmp_path)


@pytest.mark.parametrize("faltante", list(CAMINHOS))
def test_insumo_usado_mas_fora_do_registro_recusa(tmp_path, faltante):
    registro = _montar(tmp_path, congelar=False)
    parcial = {k: v for k, v in CAMINHOS.items() if k != faltante}
    h.registrar_congelamento(tmp_path, parcial, registro, congelado_em="2026-11-16")
    with pytest.raises(h.CongelamentoViolado, match=CAMINHOS[faltante].split("/")[-1]):
        _rodar(tmp_path, registro)
    assert _nada_gravado(tmp_path)


def test_arquivo_da_tail_alterado_depois_do_congelamento_recusa(tmp_path):
    registro = _montar(tmp_path)
    alvo = tmp_path / "tail" / "pairs_to_label.csv"
    alvo.write_bytes(alvo.read_bytes() + b"\n")
    with pytest.raises(h.CongelamentoViolado, match="benchmark"):
        _rodar(tmp_path, registro)
    assert _nada_gravado(tmp_path)


def test_saida_existente_recusa_sem_alterar_nada(tmp_path):
    registro = _montar(tmp_path)
    existente = tmp_path / "resultados" / "metricas" / "tail_benchmark_mcnemar.csv"
    existente.write_text("resultado anterior", encoding="utf-8")
    with pytest.raises(FileExistsError):
        _rodar(tmp_path, registro)
    assert existente.read_text(encoding="utf-8") == "resultado anterior"
    assert not (tmp_path / "resultados" / "metricas" / "tail_benchmark_metricas.csv").exists()


def test_metodo_sem_limiar_congelado_recusa(tmp_path):
    registro = _montar(tmp_path, congelar=False)
    limiares = pd.read_csv(tmp_path / CAMINHOS["limiares"])
    limiares[limiares["metodo"] != "bm25"].to_csv(tmp_path / CAMINHOS["limiares"], index=False)
    h.registrar_congelamento(tmp_path, CAMINHOS, registro, congelado_em="2026-11-16")
    with pytest.raises(ValueError, match="bm25"):
        _rodar(tmp_path, registro)
    assert _nada_gravado(tmp_path)


def test_numero_de_linhas_diferente_do_esperado_recusa(tmp_path):
    registro = _montar(tmp_path)
    with pytest.raises(ValueError, match="linhas"):
        _rodar(tmp_path, registro, n_esperado=1200)
    assert _nada_gravado(tmp_path)


def test_nao_altera_a_copia_da_tail(tmp_path):
    registro = _montar(tmp_path)
    antes = {p.name: p.read_bytes() for p in (tmp_path / "tail").iterdir()}
    _rodar(tmp_path, registro)
    assert {p.name: p.read_bytes() for p in (tmp_path / "tail").iterdir()} == antes
