# Registro das sessões do baseline Luna, da ablação sem TAIL e da réplica por seed (2026-12-04 a 2026-12-06)

> Para uma sessão do Claude sem memória da conversa. Fonte: as transcrições das três sessões de planejamento (`Planejamento do baseline Luna no TCC`, `Planejamento ablação sem TAIL do pxp`, `Planejamento da réplica por seed do TCC`) e conferência no repositório em 2026-12-06 (tarde).
> **Marcação:** *verificado* = li no arquivo ou rodei hoje; *relato* = está na transcrição da sessão, não reconferi no disco; *suposição* = inferência minha.
> **Nada foi commitado** (159 entradas no `git status`). Numeração de `docs/pendencias_autor.md` e do `CLAUDE.md` continuam valendo; este documento só acrescenta.

## 0. Decisão do autor, 2026-12-06

**O Plano 1 (hiperparâmetros condicional e réplica por seed) está descartado.** Não haverá busca de hiperparâmetros, nem réplica por seed, nem as seeds 43 e 44. Permanece só o que já estava decidido: configuração única, seed 42, sem busca, declarada como limitação no texto. A sessão de planejamento da réplica por seed (`2ec51277…`, aberta em 2026-12-04) foi interrompida pelo autor logo no início e **nada foi feito nela** (*relato*: nenhuma edição, nenhum arquivo). O documento `docs/plano_hiperparametros_condicional_2026-12-04.md` ganhou um aviso de descartado; não foi apagado.

## 1. Baseline `gpt-6-luna` (sessão Luna, 2026-12-04 e 2026-12-06)

### 1.1 Decisões fechadas (R1 a R5, 2026-12-04)
- **R1:** o Luna entra como **baseline externo só no 06** (opção B), fora de `METODOS_VALIDOS` do harness. O harness não foi tocado.
- **R2:** o 06 compara LoRA × Luna e também Luna × Qwen zero-shot.
- **R3:** o validador do parquet fica em `scripts/baseline_llm_luna.py`; o 06 importa.
- **R4:** o autor roda as chamadas pagas. (Em 2026-12-06 o autor pediu explicitamente que o Claude rodasse `minima`, `piloto`, `congelar` e `teste`; o Claude carregou o `.env` só dentro do subprocesso, sem imprimir nada.)
- **R5:** PR-AUC do Luna só na validação, e a validação não foi rodada (ver 1.3), então o Luna **não tem PR-AUC**.
- Deployment: `gpt-6-luna` (autor, 2026-12-04). Teto de US$ 5, raciocínio desligado (autor, 2026-12-04).
- Emendas aplicadas: spec 002 (novo RF6; RF2 corrigido de LLaMA para Qwen3.5-2B; critério de aceite), nota de 2026-12-04 no ADR-0013 (item 7: LLM só como baseline de inferência, sem rótulo), uma linha no `CLAUDE.md`, D8 em `docs/pendencias_autor.md`.

### 1.2 Código e arquivos (verificado, existem)
- `scripts/baseline_llm_luna.py` (novo, fora da numeração 01–06): subcomandos `minima`, `piloto`, `validacao`, `congelar`, `teste`, `resumo`; os que chamam a API exigem `--confirmo-gasto`. Cliente HTTP injetável, barreira de rótulo (só `descricao_a` e `descricao_b`), redação de chave/URL/host em erros, JSONL só-acrescenta com `hash_config`, teto de gasto, paradas.
- `configs/baseline_llm_luna.yaml` (pré-registro), `docs/preregistro_baseline_luna_2026-12-04.md` (aprovado), `docs/desenho_baseline_luna_2026-12-04.md` (desenho completo, R1–R5, edições do 06, estado final), `configs/congelamento_baseline_externo_pxp_gpt_6_luna.json`.
- Testes: `tests/test_baseline_llm_luna.py` (cliente falso, sem rede) e `tests/test_integracao_06_luna.py` (16).
- **06 editado só para o Luna, com descongelamento registrado** em `configs/congelamento_exportacao.json` (campo `descongelamentos`, 2026-12-04, antes de qualquer predição do Luna): `script_06` de `28b0caec6545…` para `717c0d923c43…`. O 06 rodou sem o Luna e as 28 saídas saíram byte a byte iguais (*relato*).
- Defeitos que os testes acharam no próprio script e foram corrigidos: redação não cobria o host sozinho; piloto com e sem logprobs gravava no mesmo JSONL; o CLI `teste` falhava na barreira de rótulo por colunas extras (`id_a`, `id_b`), sem custo, e o congelamento foi refeito (sha do script `0a1ed258be3a…` para `13718b0afa9b…`, registrado no pré-registro).

