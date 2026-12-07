"""
test_baseline_llm_luna.py — `scripts/baseline_llm_luna.py` com cliente HTTP falso (sem rede).

Cobre: barreira de rótulo, corpo da chamada (allowlist), vazamento de segredo, score por logprob e
por maioria, retomada, paradas (teto, inválidas, HTTP), contrato do parquet fora do vocabulário do
harness e o fluxo congelar -> teste (limiar a priori) e validação (limiar P2).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import yaml

_RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(
    not (_RAIZ / "configs" / "baseline_llm_luna.yaml").exists(),
    reason="a config do baseline externo não é pública",
)


def _carregar(nome: str):
    spec = importlib.util.spec_from_file_location(nome, _RAIZ / "scripts" / nome)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


L = _carregar("baseline_llm_luna.py")
L._cabecalhos_de_autenticacao = lambda chave: {  # o esquema real é privado
    "Authorization": f"Esquema-de-teste {chave}",
    "Content-Type": "application/json",
}

CHAVE = "chave-falsa-xyz123"
HOST = "recurso-falso.openai.azure.com"
AMBIENTE = {
    "TCC_GERADOR_API_KEY": CHAVE,
    "TCC_GERADOR_BASE_URL": f"https://{HOST}/api",
    "TCC_GERADOR_DEPLOYMENT": "gpt-6-luna",
}


# ── apoio ───────────────────────────────────────────────────────────────────────────────────────


def resposta(letra="A", pa=0.9, finish="stop", pt=100, ct=1, rt=0, com_lp=True, token=None):
    """Corpo de uma resposta 200 no formato chat completions."""
    import math

    primeiro = letra if token is None else token
    obj = {
        "model": "gpt-6-luna-2026-09-22",
        "choices": [
            {
                "index": 0,
                "finish_reason": finish,
                "message": {"role": "assistant", "content": letra},
            }
        ],
        "usage": {
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "completion_tokens_details": {"reasoning_tokens": rt},
        },
    }
    if com_lp:
        obj["choices"][0]["logprobs"] = {
            "content": [
                {
                    "token": primeiro,
                    "logprob": math.log(pa if primeiro == "A" else 1 - pa),
                    "top_logprobs": [
                        {"token": "A", "logprob": math.log(pa)},
                        {"token": "B", "logprob": math.log(1 - pa)},
                    ],
                }
            ]
        }
    return 200, obj


class Falso:
    """Transporte falso: guarda tudo o que seria enviado e responde pela `politica`."""

    def __init__(self, politica=None):
        self.politica = politica or (lambda corpo, n: resposta())
        self.enviados: list[tuple[str, dict, dict]] = []

    def __call__(self, metodo, url, cabecalhos, corpo):
        assert metodo == "POST"
        dados = json.loads(corpo)
        self.enviados.append((url, dict(cabecalhos), dados))
        status, obj = self.politica(dados, len(self.enviados))
        return status, json.dumps(obj).encode("utf-8")


def cliente(politica=None):
    transporte = Falso(politica)
    return L.ClienteLuna(transporte, AMBIENTE), transporte


def config(**sobrepor):
    cfg = yaml.safe_load((_RAIZ / "configs" / "baseline_llm_luna.yaml").read_text(encoding="utf-8"))
    cfg["chamada"].update({"max_completion_tokens": 5, "reasoning_effort": "minimal"})
    cfg.update({"teto_usd": 1.0, "modo": "c", "regra_limiar": "a_priori"})
    cfg.update({"tentativas_max": 3, "espera_inicial_s": 2.0})  # independe do YAML real
    cfg["minimo_chamadas_para_parada_corrente"] = 5
    for k, v in sobrepor.items():
        cfg[k] = v
    return cfg


def pares(n=6):
    return pd.DataFrame(
        {
            "id_par": [f"p{i:02d}" for i in range(n)],
            "descricao_a": [f"ARROZ TIPO {i} 5KG" for i in range(n)],
            "descricao_b": [f"ARROZ T{i} PCT 5 KG" for i in range(n)],
        }
    )


@pytest.fixture
def raiz(tmp_path):
    """Raiz mínima: config e template reais, registro da avaliação de mentira, o próprio script."""
    (tmp_path / "configs").mkdir()
    shutil.copy(_RAIZ / "configs" / "template_prompt_pxp.yaml", tmp_path / "configs")
    (tmp_path / "scripts").mkdir()
    shutil.copy(_RAIZ / "scripts" / "baseline_llm_luna.py", tmp_path / "scripts")
    (tmp_path / "dummy.txt").write_text("insumo", encoding="utf-8")
    L.harness().registrar_congelamento(
        tmp_path, {"dummy": "dummy.txt"}, tmp_path / L.REGISTRO_AVALIACAO, "2026-12-04"
    )
    return tmp_path


def gravar_config(raiz, cfg):
    caminho = raiz / L.CONFIG
    caminho.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=True), encoding="utf-8")
    return caminho


def template(raiz, cfg):
    return L.carregar_template_conferido(raiz, cfg)


# ── config e pré-condições ──────────────────────────────────────────────────────────────────────


def test_config_real_carrega_com_teto_raciocinio_desligado_e_parametros_da_chamada_minima():
    cfg = L.carregar_config(_RAIZ / "configs" / "baseline_llm_luna.yaml")
    assert cfg["deployment"] == "gpt-6-luna"
    # decididos após o piloto (2026-12-06): logprobs saturados -> modo (a), limiar 0,5 a priori
    assert cfg["modo"] == "a" and cfg["regra_limiar"] == "a_priori"
    assert cfg["execucoes_a"] == 3 and cfg["limiar_a_priori"] == 0.5
    assert cfg["teto_usd"] == 5  # decisão do autor, 2026-12-04
    assert cfg["chamada"]["reasoning_effort"] == "none"  # raciocínio desligado
    assert cfg["chamada"]["max_completion_tokens"] == 16  # chamada mínima, 2026-12-06
    assert cfg["chamada"]["top_logprobs"] == 5  # limite da API do deployment
    assert cfg["chamada"]["seed"] is None  # não testado; omitido
    assert "temperature" not in cfg["chamada"]


def test_template_do_yaml_e_o_mesmo_do_qwen():
    cfg = L.carregar_config(_RAIZ / "configs" / "baseline_llm_luna.yaml")
    t = L.carregar_template_conferido(_RAIZ, cfg)
    assert t["sha256"] == cfg["template_sha256"]
    registro = json.loads(
        (_RAIZ / "configs" / "congelamento_avaliacao_pxp_llama_zero_shot.json").read_text()
    )
    assert registro["insumos"]["template"]["sha256"] == cfg["template_sha256"]


def test_chamada_paga_recusa_campo_null(raiz):
    cfg = config(teto_usd=None)
    c, _ = cliente()
    with pytest.raises(L.ErroLuna, match="teto_usd"):
        L.executar_chamadas(
            pares(1), raiz=raiz, cfg=cfg, template=template(raiz, cfg), cliente=c,
            caminho=raiz / "x.jsonl", conjunto="teste", modo="c", execucoes=1, hash_cfg="h",
        )  # fmt: skip


def test_config_invalida_falha_alto(tmp_path):
    base = config()
    caminho = tmp_path / "c.yaml"
    for chave, valor in (("modo", "x"), ("regra_limiar", "y"), ("execucoes_a", 0)):
        caminho.write_text(yaml.safe_dump({**base, chave: valor}), encoding="utf-8")
        with pytest.raises(L.ErroLuna):
            L.carregar_config(caminho)
    caminho.write_text(yaml.safe_dump({**base, "modo": "a", "regra_limiar": "validacao_p2"}))
    with pytest.raises(L.ErroLuna, match="só existe no modo"):
        L.carregar_config(caminho)
    caminho.write_text(yaml.safe_dump({**base, "intrusa": 1}), encoding="utf-8")
    with pytest.raises(L.ErroLuna, match="desconhecidas"):
        L.carregar_config(caminho)


# ── barreira de rótulo e corpo ──────────────────────────────────────────────────────────────────


def test_barreira_recusa_rotulo_e_colunas_extras():
    ok = pares(2)
    assert list(L.exigir_so_descricoes(ok).columns) == list(L.COLUNAS_ENVIADAS)
    with pytest.raises(L.ErroLuna, match="rótulo"):
        L.exigir_so_descricoes(ok.assign(rotulo="match"))
    with pytest.raises(L.ErroLuna):
        L.exigir_so_descricoes(ok.drop(columns=["descricao_b"]))
    with pytest.raises(L.ErroLuna, match="duplicado"):
        L.exigir_so_descricoes(pd.concat([ok, ok]))


def test_corpo_so_tem_uma_mensagem_user_e_nenhum_parametro_extra(raiz):
    cfg = config()
    t = template(raiz, cfg)
    prompt = L.f05().formatar_par(t, "A1", "B1")
    corpo = L.montar_corpo(cfg, prompt, logprobs=True)
    assert corpo["messages"] == [{"role": "user", "content": prompt}]
    assert corpo["model"] == "gpt-6-luna" and corpo["n"] == 1
    assert corpo["logprobs"] is True and corpo["top_logprobs"] == 5
    assert corpo["max_completion_tokens"] == 5 and corpo["reasoning_effort"] == "minimal"
    assert "temperature" not in corpo and "seed" not in corpo
    sem = L.montar_corpo(cfg, prompt, logprobs=False)
    assert "logprobs" not in sem and "top_logprobs" not in sem
    with pytest.raises(L.ErroLuna, match="allowlist"):
        L.validar_corpo({**corpo, "temperature": 0})
    with pytest.raises(L.ErroLuna, match="única mensagem"):
        L.validar_corpo(
            {**corpo, "messages": [{"role": "system", "content": "x"}] + corpo["messages"]}
        )


def test_seed_so_vai_se_estiver_no_yaml(raiz):
    cfg = config()
    cfg["chamada"]["seed"] = 42
    corpo = L.montar_corpo(cfg, "p", logprobs=False)
    assert corpo["seed"] == 42


# ── score ───────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("primeiro", "top", "esperado"),
    [
        ("A", [["A", -0.1054], ["B", -2.3026]], 0.9 / (0.9 + 0.1) * 1.0),
        ("B", [["A", -2.3026], ["B", -0.1054]], 0.1),
        ("A", [["A", -0.5]], 1.0),  # B ausente do top-N conta 0
        ("B", [["B", -0.5], ["C", -1.0]], 0.0),  # A ausente
        (" A", [["A", -0.1], ["B", -2.0]], None),  # 1º token com espaço: sem strip, inválido
        ("C", [["A", -0.1], ["B", -2.0]], None),
        ("A", [["C", -0.1]], None),  # nenhuma das duas no top
        ("A", [], None),
    ],
)
def test_score_logprob(primeiro, top, esperado):
    s = L.score_logprob(primeiro, top)
    if esperado is None:
        assert s is None
    else:
        assert s == pytest.approx(esperado, abs=1e-3)


def test_custo_inferido_conta_tokens_de_saida_com_raciocinio():
    precos = {"entrada": 1.10, "saida": 6.60}
    assert L.custo_inferido(1_000_000, 0, precos) == pytest.approx(1.10)
    assert L.custo_inferido(0, 1_000_000, precos) == pytest.approx(6.60)


def test_ler_resposta_extrai_tokens_de_raciocinio_e_top():
    _, obj = resposta(letra="B", pa=0.2, rt=7, ct=9, pt=123)
    r = L.ler_resposta(obj)
    assert (r["letra"], r["finish_reason"], r["reasoning_tokens"]) == ("B", "stop", 7)
    assert (r["prompt_tokens"], r["completion_tokens"]) == (123, 9)
    assert r["modelo_devolvido"] == "gpt-6-luna-2026-09-22" and len(r["top_logprobs"]) == 2
    vazio = L.ler_resposta({"choices": []})
    assert vazio["letra"] is None and vazio["top_logprobs"] == []
    com_texto = L.ler_resposta(resposta(letra="A resposta é A")[1])
    assert com_texto["letra"] is None  # exatamente A ou B, sem strip


# ── chamadas, retomada e paradas ────────────────────────────────────────────────────────────────


def rodar(
    raiz, cfg, c, ps=None, conjunto="teste", modo="c", execucoes=1, hash_cfg="h", dormir=None
):
    return L.executar_chamadas(
        ps if ps is not None else pares(), raiz=raiz, cfg=cfg, template=template(raiz, cfg),
        cliente=c, caminho=raiz / L.PASTA_CHAMADAS / f"chamadas_{conjunto}.jsonl",
        conjunto=conjunto, modo=modo, execucoes=execucoes, hash_cfg=hash_cfg,
        dormir=dormir or (lambda s: None),
    )  # fmt: skip


def test_nenhum_corpo_enviado_tem_rotulo_nem_segredo(raiz):
    cfg = config()
    c, transporte = cliente()
    ps = pares().assign(rotulo="match")  # o rótulo existe no DataFrame de origem...
    rodar(raiz, cfg, c, ps=ps[list(L.COLUNAS_ENVIADAS)])
    assert len(transporte.enviados) == 6
    for url, cabecalhos, corpo in transporte.enviados:
        assert url == f"https://{HOST}/api/chat/completions"
        assert cabecalhos["Authorization"] == f"Esquema-de-teste {CHAVE}"
        texto = json.dumps(corpo)
        assert "rotulo" not in texto and "nao_match" not in texto
        assert CHAVE not in texto and HOST not in texto
        assert set(corpo) <= L.CHAVES_CORPO
    with pytest.raises(L.ErroLuna, match="rótulo"):  # ...mas a barreira barra o DataFrame cheio
        rodar(raiz, cfg, c, ps=ps, conjunto="outro")


def test_jsonl_tem_um_registro_por_chamada_sem_segredo(raiz):
    cfg = config()
    c, _ = cliente()
    rodar(raiz, cfg, c)
    linhas = L.ler_jsonl(raiz / L.PASTA_CHAMADAS / "chamadas_teste.jsonl")
    assert len(linhas) == 6
    r = linhas[0]
    for campo in (
        "id_par", "conjunto", "execucao", "timestamp", "deployment", "prompt_sha256",
        "template_sha256", "hash_config", "params", "prompt_tokens", "completion_tokens",
        "reasoning_tokens", "finish_reason", "letra", "top_logprobs", "latencia_s", "tentativa",
        "custo_inferido", "modelo_devolvido",
    ):  # fmt: skip
        assert campo in r, campo
    assert r["custo_inferido"] == pytest.approx((100 * 1.10 + 1 * 6.60) / 1e6)
    bruto = (raiz / L.PASTA_CHAMADAS / "chamadas_teste.jsonl").read_text()
    assert CHAVE not in bruto and HOST not in bruto and "Esquema-de-teste" not in bruto


def test_retomada_pula_o_que_ja_foi_respondido(raiz):
    cfg = config()
    c, transporte = cliente()
    rodar(raiz, cfg, c, ps=pares(3))
    assert len(transporte.enviados) == 3
    rodar(raiz, cfg, c, ps=pares(6))
    assert len(transporte.enviados) == 6  # só os 3 novos
    assert len(L.ler_jsonl(raiz / L.PASTA_CHAMADAS / "chamadas_teste.jsonl")) == 6


def test_retomada_recusa_hash_config_diferente(raiz):
    cfg = config()
    c, _ = cliente()
    rodar(raiz, cfg, c, ps=pares(2), hash_cfg="h1")
    with pytest.raises(L.ErroLuna, match="hash_config"):
        rodar(raiz, cfg, c, ps=pares(4), hash_cfg="h2")


def test_429_e_5xx_tem_nova_tentativa_com_espera_exponencial(raiz):
    cfg = config()
    esperas: list[float] = []

    def politica(corpo, n):
        if n == 1:
            return 429, {"error": {"code": "429", "message": "rate limit"}}
        if n == 2:
            return 503, {"error": {"code": "503", "message": "indisponível"}}
        return resposta()

    c, transporte = cliente(politica)
    rodar(raiz, cfg, c, ps=pares(1), dormir=esperas.append)
    assert len(transporte.enviados) == 3 and esperas == [2.0, 4.0]
    r = L.ler_jsonl(raiz / L.PASTA_CHAMADAS / "chamadas_teste.jsonl")[0]
    assert r["tentativa"] == 3 and r["http_status"] == 200


def test_http_401_para_na_hora_sem_vazar_a_chave_nem_a_url(raiz):
    cfg = config()

    def politica(corpo, n):
        return 401, {"error": {"code": "401", "message": f"bad key {CHAVE} at https://{HOST}/x"}}

    c, transporte = cliente(politica)
    with pytest.raises(L.ParadaDeSeguranca) as falha:
        rodar(raiz, cfg, c)
    assert len(transporte.enviados) == 1  # sem tentativa nem chamada seguinte
    assert CHAVE not in str(falha.value) and HOST not in str(falha.value)
    bruto = (raiz / L.PASTA_CHAMADAS / "chamadas_teste.jsonl").read_text()
    assert CHAVE not in bruto and HOST not in bruto and "<redigido>" in bruto


def test_para_no_teto_de_gasto(raiz):
    cfg = config(teto_usd=0.0003)  # cada chamada custa ~US$ 0,000117
    c, transporte = cliente()
    with pytest.raises(L.ParadaDeSeguranca, match="teto"):
        rodar(raiz, cfg, c)
    assert len(transporte.enviados) == 3  # 3 chamadas somam 0,00035 >= teto


def test_gasto_e_somado_entre_arquivos(raiz):
    cfg = config(teto_usd=0.0002)
    L.anexar_jsonl(raiz / L.PASTA_CHAMADAS / "chamadas_piloto.jsonl", {"custo_inferido": 0.00015})
    c, transporte = cliente()
    with pytest.raises(L.ParadaDeSeguranca, match="teto"):
        rodar(raiz, cfg, c)
    assert len(transporte.enviados) == 1
    assert L.custo_acumulado(raiz) > 0.0002


def test_para_com_mais_de_5_por_cento_de_invalidas(raiz):
    cfg = config()

    def politica(corpo, n):
        return resposta(token=" A") if n >= 2 else resposta()  # 1º token com espaço: inválido

    c, transporte = cliente(politica)
    with pytest.raises(L.ParadaDeSeguranca, match="inválidas"):
        rodar(raiz, cfg, c, ps=pares(20))
    assert len(transporte.enviados) < 20  # parou antes do fim (após o mínimo corrente)


def test_resposta_200_sem_usage_para(raiz):
    cfg = config()
    c, _ = cliente(lambda corpo, n: (200, {"choices": [{"message": {"content": "A"}}]}))
    with pytest.raises(L.ParadaDeSeguranca, match="usage"):
        rodar(raiz, cfg, c, ps=pares(1))


def test_deployment_do_ambiente_precisa_ser_o_preregistrado(raiz):
    cfg = config()
    c = L.ClienteLuna(Falso(), {**AMBIENTE, "TCC_GERADOR_DEPLOYMENT": "gpt-6-luna-BID"})
    with pytest.raises(L.ErroLuna, match="pré-registrado"):
        rodar(raiz, cfg, c, ps=pares(1))


def test_ambiente_incompleto_so_cita_nomes_nunca_valores():
    c = L.ClienteLuna(Falso(), {"TCC_GERADOR_API_KEY": CHAVE})
    with pytest.raises(L.ErroLuna) as falha:
        c.chat({"model": "m", "messages": [{"role": "user", "content": "x"}]})
    assert "TCC_GERADOR_BASE_URL" in str(falha.value) and CHAVE not in str(falha.value)
    c2 = L.ClienteLuna(Falso(), {**AMBIENTE, "TCC_GERADOR_BASE_URL": "http://inseguro"})
    with pytest.raises(L.ErroLuna, match="https"):
        c2.chat({"model": "m", "messages": [{"role": "user", "content": "x"}]})


# ── pontuação ───────────────────────────────────────────────────────────────────────────────────


def test_pontuar_modo_c_usa_logprob_e_marca_sem_predicao(raiz):
    cfg = config(maximo_invalidas_global=0.5)
    t = template(raiz, cfg)
    regs = [
        {"id_par": "p00", "execucao": 1, "primeiro_token": "A",
         "top_logprobs": [["A", -0.1], ["B", -2.3]]},
        {"id_par": "p01", "execucao": 1, "primeiro_token": "B",
         "top_logprobs": [["A", -2.3], ["B", -0.1]]},
        {"id_par": "p02", "execucao": 1, "primeiro_token": "C", "top_logprobs": []},
    ]  # fmt: skip
    tab = L.pontuar("c", regs, ["p00", "p01", "p02", "p03"], cfg, t).set_index("id_par")
    assert tab.loc["p00", "score"] > 0.5 > tab.loc["p01", "score"]
    assert list(tab["tem_predicao"]) == [True, True, False, False]  # p03 sem linha = sem predição
    with pytest.raises(L.ErroLuna, match="sem score"):
        L.pontuar("c", regs, ["p00", "p01", "p02", "p03"], config(), t)  # 50% > 5%


def test_pontuar_modo_a_e_a_fracao_de_a_nas_tres_execucoes(raiz):
    cfg = config(modo="a")
    t = template(raiz, cfg)
    resp = {
        ("p00", 1): "A",
        ("p00", 2): "A",
        ("p00", 3): "B",
        ("p01", 1): "B",
        ("p01", 2): "B",
        ("p01", 3): "B",
    }
    regs = [{"id_par": i, "execucao": e, "conteudo": letra} for (i, e), letra in resp.items()]
    tab = L.pontuar("a", regs, ["p00", "p01"], cfg, t).set_index("id_par")
    assert tab.loc["p00", "score"] == pytest.approx(2 / 3) and tab.loc["p01", "score"] == 0.0
    assert tab["tem_predicao"].all()
    # limiar a priori 0,5: maioria de A prevê positivo
    pred = L.tabela_predicoes(tab.reset_index(), "teste", 0.5, "h")
    assert list(pred["predicao"]) == [True, False]


def test_modo_a_exige_as_tres_validas(raiz):
    cfg = config(modo="a", maximo_invalidas_global=0.5)
    t = template(raiz, cfg)
    regs = [
        {"id_par": "p00", "execucao": e, "conteudo": c}
        for e, c in ((1, "A"), (2, "A"), (3, "Talvez"))
    ]
    tab = L.pontuar("a", regs, ["p00"], cfg, t)
    assert not tab["tem_predicao"].iloc[0]  # fracao_minima 0,9 de k=3 => 3 válidas


# ── contrato do parquet fora do vocabulário do harness ──────────────────────────────────────────


def _pred(n=4, **mudar):
    ids = [f"p{i:02d}" for i in range(n)]
    pont = pd.DataFrame(
        {
            "id_par": ids,
            "score": [0.9, 0.2, 0.7, float("nan")],
            "tem_predicao": [True, True, True, False],
        }
    )
    pred = L.tabela_predicoes(pont.iloc[:n], "teste", 0.5, "hash")
    for k, v in mudar.items():
        pred[k] = v
    return pred, ids


def test_contrato_externo_aceita_o_luna_e_o_harness_recusa_o_nome():
    pred, ids = _pred()
    L.validar_predicoes_externas(pred, ids)
    with pytest.raises(ValueError, match="vocabulário"):
        L.harness().validar_predicoes(pred, ids)  # é por isso que existe o validador externo


def test_contrato_externo_recusa_metodo_errado_coluna_proibida_e_predicao_inconsistente():
    pred, ids = _pred()
    with pytest.raises(ValueError, match="metodo"):
        L.validar_predicoes_externas(pred.assign(metodo="tfidf"), ids)
    with pytest.raises(ValueError, match="proibidas"):
        L.validar_predicoes_externas(pred.assign(rotulo="match"), ids)
    with pytest.raises(ValueError, match="inconsistente"):
        L.validar_predicoes_externas(pred.assign(predicao=[False, True, True, False]), ids)
    with pytest.raises(ValueError, match="ids"):
        L.validar_predicoes_externas(pred.iloc[:3], ids)


def test_gravar_predicoes_nunca_sobrescreve(tmp_path):
    pred, ids = _pred()
    destino = tmp_path / "externos" / "x.parquet"
    L.gravar_predicoes_externas(pred, ids, destino)
    assert pd.read_parquet(destino)["metodo"].unique().tolist() == ["gpt_6_luna"]
    with pytest.raises(FileExistsError):
        L.gravar_predicoes_externas(pred, ids, destino)


def test_nome_do_registro_do_luna_nao_casa_com_o_glob_do_06():
    """O 06 trata `configs/congelamento_avaliacao_pxp_*.json` como método do harness e recusa um
    sufixo fora de METODOS_VALIDOS (06:498-514): o registro do Luna precisa ficar fora do padrão."""
    assert not L.REGISTRO.name.startswith("congelamento_avaliacao_pxp_")
    assert L.METODO not in L.harness().METODOS_VALIDOS


# ── chamada mínima ──────────────────────────────────────────────────────────────────────────────


def test_minima_usa_so_o_par_inventado_e_devolve_o_erro_redigido(raiz):
    cfg = config(teto_usd=None)
    c, transporte = cliente(
        lambda corpo, n: (
            400,
            {"error": {"code": "unsupported_parameter", "message": f"reasoning_effort {CHAVE}"}},
        )
    )
    saida = L.minima(raiz, cfg, c, 1)
    assert saida["http_status"] == 400 and "unsupported_parameter" in saida["erro"]
    assert CHAVE not in json.dumps(saida)
    corpo = transporte.enviados[0][2]
    assert "ARROZ BRANCO TIPO 1 PACOTE 5KG" in corpo["messages"][0]["content"]
    # o raciocínio começa DESLIGADO: o esforço padrão é "none"
    assert corpo["max_completion_tokens"] == 1 and corpo["reasoning_effort"] == "none"
    assert corpo["logprobs"] is True and corpo["top_logprobs"] == 5
    assert L.minima(raiz, cfg, c, 1, effort="minimal")["params"]["reasoning_effort"] == "minimal"
    assert "reasoning_effort" not in L.minima(raiz, cfg, c, 1, effort="omitir")["params"]
    assert L.minima(raiz, cfg, c, 2)["params"]["max_completion_tokens"] == 16
    assert L.minima(raiz, cfg, c, 3)["params"]["max_completion_tokens"] == 64
    with pytest.raises(L.ErroLuna):
        L.minima(raiz, cfg, c, 9)
    with pytest.raises(L.ErroLuna, match="effort"):
        L.minima(raiz, cfg, c, 1, effort="muito")


def test_minima_conta_no_gasto_e_respeita_o_teto(raiz):
    cfg = config(teto_usd=0.0001)
    c, transporte = cliente()
    L.minima(raiz, cfg, c, 1)
    with pytest.raises(L.ParadaDeSeguranca):
        L.minima(raiz, cfg, c, 1)
    assert len(transporte.enviados) == 1


# ── piloto e árvore de decisão ──────────────────────────────────────────────────────────────────


def test_piloto_amostra_com_seed_fixa_e_sugere_c(raiz):
    cfg = config()
    c, transporte = cliente()
    resumo = L.piloto(raiz, cfg, c, pares(60), dormir=lambda s: None)
    assert len(transporte.enviados) == 30 and resumo["modo_sugerido"] == "c"
    ids1 = {t[2]["messages"][0]["content"] for t in transporte.enviados}
    a1 = L.amostrar_piloto(pares(60), 30, 20261204)["id_par"].tolist()
    assert a1 == L.amostrar_piloto(pares(60), 30, 20261204)["id_par"].tolist()
    assert a1 != L.amostrar_piloto(pares(60), 30, 1)["id_par"].tolist() and len(ids1) == 30
    assert resumo["projecao_usd"]["validacao_c_1129"] > 0
    assert (raiz / L.PASTA_TREINO / "piloto_pxp_gpt_6_luna_c.json").is_file()


def test_arvore_de_decisao():
    ok = {
        "com_logprobs": True,
        "frac_primeiro_token_ab": 1.0,
        "frac_ab_no_top": 1.0,
        "frac_letra_valida": 1.0,
    }
    assert L.decidir_modo(ok, 0.95) == "c"
    assert L.decidir_modo({**ok, "frac_ab_no_top": 0.9}, 0.95) == "a"
    assert L.decidir_modo({**ok, "com_logprobs": False}, 0.95) == "a"
    assert (
        L.decidir_modo({**ok, "frac_primeiro_token_ab": 0.5, "frac_letra_valida": 0.5}, 0.95)
        == "parar"
    )


def test_piloto_sem_logprobs_para_quando_a_api_recusa_logprobs(raiz):
    cfg = config()
    c, _ = cliente(
        lambda corpo, n: (400, {"error": {"code": "unsupported", "message": "logprobs"}})
    )
    with pytest.raises(L.ParadaDeSeguranca, match="HTTP 400"):
        L.piloto(raiz, cfg, c, pares(60), dormir=lambda s: None)
    c2, t2 = cliente(lambda corpo, n: resposta(com_lp=False))
    resumo = L.piloto(raiz, cfg, c2, pares(60), com_logprobs=False, dormir=lambda s: None)
    assert "logprobs" not in t2.enviados[0][2] and resumo["modo_sugerido"] == "a"


# ── fluxo: congelar -> teste ────────────────────────────────────────────────────────────────────


def test_teste_a_priori_modo_c_grava_predicoes_e_nao_sobrescreve(raiz):
    cfg = config()
    gravar_config(raiz, cfg)
    with pytest.raises(Exception, match="não existe|congelamento"):
        c0, _ = cliente()
        L.teste(raiz, cfg, c0, pares(6))  # sem registro: recusa antes de qualquer chamada
    registro = L.congelar(raiz, "2026-12-05")
    assert registro.name == "congelamento_baseline_externo_pxp_gpt_6_luna.json"
    c, transporte = cliente(lambda corpo, n: resposta(pa=0.9 if n % 2 else 0.1))
    resumo = L.teste(raiz, cfg, c, pares(6))
    pred = pd.read_parquet(L.caminho_predicoes(raiz, "teste"))
    assert resumo["limiar"] == 0.5 and len(pred) == 6 and pred["tem_predicao"].all()
    assert list(pred["predicao"]) == [True, False, True, False, True, False]
    assert (raiz / L.PASTA_TREINO / "importacao_pxp_teste_gpt_6_luna.json").is_file()
    with pytest.raises(FileExistsError, match="uma vez"):
        L.teste(raiz, cfg, c, pares(6))
    assert len(transporte.enviados) == 6  # a segunda tentativa nem chegou a chamar


def test_teste_modo_a_faz_tres_execucoes_e_vota(raiz):
    cfg = config(modo="a", regra_limiar="a_priori")
    gravar_config(raiz, cfg)
    L.congelar(raiz, "2026-12-05")
    letras = {1: "A", 2: "A", 3: "B"}

    def politica(corpo, n):
        assert "logprobs" not in corpo
        return resposta(letra=letras[(n - 1) // 4 + 1], com_lp=False)

    c, transporte = cliente(politica)
    L.teste(raiz, cfg, c, pares(4))
    assert len(transporte.enviados) == 12
    pred = pd.read_parquet(L.caminho_predicoes(raiz, "teste"))
    assert pred["score"].tolist() == pytest.approx([2 / 3] * 4) and pred["predicao"].all()


def test_teste_recusa_se_a_config_mudou_depois_do_congelamento(raiz):
    cfg = config()
    gravar_config(raiz, cfg)
    L.congelar(raiz, "2026-12-05")
    gravar_config(raiz, {**cfg, "teto_usd": 99.0})  # mudou depois de congelar
    c, transporte = cliente()
    with pytest.raises(L.harness().CongelamentoViolado):
        L.teste(raiz, L.carregar_config(raiz / L.CONFIG), c, pares(2))
    assert transporte.enviados == []


def test_congelar_recusa_depois_de_ler_o_teste_e_nunca_sobrescreve(raiz):
    cfg = config()
    gravar_config(raiz, cfg)
    L.congelar(raiz, "2026-12-05")
    with pytest.raises(FileExistsError):
        L.congelar(raiz, "2026-12-05")
    (raiz / L.PASTA_PREDICOES).mkdir(parents=True)
    L.caminho_predicoes(raiz, "teste").write_bytes(b"x")
    (raiz / L.REGISTRO).unlink()
    with pytest.raises(L.ErroLuna, match="teste"):
        L.congelar(raiz, "2026-12-05")


def test_nenhum_arquivo_gerado_guarda_chave_nem_url(raiz):
    cfg = config()
    gravar_config(raiz, cfg)
    L.congelar(raiz, "2026-12-05")
    c, _ = cliente()
    L.minima(raiz, cfg, c, 1)
    L.piloto(raiz, cfg, c, pares(60), dormir=lambda s: None)
    L.teste(raiz, cfg, c, pares(6))
    for arquivo in raiz.rglob("*"):
        if arquivo.is_file() and arquivo.suffix in {".json", ".jsonl", ".csv", ".yaml", ".txt"}:
            texto = arquivo.read_text(encoding="utf-8")
            assert CHAVE not in texto and HOST not in texto, arquivo.name
    assert L.resumo_geral(raiz)["custo_acumulado_usd"] > 0


# ── fluxo: validação com limiar P2 ──────────────────────────────────────────────────────────────


def _vi(n=24):
    ids = [f"v{i:02d}" for i in range(n)]
    y = [i % 3 == 0 for i in range(n)]
    pares_ = pd.DataFrame(
        {
            "id_par": ids,
            "descricao_a": [f"A {i}" for i in range(n)],
            "descricao_b": [f"B {i}" for i in range(n)],
            "y_true": y,
            "peso": [1.0 + (i % 2) for i in range(n)],
            "estrato": ["x" if i % 2 else "y" for i in range(n)],
        }
    )
    return SimpleNamespace(pares=pares_, n_fora_da_blocagem=3, n_match_fora_da_blocagem=1)


def test_validacao_escolhe_limiar_p2_grava_csv_e_o_teste_o_usa(raiz):
    cfg = config(regra_limiar="validacao_p2")
    gravar_config(raiz, cfg)
    (raiz / "configs" / "avaliacao.yaml").write_text(
        "seed: 42\nn_boot: 20\nnivel: 0.95\nmetodos: [tfidf]\n", encoding="utf-8"
    )
    vi = _vi()
    positivos = set(vi.pares.loc[vi.pares["y_true"], "id_par"])

    def politica(corpo, n):  # o Luna acerta quase tudo: positivos com P(A) alta
        achado = [i for i in positivos if f"A {int(i[1:])}\n" in corpo["messages"][0]["content"]]
        return resposta(pa=0.95 if achado else 0.05, letra="A" if achado else "B")

    c, transporte = cliente(politica)
    resumo = L.validacao(raiz, cfg, c, validacao_fn=lambda r: vi, dormir=lambda s: None)
    assert len(transporte.enviados) == 24 and 0.0 < resumo["limiar"] <= 1.0
    for _, _, corpo in transporte.enviados:  # só as descrições vão; y_true, peso, estrato não
        assert "y_true" not in json.dumps(corpo) and "estrato" not in json.dumps(corpo)
    limiar = pd.read_csv(raiz / L.LIMIAR_CSV)
    assert (
        list(limiar.columns) == L.f05().COLUNAS_LIMIAR and limiar["metodo"].iloc[0] == "gpt_6_luna"
    )
    assert limiar["f1_ponderado"].iloc[0] == pytest.approx(1.0)
    pred_val = pd.read_parquet(L.caminho_predicoes(raiz, "validacao"))
    assert pred_val["limiar"].nunique() == 1 and len(pred_val) == 24

    L.congelar(raiz, "2026-12-05")
    with pytest.raises(L.harness().CongelamentoViolado, match="congelado"):
        L.validacao(raiz, cfg, c, validacao_fn=lambda r: vi)  # nunca refaz a validação
    c2, _ = cliente(lambda corpo, n: resposta(pa=0.99))
    L.teste(raiz, cfg, c2, pares(4))
    teste_pred = pd.read_parquet(L.caminho_predicoes(raiz, "teste"))
    assert teste_pred["limiar"].iloc[0] == pytest.approx(float(limiar["limiar_ponderado"].iloc[0]))
    assert teste_pred["hash_config"].iloc[0] == limiar["hash_config"].iloc[0]


def test_validacao_so_existe_em_modo_c_com_regra_p2(raiz):
    cfg = config(regra_limiar="a_priori")
    c, _ = cliente()
    with pytest.raises(L.ErroLuna, match="validacao_p2"):
        L.validacao(raiz, cfg, c, validacao_fn=lambda r: _vi())


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────


def test_cli_recusa_chamada_paga_sem_confirmo_gasto(raiz, capsys):
    assert L.main(["--raiz", str(raiz), "teste"]) == 2
    assert "--confirmo-gasto" in capsys.readouterr().err


def test_cli_resumo_nao_chama_nada(raiz, capsys):
    L.anexar_jsonl(
        raiz / L.PASTA_CHAMADAS / "chamadas_piloto.jsonl",
        {"http_status": 200, "custo_inferido": 0.01},
    )
    assert L.main(["--raiz", str(raiz), "resumo"]) == 0
    assert json.loads(capsys.readouterr().out)["custo_acumulado_usd"] == pytest.approx(0.01)


def test_pares_do_teste_do_cli_passam_na_barreira_e_nao_levam_rotulo(raiz):
    """Regressão: o `teste` do CLI passava `id_a`/`id_b` e a barreira recusava (corrigido)."""
    destino = raiz / "dados" / "processados"
    destino.mkdir(parents=True)
    pd.DataFrame(
        {
            "id_par": ["t1", "t2"],
            "id_a": ["a1", "a2"],
            "id_b": ["b1", "b2"],
            "descricao_a": ["ARROZ 5KG", "FEIJAO 1KG"],
            "descricao_b": ["ARROZ T1 5 KG", "FEIJAO P 1KG"],
            "rotulo": ["match", "nao_match"],
            "estrato": ["x", "y"],
        }
    ).to_parquet(destino / "teste_pxp.parquet", index=False)
    pares_ = L.pares_do_teste(raiz)
    assert list(pares_.columns) == list(L.COLUNAS_ENVIADAS) and len(pares_) == 2
    assert "rotulo" not in pares_.columns
