# Retomada: sessão de 2026-12-01 (noite), acesso à Samsara e upload de datasets

> Estado ao fim da sessão. Leia junto com `docs/migracao_samsara_proxy_2026-12-01.md` (contrato, mudanças e propostas),
> `docs/plano_treino_vpn_2026-12-01.md` (gates e cortes) e `docs/decisao_mais_sinteticos_pxp_2026-12-01.md`.
> Prazos do autor: versão final ao orientador em **07/12**, retorno em 09/12, defesa até **18/12**.
> Regra de trabalho: o Claude nunca lê o `.env`, nunca lê nem usa a chave da Samsara, nunca submete job; todo comando com rede é do autor.

## 1. Onde estamos

| Item | Estado |
|---|---|
| VPN (Pritunl) | Funcionando. |
| Login na Maquinaria | Funcionando, grupo `dharma/science`. O autor copiou a "broker key" da página do proxy para `~/.dharma/samsara-proxy/broker.key` (modo 600, 43 caracteres). Dura de 30 a 60 min na prática. |
| Helper de leitura | `~/.dharma/tcc-env.sh` (fora do repositório): `SAMSARA_BASE_URL`, `SAMSARA_GROUP_ID`, `DHARMA_ORG`, `DHARMA_S3_*` e a função `api <rota>`, que manda o Bearer sem expor a chave. |
| Permissões do grupo | Famílias `TRAIN` e `INFERENCE_ENGINE` liberadas; tiers `h100-half` e `h100-x1` (1 H100, 96 Gi) liberados; `MACHINERY` não liberada. `enforcement_enabled: true`. |
| Modelo-base | **Trocado para `Qwen/Qwen3.5-2B` (ADR-0025, decisão do autor em 2026-12-01 a pedido do contato da Dharma-AI)**; Apache 2.0, sem licença a aceitar (a confirmar). O Llama 3.2 3B (licença aceita, commit `0cb88a4…`, ids 32 e 33) deixou de valer. |
| `modelo.revision` | **Nula, por preencher.** Commit lido em 2026-12-01 na página do Qwen3.5-2B: `15852e8c16360a2fea060d615a32b45270f8a8fc` (2 de março, "Update README.md"). **O autor deve conferir** na página `huggingface.co/Qwen/Qwen3.5-2B/commits/main` antes de gravar no YAML. |
| `inferencia.allowed_token_ids` | **Nulo, por preencher.** Baixar o `tokenizer.json` (12,8 MB) do commit conferido e rodar `05 tokens-ab --adaptador pxp --tokenizer <arquivo>`. Os `[32, 33]` eram do Llama. |
| Dry runs na API viva | Válidos (19:40) **com o Llama**; resolvem `priority`, dry run de treino e tier. **Refazer** com o Qwen quando a `revision` e os ids estiverem no YAML. |
| Código | `make check` verde, **2.205 testes**. |
| Registro de datasets | **Bloqueado pela Dharma**: a API não consegue falar com o S3 (informado pelo Messias, reportado pelo contato da Dharma-AI). O upload da pasta pelo webapp funciona (os arquivos chegam ao bucket). |
| Treino e inferência reais | **Nada enviado ainda.** Nenhum POST real foi feito. |

## 2. Descobertas que mudam o plano

1. **A API da Samsara não tem upload nem download de arquivo de dataset** (lista completa das 76 rotas conferida). `POST /v1/datasets` e `POST /v1/datasets/ai-dataset` só cadastram o que já está no storage; o segundo lê o `metadata.json` do bucket com a identidade da própria API.
2. **O webapp sobe uma pasta**: o nome da pasta é o id do dataset; layout `splits/<split>.parquet` (ou `data.parquet`) e `metadata.json` (opcional: se faltar, um formulário o gera). Só esses arquivos são aceitos. O envio grava no storage, e o registro é um botão separado ("Register dataset").
3. **O `subir` e o `baixar` com a biblioteca `dharma-ai` precisam de credencial AWS de escrita**; o Messias disse que não é necessário (o caminho é o webapp). Ficam como reserva.
4. A tela de upload diz que cada split precisa de `user` e `assistant`. Validação, teste e TAIL do TCC **não têm rótulo** por regra (ADR-0004, ADR-0021). **Não sabemos ainda** se a tela aceita um `metadata.json` com `assistant_required: false`.
5. Não existe rota de log de job em `/v1/helpers`; só `GET /v1/k8s/logs?task_id=` (pods vivos). Existe `DELETE /v1/helpers/cancel/{task_id}` para cancelar e `POST /v1/train/{task_id}/resume` para retomar.

