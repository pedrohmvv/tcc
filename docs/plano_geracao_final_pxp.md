# Plano da geração final de positivos sintéticos produto × produto (2026-12-01)

> **Autocontido:** outra sessão executa este plano sem ver a conversa que o gerou.
> **Estado (atualizado em 2026-12-01, noite): EXECUTADO.** A emenda (§3) e o pré-registro (§5) foram aprovados pelo autor, P1 a P7 implementados, o lote gerado sob o cenário S1 (λ = 1, não medido) e gravado: 1.139 positivos, 2ª conferência aprovada. Resultado, custo e desvios em `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md`; pré-registro em `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md`; estado geral em `docs/retomada_sessao_2026-12-01.md`. O texto abaixo é o plano original e não foi reescrito (os números dele são projeções; os medidos estão no relatório).
> **Base:** ADR-0022, `docs/piloto_sintetico_pxp_preregistro_2026-11-27.md` e as saídas do piloto em `~/tcc-generator-teste/piloto_sintetico/`, fora do repositório.
> **Números:** tirados dessas saídas por análise offline (custo zero). A reprodução fica no passo P1 (§6).

## 0. Contexto em 10 linhas

1. **Piloto (ADR-0022):** três braços do Dataset Generator geram **só positivos de treino** p×p:
   - braço 1: `extend`;
   - braço 2: `generate` ancorado em produtos reais do treino;
   - braço 3: híbrido.
2. **Resultado pré-registrado:** `nenhum_passa`. Os três reprovam em G3 (quase-duplicata interna) e G7 (distância), e o braço 2 também em G4 (trivial).
3. **Conferência cega do autor (G10):**
   - 36 de 36 gerados foram julgados mesmo SKU e 35 de 36 plausíveis;
   - os 4 controles reais vieram certos;
   - IC de Wilson do erro de SKU: [0%; 9,6%].
4. **Decisão do autor (posterior ao resultado):** seguir com a geração final mesmo assim, com desenho revisto e filtros novos declarados como posteriores (post-hoc).
5. **Restrições inegociáveis:**
   - só treino; validação e teste nunca passam por gerador, LLM ou juiz (ADR-0004/0013);
   - credenciais só em variável de ambiente;
   - `configs/piloto_sintetico_pxp.yaml` **não muda**, porque o sha dele é o do pré-registro do piloto.

## 1. O que o piloto produziu (números medidos)

### 1.1 Custo (preços inferidos: US$ 1,10 de entrada / 0,275 de cache / 6,60 de saída por 1M tokens)

| Braço | Unidades ok | Custo total | Falhas | US$/unidade | Tokens entrada / saída (raciocínio) | Sobreviventes | US$/sobrevivente |
|---|---|---|---|---|---|---|---|
| 1 `extend` | 27 rotações × 15 | 2,579 | 0 | 0,0955 | 878 k / 244 k (168 k) | 241 | 0,0107 |
| 2 `generate` | 25 lotes × 10 documentos × 2 | 1,036 | 0,156 (5 planos de fallback) | 0,0352 | 164 k / 106 k (84 k) | 242 | 0,0043 |
| 3 híbrido | 24 rotações × 15 | 2,171 | 0 | 0,0905 | 775 k / 200 k (132 k) | 199 | 0,0109 |

Com o teste de fluxo, o gasto total da chave fica em ~US$ 6,2 de US$ 10. O raciocínio responde por 65% a 80% da saída, e a saída responde por ~80% do custo.

### 1.2 Aproveitamento (custo afundado)

| Etapa | Braço 1 | Braço 2 | Braço 3 | Total |
|---|---|---|---|---|
| Sobreviventes do piloto | 241 | 242 | 199 | 682 |
| − quase-duplicatas **entre braços** (par sem orientação, cosseno ≥ 0,9; prioridade b2 > b1 > b3) | −6 | −3 | −11 | 662 |
| − artefato `\|`/"categoria" no lado gerado | −5 | −2 | −10 | **645** |
| − `sim_tok` < 0,10 (corte extremo, posterior) | −5 | −1 | −4 | 635 |
| − `sim_car` ≥ 0,90 (quase trivial, posterior) | −12 | −76 | −4 | **543** |

- **Reaproveitável:** 543 pares (faixas A 351, B 157, C 35), com mediana `sim_tok` 0,38, mediana `sim_car` 0,70 e 9,0% abaixo de 0,20.
- **Contra o treino real:**
  - 0 textos gerados são iguais (normalizados) a um produto real do treino;
  - 0 pares são iguais a um par do treino.
- **Cosseno de par ≥ 0,9 com um par do treino:** 64 pares do braço 2 e 1 do braço 1.
  - Origens do par do treino: `pos_ordem` 30, `neg_tamanho` 12, `pos_ruido` 9, `pos_unidade` 9, `autor_b2` 3, `pos_abreviacao` 2.
  - **Não é redundância.** O cosseno do par sobe porque a âncora é compartilhada. O texto gerado difere do parceiro do treino (mediana `sim_tok` 0,60, só 1 idêntico).
  - Os 12 casos com `neg_tamanho` são contrastes úteis: mesmo texto, outro tamanho, outro rótulo.
  - **Decisão:** deduplicar contra o treino pelo **texto gerado**, não pelo par.
