# Plano: benchmark `gpt-6-luna` (só inferência) contra o modelo treinado

> **Superado em parte por `docs/desenho_baseline_luna_2026-12-04.md` (2026-12-04, mesma sessão de planejamento).** Obsoleto aqui: a opção (A) da seção 9 (vale a (B), externo só no 06); "(c) só no teste" sem regra de limiar (agora limiar 0,5 a priori); PR-AUC do Luna no teste (só na validação); ausência de Holm e a comparação extra Luna × Qwen zero-shot; execução (o autor roda). O resto continua valendo.

> Escrito em 2026-12-04 para uma sessão do Claude sem memória da conversa. **Só plano:** nada foi inferido nem commitado, e a chave só foi usada para **listar modelos** (GET `/models` e `/openai/deployments`; custo zero, nenhum dado do projeto enviado).
> **Marcação:** *verificado* = li no arquivo ou obtive da API; *suposição* = estimativa minha; *a confirmar* = depende de resposta do contato da Dharma-AI ou de uma chamada de teste.

## 0. O que este documento substitui

Substitui a **seção 1 (Ponto 3: benchmark GPT na ALTA)** de `docs/plano_hp_tail_gpt_2026-12-04.md`. O antigo **não foi apagado**. Ficou **obsoleto** nele:

- O modelo candidato `gpt-5.4-mini`: a chave **não** tem deployment dele (*verificado*: só `gpt-6-luna`, `gpt-6-sol`, `gpt-5.6-terra` e `gpt-6-luna-BID`). O autor decidiu **não** pedir deployment novo. O modelo é o `gpt-6-luna`.
- As camadas **B** (validação com 2 prompts) e **C** (GPT na TAIL sob o protocolo do autor): **canceladas**.
- "Saldo real perto de US$ 7": o gasto acumulado da chave é **~US$ 9,27 de US$ 10** a preço inferido (*verificado*, `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md` §Execução e custo: piloto 5,79 + teste de fluxo ~0,45 + lote 3,03). Restam **~US$ 0,7**.
- "3 execuções" como protocolo único: agora é a árvore de decisão (seção 4).
- Preço do `gpt-5.4-mini`: nunca foi verificado e deixou de importar.

## 1. Objetivo e escopo (decidido)

- **Pergunta:** o modelo treinado (Qwen3.5-2B + LoRA, `cross_encoder_lora`) compete com um LLM comercial de menor preço, usado zero-shot, no teste principal da ALTA?
- **Escopo fechado:** os **290 pares do teste da ALTA** (`dados/processados/teste_pxp.parquet`), zero-shot, o **mesmo prompt do Qwen**, resposta só a letra A/B, **só inferência**. Nenhum rótulo é enviado e nada do que o LLM produzir vira rótulo (ADR-0013 item 7). Os dados da ALTA são públicos (ADR-0021).
- **Fora de escopo (decidido):** GPT na TAIL, escolha de prompt na validação, deployment novo, qualquer outro modelo. A TAIL entra **só como referência** para justificar a escolha: ela usou `gpt-5.4-mini` (*verificado*: arquivos `dados/brutos/tail/pairs_normalized_openai_gpt5.4mini{,_run2,_run3}.csv`; o notebook cita também "GPT-5.4", contexto não conferido), Gemini `gemini-3.1-flash-lite-preview` e DeepSeek (versão exata não verificada).

## 2. Modelo e critério de escolha

- **`gpt-6-luna`**, pelo critério pré-registrado **"o de menor preço entre os 3 deployments da chave"** (`gpt-6-luna`, `gpt-6-sol`, `gpt-5.6-terra`). O **Contato da Dharma-AI confirmou em 2026-12-04** (conversa, não tabela de preços) que o Luna é o mais barato e o descreveu como equivalente ao Haiku, com Terra e Sol equivalentes a Sonnet e Opus. *Informal e não verificado em tabela de preços;* registrar a fonte como "contato da Dharma-AI, 2026-12-04".
- A API **não** informa porte nem preço (*verificado*: o catálogo traz só datas, capacidades e ciclo de vida). O Luna foi criado em 2026-09-22 e o `gpt-5.4-mini` da TAIL em 2026-03-17.
- **Limitações a declarar no texto:** o Luna **não é o modelo da TAIL**; o porte é só o informado pelo contato da Dharma-AI; a conclusão vale **contra essa camada de preço**, não contra todo LLM (um Sol ou Terra poderiam ir melhor); os dados da ALTA são públicos e a memorização no pré-treino do LLM não pode ser excluída.