## 3. Mudanças de código desta sessão

Em `scripts/05_finetuning.py` e `configs/finetuning_pxp.yaml` (detalhe completo em `docs/migracao_samsara_proxy_2026-12-01.md`):
- Acesso pelo proxy Keycloak: `Authorization: Bearer <chave>:<grupo>`, chave relida a cada chamada, uma única nova tentativa no 401.
- Sem ClearML no payload; `priority: LOW`; dry run antes de todo envio; `PENDING` aceito; `enable_lora`; `blob_path_saved_model`.
- `importar` aceita `dataset_id` no formato `<id>:<split>`; `exportar-run` lê `trainer_state.json`; subcomandos novos `registrar`, `baixar` e `preparar-upload`.
- **Prefixos de dataset com um segmento só** (`tcc-em-pxp-sft`, `-validacao`, `-teste`, `-tail`), porque o nome da pasta é o id. Isso mudou os ids exportados.
- 06: a tabela de execução aceita `task_id` da Samsara.
- `.gitignore`: `samsara-api/` e `poc-template/`.

Documentos: ADR-0024 (tracking sem ClearML, aceito), emenda ao ADR-0021, notas nos ADRs 0019 e 0020, spec 003, skill `maquinaria-dharma-ai`, `conflitos_dharma_ai.md` (CD-40 a CD-46), `pendencias_autor.md`, AGENTS.md, CLAUDE.md e o parágrafo de reprodutibilidade do `main.tex`.

## 4. Ids atuais dos datasets (exportação de 2026-12-01 19:52)

> **Decisão do autor (2026-12-01, noite): o modelo principal treina COM os sintéticos** (`fonte_sintetica.incluir: true` em `configs/finetuning_pxp.yaml`; 40.173 linhas de treino, 2.512 passos). A ablação virou a variante `sem_sintetico` (overlay `configs/finetuning_pxp_ablacao_sem_sintetico.yaml`), opcional e só se sobrar GPU. Sem ela, o TCC declara que o efeito do sintético **não foi medido** (ADR-0022, item 7). Os comandos sem `--ablacao` já são os do modelo com sintético.

| Dataset | Id | Pasta de upload |
|---|---|---|
| **SFT principal (COM os 1.139 sintéticos)** | `tcc-em-pxp-sft-a5cd877f` | `dados/processados/plataforma_upload/tcc-em-pxp-sft-a5cd877f/` |
| Validação de inferência | `tcc-em-pxp-validacao-30b26cd4` | `.../tcc-em-pxp-validacao-30b26cd4/` |
| Teste (sem rótulo) | `tcc-em-pxp-teste-60c94a8a` | `.../tcc-em-pxp-teste-60c94a8a/` |
| TAIL (sem rótulo) | `tcc-em-pxp-tail-9a9b5ce7` | `.../tcc-em-pxp-tail-9a9b5ce7/` |
| Ablação opcional `sem_sintetico` (só se sobrar GPU; ainda não exportada) | `tcc-em-pxp-sft-88d77d31` | gerar com `exportar --ablacao sem_sintetico` e `preparar-upload --ablacao sem_sintetico --dataset sft` |

**Esses ids mudam se o autor anotar mais pares da B2** (corte até 03/12 de manhã) e rodar o 03 de novo; depois do corte, refaça `exportar`, `preparar-upload` e suba só os datasets novos. Os docs anteriores a esta sessão ainda citam os ids antigos `tcc-em/pxp-sft-cc5740c3` e `-311d3819`; eles contam o histórico, não valem mais para o envio.