### 1.3 O que a API mostrou (chamada mínima, 2026-12-06, custo ≈ US$ 0,00012)
- Modelo devolvido: `gpt-6-luna-2026-09-22`. Rota `{base}/chat/completions` com `Authorization: Bearer`, base terminada em `/openai/v1`.
- `reasoning_effort: "none"` aceito (0 tokens de raciocínio). `top_logprobs` ≤ 5 (o rascunho tinha 20). `max_completion_tokens: 1` dá HTTP 400, então ficou 16. `seed` omitida (não testada, execução não reprodutível por semente). Limite de tokens por minuto em `eastus` gera 429; `tentativas_max` 6.
- **Piloto** (30 pares da validação, seed 20261204): 30/30 válidas, US$ 0,0037. O `top_logprobs` trouxe **uma só entrada**, então o score do modo (c) saturava em 0 ou 1. O autor escolheu o **modo (a)**: 3 execuções, voto majoritário, limiar 0,5 a priori. **Isso é um desvio da árvore pré-registrada**, que mandava (c); está declarado no pré-registro (seção 4) com data e motivo, decidido só com a validação.
- **Teste:** 870 de 870 chamadas HTTP 200 (3 execuções × 290 pares), 75.534 tokens de entrada, 3.480 de saída, 0 de raciocínio; custo **US$ 0,106 a preço inferido** (1,10 entrada / 6,60 saída por 1M, copiado de `configs/lote_final_sintetico_pxp.yaml`, nunca medido). Score em 4 níveis (0, ⅓, ⅔, 1).

### 1.4 Resultado no teste (290 pares, 142 `match`, versão `com_adjudicacao`)
| Método | Precisão | Recall | F1 ponderado [IC 95%] |
|---|---|---|---|
| Cross-Encoder LoRA (principal) | 0,788 | 0,913 | 0,846 [0,678; 0,957] |
| GPT-6 Luna zero-shot | 0,776 | 0,926 | 0,845 [0,679; 0,955] |
| Qwen zero-shot | 0,670 | 0,370 | 0,477 [0,228; 0,701] |

- **LoRA × Luna:** empate. ΔF1 +0,002 [−0,041; +0,045]; McNemar exato b = 7, c = 8, p = 1,000. Sem adjudicação: ΔF1 −0,011, p = 0,581.
- **Luna × Qwen zero-shot:** ΔF1 +0,368 [0,212; 0,588]; b = 98, c = 8, p < 0,001.
- Leitura: "um modelo de 2B especializado iguala um LLM comercial barato zero-shot", não "supera". Ausência de diferença é ausência de evidência (poder não calculado). Os dados são públicos, memorização do LLM não se descarta.

### 1.5 Custo computacional (`docs/custo_computacional_lora_vs_luna_2026-12-06.md`)
Escopo a pedido do autor: só o modelo final (SFT `pxp`), sem as inferências do Qwen zero-shot. Tempos vêm dos prints da aba *Resources* do webapp (1× H100 80 GB):

| Task | Fila | Execução | GPU-h |
|---|---:|---:|---:|
| Treino (`c55cf9cb…`) | 3 min | 16 min | 0,27 |
| Inferência validação (`ac451718…`) | 1 min | 15 min | 0,25 |
| Inferência teste (`0f317924…`) | 2 min | 7 min | 0,12 |
| Inferência TAIL (`4a435c0b…`) | 2 min | 15 min | 0,25 |

