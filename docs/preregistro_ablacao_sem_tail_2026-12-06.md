# Pré-registro: ablação "sem TAIL" do adaptador produto × produto

> **Estado: APROVADO pelo autor em 2026-12-06, antes do 1º upload.** Nenhum treino, upload, registro de dataset ou inferência da variante foi feito. O código do 05, o descongelamento registrado (seção 3), a exportação local (SFT `tcc-em-pxp-sft-7aa8ce2b`, contagens conferidas), `preparar-upload` e o dry run do payload de treino já foram feitos em 2026-12-06 (nada saiu da máquina). Plano e decisões D1 a D8: `docs/plano_treino_sem_tail_alta_2026-12-04.md`. Decisões desta rodada do autor: `fonte_tail` só no overlay (R1), IC do ΔF1 como critério primário (R6), versão `com_adjudicacao` como primária (R7). Fixado **antes** de qualquer dado da variante.

## 1. O que é fixado
| Item | Valor |
|---|---|
| Pergunta | A TAIL como fonte de treino (23.758 linhas `tail_*`, 57,8% do SFT, quase toda ruído sintético de marketplace) ajuda o adaptador pxp no teste da ALTA? |
| H1 / H0 | **H1:** a TAIL não ajuda ou prejudica. **H0:** ajuda ou é neutra. |
| Papel | **Ablação.** O `pxp` (com TAIL, SFT `4dcbc8f0`) continua o modelo principal **em qualquer desfecho**. Não há regra de promoção; adotar a `sem_tail` como principal exigiria ADR novo (emenda aos itens ADR-0013 nº 5 e ADR-0015 nº 2), e escolher o principal depois de ver o teste é seleção pelo teste. |
| O que muda | Só a exclusão das origens `tail_*` do treino (`fonte_tail.incluir: false` no overlay `configs/finetuning_pxp_ablacao_sem_tail.yaml`) e os nomes (`model_id_sufixo` `tcc-em/qwen35-2b-pxp-semtail-lora-s42`, `run_name` `qwen35-2b-pxp-semtail-lora-r16-s42`). |
| O que não muda | `configs/finetuning_pxp.yaml` (hiperparâmetros, seed 42, `data_seed` 42, LoRA r=16, template `0c242385…`, Qwen3.5-2B `revision` `15852e8c…`, tier, K=64, seed de inferência, ids A/B `[32, 33]`); partições; validação (5.906 linhas no SFT; 1.129 pares dentro da blocagem, 24 `match`); os 290 pares do teste; a TAIL de inferência; os 1.139 sintéticos (mantidos). Nenhum ajuste de classe, peso nem reamostragem. |
| Treino esperado | 17.313 linhas = 41.071 − 23.758; 8.218 `match` (47,5%) e 9.095 `nao_match`; origens `neg_tamanho` 8.200, `pos_ordem` 2.116, `pos_ruido` 1.978, `autor_b2` 1.974, `pos_unidade` 1.333, `sintetico_gerador` 1.139, `pos_abreviacao` 573. SFT esperado `tcc-em-pxp-sft-7aa8ce2b` (obtido numa cópia descartável; a exportação real deve dar o mesmo, senão investigar antes de subir). Validação, teste e TAIL com os **mesmos ids** do `pxp`: `…validacao-30b26cd4`, `…teste-60c94a8a`, `…tail-9a9b5ce7`. |
| Passos de treino | ~1.084 (542 por época × 2), contra 2.568 do `pxp`. É consequência de ter menos dados, não um hiperparâmetro; declarar. |
| Limiar | Regra P2 na validação (as mesmas 1.129 linhas), por `congelar-limiar --ablacao sem_tail`, **antes** de qualquer predição do teste (o código recusa a ordem inversa). Nunca olhando o teste nem a TAIL. |
| Métrica primária | **ΔF1 ponderado** (pós-estratificado), `sem_tail` − `pxp`, IC bootstrap percentil de 95% (`n_boot` 10.000, seed 42, `configs/avaliacao.yaml`), versão **`com_adjudicacao`** (os 290 pares, os mesmos do resultado principal). A versão `sem_adjudicacao` é sensibilidade. |
| Teste pareado | McNemar exato nos 290 pares, sem peso, α = 0,05 bilateral. `b`: só a variante acerta; `c`: só o `pxp` acerta. Confirmatório. |
| Leitura (R6) | O desfecho sai **só do IC do ΔF1**. **Melhora:** o IC exclui 0 a favor da `sem_tail` (a TAIL atrapalha: ruído sintético, atalho ou diluição da B2). **Piora:** o IC exclui 0 a favor do `pxp` (a TAIL ajuda mesmo sendo de outro domínio). **Empate:** o IC inclui 0; **não é evidência de equivalência** (o IC do F1 do `pxp` no teste é [0,678; 0,957] e só diferenças grandes são detectáveis). Se o McNemar discordar do IC, o texto relata "sinal fraco", sem mudar o desfecho. |
| Secundárias (só descritivas) | F1 por estrato, precisão e revocação, PR-AUC e limiar da validação (24 positivos, ruidosos). **Nada se decide pela validação.** Comparações exploratórias, sem correção para múltiplas comparações (o 06 não aplica a nenhuma). |
| Desvios previstos | Inferência com > 5% de amostras inválidas: refazer com a mesma config e declarar. Falha de treino: reenviar o mesmo payload e declarar. Nunca mexer em hiperparâmetro, template, seed, modelo ou partição. |
| Fora deste pré-registro | Inferir o benchmark da TAIL com a `sem_tail` (D8, só se sobrar tempo, exige código novo no 06); a variante "ALTA pura" (sem TAIL e sem sintético); a réplica por seed; qualquer geração de dados. |
| Limitações a declarar | 290 pares e 142 `match`; validação de 24 positivos; 90,2% dos negativos sem TAIL são `neg_tamanho` (risco de atalho "mesmo tamanho ⇒ match", ADR-0015) e os negativos difíceis reais são só os 895 `autor_b2` (tirar a TAIL não os remove); uma só execução por seed; número de passos diferente; a TAIL do treino é de outro domínio e seus rótulos são por construção, não humanos. |

