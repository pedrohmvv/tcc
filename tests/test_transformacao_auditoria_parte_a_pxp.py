"""
test_transformacao_auditoria_parte_a_pxp.py — Camada 2: auditoria humana dos rótulos da parte A
do treino produto × produto, em memória e em `tmp_path` (ADR-0015; design-treino-pxp §5 e §6).

Os positivos da parte A (`pos_*`) são certos por construção (o texto do próprio produto,
perturbado, com o tamanho preservado) e os negativos (`neg_tamanho`) são certos pelo tamanho, mas
nenhum dos dois foi conferido por uma pessoa. A auditoria sorteia, com seed, N positivos de cada
tipo e alguns negativos, embaralha tudo numa planilha **às cegas** (sem tipo, sem rótulo
automático, sem id sintético, com os lados sorteados para o texto original não ficar sempre em A)
e guarda a chave (origem real, rótulo automático, lado perturbado) num arquivo separado, que o
autor só abre depois de anotar. Os textos são sintéticos, escritos para o teste.
"""

import importlib.util
import os

import pandas as pd
import pytest
import yaml

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


construcao = _load("03_construcao_dataset.py")

POSITIVAS = ("pos_unidade", "pos_ordem", "pos_abreviacao", "pos_ruido")
SEED = 44
N_POR_TIPO = 5
N_NEGATIVOS = 6


def _auto(n: int = 12) -> pd.DataFrame:
    """Parte A sintética: `n` pares de cada origem positiva e `n` negativos, mais 3 da TAIL."""
    linhas = []
    for k, origem in enumerate((*POSITIVAS, "neg_tamanho")):
        for i in range(n):
            positivo = origem != "neg_tamanho"
            id_a = f"real_{origem}_{i}"
            id_b = f"sint_{origem}_{i}" if positivo else f"real2_{origem}_{i}"
            linhas.append(
                {
                    "id_par": construcao._hash_curto(f"{id_a}|{id_b}"),
                    "id_a": id_a,
                    "descricao_a": f"produto t{k} {i} marca x 500g",
                    "und_val_a": 500.0,
                    "und_med_a": "G",
                    "id_b": id_b,
                    "descricao_b": (
                        f"produto t{k} {i} marca x 0,5kg"
                        if positivo
                        else f"produto outro t{k} {i} marca y 1kg"
                    ),
                    "und_val_b": 500.0 if positivo else 1000.0,
                    "und_med_b": "G" if positivo else "KG",
                    "tipo_par": "produto_produto",
                    "origem": origem,
                    "rotulo": "match" if positivo else "nao_match",
                }
            )
    for i in range(3):  # a TAIL nunca entra na auditoria da parte A
        linhas.append({**linhas[0], "id_par": f"tail{i}", "origem": "tail_variante"})
    return pd.DataFrame(linhas, columns=construcao.COLUNAS_PARES_TREINO_PXP)


@pytest.fixture
def auto() -> pd.DataFrame:
    return _auto()


@pytest.fixture
def montada(auto):
    return construcao.montar_auditoria_parte_a(auto, N_POR_TIPO, N_NEGATIVOS, SEED)


def test_sorteia_n_positivos_de_cada_tipo_e_n_negativos(montada):
    _, chave = montada

    contagem = chave["origem"].value_counts().to_dict()
    assert {o: contagem[o] for o in POSITIVAS} == {o: N_POR_TIPO for o in POSITIVAS}
    assert contagem["neg_tamanho"] == N_NEGATIVOS
    assert len(chave) == N_POR_TIPO * len(POSITIVAS) + N_NEGATIVOS


def test_so_sorteia_da_parte_a_nunca_da_tail(montada):
    _, chave = montada

    assert set(chave["origem"]) <= {*POSITIVAS, "neg_tamanho"}


def test_planilha_tem_as_colunas_da_planilha_do_teste_sem_rotulo_e_com_origem_neutra(montada):
    planilha, _ = montada

    assert list(planilha.columns) == construcao.COLUNAS_PLANILHA_TESTE_PXP
    assert (planilha["rotulo"] == "").all()
    assert set(planilha["origem"]) == {"auditoria_parte_a"}
    assert (planilha["tipo_par"] == "produto_produto").all()


