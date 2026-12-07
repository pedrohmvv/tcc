# Prompt da F4: redação por blocos (2026-12-07)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão nova do Claude Code aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`, HEAD `d88e366` ou posterior). A sessão não vê as anteriores.

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Esta sessão não vê as anteriores: tudo de que precisa está nos arquivos citados. A entrega do PDF ao orientador vence **hoje, 07/12, às 12h**; trabalhe em blocos curtos e sem rodeios.

**Regras da sessão**
- Não abra `.env`, `test.py` nem `~/.dharma/`. Não faça push, não treine, não chame plataforma nem API paga. Nenhuma busca na web com nome de projeto, de pessoa ou de empresa.
- Escreva **sobre o que está salvo no repositório**, nunca de memória. Nenhum número sem fonte: cada número vem de tabela gerada (`latex/tcc_artigo/tabelas/`), de `resultados/` ou de registro em `docs/`. Anote a fonte de cada número do bloco no relatório do bloco (não no PDF).
- **Um bloco por vez; mostre o diff do bloco e espere o meu aval antes de seguir (D34).** Depois do aval: `make latex DOC=tcc_artigo` sem erro e um commit local (`git add` do `main.tex` e do que mudou, arquivo por arquivo, sem `-A`; mensagem terminada em `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`). O `AGENTS.md` com modificação pendente fica fora dos commits.
- Marcador pendente (`[a definir]`, `[a confirmar…]`, `[a levantar…]`, `[VERIFICAR]`) nunca fica visível no PDF e nunca é preenchido por conta própria: vira pergunta para mim.
- Tabela e figura geradas não se editam à mão. Se faltar algo numa tabela, pergunte (o conserto é no script, com aval).
- Não reabra ADR. Os ADRs existem só no disco e **o texto não os cita**: explique cada decisão no próprio texto.
- Os rótulos de teste e validação estão congelados. A classificação dos 18 erros é minha: use `dados/processados/anotacoes_erros_lora_pxp.csv`, `taxonomia_erros_lora_pxp.csv` e as tabelas do apêndice C como estão. Sete pares (taxonomia T9, "modelo correto, rótulo contestado") entram **só como limitação ou análise posterior**; nunca altere rótulo nem recalcule métrica principal.
- Skills: `escrita-tcc-resultados` e `abnt-latex` (carregue antes de editar), `verificacao-citacoes` para qualquer referência (nenhuma entrada nova sem fonte primária e sem aval) e `avaliacao-baselines` para métricas e comparações.

**Leia antes, nesta ordem**
1. `docs/plano_finalizacao_tcc_2026-12-07.md`: decisões D01 a D45, §3 (inventário por seção), §4 (triagem dos 46 achados: o texto abaixo diz em que bloco cada um se resolve) e as linhas de registro no fim (F0 a F3, pendências herdadas).
2. `CLAUDE.md` (seção "Fase final") e `AGENTS.md` §4.
3. O modelo do orientador, `modelo-academico/latex/tcc_artigo/main.tex` (somente leitura; copie a **forma**, nunca o conteúdo) e `.claude/skills/revisao-tcc/referencias/estrutura-e-profundidade.md` §1.
4. `docs/base_cronologica_projeto_2026-12-07.md` (mapa do texto; afirmação [R] ou [S] se reconfere na fonte primária antes de ir ao texto), `docs/registro_sessao_inferencia_local_2026-12-06.md` e `docs/registro_sessoes_luna_semtail_2026-12-06.md`.
5. `docs/fichas_referencias_2026-12-07.md` (fichas, frases da lacuna, o que não dizer) e `latex/tcc_artigo/referencias.bib` (31 entradas).
6. `latex/tcc_artigo/main.tex` atual (cerca de 11,8 mil palavras; é texto de proposta com resíduos) e `uv run python scripts/auditoria_tcc.py` para ver os 7 ERRO.

