# Citações e referências (NBR 10520 e 6023) em abntex2cite + BibTeX

Os valores normativos abaixo vêm do plugin de origem e **não foram conferidos contra as normas**; confirmar no manual do curso/UFPB quando a dúvida pesar. Onde o projeto já decidiu (skill `abnt-latex`), vale o projeto.

## Como o projeto cita

- `\citeonline{chave}` → Autor (ano). Para o autor como sujeito da frase.
- `\cite{chave}` → (AUTOR, ano). Para citação indireta ao final do período (`docs/checklist_defesa.md`).
- Várias chaves: `\cite{a,b}`; o estilo `[alf]` ordena. Página em citação direta: `\cite[p.~25]{chave}`; **confirmar no PDF** que a página saiu.
- Nunca digitar autor e ano à mão: tudo passa por `\cite`/`\citeonline`, senão a auditoria e a lista de referências divergem.

## Regras de citação (NBR 10520)

| Tipo | Regra |
|---|---|
| Direta curta (até 3 linhas) | Entre aspas duplas, no parágrafo, com autor, ano **e página**. Aspas simples só para citação dentro de citação. Supressão `[...]`, acréscimo `[texto]`. |
| Direta longa (4 linhas ou mais) | Bloco recuado 4 cm, fonte 10, espaço simples, **sem aspas**, com página. Em abntex2, ambiente `citacao`. |
| Indireta (paráfrase) | Sem aspas; autor e ano (página recomendada). Paráfrase que só troca palavras é plágio. |
| Tradução própria de trecho em inglês | Indicar "(tradução nossa)" (termo da norma). Vale para citação direta traduzida. |
| Apud | Só quando o original é inacessível. Na lista entra **só a obra consultada**. Neste TCC as fontes primárias (arXiv, ACL Anthology, VLDB, ACM) são acessíveis: citar o original. Confirmar no manual do `abntex2cite` o comando de apud. |
| Vários autores | Até 3: todos. Acima de 3: primeiro + *et al.* (o `.bst` faz). Manter o mesmo critério em todo o texto e na lista. |
| Mesmo autor e ano | `2020a`, `2020b` (o BibTeX do `abntex2cite` gera). Conferir que texto e lista concordam. |

## Auditoria bidirecional

Citação → referência e referência → citação. O `make auditar-tcc` cobre o mecânico (`citacao-orfa`, `referencia-nao-citada`, chave duplicada). A revisão manual cobre o que o script não vê:

- **Ano ou autor divergente** entre o que o texto diz ("Peeters e Bizer (2021)") e o que o `.bib` tem (conferir o PDF compilado, não só a chave).
- **Citação direta sem página.**
- **A fonte sustenta o que o texto atribui a ela?** Amostrar pelo menos 8–10 citações de afirmações fortes (números de outros trabalhos, "o primeiro a...", "demonstra que...") e conferir na fonte. Se a fonte só mostra um resultado num benchmark, o texto não pode generalizar.
- **Citação decorativa**: referência jogada no fim de frase sem relação com o argumento.

## Entradas do `.bib` (NBR 6023)

Campos mínimos por tipo (o auditor checa): `article` (author, title, journal, year, pages), `inproceedings` (author, title, booktitle, year, pages), `book` (author/editor, title, publisher, year), teses (school), `techreport` (institution), `misc` (author ou organization, title, year).

Padrões do projeto (`abnt-latex`):

- Evento: nome em maiúsculas, número da edição, ano e local; não fundir o nome do evento com o título dos anais.
- Eletrônico: `url`/`doi` **com data de acesso** (`urlaccessdate`, ou `note` com "Acesso em"). DOI na forma de URL completa.
- Título da obra em destaque (negrito ou itálico) de forma **consistente**; isso sai do `.bst`, conferir na lista do PDF.
- Proteger maiúsculas que o BibTeX derrubaria: `{BERT}`, `{LoRA}`, `{SKU}`, `{GPT}`.
- Intervalo de páginas com `--`. Autores completos e no mesmo formato em todas as entradas.

Casos recorrentes neste tema:

| Fonte | Como registrar |
|---|---|
| Preprint arXiv | `@misc`/`@article` com `eprint` e `archiveprefix`, `url` e data de acesso. Se há versão publicada, citar a publicada. |
| Modelo ou biblioteca (Qwen, PEFT, Transformers) | `@misc`: organização/autores, título, versão ou `revision`, `url`, acesso. A `revision` fixada no projeto é o que torna a citação reprodutível. |
| Plataforma (Dharma-AI), dados (ALTA, TAIL) | Fonte institucional com `organization`, título, `url` e acesso, ou nota de rodapé. Citação à plataforma é permitida (ADR-0021). |
| ADR, `docs/` e specs do repositório | Não são fonte acadêmica. Citar no texto como "registro de decisão do projeto" só quando indispensável, de preferência em apêndice. |

## Qualidade das fontes

- **Verificação de existência**: web, fonte primária (DBLP, ACL Anthology, ACM DL, VLDB, arXiv, página do venue). Nunca de memória. O que não for confirmado vai como `[VERIFICAR]` e fica fora do `.bib` (skill `verificacao-citacoes`).
- **Diversidade**: o parecer do orientador (`docs/parecer/`) já apontou concentração de fontes de um grupo. O auditor sinaliza `bib-concentracao-autor`; pesar se é reflexo da literatura (o grupo realmente domina o subtema) ou de conveniência.
- **Atualidade**: afirmações do tipo "lacuna" e "pouco explorado" só se sustentam com busca recente (últimos 2–3 anos) sobre Entity Matching com LLMs/SLMs e em português. Sem busca, suavizar a afirmação.
- **Proporção**: um TCC de graduação costuma ter de 20 a 50 referências (referência do plugin, não norma). Não inflar para "parecer" completo.
- **Primária vs secundária**: preferir o artigo original ao que o cita.

## Divergências a decidir com o autor (não corrigir por conta própria)

| Tema | Projeto (`abnt-latex`, `docs/checklist_defesa.md`) | Plugin de origem | Ação |
|---|---|---|---|
| Tamanho do resumo | `abnt-latex`: 150–250; checklist: 150–500 | 150–500 para trabalhos acadêmicos | Perguntar ao orientador qual vale |
| Palavras-chave | `abnt-latex`: 3–5, separadas por ponto | 3–6, ponto e vírgula | Manter a do projeto; confirmar |
| Edição da NBR 14724 | — | cita a edição de 2011 | A norma pode ter sido revisada depois; conferir a edição vigente na IES antes de cobrar item dela |
| Sistema de citação | autor-data (`abntex2cite`, `[alf]`) | autor-data ou numérico | Manter autor-data; não misturar |
