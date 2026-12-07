# Retomada: sessão de 2026-12-03, pipeline de treino e avaliação completo

> Ponto de entrada para a próxima sessão. Lida junto com `docs/retomada_sessao_2026-12-02_noite.md`
> (estado anterior, T0-T4) e `docs/pendencias_autor.md` (lista única de pendências, atualizada com
> o que mudou hoje). Esta sessão **não escreveu nenhum texto novo no `main.tex`** — só gerou os
> insumos (tabelas/figuras) que o texto vai usar. Prazos do autor: versão final ao orientador em
> **07/12**, retorno em 09/12, defesa até **18/12**.

## 1. Em uma frase

**O caminho crítico de GPU do adaptador principal terminou por completo**: treino (T5), validação
com limiar congelado (T7-T8), teste e TAIL do LoRA (T9-T11), e a mesma sequência inteira para o
zero-shot (T12-T16). O script 06 rodou de verdade pela primeira vez (T17-T18), com dois bugs reais
achados e corrigidos no processo. A lacuna de download do S3 que bloqueava desde 02/12 **foi
resolvida de vez** (acesso AWS SSO direto, sem depender de colegas). Falta: o texto (T19), a
ablação opcional `sem_sintetico`, e a trilha de busca de hiperparâmetros (combinada para depois do
resultado principal, ainda não iniciada). **Nada foi commitado nesta sessão.**

## 2. T5 — SFT principal (treino de verdade, não-smoke)

- Task id: `c55cf9cb-0a8d-4183-b67e-01f0e665f21f`. Enviado 2026-12-03T04:35:43Z, `DONE`
  04:56:11Z (~20min do envio ao fim, incluindo fila). Mensagem final: "WorkItem is Succeeded."
- Modelo: `Qwen/Qwen3.5-2B`, revision `15852e8c…`. Adaptador de saída:
  `<org>/tcc-em/qwen35-2b-pxp-lora-s42` (nome completo `qwen35-2b-pxp-lora-r16-s42` no webapp).
  `template_sha256`: `0c242385…` (igual ao do smoke).
- Registro local: `resultados/treino/execucao_pxp_treino_c55cf9cb-0a8d-4183-b67e-01f0e665f21f.json`.
- **Achado, não resolvido:** o registro diz `dharma_ai_version: v0.5.9+unknown`, mas o webapp
  mostrou `v0.5.10+unknown` para esse mesmo modelo concluído. Discrepância entre API e webapp,
  2ª vez que isso aparece. Anotar no diário de pesquisa; relaciona-se com a pendência da versão da
  biblioteca ainda não fixada (ADR-0021).

### 2.1 Download do `trainer_state.json` — achado importante

O contato da Dharma-AI mandou, por fora, um zip com o `trainer_state.json` de **todos os checkpoints** (200,
400, …, 2568) mais um arquivo `trainer_state-best.json`. **O arquivo `-best.json` está errado**:
é idêntico ao do checkpoint 200 (uma foto do início do treino), não o melhor de verdade. **Usar
sempre o do checkpoint final (2568)**, que tem o `log_history` completo e aponta corretamente o
melhor checkpoint.

- Arquivo usado, copiado para (fora do git):
  `dados/processados/plataforma/checkpoints/trainer_state_c55cf9cb-0a8d-4183-b67e-01f0e665f21f.json`
  — sha256 `46dd62aa…`.

### 2.2 T6 — `exportar-run` (curvas de treino)

```
uv run python scripts/05_finetuning.py exportar-run --adaptador pxp --task-id c55cf9cb-... \
  --trainer-state dados/processados/plataforma/checkpoints/trainer_state_c55cf9cb-....json
```

- Saídas: `resultados/treino/curvas_pxp_c55cf9cb-0a8d-4183-b67e-01f0e665f21f.csv` (271 linhas:
  129 pontos de `Loss/train`, 13 de `Loss/val`, 129 de `Optimizer/learning_rate`) e
  `resultados/treino/run_pxp_c55cf9cb-0a8d-4183-b67e-01f0e665f21f.json`.
- **2.568 passos concluídos, 2 épocas.** Melhor checkpoint: **passo 1.400** (`eval_loss` =
  0,00369), não o passo final. Há um pico real de `eval_loss` no passo 1.600 (início da 2ª
  época, ~6× o mínimo), que se recupera depois — candidato a nota nas limitações. Como
  `load_best_model_at_end: True`, o adaptador salvo/usado nas inferências já é o do passo 1.400.

## 3. T7-T8 — Validação do LoRA e congelamento do limiar (ponto sem volta nº 1)

