# Spec 003: Fine-tuning do Cross-Encoder

**Script correspondente:** `scripts/05_finetuning.py`
**ADRs relacionados:** 0001, 0002, 0003, 0009, 0013, 0014, 0015, 0019, 0020, 0021, 0023
**Emenda de 2026-12-07 (ADR-0023):** o TCC treina e avalia **um único adaptador, o de produto × produto**. Tudo o que esta spec diz sobre o adaptador produto × dicionário (`pxd`) fica como registro histórico datado e não vale mais.
**Emenda de 2026-12-07 (ADR-0025):** o modelo-base é `Qwen/Qwen3.5-2B`, e não o LLaMA 3.2 3B Instruct do Objetivo abaixo e do ADR-0002; o texto do Objetivo fica como registro histórico datado.
**Reescrita em 2026-11-25** a partir de `docs/conflitos_dharma_ai_propostas.md` (P-SPEC-003), depois da varredura da plataforma Dharma-AI e do aval do autor.

## Objetivo
Fine-tuning supervisionado do LLaMA 3.2 3B Instruct, na plataforma Dharma-AI, para decidir se um par é o mesmo produto, com **um adaptador LoRA** para produto × produto (ADR-0013; fatia principal pelo ADR-0014; adaptador produto × dicionário dispensado pelo ADR-0023). Implementação: SFT com rótulo-letra e score = P(`A`) no primeiro token da resposta (ADR-0019). O treino e a inferência rodam só na plataforma; o script 05 exporta os dados, monta e submete os payloads e importa as predições.

## Requisitos funcionais
1. LoRA em bf16, sem `quantization_config` (ADR-0003/0021). O tier fica no YAML do adaptador (`configs/finetuning_pxp.yaml`); o smoke test mede o pico de memória e registra a GPU logada pelo run; OOM no smoke aciona o ADR-0009.
2. Um template de prompt versionado (`configs/template_prompt_pxp.yaml`), usado por uma única função para treino, validação, teste e inferência. Sem marcador de tipo de par: o adaptador define a regra de match. Entrada do modelo: só `descricao_a` e `descricao_b` (ADR-0010/0011).
3. Exportação para `ai.dataset` kind `instruction` com allowlist de colunas (`id`, `user`, `assistant`, e `origem` no treino); dataset de treino com exatamente `train` e `validation` (nunca split `None`); teste e TAIL em datasets próprios, sem rótulo. A validação de inferência é um dataset próprio, sem rótulo, com os pares da validação dentro da blocagem congelada (P2; hoje 1.129); o split `validation` do dataset SFT (5.906, com rótulo) serve só ao `eval_loss`. Assert de vazamento sobre o exportado. `dataset_id` imutável: versão nova = id novo, registrado com sha256 (ADR-0021). Fonte extra opcional (ADR-0022, emenda de 2026-12-01): bloco `fonte_sintetica: {caminho, incluir, teto}` em `configs/finetuning_pxp.yaml`. Com `incluir: false` (padrão) nenhum `dataset_id` existente muda. Com `incluir: true`, `treino_sintetico_pxp.parquet` é validado (colunas, `origem = sintetico_gerador`, `rotulo = match`, prefixo `sint_ger_`, `id_par` disjunto, teto, fração de `match` do treino ≤ 0,55), concatenado ao treino antes de `verificar_vazamento` e checado por quase-duplicata (cosseno ≥ 0,9) contra validação, teste e TAIL; o sha256 do arquivo entra nos insumos do `dataset_id`.
4. Registro de execução versionado, sem ClearML no payload; curvas do `trainer_state.json` (ADR-0020 item 2, ADR-0024).
5. **Um adaptador, com seus dados e seu YAML** (`configs/finetuning_pxp.yaml`) e `output_model_ref` estável: produto × produto, pares da ALTA e da TAIL, com a mistura de fontes definida em config (ADR-0015). ~~(b) Produto × dicionário~~ **Dispensado pelo ADR-0023 (2026-12-07):** não há YAML, dados nem treino para ele.
6. Seleção de checkpoint pelo menor `eval_loss` na validação (ADR-0019).
7. Predições (validação, teste, TAIL) no contrato do harness (`resultados/predicoes/{fatia}_{conjunto}_{metodo}.parquet`), com `metodo = cross_encoder_lora`, `score` = P(`A`) e o método de leitura (logprob ou amostragem com K) no `hash_config`. O zero-shot (`llama_zero_shot`) usa o mesmo template e a mesma leitura, sem adaptador. O limiar do modelo sai da validação pela regra P2 do harness e fica em `resultados/treino/limiar_{adaptador}_{metodo}.csv`; o `importar` do teste e da TAIL recusa rodar sem `configs/congelamento_avaliacao_{adaptador}_{metodo}.json` válido (um registro por método, que encadeia o registro da avaliação sem alterá-lo). (`{adaptador}` só assume `pxp`; ADR-0023.)
8. Mineração de negativos difíceis: coberta pelo script 03 (ADR-0015; amostragem por faixa de cosseno e negativo por tamanho diferente, spec 001 RF2). O script 05 não minera negativos; este requisito não gera trabalho nele.

## Requisitos não funcionais
- `seed` e `data_seed` explícitos no YAML; payload gerado só a partir do YAML; registro de execução com tag e sha da biblioteca, task ids, `revision`, `dataset_id` e hashes.
- Nenhuma credencial em arquivo versionado; segredos lidos do ambiente e injetados no payload só em memória. O payload censurado pode ser versionado (ADR-0021 item 7).
- Testes em CPU sem `torch`: montagem de payload (allowlist), exportação, asserts e importação de predições, com cliente HTTP falso. O `uv.lock` do TCC não tem `dharma-ai` nem `clearml`; `torch`, `transformers`, `peft` e `mlx` existem só no grupo opcional `inferencia-local` (inferência local do modelo final, fora do escopo do script 05; decisão do autor em 2026-12-06).
- Nunca usar Model Evaluator, juízes LLM nem Trainer Optimizer da plataforma sobre dados do TCC (CD-24).

