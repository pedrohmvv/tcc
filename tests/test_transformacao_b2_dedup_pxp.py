"""
test_transformacao_b2_dedup_pxp.py — Camada 2: pares repetidos da B2, em memória e em `tmp_path`
(spec 001, design-treino-pxp §8; ADR-0015; pendência A5).

Lojas diferentes vendem o mesmo texto, então a B2 traz pares diferentes (ids diferentes) com o
**mesmo par de textos**. Medido em 2026-11-20 na base real: 549 dos 3.974 pares repetem o par de
textos de outro par (214 grupos), e entre os anotados os rótulos repetidos nunca divergiram. Regra
sob teste:

* o treino mantém **um** par por par de textos (comparação estrita: só caixa e espaços, nunca
  acento nem pontuação) e recusa rótulos divergentes entre repetidos;
* a planilha restante (nova, derivada) leva só os pendentes que não repetem texto já decidido pelo
  autor (`match`, `nao_match` ou `incerto`) nem outro pendente; a planilha original nunca é tocada;
* a consolidação das duas planilhas é o que o treino lê.

Os textos são sintéticos, escritos para o teste.
"""

import importlib.util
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


construcao = _load("03_construcao_dataset.py")

K = 20
CORTE = 0.4
SEED = 42

# gin: 3 produtos, mesmo texto (caixa e espaço diferem em g2) -> 3 pares com a MESMA chave
# rum: 3 produtos, mesmo texto -> 3 pares com a mesma chave
# mel: 2 produtos, par único
TEXTOS = [
    ("g1", "gin bombay sapphire 750ml", "loja_a"),
    ("g2", "Gin  Bombay Sapphire 750ML", "loja_b"),
    ("g3", "gin bombay sapphire 750ml", "loja_c"),
    ("r1", "rum montilla carta ouro 1l", "loja_a"),
    ("r2", "rum montilla carta ouro 1l", "loja_b"),
    ("r3", "rum montilla carta ouro 1l", "loja_c"),
    ("m1", "mel silvestre 300g", "loja_a"),
    ("m2", "mel silvestre puro 300g", "loja_b"),
]


@pytest.fixture
def treino() -> pd.DataFrame:
    df = pd.DataFrame(TEXTOS, columns=["id_produto", "descricao", "loja"])
    df["texto_normalizado"] = df["descricao"].str.lower().str.split().str.join(" ")
    df["und_val"] = [float(i + 1) for i in range(len(df))]
    df["und_med"] = "KG"
    df["componente"] = df["id_produto"]
    return df


@pytest.fixture
def pares(treino) -> pd.DataFrame:
    return construcao.selecionar_pares_b2(treino, K, CORTE)


@pytest.fixture
def planilha(treino, pares) -> pd.DataFrame:
    return construcao.montar_planilha_b2(pares, treino, SEED)


def _rotular(planilha: pd.DataFrame, rotulos: dict[tuple[str, str], str]) -> pd.DataFrame:
    planilha = planilha.copy()
    for (a, b), rotulo in rotulos.items():
        mascara = (planilha["id_a"] == a) & (planilha["id_b"] == b)
        assert mascara.sum() == 1, f"par {a}-{b} não está na planilha da fixture"
        planilha.loc[mascara, "rotulo"] = rotulo
    return planilha


def test_fixture_tem_os_sete_pares_esperados(pares):
    assert set(zip(pares["id_a"], pares["id_b"], strict=True)) == {
        ("g1", "g2"),
        ("g1", "g3"),
        ("g2", "g3"),
        ("r1", "r2"),
        ("r1", "r3"),
        ("r2", "r3"),
        ("m1", "m2"),
    }


# ── chave_texto_par ──────────────────────────────────────────────────────────


def test_chave_ignora_caixa_espacos_e_a_ordem_dos_lados():
    chave = construcao.chave_texto_par("Gin  Bombay 750ML", "gin bombay 750ml ")

    assert chave == construcao.chave_texto_par("gin bombay 750ml", "GIN BOMBAY  750ML")
    assert chave == construcao.chave_texto_par("gin bombay 750ml", "gin bombay 750ml")


