"""
test_unitario_04_cli.py — Camada 1/3: linha de comando e congelamento do script 04 (T10d).

O `main` só dispara a validação por padrão; `--teste` e `--tail` são ações explícitas, uma por vez,
e `--congelar` registra o congelamento uma única vez, antes de qualquer saída do teste. Os
`executar_*` são trocados por gravadores de chamadas: nada roda de verdade. Em `tmp_path`.
"""

import importlib.util
import os
from pathlib import Path

import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))


def _load(filename: str):
    path = _ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = _load("04_baselines.py")
h = b.harness


@pytest.fixture
def chamadas(monkeypatch):
    registro: list[tuple] = []
    for nome in (
        "executar_validacao",
        "executar_teste",
        "executar_metricas_teste",
        "executar_tail",
    ):
        monkeypatch.setattr(b, nome, lambda *a, _n=nome, **k: registro.append((_n, a, k)))
    monkeypatch.setattr(b, "congelar", lambda *a, **k: registro.append(("congelar", a, k)))
    return registro


def _nomes(chamadas) -> list[str]:
    return [c[0] for c in chamadas]


# ── Argumentos ───────────────────────────────────────────────────────────────────────────────────


def test_sem_flag_a_acao_e_a_validacao():
    assert b._argumentos([]).acao == "validacao"


@pytest.mark.parametrize(
    ("argv", "acao"),
    [(["--validacao"], "validacao"), (["--teste"], "teste"), (["--tail"], "tail")],
)
def test_cada_flag_escolhe_a_sua_acao(argv, acao):
    assert b._argumentos(argv).acao == acao


def test_congelar_exige_a_data_no_formato_aaaa_mm_dd():
    args = b._argumentos(["--congelar", "--data", "2026-11-16"])
    assert (args.acao, args.data) == ("congelar", "2026-11-16")
    for ruim in (["--congelar"], ["--congelar", "--data", "16/11/2026"], ["--data", "2026-11-16"]):
        with pytest.raises(SystemExit):
            b._argumentos(ruim)


@pytest.mark.parametrize(
    "argv", [["--teste", "--tail"], ["--congelar", "--teste", "--data", "2026-11-16"]]
)
def test_acoes_sao_mutuamente_exclusivas(argv):
    with pytest.raises(SystemExit):
        b._argumentos(argv)


# ── Despacho ─────────────────────────────────────────────────────────────────────────────────────


def test_sem_flag_roda_so_a_validacao(chamadas):
    b.main([])
    assert _nomes(chamadas) == ["executar_validacao"]


def test_teste_roda_as_predicoes_e_depois_as_metricas_nessa_ordem(chamadas):
    b.main(["--teste"])
    assert _nomes(chamadas) == ["executar_teste", "executar_metricas_teste"]


def test_se_as_predicoes_do_teste_falham_as_metricas_nao_rodam(monkeypatch, chamadas):
    def falha(*a, **k):
        raise h.CongelamentoViolado("sem congelamento")

    monkeypatch.setattr(b, "executar_teste", falha)
    with pytest.raises(h.CongelamentoViolado):
        b.main(["--teste"])
    assert "executar_metricas_teste" not in _nomes(chamadas)


def test_tail_roda_so_o_benchmark(chamadas):
    b.main(["--tail"])
    assert _nomes(chamadas) == ["executar_tail"]


def test_congelar_chama_o_congelamento_com_a_data(chamadas):
    b.main(["--congelar", "--data", "2026-11-16"])
    assert _nomes(chamadas) == ["congelar"]
    assert "2026-11-16" in (*chamadas[0][1], *chamadas[0][2].values())


# ── O que o registro cobre ───────────────────────────────────────────────────────────────────────


def test_o_registro_cobre_o_codigo_as_configs_e_todos_os_insumos_dos_numeros():
    assert set(b.INSUMOS_CONGELADOS) == {
        "harness", "baselines", "config_avaliacao", "config_blocagem", "produtos_limpos",
        "validacao", "teste", "resumo_teste", "limiares", "manifest_tail", "benchmark_tail",
    }  # fmt: skip
    for caminho in b.INSUMOS_CONGELADOS.values():
        assert not Path(caminho).is_absolute() and ".." not in Path(caminho).parts


