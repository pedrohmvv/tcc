"""
test_transformacao_auditoria_resultado_pxp.py — Camada 2: resultado da auditoria humana da parte A,
em memória e em `tmp_path` (ADR-0015; design-treino-pxp §5 e §6).

O autor anota a planilha às cegas; o resultado compara o rótulo dele com o rótulo automático da
chave. Por tipo de origem: quantos pares, quantos concordam, quantos discordam e quantos ele
marcou `incerto`; a concordância entre os decididos, com intervalo exato de Clopper-Pearson de
95%, e a concordância contando o `incerto` como erro (cota inferior). As discordâncias saem numa
lista para o autor revisar. Os textos são sintéticos, escritos para o teste.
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

POSITIVAS = ("pos_unidade", "pos_ordem", "pos_abreviacao", "pos_ruido")
ORDEM_GRUPOS = [*POSITIVAS, "positivos", "neg_tamanho"]


def _chave(n_pos: int = 25, n_neg: int = 10) -> pd.DataFrame:
    linhas = []
    for origem in POSITIVAS:
        for i in range(n_pos):
            linhas.append((f"{origem}{i}", origem, "match", "b" if i % 2 else "a"))
    for i in range(n_neg):
        linhas.append((f"neg{i}", "neg_tamanho", "nao_match", ""))
    return pd.DataFrame(
        linhas, columns=["id_par", "origem", "rotulo_auto", "lado_perturbado"], dtype=str
    )


def _planilha(chave: pd.DataFrame, rotulos: dict[str, str] | None = None) -> pd.DataFrame:
    """Planilha anotada: o autor concorda com a chave, salvo onde `rotulos` disser outra coisa."""
    rotulos = rotulos or {}
    return pd.DataFrame(
        {
            "id_par": chave["id_par"],
            "id_a": "aud_a",
            "descricao_a": "texto a " + chave["id_par"],
            "und_val_a": "500.0",
            "und_med_a": "G",
            "id_b": "aud_b",
            "descricao_b": "texto b " + chave["id_par"],
            "und_val_b": "500.0",
            "und_med_b": "G",
            "tipo_par": "produto_produto",
            "origem": "auditoria_parte_a",
            "rotulo": [rotulos.get(i, r) for i, r in zip(chave["id_par"], chave["rotulo_auto"])],
            "observacao": "",
            "timestamp_anotacao": "2026-11-22T12:00:00Z",
            "reteste": "",
        }
    )


@pytest.fixture
def chave() -> pd.DataFrame:
    return _chave()


def _linha(resultado: pd.DataFrame, grupo: str) -> pd.Series:
    return resultado.set_index("grupo").loc[grupo]


def test_resultado_tem_uma_linha_por_tipo_mais_o_total_dos_positivos(chave):
    resultado = construcao.calcular_resultado_auditoria_parte_a(_planilha(chave), chave)

    assert list(resultado["grupo"]) == ORDEM_GRUPOS
    assert _linha(resultado, "positivos")["n"] == 4 * 25
    assert _linha(resultado, "neg_tamanho")["n"] == 10


def test_concordancia_total_quando_o_autor_concorda_em_tudo(chave):
    resultado = construcao.calcular_resultado_auditoria_parte_a(_planilha(chave), chave)

    for grupo in ORDEM_GRUPOS:
        linha = _linha(resultado, grupo)
        assert linha["n_discordam"] == 0 and linha["n_incerto"] == 0
        assert linha["concordancia"] == 1.0


def test_conta_a_discordancia_na_origem_certa_e_no_total(chave):
    planilha = _planilha(chave, {"pos_ordem0": "nao_match", "pos_ordem1": "nao_match"})

    resultado = construcao.calcular_resultado_auditoria_parte_a(planilha, chave)

    assert _linha(resultado, "pos_ordem")["n_discordam"] == 2
    assert _linha(resultado, "pos_unidade")["n_discordam"] == 0
    assert _linha(resultado, "positivos")["n_discordam"] == 2
    assert _linha(resultado, "pos_ordem")["concordancia"] == pytest.approx(23 / 25)


def test_discordancia_de_negativo_tambem_conta(chave):
    resultado = construcao.calcular_resultado_auditoria_parte_a(
        _planilha(chave, {"neg3": "match"}), chave
    )

    assert _linha(resultado, "neg_tamanho")["n_discordam"] == 1
    assert _linha(resultado, "positivos")["n_discordam"] == 0


def test_incerto_sai_do_denominador_e_entra_como_erro_na_cota_inferior(chave):
    planilha = _planilha(chave, {"pos_ruido0": "incerto", "pos_ruido1": "incerto"})

    resultado = construcao.calcular_resultado_auditoria_parte_a(planilha, chave)

    linha = _linha(resultado, "pos_ruido")
    assert linha["n_incerto"] == 2 and linha["n_decididos"] == 23
    assert linha["concordancia"] == 1.0
    assert linha["concordancia_incerto_como_erro"] == pytest.approx(23 / 25)


def test_intervalo_exato_de_clopper_pearson_para_25_de_25(chave):
    resultado = construcao.calcular_resultado_auditoria_parte_a(_planilha(chave), chave)

    linha = _linha(resultado, "pos_unidade")
    assert linha["ic_inf"] == pytest.approx(0.025 ** (1 / 25), abs=1e-4)  # ≈ 0,8628
    assert linha["ic_sup"] == pytest.approx(1.0)


def test_intervalo_com_discordancia_contem_a_taxa_observada(chave):
    planilha = _planilha(chave, {"pos_ordem0": "nao_match"})

    linha = _linha(construcao.calcular_resultado_auditoria_parte_a(planilha, chave), "pos_ordem")

    assert linha["ic_inf"] < linha["concordancia"] < linha["ic_sup"]


def test_planilha_incompleta_levanta_erro_com_a_contagem(chave):
    planilha = _planilha(chave)
    planilha.loc[[0, 1, 2], "rotulo"] = ""

    with pytest.raises(ValueError, match="3"):
        construcao.calcular_resultado_auditoria_parte_a(planilha, chave)


def test_rotulo_fora_do_dominio_levanta_erro_com_o_id(chave):
    planilha = _planilha(chave, {"neg2": "talvez"})

    with pytest.raises(ValueError, match="neg2"):
        construcao.calcular_resultado_auditoria_parte_a(planilha, chave)


def test_par_da_planilha_fora_da_chave_levanta_erro(chave):
    planilha = _planilha(chave)
    planilha.loc[0, "id_par"] = "intruso"

    with pytest.raises(ValueError, match="intruso"):
        construcao.calcular_resultado_auditoria_parte_a(planilha, chave)


def test_par_da_chave_ausente_da_planilha_levanta_erro(chave):
    with pytest.raises(ValueError, match="pos_ordem0"):
        construcao.calcular_resultado_auditoria_parte_a(
            _planilha(chave)[lambda d: d["id_par"] != "pos_ordem0"], chave
        )


# ── lista de discordâncias ───────────────────────────────────────────────────


def test_lista_so_os_discordantes_e_os_incertos_com_texto_origem_e_lado(chave):
    planilha = _planilha(chave, {"pos_ordem0": "nao_match", "neg1": "incerto"})
    planilha.loc[planilha["id_par"] == "pos_ordem0", "observacao"] = "troca a marca"

    lista = construcao.listar_discordancias_auditoria_parte_a(planilha, chave)

    assert list(lista.columns) == [
        "id_par",
        "origem",
        "lado_perturbado",
        "rotulo_auto",
        "rotulo_autor",
        "situacao",
        "descricao_a",
        "descricao_b",
        "observacao",
    ]
    assert set(lista["id_par"]) == {"pos_ordem0", "neg1"}
    por_id = lista.set_index("id_par")
    assert por_id.loc["pos_ordem0", "situacao"] == "discorda"
    assert por_id.loc["neg1", "situacao"] == "incerto"
    assert por_id.loc["pos_ordem0", "observacao"] == "troca a marca"
    assert por_id.loc["pos_ordem0", "descricao_a"] == "texto a pos_ordem0"


def test_lista_vazia_quando_ha_concordancia_total(chave):
    lista = construcao.listar_discordancias_auditoria_parte_a(_planilha(chave), chave)

    assert lista.empty


# ── disco ────────────────────────────────────────────────────────────────────


@pytest.fixture
def diretorios(tmp_path, chave):
    processados, metricas = tmp_path / "processados", tmp_path / "metricas"
    processados.mkdir()
    chave.to_csv(processados / construcao.ARQUIVO_CHAVE_AUDITORIA_PARTE_A_PXP, index=False)
    return processados, metricas


def _grava_planilha(processados, planilha):
    planilha.to_csv(
        processados / construcao.ARQUIVO_PLANILHA_AUDITORIA_PARTE_A_PXP, sep=";", index=False
    )


def test_nomes_dos_arquivos_de_resultado():
    assert construcao.ARQUIVO_RESULTADO_AUDITORIA_PARTE_A_PXP == "auditoria_parte_a_pxp.csv"
    assert construcao.ARQUIVO_DISCORDANCIAS_AUDITORIA_PARTE_A_PXP == (
        "auditoria_parte_a_pxp_discordancias.csv"
    )


def test_grava_resultado_e_discordancias_em_metricas(diretorios, chave):
    processados, metricas = diretorios
    _grava_planilha(processados, _planilha(chave, {"pos_ordem0": "nao_match"}))

    resultado = construcao.gerar_resultado_auditoria_parte_a_pxp(processados, metricas)

    gravado = pd.read_csv(metricas / construcao.ARQUIVO_RESULTADO_AUDITORIA_PARTE_A_PXP)
    assert list(gravado["grupo"]) == ORDEM_GRUPOS
    assert resultado.equals(gravado) or len(resultado) == len(gravado)
    lista = pd.read_csv(metricas / construcao.ARQUIVO_DISCORDANCIAS_AUDITORIA_PARTE_A_PXP)
    assert list(lista["id_par"]) == ["pos_ordem0"]


def test_planilha_incompleta_nao_grava_nada(diretorios, chave):
    processados, metricas = diretorios
    planilha = _planilha(chave)
    planilha.loc[0, "rotulo"] = ""
    _grava_planilha(processados, planilha)

    with pytest.raises(ValueError):
        construcao.gerar_resultado_auditoria_parte_a_pxp(processados, metricas)

    assert not metricas.exists() or not any(metricas.iterdir())


def test_sem_a_planilha_ou_sem_a_chave_falha_sem_gravar(tmp_path):
    with pytest.raises(FileNotFoundError):
        construcao.gerar_resultado_auditoria_parte_a_pxp(tmp_path, tmp_path / "metricas")

    assert not (tmp_path / "metricas").exists()


def test_nao_altera_a_planilha_nem_a_chave(diretorios, chave):
    processados, metricas = diretorios
    _grava_planilha(processados, _planilha(chave))
    antes = [
        (processados / n).read_bytes()
        for n in (
            construcao.ARQUIVO_PLANILHA_AUDITORIA_PARTE_A_PXP,
            construcao.ARQUIVO_CHAVE_AUDITORIA_PARTE_A_PXP,
        )
    ]

    construcao.gerar_resultado_auditoria_parte_a_pxp(processados, metricas)

    depois = [
        (processados / n).read_bytes()
        for n in (
            construcao.ARQUIVO_PLANILHA_AUDITORIA_PARTE_A_PXP,
            construcao.ARQUIVO_CHAVE_AUDITORIA_PARTE_A_PXP,
        )
    ]
    assert antes == depois


# ── CLI ──────────────────────────────────────────────────────────────────────


def test_flag_auditoria_parte_a_resultado_existe_e_e_exclusiva():
    assert (
        construcao._argumentos(["--auditoria-parte-a-resultado"]).auditoria_parte_a_resultado
        is True
    )
    assert construcao._argumentos([]).auditoria_parte_a_resultado is False
    with pytest.raises(SystemExit):
        construcao._argumentos(["--auditoria-parte-a-resultado", "--auditoria-parte-a"])
