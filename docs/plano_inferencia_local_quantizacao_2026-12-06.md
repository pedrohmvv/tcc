# Plano: inferência local do modelo final e quantização (2026-12-06)

> **Atualização (2026-12-06, noite): plano EXECUTADO.** Pré-registro v1 aprovado, todas as variantes rodadas na validação e no teste; resultados e decisões em `docs/registro_sessao_inferencia_local_2026-12-06.md`. O texto abaixo é o plano original, mantido. Mudanças em relação a ele: o custo em dólar da energia foi **retirado** pelo autor (relata-se memória, tempo, CPU e GPU); GGUF não foi implementado; a regra do `uv.lock` foi revogada.

> **Estado: plano APROVADO pelo autor em 2026-12-06 ("Aprovo o plano"). Nada foi executado.** Nenhum peso baixado, nenhuma inferência rodada, nenhum arquivo do repositório alterado além deste. Pré-registro: ainda não escrito (T1). Marcação: **[V]** li no arquivo ou rodei em 2026-12-06; **[F]** fonte oficial consultada em 2026-12-06 por um subagente; **[S]** suposição; **[?]** não sei.
> **Não aprovado ainda (avais separados):** notas nos ADRs, AGENTS.md, CLAUDE.md e spec 004 (seção g); caminho das tabelas (integrar ao 06 ou script auxiliar); o que entra no `main.tex` de 07/12; validação local de 1.129 pares; tarifa de energia e uso do `powermetrics`.

## Correção após o T0 (2026-12-06, mesmo dia)
**`revisions/best/` não é o melhor checkpoint.** Os dois adaptadores têm sha256 diferentes, e o `trainer_state.json` da pasta `best` marca `global_step 200` (`eval_loss` 0,0147; o melhor do treino foi o passo 1.400, 0,00369). Fonte do L1: **`weights/`** (sem versão, "final"), sha `ff90bf2b…`. **Verificado depois, no mesmo dia, por sha256 em fluxo no storage:** `weights/` = `checkpoint-1400` (`ff90bf2b…`, o melhor do treino), `revisions/best/` = `checkpoint-200` (`dff3ee62…`), `checkpoint-2568` = `c4e6f5a7…` (diferente dos dois); a frase do `main.tex` de que o passo 1.400 é o usado nas inferências fica **mantida**. Continua **suposição** que o L0 tenha usado `weights/` (o `model_ref` do payload não leva revisão); a fumaça (T6) confirma, com o `checkpoint-200` como controle negativo. Onde este plano diz "`final` × `best`", ler com esta correção; os dois ficam no pré-registro (seção 3 e 5). O `tokenizer.json` do base na revisão fixada confere com o YAML (`5f9e4d49…`).

