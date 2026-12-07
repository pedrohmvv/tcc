# Plano: benchmark GPT na ALTA, modelo para o domínio da TAIL e hiperparâmetros

> Escrito em 2026-12-04 para o autor. **Só plano:** nada foi treinado, inferido, chamado em API paga nem commitado. As análises abaixo leem arquivos que já existem (`resultados/`, `dados/`, `invoice-data-normalizer/`). Prazos: versão final em 07/12, defesa até 18/12.
> Marcação: **[V]** verificado nos arquivos nesta sessão; **[E]** estimativa minha; **[?]** precisa ser conferido por você ou pela chave.

## 0. Resumo: o que eu corrijo e o que confirmo nas suas premissas

1. **Hiperparâmetros: você tem razão em parte.** Cada treino é do zero, então o teste não "vaza" para os pesos. O risco real é só **qual número vai para o texto**: escolher o melhor entre K configurações olhando o teste infla o resultado. Se o `pxp` continuar sendo o resultado principal e a busca for só sensibilidade, o problema some.
2. **A validação sozinha não consegue ser o critério.** **[V]** Ela tem 24 positivos dentro da blocagem (mais 1 fora), o IC da PR-AUC é [0,49; 0,91] e 1.025 dos 1.129 pares empatam no mesmo score. Ela já foi usada duas vezes (escolha do checkpoint por `eval_loss` e congelamento do limiar). Uma terceira rodada de seleção sobre 24 positivos é ruído.
3. **Falta uma régua antes de qualquer busca: a variação entre sementes.** Só existe uma execução (seed 42). Sem uma segunda semente do mesmo `pxp`, uma diferença entre configurações não se distingue de sorte.
4. **TAIL: a premissa "não foi treinado nesse domínio" está só parcialmente certa.** **[V]** 23.758 das 39.932 linhas do `treino_pxp.parquet` (60%) têm origem `tail_*` (variantes sintéticas e negativos minerados). O modelo viu o *estilo* da TAIL, mas não pares rotulados por humanos sob a definição do benchmark. Além disso, **[V]** o único contraste significativo é Gemini melhor que o LoRA (McNemar p = 0,0003); contra GPT (p = 0,86), DeepSeek (p = 0,17) e TF-IDF (p = 0,73) não há diferença detectável com 30 positivos.
5. **Treinar um modelo para a TAIL não tem dado novo para usar.** Todo o material da TAIL fora do benchmark já está no treino. Um adaptador de domínio exigiria anotação humana nova de treino **e** de teste, mais ADR de terceiro adaptador. **Recomendo (B):** deixar como trabalho futuro, com este plano documentado.
6. **GPT na ALTA é barato e vale a pena, com uma condição.** **[V]** O modelo da TAIL é `gpt-5.4-mini`. O custo depende quase só dos *tokens de raciocínio ocultos*, que só um piloto de 30 pares mede. **[?]** A chave que você recebeu pode não expor esse modelo (a nota D8 fala em três deployments Azure com outros nomes).
7. **Ordem sugerida: 3 → 1 → 2.** O ponto 3 é o mais barato e entrega uma comparação que a banca vai perguntar. O ponto 1 só entra depois do T19. O ponto 2 fica documentado.

---

## 1. Ponto 3: benchmark de LLM (GPT) nos dados da ALTA

### 1.1 Qual modelo
- **[V]** `invoice-data-normalizer/main_supersaurus/benchmark.ipynb` (linha 1137): "os 3 modelos reportados no artigo (Gemini, GPT-5.4-mini, DeepSeek)". O arquivo de predições é `pairs_normalized_openai_gpt5.4mini{,_run2,_run3}.csv`.
- **[V]** Os outros dois: Gemini = `gemini-3.1-flash-lite-preview` (padrão de `classifier_api.ipynb`). DeepSeek: aparecem `deepseek-chat` e `deepseek-v4-flash` nos arquivos, mas **não verifiquei qual gerou cada CSV**.
- **[V]** `gpt-4o-mini` aparece só no PoC antigo (`poc_apatosaurus`). `gpt-oss-120b` (Cerebras) foi testado mas **não** está entre os três do artigo.
- **Candidato natural: `gpt-5.4-mini`.** Mesma família e mesma versão da comparação da TAIL.
- **O que conferir na chave [?]:** (a) se `gpt-5.4-mini` está entre os modelos ou deployments acessíveis (listar não custa; a nota D8 registra três deployments Azure, Luna, Terra e Sol, sem esse nome); (b) saldo real: o orçamento do ADR-0013 é US$ 10, e a nota do lote sintético registra US$ 3,03 já gastos a preço inferido; (c) limites de requisições e de tokens; (d) se `reasoning_effort` (ou equivalente) é controlável; (e) se o uso da chave como *benchmark* está dentro do que a Dharma autorizou (a autorização registrada era "gerar exemplos e validar o fluxo do Generator", CD-38). Se o modelo exato não existir, o mais próximo é a variante "mini" mais recente da mesma família.
- Não afirmo preço nem disponibilidade. Os preços abaixo são **hipotéticos**, só para dimensionar.

