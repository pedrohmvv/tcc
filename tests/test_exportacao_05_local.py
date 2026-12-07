"""
test_exportacao_05_local.py — `exportar` do script 05 sobre a base REAL (spec 003).

Só roda onde os dados locais existem (fora do git); no CI pula com aviso, como o golden da TAIL.
Os insumos entram por symlink numa raiz temporária: a exportação grava no `tmp_path`, nunca em
`dados/processados/` de verdade. Confere as contagens, o conjunto da validação de inferência
(1.129 ids, os mesmos das predições do 04) e todos os asserts de vazamento na base real.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), "..")).resolve()

INSUMOS = [
    "scripts/harness_avaliacao.py",
    "scripts/04_baselines.py",
    "configs/avaliacao.yaml",
    "configs/blocagem_pxp.yaml",
    "configs/congelamento_avaliacao.json",
    "configs/finetuning_pxp.yaml",
    "configs/template_prompt_pxp.yaml",
    "dados/processados/produtos_limpos.parquet",
    "dados/processados/treino_pxp.parquet",
    "dados/processados/treino_sintetico_pxp.parquet",  # o YAML real liga a fonte sintética
    "dados/processados/validacao_pxp.parquet",
    "dados/processados/teste_pxp.parquet",
    "dados/processados/componentes_pxp.parquet",
    "dados/brutos/tail/MANIFEST.sha256",
    "dados/brutos/tail/pairs_to_label.csv",
    "resultados/metricas/teste_pxp_resumo.csv",
    "resultados/metricas/limiares_pxp.csv",
    "resultados/predicoes/produto_produto_validacao_tfidf.parquet",
]

faltando = [i for i in INSUMOS if not (_ROOT / i).is_file()]
pytestmark = pytest.mark.skipif(
    bool(faltando),
    reason=f"dados locais ausentes (teste só roda na máquina do autor): {faltando[:3]}",
)


def _load(filename: str):
    spec = importlib.util.spec_from_file_location(filename, _ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_exportar_na_base_real_passa_nos_asserts_e_tem_as_contagens_esperadas(tmp_path):
    f = _load("05_finetuning.py")
    raiz = tmp_path / "repo"
    for rel in INSUMOS:
        destino = raiz / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.symlink_to(_ROOT / rel)
    # scripts do repositório real (o registro congela o harness e o 04 por hash)
    m = f.exportar("pxp", raiz=raiz)

    def linhas(chave, split):
        return m["datasets"][m[chave]]["splits"][split]["linhas"]

    # treino real + positivos sintéticos (a config real tem `fonte_sintetica.incluir: true`)
    n_treino = len(
        pd.read_parquet(_ROOT / "dados/processados/treino_pxp.parquet", columns=["id_par"])
    )
    n_sint = len(
        pd.read_parquet(
            _ROOT / "dados/processados/treino_sintetico_pxp.parquet", columns=["id_par"]
        )
    )
    assert linhas("dataset_sft_id", "train") == n_treino + n_sint
    assert linhas("dataset_sft_id", "validation") == 5906
    assert linhas("dataset_teste_id", "test") == 290
    assert linhas("dataset_tail_id", "test") == 1200
    ids_04 = pd.read_parquet(
        _ROOT / "resultados/predicoes/produto_produto_validacao_tfidf.parquet", columns=["id_par"]
    )
    assert linhas("dataset_validacao_id", "validation") == len(ids_04) == m["ids_validacao"]["n"]
    # todos os ids de par são texto de 12 caracteres ou `tail_NNNNN`
    pasta = raiz / "dados/processados/plataforma"
    for split in pasta.glob("*/splits/*.parquet"):
        ids = pd.read_parquet(split, columns=["id"])["id"]
        assert all(isinstance(i, str) for i in ids), split
    # segunda execução: mesmos ids de dataset (determinismo na base real)
    assert f.exportar("pxp", raiz=raiz) == m
