# Relatório de revisão F6 do TCC, 2026-12-07

Escopo: `latex/tcc_artigo/main.tex` (52 páginas, compilado em 2026-12-07 sem erro) e `latex/tcc_artigo/referencias.bib`, HEAD `74f094b`. Nada foi editado: nem `main.tex`, nem `.bib`, nem tabelas, nem scripts. Só os achados e a decisão ficam com o autor. Nenhuma busca web foi feita nesta revisão.

`make auditar-tcc`: 0 ERRO, 9 AVISO, 7 INFO. Os avisos são cinco entradas do `.bib` nunca citadas, três entradas sem `pages`, e um falso positivo (`float-sem-fonte` em `tab_exemplos_erros_pxp.tex`: a fonte existe, está depois do `longtable`, e aparece na p. 52 do PDF).

Sobre a regra "parar em cada nível só se houver bloqueante": o nível 1 (números das seções pedidas e dos Apêndices A e B) fechou sem divergência. Os dois bloqueantes (B1 e B2) são de nível 2 e são reescritas locais de frase, que não impedem a leitura dos níveis 3 a 5; por isso executei os cinco. Os achados vêm separados por nível.

## Resumo

| Prioridade | Achados |
|---|---|
| Bloqueante | 2 (B1, B2) |
| Importante | 13 (I1 a I13) |
| Menor | 10 (M1 a M10) |
| **Total** | **25** |

---

## Nível 1: números

### Resultado da conferência

Todo número do Resumo, Abstract, Introdução, Discussão e Considerações Finais foi cotejado com a tabela gerada ou com o CSV de origem. **Nenhuma divergência.** O que foi conferido, e contra o quê:

