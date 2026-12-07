---
name: escrita-tcc-resultados
description: Fluxo para terminar de escrever o TCC a partir dos resultados e do que foi feito, convertendo o texto de proposta em relato (resumo, introdução, metodologia, resultados e discussão, ameaças, considerações finais). Use ao redigir ou reescrever seções de latex/tcc_artigo/main.tex com base em resultados/, tabelas geradas, ADRs e registros de sessão, ou quando o autor pedir "escreve a seção X", "fecha o TCC" ou "atualiza o texto com os resultados". Depois de escrever, use a skill revisao-tcc.
---

# Escrever o TCC a partir dos resultados

Faz par com `revisao-tcc` (escreve aqui, revisa lá) e obedece `abnt-latex` e `verificacao-citacoes`. Critérios de capítulo adaptados do plugin `pesquisador-br-skill` (MIT; ver `../revisao-tcc/ATRIBUICAO.md`). O texto é do autor: esta skill rascunha, o autor decide e assina.

## Regras

1. **Plano antes de editar.** Primeiro o plano de mudanças (tabela abaixo), discutido com o autor; só depois se edita o `main.tex`. Nunca commitar. (Decisão do autor de 2026-12-06: a versão de 07/12 é o TCC final e se discute o plano antes de editar.)
2. **Nenhum número de memória.** Todo número no texto vem de uma tabela gerada (`latex/tcc_artigo/tabelas/`), de `resultados/` (`metricas/`, `treino/`, `baseline_llm/`, `inferencia_local/`, `relatorios/`) ou de um registro em `docs/`. Antes de escrever um número, achá-lo na fonte (Grep) e anotar de onde veio. Número sem fonte vira `% [VERIFICAR]`, não texto.
3. **Não editar tabela nem figura gerada.** Resultado vem do script 06; EDA, do 02. Se falta uma tabela ou o formato está errado (ponto decimal, coluna), a correção é no script ou em `configs/exportacao_resultados.yaml`, com aval do autor. O harness de avaliação é congelado: não mexer.
4. **Escopo: só produto × produto.** Nada de produto × dicionário nem de adaptador por tipo de par (decisão de 2026-12-06). A EDA contra o dicionário depende de decisão do autor: perguntar.
5. **Relatar o que foi feito, como foi feito, inclusive desvios.** Desvio de protocolo (reteste com intervalo curto, adjudicação pelo autor), troca de modelo-base, resultado nulo (ablação) e negativo (TAIL) entram com o mesmo destaque dos positivos. Seguir os pré-registros em `docs/preregistro_*`: o que foi decidido antes, o que se desviou, e o desfecho como ele saiu.
6. **Não reabrir ADR.** Se o texto e o ADR divergem, avisar o autor; não decidir qual vale.
7. **Referência nova só com verificação.** Ao discutir resultados vão aparecer ganas de citar literatura: buscar na web, confirmar em fonte primária, só então incluir (skill `verificacao-citacoes`). Sem confirmação: `% [VERIFICAR]` e fora do `.bib`.
8. **Marcador pendente nunca fica visível no PDF.** Dúvida de conteúdo vai como comentário `% [DECISÃO PENDENTE] ...` e para o autor, não como `[a definir]` no texto.
9. **Sem credenciais, chaves ou endpoints** no texto, em listagens ou em apêndices (regra do projeto).

## Fontes de verdade, por assunto

O texto se escreve **sobre o que está salvo no repositório** e **na forma do modelo do orientador** (`CLAUDE.md`, "Fase final"). Do modelo copia-se a forma, nunca o conteúdo (exemplo de churn em telecom).