- **T7** (inferência): task `ac451718-ee1a-42c9-93e7-2b3d939ff3d5`, `DONE`. Saída baixada (fora
  do git) em `dados/processados/plataforma/saidas/ac451718-ee1a-42c9-93e7-2b3d939ff3d5.parquet`
  (72.256 linhas = 1.129 pares × 64 amostras; sha256 `926af3d8…`). Inspeção: 100% válida, sem
  coluna `assistant`, `lora_path` correto (sem `-smoke`).
- **T8** (`importar` + `congelar-limiar`, variante `lora`, método `cross_encoder_lora`): limiar
  escolhido 0,890625 (=57/64). Diagnóstico limpo (0% inválidas, 0 pares sem predição).
  - Métricas de validação (onde estão): `resultados/treino/limiar_pxp_cross_encoder_lora.csv`.
  - Predições: `resultados/predicoes/produto_produto_validacao_cross_encoder_lora.parquet`.
  - **Congelamento (ato único):** `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`,
    `congelado_em: 2026-12-03`. A partir daqui, `scripts/05_finetuning.py` e
    `configs/finetuning_pxp.yaml` ficam travados para esse método, até T11.

### 3.1 Decisão: busca de hiperparâmetros fica para depois

O autor perguntou sobre testar outros hiperparâmetros (GPU rápida e barata, autorização de uso dada
verbalmente por alguém chamado contato da Dharma-AI — **não documentado em nenhum ADR, só mencionado nesta
conversa**). Decisão tomada: **garantir o resultado principal primeiro** (ir até o fim do
pipeline), e só então abrir uma trilha separada de hiperparâmetros — com **adaptador de outro
nome** (ex. `pxp-hp1`) e **YAML próprio**, nunca tocando `configs/finetuning_pxp.yaml` nem
`scripts/05_finetuning.py` enquanto o `pxp`/`cross_encoder_lora` não tivesse passado por teste e
TAIL (regra que valeu até a seção 6 abaixo). **Essa trilha ainda não foi iniciada**: nenhum YAML
novo foi criado, nenhum hiperparâmetro específico (rank do LoRA? learning rate? épocas?) foi
decidido.

## 4. T9-T11 — Teste e TAIL do LoRA

- **T9** (teste): task `0f317924-cc43-49f4-a830-260b4ba601b3`, `DONE`. 18.560 linhas (290×64).
- **T10** (TAIL): task `4a435c0b-6906-4c3d-9b64-853d2d737b25`, `DONE`. 76.800 linhas (1.200×64).
- **T11** (`importar` dos dois, usando o limiar já congelado 0,890625): 0 pares sem predição nos
  dois. Predições em `resultados/predicoes/produto_produto_{teste,tail_benchmark}_cross_encoder_lora.parquet`.

## 5. Lacuna de download: RESOLVIDA DE VEZ

Bloqueava desde 02/12 (`docs/retomada_sessao_2026-12-02_noite.md`). Nesta sessão:

- **contato da Dharma-AI** liberou um perfil `DataScientist` numa conta nova, **"nonprod"**
  (`<CONTA_AWS_NONPROD>`), no mesmo SSO (`https://<PORTAL_SSO_AWS>/start/`) usado antes só para a
  conta `<CONTA_AWS_ANTERIOR>` (que nunca teve acesso ao bucket certo).
- **Configurado nesta máquina** (`~/TCC`, que nunca tinha tido SSO da Dharma — só
  chaves estáticas de uma conta "juit" sem relação nenhuma): perfil `dharma-nonprod-datascientist`
  em `~/.aws/config`, via `aws configure sso`. Testado com sucesso:
  `aws sts get-caller-identity --profile dharma-nonprod-datascientist` → conta `<CONTA_AWS_NONPROD>`,
  role `DataScientist`, usuário `PedroVieira`.
- **Bucket confirmado acessível:** `s3://<DHARMA_S3_BUCKET>` (`us-east-2`). Prefixos
  confirmados:
  - `teams/dharma/datasets/tcc-em/inferencias/<pasta>/saida/data.parquet` — saídas de inferência.
    **O nome real do arquivo é sempre `data.parquet`**, nunca o que o payload pede em
    `file_name_df_inferences` (ex. pediu `saida.parquet`, a plataforma grava `data.parquet` —
    mesmo padrão do bug já registrado CD-43).
  - `teams/dharma/models/dharma/tcc-em/qwen35-2b-pxp-lora-s42/revisions/best/weights/...` —
    checkpoints de treino (confirma a existência de uma pasta `revisions/best/` separada).
