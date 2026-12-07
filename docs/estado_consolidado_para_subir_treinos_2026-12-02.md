# Estado consolidado para subir os treinos (2026-12-02, fim da tarde)

> **Superado em parte por `docs/retomada_sessao_2026-12-02_noite.md` (mesma noite).** Este arquivo
> descreve o estado antes do smoke real: nada enviado ainda. À noite, T0–T4 foram concluídas (smoke
> de treino e dois smokes de inferência `DONE`, 4 critérios de aceite da spec 003 fechados, nada
> alterado no 05/YAML); a lacuna de download (L1/R6, §10 deste arquivo) segue aberta. **Ler a
> retomada da noite primeiro numa sessão nova; o resto deste arquivo continua valendo** (datasets,
> configuração, mapa de documentos).

> **Leia este arquivo primeiro numa sessão nova.** Ele resume tudo que foi decidido e feito entre 2026-12-01 e 2026-12-02 e
> diz exatamente o que falta para enviar os treinos. Detalhe por tema nos documentos citados. Prazos do autor: versão final
> ao orientador em **07/12**, retorno em 09/12, defesa até **18/12**. SFT 1 planejado para ~04/12.
> **Regras de trabalho que não mudam:** o Claude nunca lê o `.env`, nunca lê nem usa a chave da Samsara (`~/.dharma/samsara-proxy/broker.key`),
> nunca submete job nem faz upload; não faz commit/push sem pedido; não roda `03` nem `04` com `--teste`, `--tail` ou `--congelar`; nunca
> imprime chave, host, bucket nem nome de deployment. Todo comando com rede ou GPU é do autor.

## 1. Situação em uma frase

Acesso à plataforma funcionando, quatro datasets registrados, payloads de smoke validados por **dry run** na API viva, `make check` verde
(2.206 testes, 1 pulado). **Nenhum job real foi enviado ainda.** O próximo passo é avisar o contato da Dharma-AI e disparar o smoke de treino.

## 2. Decisões vigentes (todas do autor)

| Tema | Decisão | Onde está |
|---|---|---|
| Arquitetura | Cross-Encoder como SFT com rótulo-letra `A`/`B`; score = P(`A`) no 1º token, por amostragem K=64 | ADR-0001, ADR-0019 |
| Modelo-base | **`Qwen/Qwen3.5-2B`** (pós-treinado, Apache 2.0), `revision` `15852e8c16360a2fea060d615a32b45270f8a8fc`; substitui o Llama 3.2 3B. Sem comparação publicada para a tarefa: só conselho do operador, a declarar no texto | ADR-0025 (substitui ADR-0002 e item 1 do 0021) |
| Treino principal | **COM** os 1.139 positivos sintéticos (`fonte_sintetica.incluir: true`); ablação `sem_sintetico` opcional | ADR-0022 (emendas) |
| B2 (anotação do autor) | **Encerrada.** Só rótulos do autor (`match`, `nao_match`). A triagem por LLM só ordenou a leitura; nenhum rótulo de LLM entrou. A B2 já não é amostra sem viés | ADR-0022 (desfecho), ADR-0015 |
| Tracking | Sem ClearML no payload; curvas do `trainer_state.json`; registro de execução versionado | ADR-0024, ADR-0020 item 2 |
| Acesso | Só pelo proxy Keycloak (VPN), `Bearer <chave>:<grupo>`, `priority: LOW`, dry run antes de todo envio | ADR-0021 (emenda), `docs/migracao_samsara_proxy_2026-12-01.md` |
| GPU | `h100-x1` (1 H100), uma task por vez | YAML, mensagem ao contato da Dharma-AI |
| Adaptador produto × dicionário | Provavelmente **não** treinado (só se der tempo); ADR-0023 (rascunho) sem decisão | `docs/rascunho_adr_0023_corte_adaptador_pxd.md` |
| Mais sintéticos (Gemma) | Não gerar mais antes da entrega; reavaliar só se sobrar prazo | `docs/decisao_mais_sinteticos_pxp_2026-12-01.md` |

## 3. Configuração do treino (`configs/finetuning_pxp.yaml`)

