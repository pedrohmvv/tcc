# Custo computacional: modelo final (Qwen3.5-2B + LoRA) × `gpt-6-luna` (2026-12-06)

> **Atualização (2026-12-06, noite):** o modelo final também foi testado **localmente** (Mac M4): memória, tempo, CPU e GPU por variante em `docs/registro_sessao_inferencia_local_2026-12-06.md`. Por decisão do autor, **não há custo em dólar da energia**; este documento continua sendo só o tempo de GPU na plataforma.

> Insumo para a discussão de custo do TCC (T19). **Não altera `main.tex`.** Escopo, a pedido do autor: só o **modelo final** (SFT `pxp` com LoRA); as inferências do Qwen zero-shot ficam fora. Os números de tempo vêm dos prints da aba *Resources* do webapp (enviados pelo autor em 2026-12-06) e conferem com `enviado_em`/`terminou_em` dos registros `resultados/treino/execucao_pxp_*.json`. Os **preços** são os pontos frágeis (seção 3).

## 1. Tempo de GPU medido (1× H100 80 GB, tier `h100-x1`)

| Task | Task id | Linhas | Fila | Execução | GPU-h (webapp) | GPU-h (min/60) | Util. média | VRAM pico |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Treino SFT `pxp` (`qwen35-2b-pxp-lora-r16-s42`) | `c55cf9cb…` | 41.071 treino | 3 min | 16 min | 0,3 | 0,267 | 44% | 39,5 GB |
| Inferência na validação (`pxp-validacao-lora-r1-31b4fa54`) | `ac451718…` | 1.129 | 1 min | 15 min | 0,3 | 0,250 | 10% | 65,7 GB |
| Inferência no teste (`pxp-teste-lora-r1-7030b526`) | `0f317924…` | 290 | 2 min | 7 min | 0,1 | 0,117 | 4% | 65,7 GB |
| Inferência na TAIL (`pxp-tail-benchmark-lora-r1-e3cb8deb`) | `4a435c0b…` | 1.200 | 2 min | 15 min | 0,3 | 0,250 | 11% | 65,8 GB |

- **Mapeamento print → task id:** feito pelo id do dataset que aparece no print (`tcc-em-pxp-validacao-30b26cd4`, `…-teste-60c94a8a`, `…-tail-9a9b5ce7`), que coincide com `datasets` de cada registro de execução. O sufixo hexadecimal do nome da task no webapp (ex.: `e3cb8deb`) **não** é o prefixo do task id; não usar para casar.
- **"Total" do webapp (69h 47m, 84h 04m, 69h 43m) não é tempo de computação.** Os registros dão 17 a 18 min para as inferências (validação 16,9 min; teste 10,6 min; TAIL 18,3 min) e 20,5 min para o treino. Provável artefato de contagem do webapp; ignorado. A sobra de ~1 min entre fila + execução e o intervalo do registro é fechamento da task (não classificado).
- **Resolução:** o webapp mostra minutos inteiros e GPU-h com uma casa decimal. Usei fila e execução em minutos e converti (min/60). Incerteza de ±1 min por task (±0,017 GPU-h).
- **Fila não entra no custo de GPU** (a task ainda não tem a GPU). Execução inclui a carga do modelo.

### Custo fixo × marginal da inferência (estimativa a partir dos gráficos e das três durações)
- Nos gráficos, a GPU fica em 0% por ~4 a 6 min (carga do modelo e do adaptador) e só depois sobe a 15 a 18%. Com as três inferências (290, 1.129 e 1.200 pares em 7, 15 e 15 min), a regressão grosseira dá **~4 min fixos + ~105 pares/min**. O teste (290 pares) paga o fixo inteiro para ~2,5 min de inferência útil.
- Consequência: **o custo por par do teste (290) superestima o custo por par em lote maior.** Com a GPU a 4 a 11% de utilização média e MFU de 13% no treino, a H100 está subutilizada; o contato da Dharma-AI já havia apontado isso.

## 2. Luna (870 chamadas = 290 pares × 3 execuções, todas HTTP 200)

Fonte: `resultados/treino/importacao_pxp_teste_gpt_6_luna.json`.
- Tokens: entrada média 86,8/chamada (**75.534** no total); saída média 4,0 (**3.480**); raciocínio **0** (`reasoning_effort "none"`).
- Latência média por chamada: 1,45 s. Sem GPU própria, sem treino, sem inferência na validação (limiar 0,5 a priori).

## 3. Custo em dólar, com as ressalvas de preço