- **Artefato `| Categoria: …`:** o treino real tem 0,06% de textos com `|` e 0% com "categoria". Nos sobreviventes, o padrão atinge 2% (braço 1), 1% (braço 2) e 5% (braço 3) dos pares. O autor apontou o padrão na conferência (itens 1 e 6).

### 1.3 Eficiência e diversidade

| Medida | Braço 1 | Braço 2 | Braço 3 | Hold-out real (não trivial) |
|---|---|---|---|---|
| US$ por único sem artefato | 0,0112 | 0,0044 | 0,0122 | — |
| US$ por reaproveitável (§1.2) | 0,0121 | 0,0065 | 0,0128 | — |
| Pares da faixa A por US$ | 71 | 58 | 63 | — |
| Faixas A / B / C dos únicos | 79 / 21 / 0% | 25 / 51 / 24% | 76 / 19 / 4% | 25% na faixa A |
| Mediana de `sim_tok` | 0,33 | 0,60 | 0,30 | 0,57 (mínimo 0,33) |
| `sim_tok` < 0,20 | 13,0% | 1,7% | 14,0% | 0% |
| `sim_car` ≥ 0,90 | 5,2% | 32,1% | 2,2% | 11,5% |
| Tipos (proxy de categoria) / fora das sementes | 60 / 30 | 82 / 37 | 49 / 21 | — |
| Marcas-proxy distintas | 148 | 218 | 111 | — |
| Classe "unidade escrita de outro jeito" | **81%** | 27% | **87%** | 8% |
| Classe "descritivas +/−" | 62% | 48% | 76% | 92% |

**Leitura:**
- **Braço 1:** entrega mais pares distantes por dólar.
- **Braço 2:** é ~3× mais barato por par, ancora em produto real e tem a maior variedade de tipos e marcas. Por outro lado, um terço dos sobreviventes é quase trivial.
- **Braço 3:** é **dominado** pelo braço 1. Custa mais por par, tem menos tipos e marcas, e acumula mais artefatos (5%) e mais pares extremos.
- **Defeito comum a 1 e 3:** os dois reescrevem a unidade em 81% a 87% dos pares, contra 8% no real. A instrução base do `extend` diz "a unidade pode ser escrita de outro jeito equivalente", e o modelo trata isso como obrigatório. É um viés de estilo que o adaptador poderia aprender.

### 1.4 Causas do G3 (quase-duplicata interna)

- **Braço 2:**
  - Todas as 144 quase-duplicatas eram o **2º exemplo** da mesma âncora.
  - O 1º exemplo sobrevive em 199 de 250 documentos (79,6%) e é descartado como trivial em 44 e por SKU em 7.
  - O 2º exemplo adiciona só 43 sobreviventes em 250 documentos.
  - **Correção:** `exemplos_por_documento: 1`.
- **Braços 1 e 3:**
  - 92 de 104 (braço 1) e 87 de 108 (braço 3) das quase-duplicatas repetem um par da **mesma rotação**.
  - A taxa sobe com a posição dentro da rotação: no braço 1, 21% nas posições 0–4, 30% nas 5–9 e 39% nas 10–14; no braço 3, 18%, 49% e 39%.
  - **Correção:** rotações de **6** exemplos (o custo da chamada de análise por rotação é pequeno: ~2,5 k tokens de entrada contra ~30 k das gerações), com tipos-alvo distintos por rotação.
- **Monitoramento:** o G3 mede desperdício, não qualidade, porque os filtros já removem as duplicatas. No lote final, ele passa a ser medido e não reprova nada (§5).

### 1.5 Causas do G7 (distância)

- **Braços 1 e 3:** distantes demais. Abaixo de 0,20 ficam 13% a 14% dos pares, contra 0% no hold-out, cujo mínimo é 0,33. Mesmo assim:
  - nos pares abaixo de 0,20, o token mais raro (proxy de marca) é preservado em 90%;
  - as classes dominantes são unidade, abreviação e descritivas;
  - a diferença mediana de comprimento é de 2 tokens;
  - na conferência, os 2 pares abaixo de 0,20 e os 5 abaixo de 0,30 foram julgados mesmo SKU e plausíveis.
- **Braço 2:** perto demais. A mediana de `sim_car` é 0,847, e 32% dos pares ficam em ≥ 0,90. As causas:
  - **Direção da âncora:**
    - âncora longa (direção "abreviar"): o 1º exemplo sobrevive em 85%, com 12% de triviais e mediana `sim_tok` 0,57;
    - âncora curta ou em caixa alta (direção "expandir"): sobrevive em 73%, com 25% de triviais e mediana 0,67.

    Com `strict_context: true` o modelo não pode acrescentar informação, então expandir vira trocar caixa e acento.
  - **Diretivas que pouco reescrevem:** a tabela da §1.6 lista as diretivas com mais triviais e as de `sim_tok` alta.
- **Cortes posteriores defensáveis:**
  - excluir só o extremo, `sim_tok` < 0,10 (10 pares);
  - limitar, e não proibir, a parte abaixo de 0,20 do conjunto final a **≤ 15%** (hoje 9,0% no reaproveitável);
  - excluir os quase triviais (`sim_car` ≥ 0,90), que repetem o que as regras `pos_*` já cobrem (6.000 positivos no treino).

  São escolhas posteriores ao resultado e ficam declaradas assim na emenda (§3).

### 1.6 Instruções e diretivas: o que gerou reescrita real sem perder SKU