## 3. O que ainda precisa ser confirmado (nada disso foi verificado)

| Item | Como saber | Quem |
|---|---|---|
| `gpt-6-luna` ou `gpt-6-luna-BID` (o BID é outro deployment do mesmo modelo; significado desconhecido) | Contato da Dharma-AI | autor pergunta |
| O deployment aceita `logprobs`/`top_logprobs` e devolve A ou B como 1º token | chamada mínima de teste | só com ok explícito do autor (nesta sessão foi proibida) |
| Controle de raciocínio (ex. `reasoning_effort`) e `max_completion_tokens` pequeno sem resposta vazia | chamada mínima de teste | idem |
| Limites de requisições e de tokens | Contato da Dharma-AI | autor pergunta |
| Se a chave ainda tem cota (o contato da Dharma-AI "não tem certeza se ainda funciona"; a listagem autenticou, o que **não** prova cota) | chamada mínima de teste | idem |
| Preço por 1M tokens de cada deployment (e se o Luna é de fato o mais barato) | Contato da Dharma-AI ou portal | autor pergunta |
| **Teto de gasto:** o contato da Dharma-AI disse "pode rodar um tanto mais" **sem número** | resposta numérica do contato da Dharma-AI | autor pergunta |
| Custo da hora de GPU `h100-x1` (para o Qwen) | Contato da Dharma-AI | autor pergunta |

A mensagem ao contato da Dharma-AI com essas perguntas já foi redigida na conversa e enviada pelo autor em 2026-12-04 (resposta parcial: uso liberado, Luna mais barato, GPU sem dólar por task, tempo no webapp).

## 4. Saída que minimiza tokens de saída e árvore de decisão

**Chamada (igual em todos os casos):** uma única mensagem `user` com o texto do template (sem system prompt, ferramentas, JSON schema nem streaming; `n=1`), `max_completion_tokens` mínimo que não corte a resposta, raciocínio mínimo ou desligado. O prompt é montado **pela mesma função que montou o do Qwen**: `formatar_par` em `scripts/05_finetuning.py`, com `configs/template_prompt_pxp.yaml` (`template_sha256` `0c242385b03d5179d09434215a7c14534d512fded35fd94279d3627db8a7a605`, *verificado* nos registros de execução). Entram **só** `descricao_a` e `descricao_b`. **`teste_pxp.parquet` contém a coluna `rotulo`: nunca enviá-la.**

```
Passo 0  listar deployments (feito)             -> luna, sol, terra, luna-BID
Passo 1  chamada mínima de teste (com ok do autor): chave ativa? logprobs? raciocínio mínimo?
   |-- logprobs OK e 1º token é A/B  ──────────────► (c)
   |-- logprobs indisponível, raciocínio mínimo OK ─► (a)
   |-- raciocínio não reduzível e custo > teto ────► PARAR e voltar ao contato da Dharma-AI
```

- **(c) logprobs:** `max_tokens`=1, `logprobs` e `top_logprobs`. Score = P(A) renormalizada entre {A, B} no 1º token, **uma execução**. Dá **PR-AUC** e **limiar congelado na validação**, como no Qwen (limiar escolhido na validação com a mesma regra do `congelar-limiar`; nunca no teste). Isso exige rodar o Luna também nos 1.129 pares da validação (custo na seção 6; a validação só prediz, nenhum rótulo é enviado).
- **(a) sem logprobs:** decisão A/B por chamada, **3 execuções**, voto majoritário. Sem score contínuo: **sem PR-AUC e sem limiar**; só precisão, recall e F1 em um ponto. Não precisa rodar a validação.
- **Declarar:** o score do Qwen é a fração de 64 amostras (65 níveis, com empates; validação: 31 scores distintos, `maior_empate` 1.025) e o do Luna em (c) é contínuo. A PR-AUC não é rigorosamente comparável entre os dois.
- **Raciocínio:** o Qwen respondeu sem raciocínio (o template de chat renderiza um bloco `<think>` vazio; *verificado* em `configs/finetuning_pxp.yaml`). O Luna deve ter raciocínio mínimo ou desligado. **Se não der para reduzir,** declarar como limitação e reavaliar o custo.
- **Respostas inválidas:** espelhar o contrato do Qwen (`fracao_minima_validas: 0.9`, `maximo_invalidas_global: 0.05`, *verificado* no YAML): parar se mais de 5% das respostas não forem A/B.

