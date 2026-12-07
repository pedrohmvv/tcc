"""auditoria_tcc.py: auditoria determinística do texto do TCC (LaTeX + BibTeX).

Não faz parte do pipeline 01–06 e não altera nenhum arquivo: lê `main.tex` (seguindo
`\\input`/`\\include`) e `referencias.bib` e imprime um relatório de achados.

Cobre o que é mecânico e não deve depender de julgamento de modelo:

- citação ↔ referência (órfãs, não citadas, chaves duplicadas, campos obrigatórios);
- `\\ref` sem `\\label`, labels duplicados, tabelas/figuras nunca citadas ou citadas depois;
- legenda e "Fonte:" em tabelas e figuras, legenda abaixo do float, tabela digitada à mão;
- arquivos de `\\input`/`\\includegraphics` inexistentes;
- marcadores pendentes (`[VERIFICAR]`, `[a definir]`, `TODO`) e blocos de dica do template;
- resumo (palavras, palavras-chave, citação proibida) e preâmbulo ainda de "proposta";
- heurísticas de linguagem (a nível de, enquanto que, 1ª pessoa, ponto decimal, voz de proposta).

Severidades: ERRO (quebra a entrega), AVISO (provável problema), INFO (conferir à mão).
Código de saída 1 se houver ERRO (ou AVISO com `--estrito`).

Uso:
    uv run python scripts/auditoria_tcc.py
    uv run python scripts/auditoria_tcc.py --estrito
    make auditar-tcc
"""

import argparse
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ERRO = "ERRO"
AVISO = "AVISO"
INFO = "INFO"
_ORDEM = {ERRO: 0, AVISO: 1, INFO: 2}

RAIZ = Path(__file__).resolve().parent.parent
TEX_PADRAO = RAIZ / "latex" / "tcc_artigo" / "main.tex"
BIB_PADRAO = RAIZ / "latex" / "tcc_artigo" / "referencias.bib"

# Limites do resumo segundo a skill abnt-latex (artigo): 150–250 palavras, 3–5 palavras-chave.
RESUMO_MIN, RESUMO_MAX = 150, 250
CHAVES_MIN, CHAVES_MAX = 3, 5


@dataclass(frozen=True)
class Achado:
    severidade: str
    codigo: str
    local: str
    mensagem: str


@dataclass(frozen=True)
class Linha:
    arquivo: str
    numero: int
    bruta: str
    limpa: str
    secao: str
    ingles: bool = False

    @property
    def local(self) -> str:
        return f"{self.arquivo}:{self.numero}"


@dataclass(frozen=True)
class Entrada:
    tipo: str
    chave: str
    linha: int
    campos: dict[str, str]


# ---------------------------------------------------------------------------
# Leitura do LaTeX
# ---------------------------------------------------------------------------

_RE_COMENTARIO = re.compile(r"(?<!\\)%.*$")
_RE_INPUT = re.compile(r"\\(?:input|include)\{([^}]+)\}")
_RE_SECAO = re.compile(r"\\(?:section|subsection|subsubsection)\*?\{([^}]*)\}")


def limpar_comentario(texto: str) -> str:
    """Remove o comentário LaTeX (`%` não escapado até o fim da linha)."""
    return _RE_COMENTARIO.sub("", texto)


