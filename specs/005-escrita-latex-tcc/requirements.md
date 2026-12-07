# Spec 005: Escrita do TCC em LaTeX

**Diretório correspondente:** `latex/tcc_artigo/`
**Skills relacionadas:** abnt-latex, verificacao-citacoes

## Objetivo
Produzir o texto final do TCC em `main.tex` (classe `abntex2[article]`), a partir do conteúdo já desenvolvido e aprovado pelo orientador na fase de proposta.

## Requisitos funcionais
1. Estrutura de seções, alinhada ao modelo do orientador (`modelo-academico/latex/tcc_artigo/`; copia-se a forma, nunca o conteúdo) e ao escopo do ADR-0023 (só produto × produto). Sem Cronograma e sem Justificativa, que são seções de proposta: a relevância e a lacuna vão para a Introdução e para as Considerações Finais.
   - **Introdução**, com **Objetivos** como subseção (só os objetivos cumpridos; o que não foi feito vira limitação nas Considerações Finais).
   - **Fundamentação Teórica**: técnicas, Métricas de Avaliação e Trabalhos Correlatos.
   - **Metodologia**, com sete subseções: construção do dataset, formulação e modelo, blocagem, baselines, pipeline progressivo, inferência local e quantização, reprodutibilidade. A caracterização da base não é subseção da Metodologia: vai para a Análise Exploratória.
   - **Resultados e Discussão**: Análise Exploratória (só a base de PDV), resultados e Discussão dos Resultados, seguida das ameaças à validade.
   - **Considerações Finais**: retomada dos objetivos com o veredito da hipótese central, contribuições, limitações e trabalhos futuros.
   - **Referências** e **Apêndices** A (prompt), B (hiperparâmetros) e C (os 18 erros do modelo, classificados).
   - Pré-textuais como no modelo: sem sumário, sem lista de siglas, sem listas de figuras e tabelas; cada sigla é definida no primeiro uso.
2. Resumo/Abstract seguindo NBR 6028 (150–250 palavras, parágrafo único, sem citação), com palavras-chave separadas por ponto e abstract em inglês. Na versão final, traz os resultados principais, com os números vindos das tabelas geradas, e é coerente com as Considerações Finais.
3. Referências em `referencias.bib`, formato NBR 6023 via `abntex2cite` — toda entrada passa pela skill `verificacao-citacoes` antes de ser adicionada.
4. Figuras e tabelas são sempre `\input{}`/`\includegraphics{}` de arquivos gerados por script (02, 03, 06 e o comparador de inferência local; ver `AGENTS.md` §4) — nunca digitadas à mão.
5. Hipótese central, critérios de match/não-match e demais decisões devem refletir os ADRs vigentes — se um ADR mudar, o texto correspondente muda junto. O texto não cita ADR (os ADRs ficam fora do git): a decisão é explicada no próprio texto.

## Requisitos não funcionais
- Compilação limpa: `make latex DOC=tcc_artigo` sem erros nem citações não resolvidas (`\cite` para chave ausente no `.bib`).
- Marcadores epistêmicos ([HIPÓTESE], [DECISÃO PENDENTE] etc.) podem aparecer como comentários LaTeX (`%`) durante o rascunho, mas são removidos da versão final entregue à banca.

## Critérios de aceite
- [ ] `make latex DOC=tcc_artigo` compila sem erro.
- [ ] Zero entradas em `referencias.bib` sem verificação registrada (ver skill `verificacao-citacoes` para a lista já auditada).
- [ ] Nenhum número em tabela/figura digitado manualmente — todos vêm dos scripts geradores (02, 03, 06 e `scripts/comparar_inferencia_local_pxp.py`; `AGENTS.md` §4).
