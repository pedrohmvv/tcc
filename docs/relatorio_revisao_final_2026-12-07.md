# Relatório da revisão final do TCC (leitura como banca e orientador), 2026-12-07

Escopo: `latex/tcc_artigo/main.tex` (563 linhas), `referencias.bib`, as tabelas e figuras incluídas e o PDF compilado (52 páginas, compilado nesta sessão com `make latex DOC=tcc_artigo`, saída 0). HEAD `53a7261`, ramo `feat/blocagem-produto-x-produto`. **Nada foi editado**: nem `main.tex`, nem `.bib`, nem tabelas, scripts ou configs. As correções marcadas como "testada" foram aplicadas só numa cópia descartável no scratchpad, para confirmar que compilam.

Base: modelo do orientador (`modelo-academico/latex/tcc_artigo/main.tex`, lido inteiro, com as dicas), `resultados/`, `dados/processados/`, `configs/`, registros em `docs/` e as fichas `docs/fichas_referencias_2026-12-07.md` e `docs/fichas_referencias_m9_2026-12-07.md`. Não reporto de novo o que o pedido lista como conhecido e aceito, nem o que a F6 marcou como aplicado (B1, B2, I2 a I13, M3, M8, M9, D6). Dois itens da F6 que não constam como aplicados e continuam no texto voltam como M7 e M8.

Verificações mecânicas:

- `make auditar-tcc`: **0 ERRO**, 6 AVISO, 7 INFO. Dos avisos, 5 são conhecidos e aceitos (`s.d.` do Luna; `pages` de Vaswani, Hu, Wei e Paszke). O sexto (`float-sem-fonte` em `tab_exemplos_erros_pxp.tex`) é falso positivo: a fonte aparece no PDF, p. 52.
- `make check`: **verde** (2.479 testes passaram, 1 ignorado).
- `main.log`: nenhum `Overfull` nem `Underfull`; nenhuma referência indefinida. Há um aviso inofensivo do hyperref (`\uppercase` em `\partapendices`).
- Resumo com 203 palavras e Abstract com 200 (faixa de 150 a 250), cinco palavras-chave separadas por ponto.

---

## 1. Resumo e veredito

| Prioridade | Achados |
|---|---|
| **Bloqueante** | 3 (B1 a B3) |
| **Importante** | 8 (I1 a I8) |
| **Menor** | 16 (M1 a M16) |
| **Total** | **27** |

**Veredito: pronto após os bloqueantes.** Os três bloqueantes são correções locais de poucas linhas, e não mudam nenhum número:

- **B1:** duas frases sobre a TAIL que a Tabela 24 contradiz.
- **B2:** um "praticamente igual" que contradiz a fórmula do veredito sobre o Luna.
- **B3:** os Apêndices numerados 1, 2 e 3 em vez de A, B e C. A correção foi testada.

Os números do Resumo, do Abstract, da Introdução, da Discussão e das Considerações batem com as tabelas e os CSV. A exceção é a leitura errada de B1, onde os números estão certos e a frase que os interpreta está errada.

Dos importantes:

- **I1** exige uma confirmação do autor antes de editar.
- **I3** e **I4** respondem às recomendações 1 e 4 do parecer de agosto, que o texto ainda atende só em parte.

Os demais importantes melhoram a leitura da banca, mas não impedem o envio.

Veredito por dimensão:

| Dimensão | Veredito |
|---|---|
| Referências | Sólidas: 33 citadas, todas com ficha ou auditoria anterior, nenhuma órfã. Falta só a grafia de Spärck Jones (I6) e a caixa das entidades autoras (M10). |
| Estrutura | Segue o esqueleto do modelo. As divergências são justificadas, exceto a falta da figura do pipeline (I4) e o lugar da coleta dos dados (I8). |
| Profundidade | Acima do modelo em quase tudo. Excesso de detalhe em três pontos, que podem ir para apêndice (tabela 2). Faltam as equações do estimador ponderado (I7). |
| Linguagem | Impessoal e no registro do modelo. Há resíduos pontuais (M6) e jargão interno nas tabelas geradas (M1). |
| Formatação | Correta no abntex2. O defeito visível é a numeração dos apêndices (B3). Detalhes de figura e tabela vêm dos scripts (M1 a M4). |
| Banca | O texto responde a 11 das 13 perguntas duras. As frágeis são o modelo-base contra modelos de 10B a 30B (I3) e o Bi-Encoder, este respondido só pela interação entre as descrições (seção 3.3). |

---

## 2. Divergências em relação ao modelo do orientador

Legenda: **J** = justificada; **C** = a corrigir; **A** = decisão do autor.

| Eixo | Modelo do orientador | `main.tex` | Situação |
|---|---|---|---|
| Estrutura | Capa por `\titulo` (brasão, UFPB/CCSA, programa, título), `\autor` com e-mail do aluno e do orientador, "Prof. Dr." | Mesma capa, com "Curso de Ciência de Dados para Negócios", sem e-mails, "Prof. Hilton..." sem "Dr." | **J** quanto à forma; **A** quanto aos e-mails e ao título acadêmico do orientador (M16) |
| Estrutura | Pré-textuais: só Resumo e Abstract, sem sumário nem listas | Igual | Sem divergência |
| Estrutura | Introdução com subseção Objetivos, 2 a 3 páginas, funil de seis perguntas | Introdução com Objetivos, cerca de 1,5 página; responde às seis perguntas (contexto, relevância, lacuna, objetivo, específicos, organização) | **J** |
| Estrutura | Fundamentação: técnicas, Métricas de Avaliação, Trabalhos Correlatos, organizada por eixo | 2.1 EM e Cross-Encoders; 2.2 SLM e LoRA; 2.3 Métricas; 2.4 Trabalhos Correlatos; por eixo, com síntese crítica | Sem divergência |
| Estrutura | Metodologia: Coleta de Dados, Pré-processamento, Treinamento e Validação, com figura do pipeline e link do repositório | Sete subseções (3.1 a 3.7). Não há subseção de coleta (extrato, deduplicação e limpeza estão em 4.1). Não há figura do pipeline. O link do repositório está em comentário até a publicação (aceito) | **J** para as sete subseções; **A** para a coleta (I8); **C/A** para a figura (I4) |
| Estrutura | Resultados e Discussão: Análise Exploratória e Discussão dos Resultados | 13 subseções: Análise Exploratória (4.1), oito de resultado, Inferência local, Discussão (4.12) e Ameaças (4.13) | **J**: cada uma responde a um objetivo específico (rastreabilidade na tabela abaixo) |
| Estrutura | Considerações Finais: objetivos retomados, contribuições, limitações, trabalhos futuros, sem referência nova | Cumpre os quatro, sem referência nova; não abre com "Em suma" | Sem divergência. Pequena omissão em M13 |
| Estrutura | Sem apêndices | Apêndices A, B e C, impressos como 1, 2 e 3 | **J** quanto à existência; **C** quanto à numeração (B3) |
| Formatação | Mesmo preâmbulo (`abntex2[article]`, `geometry` 3/3/2/2, `caption` small/bf, `abntex2cite` alf, abstract sem recuo) | Idêntico, mais `tikz` (carregado e não usado) | **J**; `tikz` serve à figura do I4 ou sai |
| Formatação | Fonte de figura: `\small\textit{Fonte: Elaborado pelo autor (\the\year).}` | `\fonte{Elaborado pelo autor ...}` do abntex2 (rótulo "Fonte:" em negrito, sem o ano) | **J** (forma do abntex2, consistente em todo o texto); **A** se o ano deve aparecer |
| Formatação | Legenda acima, fonte abaixo; tabelas `booktabs` curtas | Igual. Seis tabelas longas no corpo (Tabelas 13, 14, 17, 18, 25 e 26, de página inteira) | **A** (mover para apêndice, ver "Profundidade") |
| Formatação | Equações numeradas para os conceitos centrais | Nenhuma equação | **A** (I7) |
| Formatação | Metadados do PDF | Título e autor vazios, como no modelo | **C** (M9, testada) |
| Linguagem | Impessoal, pretérito na Metodologia, sem primeira pessoa | Cumpre. A primeira pessoa aparece só no Apêndice C, transcrita (aceito) | Sem divergência |
| Linguagem | Estrangeirismos em itálico (*Machine Learning*, *churn*, *features*) | Itálico irregular (*match* e *zero-shot* às vezes; *baselines*, *pipeline*, *score*, *pool* nunca) | **A** (M15) |
| Profundidade | Metodologia "protocolo de laboratório": dados, pré-processamento, divisão, algoritmos e hiperparâmetros, métricas, reprodutibilidade | Cobre tudo e mais: anotação, κ, desvio, sementes, SHA-256 | **J** |
| Profundidade | Resultados no padrão Observação, Interpretação e Implicação | Cumpre na maior parte, inclusive com resultados nulos | **J** |
| Profundidade | (Excesso, a avaliar) | 3.6 (critérios binomiais da equivalência L0×L1), 4.11 "Limites da medição" (a rodada do M8 interrompida), 4.10 (repetições HTTP 429), o parêntese do filtro dos sintéticos em 3.1 e o parágrafo do corpus do IDF em 4.13 | **A**: cabem num apêndice técnico sem perda; a banca não cobraria esse nível no corpo |