## 0. Fatos conferidos
- `make check`: 2.294 testes passam, 1 pulado [V]. `git status`: 162 entradas, não as 159 do registro (não investigado) [V].
- Limiar congelado: **0,890625 (= 57/64)** [V: `resultados/treino/limiar_pxp_cross_encoder_lora.csv`; registro `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`].
- Scores do L0 no teste (290 pares) [V]: 108 em 0, 130 em 1, 52 intermediários, 31 valores distintos; só 16 pares entre 0,75 e 1 podem trocar de lado no limiar por ruído de amostragem.
- Como o L0 rodou [V: `resultados/treino/execucao_pxp_teste-lora-r1_0f317924….json`]: vLLM bf16, `enable_lora: true` (adaptador **não mesclado**), `max_lora_rank: 16`, `num_samples: 64`, `temperature: 1.0`, `allowed_token_ids: [32, 33]`, `max_tokens: 1`, `model_ref.model_id = …/tcc-em/qwen35-2b-pxp-lora-s42` **sem revisão do adaptador**, biblioteca `v0.5.9+unknown`, template sha `0c242385…`.
- **`.gitignore` não cobre `*.safetensors`, `*.gguf` nem pastas MLX** (só `modelos/*.pt|pkl|joblib|h5|onnx`) [V]. Pesos ficam **fora do repositório** (ex.: `~/tcc-local-inferencia/`).
- Qwen3.5-2B [F]: `qwen3_5`, 24 camadas (18 Gated DeltaNet + 6 atenção completa), multimodal, safetensors 4,55 GB; A = 32 e B = 33; template insere `<think>\n\n</think>\n\n` sem thinking; sem BOS.
- transformers: suporte desde a v5.2.0; sem os kernels `fla`/`causal_conv1d` cai em PyTorch puro; velocidade no MPS **[?]**. PEFT: nenhum problema específico achado; **armadilha do prefixo de chaves** (issue vLLM #49354): chaves `model.layers.*` × `model.language_model.*` fazem o PEFT rodar o base em silêncio.
- MLX (mlx-lm): `qwen3_5` desde a v0.30.7; recomendado ≥ 0.31.2; **não lê adaptador PEFT** (merge antes); logits de todas as posições; `convert -q --q-bits`; 8 e 4 bits no Qwen3.5 **[?]** (não testado); issue #2113 (lote grande estoura o Metal).
- llama.cpp: conversão e kernel Metal do Gated DeltaNet existem; desde 2026-11-12 o conversor funde `in_proj_qkv` com `in_proj_z`, e LoRA-GGUF provavelmente não casa [S do agente]; mesclar antes. Passar ids prontos ao servidor; `cache_prompt: false`.
- Memória e disco: bf16 só texto ~3,8 GB, 8 bits ~2,0 GB, 4 bits ~1,1 a 1,2 GB: **estimativas [S]**, a medir.

## a) Pergunta e hipóteses
| | Hipótese | O que a refuta | Se não se confirmar, o TCC diz |
|---|---|---|---|
| H1 fidelidade | L1 local reproduz o L0 dentro do ruído binomial (K = 64) | critérios de c) violados após diagnóstico | "não reproduziu (causa X)"; H2 e H3 não são avaliadas |
| H2 quantização | perda por quantizar em 8/4 bits é desprezível frente ao L1 | regra de aceitação de e) violada | "N decisões mudaram; só a variante Y é aceitável", ou "nenhuma" |
| H3 custo | custo marginal local por par < Luna, sob premissas declaradas | fórmula de f) com valores medidos e com fonte ≥ Luna em toda a faixa | "mesmo local, o Luna é mais barato (ou empata); custo não é argumento a favor do modelo próprio" |

Argumento separado do custo: dados não saem da máquina; sem dependência de modelo proprietário. Não medido; nunca vira número.

## b) Variantes
| Id | Formato | Onde | Score |
|---|---|---|---|
| L0 | vLLM bf16, LoRA não mesclado | plataforma (já rodado, não repetir) | fração de A em 64 amostras |
| **L1** | transformers + PEFT, adaptador separado, bf16 em MPS (reserva: fp32 em CPU) | Mac | P(A) exato por logit, renormalizado entre 32 e 33 |
| L1m | mesclado (`merge_and_unload`), bf16 | Mac | idem (checagem; não é linha da tabela) |
| M16 | MLX bf16, a partir do L1m | Mac | idem |
| M8 / M4 | MLX affine 8 / 4 bits | Mac | idem |
| G8 / G4 (reserva) | GGUF Q8_0 / Q4_K_M a partir do L1m | Mac | `n_probs`, ids passados prontos |
| P1 (opcional, **recomendo fora**) | llmcompressor na plataforma | GPU da plataforma | depende da plataforma |

Mínimo: **L1, L1m, M16, M8, M4**. M8 e M4 comparados contra M16 (mesmo backend) e contra L1. P1 fora: não responde à pergunta do laptop, tier `h100-x1` sem grant, formato `compressed-tensors` provavelmente não roda no Mac [S], efeito do modo "LoRA adapter" desconhecido [?].

## c) Equivalência L0 × L1 (precondição de tudo)
Modelo [S, confirmar no vLLM]: com `allowed_token_ids`, a contagem de A no L0 ~ Binomial(64, p_i), com p_i = score exato do L1.
1. p-valor binomial exato por par; contar p < 0,001 (esperado sob H1: ~0,3 par).
2. Média e máximo de |L0 − L1| versus o valor esperado Σ E|Bin(64,p_i)/64 − p_i|.
3. Decisões diferentes no limiar: esperado Σ |1[p_i ≥ 0,890625] − P(Bin(64,p_i) ≥ 57)|, intervalo Poisson-binomial; listar onde estão frente ao limiar.
4. Pearson e Spearman (descritivos; muitos empates em 0 e 1).
5. Massa de probabilidade em {A, B} no vocabulário inteiro (≈ 1; se cair, o prompt está errado).
6. Logits do L1 ≠ logits do base sem adaptador.

