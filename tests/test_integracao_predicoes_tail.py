"""
test_integracao_predicoes_tail.py — Camada 3: leitor das predições salvas da TAIL (T8).

Usa uma cópia sintética mínima em `tmp_path` (títulos inventados, 4 pares): nunca lê a TAIL real
(coberta pelo golden local) e nunca escreve no diretório lido. O leitor confere cada arquivo contra
o MANIFEST.sha256 e alinha benchmark e predições linha a linha (ADR-0013 item 6).
"""

import hashlib
import importlib.util
import os

import pandas as pd
import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")

BOM = "﻿"
TITULOS_A = ["alfa um", "alfa dois", "beta um", "beta dois"]
TITULOS_B = ["alfa 1", "alfa 2", "beta 1", "gama dois"]
ROTULOS = ["1", " 0", "1", "0"]  # o rótulo com espaço é como o da cópia real (normalizar: strip)


def _csv(colunas: dict[str, list[str]]) -> str:
    return BOM + pd.DataFrame(colunas).to_csv(index=False)


def _arquivos(**sobrescritas: str) -> dict[str, str]:
    base = {"title_a": TITULOS_A, "title_b": TITULOS_B}
    llm = lambda preds: _csv(  # noqa: E731
        {
            **base,
            "candidate_label": ["m"] * 4,
            "similarity_score": ["0.5"] * 4,
            "label": ROTULOS,
            "weighted_pred": preds,
        }  # fmt: skip
    )
    arquivos = {
        "pairs_to_label.csv": _csv(
            {
                **base,
                "candidate_label": ["m"] * 4,
                "similarity_score": ["0.5"] * 4,
                "label": ROTULOS,
            }
        ),
        "pairs_normalized.csv": llm(["1", "0", "1", "0"]),
        "pairs_normalized_openai_gpt5.4mini.csv": llm(["1", "1", "0", "0"]),
        "pairs_normalized_deepseek.csv": llm(["0", "0", "1", "1"]),
        "baseline_predictions.csv": _csv(
            {
                **base,
                "label": ROTULOS,
                "pred_tfidf_word": ["1", "0", "0", "0"],
                "pred_tfidf_char": ["1", "1", "1", "0"],
                "sim_tfidf_word": ["0.9", "0.2", "0.4", "0.1"],
                "sim_tfidf_char": ["0.95", "0.8", "0.7", "0.3"],
            }  # fmt: skip
        ),
    }
    arquivos.update(sobrescritas)
    return arquivos


def _montar(tmp_path, arquivos: dict[str, str], manifest: dict[str, str] | None = None):
    diretorio = tmp_path / "tail"
    diretorio.mkdir()
    for nome, texto in arquivos.items():
        (diretorio / nome).write_bytes(texto.encode("utf-8"))
    soma = manifest or {
        nome: hashlib.sha256(texto.encode("utf-8")).hexdigest() for nome, texto in arquivos.items()
    }
    (diretorio / "MANIFEST.sha256").write_text(
        "\n".join(f"{h}  {nome}" for nome, h in soma.items()) + "\n", encoding="utf-8"
    )
    return diretorio


def _ler(diretorio, **kw):
    return b.ler_predicoes_tail(diretorio, n_esperado=kw.pop("n_esperado", 4), **kw)


def test_leitura_valida_devolve_as_colunas_do_contrato(tmp_path):
    df = _ler(_montar(tmp_path, _arquivos()))
    esperadas = [
        "title_a", "title_b", "y_true", *b.PREDICOES_TAIL, *b.SIMILARIDADES_TAIL,
    ]  # fmt: skip
    assert list(df.columns) == esperadas
    assert len(df) == 4


def test_rotulo_com_espaco_e_normalizado_com_strip_e_vira_booleano(tmp_path):
    df = _ler(_montar(tmp_path, _arquivos()))
    assert df["y_true"].tolist() == [True, False, True, False]
    assert df["y_true"].dtype == bool


def test_predicoes_viram_booleanos_e_ficam_na_ordem_do_benchmark(tmp_path):
    df = _ler(_montar(tmp_path, _arquivos()))
    assert df["gemini_weighted"].tolist() == [True, False, True, False]
    assert df["gpt_weighted"].tolist() == [True, True, False, False]
    assert df["deepseek_weighted"].tolist() == [False, False, True, True]
    assert df["tfidf_palavra"].tolist() == [True, False, False, False]
    assert df["tfidf_caractere"].tolist() == [True, True, True, False]
    assert all(df[c].dtype == bool for c in b.PREDICOES_TAIL)