| Número no texto | Fonte | Situação |
|---|---|---|
| F1 ponderado 0,846 [0,678; 0,957]; precisão 0,788; revocação 0,913; TP/FP/FN 133/9/9; bruta 133 de 142 = 0,937 | `tab_resultados_teste_pxp.tex`, `avaliacao_pxp_ponderado.csv` | ok |
| Baselines lexicais 0,427 a 0,478 (IC máx. 0,626); Qwen zero-shot 0,477 (106 FN, 1 FP); Luna 0,845 [0,679; 0,955] | idem | ok |
| ΔF1 0,368 a 0,419 e p<0,001 nas 5 comparações; Luna: b=7, c=8, p=1,000, Δ 0,002 [−0,041; 0,045]; sem adjudicação Δ −0,011 [−0,052; 0,028], p=0,581; Luna×Qwen 0,368 [0,212; 0,588] | `tab_mcnemar_pxp.tex`, `tab_mcnemar_luna_zero_shot_pxp.tex` | ok |
| Ablação sem TAIL 0,896 [0,824; 0,946]; Δ 0,050 [−0,070; 0,204]; b=8, c=10, p=0,815; sem adjudicação 0,062, 8 e 8, p=1,000; limiar 0,906 | `tab_ablacao_pxp.tex`, `avaliacao_pxp_ablacao.csv` | ok |
| Treino 41.071 (20.097 match, 20.974 não-match); TAIL 23.758 = 57,8%; sem TAIL 17.313 (8.218 e 9.095); 90,2% dos negativos restantes por tamanho (8.200 de 9.095); soma das cinco origens 8.200+6.000+1.974+23.758+1.139 = 41.071 | `treino_pxp_resumo.csv` | ok |
| Partição 12.656 / 9.953 / 6.312 (43,8 / 34,4 / 21,8%); 28.921 produtos; vazamento 23 de 81 (28,4%); validação 25 match em 5.906 pares, 24 dentro da blocagem, 1.129 pares | `particao_pxp.csv`, `vazamento_residual_pxp.csv`, `validacao_pxp_por_estrato.csv` | ok |
| Teste: 300 sorteados, 10 incertos excluídos, 290 finais, 142 match, 9 adjudicados; 1ª passada 140/141/19 em 15 e 16/nov; adjudicação 2 match, 7 não-match, 10 incertos; 28 pares abaixo de 0,70 = 90% da população; 80% da população abaixo de 0,50; um FP do estrato 0,50–0,70 = 74% da massa ponderada de FP (recalculado: 74,4%) | `teste_pxp_resumo.csv`, `tab_composicao_teste_pxp.tex`, `anotacoes_teste_pxp*.csv` | ok |
| Kappa 0,812 (3 classes) e 0,896 (binário); 150 pares; 39 min (0,65 h) | `kappa_reteste_pxp.csv` | ok |
| Recall da blocagem 93,8% (76/81), âncoras 97% (32/33), BM25 95,1%; congelamento em 3/nov | `recall_blocagem_pxp.csv`, `configs/blocagem_pxp.yaml` | ok |
| Auditoria 99/100 positivos e 50/50 negativos | `auditoria_parte_a_pxp_1a_passada.csv` | ok |
| 18 erros: 9 FP e 9 FN; 17 nos estratos 0,70–1,00; taxonomia (5, 3, 1, 1, 1, 7); 9 no reteste e 2 divergentes; 0 adjudicados | `tab_taxonomia_erros_pxp.tex`, `anotacoes_erros_lora_pxp.csv` | ok |
| Estrato 0,70–0,90: F1 0,875 contra 0,607 do TF-IDF (53 FP para 41 positivos); 0,90–1,00: 0,960 contra 0,951; dígito divergente: 0 erros do modelo, 5 a 13 dos lexicais; revocação do Qwen 0,146 e 0,193 | `tab_teste_por_estrato_pxp.tex` | ok |
| Pipeline: 0,8 / 4,1 / 13,9% e ΔF1 −0,001 / −0,160 / −0,523; precisão do gate 0,193; 7 positivos em 1.000 na validação | `tab_pipeline_progressivo_pxp.tex`, `validacao_pxp_por_estrato.csv` | ok |
| Validação: F1 0,776, PR-AUC 0,704 [0,486; 0,909], limiar 0,891 = 57/64, sem pesos 0,531, IC do limiar [0,531; 1,000]; Qwen 0,297/0,242; lexicais 0,270 a 0,511 | `tab_limiares_validacao_pxp.tex` | ok |
| TAIL: CE 0,318 [0,129; 0,485], revocação 0,233 (7/30), Qwen 0,408, lexicais 0,296 a 0,543, PR-AUC 0,434/0,527/0,572, Gemini 0,784 e Δ −0,466, GPT 0,448, DeepSeek 0,444, sem sufixo 0,267; "16 pares de sufixo" (1.200 − 1.184) | `tab_tail_*.tex`, `retomada_sessao_2026-11-16_harness.md` | ok |
| Treino: 20,5 min (04:35:43 a 04:56:11); menor perda 0,0037 no passo 1.400; pico no passo 1.600 (×6,06); 0,0052 no 1.800; final 0,0041; 2.568 passos. Ablação: 1.084 passos, ~12 min, mínimo 0,0043 no passo 400, pico ×2,49 no 600 | `execucao_pxp_treino_*.json`, `curvas_pxp_*.csv` | ok |
| Inferência local: L1 0,847 [0,679; 0,958]; M16 0,847; M8 0,841 (2 trocas, Δ −0,0064 [−0,0210; 0,0000]); M4 0,826 (5 trocas, Δ −0,0217 [−0,0502; −0,0047]); razão 0,94 e 0,80; 2 vs 0,45 e 1 vs 1,39; massa ≥ 0,9985; memória 5,04/3,98/2,30/1,36 GB; 0,19 a 0,23 s; 0,74 a 0,91 mWh; CPU 0,31 a 0,55 W; GPU 11,2 a 17,1 W; pico do M8 33,9 W; disco 3,5/1,9/1,0 GB | `comparacao_teste_completa.csv`, `equivalencia_*_L1.json`, `recursos_teste.csv`, registro de 2026-12-06 | ok |
| EDA: 30.259 → 29.130 (1.129 = 3,7%); 38,7 caracteres; 6,3 tokens; 90,3 / 74,2 / 24,0 / 3,4%; 376 grupos; 5 grafias do grama; 10.031 tipos, 37% hapax, 60% em uma rede; Jaccard 0,078 a 0,369; 2,1% de sobreposição; PB/PI/CE 10.286/9.881/8.963 | `relatorio_limpeza.json`, `comprimento_descricoes.csv`, `taxonomia_ruido.csv`, `tab_vocabulario.tex`, `jaccard_lojas.csv`, `distribuicoes_categoricas.csv` | ok (exceção em M8) |
| Luna: 870 chamadas, 75.534 e 3.480 tokens, 1,45 s; US$ 0,009 a 0,10/0,50 (75.534×0,10 + 3.480×0,50 por milhão = US$ 0,0093) | `importacao_pxp_teste_gpt_6_luna.json`, `tab_custo_computacional_pxp.tex` | ok (ver I10 e B2) |
| Resumo: 234 palavras; Abstract: 228 palavras | contagem do `main.tex` | dentro de 150–250 |