def carregar_tex(principal: Path, achados: list[Achado]) -> list[Linha]:
    """Lê o `.tex` principal e expande `\\input`/`\\include` numa lista plana de linhas."""
    raiz = principal.resolve().parent
    linhas: list[Linha] = []
    secao = ""
    ingles = False

    def ler(caminho: Path, profundidade: int) -> None:
        nonlocal secao, ingles
        try:
            nome = str(caminho.resolve().relative_to(raiz))
        except ValueError:
            nome = caminho.name
        texto = caminho.read_text(encoding="utf-8")
        for numero, bruta in enumerate(texto.splitlines(), start=1):
            limpa = limpar_comentario(bruta)
            achou = _RE_SECAO.search(limpa)
            if achou:
                secao = achou.group(1)
            if re.search(r"\\begin\{otherlanguage\*?\}\{english\}", limpa):
                ingles = True
            linhas.append(Linha(nome, numero, bruta, limpa, secao, ingles))
            if re.search(r"\\end\{otherlanguage\*?\}", limpa):
                ingles = False
            for alvo in _RE_INPUT.findall(limpa):
                destino = raiz / alvo
                if destino.suffix != ".tex":
                    destino = destino.with_suffix(destino.suffix + ".tex")
                if destino.is_file():
                    if profundidade < 8:
                        ler(destino, profundidade + 1)
                else:
                    achados.append(
                        Achado(
                            ERRO,
                            "input-ausente",
                            f"{nome}:{numero}",
                            f"arquivo inexistente: {alvo}",
                        )
                    )

    ler(principal, 0)
    return linhas


# ---------------------------------------------------------------------------
# Leitura do BibTeX
# ---------------------------------------------------------------------------

