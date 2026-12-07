"""
test_integracao_04_validacao.py — Camada 3: validação, limiar e ICs do script 04 (T10a).

Roda em `tmp_path` com um universo sintético de 30 produtos em 3 lojas (textos inventados): nunca
toca em `dados/` nem `resultados/` reais. A T10a só lê a validação e a blocagem congelada; um
`teste_pxp.parquet` corrompido na pasta prova que o teste não é aberto (o limiar nunca vem dele).
"""

import hashlib
import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))
METODOS = ["tfidf", "bm25", "levenshtein", "jaccard"]


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")
h = b.harness
c = b.construcao
CONFIG_BLOCAGEM = _ROOT / "configs" / "blocagem_pxp.yaml"


def _montar(tmp_path: Path, *, com_positivos: bool = True, metodos=METODOS, n_boot: int = 40):
    proc = tmp_path / "processados"
    proc.mkdir()
    linhas = []
    for f in range(10):
        linhas += [
            (f"ARROZ MARCA{f} TIPO UM", "A"),
            (f"ARROZ MARCA{f} TIPO UM PACOTE", "B"),
            (f"ARROZ MARCA{f} TIPO UM TRADICIONAL", "C"),
        ]
    produtos = pd.DataFrame(linhas, columns=["description", "source"])
    produtos.to_parquet(proc / "produtos_limpos.parquet")
    universo = c.deduplicar_por_texto_e_loja(produtos)
    id_de = {(d, lj): i for i, d, lj in zip(universo.id_produto, universo.descricao, universo.loja)}
    desc = dict(zip(universo.id_produto, universo.descricao))

    def par(a: str, c_: str, rotulo: str):
        lo, hi = sorted([a, c_])
        return (lo, hi, rotulo)

    pares = []
    for f in range(10):
        a = id_de[(f"ARROZ MARCA{f} TIPO UM", "A")]
        pares.append(
            par(
                a,
                id_de[(f"ARROZ MARCA{f} TIPO UM PACOTE", "B")],
                "match" if com_positivos else "nao_match",
            )
        )
        g = (f + 1) % 10
        pares.append(par(a, id_de[(f"ARROZ MARCA{g} TIPO UM PACOTE", "B")], "nao_match"))
    pares.append(
        par(
            id_de[("ARROZ MARCA0 TIPO UM", "A")],
            id_de[("ARROZ MARCA1 TIPO UM", "A")],
            "nao_match",
        )
    )  # mesma loja: fora
    validacao = pd.DataFrame(
        {
            "id_par": [f"v{i:02d}" for i in range(len(pares))],
            "id_a": [p[0] for p in pares],
            "id_b": [p[1] for p in pares],
            "rotulo": [p[2] for p in pares],
        }
    )
    for lado in ("a", "b"):
        validacao[f"descricao_{lado}"] = validacao[f"id_{lado}"].map(desc)
        validacao[f"und_val_{lado}"] = np.nan
        validacao[f"und_med_{lado}"] = None
    validacao["tipo_par"] = "produto_produto"
    validacao["origem"] = "amostra_cega"
    validacao.to_parquet(proc / "validacao_pxp.parquet")
    (proc / "teste_pxp.parquet").write_bytes(b"isto nao e um parquet: o teste nao pode ser lido")

    yaml = tmp_path / "avaliacao.yaml"
    yaml.write_text(
        f"seed: 7\nn_boot: {n_boot}\nnivel: 0.9\nmetodos: [{', '.join(metodos)}]\n",
        encoding="utf-8",
    )
    return proc, yaml, validacao


def _rodar(tmp_path: Path, proc: Path, yaml: Path, nome: str = "saida"):
    pred, met = tmp_path / nome / "predicoes", tmp_path / nome / "metricas"
    tabela = b.executar_validacao(proc, pred, met, yaml, CONFIG_BLOCAGEM)
    return tabela, pred, met


