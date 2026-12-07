"""test_auditoria_tcc.py: auditoria determinística do texto do TCC (scripts/auditoria_tcc.py)."""

import importlib.util
from pathlib import Path

import pytest

_RAIZ = Path(__file__).resolve().parent.parent


def _carregar():
    caminho = _RAIZ / "scripts" / "auditoria_tcc.py"
    spec = importlib.util.spec_from_file_location("auditoria_tcc", caminho)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


aud = _carregar()

BIB_OK = """
@article{silva2020,
  author = {Silva, Ana and Souza, Bruno},
  title = {Um título},
  journal = {Revista X},
  year = {2020},
  pages = {1--10},
  doi = {10.1/abc},
}
@inproceedings{lima2021,
  author = {Lima, Carla},
  title = {Outro título},
  booktitle = {Anais},
  year = {2021},
  pages = {5--9},
  doi = {10.1/def},
}
"""


def _montar(tmp_path: Path, tex: str, bib: str = BIB_OK) -> tuple[Path, Path]:
    (tmp_path / "main.tex").write_text(tex, encoding="utf-8")
    (tmp_path / "referencias.bib").write_text(bib, encoding="utf-8")
    return tmp_path / "main.tex", tmp_path / "referencias.bib"


def _codigos(tmp_path: Path, tex: str, bib: str = BIB_OK) -> list[str]:
    tex_p, bib_p = _montar(tmp_path, tex, bib)
    return [a.codigo for a in aud.auditar(tex_p, bib_p)]


def test_limpar_comentario_preserva_porcentagem_escapada():
    assert aud.limpar_comentario(r"92\% dos tokens % comentário") == r"92\% dos tokens "


def test_parse_bib_le_tipo_chave_campos_e_linha():
    entradas = aud.parse_bib(BIB_OK)
    assert [e.chave for e in entradas] == ["silva2020", "lima2021"]
    assert entradas[0].tipo == "article"
    assert entradas[0].campos["journal"] == "Revista X"
    assert entradas[0].linha == 2


def test_parse_bib_aceita_chaves_aninhadas_e_aspas():
    texto = '@misc{k, title = {A {B} C}, year = "2024", author = {Z, Y}}'
    campos = aud.parse_bib(texto)[0].campos
    assert campos["title"] == "A {B} C"
    assert campos["year"] == "2024"


def test_citacao_orfa_e_referencia_nao_citada(tmp_path):
    codigos = _codigos(tmp_path, r"Texto \cite{silva2020} e \citeonline{inexistente}.")
    assert "citacao-orfa" in codigos
    assert "referencia-nao-citada" in codigos  # lima2021 nunca citada


def test_cite_com_varias_chaves_e_argumento_opcional(tmp_path):
    codigos = _codigos(tmp_path, r"Texto \cite[p.~3]{silva2020, lima2021}.")
    assert "citacao-orfa" not in codigos
    assert "referencia-nao-citada" not in codigos


def test_nocite_estrela_dispensa_referencia_nao_citada(tmp_path):
    codigos = _codigos(tmp_path, r"\nocite{*} Texto.")
    assert "referencia-nao-citada" not in codigos


def test_bib_chave_duplicada_e_campo_ausente(tmp_path):
    bib = BIB_OK + "\n@article{silva2020, author={A, B}, title={Z}, year={2020}}\n"
    codigos = _codigos(tmp_path, r"\cite{silva2020,lima2021}", bib)
    assert "bib-chave-duplicada" in codigos
    assert "bib-campo-ausente" in codigos  # sem journal


def test_bib_marcador_pendente_e_url_sem_acesso(tmp_path):
    bib = "@misc{m, author={A, B}, title={T VERIFICAR}, year={2024}, url={https://exemplo.org}}"
    codigos = _codigos(tmp_path, r"\cite{m}", bib)
    assert "bib-marcador" in codigos
    assert "bib-sem-acesso" in codigos


def test_concentracao_de_primeiro_autor(tmp_path):
    bib = "".join(
        f"@misc{{p{i}, author={{Peeters, R.}}, title={{T{i}}}, year={{202{i}}}}}\n"
        for i in range(4)
    )
    tex = r"\cite{p0,p1,p2,p3}"
    tex_p, bib_p = _montar(tmp_path, tex, bib)
    codigos = [a.codigo for a in aud.auditar(tex_p, bib_p, max_por_autor=4)]
    assert "bib-concentracao-autor" in codigos


