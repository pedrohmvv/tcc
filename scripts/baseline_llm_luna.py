"""
baseline_llm_luna.py — Baseline `gpt-6-luna` (LLM remoto, zero-shot, só inferência)
==================================================================================

Módulo auxiliar fora da numeração 01–06 (precedente: `lote_sintetico_pxp.py`). Spec 002 RF6 e nota
ao ADR-0013 (item 7): o LLM só PREDIZ pares já rotulados pelo autor; recebe só `descricao_a` e
`descricao_b`; nenhuma saída vira rótulo. Desenho e pré-registro:
`docs/desenho_baseline_luna_2026-12-04.md` e `configs/baseline_llm_luna.yaml`.

Regras que o código impõe:
- o prompt é o do Qwen (`formatar_par` do 05, mesmo template, mesmo sha);
- o DataFrame de pares tem exatamente `id_par`, `descricao_a`, `descricao_b` (nunca `rotulo`) e o
  corpo da chamada é só uma mensagem `user` mais os parâmetros do YAML (allowlist);
- a chave, a URL do recurso e os cabeçalhos nunca são gravados (nem em log, JSONL, JSON ou exceção);
  as credenciais vêm só das variáveis de ambiente, lidas no momento da chamada;
- cada chamada vira uma linha de JSONL (só acrescenta); a retomada pula o que já foi respondido e
  recusa se o `hash_config` mudou; o gasto é somado de todos os JSONL e para no teto;
- o teste só roda com o limiar congelado (ou a priori) e nunca sobrescreve a predição.

O cliente HTTP é injetável (como o 05): os testes usam um cliente falso e nunca tocam a rede.
Quem executa as chamadas pagas é o autor, no próprio terminal.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import logging
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

METODO = "gpt_6_luna"
FATIA = "produto_produto"
VARIAVEIS = {
    "chave": "TCC_GERADOR_API_KEY",
    "base_url": "TCC_GERADOR_BASE_URL",
    "deployment": "TCC_GERADOR_DEPLOYMENT",
}
CONFIG = Path("configs/baseline_llm_luna.yaml")
REGISTRO_AVALIACAO = Path("configs/congelamento_avaliacao.json")
REGISTRO = Path("configs/congelamento_baseline_externo_pxp_gpt_6_luna.json")
SCRIPT = Path("scripts/baseline_llm_luna.py")
PASTA_CHAMADAS = Path("resultados/baseline_llm")
PASTA_PREDICOES = Path("resultados/predicoes/externos")
PASTA_TREINO = Path("resultados/treino")
LIMIAR_CSV = PASTA_TREINO / "limiar_pxp_gpt_6_luna.csv"
COLUNAS_ENVIADAS = ("id_par", "descricao_a", "descricao_b")
# Par INVENTADO da chamada mínima (nenhum dado do projeto).
PAR_MINIMA = ("ARROZ BRANCO TIPO 1 PACOTE 5KG", "ARROZ BCO T1 PCT 5 KG")
# Passo -> max_completion_tokens da chamada mínima. O raciocínio ("thinking") do Luna deve ficar
# DESLIGADO: o esforço padrão da chamada mínima é "none" (`--effort`); se o deployment recusar,
# tente "minimal" e, por último, `omitir`, e registre o que valeu no pré-registro.
PASSOS_MINIMA: dict[int, int] = {1: 1, 2: 16, 3: 64}
ESFORCOS_MINIMA = ("none", "minimal", "low", "medium", "high", "omitir")
CHAVES_CORPO = frozenset(
    {
        "model", "messages", "n", "max_completion_tokens", "reasoning_effort", "seed",
        "logprobs", "top_logprobs",
    }
)  # fmt: skip
CHAVES_CONFIG = frozenset(
    {
        "versao", "metodo", "nome_exibicao", "deployment", "escolha_do_modelo", "template",
        "template_sha256", "chamada", "modo", "regra_limiar", "limiar_a_priori", "execucoes_a",
        "piloto", "fracao_minima_validas", "maximo_invalidas_global",
        "minimo_chamadas_para_parada_corrente", "precos_inferidos_por_1m", "teto_usd",
        "tentativas_max", "espera_inicial_s",
    }
)  # fmt: skip
COLUNAS_PREDICAO = (
    "id_par", "fatia", "conjunto", "metodo", "score", "tem_predicao", "limiar", "predicao",
    "hash_config",
)  # fmt: skip
N_VALIDACAO_ESPERADO = 1129

Transporte = Callable[[str, str, Mapping[str, str], bytes | None], tuple[int, bytes]]


class ErroLuna(RuntimeError):
    """Falha de configuração, credencial ou contrato (sem nunca incluir segredo)."""


class ErroDeRede(ErroLuna):
    """Falha de transporte (DNS, timeout, conexão): única que justifica nova tentativa."""


class ParadaDeSeguranca(ErroLuna):
    """Critério de parada do pré-registro (teto, inválidas, HTTP não recuperável)."""


def _script(nome: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nome, Path(__file__).resolve().parent / nome)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_MODULOS: dict[str, ModuleType] = {}


def f05() -> ModuleType:
    """O script 05 (carregado uma vez, só para ler as funções dele; não é editado)."""
    if "05" not in _MODULOS:
        _MODULOS["05"] = _script("05_finetuning.py")
    return _MODULOS["05"]


def harness() -> ModuleType:
    return f05()._harness()  # a mesma instância do 05/06


# ── config e pré-condições ──────────────────────────────────────────────────────────────────────


def carregar_config(caminho: Path) -> dict[str, Any]:
    """Lê e valida `configs/baseline_llm_luna.yaml`. Campos `null` (a confirmar) são aceitos aqui;
    as pré-condições de cada subcomando é que os exigem (`exigir_preenchidos`)."""

    def erro(msg: str) -> ErroLuna:
        return ErroLuna(f"{caminho}: {msg}")

    if not Path(caminho).is_file():
        raise erro("arquivo não existe")
    cfg = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise erro("o YAML deve ser um mapeamento")
    desconhecidas = sorted(set(cfg) - CHAVES_CONFIG)
    faltam = sorted(CHAVES_CONFIG - set(cfg))
    if desconhecidas or faltam:
        raise erro(f"chaves desconhecidas {desconhecidas}, faltando {faltam}")
    if cfg["metodo"] != METODO:
        raise erro(f"metodo deve ser {METODO!r}")
    if not isinstance(cfg["deployment"], str) or not cfg["deployment"].strip():
        raise erro("deployment deve ser texto não vazio")
    if cfg["modo"] not in (None, "c", "a"):
        raise erro("modo deve ser null, 'c' ou 'a'")
    if cfg["regra_limiar"] not in (None, "validacao_p2", "a_priori"):
        raise erro("regra_limiar deve ser null, 'validacao_p2' ou 'a_priori'")
    if cfg["regra_limiar"] == "validacao_p2" and cfg["modo"] == "a":
        raise erro(
            "regra_limiar 'validacao_p2' só existe no modo (c): em (a) não há score contínuo"
        )
    ch = cfg["chamada"]
    if not isinstance(ch, dict) or set(ch) != {
        "max_completion_tokens", "reasoning_effort", "seed", "top_logprobs"
    }:  # fmt: skip
        raise erro("chamada deve ter max_completion_tokens, reasoning_effort, seed, top_logprobs")
    mct = ch["max_completion_tokens"]
    if mct is not None and (not isinstance(mct, int) or isinstance(mct, bool) or mct < 1):
        raise erro("chamada.max_completion_tokens deve ser inteiro >= 1 ou null")
    if not isinstance(ch["top_logprobs"], int) or not 1 <= ch["top_logprobs"] <= 20:
        raise erro("chamada.top_logprobs deve estar em [1, 20]")
    if not 0.0 < float(cfg["limiar_a_priori"]) < 1.0:
        raise erro("limiar_a_priori deve estar em (0, 1)")
    if not isinstance(cfg["execucoes_a"], int) or cfg["execucoes_a"] < 1:
        raise erro("execucoes_a deve ser inteiro >= 1")
    precos = cfg["precos_inferidos_por_1m"]
    if not isinstance(precos, dict) or set(precos) != {"entrada", "saida"}:
        raise erro("precos_inferidos_por_1m deve ter entrada e saida")
    if any(float(v) <= 0 for v in precos.values()):
        raise erro("preços devem ser positivos")
    teto = cfg["teto_usd"]
    if teto is not None and float(teto) <= 0:
        raise erro("teto_usd deve ser positivo ou null")
    if not isinstance(cfg["tentativas_max"], int) or cfg["tentativas_max"] < 1:
        raise erro("tentativas_max deve ser inteiro >= 1")
    return cfg


def exigir_preenchidos(cfg: Mapping[str, Any], *campos: str) -> None:
    """Recusa a chamada paga enquanto algum campo "a confirmar" ainda for `null`."""
    ausentes = []
    for campo in campos:
        valor: Any = cfg
        for parte in campo.split("."):
            valor = valor[parte]
        if valor is None:
            ausentes.append(campo)
    if ausentes:
        raise ErroLuna(
            f"campos a confirmar ainda null em {CONFIG}: {ausentes} "
            "(preencha, registre a data na nota do pré-registro e rode de novo)."
        )


def carregar_template_conferido(raiz: Path, cfg: Mapping[str, Any]) -> dict[str, Any]:
    template = f05().carregar_template(Path(raiz) / cfg["template"])
    if template["sha256"] != cfg["template_sha256"]:
        raise ErroLuna(
            "o sha256 do template difere do pré-registrado "
            f"({template['sha256'][:12]}… != {str(cfg['template_sha256'])[:12]}…)."
        )
    return template


def hash_config(cfg: Mapping[str, Any], template: Mapping[str, Any], rotulo_modo: str) -> str:
    """Igual na validação e no teste do mesmo método (o teste exige o mesmo da validação)."""
    base = {
        "modo": rotulo_modo,
        "regra_limiar": cfg["regra_limiar"],
        "deployment": cfg["deployment"],
        "chamada": cfg["chamada"],
        "limiar_a_priori": cfg["limiar_a_priori"],
        "execucoes_a": cfg["execucoes_a"],
        "fracao_minima_validas": cfg["fracao_minima_validas"],
        "maximo_invalidas_global": cfg["maximo_invalidas_global"],
        "template_sha256": template["sha256"],
    }
    texto = json.dumps(base, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# ── barreira de rótulo e corpo da chamada ───────────────────────────────────────────────────────


def exigir_so_descricoes(pares: pd.DataFrame) -> pd.DataFrame:
    """Só `id_par`, `descricao_a`, `descricao_b` (nunca `rotulo` nem nada além)."""
    if set(pares.columns) != set(COLUNAS_ENVIADAS) or len(pares.columns) != len(COLUNAS_ENVIADAS):
        raise ErroLuna(
            f"os pares enviados devem ter exatamente as colunas {list(COLUNAS_ENVIADAS)} "
            f"(achadas: {sorted(map(str, pares.columns))}): o rótulo nunca sai da máquina."
        )
    if pares["id_par"].duplicated().any():
        raise ErroLuna("id_par duplicado nos pares enviados.")
    return pares[list(COLUNAS_ENVIADAS)].reset_index(drop=True)


def validar_corpo(corpo: Mapping[str, Any]) -> None:
    extras = sorted(set(corpo) - CHAVES_CORPO)
    if extras:
        raise ErroLuna(f"o corpo da chamada tem chaves fora da allowlist: {extras}")
    mensagens = corpo.get("messages")
    if (
        not isinstance(mensagens, list)
        or len(mensagens) != 1
        or set(mensagens[0]) != {"role", "content"}
        or mensagens[0]["role"] != "user"
    ):
        raise ErroLuna(
            "o corpo deve ter uma única mensagem `user` (sem system, ferramentas nem schema)."
        )


def montar_corpo(
    cfg: Mapping[str, Any],
    prompt: str,
    *,
    logprobs: bool,
    max_completion_tokens: int | None = None,
    reasoning_effort: str | None = None,
    usar_config: bool = True,
) -> dict[str, Any]:
    """Uma mensagem `user` com o prompt do Qwen. Os parâmetros vêm do YAML; a chamada mínima
    os sobrescreve (`usar_config=False`)."""
    ch = cfg["chamada"]
    corpo: dict[str, Any] = {
        "model": cfg["deployment"],
        "messages": [{"role": "user", "content": prompt}],
        "n": 1,
    }
    if usar_config:
        max_completion_tokens = ch["max_completion_tokens"]
        reasoning_effort = ch["reasoning_effort"]
        if ch["seed"] is not None:
            corpo["seed"] = ch["seed"]
    if max_completion_tokens is not None:
        corpo["max_completion_tokens"] = max_completion_tokens
    if reasoning_effort:
        corpo["reasoning_effort"] = reasoning_effort
    if logprobs:
        corpo["logprobs"] = True
        corpo["top_logprobs"] = ch["top_logprobs"]
    validar_corpo(corpo)
    return corpo


# ── cliente HTTP (injetável) ────────────────────────────────────────────────────────────────────


def transporte_urllib(timeout: float = 120.0) -> Transporte:
    """Transporte real (`urllib`, sem dependência nova). Não coberto por teste (rede). A exceção
    de rede nunca carrega a URL: só o nome da classe do erro."""

    def enviar(
        metodo: str, url: str, cabecalhos: Mapping[str, str], corpo: bytes | None
    ) -> tuple[int, bytes]:
        if not url.startswith("https://"):
            raise ErroLuna("a URL deve começar com https://.")
        req = urllib.request.Request(url, data=corpo, headers=dict(cabecalhos), method=metodo)  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()
        except OSError as exc:
            raise ErroDeRede(f"falha de rede ({type(exc).__name__})") from None

    return enviar


_AUTENTICACAO_PRIVADA = (
    Path(__file__).resolve().parent / "_plataforma_privada" / "autenticacao_gateway.py"
)


def _cabecalhos_de_autenticacao(chave: str) -> dict[str, str]:
    """Cabeçalhos da requisição ao gateway. O esquema de autenticação do gateway não é público:
    vem de `scripts/_plataforma_privada/autenticacao_gateway.py` (fora do git)."""
    if not _AUTENTICACAO_PRIVADA.is_file():
        raise NotImplementedError(
            "esquema de autenticação do gateway omitido do repositório público"
        )
    escopo: dict[str, Any] = {}
    exec(
        compile(
            _AUTENTICACAO_PRIVADA.read_text(encoding="utf-8"), str(_AUTENTICACAO_PRIVADA), "exec"
        ),
        escopo,
    )  # noqa: S102
    return dict(escopo["cabecalhos"](chave))


class ClienteLuna:
    """`POST {base}/chat/completions` (rota v1 do recurso, `.../openai/v1`). As credenciais são
    lidas do ambiente a cada chamada e nunca guardadas nem repassadas a log ou exceção."""

    def __init__(self, transporte: Transporte, ambiente: Mapping[str, str] | None = None):
        self._transporte = transporte
        self._ambiente = os.environ if ambiente is None else ambiente

    def _credenciais(self) -> tuple[str, str, str]:
        faltam = [nome for nome in VARIAVEIS.values() if not self._ambiente.get(nome, "").strip()]
        if faltam:
            raise ErroLuna(f"variáveis de ambiente ausentes ou vazias: {faltam}")
        chave = self._ambiente[VARIAVEIS["chave"]].strip()
        url = self._ambiente[VARIAVEIS["base_url"]].strip().rstrip("/")
        deployment = self._ambiente[VARIAVEIS["deployment"]].strip()
        if not url.startswith("https://") or any(c in url for c in " <>"):
            raise ErroLuna(f"{VARIAVEIS['base_url']} deve ser uma URL https:// sem placeholder.")
        if any(c in chave + deployment for c in "<>"):
            raise ErroLuna("chave ou deployment com placeholder (< >).")
        return chave, url, deployment

    def conferir_deployment(self, esperado: str) -> None:
        """O deployment do ambiente deve ser o pré-registrado (evita trocar para o `-BID`)."""
        if self._credenciais()[2] != esperado:
            raise ErroLuna(
                f"{VARIAVEIS['deployment']} difere do deployment pré-registrado ({esperado!r})."
            )

    def redigir(self, texto: str) -> str:
        """Troca chave e URL por `<redigido>` (para mensagens de erro da API)."""
        try:
            chave, url, _ = self._credenciais()
        except ErroLuna:
            return texto
        host = urllib.parse.urlsplit(url).netloc
        for segredo in (chave, url, url.removeprefix("https://"), host):
            if segredo:
                texto = texto.replace(segredo, "<redigido>")
        return texto

    def chat(self, corpo: Mapping[str, Any]) -> tuple[int, dict[str, Any]]:
        chave, url, _ = self._credenciais()
        validar_corpo(corpo)
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        cabecalhos = _cabecalhos_de_autenticacao(chave)
        status, bruto = self._transporte("POST", f"{url}/chat/completions", cabecalhos, dados)
        try:
            obj = json.loads(bruto)
        except ValueError:
            obj = None
        if not isinstance(obj, dict):
            obj = {"erro_bruto": self.redigir(bruto.decode("utf-8", "replace"))[:300]}
        return status, obj


# ── leitura da resposta, score e custo ──────────────────────────────────────────────────────────


def ler_resposta(obj: Mapping[str, Any]) -> dict[str, Any]:
    """Campos da resposta que o registro e o score usam (formato chat completions)."""
    escolhas = obj.get("choices")
    c0: Mapping[str, Any] = escolhas[0] if isinstance(escolhas, list) and escolhas else {}
    mensagem = c0.get("message") or {}
    conteudo = mensagem.get("content") if isinstance(mensagem, Mapping) else None
    conteudo = conteudo if isinstance(conteudo, str) else None
    uso_bruto = obj.get("usage")
    uso: Mapping[str, Any] = uso_bruto if isinstance(uso_bruto, Mapping) else {}
    detalhes_brutos = uso.get("completion_tokens_details")
    detalhes: Mapping[str, Any] = detalhes_brutos if isinstance(detalhes_brutos, Mapping) else {}
    lp = c0.get("logprobs")
    itens = lp.get("content") if isinstance(lp, Mapping) else None
    primeiro: Mapping[str, Any] = (
        itens[0] if isinstance(itens, list) and itens and isinstance(itens[0], Mapping) else {}
    )
    top = [
        [t.get("token"), t.get("logprob")]
        for t in (primeiro.get("top_logprobs") or [])
        if isinstance(t, Mapping)
    ]
    return {
        "modelo_devolvido": obj.get("model") if isinstance(obj.get("model"), str) else None,
        "conteudo": conteudo[:50] if conteudo is not None else None,
        "letra": conteudo if conteudo in ("A", "B") else None,
        "finish_reason": c0.get("finish_reason"),
        "prompt_tokens": uso.get("prompt_tokens"),
        "completion_tokens": uso.get("completion_tokens"),
        "reasoning_tokens": detalhes.get("reasoning_tokens"),
        "primeiro_token": primeiro.get("token"),
        "top_logprobs": top,
    }


def score_logprob(primeiro_token: object, top: Sequence[Sequence[Any]]) -> float | None:
    """P(A) renormalizada entre {A, B} no 1º token (tokens exatamente `A`/`B`, sem `strip`, como no
    Qwen). Letra ausente do top-N conta 0; nenhuma das duas, ou 1º token fora de A/B: sem score."""
    if primeiro_token not in ("A", "B"):
        return None
    prob = {"A": 0.0, "B": 0.0}
    for token, logprob in top:
        if token in prob and isinstance(logprob, int | float) and not math.isnan(logprob):
            prob[str(token)] += math.exp(logprob)
    total = prob["A"] + prob["B"]
    return prob["A"] / total if total > 0 else None


def custo_inferido(
    prompt_tokens: int, completion_tokens: int, precos: Mapping[str, float]
) -> float:
    """US$; os tokens de saída já incluem o raciocínio oculto."""
    return (
        prompt_tokens * float(precos["entrada"]) + completion_tokens * float(precos["saida"])
    ) / 1_000_000


# ── registro por chamada (JSONL) e gasto acumulado ──────────────────────────────────────────────


def ler_jsonl(caminho: Path) -> list[dict[str, Any]]:
    if not Path(caminho).is_file():
        return []
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    return [json.loads(linha) for linha in linhas if linha.strip()]


def anexar_jsonl(caminho: Path, registro: Mapping[str, Any]) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with Path(caminho).open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, sort_keys=True, ensure_ascii=False) + "\n")


def custo_acumulado(raiz: Path) -> float:
    """Gasto inferido somado de TODOS os JSONL (minima, piloto, validação e teste)."""
    total = 0.0
    for arquivo in sorted((Path(raiz) / PASTA_CHAMADAS).glob("chamadas_*.jsonl")):
        total += sum(float(r.get("custo_inferido") or 0.0) for r in ler_jsonl(arquivo))
    return total


def _agora() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def chamar_com_tentativas(
    cliente: ClienteLuna,
    corpo: Mapping[str, Any],
    cfg: Mapping[str, Any],
    dormir: Callable[[float], Any],
) -> tuple[int, float, int, dict[str, Any]]:
    """Tentativas só para falha de rede, 429 e 5xx, com espera exponencial. Devolve
    (tentativa, latência em s, status, corpo JSON); status 0 = falha de rede."""
    espera = float(cfg["espera_inicial_s"])
    maximo = int(cfg["tentativas_max"])
    for tentativa in range(1, maximo + 1):
        inicio = time.monotonic()
        try:
            status, obj = cliente.chat(corpo)
        except ErroDeRede as falha:
            status, obj = 0, {"erro_rede": str(falha)}
        latencia = time.monotonic() - inicio
        recuperavel = status in (0, 429) or status >= 500
        if status == 200 or not recuperavel or tentativa == maximo:
            return tentativa, latencia, status, obj
        dormir(espera)
        espera *= 2
    raise AssertionError("inalcançável")  # pragma: no cover


def resumo_do_erro(cliente: ClienteLuna, obj: Mapping[str, Any]) -> str:
    erro = obj.get("error")
    if isinstance(erro, Mapping):
        texto = f"{erro.get('code')}: {erro.get('message')}"
    else:
        texto = str(obj.get("erro_rede") or obj.get("erro_bruto") or "sem corpo de erro")
    return cliente.redigir(texto)[:300]


def registro_da_chamada(
    *,
    cfg: Mapping[str, Any],
    cliente: ClienteLuna,
    conjunto: str,
    id_par: str,
    execucao: int,
    prompt: str,
    corpo: Mapping[str, Any],
    template_sha256: str,
    hash_cfg: str,
    modo: str,
    resultado: tuple[int, float, int, dict[str, Any]],
) -> dict[str, Any]:
    tentativa, latencia, status, obj = resultado
    registro: dict[str, Any] = {
        "id_par": id_par,
        "conjunto": conjunto,
        "execucao": execucao,
        "timestamp": _agora(),
        "deployment": cfg["deployment"],
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "template_sha256": template_sha256,
        "hash_config": hash_cfg,
        "modo": modo,
        "params": {k: v for k, v in corpo.items() if k not in ("messages", "model")},
        "com_logprobs": bool(corpo.get("logprobs")),
        "latencia_s": round(latencia, 3),
        "tentativa": tentativa,
        "http_status": status,
        "erro": None,
        "custo_inferido": None,
    }
    if status == 200:
        resposta = ler_resposta(obj)
        registro.update(resposta)
        if not isinstance(resposta["prompt_tokens"], int) or not isinstance(
            resposta["completion_tokens"], int
        ):
            registro["erro"] = "resposta 200 sem `usage`: custo não mensurável"
        else:
            registro["custo_inferido"] = custo_inferido(
                resposta["prompt_tokens"],
                resposta["completion_tokens"],
                cfg["precos_inferidos_por_1m"],
            )
    else:
        registro["erro"] = resumo_do_erro(cliente, obj)
    return registro


def _valida(registro: Mapping[str, Any], modo: str) -> bool:
    if registro.get("http_status") != 200 or registro.get("erro"):
        return False
    if modo == "c":
        return (
            score_logprob(registro.get("primeiro_token"), registro.get("top_logprobs") or [])
            is not None
        )
    return registro.get("letra") is not None


def executar_chamadas(
    pares: pd.DataFrame,
    *,
    raiz: Path,
    cfg: Mapping[str, Any],
    template: Mapping[str, Any],
    cliente: ClienteLuna,
    caminho: Path,
    conjunto: str,
    modo: str,
    execucoes: int,
    hash_cfg: str,
    dormir: Callable[[float], Any] = time.sleep,
) -> list[dict[str, Any]]:
    """Uma chamada por (par, execução), com retomada e paradas do pré-registro. Devolve os
    registros bem-sucedidos (inclusive os de execuções anteriores)."""
    pares = exigir_so_descricoes(pares)
    exigir_preenchidos(cfg, "teto_usd", "chamada.max_completion_tokens")
    cliente.conferir_deployment(cfg["deployment"])
    existentes = ler_jsonl(caminho)
    divergentes = {r.get("hash_config") for r in existentes} - {hash_cfg}
    if divergentes:
        raise ErroLuna(f"{caminho.name} tem chamadas com outro hash_config: a config mudou.")
    boas = {(r["id_par"], r["execucao"]): r for r in existentes if r["http_status"] == 200}
    teto = float(cfg["teto_usd"])
    gasto = custo_acumulado(raiz)
    limite_invalidas = float(cfg["maximo_invalidas_global"])
    minimo_parada = int(cfg["minimo_chamadas_para_parada_corrente"])
    for execucao in range(1, execucoes + 1):
        for par in pares.itertuples(index=False):
            if (par.id_par, execucao) in boas:
                continue
            if gasto >= teto:
                raise ParadaDeSeguranca(f"teto de gasto atingido (US$ {gasto:.4f} >= {teto:.2f}).")
            prompt = f05().formatar_par(template, par.descricao_a, par.descricao_b)
            corpo = montar_corpo(cfg, prompt, logprobs=(modo == "c"))
            resultado = chamar_com_tentativas(cliente, corpo, cfg, dormir)
            registro = registro_da_chamada(
                cfg=cfg, cliente=cliente, conjunto=conjunto, id_par=str(par.id_par),
                execucao=execucao, prompt=prompt, corpo=corpo,
                template_sha256=str(template["sha256"]), hash_cfg=hash_cfg, modo=modo,
                resultado=resultado,
            )  # fmt: skip
            anexar_jsonl(caminho, registro)
            gasto += float(registro["custo_inferido"] or 0.0)
            if registro["http_status"] != 200 or registro["erro"]:
                raise ParadaDeSeguranca(
                    f"HTTP {registro['http_status']}: {registro['erro']} "
                    f"(par {par.id_par}, execução {execucao}). Nada mais foi chamado."
                )
            boas[(registro["id_par"], execucao)] = registro
            invalidas = sum(1 for r in boas.values() if not _valida(r, modo))
            if len(boas) >= minimo_parada and invalidas / len(boas) > limite_invalidas:
                raise ParadaDeSeguranca(
                    f"{invalidas} de {len(boas)} respostas inválidas "
                    f"(> {limite_invalidas:.0%}): prompt, parâmetro ou deployment errados?"
                )
    return list(boas.values())


# ── score por par ───────────────────────────────────────────────────────────────────────────────


def pontuar(
    modo: str,
    registros: Sequence[Mapping[str, Any]],
    ids: Sequence[str],
    cfg: Mapping[str, Any],
    template: Mapping[str, Any],
) -> pd.DataFrame:
    """`id_par, score, tem_predicao, ...` na ordem dos ids. (c): P(A) por logprob (1 execução).
    (a): fração de A nas `execucoes_a` execuções, pela `pontuar_amostragem` do 05."""
    ids = [str(i) for i in ids]
    por_chave = {(r["id_par"], r["execucao"]): r for r in registros}
    if modo == "a":
        k = int(cfg["execucoes_a"])
        linhas = []
        for (id_par, execucao), r in por_chave.items():
            linhas.append(
                {
                    "id": id_par,
                    "sample_index": execucao - 1,
                    "model_answer": r.get("conteudo"),
                    "error_message": "",
                }
            )
        saida = pd.DataFrame(
            linhas, columns=["id", "sample_index", "model_answer", "error_message"]
        )
        return f05().pontuar_amostragem(
            saida, ids, k=k, fracao_minima=float(cfg["fracao_minima_validas"]),
            maximo_invalidas=float(cfg["maximo_invalidas_global"]),
            letra_match=template["rotulos"]["match"],
            letra_nao_match=template["rotulos"]["nao_match"],
        )  # fmt: skip
    scores: list[float] = []
    for id_par in ids:
        unico = por_chave.get((id_par, 1))
        s = (
            score_logprob(unico.get("primeiro_token"), unico.get("top_logprobs") or [])
            if unico is not None
            else None
        )
        scores.append(float("nan") if s is None else s)
    tabela = pd.DataFrame({"id_par": ids, "score": scores})
    tabela["tem_predicao"] = ~tabela["score"].isna()
    invalidas = 1.0 - float(tabela["tem_predicao"].sum()) / len(ids)
    if invalidas > float(cfg["maximo_invalidas_global"]) + 1e-12:
        raise ErroLuna(
            f"respostas sem score: {invalidas:.1%} > {float(cfg['maximo_invalidas_global']):.1%}."
        )
    return tabela


def tabela_predicoes(
    pontuados: pd.DataFrame, conjunto: str, limiar: float, hash_cfg: str
) -> pd.DataFrame:
    tem = pontuados["tem_predicao"].to_numpy(dtype=bool)
    score = pontuados["score"].to_numpy(dtype=float)
    return pd.DataFrame(
        {
            "id_par": pontuados["id_par"].to_numpy(),
            "fatia": FATIA,
            "conjunto": conjunto,
            "metodo": METODO,
            "score": score,
            "tem_predicao": tem,
            "limiar": float(limiar),
            "predicao": tem & (score >= limiar),
            "hash_config": hash_cfg,
        }
    )


def validar_predicoes_externas(predicoes: pd.DataFrame, ids: Sequence[str]) -> None:
    """Contrato do harness para um método FORA de `METODOS_VALIDOS`: confere `metodo`, e valida o
    resto com o próprio `harness.validar_predicoes` (com um nome de método válido no lugar, só
    para passar o vocabulário). O 06 importa esta função para ler o parquet do Luna."""
    if (predicoes["metodo"] != METODO).any():
        raise ValueError(f"metodo deve ser {METODO!r} em todas as linhas.")
    harness().validar_predicoes(predicoes.assign(metodo="llama_zero_shot"), ids)


def caminho_predicoes(raiz: Path, conjunto: str) -> Path:
    if conjunto not in ("validacao", "teste"):
        raise ValueError("conjunto deve ser validacao ou teste.")
    return Path(raiz) / PASTA_PREDICOES / f"{FATIA}_{conjunto}_{METODO}.parquet"


def gravar_predicoes_externas(predicoes: pd.DataFrame, ids: Sequence[str], caminho: Path) -> None:
    """Valida e grava ordenado por id_par; nunca sobrescreve (um número, uma vez)."""
    validar_predicoes_externas(predicoes, ids)
    if caminho.exists():
        raise FileExistsError(f"{caminho} já existe (um número, uma vez).")
    tabela = predicoes[list(COLUNAS_PREDICAO)].sort_values("id_par").reset_index(drop=True)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        tabela.to_parquet(temporario, index=False)
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def _gravar_json(caminho: Path, obj: Any) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(f".{caminho.name}.tmp")
    try:
        temporario.write_text(
            json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        os.replace(temporario, caminho)
    finally:
        temporario.unlink(missing_ok=True)


def _sha_arquivo(caminho: Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def _resumo_de_empates(pontuados: pd.DataFrame) -> tuple[int, int]:
    scores = pontuados.loc[pontuados["tem_predicao"], "score"]
    if scores.empty:
        return 0, 0
    contagem = scores.value_counts()
    return int(len(contagem)), int(contagem.max())


def resumo_das_chamadas(registros: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Tokens, custo, inválidas, finish reasons e latência (só números, sem segredo)."""
    boas = [r for r in registros if r.get("http_status") == 200]

    def media(campo: str) -> float | None:
        valores = [r[campo] for r in boas if isinstance(r.get(campo), int | float)]
        return float(np.mean(valores)) if valores else None

    finish: dict[str, int] = {}
    for r in boas:
        chave = str(r.get("finish_reason"))
        finish[chave] = finish.get(chave, 0) + 1
    custo = float(sum(float(r.get("custo_inferido") or 0.0) for r in registros))
    return {
        "n_chamadas": len(registros),
        "n_http_200": len(boas),
        "n_com_erro": len(registros) - len(boas),
        "prompt_tokens_medio": media("prompt_tokens"),
        "completion_tokens_medio": media("completion_tokens"),
        "reasoning_tokens_medio": media("reasoning_tokens"),
        "latencia_media_s": media("latencia_s"),
        "finish_reasons": finish,
        "custo_inferido_usd": custo,
        "custo_por_chamada_usd": custo / len(boas) if boas else None,
        "modelos_devolvidos": sorted(
            {str(r["modelo_devolvido"]) for r in boas if r.get("modelo_devolvido")}
        ),
    }


