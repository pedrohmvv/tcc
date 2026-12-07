# Plano e runbook: do pedido de VPN à versão de 07/12 (2026-12-01)

> Entrega 2 da sessão de 2026-12-01 (tarde). Prazos do autor: versão final ao orientador em
> **07/12**, retorno em 09/12, só revisões depois, defesa até **18/12**. Decisão sobre mais
> sintéticos: **não gerar** (`docs/decisao_mais_sinteticos_pxp_2026-12-01.md`).
> Donos: **[V]** autor · **[D]** Dharma · **[C]** código/texto com aval do autor.
> Claude nunca submete job nem usa chave: todo comando com rede é do autor.
>
> **Atualização 2 (2026-12-01, noite):** o autor decidiu que o modelo principal treina **com** os sintéticos; a ablação passou a ser `sem_sintetico` (opcional). Onde este documento diz "SFT 1 sem sintético" ou cita ids `tcc-em/pxp-...`, vale `docs/retomada_sessao_2026-12-01_noite.md`.
>
> **Atualização (2026-12-01, noite):** o acesso mudou para o proxy Keycloak e o ClearML saiu do
> payload. Os comandos do §5 e a lista do §6 foram substituídos por
> `docs/migracao_samsara_proxy_2026-12-01.md` (§3 e §5).

## 1. O que já está pronto no código (sem rede, `make check` verde, 2.168 testes)

- **SFT 1 (principal; COM sintético desde 2026-12-01, ver retomada)**: o fluxo existente, com manifesto padrão `tcc-em/pxp-sft-cc5740c3` (sha `e90d14c9…`).
- **SFT 2 (ablação `sem_sintetico`, opcional)**: `--ablacao sem_sintetico` em `exportar`, `subir`, `payload`, `submeter`, `retomar`, `predizer`, `importar`, `congelar-limiar` e `exportar-run`.
  - Overlay `configs/finetuning_pxp_ablacao_sem_sintetico.yaml`: só os nomes e `incluir: false` mudam.
  - `model_id` `…/tcc-em/llama32-3b-pxp-sint-lora-s42`, `run_name` `llama32-3b-pxp-sint-lora-r16-s42`, SFT `tcc-em/pxp-sft-311d3819`.
  - Os artefatos vão para os caminhos que o 06 já lê para a ablação. O método continua `cross_encoder_lora`, então **o harness congelado não muda** (reverificado por leitura e por teste que chama o próprio 06).
- **`hf_token` opcional** (`ambiente_opcional: [hf_token]`): sem `HF_TOKEN` no ambiente, a chave some do payload e o registro anota `hf_token_no_payload: false`.
- **Tier `h100-x1`** no YAML.
- **`tokens-ab`**: lê os ids de A e B no `tokenizer.json` do Hub.

**Regra que manda na ordem:** `scripts/05_finetuning.py` e `configs/finetuning_pxp.yaml` entram no registro do limiar (`script_05`, `config`). Depois do **primeiro** `congelar-limiar`, qualquer edição nos dois quebra a importação do teste e da TAIL. Portanto `revision`, `allowed_token_ids`, `dharma_ai_tag_esperada` e qualquer subcomando novo (por exemplo, um `baixar`) entram **antes** dele.

## 2. Fila ordenada

