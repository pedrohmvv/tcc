# Plano do harness de avaliação e dos baselines (scripts 04 e 06, specs 002 e 004)

> **Escrito para:** o autor e uma sessão nova do Claude Code. **Estado em 2026-11-16:** harness e
> baselines lexicais p×p implementados, testados e **congelados**; o teste e a TAIL já foram
> pontuados uma vez. Este arquivo registra o que foi decidido e como ficou; o que a spec 002/004
> ainda diz de outro jeito está em "Edições de spec pendentes".

## 1. Escopo e fronteiras

| Peça | O que é | Onde |
|---|---|---|
| **Harness** | Código puro e congelado: contagens e P/R/F1, estimador estratificado, PR-AUC, limiar, McNemar, bootstrap (estratificado e por cluster), Recall@K/MRR, contrato do arquivo de predições, congelamento por hash. Não conhece método nenhum. | `scripts/harness_avaliacao.py` (fora da numeração 01–06: o 05 roda na máquina com GPU e não deve arrastar os baselines) |
| **Baselines** | Pontuadores que viram `score` por par: TF-IDF, BM25, Levenshtein, Jaccard. | `scripts/04_baselines.py` |
| **Script 04** | Validação (limiares), teste, métricas dos baselines, benchmark da TAIL, congelamento e CLI. Não escreve `.tex`. | spec 002 |
| **Script 06** | Consolida predições, compara o Cross-Encoder com os baselines (McNemar, efeito, IC), exporta todo `.tex` de resultado. **Ainda não implementado (T14).** | spec 004 |
| **Fora do bloco** | Treino (script 05), embeddings (T11), LLaMA zero-shot (T12), fatia produto × dicionário (teste p×d pendente, D-5). | |

## 2. Decisões do autor (2026-11-16)

- **P1:** relato por estrato como resultado principal, mais a estimativa ponderada pós-estratificada
  (peso = N_h / n_h, N_h = pares únicos do top-20 congelado no estrato = `n_sorteados / prob_inclusao`)
  com IC bootstrap estratificado. McNemar exato nos 290 pares, sem peso. Efeito = ΔF1 ponderado com IC.
  Sempre com e sem `autor_adjudicacao` (ADR-0018). Sensibilidade: só estratos de score ≥ 0,5.
- **P2:** limiar só na validação, restrita aos pares dentro do top-20 TF-IDF congelado, reponderada por
  N_h; maximiza o F1 ponderado (empate: o maior limiar); mesma regra para todos os métodos. Reportar
  PR-AUC ponderada, IC do limiar e a sensibilidade sem pesos.
- **P3:** Recall@K e MRR **não se aplicam** ao teste p×p (um produto por par, sem lista de candidatos);
  vale o recall da blocagem já medido. O ranqueamento fica na p×d (`avaliar_ranking`, T5, já pronto).
- **P4:** embeddings genéricos serão adicionados com a dependência e rodados em CPU (T11). Modelo não
  escolhido; a dependência (puxa `torch`) não foi adicionada.
- **P5:** as predições salvas da TAIL foram copiadas para `dados/brutos/tail/` (MANIFEST estendido,
  fora do git). `pairs_normalized.csv` e `pairs_normalized_run2.csv` são idênticos byte a byte.
- **Estratos da validação:** a regra de estrato do script 03 virou a função única `atribuir_estratos`
  (extração aprovada pelo autor); o conjunto de candidatos, `pares_unicos_do_ranking` (segunda extração).
- **YAML:** `seed: 42`, `n_boot: 10000`, `nivel: 0.95`, 4 métodos lexicais.
- **TAIL, cluster:** componentes conexos do grafo de títulos com uma aresta **por linha** (1.068
  clusters, o maior com 7 pares), porque só com os positivos 1.170 de 1.200 linhas atravessam clusters.
- **TAIL, sufixo:** um par "só difere por sufixo" se, nos tokens normalizados, o título mais curto
  tem no máximo 1 token fora do prefixo comum e o prefixo comum tem ≥ 2 tokens (16 pares, 11 dos 30
  positivos). Definida antes de ver qualquer resultado.

## 3. Contratos

- **Predições** (`resultados/predicoes/{fatia}_{conjunto}_{metodo}.parquet`): `id_par`, `fatia`,
  `conjunto`, `metodo`, `score`, `tem_predicao`, `limiar`, `predicao`, `hash_config`. Nunca `rotulo` nem
  `codg_item`/`desc_ref`/`match_score`. Ids idênticos ao conjunto avaliado. Gravação por troca atômica.