**Braço 2, diretivas por documento.** Os números de cada linha são: n, sobrevivência, triviais, descarte por SKU, mediana de `sim_tok` dos sobreviventes e fração de faixa A.

| Diretiva | n | Sobrev. | Triv. | SKU | `sim_tok` | A | Decisão |
|---|---|---|---|---|---|---|---|
| cupom fiscal de PDV (caixa alta, abreviado, ≤ 30 caracteres) | 40 | 0,62 | 0 | 0 | 0,40 | 0,60 | **mantém** |
| etiqueta de atacado (marca primeiro, abreviações com ponto) | 43 | 0,60 | 0,05 | 0 | 0,48 | 0,46 | **mantém** |
| abrevie 2–3 palavras (não a marca) | 24 | 0,71 | 0 | 0 | 0,57 | 0,18 | **mantém** |
| tire o nome do tipo, deixe marca, linha, variante e tamanho | 42 | 0,52 | 0 | 0,05 | 0,60 | 0,36 | **mantém** |
| escreva a marca como as lojas grafam e troque uma palavra por sinônimo | 38 | 0,58 | 0,05 | 0,03 | 0,67 | 0,14 | mantém (neutra) |
| troque o tipo por sinônimo ou nome de catálogo | 34 | 0,47 | 0,09 | 0 | 0,68 | 0,19 | mantém (neutra) |
| escreva a unidade de outro jeito e abrevie | 26 | 0,54 | 0 | **0,35** | 0,38 | 0,71 | **remove** (erra o tamanho) |
| acrescente ou remova 1–2 palavras descritivas | 38 | 0,32 | **0,63** | 0 | 0,75 | 0 | **remove** |
| mude a ordem e reescreva a unidade | 54 | 0,41 | 0,31 | 0,02 | 0,65 | 0,09 | **remove** |
| desfaça as abreviações e acrescente tipo e embalagem | 31 | 0,42 | 0,32 | 0 | 0,56 | 0,23 | **remove** (conflita com `strict_context`) |
| descrição de e-commerce | 50 | 0,46 | 0,28 | 0 | 0,67 | 0,17 | **remove** (mesma causa) |
| erro de digitação | 29 | 0,52 | 0,24 | 0 | 0,71 | 0 | **remove** |
| acrescente o nome do tipo e da embalagem / só uma palavra de embalagem | 33 | 0,45 | 0,06 | 0 | 0,83 | 0 | **remove** |

**Braço 2, instruções por lote.** Os números de cada linha são: n, sobrevivência, triviais e descarte por SKU. As instruções se confundem com as diretivas, então a evidência é fraca.
- Melhores, que ficam:
  - "Simule o ruído real…" (140; 0,52; **0,09**; 0,01);
  - "Tarefa: dado o PRODUTO…" (75; 0,56; 0,16; 0,01);
  - "Você reescreve descrições…" (52; 0,56; 0,19; 0).
- Piores, que saem:
  - "Para cada documento, escreva a descrição que outra rede…" (78; 0,46; **0,28**);
  - "Gere variações realistas…" (58; 0,43; **0,24**; 0,07).

**Braço 1, diretivas por rotação.** Os números de cada linha são: n, sobrevivência, descarte por SKU, quase-duplicata, mediana de `sim_tok` e fração abaixo de 0,20.
- **Ficam:**
  - troque o tipo por sinônimo (30; **0,80**; 0,07; 0,10; 0,28; 0,08);
  - abrevie 2–3 palavras (30; 0,73; 0; 0,23; 0,24; 0,18);
  - etiqueta de atacado (75; 0,69; 0,04; 0,21; 0,33; 0,17);
  - acrescente o nome do tipo e da embalagem (15; 0,73; 0; 0,20; 0,44; 0);
  - mude a ordem (30; 0,70; 0; 0,23; 0,56; 0), para dar pares de faixa B.
- **Saem:**
  - acrescente ou remova 1–2 palavras (sobrevivência 0,20 e quase-duplicata **0,60**);
  - tire o nome do tipo (SKU **0,27**);
  - erro de digitação (SKU 0,20);
  - marca como as lojas grafam (SKU 0,16: troca a marca);
  - descrição de e-commerce (quase-duplicata 0,44);
  - cupom fiscal (quase-duplicata 0,47 e 31% abaixo de 0,20).

**Instrução base do `extend`:** tirar a frase "a unidade pode ser escrita de outro jeito equivalente" (§1.3). Ela fica só como uma diretiva de baixo peso.

### 1.7 Qualidade, conferência e conflitos da B2

- **1ª conferência:** 12 itens por braço e 4 controles.
  - Mesmo SKU: 36 de 36 `s`. Plausível: 35 de 36 `s`.
  - IC de Wilson do erro de SKU: 0/12 dá [0%; 24%] por braço, e 0/36 dá [0%; 9,6%] no total.
  - Isso exclui falha grosseira, mas não prova taxa baixa.
- **Os 6 positivos da B2 com conflito de variante** (Sabor Ami com/sem pimenta ×2, Halls menta/cereja, vinho tinto/BCO, Del Grano rosé/branco, páprica picante/doce):
  - não afetam âncoras: 0 âncoras são produtos deles e 0 textos gerados coincidem com os textos deles;
  - estão no **treino** como `autor_b2 match` (11 pares `autor_b2` envolvem esses produtos), e isso é um problema de rótulo do treino independente do sintético;
  - **recomendação:** o autor revê os 6 antes do SFT (pendência própria, fora deste plano).