def test_o_registro_nao_cobre_o_script_03_que_ainda_vai_mudar():
    assert not any("03_construcao" in c for c in b.INSUMOS_CONGELADOS.values())


@pytest.mark.skipif(
    not all((_ROOT / c).exists() for c in b.INSUMOS_CONGELADOS.values()),
    reason="CONGELAMENTO NÃO VERIFICADO: faltam arquivos locais (dados/ e resultados/).",
)
def test_todos_os_insumos_do_registro_existem_no_repositorio_local():
    faltam = [c for c in b.INSUMOS_CONGELADOS.values() if not (_ROOT / c).exists()]
    assert faltam == []


# ── congelar (em tmp_path) ───────────────────────────────────────────────────────────────────────


def _raiz_com_insumos(tmp_path: Path) -> Path:
    for caminho in b.INSUMOS_CONGELADOS.values():
        alvo = tmp_path / caminho
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if alvo.suffix == ".parquet":
            import pandas as pd

            pd.DataFrame({"x": [1, 2]}).to_parquet(alvo)
        else:
            alvo.write_text(f"conteudo de {caminho}\n", encoding="utf-8")
    return tmp_path


def _congelar(raiz: Path, **kw):
    destino = raiz / "configs" / "congelamento_avaliacao.json"
    b.congelar(raiz, destino, kw.pop("congelado_em", "2026-11-16"), **kw)
    return destino


def test_congelar_registra_os_onze_insumos_e_a_verificacao_passa(tmp_path):
    raiz = _raiz_com_insumos(tmp_path)
    destino = _congelar(raiz)
    assert h.caminhos_congelados(destino) == b.INSUMOS_CONGELADOS
    h.verificar_congelamento(destino, raiz)


def test_congelar_recusa_registro_existente_sem_alterar(tmp_path):
    raiz = _raiz_com_insumos(tmp_path)
    destino = _congelar(raiz)
    antes = destino.read_bytes()
    with pytest.raises(FileExistsError):
        _congelar(raiz)
    assert destino.read_bytes() == antes


def test_congelar_recusa_insumo_ausente_sem_criar_registro(tmp_path):
    raiz = _raiz_com_insumos(tmp_path)
    (raiz / b.INSUMOS_CONGELADOS["limiares"]).unlink()
    destino = raiz / "configs" / "congelamento_avaliacao.json"
    with pytest.raises(FileNotFoundError):
        b.congelar(raiz, destino, "2026-11-16")
    assert not destino.exists()


@pytest.mark.parametrize(
    "saida",
    [
        "resultados/predicoes/produto_produto_teste_tfidf.parquet",
        "resultados/predicoes/produto_produto_tail_benchmark_bm25.parquet",
        "resultados/metricas/baselines_pxp_ponderado.csv",
        "resultados/metricas/baselines_pxp_por_estrato.csv",
        "resultados/metricas/tail_benchmark_metricas.csv",
        "resultados/metricas/tail_benchmark_mcnemar.csv",
    ],
)
def test_congelar_depois_de_ler_resultado_do_teste_ou_da_tail_e_recusado(tmp_path, saida):
    raiz = _raiz_com_insumos(tmp_path)
    alvo = raiz / saida
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_bytes(b"resultado")
    destino = raiz / "configs" / "congelamento_avaliacao.json"
    with pytest.raises(ValueError, match="depois"):
        b.congelar(raiz, destino, "2026-11-16")
    assert not destino.exists()


def test_as_predicoes_da_validacao_nao_impedem_o_congelamento(tmp_path):
    raiz = _raiz_com_insumos(tmp_path)
    val = raiz / "resultados" / "predicoes" / "produto_produto_validacao_tfidf.parquet"
    val.parent.mkdir(parents=True, exist_ok=True)
    val.write_bytes(b"predicao da validacao")
    _congelar(raiz)  # a validação é anterior ao congelamento por desenho


def test_congelar_com_data_invalida_falha_sem_criar_registro(tmp_path):
    raiz = _raiz_com_insumos(tmp_path)
    destino = raiz / "configs" / "congelamento_avaliacao.json"
    with pytest.raises(ValueError):
        b.congelar(raiz, destino, "ontem")
    assert not destino.exists()