### 1.2 Protocolo comparável
- **Classificar o par direto**, com o mesmo texto de `configs/template_prompt_pxp.yaml` que o Qwen zero-shot recebeu (pergunta A/B, "mesmo SKU: marca, variante e tamanho"). Motivos: é o mesmo regime de SKU; é a comparação mais justa com o Qwen zero-shot; e replicar a normalização da TAIL (extração de tipo, marca, modelo, voltagem, capacidade) não serve para supermercado: o esquema foi desenhado para Mercado Livre.
- **Declarar no texto** que o protocolo difere do da TAIL (a TAIL normaliza cada título e depois aplica uma regra). Os números de GPT na ALTA e na TAIL **não são comparáveis entre si**.
- **3 execuções**, como a TAIL, com temperatura 0 (ou o mínimo permitido). Reportar a média e a faixa entre execuções; para o McNemar, usar o voto majoritário das 3 e relatar também cada execução.
- **Sem limiar:** a resposta é A/B, então não há limiar a escolher. Isso tira a necessidade de validação para ajustar o GPT. Em compensação, **não há PR-AUC** para o GPT, só F1, precisão e recall em um ponto.
- **Escolha de modelo e prompt só na validação, nunca no teste.** Minha proposta é não escolher: **fixar o prompt do Qwen** antes de rodar (pré-registro com o sha256 do template). A validação (25 positivos) é fraca demais para escolher entre prompts. Só entra se o piloto mostrar falha de formato.
- **GPT é baseline, nunca rótulo** (ADR-0013 item 7). Enviar só o texto das duas descrições, nunca o rótulo. Os dados da ALTA são públicos (ADR-0021).
- Recomendo uma **emenda curta à spec 002 / ADR-0013** registrando "baseline LLM remoto, só inferência, sem rótulo", porque a spec 002 só menciona o LLaMA zero-shot.

### 1.3 Plano de inferência e custo

`custo = pares × execuções × (tokens_in × preço_in + tokens_out × preço_out)`

**Tokens de entrada [E]:** o template tem 218 caracteres e as descrições têm em média 38 caracteres cada **[V]**. Isso dá cerca de 100 a 120 tokens por chamada. Uso 120.

| Camada | O que | Chamadas | Tokens de entrada |
|---|---|---|---|
| Piloto | 30 pares da validação, 1 execução, para medir tokens reais e falhas de formato | 30 | ~4 mil |
| **A** | Teste ALTA, 290 pares × 3 | 870 | ~104 mil |
| B (opcional) | Validação ALTA, 1.129 pares × 2 prompts × 1 execução | 2.258 | ~271 mil |
| **C** | Benchmark TAIL, 1.200 pares × 3 (só faz sentido se você quiser o GPT sob o mesmo protocolo na TAIL) | 3.600 | ~432 mil |

**A saída é o que muda tudo.** Com resposta de 1 a 3 tokens a saída é desprezível. Se o modelo gasta tokens de raciocínio ocultos (cobrados como saída), a saída passa a dominar. Custo em US$ com **preços hipotéticos** (L = 0,25 de entrada e 2 de saída por 1M; H = 1,00 e 8):

| Camada | Preço | Sem raciocínio | 200 tokens ocultos/chamada | 1.000 tokens ocultos/chamada |
|---|---|---|---|---|
| A | L | 0,03 | 0,37 | 1,77 |
| A | H | 0,13 | 1,50 | 7,06 |
| C | L | 0,13 | 1,55 | 7,30 |
| C | H | 0,52 | 6,20 | 29,20 |