## 5. Piloto de 30 pares

- **Conjunto:** **validação** (nunca o teste, para não escolher nada olhando o teste). Os 30 pares são uma amostra com seed fixa registrada dos 1.129 da validação, e são reaproveitados na rodada completa da validação em (c).
- **O que mede:** tokens de entrada, de saída e de **raciocínio** por chamada; **custo por par** (a preço inferido, depois ajustado ao preço confirmado); taxa de respostas válidas; latência; finish reason; se `max_completion_tokens` corta a resposta; (c) se o 1º token é A/B.
- **Decisão que ele destrava:** (c) ou (a); o teto de gasto a pedir; se o `gpt-6-luna-BID` ou o `gpt-6-luna` serve. **Nada** sobre prompt ou modelo é escolhido pelo resultado da validação (a validação tem 24 positivos e é fraca demais para escolher).

## 6. Custo

**Fórmula:** `custo = Σ chamadas × (tokens_entrada × P_in + tokens_saída × P_out)`. Os tokens de saída **incluem raciocínio oculto**. Sem desconto de cache: o texto dos pares vem antes da parte fixa do prompt, e o prompt tem de ser o do Qwen.

**Entrada:** os 290 prompts têm em média 293 caracteres, sendo 218 do template fixo (*verificado*, calculado em `teste_pxp.parquet`). Uso **120 tokens por chamada como teto** (*suposição*, ~3 a 4 caracteres por token mais o enquadramento do chat).

**Preços: inferidos, nunca medidos.** `configs/lote_final_sintetico_pxp.yaml` (`precos_inferidos_por_1m`): entrada US$ 1,10, cache 0,275, saída 6,60 por 1M tokens; o deployment daquele lote foi o Luna (*verificado* no cabeçalho do YAML). **O portal não é acessível ao autor,** então λ não foi medido.

| Cenário (por conjunto) | Sem raciocínio (1 token) | ~50 tokens ocultos | ~200 | ~1.000 |
|---|---|---|---|---|
| (c) teste, 290 chamadas | US$ 0,04 | 0,14 | 0,42 | 1,95 |
| (c) validação, 1.129 chamadas | US$ 0,16 | 0,53 | 1,65 | 7,61 |
| (c) teste + validação | **US$ 0,20** | **0,67** | **2,07** | 9,56 |
| (a) teste, 870 chamadas (3 execuções) | US$ 0,12 | 0,41 | 1,27 | 5,87 |
| Piloto (30 pares) | ~0,005 | ~0,014 | ~0,044 | ~0,20 |

- **Intervalo esperado:** US$ 0,2 a 0,7 em (c) com raciocínio mínimo; US$ 0,1 a 0,4 em (a). **Pior caso** (raciocínio não reduzível, ~1.000 tokens): US$ 5,9 em (a) e US$ 9,6 em (c) com validação (nesse caso, rodar (c) só no teste, US$ 2,0, ou voltar ao contato da Dharma-AI).
- **Saldo:** ~US$ 9,27 de 10 gastos (preço inferido) deixa **~US$ 0,7**. Cobre o piloto e o cenário sem raciocínio, mas não os demais.
- **Teto a pedir:** **US$ 3** (cobre (c) teste + validação com ~200 tokens ocultos). Se o piloto mostrar mais de ~200 tokens ocultos por chamada, pedir até **US$ 6**. **O "um tanto mais" do contato da Dharma-AI não tem número e precisa de confirmação.**

## 7. Comparação de custo com o Qwen (sem afirmar o que não foi medido)

