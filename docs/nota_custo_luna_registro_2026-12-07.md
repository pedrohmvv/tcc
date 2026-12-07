# Nota sobre o custo do Luna no registro de importação (2026-12-07)

**Registro:** `resultados/treino/importacao_pxp_teste_gpt_6_luna.json`, campos `custo_inferido_usd` (0,1061) e `custo_por_chamada_usd` (0,000122). **Este arquivo não foi regerado.**

## O que o campo guarda

O `custo_inferido_usd` foi calculado na importação com os preços de **US$ 1,10 por milhão de tokens de entrada e US$ 6,60 por milhão de saída**, vindos de `configs/lote_final_sintetico_pxp.yaml`. Conferência da conta com os tokens do próprio registro (870 chamadas, 75.534 tokens de entrada e 3.480 de saída):

- 75.534 × 1,10 / 1.000.000 = US$ 0,08309
- 3.480 × 6,60 / 1.000.000 = US$ 0,02297
- soma: US$ 0,10606, que é o 0,1061 do registro.

Esses preços **não têm fonte**: a ficha de preços (`docs/fichas_referencias_2026-12-07.md`, seção "API de tokens") registra que 1,10 e 6,60 não aparecem para nenhum modelo luna, sol ou terra na página de preços, em nenhum nível, e que devem sair da tabela de custo.

## O que vale

Vale a tabela do texto (`latex/tcc_artigo/tabelas/tab_custo_computacional_pxp.tex`, gerada de `configs/custo_computacional.yaml`): **US$ 0,10 por milhão de entrada e US$ 0,50 por milhão de saída**, nível Standard, página de preços da API da OpenAI, acesso em 2026-12-07 (entrada `openai2026precos` no `.bib`). Com os mesmos tokens:

- 75.534 × 0,10 / 1.000.000 = US$ 0,00755
- 3.480 × 0,50 / 1.000.000 = US$ 0,00174
- soma: US$ 0,0093, ou seja, cerca de **US$ 0,009**, que é o número do texto.

O texto diz "preço de lista da API da OpenAI" e que o faturamento real no Azure (o serviço usado) pode diferir; não diz "preço pago". Nenhum resultado de desempenho depende desse campo.

## Consequência

O `custo_inferido_usd` do JSON é cerca de 11,4 vezes o do texto (0,1061 contra 0,0093) e **não deve ser citado**. Quem abrir `resultados/` e achar os dois números deve usar este documento: o registro guarda o cálculo com preços antigos sem fonte, e o número válido é o da tabela.