# ── subcomandos ─────────────────────────────────────────────────────────────────────────────────


def minima(
    raiz: Path,
    cfg: Mapping[str, Any],
    cliente: ClienteLuna,
    passo: int,
    *,
    effort: str = "none",
    dormir: Callable[[float], Any] = time.sleep,
) -> dict[str, Any]:
    """Uma chamada com o par INVENTADO (nenhum dado do projeto) e os parâmetros do passo do
    desenho. Não aborta em erro de parâmetro: o erro redigido é o resultado (diz o que o
    deployment recusa). Soma ao gasto; respeita o teto se ele já estiver preenchido."""
    if passo not in PASSOS_MINIMA:
        raise ErroLuna(f"passo deve ser um de {sorted(PASSOS_MINIMA)}.")
    template = carregar_template_conferido(raiz, cfg)
    cliente.conferir_deployment(cfg["deployment"])
    if cfg["teto_usd"] is not None and custo_acumulado(raiz) >= float(cfg["teto_usd"]):
        raise ParadaDeSeguranca("teto de gasto atingido.")
    tokens = PASSOS_MINIMA[passo]
    if effort not in ESFORCOS_MINIMA:
        raise ErroLuna(f"effort deve ser um de {list(ESFORCOS_MINIMA)}.")
    prompt = f05().formatar_par(template, *PAR_MINIMA)
    corpo = montar_corpo(
        cfg, prompt, logprobs=True, max_completion_tokens=tokens,
        reasoning_effort=None if effort == "omitir" else effort, usar_config=False,
    )  # fmt: skip
    resultado = chamar_com_tentativas(cliente, corpo, cfg, dormir)
    registro = registro_da_chamada(
        cfg=cfg, cliente=cliente, conjunto="minima", id_par="minima", execucao=passo,
        prompt=prompt, corpo=corpo, template_sha256=str(template["sha256"]),
        hash_cfg="minima", modo="minima", resultado=resultado,
    )  # fmt: skip
    anexar_jsonl(Path(raiz) / PASTA_CHAMADAS / "chamadas_minima.jsonl", registro)
    return {
        k: registro.get(k)
        for k in (
            "http_status", "erro", "finish_reason", "letra", "conteudo", "primeiro_token",
            "prompt_tokens", "completion_tokens", "reasoning_tokens", "custo_inferido",
            "modelo_devolvido", "latencia_s", "tentativa", "params",
        )
    } | {"n_top_logprobs": len(registro.get("top_logprobs") or [])}  # fmt: skip