Pastas de teste (dados inventados, fora do git): `dados/processados/plataforma_teste/zz-tcc-teste-rotulado/` (já enviada ao bucket pelo autor; passou todas as checagens; não registrada) e `.../zz-tcc-teste-sem-rotulo/` (ainda não testada).

## 5. Pendências, em ordem

**Do autor**
1. **Teste de upload sem rótulo**: subir `zz-tcc-teste-sem-rotulo` pelo webapp e trazer a tabela de checagens. É o que decide como validação, teste e TAIL entram.
2. **Perguntar ao Messias a previsão** de o registro voltar (permissão da API no S3).
3. **Corte da B2 restante** até 03/12 de manhã; refazer `exportar` ×2 e `preparar-upload` depois.
4. **Upload do SFT e da validação pelo webapp** (sem clicar em Register) e **smoke real** de treino (só com "ok" explícito do autor): `submeter --smoke`, `acompanhar`, `predizer --smoke --enviar`.
5. Perguntar ao contato da Dharma-AI: tag da `dharma-ai` em produção (para `dharma_ai_tag_esperada`), tempo-limite e cota de GPU, e se o **worker tem token do Hugging Face** (D3). O smoke também responde a esta.
6. Decidir o ADR-0023 (dispensar o adaptador produto × dicionário): rascunho em `docs/rascunho_adr_0023_corte_adaptador_pxd.md`.

**Do código (com aval)**
- Se a tela rejeitar o caso sem rótulo: rever o formato dos datasets de inferência.
- Ver como baixar a saída da inferência: provavelmente download pelo webapp; se não, `baixar` com credencial AWS.
- Aplicar o P1 e o P2 em `docs/propostas_aval_2026-12-01.md` (`exportacao_resultados.yaml` e legenda do 06) antes de congelar o 06.
- Atualizar os docs antigos que citam os ids `tcc-em/...` (opcional).

## 6. Ponto de decisão e contingência

Se o registro dos datasets não voltar até **03/12 ao meio-dia**, entra o plano de contingência de `docs/plano_treino_vpn_2026-12-01.md`: avisar o orientador e enviar a versão de 07/12 com os baselines, deixando o fine-tuned como "em execução". Antes disso, vale tentar o smoke **sem registrar** (a API de treino lê o dataset pelo id no storage, com a identidade do worker, mas isso ainda não foi verificado).

Gates (de `plano_treino_vpn`): G0 (acesso) cumprido; G1 (smoke de treino e inferência) em aberto; G2 (SFT 1 enviado até 04/12); Gate A (SFT 2 só se o smoke medir ≤ ~1,5 s/passo e a cota permitir).

## 7. Comandos úteis (do autor)

```bash
source ~/.dharma/tcc-env.sh            # carrega as variáveis e a função api
api /v1/permissions/me ; api /v1/tiers/
api '/v1/datasets?limit=5&format=AI_DATASET'
api '/v1/tasks?task_type=train&limit=5'        # ainda a rodar: servirá de fixture
api /v1/models                                  # ainda a rodar: layout de um modelo treinado

uv run python scripts/05_finetuning.py payload   --adaptador pxp --smoke
uv run python scripts/05_finetuning.py submeter  --adaptador pxp --smoke --dry-run   # só valida
uv run python scripts/05_finetuning.py predizer  --adaptador pxp --variante lora --conjunto validacao --smoke --dry-run
uv run python scripts/05_finetuning.py preparar-upload --adaptador pxp               # pastas para o webapp
uv run python scripts/05_finetuning.py registrar --adaptador pxp                      # quando a permissão voltar
```

Se a chave der 401: recarregar a página do proxy, copiar a broker key (só ela, sem `:grupo`) e repetir `pbpaste > ~/.dharma/samsara-proxy/broker.key`. Revogar ao fim do dia com o `/logout` da página.

## 8. Não verificado