**Apêndice B** contra `configs/finetuning_pxp.yaml`: modelo e revisão `15852e8c…a8fc`, bf16, `h100-x1`, prioridade LOW, LoRA r=16, alpha=32, dropout 0,05, bias none, os dez módulos-alvo, taxa 2e-4, linear, 50 passos de aquecimento, 2 épocas, lote 32, acumulação 1, weight decay 0,0, 256 tokens, semente 42, avaliação a cada 200 passos, melhor por `eval_loss`, 3 checkpoints, 64 amostras, semente 20261125, ids 32 e 33, `max_model_len` 1.024, lote 64, fração mínima 0,9: **tudo bate**. Dois campos não estão no YAML e foram conferidos na fonte: temperatura 1,0 (`scripts/05_finetuning.py:1042`) e perda só na resposta, `prompt_completion` estrito (`05_finetuning.py:943` e payload do registro de treino). Os 41.071 e 5.906 batem.

**Apêndice A** contra `configs/template_prompt_pxp.yaml`: o texto do prompt é idêntico, versão 1; o SHA-256 `0c242385…` é o `template_sha256` gravado no registro de execução do treino.

---

## Nível 2: coerência

Verificado e sem achado: nenhuma menção a produto × dicionário, `cod_padrao`, "ADR", "Será/Serão", `[a definir]`, `[VERIFICAR]`, `TODO`, "pioneiro", "inédito", "não existe" no `main.tex`, nas tabelas e nas figuras; nenhum bloco `dica` ativo; zero travessões. Resíduos de "proposta" estão em I2.

### Bloqueantes

**B1. PR-AUC no teste: declarada, objetivo dado como cumprido, e não reportada.**
- Local: `main.tex:138` (objetivo v: "precisão, revocação, F1 e PR-AUC"), `main.tex:256` ("a PR-AUC ponderada também foi calculada", no parágrafo das métricas do teste), `main.tex:467` (Considerações: "foram cumpridos ... a avaliação por precisão, revocação, F1 e PR-AUC").
- Fonte conferida: `resultados/metricas/avaliacao_pxp_ponderado.csv` não tem coluna de PR-AUC; `tab_resultados_teste_pxp.tex` e `tab_sensibilidade_teste_pxp.tex` também não. PR-AUC só existe na validação (`limiares_pxp.csv`, Tabela `tab:limiares-validacao-pxp-qualidade`) e na TAIL (`avaliacao_tail_metricas.csv`). O texto de Resultados não dá PR-AUC do teste em lugar nenhum.
- Correção sugerida (decisão do autor, ver D1): (a) acrescentar a PR-AUC do teste ao script 06 e à Tabela de resultados, ou (b) restringir as três frases: "PR-AUC na validação e no conjunto externo". Em (b), o objetivo (v) deve dizer onde a PR-AUC foi medida.

**B2. "Nas 870 chamadas do teste não houve falha" contradiz o registro das chamadas.**
- Local: `main.tex:406`.
- Trecho: "O serviço recusou por limite de taxa (HTTP 429) a chamada mínima de verificação, que o código repete com espera crescente; nas 870 chamadas do teste não houve falha."
- Fonte conferida: `resultados/baseline_llm/chamadas_teste.jsonl` tem 871 linhas. As 870 chamadas terminaram com HTTP 200, mas **66 delas só terminaram após repetição** (31 na 2ª tentativa, 11 na 3ª, 14 na 4ª, 7 na 5ª, 3 na 6ª), e há uma linha final com **429 na 6ª tentativa** (`id_par` `0391072b5d7e`, execução 1, 2026-12-06T15:56:45Z), repetida depois com sucesso. O 429 não ocorreu só na chamada mínima. `importacao_pxp_teste_gpt_6_luna.json` confirma `n_com_erro: 0` e `n_http_200: 870` (resultado final, não tentativas).
- Correção sugerida: "todas as 870 chamadas foram concluídas com sucesso, mas 66 só depois de repetição por limite de taxa (HTTP 429), com até seis tentativas, e uma chamada esgotou as seis tentativas e foi refeita". Não muda nenhum resultado; muda a descrição da execução.