## 2. Hashes no momento da redação (versão 0)
| Arquivo | sha256 |
|---|---|
| `configs/finetuning_pxp_ablacao_sem_tail.yaml` | `3145edcf2d00a14193acbd269fad16da37b594b802c56e985bb68446bca070ae` |
| `configs/finetuning_pxp.yaml` (inalterado) | `51c3aa4b5c7a93ac04ee9879ee188a7409decc5c0208fb231f71175cb87d3edf` |
| `configs/template_prompt_pxp.yaml` | `0c242385b03d5179d09434215a7c14534d512fded35fd94279d3627db8a7a605` |
| `configs/avaliacao.yaml` | `0e1cda2cbc3783e102f8f5cc8d283615cda4788f14e57e54ab9b27eb884a2512` |
| `configs/exportacao_resultados.yaml` (com `sem_tail` em `variantes`) | `0b73facd981bcd90bd371edd338de90c806db0b573e7ab970a4819d5507ca7c9` |
| `scripts/05_finetuning.py` (com a variante) | `7d4f3a92659897df4bd2ea0076799c8a0a7d6e46dcc33050aa67ca4e41f711dc` |
| `scripts/06_avaliacao_exportacao.py` (inalterado) | `717c0d923c439d7f8505ef40c3069920e763e4828dd97db08e67dc25b9bd1047` |
| `scripts/harness_avaliacao.py` (inalterado) | `717e1a5c7d03c85923e95d186416fce7b23428757a9d421c4e2ce8d3876c855e` |
| `dados/processados/treino_pxp.parquet` (conteúdo) | `4a4cce58773bc337617956a3ceb1764503cd367f6cfbf6a02476e7969055eee3` |
| `dados/processados/treino_sintetico_pxp.parquet` | `4b09fff81e60e9eb2a65e9db946b259a25b2c95544976da7472e75ecd0bb70e4` |
| `dados/processados/validacao_pxp.parquet` (conteúdo) | `28d5d74b77d0265f744de705c0ec8cdcdcb64f8b0986dcdd74f4530f002513e3` |
| `dados/processados/teste_pxp.parquet` (conteúdo) | `75e9e319d6b38200890698fdda2616aea963998feeb7e965a73295a7082a8293` |
| `configs/congelamento_avaliacao.json` | `44f8e5a01e38a297bf54ee7458fe327866d646c3ac58c3045cf0684d808cfccd` |

O sha deste documento vale pelo commit do autor. O registro do limiar da variante (`configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json`) nasce no passo 13 e congela o overlay, a config, o manifesto, o template e o 05.

## 3. Descongelamento registrado (feito em 2026-12-06)
- `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json` e `…_llama_zero_shot.json`: `script_05` de `2dc1b16c…` para `7d4f3a92…`.
- `configs/congelamento_exportacao.json`: `config_exportacao` de `23b50cf8…` para `0b73facd…`. O 06 não mudou.
- `antes_de_qualquer_predicao_da_variante_sem_tail: true` e `depois_de_predicao_do_pxp: true`: o 05 mudou **depois** das predições do `pxp`, mas nenhum caminho do `pxp` foi alterado. Prova: `exportar --adaptador pxp` com o 05 antigo e o novo, em cópia descartável, deu manifesto byte a byte igual ao registrado (`0d9eba92…`, SFT `4dcbc8f0`); limiar, predições, manifesto e `finetuning_pxp.yaml` do `pxp` mantêm o sha. O 06 reproduziu todos os CSVs e PNGs byte a byte; só mudaram os `.tex` e o relatório, por conta do hash de proveniência.
- `make check`: 2.294 testes passaram.

## 4. Roteiro (quem executa)
1. **Autor:** aprovar este pré-registro (seção 5) e commitar.
2. **Feito (2026-12-06):** `exportar --adaptador pxp --ablacao sem_tail` (17.313 / 8.218 / 9.095, SFT `7aa8ce2b`, ids de validação, teste e TAIL iguais aos do `pxp`) e `preparar-upload --adaptador pxp --ablacao sem_tail --dataset sft`.
3. **Autor:** subir a pasta de `dados/processados/plataforma_upload/ablacao_sem_tail/` pelo webapp; `05 registrar --adaptador pxp --ablacao sem_tail --dataset sft`.
4. Claude: `05 payload --adaptador pxp --ablacao sem_tail` (dry run) para revisão. **Autor:** `05 submeter` e `acompanhar`; baixar o `trainer_state.json` final (AWS SSO); `05 exportar-run … --ablacao sem_tail`.
5. **Autor:** `05 predizer --variante lora --conjunto validacao --ablacao sem_tail --enviar`, baixar; Claude: `importar` e `congelar-limiar`.
6. **Autor:** `predizer … --conjunto teste`, baixar; Claude: `importar … --conjunto teste`; rodar o 06.

## 5. Aprovação
Autor: **aprovado em 2026-12-06** ("Aprovo"), com `fonte_tail` só no overlay (R1), IC do ΔF1 como critério primário (R6) e `com_adjudicacao` como versão primária (R7).