Leitura: **A cabe nos US$ 10 em quase todos os cenários**; **C só cabe se o raciocínio for desligado ou baixo**. Então o piloto vem primeiro e o `reasoning_effort` mínimo vira condição do pré-registro. A camada B eu cortaria.
- **O que cabe no orçamento já registrado (US$ 10):** piloto + A. O saldo real **[?]** é o que decide; descontando os US$ 3,03 ele pode estar perto de US$ 7.
- **O que exigiria verba nova:** C com raciocínio ligado, ou qualquer repetição extra.
- **Ordem:** piloto → conferir tokens, formato e custo projetado → decidir A (e C) → pré-registrar → rodar. Ninguém roda nada antes do seu "ok" e do piloto.

### 1.4 Rascunho da mensagem ao contato da Dharma-AI

> Contato da Dharma-AI, queria fazer no TCC um baseline de LLM nos dados da ALTA: o mesmo `gpt-5.4-mini` que a TAIL usou no benchmark, classificando os 290 pares do teste (3 execuções, ~900 chamadas curtas, só inferência; nenhum dado vira rótulo). Antes disso, um piloto de 30 pares para medir o custo real. Pelas contas, o teste da ALTA deve ficar bem abaixo de US$ [X] (fecho o número depois do piloto). Preciso saber: (1) se a chave acessa o `gpt-5.4-mini` ou qual o modelo equivalente; (2) o saldo restante; (3) os limites de requisição; (4) se tudo bem usar a chave para esse benchmark, que é um uso diferente do combinado (gerar exemplos). Se também quiser o GPT no benchmark da TAIL (3.600 chamadas), peço verba à parte.

---

## 2. Ponto 2: modelo treinado para o domínio da TAIL

### 2.1 A premissa está certa?
Separe dois objetivos:
- **(a) Transferência fora do domínio: já medida, e é válida como achado exploratório** (ADR-0013 item 6). A conclusão correta é mais fraca que "o modelo foi mal":
  - **[V]** F1 do LoRA no benchmark: 0,318 (IC [0,13; 0,48]); PR-AUC 0,434 [0,26; 0,64], contra 0,527 do TF-IDF e 0,572 do Jaccard, com ICs que se sobrepõem.
  - **[V]** Recall de 0,23 no limiar 0,89, que veio da validação da ALTA. **Hipótese a testar [?]:** boa parte da queda é calibração do limiar, não ordenação. A diferença entre F1 baixo e PR-AUC parecida com os baselines aponta nessa direção. Medir isso com um limiar escolhido no benchmark seria só diagnóstico (nunca resultado), e fere o espírito do item 6 do ADR-0013. Só faço com seu aval.
  - **[V]** Entre os 30 positivos há 26 grupos independentes; 11 são pares que só diferem por sufixo `#xxxx` (a tabela `sem_pares_de_sufixo` os remove e sobram 19).
  - Texto defensável: "com 30 positivos, o Cross-Encoder treinado na ALTA não se distingue de GPT, DeepSeek e TF-IDF na TAIL e fica abaixo do Gemini; o limiar da ALTA não transfere".
- **(b) Modelo especializado no domínio da TAIL: é uma pergunta nova.** Ela responde "dá para adaptar a outro domínio com rótulo humano?", e não "o método funciona na ALTA?" (ADR-0014 fixa a ALTA como foco). O TCC não precisa dela para fechar a sua hipótese.

### 2.2 Dá para repartir os 30 positivos?
**Não.** Dividir 30 positivos (26 grupos) em treino, validação e teste dá ~10 por parte. **[V]** Mesmo com os 30 inteiros, a meia-largura de Wilson para um recall de 0,8 já é ±14 p.p. (±15 p.p. no recall observado de 0,23). Além disso, os 2.267 títulos do benchmark são **proibidos** no treino e na validação (ADR-0013 item 5).

**De onde viriam dados de treino da TAIL que não são o benchmark? Do que já está no treino:**

| Material da TAIL | Tamanho | Situação |
|---|---|---|
| `old_attack_dataset.csv` | 43.047 linhas (9.610 originais) | **[V]** já alimenta `tail_variante`. Variantes geradas por regra ou LLM: servem de treino, **nunca** de teste ou validação (ADR-0013 item 7) |
| `attack.csv` | 601 linhas, `tipo_variacao` | variantes geradas por LLM, mesma restrição |
| `itens_nf_normalizados.csv` | 190 linhas | **[V]** é o `tail_nf` (160 pares) |
| `octaprice_mercadolivre_{1,2}.json` | avaliações com `product_url`; 5.658 e 12.427 URLs únicas **[V]**, só 1 URL em comum | títulos só pelo *slug* da URL. A nota `relatorio_impacto_tail.md` recomendava não usar (origem e termos não verificados). Só serviria como reserva de negativos |