- **Modelo:** `Qwen/Qwen3.5-2B`, bf16, sem quantização. **LoRA** r=16, alpha=32, dropout 0,05; alvos `q_proj`, `k_proj`, `v_proj`, `o_proj`,
  `in_proj_qkv`, `in_proj_z`, `out_proj`, `gate_proj`, `up_proj`, `down_proj` (arquitetura híbrida: 18 camadas Gated DeltaNet + 6 de atenção completa).
- **SFT:** lr 2e-4, 2 épocas, batch 32, sem acumulação (**2.568 passos**: 1.284 por época), warmup 50, `max_length` 256, avaliação e checkpoint a cada 200 passos
  (`load_best_model_at_end`, `metric_for_best_model: eval_loss`), seed 42. Perda só na resposta (`assistant_only_loss`, `prompt_completion`, `strict`).
- **Smoke de treino:** 20 passos, avaliação e checkpoint a cada 10.
- **Inferência:** `amostragem`, K=64, temperatura 1,0, `max_tokens` 1, `allowed_token_ids` `[32, 33]` (A=32, B=33 no `tokenizer.json` do commit fixado, BPE de 248.044 entradas,
  sha256 `5f9e4d49…`), seed 20261125, `batch_size` 64, `max_model_len` 1024, `gpu_memory_utilization` 0,85, `enable_lora: true`. Válida a amostra com ≥ 90% de respostas válidas; falha o import se > 5% inválidas globalmente.
- **Nomes na plataforma:** `model_id` `<org>/tcc-em/qwen35-2b-pxp-lora-s42`; `run_name` `qwen35-2b-pxp-lora-r16-s42` (variante `sem_sintetico`: `…-semsint-…`).
- **Template de chat do Qwen3.5:** o prompt de geração termina em `<think>\n\n</think>\n\n` por padrão e o treino renderiza o mesmo bloco vazio, então a letra é o 1º token gerado.
  **Verificar no smoke.** Nenhum `chat_template_kwargs` é necessário.

## 4. Dados na plataforma (registrados e conferidos pela API)

| Dataset | Id (nome da pasta) | Splits | Linhas | Rótulo | Uso |
|---|---|---|---|---|---|
| SFT principal | `tcc-em-pxp-sft-4dcbc8f0` | train 41.071 · validation 5.906 | 46.977 | **sim** (`assistant` A/B) | treino e `eval_loss` |
| Validação de inferência | `tcc-em-pxp-validacao-30b26cd4` | validation | 1.129 | não | escolher o limiar |
| Teste | `tcc-em-pxp-teste-60c94a8a` | test | 290 | não | número final |
| TAIL | `tcc-em-pxp-tail-9a9b5ce7` | test | 1.200 | não | benchmark externo exploratório |

- **Composição do treino** (41.071): `autor_b2` 1.974 (1.079 `match`, 895 `nao_match`) · `neg_tamanho` 8.200 · `pos_unidade` 1.333 · `pos_ordem` 2.116 · `pos_ruido` 1.978 · `pos_abreviacao` 573 ·
  TAIL (`tail_variante` 11.719, `tail_nf` 160, `tail_negativo` 11.879) · sintéticos 1.139. Fração de `match` global 48,9%. Na região difícil (B2 real) a razão positivo/negativo é 1,21 sem sintético e **2,48 com os 1.139**
  (acima do limite de ~2 usado como regra de bolso): risco declarado, sem mudança de decisão.
- **Rótulos de teste, validação e TAIL ficam só no repositório local.** Na plataforma esses três têm só `id` e `user`. O dataset SFT tem `id`, `user`, `assistant`.
- **O `user`** é o par de descrições no template `configs/template_prompt_pxp.yaml`; o `assistant` é a letra.
- **Ids antigos obsoletos:** `tcc-em-pxp-sft-a5cd877f` (treino de 22/11 com só 1.076 pares B2; não enviado), `…-88d77d31` (ablação sem sintético, id desatualizado). Ids com `/` (`tcc-em/pxp-…`) nunca foram enviados.
- **Catálogo:** nomes dados pelo autor ("TCC Pedro Vieira - SFT/Validação/Teste/Benchmark"). O dataset de teste `zz-tcc-teste-rotulado` (id interno `7d829aa8-…`) ficou registrado e pode ser descadastrado.