- **Luna:** dólar real medido pelos logs de uso das chamadas (seção 10).
- **Qwen:** **não há dólar por task**. Há **tempo de GPU** no webapp (`https://<HOST_WEBAPP_DHARMA>/maquinaria/treinamento/tarefa/<task_id>`, aba "resources"; a rota das inferências pode ser outra, *a confirmar*); as GPUs são da GCP, tier `h100-x1`, prioridade LOW (informado pelo contato da Dharma-AI; tier *verificado* no YAML). Tasks: treino `c55cf9cb-0a8d-4183-b67e-01f0e665f21f`; inferências do LoRA `ac451718-ee1a-42c9-93e7-2b3d939ff3d5` (validação), `0f317924-cc43-49f4-a830-260b4ba601b3` (teste), `4a435c0b-6906-4c3d-9b64-853d2d737b25` (TAIL); zero-shot `340bfe1b-952c-4475-a930-2ac88265832b`, `5e2193f5-bc1a-4651-a884-5b27350fd978`, `280a856a-444f-4e2c-abef-22c55eb0e30f`.
- **Como reportar:** tabela de **tempo de GPU por task** e **tokens e dólar medido do Luna**. Dólar do Qwen **só se** o contato da Dharma-AI informar o preço da hora de GPU (`custo = Σ horas × P_hora`); sem isso, dizer que o dólar do Qwen **não foi medido**. Se usar preço público da GCP, citar fonte primária (não de memória).
- **Ressalvas obrigatórias:** (i) o contato da Dharma-AI observou baixa utilização da GPU, então o tempo medido superestima o mínimo; (ii) o Qwen amostra K=64 por par (18.560 gerações no teste) e o Luna faz 1 chamada por par em (c): estruturas de custo diferentes; (iii) o treino é custo único, a inferência recorrente; (iv) não escrever "o modelo treinado é X vezes mais barato" sem esses números.

## 8. Estatística

- Pareada nos **290 pares**, usando a maquinaria que o 06 já tem (`configs/avaliacao.yaml`: `n_boot: 10000`, `seed: 42`; *verificado*): **McNemar exato** (sem peso) e **ΔF1 ponderado com IC por bootstrap**, para **Luna × LoRA** e **Luna × Qwen zero-shot**. Em (c) comparar também PR-AUC (com a ressalva da seção 4).
- Resultado principal do projeto (`configs/avaliacao.yaml`): relato por estrato e estimativa ponderada pós-estratificada com IC bootstrap. Sem peso só o McNemar.
- Duas comparações novas: declará-las como exploratórias; **verificar** se o 06 aplica correção de múltiplas comparações antes de decidir se há Holm.
- **Limitações:** 290 pares e 142 `match` (IC do F1 do LoRA no teste [0,678; 0,957]); só diferenças grandes são detectáveis; a conclusão vale contra essa camada barata; o Luna não é o modelo da TAIL; porte informal; preço inferido; saída do LLM pode variar entre execuções.

## 9. Código e integração (tudo exige aval do autor antes de mexer)

- **Script:** recomendação é um script **auxiliar** fora da numeração (`scripts/baseline_llm_luna.py`, *proposta*), como o `scripts/lote_sintetico_pxp.py` já é (precedente, citado em `configs/finetuning_pxp.yaml`). Não editar o `04_baselines.py`: o sha dele está nos insumos do congelamento do harness (`configs/congelamento_avaliacao.json`, *verificado*). Criar script numerado novo (07) foge do mapeamento canônico 01–06 do `CLAUDE.md`: precisa de aval. O cliente HTTP deve ser injetável, para testar com cliente falso (como o 05).
- **Quem executa:** a regra do projeto é o Claude nunca ler a chave da Samsara; para a chave do Azure vale a regra do D8 (só o autor a coloca no ambiente; o Claude só a usa quando o autor pedir, caso a caso). Recomendação: **o autor roda**; o Claude escreve e testa o script com cliente falso. Variáveis em uso hoje: `TCC_GERADOR_API_KEY`, `TCC_GERADOR_BASE_URL`, `TCC_GERADOR_DEPLOYMENT` (nomes *verificados*; nunca imprimir valores).
- **Formato das predições** (o que o 06 lê; *verificado* em `resultados/predicoes/produto_produto_teste_cross_encoder_lora.parquet`): colunas `id_par, fatia, conjunto, metodo, score, tem_predicao, limiar, predicao, hash_config`; arquivo `resultados/predicoes/produto_produto_<conjunto>_<metodo>.parquet`.
- **Como entra no harness — duas opções, decisão do autor:**
  - **(A) Novo método no vocabulário do harness** (`METODOS_VALIDOS` em `scripts/harness_avaliacao.py`, *verificado*; hoje inclui `llama_zero_shot` e `cross_encoder_lora`). Reaproveita bootstrap e McNemar. Exige **descongelamento registrado** em `configs/congelamento_avaliacao.json` (precedente de 2026-11-25 para `cross_encoder_lora`, "antes de qualquer predição"), o que muda o sha do harness e do próprio registro, e portanto invalida os registros que o citam (`registro_avaliacao` nos congelamentos do `pxp` e `congelamento_exportacao.json`). *A confirmar:* se `congelar-limiar` permite refazer esses registros.
  - **(B) Baseline externo só no 06**, lendo um parquet próprio, como o 06 já faz com as predições da TAIL (`NOMES_METODOS`, ex. `gemini_weighted`). Só muda o 06 e a exportação, que já são regerados a cada correção.
  - *Recomendação provisória:* **(B)**, por não tocar o harness congelado; confirmar lendo `harness_avaliacao.py` e `carregar_predicoes` (06, ~linha 579) antes de implementar.
