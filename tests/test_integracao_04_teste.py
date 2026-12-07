"""
test_integracao_04_teste.py — Camada 3: pontuar o teste só depois do congelamento (T10b).

Em `tmp_path`, com um universo sintético (textos inventados): nunca toca em `dados/` nem
`resultados/` reais. O teste só é aberto com um registro de congelamento válido; o limiar vem do
`limiares_pxp.csv` congelado (da validação); o rótulo do teste nunca entra no score.
"""

import hashlib
import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))
METODOS = ["tfidf", "bm25", "levenshtein", "jaccard"]
LIMIARES = {"tfidf": 0.6, "bm25": 2.0, "levenshtein": 0.7, "jaccard": 0.5}


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")
h = b.harness
c = b.construcao

CAMINHOS = {
    "config": "avaliacao.yaml",
    "limiares": "resultados/metricas/limiares_pxp.csv",
    "produtos": "processados/produtos_limpos.parquet",
    "teste": "processados/teste_pxp.parquet",
}


def _montar(raiz: Path, *, rotulos_invertidos: bool = False, congelar: bool = True):
    (raiz / "processados").mkdir(parents=True)
    (raiz / "resultados" / "metricas").mkdir(parents=True)
    linhas = []
    for f in range(8):
        linhas += [
            (f"ARROZ MARCA{f} TIPO UM", "A"),
            (f"ARROZ MARCA{f} TIPO UM PACOTE", "B"),
        ]
    produtos = pd.DataFrame(linhas, columns=["description", "source"])
    produtos.to_parquet(raiz / CAMINHOS["produtos"])
    universo = c.deduplicar_por_texto_e_loja(produtos)
    id_de = {(d, lj): i for i, d, lj in zip(universo.id_produto, universo.descricao, universo.loja)}
    desc = dict(zip(universo.id_produto, universo.descricao))
    pares = []
    for f in range(8):
        a = id_de[(f"ARROZ MARCA{f} TIPO UM", "A")]
        pares.append((a, id_de[(f"ARROZ MARCA{f} TIPO UM PACOTE", "B")], "match"))
        g = (f + 1) % 8
        pares.append((a, id_de[(f"ARROZ MARCA{g} TIPO UM PACOTE", "B")], "nao_match"))
    teste = pd.DataFrame(
        {
            "id_par": [f"t{i:02d}" for i in range(len(pares))],
            "id_a": [p[0] for p in pares],
            "id_b": [p[1] for p in pares],
            "rotulo": [p[2] for p in pares],
            "tipo_par": "produto_produto",
            "origem": "teste",
            "fonte_rotulo": "autor_primeira_passada",
            "estrato": "[0.50, 0.70)",
            "prob_inclusao": 0.01,
        }
    )
    if rotulos_invertidos:
        teste["rotulo"] = teste["rotulo"].map({"match": "nao_match", "nao_match": "match"})
    teste["descricao_a"] = teste["id_a"].map(desc)
    teste["descricao_b"] = teste["id_b"].map(desc)
    teste.to_parquet(raiz / CAMINHOS["teste"])
    (raiz / "processados" / "validacao_pxp.parquet").write_bytes(
        b"corrompido: a validacao nao e lida"
    )

    limiares = pd.DataFrame({"metodo": METODOS, "limiar_ponderado": [LIMIARES[m] for m in METODOS]})
    limiares.to_csv(raiz / CAMINHOS["limiares"], index=False)
    (raiz / CAMINHOS["config"]).write_text(
        f"seed: 7\nn_boot: 20\nnivel: 0.9\nmetodos: [{', '.join(METODOS)}]\n", encoding="utf-8"
    )
    registro = raiz / "congelamento.json"
    if congelar:
        h.registrar_congelamento(raiz, CAMINHOS, registro, congelado_em="2026-11-16")
    return teste, registro


def _rodar(raiz: Path, registro: Path):
    return b.executar_teste(
        raiz / "processados",
        raiz / "resultados" / "predicoes",
        raiz / "resultados" / "metricas",
        raiz / CAMINHOS["config"],
        registro,
        raiz,
    )


def _saidas(raiz: Path) -> list[Path]:
    return (
        sorted((raiz / "resultados" / "predicoes").glob("*.parquet"))
        if (raiz / "resultados" / "predicoes").exists()
        else []
    )


def test_congelado_grava_uma_predicao_por_metodo_no_contrato_do_harness(tmp_path):
    teste, registro = _montar(tmp_path)
    _rodar(tmp_path, registro)
    ids = teste["id_par"].tolist()
    for metodo in METODOS:
        caminho = h.caminho_predicoes(
            tmp_path / "resultados" / "predicoes", "produto_produto", "teste", metodo
        )
        lido = h.ler_predicoes(caminho, ids)
        assert (lido["conjunto"] == "teste").all() and (lido["metodo"] == metodo).all()
        assert (lido["limiar"] == LIMIARES[metodo]).all()
        assert (lido["predicao"] == (lido["score"] >= LIMIARES[metodo])).all()
        assert (lido["hash_config"] == h.hash_insumo(tmp_path / CAMINHOS["config"])).all()


def test_devolve_o_resumo_com_o_limiar_congelado_de_cada_metodo(tmp_path):
    teste, registro = _montar(tmp_path)
    resumo = _rodar(tmp_path, registro)
    assert list(resumo.columns) == ["metodo", "n_pares", "limiar"]
    assert resumo["metodo"].tolist() == METODOS
    assert (resumo["n_pares"] == len(teste)).all()
    assert resumo["limiar"].tolist() == [LIMIARES[m] for m in METODOS]


