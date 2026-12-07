# Pré-registro: baseline `gpt-6-luna` (LLM remoto, zero-shot, só inferência)

> **Estado: APROVADO pelo autor em 2026-12-04 (teto US$ 5 e raciocínio desligado definidos na aprovação). Nenhuma chamada à API foi feita até a redação desta versão.** Escrito em 2026-12-04. Desenho: `docs/desenho_baseline_luna_2026-12-04.md`. Spec 002 RF6; nota de 2026-12-04 no ADR-0013. O sha da seção 2 (versão 0) e a aprovação valem **antes da 1ª chamada paga**; os campos "a confirmar" do YAML são preenchidos depois, com data, na seção 4 (acrescenta, não reescreve).

## 1. O que é fixado
| Item | Valor |
|---|---|
| Pergunta | O modelo treinado (Qwen3.5-2B + LoRA) compete com um LLM comercial de menor preço, zero-shot, no teste p×p da ALTA? Vale contra essa camada de preço, não contra todo LLM. |
| Modelo / deployment | `gpt-6-luna` (confirmado pelo autor em 2026-12-04; não o `-BID`). Critério: menor preço entre os 3 deployments da chave. Fonte: Contato da Dharma-AI, 2026-12-04, informal. |
| Conjunto | os 290 pares de `dados/processados/teste_pxp.parquet` (rótulo nunca enviado) |
| Prompt | `formatar_par` do script 05 com `configs/template_prompt_pxp.yaml`, sha256 `0c242385b03d5179d09434215a7c14534d512fded35fd94279d3627db8a7a605`; uma mensagem `user`, sem system, ferramentas, schema nem streaming; `n=1`; `temperature` não enviada |
| Entrada enviada | só `descricao_a` e `descricao_b` (o script recusa qualquer outra coluna) |
| Modo (c) (**não adotado**: logprobs saturados no piloto, seção 4) | `logprobs`, `top_logprobs=5` (máximo aceito pela API; ver seção 4), 1 execução; score = P(A) renormalizada entre {A, B} no 1º token (tokens exatamente `A`/`B`) |
| Modo (a) (**adotado em 2026-12-06**) | 3 execuções, voto majoritário; score = fração de A; exige as 3 válidas |
| Árvore do piloto | 30 pares da **validação**, seed 20261204: (c) se ≥ 95% com 1º token A/B e A ou B no top-5; senão (a) se ≥ 95% das respostas são exatamente A/B; senão parar |
| Limiar | (c) com validação rodada: regra P2 (a mesma dos outros métodos), congelada antes do teste. (a), ou (c) sem orçamento para a validação: **0,5 a priori** (P(A) ≥ 0,5), declarado como regra diferente da P2 |
| Raciocínio ("thinking") | **Desligado** por decisão do autor: `reasoning_effort: "none"` (a chamada mínima confirma se o deployment aceita; se recusar, cair para `minimal` e declarar a limitação). O custo da saída inclui o raciocínio, então é isso que mantém a conta baixa |
| Inválidas | para se > 5% (global); parada corrente depois de 20 chamadas |
| Teto de gasto | **US$ 5** acumulado (minima + piloto + validação + teste), definido pelo autor em 2026-12-04 (não veio do contato da Dharma-AI). O saldo estimado da chave é só ~US$ 0,7 (US$ 9,27 de 10 gastos, a preço inferido): a API pode recusar antes do teto, e o script para em qualquer HTTP de erro. Custo esperado: US$ 0,2 a 0,7 com raciocínio desligado |
| Preços | inferidos, nunca medidos: entrada US$ 1,10 e saída US$ 6,60 por 1M tokens (`configs/lote_final_sintetico_pxp.yaml`); saída inclui raciocínio |
| Estatística | McNemar exato e ΔF1 ponderado com IC (n_boot 10.000, seed 42) para LoRA × Luna e Luna × Qwen zero-shot; exploratórias, sem correção para múltiplas comparações (o 06 não aplica a nenhuma); PR-AUC do Luna só na validação |
| Integração | baseline externo só no 06 (fora de `METODOS_VALIDOS`); nenhuma edição de harness, 04, 05 ou dos registros do LoRA e do zero-shot |
| Rótulo | nenhuma saída do LLM vira rótulo de treino, validação ou teste (ADR-0013, item 7 e nota) |
| Limitações a declarar | Luna não é o modelo da TAIL; porte só pelo contato da Dharma-AI; preço inferido; dados da ALTA públicos (memorização não excluída); 290 pares e 142 `match`; score do Qwen é fração de 64 amostras e o do Luna em (c) é contínuo (PR-AUC não é rigorosamente comparável); o piloto não é reaproveitado na validação (arquivos e hashes separados) |

## 2. Hashes no momento da redação (versão 0)
| Arquivo | sha256 |
|---|---|
| `configs/baseline_llm_luna.yaml` (com os campos "a confirmar" em `null`) | `c3064555164738fd57c7a9095ee67752dbae0b60d2962b4ab6e8cb64a3327cfb` |
| `configs/template_prompt_pxp.yaml` | `0c242385b03d5179d09434215a7c14534d512fded35fd94279d3627db8a7a605` |
| `scripts/baseline_llm_luna.py` | `b84bf8640e97ec5e030fdd114eeab1b4ed3998f2d80c24495933123f96aff176` (o sha que vale é o do registro de congelamento, gerado por `congelar` depois do piloto; qualquer edição do script depois disso quebra o congelamento) |

## 3. Roteiro para o autor rodar (nenhum comando foi executado)
As variáveis `TCC_GERADOR_API_KEY`, `TCC_GERADOR_BASE_URL` e `TCC_GERADOR_DEPLOYMENT` ficam só no seu shell (a base termina em `/openai/v1`; `TCC_GERADOR_DEPLOYMENT` deve ser `gpt-6-luna`; o script recusa outro valor). Todo subcomando pago exige `--confirmo-gasto`. Nenhum imprime chave, URL ou cabeçalho.