def test_similaridades_da_tail_viram_float(tmp_path):
    df = _ler(_montar(tmp_path, _arquivos()))
    assert df["sim_tfidf_palavra"].tolist() == pytest.approx([0.9, 0.2, 0.4, 0.1])
    assert df["sim_tfidf_caractere"].dtype == float


def test_arquivos_da_tail_nao_sao_alterados_nem_acrescidos(tmp_path):
    diretorio = _montar(tmp_path, _arquivos())
    antes = {p.name: p.read_bytes() for p in diretorio.iterdir()}
    _ler(diretorio)
    assert {p.name: p.read_bytes() for p in diretorio.iterdir()} == antes


def test_diretorio_inexistente_falha_alto(tmp_path):
    with pytest.raises(FileNotFoundError):
        _ler(tmp_path / "nao_existe")


def test_manifest_ausente_falha_alto(tmp_path):
    diretorio = _montar(tmp_path, _arquivos())
    (diretorio / "MANIFEST.sha256").unlink()
    with pytest.raises(FileNotFoundError):
        _ler(diretorio)


def test_arquivo_alterado_depois_do_manifest_e_recusado_nomeando_o_arquivo(tmp_path):
    diretorio = _montar(tmp_path, _arquivos())
    alvo = diretorio / "pairs_normalized_deepseek.csv"
    alvo.write_bytes(alvo.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="pairs_normalized_deepseek.csv"):
        _ler(diretorio)


def test_arquivo_fora_do_manifest_e_recusado(tmp_path):
    arquivos = _arquivos()
    parcial = {
        n: hashlib.sha256(t.encode("utf-8")).hexdigest()
        for n, t in arquivos.items()
        if n != "baseline_predictions.csv"
    }
    with pytest.raises(ValueError, match="baseline_predictions.csv"):
        _ler(_montar(tmp_path, arquivos, manifest=parcial))


def test_numero_de_linhas_diferente_do_esperado_falha_alto(tmp_path):
    with pytest.raises(ValueError, match="linhas"):
        _ler(_montar(tmp_path, _arquivos()), n_esperado=1200)


def test_titulos_fora_de_ordem_em_um_arquivo_de_predicao_falham_alto(tmp_path):
    embaralhado = _csv(
        {
            "title_a": TITULOS_A[::-1],
            "title_b": TITULOS_B[::-1],
            "candidate_label": ["m"] * 4,
            "similarity_score": ["0.5"] * 4,
            "label": ROTULOS[::-1],
            "weighted_pred": ["1", "0", "1", "0"],
        }  # fmt: skip
    )
    with pytest.raises(ValueError, match="pairs_normalized.csv"):
        _ler(_montar(tmp_path, _arquivos(**{"pairs_normalized.csv": embaralhado})))


def test_rotulo_diferente_do_benchmark_em_um_arquivo_de_predicao_falha_alto(tmp_path):
    divergente = _csv(
        {
            "title_a": TITULOS_A,
            "title_b": TITULOS_B,
            "candidate_label": ["m"] * 4,
            "similarity_score": ["0.5"] * 4,
            "label": ["0", "0", "1", "0"],
            "weighted_pred": ["1", "0", "1", "0"],
        }  # fmt: skip
    )
    with pytest.raises(ValueError, match="rótulo"):
        _ler(_montar(tmp_path, _arquivos(**{"pairs_normalized_openai_gpt5.4mini.csv": divergente})))


@pytest.mark.parametrize("valor", ["2", "", "talvez", "0.5"])
def test_predicao_que_nao_e_zero_ou_um_falha_alto(tmp_path, valor):
    ruim = _csv(
        {
            "title_a": TITULOS_A,
            "title_b": TITULOS_B,
            "candidate_label": ["m"] * 4,
            "similarity_score": ["0.5"] * 4,
            "label": ROTULOS,
            "weighted_pred": ["1", "0", "1", valor],
        }  # fmt: skip
    )
    with pytest.raises(ValueError, match="weighted_pred"):
        _ler(_montar(tmp_path, _arquivos(**{"pairs_normalized.csv": ruim})))


def test_coluna_de_predicao_faltando_falha_alto(tmp_path):
    sem_coluna = _csv(
        {"title_a": TITULOS_A, "title_b": TITULOS_B, "label": ROTULOS, "sim_tfidf_word": ["0"] * 4}
    )
    with pytest.raises(ValueError, match="pred_tfidf_word"):
        _ler(_montar(tmp_path, _arquivos(**{"baseline_predictions.csv": sem_coluna})))