def test_ref_sem_label_label_duplicado_e_float_nunca_citado(tmp_path):
    tex = (
        r"Veja a Tabela~\ref{tab:fantasma}."
        "\n"
        r"\begin{table}\caption{A}\label{tab:a}\begin{tabular}{c}1\end{tabular}"
        "\n"
        r"Fonte: autor.\end{table}"
        "\n"
        r"\label{tab:a}"
        "\n"
    )
    codigos = _codigos(tmp_path, tex)
    assert "ref-sem-label" in codigos
    assert "label-duplicado" in codigos
    assert "float-nunca-citado" in codigos


def test_float_sem_legenda_sem_fonte_e_legenda_abaixo(tmp_path):
    tex = (
        "\\begin{figure}\n\\includegraphics{x}\n\\end{figure}\n"
        "\\begin{table}\n\\begin{tabular}{c}1\\end{tabular}\n\\caption{T}\\label{tab:t}\n"
        "\\end{table}\n"
    )
    codigos = _codigos(tmp_path, tex)
    assert "float-sem-legenda" in codigos
    assert "float-sem-fonte" in codigos
    assert "legenda-abaixo" in codigos
    assert "figura-ausente" in codigos


def test_float_citado_depois_de_aparecer(tmp_path):
    tex = (
        "\\begin{table}\n\\caption{T}\\label{tab:t}\n\\begin{tabular}{c}1\\end{tabular}\n"
        "Fonte: autor.\n\\end{table}\n"
        "Depois vem a Tabela~\\ref{tab:t}.\n"
    )
    assert "float-citado-depois" in _codigos(tmp_path, tex)


def test_input_expandido_e_input_ausente(tmp_path):
    (tmp_path / "tabelas").mkdir()
    (tmp_path / "tabelas" / "t.tex").write_text(
        "% Gerado automaticamente por scripts/06_x.py\n\\begin{tabular}{c}\n1 & 2\n"
        "\\end{tabular}\nFonte: script 06.\n",
        encoding="utf-8",
    )
    tex = (
        "\\begin{table}\n\\caption{T}\\label{tab:t}\n\\input{tabelas/t}\n\\end{table}\n"
        "Veja a Tabela~\\ref{tab:t}.\n\\input{tabelas/nao_existe}\n"
    )
    tex_p, bib_p = _montar(tmp_path, tex)
    achados = aud.auditar(tex_p, bib_p)
    codigos = [a.codigo for a in achados]
    assert "input-ausente" in codigos
    assert "float-sem-fonte" not in codigos  # a Fonte está no arquivo incluído
    assert "tabela-manual-com-numeros" not in codigos  # arquivo com cabeçalho de geração


def test_tabela_manual_com_numeros_vira_info(tmp_path):
    tex = (
        "\\begin{table}\n\\caption{T}\\label{tab:t}\n\\begin{tabular}{cc}\n1 & 2\\\\\n"
        "\\end{tabular}\nFonte: autor.\n\\end{table}\nTabela~\\ref{tab:t}.\n"
    )
    assert "tabela-manual-com-numeros" in _codigos(tmp_path, tex)


def test_marcadores_no_texto_e_em_comentario(tmp_path):
    tex = "Texto [a definir: n do teste].\n% [VERIFICAR] checar\n% Dica ao autor: x\n"
    codigos = _codigos(tmp_path, tex)
    assert "marcador-no-texto" in codigos
    assert "marcador-em-comentario" in codigos
    assert "dica-comentada" in codigos


def _marcadores_no_texto(tmp_path, tex):
    return [c for c in _codigos(tmp_path, tex) if c == "marcador-no-texto"]


@pytest.mark.parametrize(
    "trecho",
    [
        "[a confirmar: forma de citação da TAIL]",
        "[a levantar com o orientador, antes da defesa: patente]",
        "[A CONFIRMAR: fonte e data dos preços]",
        "[a definir: n do teste]",
    ],
)
def test_marcadores_a_confirmar_e_a_levantar_sao_erro_no_texto(tmp_path, trecho):
    assert _marcadores_no_texto(tmp_path, f"Texto {trecho}.\n")