def test_o_score_e_o_do_pontuador_com_o_universo_como_corpus(tmp_path):
    teste, registro = _montar(tmp_path)
    _rodar(tmp_path, registro)
    corpus = c.deduplicar_por_texto_e_loja(pd.read_parquet(tmp_path / CAMINHOS["produtos"]))[
        "descricao"
    ].tolist()
    pares = teste[["descricao_a", "descricao_b"]]
    for metodo in METODOS:
        caminho = h.caminho_predicoes(
            tmp_path / "resultados" / "predicoes", "produto_produto", "teste", metodo
        )
        lido = pd.read_parquet(caminho).sort_values("id_par")
        esperado = b.pontuar_pares_lexico(metodo, pares, corpus)
        assert lido["score"].to_numpy() == pytest.approx(esperado)


def test_o_rotulo_do_teste_nao_influencia_o_score(tmp_path):
    _, registro_a = _montar(tmp_path / "a")
    _, registro_b = _montar(tmp_path / "b", rotulos_invertidos=True)
    _rodar(tmp_path / "a", registro_a)
    _rodar(tmp_path / "b", registro_b)
    for metodo in METODOS:
        nome = f"produto_produto_teste_{metodo}.parquet"
        pd.testing.assert_frame_equal(
            pd.read_parquet(tmp_path / "a" / "resultados" / "predicoes" / nome),
            pd.read_parquet(tmp_path / "b" / "resultados" / "predicoes" / nome),
        )


def test_sem_registro_de_congelamento_recusa_e_nao_grava(tmp_path):
    _, registro = _montar(tmp_path, congelar=False)
    with pytest.raises(h.CongelamentoViolado):
        _rodar(tmp_path, registro)
    assert _saidas(tmp_path) == []


def test_insumo_alterado_depois_do_congelamento_recusa_e_nao_grava(tmp_path):
    _, registro = _montar(tmp_path)
    limiares = tmp_path / CAMINHOS["limiares"]
    limiares.write_text(
        limiares.read_text(encoding="utf-8").replace("0.6", "0.65"), encoding="utf-8"
    )
    with pytest.raises(h.CongelamentoViolado, match="limiares"):
        _rodar(tmp_path, registro)
    assert _saidas(tmp_path) == []


@pytest.mark.parametrize("faltante", ["config", "limiares", "produtos", "teste"])
def test_insumo_usado_mas_fora_do_registro_recusa_nomeando_o_caminho(tmp_path, faltante):
    _, registro = _montar(tmp_path, congelar=False)
    parcial = {k: v for k, v in CAMINHOS.items() if k != faltante}
    h.registrar_congelamento(tmp_path, parcial, registro, congelado_em="2026-11-16")
    with pytest.raises(h.CongelamentoViolado, match=CAMINHOS[faltante].split("/")[-1]):
        _rodar(tmp_path, registro)
    assert _saidas(tmp_path) == []


def test_saida_existente_recusa_sem_alterar_nada(tmp_path):
    _, registro = _montar(tmp_path)
    pred = tmp_path / "resultados" / "predicoes"
    pred.mkdir(parents=True)
    existente = pred / "produto_produto_teste_bm25.parquet"
    existente.write_bytes(b"resultado anterior")
    antes = hashlib.sha256(existente.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        _rodar(tmp_path, registro)
    assert hashlib.sha256(existente.read_bytes()).hexdigest() == antes
    assert [p.name for p in pred.iterdir()] == [existente.name]


def test_metodo_da_config_sem_limiar_congelado_recusa_sem_gravar(tmp_path):
    _, registro = _montar(tmp_path, congelar=False)
    limiares = pd.read_csv(tmp_path / CAMINHOS["limiares"])
    limiares[limiares["metodo"] != "jaccard"].to_csv(tmp_path / CAMINHOS["limiares"], index=False)
    h.registrar_congelamento(tmp_path, CAMINHOS, registro, congelado_em="2026-11-16")
    with pytest.raises(ValueError, match="jaccard"):
        _rodar(tmp_path, registro)
    assert _saidas(tmp_path) == []


def test_teste_sem_a_coluna_de_descricao_recusa_sem_gravar(tmp_path):
    _, registro = _montar(tmp_path, congelar=False)
    teste = pd.read_parquet(tmp_path / CAMINHOS["teste"]).drop(columns="descricao_b")
    teste.to_parquet(tmp_path / CAMINHOS["teste"])
    h.registrar_congelamento(tmp_path, CAMINHOS, registro, congelado_em="2026-11-16")
    with pytest.raises(ValueError, match="descricao_b"):
        _rodar(tmp_path, registro)
    assert _saidas(tmp_path) == []


def test_e_deterministico_e_nao_le_a_validacao_nem_altera_os_insumos(tmp_path):
    _, registro_a = _montar(tmp_path / "a")
    _, registro_b = _montar(tmp_path / "b")
    antes = {p.name: p.read_bytes() for p in (tmp_path / "a" / "processados").iterdir()}
    _rodar(tmp_path / "a", registro_a)  # a validação está corrompida: se fosse lida, falharia
    _rodar(tmp_path / "b", registro_b)
    assert {p.name: p.read_bytes() for p in (tmp_path / "a" / "processados").iterdir()} == antes
    for metodo in METODOS:
        nome = f"produto_produto_teste_{metodo}.parquet"
        pd.testing.assert_frame_equal(
            pd.read_parquet(tmp_path / "a" / "resultados" / "predicoes" / nome),
            pd.read_parquet(tmp_path / "b" / "resultados" / "predicoes" / nome),
        )