**Escopo do texto (decisões já tomadas)**
- Só **produto × produto**. Produto × dicionário, "um adaptador por tipo de par", `cod_padrao` e "dicionário canônico" **não aparecem**, nem como trabalho futuro (D04, D14). A adjudicação passa a ser "pelo autor". A classe `incerto` como terceira classe e a retomada de p×d ficam só no ADR e nas pendências, **fora do texto**.
- Esqueleto do modelo do orientador: Introdução (com subseção Objetivos); Fundamentação Teórica (técnicas, Métricas de Avaliação, Trabalhos Correlatos); Metodologia (as 6 subseções atuais mais "Inferência local e quantização", D16); Resultados e Discussão (Análise Exploratória e Discussão dos Resultados); Considerações Finais (objetivos retomados, contribuições, limitações, trabalhos futuros); Referências; Apêndices A (prompt), B (hiperparâmetros), C (os 18 erros). **Sem** Cronograma, Justificativa, lista de siglas, sumário nem listas de figuras (D05, D17, D31). Blocos `\begin{dica}` do modelo não ficam no PDF. Capa na forma do modelo, sem preâmbulo "Proposta" (D07).
- Objetivos: só os cumpridos; o que não foi feito vira limitação nas Considerações Finais (D23). Sigla definida no primeiro uso. Voz impessoal; travessão com parcimônia; explicação mínima no corpo e o detalhe em apêndice (D29). Resumo de 150 a 250 palavras, palavras-chave separadas por ponto, abstract em inglês (D28). Sem declaração de uso de IA no texto de hoje (D30).
- Sem limite de páginas (D19). Estimativa: cerca de 55 páginas.

**Pontos que não podem errar (herdados das fases anteriores)**
- **ADR no texto:** o `main.tex` cita ADR em 4 pontos (linhas ~291, 424, 463 e 557 na data): reescreva cada uma explicando a decisão no próprio texto.
- **Tabelas de EDA:** remova `tab_cronograma_execucao`; as citações a `tab_comprimento_descricoes` e `tab_vocabulario` com texto sobre o dicionário são reescritas para só PDV. A EDA é só do PDV (D13).
- **Tabelas novas:** cite `tab_inferencia_local_pxp` (explique "Trocas" e "Aceit.") e `tab_custo_computacional_pxp`. O tempo da plataforma é duração do envio ao término, **com fila**, não tempo de GPU.
- **Custo:** não há dólar de GPU. Para o Luna, preço de lista da API da OpenAI (0,10 de entrada e 0,50 de saída por milhão de tokens, Standard), com a nota de que é preço de lista e o faturamento real do Azure pode diferir. O 1,10/6,60 está descartado. Nota curta sobre o HTTP 429 do Luna (D24).
- **TAIL:** cite o artigo dos anais da WESAAC (`lira2026tail`). O texto **separa** a descrição do artigo (e-commerce, 1.200 pares, zero-shot com LLMs) do recorte de 30 positivos usado no TCC, que é exploratório e de outro domínio, e nunca é rótulo de treino.
- **Lacuna e STEPMatch:** use as frases da ficha 16 e a lista do que não dizer. **O STEPMatch também treina com rótulos em português**; nunca escreva que o nosso diferencial é "fine-tuning supervisionado com rótulos em português". As diferenças sustentadas são: BERT multilíngue contra modelo generativo pequeno com LoRA; rótulos por GTIN e busca BM25 contra anotação manual com teste padrão-ouro; notas fiscais de um estado brasileiro contra PDV de supermercado; record linkage contra decisão par a par. Evite "pioneiro", "inédito", "não existe". Diga "nas bases e termos consultados".
- **Quantização:** o método foi afim, só dos pesos, em MLX, grupos de 64, sem calibração; cite Jacob et al. como a ficha indica. Não cite QLoRA nem LLM.int8. Resultado: L1 reproduz o L0, M8 aceitável, M4 não (critérios do pré-registro de 06/12).
- **Referências novas** (15 + STEPMatch) estão no `.bib` e todas devem receber `\cite` no ponto que a ficha indica (o auditor hoje as marca como não citadas). Não acrescente entrada sem aval. Três `bib-sem-paginas` (Vaswani, Hu, Wei) estão aceitos.
- **Publicação (PUB):** modelo no Hugging Face e código no GitHub/Zenodo **ainda não existem**. Não escreva URL ou DOI inventado; deixe a frase de reprodutibilidade **sem o link** e liste, no relatório do bloco, exatamente o que falta (URL do modelo e DOI do conceito do Zenodo, D45) para eu preencher quando existirem. Isso **não pode ficar visível como marcador no PDF**: se os links não existirem até o fechamento, a frase sai pronta sem eles e eu decido.
- **Números que não podem vir de memória:** F1 do LoRA 0,846 [0,678; 0,957] no teste de 290 pares, limiar 0,890625, Luna 0,845, zero-shot 0,477, léxicos 0,427 a 0,478, ablação sem TAIL 0,896 (empate), TAIL externa 0,318 e a inferência local conforme as tabelas: **confira cada um na tabela ou no CSV antes de escrever**; se algum divergir, pare e me avise.