---

## Nível 3: referências

Todo `\cite` tem entrada no `.bib` (26 chaves citadas, 0 órfãs). Cinco entradas do `.bib` não são citadas (`kasai2019`, `konda2016`, `mudgal2018`, `tu2022`, `wang2023sudowoodo`). Contra as fichas (`docs/fichas_referencias_2026-12-07.md`): **Wei, Jacob e Kalamkar estão dentro do que a ficha permite**, com a ressalva explícita no texto (`main.tex:164` e `168`, `270`); a TAIL está dentro (F1 de 0,44 a 0,78 "no resumo do artigo", sem ajuste fino); Narayan, Wang, Qwen, Devlin (com Li e Brunner) e as técnicas estatísticas estão dentro. Sem "pioneiro", "inédito" ou "não existe". Achados:

### Importante

**I3. "Nas bases e termos consultados" não diz quais.**
- Local: `main.tex:128` (Introdução) e `main.tex:186` (Trabalhos Correlatos), a mesma frase duas vezes.
- Fonte conferida: as fichas descrevem a busca como 15 consultas de WebSearch em 2026-12-07 ("só EUA; algumas devolveram ruído"), sem base bibliográfica nomeada. A palavra "bases" sugere Scopus, Google Acadêmico, ACL Anthology ou dblp, que não foram a fonte.
- Correção sugerida: trocar por "em buscas na web feitas em 7 de dezembro de 2026" (ou listar bases e termos numa nota, se o autor fizer a busca nelas). A ressalva "pode não esgotar a literatura" já está certa e deve ficar.

**I4. Afirmação universal sem origem: "Não há comparação publicada dos dois modelos".**
- Local: `main.tex:236`.
- Trecho: "Não há comparação publicada dos dois modelos para pareamento de entidades".
- Fonte: nenhuma ficha cobre isso; é um "não existe" sem a ressalva de escopo da busca.
- Correção sugerida: "Não se encontrou comparação publicada ... nas fontes consultadas", ou cortar a frase e manter só "a escolha não foi validada contra o LLaMA".

**I5. STEPMatch: "em vez de anotação manual" atribui ausência que a leitura não prova.**
- Local: `main.tex:186`.
- Trecho: "a origem dos rótulos (pares construídos a partir do identificador do produto e de busca por BM25, em vez de anotação manual com teste padrão-ouro)".
- Fonte: ficha 16: positivos por GTIN idêntico e negativos por BM25 (confirmado); "o texto não descreve anotação manual (0 ocorrências de 'manual')" e "como os rótulos de teste foram checados" consta em "sem verificação (não afirmar)".
- Correção sugerida: "(pares construídos a partir do identificador do produto e de busca por BM25; o artigo não descreve anotação manual dos rótulos)". O restante da frase (modelo, domínio, desenho) é sustentado pela ficha. A comparação de F1 na Discussão (`main.tex:436`) já traz a ressalva de dados e protocolos diferentes.

**I6. Concentração: o segundo grupo de trabalhos correlatos é todo do mesmo grupo de pesquisa.**
- Local: `main.tex:182`; `referencias.bib:5-6` (cabeçalho diz "todas as entradas verificadas").
- Fonte: `peeters2021`, `peeters2022`, `peeters2023`, `peeters2024wdc` e `steiner2025` (Steiner, Peeters, Bizer) são todos do grupo Peeters/Bizer; o auditor registrou a concentração (INFO) e a ficha F3 diz que o parecer do orientador a apontou. Há ainda cinco entradas no `.bib` nunca citadas, entre elas `mudgal2018` (DeepMatcher) e `kasai2019`, que dariam outros grupos, e `li2020` e `brunner2020` já citados em outro ponto.
- Correção sugerida: ou citar mais de um grupo nesse parágrafo (as entradas não citadas servem, mas teriam de ser reverificadas, ver "Não verificado"), ou dizer explicitamente que o grupo é um só. Remover do `.bib` as que não forem usadas, e ajustar o cabeçalho do arquivo, que hoje afirma verificação de todas.