def test_grava_uma_predicao_por_metodo_mais_as_duas_tabelas(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    _, pred, met = _rodar(tmp_path, proc, yaml)
    esperados = {f"produto_produto_validacao_{m}.parquet" for m in METODOS}
    assert {p.name for p in pred.iterdir()} == esperados
    assert {p.name for p in met.iterdir()} == {"limiares_pxp.csv", "validacao_pxp_por_estrato.csv"}


def test_nao_le_o_teste_mesmo_com_um_arquivo_de_teste_na_pasta(tmp_path):
    proc, yaml, _ = _montar(tmp_path)  # o teste_pxp.parquet da pasta está corrompido de propósito
    _rodar(tmp_path, proc, yaml)  # se abrisse o teste, o pandas levantaria um erro


def test_tabela_de_limiares_tem_as_colunas_do_contrato_e_uma_linha_por_metodo(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    tabela, _, met = _rodar(tmp_path, proc, yaml)
    assert list(tabela.columns) == b.COLUNAS_LIMIARES
    assert tabela["metodo"].tolist() == METODOS
    lida = pd.read_csv(met / "limiares_pxp.csv")
    assert list(lida.columns) == b.COLUNAS_LIMIARES
    assert lida["metodo"].tolist() == METODOS


def test_contagens_da_blocagem_batem_com_o_fixture(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    tabela, _, _ = _rodar(tmp_path, proc, yaml)
    assert (tabela["n_pares"] == 20).all()  # 20 pares entre lojas dentro da blocagem
    assert (tabela["n_match"] == 10).all()
    assert (tabela["n_fora_da_blocagem"] == 1).all()  # o par da mesma loja
    assert (tabela["n_match_fora_da_blocagem"] == 0).all()


def test_predicoes_obedecem_ao_contrato_do_harness_e_o_limiar_e_um_score_observado(tmp_path):
    proc, yaml, validacao = _montar(tmp_path)
    tabela, pred, _ = _rodar(tmp_path, proc, yaml)
    hash_config = h.hash_insumo(yaml)
    for linha in tabela.itertuples():
        caminho = h.caminho_predicoes(pred, "produto_produto", "validacao", linha.metodo)
        ids = sorted(f"v{i:02d}" for i in range(20))  # os 20 pares dentro; v20 é o da mesma loja
        lido = h.ler_predicoes(caminho, ids)
        assert (lido["metodo"] == linha.metodo).all()
        assert (lido["hash_config"] == hash_config).all()
        assert lido["tem_predicao"].all()
        assert linha.limiar_ponderado in set(lido["score"])
        assert (lido["limiar"] == linha.limiar_ponderado).all()


def test_ics_sao_ordenados_e_a_sensibilidade_sem_pesos_esta_presente(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    tabela, _, _ = _rodar(tmp_path, proc, yaml)
    assert (tabela["limiar_ic_baixo"] <= tabela["limiar_ic_alto"]).all()
    assert (tabela["pr_auc_ic_baixo"] <= tabela["pr_auc_ic_alto"]).all()
    assert tabela["limiar_sem_pesos"].notna().all() and tabela["f1_sem_pesos"].notna().all()
    assert ((tabela["pr_auc_ponderada"] >= 0) & (tabela["pr_auc_ponderada"] <= 1)).all()


def test_tabela_por_estrato_traz_populacao_e_pesos(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    _, _, met = _rodar(tmp_path, proc, yaml)
    por_estrato = pd.read_csv(met / "validacao_pxp_por_estrato.csv")
    assert list(por_estrato.columns) == [
        "estrato", "populacao", "n_validacao", "n_match_validacao", "peso_por_par",
    ]  # fmt: skip
    assert por_estrato["n_validacao"].sum() == 20


def test_e_deterministico_entre_execucoes_independentes(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    _, pred1, met1 = _rodar(tmp_path, proc, yaml, "um")
    _, pred2, met2 = _rodar(tmp_path, proc, yaml, "dois")
    for nome in ("limiares_pxp.csv", "validacao_pxp_por_estrato.csv"):
        assert (met1 / nome).read_bytes() == (met2 / nome).read_bytes()
    for m in METODOS:
        n = f"produto_produto_validacao_{m}.parquet"
        pd.testing.assert_frame_equal(pd.read_parquet(pred1 / n), pd.read_parquet(pred2 / n))


def test_tudo_ou_nada_sem_match_dentro_da_blocagem_nao_grava_nada(tmp_path):
    proc, yaml, _ = _montar(tmp_path, com_positivos=False)
    with pytest.raises(ValueError):
        _rodar(tmp_path, proc, yaml)
    assert not (tmp_path / "saida").exists() or not any((tmp_path / "saida").rglob("*.*"))


def test_insumo_ausente_falha_sem_gravar(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    (proc / "validacao_pxp.parquet").unlink()
    with pytest.raises(FileNotFoundError):
        _rodar(tmp_path, proc, yaml)
    assert not (tmp_path / "saida").exists() or not any((tmp_path / "saida").rglob("*.*"))


def test_metodo_sem_pontuador_falha_alto_sem_gravar(tmp_path):
    proc, yaml, _ = _montar(tmp_path, metodos=["tfidf", "llama_zero_shot"])
    with pytest.raises(ValueError, match="llama_zero_shot"):
        _rodar(tmp_path, proc, yaml)
    assert not (tmp_path / "saida").exists() or not any((tmp_path / "saida").rglob("*.*"))


def test_tfidf_do_pontuador_divergente_do_score_da_blocagem_falha_alto(tmp_path, monkeypatch):
    proc, yaml, _ = _montar(tmp_path)
    monkeypatch.setattr(b, "pontuar_tfidf", lambda pares, corpus: np.zeros(len(pares)))
    with pytest.raises(ValueError, match="TF-IDF"):
        _rodar(tmp_path, proc, yaml)
    assert not (tmp_path / "saida").exists() or not any((tmp_path / "saida").rglob("*.*"))


def test_nao_altera_os_insumos(tmp_path):
    proc, yaml, _ = _montar(tmp_path)
    antes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in proc.iterdir()}
    _rodar(tmp_path, proc, yaml)
    depois = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in proc.iterdir()}
    assert depois == antes
