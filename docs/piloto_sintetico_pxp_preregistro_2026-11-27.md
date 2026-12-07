# Piloto de positivos sintéticos produto × produto — pré-registro (2026-11-27)

> Escrito ANTES de qualquer chamada paga. Base: ADR-0022 (texto aprovado pelo autor em 2026-11-27).
> Só positivos, só treino; validação, teste, amostra cega e TAIL nunca são gerados nem rotulados
> (ADR-0004). Sem credencial, host ou rótulo do teste neste arquivo.

## O que está congelado

| Artefato | sha256 |
|---|---|
| `configs/piloto_sintetico_pxp.yaml` (gates, regra de decisão, parâmetros dos braços) | `1346186d970f46dd9f1b8b880435658590743a6f493cb2bdb5410aef74aa9fb0` |
| `limites.json` (calculado do hold-out; fora do repositório) | `af5f35a236315c5e0a00f1b01a95228dee9c3ab7a9e250c8c65946b7f76424f3` |

Commit de base: `642d75b` (árvore com alterações não commitadas). Código:
- `scripts/piloto_sintetico_pxp.py`: preparar, avaliar, planilha, apurar, decidir. Sem rede.
- `scripts/piloto_sintetico_orquestracao.py`: orçamento, parada no teto, redação de segredo.
- Executor fora do repositório: `~/tcc-generator-teste/executor_piloto.py`.

Testes: 55 novos, com `make check` verde (2.015 testes).

## Pool, hold-out e sementes (`preparar`, seed 20261127)

- **Pool:** B2 consolidada (original + restante), lida só para leitura com as funções do 03, sem rodá-lo.
  - 409 positivos depois da deduplicação por texto, todos com os dois produtos no treino.
  - 3 saem por casar com texto proibido (pré-filtro). Nenhum texto proibido resta: a checagem final aborta.
  - 6 saem por conflito de variante.
  - Ficam 406 anotados: A 86, B 183, C 77, D 60.
- **Hold-out (15%, estratificado):** 61 pares (A 13, B 27, C 12, D 9). Nunca vira semente, exemplo nem documento.
- **Sementes:** 288 (A 71, B 152, C 65). A faixa D (trivial) não entra.
- **Limites do hold-out** (52 pares não triviais):
  - mediana `sim_tok` 0,571 e `sim_car` 0,678;
  - faixa A 25%;
  - token mais raro preservado em 94,2%, então o G6 mínimo é 0,844 (limite inferior de Wilson).
- **Braço 1** (`extend`): 30 rotações × 15 exemplos (450). Cada rotação tem 10 exemplos-base próprios e `custom_instructions` próprias.
- **Braço 2** (`generate`): 25 lotes × 10 documentos × 2 positivos (500).
  - As 250 âncoras são produtos do treino com tamanho no texto e pelo menos um token raro, proporcionais por loja.
  - Cada documento traz 4 exemplos sem token raro em comum com a âncora.
- **Braço 3** (híbrido): 27 rotações × 15 (405), com base de 5 sementes e 5 sobreviventes do braço 2.

### Positivos da B2 (treino) com possível erro de rótulo: para o autor rever

Estes pares ficaram fora das sementes e do hold-out. A planilha não foi alterada.
- `Tempero Completo com Pimenta Sabor Ami 300g` ↔ `SABOR AMI S PIMENTA 300G`
- `Tempero Completo Sabor Ami Sem Pimenta 300g` ↔ `SABOR AMI C PIMENTA 300G`
- `Bala Menta com 3 Unidades HALLS Pacote 84g` ↔ `Pastilha Halls Cereja Bag Com 3 84g`
- `Vinho Tinto Portugues Casa Ferreirinha Papa Figos 750ml` ↔ `VINHO PORT CASA FERREIRINHA PAPA FIGOS BCO 750ML`
- `Vh Del Grano Frisante 750ml Rose Suave` ↔ `Vinho Branco Del Grano Frisante Gold Suave 750ml`
- `Páprica Picante BR SPICES 45G` ↔ `Paprica Doce Br Spices 45g`

## Gates por braço (todos obrigatórios)