def test_planilha_nao_revela_tipo_nem_rotulo_automatico_nem_id_sintetico(montada):
    planilha, _ = montada

    texto = planilha.astype(str).apply(lambda coluna: coluna.str.cat(sep=" ")).str.cat(sep=" ")
    for pista in ("sint_", "pos_", "neg_tamanho", "tail_"):
        assert pista not in texto
    assert not {"estrato", "score", "prob_inclusao"} & set(planilha.columns)


def test_o_lado_perturbado_cai_nos_dois_lados(montada):
    _, chave = montada

    positivos = chave[chave["origem"].isin(POSITIVAS)]
    assert set(positivos["lado_perturbado"]) == {"a", "b"}
    assert set(chave.loc[chave["origem"] == "neg_tamanho", "lado_perturbado"]) == {""}


def test_texto_e_unidade_de_cada_lado_acompanham_o_sorteio_do_lado(montada, auto):
    planilha, chave = montada
    por_id = auto.set_index("id_par")
    linhas = planilha.set_index("id_par")

    for id_par, sorteio in chave.set_index("id_par").iterrows():
        original = por_id.loc[id_par]
        a, b = linhas.loc[id_par, "descricao_a"], linhas.loc[id_par, "descricao_b"]
        if sorteio["lado_perturbado"] == "b" or sorteio["origem"] == "neg_tamanho":
            assert (a, b) == (original["descricao_a"], original["descricao_b"])
        else:
            assert (a, b) == (original["descricao_b"], original["descricao_a"])


def test_chave_traz_origem_real_rotulo_automatico_e_lado(montada):
    _, chave = montada

    assert list(chave.columns) == ["id_par", "origem", "rotulo_auto", "lado_perturbado"]
    assert set(chave.loc[chave["origem"].isin(POSITIVAS), "rotulo_auto"]) == {"match"}
    assert set(chave.loc[chave["origem"] == "neg_tamanho", "rotulo_auto"]) == {"nao_match"}


def test_planilha_e_chave_cobrem_os_mesmos_id_par(montada):
    planilha, chave = montada

    assert sorted(planilha["id_par"]) == sorted(chave["id_par"])
    assert planilha["id_par"].is_unique


def test_a_ordem_embaralha_os_tipos_em_vez_de_agrupa_los(montada):
    planilha, chave = montada
    origem = chave.set_index("id_par").loc[planilha["id_par"], "origem"].tolist()

    trocas = sum(1 for x, y in zip(origem, origem[1:], strict=False) if x != y)

    assert trocas >= len(origem) // 2


def test_mesma_seed_repete_e_outra_seed_muda(auto):
    a1 = construcao.montar_auditoria_parte_a(auto, N_POR_TIPO, N_NEGATIVOS, SEED)
    a2 = construcao.montar_auditoria_parte_a(auto, N_POR_TIPO, N_NEGATIVOS, SEED)
    b = construcao.montar_auditoria_parte_a(auto, N_POR_TIPO, N_NEGATIVOS, SEED + 1)

    pd.testing.assert_frame_equal(a1[0], a2[0])
    pd.testing.assert_frame_equal(a1[1], a2[1])
    assert list(a1[0]["id_par"]) != list(b[0]["id_par"])


def test_nao_depende_da_ordem_das_linhas_de_entrada(auto):
    esperado = construcao.montar_auditoria_parte_a(auto, N_POR_TIPO, N_NEGATIVOS, SEED)
    embaralhado = auto.sample(frac=1, random_state=3).reset_index(drop=True)

    obtido = construcao.montar_auditoria_parte_a(embaralhado, N_POR_TIPO, N_NEGATIVOS, SEED)

    pd.testing.assert_frame_equal(esperado[0], obtido[0])
    pd.testing.assert_frame_equal(esperado[1], obtido[1])


def test_faltar_par_de_uma_origem_levanta_erro_nomeando_so_ela(auto):
    escasso = auto[~((auto["origem"] == "pos_ordem") & (auto.groupby("origem").cumcount() >= 2))]

    with pytest.raises(ValueError, match="pos_ordem"):
        construcao.montar_auditoria_parte_a(escasso, N_POR_TIPO, N_NEGATIVOS, SEED)


def test_n_nao_positivo_levanta_erro(auto):
    with pytest.raises(ValueError, match="n_por_tipo"):
        construcao.montar_auditoria_parte_a(auto, 0, N_NEGATIVOS, SEED)


# ── config ───────────────────────────────────────────────────────────────────