**Rastreabilidade dos objetivos específicos** (nenhuma linha vazia):

| Objetivo | Método | Resultado | Conclusão |
|---|---|---|---|
| (i) dados e teste anotado | 3.1 | Tabelas 1 e 2 | Considerações, 1º parágrafo |
| (ii) baselines lexicais e modelo-base | 3.4 | Tabelas 12 e 16 | Considerações, 2º parágrafo |
| (iii) recall da blocagem | 3.3 | Tabela 3 | Considerações, 1º parágrafo |
| (iv) ajuste do Qwen | 3.2 | 4.2 e Tabela 8 | Considerações, 1º parágrafo |
| (v) métricas e PR-AUC | 3.4 | Tabelas 10, 12 e 24 | Considerações, 1º parágrafo |
| (vi) pipeline progressivo | 3.5 | Tabelas 21 e 22 | Contribuições |
| (vii) erros | 4.8 | Tabelas 23 e 30 | Considerações, 1º parágrafo |
| (viii) ablação | 3.4 | Tabela 20 | Considerações |

A inferência local (3.6, 4.11) não tem objetivo específico próprio; aparece na Introdução e nas contribuições. **A**: acrescentar um item (ix) aos objetivos ou deixar como está.

---

## 3. Achados

### Passe 1: o PDF como imagem

O PDF foi lido página a página em PNG (80 dpi, Ghostscript; o `pdftoppm` não está instalado).

| Página | Observação | Achado |
|---|---|---|
| 1 | Capa conforme o modelo; data "dezembro de 2026" fixa (o M7 da F6 está resolvido); título com termos em inglês sem itálico | M16 |
| 2 | Resumo e Abstract cabem na página (o M1 da F6 está resolvido) | |
| 3 e 4 | Introdução e Objetivos sem defeito visual | |
| 5 a 7 | Citações bem formadas, exceto "(JONES, 1972)" na p. 12 e "(Qwen Team, 2026)" na p. 5 | I6, M10 |
| 8 | Título "Construção do conjunto de dados e ground truth" em caixa de frase e com termo em inglês, contra o Title Case das subseções da seção 2 | M5 |
| 9 | Tabela 2: "Cohen's Kappa", "por tipo de par", linha "produto produto" sem o ×, "nao\_match" no rodapé | M1 |
| 11, 12, 32 e 49 | "(Apêndice 1)", "(Apêndice 2)", "Apêndice 3"; os títulos dos apêndices saem "1 Template do prompt" etc. | **B3** |
| 17 | Figura 1 com título interno que repete a legenda e ponto decimal nos eixos (0.035) | M2 |
| 18 | Tabela 6 em fonte minúscula, difícil de ler impressa; espaço em branco grande entre as Tabelas 5 e 6 | M3 |
| 19 | Figura 2: rótulos dos eixos com identificadores internos (`ajuba_api`, `atacadao_api`...), título interno, rótulo "jaccard" | M2 |
| 20 | Tabela 8 com UUID da tarefa, "DONE", nomes de campo crus (`data_seed`, `lora__lora_alpha`, `per_device_eval_batch_size`) e "trainer\_state.json do run" no rodapé | I5 |
| 21 | Figura 3 com legenda "Loss/train", "Loss/val"; Tabela 9 com "(regra P2)" na legenda | M1, M2 |
| 22 | Tabela 11 com "(P2)" no rodapé | M1 |
| 23 a 29 | Tabelas 12 a 18 legíveis, sem corte; quatro páginas seguidas de tabelas por estrato | Divergência de profundidade (tabela 2) |
| 31 a 33 | Tabela 20 com "sem tail" e "vs. completo"; Tabelas 21 e 22 e Figura 6 com "gate" | M1 |
| 35 a 37 | Tabelas 24 a 26 legíveis; Tabela 25 com "versão completo" | M1 |
| 38 | Tabela 27 com "Treino SFT", "gpt-6-luna" em minúscula, texto de origem longo quebrado em quatro linhas | M1 |
| 39 | Tabela 28 sem a linha L1m, citada no texto | M4 |
| 45 a 47 | Referências em ordem; "JONES, K. S." fora do lugar alfabético esperado; "Qwen Team." e "OpenAI." em caixa normal, contra as demais entradas em versal | I6, M10 |
| 48 | Página só com "Apêndices" (efeito de `\partapendices`) | M14 |
| 49 e 50 | Caminhos impressos entre `<...>` (`\path` redefinido pelo abntex2cite) | M11 |
| 51 e 52 | Tabela 30 (`longtable`) quebra bem; a fonte aparece no fim | |

Nenhuma tabela sai da margem, nenhuma figura está ilegível, nenhum caractere está quebrado, a numeração das seções do corpo está correta e não há página quase vazia no corpo.

### Bloqueantes

**B1. A TAIL: duas afirmações que a Tabela 24 contradiz.**

- **Local:** `main.tex:398` (p. 34) e `main.tex:438` (p. 41).
- **Trecho em 398:** "O Cross-Encoder teve F1 de 0,318 (...), abaixo do Qwen zero-shot (0,408) e dos baselines lexicais (0,296 a 0,543). Com a PR-AUC, que não depende de limiar, o resultado é o mesmo (0,434 contra 0,527 do TF-IDF e 0,572 do Jaccard)".
- **Trecho em 438:** "No conjunto externo da TAIL, o adaptador teve F1 de 0,318, abaixo do Qwen zero-shot e dos baselines lexicais".
- **Fonte conferida:** `tab_tail_metricas.tex` (Tabela 24) e `resultados/metricas/avaliacao_tail_metricas.csv`.
  - F1: o BM25 tem **0,296**, abaixo do Cross-Encoder (0,318).
  - PR-AUC: o Cross-Encoder (0,434) fica **acima** do Qwen zero-shot (0,406) e do Levenshtein (0,429). "O resultado é o mesmo" é falso para esses dois.
- **Correção sugerida (sem mudar número):**
  - Em 398: "abaixo do Qwen zero-shot (0,408) e de três dos quatro baselines lexicais (0,371 a 0,543; o BM25 teve 0,296)".
  - Para a PR-AUC: "Com a PR-AUC, que não depende de limiar, o Cross-Encoder (0,434) também fica abaixo do TF-IDF (0,527) e do Jaccard (0,572), de modo que o problema não é só o limiar".
  - Em 438: "abaixo do Qwen zero-shot e da maioria dos baselines lexicais".

**B2. "Praticamente igual" contradiz a fórmula do veredito.**

- **Local:** `main.tex:338` (p. 22).
- **Trecho:** "O GPT-6 Luna obteve 0,845 (0,679 a 0,955), praticamente igual ao Cross-Encoder."
- **Fonte conferida:** a fórmula combinada ("sem diferença detectável [...]; não equivale a afirmar equivalência") está no Resumo, na Introdução, na Discussão e nas Considerações. "Praticamente igual" é afirmação de equivalência, justamente o que a fórmula nega. A banca usaria essa frase contra as outras.
- **Correção sugerida:** "O GPT-6 Luna obteve 0,845 (0,679 a 0,955); a comparação pareada com o Cross-Encoder está na Seção 4.5."

