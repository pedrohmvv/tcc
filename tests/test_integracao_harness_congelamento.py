"""
test_integracao_harness_congelamento.py — Camada 3: registro e verificação do congelamento (T7).

Tudo em `tmp_path`: nunca toca em `scripts/`, `configs/` nem `dados/` reais. O congelamento é
feito uma vez; refazê-lo exige apagar o registro de propósito (nunca sobrescreve em silêncio).
"""

import importlib.util
import json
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


h = _load("harness_avaliacao.py")

INSUMOS = {
    "harness": "scripts/harness.py",
    "config": "configs/avaliacao.yaml",
    "teste": "dados/teste.parquet",
}


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "configs").mkdir()
    (tmp_path / "dados").mkdir()
    (tmp_path / "scripts" / "harness.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "configs" / "avaliacao.yaml").write_text("seed: 42\n", encoding="utf-8")
    pd.DataFrame({"id_par": ["a", "b"], "rotulo": ["match", "nao_match"]}).to_parquet(
        tmp_path / "dados" / "teste.parquet"
    )
    return tmp_path


def _registrar(raiz, **kw):
    destino = raiz / "resultados" / "metricas" / "harness_congelamento.json"
    h.registrar_congelamento(raiz, INSUMOS, destino, congelado_em="2026-11-16", **kw)
    return destino


def test_registrar_e_verificar_passa_sem_alteracao(raiz):
    destino = _registrar(raiz)
    assert h.verificar_congelamento(destino, raiz) is None


def test_registro_tem_versao_data_e_hash_por_insumo(raiz):
    registro = json.loads(_registrar(raiz).read_text(encoding="utf-8"))
    assert registro["versao"] == 1
    assert registro["congelado_em"] == "2026-11-16"
    assert set(registro["insumos"]) == set(INSUMOS)
    assert registro["insumos"]["config"]["caminho"] == "configs/avaliacao.yaml"
    assert registro["insumos"]["config"]["sha256"] == h.hash_insumo(
        raiz / "configs" / "avaliacao.yaml"
    )


def test_registro_e_deterministico_byte_a_byte(raiz, tmp_path_factory):
    primeiro = _registrar(raiz).read_bytes()
    segundo_destino = raiz / "outro.json"
    h.registrar_congelamento(raiz, INSUMOS, segundo_destino, congelado_em="2026-11-16")
    assert segundo_destino.read_bytes() == primeiro


def test_registrar_nao_sobrescreve_registro_existente(raiz):
    destino = _registrar(raiz)
    antes = destino.read_bytes()
    with pytest.raises(FileExistsError):
        _registrar(raiz)
    assert destino.read_bytes() == antes


def test_registrar_com_insumo_ausente_falha_e_nao_cria_registro(raiz):
    (raiz / "configs" / "avaliacao.yaml").unlink()
    destino = raiz / "resultados" / "metricas" / "harness_congelamento.json"
    with pytest.raises(FileNotFoundError):
        h.registrar_congelamento(raiz, INSUMOS, destino, congelado_em="2026-11-16")
    assert not destino.exists()


@pytest.mark.parametrize("data", ["16/11/2026", "2026-13-40", "ontem", ""])
def test_registrar_com_data_invalida_falha_alto(raiz, data):
    destino = raiz / "r.json"
    with pytest.raises(ValueError):
        h.registrar_congelamento(raiz, INSUMOS, destino, congelado_em=data)
    assert not destino.exists()


def test_registrar_sem_insumos_falha_alto(raiz):
    with pytest.raises(ValueError):
        h.registrar_congelamento(raiz, {}, raiz / "r.json", congelado_em="2026-11-16")


def test_editar_o_harness_depois_do_congelamento_e_recusado(raiz):
    destino = _registrar(raiz)
    (raiz / "scripts" / "harness.py").write_text("def f():\n    return 2\n", encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado, match="harness"):
        h.verificar_congelamento(destino, raiz)


def test_a_recusa_lista_todos_os_insumos_divergentes(raiz):
    destino = _registrar(raiz)
    (raiz / "scripts" / "harness.py").write_text("x = 0\n", encoding="utf-8")
    (raiz / "configs" / "avaliacao.yaml").write_text("seed: 43\n", encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado) as erro:
        h.verificar_congelamento(destino, raiz)
    assert "harness" in str(erro.value) and "config" in str(erro.value)
    assert "teste" not in str(erro.value)


def test_insumo_apagado_e_recusado(raiz):
    destino = _registrar(raiz)
    (raiz / "dados" / "teste.parquet").unlink()
    with pytest.raises(h.CongelamentoViolado, match="teste"):
        h.verificar_congelamento(destino, raiz)


def test_parquet_regravado_com_outro_metadado_mas_mesmo_conteudo_passa(raiz):
    destino = _registrar(raiz)
    df = pd.read_parquet(raiz / "dados" / "teste.parquet")
    df.to_parquet(raiz / "dados" / "teste.parquet", compression="gzip")
    h.verificar_congelamento(destino, raiz)


def test_parquet_com_conteudo_alterado_e_recusado(raiz):
    destino = _registrar(raiz)
    pd.DataFrame({"id_par": ["a", "b"], "rotulo": ["match", "match"]}).to_parquet(
        raiz / "dados" / "teste.parquet"
    )
    with pytest.raises(h.CongelamentoViolado, match="teste"):
        h.verificar_congelamento(destino, raiz)


def test_sem_registro_nao_esta_congelado_e_recusa(raiz):
    with pytest.raises(h.CongelamentoViolado):
        h.verificar_congelamento(raiz / "nao_existe.json", raiz)


@pytest.mark.parametrize(
    "conteudo",
    [
        "isto não é json",
        "[]",
        json.dumps({"versao": 2, "congelado_em": "2026-11-16", "insumos": {}}),
        json.dumps({"versao": 1, "congelado_em": "2026-11-16"}),
        json.dumps({"versao": 1, "congelado_em": "2026-11-16", "insumos": {}}),
        json.dumps({"versao": 1, "congelado_em": "2026-11-16", "insumos": {"a": {"caminho": "x"}}}),
    ],
)
def test_registro_corrompido_e_recusado(raiz, conteudo):
    registro = raiz / "r.json"
    registro.write_text(conteudo, encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado):
        h.verificar_congelamento(registro, raiz)


def test_hash_insumo_de_arquivo_comum_e_sha256_dos_bytes(raiz):
    import hashlib

    caminho = raiz / "configs" / "avaliacao.yaml"
    assert h.hash_insumo(caminho) == hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_caminhos_congelados_devolve_nome_para_caminho_relativo(raiz):
    destino = _registrar(raiz)
    assert h.caminhos_congelados(destino) == INSUMOS


def test_caminhos_congelados_sem_registro_ou_corrompido_recusa(raiz):
    with pytest.raises(h.CongelamentoViolado):
        h.caminhos_congelados(raiz / "nao_existe.json")
    ruim = raiz / "r.json"
    ruim.write_text("[]", encoding="utf-8")
    with pytest.raises(h.CongelamentoViolado):
        h.caminhos_congelados(ruim)
