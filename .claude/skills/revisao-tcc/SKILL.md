---
name: revisao-tcc
description: Revisão completa do texto do TCC em todas as dimensões (referências, estrutura e coerência, profundidade e rigor, linguagem, formatação ABNT/abntex2, simulação de banca). Use ao revisar, auditar ou dar parecer sobre latex/tcc_artigo/main.tex e referencias.bib, ao preparar a entrega ao orientador ou a defesa, ou quando o autor pedir "revisa o TCC", "audita as referências", "parecer" ou "simula a banca". Produz um relatório de achados priorizado; não edita o texto.
---

# Revisão do TCC

Critérios adaptados do plugin `pesquisador-br-skill` (MIT; ver `ATRIBUICAO.md`), reescritos para este projeto: LaTeX `abntex2[article]` com `abntex2cite`, TCC de Entity Matching, um autor, escopo e decisões registrados em ADRs. Material do plugin que não se aplica (Qualis, Lattes, PIBIC, editais, revisão sistemática) ficou de fora de propósito.

**Base da revisão (`CLAUDE.md`, "Fase final"):** o que está salvo no repositório (código, `resultados/`, dados, ADRs, docs), o plano cronológico `docs/base_cronologica_projeto_2026-12-07.md` e o **modelo do orientador**, `modelo-academico/latex/tcc_artigo/`. O texto é revisado **contra** essas fontes, nunca contra memória nem conhecimento externo ao projeto. O modelo dá a forma e a estrutura (copiar a forma, nunca o conteúdo, que é churn em telecom).

## Precedência

`CLAUDE.md` e `specs/` > ADRs > skills `abnt-latex` e `verificacao-citacoes` > esta skill. Esta skill **complementa** as duas; não as substitui. Onde o material do plugin diverge de uma regra do projeto, vale a regra do projeto e a divergência vira pergunta ao autor (ver `referencias/abnt-citacoes-referencias.md`, "Divergências").

## Regras da revisão

1. **Revisão produz relatório, não edição.** Só se edita o `main.tex` depois de o autor aprovar o plano de correções. Nunca commitar.
2. **Nunca inventar nem "completar" referência.** Autor, ano, venue, páginas e DOI só entram após verificação em fonte primária (skill `verificacao-citacoes`). Se não deu para verificar, dizer isso no relatório.
3. **Número no texto tem de bater com a fonte.** Cotejar com as tabelas geradas (`latex/tcc_artigo/tabelas/`) e com `resultados/`. Tabela e figura de resultado vêm do script 06 e nunca se editam à mão (`AGENTS.md` §4). Texto divergente da tabela é achado bloqueante.
4. **Escopo é só produto × produto.** Pela decisão do autor de 2026-12-06 (registrada em `docs/base_cronologica_projeto_2026-12-07.md` e no rascunho do ADR-0023), produto × dicionário e "um adaptador por tipo de par" não aparecem no TCC. Qualquer resíduo (resumo, abstract, escopo, metodologia, blocagem, cronograma, ameaças, trabalhos futuros) é achado bloqueante. A parte da EDA que compara com o dicionário depende de decisão do autor: perguntar, não decidir. Se o autor tiver mudado de ideia, a palavra dele vale.
5. **Não reabrir ADR.** Texto que contradiz um ADR vigente é achado do tipo "texto ou ADR desatualizado: decidir qual", não licença para mudar a decisão.
6. **Convenção de estilo é do autor.** O texto usa `---` (travessão) em dezenas de linhas, e o plugin de origem o proíbe. Não reportar como erro; no máximo registrar como pergunta. Vale consistência, não a regra de outro projeto.
7. **Nada de lição de moral nem de elogio vazio.** Cada achado tem local, problema e proposta concreta.

## Procedimento

Fazer os passes na ordem; cada um indica a referência a ler.