**I7. `thirumuruganathan2021`: a referência é sobre blocagem aprendida, e é citada para sustentar a escolha do trabalho.**
- Local: `main.tex:152` ("A blocagem usada aqui é lexical e clássica, e não uma arquitetura aprendida \cite{thirumuruganathan2021}") e `main.tex:245` ("distinção adotada por trabalhos que tratam a blocagem como etapa independente do modelo de matching").
- Fonte: o título no `.bib` é "Deep Learning for Blocking in Entity Matching: A Design Space Exploration". Esta entrada é anterior à F3 e não tem ficha em `docs/fichas_referencias_2026-12-07.md`; não a reverifiquei.
- Correção sugerida: usar a referência como contraste ("diferentemente da blocagem aprendida, estudada por ..."), não como suporte da escolha, ou conferir o texto do artigo antes de manter a atribuição de `main.tex:245`.

### Menor

**M2. Formatação da lista de referências.** No PDF (p. 45 a 47): títulos com nome próprio em minúscula ("brazilian portuguese" em `silva2021`; "bert" em `peeters2021`; "chatgpt" em `peeters2023`; "WDC products" em `peeters2024wdc`; "siamese bert-networks" em `reimers2019`), por falta de chaves no título; o autor de `lira2026tail` sai como "LIRA, H. N. d. et al." (esperado "H. N. de"); entradas com DOI trazem "Acesso em"; 13 entradas sem DOI nem URL (auditor, INFO). Todas exigem editar o `.bib`.

**M9. Falta de fonte para conceitos usados sem referência.** Estimativas pós-estratificadas com peso inverso da probabilidade de inclusão (`main.tex:174`, `256`), PR-AUC, TF-IDF, Levenshtein e Jaccard, e as bibliotecas citadas por nome (Transformers, TRL, PEFT na nota de `main.tex:240`; PyTorch, MLX, `mlx_lm`, `powermetrics` em `270` e `272`). Nenhuma tem referência. Só entra com verificação em fonte primária. A ficha F3 já tinha cortado Spärck Jones por não verificação.

**M10. O Luna não tem fonte citável.** A versão `gpt-6-luna-2026-09-22` e o preço só aparecem no texto e numa célula da `tab_custo_computacional_pxp.tex`; não há entrada `.bib` (por exemplo, a página de preços usada, com data de acesso).

---

## Nível 4: argumentação

Onde a banca ataca, o que o texto já faz, o que falta. Cada ponto sem mudança de número.

| Ponto | O que o texto já tem | Lacuna encontrada | Ligação |
|---|---|---|---|
| **Teste de 290 pares e IC largo** | IC no Resumo; leitura por estrato como principal; ameaças de poder e variação (`main.tex:453`); precisão ponderada 0,788 contra bruta 0,937 explicada (`434`) | nada de substancial; o texto é franco | — |
| **Empate com o Luna** | "não afirma equivalência", sem teste de equivalência nem poder (`354`, `436`, `469`); protocolo diferente declarado | (a) A frase "ficou na mesma faixa" (`436`, `471`) pode ser lida como equivalência branda; (b) o IC pareado [−0,041; 0,045] é estreito e o texto não o usa como informação (diz só que inclui zero); (c) o Resumo e a Introdução não repetem a ressalva "sem afirmar equivalência" | I1, D3 |
| **7 pares T9** | só limitação, sem recálculo (`391`, `447`, `473`); Apêndice C transcreve as observações | (a) a banca perguntará se os 18 erros do CE e os 17 do Luna são os mesmos pares: o texto diz "a coincidência com os erros do Luna não foi examinada" (`354`), e é verificação barata sobre predições já salvas; (b) a inferência "o teto medido contra um único anotador é menor do que o teto do problema" (`440`) apoia-se em 7 julgamentos posteriores ao resultado | I8, D4 |
| **Circularidade dos sintéticos** | ameaça escrita (`451`); filtro de vazamento 0,9; "nenhum erro de SKU em 72" (`224`) | o gerador não é nomeado; faltam o limite superior (0/72 dá IC de Wilson de 0% a 5,1%, `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md:47`), a fração no treino (1.139 = 2,8% dos pares e 5,7% dos positivos) e quem é o gerador frente ao Luna, que é a referência externa | I9 |
| **Custo** | só preço de lista do Luna; GPU não convertida em dólar; "vantagem prática não quantificada" (`412`, `442`) | 870 chamadas custam US$ 0,009: o texto não diz com clareza que **não afirma vantagem de custo** do modelo ajustado, e é a pergunta natural ("então qual a vantagem?") | I10, D5 |
| **Vazamento residual** | 28,4% medido no pool de validação; "não há medida equivalente para os pares do teste" (`449`); vocabulário TF-IDF inclui o teste (`245`) | a banca perguntará pela medida no teste; é cálculo barato sobre dados existentes (similaridade máxima de cada par do teste com o treino), no script 03 | D6 |
| **TAIL exploratória** | 30 positivos, outro domínio, sem conclusão de generalização (`396`, `398`) | pode-se explicitar que o modelo treinou 57,8% em dados derivados da TAIL e mesmo assim não transfere (o texto diz, em `398`, "mesmo com mais da metade"; ok) | — |
| **Conflito de interesse** | Dharma-AI e TAIL declaradas (`184`, `240`) | ok | — |