Ou seja, **não sobra dado novo de treino sem anotação humana nova**. Pares reais da TAIL com rótulo humano não existem além dos 1.200 do benchmark. O dump de 20 milhões e o pool de 30 mil títulos citados na TAIL **não estão no disco** **[V]**.

### 2.3 Dimensionamento do teste (e quanto anotar)
**Premissas:**
- **Prevalência de ~2,5%:** **[V]** na ALTA ela deu ~2,7% (11.466 positivos em ~427 mil pares, estimador ponderado). Na TAIL ela depende de qual população de pares você define; os 30/1200 são a composição do benchmark, não a prevalência da população. Isso é decisão sua (pergunta D3 abaixo).
- **Efeito de desenho:** na ALTA, a meia-largura observada do recall (±6,7 p.p. com 142 positivos) foi ~1,4× a de um Wilson simples, o que dá **deff ≈ 2,0** **[E, calculado de `avaliacao_pxp_ponderado.csv`]**. Uso deff entre 1,3 (amostra quase aleatória) e 2 (estratificada ponderada).
- **IC:** **Wilson** para proporções simples (recall, precisão em amostra não ponderada); **bootstrap por cluster** (cluster = grupo de título original ou componente conexa) para F1, PR-AUC e para qualquer estimador ponderado.

**Positivos necessários (recall esperado 0,8; Wilson, deff = 1):**

| Meia-largura | Positivos (deff 1) | Positivos (deff 1,3) | Positivos (deff 2) |
|---|---|---|---|
| ±10 p.p. | 60 | 78 | 120 |
| ±5 p.p. | 245 | 319 | 490 |
| ±3 p.p. | 682 | 887 | 1.364 |

(Se o recall verdadeiro for 0,5, o pior caso, os números sobem para 93, 381 e 1.064 com deff = 1.)

**F1 [E, simulação multinomial, recall 0,8, precisão 0,7, amostra aleatória simples]:** exige praticamente o mesmo número de positivos (~42, ~172 e ~475 para ±10, ±5 e ±3). Os **pares totais** dependem da fração de positivos entre os pares anotados:

| Meia-largura (F1) | 2,5% (aleatório) | 13% (como os candidatos `match` do benchmark: 30 de 224) | 40% (faixas de score alto, como o teste da ALTA) |
|---|---|---|---|
| ±10 p.p. | ~1.730 | ~330 | ~105 |
| ±5 p.p. | ~6.740 | ~1.330 | ~440 |
| ±3 p.p. | ~18.100 | ~3.670 | ~1.190 |

Multiplique por até 2 se o desenho for estratificado e ponderado. A precisão ponderada ainda exige **negativos suficientes nas faixas baixas**: com pesos como os da ALTA (342 por par na faixa [0; 0,5)), um único falso positivo ali vale centenas de pares da população.

**Esforço de anotação do teste [E]:** com 6 a 15 s por par, ±10 p.p. (≈330 a 600 pares) leva 1 a 2,5 h; ±5 p.p. (≈1.300 a 2.450) leva 4 a 10 h; ±3 p.p. é inviável.

### 2.4 Dois objetivos estatísticos distintos
- **IC das métricas do seu modelo:** pede ~60 a 120 positivos para ±10 p.p. e ~250 a 490 para ±5.
- **McNemar pareado contra GPT, Gemini e DeepSeek, nos mesmos pares:** o que importa são os **discordantes**, não os positivos. **[E, McNemar exato, poder 0,80, α = 0,05, discordância de 30% dos positivos]:**

| Diferença de recall | Discordantes necessários (α = 0,05) | Positivos (α = 0,05) | Positivos com Holm para 3 comparações |
|---|---|---|---|
| 0,15 | 30 | 100 | 134 |
| 0,12 | 49 | 164 | 224 |
| 0,09 | 90 | 300 | 390 |
| 0,06 | 199 | 664 | 874 |