_RE_ENTRADA = re.compile(r"^\s*@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
_RE_CAMPO = re.compile(r"(\w[\w-]*)\s*=\s*")
_TIPOS_IGNORADOS = {"comment", "string", "preamble"}


def _fechar_chave(texto: str, abre: int) -> int:
    """Índice do `}` que fecha o `{` em `abre` (ou o fim do texto, se desbalanceado)."""
    nivel = 0
    for i in range(abre, len(texto)):
        if texto[i] == "{":
            nivel += 1
        elif texto[i] == "}":
            nivel -= 1
            if nivel == 0:
                return i
    return len(texto)


def _parse_campos(corpo: str) -> dict[str, str]:
    campos: dict[str, str] = {}
    pos = 0
    while True:
        achou = _RE_CAMPO.search(corpo, pos)
        if not achou:
            break
        nome = achou.group(1).lower()
        i = achou.end()
        if i >= len(corpo):
            break
        if corpo[i] == "{":
            fim = _fechar_chave(corpo, i)
            valor = corpo[i + 1 : fim]
            pos = fim + 1
        elif corpo[i] == '"':
            fim = i + 1
            while fim < len(corpo) and not (corpo[fim] == '"' and corpo[fim - 1] != "\\"):
                fim += 1
            valor = corpo[i + 1 : fim]
            pos = fim + 1
        else:
            fim = corpo.find(",", i)
            fim = len(corpo) if fim == -1 else fim
            valor = corpo[i:fim].strip()
            pos = fim + 1
        campos[nome] = valor.strip()
    return campos


def parse_bib(texto: str) -> list[Entrada]:
    entradas: list[Entrada] = []
    for achou in _RE_ENTRADA.finditer(texto):
        tipo = achou.group(1).lower()
        if tipo in _TIPOS_IGNORADOS:
            continue
        abre = texto.index("{", achou.start())
        fim = _fechar_chave(texto, abre)
        corpo = texto[achou.end() : fim]
        linha = texto.count("\n", 0, texto.index("@", achou.start())) + 1
        entradas.append(Entrada(tipo, achou.group(2), linha, _parse_campos(corpo)))
    return entradas


# Campos obrigatórios por tipo (qualquer um dos separados por "|" basta).
_OBRIGATORIOS: dict[str, tuple[str, ...]] = {
    "article": ("author", "title", "journal|journaltitle", "year"),
    "inproceedings": ("author", "title", "booktitle", "year"),
    "conference": ("author", "title", "booktitle", "year"),
    "book": ("author|editor", "title", "publisher", "year"),
    "incollection": ("author", "title", "booktitle", "publisher", "year"),
    "inbook": ("author|editor", "title", "publisher", "year"),
    "phdthesis": ("author", "title", "school", "year"),
    "mastersthesis": ("author", "title", "school", "year"),
    "techreport": ("author", "title", "institution", "year"),
    "misc": ("author|organization|howpublished", "title", "year"),
    "online": ("author|organization", "title", "year"),
    "unpublished": ("author", "title", "year"),
}
_FUNDAMENTAIS = {"author", "title", "year"}
_RE_MARCADOR_BIB = re.compile(r"VERIFICAR|TODO|XXX|PENDENTE|\?\?\?", re.IGNORECASE)


def _normalizar(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def _sobrenome_primeiro_autor(autor: str) -> str:
    primeiro = re.split(r"\s+and\s+", autor, maxsplit=1)[0].replace("{", "").replace("}", "")
    if "," in primeiro:
        return _normalizar(primeiro.split(",", 1)[0])
    partes = primeiro.split()
    return _normalizar(partes[-1]) if partes else ""


def auditar_bib(entradas: list[Entrada], citadas: set[str], max_por_autor: int) -> list[Achado]:
    achados: list[Achado] = []
    vistas: dict[str, Entrada] = {}
    dois: dict[str, str] = {}
    titulos: dict[str, str] = {}
    sem_doi: list[str] = []

    for e in entradas:
        local = f"referencias.bib:{e.linha}"
        if e.chave in vistas:
            msg = f"chave duplicada «{e.chave}» (primeira na linha {vistas[e.chave].linha})"
            achados.append(Achado(ERRO, "bib-chave-duplicada", local, msg))
        vistas.setdefault(e.chave, e)

        for exigido in _OBRIGATORIOS.get(e.tipo, ()):
            opcoes = exigido.split("|")
            if not any(e.campos.get(o) for o in opcoes):
                grave = ERRO if set(opcoes) & _FUNDAMENTAIS else AVISO
                msg = f"«{e.chave}» (@{e.tipo}) sem o campo {exigido.replace('|', ' ou ')}"
                achados.append(Achado(grave, "bib-campo-ausente", local, msg))

        ano = e.campos.get("year", "")
        if ano and not re.fullmatch(r"\d{4}[a-z]?", ano):
            achados.append(Achado(AVISO, "bib-ano-invalido", local, f"«{e.chave}» com ano «{ano}»"))

        sem_eprint = not (e.campos.get("eprint") or e.campos.get("archiveprefix"))
        sem_pagina = not (e.campos.get("pages") or e.campos.get("eid"))
        if e.tipo in {"article", "inproceedings"} and sem_pagina and sem_eprint:
            achados.append(Achado(AVISO, "bib-sem-paginas", local, f"«{e.chave}» sem pages"))

        tem_online = e.campos.get("url") or e.campos.get("doi")
        tem_acesso = (
            e.campos.get("urlaccessdate")
            or e.campos.get("urldate")
            or "acesso" in e.campos.get("note", "").lower()
        )
        if e.campos.get("url") and not tem_acesso:
            msg = f"«{e.chave}» tem url sem data de acesso (urlaccessdate ou note)"
            achados.append(Achado(AVISO, "bib-sem-acesso", local, msg))
        if e.tipo in {"article", "inproceedings"} and not tem_online:
            sem_doi.append(e.chave)

        for nome, valor in e.campos.items():
            if _RE_MARCADOR_BIB.search(valor):
                msg = f"«{e.chave}» tem marcador pendente no campo {nome}: {valor[:60]}"
                achados.append(Achado(ERRO, "bib-marcador", local, msg))

        doi = e.campos.get("doi", "").lower().strip()
        if doi:
            if doi in dois:
                msg = f"DOI repetido em «{e.chave}» e «{dois[doi]}»"
                achados.append(Achado(AVISO, "bib-doi-duplicado", local, msg))
            dois.setdefault(doi, e.chave)
        titulo = _normalizar(e.campos.get("title", ""))
        if titulo:
            if titulo in titulos:
                msg = f"título repetido em «{e.chave}» e «{titulos[titulo]}»"
                achados.append(Achado(AVISO, "bib-titulo-duplicado", local, msg))
            titulos.setdefault(titulo, e.chave)

    if sem_doi:
        msg = f"{len(sem_doi)} referência(s) sem doi nem url (NBR 6023: inclua quando existir): "
        achados.append(Achado(INFO, "bib-sem-doi-url", "referencias.bib", msg + ", ".join(sem_doi)))
    contagem = Counter(
        _sobrenome_primeiro_autor(e.campos.get("author", ""))
        for e in entradas
        if e.chave in citadas and e.campos.get("author")
    )
    for sobrenome, n in contagem.most_common():
        if sobrenome and n >= max_por_autor:
            msg = (
                f"{n} referências citadas com primeiro autor «{sobrenome}»: confira a "
                "diversidade de fontes (o parecer do orientador apontou concentração)"
            )
            achados.append(Achado(INFO, "bib-concentracao-autor", "referencias.bib", msg))
    return achados


# ---------------------------------------------------------------------------
# Citações, labels, floats
# ---------------------------------------------------------------------------

_RE_CITE = re.compile(
    r"\\(?:cite|citeonline|citeauthoronline|citeauthor|citeyear|citeyearpar|nocite|citep|"
    r"citet|textcite|parencite)\*?(?:\[[^\]]*\]){0,2}\{([^}]*)\}"
)
_RE_LABEL = re.compile(r"\\label\{([^}]*)\}")
_RE_REF = re.compile(r"\\(?:ref|autoref|pageref|cref|Cref|eqref|nameref|vref)\*?\{([^}]*)\}")
_RE_FLOAT = re.compile(r"\\begin\{(table|figure|quadro|longtable)\*?\}")
_RE_CONTEUDO_FLOAT = re.compile(
    r"\\begin\{(?:tabular|tabularx|longtable|tikzpicture)|\\includegraphics"
)
_RE_FONTE = re.compile(r"Fonte\s*:|\\fonte\b|\\legend", re.IGNORECASE)
_EXT_FIGURA = (".png", ".pdf", ".jpg", ".jpeg", ".eps")
_RE_INCLUDEGRAPHICS = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")


def extrair_citacoes(linhas: list[Linha]) -> list[tuple[str, str]]:
    achadas: list[tuple[str, str]] = []
    for ln in linhas:
        for grupo in _RE_CITE.findall(ln.limpa):
            for chave in grupo.split(","):
                if chave.strip():
                    achadas.append((chave.strip(), ln.local))
    return achadas


def auditar_citacoes(linhas: list[Linha], entradas: list[Entrada]) -> tuple[list[Achado], set[str]]:
    achados: list[Achado] = []
    citacoes = extrair_citacoes(linhas)
    existentes = {e.chave for e in entradas}
    citadas = {chave for chave, _ in citacoes}
    nocite_todas = "*" in citadas
    citadas.discard("*")

    vistos: set[str] = set()
    for chave, local in citacoes:
        if chave != "*" and chave not in existentes and chave not in vistos:
            msg = f"citação órfã: «{chave}» não existe em referencias.bib"
            achados.append(Achado(ERRO, "citacao-orfa", local, msg))
            vistos.add(chave)
    if not nocite_todas:
        for e in entradas:
            if e.chave not in citadas:
                msg = (
                    f"«{e.chave}» está no .bib mas nunca é citada (sairia da lista, ou falta citar)"
                )
                achados.append(
                    Achado(AVISO, "referencia-nao-citada", f"referencias.bib:{e.linha}", msg)
                )
    return achados, citadas & existentes


def auditar_labels_e_floats(linhas: list[Linha], raiz: Path) -> list[Achado]:
    achados: list[Achado] = []
    gerados = {ln.arquivo for ln in linhas if "Gerado automaticamente" in ln.bruta}
    definidos: dict[str, int] = {}
    primeira_ref: dict[str, int] = {}
    for i, ln in enumerate(linhas):
        for rotulo in _RE_LABEL.findall(ln.limpa):
            if rotulo in definidos:
                achados.append(
                    Achado(ERRO, "label-duplicado", ln.local, f"label «{rotulo}» definido de novo")
                )
            definidos.setdefault(rotulo, i)
        for grupo in _RE_REF.findall(ln.limpa):
            for rotulo in grupo.split(","):
                primeira_ref.setdefault(rotulo.strip(), i)

    for rotulo, i in primeira_ref.items():
        if rotulo not in definidos:
            achados.append(
                Achado(
                    ERRO,
                    "ref-sem-label",
                    linhas[i].local,
                    f"\\ref para label inexistente «{rotulo}»",
                )
            )
    for rotulo, i in definidos.items():
        if rotulo.split(":", 1)[0] in {"tab", "fig", "quad"} and rotulo not in primeira_ref:
            msg = f"«{rotulo}» nunca é citado no texto"
            achados.append(Achado(AVISO, "float-nunca-citado", linhas[i].local, msg))

    i = 0
    while i < len(linhas):
        achou = _RE_FLOAT.search(linhas[i].limpa)
        if not achou:
            i += 1
            continue
        ambiente = achou.group(1)
        fim = i
        while fim < len(linhas) and f"\\end{{{ambiente}" not in linhas[fim].limpa:
            fim += 1
        segmento = linhas[i : fim + 1]
        achados.extend(_auditar_float(segmento, ambiente, i, definidos, primeira_ref, gerados))
        i = fim + 1

    pastas = [Path(".")]
    for ln in linhas:
        for grupo in re.findall(r"\\graphicspath\{((?:\{[^}]*\})+)\}", ln.limpa):
            pastas += [Path(p) for p in re.findall(r"\{([^}]*)\}", grupo)]
    for ln in linhas:
        for alvo in _RE_INCLUDEGRAPHICS.findall(ln.limpa):
            candidatos = [raiz / pasta / alvo for pasta in pastas]
            existe = any(
                c.is_file() or any(c.with_suffix(e).is_file() for e in _EXT_FIGURA)
                for c in candidatos
            )
            if not existe:
                achados.append(
                    Achado(ERRO, "figura-ausente", ln.local, f"includegraphics inexistente: {alvo}")
                )
    return achados


def _auditar_float(
    segmento: list[Linha],
    ambiente: str,
    inicio: int,
    definidos: dict[str, int],
    primeira_ref: dict[str, int],
    gerados: set[str],
) -> list[Achado]:
    achados: list[Achado] = []
    local = segmento[0].local
    texto = [ln.limpa for ln in segmento]

    idx_legenda = next((k for k, t in enumerate(texto) if "\\caption" in t), None)
    idx_conteudo = next((k for k, t in enumerate(texto) if _RE_CONTEUDO_FLOAT.search(t)), None)
    if idx_legenda is None:
        achados.append(Achado(ERRO, "float-sem-legenda", local, f"{ambiente} sem \\caption"))
    elif ambiente != "longtable" and idx_conteudo is not None and idx_legenda > idx_conteudo:
        msg = f"{ambiente} com legenda abaixo do conteúdo (ABNT: título acima)"
        achados.append(Achado(AVISO, "legenda-abaixo", local, msg))

    if not any(_RE_FONTE.search(t) for t in texto):
        achados.append(Achado(AVISO, "float-sem-fonte", local, f"{ambiente} sem «Fonte:»"))

    rotulos = [r for t in texto for r in _RE_LABEL.findall(t)]
    if not rotulos:
        achados.append(Achado(AVISO, "float-sem-label", local, f"{ambiente} sem \\label"))
    for rotulo in rotulos:
        if rotulo in primeira_ref and primeira_ref[rotulo] > inicio:
            msg = f"«{rotulo}» só é citado depois de aparecer (cite antes)"
            achados.append(Achado(AVISO, "float-citado-depois", local, msg))

    manual = not any(ln.arquivo in gerados for ln in segmento)
    tem_tabular = any("\\begin{tabular" in t or "\\begin{longtable" in t for t in texto)
    tem_numero = any(re.search(r"\d", t) for t in texto if "&" in t)
    if ambiente != "figure" and manual and tem_tabular and tem_numero:
        msg = "tabela com números sem cabeçalho «Gerado automaticamente» (AGENTS.md §4)"
        achados.append(Achado(INFO, "tabela-manual-com-numeros", local, msg))
    return achados


# ---------------------------------------------------------------------------
# Marcadores, resumo, preâmbulo
# ---------------------------------------------------------------------------

_RE_MARCADOR = re.compile(
    r"\[(?:VERIFICAR|DECIS[ÃA]O PENDENTE|HIP[ÓO]TESE|PENDENTE"
    r"|a (?:definir|confirmar|levantar))[^\]]*\]"
    r"|(?-i:\bTODO\b|\bFIXME\b)|\\todo\b",
    re.IGNORECASE,
)


def auditar_marcadores(linhas: list[Linha]) -> list[Achado]:
    achados: list[Achado] = []
    dicas = [ln for ln in linhas if "Dica ao autor" in ln.bruta]
    for ln in linhas:
        if _RE_MARCADOR.search(ln.limpa):
            trecho = _RE_MARCADOR.search(ln.limpa)
            msg = f"marcador pendente visível no texto: {trecho.group(0) if trecho else ''}"
            achados.append(Achado(ERRO, "marcador-no-texto", ln.local, msg))
        elif _RE_MARCADOR.search(ln.bruta):
            msg = "marcador pendente em comentário (remover antes da entrega)"
            achados.append(Achado(AVISO, "marcador-em-comentario", ln.local, msg))
        if "\\begin{dica}" in ln.limpa:
            achados.append(
                Achado(ERRO, "dica-ativa", ln.local, "ambiente «dica» do template ativo")
            )
    if dicas:
        locais = ", ".join(str(ln.numero) for ln in dicas[:8])
        msg = f"{len(dicas)} bloco(s) «Dica ao autor» do template ainda no fonte (linhas {locais})"
        achados.append(Achado(INFO, "dica-comentada", dicas[0].arquivo, msg))
    return achados


def _contar_palavras(trecho: str) -> int:
    sem_comandos = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", trecho)
    sem_comandos = re.sub(r"[{}$~\\]", " ", sem_comandos)
    return len([t for t in sem_comandos.split() if re.search(r"\w", t)])


def auditar_resumo(linhas: list[Linha]) -> list[Achado]:
    achados: list[Achado] = []
    texto = "\n".join(ln.limpa for ln in linhas)
    for achou in re.finditer(
        r"\\begin\{resumo\}(\[[^\]]*\])?(.*?)\\end\{resumo\}", texto, re.DOTALL
    ):
        corpo = achou.group(2)
        inicio = texto.count("\n", 0, achou.start())
        local = linhas[inicio].local
        rotulo = "abstract" if achou.group(1) else "resumo"
        partes = re.split(r"Palavras-chave:|Keywords:|Palabras-clave:", corpo, maxsplit=1)
        palavras = _contar_palavras(partes[0])
        if not RESUMO_MIN <= palavras <= RESUMO_MAX:
            msg = (
                f"{rotulo} com {palavras} palavras (skill abnt-latex: {RESUMO_MIN}–{RESUMO_MAX}; "
                "o checklist de defesa cita até 500: confirme com o orientador)"
            )
            achados.append(Achado(AVISO, "resumo-tamanho", local, msg))
        if _RE_CITE.search(corpo):
            achados.append(
                Achado(ERRO, "resumo-com-citacao", local, f"{rotulo} não pode ter citação")
            )
        if len(partes) == 2:
            termos = [
                t
                for t in re.split(r"[.;]", re.sub(r"[{}\\]|newline|textbf", " ", partes[1]))
                if t.strip()
            ]
            if not CHAVES_MIN <= len(termos) <= CHAVES_MAX:
                esperado = f"{CHAVES_MIN}–{CHAVES_MAX}"
                msg = f"{rotulo} com {len(termos)} palavras-chave (esperado {esperado})"
                achados.append(Achado(AVISO, "resumo-palavras-chave", local, msg))
        else:
            achados.append(
                Achado(AVISO, "resumo-sem-palavras-chave", local, f"{rotulo} sem palavras-chave")
            )
    return achados


def auditar_preambulo(linhas: list[Linha]) -> list[Achado]:
    return [
        Achado(
            AVISO, "preambulo-de-proposta", ln.local, "preâmbulo/capa ainda diz «Proposta de TCC»"
        )
        for ln in linhas
        if re.search(r"Proposta de Trabalho de Conclus", ln.limpa)
    ]


# ---------------------------------------------------------------------------
# Heurísticas de linguagem (sempre conferir à mão)
# ---------------------------------------------------------------------------

_LINGUAGEM: list[tuple[str, str, str]] = [
    (r"\b(?:a|à) nível de\b", "a-nivel-de", "«a nível de»: use «em nível de» ou «no âmbito de»"),
    (r"\benquanto que\b", "enquanto-que", "«enquanto que»: use «enquanto»"),
    (r"\bafim de\b", "afim-de", "«afim de»: o correto é «a fim de»"),
    (r"\bimplica(?:m)? em\b", "implica-em", "«implicar» é transitivo direto: sem «em»"),
    (r"\bperformance\b", "anglicismo", "«performance»: prefira «desempenho» (ou defina o termo)"),
]
_PRIMEIRA_PESSOA = re.compile(
    r"\b(?:nós|nosso|nossa|nossos|nossas|realizamos|fizemos|observamos|utilizamos|treinamos|"
    r"avaliamos|propomos|construímos|adotamos|eu)\b",
    re.IGNORECASE,
)
_VOZ_DE_PROPOSTA = re.compile(
    r"\b(?:propõe|propõem|propomos|pretende-se|pretende|pretendemos|será|serão|planejad[oa]s?|"
    r"previst[oa]s?|a ser (?:feit|realizad|treinad|avaliad|constru)\w*)\b",
    re.IGNORECASE,
)
_RE_VERSAO_MODELO = re.compile(
    r"\b(?:Llama|LLaMA|Qwen|Gemma|Phi|GPT|DeepSeek|Gemini|Mistral|Python|PyTorch|Apache)[-\s~]*\d+(?:\.\d+)+"
)
_RE_DECIMAL_PONTO = re.compile(r"(?<![\w.,])\d+\.\d+(?![\w.])")
_RE_MILHAR = re.compile(r"\d{1,3}(?:\.\d{3})+")


def prosa(limpa: str) -> str:
    """Texto corrido: sem comandos com argumento técnico, matemática, URLs e comandos soltos."""
    texto = re.sub(
        r"\\(?:cite\w*|ref|autoref|label|input|include|includegraphics|url|href|num|SI|si|qty"
        r"|nocite|pageref)\*?(?:\[[^\]]*\])*\{[^}]*\}(?:\{[^}]*\})?",
        " ",
        limpa,
    )
    texto = re.sub(r"\$[^$]*\$", " ", texto)
    texto = re.sub(_RE_VERSAO_MODELO, " ", texto)
    texto = re.sub(r"\(\s*-?[\d.]+\s*,\s*-?[\d.]+\s*\)", " ", texto)
    texto = re.sub(r"\b\w+=-?\d+(?:\.\d+)?\w*", " ", texto)
    texto = re.sub(r"\b\d+(?:\.\d+)?(?:cm|mm|pt|em|ex)\b", " ", texto)
    return re.sub(r"\\[a-zA-Z]+\*?", " ", texto)


def _agrupar(ocorrencias: dict[str, list[Linha]], codigo: str, mensagem: str) -> list[Achado]:
    achados: list[Achado] = []
    for secao, lista in ocorrencias.items():
        locais = ", ".join(f"{ln.arquivo}:{ln.numero}" for ln in lista[:6])
        extra = "…" if len(lista) > 6 else ""
        msg = f"{len(lista)}× {mensagem} ({locais}{extra})"
        achados.append(Achado(INFO, codigo, f"seção «{secao or 'preâmbulo'}»", msg))
    return achados


def auditar_linguagem(linhas: list[Linha]) -> list[Achado]:
    achados: list[Achado] = []
    primeira: dict[str, list[Linha]] = defaultdict(list)
    proposta: dict[str, list[Linha]] = defaultdict(list)
    decimal: dict[str, list[Linha]] = defaultdict(list)

    for ln in linhas:
        if ln.ingles:
            continue
        texto = prosa(ln.limpa)
        if not texto.strip():
            continue
        for padrao, codigo, msg in _LINGUAGEM:
            if re.search(padrao, texto, re.IGNORECASE):
                achados.append(Achado(AVISO, codigo, ln.local, msg))
        if _PRIMEIRA_PESSOA.search(texto):
            primeira[ln.secao].append(ln)
        if _VOZ_DE_PROPOSTA.search(texto):
            proposta[ln.secao].append(ln)
        if any(not _RE_MILHAR.fullmatch(tok) for tok in _RE_DECIMAL_PONTO.findall(texto)):
            decimal[ln.secao].append(ln)

    achados += _agrupar(
        primeira, "primeira-pessoa", "ocorrência(s) de 1ª pessoa (confirme a convenção do curso)"
    )
    achados += _agrupar(
        proposta,
        "voz-de-proposta",
        "ocorrência(s) de voz de proposta (propõe, será, pretende-se); o TCC relata o feito",
    )
    achados += _agrupar(
        decimal, "ponto-decimal", "ocorrência(s) de ponto decimal em vez de vírgula"
    )
    return achados


# ---------------------------------------------------------------------------
# Orquestração e relatório
# ---------------------------------------------------------------------------


def auditar(tex: Path, bib: Path, max_por_autor: int = 4) -> list[Achado]:
    achados: list[Achado] = []
    linhas = carregar_tex(tex, achados)
    entradas = parse_bib(bib.read_text(encoding="utf-8")) if bib.is_file() else []
    if not bib.is_file():
        achados.append(Achado(ERRO, "bib-ausente", str(bib), "arquivo .bib não encontrado"))

    achados_cit, citadas = auditar_citacoes(linhas, entradas)
    achados += achados_cit
    achados += auditar_bib(entradas, citadas, max_por_autor)
    achados += auditar_labels_e_floats(linhas, tex.resolve().parent)
    achados += auditar_marcadores(linhas)
    achados += auditar_resumo(linhas)
    achados += auditar_preambulo(linhas)
    achados += auditar_linguagem(linhas)
    return sorted(achados, key=lambda a: (_ORDEM[a.severidade], a.codigo, a.local))


def formatar_relatorio(achados: list[Achado]) -> str:
    saida: list[str] = []
    for severidade in (ERRO, AVISO, INFO):
        grupo = [a for a in achados if a.severidade == severidade]
        saida.append(f"=== {severidade} ({len(grupo)}) ===")
        saida.extend(f"[{a.codigo}] {a.local}: {a.mensagem}" for a in grupo)
        saida.append("")
    return "\n".join(saida)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auditoria determinística do texto do TCC.")
    parser.add_argument("--tex", type=Path, default=TEX_PADRAO)
    parser.add_argument("--bib", type=Path, default=BIB_PADRAO)
    parser.add_argument("--estrito", action="store_true", help="AVISO também reprova")
    parser.add_argument("--max-por-autor", type=int, default=4)
    args = parser.parse_args(argv)

    achados = auditar(args.tex, args.bib, args.max_por_autor)
    print(formatar_relatorio(achados))
    reprovam = {ERRO, AVISO} if args.estrito else {ERRO}
    return 1 if any(a.severidade in reprovam for a in achados) else 0


if __name__ == "__main__":
    sys.exit(main())