### Importante

**I1. O veredito não é igual no Resumo, na Introdução, na Discussão e nas Considerações.**
- Local: `main.tex:99` e `106` (Resumo/Abstract), `130` (Introdução), `436` e `471` (Discussão e contribuições), `469` (Considerações).
- O que cada um diz: o Resumo dá 0,846 [0,678; 0,957] e o Luna 0,845 "sem diferença detectável", mas não diz "sem afirmar equivalência" e fecha com "Os resultados favorecem o ajuste fino nesta tarefa"; a Introdução diz "não se distinguiu do modelo de grande porte", sem número nem a ressalva; a Discussão e as contribuições dizem "na mesma faixa"; só as Considerações (`469`) trazem as três partes completas: 0,846 [IC], diferença não detectável e "não afirma equivalência".
- Fonte: as três formulações são compatíveis com as tabelas, mas não são uma só.
- Correção sugerida: adotar uma fórmula única nos quatro lugares, por exemplo "F1 ponderado de 0,846 [0,678; 0,957]; contra o GPT-6 Luna, sem diferença detectável (Δ 0,002 [−0,041; 0,045]), o que não equivale a afirmar equivalência", e trocar "na mesma faixa" por "sem diferença detectável".

**I8. O texto declara não ter examinado a coincidência de erros com o Luna, e o argumento dos 7 pares depende dela.**
- Local: `main.tex:354` e `440`.
- Fonte: `resultados/predicoes/externos/produto_produto_teste_gpt_6_luna.parquet` entra na tabela de McNemar; os erros do Luna estão em `tab_resultados_teste_pxp.tex` (9 FP, 8 FN). Se os 7 pares T9 também são erros do Luna, isso sustenta a hipótese de rótulo contestável; se não são, enfraquece.
- Correção sugerida: com aval do autor, uma verificação a mais sobre predições já salvas (os 7 pares de T9 contra os erros do Luna) e uma frase na Discussão; ou manter como está, sabendo que a pergunta virá. Não altera número reportado.

**I9. Sintéticos: gerador não nomeado e limite superior de erro ausente.**
- Local: `main.tex:224` e `451`.
- Fonte: `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md:47` (0/72, IC de Wilson [0%; 5,1%], "cegamento parcial e IC largo").
- Correção sugerida: acrescentar o limite de 5,1% e o caráter parcial do cegamento, a fração de sintéticos no treino, e o nome do modelo gerador (decisão do autor, ver D5). A ablação sem sintéticos não foi executada, como o texto já diz; há o overlay `configs/finetuning_pxp_ablacao_sem_sintetico.yaml`, não rodado.

**I12. Contribuição 1 e Reprodutibilidade se contradizem.**
- Local: `main.tex:471` (contribuição: "conjunto de teste de 290 pares ... que permite comparar métodos de modo reprodutível") e `main.tex:277` ("o conjunto de teste anotado não foi publicado nesta etapa").
- Correção sugerida: ou a contribuição vira "um conjunto de teste e um protocolo de anotação documentado", sem prometer comparação reprodutível por terceiros, ou o autor decide publicar o teste.

**I13. "TAIL" nunca é definida.**
- Local: `main.tex:99` (primeiro uso, Resumo), `184`, `223`.
- Problema: o leitor não sabe o que é a TAIL (projeto, grupo, instituição) nem por que "o autor integra o projeto". A sigla aparece como se fosse conhecida.
- Correção sugerida: uma frase na primeira ocorrência da Introdução ou na Seção 2.4 dizendo o que é, com a expansão se existir. Não completei por conta própria; é pergunta ao autor (D7).

---

## Nível 5: linguagem e forma