Com os 30 positivos de hoje, só diferenças acima de ~0,15 são detectáveis (foi o caso do Gemini).
- **Qual pede mais:** para efeitos pequenos, o **McNemar** pede mais (665 a 874 positivos para Δ = 0,06); para efeitos grandes, pede menos que o IC a ±5.
- **Qual é o primário:** o **IC do seu modelo** é o primário (responde "quão bom é"). O McNemar é secundário e exploratório; só fixe uma diferença mínima de interesse (por exemplo 0,10) se quiser dimensionar por ele.
- O McNemar compara a acurácia por par; o ΔF1 com bootstrap pareado é outra estatística. Na tabela atual os dois divergem (TF-IDF palavra: ΔF1 com IC abaixo de zero, McNemar p = 0,73). Declare qual vale.

### 2.5 Restrições do projeto e custo
- **Anotação é o gargalo e é só sua** (ADR-0013 item 7: nenhum LLM rotula teste ou validação). Para um **adaptador de domínio completo**:
  - teste a ±10 p.p.: ~330 a 600 pares (1 a 2,5 h); a ±5: ~1.300 a 2.450 (4 a 10 h);
  - validação com poder mínimo para escolher limiar (≥ 60 positivos, ~460 pares a 13%): 1 a 2 h;
  - treino com rótulo humano: ordem de 1.500 a 2.000 pares, como a B2 da ALTA (3,5 a 6 s/par → 2 a 3,5 h).
  - **Total ±10 p.p.: ~4 a 8 h de anotação; ±5 p.p.: ~8 a 16 h**, antes de treinar, congelar, inferir e escrever.
- **Terceiro adaptador exige ADR novo** (ADR-0013 item 4 fixa dois, e só admite dispensar um por ADR). Ainda precisa de novo YAML, novo congelamento e nova passada do script 06.
- **O foco do TCC é a ALTA** (ADR-0014), e os produtos × dicionário ainda não têm teste anotado (A4).

### 2.6 Recomendação: (B)
- **(A) antes da defesa: não.** O custo de anotação (4 a 16 h) vem junto de ADR, treino, congelamento e texto, e ainda tem o T19 por fazer. Ocupa a janela de 07/12 sem ajudar a hipótese central.
- **(C) versão reduzida: também não compensa.** Sem adaptador novo, o único ganho possível seria estreitar o IC do teste externo, mas não há fonte de pares reais da TAIL para anotar além do benchmark.
- **(B) trabalho futuro com este plano documentado.** Ações baratas no texto: relatar o resultado da TAIL como em 2.1(a), declarar que 60% do treino tem origem `tail_*` sintética, incluir a tabela de dimensionamento acima como "o que seria preciso" e registrar que o adaptador de domínio exigiria ADR novo.

---

## 3. Ponto 1: hiperparâmetros

### 3.1 Onde está (e onde não está) o problema
- **Não há vazamento pelos pesos:** cada treino parte do modelo-base e não vê o teste.
- **O problema é a seleção.** Se você treinar K configurações e escolher a de melhor resultado no teste, o número do teste fica otimista (a "maldição do vencedor"). Com 290 pares e 142 positivos, o IC do F1 tem ±14 p.p.; escolher o melhor de 3 por ruído pode render +2 a +3 p.p. que não existem.
- **Se o critério for a validação, o problema muda de lugar:** a validação precisa separar configurações. **[V]** Ela não separa:
  - 24 positivos dentro da blocagem (mais 1 fora);
  - PR-AUC 0,70 com IC [0,49; 0,91] (meia-largura de 21 p.p.); limiar com IC [0,53; 1,00];
  - 31 scores distintos e um empate de 1.025 pares (91%): a leitura por amostragem (K = 64) satura;
  - já foi usada para escolher o checkpoint (`eval_loss`, passo 1.400) e para congelar o limiar.
  - O `eval_loss` de 0,0037 também não ajuda **[?]**: não confirmei qual conjunto o `Loss/val` usa, mas ele é uma loss, não a métrica do TCC, e é quase zero.
- **Pareamento ajuda um pouco** (as mesmas 1.129 pares nas duas configurações), mas com 24 positivos um positivo muda o recall em 4 p.p.
- **Falta uma régua:** só há a semente 42. Uma segunda semente do `pxp` mede o ruído entre execuções, que é o piso para qualquer diferença entre configurações.

