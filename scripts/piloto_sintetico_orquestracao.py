"""
piloto_sintetico_orquestracao.py — Orçamento, parada no teto, redação de segredo e rotações
=========================================================================================

Módulo auxiliar do piloto de positivos sintéticos produto × produto (ADR-0022), fora da
numeração 01–06. Só biblioteca padrão, porque o executor (fora do repositório, no ambiente
isolado do `dharma-ai`) o importa por caminho; os testes do repositório o exercitam com um
gerador FALSO. Não chama modelo, não lê chave, não importa `dharma-ai`.

`executar_rotacoes` roda uma lista de rotações (rotação do `extend` ou lote do `generate`): antes
de cada uma projeta `gasto + n_unidades x pior_custo_por_unidade x 3` e para se passar do teto;
grava a saída de cada rotação (atomicamente) e o registro de execução, sempre redigidos. A etapa
`amostra` roda poucas rotações (forma o histórico de custo, preço opcional); a `completo` exige
preço e histórico. Rotação já gravada não é refeita (retomada).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

FATOR_SEGURANCA = 3.0
ETAPAS = ("amostra", "completo")
REDIGIDO = "<redigido>"


def seed_derivada(seed: int, *partes: object) -> int:
    """Semente estável (32 bits) derivada da semente global e de rótulos (braço, rotação...)."""
    texto = "|".join([str(int(seed)), *(str(p) for p in partes)])
    return int(hashlib.sha256(texto.encode("utf-8")).hexdigest()[:8], 16)


def redigir(texto: str, segredos: Iterable[str]) -> str:
    """Troca cada segredo não vazio por `<redigido>` (os mais longos primeiro)."""
    for segredo in sorted((s for s in segredos if s), key=len, reverse=True):
        texto = texto.replace(segredo, REDIGIDO)
    return texto


def gravar_json(caminho: Path, objeto: Any, segredos: Iterable[str] = ()) -> None:
    """Grava JSON redigido de forma atômica (arquivo temporário + `os.replace`)."""
    caminho = Path(caminho)
    texto = redigir(json.dumps(objeto, indent=2, ensure_ascii=False) + "\n", list(segredos))
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)


def custo_usd(uso: Mapping[str, int], precos: Mapping[str, float] | None) -> float | None:
    """Custo em US$ com preços por 1M tokens; o reasoning já está em `output` (Azure)."""
    if not precos:
        return None
    nao_cache = max(int(uso["input"]) - int(uso["cached_input"]), 0)
    return (
        nao_cache * float(precos["entrada"])
        + int(uso["cached_input"]) * float(precos["cache"])
        + int(uso["output"]) * float(precos["saida"])
    ) / 1e6


class Orcamento:
    """Gasto acumulado e pior custo por unidade (exemplo ou documento) de um braço.

    Classe simples (sem `dataclass`): o módulo é carregado por caminho, fora de `sys.modules`.
    """

    def __init__(self, teto_usd: float, fator: float = FATOR_SEGURANCA) -> None:
        if not teto_usd > 0:
            raise ValueError(f"teto_usd precisa ser > 0: {teto_usd!r}")
        self.teto_usd = float(teto_usd)
        self.fator = float(fator)
        self.gasto_usd = 0.0
        self.pior_unidade_usd = 0.0

    @property
    def tem_historico(self) -> bool:
        return self.pior_unidade_usd > 0

    def cabe(self, n_unidades: int) -> bool:
        """A próxima rotação, no pior caso observado x fator, ainda fica dentro do teto?"""
        if not self.tem_historico:
            raise ValueError("sem histórico de custo: rode a etapa amostra antes do completo")
        projecao = self.gasto_usd + n_unidades * self.pior_unidade_usd * self.fator
        return projecao <= self.teto_usd + 1e-12

    def registrar(self, custo: float, n_unidades: int) -> None:
        self.gasto_usd += float(custo)
        self.pior_unidade_usd = max(self.pior_unidade_usd, float(custo) / max(int(n_unidades), 1))

    @classmethod
    def do_registro(cls, caminho: Path, teto_usd: float) -> Orcamento:
        """Reconstrói o orçamento a partir de um `registro_execucao.json` (ou vazio)."""
        orc = cls(teto_usd=teto_usd)
        caminho = Path(caminho)
        if caminho.exists():
            for etapa in json.loads(caminho.read_text(encoding="utf-8")).get("etapas", []):
                if etapa.get("custo_usd") is not None:
                    orc.registrar(etapa["custo_usd"], etapa["n_unidades"])
        return orc


GerarFn = Callable[[Mapping[str, Any]], Mapping[str, Any]]


def executar_rotacoes(
    rotacoes: Sequence[Mapping[str, Any]],
    gerar_fn: GerarFn,
    orcamento: Orcamento,
    dir_saida: Path,
    precos: Mapping[str, float] | None,
    etapa: str,
    limite: int | None = None,
    segredos: Sequence[str] = (),
    cabecalho: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Roda as rotações pendentes com parada no teto. Devolve `status` e `feitas`.

    `status`: ok | teto | falha. Se `gerar_fn` devolver `falhas` não vazias, o custo entra no
    orçamento e no registro, a saída vai para `falhou_<id>.json` e a execução para (a rotação
    continua pendente e é refeita na retomada).

    Cada rotação é um mapa com `id` e `n_unidades` (exemplos ou documentos pedidos). `gerar_fn`
    devolve `exemplos` (lista), `uso` (tokens) e `info` (opcional). `limite` corta as pendentes:
    na `amostra` o padrão é 1; no `completo` serve para rodar poucas por processo (o cliente HTTP
    do agente falha ao ser reaproveitado numa 2ª rotação do mesmo processo). `pendentes` é o que
    ainda falta depois desta execução. `amostra`: preço opcional. `completo`: exige preço e
    histórico de custo.
    """
    if etapa not in ETAPAS:
        raise ValueError(f"etapa desconhecida: {etapa!r} (use {ETAPAS})")
    if etapa == "completo" and not precos:
        raise ValueError("sem preço (--preco-*): o completo não roda; fique na amostra")
    if etapa == "completo" and not orcamento.tem_historico:
        raise ValueError("sem histórico de custo: rode a etapa amostra antes do completo")
    dir_saida = Path(dir_saida)
    dir_saida.mkdir(parents=True, exist_ok=True, mode=0o700)
    caminho_registro = dir_saida / "registro_execucao.json"
    registro: dict[str, Any] = (
        json.loads(caminho_registro.read_text(encoding="utf-8"))
        if caminho_registro.exists()
        else {**dict(cabecalho or {}), "etapas": []}
    )
    pendentes = [r for r in rotacoes if not (dir_saida / f"saida_{r['id']}.json").exists()]
    if etapa == "amostra" and limite is None:
        limite = 1
    if limite is not None:  # amostra (padrão 1) ou um nº de rotações por processo no completo
        pendentes = pendentes[: int(limite)]
    feitas = 0
    status = "ok"
    for rotacao in pendentes:
        n = int(rotacao["n_unidades"])
        if orcamento.tem_historico and precos and not orcamento.cabe(n):
            status = "teto"
            break
        resultado = gerar_fn(rotacao)
        exemplos = list(resultado.get("exemplos", []))
        uso = dict(resultado.get("uso", {}))
        custo = custo_usd(uso, precos) if uso else None
        falhas = [str(f) for f in resultado.get("falhas", []) or []]
        if custo is not None:
            orcamento.registrar(custo, n)
        nome = f"falhou_{rotacao['id']}.json" if falhas else f"saida_{rotacao['id']}.json"
        gravar_json(
            dir_saida / nome,
            {"id": rotacao["id"], "exemplos": exemplos, "info": resultado.get("info", {})},
            segredos,
        )
        registro["etapas"].append(
            {
                "data": datetime.datetime.now().isoformat(timespec="seconds"),
                "etapa": etapa,
                "id": rotacao["id"],
                "n_unidades": n,
                "gerados": len(exemplos),
                "tokens": uso,
                "custo_usd": custo,
                "gasto_acumulado_usd": orcamento.gasto_usd if custo is not None else None,
                "falhas": falhas,
                "info": dict(resultado.get("info", {})),
            }
        )
        gravar_json(caminho_registro, registro, segredos)
        if falhas:  # a falha custou (entra no orçamento), mas a rotação não conta como feita
            status = "falha"
            break
        feitas += 1
        if custo is not None and orcamento.gasto_usd > orcamento.teto_usd:
            status = "teto"
            break
    restantes = sum(not (dir_saida / f"saida_{r['id']}.json").exists() for r in rotacoes)
    return {
        "status": status,
        "feitas": feitas,
        "pendentes": restantes,
        "gasto_usd": orcamento.gasto_usd,
    }