| Passo | O que fazer | Ler |
|---|---|---|
| 0. Contexto | Ler o estado em `CLAUDE.md`, o mapa `docs/base_cronologica_projeto_2026-12-07.md` (aguarda o aval do autor; marcações [V]/[R]/[S] dizem o que foi verificado) e os ADRs que o trecho revisado toca. Compilar com `make latex` e ler o `main.log` (ver passo 6). | `referencias/formatacao-abntex2.md` §"Log de compilação" |
| 1. Auditoria mecânica | `make auditar-tcc` (script `scripts/auditoria_tcc.py`, só leitura). Interpretar cada código com a tabela abaixo. | tabela de códigos |
| 2. Referências | Cruzamento citação ↔ `.bib`, campos, formato, diversidade, atualidade, e se a fonte sustenta o que o texto atribui a ela. Verificação de existência só na web, em fonte primária. | `referencias/abnt-citacoes-referencias.md` |
| 3. Estrutura e coerência | Comparar o `main.tex` com o **modelo do orientador** (tabela de divergências, cada uma é decisão do autor), resíduos de proposta, rastreabilidade objetivo → método → resultado → conclusão, consistência de números entre resumo, introdução, resultados e conclusão. | `referencias/estrutura-e-profundidade.md` §1 e §2 |
| 4. Profundidade e rigor | Cada resultado: apresentado, interpretado, comparado, qualificado e limitado. Afirmação proporcional à evidência (IC, McNemar, n). Terminologia e métricas conforme `dominio-entity-matching` e `avaliacao-baselines`. | `referencias/estrutura-e-profundidade.md` §"Profundidade" |
| 5. Linguagem | Registro, tempo verbal por seção, voz de proposta, precisão, erros de português, estrangeirismos, números e símbolos. | `referencias/linguagem-academica.md` |
| 6. Formatação | Pré-textuais, tabelas e figuras, numeração, siglas, log de compilação e leitura página a página do PDF. | `referencias/formatacao-abntex2.md` |
| 7. Banca | Parecer em 6 dimensões e simulação de arguição, partindo das 5 recomendações do parecer de 2026-08-15. | `referencias/banca-e-parecer.md` |

### Códigos do `make auditar-tcc`

| Código | Severidade | Ação |
|---|---|---|
| `citacao-orfa`, `ref-sem-label`, `input-ausente`, `figura-ausente`, `label-duplicado`, `float-sem-legenda`, `bib-chave-duplicada`, `bib-marcador`, `resumo-com-citacao`, `dica-ativa` | ERRO | Bloqueia a entrega; corrigir. |
| `marcador-no-texto` | ERRO | `[a definir]`, `[VERIFICAR]`, `TODO` visível no PDF. Resolver com o autor (é decisão dele), nunca preencher por conta própria. |
| `referencia-nao-citada`, `bib-campo-ausente`, `bib-sem-paginas`, `bib-sem-acesso`, `float-sem-fonte`, `float-nunca-citado`, `float-citado-depois`, `legenda-abaixo`, `resumo-tamanho`, `resumo-palavras-chave`, `preambulo-de-proposta`, `marcador-em-comentario` | AVISO | Provável problema; conferir e propor correção. |
| `a-nivel-de`, `enquanto-que`, `afim-de`, `implica-em`, `anglicismo` | AVISO | Heurística de linguagem; conferir o contexto. |
| `voz-de-proposta`, `primeira-pessoa`, `ponto-decimal`, `tabela-manual-com-numeros`, `bib-concentracao-autor`, `bib-sem-doi-url`, `dica-comentada` | INFO | Conferir à mão. `ponto-decimal` em tabela gerada exige corrigir o **script** (02 ou 06), não o `.tex`. |

O auditor é heurístico: pode errar nos dois sentidos. Falso positivo conhecido: `voz-de-proposta` pega "será" legítimo. Não tratar saída limpa como aprovação.

## Formato do relatório

Entregar em português, em ordem de prioridade para o prazo, com esta tabela por achado:

| ID | Gravidade | Local (`arquivo:linha`) | Problema | Proposta | Decisão do autor |
|---|---|---|---|---|---|

Gravidades: **Bloqueante** (banca ou orientador reprovaria, ou número/escopo/referência errados), **Importante** (enfraquece o texto), **Melhoria** (polimento). Encerrar com:

- veredito por dimensão (referências, estrutura, profundidade, linguagem, formatação, banca), uma linha cada;
- o que **não** foi verificado (por exemplo, referências não conferidas em fonte primária, números não cotejados com `resultados/`);
- as perguntas que só o autor pode responder.

## Perguntas que são do autor, não do revisor

- Resumo: 150–250 palavras (skill `abnt-latex`) ou até 500 (checklist `docs/checklist_defesa.md`)? Palavras-chave separadas por ponto ou por ponto e vírgula?
- Seções herdadas da proposta (Cronograma, Justificativa, hipótese), que o modelo do orientador não tem: remover, reescrever ou mover?
- Capa: seguir a do modelo (brasão e cabeçalho via `\titulo`/`\maketitle`) ou manter a folha de rosto atual?
- Objetivos como subseção da Introdução e "Fundamentação Teórica" no lugar de "Revisão de Literatura", como no modelo?
- Preâmbulo/capa ainda dizem "Proposta de Trabalho de Conclusão": qual é a fórmula exigida pelo curso?
- A EDA mantém a comparação com o dicionário canônico?
- Declaração de uso de IA (ferramentas de redação assistida): o curso ou a UFPB exige? Se sim, onde entra?
- Travessões (`---`): manter ou reduzir?

## O que esta skill não faz

Não escreve capítulos (isso é a skill `escrita-tcc-resultados`), não verifica referência por memória, não muda número, não altera tabela gerada, não decide escopo e não substitui o orientador.