- **Documentos a emendar (com aval):** spec 002 (hoje só prevê o zero-shot do LLaMA e as predições da TAIL), uma nota no ADR-0013 deixando explícito "LLM remoto como baseline de inferência, sem rótulo" e `docs/pendencias_autor.md` (D8: propósito original da chave era o fluxo do Generator).
- **Conflito aparente a levar ao autor:** `CLAUDE.md` proíbe LLM para "gerar ou rotular" teste e validação e proíbe "juízes LLM". O Luna aqui **prediz** sobre pares cujo rótulo é do autor e não rotula nada, mas um leitor desatento pode ler como LLM-as-judge. Registrar a interpretação em emenda.
- **Aval a registrar:** o uso da chave para este fim é diferente do original (D8: "gerar alguns exemplos e validar o fluxo do Generator"); o contato da Dharma-AI liberou em 2026-12-04, verbalmente.

## 10. Registro de execução (por chamada, sem nunca versionar a chave)

Gravar em JSONL (caminho sugerido `resultados/baseline_llm/`, *a decidir:* versionar só o resumo e os hashes): `id_par`, `conjunto`, `timestamp`, deployment e versão do modelo devolvida, `prompt_sha256` e `template_sha256`, parâmetros enviados, `prompt_tokens`, `completion_tokens`, `reasoning_tokens`, `finish_reason`, letra devolvida, `top_logprobs` (em (c)), latência, número da tentativa, custo inferido, número da execução (1 a 3 em (a)). **Nunca** gravar a chave, a URL do recurso nem cabeçalhos; ler credenciais só de variável de ambiente. O arquivo bruto de respostas fica fora do git até o autor decidir.

## 11. Passos na ordem

1. Autor responde o que falta ao contato da Dharma-AI (seção 3) e dá "ok" para a chamada mínima de teste.
2. Autor decide a opção (A) ou (B) da seção 9 e avaliza a edição de spec e 06 (Claude escreve; nada é rodado antes do aval).
3. Claude escreve o script e os testes com cliente falso, sem rede. `make check` antes de qualquer commit.
4. **Chamada mínima de teste** (autor ou com ok explícito): chave ativa, logprobs, raciocínio mínimo, `max_completion_tokens`.
5. **Piloto** de 30 pares da validação; medir; decidir (c) ou (a) e o teto.
6. Pré-registro curto (modelo, deployment, parâmetros, sha do template, árvore de decisão, teto) **antes** de tocar o teste.
7. Em (c): rodar a validação (1.129), congelar o limiar na validação; depois o **teste (290)**. Em (a): rodar o teste (3 execuções).
8. Importar para o 06 (opção A ou B), gerar tabelas e figuras (nunca editar à mão), escrever o texto com as limitações.

## 12. Critérios de parada

- Mais de 5% de respostas inválidas.
- Custo acumulado acima do teto confirmado, ou saldo esgotado.
- Chave sem cota ou deployment indisponível.
- Raciocínio não reduzível e custo projetado acima do teto.
- Em (c): 1º token diferente de A/B em mais de 5% das chamadas.

## 13. O que NÃO fazer

- Não ler, imprimir, versionar nem colar a chave, a URL do recurso ou o `.env`.
- Não enviar `rotulo` nem qualquer coluna além de `descricao_a` e `descricao_b`.
- Não ajustar prompt, modelo ou parâmetros olhando o teste. Prompt fixo, sha registrado.
- Não rodar o Luna na TAIL (camada C cancelada) nem usar predições do Luna como rótulo (ADR-0013 item 7).
- Não afirmar economia de custo contra o Qwen sem custo medido.
- Não rodar nada antes do ok do autor e do pré-registro.