- Se o registro funciona depois que a Dharma corrigir a permissão do S3 e se a API de treino roda com dataset enviado e não registrado.
- Se a tela de upload aceita splits sem `assistant` (teste 2).
- Se o worker baixa o Llama sem `HF_TOKEN` (D3).
- O formato da coluna `dataset_id` da saída (`<id>:<split>`), o `lora_path` com o `model_id_sufixo` e o caminho real do modelo treinado.
- Como baixar a saída da inferência e o `trainer_state.json`.
- Tempo por passo (s/passo) e pico de VRAM; tempo-limite e cota.
- Se a `dharma-ai[runtime]` instala no Python 3.14 (CD-46; só importa para a reserva `subir`/`baixar`).

## 9. Adendo: troca do modelo-base (ADR-0025)

- **Decisão:** `Qwen/Qwen3.5-2B` no lugar do Llama 3.2 3B. Justificativa e riscos em `docs/adr/0025-troca-do-modelo-base-para-qwen3-5-2b.md`. **Não há comparação publicada com o Llama para pareamento de entidades**; a escolha se apoia no conselho do operador, na licença Apache 2.0 e na arquitetura mais recente. O texto deve declarar isso.
- **Config:** `configs/finetuning_pxp.yaml` já tem `model_name`, `target_modules` da arquitetura híbrida (18 camadas Gated DeltaNet + 6 de atenção completa) e nomes `qwen35-2b-pxp-*`. `revision` e `allowed_token_ids` estão **nulos**: o 05 recusa montar payload até o autor preenchê-los.
- **Sem mudança de código no 05 para o modo de raciocínio:** o template de chat termina o prompt em `<think>\n\n</think>\n\n` por padrão e o treino renderiza o mesmo bloco vazio.
- **Riscos do smoke:** carregamento de texto puro do modelo multimodal; o PEFT achar os módulos; kernel rápido da atenção linear no worker; tempo por passo; A e B como primeiro token.
- **Nome interno:** o método de zero-shot continua `llama_zero_shot` (harness congelado) e passa a ser o zero-shot do Qwen3.5-2B.
- **Pendências:** conferir o hash, baixar o `tokenizer.json`, rodar `tokens-ab`, refazer os dry runs, atualizar `main.tex` (candidato principal, Tabela de critérios do SLM) e a mensagem ao contato da Dharma-AI.

## 10. Adendo: o erro do registro mudou (2026-12-01, fim da noite)

- Antes: a API não alcançava o S3 (permissão). Agora o botão "Register" do webapp falha com `No manifest found at s3://<bucket>/dharma/science/datasets/<id>/metadata.json`: **a API alcança o bucket, mas procura num prefixo diferente do que o upload usou**. Os datasets existentes do grupo estão em `teams/dharma`; a tela busca em `dharma/science/datasets/`.
- Reenviar o mesmo id é recusado pela tela ("Every part ... is already stored"), o que confirma o id imutável (ADR-0021 item 6). O caminho é registrar, não reenviar.
- Teste a fazer (do autor): `POST /v1/datasets/ai-dataset` com `root_prefix` = `teams/dharma` (é o que `05 registrar` envia). Se der certo, o caminho do TCC é subir pelo webapp e registrar com o `05 registrar`; o botão do webapp tem o prefixo divergente (reportar ao Messias). Se falhar com "No manifest", o upload grava em outro prefixo e só a Dharma sabe qual.

## 11. Adendo: registro funcionando pela API (2026-12-01, 23:28 UTC)

