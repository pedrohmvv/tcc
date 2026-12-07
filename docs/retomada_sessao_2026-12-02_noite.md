# Retomada: sessão de 2026-12-02 (noite), smoke real na plataforma

> Estado ao fim da sessão. Leia junto com `docs/estado_consolidado_para_subir_treinos_2026-12-02.md`
> (porta de entrada, escrita no fim da tarde — este arquivo registra o que mudou desde lá) e o
> artefato "Plano de Treino" (link em `docs/pendencias_autor.md`, ou pergunte ao autor).
> Prazos do autor: versão final ao orientador em **07/12**, retorno em 09/12, defesa até **18/12**.
> Regra de trabalho: o Claude nunca lê nem usa a chave da Samsara, nunca submete job nem faz
> upload; todo comando com rede ou GPU é do autor.

## 1. Em uma frase

T0 a T4 do plano de treino concluídas. O smoke de treino e os dois smokes de inferência (LoRA e
zero-shot) terminaram `DONE` na plataforma, confirmando os 4 critérios de aceite do smoke da spec
003. Nada mudou no `05` nem no YAML. Pronto para o T5 (SFT principal, 2.568 passos). A lacuna de
download da saída da inferência segue **aberta**, só contornada manualmente hoje.

## 2. Incidente de infraestrutura (resolvido)

O primeiro envio do smoke de treino (task `9b9893c1-ab29-4d3c-ae7c-3347b7eb93d5`, 2026-12-02
20:51:25Z) foi para `RUNNING` e caiu com `Can't initialize NVML` / `ValueError: Your setup doesn't
support bf16/gpu` — o pod não tinha GPU real anexada, apesar do tier pedido ser `h100-x1`. A
sequência de estados (`RUNNING` → `QUEUED` de novo → `RUNNING` → `FAILED`) e um campo
`fake_accelerator_outcome`/`fake_accelerator_lifetime_seconds` que apareceu no `payload` resolvido
pela plataforma (mas **não** estava no `raw_task` que o autor enviou) sugeriam um acelerador
simulado/expirado. Levado ao contato da Dharma-AI; ele confirmou: "era uma GPU que tinha dado pau. Os nós
voltaram." Incidente de infraestrutura da Dharma, não do 05/YAML/dataset.

## 3. Smoke de treino (T2) — repetido com sucesso

Reenvio: task `313df968-b818-4f0d-aba5-1666f4c40f33`, 2026-12-02T23:04:23Z.

- `RUNNING` 23:06:39Z → `DONE` 23:11:41Z (~5min02s de `RUNNING`; ~2min16s de fila antes).
- `mensagem_final`: "WorkItem is Succeeded."; `tier_executado`: `h100-x1`;
  `versoes_logadas.dharma_ai_version`: `v0.5.9+unknown`.
- `hf_token_no_payload: false` e mesmo assim concluiu — **fecha a pendência D3/D-worker-HF-token**:
  o worker não precisa do `HF_TOKEN` do autor para o Qwen3.5-2B.
- **Não obtido**: log de texto do pod (rota `/v1/k8s/logs` voltou vazia nas duas vezes tentadas,
  provavelmente porque o pod já tinha sido limpo) e o `trainer_state.json` do checkpoint. Portanto
  **sem número de loss/eval_loss do smoke** e **sem s/passo medido por log** — só o tempo total da
  task, que inclui download do modelo, duas avaliações completas (passos 10 e 20) e dois
  checkpoints salvos, não representativo do s/passo real de treino.
- Registro: `resultados/treino/execucao_pxp_treino-smoke_313df968-b818-4f0d-aba5-1666f4c40f33.json`.

## 4. Smoke de inferência LoRA (T3) — verificado ponta a ponta

Task `a8af331e-7463-4813-a3c8-c8a2eb4ffdca`, enviada 23:15:53Z, `DONE` 23:22:37Z.

**Lacuna de download, confirmada bloqueada nos dois caminhos documentados:**
- `05 baixar` (biblioteca `dharma-ai[runtime]` via `uv run --with`): **instala e roda sem problema
  no Python 3.14** (resolve a pendência CD-46, nunca verificada antes) — mas falhou com
  `botocore.exceptions.ClientError: 403 Forbidden` no `HeadObject`. Diagnóstico: a credencial AWS
  local (`aws sts get-caller-identity`) é de **outra conta inteira** (`<CONTA_AWS_OUTRA>`,
  `arn:aws:iam::<CONTA_AWS_OUTRA>:user/<USUARIO_IAM>`), sem nenhuma
  relação com a Dharma. Não é ajuste fino de permissão: não existe credencial AWS da Dharma nesta
  máquina.