- **A partir de agora, baixar é**:
  ```
  aws s3 cp "s3://<DHARMA_S3_BUCKET>/teams/dharma/datasets/tcc-em/inferencias/<pasta>/saida/data.parquet" \
    "dados/processados/plataforma/saidas/<task_id>.parquet" --profile dharma-nonprod-datascientist
  ```
  `<pasta>` vem do campo `folder_df_inferences` em `payload_censurado.pipeline_configurations` do
  registro de execução local (`resultados/treino/execucao_pxp_*_<task_id>.json`).
- **Não depende mais dos contatos da Dharma-AI.** Pendência leve: avisar os dois e quem cuida do
  e-mail de "acessos" (pedido formal enviado antes da liberação da Ana) que já foi resolvido, para
  não ficar pedido duplicado em aberto.
- A sessão SSO expira como a broker key do Samsara — renovar com
  `aws sso login --profile dharma-nonprod-datascientist` no início de cada sessão de trabalho.

## 6. T12-T16 — Zero-shot completo (Qwen, sem adaptador)

Mesma sequência do LoRA, variante `zero_shot`, método interno `llama_zero_shot` (nome histórico,
ver seção 8.2). Todas as saídas confirmadas com `model_id = Qwen/Qwen3.5-2B` e `lora_path = None`.

| Task | Conjunto | Task id | Linhas |
|---|---|---|---|
| T12 | validação | `340bfe1b-952c-4475-a930-2ac88265832b` | 72.256 |
| T14 | teste | `5e2193f5-bc1a-4651-a884-5b27350fd978` | 18.560 |
| T15 | TAIL | `280a856a-444f-4e2c-abef-22c55eb0e30f` | 76.800 |

- **T13** (`importar` validação + `congelar-limiar`, método `llama_zero_shot`): limiar 0,671875.
  Congelamento: `configs/congelamento_avaliacao_pxp_llama_zero_shot.json`.
- **T16** (`importar` teste + TAIL, limiar congelado): 0 pares sem predição nos dois.
- Todas as saídas baixadas em `dados/processados/plataforma/saidas/<task_id>.parquet` (fora do
  git), direto do S3 com o perfil novo (seção 5), sem precisar do contato da Dharma-AI.

## 7. T17-T18 — Congelar e rodar o script 06 (primeira execução real)

### 7.1 Antes de congelar: correção em `configs/exportacao_resultados.yaml`

`ablacao.variantes` estava `[sem_augmentation, sem_negativos_dificeis, sem_tail]` — nomes que não
existem em nenhuma parte do código. Corrigido para `[sem_sintetico]`, a única variante que
`scripts/05_finetuning.py` realmente suporta (`VARIANTES_ABLACAO = ("sem_sintetico",)`), que mede
o efeito dos 1.139 positivos sintéticos do Dataset Generator (ADR-0022) no resultado final.

### 7.2 Congelamento (T17)

`configs/congelamento_exportacao.json`, `congelado_em: 2026-12-03`. Insumos:
`scripts/06_avaliacao_exportacao.py`, `configs/exportacao_resultados.yaml`,
`configs/avaliacao.yaml`, `configs/congelamento_avaliacao.json`. **Este registro foi apagado e
regerado duas vezes** nesta sessão (ver 7.3), porque cada correção no script 06 muda o sha256 do
script e invalida o registro anterior — está tudo bem, é o comportamento esperado do mecanismo.

### 7.3 Dois bugs achados e corrigidos em `scripts/06_avaliacao_exportacao.py`

**Bug 1 — escala do gate do pipeline progressivo.** `melhor_lexical()` escolhia o BM25 como
"melhor lexical" na validação (F1 ponderado 0,5106 contra 0,5052 do TF-IDF — margem de ruído), mas
o score bruto do BM25 é ilimitado (limiar ~21,8 na validação, não em [0,1]), incompatível com a
grade fixa do gate (`[0,5; 0,7; 0,9]`, pensada para 0-1). Antes do fix: 93,8% dos pares do teste
"resolvidos sem SLM" com 2,9% de precisão, ΔF1 catastrófico (~-0,79) — número sem sentido.
**Fix:** nova constante `LEXICAIS_ESCALA_01 = ("tfidf", "jaccard", "levenshtein")` antes de
`melhor_lexical`; o cálculo do gate agora filtra os candidatos a essa lista antes de escolher. Não
afeta a escolha da referência do McNemar (`escolher_referencia`), que pode seguir usando BM25 se
precisar. Depois do fix: gate = TF-IDF, resultado coerente (limiar 0,90 resolve 0,8% dos pares com
92,9% de precisão, ΔF1 ≈ 0, não significativo).