### 3.1 Luna (290 pares)
| Tabela de preço (US$ por 1M tokens, entrada/saída) | Origem | Custo das 870 chamadas | Por par |
|---|---|---:|---:|
| 1,10 / 6,60 | **inferido** (copiado de `configs/lote_final_sintetico_pxp.yaml`; é o que o 06 e o JSON de importação usam) | **US$ 0,106** | US$ 0,00037 |
| 0,10 / 0,50 | texto "Visão geral criada por IA" colado pelo autor (preço da OpenAI, nível Standard) | US$ 0,009 | US$ 0,00003 |

Os dois lados dão **menos de US$ 0,11** para o teste inteiro, e a conclusão qualitativa ("custo desprezível") não depende de qual vale. Mas **nenhum dos dois é preço do deployment real**: o deployment é Azure (`gpt-6-luna-2026-09-22`, região eastus), não a API da OpenAI, e a "visão geral por IA" não é fonte primária. Para citar no texto: ou o preço do contato da Dharma-AI/portal, ou "a preço inferido, limite superior US$ 0,106".

### 3.2 Modelo final (Qwen3.5-2B + LoRA), custo = tempo de execução × preço da hora
Preços colados pelo autor (GCP, `us-central1`, **por GPU H100 80 GB**): sob demanda US$ 11,06; Spot 6,59; DWS Flex-start 4,79; CUD 3 anos 4,86.

| Cenário | Execução | GPU-h | Sob demanda | Spot | DWS Flex | CUD 3a |
|---|---:|---:|---:|---:|---:|---:|
| Treino (custo único) | 16 min | 0,267 | 2,95 | 1,76 | 1,28 | 1,30 |
| Inferência no teste (290 pares) | 7 min | 0,117 | 1,29 | 0,77 | 0,56 | 0,57 |
| Treino + validação (limiar) + teste = cadeia mínima do modelo final | 38 min | 0,633 | 7,00 | 4,17 | 3,03 | 3,08 |
| Idem + TAIL (o que foi de fato rodado, sem os zero-shot) | 53 min | 0,883 | 9,77 | 5,82 | 4,23 | 4,29 |
| Validação + teste, sem treino | 22 min | 0,367 | 4,06 | 2,42 | 1,76 | 1,78 |

Por par no teste, só inferência (inclui os ~4 min fixos de carga): **US$ 0,0019 a 0,0044**, contra US$ 0,00037 do Luna (preço inferido) ou US$ 0,00003 (preço da "visão geral"). Ou seja, **no teste de 290 pares o Luna sai mais barato por par em qualquer combinação das tabelas acima** (de ~5× a ~100×), e o LoRA tem ainda o custo único do treino.

### Ressalvas que o texto precisa carregar
1. **O preço da hora não é o da Dharma.** É uma tabela de lista da GCP, colada sem fonte primária (texto de assistente de IA). A plataforma, pelo que sabemos (D22: SSO e bucket na AWS), roda em outra nuvem, e o tier `h100-x1` pode ser fração de nó com preço interno. Para a hora do `h100-x1`, perguntar ao contato da Dharma-AI; sem ele, o texto diz "a preço de lista de nuvem pública (GCP, sob demanda e reserva)" e dá a faixa, nunca um valor único.
2. **Os preços de nuvem de GPU e de API de LLM não são da mesma natureza.** O Luna cobra por token, sem ociosidade; a GPU cobra por hora alocada (inclusive carga do modelo e ociosidade). Com GPU própria e vazão alta (milhares de pares por lote, ou servidor sempre ligado), o custo marginal do LoRA cai e a comparação pode inverter; a medida de 290 pares não mostra isso.
3. **Comparação de qualidade e custo juntas:** o Luna foi avaliado sem validação e com limiar a priori; o LoRA, com limiar da validação. São regras diferentes (declaradas no pré-registro).
4. **Amostragem diferente:** o Qwen/LoRA usa K=64 gerações por par (score por amostragem, `n_scores_distintos` = 31 no teste); o Luna usa 3 execuções. Cada um já paga a sua estratégia de score.
5. **Estas são medidas de uma execução** (seed 42, uma task por conjunto), sem repetição, então sem IC para o tempo.

## 4. O que ainda falta (não bloqueia o T19)
- Preço da hora do `h100-x1` e preços reais do Luna/Azure (contato da Dharma-AI); é o que transforma a tabela 3.2 em número citável.
- Se o autor quiser a mesma tabela para o zero-shot do Qwen (6 tasks já rodadas), mandar os prints; hoje fora do escopo.