## 2. Decisão recomendada do desenho final

- **Reaproveitar os 543 pares do piloto** que passam nos cortes da §1.2, depois da 2ª conferência (§5).
- **Gerar o complemento com dois braços revistos:**
  - **B2′ (`generate` revisto, 70% do orçamento novo):**
    - 1 exemplo por documento e lotes de 20 documentos (um plano a cada 20, metade das falhas de plano);
    - 80% das âncoras na direção "abreviar" e 20% na "expandir", só com diretivas neutras (sinônimo, grafia da marca), para não perder lojas como a `guedes_api`;
    - diretivas e instruções escolhidas na §1.6;
    - âncoras novas, nunca as 250 do piloto. Há 10.335 elegíveis (5.742 "abreviar" e 4.593 "expandir") antes do filtro de vazamento.
  - **B1′ (`extend` revisto, 30% do orçamento novo, faixa A e B):**
    - rotações de 6 exemplos;
    - diretivas da §1.6;
    - instrução base sem a frase da unidade;
    - 3 tipos-alvo por rotação, sorteados **sem repetir** entre rotações enquanto houver tipos.
  - **Braço 3:** descontinuado (dominado, §1.3).
- **Volume total:** no máximo 3.000 sintéticos (ADR-0022). Com 2.000, a fração de `match` do treino fica em 0,493.

### 2.1 Custo por par útil, paramétrico

O custo por par útil é `c = λ · u / y`, em que:
- `λ` é o preço real dividido pelo inferido, a medir no portal (1 se os preços estiverem certos);
- `u` é o custo por unidade nos preços inferidos;
- `y` são os pares úteis por unidade, depois de filtros, deduplicação e cortes.

| Braço | `u` (inferido) | `y` central (faixa) | `c` central (faixa), λ = 1 |
|---|---|---|---|
| B2′ | US$ 0,00352 × f por documento, com f = 0,75 (0,6 a 1,0) pela saída de 1 exemplo em vez de 2 | 0,63 (0,55 a 0,72): 85% de sobrevivência do 1º exemplo em "abreviar" × 75% fora dos quase triviais × 99% sem artefato | **US$ 0,0042** (0,0029 a 0,0064) |
| B1′ | US$ 0,0070 por exemplo (0,0064 + ~10% de análise extra com rotações de 6) | 0,60 (0,53 a 0,65): de 52,6% no piloto, com menos quase-duplicatas | **US$ 0,0117** (0,0095 a 0,0140) |

Com 70% do dinheiro em B2′ e 30% em B1′, cada dólar útil compra `0,7/0,0042 + 0,3/0,0117 ≈ 192/λ` pares.

### 2.2 Cenários

O orçamento útil é 85% do saldo; os 15% restantes ficam para falhas, retentativas e a amostra de calibração.

| Cenário | Saldo | Útil | Novos (λ = 1) | + reaproveitados | **Total único estimado** (−3% de deduplicação) | Faixa A esperada |
|---|---|---|---|---|---|---|
| S1: só o saldo atual | US$ 3,8 | US$ 3,23 | ~620 (B2′ ~540, B1′ ~80) | 543 | **~1.130** | ~55% |
| S2: com +US$ 3 da Dharma | US$ 6,8 | US$ 5,78 | ~1.110 (B2′ ~965, B1′ ~150) | 543 | **~1.600** | ~55% |
| S3: preço real à metade (λ = 0,5) | US$ 3,8 / 6,8 | 3,23 / 5,78 | ~1.240 / ~2.220 | 543 | **~1.740 / ~2.700** | ~55% |

- **Fórmula geral:** total ≈ 0,97 × (543 + 192 × útil / λ), limitado a 3.000.
- **Faixa da estimativa:** com os extremos de `c` da §2.1 (B2′ de 0,0064 a 0,0029; B1′ de 0,0140 a 0,0095), o S2 fica entre **~1.260 e ~2.060** pares.
- **Recalibração:** a amostra de calibração (§7, R2) mede `u` e `y` reais de B2′ e B1′ antes de liberar o `completo`. Se o `c` medido passar de 1,5× o central, a alocação é refeita antes de continuar.
- **Tempo:** no S2, B2′ precisa de ~1.530 documentos em ~77 lotes de 20 (~60 min, um lote por processo). B1′ precisa de ~41 rotações (~25 min).

## 3. Rascunho da emenda (NÃO aplicado; o autor aprova antes de qualquer execução)