**Critérios propostos (a aprovar no pré-registro, não decididos):** ≤ 2 pares com p < 0,001; diferença média observada / esperada ≤ 1,25; decisões diferentes dentro do IC de 99% do esperado; massa em {A, B} ≥ 0,99 em todos os pares; adaptador ≠ base. F1 do L1 só descritivo.

**Diagnóstico se falhar (ordem de probabilidade [S]):** (1) adaptador não aplicado (prefixo/classe de carga); (2) revisão do adaptador (`final` × `best`: comparar sha256); (3) prompt/template (últimos tokens `</think>` 248069 e `\n\n`); (4) numérica (MPS bf16 × vLLM bf16; repetir em fp32 CPU); (5) revisão do modelo-base; (6) semântica da amostragem do vLLM.

## d) Protocolo local
- Conjuntos: teste de 290 (obrigatório); validação de 1.129 só no L1 (decidir após a fumaça); TAIL fora.
- Ordem por `id_par` ordenado; lote 1; aquecimento com 5 pares da **validação**, descartados; predição determinística roda uma vez; tempo do teste inteiro 3 vezes com checagem de scores idênticos.
- Laptop na tomada, sem apps pesados; registrar `pmset -g batt`, `pmset -g therm`, horário, temperatura ambiente.
- Por par (JSONL só-acrescenta): `id_par`, conjunto, variante, sha256 dos ids de entrada, `logit_A`, `logit_B`, `lp_A`, `lp_B`, score, massa em {A, B}, token de maior probabilidade, `n_tokens_entrada`, `t_inicio`, `t_fim`.
- Por execução: hashes (adaptador, `adapter_config.json`, base, `tokenizer.json`, template, ids do teste, arquivos convertidos), versões (macOS, Python, torch, transformers, peft, mlx, mlx-lm, llama.cpp), hardware, comando, tempo de carga, memória de pico, plist de energia.
- Parquet final: 9 colunas do contrato [V: `COLUNAS_PREDICAO`], `metodo` fora de `METODOS_VALIDOS` (`cross_encoder_lora_local_l1`, `_mlx_q8`, `_mlx_q4`…), em `resultados/predicoes/externos/`, validado como `validar_predicoes_externas` do Luna.
- Script `scripts/inferencia_local_pxp.py`, no molde de `scripts/baseline_llm_luna.py` (backend injetado; testes sem torch/MLX; ambiente de inferência isolado, fora do `uv.lock`). Subcomandos: `verificar-ambiente`, `preparar-ids` (barreira de rótulo; renderiza com o HF; confere `</think>\n\n`), `fumaca`, `mesclar`, `inferir --variante --conjunto`, `pontuar`, `equivalencia`, `comparar` (usa `metricas_binarias`, `ic_bootstrap`, `mcnemar_exato` do harness, sem reimplementar), `custo`, `congelar`, `resumo`. Autor executa `verificar-ambiente`, `fumaca`, `mesclar`, `inferir`; Claude implementa e roda o que não precisa de modelo.

## e) Métricas
- Qualidade: precisão, recall, F1 ponderado, IC bootstrap (10.000, seed 42), limiar 0,890625 a priori, `com_adjudicacao` primário e `sem_adjudicacao` sensibilidade.
- Fidelidade: concordância, pares que mudam de classe (com lista e posição frente ao limiar), correlação e diferença de score, ΔF1 (variante − L1) com IC, McNemar exato contra L1, L0 e Luna. Permite concluir "sem diferença detectável"; **não** permite "equivalente" (poder não calculado, poucos discordantes, 142 `match`).
- Eficiência: disco (`du -sh`); memória de pico (`/usr/bin/time -l`; `mx.get_peak_memory()` no MLX; MPS só `driver_allocated_memory`); tempo de carga; latência (média, p50, p95); vazão; tokens/s; energia com `sudo powermetrics -s cpu_power,gpu_power,ane_power -i 200 -f plist` menos linha de base ociosa (a Apple avisa que a potência média é estimada [F]); sem isso, potência como parâmetro.
- **Regras propostas (a aprovar):** variante aceitável se mudar ≤ 3 decisões de 290 frente ao L1 **e** limite inferior do IC do ΔF1 ≥ −0,05; IC cruzando a margem = inconclusivo; a variante citada no custo é a **menor aceitável**, regra fixada antes; todas reportadas.

