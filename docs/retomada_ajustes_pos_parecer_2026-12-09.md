# Retomada: ajustes do PDF final após o parecer do orientador (2026-12-09)

> Nota de passagem do Claude Code para o Cursor. Não faz parte do TCC. Nada aqui substitui o `CLAUDE.md`, o código, `resultados/` e as tabelas geradas: em conflito, eles prevalecem.

## Onde estamos

- Ramo `feat/blocagem-produto-x-produto`, HEAD `4ae44cd`, sem push. O texto é `latex/tcc_artigo/main.tex`; o PDF mais recente no disco foi compilado em 07/12 às 18:57 (recompilar antes de qualquer conferência: `make latex DOC=tcc_artigo`).
- O TCC final trata **só de produto × produto** (decisão do autor, 06/12 à noite; ADR-0023, só no disco). Produto × dicionário e "um adaptador por tipo de par" não aparecem no texto, nem como trabalho futuro.
- A revisão final de 07/12 está em `docs/relatorio_revisao_final_2026-12-07.md` (com a seção de aplicação) e foi aplicada em commits até `4ae44cd` (bloqueantes B1 a B3, importantes, menores M1 a M16 conforme o registro). O prompt que a gerou: `docs/prompt_revisao_final_2026-12-07.md`.
- A nota ao orientador que acompanhou o PDF: `docs/rascunho_nota_orientador_2026-12-07.md` (há uma edição pequena ainda não commitada). Prazo combinado para as correções do orientador: **11/12/2026**; entrega ao curso: prazo do autor (conferir em `docs/pendencias_autor.md`).
- Pontos que a nota pediu ao orientador e que o parecer pode ter respondido: (1) o reteste feito 39 min depois, e não após sete dias; (2) anotador único, com adjudicação pelo autor; (3) partição por componente conexo (corte 0,7) e o vazamento residual de 28,4% no pool de validação; declaração de uso de IA no texto; objeção de patente ou registro sobre o que foi publicado; folha de aprovação e ficha catalográfica.

## O que o parecer ainda não tem aqui

O parecer do orientador sobre a versão final **não está no repositório** (`docs/parecer/` só tem o parecer de agosto, `2026-08-15-parecer-avaliador.pdf`). O autor fornece o arquivo ou o texto na sessão.

## Regras que valem (resumo do `CLAUDE.md`, "Fase final")

1. **Relatório antes de edição.** Primeiro se lê o parecer e se ordena o que fazer; só se edita `main.tex` depois do aval do autor.
2. **Nenhum número de memória.** Cada número vem de tabela gerada, CSV em `resultados/` ou registro em `docs/`.
3. **Tabelas e figuras geradas não se editam à mão.** O conserto é no script 02, 03 ou 06, com aval, e a mudança que altera número entra no registro de descongelamento (`configs/congelamento_avaliacao.json`).
4. **Referência nova só com fonte primária** (skill `verificacao-citacoes`; fichas em `docs/fichas_referencias_*`).
5. **Marcador pendente** (`[a definir]`, `[VERIFICAR]`) nunca fica visível no PDF e nunca se preenche por conta própria: vira pergunta ao autor.
6. **Rótulos de teste e validação congelados.** A classificação dos 18 erros (T9 etc.) é do autor.
7. **Não citar ADR no texto.** ADRs ficam fora do git.
8. **Veto da Dharma (07/12):** o texto não descreve o código de autenticação e comunicação com a plataforma, nem tier, GPU de prioridade, nomes de colegas, contas, bucket ou host internos. O que o texto pode dizer da plataforma está no que já foi publicado em `main.tex`; na dúvida, perguntar.
9. **Quem commita e faz push é o autor.** Push só depois da confirmação da Dharma e de squash merge (ver memória espelhada).
10. LaTeX é a única saída do texto. Seguir o modelo do orientador em `modelo-academico/latex/tcc_artigo/` (somente leitura): copiar a forma, nunca o conteúdo.

## Como verificar depois de cada rodada

`make latex DOC=tcc_artigo` → `make auditar-tcc` (zero ERRO; os 6 AVISO da revisão de 07/12 são conhecidos: `s.d.` do Luna, `pages` de Vaswani, Hu, Wei e Paszke, e o falso positivo de `float-sem-fonte`) → `make check` (verde, 2.479 testes em 07/12) → ler o PDF como imagem nas páginas alteradas (`pdftoppm -r 80 -png`).

## Skills e onde achá-las

Estão em `.claude/skills/`: `revisao-tcc` (parecer, banca), `escrita-tcc-resultados` (aplicar mudanças), `abnt-latex`, `verificacao-citacoes`, `avaliacao-baselines`, `dominio-entity-matching`, `protocolo-anotacao-em`, `reprodutibilidade-ml`. A skill `maquinaria-dharma-ai` e a regra `treino-dharma-ai.mdc` estão fora do git (veto), mas existem no disco. Tabela de uso por contexto: `CLAUDE.md`, seção "Fase final". No Cursor, abrir as skills como arquivos (`.claude/skills/<nome>/SKILL.md`) e seguir as instruções.

## Memória espelhada

`docs/memoria_claude/` (fora do git) é uma cópia da memória do Claude Code em 09/12. Começar por `README.md` e `MEMORY.md` dessa pasta; o README separa as notas vigentes das históricas.

## Pendências abertas conhecidas (conferir em `docs/pendencias_autor.md`)

- Confirmação da Dharma sobre o que pode ser publicado (4 pontos em `~/tcc-publicacao/PUBLICAR.md`), antes do push.
- Squash merge e remoção dos ramos remotos antigos.
- Rotação da chave do Azure depois da entrega.
- Titular da licença (Q2).
- Depósito: folha de aprovação e ficha catalográfica (perguntado ao orientador).