- `POST /v1/datasets/ai-dataset` com `root_prefix = teams/dharma` **registrou** o dataset de teste enviado pelo webapp (`zz-tcc-teste-rotulado`: `AI_DATASET`, splits `train` e `validation`, 12 linhas). O S3 voltou a ser alcançável pela API.
- O upload pelo webapp grava em `teams/dharma/datasets/<id>/`; o botão "Register" da tela busca em `dharma/science/datasets/` e falha com "No manifest found". Defeito do webapp, a reportar ao Messias; **contornável**: registrar pelo `05 registrar` (envia `DHARMA_S3_ROOT_PREFIX`).
- **Fluxo do TCC, confirmado de ponta a ponta para um dataset rotulado:** `exportar` → `preparar-upload` → upload da pasta no webapp → `05 registrar` (ou o `POST` acima).
- Ainda não verificado: o caso sem rótulo (validação, teste e TAIL). A tela só envia se todas as checagens passarem, então basta tentar a pasta real da validação.
- O dataset de teste `zz-tcc-teste-rotulado` ficou registrado no catálogo compartilhado (id `7d829aa8-…`). Quando o fluxo estiver fechado, descadastrar com `DELETE /v1/datasets/<id>` (os arquivos no bucket não são apagados).
- Os datasets não dependem do modelo-base (guardam texto, sem tokenização): a troca para o Qwen3.5-2B não muda nenhum dos quatro ids.

## 12. Adendo: o `metadata.json` do `preparar-upload` precisava do manifesto completo (2026-12-02)

- A tela de upload recusou a validação: "metadata.json lists no splits, but the folder has validation" e "does not list user". A tela confere o `metadata.json` contra a pasta e exige os campos que a biblioteca deriva ao salvar: `splits`, `columns` e `row_count` (e `schema_version`). O arquivo escrito pela própria tela (teste rotulado) os tinha.
- `preparar-upload` agora grava esses campos. A tela também exige **as mesmas colunas em todo arquivo**: no SFT, `origem` existe só no `train`, então ela sai da pasta (as linhas não mudam; a proveniência fica no manifesto local). Validação, teste e TAIL têm só `id` e `user`, e os parquets continuam cópia byte a byte.
- Pastas regeneradas em 2026-12-02: SFT `tcc-em-pxp-sft-a5cd877f` (46.079 linhas no total: 40.173 de treino e 5.906 de validação; colunas `id`, `user`, `assistant`), validação (1.129), teste (290) e TAIL (1.200). Os ids não mudam.

## 13. Adendo: SFT reconstruído com a anotação da B2 (2026-12-02, tarde)

- **Decisão do autor:** o treino usa só rótulos dele: `match` e `nao_match` da planilha em uso (417 + 891) e do arquivo `triagem_b2/triagem_b2_revisar_anotador_p_primeiro.csv` (670 + 8). Ficam fora os `incerto` (16 + 1), todo par sem rótulo, o `RESTANTE` da triagem e a amostra cega. Nenhum rótulo de LLM entrou.
- **Mescla na planilha** `anotacoes_treino_b2_pxp_restante.csv` (backup com sha256 em `~/Desktop` e no scratchpad): 679 linhas mudaram, todas sem rótulo antes; nenhuma já anotada foi alterada. Totais: 1.087 `match`, 899 `nao_match`, 17 `incerto`, 1.722 sem rótulo (soma 3.725). O prefixo `[prov+ ...]` saiu da `observacao`, a nota própria foi preservada. Linhagem em `dados/processados/treino_b2_triagem_linhagem.csv`, manifesto em `treino_b2_triagem_manifesto.json`, script em `triagem_b2/auxiliares/mesclar_p_primeiro.py`.
- **`03` sem flags** (validação, teste, componentes e produtos limpos ficaram **idênticos**, sha igual): B2 com 1.974 pares (1.079 `match`, 895 `nao_match`); 12 descartes por texto repetido, **nenhum dos 678 rotulados novos**; nenhum dos 679 em validação ou teste.
- **`exportar`:** validação `30b26cd4`, teste `60c94a8a` e TAIL `9a9b5ce7` **iguais**. SFT novo: **`tcc-em-pxp-sft-4dcbc8f0`** (41.071 linhas de treino + 5.906 de validação = 46.977; fração de `match` 48,9% com os sintéticos). A pasta `tcc-em-pxp-sft-a5cd877f` está **obsoleta e não deve ser enviada**. O id da ablação `sem_sintetico` (`88d77d31`) também mudou e **não foi regerado**.
- **Achado:** o SFT antigo (`a5cd877f`) foi gerado de um `treino_pxp.parquet` de 22/11, com **1.076 pares B2** (339/737), e não com os 1.324 anotados: o ganho desta reconstrução é de +898 pares B2 (678 da triagem e ~220 anotados antes que o treino antigo nunca leu).
- **Uploads:** pasta nova em `dados/processados/plataforma_upload/tcc-em-pxp-sft-4dcbc8f0/`; formulário atualizado em `docs/formulario_upload_datasets_2026-12-02.md`.
- **Piloto sintético:** a preparação do piloto (`piloto_sintetico_pxp.py preparar`) lê o treino; com os positivos novos da B2 ela já **não reproduz** o manifesto de 22/11 (sementes, retenção e âncoras mudam). O teste local `test_preparar_real_reproduz_o_manifesto_do_piloto` passa a ser pulado quando o treino não é o da época (sha `baaea34c…`), e o treino antigo ficou arquivado em `dados/processados/arquivo/treino_pxp_2026-11-22_antes_triagem_b2.parquet`. Os 1.139 sintéticos gerados não mudam, e **nenhum repete o texto de um par real do treino novo**. Se um dia for preciso regerar sintéticos, o pool partiria do treino novo e seria outro lote.
- **Verificação:** `make check` verde, 2.206 testes passaram e 1 foi pulado.