## f) Modelo de custo
- Unidade: US$ por 1.000 pares.
- Luna: 3 × (86,8 × p_in + 4,0 × p_out) / 10⁶ por par [V: 75.534 e 3.480 tokens / 870 chamadas]. A 1,10/6,60: US$ 0,366 por 1.000 pares; a 0,10/0,50: US$ 0,032 (nenhum é preço do deployment Azure; pendência do contato da Dharma-AI).
- Local, marginal: (P_inc × t_par / 3,6·10⁶) × tarifa / câmbio. Forma preferida: **E\* = c_Luna / tarifa**, energia máxima por par para empatar. Fontes primárias necessárias: tarifa da distribuidora (ANEEL ou distribuidora), câmbio (PTAX); sem fonte, parâmetro.
- Fixos em parcelas separadas: treino (16 min de H100, preço em aberto), validação para o limiar (15 min), mesclar e converter (energia medida). Equilíbrio N\* = C_fixo / (c_Luna − c_local) só se c_local < c_Luna. Amortização do equipamento: parcela opcional e separada (preço ÷ vida útil em horas × t_par); sem ela, dizer "máquina já existente, capital excluído". Sensibilidade: preço do Luna × tarifa × potência × vida útil.
- Armadilhas: preço por token × hora de máquina sem converter para por par; laptop como custo zero sem dizer; 3 chamadas do Luna × 1 passada local; latência do Luna (1,45 s por chamada, paralelizável) × local (sequencial).

## g) Governança (nada aplicado; exige aval)
Rascunho da nota no ADR-0021: *"Nota (AAAA-MM-DD): inferência local do modelo final. Para medir fidelidade e custo, o adaptador `pxp` (revisão usada pelo L0) e o modelo-base na `revision` fixada são executados localmente, em precisão plena e quantizados em 8 e 4 bits (MLX; GGUF como reserva), com pré-registro em `docs/preregistro_inferencia_local_….md`. O treino continua exclusivamente na plataforma. As predições oficiais do modelo nas tabelas principais seguem as da plataforma (L0). As predições locais são externas, ficam em `resultados/predicoes/externos/`, fora de `METODOS_VALIDOS`. A quantização local é só de inferência e não altera o ADR-0003 (que trata do treino). Os pesos ficam fora do repositório."*
- Spec 004: novo RF11 (inferência local e quantização). Spec 003: linha nos RNF (ambiente local isolado, fora do `uv.lock`). AGENTS.md §2: exceção na frase "treino e inferência só na plataforma". CLAUDE.md: uma linha na seção Maquinaria. `.gitignore`: `*.safetensors`, `*.gguf`, pastas MLX, se algum peso ficar no repositório.
- Tabelas: (1) integrar ao 06 com descongelamento (`script_06` de `717c0d92…`; talvez `configs/exportacao_resultados.yaml`, `0b73facd…`), **antes de existir qualquer parquet local**; ou (2) script auxiliar que gera tabela, como exceção na AGENTS.md §4.
- `main.tex`: linha ~318 (frase sobre inferência local), seção de custo (~515–525), ameaças (hardware único, energia estimada, quantização), delimitações.

