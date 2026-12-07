"""Interface pública da camada de plataforma de treino e inferência.

O treino e a inferência em lote do TCC rodam numa plataforma de terceiros. A operadora não
autorizou publicar o código que autentica e conversa com a API dela. Este módulo é a fronteira:

- define o contrato (`ClientePlataforma`) e as solicitações neutras (`SolicitacaoTreino`,
  `SolicitacaoInferencia`), com os campos que o texto do TCC descreve (adaptador, variante,
  conjunto, rodada, modo de teste); hiperparâmetros, ids de dataset e hashes vêm da config
  versionada (`configs/`) e do manifesto de exportação (`resultados/treino/`);
- traz a implementação pública `ClientePlataformaOculto`, que só levanta `NotImplementedError`;
- a implementação real fica em `scripts/_plataforma_privada/` (fora do git) e se registra aqui
  por `registrar_implementacao` quando o `05_finetuning.py` a carrega.

Tudo o que prepara dados, valida, lê predições e avalia continua público e roda sem a camada.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

MENSAGEM_OCULTA = (
    "camada de comunicação com a plataforma de treino omitida do repositório público "
    "(restrição do operador da plataforma); os subcomandos que apenas preparam dados, validam, "
    "importam predições e avaliam continuam disponíveis."
)


@dataclass(frozen=True)
class SolicitacaoTreino:
    """Pedido de treino: a config do adaptador (`configs/finetuning_<adaptador>.yaml`) fornece
    modelo-base, hiperparâmetros e sementes; o manifesto, os ids e hashes dos datasets."""

    adaptador: str
    smoke: bool = False  # execução curta de verificação
    retomar: bool = False  # reenvio a partir de checkpoint
    dry_run: bool = False  # só validação do pedido; nada é enfileirado
    somente_payload: bool = False  # grava a versão censurada do pedido e não envia
    ablacao: str | None = None


@dataclass(frozen=True)
class SolicitacaoInferencia:
    """Pedido de inferência em lote sobre um conjunto sem rótulo."""

    adaptador: str
    variante: str  # "lora" (com adaptador) ou "zero_shot" (modelo-base)
    conjunto: str  # "validacao", "teste" ou "tail_benchmark"
    rodada: int = 1
    smoke: bool = False
    dry_run: bool = False
    somente_payload: bool = False
    ablacao: str | None = None


@runtime_checkable
class ClientePlataforma(Protocol):
    """Operações que o pipeline pede à plataforma."""

    def enviar_dataset(
        self,
        adaptador: str,
        *,
        so_verificar: bool,
        datasets: Sequence[str] | None,
        commit: str,
        ablacao: str | None,
    ) -> list[str]: ...

    def registrar_dataset(
        self, adaptador: str, *, datasets: Sequence[str] | None, ablacao: str | None
    ) -> list[str]: ...

    def submeter_treino(self, solicitacao: SolicitacaoTreino) -> str | None: ...

    def submeter_inferencia(self, solicitacao: SolicitacaoInferencia) -> str | None: ...

    def acompanhar(
        self, adaptador: str, task_id: str, *, intervalo: float, max_espera: float
    ) -> Mapping[str, Any]: ...

    def baixar_artefatos(self, adaptador: str, task_id: str) -> Path: ...

    def exportar_registro(
        self, adaptador: str, task_id: str, *, trainer_state: Path, ablacao: str | None
    ) -> tuple[Path, Path]: ...


class ClientePlataformaOculto:
    """Implementação pública: toda operação falha com a mensagem de omissão."""

    def _omitido(self) -> Any:
        raise NotImplementedError(MENSAGEM_OCULTA)

    def enviar_dataset(self, adaptador: str, **_: Any) -> list[str]:
        return self._omitido()  # type: ignore[no-any-return]

    def registrar_dataset(self, adaptador: str, **_: Any) -> list[str]:
        return self._omitido()  # type: ignore[no-any-return]

    def submeter_treino(self, solicitacao: SolicitacaoTreino) -> str | None:
        return self._omitido()  # type: ignore[no-any-return]

    def submeter_inferencia(self, solicitacao: SolicitacaoInferencia) -> str | None:
        return self._omitido()  # type: ignore[no-any-return]

    def acompanhar(self, adaptador: str, task_id: str, **_: Any) -> Mapping[str, Any]:
        return self._omitido()  # type: ignore[no-any-return]

    def baixar_artefatos(self, adaptador: str, task_id: str) -> Path:
        return self._omitido()  # type: ignore[no-any-return]

    def exportar_registro(self, adaptador: str, task_id: str, **_: Any) -> tuple[Path, Path]:
        return self._omitido()  # type: ignore[no-any-return]


_implementacao: ClientePlataforma | None = None


def registrar_implementacao(cliente: ClientePlataforma | None) -> None:
    """Chamado pela camada privada ao ser carregada (`None` volta ao stub público)."""
    global _implementacao
    _implementacao = cliente


def obter_cliente() -> ClientePlataforma:
    return _implementacao if _implementacao is not None else ClientePlataformaOculto()
