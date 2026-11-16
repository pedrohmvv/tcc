"""
test_golden_tail_local.py — Golden test da spec 002 (RF5) contra a cópia LOCAL da TAIL.

O harness precisa reproduzir os TP/FP/FN publicados pela TAIL antes de qualquer número novo
(spec 002, RF5; skill avaliacao-baselines). Os arquivos da TAIL não são versionados (ADR-0013,
sem autorização escrita), então este teste só roda onde `dados/brutos/tail` existe e PULA com
aviso explícito no resto, inclusive no CI: lá, o golden da TAIL não é verificado. O código de
métrica é o `contar_confusao` do harness, nunca uma reimplementação.

Se algum número não reproduzir, a conduta é parar e relatar; nunca ajustar o harness até bater.
"""

import importlib.util
import os
from pathlib import Path

import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")
_TAIL = Path(_ROOT) / "dados" / "brutos" / "tail"


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h = _load("harness_avaliacao.py")
b = _load("04_baselines.py")

_ARQUIVOS = {
    b.BENCHMARK_TAIL,
    *(arquivo for arquivo, _ in b.PREDICOES_TAIL.values()),
    *(arquivo for arquivo, _ in b.SIMILARIDADES_TAIL.values()),
    "MANIFEST.sha256",
}
_FALTAM = sorted(a for a in _ARQUIVOS if not (_TAIL / a).exists())

pytestmark = pytest.mark.skipif(
    bool(_FALTAM),
    reason=(
        f"GOLDEN DA TAIL NÃO VERIFICADO: faltam {_FALTAM} em {_TAIL} "
        "(cópia local da TAIL, fora do git; ADR-0013)."
    ),
)


@pytest.fixture(scope="module")
def tail():
    return b.ler_predicoes_tail(_TAIL)


def test_benchmark_tem_1200_pares_e_30_positivos(tail):
    assert len(tail) == 1200
    assert int(tail["y_true"].sum()) == 30


@pytest.mark.parametrize("baseline", list(b.PUBLICADOS_TAIL))
def test_harness_reproduz_o_tp_fp_fn_publicado(tail, baseline):
    c = h.contar_confusao(tail["y_true"], tail[baseline])
    assert (c.tp, c.fp, c.fn) == b.PUBLICADOS_TAIL[baseline], (
        f"{baseline}: o harness deu TP/FP/FN = {(c.tp, c.fp, c.fn)}, publicado "
        f"{b.PUBLICADOS_TAIL[baseline]}. Parar e relatar; não ajustar o harness até bater."
    )


def test_os_cinco_numeros_publicados_estao_cobertos():
    assert set(b.PUBLICADOS_TAIL) == set(b.PREDICOES_TAIL)