## 5. Plano de tasks (a executar pelo autor)

Ordem e uso de GPU (todas `h100-x1`, uma por vez, `priority: LOW`):

| # | Task | Comando 05 | GPU | Tempo (estimado, não medido) |
|---|---|---|---|---|
| 0 | Avisar o contato da Dharma-AI (mensagem pronta) | — | — | — |
| 1 | **Smoke de treino** (20 passos) | `submeter --smoke` | sim | poucos minutos + baixar o modelo |
| 2 | **Smoke de inferência** (validação, 10 linhas) com o adaptador `-smoke` | `predizer --variante lora --conjunto validacao --smoke --enviar` | sim | ~10 min (quase tudo é subir o servidor) |
| 3 | Conferir o smoke e ajustar 05/YAML | — | — | tudo que mudar o 05 ou o YAML tem de entrar **antes** do 1º `congelar-limiar` |
| 4 | **SFT principal** (2.568 passos) | `submeter` | sim | 1 a 2 h (a medir no smoke) |
| 5 | Exportar curvas | `exportar-run --task-id … --trainer-state <arquivo>` | não | — |
| 6 | Inferência da **validação** (modelo treinado) | `predizer --variante lora --conjunto validacao --enviar` | sim | ~10 a 15 min (72.256 requisições) |
| 7 | Importar e **escolher o limiar** | `importar … validacao` e `congelar-limiar` | não | — |
| 8 | Inferência do **teste** (290 pares, 18.560 requisições) e da **TAIL** (1.200, 76.800) | `predizer … --conjunto teste` e `tail_benchmark` | sim | ~10 a 15 min cada |
| 9 | Importar teste e TAIL | `importar` | não | — |
| 10 | **Zero-shot** do modelo-base: validação, teste e TAIL (3 tasks) | `predizer --variante zero_shot …` | sim | ~10 a 15 min cada |
| 11 | Avaliação e exportação para o LaTeX | script `06` | não | — |
| Opcional | Ablação `sem_sintetico` (1 treino + 3 inferências) ou `sem_triagem` | `--ablacao …` | sim | só se o smoke medir ≤ ~1,5 s/passo |

Total: **9 tasks** no caso base (2 de smoke, 1 treino, 6 inferências), 13 com a ablação. O contato da Dharma-AI esperava ~5 tasks de 30 min e foi avisado de que o treino passa de 30 min.

## 6. O que falta, em ordem

1. **Mandar a mensagem ao contato da Dharma-AI** (plano de ~9 tasks, Qwen, smoke primeiro). O contato da Dharma-AI já disse "pode mandar lá quando quiser".
2. **Smoke 1** e **Smoke 2**. Perguntas que respondem: o Qwen carrega como texto puro (modelo multimodal)? o worker baixa o modelo sem `HF_TOKEN`? o PEFT acha os módulos da atenção linear? tempo por passo? kernel rápido da atenção linear no worker? A e B são o 1º token?
3. Ajustar o 05/YAML conforme o smoke. **Antes do primeiro `congelar-limiar`**: depois dele, qualquer edição no 05 ou no YAML quebra a importação do teste e da TAIL.
4. SFT principal, e daí os passos 5 a 11 da tabela.
5. **Lacuna aberta: baixar as saídas da inferência.** A API não tem download de arquivo. O `05 baixar` precisa da biblioteca `dharma-ai` com credencial AWS de leitura. O webapp deve oferecer download da saída do dataset de inferência: **não verificado**; descobrir no smoke de inferência. Sem isso o `importar` não tem entrada.
6. Texto e avaliação: aplicar **P1 e P2** de `docs/propostas_aval_2026-12-01.md` (variante `sem_sintetico`, legenda do 06) antes de congelar o 06; atualizar o `main.tex` (candidato principal Qwen, Tabela de critérios do SLM, zero-shot do modelo-base, sintético, B2); citar o Qwen só com referência verificada.
7. Decisões abertas: ADR-0023 (pxd); ablação (`sem_sintetico` ou `sem_triagem`); auditoria cega de ~50 dos 670 `match` da triagem (risco de ancoragem); descadastrar `zz-tcc-teste-rotulado`.