**Blocos, nesta ordem (a ordem difere do plano para o texto ficar coerente; aval a cada um)**
- **B1 Esqueleto:** capa, pré-textuais sem lista de siglas, seções vazias na ordem do modelo, remoção do Cronograma, da Justificativa, da seção Trabalhos Futuros e das dicas comentadas. Compila. (Achados 39 e 41.)
- **B2 Metodologia:** dados e ground truth (treino, teste de 300 para 290, reteste com desvio, adjudicação pelo autor, 99/100 da primeira passada), formulação e modelo (SFT A/B, score por 64 amostras, Qwen3.5-2B, LoRA), blocagem só p×p, baselines e avaliação (lexicais, zero-shot, Luna, métricas ponderadas, McNemar), pipeline progressivo, inferência local e quantização, reprodutibilidade (pretérito, seed, shas, congelamentos). (Achados 8, 9, 11, 13, 18, 20, 36 e 38.)
- **B3 Resultados e Discussão (resultados):** Análise Exploratória (só PDV), treino e TAIL (achados 10, 12, 16, 17 e 18; atenção à linha ~426), ablação sem TAIL, análise de erro sobre a taxonomia manual, custo, inferência local. (Achados 10, 12, 14, 15, 16 e 17.)
- **B4 Discussão dos Resultados, Ameaças à validade e Considerações Finais:** síntese e literatura; vazamento, B2/triagem, custo; sem p×d; objetivos e veredito, contribuições, limitações (inclui os 7 pares T9 e os limites do teste de 290), trabalhos futuros que **não** sejam p×d nem `incerto`. (Achados 20, 22, 35 e 36.)
- **B5 Fundamentação Teórica:** uma referência por técnica, métricas, Trabalhos Correlatos com a TAIL e o STEPMatch e a lacuna. (Achados 23 e 24.)
- **B6 Introdução e Objetivos:** funil do modelo, relevância e lacuna (as frases cautelosas da ficha), objetivos só cumpridos. (Achados 22 e 24.)
- **B7 Resumo, Abstract e Apêndices A, B, C:** por último, com os números já conferidos; apêndice A o template do prompt, B os hiperparâmetros do YAML, C as tabelas do 06 (taxonomia e exemplos dos 18 erros) já geradas.

**Critério de saída da F4**
- Cada bloco com o meu aval e commit local. `make latex` compila. Nenhum `ADR-` no `main.tex`, nenhum `dicion` fora de apêndice histórico (idealmente zero), nenhum marcador pendente.
- No fim: lista de commits, a lista de números e fontes por bloco, o que ficou sem link ou sem verificação (URL do modelo, DOI do Zenodo, os dois nomes de autor do STEPMatch no PDF), e o `git status`. **Não** faça F5 em diante sem eu pedir (`make auditar-tcc` com zero ERRO é a F5).

**Pergunte-me, não decida:** qualquer número que não bata; classificação de erro; escopo (o que cortar se o tempo apertar, menu na seção 7 do plano); se um trecho de resultado deve virar limitação; e qualquer referência nova.