- **Congelamento:** `configs/congelamento_avaliacao.json` (versionado), 11 insumos: harness, 04,
  `avaliacao.yaml`, `blocagem_pxp.yaml`, `produtos_limpos`, `validacao`, `teste`, `resumo_teste`,
  `limiares`, `MANIFEST.sha256` e `pairs_to_label.csv` da TAIL. O script 03 **não** entra (ainda vai
  mudar). `--congelar` recusa se já houver saída do teste ou da TAIL.
  **Descongelamento pontual (2026-11-25, ADR-0019 item 7):** `METODOS_VALIDOS` ganhou
  `cross_encoder_lora`; nenhuma outra linha do harness mudou. O registro guarda o hash novo do harness
  e, em `descongelamentos`, o hash anterior, a data e o motivo. Feito antes de qualquer predição do
  fine-tuned. Os métodos do script 05 (`cross_encoder_lora`, `llama_zero_shot`) **não** entram em
  `avaliacao.yaml` (`metodos`): essa lista é a dos pontuadores do 04, que recusa método não lexical, e
  mudá-la invalidaria o primeiro registro. Cada método do 05 tem registro próprio,
  `configs/congelamento_avaliacao_{adaptador}_{metodo}.json`, que encadeia o primeiro sem alterá-lo
  (`congelar-limiar`, criado depois de importar a validação e antes de qualquer saída do teste). O 06
  compara `avaliacao.yaml` (`metodos`) mais os métodos com registro próprio.
- **Saídas** (em `resultados/`, ignoradas pelo git): `limiares_pxp.csv`, `validacao_pxp_por_estrato.csv`,
  `baselines_pxp_por_estrato.csv`, `baselines_pxp_ponderado.csv`, `tail_benchmark_{metricas,mcnemar}.csv`.
  O `.tex` sai só do script 06 (AGENTS.md §4), nunca à mão.

## 4. Tarefas

| T | Entrega | Estado |
|---|---|---|
| T1, T2, T3, T4, T5, T6, T7 | harness: contagens, estimador estratificado, PR-AUC e limiar, McNemar e bootstrap, Recall@K/MRR, contrato de predições, congelamento por hash | feito |
| T8 | leitor das predições da TAIL e golden (reproduz os 5 TP/FP/FN publicados) | feito |
| T9a, T9b | pontuadores lexicais; validação ponderada dentro da blocagem | feito |
| T10a–d | validação e limiares; teste; métricas dos baselines; CLI e `congelar` | feito; teste e TAIL **rodados uma vez** |
| T13 | benchmark da TAIL (golden, McNemar pareado, IC por cluster, sensibilidade de sufixo) | feito; rodado uma vez |
| T11 | embeddings genéricos | pendente (modelo a escolher; exige segundo registro) |
| T12 | LLaMA 3.2 3B Instruct zero-shot, mesmo template e leitura de score do fine-tuned (ADR-0019) | pendente (plataforma Dharma-AI; roda pelo `importar` do script 05, com registro próprio por `congelar-limiar`) |
| T14 | script 06: tabelas `.tex` (baselines, McNemar, Kappa, TAIL), figuras | pendente |
| T15 | fatia p×d: Recall@K/MRR, "ALTA atual" | pendente (teste p×d, D-5) |
| T16 | Cross-Encoder (`cross_encoder_lora`) contra os baselines, ablação, pipeline progressivo, análise de erro | pendente (script 05 na plataforma; `importar` e `congelar-limiar` implementados); nome do método já no vocabulário (2026-11-25) |

## 5. Edições de spec pendentes (pedem o aval do autor)

1. Spec 004 RF1 e plano 4.1.1 dizem "6 baselines"; a spec 002 diz 7 (conta o "ALTA atual", só p×d).
2. Spec 004, critério "Recall@K da fatia sem dicionário": não se aplica ao teste p×p (P3).
3. Plano de desenvolvimento 4.2.1 ainda diz "generalização sem retreino" (o ADR-0013 derrubou isso).
4. Spec 002 cita `baselines_comparacao.csv`; as saídas reais são os quatro CSVs da seção 3.
5. Spec 004 RF7: "cluster = grupos ligados por positivos" → uma aresta por linha; e a definição de
   "sufixo" (seção 2) entra na spec.
6. O esqueleto do 04 citava `teste.parquet`; o real é `teste_pxp.parquet` (já corrigido no código).
7. Decidir se o registro de congelamento merece ADR próprio.

## 6. Riscos e o que não está verificado

- **Validação com 25 `match`** (24 dentro da blocagem): os estratos de score alto têm 10, 3 e 1 par;
  o IC do limiar sai largo. O IC percentil do limiar do TF-IDF tem o ponto na borda inferior.
- **O teste foi estratificado pelo próprio score TF-IDF:** o desempenho por estrato do TF-IDF fica
  parcialmente determinado pelo desenho (em estratos de score ≥ 0,7 quase tudo passa o limiar).
- **Os 10 `incerto` fora do teste** (6 em `[0.70, 0.90)`, 3 em `[0.90, 1.00]`): não resposta não
  ignorável nos pares difíceis; as métricas saem otimistas.
- **Domínio da TAIL:** o limiar da validação ALTA aplicado a títulos de marketplace pode estar fora de
  escala. O resultado é exploratório e não extrapolável.
- **Sensibilidade de sufixo** remove 11 dos 30 positivos: instável (19 restantes).
- **O vínculo "arquivo sem sufixo = Gemini"** é inferência por eliminação; o golden reproduz 20/1/10,
  consistente, mas a TAIL não confirmou. A versão do benchmark (30 positivos) idem.
- **Poder estatístico** do teste e da TAIL: não foi calculado.
- **`torch`/`peft` em Python 3.14, GPU e VRAM:** não verificados (D1 a D4).
- O golden da TAIL e a equivalência dos estratos **só rodam onde os dados locais existem**; no CI pulam
  com aviso.
