# Propostas que dependem do aval do autor (2026-12-01, tarde)

> Textos propostos; **nada aplicado**. Cada item diz o arquivo, por que mudar e quando a mudança
> precisa entrar. Os arquivos citados estão fora do que foi autorizado nesta rodada. Base:
> `docs/decisao_mais_sinteticos_pxp_2026-12-01.md` e `docs/plano_treino_vpn_2026-12-01.md`.

## P1. `configs/exportacao_resultados.yaml`: variantes da ablação (antes do 06 e do seu congelamento)

**Por quê.** O 06 trata como erro um registro `congelamento_avaliacao_pxp_cross_encoder_lora_<v>.json` cuja variante não esteja na lista (`descobrir_metodos`: "método não reconhecido"). Hoje a lista só tem fatores que não serão treinados.

```yaml
ablacao:
  # Variantes do `cross_encoder_lora` (modelo principal = SFT com sintético; a variante é `sem_sintetico`). Cada uma exige
  # predições em `resultados/predicoes/ablacao_{v}/`, limiar em `resultados/treino/ablacao_{v}/` e
  # registro `configs/congelamento_avaliacao_pxp_cross_encoder_lora_{v}.json` (gravados pelo 05 com
  # `--ablacao {v}`). Sem elas, nada é gerado.
  variantes: [sem_sintetico]
```

**Quando.** Antes de congelar as decisões do 06 (`REGISTRO_EXPORTACAO`) e de qualquer leitura de resultado do modelo.

## P2. `scripts/06_avaliacao_exportacao.py`: legenda da ablação

**Por quê.** O 06 chama o modelo principal de "completo" e as variantes de "sem_X". Com o principal com sintético e a variante `sem_sintetico`, "ΔF1 vs. completo" fica enganoso. A mudança é só de texto: nenhum número muda.

- Cabeçalho `"$\\Delta$F1 vs. completo [IC]"` → `"$\\Delta$F1 vs. principal [IC]"`.
- Fonte: `"$c$: só o modelo completo acerta"` → `"$c$: só o modelo principal (com sintético) acerta"`.
- Docstring de `calcular_ablacao`: "cada variante (sem sintético) contra o `cross_encoder_lora` principal".
- A coluna interna `delta_f1_vs_completo` pode ficar (não aparece no texto) ou virar `delta_f1_vs_principal` junto com os testes do 06.

**Quando.** Antes de congelar o 06.

## P3. Spec 003 (`specs/003-finetuning-cross-encoder/requirements.md`)

Acrescentar ao fim do RF3:

> Variante de ablação por overlay (spec 004 RF3): `configs/finetuning_pxp_ablacao_<v>.yaml` com `base`, `ablacao` e `sobrescreve`, que só pode mudar `saida.model_id_sufixo`, `saida.run_name` (obrigatórios; nenhum pode conter o da base nem o contrário) e `fonte_sintetica.incluir`. `--ablacao <v>` em `exportar`, `subir`, `payload`, `submeter`, `retomar`, `predizer` (só `lora`), `importar`, `congelar-limiar` e `exportar-run`. Artefatos em `resultados/{treino,predicoes}/ablacao_<v>/` e `configs/congelamento_avaliacao_pxp_cross_encoder_lora_<v>.json`, com o mesmo método `cross_encoder_lora`. O registro da variante cobre também o overlay.

Novo item nos requisitos não funcionais:

> `ambiente_opcional` (só `hf_token`): ausente no ambiente, a chave some do payload e o registro anota `hf_token_no_payload`.

Novas linhas na tabela de subcomandos:

> | `tokens-ab` | ids de A e B no `tokenizer.json` do Hub (para `inferencia.allowed_token_ids`) | não | sim |

Se o ADR-0023 for aceito, RF5(b) passa a: "Produto × dicionário: dispensado neste TCC (ADR-0023); trabalho futuro."