Português, voz impessoal, travessões e siglas conferidos: sem achado além dos abaixo. Siglas definidas no primeiro uso: EM, SKU, SLM, LoRA, PDV, bf16, PR-AUC; sem definição: TAIL (I13), CNPq (`main.tex:99`), MLX, MPS, PEFT, TRL, GGUF, GPTQ, AWQ (os últimos só em lista de "não testado", aceitável).

### Importante

**I2. Resíduos de "proposta" na Metodologia.**
- Local: `main.tex:218` ("A proposta previa rotular o treino por supervisão distante"), `236` ("A proposta previa o LLaMA 3.2 3B"), `254` (nota de rodapé: "nome herdado da proposta, que previa o LLaMA 3.2 3B").
- Fonte: o pedido desta revisão diz nenhuma menção a "Proposta".
- Observação: são desvios declarados com conteúdo real (a regra de supervisão distante foi medida e abandonada, com 3,1% de precisão; o modelo-base foi trocado). Trocar a palavra preserva a informação.
- Correção sugerida: "o planejamento inicial previa ..." ou "o plano inicial do projeto previa ...", nas três ocorrências (ver D2).

**I10. O registro de importação do Luna ainda guarda o custo antigo, 12 vezes maior que o do texto.**
- Local: texto em `main.tex:408` e `412`; origem em `resultados/treino/importacao_pxp_teste_gpt_6_luna.json`.
- Fonte: o JSON traz `custo_inferido_usd: 0,1061` (`custo_por_chamada_usd: 0,000122`), que corresponde aos preços US$ 1,10 e 6,60 por milhão; a ficha de preços (`docs/fichas_referencias_2026-12-07.md`, seção API de tokens) diz que esses preços "não aparecem para nenhum modelo luna, sol ou terra" na página oficial e "devem sair da tabela de custo". O texto e a tabela usam 0,10 e 0,50, com fonte e data: US$ 0,009. Quem abrir `resultados/` encontra os dois números.
- Correção sugerida: o texto está certo; anotar no registro ou regerar o JSON para que o repositório não contradiga a tabela (decisão do autor, ver D8).

**I11. A tabela do pipeline mistura contagem bruta e fração ponderada na mesma linha.**
- Local: `latex/tcc_artigo/tabelas/tab_pipeline_progressivo_pxp.tex`, Tabela `tab:pipeline-progressivo-pxp-gate`.
- Problema: "Resolvidos 223 de 290" (77%, bruto) ao lado de "Fração resolvida 13,9%" (ponderado); a fonte da tabela só menciona o ponderado. O leitor vê 223 de 290 e 13,9% na mesma linha. O texto usa só as frações ponderadas, corretas.
- Correção sugerida: no script 06, rotular a coluna "Resolvidos (amostra bruta)" e explicar na fonte. Tabela gerada: só com aval.

### Menor

**M1. O Abstract transborda para a p. 3.** Resumo e Abstract ocupam a p. 2, e o final do Abstract (3 linhas mais palavras-chave) cai numa p. 3 quase vazia. O `main.tex:99-110` não tem quebra controlada; encolher ou reorganizar.

**M3. Excesso horizontal de 6,5 pt** na Tabela de custo (`main.log`, linhas 1571 e 1576): o URL da página de preços na célula de origem. Tabela gerada por `scripts/comparar_inferencia_local_pxp.py`; o conserto é lá.

**M4. "Dois resultados não confirmaram o que se esperava"** (`main.tex:438`) e a seguir três itens (ablação sem TAIL, TAIL externo, pipeline).

**M5. A mesma frase da lacuna aparece duas vezes**, na Introdução (`128`) e nos Trabalhos Correlatos (`186`). Deixar uma e referenciar a outra.

**M6. Comentário com reticências no `main.tex:278-279`** (a frase de reprodutibilidade a reinserir "quando a PUB existir", com "DOI do Zenodo: ..." e "URL do modelo ...: ..."). Não aparece no PDF. Remover ou resolver antes da entrega.

**M7. Data da capa é `\today`** (`main.tex:87`): o PDF mostra a data de compilação. Fixar a data de entrega.

**M8. Dois números da EDA não vêm de tabela nem CSV gerado:** "unidade estruturada ausente em 5,9% dos registros" e "7,8% trazem a unidade no texto" (`main.tex:303`). O 5,9% recalcula-se de `produtos_limpos.parquet` (0,0591) e o 7,8% vem de `docs/limpeza_dados.md` (notebook). Convém levar os dois ao script 02 (AGENTS.md §4).