> ## Emenda de 2026-12-XX ao ADR-0022: lote final sem braço vencedor (decisão posterior ao resultado)
> **Decisão do autor, a aprovar.** Emenda os itens 3, 6 e 8 do ADR-0022. Emenda o item 3 do ADR-0015 (que segue **Proposto**, pendência E6) no mesmo sentido do ADR-0022. Não altera o ADR-0004 nem o item 7 do ADR-0013: nenhum gerador ou LLM gera ou rotula validação, teste, amostra cega ou TAIL.
>
> **Contexto (achado do piloto).**
> - Pela regra pré-registrada em `docs/piloto_sintetico_pxp_preregistro_2026-11-27.md`, o resultado foi **nenhum braço passa**:
>   - G3: 25,7%, 29,9% e 30,0% contra o limite de 20%;
>   - G7d (braços 1 e 3): 12,4% e 15,6% contra 5%;
>   - G7b (braço 2): 0,847 contra 0,678;
>   - G4 (braço 2): 16,8% contra 15%.
> - Esse resultado fica registrado como achado do piloto e não é revisto.
> - A conferência cega (G10) aprovou os três braços: 36/36 mesmo SKU e 35/36 plausíveis, com 4/4 controles certos.
> - A análise posterior (`docs/plano_geracao_final_pxp.md`, §1) atribui:
>   - o G3 ao 2º exemplo por documento e às rotações longas;
>   - o G7 ao viés de unidade do `extend` e ao conflito entre `strict_context` e diretivas de expansão.
>
> **Decisão (posterior ao pré-registro, declarada como tal).**
> 1. O lote final segue **sem braço vencedor**, com o desenho revisto B2′ + B1′ do plano. O braço 3 é descontinuado.
> 2. Os sobreviventes do piloto **podem** virar treino, se passarem pelos filtros novos e pela 2ª conferência. Isso revoga, para eles, a frase "a saída fica fora do repositório e não é rótulo de treino" do item 3(a).
> 3. **Filtros novos, posteriores:**
>    - artefato de catálogo (`|` ou a palavra "categoria" no lado gerado);
>    - `sim_tok` < 0,10;
>    - `sim_car` ≥ 0,90;
>    - deduplicação entre braços e lotes (par sem orientação, cosseno ≥ 0,9);
>    - texto gerado igual (normalizado) a um produto real do treino;
>    - teto de 15% para pares com `sim_tok` < 0,20 no conjunto final.
> 4. **Os gates de eficiência (G3, G4) e de distribuição (G7) do piloto** passam a monitoramento no lote final. Os gates de qualidade ficam no novo pré-registro (`configs/lote_final_sintetico_pxp.yaml`, sha numa nota datada antes da 1ª chamada paga):
>    - vazamento = 0;
>    - regras de SKU;
>    - 2ª conferência cega de 40 itens.
> 5. **Origem e formato:**
>    - origem `sintetico_gerador`, rótulo `match`;
>    - ids `sint_ger_<hash>`;
>    - arquivo `dados/processados/treino_sintetico_pxp.parquet`, só treino;
>    - B2′ herda a partição `treino` da âncora. Os pares do `extend` (os dois lados inventados) são declarados `treino` e passam pelos mesmos filtros de vazamento;
>    - `"split": false` sempre que o serviço do Generator for usado. Os agentes chamados diretamente não gravam dataset.
> 6. **Orçamento:**
>    - teto de US$ 3,8 (saldo da chave cedida), elevado a US$ 6,8 só com a confirmação escrita do crédito adicional pela Dharma-AI, registrada em `docs/pendencias_autor.md`;
>    - 15% de reserva.
> 7. **Ablação com e sem sintético** (spec 004 RF3): fator obrigatório se houver GPU para dois SFT; é o primeiro a encolher se faltar.
>
> **Consequências.**
> - A reprodutibilidade vem do arquivo gerado (sha no manifesto), não da regeneração.
> - O efeito do sintético é medido no teste pela ablação, não presumido.
> - Os cortes posteriores podem favorecer o desenho escolhido. Isso fica declarado como limitação no texto do TCC.

**Sincronizações depois do aval:**
- `CLAUDE.md` e `AGENTS.md`: o Generator deixa de estar suspenso neste escopo;
- spec 001: RF2, RF3 (`origem = sintetico_gerador`) e CA;
- `specs/001-construcao-dataset-ground-truth/design-treino-pxp.md`;
- spec 003 RF3: fonte extra no `exportar`;
- spec 004 RF3: o fator da ablação;
- `docs/pendencias_autor.md`: pendência D5 e a nova revisão dos 6 conflitos.

## 4. Lições de engenharia (reaproveitar sem mudar)

1. **Uma rotação por processo.** O cliente HTTP do agente, reaproveitado numa 2ª rotação do mesmo processo, falha no plano com `Connection error`, e o agente cai no plano de fallback (perguntas e respostas). Isso aconteceu 5 vezes em 30 lotes, sempre na 2ª rotação. O primeiro lote de cada processo nunca falhou. `executor_piloto.py --por-processo 1` resolve.
2. **Renomear o checkpoint da rotação com falha.** Se o `ckpt_<id>.json` de uma falha ficar no lugar, a retomada o reaproveita, gasta 0 token e repete a mesma falha. Isso aconteceu 4 vezes antes da correção (`isolar_checkpoint`).
3. **Códigos de saída para o laço do shell:** 10 = nada pendente; 11 = parou no teto; 2 = falha (o custo é registrado e a rotação continua pendente).
4. **Teto com projeção de fator 3** (`Orcamento.cabe`): para de 2 a 3 rotações antes do teto nominal (braço 1: 27 de 30; braço 3: 24 de 27). Dimensione o teto como gasto alvo + 3 × o pior custo de unidade.
5. **Amostra antes do `completo`:** o `completo` sem histórico de custo para com `PARADA`, sem custo.
6. **Shell:**
   - carregar o `.env` num subshell (`set -a; source ~/TCC/.env; set +a`);
   - o zsh usa `pipestatus[1]`;
   - um glob sem correspondência gera o aviso `no matches found`, que é só cosmético (use `(N)` ou `setopt null_glob`);
   - **nunca `Ctrl-Z`**, que congela a chamada paga em andamento (use `Ctrl-C`);
   - a saída por pipe só aparece quando o processo termina; acompanhe com `tail -f <braço>/stdout.log | grep -E '^\[braco'`;
   - `rodar_braco.sh` concentra tudo isso.