**B3. Apêndices numerados 1, 2 e 3, e não A, B e C.**

- **Local:** `main.tex:486-490` (`apendicesenv` com `\section`), com as remissões em `232`, `238`, `385` e `557`. PDF p. 11, 12, 32 e 49.
- **Fonte conferida:** a NBR 14724 identifica os apêndices por letras. O próprio autor se refere a "Apêndice C" no pedido desta revisão. Em `[article]` o `apendicesenv` do abntex2 troca só o contador de capítulo, por isso as seções saem 1, 2 e 3.
- **Correção sugerida (testada numa cópia; compila, e o PDF mostra "A Template do prompt", "B Hiperparâmetros...", "C Os 18 erros...", com "Apêndice A" nas remissões):** logo após `\partapendices`, acrescentar:

  ```latex
  \setcounter{section}{0}
  \renewcommand{\thesection}{\Alph{section}}
  ```

### Importantes

**I1. O conjunto externo da TAIL é o benchmark do próprio artigo, e o texto diz o contrário em três lugares.**

- **Local:** `main.tex:184` ("o conjunto externo da TAIL usado aqui [...] é tratado à parte do artigo"), `main.tex:260` ("aqui só se usa o conjunto de pares") e `main.tex:436` (os 0,44 a 0,78 da TAIL "em dados, rótulos e protocolos diferentes dos deste trabalho").
- **Fonte conferida:**
  - Ficha 15 (`docs/fichas_referencias_2026-12-07.md:325`): o artigo avalia 1.200 pares de um catálogo de e-commerce, com F1 de matching de 0,44 a 0,78, e só o melhor modelo supera o TF-IDF, por 18,7 pontos.
  - Tabela 24: o conjunto externo tem 1.200 pares. As "predições salvas da TAIL" dão Gemini 0,784 e DeepSeek 0,444. O Gemini menos o TF-IDF palavra (TAIL) dá 0,784 − 0,597 = 0,187.
  - Skill `avaliacao-baselines`: exige reproduzir os TP/FP/FN publicados antes de qualquer número novo.
  - Tudo indica que a Seção 4.9 usa os mesmos pares e as mesmas predições do artigo, recalculados pelo harness. Por isso "só o conjunto de pares" e "tratado à parte do artigo" não procedem. Na Discussão, a frase vale para o teste da ALTA, mas não para o conjunto da TAIL, que foi comparado diretamente na Seção 4.9.
- **Correção sugerida (depois de o autor confirmar a identidade do conjunto):**
  - Em 184 e 260, dizer que o conjunto externo é o benchmark de 1.200 pares do artigo e que as predições do Gemini, do GPT, do DeepSeek e dos dois TF-IDF são as salvas pelos autores, recalculadas com o harness deste trabalho.
  - Em 436, dizer que os números da TAIL não se comparam com os do teste da ALTA, e que, no próprio conjunto da TAIL, a comparação direta está na Seção 4.9.
- **Pergunta ao autor (D1).**

**I2. A Metodologia promete uma sensibilidade ao limiar sem pesos que o teste não reporta.**

- **Local:** `main.tex:256` ("A sensibilidade pré-registrada refaz o cálculo sem os pares adjudicados, sem o estrato de score abaixo de 0,50 e com o limiar escolhido sem pesos").
- **Fonte conferida:** a Tabela 15 (p. 26) só tem as variantes de adjudicação e de estrato. O limiar sem pesos aparece só na validação (Tabela 9, coluna "Limiar s/ pesos": 0,531 para o Cross-Encoder). Nenhum CSV de `resultados/metricas/` traz o teste com esse limiar (`grep sem_pesos` acha só `limiares_pxp.csv`, que é da validação). A Seção 4.4 (`338`) fala em "quatro versões", sem o limiar.
- **Correção sugerida:** reescrever 256 para dizer o que foi feito: "...sem os pares adjudicados e sem o estrato de score abaixo de 0,50; a dependência do limiar em relação aos pesos foi medida na validação (Tabela 9)". A alternativa é calcular a variante no script 06, o que exige aval e muda uma tabela gerada. **Pergunta ao autor (D2).**

**I3. A recomendação 1 do parecer (modelos de 10B a 30B, quantizados ou MoE) segue sem resposta explícita.**

- **Local:** `main.tex:236`.
- **Fonte conferida:**
  - `docs/parecer/2026-08-15-parecer-avaliador.pdf`, resumido na skill `revisao-tcc`, `banca-e-parecer.md` §2, item 1, de "maior peso".
  - O texto justifica o Qwen pelo porte, pelo custo, pela licença e pela orientação do operador, e admite que a escolha não foi validada contra o LLaMA. Não diz por que não um modelo de 10B a 30B que também rodaria localmente.
  - A tabela de critérios de seleção (`tab_criterios_selecao_slm.tex`, citada na base cronológica) saiu do texto.
- **Correção sugerida:** uma frase, sem número novo. Por exemplo: "Modelos de 10 a 30 bilhões de parâmetros, quantizados ou de mistura de especialistas, também rodariam localmente, mas exigiriam mais memória e um treino mais caro na plataforma; a escolha privilegiou o menor modelo que a plataforma já exercitava, e o efeito do porte não foi medido". O conteúdo precisa ser confirmado pelo autor (é a razão dele). **Pergunta D3.**

**I4. Não há figura do pipeline (recomendação 4 do parecer e figura do modelo).**

- **Local:** a Metodologia (`main.tex:195`) não tem figura. O `tikz` está carregado (`main.tex:28-29`) e não é usado.
- **Fonte conferida:** o modelo tem a "Figura: Pipeline metodológico" logo no início da Metodologia. O parecer pede o "diagrama do pipeline". O texto descreve sete etapas encadeadas: partição, anotação, origens do treino, blocagem, treino, avaliação e inferência local.
- **Correção sugerida:** um diagrama em TikZ, sem números, com as etapas: base ALTA, partição por componentes, anotação do pool e do teste, treino (cinco origens), blocagem TF-IDF top-20, Cross-Encoder LoRA, limiar na validação, teste ponderado e, por fim, inferência local. Não leva números, portanto não fere o AGENTS.md §4. Se o autor não quiser a figura, retirar o `tikz` do preâmbulo. **Pergunta D4.**

**I5. A Tabela 8 (`tab_execucao_treino_pxp`) está crua e repete o Apêndice B.**

- **Local:** `main.tex:322` (p. 20).
- **Fonte conferida:** a tabela traz "Task na plataforma c55cf9cb-...", "Status DONE", "v0.5.9+unknown", `data_seed`, `learning_rate`, `lora__lora_alpha`, `per_device_eval_batch_size` e "trainer\_state.json do run". Os mesmos valores estão, já em português, na Tabela 29 (Apêndice B). O UUID é um identificador interno da plataforma, sem valor para o leitor.
- **Correção sugerida:** retirar o `\input{tabelas/tab_execucao_treino_pxp}` do corpo e remeter ao Apêndice B, que já é citado em 3.2. Ou, com aval, ajustar o script 06 para gerar a tabela em português e sem o UUID. **Pergunta D5.**

**I6. Spärck Jones sai como "JONES, K. S." e "(JONES, 1972)".**

- **Local:** `referencias.bib:340`; texto em `main.tex:245` (p. 12); lista p. 46.
- **Fonte conferida:** ficha M9 §3: a autora é Karen Spärck Jones, sobrenome composto. O BibTeX toma "Jones" como sobrenome.
- **Correção sugerida (testada numa cópia; o PDF mostra "(SPÄRCK JONES, 1972)" no texto e "SPÄRCK JONES, K." na lista, em ordem alfabética sob S):**

  ```bibtex
  author  = {{SP{\"A}RCK JONES}, Karen},
  ```

  É a mesma entrada, verificada: muda só a forma do nome, sem dado novo.

**I7. A avaliação ponderada, núcleo do trabalho, não tem equação.**

