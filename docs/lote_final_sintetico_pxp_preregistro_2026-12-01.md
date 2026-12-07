# Lote final de positivos sintéticos produto × produto — pré-registro (2026-12-01)

> Escrito ANTES de qualquer chamada paga do lote final. Base: ADR-0022 e a emenda de 2026-12-01
> (lote sem braço vencedor, decisão posterior ao resultado do piloto), aprovadas pelo autor em
> 2026-12-01. Plano: `docs/plano_geracao_final_pxp.md`. Só positivos, só treino; validação, teste,
> amostra cega e TAIL nunca são gerados nem rotulados (ADR-0004 e ADR-0013). Sem credencial, host,
> nome de deployment ou rótulo do teste neste arquivo.

## O que está congelado

| Artefato | sha256 |
|---|---|
| `configs/lote_final_sintetico_pxp.yaml` (parâmetros de B2′ e B1′, filtros, gates Q1–Q3, monitoramento, tetos e paradas) | `7174b2869d34c7d8e632a494ad988cd54dbc28575fa1fa9215969274637d90e7` |
| `limites.json` (hold-out do piloto; fora do repositório, copiado sem mudança para a entrada do lote) | `af5f35a236315c5e0a00f1b01a95228dee9c3ab7a9e250c8c65946b7f76424f3` |
| `configs/piloto_sintetico_pxp.yaml` (herdada pelo sha; inalterada desde o pré-registro do piloto) | `1346186d970f46dd9f1b8b880435658590743a6f493cb2bdb5410aef74aa9fb0` |

Depois desta nota a config do lote não é editada. Qualquer mudança exige novo pré-registro.

Código, no momento da gravação (commit de base `642d75b`, árvore com alterações não commitadas; `make check` verde com 2.110 testes):

| Arquivo | sha256 |
|---|---|
| `scripts/lote_sintetico_pxp.py` | `e45ea01bdbc4b77b5b2095aed6bb6ebd7b30d4a906203bfbbfe0a2b6d6b0d687` |
| `scripts/piloto_sintetico_pxp.py` | `8cfbdaa55f3603c95b97a7d5aef81bcc575dac8f2eba9499daef5e3fb4ed68d0` |
| `scripts/piloto_sintetico_orquestracao.py` | `9ca1a945a58bef1c30ec1368342151c27bd163dc5a33c86ccc1757bb47aced77` |
| `~/tcc-generator-teste/executor_piloto.py` (fora do repositório) | `dbf17023bcf5f77144bf1df848d82f599bcce6d43b3d831a139d7dc31d1d7c58` |
| `~/tcc-generator-teste/rodar_braco.sh` (fora do repositório) | `e91053f620e54ea71a0f5987d077fa32e76d2aeb7f28feb441654be9fe023f23` |

## Desenho (resumo da config)

- **Reaproveitamento do piloto:** 682 sobreviventes → 662 sem duplicata entre braços → 645 sem artefato → 635 sem `sim_tok` < 0,10 → **543** sem `sim_car` ≥ 0,90 (0 textos iguais a produto real do treino). Faixas A 351, B 157, C 35.
- **B2′ (`generate` revisto):** 1 exemplo por documento, 20 documentos por lote (16 âncoras "abreviar" e 4 "expandir", estas só com diretiva neutra), `strict_context: true`, as 3 melhores instruções e as diretivas que ficaram (plano §1.6), âncoras novas (nunca as 250 do piloto, as sementes, o hold-out ou os produtos dos 6 conflitos). Teto US$ 2,30.
- **B1′ (`extend` revisto):** rotações de 6 exemplos, base de 10 sementes, diretivas que ficaram, instrução base sem a frase da unidade, 3 tipos-alvo por rotação sem repetição. Teto US$ 1,00.
- **Braço 3:** descontinuado.
- **Sementes e hold-out:** os do piloto, com sha conferido.
- **Filtros por item, em ordem:** os do piloto (`aplicar_filtros`), depois os posteriores: artefato de catálogo, `sim_tok` < 0,10, `sim_car` ≥ 0,90, texto gerado igual a produto real do treino, deduplicação entre fontes e lotes (prioridade piloto b2 > b1 > b3, depois B2′ e B1′).
- **Gates de qualidade (reprovam):** Q1 vazamento residual = 0 (aborta, na geração, na gravação e no `exportar`); Q2 no máximo 15% com `sim_tok` < 0,20 (o excesso é sorteado com a seed e cortado); Q3 2ª conferência cega de 40 itens (36 gerados 6/6/6/9/9 + 4 controles, pelo menos 8 abaixo de 0,20): reprova com mais de 3 `n` em `mesmo_sku` ou mais de 4 em `plausivel`; fonte com 2 ou mais `n` sai inteira; menos de 3 de 4 controles certos invalida a sessão. Teto de volume: 3.000 pares.
- **Monitoramento (não reprova):** quase-duplicata, triviais, medianas de `sim_tok` e `sim_car`, faixas, classe "unidade" (alvo ≤ 40%), tipos e marcas, US$ por par útil.
- **Recálculo:** se o `c` medido na amostra passar de 1,5 × o central (B2′ US$ 0,0042; B1′ US$ 0,0117 por par útil), para e recalcula a alocação com o autor.