def amostrar_piloto(pares: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    ids = sorted(str(i) for i in pares["id_par"])
    if n > len(ids):
        raise ErroLuna(f"piloto pede {n} pares, mas só há {len(ids)}.")
    escolhidos = {str(i) for i in np.random.default_rng(seed).choice(ids, size=n, replace=False)}
    return (
        pares[pares["id_par"].astype(str).isin(escolhidos)]
        .sort_values("id_par")
        .reset_index(drop=True)
    )


def decidir_modo(metricas: Mapping[str, Any], limite: float) -> str:
    """Árvore pré-registrada: (c) com logprobs utilizáveis; senão (a) com A/B; senão parar."""
    if (
        metricas["com_logprobs"]
        and metricas["frac_primeiro_token_ab"] >= limite
        and metricas["frac_ab_no_top"] >= limite
    ):
        return "c"
    if metricas["frac_letra_valida"] >= limite:
        return "a"
    return "parar"


def resumir_piloto(
    registros: Sequence[Mapping[str, Any]], cfg: Mapping[str, Any]
) -> dict[str, Any]:
    boas = [r for r in registros if r.get("http_status") == 200]
    n = max(len(boas), 1)
    com_lp = bool(boas) and all(r.get("com_logprobs") for r in boas)
    metricas: dict[str, Any] = {
        "com_logprobs": com_lp,
        "frac_letra_valida": sum(r.get("letra") is not None for r in boas) / n,
        "frac_primeiro_token_ab": sum(r.get("primeiro_token") in ("A", "B") for r in boas) / n,
        "frac_ab_no_top": sum(
            any(t in ("A", "B") for t, _ in (r.get("top_logprobs") or [])) for r in boas
        )
        / n,
        "frac_cortadas": sum(r.get("finish_reason") == "length" for r in boas) / n,
    }
    resumo = resumo_das_chamadas(registros) | metricas
    resumo["modo_sugerido"] = decidir_modo(metricas, float(cfg["piloto"]["limite_decisao"]))
    por_chamada = resumo["custo_por_chamada_usd"]
    if por_chamada is not None:
        resumo["projecao_usd"] = {
            "validacao_c_1129": por_chamada * N_VALIDACAO_ESPERADO,
            "teste_c_290": por_chamada * 290,
            "teste_a_870": por_chamada * 290 * int(cfg["execucoes_a"]),
        }
    return resumo


def piloto(
    raiz: Path,
    cfg: Mapping[str, Any],
    cliente: ClienteLuna,
    pares_validacao: pd.DataFrame,
    *,
    com_logprobs: bool = True,
    dormir: Callable[[float], Any] = time.sleep,
) -> dict[str, Any]:
    """Piloto de `piloto.n` pares da VALIDAÇÃO (seed fixa), nunca o teste. Decide (c)/(a)."""
    template = carregar_template_conferido(raiz, cfg)
    amostra = amostrar_piloto(
        exigir_so_descricoes(pares_validacao), int(cfg["piloto"]["n"]), int(cfg["piloto"]["seed"])
    )
    rotulo = "c" if com_logprobs else "a"
    registros = executar_chamadas(
        amostra, raiz=raiz, cfg=cfg, template=template, cliente=cliente,
        caminho=Path(raiz) / PASTA_CHAMADAS / f"chamadas_piloto_{rotulo}.jsonl",
        conjunto="validacao",
        modo=rotulo, execucoes=1, hash_cfg=hash_config(cfg, template, f"piloto_{rotulo}"),
        dormir=dormir,
    )  # fmt: skip
    resumo = resumir_piloto(registros, cfg)
    _gravar_json(Path(raiz) / PASTA_TREINO / f"piloto_pxp_gpt_6_luna_{rotulo}.json", resumo)
    return resumo


def validacao(
    raiz: Path,
    cfg: Mapping[str, Any],
    cliente: ClienteLuna,
    validacao_fn: Callable[[Path], Any] | None = None,
    *,
    dormir: Callable[[float], Any] = time.sleep,
) -> dict[str, Any]:
    """Só no modo (c) com `regra_limiar: validacao_p2`: roda os 1.129 pares da validação, escolhe o
    limiar pela regra P2 (a mesma dos outros métodos) e grava limiar, predições e importação."""
    exigir_preenchidos(cfg, "modo", "regra_limiar", "teto_usd", "chamada.max_completion_tokens")
    if cfg["modo"] != "c" or cfg["regra_limiar"] != "validacao_p2":
        raise ErroLuna("`validacao` só existe com modo 'c' e regra_limiar 'validacao_p2'.")
    h = harness()
    if (Path(raiz) / REGISTRO).exists():
        raise h.CongelamentoViolado(f"{REGISTRO.name} já existe: o limiar está congelado.")
    template = carregar_template_conferido(raiz, cfg)
    vi = (validacao_fn or f05().validacao_na_blocagem)(Path(raiz))
    pares = exigir_so_descricoes(vi.pares[list(COLUNAS_ENVIADAS)])
    ids = sorted(pares["id_par"].astype(str))
    hash_cfg = hash_config(cfg, template, "c")
    caminho = Path(raiz) / PASTA_CHAMADAS / "chamadas_validacao.jsonl"
    registros = executar_chamadas(
        pares, raiz=raiz, cfg=cfg, template=template, cliente=cliente, caminho=caminho,
        conjunto="validacao", modo="c", execucoes=1, hash_cfg=hash_cfg, dormir=dormir,
    )  # fmt: skip
    pontuados = pontuar("c", registros, ids, cfg, template)
    cfg_av = h.carregar_config_avaliacao(Path(raiz) / "configs" / "avaliacao.yaml")
    escolha, colunas = f05().escolher_limiar_do_modelo(pontuados, vi, cfg_av)
    limiar = float(escolha.limiar)
    linha = {
        "metodo": METODO,
        **colunas,
        "hash_config": hash_cfg,
        "dataset_id": f"remoto:{cfg['deployment']}",
        "sha256_saida": _sha_arquivo(caminho),
    }
    tabela_limiar = pd.DataFrame([linha])[f05().COLUNAS_LIMIAR]
    predicoes = tabela_predicoes(pontuados, "validacao", limiar, hash_cfg)
    gravar_predicoes_externas(predicoes, ids, caminho_predicoes(raiz, "validacao"))
    destino_limiar = Path(raiz) / LIMIAR_CSV
    destino_limiar.parent.mkdir(parents=True, exist_ok=True)
    tabela_limiar.to_csv(destino_limiar, index=False)
    distintos, maior = _resumo_de_empates(pontuados)
    resumo = resumo_das_chamadas(registros) | {
        "conjunto": "validacao", "n_ids": len(ids), "limiar": limiar, "hash_config": hash_cfg,
        "n_sem_predicao": int((~pontuados["tem_predicao"]).sum()),
        "n_scores_distintos": distintos, "maior_empate": maior,
    }  # fmt: skip
    _gravar_json(Path(raiz) / PASTA_TREINO / "importacao_pxp_validacao_gpt_6_luna.json", resumo)
    return resumo


def congelar(raiz: Path, data: str) -> Path:
    """Registro de congelamento do Luna (nome FORA do padrão `congelamento_avaliacao_pxp_*`, que o
    06 trata como método do harness). Encadeia o registro da avaliação sem alterá-lo. Recusa se já
    houver predição do teste."""
    raiz = Path(raiz)
    h = harness()
    cfg = carregar_config(raiz / CONFIG)
    exigir_preenchidos(cfg, "modo", "regra_limiar")
    h.verificar_congelamento(raiz / REGISTRO_AVALIACAO, raiz)
    if caminho_predicoes(raiz, "teste").exists():
        raise ErroLuna("congelar depois de ler o teste do Luna não congela nada.")
    insumos = {
        "registro_avaliacao": REGISTRO_AVALIACAO.as_posix(),
        "config": CONFIG.as_posix(),
        "template": str(cfg["template"]),
        "script": SCRIPT.as_posix(),
    }
    if cfg["regra_limiar"] == "validacao_p2":
        insumos |= {
            "limiar": LIMIAR_CSV.as_posix(),
            "importacao_validacao": (
                PASTA_TREINO / "importacao_pxp_validacao_gpt_6_luna.json"
            ).as_posix(),
            "predicoes_validacao": caminho_predicoes(Path("."), "validacao").as_posix(),
        }
    h.registrar_congelamento(raiz, insumos, raiz / REGISTRO, data)
    return raiz / REGISTRO


def teste(
    raiz: Path,
    cfg: Mapping[str, Any],
    cliente: ClienteLuna,
    pares_teste: pd.DataFrame,
    *,
    dormir: Callable[[float], Any] = time.sleep,
) -> dict[str, Any]:
    """Os 290 pares do teste, com o limiar congelado (ou a priori). Recusa sem o registro de
    congelamento íntegro e nunca sobrescreve a predição."""
    exigir_preenchidos(cfg, "modo", "regra_limiar", "teto_usd", "chamada.max_completion_tokens")
    h = harness()
    registro = Path(raiz) / REGISTRO
    h.verificar_congelamento(registro, Path(raiz))
    congelados = set(h.caminhos_congelados(registro).values())
    faltam = sorted(
        {CONFIG.as_posix(), SCRIPT.as_posix(), REGISTRO_AVALIACAO.as_posix()} - congelados
    )
    if faltam:
        raise h.CongelamentoViolado(f"{REGISTRO.name} não cobre: {faltam}")
    destino = caminho_predicoes(raiz, "teste")
    if destino.exists():
        raise FileExistsError(f"{destino} já existe (um número do teste, uma vez).")
    template = carregar_template_conferido(raiz, cfg)
    modo = str(cfg["modo"])
    hash_cfg = hash_config(cfg, template, modo)
    if cfg["regra_limiar"] == "validacao_p2":
        linha = pd.read_csv(Path(raiz) / LIMIAR_CSV).iloc[0]
        if linha["hash_config"] != hash_cfg:
            raise h.CongelamentoViolado(
                "hash_config do teste difere do congelado com o limiar (config, template ou "
                "parâmetros mudaram)."
            )
        limiar = float(linha["limiar_ponderado"])
    else:
        limiar = float(cfg["limiar_a_priori"])
    pares = exigir_so_descricoes(pares_teste)
    ids = sorted(pares["id_par"].astype(str))
    execucoes = int(cfg["execucoes_a"]) if modo == "a" else 1
    caminho = Path(raiz) / PASTA_CHAMADAS / "chamadas_teste.jsonl"
    registros = executar_chamadas(
        pares, raiz=raiz, cfg=cfg, template=template, cliente=cliente, caminho=caminho,
        conjunto="teste", modo=modo, execucoes=execucoes, hash_cfg=hash_cfg, dormir=dormir,
    )  # fmt: skip
    pontuados = pontuar(modo, registros, ids, cfg, template)
    predicoes = tabela_predicoes(pontuados, "teste", limiar, hash_cfg)
    gravar_predicoes_externas(predicoes, ids, destino)
    distintos, maior = _resumo_de_empates(pontuados)
    resumo = resumo_das_chamadas(registros) | {
        "conjunto": "teste", "n_ids": len(ids), "limiar": limiar,
        "regra_limiar": cfg["regra_limiar"],
        "hash_config": hash_cfg, "modo": modo, "execucoes": execucoes,
        "n_sem_predicao": int((~pontuados["tem_predicao"]).sum()),
        "n_scores_distintos": distintos, "maior_empate": maior,
        "sha256_chamadas": _sha_arquivo(caminho),
    }  # fmt: skip
    _gravar_json(Path(raiz) / PASTA_TREINO / "importacao_pxp_teste_gpt_6_luna.json", resumo)
    return resumo


def pares_do_teste(raiz: Path) -> pd.DataFrame:
    """Os pares do teste que podem sair da máquina: só `id_par`, `descricao_a`, `descricao_b`.
    O 05 já lê o teste sem o rótulo, mas devolve também `id_a` e `id_b`, que a barreira recusa."""
    bruto = f05().ler_teste_sem_rotulo(Path(raiz))
    return exigir_so_descricoes(bruto[list(COLUNAS_ENVIADAS)])


def resumo_geral(raiz: Path) -> dict[str, Any]:
    """Totais por arquivo de chamadas e gasto acumulado (nenhuma chamada)."""
    saida: dict[str, Any] = {}
    for arquivo in sorted((Path(raiz) / PASTA_CHAMADAS).glob("chamadas_*.jsonl")):
        saida[arquivo.stem] = resumo_das_chamadas(ler_jsonl(arquivo))
    saida["custo_acumulado_usd"] = custo_acumulado(raiz)
    return saida


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────


def _argumentos(argv: Sequence[str]) -> argparse.Namespace:
    pai = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    pai.add_argument("--raiz", type=Path, default=Path("."))
    pai.add_argument("--config", type=Path, default=None)
    sub = pai.add_subparsers(dest="comando", required=True)

    def pago(nome: str, ajuda: str) -> argparse.ArgumentParser:
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument(
            "--confirmo-gasto", action="store_true",
            help="obrigatório: este subcomando faz chamadas pagas à API",
        )  # fmt: skip
        return p

    m = pago("minima", "uma chamada com o par inventado (passo 1 a 4 do desenho)")
    m.add_argument("--passo", type=int, required=True, choices=sorted(PASSOS_MINIMA))
    m.add_argument(
        "--effort", choices=ESFORCOS_MINIMA, default="none",
        help="reasoning_effort enviado ('none' desliga o raciocínio; 'omitir' não envia)",
    )  # fmt: skip
    p = pago("piloto", "30 pares da validação; sugere (c) ou (a)")
    p.add_argument("--sem-logprobs", action="store_true", help="piloto do modo (a)")
    pago("validacao", "1.129 pares da validação (só modo c com limiar P2)")
    pago("teste", "290 pares do teste (exige registro de congelamento)")
    c = sub.add_parser("congelar", help="registra o congelamento (sem chamadas)")
    c.add_argument("--data", required=True, help="AAAA-MM-DD")
    sub.add_parser("resumo", help="gasto e totais dos JSONL (sem chamadas)")
    return pai.parse_args(list(argv))


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos(sys.argv[1:] if argv is None else argv)
    raiz = Path(args.raiz)
    caminho_cfg = args.config or (raiz / CONFIG)
    try:
        if args.comando == "resumo":
            print(json.dumps(resumo_geral(raiz), indent=2, ensure_ascii=False))
            return 0
        if args.comando == "congelar":
            print(congelar(raiz, args.data))
            return 0
        if not args.confirmo_gasto:
            raise ErroLuna("este subcomando faz chamadas pagas: passe --confirmo-gasto.")
        cfg = carregar_config(caminho_cfg)
        cliente = ClienteLuna(transporte_urllib())
        if args.comando == "minima":
            saida = minima(raiz, cfg, cliente, args.passo, effort=args.effort)
        elif args.comando == "piloto":
            vi = f05().validacao_na_blocagem(raiz)
            saida = piloto(
                raiz, cfg, cliente, vi.pares[list(COLUNAS_ENVIADAS)],
                com_logprobs=not args.sem_logprobs,
            )  # fmt: skip
        elif args.comando == "validacao":
            saida = validacao(raiz, cfg, cliente)
        else:
            saida = teste(raiz, cfg, cliente, pares_do_teste(raiz))
        print(json.dumps(saida, indent=2, ensure_ascii=False, default=str))
        return 0
    except ParadaDeSeguranca as falha:
        print(f"PARADA: {falha}", file=sys.stderr)
        return 3
    except ErroLuna as falha:
        print(f"ERRO: {falha}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