| # | Passo | Dono | Depende de | Quando |
|---|---|---|---|---|
| 1 | Aceitar a licença do Llama 3.2 no Hugging Face. Copiar o commit (40 hex) de `meta-llama/Llama-3.2-3B-Instruct`. Baixar o `tokenizer.json` **desse commit**. Não precisa de VPN. | V | — | hoje, 01/12 |
| 2 | `tokens-ab` → ids de A e B | V | 1 | 01–02/12 |
| 3 | Preencher no YAML `modelo.revision` e `inferencia.allowed_token_ids`, com valores **seus**, nunca inventados | V (ou C com seu aval e os valores) | 1–2 | 02/12 |
| 4 | Anotar a B2 restante e rever os 6 conflitos (D13), até o **corte** | V | — | até 03/12 de manhã |
| 5 | Corte da B2: rodar o 03 sem flags → `exportar` → `exportar --ablacao sem_sintetico`. Os ids mudam se a B2 mudou; o 03 nunca com `--teste`, `--tail` nem `--congelar` | V | 4 | 03/12, manhã |
| 6 | VPN e credenciais no ambiente (Samsara, ClearML, storage, `DHARMA_ORG`) | D → V | pedido feito | **G0 ~03/12** |
| 7 | Responder o D1: tag em produção, `dry_run`, tempo-limite, cancelamento, nome exato do tier | D | — | até 03/12 |
| 8 | `subir` (4 datasets) e `subir --ablacao sem_sintetico --dataset sft`, no ambiente isolado com `dharma-ai` | V | 5, 6 | 03/12 |
| 9 | Smoke: `submeter --smoke` → `acompanhar` → ler o log (bf16, A/B em um token, VRAM, **s/passo**, tag da biblioteca). `predizer --smoke --enviar` para `lora` e `zero_shot`. Baixar e olhar as duas saídas | V | 3, 8 | **G1 ~03/12** |
| 10 | Se o smoke pedir (ids, tag, layout da saída): ajustar YAML/05 **agora**. `dharma_ai_tag_esperada` pela resposta da Dharma ou pelo log | V + C | 9 | 03–04/12 |
| 11 | **SFT 1** (`submeter`, sem `--ablacao`) → `acompanhar` → `exportar-run` | V | 10 | **G2 ~04/12** |
| 12 | Zero-shot na validação, no teste e na TAIL (não depende do treino; roda enquanto o SFT 1 treina) | V | 10 | 04/12 |
| 13 | Gate A: smoke ≤ ~1,5 s/passo **e** cota sem limite prático confirmada → **SFT 2** (`submeter --ablacao sem_sintetico`) logo depois do SFT 1. Senão, a ablação cai (§4) | V | 9, 11 | 04/12 |
| 14 | `predizer lora` na validação → baixar → `importar --conjunto validacao` → `congelar-limiar` → teste e TAIL (`predizer`, baixar, `importar`). O mesmo para `zero_shot` e, se houver, para a variante (`--ablacao`) | V | 11–13 | 05/12 |
| 15 | Avais pendentes do 06 (variantes em `exportacao_resultados.yaml`, legenda da ablação) **antes** de congelar as decisões do 06. Depois, a 1ª execução real do 06 | V + C | 14 | 05–06/12 |
| 16 | `main.tex`: resultados, limitações (sintético, ablação, desvios) | C + V | 15 | 06/12 |
| 17 | Envio ao orientador | V | 16 | **07/12** |
| 18 | Revisões; buffer da plataforma | V | 09/12 | 10–17/12 |

**Lacuna conhecida: baixar a saída da inferência.** O `importar` lê um parquet local, e o 05 não tem subcomando para baixá-lo do storage (`tcc-em/inferencias/<run_name>/saida.parquet`).
- No smoke (passo 9), baixe à mão no ambiente isolado (credencial de leitura do storage, D7) e anote o caminho real.
- Se for repetitivo, um subcomando `baixar` entra no 05 no passo 10, nunca depois do 1º `congelar-limiar`.

## 3. Gates

| Gate | Data | Passa se | Se falhar |
|---|---|---|---|
| G0 | 03/12 | VPN e credenciais funcionando (`acompanhar` de um id qualquer responde) | Avisar o orientador já. A versão de 07/12 sai com baselines e com o fine-tuned "em execução"; os números entram como ajuste depois de 09/12. |
| G1 | 03/12 | Smoke conclui (bf16, A/B em um token, prompt igual, base ≠ adaptador) e s/passo medido | OOM ou falha do LLaMA: reduzir batch/comprimento (ADR-0021 item 4, proposto); o Gemma 2 2B só com smoke próprio e ADR. |
| G2 | 04/12 | SFT 1 submetido | Até 05/12: cortar a ablação. Depois de 08/12: plano reserva (baselines + zero-shot), fine-tuned como limitação. |
| Gate A | 04/12 | s/passo ≤ ~1,5 (SFT ≤ ~1,5 h) e cota confirmada | Sem SFT 2: o texto declara que o efeito do sintético não foi medido. |

Tempo de um SFT, **estimado, não medido**: 2.440 passos (sem sintético; 2.512 com) × s/passo, mais 12 avaliações de 5.906 linhas e a partida. O smoke de 20 passos dá o s/passo real.

## 4. Riscos e cortes (nesta ordem)

| Corte | Quando | Exige |
|---|---|---|
| 1. Geração com Gemma | Já decidido: não fazer | Registrar D15 como trabalho futuro (proposta em `docs/propostas_aval_2026-12-01.md`) |
| 2. Ablação (SFT 2) | Gate A falha, ou SFT 1 não submetido até 05/12 | Nada no código (a opção fica dormente). Spec 004 RF3 e `main.tex` declaram "efeito do sintético não medido". O ADR-0022 já prevê ("primeiro a encolher") |
| 3. Adaptador pxd | Recomendo **agora**: não há fonte de treino nem teste anotado, e não cabe até 07/12 | ADR novo (rascunho `docs/rascunho_adr_0023_corte_adaptador_pxd.md`), spec 003 RF5 e `main.tex` |