- **Local:** `main.tex:174` (2.3) e `main.tex:256` (3.4).
- **Fonte conferida:** o modelo usa equações numeradas "para conceitos verdadeiramente centrais". Aqui, o central e o menos comum é a estimativa pós-estratificada (peso $N_h/n_h$), que explica por que a precisão ponderada (0,788) é tão menor que a bruta (0,937). A banca vai perguntar como se calcula.
- **Correção sugerida:** duas equações em 2.3, sem número de resultado:
  - o estimador ponderado de TP, FP e FN por estrato, $\widehat{TP}=\sum_h (N_h/n_h)\,TP_h$;
  - o F1 a partir deles.

  **Pergunta D6.**

**I8. A coleta e a limpeza dos dados estão nos Resultados, e não na Metodologia.**

- **Local:** `main.tex:293` (4.1: extrato de 10/09/2026, 30.259 registros, 1.129 duplicatas, 29.130 registros) e `main.tex:195` (a Metodologia só remete à 4.1).
- **Fonte conferida:** o modelo põe "Coleta de Dados" e "Pré-processamento" na Metodologia e a "Análise Exploratória" nos Resultados.
- **Correção sugerida:** levar o primeiro parágrafo de 4.1 e a frase de normalização de 3.3 (sem acentos, caixa alta, decimais) para uma subseção 3.1 "Coleta e pré-processamento dos dados", deixando em 4.1 só a caracterização. Os números não mudam. **Pergunta D7.**

### Menores

**M1. Jargão interno nas tabelas geradas.**

- **Ocorrências:**
  - "(regra P2)" na legenda da Tabela 9 e "(P2)" no rodapé da Tabela 11;
  - "gate" nas Tabelas 21 e 22 e na Figura 6 (o texto diz "filtro");
  - "sem tail" e "vs. completo" na Tabela 20 (o texto diz "principal");
  - "versão completo" na Tabela 25;
  - "Treino SFT" e "gpt-6-luna" na Tabela 27;
  - na Tabela 2: "Cohen's Kappa", "por tipo de par" (resíduo do desenho com dois tipos de par), "produto produto" sem o × e "nao\_match".
- **Fonte:** `scripts/06_avaliacao_exportacao.py` e `scripts/comparar_inferencia_local_pxp.py`.
- **Correção:** nos scripts, com aval, e regenerar. Nenhum número muda.

**M2. Detalhes das figuras.**

- Figuras 1 e 2 com título interno que repete a legenda.
- Ponto decimal nos eixos das Figuras 1 a 6.
- Figura 2 com os identificadores de fonte (`ajuba_api` etc.) no lugar do nome da rede.
- Figura 3 com a legenda "Loss/train" e "Loss/val".
- **Correção:** nos scripts 02 e 06, com aval.

**M3. A Tabela 6 (`main.tex:307`, p. 18) está em fonte minúscula, difícil de ler impressa.** Opções: reduzir o número de exemplos ou deixar a tabela em página própria, com fonte `\footnotesize`. A correção é no script 02.

**M4. A Tabela 28 omite o L1m**, que o texto cita em `main.tex:421` ("As variantes L1m e M16 trocaram 0 decisões"). Opções: incluir a linha no `comparar_inferencia_local_pxp.py` ou ajustar a frase para "O M16 trocou 0 decisões (o L1m também, segundo o registro)".

**M5. A caixa dos títulos de seção é inconsistente.**

- A seção 2 está em Title Case ("Modelos de Linguagem Pequenos e Ajuste Fino com LoRA"), como no modelo.
- As seções 3 e 4 misturam os dois estilos: "Construção do conjunto de dados e ground truth", "Formulação e modelo", "Execução do treino", "Ameaças à validade", contra "Análise Exploratória" e "Discussão dos Resultados".
- **Correção:** adotar o Title Case do modelo em todas, trocar "ground truth" por "padrão-ouro" (`main.tex:197`) e "Benchmark externo da TAIL" por "Conjunto externo da TAIL" (`main.tex:393`), coerente com o resto do texto.

**M6. Pontos de linguagem.**

| Linha | Trecho | Sugestão |
|---|---|---|
| 128 | "os trabalhos mais próximos que se encontrou" | "que se encontraram" ou "os trabalhos mais próximos encontrados" |
| 270 | "a fumaça de verificação usou só a validação" (decalque de *smoke test*) | "a verificação preliminar usou só a validação" |
| 419 | "o ponto do passo 200 [...] divergiu em 56 de 122 pares" | O registro (`docs/registro_sessao_inferencia_local_2026-12-06.md:35`) diz "56 de 122 pares com p < 0,001 contra o L0": "teve p-valor binomial inferior a 0,001 em 56 de 122 pares" |
| 425 | "O MLX foi cerca de 17% mais rápido" | Pelo `recursos_teste.csv`, são 17% menos tempo por par (0,229 contra 0,190 s), o que equivale a cerca de 20% mais pares por segundo: "levou cerca de 17% menos tempo por par" |
| 451 | "Isso é fato." | Retirar (enfático e informal) |
| 469 | "com $p<0{,}001$ em todas as comparações", seguido do Luna, que tem p = 1,000 | "em todas essas cinco comparações" |

**M7 (F6 M4, ainda aberto). Três resultados anunciados como dois.** Em `main.tex:438`, "Dois resultados não confirmaram o que se esperava" é seguido de três itens: a ablação, a TAIL e o pipeline. Trocar por "Três resultados".

**M8 (F6 M5, ainda aberto). A ressalva da lacuna aparece duas vezes**, na Introdução (`128`) e em 2.4 (`186`), com a mesma data e a mesma ressalva. Na Introdução, basta remeter: "A Seção 2.4 discute os trabalhos mais próximos encontrados e os limites dessa busca".

**M9. Metadados do PDF vazios** (título e autor; o modelo também os deixa vazios). Correção testada numa cópia, antes de `\begin{document}`:

```latex
\hypersetup{pdftitle={Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned}, pdfauthor={Pedro Henrique Medeiros Vieira}}
```

**M10. Entidades autoras fora da versal.** "(Qwen Team, 2026)" e "Qwen Team." (p. 5, 11 e 47), e "OpenAI." na lista (p. 46), quando as demais entradas saem em versal. A NBR 6023 põe a entidade autora em maiúsculas. Correção no `.bib`: `author = {{QWEN TEAM}}` e `author = {{OPENAI}}`. O `s.d.` do Luna continua aceito e não muda.

**M11. Os caminhos saem entre `<...>` nos Apêndices A e B** (`main.tex:493`, `510`, p. 49): o abntex2cite redefine `\path` como URL. Trocar `\path{...}` por `\texttt{...}`, com `\_` nos sublinhados.

**M12. Siglas sem expansão no primeiro uso.**

| Sigla | Primeiro uso |
|---|---|
| TF-IDF | `main.tex:138` |
| IC | no corpo, `338` (definida só no Resumo) |
| CNPq | `99` e `122` |
| API e GPU | `162` |
| MLX | `270` |

Expandir no primeiro uso do corpo, ou decidir que as siglas correntes da área dispensam expansão.

**M13. As limitações das Considerações (`main.tex:473`) omitem dois pontos que as Ameaças tratam.** São eles: o gerador dos sintéticos ser o próprio Luna, e o diagnóstico de vazamento lexical (8 de 290 pares com cosseno ≥ 0,9). Basta uma oração para cada.

**M14. A página 48 tem só a palavra "Apêndices"** (`\partapendices`, `main.tex:488`). Em formato de artigo, a página de divisória é dispensável. Manter ou retirar é decisão do autor.

**M15. Itálico irregular nos estrangeirismos.** Em 287 está "*Qwen zero-shot*", em 328 "Qwen zero-shot". Já *baselines*, *pipeline*, *score* e *pool* nunca estão em itálico. Escolher uma regra (por exemplo, itálico só para termos sem uso corrente em português) e aplicá-la.

**M16. Capa** (`main.tex:77-85`).

- O modelo traz os e-mails do aluno e do orientador e "Prof. Dr.". O texto não traz e-mail e põe "Prof." sem "Dr.".
- O título mistura português e inglês, sem itálico ("Small Language Models Fine-Tuned").

As três coisas são decisão do autor. O título acadêmico do orientador não foi verificado.

### Passe 2: conferência de números e afirmações