## Critérios de aceite
- [ ] A API aceita o payload do adaptador (dry run da API antes de todo envio (treino, retomada e inferência); o smoke run continua obrigatório antes do run real).
- [ ] Smoke run (`max_steps` pequeno) conclui: bf16 confirmado no log, rótulo em um token, prompt de treino = prompt de inferência, predições base × adaptador diferentes.
- [ ] O adaptador avaliado pelo harness congelado, na sua fatia (nenhum código de métrica duplicado).
- [ ] Registro de execução suficiente para reenviar o mesmo payload e reproduzir o protocolo.

## Plano do script 05 (subcomandos)
CLI única: `uv run python scripts/05_finetuning.py <subcomando> --adaptador pxp`. (O código ainda aceita `pxd`, mas o ramo é inativo e `exportar` levanta `NotImplementedError`; ADR-0023.)

| Subcomando | Faz | Rede/credencial | Testável em CPU |
|---|---|---|---|
| `exportar` | partições do 03 → parquet `train`/`validation` + teste/TAIL sem rótulo, formato `instruction`, com manifesto e `column_descriptions`; allowlist; asserts de vazamento e de colunas proibidas; sha256 | não | sim |
| `subir` | envia os parquets exportados ao storage (ambiente à parte); recusa `dataset_id` existente | sim | só a guarda |
| `payload` | monta o payload a partir do YAML; valida allowlist de chaves; injeta segredos do ambiente só em memória; grava a versão censurada | não | sim |
| `submeter` | dry run (`?dry_run=true`), depois `POST` com `priority: LOW`; grava o registro de execução (task id, sha, horário) | sim | com cliente falso |
| `acompanhar` / `retomar` | status (anota estado, tier, versão e mensagem no registro); reenvio com `resume_config` | sim | com cliente falso |
| `predizer` | payload de inferência (`lora_pxp`, `zero_shot`) para validação, teste e TAIL | sim | montagem sim |
| `importar` | saída da inferência → predições no contrato do harness, casando por `id` = `id_par` | não | sim |
| `congelar-limiar` | registra o congelamento do limiar de um método (SHA-256 dos insumos), depois de `importar` a validação e antes de qualquer saída do teste ou da TAIL | não | sim |
| `exportar-run` | `--trainer-state`: curvas e hiperparâmetros → `resultados/treino/` | não | com arquivo fixture |
| `registrar` | datasets no catálogo (`POST /v1/datasets/ai-dataset`) | sim (Samsara) | com cliente falso |
| `baixar` | saída da inferência → parquet local (`uv run --with dharma-ai`) | sim (storage) | com serviço falso |

Ponto de partida do payload: `apoio-dharma/referencia/03_treino.md` §7 (validado contra os DTOs da 0.5.10; fora do git).

## Emenda (2026-12-01): acesso e credenciais
- Variáveis de ambiente: `SAMSARA_BASE_URL` (URL do proxy), `SAMSARA_GROUP_ID`, `DHARMA_ORG`, `DHARMA_S3_BUCKET`, `DHARMA_S3_REGION`, `DHARMA_S3_ROOT_PREFIX` e `HF_TOKEN` (opcional). A chave do proxy vem de `SAMSARA_API_KEY` ou do arquivo do login, relida a cada chamada. A credencial da AWS segue a cadeia padrão do boto3. Sem ClearML.
- Acesso por `Authorization: Bearer <chave>:<grupo>`; num 401 o 05 relê a chave e repete uma vez, sem abrir navegador.

## Emenda (2026-12-01, noite): upload de datasets pelo webapp
- A API da Samsara não recebe arquivo de dataset. O envio é feito pelo autor no webapp, com uma **pasta por dataset** cujo nome é o id (layout `splits/<split>.parquet` e `metadata.json`).
- `dados.*_prefixo` tem **um segmento só** (`tcc-em-pxp-sft` etc.), porque o id é o nome da pasta.
- Overlay de ablação (`--ablacao <v>`, `VARIANTES_ABLACAO` no 05): `sem_sintetico` e `sem_tail`. O overlay só pode sobrescrever `saida.model_id_sufixo`, `saida.run_name`, `fonte_sintetica.incluir` e `fonte_tail.incluir`. `fonte_tail` existe só no overlay (ausente = incluir `true`, a config do adaptador não muda); com `incluir: false`, o `exportar` remove do treino as linhas de origem `tail_*` (confere origem e id `tail_`; aborta se divergirem ou se não houver nenhuma) antes de juntar o sintético, e o manifesto da variante registra `fonte_tail` (2026-12-06).
- Subcomando `preparar-upload` (sem rede): grava `dados/processados/plataforma_upload/[ablacao_<v>/]<id>/` com os parquets copiados byte a byte, conferidos contra o manifesto e com os asserts de vazamento, e o `metadata.json`. Idempotente. Depois do upload, `registrar` cadastra no catálogo (`POST /v1/datasets/ai-dataset`).
- `subir` e `baixar` (biblioteca `dharma-ai` com credencial AWS) passam a ser a reserva.
- Em aberto: aceitação de splits sem `assistant` pela tela de upload (validação, teste e TAIL não têm rótulo).

- Verificado em 2026-12-01: o upload do webapp grava em `teams/dharma/datasets/<id>/` e o registro pela API (`POST /v1/datasets/ai-dataset`, `root_prefix` = `teams/dharma`) funciona; o botão "Register" do webapp procura em `dharma/science/datasets/` e falha. `registrar` é o caminho.