@pytest.mark.parametrize(
    "trecho",
    [
        "O intervalo $[a, b]$ é fechado.",
        "A lista [a] e o item [b].",
        "Já a confirmar-se o resultado, nada muda.",
        "Foi confirmado [em 2026-12-07] pelo autor.",
    ],
)
def test_marcadores_nao_pegam_texto_comum(tmp_path, trecho):
    assert not _marcadores_no_texto(tmp_path, f"{trecho}\n")


def test_marcador_a_confirmar_em_comentario_vira_aviso(tmp_path):
    codigos = _codigos(tmp_path, "% [a confirmar: x]\n")
    assert "marcador-em-comentario" in codigos


def test_resumo_tamanho_palavras_chave_e_citacao(tmp_path):
    tex = (
        "\\begin{resumo}\nCurto \\cite{silva2020}.\n\\textbf{Palavras-chave:} A. B.\n"
        "\\end{resumo}\n"
    )
    codigos = _codigos(tmp_path, tex)
    assert "resumo-tamanho" in codigos
    assert "resumo-com-citacao" in codigos
    assert "resumo-palavras-chave" in codigos


def test_resumo_valido_nao_gera_achado(tmp_path):
    corpo = " ".join(["palavra"] * 180)
    tex = (
        f"\\begin{{resumo}}\n{corpo}.\n\\textbf{{Palavras-chave:}} Um. Dois. Três.\n"
        "\\end{resumo}\n"
    )
    codigos = _codigos(tmp_path, tex)
    assert not [c for c in codigos if c.startswith("resumo")]


def test_preambulo_de_proposta(tmp_path):
    tex = "\\preambulo{Proposta de Trabalho de Conclusão de Curso apresentada...}\n"
    assert "preambulo-de-proposta" in _codigos(tmp_path, tex)


@pytest.mark.parametrize(
    ("frase", "codigo"),
    [
        ("Isso, a nível de dados, importa.", "a-nivel-de"),
        ("Houve ganho enquanto que o custo caiu.", "enquanto-que"),
        ("Fez-se isso afim de testar.", "afim-de"),
        ("A escolha implica em risco.", "implica-em"),
        ("A performance do modelo.", "anglicismo"),
    ],
)
def test_heuristicas_de_linguagem(tmp_path, frase, codigo):
    assert codigo in _codigos(tmp_path, frase + "\n")


def test_primeira_pessoa_voz_de_proposta_e_ponto_decimal(tmp_path):
    tex = (
        "\\section{Metodologia}\n"
        "Nós treinamos o modelo e o F1 foi 0.85 no teste.\n"
        "Este trabalho propõe avaliar o modelo, que será treinado.\n"
    )
    codigos = _codigos(tmp_path, tex)
    assert "primeira-pessoa" in codigos
    assert "voz-de-proposta" in codigos
    assert "ponto-decimal" in codigos


def test_separador_de_milhar_e_versao_de_modelo_nao_sao_ponto_decimal(tmp_path):
    tex = "Foram 1.139 pares no Qwen3.5-2B e no LLaMA 3.2 3B, F1 de 0,846 (\\num{0.846}).\n"
    assert "ponto-decimal" not in _codigos(tmp_path, tex)


def test_texto_limpo_nao_tem_erro_e_main_retorna_zero(tmp_path, capsys):
    tex = r"Conforme \citeonline{silva2020}, o método funciona \cite{lima2021}." "\n"
    tex_p, bib_p = _montar(tmp_path, tex)
    assert aud.main(["--tex", str(tex_p), "--bib", str(bib_p)]) == 0
    assert "=== ERRO (0) ===" in capsys.readouterr().out


def test_main_retorna_um_com_erro_e_estrito_reprova_aviso(tmp_path):
    tex_p, bib_p = _montar(tmp_path, r"\cite{inexistente}" "\n")
    assert aud.main(["--tex", str(tex_p), "--bib", str(bib_p)]) == 1

    tex_p, bib_p = _montar(tmp_path, r"\cite{silva2020}" "\n")  # lima2021 não citada (AVISO)
    assert aud.main(["--tex", str(tex_p), "--bib", str(bib_p)]) == 0
    assert aud.main(["--tex", str(tex_p), "--bib", str(bib_p), "--estrito"]) == 1