## h) Tarefas
| T | Entrega | Teste | Depende | Quem | Parada |
|---|---|---|---|---|---|
| **T0** | listar o storage; sha256 de `adapter_model.safetensors` em `final` e `best`; `adapter_config.json`; baixar adaptador e base para fora do repositório | — | — | autor | sha diferentes → decidir qual o L0 usou |
| T1 | desenho + pré-registro v0 | — | — | Claude | aprovação |
| T2 | testes RED: score renormalizado, binomial, esperança de discordância, fórmulas de custo | unitário puro | T1 | Claude | RED antes de implementar |
| T3 | `preparar-ids`, JSONL, `pontuar`, validador, relatório de equivalência | transformação em memória | T2 | Claude | — |
| T4 | integração com backend falso (ids → JSONL → parquet → relatório) | integração em `tmp_path` | T3 | Claude | `make check` verde |
| T5 | ambiente isolado, versões fixadas | — | T0 | autor | — |
| **T6** | **fumaça**: L1 em 5 pares da validação; chaves do adaptador; base ≠ adaptador; massa em {A, B}; comparar com o L0 desses 5; tempo por par; depois merge e M16 nos mesmos 5 | — | T4, T5 | autor | backend falhou → plano B |
| T7 | pré-registro final (versões, hashes, tempos da fumaça) + notas de g) | — | T6 | Claude redige, autor aprova | aprovação |
| T8 | L1 no teste (e validação, se decidido) + equivalência | — | T7 | autor roda, Claude analisa | **portão de H1** |
| T9 | L1m × L1; conversão M16/M8/M4; inferência no teste; energia | — | T8 | autor | — |
| T10 | `comparar` + `custo` + relatório | — | T9 | Claude | — |
| T11 | tabelas (conforme o caminho aprovado) | — | T10, aval | Claude | aval |
| T12 | texto do `main.tex` | `make latex` | T10, T11 | Claude, revisão do autor | — |

Caminho crítico: T0 → T5 → T6 → T7 → T8 → T9 → T10 → T12. T1 a T4 andam em paralelo com T0 e T5.

## i) Calendário
- **07/12:** `main.tex` com custo rebaixado (faixa e limite superior, sem preço de lista sem fonte) e uma frase de que a medição local está em andamento. Nada do experimento entra nos números. **(a aprovar)**
- 07 a 09/12: T0 a T7. 09 a 12/12: T8 a T10. 13 e 14/12: T11 e T12 (versão pós-orientador). Defesa até 18/12.
- Menor entrega honesta: L1 com equivalência aprovada + M4 (ou M8), com latência e memória medidas e energia como parâmetro.
- Plano B: MLX falha → GGUF a partir do mesclado; os dois falham → só L1 e quantização vira trabalho futuro; MPS falha → L1 em fp32 na CPU.

## j) Riscos
| Risco | Detectar | Fazer |
|---|---|---|
| backend sem suporte ao híbrido, ou fallback lento no MPS | T6 | plano B |
| adaptador não aplicado em silêncio | base ≠ adaptador; avisos do PEFT | carregar com a classe que casa com as chaves |
| tokenização/template divergentes (risco nº 1) | ids gravados uma vez com o HF; `</think>\n\n`; massa em {A, B} | passar ids prontos a todos os backends |
| mesclagem muda o resultado | L1m × L1 | se divergir, reportar |
| `final` × `best` | T0 (sha) | usar a pasta que o L0 usou |
| pressão de memória em 16 GB | `time -l`, swap | fechar apps; lote 1 |
| poucos discordantes, baixo poder | — | "sem diferença detectável", nunca "equivalente" |
| comparação injusta (Luna 3 chamadas sem validação; LoRA com limiar da validação) | — | declarar |
| preços sem fonte primária | — | parâmetro + E\* |
| uma máquina, um dia | — | ameaça declarada; anotar temperatura |
| memorização pelo Luna (dados públicos) | — | já declarada |
| escolher a variante olhando o teste | — | regra pré-registrada; reportar todas |
| pesos no git | `git status` | pesos fora do repositório; `.gitignore` |
| throttling térmico | `pmset -g therm`; latência por passagem | repetir com o laptop frio |

## k) Decisões do autor em aberto
1. Quantização só local (recomendado; elimina o grant do `h100-x1`) × plataforma × os dois. 2. Quem roda o T0 (autor). 3. Aval das notas de g) e caminho das tabelas. 4. O que entra em 07/12. 5. `powermetrics` com sudo e a tarifa (distribuidora). 6. Validação local de 1.129 pares no L1 (decidir após a fumaça).

## Regras que valem em tudo (do pedido)
Sem edição de 05, 06, harness, YAMLs congelados ou registros de congelamento sem descongelamento registrado e aval; pré-registro antes de qualquer variante; nenhuma variante escolhida olhando o teste; barreira de rótulo; teste p×p `com_adjudicacao` primário; Claude nunca usa a chave da Samsara nem submete job; nada em `referencias.bib` sem fonte primária; LaTeX como única saída de texto; tabelas de resultado geradas por script; sem réplica por seed nem busca de hiperparâmetros.