def _config(tmp_path, **mudancas):
    cfg = {"seed": SEED, "n_por_tipo": N_POR_TIPO, "n_negativos": N_NEGATIVOS, **mudancas}
    caminho = tmp_path / "auditoria.yaml"
    caminho.write_text(yaml.safe_dump(cfg))
    return caminho


def test_config_valida_le_as_tres_chaves(tmp_path):
    cfg = construcao.carregar_config_auditoria_parte_a_pxp(_config(tmp_path))

    assert cfg == {"seed": SEED, "n_por_tipo": N_POR_TIPO, "n_negativos": N_NEGATIVOS}


@pytest.mark.parametrize("chave", ["seed", "n_por_tipo", "n_negativos"])
def test_config_sem_a_chave_levanta_erro_nomeando_a_chave(tmp_path, chave):
    cfg = {"seed": SEED, "n_por_tipo": N_POR_TIPO, "n_negativos": N_NEGATIVOS}
    del cfg[chave]
    caminho = tmp_path / "auditoria.yaml"
    caminho.write_text(yaml.safe_dump(cfg))

    with pytest.raises(ValueError, match=chave):
        construcao.carregar_config_auditoria_parte_a_pxp(caminho)


def test_config_com_n_por_tipo_nao_positivo_levanta_erro(tmp_path):
    with pytest.raises(ValueError, match="n_por_tipo"):
        construcao.carregar_config_auditoria_parte_a_pxp(_config(tmp_path, n_por_tipo=0))


# ── disco ────────────────────────────────────────────────────────────────────


@pytest.fixture
def diretorio(tmp_path, auto):
    auto.to_parquet(tmp_path / construcao.ARQUIVO_PARES_TREINO_AUTO_PXP, index=False)
    return tmp_path


def test_nomes_dos_arquivos():
    assert construcao.ARQUIVO_PLANILHA_AUDITORIA_PARTE_A_PXP == (
        "anotacoes_auditoria_parte_a_pxp.csv"
    )
    assert construcao.ARQUIVO_CHAVE_AUDITORIA_PARTE_A_PXP == "auditoria_parte_a_pxp_chave.csv"


def test_grava_planilha_e_chave_com_ponto_e_virgula_na_planilha(diretorio):
    planilha, chave = construcao.gerar_auditoria_parte_a_pxp(diretorio, _config(diretorio))

    lida = pd.read_csv(planilha, sep=";", dtype=str, keep_default_na=False)
    assert len(lida) == N_POR_TIPO * 4 + N_NEGATIVOS
    assert list(lida.columns) == construcao.COLUNAS_PLANILHA_TESTE_PXP
    assert len(pd.read_csv(chave)) == len(lida)


def test_nunca_sobrescreve_a_planilha_nem_a_chave(diretorio):
    cfg = _config(diretorio)
    planilha, chave = construcao.gerar_auditoria_parte_a_pxp(diretorio, cfg)
    anotada = pd.read_csv(planilha, sep=";", dtype=str, keep_default_na=False)
    anotada.loc[0, "rotulo"] = "match"  # o autor começou a anotar
    anotada.to_csv(planilha, sep=";", index=False)
    antes = (planilha.read_bytes(), chave.read_bytes())

    construcao.gerar_auditoria_parte_a_pxp(diretorio, cfg)

    assert (planilha.read_bytes(), chave.read_bytes()) == antes


def test_sem_os_pares_da_parte_a_falha_sem_gravar(tmp_path):
    cfg = _config(tmp_path)

    with pytest.raises(FileNotFoundError):
        construcao.gerar_auditoria_parte_a_pxp(tmp_path, cfg)

    assert not (tmp_path / construcao.ARQUIVO_PLANILHA_AUDITORIA_PARTE_A_PXP).exists()
    assert not (tmp_path / construcao.ARQUIVO_CHAVE_AUDITORIA_PARTE_A_PXP).exists()


# ── CLI ──────────────────────────────────────────────────────────────────────


def test_flag_auditoria_parte_a_existe_e_e_exclusiva():
    assert construcao._argumentos(["--auditoria-parte-a"]).auditoria_parte_a is True
    assert construcao._argumentos([]).auditoria_parte_a is False
    with pytest.raises(SystemExit):
        construcao._argumentos(["--auditoria-parte-a", "--reteste"])