## 14. Adendo: os quatro datasets estão no catálogo (2026-12-02)

Conferido pela API (`GET /v1/datasets`): `tcc-em-pxp-sft-4dcbc8f0` (train e validation, 46.977), `tcc-em-pxp-validacao-30b26cd4` (1.129), `tcc-em-pxp-teste-60c94a8a` (290) e `tcc-em-pxp-tail-9a9b5ce7` (1.200), todos `AI_DATASET` registrados. Nomes no catálogo, dados pelo autor: "TCC Pedro Vieira - SFT", "... SFT - Validação", "... SFT - Teste" e "... SFT - Benchmark". O `a5cd877f` não está no catálogo. **Falta para o smoke:** o hash de 40 caracteres do commit do `Qwen/Qwen3.5-2B` e o `tokenizer.json` do mesmo commit (para `modelo.revision` e `allowed_token_ids`), depois os dry runs.

## 15. Adendo: Qwen3.5-2B pronto para os dry runs (2026-12-02)

- `modelo.revision` = `15852e8c16360a2fea060d615a32b45270f8a8fc` (commit de 2 de março do `Qwen/Qwen3.5-2B`, confirmado pelo autor) e `inferencia.allowed_token_ids` = `[32, 33]` (`05 tokens-ab` no `tokenizer.json` desse commit: BPE de 248.044 entradas, sha256 `5f9e4d49…`; o arquivo do Llama, de 9 MB, não foi usado). O arquivo ficou em `~/Downloads/qwen35_tokenizer.json`, fora do repositório.
- Payloads de smoke montados localmente: treino (Qwen, SFT `4dcbc8f0`, 20 passos, 10 módulos LoRA) e inferência (validação `30b26cd4`, 64 amostras, 10 linhas, `enable_lora`).
- **Próximo (autor):** `submeter --smoke --dry-run` e `predizer ... --smoke --dry-run` contra a API (não enfileiram nada), depois o smoke real só com o ok do autor.

## 16. Adendo: dry runs válidos com o Qwen3.5-2B (2026-12-02, 14:36)

`submeter --smoke --dry-run` (`/v1/train/`) e `predizer --variante lora --conjunto validacao --smoke --dry-run` (`/v1/inference-engine/`) devolveram válido contra a API viva, com `Qwen/Qwen3.5-2B` (commit `15852e8c…`), SFT `tcc-em-pxp-sft-4dcbc8f0`, validação `30b26cd4` e `allowed_token_ids [32, 33]`. O dry run **não** confere dataset, modelo, carregamento de texto puro, nem token do Hugging Face. **Próximo:** smoke real de treino (20 passos, `priority: LOW`) só com o ok do autor; depois o smoke de inferência com o adaptador `-smoke`. Antes, avisar o contato da Dharma-AI (mensagem com o plano de ~9 tasks e a troca para o Qwen).