Cadeia mínima (treino + validação + teste): 38 min, 0,63 GPU-h; com a TAIL, 53 min. O "total" de 69 h/84 h do webapp não é tempo de computação (ignorado). Cerca de 4 min da inferência são carga fixa do modelo, então o custo por par do teste de 290 superestima o de lotes maiores. Em dólar, a **preço de lista da GCP colado pelo autor (sem fonte primária)**: inferência no teste US$ 0,56 a 1,29; cadeia mínima US$ 3,03 a 7,00. Luna: US$ 0,106 (preço inferido) ou US$ 0,009 (texto de "visão geral por IA" colado, também sem fonte primária). Conclusão qualitativa que não depende dos preços: no teste de 290 pares o Luna sai mais barato por par; o treino do LoRA é custo único; com mais vazão a comparação pode inverter. O autor orientou considerar o preço geral porque a Dharma tem parcerias com GCP e Azure.

### 1.6 T19 escrito (a pedido do autor, 2026-12-06, dentro da sessão Luna)
Seção "Resultados e Discussão" do `main.tex` preenchida: treino, validação, teste, McNemar, pipeline progressivo (sem economia útil: o único limiar sem perda de F1 evita 0,8% das chamadas), erros, benchmark da TAIL (sem transferência, F1 0,318), referência externa e custo, ameaças. LLaMA 3.2 3B trocado por Qwen3.5-2B no objetivo, nos resumos PT/EN, na escolha do SLM, no baseline zero-shot e na tabela de critérios; os dois `[a preencher]` da plataforma foram preenchidos (H100 80 GB, pico de 39,5 GB, biblioteca v0.5.9 pela API e v0.5.10 pela web). Ameaças novas achadas na escrita: os 1.139 sintéticos foram gerados pelo mesmo serviço do Luna (confirmado só pelo cabeçalho do YAML do lote); um único falso positivo no estrato [0,50; 0,70) responde por ~74% da massa ponderada de falsos positivos (precisão ponderada 0,788 contra bruta 0,94).

## 2. Ablação "sem TAIL" do `pxp` (sessão sem TAIL, 2026-12-06)

### 2.1 O que foi feito
- **Especificação e aprovação** (autor, "Aprovo", 2026-12-06): `fonte_tail.incluir` só no overlay (R1), IC do ΔF1 como critério primário (R6), `com_adjudicacao` como versão primária (R7). Pré-registro: `docs/preregistro_ablacao_sem_tail_2026-12-06.md` (hashes na seção 2, descongelamento na 3, roteiro na 4).
- **05 editado:** variante `sem_tail` em `VARIANTES_ABLACAO`; chave `fonte_tail.incluir` só no overlay `configs/finetuning_pxp_ablacao_sem_tail.yaml` (o `finetuning_pxp.yaml` **não mudou**); filtro `excluir_fonte_tail` no `exportar`, antes do sintético, conferindo origem `tail_*` e ids `tail_`. 05 novo: sha `7d4f3a92…`.
- **Testes:** `tests/test_unitario_05_sem_tail.py`, `tests/test_integracao_05_sem_tail.py`, um caso no teste de integração do 06 (uma variante presente, a outra ausente); `sem_tail` trocado por `sem_xyz` onde os testes antigos o usavam como variante desconhecida.
- **Não regressão:** `exportar --adaptador pxp` com o 05 antigo e com o novo, em cópia descartável, deu manifesto byte a byte igual ao registrado (`0d9eba92…`, SFT `4dcbc8f0`).
- **Exportação da variante:** SFT `tcc-em-pxp-sft-7aa8ce2b`, 17.313 linhas (8.218 `match`, 9.095 `nao_match`); validação, teste e TAIL com os mesmos ids do `pxp`. Dataset registrado na plataforma pelo autor.
- **Descongelamento registrado** (2026-12-06; flags `antes_de_qualquer_predicao_da_variante_sem_tail` e `depois_de_predicao_do_pxp`, ambas verdadeiras): `script_05` de `2dc1b16c…` para `7d4f3a92…` nos registros `…_cross_encoder_lora.json` e `…_llama_zero_shot.json`; `config_exportacao` de `23b50cf8…` para `0b73facd…` em `congelamento_exportacao.json` (agora com `sem_tail` em `variantes`, `configs/exportacao_resultados.yaml`). O 06 não mudou nesta sessão.