7. **Redação de segredo:** o `Redator` em stdout e stderr, `gravar_json(..., segredos)` e o deployment registrado só como hash curto. Um teste verifica que o valor da chave não aparece em nenhum arquivo.
8. **Leitura dos resultados:** o `avaliar` relê as saídas sem rede e pode ser repetido; a planilha cega vira uma página (Artifact com `db`), e as respostas são lidas via ArtifactData. O `python3` do sistema não lê parquet: use `uv run`.

## 5. Novo pré-registro curto do lote final (fixado ANTES de gerar)

Arquivo novo: `configs/lote_final_sintetico_pxp.yaml`. Ele não toca na config do piloto. O sha dele vai numa nota `docs/lote_final_sintetico_pxp_preregistro_<data>.md` antes da 1ª chamada paga.

- **Parâmetros:**
  - B2′: `exemplos_por_documento: 1`, `documentos_por_lote: 20`, `strict_context: true`, 80% "abreviar" e 20% "expandir" (só diretivas neutras), listas de diretivas e instruções da §1.6;
  - B1′: `exemplos_por_rotacao: 6`, `sample_size: 10`, diretivas da §1.6, instrução base sem a frase da unidade, tipos-alvo sem repetição;
  - sementes e hold-out **iguais aos do piloto** (mesmos arquivos e sha), para a distribuição de referência continuar a mesma;
  - âncoras: excluir as do piloto, as sementes, o hold-out, os produtos dos 6 conflitos e qualquer texto proibido.
- **Filtros por item** (ordem fixa): os do piloto (`p.aplicar_filtros`), mais artefato, `sim_tok` < 0,10, `sim_car` ≥ 0,90, texto gerado igual a produto real do treino, deduplicação contra o conjunto já aceito (piloto reaproveitado e lotes anteriores).
- **Gates de qualidade** (reprovam):
  - Q1: vazamento residual = 0 (aborta);
  - Q2: no conjunto final, pares com `sim_tok` < 0,20 ≤ 15% (se passar, sorteia com seed e corta o excesso);
  - Q3: **2ª conferência cega**, descrita abaixo.
- **2ª conferência cega:** 40 itens = 36 gerados + 4 controles do hold-out. Os 36 são estratificados por fonte, 6 de cada uma das reaproveitadas (piloto b1, b2 e b3) e 9 de cada uma das novas (B2′ e B1′), com pelo menos 8 itens com `sim_tok` < 0,20.
  - Reprova se, nos 36 gerados, `mesmo_sku = n` passar de 3 (3/36 dá IC de Wilson [2,9%; 21,8%]) ou `plausivel = n` passar de 4.
  - Uma fonte com 2 ou mais `n` em `mesmo_sku` sai inteira do conjunto final.
  - Controles com menos de 3 de 4 `s` invalidam a sessão, que é refeita.
- **Monitoramento** (não reprova; vai no relatório): taxas de quase-duplicata e de triviais, mediana de `sim_tok` e `sim_car`, faixas, fração da classe "unidade" (alvo ≤ 40%), tipos e marcas distintos, US$ por par útil e λ.
- **Paradas:**
  - teto por braço (§7);
  - se, depois da amostra, o `c` medido passar de 1,5× o central da §2.1, para e recalcula a alocação;
  - 3 falhas seguidas param o laço.

## 6. Implementação em passos pequenos (TDD; `uv`, `ruff`, `mypy`, `make check` verde a cada passo)

Regras que valem para todos os passos:
- nada chama o gerador;
- `configs/piloto_sintetico_pxp.yaml` não muda;
- `scripts/harness_avaliacao.py`, `04_baselines.py` e `03_construcao_dataset.py` não mudam;
- os testes do piloto continuam verdes.

