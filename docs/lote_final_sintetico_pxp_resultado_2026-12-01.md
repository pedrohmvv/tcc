# Lote final de positivos sintéticos produto × produto — resultado (2026-12-01)

> Registro do que foi executado sob o pré-registro `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md`
> (config `configs/lote_final_sintetico_pxp.yaml`, sha `7174b286…`, inalterada). ADR-0022 e emenda de
> 2026-12-01. Só positivos, só treino. Sem credencial, host, nome de deployment ou rótulo do teste.
> As saídas brutas ficam fora do repositório, em `~/tcc-generator-teste/lote_final/`.

## Resultado em uma linha

**1.139 positivos sintéticos de treino** em `dados/processados/treino_sintetico_pxp.parquet` (ignorado pelo git; sha256 do arquivo `f4734022a45954719a326dd308ad9e382086fdb7a91670f013c07a2807714bad`), com a 2ª conferência cega aprovada (36/36 mesmo SKU) e vazamento residual 0. O treino com sintético foi exportado como `tcc-em/pxp-sft-311d3819`; o sem sintético continua `tcc-em/pxp-sft-cc5740c3`.

## Execução e custo (preço inferido; λ não medido)

| Braço | Unidades executadas | Custo inferido | Teto | Pedidos → brutos → úteis | US$ por par útil | vs. central | Falhas registradas |
|---|---|---|---|---|---|---|---|
| B2′ (`generate`) | 42 de 80 lotes (parou no teto) | US$ 2,131 | 2,30 | 840 → 840 → 533 | 0,0040 | 0,95× (0,0042) | 0 |
| B1′ (`extend`) | 22 de 45 rotações (parou no teto) | US$ 0,901 | 1,00 | 132 → 132 → 73 | 0,0123 | 1,05× (0,0117) | 0 |
| **Total do lote** | | **US$ 3,032** | 3,30 | | 0,0051 | | 0 |

- Amostra de calibração (incluída acima): B2′ 1,13× e B1′ 0,64× do central; nenhuma passou de 1,5×, sem recálculo da alocação.
- **λ:** não medido (o autor não tem acesso ao portal). Os valores acima são dólares a preço inferido (1,10 / 0,275 / 6,60 por 1M tokens). Gasto inferido acumulado da chave: piloto US$ 5,79 + teste de fluxo ~US$ 0,45 + lote US$ 3,03 ≈ **US$ 9,27** de US$ 10. Quando o portal ou a Dharma-AI informarem o valor cobrado, λ entra aqui como resultado medido.
- **Custo não registrado:** uma rotação do B1′ (r018) ficou ~10 min pendurada numa chamada sem resposta e foi interrompida (Ctrl-C) e refeita; a tentativa interrompida não deixou registro de custo (estimativa: ~US$ 0,04). `cached_input` foi 0 em todas as chamadas.

## Filtros e consolidação

**Por braço** (filtros do piloto, depois os posteriores):
- B2′: descartes do piloto 70 (trivial 50, SKU 10, contaminação 4, formato 3, cópia 2, quase-duplicata 1); posteriores 237 (quase trivial 229, `sim_tok` < 0,10 7, artefato 1).
- B1′: descartes do piloto 47 (quase-duplicata 16, vazamento 13, SKU 14, trivial 3, cópia 1); posteriores 12 (quase trivial 10, `sim_tok` < 0,10 1, igual a produto real 1).

**Consolidação** (`consolidar --final`): 1.288 sobreviventes (piloto 682 + B2′ 533 + B1′ 73) → 1.260 sem duplicata entre fontes → 1.243 sem artefato → 1.233 sem `sim_tok` < 0,10 → 1.141 sem quase trivial → 1.141 sem texto igual a produto real → **1.139 sem vazamento global** → Q2 sem corte → volume sem corte.

| Fonte | Final |
|---|---|
| piloto braço 1 | 213 |
| piloto braço 2 | 159 |
| piloto braço 3 | 172 |
| B2′ | 533 |
| B1′ | 62 |
| **Total** | **1.139** |

Do piloto ficaram 544 pares, não os 543 do plano: a deduplicação com os pares novos ajusta o TF-IDF sobre outro conjunto e muda o desempate de poucos pares.

## Gates de qualidade