**Bug 2 — rótulo "LLaMA zero-shot" errado.** `NOMES_METODOS["llama_zero_shot"]` dizia
`"LLaMA zero-shot"` nas tabelas e figuras, mas o modelo real usado nas 3 inferências zero-shot
(confirmado no `model_id` de cada parquet baixado, seção 6) é `Qwen/Qwen3.5-2B` (ADR-0025) — "LLaMA"
é só o nome interno do método, que sobrou do ADR-0002 (Llama 3.2 3B) e nunca foi atualizado quando
o modelo trocou. **Fix:** `NOMES_METODOS["llama_zero_shot"] → "Qwen zero-shot"` (só o texto de
exibição; nomes internos de método e de arquivo continuam `llama_zero_shot` de propósito — mudar
isso exigiria renomear artefatos já congelados, sem ganho para o leitor). Confirmado: a string
"LLaMA zero-shot" não aparece mais em nenhuma das 9 tabelas `.tex` que a continham.

Depois de cada fix: `ruff check` limpo, `mypy` limpo, os 23 testes de
`tests/test_integracao_06_exportacao.py` passando. **`make check` completo (suíte inteira) não foi
rodado depois dos fixes** — rodar antes de qualquer commit.

**Possível trabalho futuro, não feito:** varredura por "Llama" residual no resto do repositório
(specs, docs, outros nomes de exibição) — pode haver mais lugares com nome desatualizado da troca
de modelo (ADR-0002 → ADR-0025). O próprio `docs/pendencias_autor.md` já tinha um item pendente
sobre isso (D20, "atualizar o parágrafo de zero-shot no `main.tex`") — ainda não feito, e agora
tem mais um exemplo concreto do mesmo problema.

### 7.4 T18 — resultado da execução

28 arquivos gravados, 6 métodos avaliados (`cross_encoder_lora`, `llama_zero_shot`, `tfidf`,
`bm25`, `levenshtein`, `jaccard`), 3 conjuntos (validação, teste, TAIL). Único aviso: seção de
ablação ausente (esperado, `sem_sintetico` ainda não foi treinada/rodada).

## 8. Onde estão os resultados (para quem for escrever o texto)

Tudo gerado por `scripts/06_avaliacao_exportacao.py`, **nunca editar à mão** (regra do `AGENTS.md`).
Cabeçalho de cada `.tex` tem os hashes de proveniência (congelamento + registro de cada método).

| Conteúdo | Arquivo |
|---|---|
| Resultado principal do teste (LoRA × 5 baselines) | `latex/tcc_artigo/tabelas/tab_resultados_teste_pxp.tex` |
| McNemar (teste), geral e por estrato | `tab_mcnemar_pxp.tex`, `tab_mcnemar_por_estrato_pxp.tex` |
| TAIL (exploratório, inclui Gemini/GPT/DeepSeek já existentes) | `tab_tail_metricas.tex`, `tab_tail_mcnemar.tex` |
| Pipeline progressivo (gate TF-IDF) | `tab_pipeline_progressivo_pxp.tex`, `fig_pipeline_progressivo_pxp.{png,tex}` |
| Limiares de validação (todos os métodos) | `tab_limiares_validacao_pxp.tex` |
| Por estrato (validação, teste) | `tab_validacao_por_estrato_pxp.tex`, `tab_teste_por_estrato_pxp.tex` |
| Sensibilidade do teste | `tab_sensibilidade_teste_pxp.tex` |
| Composição do teste | `tab_composicao_teste_pxp.tex` |
| Metadados de execução do treino | `tab_execucao_treino_pxp.tex` |
| Exemplos / taxonomia de erro | `tab_exemplos_erros_pxp.tex`, `tab_taxonomia_erros_pxp.tex` |
| Kappa do reteste | `tab_kappa_reteste_pxp.tex` |
| Curvas de treino (loss train/val) | `fig_curvas_treino_pxp.{png,tex}` |
| ΔF1 e F1 com IC (figuras) | `fig_delta_f1_pxp.{png,tex}`, `fig_f1_ic_pxp.{png,tex}` |
| Ablação `sem_sintetico` | **ainda não gerado** — precisa rodar o treino com `configs/finetuning_pxp_ablacao_sem_sintetico.yaml`, predições em `resultados/predicoes/ablacao_sem_sintetico/`, limiar em `resultados/treino/ablacao_sem_sintetico/`, registro `configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_sintetico.json` |