| Passo | O que fazer | Arquivos | Testes (RED antes do GREEN) |
|---|---|---|---|
| P1 | Novo módulo com os filtros novos e a consolidação: `tem_artefato`, `cortes_posteriores`, `deduplicar_entre_fontes` (par sem orientação, cosseno ≥ 0,9, prioridade configurável), `contra_treino_real` (texto gerado normalizado), `consolidar_piloto(base_piloto, cfg)`, que reproduz os números da §1.2 (682 → 662 → 645 → 543) | `scripts/lote_sintetico_pxp.py` (novo), `tests/test_unitario_lote_sintetico_pxp.py` | artefato (`\|`, "Categoria:", "categoria" em minúsculas; não pega "categórico"); limiares exatos (0,10 e 0,90); duplicata identica, quase e com lados trocados; prioridade entre fontes; texto igual a produto real sai; par só com âncora comum não sai |
| P2 | Parametrizar o nome do braço em `montar_lotes_generate`/`montar_rotacoes_extend`/`avaliar` (padrão = comportamento atual) e aceitar `exemplos_por_documento` 1, `documentos_por_lote` 20, mistura de direções e listas de diretivas por braço | `scripts/piloto_sintetico_pxp.py` (só parâmetros opcionais), testes do piloto + novos | os testes do piloto seguem verdes (comportamento padrão igual, mesmos bytes do `preparar` com a config do piloto); com a config do lote: 1 exemplo por documento, 20 documentos por lote, 80/20 de direções, nenhuma diretiva removida aparece, âncoras disjuntas das do piloto |
| P3 | Config do lote e pré-registro: `configs/lote_final_sintetico_pxp.yaml`, subcomandos `preparar-lote`, `avaliar-lote`, `consolidar`; sementes e hold-out lidos do piloto (sha conferido) | `configs/lote_final_sintetico_pxp.yaml` (novo), `scripts/lote_sintetico_pxp.py` | config inválida aborta; sha das sementes divergente aborta; saída dentro do repositório recusada; não sobrescreve; integração em `tmp_path` com executor FALSO (a `executar_rotacoes` real com `gerar_fn` local) |
| P4 | Executor: `--base` (pasta do lote) e nomes de braço vindos do manifesto (`b2p`, `b1p`); `rodar_braco.sh <braço> [base] [--so-amostra]` com `setopt null_glob` (`--so-amostra` roda só a amostra e sai) | `~/tcc-generator-teste/executor_piloto.py`, `rodar_braco.sh` (fora do repositório) | etapa `verificar` sem rede para B2′ e B1′; `zsh -n` no script |
| P5 | Conjunto final: `gravar_treino_sintetico` com o contrato de colunas do treino (`id_par, id_a, descricao_a, und_val_a, und_med_a, id_b, descricao_b, und_val_b, und_med_b, tipo_par, origem, rotulo`), `origem = sintetico_gerador`, `rotulo = match`, ids `sint_ger_<sha12>` (o lado real do B2′ mantém o id ALTA), ordem A/B sorteada com seed, `und_*` do lado gerado copiado da âncora (B2′) ou extraído do texto (B1′), manifesto com sha e linhagem em CSV à parte (fonte, unidade, item); asserts finais: vazamento residual 0, tamanho preservado, teto de 3.000, teto de 15% abaixo de 0,20 | `scripts/lote_sintetico_pxp.py`, testes | contrato de colunas exato; ids estáveis pela seed; vazamento injetado aborta; volume acima do teto aborta; nenhuma credencial em arquivo |
| P6 | 2ª conferência: planilha estratificada (§5) e página de anotação (reaproveitar o HTML do Artifact da 1ª conferência, coleção `anotacoes2`); `apurar` e decisão Q3 | `scripts/lote_sintetico_pxp.py`, testes | composição 6/6/6/9/9 + 4; pelo menos 8 itens abaixo de 0,20; nenhuma pista da fonte; regra de exclusão de fonte com 2 ou mais `n` |
| P7 | `exportar` do 05 com fonte extra (padrão desligado: o `dataset_id` atual não muda): bloco `fonte_sintetica: {caminho, incluir, teto}` em `configs/finetuning_pxp.yaml`; `ler_treino_sintetico` (colunas, origem e rótulo, prefixo `sint_ger_`, `id_par` disjunto, teto, fração de `match` ≤ 0,55) concatenado antes de `verificar_vazamento`; nova `verificar_sintetico_sem_quase_duplicata` (cosseno ≥ 0,9 contra validação, teste e TAIL); `sha256_treino_sintetico` em `_INSUMOS_DO_DATASET["sft"]` | `scripts/05_finetuning.py`, `configs/finetuning_pxp.yaml`, `tests/test_integracao_05_finetuning.py` | sem sintético, id idêntico ao de hoje; com sintético, origem contada e id novo; texto de validação ou quase-duplicata do teste causa `VazamentoError`; linha `nao_match`, id sem prefixo e teto estourado causam erro; conferir se `verificar_congelamento` cobre `finetuning_pxp.yaml` (o harness continua congelado) |

## 7. Runbook de execução (o autor roda no próprio terminal; Claude nunca usa a chave)

**R0. Pré-condições:**
- aval da emenda (§3) e do pré-registro (§5);
- P1 a P5 implementados com `make check` verde;
- preço real conferido no portal (define λ);
- crédito confirmado por escrito, para o S2.

**R1. Preparar (sem rede).** Gravar a nota de pré-registro com o sha da config e do `limites.json` antes de R2.
```bash
cd ~/TCC
uv run python scripts/lote_sintetico_pxp.py consolidar     --base ~/tcc-generator-teste/lote_final
uv run python scripts/lote_sintetico_pxp.py preparar-lote  --base ~/tcc-generator-teste/lote_final
cd ~/tcc-generator-teste && for b in b2p b1p; do ./dharma-ai-dev/.venv/bin/python -I executor_piloto.py --base lote_final --braco $b --etapa verificar; done
```

**R2. Amostra de calibração** (~US$ 0,15): 1 lote de B2′ e 1 rotação de B1′.
```bash
~/tcc-generator-teste/rodar_braco.sh b2p lote_final --so-amostra   # 1 lote de B2′ e sai
~/tcc-generator-teste/rodar_braco.sh b1p lote_final --so-amostra   # 1 rotação de B1′ e sai
cd ~/TCC && uv run python scripts/lote_sintetico_pxp.py avaliar-lote --base ~/tcc-generator-teste/lote_final --braco b2p   # e b1p
```
Medir `u`, `y` e `c`. Se `c` > 1,5× o central (B2′ 0,0042; B1′ 0,0117), parar e recalcular a alocação.