## P4. Spec 004 (`specs/004-avaliacao-e-ablacao/requirements.md`), RF3

Trocar o trecho do fator sintético e o mínimo de fatores:

> 3. Ablação. Fator com/sem positivos sintéticos do Generator (ADR-0022, emenda de 2026-12-01): o modelo principal (`cross_encoder_lora`) é o SFT **com** sintético (decisão do autor, 2026-12-01); a variante `sem_sintetico` difere só em `fonte_sintetica.incluir` e nos nomes (overlay, spec 003 RF3), com os mesmos hiperparâmetros, seeds, template e validação. É avaliada no teste de 290 pares com o harness congelado (F1 e AUC-PR, McNemar entre os dois, erro por estrato de distância). Roda se o smoke medir ≤ ~1,5 s/passo e a cota permitir dois SFT. Senão, o texto declara que o efeito do sintético **não foi medido** e que o modelo principal foi treinado com eles por decisão do autor. Os fatores "sem augmentation", "sem negativos difíceis" e "com/sem TAIL" **não serão treinados neste TCC** (prazo de 07/12/2026) e ficam como trabalho futuro. Com uma semente por variante, a diferença mistura o efeito do fator com o ruído de semente; o texto diz isso.

## P5. ADR-0021, item 3 (tier, proposto)

> 3. **Tier (proposto):** `h100-x1` (H100 inteira), confirmado pelo autor em 2026-12-01; nome exato a conferir com `GET /v1/tiers/` e com a Dharma. A GPU e a VRAM reportadas no TCC são as que o log do run registra.

## P6. `docs/pendencias_autor.md`

Atualizações sugeridas:
- **D3:** "Antes da VPN: aceitar a licença, copiar o commit (40 hex) e baixar o `tokenizer.json` do mesmo commit; `05 tokens-ab --tokenizer <arquivo>` dá os ids de A e B. `HF_TOKEN` passou a opcional (`ambiente_opcional`); o smoke mostra se o worker tem token."
- **D7:** "2026-12-01: a maquinaria voltou atrás de VPN; VPN pedida a acessos@ (autor)."
- **D8:** "2026-12-01: o autor informou que estourou o orçamento da chave. O documentado é ~US$ 9,27 de US$ 10 a preço inferido (λ não medido; `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md`). Nada mais será gerado com a chave."
- **D10:** "`allowed_token_ids` sai do `tokens-ab` antes do smoke; o smoke confirma que A e B são o primeiro token."
- **D14:** "Implementado em 2026-12-01 (`--ablacao sem_sintetico`, overlay, testes); sem descongelamento do harness (o método continua `cross_encoder_lora`). Falta P1 e P2. Roda se o Gate A passar."
- **D15:** "Decidido em 2026-12-01: não gerar (critério C2 de equilíbrio da região difícil, prazo e regra). Trabalho futuro (`docs/decisao_mais_sinteticos_pxp_2026-12-01.md`)."
- **A5:** "Corte da B2 restante: no máximo 03/12 de manhã, antes do `exportar` que vai para o `subir`. Cada par a mais muda o `dataset_sft_id`."
- **Nova D16:** "Lacuna: baixar a saída da inferência (`saida.parquet`). Sem subcomando no 05; à mão no smoke. Se virar subcomando, entra antes do 1º `congelar-limiar`."

## P7. `CLAUDE.md` e `AGENTS.md`

Nada urgente. Se o ADR-0023 for aceito, o bloco "Duas regras de match por tipo de par" passa a dizer que só o adaptador produto × produto é treinado neste TCC.

## P8. Texto do TCC (`main.tex`)

Itens a declarar, com seu aval ao texto:
- o sintético (1.139, conferência, cortes posteriores, viés de unidade) e o critério C2 que limitou o volume;
- a ablação (rodou, ou o efeito não foi medido);
- o corte do pxd (ADR-0023);
- os desvios já registrados (reteste e adjudicação).
