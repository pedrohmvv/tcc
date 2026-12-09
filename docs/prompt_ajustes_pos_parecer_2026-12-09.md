# Prompt: contexto e triagem do parecer do orientador (2026-12-09)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão do Cursor aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`). Antes de enviar, trocar `<<PARECER>>` pelo caminho do arquivo do parecer ou colar o texto dele. A sessão não vê as anteriores.

---

Você está em ~/TCC. Responda em português do Brasil. Esta sessão não vê o histórico das anteriores: o contexto está em arquivos. O objetivo desta etapa é **(1) obter contexto, (2) ler o parecer do orientador sobre a versão final do TCC, (3) resumir os pontos principais e (4) ordenar os ajustes por urgência, criticidade e complexidade**. O produto é um **relatório**. **Não edite nada** (`main.tex`, `.bib`, tabelas, scripts, configs) até eu dar o aval.

## Parte 1: obter contexto (nesta ordem; não pule)

1. `CLAUDE.md` inteiro, com atenção à seção "Fase final", às restrições inegociáveis e ao veto sobre a plataforma. Depois `AGENTS.md` (§4: tabelas e figuras geradas).
2. `docs/retomada_ajustes_pos_parecer_2026-12-09.md` (estado, regras e pendências).
3. `docs/memoria_claude/README.md` e `docs/memoria_claude/MEMORY.md`; abra as notas **vigentes** que o README indica. Trate as notas históricas só como contexto. A pasta é um retrato de 09/12: em conflito, valem código, `resultados/`, tabelas geradas e o `CLAUDE.md`.
4. `docs/relatorio_revisao_final_2026-12-07.md`, incluindo a seção de aplicação (o que já foi corrigido e o que ficou de fora), e `docs/rascunho_nota_orientador_2026-12-07.md` (o que eu pedi ao orientador).
5. `git log --oneline -30` e `git status`, para saber o que já está commitado.
6. `latex/tcc_artigo/main.tex` inteiro e a lista de tabelas e figuras incluídas. Compile (`make latex DOC=tcc_artigo`) e leia o PDF atual; rode `make auditar-tcc` para a linha de base (os 6 AVISO conhecidos estão na nota de retomada).
7. Skills (abra o `SKILL.md` de cada uma em `.claude/skills/` antes do passo em que se aplica): `revisao-tcc` (condutora), `abnt-latex`, `verificacao-citacoes`, `avaliacao-baselines`, `dominio-entity-matching`, `protocolo-anotacao-em`, `reprodutibilidade-ml`.
8. O modelo do orientador em `modelo-academico/latex/tcc_artigo/` (somente leitura; copiar a forma, nunca o conteúdo), se o parecer tocar em estrutura, formatação ou linguagem.

Ao terminar, confirme em **cinco linhas** o que entendeu do estado do projeto e das regras, e liste qualquer arquivo citado acima que não encontrou. Não prossiga se faltar o `CLAUDE.md` ou o `main.tex`.

## Parte 2: ler o parecer

O parecer está em: `<<PARECER>>`.

Se for PDF, leia por páginas; se for imagem, leia como imagem. Leia **inteiro**, incluindo comentários de margem, notas de rodapé e anexos. Se algo estiver ilegível ou ambíguo, diga, em vez de supor.

## Parte 3: resumir

Escreva um resumo curto do parecer: veredito geral do orientador, pontos fortes que ele reconhece e cada **comentário individual** numerado (P1, P2, ...), com a **página ou seção** do TCC a que se refere e a **citação literal** curta do orientador. Separe o que é: (a) correção obrigatória, (b) sugestão, (c) pergunta que exige resposta minha, (d) elogio ou observação sem ação. Não reinterprete: quando houver duas leituras possíveis, apresente as duas.

## Parte 4: ordenar os ajustes

Para cada comentário de ação, preencha uma linha de tabela:

| ID | Onde (seção, página, arquivo) | O que o orientador pede | Urgência | Criticidade | Complexidade | Depende de | Aval necessário |
|---|---|---|---|---|---|---|---|

Critérios:

- **Urgência:** o prazo combinado para as correções é **11/12/2026**; marque o que bloqueia a entrega ou o depósito (alta), o que deve entrar nesta rodada (média) e o que pode ficar para depois da entrega (baixa).
- **Criticidade:** impacto sobre a validade científica e a defesa: **crítica** (muda número, conclusão, afirmação sobre resultado, método ou escopo), **alta** (lacuna que a banca cobraria), **média** (clareza, estrutura, profundidade), **baixa** (forma, grafia, ABNT).
- **Complexidade:** **trivial** (poucas linhas de texto), **moderada** (reescrever um parágrafo ou seção, mexer em figura ou tabela já gerada), **alta** (exige rodar de novo script do pipeline, nova análise, nova referência com verificação ou decisão de método).
- **Depende de:** outro item, uma decisão minha, dado ou verificação em fonte primária.
- **Aval necessário:** diga quando a mudança toca número, tabela gerada (script 02, 03 ou 06), referência nova, rótulo congelado, escopo (produto × produto apenas) ou o que o veto da Dharma restringe.

Ordene a tabela final por **urgência, depois criticidade, depois menor complexidade primeiro** (ganhos rápidos antes), e agrupe em três blocos: **Fazer agora**, **Fazer nesta rodada se couber** e **Depois da entrega**. Indique um caminho sugerido de execução em lotes (que itens editar juntos, o que compilar e auditar entre os lotes) e a **ordem das verificações** (`make latex`, `make auditar-tcc`, `make check`, leitura das páginas alteradas como imagem).

## Parte 5: perguntas e riscos

Liste separadamente: (a) perguntas do orientador que eu preciso responder, com a fonte no repositório que sustenta cada resposta; (b) comentários que **conflitam** com uma decisão registrada (escopo, ADR, veto da Dharma, rótulos congelados) ou com o que os dados sustentam, com a recomendação; (c) comentários que dependem de uma conferência que você não conseguiu fazer.

## Regras

- Nenhum número de memória: cada número que citar vem de tabela gerada, de CSV em `resultados/` ou de registro em `docs/`, com o caminho.
- Não abra `.env`, `test.py` nem `~/.dharma/`; não faça push, não treine, não chame API paga ou plataforma; nenhuma busca web com nome de projeto, pessoa ou empresa.
- Referência nova só com fonte primária; o que não verificar vira "não verificado".
- Não reabra decisão de ADR nem o escopo (só produto × produto).
- Salve o relatório em `docs/relatorio_parecer_orientador_2026-12-09.md`. Não commite; quem commita sou eu.
- Termine com a pergunta: "Qual lote devo aplicar primeiro?" e aguarde o aval.