| Assunto | Onde está |
|---|---|
| Forma e estrutura do texto | `modelo-academico/latex/tcc_artigo/` (somente leitura, fora do git): esqueleto de seções, preâmbulo, tabelas via `\input`, `Fonte:`, blocos `dica` com a orientação de cada seção. Mapeamento e divergências do `main.tex` em `../revisao-tcc/referencias/estrutura-e-profundidade.md` §1 |
| Estado e escopo vigentes | `CLAUDE.md`; plano cronológico `docs/base_cronologica_projeto_2026-12-07.md` (**aguarda aval do autor**; marcações [V]/[R]/[S]: o que for [R] ou [S] precisa ser reconferido na fonte primária antes de ir para o texto) |
| Decisões | `docs/adr/` (ADR-0001 Cross-Encoder; 0013 regras por tipo de par; 0014 p×p principal; 0019 SFT com rótulo-letra; 0022 sintéticos; 0025 Qwen3.5-2B) |
| Dados, EDA, blocagem | `resultados/metricas/` (EDA, recall da blocagem), `dados/processados/README.md`, `docs/resultado_blocagem_amostra_cega.md` |
| Anotação, reteste, kappa | `docs/protocolo_anotacao.md`, `resultados/metricas/kappa_reteste_pxp.csv`, ADR-0005, 0016, 0018 |
| Treino e execução | `resultados/treino/`, `docs/retomada_sessao_2026-12-03_treino-completo.md`, ADR-0019 a 0025 |
| Resultados no teste | `resultados/metricas/avaliacao_pxp_*.csv`, `latex/tcc_artigo/tabelas/tab_*_pxp.tex` |
| Ablação sem TAIL, baseline Luna | `docs/registro_sessoes_luna_semtail_2026-12-06.md`, pré-registros correspondentes |
| Inferência local e quantização, custo | `docs/registro_sessao_inferencia_local_2026-12-06.md` (**ler antes de mexer na seção de custo**), `docs/custo_computacional_lora_vs_luna_2026-12-06.md`. Pelo `CLAUDE.md`, `main.tex` e tabelas podem ainda não refletir esse registro: conferir |
| Pendências do autor | `docs/pendencias_autor.md` |

## Fluxo

**Fase 0. Plano de mudanças (aval do autor).** Montar e apresentar:

| Seção do `main.tex` | Situação (proposta / relato / misto) | Fontes de verdade | O que muda | Decisão do autor |
|---|---|---|---|---|

Montar a tabela **a partir do modelo do orientador**: cada seção do modelo tem uma linha, mais as seções do `main.tex` que o modelo não tem (Cronograma, Justificativa), cada uma com a ação proposta e a pergunta ao autor. Incluir: capa/preâmbulo, resumo e abstract, introdução, revisão, objetivos, metodologia (e subseções), cronograma, justificativa, resultados (cada subseção), ameaças, **considerações finais (hoje ausentes como seção ativa)**, trabalhos futuros, apêndices. Listar também as perguntas do autor de `../revisao-tcc/SKILL.md` ("Perguntas que são do autor").

**Fase 1. Inventário de evidências.** Para cada objetivo e hipótese, listar a tabela/figura e o número que o responde. Lacuna aqui (objetivo sem evidência) vai ao autor **antes** de escrever.

**Fase 2. Metodologia como relato.** Reescrever em pretérito, o que foi **feito**, conforme ADRs e registros. É a seção em que a voz de proposta mais sobrevive.

**Fase 3. Resultados e discussão.** Uma subseção por objetivo específico, no ciclo: apresentar (tabela citada antes), interpretar, comparar (baselines e literatura, convergência **e** divergência), qualificar (IC, McNemar, n), limitar. Estatística e métricas conforme `avaliacao-baselines` e `dominio-entity-matching`. Verbo proporcional à evidência (`../revisao-tcc/referencias/linguagem-academica.md` §3).

**Fase 4. Ameaças à validade, considerações finais e trabalhos futuros.** Ameaças com mitigação e saldo. Considerações finais em cinco partes, em prosa (recapitulação, síntese, contribuição, limitações, futuro), **fechando a hipótese central** com veredito e evidência. Trabalhos futuros sem reabrir o que o autor cortou.

**Fase 5. Introdução, objetivos, resumo e abstract, por último.** Já sabendo o que o trabalho encontrou. Resumo com resultados numéricos, sem citação, no tamanho decidido pelo autor; abstract equivalente.

**Fase 6. Fechar.** `make latex`, `make auditar-tcc` (zero ERRO), depois a skill `revisao-tcc` completa. Entregar ao autor o relatório, não apenas o texto.

## Modelo de parágrafo de achado

```
[Apresentar]  Na Tabela~\ref{...}, o <modelo> obteve <métrica> de <valor> [IC 95%: a; b] no teste de <n> pares.
[Interpretar] Isso significa <o que muda para o problema de comparar preços entre lojas>.
[Comparar]    Frente a <baseline>, a diferença foi de <Δ> (McNemar, p<...), compatível/diferente de <fonte>.
[Qualificar]  O intervalo é largo porque <n/positivos>; o resultado é sensível a <limiar/estrato>.
[Limitar]     O resultado não permite concluir <X>.
```

## O que esta skill não faz

Não verifica referência por memória, não calcula resultado novo, não altera tabela gerada, não decide escopo, não commita e não declara o texto "pronto": quem fecha é a revisão (`revisao-tcc`) e o autor.