Outros riscos:
- O worker não ter token do Hugging Face: o smoke falha no download; exporte `HF_TOKEN` e reenvie.
- Saturação da amostragem com K=64 enquanto o D6 estiver aberto: ameaça à PR-AUC, que vai para o texto.
- A plataforma sobrescrever um `model_id` repetido (**não verificado**): os dois SFT já têm nomes disjuntos.

## 5. Comandos, em ordem, para o dia da VPN

Sempre da raiz do repositório. Os com rede só pelo autor; credenciais só no ambiente do terminal, nunca em arquivo.

```bash
# Antes da VPN (sem rede, exceto o navegador no Hub)
uv run python scripts/05_finetuning.py tokens-ab --adaptador pxp --tokenizer ~/Downloads/tokenizer.json
#   -> editar configs/finetuning_pxp.yaml: modelo.revision: <40 hex do Hub>; inferencia.allowed_token_ids: [<A>, <B>]
uv run python scripts/05_finetuning.py payload --adaptador pxp --smoke                       # agora monta (prévia censurada)
uv run python scripts/05_finetuning.py payload --adaptador pxp --smoke --ablacao sem_sintetico

# Corte da B2 (só se você anotou mais; senão os ids não mudam)
uv run python scripts/03_construcao_dataset.py                                               # sem --teste/--tail/--congelar
uv run python scripts/05_finetuning.py exportar --adaptador pxp
uv run python scripts/05_finetuning.py exportar --adaptador pxp --ablacao sem_sintetico
uv run python scripts/05_finetuning.py subir --adaptador pxp --so-verificar
uv run python scripts/05_finetuning.py subir --adaptador pxp --so-verificar --ablacao sem_sintetico
make check

# Com VPN e credenciais (ambiente isolado com dharma-ai para o `subir`)
uv run python scripts/05_finetuning.py subir --adaptador pxp
uv run python scripts/05_finetuning.py subir --adaptador pxp --ablacao sem_sintetico --dataset sft
uv run python scripts/05_finetuning.py submeter --adaptador pxp --smoke                      # imprime o task id
uv run python scripts/05_finetuning.py acompanhar --adaptador pxp --task-id <ID>
uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante lora --conjunto validacao --smoke --enviar
uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante zero_shot --conjunto validacao --smoke --enviar
#   -> conferir log e saídas; preencher plataforma.dharma_ai_tag_esperada; qualquer ajuste no 05/YAML AGORA

# SFT 1 e zero-shot
uv run python scripts/05_finetuning.py submeter --adaptador pxp
uv run python scripts/05_finetuning.py acompanhar --adaptador pxp --task-id <ID_SFT1>
uv run python scripts/05_finetuning.py exportar-run --adaptador pxp --task-id <ID_CLEARML>   # ambiente isolado com clearml
for c in validacao teste tail_benchmark; do
  uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante zero_shot --conjunto $c --enviar
done

# SFT 2 (só se o Gate A passar)
uv run python scripts/05_finetuning.py submeter --adaptador pxp --ablacao sem_sintetico
uv run python scripts/05_finetuning.py acompanhar --adaptador pxp --task-id <ID_SFT2>

# Limiar e teste (para cada método: lora; zero_shot; lora com --ablacao sem_sintetico)
uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante lora --conjunto validacao --enviar
#   -> baixar saida.parquet (credencial de leitura do storage)
uv run python scripts/05_finetuning.py importar --adaptador pxp --variante lora --conjunto validacao --saida <saida.parquet>
uv run python scripts/05_finetuning.py congelar-limiar --adaptador pxp --variante lora --data AAAA-MM-DD
uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante lora --conjunto teste --enviar
uv run python scripts/05_finetuning.py importar --adaptador pxp --variante lora --conjunto teste --saida <saida.parquet>
uv run python scripts/05_finetuning.py predizer --adaptador pxp --variante lora --conjunto tail_benchmark --enviar
uv run python scripts/05_finetuning.py importar --adaptador pxp --variante lora --conjunto tail_benchmark --saida <saida.parquet>
```

## 6. O que NÃO foi verificado

- Se a plataforma sobrescreve um `model_id` repetido.
- O nome exato do tier (`h100-x1`).
- `dry_run` em `/v1/train/`, tempo-limite, cota e cancelamento.
- Se o worker tem token do Hugging Face.
- Se o vLLM 0.33 serve o Llama 3.2 com LoRA.
- O layout real da saída no storage.
- Os ids reais de A e B (o 32 e o 33 dos testes são valores de exemplo).
- O s/passo e o pico de VRAM.
- A versão, a licença e a cota do Gemma.
