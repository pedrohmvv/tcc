"""
test_integracao_05_finetuning.py — Camada 3: `exportar`, `importar` e `congelar-limiar` do 05
em `tmp_path` (spec 003), com saída de inferência falsa gerada a partir do que foi exportado.

Sem rede, sem GPU, sem `dharma-ai`. A blocagem real (validação dentro do top-k) é injetada: o que se
testa aqui é o encadeamento, a ordem de congelamento e as recusas.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

_ROOT = Path(os.path.join(os.path.dirname(__file__), ".."))


def _load(filename: str):
    spec = importlib.util.spec_from_file_location(filename, _ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


f = _load("05_finetuning.py")
h = f._harness()

K = 4
LORA = "orgteste/tcc-em/qwen35-2b-pxp-lora-s42"
BASE = "Qwen/Qwen3.5-2B"
SEM_PREDICAO = "produto_produto_{}_cross_encoder_lora.parquet"


def _montar_raiz(tmp_path: Path, p: dict) -> Path:
    raiz = tmp_path / "repo"
    for sub in ("configs", "scripts", "dados/processados", "dados/brutos/tail"):
        (raiz / sub).mkdir(parents=True)
    cfg = yaml.safe_load((_ROOT / "configs" / "finetuning_pxp.yaml").read_text("utf-8"))
    cfg["inferencia"].update(k=K, fracao_minima_validas=0.5, maximo_invalidas_global=0.5)
    cfg["fonte_sintetica"]["incluir"] = (
        False  # o YAML real liga o sintético; os testes base não o usam
    )
    (raiz / "configs" / "finetuning_pxp.yaml").write_text(yaml.safe_dump(cfg), "utf-8")
    shutil.copy(_ROOT / "configs" / "template_prompt_pxp.yaml", raiz / "configs")
    shutil.copy(_ROOT / "scripts" / "05_finetuning.py", raiz / "scripts")
    (raiz / "configs" / "blocagem_pxp.yaml").write_text("seed: 42\n", "utf-8")
    (raiz / "configs" / "avaliacao.yaml").write_text(
        "seed: 42\nn_boot: 50\nnivel: 0.9\nmetodos: [tfidf]\n", "utf-8"
    )
    proc = raiz / "dados" / "processados"
    p["treino"].to_parquet(proc / "treino_pxp.parquet", index=False)
    p["validacao"].to_parquet(proc / "validacao_pxp.parquet", index=False)
    p["teste"].to_parquet(proc / "teste_pxp.parquet", index=False)  # com rótulo, como o real
    p["componentes"].to_parquet(proc / "componentes_pxp.parquet", index=False)
    tail = raiz / "dados" / "brutos" / "tail"
    csv = tail / "pairs_to_label.csv"
    pd.DataFrame(
        {
            "title_a": [f" {t}" for t in p["tail"]["descricao_a"]],  # o strip tira o espaço
            "title_b": p["tail"]["descricao_b"],
            "label": ["1", "0", "0"],
        }
    ).to_csv(csv, index=False)
    soma = hashlib.sha256(csv.read_bytes()).hexdigest()
    (tail / "MANIFEST.sha256").write_text(f"{soma}  pairs_to_label.csv\n", "utf-8")
    h.registrar_congelamento(
        raiz,
        {
            "config_avaliacao": "configs/avaliacao.yaml",
            "validacao": "dados/processados/validacao_pxp.parquet",
            "teste": "dados/processados/teste_pxp.parquet",
        },
        raiz / "configs" / "congelamento_avaliacao.json",
        "2026-11-16",
    )
    return raiz


def _vi(p: dict) -> f.ValidacaoDeInferencia:
    return f.ValidacaoDeInferencia(p["validacao_inferencia"], 4, 1)


def _saida(
    raiz: Path,
    manifesto: dict,
    chave: str,
    split: str,
    n_a: dict[str, int],
    destino: Path,
    *,
    lora: str | None = LORA,
    **mut,
) -> Path:
    """Saída falsa da plataforma: K amostras por id, `n_a[id]` delas `A`, prompt do exportado."""
    ds_id = manifesto[chave]
    exportado = pd.read_parquet(
        raiz
        / "dados/processados/plataforma"
        / ds_id.replace("/", "__")
        / "splits"
        / f"{split}.parquet"
    )
    linhas = []
    for id_, user in zip(exportado["id"], exportado["user"]):
        for i in range(K):
            linhas.append(
                {
                    "id": id_,
                    "model": BASE,
                    "lora_path": lora,
                    "dataset_id": ds_id,
                    "user": user,
                    "model_answer": "A" if i < n_a[id_] else "B",
                    "error_message": None,
                    "sample_index": i,
                }
            )
    df = pd.DataFrame(linhas)
    for coluna, valor in mut.items():
        df[coluna] = valor
    df.to_parquet(destino, index=False)
    return destino


VAL = {"cc0000000001": 3, "cc0000000002": 1}  # scores 0.75 (match) e 0.25 (não match)
TESTE = {"dd0000000001": 4, "dd0000000002": 0}
TAIL = {"tail_00000": 4, "tail_00001": 2, "tail_00002": 0}


@pytest.fixture
def ctx(tmp_path, particoes_05):
    raiz = _montar_raiz(tmp_path, particoes_05)
    vi = _vi(particoes_05)
    manifesto = f.exportar(
        "pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: vi, n_tail_esperado=3
    )
    return {"raiz": raiz, "vi": vi, "manifesto": manifesto, "tmp": tmp_path, "p": particoes_05}


def _importar(ctx, conjunto, saida, variante="lora"):
    return f.importar(
        "pxp",
        conjunto,
        variante,
        saida,
        raiz=ctx["raiz"],
        validacao_na_blocagem_fn=lambda r: ctx["vi"],
    )


def _validacao(ctx, **mut):
    s = _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_validacao_id", "validation", VAL,
        ctx["tmp"] / "val.parquet", **mut,
    )  # fmt: skip
    return _importar(ctx, "validacao", s)


def _congelar(ctx, variante="lora"):
    return f.congelar_limiar("pxp", variante, "2026-11-26", raiz=ctx["raiz"])


def _saida_teste(ctx, nome="teste.parquet", n_a=TESTE, **mut):
    return _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_teste_id", "test", n_a, ctx["tmp"] / nome, **mut
    )


def _saida_tail(ctx, **mut):
    return _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_tail_id", "test", TAIL, ctx["tmp"] / "tail.parquet",
        **mut,
    )  # fmt: skip


# ── exportar ────────────────────────────────────────────────────────────────────────────────────


def test_exportar_grava_os_datasets_o_manifesto_e_e_idempotente(ctx):
    raiz, m = ctx["raiz"], ctx["manifesto"]
    plataforma = raiz / "dados/processados/plataforma"
    for chave, split in (
        ("dataset_sft_id", "train"),
        ("dataset_sft_id", "validation"),
        ("dataset_validacao_id", "validation"),
        ("dataset_teste_id", "test"),
        ("dataset_tail_id", "test"),
    ):
        arquivo = plataforma / m[chave].replace("/", "__") / "splits" / f"{split}.parquet"
        assert arquivo.is_file(), arquivo
        meta = json.loads((arquivo.parent.parent / "metadata_tcc.json").read_text("utf-8"))
        assert meta["dataset_id"] == m[chave] and meta["dataset_kind"] == "instruction"
    assert m["datasets"][m["dataset_teste_id"]]["splits"]["test"]["linhas"] == 2
    assert m["ids_validacao"]["n"] == 2 and m["contagens"]["validacao_dentro_da_blocagem"] == 2
    gravado = json.loads(
        (raiz / "resultados/treino/manifesto_exportacao_pxp.json").read_text("utf-8")
    )
    assert gravado == m
    f._validar_manifesto(
        f.carregar_config_do_adaptador("pxp", raiz / "configs"), m, list(f.CHAVE_MANIFESTO.values())
    )
    assert list(plataforma.glob(".preparo-*")) == []  # preparo limpo
    outra = f.exportar(
        "pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: ctx["vi"], n_tail_esperado=3
    )
    assert outra == m  # mesmas entradas, mesmos hashes


def test_exportar_nunca_traz_rotulo_nem_colunas_proibidas_ao_teste_e_a_tail(ctx):
    raiz, m = ctx["raiz"], ctx["manifesto"]
    for chave in ("dataset_teste_id", "dataset_tail_id", "dataset_validacao_id"):
        for colunas in m["datasets"][m[chave]]["colunas"].values():
            assert colunas == ["id", "user"]
    assert "rotulo" not in f.ler_teste_sem_rotulo(raiz).columns
    assert set(f.ler_teste_sem_rotulo(raiz).columns) == {
        "id_par", "id_a", "id_b", "descricao_a", "descricao_b"
    }  # fmt: skip


def test_exportar_aborta_se_o_teste_exportado_nao_e_o_congelado(ctx):
    raiz = ctx["raiz"]
    teste = pd.read_parquet(raiz / "dados/processados/teste_pxp.parquet")
    teste.loc[0, "descricao_a"] = "OUTRO TEXTO"
    teste.to_parquet(raiz / "dados/processados/teste_pxp.parquet", index=False)
    with pytest.raises(h.CongelamentoViolado, match="teste"):
        f.exportar(
            "pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: ctx["vi"], n_tail_esperado=3
        )


def test_exportar_com_vazamento_nao_grava_nada(tmp_path, particoes_05):
    p = particoes_05
    p["treino"].loc[0, "descricao_a"] = p["teste"].loc[0, "descricao_a"]  # texto do teste no treino
    raiz = _montar_raiz(tmp_path, p)
    with pytest.raises(f.VazamentoDetectado):
        f.exportar("pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: _vi(p), n_tail_esperado=3)
    assert not (raiz / "dados/processados/plataforma").exists()
    assert not (raiz / "resultados").exists()


def test_exportar_com_titulo_do_benchmark_no_treino_aborta(tmp_path, particoes_05):
    p = particoes_05
    p["treino"].loc[3, "descricao_a"] = "camiseta azul algodao"  # título da TAIL, só outra caixa
    raiz = _montar_raiz(tmp_path, p)
    with pytest.raises(f.VazamentoDetectado, match="benchmark"):
        f.exportar("pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: _vi(p), n_tail_esperado=3)


def test_falha_no_meio_da_gravacao_nao_deixa_dataset_nem_manifesto(
    tmp_path, particoes_05, monkeypatch
):
    raiz = _montar_raiz(tmp_path, particoes_05)
    chamadas = {"n": 0}
    original = pd.DataFrame.to_parquet

    def quebra(self, *a, **kw):
        chamadas["n"] += 1
        if chamadas["n"] == 3:
            raise OSError("disco cheio simulado")
        return original(self, *a, **kw)

    monkeypatch.setattr(pd.DataFrame, "to_parquet", quebra)
    with pytest.raises(OSError, match="disco cheio"):
        f.exportar(
            "pxp",
            raiz=raiz,
            validacao_na_blocagem_fn=lambda r: _vi(particoes_05),
            n_tail_esperado=3,
        )
    plataforma = raiz / "dados/processados/plataforma"
    assert list(plataforma.iterdir()) == []  # nenhum dataset final nem pasta de preparo
    assert not (raiz / "resultados/treino/manifesto_exportacao_pxp.json").exists()


def test_dataset_existente_com_conteudo_diferente_nao_e_sobrescrito(ctx):
    raiz, m = ctx["raiz"], ctx["manifesto"]
    pasta = raiz / "dados/processados/plataforma" / m["dataset_teste_id"].replace("/", "__")
    alterado = pd.read_parquet(pasta / "splits" / "test.parquet").assign(user="x")
    alterado.to_parquet(pasta / "splits" / "test.parquet", index=False)
    with pytest.raises(FileExistsError, match="imutável"):
        f.exportar(
            "pxp", raiz=raiz, validacao_na_blocagem_fn=lambda r: ctx["vi"], n_tail_esperado=3
        )


def test_exportar_so_existe_para_o_pxp(ctx):
    with pytest.raises(NotImplementedError, match="pxd"):
        f.exportar("pxd", raiz=ctx["raiz"])


# ── importar a validação e escolher o limiar ────────────────────────────────────────────────────


def test_validacao_grava_predicoes_limiar_e_resumo(ctx):
    raiz = ctx["raiz"]
    pred = _validacao(ctx)
    ids = sorted(VAL)
    lido = h.ler_predicoes(
        raiz / "resultados/predicoes/produto_produto_validacao_cross_encoder_lora.parquet", ids
    )
    assert list(lido["id_par"]) == ids and set(lido["metodo"]) == {"cross_encoder_lora"}
    assert lido["limiar"].iloc[0] == pytest.approx(0.75)
    assert list(lido["predicao"]) == [True, False]
    assert pred["hash_config"].iloc[0] == lido["hash_config"].iloc[0]
    limiar = pd.read_csv(raiz / "resultados/treino/limiar_pxp_cross_encoder_lora.csv")
    assert list(limiar.columns) == f.COLUNAS_LIMIAR
    assert limiar.loc[0, "limiar_ponderado"] == pytest.approx(0.75)
    assert limiar.loc[0, "n_match"] == 1 and limiar.loc[0, "n_fora_da_blocagem"] == 4
    resumo = json.loads(
        (raiz / "resultados/treino/importacao_pxp_validacao_cross_encoder_lora.json").read_text(
            "utf-8"
        )
    )
    assert resumo["n_ids"] == 2 and resumo["lora_path"] == LORA
    assert "score" not in resumo and "id_par" not in resumo  # só agregados
    assert "limiares_pxp.csv" not in os.listdir(raiz / "resultados/treino")  # o congelado é outro


def test_validacao_e_refeita_enquanto_o_metodo_nao_esta_congelado(ctx):
    _validacao(ctx)
    _validacao(ctx)  # sobrescreve sem erro: ainda não há registro do método


def test_zero_shot_usa_o_mesmo_caminho_com_outro_metodo(ctx):
    s = _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_validacao_id", "validation", VAL,
        ctx["tmp"] / "zs.parquet", lora=None,
    )  # fmt: skip
    _importar(ctx, "validacao", s, variante="zero_shot")
    arquivo = ctx["raiz"] / "resultados/predicoes/produto_produto_validacao_llama_zero_shot.parquet"
    assert arquivo.is_file()
    assert (ctx["raiz"] / "resultados/treino/limiar_pxp_llama_zero_shot.csv").is_file()


def test_zero_shot_com_adaptador_e_lora_sem_adaptador_sao_recusados(ctx):
    com = _saida(
        ctx["raiz"],
        ctx["manifesto"],
        "dataset_validacao_id",
        "validation",
        VAL,
        ctx["tmp"] / "a.parquet",
    )
    with pytest.raises(ValueError, match="zero_shot"):
        _importar(ctx, "validacao", com, variante="zero_shot")
    sem = _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_validacao_id", "validation", VAL,
        ctx["tmp"] / "b.parquet", lora=None,
    )  # fmt: skip
    with pytest.raises(ValueError, match="lora"):
        _importar(ctx, "validacao", sem, variante="lora")


# ── saída da inferência inválida ────────────────────────────────────────────────────────────────


def test_saida_de_outro_dataset_ou_com_assistant_ou_prompt_diferente_e_recusada(ctx):
    with pytest.raises(ValueError, match="dataset_id"):
        _validacao(ctx, dataset_id="tcc-em-pxp-validacao-deadbeef")
    with pytest.raises(ValueError, match="assistant"):
        _validacao(ctx, assistant="A")
    with pytest.raises(ValueError, match="prompt"):
        _validacao(ctx, user="outro prompt")


def test_saida_no_formato_ai_dataset_traz_dataset_id_com_o_split(ctx):
    # modo ai.dataset (padrão da dharma-ai v0.5.10): a coluna vem `<id>:<eval_split>`
    ds = ctx["manifesto"]["dataset_validacao_id"]
    with pytest.raises(ValueError, match="dataset_id"):
        _validacao(ctx, dataset_id=f"{ds}:test")  # split errado
    pred = _validacao(ctx, dataset_id=f"{ds}:validation")
    assert len(pred) == len(VAL)


def test_adaptador_smoke_ou_de_outro_nome_e_recusado(ctx):
    with pytest.raises(ValueError, match="lora_path"):
        _validacao(ctx, lora_path=LORA + "-smoke")
    with pytest.raises(ValueError, match="lora_path"):
        _validacao(ctx, lora_path="orgteste/tcc-em/outro-adaptador")


def test_ids_que_nao_batem_ou_numericos_sao_recusados(ctx):
    raiz, m = ctx["raiz"], ctx["manifesto"]
    s = _saida(raiz, m, "dataset_validacao_id", "validation", VAL, ctx["tmp"] / "v.parquet")
    df = pd.read_parquet(s)
    df.loc[df["id"] == "cc0000000002", "id"] = "intruso"
    df.to_parquet(s, index=False)
    with pytest.raises(ValueError, match="fora do conjunto"):
        _importar(ctx, "validacao", s)
    df = pd.read_parquet(s).assign(id=lambda d: d["id"].map({"cc0000000001": 1, "intruso": 2}))
    df.to_parquet(s, index=False)
    with pytest.raises(ValueError, match="texto"):
        _importar(ctx, "validacao", s)


def test_resposta_fora_de_a_b_e_model_duplicado_sao_recusados(ctx):
    with pytest.raises(ValueError, match="inválid"):
        _validacao(ctx, model_answer="talvez")
    s = _saida(
        ctx["raiz"],
        ctx["manifesto"],
        "dataset_validacao_id",
        "validation",
        VAL,
        ctx["tmp"] / "m.parquet",
    )
    pd.read_parquet(s).assign(model_id=BASE).to_parquet(s, index=False)
    with pytest.raises(ValueError, match="model"):
        _importar(ctx, "validacao", s)


def test_falha_na_importacao_nao_grava_predicao_nem_limiar(ctx):
    with pytest.raises(ValueError):
        _validacao(ctx, model_answer="talvez")
    assert not list((ctx["raiz"] / "resultados").glob("predicoes/*"))
    assert not (ctx["raiz"] / "resultados/treino/limiar_pxp_cross_encoder_lora.csv").exists()


# ── congelamento do limiar e recusas do teste e da TAIL ─────────────────────────────────────────


def test_teste_sem_registro_do_metodo_recusa_antes_de_abrir_a_saida(ctx):
    _validacao(ctx)
    inexistente = ctx["tmp"] / "nao_existe.parquet"
    with pytest.raises(h.CongelamentoViolado, match="não congelado"):
        _importar(ctx, "teste", inexistente)  # recusa antes de tocar na saída
    assert not (ctx["raiz"] / "resultados/predicoes" / SEM_PREDICAO.format("teste")).exists()


def test_cadeia_completa_validacao_congelar_teste_e_tail(ctx):
    raiz = ctx["raiz"]
    _validacao(ctx)
    registro = _congelar(ctx)
    assert registro.name == "congelamento_avaliacao_pxp_cross_encoder_lora.json"
    insumos = json.loads(registro.read_text("utf-8"))["insumos"]
    assert {"limiar", "manifesto", "config", "template", "script_05", "registro_avaliacao"} <= set(
        insumos
    )
    with pytest.raises(FileExistsError):
        _congelar(ctx)  # ato único
    # o primeiro registro continua válido e intacto
    h.verificar_congelamento(raiz / "configs/congelamento_avaliacao.json", raiz)

    t = _importar(ctx, "teste", _saida_teste(ctx))
    assert t["limiar"].iloc[0] == pytest.approx(0.75) and list(t["predicao"]) == [True, False]
    h.ler_predicoes(raiz / "resultados/predicoes" / SEM_PREDICAO.format("teste"), sorted(TESTE))
    ta = _importar(ctx, "tail_benchmark", _saida_tail(ctx))
    assert list(ta["predicao"]) == [True, False, False]  # scores 1,0.5,0 com limiar 0.75
    h.ler_predicoes(
        raiz / "resultados/predicoes" / SEM_PREDICAO.format("tail_benchmark"), sorted(TAIL)
    )
    hashes = {
        pd.read_parquet(raiz / "resultados/predicoes" / SEM_PREDICAO.format(c))["hash_config"].iloc[
            0
        ]
        for c in ("validacao", "teste", "tail_benchmark")
    }
    assert len(hashes) == 1  # mesmo hash_config nos três conjuntos
    with pytest.raises(FileExistsError, match="uma vez"):
        _importar(ctx, "teste", _saida_teste(ctx, "t2.parquet"))
    with pytest.raises(h.CongelamentoViolado, match="congelado"):
        _validacao(ctx)  # depois do congelamento a validação não muda


def test_limiar_alterado_depois_do_registro_e_recusado(ctx):
    _validacao(ctx)
    _congelar(ctx)
    csv = ctx["raiz"] / "resultados/treino/limiar_pxp_cross_encoder_lora.csv"
    tabela = pd.read_csv(csv)
    tabela.loc[0, "limiar_ponderado"] = 0.1
    tabela.to_csv(csv, index=False)
    with pytest.raises(h.CongelamentoViolado, match="limiar"):
        _importar(ctx, "teste", _saida_teste(ctx))


def test_registro_da_avaliacao_alterado_e_recusado(ctx):
    _validacao(ctx)
    _congelar(ctx)
    (ctx["raiz"] / "configs/avaliacao.yaml").write_text(
        "seed: 1\nn_boot: 5\nnivel: 0.9\nmetodos: [tfidf]\n"
    )
    with pytest.raises(h.CongelamentoViolado):
        _importar(ctx, "teste", _saida_teste(ctx))


def test_config_template_ou_script_alterados_depois_do_registro_sao_recusados(ctx):
    _validacao(ctx)
    _congelar(ctx)
    template = ctx["raiz"] / "configs/template_prompt_pxp.yaml"
    template.write_text(template.read_text("utf-8") + "\n# alterado\n", "utf-8")
    with pytest.raises(h.CongelamentoViolado, match="template"):
        _importar(ctx, "teste", _saida_teste(ctx))


def test_hash_config_diferente_do_congelado_e_recusado(ctx):
    _validacao(ctx)
    _congelar(ctx)
    outro = _saida_teste(
        ctx, lora_path=LORA + "@outra-revisao"
    )  # mesmo adaptador, outra identidade
    with pytest.raises(h.CongelamentoViolado, match="hash_config"):
        _importar(ctx, "teste", outro)


def test_congelar_depois_de_ler_o_teste_e_recusado(ctx):
    _validacao(ctx)
    destino = ctx["raiz"] / "resultados/predicoes" / SEM_PREDICAO.format("teste")
    destino.write_bytes(b"x")
    with pytest.raises(ValueError, match="não congela nada"):
        _congelar(ctx)
    assert not (ctx["raiz"] / "configs/congelamento_avaliacao_pxp_cross_encoder_lora.json").exists()


def test_congelar_sem_validacao_importada_falha(ctx):
    with pytest.raises(FileNotFoundError):
        _congelar(ctx)


def test_um_registro_por_metodo_o_zero_shot_nao_depende_do_lora(ctx):
    s = _saida(
        ctx["raiz"], ctx["manifesto"], "dataset_validacao_id", "validation", VAL,
        ctx["tmp"] / "zs.parquet", lora=None,
    )  # fmt: skip
    _importar(ctx, "validacao", s, variante="zero_shot")
    _congelar(ctx, variante="zero_shot")
    z = _saida_teste(ctx, "zs_teste.parquet", lora_path=None)
    _importar(ctx, "teste", z, variante="zero_shot")
    assert (
        ctx["raiz"] / "resultados/predicoes/produto_produto_teste_llama_zero_shot.parquet"
    ).is_file()
    # o LoRA continua sem registro: o teste dele segue recusado
    with pytest.raises(h.CongelamentoViolado, match="não congelado"):
        _importar(ctx, "teste", _saida_teste(ctx, "lora_teste.parquet"))


@pytest.mark.parametrize(
    "arquivo",
    ["configs/finetuning_pxp.yaml", "scripts/05_finetuning.py"],
)
def test_config_ou_script_do_05_alterados_depois_do_registro_sao_recusados(ctx, arquivo):
    _validacao(ctx)
    _congelar(ctx)
    alvo = ctx["raiz"] / arquivo
    alvo.write_text(alvo.read_text("utf-8") + "\n# alterado\n", "utf-8")
    with pytest.raises(h.CongelamentoViolado, match="SHA-256"):
        _importar(ctx, "teste", _saida_teste(ctx))


# ── preparar-upload: pasta no layout do upload do webapp ────────────────────────────────────────


def _preparar(ctx, **kw):
    return f.preparar_upload("pxp", raiz=ctx["raiz"], commit="abc123", **kw)


def test_preparar_upload_grava_uma_pasta_por_dataset_com_o_id_como_nome(ctx):
    pastas = _preparar(ctx)
    base = ctx["raiz"] / "dados/processados/plataforma_upload"
    ids = {ctx["manifesto"][c] for c in f.CHAVE_MANIFESTO.values()}
    assert {p.name for p in pastas} == ids and all(p.parent == base for p in pastas)
    assert all("/" not in i for i in ids)  # o webapp usa o nome da pasta como id
    for ds_id in ids:
        arquivos = {
            str(p.relative_to(base / ds_id)) for p in (base / ds_id).rglob("*") if p.is_file()
        }
        assert "metadata.json" in arquivos
        assert all(a == "metadata.json" or a.startswith("splits/") for a in arquivos)


def test_preparar_upload_copia_os_parquets_byte_a_byte_e_escreve_o_metadata(ctx):
    _preparar(ctx)
    m = ctx["manifesto"]
    base = ctx["raiz"] / "dados/processados/plataforma_upload"
    for chave in ("sft", "validacao", "teste", "tail"):
        ds_id = m[f.CHAVE_MANIFESTO[chave]]
        origem = ctx["raiz"] / m["datasets"][ds_id]["diretorio"] / "splits"
        for arquivo in origem.glob("*.parquet"):
            copia = base / ds_id / "splits" / arquivo.name
            if list(pd.read_parquet(arquivo).columns) == list(pd.read_parquet(copia).columns):
                assert copia.read_bytes() == arquivo.read_bytes()  # sem coluna a tirar: cópia exata
        meta = json.loads((base / ds_id / "metadata.json").read_text("utf-8"))
        assert meta["dataset_kind"] == "instruction" and "dataset_id" not in meta
        assert meta["extra_metadata"]["tcc_git_commit"] == "abc123"
        assert meta["column_descriptions"] and meta["description"] and meta["collected_how"]
        assert meta["assistant_required"] is (chave == "sft")  # validação, teste e TAIL: sem rótulo


def test_preparar_upload_e_idempotente_e_recusa_pasta_diferente(ctx):
    pastas = _preparar(ctx)
    assert _preparar(ctx) == pastas  # mesma exportação: nada a refazer
    extra = pastas[0] / "splits" / "intruso.parquet"
    extra.write_bytes(b"x")
    with pytest.raises(FileExistsError, match="difere"):
        _preparar(ctx)
    extra.unlink()
    (pastas[0] / "metadata.json").write_text("{}", "utf-8")
    with pytest.raises(FileExistsError, match="difere"):
        _preparar(ctx)


def test_preparar_upload_um_dataset_so_e_recusa_o_desconhecido(ctx):
    pastas = _preparar(ctx, datasets_escolhidos=["teste"])
    assert [p.name for p in pastas] == [ctx["manifesto"]["dataset_teste_id"]]
    with pytest.raises(ValueError, match="desconhecido"):
        _preparar(ctx, datasets_escolhidos=["outro"])


def test_preparar_upload_recusa_exportacao_alterada(ctx):
    m = ctx["manifesto"]
    arquivo = (
        ctx["raiz"] / m["datasets"][m["dataset_teste_id"]]["diretorio"] / "splits" / "test.parquet"
    )
    pd.read_parquet(arquivo).assign(rotulo="match").to_parquet(arquivo, index=False)  # vazaria
    with pytest.raises(ValueError, match="difere do manifesto"):
        _preparar(ctx)
    assert not (ctx["raiz"] / "dados/processados/plataforma_upload").exists()


def test_preparar_upload_recusa_id_com_barra(ctx):
    cfg_path = ctx["raiz"] / "configs/finetuning_pxp.yaml"
    cfg = yaml.safe_load(cfg_path.read_text("utf-8"))
    cfg["dados"]["dataset_teste_prefixo"] = "tcc-em/pxp-teste"
    cfg_path.write_text(yaml.safe_dump(cfg), "utf-8")
    with pytest.raises(ValueError, match="não corresponde"):  # o id exportado usa outro prefixo
        _preparar(ctx, datasets_escolhidos=["teste"])


def test_preparar_upload_escreve_o_manifesto_completo_que_a_tela_valida(ctx):
    """A tela de upload confere `splits`, `columns` e `row_count` do metadata.json contra a
    pasta (campos que a biblioteca deriva ao salvar) e exige as mesmas colunas em todo arquivo."""
    pastas = _preparar(ctx)
    for pasta in pastas:
        meta = json.loads((pasta / "metadata.json").read_text("utf-8"))
        arquivos = sorted((pasta / "splits").glob("*.parquet"))
        dfs = {a.stem: pd.read_parquet(a) for a in arquivos}
        assert meta["splits"] == sorted(dfs) and meta["schema_version"] == 1
        colunas = [list(df.columns) for df in dfs.values()]
        assert all(c == colunas[0] for c in colunas)  # mesmas colunas em todos os arquivos
        assert meta["columns"] == colunas[0] and "user" in meta["columns"]
        assert meta["row_count"] == sum(len(df) for df in dfs.values())
        assert set(meta["column_descriptions"]) == set(meta["columns"])


def test_preparar_upload_tira_so_a_coluna_que_nao_esta_em_todos_os_splits(ctx):
    # o SFT exportado tem `origem` só no treino; a tela exige colunas iguais, então ela sai da
    # pasta (fica no manifesto local, que guarda a proveniência) sem mudar nenhuma linha
    m = ctx["manifesto"]
    ds_id = m["dataset_sft_id"]
    colunas = m["datasets"][ds_id]["colunas"]
    assert set(colunas["train"]) - set(colunas["validation"]) == {"origem"}
    pasta = _preparar(ctx, datasets_escolhidos=["sft"])[0]
    origem = ctx["raiz"] / m["datasets"][ds_id]["diretorio"] / "splits"
    for split in ("train", "validation"):
        enviado = pd.read_parquet(pasta / "splits" / f"{split}.parquet")
        exportado = pd.read_parquet(origem / f"{split}.parquet")
        assert "origem" not in enviado.columns
        pd.testing.assert_frame_equal(enviado, exportado[list(enviado.columns)])
