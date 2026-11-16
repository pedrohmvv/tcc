"""
test_integracao_harness_predicoes.py — Camada 3: gravação, leitura e config do harness (T6).

Tudo em `tmp_path`: nunca toca em `dados/` nem em `resultados/` reais. Gravação tudo ou nada: se a
validação falhar, nenhum arquivo é criado e o arquivo anterior fica intacto.
"""

import hashlib
import importlib.util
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


h = _load("harness_avaliacao.py")

IDS = ["a1", "a2", "a3", "a4"]
SCORES = [0.9, 0.5, 0.4, 0.1]


def _pred(ids=IDS, scores=SCORES, limiar=0.5) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_par": ids,
            "fatia": "produto_produto",
            "conjunto": "teste",
            "metodo": "tfidf",
            "score": scores,
            "tem_predicao": True,
            "limiar": limiar,
            "predicao": [s >= limiar for s in scores],
            "hash_config": "abc123",
        }
    )


def _sha(caminho) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_gravar_e_ler_devolvem_a_mesma_tabela_ordenada_por_id(tmp_path):
    caminho = tmp_path / "resultados" / "predicoes" / "p.parquet"  # a pasta ainda não existe
    h.gravar_predicoes(_pred().iloc[::-1], IDS, caminho)
    lido = h.ler_predicoes(caminho, IDS)
    pd.testing.assert_frame_equal(lido, _pred().reset_index(drop=True), check_dtype=False)
    assert lido["id_par"].tolist() == sorted(IDS)


def test_gravar_e_deterministico_para_a_mesma_tabela(tmp_path):
    h.gravar_predicoes(_pred(), IDS, tmp_path / "a.parquet")
    h.gravar_predicoes(_pred().iloc[::-1], IDS, tmp_path / "b.parquet")
    pd.testing.assert_frame_equal(
        pd.read_parquet(tmp_path / "a.parquet"), pd.read_parquet(tmp_path / "b.parquet")
    )


def test_gravar_invalida_nao_cria_arquivo(tmp_path):
    caminho = tmp_path / "p.parquet"
    ruim = _pred().drop(columns="score")
    with pytest.raises(ValueError):
        h.gravar_predicoes(ruim, IDS, caminho)
    assert list(tmp_path.iterdir()) == []


def test_gravar_invalida_deixa_o_arquivo_anterior_intacto(tmp_path):
    caminho = tmp_path / "p.parquet"
    h.gravar_predicoes(_pred(), IDS, caminho)
    antes = _sha(caminho)
    with pytest.raises(ValueError):
        h.gravar_predicoes(_pred().iloc[:2], IDS, caminho)  # faltam ids
    assert _sha(caminho) == antes
    assert [p.name for p in tmp_path.iterdir()] == ["p.parquet"]  # sem temporário esquecido


def test_gravar_valida_substitui_o_arquivo_sem_deixar_temporario(tmp_path):
    caminho = tmp_path / "p.parquet"
    h.gravar_predicoes(_pred(), IDS, caminho)
    h.gravar_predicoes(_pred(limiar=0.3), IDS, caminho)
    assert h.ler_predicoes(caminho, IDS)["limiar"].unique().tolist() == [0.3]
    assert [p.name for p in tmp_path.iterdir()] == ["p.parquet"]


def test_ler_revalida_contra_o_conjunto_esperado(tmp_path):
    caminho = tmp_path / "p.parquet"
    h.gravar_predicoes(_pred(), IDS, caminho)
    with pytest.raises(ValueError):
        h.ler_predicoes(caminho, IDS[:3])


def test_ler_arquivo_adulterado_falha_alto(tmp_path):
    caminho = tmp_path / "p.parquet"
    h.gravar_predicoes(_pred(), IDS, caminho)
    df = pd.read_parquet(caminho)
    df["rotulo"] = True  # alguém colou o rótulo no arquivo de predições
    df.to_parquet(caminho)
    with pytest.raises(ValueError, match="rotulo"):
        h.ler_predicoes(caminho, IDS)


# ── config ───────────────────────────────────────────────────────────────────────────────────────

CONFIG_OK = """seed: 42
n_boot: 10000
nivel: 0.95
metodos: [tfidf, bm25, levenshtein, jaccard]
"""


def _yaml(tmp_path, texto):
    caminho = tmp_path / "avaliacao.yaml"
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def test_config_valida_e_lida(tmp_path):
    cfg = h.carregar_config_avaliacao(_yaml(tmp_path, CONFIG_OK))
    assert cfg == {
        "seed": 42,
        "n_boot": 10000,
        "nivel": 0.95,
        "metodos": ["tfidf", "bm25", "levenshtein", "jaccard"],
    }


@pytest.mark.parametrize("chave", ["seed", "n_boot", "nivel", "metodos"])
def test_config_sem_chave_obrigatoria_falha_nomeando_chave_e_caminho(tmp_path, chave):
    texto = "\n".join(x for x in CONFIG_OK.splitlines() if not x.startswith(chave + ":"))
    caminho = _yaml(tmp_path, texto)
    with pytest.raises(ValueError, match=chave) as erro:
        h.carregar_config_avaliacao(caminho)
    assert str(caminho) in str(erro.value)


def test_config_com_chave_desconhecida_falha_alto(tmp_path):
    with pytest.raises(ValueError, match="limiar_regra"):
        h.carregar_config_avaliacao(_yaml(tmp_path, CONFIG_OK + "limiar_regra: f1\n"))


@pytest.mark.parametrize(
    "troca",
    [
        ("seed: 42", "seed: 4.2"),
        ("seed: 42", "seed: true"),
        ("seed: 42", "seed: abc"),
        ("n_boot: 10000", "n_boot: 0"),
        ("n_boot: 10000", "n_boot: -1"),
        ("nivel: 0.95", "nivel: 1"),
        ("nivel: 0.95", "nivel: 0"),
        ("metodos: [tfidf, bm25, levenshtein, jaccard]", "metodos: []"),
        ("metodos: [tfidf, bm25, levenshtein, jaccard]", "metodos: [tfidf, tfidf]"),
        ("metodos: [tfidf, bm25, levenshtein, jaccard]", "metodos: [tfidf, xgboost]"),
        ("metodos: [tfidf, bm25, levenshtein, jaccard]", "metodos: tfidf"),
    ],
)
def test_config_com_valor_invalido_falha_alto(tmp_path, troca):
    with pytest.raises(ValueError):
        h.carregar_config_avaliacao(_yaml(tmp_path, CONFIG_OK.replace(*troca)))


def test_config_inexistente_ou_vazia_falha_alto(tmp_path):
    with pytest.raises(ValueError):
        h.carregar_config_avaliacao(tmp_path / "nao_existe.yaml")
    with pytest.raises(ValueError):
        h.carregar_config_avaliacao(_yaml(tmp_path, ""))


def test_config_real_do_repositorio_carrega_com_os_valores_confirmados_pelo_autor():
    cfg = h.carregar_config_avaliacao(Path(_ROOT) / "configs" / "avaliacao.yaml")
    assert cfg == {
        "seed": 42,
        "n_boot": 10000,
        "nivel": 0.95,
        "metodos": ["tfidf", "bm25", "levenshtein", "jaccard"],
    }