### 8.1 Direção dos resultados (sem reproduzir os números — ver os arquivos acima)

- **Teste (resultado principal, 290 pares):** o Cross-Encoder (LoRA) bate todos os 5 baselines
  clássicos por margem grande, McNemar `p < 0,001` contra todos, nenhum IC do ΔF1 cruza zero.
- **TAIL (exploratório, outro domínio):** o Cross-Encoder (LoRA) fica **atrás** de vários baselines
  clássicos e do Gemini (resultado externo já no arquivo) — esperado (ADR-0013: domínio diferente,
  nunca foi rótulo de treino), mas desconfortável; precisa de uma seção de limitações honesta sobre
  generalização fora do domínio.
- **Zero-shot (Qwen, sem fine-tuning):** bem abaixo do LoRA no teste, confirma o valor do
  fine-tuning.
- **Pipeline progressivo:** só compensa resolver sem o SLM numa fatia bem pequena e muito segura
  dos pares (score TF-IDF ≥ 0,90); limiares mais soltos destroem o F1.

### 8.2 Nomenclatura a ter em mente ao escrever

O nome interno do método zero-shot no código é `llama_zero_shot` (histórico, ADR-0002), mas o
modelo real desde o ADR-0025 é o `Qwen/Qwen3.5-2B` — confirmado no `model_id` de toda saída. O
texto de exibição nas tabelas já diz "Qwen zero-shot" (corrigido nesta sessão, seção 7.3). **Ao
escrever o `main.tex`, nunca escrever "Llama"/"LLaMA" para o zero-shot — é Qwen.**

## 9. Dados brutos baixados nesta sessão (fora do git)

`dados/processados/plataforma/saidas/`: `ac451718…` (validação LoRA), `0f317924…` (teste LoRA),
`4a435c0b…` (TAIL LoRA), `340bfe1b…` (validação zero-shot), `5e2193f5…` (teste zero-shot),
`280a856a…` (TAIL zero-shot). Mais os dois smokes de 02/12 (`a8af331e…`, `0812cf75…`, já superados).

`dados/processados/plataforma/checkpoints/`: `trainer_state_c55cf9cb-....json` (checkpoint 2568,
completo — não usar o `-best.json` que o contato da Dharma-AI mandou, está errado, ver seção 2.1).

## 10. O que falta, em ordem de prioridade

1. **T19 — escrever o texto** da seção de resultados do `main.tex`, usando a tabela da seção 8.
   Não iniciado.
2. **Compilar o PDF** (`make latex DOC=tcc_artigo`) para conferir como as tabelas/figuras ficam —
   oferecido, não feito (o autor pediu para registrar o estado antes).
3. **Ablação `sem_sintetico`** (opcional, sem ADR): YAML pronto
   (`configs/finetuning_pxp_ablacao_sem_sintetico.yaml`), nunca rodado. O 06 já está pronto para
   recebê-la quando rodar (seção 7.1).
4. **Trilha de busca de hiperparâmetros** (seção 3.1): combinada para depois do resultado
   principal, que agora está garantido. Ainda não iniciada — hiperparâmetros a testar não foram
   decididos.
5. **`main.tex` D20** (pendência antiga, `docs/pendencias_autor.md`): atualizar o parágrafo de
   zero-shot no texto (não só nas tabelas, que já foram corrigidas aqui).
6. **Varredura por "Llama" residual** no resto do repositório — oferecida, não feita.
7. **Avisar os contatos da Dharma-AI e o e-mail de "acessos"** que o download foi resolvido via Ana (seção 5).
8. **`make check` completo** antes de qualquer commit (só os testes do 06 foram rodados depois
   dos fixes da seção 7.3).
9. **Nenhum commit nem push feito.** Branch `feat/blocagem-produto-x-produto`, muitas alterações
   locais (ver `git status`).

## 11. Verificação

Testes/lint/mypy rodados pontualmente após cada mudança de código (seção 7.3), todos verdes.
`make check` completo não rodado nesta sessão. Arquivos de código alterados:
`scripts/06_avaliacao_exportacao.py` (os 2 fixes), `configs/exportacao_resultados.yaml` (a
correção da seção 7.1). Nenhum outro script ou config tocado. O artefato "Plano de Treino" (Claude
Docs/Artifact, link em `docs/pendencias_autor.md`) **não foi atualizado nesta sessão** e está
desatualizado a partir da T5 em diante — atualizar antes de usá-lo como referência de novo.
