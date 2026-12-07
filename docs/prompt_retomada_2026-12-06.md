# Prompt de retomada (colar numa sessão nova), 2026-12-06

```
Retomando o TCC (Entity Matching produto×produto, Cross-Encoder Qwen3.5-2B + LoRA, UFPB, Ciência de Dados para Negócios). Você não tem memória de sessões anteriores; tudo está nos arquivos. Responda em português do Brasil.

LEIA, nesta ordem:
1. CLAUDE.md e AGENTS.md (restrições inegociáveis e convenções). Aviso: o bloco "Estado em 2026-12-02" do CLAUDE.md está defasado (diz que nenhum job foi enviado); vale o item 2.
2. docs/registro_sessoes_luna_semtail_2026-12-06.md (estado atual completo: Luna, ablação sem TAIL, T19, números, arquivos, shas, pendências, conflitos).
3. docs/pendencias_autor.md, só as seções "Atualização de 2026-12-06" e a lista aberta.
4. Só se a tarefa pedir: docs/retomada_sessao_2026-12-03_treino-completo.md (treino e inferência do pxp), docs/desenho_baseline_luna_2026-12-04.md, docs/preregistro_baseline_luna_2026-12-04.md, docs/preregistro_ablacao_sem_tail_2026-12-06.md, docs/custo_computacional_lora_vs_luna_2026-12-06.md.

ESTADO EM UM PARÁGRAFO (verificado em 2026-12-06): todo o caminho crítico de experimentos terminou. O pxp (SFT com LoRA, seed 42, configuração única) tem F1 ponderado 0,846 [0,678; 0,957] no teste de 290 pares. Baselines lexicais ficam em 0,43 a 0,48; Qwen zero-shot em 0,477; gpt-6-luna zero-shot (3 execuções, voto majoritário, limiar 0,5, US$ 0,106 a preço inferido) em 0,845, empate com o LoRA (ΔF1 +0,002, McNemar p=1,0). A ablação sem TAIL (17.313 linhas, 1.084 passos) deu F1 0,896, ΔF1 +0,050 [−0,070; +0,204], McNemar p=0,81: empate, e o pxp segue como modelo principal. A seção "Resultados e Discussão" do main.tex está escrita (inclui subseção 7.5 da ablação e a seção de custo) e o PDF compila. make check: 2.294 testes passam. NADA foi commitado (159 entradas no git status). O Plano 1 (busca de hiperparâmetros e réplica por seed) foi DESCARTADO pelo autor: não proponha nem implemente isso; fica só "configuração única, seed 42" como limitação declarada.

PRAZOS: versão final ao orientador em 07/12, retorno em 09/12, defesa até 18/12.

O QUE FALTA (em ordem de prioridade; não presuma qual vem primeiro, pergunte):
1. Revisão do texto do main.tex antes de 07/12: marcadores abertos ([a definir] nas linhas ~196, 278, 280, 295; [a confirmar] da citação da TAIL nas linhas ~278 e 346; [a confirmar] da fonte e data dos preços de lista na linha ~518); parágrafo da blocagem p×p ainda diz "etapa em execução" (linha ~333); metodologia ainda em parte no futuro; análise de erro só heurística (os 18 erros do LoRA não foram revistos); afirmação de que os 1.139 sintéticos vieram do mesmo serviço do Luna conferida só pelo cabeçalho de um YAML.
2. Pendências externas: preço da hora do h100-x1, preços e cota reais do gpt-6-luna no Azure e teto numérico (contato da Dharma-AI); rotação da chave do Azure (o conteúdo do .env entrou no contexto de uma sessão anterior; a decisão é do autor).
3. Commit e push, que só o autor autoriza. Cuidados: os pré-registros (Luna e sem TAIL) dizem que o sha vale pelo commit; revisar o git diff do main.tex, do uv.lock e do pyproject.toml; NÃO usar git add -A (as planilhas dados/processados/anotacoes*.csv não estão ignoradas; ver B1/B3 em pendencias_autor.md).
4. Opcionais, fora dos pré-registros: ablação sem_sintetico (YAML pronto, nunca rodada), sem_tail no benchmark da TAIL (D8), correção do \fonte errado de fig_curvas_treino_pxp (vem do script 06, exige descongelamento).
5. Defesa em 18/12: docs/checklist_defesa.md é só template; o estado de slides e ensaio não foi verificado.

MODO DE TRABALHO: primeiro responda só com um resumo de até 10 linhas do que entendeu e proponha a ordem do que atacar; depois trabalhe um ponto por vez, respostas curtas, no máximo 2 ou 3 perguntas por rodada, com sua recomendação e o motivo. Marque "verificado" (li no arquivo ou rodei) e "suposição". Se algo conflitar com ADR ou CLAUDE.md, aponte em vez de decidir. Não afirme preços, disponibilidade de modelo ou resultados de memória; leia dos arquivos.

PROIBIDO sem eu dizer explicitamente: commit ou push; treino, inferência ou submeter job na Samsara (eu executo os passos que falam com a plataforma); chamar a API paga do Azure (variáveis TCC_GERADOR_*; nunca leia, imprima ou grave a chave, a URL ou o .env); editar scripts/05_finetuning.py, scripts/06_avaliacao_exportacao.py, scripts/harness_avaliacao.py, YAMLs congelados e registros de congelamento (qualquer edição exige aval e descongelamento registrado, com sha anterior e novo); adicionar entrada a referencias.bib sem verificação em fonte primária (skill verificacao-citacoes); usar LLM para gerar ou rotular teste ou validação; reabrir decisão de ADR sem ADR novo. Arquivos gerados por scripts/06_* (tabelas, figuras) nunca se editam à mão. Texto final só em LaTeX (latex/tcc_artigo/main.tex); ao editar o main.tex, siga a skill abnt-latex e compile com make latex DOC=tcc_artigo.
```
