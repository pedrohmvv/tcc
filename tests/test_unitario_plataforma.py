"""Interface pública da camada de plataforma: contrato, stub e subcomandos que só preparam.

Valem com e sem a camada privada (`scripts/_plataforma_privada/`, fora do git).
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))


def _load(filename: str, nome: str):
    spec = importlib.util.spec_from_file_location(nome, _ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(nome, mod)
    spec.loader.exec_module(mod)
    return mod


plataforma = _load("plataforma.py", "plataforma_teste")
f = _load("05_finetuning.py", "f05_plataforma_teste")
_SEM_CAMADA = not f._CAMADA_PRIVADA.is_file()


def test_stub_levanta_not_implemented_com_a_mensagem_de_omissao():
    c = plataforma.ClientePlataformaOculto()
    chamadas = [
        lambda: c.enviar_dataset("pxp", so_verificar=True, datasets=None, commit="x", ablacao=None),
        lambda: c.registrar_dataset("pxp", datasets=None, ablacao=None),
        lambda: c.submeter_treino(plataforma.SolicitacaoTreino("pxp")),
        lambda: c.submeter_inferencia(plataforma.SolicitacaoInferencia("pxp", "lora", "teste")),
        lambda: c.acompanhar("pxp", "t", intervalo=1.0, max_espera=1.0),
        lambda: c.baixar_artefatos("pxp", "t"),
        lambda: c.exportar_registro("pxp", "t", trainer_state=Path("x"), ablacao=None),
    ]
    for chamar in chamadas:
        with pytest.raises(NotImplementedError, match="omitida do repositório público"):
            chamar()


def test_stub_cumpre_o_contrato_da_interface():
    assert isinstance(plataforma.ClientePlataformaOculto(), plataforma.ClientePlataforma)


def test_obter_cliente_sem_implementacao_registrada_devolve_o_stub():
    plataforma.registrar_implementacao(None)
    assert isinstance(plataforma.obter_cliente(), plataforma.ClientePlataformaOculto)


@pytest.mark.skipif(not _SEM_CAMADA, reason="a camada privada está presente")
@pytest.mark.parametrize(
    "argv",
    [
        ["subir", "--adaptador", "pxp"],
        ["submeter", "--adaptador", "pxp"],
        ["payload", "--adaptador", "pxp"],
        ["predizer", "--adaptador", "pxp", "--variante", "lora", "--conjunto", "teste"],
        ["acompanhar", "--adaptador", "pxp", "--task-id", "t"],
        ["baixar", "--adaptador", "pxp", "--task-id", "t"],
        ["registrar", "--adaptador", "pxp"],
    ],
)
def test_subcomandos_de_comunicacao_falham_sem_a_camada_privada(argv):
    with pytest.raises(NotImplementedError, match="omitida do repositório público"):
        f.main(argv)


def test_config_publica_carrega_sem_as_secoes_da_plataforma():
    if not _SEM_CAMADA:
        pytest.skip("com a camada privada a config ganha as seções da plataforma")
    cfg = f.carregar_config(_ROOT / "configs" / "finetuning_pxp.yaml")
    assert "plataforma" not in cfg and "ambiente" not in cfg


def test_subcomandos_de_preparacao_continuam_no_parser():
    p = f._parser()
    for nome in ("exportar", "importar", "congelar-limiar", "tokens-ab", "preparar-upload"):
        assert nome in f.SUBCOMANDOS and p is not None
    assert set(f._COMUNICACAO) <= set(f.SUBCOMANDOS)