## 7. Como o acesso funciona (para refazer em qualquer terminal)

- Chave: copiar a "broker key" da página do proxy (só ela, sem `:grupo`) para `~/.dharma/samsara-proxy/broker.key` com `pbpaste > …` e `chmod 600`. Vence em 30 a 60 min; erro 401 ou resposta vazia significa renovar.
- Ambiente: `source ~/.dharma/tcc-env.sh` (variáveis `SAMSARA_BASE_URL`, `SAMSARA_GROUP_ID`, `DHARMA_ORG`, `DHARMA_S3_*` e as funções `api`, `apip`). Fora do repositório.
- O upload de dataset é a **pasta** enviada pelo webapp (`05 preparar-upload` gera as pastas em `dados/processados/plataforma_upload/`); o registro funciona pela API (`05 registrar`);
  o botão "Register" do webapp procura em prefixo errado (reportar ao Messias). A API não tem upload.
- Cancelar um job: `DELETE /v1/helpers/cancel/<id>`. Log do pod: `GET /v1/k8s/logs?task_id=<id>&tail_lines=120`.

## 8. Código e verificação

- `scripts/05_finetuning.py` (subcomandos: `exportar`, `preparar-upload`, `subir`, `registrar`, `payload`, `submeter`, `acompanhar`, `retomar`, `predizer`, `baixar`, `importar`, `congelar-limiar`, `exportar-run`, `tokens-ab`; `--ablacao sem_sintetico`).
- `make check` verde: **2.206 testes passaram, 1 pulado** (o do piloto sintético, porque o treino mudou desde 22/11). Nada foi commitado (a branch `feat/blocagem-produto-x-produto` tem ~128 alterações locais; commit mais recente `642d75b`).
- Dry runs válidos em 2026-12-02 às 14:36 (`/v1/train/` e `/v1/inference-engine/`, com Qwen, SFT `4dcbc8f0`, validação `30b26cd4`).
- Payloads censurados em `resultados/treino/` (`payload_pxp_treino-smoke.json`, `payload_pxp_validacao-lora-smoke-r1.json`).

## 9. Mapa de documentos

| Assunto | Arquivo |
|---|---|
| Histórico cronológico (§1 a §16) | `docs/retomada_sessao_2026-12-01_noite.md` |
| Contrato de acesso, mudanças no 05 e runbook | `docs/migracao_samsara_proxy_2026-12-01.md` |
| Formulário de upload e registro dos datasets | `docs/formulario_upload_datasets_2026-12-02.md` |
| Troca para o Qwen e riscos | `docs/adr/0025-troca-do-modelo-base-para-qwen3-5-2b.md` |
| Tracking sem ClearML | `docs/adr/0024-tracking-sem-clearml-no-payload.md` |
| Sintéticos, triagem e B2 (desfecho) | `docs/adr/0022-…`, `docs/adr/0015-…` |
| Gates, riscos e plano de contingência (anterior ao Qwen) | `docs/plano_treino_vpn_2026-12-01.md` |
| Propostas ainda sem aval (P1 a P8) | `docs/propostas_aval_2026-12-01.md` |
| Pendências | `docs/pendencias_autor.md` |

## 10. Riscos e contingências

- **Smoke falha no carregamento do Qwen** (multimodal): olhar o log; contingência do ADR-0025 é o Qwen3.5-4B, e o plano B de VRAM é o Gemma 2 2B (ADR-0009). O Llama 3.2 3B segue como reserva (licença aceita, commit `0cb88a4…`, ids 32 e 33), mas exigiria refazer YAML e dry runs.
- **Tempo por passo alto:** a ablação cai primeiro; o ADR-0022 já prevê isso.
- **Sem como baixar as saídas da inferência:** pedir credencial AWS de leitura ao contato da Dharma-AI ou o download pelo webapp.
- **Prazo:** sem treino concluído até ~05/12, enviar em 07/12 com os baselines e o fine-tuned como "em execução" (plano de contingência de `plano_treino_vpn`).
- **Chave expira no meio de um `acompanhar`:** o 05 relê o arquivo e repete uma vez; renovar e rodar de novo (o task id fica no registro de execução).