**Todos os números do Resumo, Abstract, Introdução, Discussão e Considerações** foram cotejados com tabela gerada ou com CSV. Todos batem; a única falha é de leitura, e não de número (B1).

| Número | Fonte |
|---|---|
| 41.071; 20.097 e 20.974 | `manifesto_exportacao_pxp.json`, `execucao_pxp_treino_c55cf9cb….json` |
| 290; 142 | `teste_pxp_resumo.csv` |
| 0,846 [0,678; 0,957]; 0,788; 0,913; 133/142 = 0,937 | `avaliacao_pxp_ponderado.csv` |
| 0,427 a 0,478; 0,477 | idem |
| Luna 0,845 [0,679; 0,955] | idem |
| Δ 0,002 [−0,041; 0,045]; 7 e 8 | `tab_mcnemar_pxp.tex` |
| 0,368 a 0,419; p < 0,001 | idem |
| Luna × Qwen 0,368 | `avaliacao_pxp_mcnemar_luna_zero_shot.csv` |
| 28 pares abaixo de 0,70 | `teste_pxp_resumo.csv` |
| 0,875; 0,960 e 0,951; 59 pares; 5 a 13 erros | Tabela 13 |
| Ablação 0,896 [0,824; 0,946]; Δ 0,050 [−0,070; 0,204]; 18 pares | `avaliacao_pxp_ablacao.csv` |
| TAIL 0,318; 30 positivos | `avaliacao_tail_metricas.csv` |
| Pipeline 0,90 / 0,8% / 13,9% / −0,523 | `tab_pipeline_progressivo_pxp.tex` |
| 18 erros: 5 de variante, 3 de atributo ausente, 7 T9; 2 de 9 no reteste | Tabelas 23 e 30 (contagem refeita linha a linha) |
| L1 0,847; M8 0,841 com 2 trocas; M4 0,826 com 5 trocas e −0,0502; memória 3,98, 2,30 e 1,36 GB | `tab_inferencia_local_pxp.tex`, `recursos_teste.csv` |
| 93,8% (76/81) | `recall_blocagem_pxp.csv` |
| 39 minutos (0,65 h); 24 positivos | `kappa_reteste_pxp.csv`, `limiares_pxp.csv` |
| TAIL 0,44 a 0,78; STEPMatch 98,6 e 94,3 | fichas 15 e 16 |

**Amostra de números da Metodologia e dos Resultados.** Pedia-se uma amostra aleatória de 15; foram conferidos 20, todos certos.

| # | Número (linha) | Fonte | Situação |
|---|---|---|---|
| 1 | 28.921 produtos; 12.656 (43,8%), 9.953, 6.312 (204) | `particao_pxp.csv` | ok |
| 2 | 23 de 81 (28,4%); 25 match na validação (204) | `vazamento_residual_pxp.csv` | ok |
| 3 | 11.002 pares, 81 match, 37 incerto (206) | `recall_blocagem_pxp.csv` (81, 37); base cronológica [V] (11.002) | ok |
| 4 | κ 0,812 e 0,896; 150 pares (214) | `kappa_reteste_pxp.csv` (0,8125; 0,8955) | ok |
| 5 | 8.200; 1.333, 2.116, 573 e 1.978; 1.974 (220-222) | `manifesto_exportacao_pxp.json` | ok |
| 6 | 11.719, 160 e 11.879; 57,8% (223) | idem; 23.758/41.071 = 0,578 | ok |
| 7 | 0 em 72, limite de 5,1% (Wilson) (224) | recalculado: 0,0507 | ok |
| 8 | Perda mínima 0,0037 no passo 1.400 de 2.568; pico ×6 no 1.600; 0,0052; 0,0041 (320) | `curvas_pxp_c55cf9cb….csv` (0,00369; 0,02238; 0,00519; 0,00412) | ok |
| 9 | 20,5 min (318) | registro: 04:35:43 a 04:56:11 | ok |
| 10 | Ablação 17.313 (8.218 e 9.095); ~12 min; passo 400 (0,0043); pico ×2,5 no 600; 90,2% (364, 368) | manifesto e registro da ablação (11 min 43 s); curvas (0,00428; 0,01064) | ok |
| 11 | 31 valores de score; 130 em 1,0; 108 em 0,0 (455) | `produto_produto_teste_cross_encoder_lora.parquet` | ok |
| 12 | 66 repetições; uma esgotou as seis tentativas (406) | `chamadas_teste.jsonl` (870 com 200, 66 com tentativa > 1, um 429 na 6ª) | ok |
| 13 | 75.534 e 3.480 tokens; US$ 0,009 (408) | idem; recalculado 0,0093 | ok |
| 14 | Razão 0,94 e 0,80; 2 contra 0,45; 1 contra 1,39; massa 0,9985 (419) | `equivalencia_{validacao,teste}_L1.json` | ok |
| 15 | 74% da massa de FP num único par (453) | recalculado: 2.088,65/2.807,46 = 0,744 | ok |
| 16 | 80% e 90% da população abaixo de 0,50 e de 0,70 (377, 453) | `validacao_pxp_por_estrato.csv` (0,799; 0,896) | ok |
| 17 | 7 positivos em 1.000 (377) | idem | ok |
| 18 | 8 de 290 (2,8%); 85 (29,3%); 0,857 contra 0,939; 4 de 2.251 (449) | `diagnostico_vazamento_teste_pxp*.csv` | ok |
| 19 | 2,1% de sobreposição; 8 redes, 7 localizações; 1.625 registros; 10.286, 9.881 e 8.963 (295) | `estatisticas_descritivas.csv`, `distribuicoes_categoricas.csv` | ok |
| 20 | 10.031 tipos; 37% e 60%; 376 grupos; 5,9% e 7,8% (303, 309) | `vocabulario.csv`, `inversoes_ordem.csv`, `unidade_estruturada.csv` | ok |

**Apêndices A e B.**

- O Apêndice A é cópia literal do campo `prompt` de `configs/template_prompt_pxp.yaml`; o SHA-256 `0c242385…` confere com o arquivo e com o registro de execução.
- A Tabela 29 confere campo a campo com `configs/finetuning_pxp.yaml` e com o payload censurado do registro: revisão, `h100-x1`, LOW, `prompt_completion` estrito, r 16, alpha 32, dropout 0,05, os 10 módulos, lr 2e-4, 2 épocas, lote 32, acumulação 1, weight decay 0, 256 tokens, eval e save a cada 200, 3 checkpoints, k 64, semente 20261125, ids 32 e 33, `max_model_len` 1.024, lote 64, fração 0,9.

**Resíduos.** Nenhum. Os greps acharam:

- `ADR-`, `\[a `, `VERIFICAR`, `Proposta`, `Será`, `será`, `inédit`, `pioneir`, `não existe`, `cod_padrao`: 0 ocorrências no texto e nas tabelas.
- `dicion`: 7 ocorrências, todas em "tradicionais" ou "Tradicional".
- `TODO`: só no comentário "METODOLOGIA".

Nenhuma menção a produto × dicionário. Não aparecem e-mail, token, caminho pessoal, host nem nome de colega. O único identificador interno visível é o UUID da Tabela 8 (I5).

### Passe 3: simulação de banca