## Custo: λ não medido

1. **λ não foi medido.** O autor não tem acesso ao portal do Azure e não há como obter agora o valor cobrado. Os tetos (`b2p` US$ 2,30, `b1p` US$ 1,00, `orcamento.saldo_usd` US$ 3,80) valem em **dólares a preço inferido** (US$ 1,10 de entrada, 0,275 de cache e 6,60 de saída por 1M tokens), não em dólares cobrados. O cenário é o S1 (sem o crédito adicional de US$ 3, ainda não confirmado por escrito).
2. **Risco assumido.** Se o λ real for maior que 1, a chave pode esgotar antes de o teto parar o lote, e a parada será por falha. O custo disso é só volume (menos pares), não validade: as unidades já concluídas ficam gravadas e passam pelos mesmos filtros e gates.
3. **Ponto cego do custo registrado.** `cached_input` foi 0 em todas as 85 chamadas do piloto. O raciocínio (399.057 tokens) já está contido nos 570.131 de `output` e é cobrado a preço de saída. Ponto cego: não se sabe se a escrita de cache explícita é cobrada à parte, e uma chamada que termina em exceção não tem o custo registrado. Os dois casos podem deixar o custo inferido abaixo do real.
4. **Comparativo do piloto:** 1.839.169 tokens de entrada e 570.131 de saída, US$ 5,79 a preço inferido (85 etapas, 9 com falha), mais cerca de US$ 0,45 do teste de fluxo: cerca de US$ 6,2 no total.
5. **λ medido depois.** Quando o portal ou a Dharma-AI informarem os valores, λ entra no relatório final como resultado medido, sem alterar este pré-registro.

## Paradas

- **Teto por braço:** antes de cada unidade o orçamento projeta `gasto + n_unidades × pior custo por unidade × 3` e para se passar do teto (código de saída 11).
- **Falhas:** o executor para na 1ª falha de cada processo, que roda uma unidade só. O laço do `rodar_braco.sh` para depois de 3 falhas seguidas (valor fixo no script). `falhas_seguidas_maximo` da config não é lido por nenhum código.
- **Recálculo pelo custo:** ver "Desenho".
- **Global:** gasto acumulado da chave igual ao saldo do cenário, total único ≥ 3.000, ou Q1 ou Q3 reprovam.

## Limitações declaradas

- Os filtros posteriores e o desenho B2′ + B1′ foram escolhidos depois de ver o resultado do piloto (`nenhum_passa` pela regra pré-registrada de 2026-11-27, que não é revista). Podem favorecer o desenho escolhido; a ablação com e sem sintético (spec 004 RF3) mede o efeito no teste.
- O `extend` sorteia com o `random` global e roda em concorrência: a execução é só aproximadamente reprodutível. O artefato reprodutível é o arquivo gerado (sha no manifesto).
- A 2ª conferência tem cegamento parcial (o estilo do gerador pode denunciar a origem) e IC largo.