### 2.2 Execução (tudo pelo autor na Samsara/AWS; Claude fez `importar`, `congelar-limiar` e o 06)
- **Treino** (task `96dd05c5…`, ~10 min de execução): 1.084 passos (542 por época × 2), contra 2.568 do `pxp`. **Melhor checkpoint 400** (`eval_loss` 0,00428; o `pxp` usou o 1.400 com 0,00369), `eval_loss` final 0,00621, maior pico 0,0106 no passo 600. Hiperparâmetros idênticos aos do `pxp` (lidos do run). O `trainer_state.json` do checkpoint final fica em `…/checkpoint-1084/weights/trainer_state.json` (não em `checkpoint-1084/`).
- **Validação** (task `7473a35f…`, ~15 min): 1.129 pares, 0 sem predição, limiar P2 **0,90625** (`pxp`: 0,891; IC [0,484; 1,0]); F1 ponderado 0,767 contra 0,776; PR-AUC 0,690 [0,460; 0,917] contra 0,704 [0,486; 0,909]. Validação não separa os modelos (24 positivos). `congelar-limiar` rodado depois, com aval ("Pode"): registro `configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json`.
- **Teste** (task `71ec6dcd…`, ~9 min): 290 ids, 0 sem predição. A TAIL de inferência (D8) ficou de fora, conforme o pré-registro.

### 2.3 Resultado (teste, `com_adjudicacao`)
| | Valor |
|---|---|
| F1 ponderado `sem_tail` [IC] | 0,896 [0,824; 0,946] |
| F1 ponderado `pxp` | 0,846 [0,678; 0,957] |
| **ΔF1 (`sem_tail` − `pxp`)** | **+0,050 [−0,070; +0,204]** |
| McNemar exato (b / c) | 8 / 10, p = 0,81 |
| Sensibilidade `sem_adjudicacao` (281 pares) | ΔF1 +0,062 [−0,053; +0,216], b = c = 8, p = 1,0 |

**Desfecho pela regra do pré-registro: empate** (o IC do ΔF1 inclui 0). Não é evidência de equivalência: só 18 de 290 pares discordam, poder não calculado, uma só seed, 1.084 contra 2.568 passos. O F1 ponderado maior com b < c não é contradição (ponderação por estrato contra contagem sem peso). **O `pxp` continua o modelo principal** (promover a `sem_tail` exigiria ADR novo e seria seleção pelo teste). H1 ("a TAIL não ajuda") não foi confirmada nem refutada.

### 2.4 Texto e specs
- `main.tex`: nova subseção 7.5 ("Ablação: treino sem os dados da TAIL"), Tabela gerada pelo 06 (`tab_ablacao_pxp.tex`, via `\input`), ajustes em delimitações, ameaças à validade (ablação com pouco poder) e trabalhos futuros. PDF compilado depois (sem referência indefinida).
- Spec 004 RF3 (fator "com/sem TAIL" executado, com desfecho) e spec 003 (overlay `sem_sintetico` e `sem_tail`, seção `fonte_tail`) emendadas.
- O 06 reproduz CSVs e PNGs byte a byte, mas os `.tex` e o relatório mudam: o cabeçalho de proveniência leva o hash do YAML e dos registros, que mudaram de propósito. O corpo dos `.tex` não foi comparado.