**R3. Completo**, com tetos por braço:
- S1: B2′ US$ 2,3, B1′ US$ 1,0;
- S2: B2′ US$ 4,1, B1′ US$ 1,75;
- os tetos já incluem a reserva; somados ao gasto anterior, ficam abaixo do saldo.
```bash
~/tcc-generator-teste/rodar_braco.sh b2p lote_final      # laço: 1 lote por processo, para em 10 (fim) ou 11 (teto)
~/tcc-generator-teste/rodar_braco.sh b1p lote_final
```
Se a conexão falhar:
- o laço repete até 3 vezes seguidas (~US$ 0,03 por plano falho, já no orçamento);
- três falhas seguidas param o laço: esperar alguns minutos e rodar o mesmo comando, que retoma;
- persistindo, colar só as últimas linhas `PARADA`/`[b2p_…]` do `stdout.log`, sem URL nem chave.

**R4. Avaliar, consolidar e conferir:**
```bash
cd ~/TCC
uv run python scripts/lote_sintetico_pxp.py avaliar-lote --base ~/tcc-generator-teste/lote_final --braco b2p
uv run python scripts/lote_sintetico_pxp.py avaliar-lote --base ~/tcc-generator-teste/lote_final --braco b1p
uv run python scripts/lote_sintetico_pxp.py consolidar --base ~/tcc-generator-teste/lote_final --final
uv run python scripts/lote_sintetico_pxp.py planilha2 --base ~/tcc-generator-teste/lote_final
```
Depois: publicar a página da 2ª conferência, o autor anota, rodar `apurar2` e aplicar Q3.

**R5. Gravar o treino sintético:** `gravar-treino` cria `dados/processados/treino_sintetico_pxp.parquet` (ignorado pelo git) e deixa uma cópia e o manifesto fora do repositório.

**R6. Exportar para a plataforma:** duas exportações, `incluir: false` e `incluir: true`, que dão dois `dataset_id`.

**Critério de parada global:** gasto acumulado da chave igual ao saldo do cenário, **ou** total único maior ou igual a 3.000, **ou** Q1 ou Q3 reprovam.

## 8. Integração ao treino e ablação

- **Arquivo e contrato:** `dados/processados/treino_sintetico_pxp.parquet`, com o mesmo contrato de colunas do treino, `origem = sintetico_gerador`, `rotulo = match` e `tipo_par = produto_produto`. O 03 **não** muda; o 05 lê o arquivo por configuração (P7).
- **Partição:**
  - B2′ e o braço 2 do piloto usam âncoras de `produtos_treino_pxp` (partição `treino` em `componentes_pxp`);
  - os pares do `extend` não têm produto ALTA (ids `sint_` dos dois lados, que o `verificar_vazamento` do 05 já aceita) e são declarados `treino`;
  - o filtro de vazamento roda contra validação, teste, amostra cega e TAIL na geração, na gravação e no `exportar`.
- **Fração de `match` do treino:** 0,474 com 550 sintéticos, 0,486 com 1.500 e 0,505 com 3.000.
- **Ablação (spec 004 RF3):**
  - dois SFT do adaptador p×p com os mesmos hiperparâmetros, seeds, template e validação, que diferem só em `incluir` da fonte sintética;
  - avaliação no teste de 290 pares com o harness congelado: F1 e AUC-PR principais, McNemar entre os dois adaptadores e análise de erro por estrato de distância;
  - registro no ClearML e no registro de execução (ADR-0020);
  - se faltar GPU para dois SFT, a ablação é o primeiro fator a encolher, e o texto declara que o efeito do sintético não foi medido.

## 9. Riscos e perguntas que dependem do autor

| # | Risco ou pergunta | Efeito | O que fazer |
|---|---|---|---|
| 1 | **Preço real** (λ) | Muda todos os volumes (§2.2) | Conferir no portal o custo dos ~US$ 6,2 já registrados; informar entrada, cache e saída por 1M |
| 2 | **Crédito de +US$ 3** | Decide entre S1 e S2 | Confirmação escrita da Dharma registrada em `docs/pendencias_autor.md` |
| 3 | **Emenda ao ADR-0022 e ao item 3 do ADR-0015** | Sem ela nada roda | Aprovar ou ajustar o texto da §3. O ADR-0015 segue Proposto (E6): aceitar junto? |
| 4 | Cortes posteriores favorecem o desenho | Validade | Declarados como posteriores; a ablação mede o efeito real |
| 5 | Estilo do gerador (unidade em 81–87% dos pares do `extend`, contra 8% no real) | O adaptador aprende pista falsa | Frase removida, diretiva de baixo peso, fração de "unidade" monitorada |
| 6 | Erro de SKU não detectado (IC até 9,6%) | Ruído de rótulo | 2ª conferência (§5); exclusão por fonte |
| 7 | 6 positivos da B2 com conflito de variante estão no treino | Ruído de rótulo independente do sintético | Autor revê os 6 antes do SFT |
| 8 | Falhas de conexão | Custo e tempo | Uma rotação por processo, laço com 3 tentativas, checkpoint isolado |
| 9 | GPU sem previsão | Treino e ablação | Gerar já; a ablação é a primeira a encolher |
