"""
test_unitario_analise_exploratoria.py — Camada 1: testes unitários puros (sem I/O de disco).

Ver AGENTS.md, seção 3, camada 1.
"""

import importlib.util
import os

import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


eda = _load("02_analise_exploratoria.py")


class TestExtrairEstado:
    def test_extrai_sigla_de_location_bem_formado(self) -> None:
        assert eda.extrair_estado("PB, João Pessoa, Pedro Gondim") == "PB"

    def test_ignora_espacos_ao_redor_da_sigla(self) -> None:
        assert eda.extrair_estado(" CE , Fortaleza, Centro") == "CE"

    def test_location_sem_virgula_levanta_value_error(self) -> None:
        with pytest.raises(ValueError, match="location"):
            eda.extrair_estado("PB")


class TestTemUnidadeColada:
    def test_detecta_grama_colada_ao_numero(self) -> None:
        assert eda.tem_unidade_colada("Mini Sorvete Kibon Chicabon Caixa 92G") is True

    def test_detecta_mililitro_colado_ao_numero(self) -> None:
        assert eda.tem_unidade_colada("Sidra Celebrate 660ml") is True

    def test_nao_detecta_quando_ha_espaco_entre_numero_e_unidade(self) -> None:
        assert eda.tem_unidade_colada("Sidra Celebrate 660 ml") is False

    def test_nao_detecta_descricao_sem_unidade(self) -> None:
        assert eda.tem_unidade_colada("Bisteca Bovina do Peito Dianteiro") is False


class TestEstaEmCaixaAlta:
    def test_detecta_descricao_totalmente_maiuscula(self) -> None:
        assert eda.esta_em_caixa_alta("MAIONESE HEINZ BACON 215G") is True

    def test_nao_detecta_descricao_com_case_misto(self) -> None:
        assert eda.esta_em_caixa_alta("Leite em Pó Integral Instantâneo Ninho 380g") is False


class TestEstaSemAcentuacao:
    def test_detecta_palavra_que_deveria_ter_acento(self) -> None:
        assert eda.esta_sem_acentuacao("Cafe 3 Coracoes Portinari Cafe 1942 250g") is True

    def test_nao_detecta_quando_ha_acentuacao(self) -> None:
        assert eda.esta_sem_acentuacao("Café em Cápsula Torrado e Moído Intenso") is False


class TestNormalizarParaComparacao:
    def test_remove_acentos_e_normaliza_caixa(self) -> None:
        assert eda.normalizar_para_comparacao("Água Mineral") == "AGUA MINERAL"

    def test_ja_normalizado_permanece_igual(self) -> None:
        assert eda.normalizar_para_comparacao("ARROZ BRANCO") == "ARROZ BRANCO"


class TestEscaparLatex:
    def test_escapa_underscore(self) -> None:
        assert eda.escapar_latex("Leite_Integral") == r"Leite\_Integral"

    def test_escapa_e_comercial_e_percentual(self) -> None:
        assert eda.escapar_latex("A & B 50%") == r"A \& B 50\%"

    def test_texto_sem_caracteres_especiais_permanece_igual(self) -> None:
        assert eda.escapar_latex("Arroz Branco") == "Arroz Branco"


class TestTokenizar:
    def test_mantem_numero_decimal_com_virgula_como_token_unico(self) -> None:
        assert eda.tokenizar("Suco de Uva 1,35L", normalizar=False) == [
            "Suco",
            "de",
            "Uva",
            "1,35",
            "L",
        ]

    def test_mantem_numero_decimal_com_ponto_como_token_unico(self) -> None:
        assert eda.tokenizar("Oleo 0.9L", normalizar=False) == ["Oleo", "0.9", "L"]

    def test_normalizar_remove_acentos_e_uppercase_antes_de_tokenizar(self) -> None:
        assert eda.tokenizar("Água Mineral", normalizar=True) == ["AGUA", "MINERAL"]

    def test_normalizar_false_preserva_acentos_e_caixa_originais(self) -> None:
        assert eda.tokenizar("Água Mineral", normalizar=False) == ["Água", "Mineral"]


class TestTemAbreviatura:
    def test_detecta_barra_de_abreviacao(self) -> None:
        assert eda.tem_abreviatura("Canjica C/ Pacoca 200g") is True

    def test_detecta_ponto_de_truncamento(self) -> None:
        assert eda.tem_abreviatura("Alho 200g (aprox. 3und.)") is True

    def test_nao_detecta_descricao_sem_abreviatura(self) -> None:
        assert eda.tem_abreviatura("Coco Ralado Menina 100g") is False


class TestMedirUnidadeEstruturada:
    def test_conta_ausentes_e_recuperaveis_pelo_texto(self) -> None:
        import pandas as pd

        df = pd.DataFrame(
            {
                "und_med": ["g", None, None, None, "ml"],
                "description": ["ARROZ 5KG", "LEITE 1 L", "OVO C 15", "BIFE", "SUCO 200ML"],
            }
        )
        r = eda.medir_unidade_estruturada(df)
        assert r["n_registros"] == 5
        assert r["n_sem_und_med"] == 3
        assert r["fracao_sem_und_med"] == pytest.approx(3 / 5)
        assert r["n_sem_und_med_com_unidade_no_texto"] == 1  # "LEITE 1 L", com espaço
        assert r["fracao_unidade_no_texto_entre_ausentes"] == pytest.approx(1 / 3)

    def test_sem_ausentes_nao_divide_por_zero(self) -> None:
        import pandas as pd

        df = pd.DataFrame({"und_med": ["g"], "description": ["ARROZ 5KG"]})
        assert eda.medir_unidade_estruturada(df)["fracao_unidade_no_texto_entre_ausentes"] == 0.0