def test_chave_nao_junta_acento_nem_pontuacao():
    assert construcao.chave_texto_par("cafe pilao 500g", "x") != construcao.chave_texto_par(
        "café pilao 500g", "x"
    )
    assert construcao.chave_texto_par("leite 1,5l", "x") != construcao.chave_texto_par(
        "leite 15l", "x"
    )


# ── deduplicar_b2_por_texto ──────────────────────────────────────────────────


@pytest.fixture
def b2_repetido(treino, pares, planilha) -> pd.DataFrame:
    todos = {(a, b): "match" for a, b in zip(pares["id_a"], pares["id_b"], strict=True)}
    anotada = _rotular(planilha, todos)
    return construcao.ingerir_anotacao_b2(anotada, pares, treino)


def test_ingestao_sozinha_ainda_traz_os_repetidos(b2_repetido):
    assert len(b2_repetido) == 7


def test_dedup_mantem_um_par_por_par_de_textos(b2_repetido):
    unico = construcao.deduplicar_b2_por_texto(b2_repetido)

    assert len(unico) == 3  # um de gin, um de rum, o mel
    chaves = [
        construcao.chave_texto_par(a, b)
        for a, b in zip(unico["descricao_a"], unico["descricao_b"], strict=True)
    ]
    assert len(set(chaves)) == 3


def test_dedup_escolhe_o_de_menor_id_par_e_nao_depende_da_ordem(b2_repetido):
    esperado = construcao.deduplicar_b2_por_texto(b2_repetido)
    embaralhado = b2_repetido.sample(frac=1, random_state=7)

    obtido = construcao.deduplicar_b2_por_texto(embaralhado)

    assert sorted(obtido["id_par"]) == sorted(esperado["id_par"])
    grupo_gin = b2_repetido[b2_repetido["id_a"].str.startswith("g")]
    assert grupo_gin["id_par"].min() in set(esperado["id_par"])


def test_dedup_mantem_as_colunas_do_contrato_do_treino(b2_repetido):
    unico = construcao.deduplicar_b2_por_texto(b2_repetido)

    assert list(unico.columns) == construcao.COLUNAS_PARES_TREINO_PXP


def test_dedup_sem_repeticao_devolve_o_mesmo_conjunto(b2_repetido):
    sem_repeticao = construcao.deduplicar_b2_por_texto(b2_repetido)

    de_novo = construcao.deduplicar_b2_por_texto(sem_repeticao)

    assert sorted(de_novo["id_par"]) == sorted(sem_repeticao["id_par"])


def test_dedup_com_rotulos_divergentes_no_mesmo_texto_falha_nomeando_os_pares(
    treino, pares, planilha
):
    anotada = _rotular(planilha, {("g1", "g2"): "match", ("g1", "g3"): "nao_match"})
    b2 = construcao.ingerir_anotacao_b2(anotada, pares, treino)
    ids = sorted(b2["id_par"])

    with pytest.raises(ValueError) as erro:
        construcao.deduplicar_b2_por_texto(b2)

    for id_par in ids:
        assert id_par in str(erro.value)


def test_dedup_de_quadro_vazio_devolve_vazio_com_as_colunas(treino, pares, planilha):
    vazio = construcao.ingerir_anotacao_b2(planilha, pares, treino)

    resultado = construcao.deduplicar_b2_por_texto(vazio)

    assert resultado.empty
    assert list(resultado.columns) == construcao.COLUNAS_PARES_TREINO_PXP


# ── barreira do treino ───────────────────────────────────────────────────────


def test_barreira_do_treino_recusa_b2_com_par_de_textos_repetido(treino, b2_repetido):
    with pytest.raises(AssertionError, match="repet"):
        construcao.verificar_treino_pxp(b2_repetido, treino)


def test_barreira_do_treino_aceita_b2_deduplicado(treino, b2_repetido):
    construcao.verificar_treino_pxp(construcao.deduplicar_b2_por_texto(b2_repetido), treino)


# ── montar_planilha_b2_restante ──────────────────────────────────────────────