| Pergunta | O texto responde? Onde | O que falta |
|---|---|---|
| Teste de 290 pares e IC largo | Sim: 4.4, 4.12 (1º parágrafo) e 4.13 "Poder e variação" (28 pares abaixo de 0,70 são 90% da população; um FP responde por 74% da massa de FP) | Nada. Resposta curta: o intervalo é largo pelo desenho ponderado, e o ganho sobre os lexicais vale mesmo no limite inferior (0,678 > 0,626) |
| Empate com o Luna | Sim: 4.5, 4.12, Considerações, com a fórmula | Corrigir B2. Ponto frágil: protocolos diferentes (maioria de 3 com limiar 0,5, contra 64 amostras com limiar da validação), já declarado |
| Sete pares T9 | Sim, só como limitação: 4.8, 4.13, Considerações; rótulo mantido, métrica não recalculada | O confronto com os erros do Luna está adiado (aceito). Resposta: a releitura é posterior ao resultado e não entra em métrica |
| O gerador dos sintéticos é o próprio Luna | Sim: 3.1 e 4.13 "Dados sintéticos e referência externa" (fato; hipótese não testada; ablação não feita) | Levar às Considerações (M13). Resposta: são 2,8% dos pares; validação e teste não passaram por gerador |
| Vazamento (23 de 81; 8 de 290 com cosseno ≥ 0,9) | Sim: 3.1 e 4.13 "Partição e vazamento", com o diagnóstico do teste | Nada; o parágrafo é denso e pode ir para apêndice (tabela 2). Ponto frágil: o IDF da blocagem inclui o teste (declarado em 3.3) |
| Reteste a 39 minutos e um só anotador | Sim: 3.1 (desvio), 4.13 e Considerações | Nada. Resposta: o κ é um limite superior, e o segundo anotador é o 1º trabalho futuro |
| TAIL exploratória (30 positivos, outro domínio) | Sim: 3.4, 4.9 e 4.12 | Corrigir B1 e I1. Ponto frágil: a banca nota que as predições são as do artigo |
| Custo só a preço de lista | Sim: 4.10 (preço de lista da API da OpenAI, Azure pode diferir, GPU não convertida, nenhuma vantagem de custo afirmada) | Nada |
| A lacuna frente ao STEPMatch | Sim: 2.4, com as quatro diferenças que a ficha sustenta e a ressalva da busca | Ponto frágil: a ficha registra trabalhos do SBBD 2025 e 2026 com LLMs para EM em português (IFPB/UFCG), deixados de fora por decisão do autor. Se a banca os citar, a resposta é a ressalva "pode não esgotar a literatura" |
| Escolha do Qwen3.5-2B | Em parte: 3.2 (porte, custo, licença, operador; "a escolha não foi validada") | **I3**: por que não 10B a 30B. Os "201 idiomas" vêm só do ADR-0025, sem ficha (seção 4) |
| M8 aceitável, M4 não | Sim: 3.6 (critérios pré-registrados) e 4.11 | Ponto frágil: −0,0502 contra −0,05 parece margem de arredondamento. Resposta: o M4 também falha nas trocas (5 contra 3), e a regra era fixa |
| Por que não Bi-Encoder | Em parte: 2.1 ("não deixa as duas descrições interagirem"; fora do escopo) e trabalhos futuros | Uma frase: a blocagem lexical já reduz os candidatos, de modo que o custo quadrático do Cross-Encoder não é o gargalo aqui; o Bi-Encoder seria a opção para recuperar candidatos em escala. Sem número novo |
| Por que o limiar 0,890625 | Sim: 3.4, 4.3 (57 de 64; IC de 0,531 a 1,000; sem pesos daria 0,531) e 3.6 | **I2**: a sensibilidade ao limiar sem pesos não foi reportada no teste |

**As cinco recomendações do parecer de 2026-08-15:**

| Recomendação | Situação |
|---|---|
| 1. Justificar o modelo-base | Parcial (I3) |
| 2. Risco de vazamento na anotação | Respondida (3.1 e 4.13) |
| 3. Autorizações | Respondida (3.7: dados públicos, anuência da Dharma-AI, teste não publicado) |
| 4. Diagrama e procedimentos pouco usuais | Parcial: LoRA, bf16, supervisão distante, negativos difíceis e blocagem estão explicados; falta o diagrama (I4) |
| 5. Insuficiência dos métodos clássicos testada | Respondida (Tabelas 12 e 16) |

### Passe 4: prontidão de envio

| Item | Situação |
|---|---|
| Metadados do PDF | Vazios (M9) |
| Data da capa | Fixa, "dezembro de 2026" |
| Marcador, `TODO` ou comentário visível | Nenhum. Os comentários (`278-279`, frase da publicação) não aparecem (aceito) |
| E-mail, token, caminho, host, nome de colega | Nenhum no texto; UUID interno na Tabela 8 (I5) |
| `make auditar-tcc` | 0 ERRO |
| `make check` | Verde |
| Greps | Limpos (passe 2) |
| Todo `\cite` resolve | Sim (33 chaves, nenhuma órfã) |
| Toda tabela e figura com `\label`, fonte e citação no corpo | Sim (auditor e leitura); o falso positivo da Tabela 30 é conhecido |
| Apêndices A e B contra as configs | Batem (passe 2) |

---

## 4. Decisões do autor e o que não foi verificado

### O que o autor precisa decidir

| | Decisão |
|---|---|
| **D1** (I1) | Confirmar que o conjunto externo da TAIL e as predições do Gemini, do GPT, do DeepSeek e dos TF-IDF são os do artigo da WESAAC. Se forem, autorizar a reescrita das linhas 184, 260 e 436. |
| **D2** (I2) | Reescrever a frase da sensibilidade (recomendado) ou calcular o teste com o limiar sem pesos no script 06? |
| **D3** (I3) | Aprovar uma frase sobre modelos de 10B a 30B? Qual é a razão real: memória local, custo do treino, orientação do operador? |
| **D4** (I4) | Incluir o diagrama do pipeline em TikZ? Se não, retirar o `tikz`. |
| **D5** (I5) | Retirar a Tabela 8 do corpo (recomendado) ou reformatá-la no script 06? |
| **D6** (I7) | Incluir as duas equações do estimador ponderado e do F1? |
| **D7** (I8) | Criar a subseção "Coleta e pré-processamento" na Metodologia? |
| **D8** | Mover para um apêndice técnico as tabelas por estrato (13, 14, 17, 18, 25 e 26) e os detalhes de 3.6, 4.10, 4.11 e 4.13 (corpus do IDF)? |
| **D9** (M1 a M4) | Autorizar uma rodada nos scripts 02, 06 e `comparar_inferencia_local_pxp.py` só de forma (rótulos, figuras, L1m), com regeneração e conferência de que nenhum número muda? |
| **D10** (M14 a M16) | Página "Apêndices"; política de itálico; e-mails e "Prof. Dr." na capa; título com termos em inglês. |
| **D11** | Acrescentar um objetivo específico (ix) para a inferência local, ou manter como está? |
| **D12** | Herdadas da skill e ainda sem resposta: declaração de uso de IA (o curso exige?); ano na fonte das figuras, como no modelo. |

### O que não foi verificado

- **Referências anteriores à F3** (`brunner2020`, `li2020`, `peeters2021` a `peeters2024wdc`, `reimers2019`, `silva2021`, `steiner2025`, `thirumuruganathan2021`) não foram reverificadas em fonte primária nesta sessão. Constam como auditadas na skill `verificacao-citacoes`, e as regras desta sessão proíbem busca web com nome de pessoa.
- **As entradas da F3 e da M9** foram conferidas contra as fichas, e não contra a editora.
- **`qwen2026`:** a ficha registra que a página do blog nunca foi aberta (título e URL vêm do model card). Os "201 idiomas e dialetos" (`main.tex:236`) têm só o ADR-0025 local como origem, sem ficha.
- **A identidade entre o conjunto externo da TAIL e o benchmark do artigo (I1)** foi inferida da coincidência dos números (1.200 pares, 0,444 e 0,784, +18,7 pontos). Não foi conferida contra a tabela do artigo.
- **"GPU NVIDIA H100 de 80 GB"** (`318`): o registro de execução traz só o tier `h100-x1`. Os 80 GB não aparecem em nenhum registro lido.
- **Origem de alguns números, que vêm de documento e não de CSV:** espaço em disco 3,5, 1,9 e 1,0 GB (só no `docs/registro_sessao_inferencia_local_2026-12-06.md`); precisão de 3,1% da supervisão distante (11 em 350) e 11.002 pares do pool (base cronológica, com [V]).
- **Tabela 6 e Figura 2:** o conteúdo não foi lido em detalhe na imagem, porque a 80 dpi o texto miúdo é ilegível. Foi conferido pelo `.tex`.
- **Métricas de ranqueamento:** a skill `avaliacao-baselines` lista MRR e Recall@K como obrigatórias, e o texto não os reporta. Não conferi se a decisão P1 a P5 os dispensou (memória do projeto); se não dispensou, é lacuna.

---

