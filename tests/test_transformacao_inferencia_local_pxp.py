"""
test_transformacao_inferencia_local_pxp.py — T3 do plano de inferência local e quantização.

Camada 2 (transformação em memória, AGENTS.md §3): DataFrames e registros em memória, tokenizador
FALSO injetado, sem torch, sem MLX, sem rede. Só os testes de gravação usam `tmp_path`. Cobre:

  * barreira de rótulo (entram só `id_par`, `descricao_a`, `descricao_b`);
  * ids do prompt: chat template com thinking desligado, final `</think>\\n\\n` conferido;
  * registro por par (logits do vocabulário inteiro → score, massa, token de maior probabilidade);
  * JSONL só-acrescenta, retomada sem repetir, recusa de hash diferente;
  * pontuação, contrato do parquet externo (9 colunas, fora de `METODOS_VALIDOS`) e gravação sem
    sobrescrever;
  * relatório de equivalência L0 × L1 (critérios PROPOSTOS no pré-registro, seção 2).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_RAIZ = Path(__file__).resolve().parent.parent
_SCRIPT = _RAIZ / "scripts" / "inferencia_local_pxp.py"

LIMIAR = 0.890625
COLUNAS_PREDICAO = (
    "id_par",
    "fatia",
    "conjunto",
    "metodo",
    "score",
    "tem_predicao",
    "limiar",
    "predicao",
    "hash_config",
)


@pytest.fixture(scope="module")
def M():
    if not _SCRIPT.exists():
        pytest.fail(f"RED: {_SCRIPT.relative_to(_RAIZ)} não existe.", pytrace=False)
    spec = importlib.util.spec_from_file_location("inferencia_local_pxp_t3", _SCRIPT)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def template(M):
    return M.f05().carregar_template(_RAIZ / "configs" / "template_prompt_pxp.yaml")


# ── apoio ───────────────────────────────────────────────────────────────────────────────────────

ID_THINK_ABRE, ID_THINK_FECHA, ID_NOVA_LINHA = 248068, 248069, 271


class TokenizadorFalso:
    """Imita o `apply_chat_template` do HF: com thinking desligado, o bloco vazio é fechado."""

    def __init__(self, formato="lista", fim_certo=True):
        self.chamadas: list[dict] = []
        self.formato = formato
        self.fim_certo = fim_certo

    def apply_chat_template(self, messages, add_generation_prompt, tokenize, enable_thinking):
        self.chamadas.append(
            {
                "messages": messages,
                "add_generation_prompt": add_generation_prompt,
                "tokenize": tokenize,
                "enable_thinking": enable_thinking,
            }
        )
        texto = messages[0]["content"]
        ids = [1000 + (ord(c) % 500) for c in texto[:6]]
        ids += [ID_THINK_ABRE, ID_NOVA_LINHA, ID_THINK_FECHA]
        ids += [ID_NOVA_LINHA] if self.fim_certo else [999]
        if self.formato == "dict_aninhado":  # transformers 5 pode devolver BatchEncoding
            return {"input_ids": [ids], "attention_mask": [[1] * len(ids)]}
        return ids

    def decode(self, ids):
        return "".join("\n\n" if i == ID_NOVA_LINHA else f"<{i}>" for i in ids)


def pares(n=4):
    return pd.DataFrame(
        {
            "id_par": [f"p{i:02d}" for i in range(n)],
            "descricao_a": [f"ARROZ BRANCO TIPO {i} 5KG" for i in range(n)],
            "descricao_b": [f"ARROZ BCO T{i} PCT 5 KG" for i in range(n)],
        }
    )


def logits_do_vocabulario(a=5.0, b=1.0, resto=0.0, n=300, top=None):
    v = np.full(n, resto, dtype=float)
    v[32], v[33] = a, b
    if top is not None:
        v[top[0]] = top[1]
    return v


# ── barreira de rótulo ──────────────────────────────────────────────────────────────────────────


def test_barreira_aceita_so_as_tres_colunas_e_devolve_nessa_ordem(M):
    entrada = pares(3)[["descricao_b", "id_par", "descricao_a"]]
    saida = M.exigir_so_descricoes(entrada)
    assert list(saida.columns) == ["id_par", "descricao_a", "descricao_b"]
    assert list(saida.index) == [0, 1, 2]


@pytest.mark.parametrize("extra", ["rotulo", "id_a", "id_b", "fonte", "estrato"])
def test_barreira_recusa_qualquer_coluna_a_mais_inclusive_o_rotulo(M, extra):
    entrada = pares(3).assign(**{extra: "x"})
    with pytest.raises(M.ErroInferenciaLocal, match="rótulo nunca"):
        M.exigir_so_descricoes(entrada)


def test_barreira_recusa_coluna_faltando_e_id_duplicado(M):
    with pytest.raises(M.ErroInferenciaLocal):
        M.exigir_so_descricoes(pares(3).drop(columns=["descricao_b"]))
    duplicado = pares(3)
    duplicado.loc[1, "id_par"] = duplicado.loc[0, "id_par"]
    with pytest.raises(M.ErroInferenciaLocal, match="duplicado"):
        M.exigir_so_descricoes(duplicado)


# ── ids do prompt ───────────────────────────────────────────────────────────────────────────────


def test_ids_do_prompt_chama_o_template_com_thinking_desligado(M):
    tok = TokenizadorFalso()
    ids = M.ids_do_prompt(tok, "Produto A: X\nProduto B: Y")
    chamada = tok.chamadas[0]
    assert chamada["enable_thinking"] is False
    assert chamada["add_generation_prompt"] is True
    assert chamada["tokenize"] is True
    assert chamada["messages"] == [{"role": "user", "content": "Produto A: X\nProduto B: Y"}]
    assert all(isinstance(i, int) for i in ids)


def test_ids_do_prompt_aceita_lista_e_dict_aninhado_e_da_o_mesmo(M):
    a = M.ids_do_prompt(TokenizadorFalso("lista"), "abcdef ghi")
    b = M.ids_do_prompt(TokenizadorFalso("dict_aninhado"), "abcdef ghi")
    assert a == b


def test_fim_do_prompt_certo_passa_e_errado_falha_alto(M):
    tok = TokenizadorFalso()
    ids = M.ids_do_prompt(tok, "abcdef")
    M.conferir_fim_do_prompt(ids, tok)  # não levanta
    ruim = M.ids_do_prompt(TokenizadorFalso(fim_certo=False), "abcdef")
    with pytest.raises(M.ErroInferenciaLocal, match="fim do prompt"):
        M.conferir_fim_do_prompt(ruim, tok)
    sem_think = [1, 2, 3, ID_NOVA_LINHA]
    with pytest.raises(M.ErroInferenciaLocal, match="fim do prompt"):
        M.conferir_fim_do_prompt(sem_think, tok)


def test_sha256_dos_ids_e_deterministico_e_sensivel_a_ordem(M):
    esperado = hashlib.sha256(json.dumps([1, 2, 3]).encode("utf-8")).hexdigest()
    assert M.sha256_ids([1, 2, 3]) == esperado
    assert M.sha256_ids([1, 2, 3]) != M.sha256_ids([3, 2, 1])


def test_preparar_ids_usa_a_funcao_unica_do_05_e_so_manda_as_descricoes(M, template):
    tok = TokenizadorFalso()
    tabela = M.preparar_ids(pares(3), template, tok)
    assert list(tabela["id_par"]) == ["p00", "p01", "p02"]
    esperado = M.f05().formatar_par(template, "ARROZ BRANCO TIPO 0 5KG", "ARROZ BCO T0 PCT 5 KG")
    assert tok.chamadas[0]["messages"][0]["content"] == esperado
    assert set(tabela.columns) == {"id_par", "ids", "n_tokens_entrada", "sha256_ids"}
    assert all(n == len(i) for n, i in zip(tabela["n_tokens_entrada"], tabela["ids"], strict=True))
    assert all(
        h == M.sha256_ids(i) for h, i in zip(tabela["sha256_ids"], tabela["ids"], strict=True)
    )


def test_preparar_ids_recusa_rotulo_e_prompt_sem_o_fim_esperado(M, template):
    with pytest.raises(M.ErroInferenciaLocal, match="rótulo nunca"):
        M.preparar_ids(pares(2).assign(rotulo="match"), template, TokenizadorFalso())
    with pytest.raises(M.ErroInferenciaLocal, match="fim do prompt"):
        M.preparar_ids(pares(2), template, TokenizadorFalso(fim_certo=False))


# ── registro por par ────────────────────────────────────────────────────────────────────────────


def registro(M, logits=None, **sobrepor):
    args = {
        "id_par": "p00",
        "conjunto": "teste",
        "variante": "L1",
        "ids": [11, 12, 13, ID_THINK_FECHA, ID_NOVA_LINHA],
        "hash_execucao": "h" * 64,
        "t_inicio": 100.0,
        "t_fim": 100.25,
    }
    args.update(sobrepor)
    return M.registro_de_logits(logits_do_vocabulario() if logits is None else logits, **args)


def test_registro_calcula_score_massa_e_logprobs_do_vocabulario_inteiro(M):
    v = logits_do_vocabulario(a=5.0, b=1.0, resto=0.0, n=300, top=(7, 2.0))
    r = registro(M, v)
    lse = math.log(np.exp(v).sum())
    assert r["logit_a"] == 5.0 and r["logit_b"] == 1.0
    assert r["lp_a"] == pytest.approx(5.0 - lse, rel=1e-12)
    assert r["lp_b"] == pytest.approx(1.0 - lse, rel=1e-12)
    assert r["score"] == pytest.approx(1 / (1 + math.exp(-4.0)), rel=1e-12)
    assert r["massa_ab"] == pytest.approx((math.exp(5.0) + math.exp(1.0)) / np.exp(v).sum())
    assert r["token_top"] == 32  # A tem o maior logit


def test_registro_aponta_o_token_de_maior_probabilidade_mesmo_se_nao_for_a_nem_b(M):
    r = registro(M, logits_do_vocabulario(top=(7, 50.0)))
    assert r["token_top"] == 7
    assert r["massa_ab"] < 1e-6


def test_registro_guarda_identificacao_tempo_e_nunca_o_rotulo(M):
    r = registro(M)
    assert r["id_par"] == "p00" and r["conjunto"] == "teste" and r["variante"] == "L1"
    assert r["n_tokens_entrada"] == 5
    assert r["sha256_ids"] == M.sha256_ids([11, 12, 13, ID_THINK_FECHA, ID_NOVA_LINHA])
    assert r["latencia_s"] == pytest.approx(0.25)
    assert r["hash_execucao"] == "h" * 64
    proibidos = {"rotulo", "label", "y_true", "descricao_a", "descricao_b"}
    assert not proibidos & set(r)  # nem o rótulo nem o texto vão para o JSONL


def test_registro_recusa_tempo_negativo_e_variante_desconhecida(M):
    with pytest.raises(ValueError):
        registro(M, t_inicio=5.0, t_fim=4.0)
    with pytest.raises(M.ErroInferenciaLocal, match="variante"):
        registro(M, variante="XYZ")


# ── JSONL só-acrescenta e retomada ──────────────────────────────────────────────────────────────


def test_jsonl_acrescenta_e_le_na_mesma_ordem(M, tmp_path):
    arquivo = tmp_path / "pasta" / "l1.jsonl"
    assert M.ler_jsonl(arquivo) == []
    M.anexar_jsonl(arquivo, {"b": 2, "a": 1})
    M.anexar_jsonl(arquivo, {"a": 3})
    assert M.ler_jsonl(arquivo) == [{"a": 1, "b": 2}, {"a": 3}]
    assert arquivo.read_text(encoding="utf-8").splitlines()[0] == '{"a": 1, "b": 2}'


def test_hash_execucao_e_estavel_e_muda_com_qualquer_parametro(M):
    base = {"variante": "L1", "limiar": 0.890625, "adaptador_sha256": "ff90", "dtype": "bfloat16"}
    h = M.hash_execucao(base)
    assert h == M.hash_execucao(dict(reversed(list(base.items()))))
    assert len(h) == 64
    for chave, outro in [("variante", "M8"), ("limiar", 0.5), ("dtype", "float32")]:
        assert M.hash_execucao({**base, chave: outro}) != h


def test_ids_pendentes_pula_o_que_ja_foi_feito_e_guarda_a_ordem(M):
    feitos = [
        registro(M, id_par="p01"),
        registro(M, id_par="p03"),
        registro(M, id_par="p02", conjunto="validacao"),  # outro conjunto: não conta
        registro(M, id_par="p00", variante="M8"),  # outra variante: não conta
    ]
    ids = ["p00", "p01", "p02", "p03"]
    pend = M.ids_pendentes(feitos, ids, "L1", "teste", "h" * 64)
    assert pend == ["p00", "p02"]


def test_ids_pendentes_recusa_retomar_com_hash_diferente(M):
    feitos = [registro(M, id_par="p01", hash_execucao="a" * 64)]
    with pytest.raises(M.ErroInferenciaLocal, match="hash"):
        M.ids_pendentes(feitos, ["p00", "p01"], "L1", "teste", "b" * 64)


# ── pontuação e contrato do parquet ─────────────────────────────────────────────────────────────


def test_pontuar_devolve_um_score_por_id_na_ordem_dos_ids(M):
    regs = [
        registro(M, logits_do_vocabulario(a=a, b=0.0), id_par=f"p{i:02d}")
        for i, a in enumerate([4.0, -4.0, 0.0])
    ]
    out = M.pontuar(regs, ["p02", "p00", "p01"], "L1", "teste")
    assert list(out["id_par"]) == ["p02", "p00", "p01"]
    assert list(out["tem_predicao"]) == [True, True, True]
    assert out["score"].tolist() == pytest.approx(
        [0.5, 1 / (1 + math.exp(-4.0)), 1 / (1 + math.exp(4.0))]
    )


def test_pontuar_falha_alto_com_id_faltando_duplicado_ou_nan(M):
    r0 = registro(M, id_par="p00")
    with pytest.raises(M.ErroInferenciaLocal, match="faltando"):
        M.pontuar([r0], ["p00", "p01"], "L1", "teste")
    with pytest.raises(M.ErroInferenciaLocal, match="duplicado"):
        M.pontuar([r0, dict(r0)], ["p00"], "L1", "teste")
    com_nan = dict(r0, score=float("nan"))
    with pytest.raises(M.ErroInferenciaLocal, match="score"):
        M.pontuar([com_nan], ["p00"], "L1", "teste")


def pontuados(scores):
    return pd.DataFrame(
        {
            "id_par": [f"p{i:02d}" for i in range(len(scores))],
            "score": scores,
            "tem_predicao": [True] * len(scores),
        }
    )


def test_tabela_tem_as_nove_colunas_do_contrato_e_o_metodo_da_variante(M):
    t = M.tabela_predicoes(pontuados([0.1, 0.9]), "teste", "M8", LIMIAR, "hash123")
    assert tuple(t.columns) == COLUNAS_PREDICAO
    assert set(t["metodo"]) == {"cross_encoder_lora_local_mlx_q8"}
    assert set(t["fatia"]) == {"produto_produto"} and set(t["conjunto"]) == {"teste"}
    assert set(t["hash_config"]) == {"hash123"}


def test_predicao_usa_maior_ou_igual_no_limiar_exato(M):
    t = M.tabela_predicoes(pontuados([LIMIAR - 1e-9, LIMIAR, 1.0, 0.0]), "teste", "L1", LIMIAR, "h")
    assert t["predicao"].tolist() == [False, True, True, False]
    assert t["limiar"].tolist() == [LIMIAR] * 4


def test_cada_variante_tem_um_metodo_proprio_fora_de_metodos_validos(M):
    metodos = list(M.METODOS_DAS_VARIANTES.values())
    assert len(set(metodos)) == len(metodos) == 7
    assert {"L1", "L1m", "M16", "M8", "M4", "G8", "G4"} == set(M.METODOS_DAS_VARIANTES)
    validos = set(M.harness().METODOS_VALIDOS)
    assert not validos & set(metodos)
    assert all(m.startswith("cross_encoder_lora_local_") for m in metodos)


def test_validador_aceita_a_tabela_e_recusa_metodo_que_nao_e_local(M):
    ids = [f"p{i:02d}" for i in range(3)]
    t = M.tabela_predicoes(pontuados([0.1, 0.5, 0.95]), "teste", "L1", LIMIAR, "h")
    M.validar_predicoes_locais(t, ids)  # não levanta
    with pytest.raises(ValueError, match="metodo"):
        M.validar_predicoes_locais(t.assign(metodo="cross_encoder_lora"), ids)
    with pytest.raises(ValueError):
        M.validar_predicoes_locais(t.assign(rotulo=True), ids)  # coluna fora do contrato
    with pytest.raises(ValueError):
        M.validar_predicoes_locais(t, ids[:2])  # ids diferentes do conjunto avaliado


def test_gravar_ordena_por_id_nao_sobrescreve_e_vai_para_externos(M, tmp_path):
    ids = ["p02", "p00", "p01"]
    t = M.tabela_predicoes(pontuados([0.1, 0.5, 0.95]), "teste", "M4", LIMIAR, "h").iloc[::-1]
    caminho = M.caminho_predicoes(tmp_path, "teste", "M4")
    assert caminho == (
        tmp_path
        / "resultados/predicoes/externos"
        / "produto_produto_teste_cross_encoder_lora_local_mlx_q4.parquet"
    )
    M.gravar_predicoes_locais(t, [f"p{i:02d}" for i in range(3)], caminho)
    lido = pd.read_parquet(caminho)
    assert list(lido["id_par"]) == sorted(lido["id_par"])
    with pytest.raises(FileExistsError):
        M.gravar_predicoes_locais(t, [f"p{i:02d}" for i in range(3)], caminho)
    assert sorted(ids) == list(lido["id_par"])


def test_caminho_recusa_conjunto_ou_variante_desconhecidos(M, tmp_path):
    with pytest.raises(ValueError):
        M.caminho_predicoes(tmp_path, "tail", "L1")
    with pytest.raises(M.ErroInferenciaLocal, match="variante"):
        M.caminho_predicoes(tmp_path, "teste", "XYZ")


# ── equivalência L0 × L1 ────────────────────────────────────────────────────────────────────────

PROBS = [0.0, 0.02, 0.1, 0.3, 0.5, 0.7, 0.8, 0.95, 0.99, 1.0]


def l0_de(probs, f=lambda p: p):
    k = [round(64 * f(p)) for p in probs]
    return pd.DataFrame(
        {"id_par": [f"p{i:02d}" for i in range(len(probs))], "score": np.array(k) / 64}
    )


def l1_de(probs):
    return pd.DataFrame({"id_par": [f"p{i:02d}" for i in range(len(probs))], "score": probs})


def massa(n, v=0.999):
    return pd.DataFrame({"id_par": [f"p{i:02d}" for i in range(n)], "massa_ab": [v] * n})


def rodar(M, l0, l1, m=None, difere=True):
    return M.equivalencia(
        l0, l1, massa(len(l1)) if m is None else m, LIMIAR, 64, adaptador_difere_do_base=difere
    )


def test_equivalencia_aceita_quando_o_l0_e_o_l1_arredondado_para_64_amostras(M):
    r = rodar(M, l0_de(PROBS), l1_de(PROBS))
    assert r["n_pares"] == len(PROBS)
    assert r["n_pvalor_menor_que_0_001"] == 0
    assert r["razao_dif"] <= 1.25
    assert r["decisoes_ic99"][0] <= r["decisoes_obs"] <= r["decisoes_ic99"][1]
    assert r["massa_minima"] == pytest.approx(0.999)
    assert r["pearson"] > 0.99 and r["spearman"] > 0.99
    assert all(r["criterios"].values()) and r["aceita_h1"] is True
    assert set(r["criterios"]) == {
        "pvalores_extremos",
        "razao_diferenca",
        "decisoes_no_ic",
        "massa_ab",
        "adaptador_difere_do_base",
    }


def test_equivalencia_recusa_quando_o_l0_e_o_oposto_do_l1(M):
    r = rodar(M, l0_de(PROBS, lambda p: 1 - p), l1_de(PROBS))
    assert r["n_pvalor_menor_que_0_001"] > 2
    assert r["criterios"]["pvalores_extremos"] is False
    assert r["criterios"]["razao_diferenca"] is False
    assert r["aceita_h1"] is False


def test_equivalencia_recusa_massa_baixa_e_adaptador_igual_ao_base(M):
    r = rodar(M, l0_de(PROBS), l1_de(PROBS), m=massa(len(PROBS), 0.5))
    assert r["criterios"]["massa_ab"] is False and r["aceita_h1"] is False
    r = rodar(M, l0_de(PROBS), l1_de(PROBS), difere=False)
    assert r["criterios"]["adaptador_difere_do_base"] is False and r["aceita_h1"] is False


def test_equivalencia_so_aceita_scores_do_l0_multiplos_de_1_sobre_64(M):
    l0 = l0_de(PROBS)
    l0.loc[3, "score"] = 0.3  # 0,3 não é k/64
    with pytest.raises(M.ErroInferenciaLocal, match="múltiplo"):
        rodar(M, l0, l1_de(PROBS))


def test_equivalencia_exige_os_mesmos_ids_nos_tres_insumos(M):
    l1 = l1_de(PROBS).iloc[:-1]
    with pytest.raises(M.ErroInferenciaLocal, match="ids"):
        rodar(M, l0_de(PROBS), l1, m=massa(len(PROBS)))


def test_equivalencia_alinha_por_id_e_nao_pela_ordem_das_linhas(M):
    a = rodar(M, l0_de(PROBS), l1_de(PROBS))
    b = rodar(M, l0_de(PROBS).iloc[::-1], l1_de(PROBS))
    assert a["n_pvalor_menor_que_0_001"] == b["n_pvalor_menor_que_0_001"]
    assert a["dif_media_obs"] == pytest.approx(b["dif_media_obs"])


def test_equivalencia_nao_quebra_quando_nao_ha_variacao_para_correlacionar(M):
    constante = [0.5] * 6
    r = rodar(M, l0_de(constante), l1_de(constante))
    assert r["pearson"] is None and r["spearman"] is None


# ── trava do teste e CLI ────────────────────────────────────────────────────────────────────────


def _prereg(raiz: Path, texto: str) -> None:
    caminho = raiz / "docs" / "preregistro_inferencia_local_2026-12-06.md"
    caminho.parent.mkdir(parents=True)
    caminho.write_text(texto, encoding="utf-8")


@pytest.mark.parametrize(
    "texto",
    [
        "## 7. Aprovação\nAutor: **pendente.**\n",
        "## 7. Aprovação\nAutor: aprovado em 2026-12-07\n",  # sem o negrito do formato fixado
        "Autor: **aprovado em 07/12/2026**\n",  # data fora do formato
    ],
)
def test_teste_bloqueado_sem_aprovacao_registrada(M, tmp_path, texto):
    _prereg(tmp_path, texto)
    with pytest.raises(M.ErroInferenciaLocal, match="bloqueado"):
        M.exigir_preregistro_aprovado(tmp_path)


def test_teste_bloqueado_sem_o_arquivo(M, tmp_path):
    with pytest.raises(M.ErroInferenciaLocal, match="bloqueado"):
        M.exigir_preregistro_aprovado(tmp_path)


def test_teste_liberado_com_a_linha_de_aprovacao(M, tmp_path):
    _prereg(tmp_path, "## 7. Aprovação\nAutor: **aprovado em 2026-12-07** (commit abc)\n")
    M.exigir_preregistro_aprovado(tmp_path)


def test_inferir_no_teste_nao_toca_nos_dados_sem_aprovacao(M, tmp_path):
    args = M._argumentos(
        ["--raiz", str(tmp_path), "inferir", "--conjunto", "teste", "--variante", "L1"]
    )
    with pytest.raises(M.ErroInferenciaLocal, match="bloqueado"):
        M.executar_inferir(args)


def test_cli_recusa_variante_ou_conjunto_desconhecidos(M):
    with pytest.raises(SystemExit):
        M._argumentos(["inferir", "--conjunto", "treino", "--variante", "L1"])
    with pytest.raises(SystemExit):
        M._argumentos(["inferir", "--conjunto", "teste", "--variante", "X9"])


def test_sha256_arquivo_confere_com_hashlib(M, tmp_path):
    arquivo = tmp_path / "a.bin"
    arquivo.write_bytes(b"abc" * 1_000_000)
    assert M.sha256_arquivo(arquivo) == hashlib.sha256(b"abc" * 1_000_000).hexdigest()


# ── energia (powermetrics em plist) e impressão digital ─────────────────────────────────────────


def _plist(fim_s: float, combinada_mw: float, duracao_s: float = 1.0) -> bytes:
    import plistlib
    from datetime import UTC, datetime

    return plistlib.dumps(
        {
            "timestamp": datetime.fromtimestamp(fim_s, UTC),
            "elapsed_ns": int(duracao_s * 1e9),
            "processor": {
                "cpu_power": combinada_mw * 0.6,
                "gpu_power": combinada_mw * 0.4,
                "ane_power": 0.0,
                "combined_power": combinada_mw,
            },
        }
    )


def _arquivo_pm(tmp_path, repouso_mw=2000.0, ativo_mw=10000.0, ini=1000.0, fim=1030.0):
    """Repouso de 40 s antes e 40 s depois; ativo entre `ini` e `fim`."""
    amostras = []
    for t in range(int(ini) - 40 + 1, int(fim) + 40 + 1):
        ativo = ini < t <= fim
        amostras.append(_plist(float(t), ativo_mw if ativo else repouso_mw))
    caminho = tmp_path / "pm.plist"
    caminho.write_bytes(b"\x00".join(amostras))
    return caminho


def test_ler_powermetrics_le_amostras_em_watts(M, tmp_path):
    t = M.ler_powermetrics(_arquivo_pm(tmp_path))
    assert {"fim_s", "duracao_s", "cpu", "gpu", "ane", "total"} <= set(t.columns)
    assert t["total"].max() == pytest.approx(10.0)  # mW → W
    assert t["duracao_s"].eq(1.0).all()


def test_energia_da_janela_subtrai_o_repouso(M, tmp_path):
    t = M.ler_powermetrics(_arquivo_pm(tmp_path))
    r = M.energia_da_janela(t, 1000.0, 1030.0, 290)
    assert r["potencia_incremental_w"] == pytest.approx(8.0)  # 10 W − 2 W
    assert r["tempo_por_par_s"] == pytest.approx(30 / 290)
    # 8 W × (30/290) s ÷ 3600 = Wh por par
    assert r["energia_por_par_wh"] == pytest.approx(8.0 * (30 / 290) / 3600)
    assert r["cobertura_da_janela"] == pytest.approx(1.0)


def test_energia_recusa_sem_repouso_suficiente(M, tmp_path):
    caminho = tmp_path / "curto.plist"
    caminho.write_bytes(b"\x00".join(_plist(float(t), 9000.0) for t in range(1001, 1031)))
    t = M.ler_powermetrics(caminho)
    with pytest.raises(M.ErroInferenciaLocal, match="repouso"):
        M.energia_da_janela(t, 1000.0, 1030.0, 290)


def test_plist_sem_potencia_combinada_falha_listando_as_chaves(M, tmp_path):
    import plistlib
    from datetime import UTC, datetime

    corpo = plistlib.dumps(
        {"timestamp": datetime.now(UTC), "elapsed_ns": 10**9, "processor": {"outra_chave": 1}}
    )
    caminho = tmp_path / "ruim.plist"
    caminho.write_bytes(corpo)
    with pytest.raises(M.ErroInferenciaLocal, match="outra_chave"):
        M.ler_powermetrics(caminho)


def test_impressao_digital_muda_com_os_pesos_e_recusa_pasta_incompleta(M, tmp_path):
    (tmp_path / "config.json").write_text("{}")
    (tmp_path / "model.safetensors").write_bytes(b"1")
    antes = M.impressao_digital_da_pasta(tmp_path)
    (tmp_path / "model.safetensors").write_bytes(b"2")
    assert M.impressao_digital_da_pasta(tmp_path) != antes
    (tmp_path / "config.json").unlink()
    with pytest.raises(M.ErroInferenciaLocal, match="incompleta"):
        M.impressao_digital_da_pasta(tmp_path)


def test_janela_gravada_tem_o_necessario_para_a_energia(M, tmp_path):
    M.gravar_janela(
        tmp_path / "e" / "janela.json", inicio=10.0, fim=40.0, n_pares=290, variante="L1",
        conjunto="teste", memoria_pico_mb=5000.0,
    )  # fmt: skip
    j = json.loads((tmp_path / "e" / "janela.json").read_text())
    assert j["n_pares"] == 290 and j["fim_epoch_s"] - j["inicio_epoch_s"] == 30.0


def test_carga_do_modelo_nao_entra_no_repouso(M, tmp_path):
    """Entre o início do processo e o da janela há atividade (carga do modelo): fora do repouso."""
    amostras = []
    for t in range(961, 1070):
        if 1000 < t <= 1030:
            mw = 10000.0  # inferência
        elif 980 < t <= 1000:
            mw = 7000.0  # carga do modelo
        else:
            mw = 2000.0  # repouso
        amostras.append(_plist(float(t), mw))
    caminho = tmp_path / "pm.plist"
    caminho.write_bytes(b"\x00".join(amostras))
    t = M.ler_powermetrics(caminho)
    sem = M.energia_da_janela(t, 1000.0, 1030.0, 290)
    com = M.energia_da_janela(t, 1000.0, 1030.0, 290, inicio_processo=980.0)
    assert com["potencia_repouso_w"] == pytest.approx(2.0)
    assert sem["potencia_repouso_w"] > com["potencia_repouso_w"]  # a carga inflaria o repouso