def test_restante_exclui_anotados_e_pendentes_que_repetem_texto_ja_anotado(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "match"})

    restante = construcao.montar_planilha_b2_restante(anotada)

    ids = set(zip(restante["id_a"], restante["id_b"], strict=True))
    assert not {("g1", "g2"), ("g1", "g3"), ("g2", "g3")} & ids


def test_restante_mantem_um_so_pendente_por_par_de_textos(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "match"})

    restante = construcao.montar_planilha_b2_restante(anotada)

    ids = set(zip(restante["id_a"], restante["id_b"], strict=True))
    assert len(ids & {("r1", "r2"), ("r1", "r3"), ("r2", "r3")}) == 1
    assert ("m1", "m2") in ids
    assert len(restante) == 2


def test_restante_escolhe_o_primeiro_da_ordem_da_planilha(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "match"})
    rum = anotada[anotada["id_a"].str.startswith("r")]
    primeiro = (rum.iloc[0]["id_a"], rum.iloc[0]["id_b"])

    restante = construcao.montar_planilha_b2_restante(anotada)

    ids = set(zip(restante["id_a"], restante["id_b"], strict=True))
    assert primeiro in ids


def test_restante_trata_incerto_como_decidido(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "incerto"})

    restante = construcao.montar_planilha_b2_restante(anotada)

    ids = set(zip(restante["id_a"], restante["id_b"], strict=True))
    assert not {("g1", "g3"), ("g2", "g3")} & ids


def test_restante_mantem_colunas_ordem_origem_e_rotulo_vazio(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "match"})

    restante = construcao.montar_planilha_b2_restante(anotada)

    assert list(restante.columns) == list(planilha.columns)
    assert (restante["rotulo"] == "").all()
    assert (restante["origem"] == "treino_b2").all()
    posicao = {id_par: i for i, id_par in enumerate(anotada["id_par"])}
    ordem = [posicao[i] for i in restante["id_par"]]
    assert ordem == sorted(ordem)


def test_restante_nao_traz_nenhum_par_ja_anotado(planilha):
    anotada = _rotular(planilha, {("g1", "g2"): "match", ("m1", "m2"): "nao_match"})

    restante = construcao.montar_planilha_b2_restante(anotada)

    assert not set(restante["id_par"]) & set(anotada.loc[anotada["rotulo"] != "", "id_par"])


def test_restante_sem_nada_a_anotar_levanta_erro(planilha):
    tudo = planilha.assign(rotulo="nao_match")

    with pytest.raises(ValueError, match="nada"):
        construcao.montar_planilha_b2_restante(tudo)


# ── consolidar_planilhas_b2 ──────────────────────────────────────────────────


def test_consolidacao_traz_as_anotacoes_das_duas_planilhas(planilha, pares):
    original = _rotular(planilha, {("g1", "g2"): "match"})
    restante = construcao.montar_planilha_b2_restante(original)
    restante = _rotular(restante, {("m1", "m2"): "nao_match"})

    efetiva = construcao.consolidar_planilhas_b2(original, restante)

    rotulos = {
        (a, b): r
        for a, b, r in zip(efetiva["id_a"], efetiva["id_b"], efetiva["rotulo"], strict=True)
    }
    assert rotulos[("g1", "g2")] == "match"
    assert rotulos[("m1", "m2")] == "nao_match"
    assert len(efetiva) == len(original)
    construcao.validar_anotacao_b2(efetiva, pares)  # continua casando com os pares congelados


def test_consolidacao_nao_apaga_anotacao_da_original_com_restante_pendente(planilha):
    original = _rotular(planilha, {("g1", "g2"): "match"})
    restante = construcao.montar_planilha_b2_restante(original)

    efetiva = construcao.consolidar_planilhas_b2(original, restante)

    anotados = efetiva[efetiva["rotulo"] != ""]
    assert len(anotados) == 1


def test_consolidacao_nao_altera_as_entradas(planilha):
    original = _rotular(planilha, {("g1", "g2"): "match"})
    restante = _rotular(construcao.montar_planilha_b2_restante(original), {("m1", "m2"): "match"})
    antes = (original.copy(), restante.copy())

    construcao.consolidar_planilhas_b2(original, restante)

    pd.testing.assert_frame_equal(original, antes[0])
    pd.testing.assert_frame_equal(restante, antes[1])