## 5. Prompt pronto de aplicação (etapa seguinte)

> Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Carregue a skill `escrita-tcc-resultados` e, para o `.bib`, a `abnt-latex`. Aplique **só** as correções abaixo, aprovadas pelo autor a partir de `docs/relatorio_revisao_final_2026-12-07.md`, na ordem dada. Depois de cada bloco, rode `make latex DOC=tcc_artigo` e `make auditar-tcc` (0 ERRO).
>
> **O que não pode mudar:**
> - nenhum número do texto;
> - nenhuma tabela ou figura gerada (`latex/tcc_artigo/tabelas/`, `figuras/`);
> - nenhum script, config ou CSV;
> - nenhum rótulo;
> - nenhuma referência nova no `.bib`;
> - nenhuma citação a ADR.
>
> Não comite (cabe ao autor). Ao fim, liste as linhas alteradas e anexe o diff.
>
> **Bloco 1, bloqueantes:**
> 1. `main.tex:398`: substituir "abaixo do Qwen zero-shot (0,408) e dos baselines lexicais (0,296 a 0,543). Com a PR-AUC, que não depende de limiar, o resultado é o mesmo (0,434 contra 0,527 do TF-IDF e 0,572 do Jaccard), de modo que o problema não é só a calibração." por "abaixo do Qwen zero-shot (0,408) e de três dos quatro baselines lexicais (0,371 a 0,543; o BM25 teve 0,296). Com a PR-AUC, que não depende de limiar, o Cross-Encoder (0,434) também fica abaixo do TF-IDF (0,527) e do Jaccard (0,572), de modo que o problema não é só o limiar."
> 2. `main.tex:438`: trocar "abaixo do Qwen zero-shot e dos baselines lexicais" por "abaixo do Qwen zero-shot e da maioria dos baselines lexicais".
> 3. `main.tex:338`: substituir "O GPT-6 Luna obteve 0,845 (0,679 a 0,955), praticamente igual ao Cross-Encoder." por "O GPT-6 Luna obteve 0,845 (0,679 a 0,955); a comparação pareada com o Cross-Encoder está na Seção~\ref{sec:res-comparacao}."
> 4. `main.tex`, logo após `\partapendices`: acrescentar `\setcounter{section}{0}` e `\renewcommand{\thesection}{\Alph{section}}`. Confira no PDF que os apêndices saem A, B e C e que as remissões dizem "Apêndice A", "B" e "C".
>
> **Bloco 2, importantes de texto:**
> 5. (I1, só se o autor confirmou D1.) `main.tex:184`: dizer que o conjunto externo é o benchmark de 1.200 pares do artigo da TAIL e que as predições do Gemini, do GPT, do DeepSeek e dos TF-IDF são as salvas pelos autores, recalculadas com o harness deste trabalho. `main.tex:260`: retirar "aqui só se usa o conjunto de pares". `main.tex:436`: deixar claro que os números da TAIL não se comparam com o teste da ALTA, e que, no próprio conjunto da TAIL, a comparação direta está na Seção 4.9.
> 6. (I2) `main.tex:256`: substituir "A sensibilidade pré-registrada refaz o cálculo sem os pares adjudicados, sem o estrato de score abaixo de 0,50 e com o limiar escolhido sem pesos." por "A sensibilidade pré-registrada refaz o cálculo sem os pares adjudicados e sem o estrato de score abaixo de 0,50; a dependência do limiar em relação aos pesos foi medida na validação (Tabela~\ref{tab:limiares-validacao-pxp-limiar})."
> 7. (I3) `main.tex:236`: após "o que foi testado na Seção~\ref{sec:inferencia-local}.", acrescentar a frase sobre modelos de 10 a 30 bilhões de parâmetros **com a razão ditada pelo autor em D3**, sem número novo.
> 8. (I6) `referencias.bib`, entrada `sparckjones1972`: trocar o campo `author` por `{{SP{\"A}RCK JONES}, Karen}`. Confira "(SPÄRCK JONES, 1972)" no texto e "SPÄRCK JONES, K." na lista.
> 9. (I5, se o autor aprovou D5) `main.tex:322`: retirar `\input{tabelas/tab_execucao_treino_pxp}` e, em `main.tex:318`, trocar "a configuração está na Tabela~\ref{tab:execucao-treino-pxp}" por "a configuração está no Apêndice~\ref{ap:hiperparametros}". O arquivo da tabela fica onde está.
>
> **Bloco 3, menores de texto:**
> 10. (M6) `main.tex:128`: "que se encontrou" vira "encontrados". `270`: "a fumaça de verificação usou" vira "a verificação preliminar usou". `419`: "divergiu em 56 de 122 pares examinados" vira "teve p-valor binomial inferior a 0,001 em 56 de 122 pares examinados". `425`: "O MLX foi cerca de 17\% mais rápido que o PyTorch" vira "O MLX levou cerca de 17\% menos tempo por par que o PyTorch". `451`: retirar "Isso é fato.". `469`: "em todas as comparações" vira "em todas essas cinco comparações".
> 11. (M7) `main.tex:438`: "Dois resultados não confirmaram" vira "Três resultados não confirmaram".
> 12. (M8) `main.tex:128`: reduzir a frase a "A Seção~\ref{sec:trabalhos-correlatos} discute os trabalhos mais próximos encontrados e os limites da busca que os identificou."
> 13. (M9) Antes de `\begin{document}`: `\hypersetup{pdftitle={Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned}, pdfauthor={Pedro Henrique Medeiros Vieira}}`.
> 14. (M10) `referencias.bib`: `qwen2026` passa a `author = {{QWEN TEAM}}` e `openai2026precos` a `author = {{OPENAI}}`. O resto da entrada não muda.
> 15. (M11) `main.tex:493` e `510`: trocar `\path{...}` por `\texttt{...}`, escapando os sublinhados.
> 16. (M13) `main.tex:473`: acrescentar às limitações uma oração sobre o gerador dos sintéticos ser o mesmo Luna da referência externa e outra sobre os 8 de 290 pares do teste com descrição de cosseno ≥ 0,9 contra o treino, remetendo à Seção~\ref{sec:res-ameacas}.
> 17. (M5) Títulos de subseção em Title Case, como no modelo: `197` passa a "Construção do Conjunto de Dados e Padrão-Ouro"; `229`, `242`, `251`, `262`, `267`, `274`, `315`, `325`, `333`, `347`, `361`, `372`, `382`, `403`, `414` e `444` do mesmo modo; `393` passa a "Conjunto Externo da TAIL (Exploratório)". Os `\label` não mudam.
>
> **Fora deste prompt** (cada um exige decisão própria do autor e sessão própria):
> - I4, a figura TikZ do pipeline;
> - I7, as equações;
> - I8, a subseção de coleta;
> - D8, os apêndices técnicos;
> - D9, a rodada nos scripts 02, 06 e de inferência local para M1 a M4;
> - M12, as siglas;
> - M14 a M16 e D10 a D12.

---

## 6. Aplicação (2026-12-07, com aval do autor)

Decisões do autor:

- **D1 (I1):** confirmado que o conjunto externo é o benchmark de 1.200 pares do artigo da WESAAC, publicado pela própria TAIL.
- **D2 (I2):** só reescrever a frase. O pré-registro (`configs/avaliacao.yaml:20-27`, P2) põe a sensibilidade ao limiar sem pesos na validação, e ela está na Tabela 9; calcular no teste seria análise post hoc.
- **D3 (I3):** modelos de 10B a 30B são desproporcionais à tarefa; com mais dados, mesmo um modelo com menos de 1B poderia bastar. Essa segunda parte entra como expectativa não testada.
- **D4 (I4):** incluir o diagrama.

Aplicado no `main.tex` e no `.bib` (não comitado; o commit cabe ao autor):