## 3. Estado verificado hoje (2026-12-06, tarde)
- `make check`: **2.294 testes passaram, 1 pulado**; lint e mypy verdes.
- `main.tex`: 616 linhas; seção "Resultados e Discussão" com subseções de treino, limiar/validação, teste, comparação estatística, ablação, pipeline progressivo, erro, TAIL, referência externa e custo, ameaças.
- Marcadores ainda no `main.tex` (verificado por grep): `[a definir]` em linhas 196, 278, 280, 295 (tamanho do teste de cada fatia, uso da ferramenta de geração, unidade de partição); `[a confirmar]` em 278 e 346 (forma de citação da TAIL) e em 518 (fonte e data dos preços de lista; preço do Luna assumido); linha 333 ainda diz "etapa em execução" para a blocagem produto × produto, embora `tab_recall_blocagem_pxp.tex` exista.
- `fig_curvas_treino_pxp.tex` traz `\fonte{... a partir do teste produto × produto anotado}`, errado para uma figura de curvas de treino (gerado pelo 06; arquivos gerados não se editam à mão, então a correção exige editar o 06, com descongelamento).
- Predições existentes: `resultados/predicoes/ablacao_sem_tail/` (validação e teste) e `resultados/predicoes/externos/produto_produto_teste_gpt_6_luna.parquet`.
- `.env` está no `.gitignore`; `resultados/*` também. **`dados/processados/anotacoes*.csv` não está ignorado** (exceção no `.gitignore`), então um `git add -A` colocaria as planilhas anotadas no commit (B3).

## 4. O que falta para finalizar (por prioridade; versão final ao orientador em 07/12, retorno 09/12, defesa até 18/12)
1. **Revisar o texto** (autor) antes de 07/12: a subseção 7.5 e a seção de custo são redação do Claude; conferir o parágrafo que diz o que o empate permite concluir; resolver os marcadores da seção 3; conferir a afirmação de que os sintéticos vieram do serviço do Luna; a análise de erro é só heurística (os 18 erros do LoRA não foram revistos); declarar o que ficou de fora (embeddings genéricos, MRR/Recall@K, ablação sem sintéticos, fatia produto × dicionário).
2. **Contato da Dharma-AI:** preço da hora do `h100-x1`, preços e cota reais do `gpt-6-luna` no Azure, teto numérico. Sem eles o texto fica com faixa e limite superior. A fonte e a data dos preços de lista precisam ser confirmadas ou o trecho rebaixado.
3. **Rotacionar a chave do Azure:** o conteúdo do `.env` entrou no contexto da sessão Luna (o arquivo estava aberto no IDE) e consta na transcrição em disco. Decisão do autor.
4. **Commit e push** (autor): nada commitado; os pré-registros (Luna e sem TAIL) dizem que o sha vale pelo commit do autor. Revisar o `git diff` do `main.tex` (acumula edições de várias sessões), do `uv.lock` (2.090 linhas alteradas) e do `pyproject.toml`; não usar `git add -A` cegamente (B3, B1).
5. **Opcionais, fora dos pré-registros:** D8 (a `sem_tail` no benchmark da TAIL, exige código novo no 06); ablação `sem_sintetico` (YAML pronto, nunca rodada); correção do `\fonte` da figura de curvas (exige descongelar o 06).
6. **Defesa (18/12):** `docs/checklist_defesa.md` existe como template; não verifiquei o estado de slides ou ensaio.
7. **Documentação:** o `CLAUDE.md` ainda traz "Estado em 2026-12-02 ... nenhum job real enviado ainda", defasado; atualizar ou apontar para este registro (exige aval).

## 5. Conflitos e cuidados
- Congelamento: o 05 mudou depois das predições do `pxp` e o 06 mudou para o Luna; ambos com descongelamento registrado e provas de não regressão. Qualquer nova edição no 05, no 06, no harness ou nos YAMLs congelados exige novo descongelamento registrado e aval.
- Desvio declarado do Luna: modo (a) no lugar de (c) (seção 1.3).
- `CLAUDE.md` proíbe LLM rotular teste ou validação; o Luna só prediz e nenhuma saída vira rótulo (nota no ADR-0013, RF6 da spec 002). Uso da chave: liberado verbalmente pelo contato da Dharma-AI em 2026-12-04, sem registro escrito (D8).
- Não reabrir sem novo ADR: Cross-Encoder único (ADR-0001), produto × produto principal (ADR-0014), regras de match por tipo de par (ADR-0013), proibição de LLM em teste e validação (ADR-0004/0013), sem busca de hiperparâmetros (decisão de 2026-12-04, reafirmada com o descarte do Plano 1).
