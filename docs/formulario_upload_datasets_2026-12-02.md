# Formulário de upload e registro dos datasets no webapp (2026-12-02)

> Pastas geradas por `05 preparar-upload` em `dados/processados/plataforma_upload/` (fora do git). Ids com hash do conteúdo;
> mudam se o treino mudar (corte da B2 ou mais sintéticos). Só o SFT é afetado; validação, teste e TAIL não.
> Antes de cada comando de API: `source ~/.dharma/tcc-env.sh`. Estado e contexto: `docs/retomada_sessao_2026-12-01_noite.md`.

## Passo a passo (igual para todos)

1. Webapp, **Datasets**, **Upload a dataset folder**.
2. **Kind and format:** `instruction`.
3. **Choose folder:** a pasta da tabela abaixo, a partir de `dados/processados/plataforma_upload/`.
4. A tela mostra as checagens. Todas devem estar em **Pass**. Como a pasta já traz `metadata.json`, o formulário "About this dataset" **não** deve aparecer; se aparecer, use os textos do bloco do dataset.
5. **Upload files.** Se a tela disser "already stored", o dataset já foi enviado: pule para o registro.
6. **Register dataset** na tela. Se falhar com "No manifest found", registre pela API: `uv run python scripts/05_finetuning.py registrar --adaptador pxp --dataset <chave>`.
7. Renomeie (opcional): função `renomear` do fim deste documento.

## Ordem e estado

| # | Dataset | Pasta (nome = id) | Chave do `registrar` | Estado |
|---|---|---|---|---|
| 1 | Validação | `tcc-em-pxp-validacao-30b26cd4` | `validacao` | enviado e registrado (2026-12-02) |
| 2 | Teste | `tcc-em-pxp-teste-60c94a8a` | `teste` | a fazer |
| 3 | TAIL | `tcc-em-pxp-tail-9a9b5ce7` | `tail` | a fazer |
| 4 | SFT principal (**id novo, com a B2 da triagem**) | `tcc-em-pxp-sft-4dcbc8f0` | `sft` | a fazer. **Não enviar a pasta antiga `tcc-em-pxp-sft-a5cd877f`, obsoleta.** |
| 5 | SFT da ablação (opcional; **id obsoleto, muda com o treino novo**) | `ablacao_sem_sintetico/tcc-em-pxp-sft-88d77d31` | `sft` com `--ablacao sem_sintetico` | só se sobrar GPU; gerar com `exportar --ablacao sem_sintetico` e `preparar-upload --ablacao sem_sintetico --dataset sft` |

## 1. Validação, `tcc-em-pxp-validacao-30b26cd4`

| Campo | Valor |
|---|---|
| Kind | `instruction` |
| Description | Pares da validação produto x produto dentro da blocagem congelada, sem rótulo, só para pontuar na escolha do limiar. |
| How it was collected | Subconjunto da validação do TCC (rótulo do autor, mantido localmente). |
| `id` | Identificador do par (id_par do TCC; texto, nunca número) |
| `user` | Par de descrições de produto no template de prompt versionado do TCC |
| Name no catálogo | `tcc-pedro-pxp-val-30b26cd4` |
| Description no catálogo | TCC de Pedro (UFPB): 1.129 pares para escolher o limiar do modelo de entity matching produto x produto. SEM rótulo (só o prompt); o gabarito fica fora da plataforma. |
| Esperado após registrar | splits `validation`, 1.129 linhas; "Use and fit": ✓ inference, ✕ SFT (sem `assistant`, é o desejado) |

## 2. Teste, `tcc-em-pxp-teste-60c94a8a`

| Campo | Valor |
|---|---|
| Kind | `instruction` |
| Description | Teste produto x produto sem rótulo, só para pontuar. |
| How it was collected | Teste anotado pelo autor; o gabarito não sobe à plataforma. |
| `id` | Identificador do par (id_par do TCC; texto, nunca número) |
| `user` | Par de descrições de produto no template de prompt versionado do TCC |
| Name no catálogo | `tcc-pedro-pxp-teste-60c94a8a` |
| Description no catálogo | TCC de Pedro (UFPB): teste final de 290 pares do modelo de entity matching produto x produto. SEM rótulo; usar só para pontuar, nunca para treino. |
| Esperado após registrar | splits `test`, 290 linhas; ✓ inference, ✕ SFT |