### 3.2 Protocolo mínimo
1. **O `pxp` (semente 42) permanece o resultado principal, sem exceção.** Nenhuma configuração nova o substitui.
2. **Lista fechada antes de rodar**, em um YAML novo e com sha: `configs/hp/hp_pxp.yaml` (proposta; hoje: lr = 2e-4, 2 épocas, r = 16, alpha = 32, batch 32). Candidatas, em ordem de prioridade:
   - **S1:** `pxp` com semente 43 (nada mais muda). É o piso de ruído.
   - **H1:** 1 época (o melhor checkpoint foi o 1.400 de 2.568 e o `eval_loss` teve pico no começo da 2ª época).
   - **H2:** lr = 1e-4.
   - Rank do LoRA fica de fora (retorno baixo com ~40 mil pares).
3. **Adaptador, YAML e nome de método próprios** para cada uma (`pxp-s43`, `pxp-hp1`, `pxp-hp2`), sem tocar `configs/finetuning_pxp.yaml` nem `scripts/05_finetuning.py` (congelados). Cada uma precisa de seu limiar congelado e de uma passada do 06.
4. **Todas reportadas**, em uma tabela de sensibilidade, mesmo que nenhuma supere o `pxp`.
5. **Regra de decisão pré-registrada:** a conclusão é "estável" se o recall, a precisão e o F1 do teste de cada configuração ficarem dentro do IC do `pxp`. Não há seleção; nenhuma configuração é promovida.
6. **Custo:** ~20 min de treino por configuração **[V]** mais 3 inferências (validação, teste, TAIL). Em um dia, a corrida do T5 ao T18 já mostrou que a fila e o download (agora resolvido) são o risco.

### 3.3 Cabe antes de 07/12?
- **O gargalo é a sua atenção, não a GPU.** O T19 (texto de resultados) é o que o orientador vai ler.
- **Proposta:** só **S1 e H1**, lançados em paralelo depois de o esqueleto do T19 estar escrito, e só entram na versão de 07/12 se chegarem até 06/12 ao fim do dia. Senão ficam como "análise de sensibilidade em andamento" e entram na versão final de 18/12. H2 só se sobrar tempo.
- **Aprovação sua é necessária** para qualquer envio (a regra desta sessão é não submeter job).

---

## 4. Ordem proposta e justificativa

1. **Ponto 3 (piloto e depois A).** É o mais barato e é onde a banca vai perguntar ("e um LLM comercial na sua base?"). Destrava a comparação mesmo que o Ponto 2 fique para depois.
2. **T19** (texto de resultados) com o Ponto 2(a) já redigido na forma correta (seção 2.1).
3. **Ponto 1** (S1 + H1) em paralelo ao texto, se você aprovar.
4. **Ponto 2(b)**: apenas documentado, como trabalho futuro.

## 5. Decisões que dependem de você

1. **Ponto 3:** pede o orçamento ao contato da Dharma-AI com a mensagem da seção 1.4? Quer o GPT também no benchmark da TAIL (camada C) ou só na ALTA (camada A)?
2. **Ponto 3:** aceita **fixar o prompt do Qwen** e cortar a camada B, em vez de escolher prompts na validação?
3. **Ponto 2, população:** qual população de pares define a "prevalência" que você quer estimar para a TAIL (todos os pares possíveis, pares após blocagem, ou só a composição do benchmark)? Sem isso o número de pares da tabela 2.3 não é fechável.
4. **Ponto 2, meia-largura e poder:** qual meia-largura de IC você aceitaria (±10, ±5 ou ±3 p.p.) e qual poder para o McNemar? A tabela mostra o custo de cada uma; a recomendação (B) vale para as três.
5. **Ponto 2:** concorda com (B) (trabalho futuro) em vez de (A) ou (C)? Posso também preparar o texto de limitação sobre o resultado da TAIL.
6. **Ponto 2, diagnóstico:** autoriza medir, como diagnóstico declarado (nunca resultado), o F1 do LoRA na TAIL com limiar oracle para testar a hipótese de calibração?
7. **Ponto 1:** aprova o protocolo (S1 + H1 e, se sobrar tempo, H2) e a regra de que o `pxp` seja sempre o principal? Lança antes ou depois do esqueleto do T19?
8. **Pendência de documentação:** registrar em ADR ou nota a autorização do contato da Dharma-AI para a GPU rápida e barata, e decidir se o baseline GPT da ALTA pede emenda à spec 002 / ADR-0013.