- Webapp: o dataset de saída aparece no catálogo (`pxp-validacao-lora-smoke-r1-deabdf6f`, horário
  bate exatamente com o fim da task) como **"Legacy (deprecated)"**, 0 linhas, sem prévia, sem
  botão de download — bate com o bug já registrado (CD-43: "o registro automático da saída sai como
  LEGACY com caminho inexistente").
- **Contornado**: pedido manual à equipe da Dharma (contatos da Dharma-AI), passando o `task_id` e os
  campos `folder_df_inferences`/`file_name_df_inferences` do payload censurado (sem segredo). Eles
  pescaram o arquivo no S3 e mandaram por fora; o autor baixou em `~/Downloads/` e o Claude copiou
  para `dados/processados/plataforma/saidas/<task_id>.parquet` (fora do git).
- **Isso não escala.** Vai se repetir no T6 (`trainer_state.json` do SFT real) e, em escala muito
  maior, nas inferências de validação completa (72.256 linhas), teste (18.560) e TAIL (76.800).
  Precisa de solução durável (credencial AWS de leitura de verdade, ou correção do bug do catálogo)
  **antes** de T6/T7.

**Verificação do conteúdo (640 linhas = 10 ids × 64 amostras):**
- Nenhuma coluna `assistant` — **resolve o risco R7/lacuna L2**: o `importar` não teria recusado
  nada; nenhuma mudança necessária no 05.
- `model_answer`: só `A` (11) e `B` (629), **zero** `error_message`.
- `num_output_tokens`: **sempre exatamente 1**, nas 640 linhas — a prova mais forte disponível de
  que a letra é o único token gerado (resolve o risco R4 sobre a máscara `allowed_token_ids`
  esconder desalinhamento).
- `finish_reason`: sempre `"length"` (esperado com `max_tokens: 1`).
- `dataset_id`: `tcc-em-pxp-validacao-30b26cd4:validation` — formato exato que o `importar` espera.
- `lora_path`: `dharma/tcc-em/qwen35-2b-pxp-lora-s42-smoke` — adaptador certo, sufixo `-smoke`
  presente (o `importar` real recusaria isso de propósito; é por isso que a saída do smoke não
  passa pelo `importar` — lacuna L3, contornada com inspeção manual via pandas).
- `num_input_tokens`: 95–111 (bem dentro de `max_length: 256`/`max_model_len: 1024`).
- **Tempos reais** (não estimados): `server_startup_time_seconds` 258,65s (~4min19s, quase todo o
  tempo da task); `total_inference_time_seconds` 6,43s para as 640 requisições (~100 req/s);
  `avg_time_per_item_seconds` 0,01004s. Recalculando linearmente para os conjuntos reais:
  validação completa (72.256 req) ≈ 16 min; teste (18.560) ≈ 7,4 min; TAIL (76.800) ≈ 17,2 min
  (startup ~4,3 min + inferência à mesma taxa). Mais preciso que a estimativa anterior ("10 a 15
  min"), mas ainda extrapolação de uma amostra de 10 linhas.

**Checagem informal (fora do pipeline oficial) contra o rótulo real:** os 10 pares do smoke são
**todos `nao_match`** (a validação inteira tem só 25 `match` em 5.906 pares, 0,4%; a amostra do
smoke pegou as 10 primeiras linhas, não uma amostra estratificada). "10/10 acerto" não significa
nada — um modelo que sempre responde `nao_match` acertaria igual. Isso **não é o resultado oficial
do smoke**: não foi gravado em `resultados/predicoes/`, não passou pelo `05 importar` (que recusa
adaptador `-smoke` de propósito) e não substitui a validação completa (1.129 pares dentro da
blocagem, 24 `match`) que vai rodar depois do SFT real.

## 5. Smoke de inferência zero-shot (T3b, extra) — fecha o último critério de aceite

Task `0812cf75-581e-4e10-8301-8236fdd65ed3`, `DONE`. Mesmos 10 pares, sem adaptador
(`model_ref` ausente, `lora_path` todos `None`, `model_id` = `Qwen/Qwen3.5-2B` puro).

- `model_answer`: `A` 188 / `B` 452 (29,4% `A`, contra 1,7% do LoRA).
- Comparação por id: em **todos os 10 pares**, o score do zero-shot é maior que o do LoRA
  (diferenças de 0,125 a 0,422) — efeito sistemático, não ruído.
- **Fecha o critério de aceite da spec 003** "predições base × adaptador diferentes", que não
  tinha sido verificado antes de hoje (lacuna L4).
- Mesmo mecanismo confirmado de novo: `num_output_tokens` sempre 1, sem coluna `assistant`.

## 6. Estado dos 4 critérios de aceite do smoke (spec 003)

| Critério | Status |
|---|---|
| bf16 confirmado no log | Indireto — sem erro de dtype/GPU nos 3 runs bem-sucedidos (diferente do erro explícito do incidente de infraestrutura); nunca confirmado por texto de log |
| Rótulo em um único token | ✅ confirmado 2× (`num_output_tokens` sempre 1, 1.280 linhas) |
| Prompt de treino = prompt de inferência | ✅ garantido por construção (mesmo `template_sha256` nos registros de T2 e T3) |
| Predições base × adaptador diferentes | ✅ confirmado (seção 5) |

## 7. Pedido de abertura de exceção ao `CLAUDE.md` — negado

O autor pediu para editar o `CLAUDE.md` e remover a proibição de usar o Model Evaluator da
plataforma (variante determinística, não LLM-as-judge), e pediu ajuda para preencher o formulário
do módulo Evaluation do webapp, para tentar contornar a lacuna de download. **O Claude recusou os
dois pedidos** e não editou nada. Motivos registrados na conversa, com fonte:
- A proibição já cobre explicitamente o avaliador determinístico (`apoio-dharma/referencia/
  05_inferencia_e_avaliacao.md`, §1 e §4: "`metric_evaluator`... não tem PR-AUC/limiar/pesos/IC;
  duplicaria o harness"; checklist do mesmo arquivo: "Não usar Metric/Direct/Agent Evaluator...").
- Mesmo o avaliador determinístico exigiria subir o rótulo real da validação para a plataforma
  para calcular `accuracy`/`exact_match` de verdade — o que quebraria a regra separada de que o
  gabarito de validação/teste/TAIL nunca sai do repositório local (ADR-0021 item 6).
- Reabrir essa decisão, se um dia for desejado, segue o processo do próprio projeto: justificativa
  explícita e um ADR novo (como feito para as exceções do Dataset Generator, ADR-0022), não uma
  edição rápida em CLAUDE.md no meio de um bloqueio operacional.
- **Nada foi alterado no `CLAUDE.md` nem em nenhum outro arquivo de regra.**

## 8. Esclarecimento sobre o desbalanceamento da validação (para a defesa)

Durante a sessão o autor questionou como justificar "25 match em 5.906 pares" (0,4%) como métrica
de avaliação. Números verificados nos arquivos reais:

- **Teste (290 pares, o resultado principal do TCC):** 142 `match` / 148 `nao_match` —
  praticamente balanceado (49%). É esse conjunto que compara o modelo aos 6 baselines com McNemar.
- **Validação bruta (5.906 pares):** 25 `match` / 5.881 `nao_match` (0,4%) — não é o que o limiar
  usa diretamente.
- **Validação dentro da blocagem, usada para escolher o limiar** (de
  `resultados/metricas/validacao_pxp_por_estrato.csv`, já congelado em 16/11): amostra estratificada
  de **1.129 pares** (24 `match`), tirada de uma população de **428.731 pares candidatos** que a
  blocagem gera de verdade, com peso de inclusão (N_h/n_h) conhecido por estrato (343 a 1.445). O
  desenho concentra anotação nos estratos ambíguos (score médio) e usa regras quase determinísticas
  nos extremos (texto idêntico ⇒ quase sempre match; dígito divergente ⇒ quase sempre não-match).
- **Justificativa para a banca:** o universo de candidatos da blocagem tem poucos verdadeiros
  positivos (normal em Entity Matching); por isso o limiar usa amostragem estratificada com peso
  conhecido e maximiza F1 ponderado (nunca acurácia simples); o teste final é balanceado por
  desenho. Limitação já documentada (não nova): IC do limiar largo nos estratos de score alto
  (3, 10 e 1 par amostrados).

## 9. O que falta, em ordem

1. **Resolver a lacuna de download antes de precisar dela em T6/T7** — credencial AWS de leitura
   de verdade ou correção do bug "Legacy" do catálogo. Mensagem já enviada ao grupo da Dharma hoje
   à noite, aguardando resposta.
2. **T5 — SFT principal**: `submeter --adaptador pxp` (sem `--smoke`), 2.568 passos, 1 a 2h
   estimadas (s/passo real ainda não medido por log; só o tempo total da task vai dar uma ideia).
3. **T6 — curvas**: precisa do `trainer_state.json` do checkpoint do SFT real; mesma lacuna de
   download do item 1.
4. Daí em diante, o plano de treino segue como documentado (T7 a T19, mais a ablação opcional).

## 10. Verificação

Nenhum arquivo de código ou configuração foi alterado nesta sessão (`05`, YAML, `CLAUDE.md`
intocados). Arquivos novos: este documento, o adendo em
`docs/estado_consolidado_para_subir_treinos_2026-12-02.md`, e as saídas baixadas (fora do git) em
`dados/processados/plataforma/saidas/`. O artefato "Plano de Treino" foi atualizado (versão 2) com
o mesmo conteúdo deste documento, resumido.