- **Q1 (vazamento residual = 0):** cumprido, com um desvio de procedimento (abaixo). Checado na geração (por braço), na consolidação (conjunto inteiro), na gravação (assert) e nas duas exportações do 05.
- **Q2 (≤ 15% com `sim_tok` < 0,20):** 5,8%; nada cortado.
- **Q3 (2ª conferência cega, 40 itens):** **aprovado**. 36/36 gerados julgados mesmo SKU e 36/36 plausíveis; controles 4/4 certos; nenhuma fonte excluída. IC de Wilson do erro de SKU: [0%; 9,6%]. Somando a 1ª conferência (36 gerados, 0 erros de SKU), 0/72 dá [0%; 5,1%]. O cegamento é parcial e o IC é largo.
- **Volume:** 1.139 ≤ 3.000.

## Desvio declarado: filtro de vazamento sobre o conjunto consolidado

A primeira tentativa de `gravar-treino` **abortou sem gravar nada**: a guarda final achou 2 textos gerados pelo `extend` com cosseno TF-IDF ≥ 0,9 contra textos do teste (0,9002 e 0,9026; itens `braco1_r023_007` e `b1p_r018_005`). No filtro por braço os dois ficavam abaixo de 0,9, porque o peso das palavras depende do conjunto em que o vetorizador é ajustado. Com aval do autor (2026-12-01), o `consolidar --final` passou a repetir o mesmo filtro (mesmo critério e limiar) sobre o conjunto inteiro, nas formas do `gravar-treino` e do `exportar`, até nenhum par novo ser marcado. Saíram exatamente esses 2 pares (`vazamento_global`); a config pré-registrada não mudou. O item `b1p_r018_005` tinha sido julgado `s`/`s` na 2ª conferência, e a Q3 não muda.

## Monitoramento (não reprova)

- Faixas: A 591 (52%), B 427 (37%), C 121 (11%). Mediana de `sim_tok` 0,455 e de `sim_car` 0,740.
- Tipos-proxy distintos 137; marcas-proxy distintas 857.
- Classe "unidade escrita de outro jeito": 40,8% no conjunto (alvo ≤ 40%). Por fonte: B2′ 12%, piloto braço 2 26%, B1′ 63%, piloto braço 1 79%, piloto braço 3 87%. O viés de unidade do `extend` caiu (de ~80% para 63%) mas não sumiu; o real tem ~8%.
- Quase-duplicata interna: B2′ 0,1% (contra 29,9% no braço 2 do piloto); B1′ 12,1% (contra 25,7% no braço 1).

## Exportação para a ablação (sem rede; nada submetido à plataforma)

| Variante | `dataset_sft_id` | Linhas de treino | Fração de `match` | Manifesto |
|---|---|---|---|---|
| sem sintético (`incluir: false`, padrão) | `tcc-em/pxp-sft-cc5740c3` | 39.034 | 0,467 | `resultados/treino/manifesto_exportacao_pxp_cc5740c3.json` (e o padrão, idêntico ao de 2026-11-27) |
| com sintético (`incluir: true`) | `tcc-em/pxp-sft-311d3819` | 40.173 | 0,482 | `resultados/treino/manifesto_exportacao_pxp_311d3819.json` |

Validação, teste e TAIL mantêm os mesmos ids nas duas. `configs/finetuning_pxp.yaml` ficou com `incluir: false`.

## Lições novas

1. **Chamada pendurada sem erro.** Uma rotação ficou ~10 min sem resposta e sem checkpoint (as anteriores levavam ~35 s). Ctrl-C e o mesmo comando retomam sem perda; a tentativa não deixa custo registrado.
2. **O cosseno TF-IDF depende do conjunto.** Um filtro de quase-duplicata rodado por partes não garante o resultado no conjunto inteiro. Qualquer filtro desse tipo precisa ser repetido no conjunto final, na mesma forma das guardas.
3. **O raciocínio já está dentro de `output`** (`llm_usage.py` da biblioteca): o custo inferido não o deixa de fora.

## O que segue pendente

- λ medido (portal ou Dharma-AI) e confirmação escrita do crédito de +US$ 3 (só necessária para gerar mais).
- D13: rever os 6 positivos `autor_b2` com conflito de variante antes do SFT.
- Ablação: dois SFT quando houver GPU; `run_name` e `model_id` do segundo SFT ficam para esse momento. Se faltar GPU, a ablação é o primeiro fator a encolher.
- Texto do TCC (`main.tex`): declarar os cortes posteriores, o desvio acima e o viés de unidade como limitações (com aval do autor).
