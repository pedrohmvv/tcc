# Formatação ABNT em abntex2 (artigo)

Lista de conferência. O que já é resolvido pela classe `abntex2` não precisa de cobrança manual; o que depende do conteúdo, sim. Valores vêm de `docs/checklist_defesa.md` e do plugin de origem; conferir o manual do curso.

## Log de compilação (fazer antes de revisar o PDF)

`make latex` (ou `make latex-clean && make latex` para build do zero) e ler `latex/tcc_artigo/main.log`:

| Procurar | Significa | Ação |
|---|---|---|
| `Citation ... undefined` | `\cite` sem entrada, ou BibTeX não rodou | Rodar de novo; se persistir, chave errada |
| `Reference ... undefined` / `There were undefined references` | `\ref` sem `\label` | Corrigir label |
| `Label ... multiply defined` | label duplicado | Renomear |
| `Overfull \hbox` grande (> ~10pt) | texto/tabela vazando da margem | Reformular, quebrar URL, ajustar largura da tabela |
| `Float too large` | figura/tabela maior que a página | Reduzir ou usar `longtable` |
| `Package hyperref Warning` | bookmarks e marcadores | Em geral inofensivo; conferir se afeta o PDF |
| Páginas "vazias" | float sem lugar | Ajustar posicionamento |

Rodar `make auditar-tcc` em seguida: o log não pega labels órfãos, marcadores nem legenda ausente.

## Pré-textuais

- [ ] Capa: instituição, curso, autor, título, local, ano; brasão no lugar certo.
- [ ] Folha de rosto: natureza do trabalho (preâmbulo **sem** a palavra "Proposta"), orientador.
- [ ] Resumo (PT) e Abstract (EN) com palavras-chave; sem citação.
- [ ] Listas de figuras, tabelas e siglas geradas e atualizadas; toda sigla usada no texto está na lista.
- [ ] Sumário gerado automaticamente; numeração progressiva (NBR 6024) sem salto.
- [ ] Páginas pré-textuais contadas mas sem número visível (padrão abntex2); textuais em arábicos.

## Texto

- [ ] Corpo 12, espaçamento 1,5, margens 3/3/2/2 cm (sup/esq/inf/dir), recuo de primeira linha.
- [ ] Citação longa recuada 4 cm, fonte 10, espaço simples (ambiente `citacao`).
- [ ] Títulos de seção em hierarquia consistente; sem seção com uma única subseção.
- [ ] `~` antes de `\ref` e `\cite` ("Tabela~\ref{...}") para não quebrar linha.
- [ ] Notas de rodapé com parcimônia; fonte 10.
- [ ] URLs longas não estouram a margem.

## Tabelas

- [ ] Título **acima**, "Fonte:" **abaixo** (inclusive "Fonte: elaborado pelo autor"); o auditor pega `float-sem-fonte`.
- [ ] Sem linhas verticais; `\toprule`/`\midrule`/`\bottomrule` (`booktabs`).
- [ ] Número sequencial; **citada no texto antes de aparecer**.
- [ ] Decimal com vírgula; mesmo número de casas por coluna; unidades no cabeçalho.
- [ ] Tabela longa continua em outra página com indicação ("continua"/"conclusão") ou `longtable`.
- [ ] **Resultado de experimento vem do script 06; EDA, do 02.** Nunca editar à mão. Cabeçalho "Gerado automaticamente" presente (o auditor aponta `tabela-manual-com-numeros` quando falta).
- [ ] Tabela puramente qualitativa (critérios, cronograma, exemplos): a ABNT chama de **quadro**; avaliar com o autor se usa o ambiente de quadro do abntex2 ou mantém `table`.

## Figuras

- [ ] Título acima, fonte abaixo; legenda informativa (diz o que mostrar, não só "Gráfico 1").
- [ ] Legível no PDF impresso: fonte dos eixos e rótulos não menor que ~8 pt; cores distinguíveis em preto e branco ou por forma/marcador.
- [ ] Resolução adequada (a figura é gerada pelo script 06; conferir o PNG/PDF, não só o `.tex` que o inclui).
- [ ] Eixos com nome e unidade; intervalo de confiança identificado como tal.
- [ ] Diagrama do pipeline (TikZ) cabe na página e é legível.
- [ ] Citada no texto antes de aparecer.

## Equações, listagens, siglas

- [ ] Símbolos definidos na primeira ocorrência e usados de forma constante ($p$, $n$, $F_1$).
- [ ] Equações numeradas só se referenciadas.
- [ ] Listagens de código só se agregarem (prompt, formato de payload); fonte monoespaçada legível; sem credenciais (regra do projeto).
- [ ] Sigla com forma extensa na primeira menção no texto, mesmo constando na lista.

## Leitura do PDF compilado

Abrir o PDF e passar **página a página** (o `.tex` limpo não garante PDF limpo):

- [ ] Nenhuma tabela cortada na margem; nenhuma figura ilegível.
- [ ] Nenhuma página quase vazia por causa de float; título de seção sozinho no fim de página.
- [ ] Referências citadas aparecem na lista com o autor/ano que o texto diz.
- [ ] Lista de referências: ordem alfabética, destaque do título uniforme, "Disponível em"/"Acesso em" nas eletrônicas.
- [ ] Hyperlinks funcionam; metadados do PDF (título, autor) corretos.
- [ ] Nenhum `[a definir]`, `[VERIFICAR]`, `??` ou "Dica ao autor" visível.

## Reprodutibilidade do build

- [ ] `make latex-clean && make latex` conclui do zero, sem intervenção.
- [ ] Todas as figuras e tabelas incluídas existem no repositório (o auditor pega `figura-ausente`/`input-ausente`).
- [ ] `make check` passa (inclui o teste do auditor).