| # | Gate | Limite |
|---|---|---|
| G1 | formato válido / brutos | ≥ 0,90 |
| G2 | cópia ou contaminação / brutos | ≤ 0,10 |
| G3 | quase-duplicata interna / brutos | ≤ 0,20 |
| G4 | trivial / brutos | ≤ 0,15 |
| G5 | descarte pela regra de SKU / brutos | ≤ 0,10 |
| G6 | token mais raro preservado nos sobreviventes | ≥ 0,844 |
| G7 | sobreviventes: mediana `sim_tok` ≤ 0,571; mediana `sim_car` ≤ 0,678; faixa A ≥ 30%; `sim_tok` < 0,20 em ≤ 5% | todos |
| G8 | vazamento residual | = 0 (aborta) |
| G9 | sobreviventes dentro do teto | ≥ 120 |
| G10 | conferência cega, 12 itens por braço | `mesmo_sku = n` ≤ 2 e `plausivel = n` ≤ 3; controles reais com pelo menos 3 de 4 `s`, senão a sessão é inválida |

## Regra de decisão

1. Passa quem cumprir **todos** os gates de G1 a G10.
2. Entre os que passam, vence o de maior diversidade D, calculada numa subamostra de tamanho igual com 200 bootstraps. D é a média das entropias normalizadas de tipo, classes de ruído e faixa. A vitória só vale se o IC de 95% da diferença não contiver 0.
3. Em caso de empate, vence o menor custo por sobrevivente.
4. Se os custos diferirem menos de 20%, vence o mais simples, nesta ordem: braço 2, braço 1, braço 3.
5. Se nenhum passar, não há lote final. Nova rodada só com novo aval e novo pré-registro.
6. O vencedor ainda passa por uma 2ª conferência de 40 itens: `mesmo_sku = n` ≤ 4.

## O que a conferência de 12 itens por braço permite concluir

- Pega falha grosseira. Com erro verdadeiro de 30%, a chance de ver 3 ou mais erros (reprovar) é 75%. Com erro de 10%, a chance de reprovar indevidamente é 11%.
- **Não** ordena braços e **não** estima a taxa de erro: 2 erros em 12 dão um IC de Wilson de [4,7%; 44,8%]. Quem separa os braços é a métrica automática.
- O cegamento é parcial, porque o estilo do gerador pode denunciar a origem.

## Orçamento

O preço por 1M de tokens é informado pelo autor no executor. Os valores inferidos dos logs do teste de fluxo são US$ 1,10 (entrada) e US$ 6,60 (saída).

| Braço | Previsão | Teto (parada automática antes da chamada que passaria) |
|---|---|---|
| 1 | cerca de US$ 2,8 | US$ 3,00 |
| 2 | cerca de US$ 1,4 | US$ 2,00 |
| 3 | cerca de US$ 2,4 | US$ 2,50 |
| Total | cerca de US$ 6,6 | US$ 7,50 |

Com os cerca de US$ 0,45 já gastos no teste de fluxo, o total fica dentro dos US$ 10 da chave cedida.

## Desvios em relação ao plano aprovado (decididos antes de ver saída)

1. **Categoria-proxy:** usa a palavra de tipo mais frequente no próprio treino (150 tipos), não o dicionário canônico, porque ele é de alimentos da POF e não cobre limpeza nem higiene.
2. **Normalização:** só o apóstrofo é removido sem quebrar o token. O hífen continua separando palavras.
3. **Âncoras do braço 2:** exigem pelo menos um token raro. Sem ele, a regra de marca não confere o positivo e a chamada seria desperdiçada (91 produtos excluídos).
4. **Léxico de variante:** sem `original`/`tradicional`, que são sinônimos na B2 (Maille, Águia), e com o grupo `picante`/`doce`/`defumada`. O ajuste foi feito com base nos conflitos do próprio pool, antes de qualquer geração.
5. **Limites G6 e G7:** calculados no hold-out **sem** a faixa D (a saída também perde os triviais no filtro). A mediana de `sim_tok` ficou em 0,571, não nos ~0,62 do plano, que incluía D.
6. **Pool:** pares que vazam saem por pré-filtro (como na escolha de exemplos do teste de fluxo). Qualquer texto proibido que reste aborta.