1. **Chamada mínima** (par inventado de arroz, nenhum dado do projeto; poucas chamadas, < US\$ 0,01), com o raciocínio desligado por padrão (`--effort none`):
   `uv run python scripts/baseline_llm_luna.py minima --passo 1 --confirmo-gasto`
   Se recusar `reasoning_effort`: repita com `--effort minimal` e, por último, `--effort omitir` (e registre). Se vier vazia com `finish_reason=length`: `--passo 2` (16 tokens) e `--passo 3` (64 tokens). A saída mostra status, erro redigido, tokens (inclusive de raciocínio: deve ser 0), 1º token e quantos logprobs vieram.
2. **Preencher o YAML** (`max_completion_tokens`, `seed`, e `reasoning_effort` se `none` for recusado) e registrar data e valor na tabela da seção 4.
3. **Piloto** (30 pares da validação): `... piloto --confirmo-gasto` (ou `--sem-logprobs` se a API recusou logprobs). Sugere `modo_sugerido` e projeta o custo da validação e do teste.
4. **Decidido em 2026-12-06:** `modo: a`, `regra_limiar: a_priori` (não há `validacao`).
5. `uv run python scripts/baseline_llm_luna.py congelar --data AAAA-MM-DD` (sem chamadas).
6. **Teste:** `... teste --confirmo-gasto` (290 pares; nunca sobrescreve).
7. `... resumo` mostra o gasto acumulado a qualquer momento (sem chamar nada).

A leitura no 06 depende do descongelamento consolidado do 06 (desenho, "Edições que eu precisaria no 06"), feito depois de 07/12; **o 06 deve ser editado e congelado antes de existir** `resultados/predicoes/externos/produto_produto_teste_gpt_6_luna.parquet`.

## 4. Preenchimentos datados dos campos "a confirmar" (acrescentar linhas; não reescrever)
| Data | Campo | Valor | Origem |
|---|---|---|---|
| 2026-12-04 | `deployment` | `gpt-6-luna` (não o `-BID`) | autor |
| 2026-12-04 | `teto_usd` | 5 | autor (não o contato da Dharma-AI) |
| 2026-12-04 | `chamada.reasoning_effort` | `"none"` (raciocínio desligado); aceitação pelo deployment ainda a confirmar na chamada mínima | autor |
| 2026-12-06 | `chamada.top_logprobs` | 5 (era 20 no rascunho) | chamada mínima: a API recusou 20 com HTTP 400 ("must be less than or equal to 5"); o logprobs em si é aceito |
| 2026-12-06 | `chamada.reasoning_effort` | `"none"` **confirmado**: aceito, 0 tokens de raciocínio | chamada mínima, passo 2 |
| 2026-12-06 | `chamada.max_completion_tokens` | 16 (1 token dá HTTP 400: a API não devolve `finish_reason=length`) | chamada mínima, passos 1 e 2 |
| 2026-12-06 | `chamada.seed` | `null` (não testado; omitido; a execução não é reprodutível por semente, declarar como limitação) | autor/Claude |
| 2026-12-06 | `tentativas_max`, `espera_inicial_s` | 6 e 5,0 s (a chamada mínima levou 429 de limite de tokens por minuto; parâmetro operacional, não altera resultado) | chamada mínima |
| 2026-12-06 | piloto (30 pares da validação, seed 20261204, modo c) | 30/30 chamadas válidas, 0 tokens de raciocínio, US$ 0,0037 (US$ 0,000124 por chamada), `finish_reason` sempre `stop`; 1º token A/B em 100%. **Mas `top_logprobs` devolveu 1 única entrada em 30 de 30 chamadas** (só o token sorteado), logo o score em (c) é 0 ou 1: 30 de 30 saturados, 2 valores distintos (29 B e 1 A) | `resultados/baseline_llm/chamadas_piloto_c.jsonl`, `resultados/treino/piloto_pxp_gpt_6_luna_c.json` |
| 2026-12-06 | `modo` | **`a`** (3 execuções, maioria). **Desvio declarado da árvore**, que pelos critérios escritos mandava (c): o critério mede se A/B aparecem no top, não se há informação de confiança. Decidido só com a validação (o teste não foi tocado). (c) não daria score contínuo, e a P2 ficaria degenerada | autor, 2026-12-06 |
| 2026-12-06 | `regra_limiar` | `a_priori`, `limiar_a_priori: 0,5` (maioria de A nas 3 execuções). Não se roda a validação inteira (não há limiar P2 a escolher). PR-AUC do Luna não existe (sem score contínuo); no teste só precisão, recall e F1 em um ponto | autor, 2026-12-06 |
| 2026-12-06 | congelamento do Luna **refeito** (ato único repetido, antes de qualquer chamada do teste) | O 1º `teste` foi barrado pela barreira de rótulo **antes de qualquer chamada** (o CLI passava `id_a` e `id_b`, que a barreira recusa); corrigido em `pares_do_teste` com teste de regressão. O sha do script no registro mudou de `0a1ed258be3a…` para `13718b0afa9b…`; config (`21c824054769…`) e template inalterados | Claude, a pedido do autor ("rode `teste`") |

Versão 4 do YAML (com `modo: "a"` e `regra_limiar: a_priori`; `seed` ainda `null` por decisão): sha256 `21c8240547697fa3984eda273f954fe1e82361c4518ae4cb742947dedca8d702`.

## 5. Aprovação
Autor: **aprovado em 2026-12-04** ("Aprovo"), com teto de US$ 5 e raciocínio desligado.