| Achado | Mudança |
|---|---|
| B1 | 4.9: "de três dos quatro baselines lexicais (0,371 a 0,543; o BM25 teve 0,296)" e a PR-AUC reescrita; Discussão: "da maioria dos baselines lexicais" |
| B2 | 4.4: "estimativa pontual muito próxima da do Cross-Encoder; a comparação pareada (Seção 4.5) não detecta diferença entre os dois, o que não equivale a afirmar equivalência" |
| B3 | `\setcounter{section}{0}` e `\renewcommand{\thesection}{\Alph{section}}` após `\partapendices`; os apêndices saem A, B e C |
| I1 | 2.4, 3.4 e Discussão: benchmark do artigo, predições salvas pelos autores recalculadas pelo harness, comparação direta remetida à Seção 4.9 |
| I2 | 3.4: a sensibilidade do teste (adjudicação, estrato) e a do limiar (validação, Tabela 9) separadas |
| I3 | 3.2: frase sobre modelos de 10B a 30B e expectativa sobre modelos com menos de 1B (6,3 tokens da Tabela 4); trabalhos futuros: avaliar modelos-base com menos de 1B com mais dados |
| I4 | Figura 1 (TikZ, sem números) no início da Metodologia, citada no texto; as demais figuras foram renumeradas automaticamente |
| I6 | `referencias.bib`: `author = {{SP{\"A}RCK JONES}, Karen}`; sai "(SPÄRCK JONES, 1972)" |

Depois da aplicação: `make latex` sem `Overfull`; `make auditar-tcc` com 0 ERRO e os mesmos 6 AVISO; figura e apêndices conferidos como imagem.

**Continuam abertos:**

- I5, I7 e I8;
- M1 a M16 (Bloco 3 do prompt da seção 5);
- D8 a D12.

O título da subseção 3.1 ("...e ground truth") só muda com o M5.

---

## 7. Segunda aplicação (2026-12-07, com aval do autor)

Decisões do autor: itens já aplicados confirmados e comitados (B1 a B3, I1 a I4, I6); retirar do texto o que não foi verificado; aplicar M7 a M13; D5, D6, D7 e D11 aprovados; D8 e D9 **não** feitos (sem scripts, sem regeneração); M4 pela via da frase; D10 como abaixo; Recall@K e MRR não são lacuna (decisão P3 do harness, 2026-11-16: dispensados no teste produto × produto).

| Item | Mudança |
|---|---|
| Não verificado | 3.2: removida a oração dos "201 idiomas e dialetos"; 3.2 e 4.2: "GPU H100 (*tier* `h100-x1`)", sem "NVIDIA" nem "80 GB" |
| M7 | Discussão: "Três resultados não confirmaram o que se esperava, e os três são informativos" |
| M8 | Introdução remete à Seção 2.4 ("os limites da busca que os identificou"); a ressalva da data e do alcance da busca fica só em 2.4 |
| M9 | `\hypersetup{pdftitle, pdfauthor}` antes de `\begin{document}`; título e autor conferidos nos metadados do PDF |
| M10 | `referencias.bib`: `{{QWEN TEAM}}` e `{{OPENAI}}`; o resto das entradas não mudou |
| M11 | `\path` trocado por `\texttt` (com `\_` e pontos de quebra) nos Apêndices A e B; sai sem os `<...>`; `\emergencystretch=3em` no preâmbulo para o caminho do Apêndice A não passar da margem |
| M12 | Expandidos no primeiro uso do corpo: CNPq, TF-IDF, API, GPU, IC e MLX. A expansão do MLX ("biblioteca de aprendizado de máquina da Apple para seus processadores") é descrição genérica, não tem ficha nem fonte no repositório: **conferir** |
| M13 | Considerações, limitações: o gerador dos sintéticos ser o mesmo Luna da referência externa, e o diagnóstico lexical (8 dos 290 pares do teste com cosseno de 0,9 ou mais contra o treino), ambos remetendo à Seção 4.13 |
| M4 | 4.11: "O M16 trocou 0 decisões (o L1m também, segundo o registro) e igualou o L1" |
| D5 | Retirado o `\input` da Tabela 8 (`tab_execucao_treino_pxp`); 4.2 remete ao Apêndice B. O arquivo gerado continua em `tabelas/` |
| D6 | Duas equações em 2.3: o peso `w_i = N_h/n_h` (Eq. 2.1, com as contagens ponderadas) e P, R e F1 ponderados (Eq. 2.2); 3.4 remete à Eq. 2.1 |
| D7 | Nova subseção 3.1 "Coleta e Pré-processamento": só o parágrafo que abria a EDA (extrato de 10/09/2026, 30.259 registros, 1.129 duplicatas, 29.130 registros, a limpeza só removeu defeitos de coleta). A EDA ficou com uma frase de remissão; tabelas, figuras e números dela não mudaram. A introdução da Metodologia cita a nova subseção |
| D11 | Objetivo específico (ix) (inferência local e quantização) em 1.1; Considerações listam o (ix) entre os objetivos cumpridos |
| D10 | Itálico só em *zero-shot*, agora de forma consistente ("Qwen *zero-shot*" no corpo; *baselines*, *pipeline*, *score* e *pool* seguem sem itálico). Capa: já era a do modelo, sem e-mails (ver pendência) |

**Fonte das equações (D6).** A definição está em `scripts/harness_avaliacao.py`, que o script 06 chama (`harness = baselines.harness`), e não no próprio 06:

- peso: `pesos_pos_estratificados`, linhas 594 a 608: `populacao[e] / contagem[e]`, isto é, N_h/n_h com n_h contado na amostra recebida; `N_h = n_sorteados / prob_inclusao` (linhas 585 a 592);
- contagens ponderadas: `contar_confusao`, linhas 72 a 103: TP, FP, FN e TN são somas dos pesos;
- métricas: `precisao`, `recall` e `f1`, linhas 106 a 118: TP/(TP+FP), TP/(TP+FN) e 2TP/(2TP+FP+FN).

Nenhum número mudou. Verificação: `make latex DOC=tcc_artigo` sem `Overfull` nem referência indefinida, 53 páginas; `make auditar-tcc` com 0 ERRO e os mesmos 6 AVISO; `make check` verde (2.479 testes passaram, 1 ignorado).

**Pendências que dependem do autor ou de script:**

- **A Tabela 26 ainda diz "1 GPU H100 80 GB"** (`tab_custo_computacional_pxp.tex:12`, gerada). A origem é `scripts/comparar_inferencia_local_pxp.py:308` (e o comentário de `configs/custo_computacional.yaml:14`). Só se corrige no script, com regeneração; não foi feito (D9).
- **Não aplicados:** D8, D9 (M1 a M3), M5 (caixa dos títulos e "ground truth" em 3.2), M6 (pontos de linguagem), M14 (página "Apêndices"), M16 (título com termos em inglês), D12.
- **"Prof. Dr." na capa (D10):** o modelo traz "Prof. Dr."; o texto traz "Prof.". Mantive "Prof." porque o título acadêmico do orientador não está em nenhum registro do repositório. Se for "Dr.", é só acrescentar em `\autor`.
- **Itálico (D10):** li "itálico só em *zero-shot*" como a regra para o conjunto inconsistente do M15. Os termos que já saíam em itálico de modo consistente (*match*, *não-match*, *bootstrap*, *softmax*, *dry run*, as glosas em inglês) não foram tocados. Se a intenção era tirar o itálico de todos os demais, é uma passada à parte.

### 7.1 Resoluções posteriores (2026-12-07)

- **H100 de 80 GB:** confirmado pela Dharma, informado pelo autor. Voltou ao texto como "GPU H100 de 80~GB (*tier* `h100-x1`)" em 3.2 e 4.2, sem "NVIDIA". A Tabela 26 ("1 GPU H100 80 GB") passa a ser coerente com o texto, e não há mais o que corrigir em `comparar_inferencia_local_pxp.py`. A origem do dado é a confirmação verbal da Dharma; não há registro escrito no repositório além do comentário de `configs/custo_computacional.yaml:14`.
- **Capa:** "Prof. Dr. Hilton Martins de Brito Ramalho", como no modelo (título informado pelo autor).
- **MLX:** descrição conferida na página oficial do projeto (`github.com/ml-explore/mlx`, "an array framework for machine learning on Apple silicon"); o texto passou a "biblioteca de arrays para aprendizado de máquina em processadores Apple".
- **Itálico:** mantida a leitura da seção 7 (itálico só em *zero-shot* no conjunto do M15; os demais termos já consistentes não foram tocados).