def test_consolidacao_com_par_da_restante_fora_da_original_levanta_erro(planilha):
    original = _rotular(planilha, {("g1", "g2"): "match"})
    restante = construcao.montar_planilha_b2_restante(original).copy()
    restante.loc[restante.index[0], "id_par"] = "inexistente0"

    with pytest.raises(ValueError, match="inexistente0"):
        construcao.consolidar_planilhas_b2(original, restante)


def test_consolidacao_com_rotulos_conflitantes_levanta_erro_com_o_id(planilha):
    original = _rotular(planilha, {("m1", "m2"): "match"})
    restante = original[original["rotulo"] != ""].assign(rotulo="nao_match")
    id_par = restante.iloc[0]["id_par"]

    with pytest.raises(ValueError, match=id_par):
        construcao.consolidar_planilhas_b2(original, restante)


def test_consolidacao_aceita_o_mesmo_rotulo_nas_duas(planilha):
    original = _rotular(planilha, {("m1", "m2"): "match"})
    restante = original[original["rotulo"] != ""]

    efetiva = construcao.consolidar_planilhas_b2(original, restante)

    assert (efetiva["rotulo"] != "").sum() == 1


# ── gerar_planilha_b2_restante_pxp (disco) ───────────────────────────────────


@pytest.fixture
def diretorio(tmp_path, planilha, pares) -> object:
    anotada = _rotular(planilha, {("g1", "g2"): "match"})
    anotada.to_csv(tmp_path / construcao.ARQUIVO_PLANILHA_B2_PXP, sep=";", index=False)
    pares[["id_a", "id_b"]].to_csv(tmp_path / construcao.ARQUIVO_PARES_B2_PXP, index=False)
    return tmp_path


def test_nome_do_arquivo_da_planilha_restante():
    assert construcao.ARQUIVO_PLANILHA_B2_RESTANTE_PXP == "anotacoes_treino_b2_pxp_restante.csv"


def test_gera_arquivo_novo_sem_tocar_na_planilha_original(diretorio):
    original = diretorio / construcao.ARQUIVO_PLANILHA_B2_PXP
    antes = original.read_bytes()

    caminho = construcao.gerar_planilha_b2_restante_pxp(diretorio)

    assert caminho == diretorio / construcao.ARQUIVO_PLANILHA_B2_RESTANTE_PXP
    assert caminho.exists()
    assert original.read_bytes() == antes
    gerada = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    assert len(gerada) == 2


def test_nunca_sobrescreve_a_restante_onde_o_autor_anota(diretorio):
    caminho = construcao.gerar_planilha_b2_restante_pxp(diretorio)
    gerada = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    gerada.loc[0, "rotulo"] = "match"
    gerada.to_csv(caminho, sep=";", index=False)
    anotada = caminho.read_bytes()

    construcao.gerar_planilha_b2_restante_pxp(diretorio)

    assert caminho.read_bytes() == anotada


def test_sem_pares_congelados_da_b2_falha_sem_gravar(tmp_path, planilha):
    planilha.to_csv(tmp_path / construcao.ARQUIVO_PLANILHA_B2_PXP, sep=";", index=False)

    with pytest.raises((ValueError, FileNotFoundError)):
        construcao.gerar_planilha_b2_restante_pxp(tmp_path)

    assert not (tmp_path / construcao.ARQUIVO_PLANILHA_B2_RESTANTE_PXP).exists()


def test_sem_a_planilha_original_falha_sem_gravar(tmp_path):
    with pytest.raises(FileNotFoundError):
        construcao.gerar_planilha_b2_restante_pxp(tmp_path)

    assert not (tmp_path / construcao.ARQUIVO_PLANILHA_B2_RESTANTE_PXP).exists()


# ── CLI ──────────────────────────────────────────────────────────────────────


def test_flag_b2_restante_existe_e_e_exclusiva():
    assert construcao._argumentos(["--b2-restante"]).b2_restante is True
    assert construcao._argumentos([]).b2_restante is False
    with pytest.raises(SystemExit):
        construcao._argumentos(["--b2-restante", "--reteste"])