## 3. TAIL, `tcc-em-pxp-tail-9a9b5ce7`

| Campo | Valor |
|---|---|
| Kind | `instruction` |
| Description | Benchmark externo da TAIL (títulos de e-commerce) sem rótulo, só para pontuar. |
| How it was collected | Benchmark pairs_to_label.csv da TAIL; o gabarito não sobe à plataforma. |
| `id` | Identificador do par (id_par do TCC; texto, nunca número) |
| `user` | Par de descrições de produto no template de prompt versionado do TCC |
| Name no catálogo | `tcc-pedro-pxp-tail-9a9b5ce7` |
| Description no catálogo | TCC de Pedro (UFPB): benchmark externo exploratório da TAIL, 1.200 pares. SEM rótulo; nunca usar como treino. |
| Esperado após registrar | splits `test`, 1.200 linhas; ✓ inference, ✕ SFT |

## 4. SFT principal, `tcc-em-pxp-sft-4dcbc8f0`

| Campo | Valor |
|---|---|
| Kind | `instruction` |
| Description | Pares de produtos de supermercado (ALTA) e títulos de e-commerce (TAIL) para SFT do Cross-Encoder produto x produto: treino e validação, com rótulo em letra. |
| How it was collected | Partições do script 03 do TCC (split por componente conexo antes de gerar pares); rótulos do autor (B2, validação) e regras documentadas (ADR-0015). |
| `id` | Identificador do par (id_par do TCC; texto, nunca número) |
| `user` | Par de descrições de produto no template de prompt versionado do TCC |
| `assistant` | Letra do rótulo: A (mesmo produto, na regra do adaptador) ou B (diferentes) |
| Name no catálogo | `tcc-pedro-pxp-treino-sint-4dcbc8f0` |
| Description no catálogo | TCC de Pedro (UFPB, com a Dharma-AI): treino SFT do Cross-Encoder de entity matching produto x produto, rótulo A/B. Treino real (inclui a B2 anotada pelo autor, com triagem de ordem de leitura) mais 1.139 positivos sintéticos; o split validation (rotulado) serve só ao eval_loss. Não alterar. |
| Esperado após registrar | splits `train` e `validation`, 46.977 linhas (41.071 + 5.906); "Use and fit": **✓ SFT training** |

## Conferência final

```bash
source ~/.dharma/tcc-env.sh
api '/v1/datasets?limit=8&format=AI_DATASET'
```

| Dataset | splits | row_count |
|---|---|---|
| Validação | validation | 1.129 |
| Teste | test | 290 |
| TAIL | test | 1.200 |
| SFT | train, validation | 46.977 |

## Renomear depois de registrar (opcional)

```bash
apat() { printf 'Authorization: Bearer %s:%s\n' "$(cat ~/.dharma/samsara-proxy/broker.key)" "$SAMSARA_GROUP_ID" \
  | curl -sS -X PATCH -H @- -H 'Content-Type: application/json' -d "$2" "$SAMSARA_BASE_URL$1"; echo; }
renomear() {  # $1 = id da pasta (ai_dataset.id), $2 = novo nome, $3 = descrição
  local uuid body
  uuid=$(api '/v1/datasets?limit=100&format=AI_DATASET' | python3 -c 'import json,sys; i=sys.argv[1]; print(next(d["id"] for d in json.load(sys.stdin)["items"] if d["ai_dataset"]["id"]==i))' "$1") || return 1
  body=$(python3 -c 'import json,sys; print(json.dumps({"name":sys.argv[1],"description":sys.argv[2]}))' "$2" "$3")
  apat "/v1/datasets/$uuid" "$body"
}
renomear tcc-em-pxp-validacao-30b26cd4 tcc-pedro-pxp-val-30b26cd4 "TCC de Pedro (UFPB): 1.129 pares para escolher o limiar do modelo de entity matching produto x produto. SEM rótulo (só o prompt); o gabarito fica fora da plataforma."
```

Repita o `renomear` para teste, TAIL e SFT com os nomes e descrições acima. O `DELETE /v1/datasets/<id>` só descadastra: os arquivos continuam no bucket.