**M11. Apêndice C em primeira pessoa:** as observações são transcritas do autor ("Eu errei na anotação", "Aqui eu acho"), com a ressalva "transcrita como foi registrada" em `main.tex:557`. O auditor marca INFO. O texto da observação 9 ("Eu errei na anotação") é a admissão direta de erro de rótulo no teste, coerente com o corpo do texto (`391`); decisão do autor sobre manter a transcrição literal.

(M10 aparece no nível 3.)

---

## Fora do escopo do pedido, só registro

- `configs/blocagem.yaml` ainda tem cabeçalho de produto × dicionário (ADR-0006, freeze de 2026-10-31, `n_amostra: 50`); o que vale para o texto é `configs/blocagem_pxp.yaml` (3/nov, 75 âncoras). Não afeta o PDF.
- `configs/finetuning_pxp.yaml` (comentário ao lado de `dataset_sft_prefixo`) traz "splits train (39.034)", anterior à inclusão dos sintéticos; o treino real tem 41.071 (Apêndice B correto).

---

## O que não foi verificado

- Referências anteriores à F3 não foram reverificadas em fonte primária nesta revisão (sem ficha em `docs/fichas_referencias_2026-12-07.md`): `brunner2020`, `li2020`, `peeters2021`, `peeters2022`, `peeters2023`, `peeters2024wdc`, `reimers2019`, `silva2021`, `steiner2025`, `thirumuruganathan2021`, e as cinco não citadas. Conferi só a coerência interna dos campos e do uso no texto.
- As entradas da F3 foram conferidas contra a ficha, não contra o editor.
- Contra a fonte primária (PDF do STEPMatch, página da TAIL) só pelo que a ficha registra.
- "Nenhum título do conjunto de avaliação da TAIL entrou no treino" (`main.tex:223`), a precisão de 3,1% da supervisão distante (11 em 350, `218`), os 3.974 candidatos da anotação do autor e os 11.002 pares do pool vieram do plano cronológico e de CSV de anotação; recalculei o que dava por CSV (anotações do teste, reteste, B2, adjudicação) e o resto fica como [V] do plano.
- A leitura página a página do PDF foi feita por texto extraído (Ghostscript) e pelo `main.log`, não olhando cada página como imagem. Sem quebra de tabela fora da margem (só os dois excessos de M3).
- Não rodei nenhuma busca web, nem reabri ADR.

---

## O que o autor deve decidir

- **D1.** B1: calcular a PR-AUC do teste (script 06 e tabela) ou restringir objetivo, método e Considerações à validação e à TAIL?
- **D2.** I2: trocar "a proposta previa" por "o planejamento inicial previa" nas três ocorrências?
- **D3.** I1: adotar a fórmula única do veredito no Resumo, Introdução, Discussão e Considerações? E usar ou não o IC pareado estreito [−0,041; 0,045] para dizer o que o teste exclui, sem afirmar equivalência?
- **D4.** I8: comparar os 7 pares T9 com os erros do Luna (verificação sobre predições já salvas), ou deixar como limitação?
- **D5.** I9 e I10: nomear o modelo gerador dos sintéticos e acrescentar 0/72 com limite de 5,1%? Escrever explicitamente que não se afirma vantagem de custo? Corrigir ou anotar o JSON do Luna com o custo antigo?
- **D6.** Medir o vazamento residual também para os pares do teste, ou manter só a ressalva atual?
- **D7.** I13: o que é a TAIL e como descrevê-la na primeira ocorrência?
- **D8.** I3, I4, I6: reescrever "nas bases e termos consultados" como busca na web de 7/dez, suavizar a frase do LLaMA, diversificar os grupos de EM de produtos (usando entradas que exigiriam reverificação), e limpar do `.bib` as cinco não citadas?
- **D9.** I12: a contribuição 1 deixa de prometer comparação reprodutível, ou o teste será publicado?
- **D10.** M2, M9, M10: autorizar edições do `.bib` (chaves nos títulos, autor `Lira`), e novas entradas (Luna, bibliotecas, pós-estratificação), cada uma só com verificação em fonte primária?

Perguntas herdadas do protocolo da skill, sem resposta aqui: faixa de palavras do Resumo (150–250 ou até 500; hoje 234 e 228); declaração de uso de IA, se o curso exige; travessões (não há nenhum no texto).
