# Relatório: parecer do orientador sobre a versão preliminar do TCC (2026-12-09)

Objeto: `docs/parecer/2026-12-08-parecer-versao-preliminar-tcc.pdf` (19 páginas, de 08/12/2026), confrontado com `latex/tcc_artigo/main.tex` (619 linhas), o PDF compilado (52 páginas, 29 tabelas, 7 figuras), as tabelas geradas, `resultados/` e os registros em `docs/`. Ramo `feat/blocagem-produto-x-produto`, HEAD `4ae44cd`.

**Nada foi editado**: nem `main.tex`, nem `.bib`, nem tabelas, scripts, configs ou CSV. As conferências de números foram só de leitura, feitas por um script descartável em `/tmp/parecer/` que não grava nada no repositório. Os números que esse script produziu (marcados **[conferência]**) servem para dizer se o orientador está certo; **não são fonte citável no texto**. Para entrarem no TCC, precisam sair de tabela gerada, de CSV em `resultados/` ou de registro em `docs/`.

Linha de base desta sessão: `make latex DOC=tcc_artigo` sem mudança (PDF atualizado); `make auditar-tcc` com **0 ERRO, 6 AVISO** (os conhecidos: `s.d.` do Luna, `pages` de Vaswani, Hu, Wei e Paszke, falso positivo `float-sem-fonte` da Tabela 29) e 7 INFO.

---

## Parte 1. Contexto

**O que entendi, em cinco linhas:**

1. O TCC final trata **só de produto × produto** (decisão do autor de 06/12, no ADR-0023 só no disco). Produto × dicionário **não aparece no texto, nem como trabalho futuro**. Os ADRs ficam fora do git e o texto não os cita.
2. O texto de 07/12 já passou pela revisão final (bloqueantes B1 a B3, importantes I1 a I8, menores aplicados ou registrados), commitada até `4ae44cd`. Ficaram abertos D8 (apêndice técnico), D9 (forma nos scripts 02 e 06: M1 a M3), M5, M6, M14, M16 e D12 (declaração de IA).
3. Regras: relatório antes de edição; nenhum número de memória; tabela gerada só muda pelo script (02, 03 ou 06), com aval e com registro de descongelamento; referência nova só com fonte primária; rótulos de teste e validação congelados; a taxonomia dos 18 erros é do autor.
4. Veto da Dharma (07/12): o texto não descreve o código de comunicação com a plataforma, tier, GPU de prioridade, nomes de colegas, contas, bucket nem host. A Dharma autorizou o adaptador no Hugging Face. Commit e push são do autor; push só depois da confirmação da Dharma e do squash.
5. Prazo das correções: 11/12/2026 (informado pelo autor). O parecer fala em **10/12** para a versão corrigida e **14/12** para a defesa; `docs/pendencias_autor.md:59` ainda registra "entrega em 18/12/2026". Ver a Parte 5(c).

**Arquivos citados que não encontrei:** nenhum. Observações:

- O parecer está em `docs/parecer/` e **não rastreado** pelo git. A nota de retomada ainda diz que ele não estava no repositório.
- O `pdftoppm` sugerido na nota de retomada não está instalado. As páginas foram lidas com PyMuPDF.
- `git status`: modificados `.gitignore` e `docs/rascunho_nota_orientador_2026-12-07.md`; não rastreados o parecer, `docs/prompt_ajustes_pos_parecer_2026-12-09.md` e `docs/retomada_ajustes_pos_parecer_2026-12-09.md`.

---

## Parte 2. Leitura do parecer

O PDF foi gerado por WeasyPrint. Tem texto extraível nas 19 páginas, lidas por inteiro em texto, e as páginas 1 e 8 também como imagem.

- **Não há** anotações de margem, comentários PDF, notas de rodapé nem anexos separados (0 anotações nas 19 páginas). As 25 imagens por página são ícones de 160 × 160 px dos títulos.
- Estrutura: Informações; 1 Síntese; 2 Evolução em relação aos pareceres anteriores; 3 Cumprimento dos objetivos; 4 Pontos fortes; 5 Problemas (C1 a C4, I1 a I13, 25 menores); 6 Análise estatística; 7 Pipeline progressivo; 8 Leitura dos erros; 9 Literatura; 10 Considerações finais; 11 Forma e normas; 12 Respostas às perguntas; 13 Estratégia de defesa; 14 Sugestões (A1 a A7); 15 Ações requeridas e cronograma; 16 Notas por dimensão; Nota final.

**Ambiguidades e pontos que não supus:**

| # | Onde no parecer | O que é ambíguo | Leituras possíveis |
|---|---|---|---|
| L1 | §6.1, p. 8 | As duas colunas da tabela de pesos têm o mesmo cabeçalho, "N_H" | Quase certamente \(N_h\) e \(n_h\) (a caixa alta do cabeçalho apagou a diferença). Os valores batem com a Tabela 1 (`tab_composicao_teste_pxp.tex`). |
| L2 | §5 (Importantes) e §15 | "Versão final" como prazo | (A) a versão depois da defesa (a §12, pergunta 3, separa "versão corrigida para a banca" de "versão final com as correções da banca"); (B) a versão enviada à banca. Muda a urgência de todos os itens 🟡 e 🟢. Usei a leitura (A) para a urgência. |
| L3 | §2, recomendação 2 do avaliador, p. 3 | "Ver a proposta de mitigação rápida na Seção 9" | A §9 é a revisão de literatura. A mitigação está na §14, item A3. Provável troca de número. |
| L4 | §1, §12 e §15 | Datas | Versão corrigida em 10/12 e defesa em 14/12, segundo o parecer; prazo de 11/12, segundo o autor; entrega em 18/12, segundo as pendências. |
| L5 | Menores, "Texto todo" | "'Não equivale a afirmar equivalência' aparece 3 vezes" | No `main.tex` a expressão aparece em **6 linhas** (104, 135, 393, 491, 524, 526). "Equivalência" aparece 11 vezes, como ele diz. A contagem dele pode excluir o Resumo e a Introdução. |
| L6 | §6.2 | "o limite superior de 95% para a taxa de FP ali é de 31%" | Com 0 em 8: 31,2% pelo limite exato unilateral; 32,4% pelo de Wilson bilateral [conferência]. As duas leituras levam à mesma conclusão. |
| L7 | I5 | "a Garoto pertence ao grupo Nestlé" | É afirmação sobre o mundo, sem fonte no repositório. Não verificada. |
| L8 | Menores, "Tabs. 12–17, 24–25" | "a Tabela 14 repete a 11" | Repete **em parte**: os blocos "todos os estratos" da Tabela 14 repetem a coluna de F1 da Tabela 11 (PDF p. 24 e 27). Os blocos "score ≥ 0,5" são novos, mas dão o mesmo F1 pontual (ver I3). |
| L9 | §2, item 2 | "cerca de 215 palavras" no Resumo | A revisão de 07/12 contou 203 e 200 (`docs/relatorio_revisao_final_2026-12-07.md:12`). Não recontei. Sem ação. |

Nada está ilegível.

---

## Parte 3. Resumo do parecer

**Veredito (p. 1):** "o trabalho está apto para defesa, com correções obrigatórias antes do envio da versão à banca". Nota global preliminar: **8,6/10**, e "Com as ações 1–7, o trabalho chega à banca acima de 9" (p. 18).

O orientador aponta quatro riscos para a defesa:

1. a estimativa ponderada repousa sobre pouquíssimos pares;
2. a anotação: anotador único, reteste em 39 minutos e 7 dos 18 erros reclassificados *post hoc*;
3. mudanças de escopo e conflitos de interesse dispersos ou omitidos;
4. falta a ponte com o negócio.

A frase de fecho da Síntese é: "Todos os quatro pontos têm solução barata".

**Pontos fortes que ele reconhece (§4, p. 4):**

- ética de evidência (pré-registro, congelamento SHA-256, desvios declarados);
- separação estrita entre as origens dos rótulos;
- supervisão distante medida e abandonada (3,1%);
- desenho amostral com estimadores ponderados;
- recall da blocagem num pool cego;
- comparação com o modelo-base idêntico;
- os achados do estrato de dígito divergente e do de 0,70 a 0,90;
- verificação L0 → L1 com controle negativo;
- quantização com critérios a priori;
- caracterização do ruído de PDV;
- artefatos publicados;
- volume de anotação (cerca de 13,5 mil julgamentos).

**Notas por dimensão (§16):**

| Dimensão | Nota |
|---|---|
| Problema, objetivos e hipótese | 9,0 |
| Literatura | 7,5 |
| Metodologia e dados | 9,5 |
| Análise estatística | 8,5 |
| Resultados e discussão | 8,0 |
| Confiabilidade da anotação | 6,5 |
| Reprodutibilidade | 9,0 |
| Redação e forma | 7,5 |
| Relevância aplicada | 7,0 |

**Classes:** (a) correção obrigatória; (b) sugestão; (c) pergunta que exige resposta do autor; (d) elogio ou observação sem ação. "Pág." é a página do parecer. "Onde no TCC" dá seção, página do PDF e linha do `main.tex`. Quando o próprio parecer marca prioridade, ela vem entre colchetes (🔴, 🟡, 🟢).

### Comentários individuais

| ID | Pág. | Código no parecer | Onde no TCC | Citação literal (curta) | Classe |
|---|---|---|---|---|---|
| P1 | 1 | Síntese | Todo | "apto para defesa, com correções obrigatórias antes do envio da versão à banca" | (d) |
| P2 | 2 | 13/08 #3 | Capa, p. 1, `main.tex:65-90` | "faltam a natureza do trabalho, a cidade e (depois da defesa) a folha de aprovação e a ficha catalográfica" | (a) [🔴 ação 6] |
| P3 | 2 | 13/08 #5 | Todo | "não declara que o mapeamento catálogo–dicionário saiu do escopo" | (a), o mesmo que C1 |
| P4 | 2 | 13/08 #7 | 3.2, p. 9 | "Recomendo um apêndice com casos-limite" | (b) |
| P5 | 2 | 13/08 #8 | Pré-textuais | "Lista de siglas ❌ Ausente … mais de 25 siglas" | (a) [🔴 ação 6] |
| P6 | 2 | 13/08 #11 | 2.4, p. 7, `main.tex:197` | "O próprio texto ainda admite que 'cinco trabalhos são de um só grupo'" | (b), ver P63 e P64 |
| P7 | 2 | 13/08 #13 | Referências | "inconsistências pontuais (ver a seção de forma)" | (a), ver P71 |
| P8 | 3 | Avaliador #1 | 3.3, p. 12, `main.tex:292` | "Soa como conveniência. O argumento de hardware modesto … deve ser o argumento principal" | (b) [risco "Alto"] |
| P9 | 3 | Avaliador #2 | 3.2 e 4.13 | "Muito alto. … Ver a proposta de mitigação rápida" (ver L3) | (b), ver A3 |
| P10 | 3 | Avaliador #3 | 3.8, p. 16, `main.tex:335` | "Não está claro se a anuência cobre a publicação do adaptador, nem qual é a posição do ALTA" | (c) e (a) |
| P11 | 3 | Objetivo geral | 1.1, p. 4, `main.tex:141` | "Recomendo trocar para 'desenvolver e avaliar um classificador de pares…' ou acrescentar uma demonstração na base completa" | (b), com duas opções |
| P12 | 3 | Objetivo (ii) | 3.5, p. 14, `main.tex:310` | "Os embeddings genéricos … foram descartados. A exclusão foi declarada, mas sem justificativa" | (a) (lacuna). Leitura alternativa: (b) |
| P13 | 3 | Objetivo (iii) | 3.4, p. 14, `main.tex:303` | "93,8% (76/81), com IC de Wilson de aproximadamente [86%; 97%], que convém reportar" | (b) |
| P14 | 3 | Objetivo (ix) | 1.1, `main.tex:143` | "É um objetivo novo, que não estava na proposta, e deve ser apresentado como tal" | (a) |
| P15 | 4 | §4 | Todo | Os 12 pontos fortes listados acima | (d) |
| P16 | 5 | **C1** | Novo: "Desvios em relação ao projeto" | "o PDF não menciona o dicionário canônico uma única vez … criar uma subseção curta … com uma tabela única que consolide os desvios" | (a) [🔴 ação 1] |
| P17 | 5 | **C2** | Novo: fim da Seção 3 ou nota na capa | "Tudo isso está declarado, mas em cinco lugares diferentes. Ação: um parágrafo de 'Declaração de vínculos'" | (a) [🔴 ação 2] |
| P18 | 5 | **C3** | 5, p. 44, `main.tex:526` × 3.8, `main.tex:335` | "publicar os 290 pares … se o ALTA autorizar. Se não autorizar, reescrever a contribuição" | (a) com decisão (c) [🔴 ação 4] |
| P19 | 5 | **C4** | Nova seção antes das Referências ou nota na Metodologia | "Falta a declaração de uso de ferramentas de IA" | (a) [🔴 ação 3] |
| P20 | 5 | **I1** | 4.13, p. 43, `main.tex:508` | "o F1 global oscila entre 0,74 e 0,92 conforme o destino de um único par. É preciso dizê-lo com clareza" | (a) [🔴 ação 7] |
| P21 | 5 | **I2** | 4.4 e 4.13 | "cerca de 2.400 positivos na população que o teste não vê … A revocação ponderada (0,913) supõe implicitamente que ali não há positivo" | (a) [🔴 ação 7] |
| P22 | 6 | **I3** | 3.5, `main.tex:312`; Tabela 14, p. 27 | "Ou se retira essa sensibilidade, ou se diz explicitamente que ela é nula por construção" | (a) [🟡 sem ação própria no §15] |
| P23 | 6 | **I4** | 4.8, p. 33, `main.tex:444`; Tabela 22 | "'a categoria mais frequente é a de variante (5)' contradiz a própria Tabela 22, em que T9 tem 7. Ação: separar em dois eixos" | (a) [🟡 ação 8] |
| P24 | 6 | **I5** | 4.8, `main.tex:446`; Apêndice C, pares 9, 11 e 15 | "Nos pares 11 … e 15 … Isso não é caso de fronteira, é lapso. … o par 9 … merece cuidado … a regra de SKU precisa definir em que nível se lê a 'marca'" | (a) [🟡 ação 8] |
| P25 | 6 | **I6** | 4.12, p. 41 | "A seção repete os números … e quase não dialoga com os trabalhos citados" (Steiner, Peeters 2023, Narayan, Northcutt) | (a) [🟡 ação 10] |
| P26 | 6 | **I7** | 3.3, `main.tex:294`; 4.2 | "Selecionar o checkpoint pela perda, e não por F1 ou PR-AUC dentro da blocagem, é uma escolha discutível. Deve ser declarada como limitação" | (a) [🟡 ação 11, prazo 10/12] |
| P27 | 6 | **I8** | 3.7, `main.tex:325`; 4.11, `main.tex:474`; 3.8 | "O texto precisa dizer explicitamente que o adaptador publicado … (revisão c2e1033…) corresponde ao passo 1.400 (soma ff90bf2b…)" | (a) [🟡 ação 11, prazo 10/12] |
| P28 | 6 | **I9** | 3.5, `main.tex:314`; 4.6, `main.tex:418` | "A hipótese da ablação está mal formulada … 'Neutra' cabe nas duas" | (a) [🟡 ação 12] |
| P29 | 6 | **I10** | 1.1, `main.tex:143`; 3.5, `main.tex:312` | "A PR-AUC não foi calculada no teste … sem explicar por quê" | (a) [🟡 ação 12] |
| P30 | 6 | **I11** | 4.4 | "Vale uma linha de sensibilidade, declarada como não pré-registrada" (limiar de 0,531; pares 10 e 14) | (b) ou (a) [🟡 ação 12] |
| P31 | 7 | **I12** | 2.4, `main.tex:201` | "documentar uma mini busca reprodutível … deslocar a ênfase da novidade do método para o protocolo de avaliação" | (b) [🟡 sem ação no §15] |
| P32 | 7 | **I13** | Introdução e Considerações | "Não há relevância para o negócio … a pergunta 'e daí para o ALTA?' é quase certa" | (a) [🟡, ver A5 e P66] |
| P33 | 7 | Menor | Resumo, `main.tex:104` | "'TAIL' e 'fora da plataforma' aparecem sem definição … o Resumo omite 'exploratório'" | (a) |
| P34 | 7 | Menor | 1, §5, `main.tex:135` | "O parágrafo sobre a TAIL interrompe a Introdução. Mover para a Seção 2.4 ou 3.2" | (b) |
| P35 | 7 | Menor | 1 | "Falta uma pergunta de pesquisa explícita e uma frase sobre a relevância aplicada" | (b) |
| P36 | 7 | Menor | 2.3 e 3.5, `main.tex:179, 312, 343, 526` | "É um estimador estratificado (Horvitz–Thompson para AAS estratificada), não pós-estratificação" | (a) [🟢 ação 13] |
| P37 | 7 | Menor | 3.2, `main.tex:264` | "Explicitar que os estratos são mutuamente exclusivos" | (c) e (a) |
| P38 | 7 | Menor | 3.2 × Tabela 1 | "'Tamanho divergente' no texto e 'dígito divergente' na tabela. Unificar" | (a) |
| P39 | 7 | Menor | 3.2, `main.tex:262`; 3.5 | "Declarar que os pesos ali são uma aproximação" (validação como amostra por conglomerado) | (a) |
| P40 | 7 | Menor | 3.3, `main.tex:290` | "Não se explica por que a plataforma usou 64 amostras em vez das log-probabilidades" | (a) |
| P41 | 7 | Menor | 3.3, `main.tex:292` | "'Com mais dados… menos de 1 bilhão…' é especulação na Metodologia. Mover para trabalhos futuros" | (a) |
| P42 | 7 | Menor | 3.3, `main.tex:288` | "uma frase de justificativa ajuda" (decoder A/B chamado de Cross-Encoder) | (b) |
| P43 | 7 | Menor | 3.5, 3.7 e 5 | "GPTQ, AWQ, GGUF, TRL, MLX, mlx_lm, o intervalo de Wilson e o GPT-6 Luna (o modelo, não o preço) são citados sem referência" | (a) [🟢 ação 14] |
| P44 | 7 | Menor | 3.7, `main.tex:325` | "'Pré-registro aprovado em 6 de dezembro' — aprovado por quem? Indicar onde está e o hash/commit" | (c) e (a) |
| P45 | 7 | Menor | 4.5, `main.tex:405` | "Dizer explicitamente que, com a correção de Holm ou de Bonferroni (6 comparações), todas as conclusões com p < 0,001 se mantêm" | (a) [🟢 ação 13] |
| P46 | 7 | Menor | 4.5 | "Declarar o ΔF1 com IC como principal e o McNemar como complementar" | (a) |
| P47 | 7 | Menor | 4.9; tabelas da TAIL (`tab_tail_metricas.tex`, `tab_tail_mcnemar.tex`) | "'Pares de sufixo' não está definido em lugar algum" | (a) [🟢 ação 13] |
| P48 | 8 | Menor | 4.9 | "O paradoxo não foi explorado: 58% do treino vem de títulos da TAIL, e mesmo assim não há transferência" | (b), ver P62 |
| P49 | 8 | Menor | 4.11, `main.tex:476` | "A reprovação se sustenta pelo critério das trocas (5 > 3), e o texto deve dizê-lo assim" | (a) |
| P50 | 8 | Menor | Apêndice A, `main.tex:548-560` | "O prompt diz 'mesma marca, mesma variante e mesmo tamanho', e a regra de SKU inclui também 'composição'. Comentar a diferença" | (a) |
| P51 | 8 | Menor | Apêndice C, par 15 | "'por que o sabor difere' deve ser 'porque' … pode-se usar [sic] ou corrigir" | (a) |
| P52 | 8 | Menor | Todo | "O texto tem ressalvas demais … Diga isso uma vez, em 4.13, e remeta para lá" | (b) [🟢 ação 16] |
| P53 | 8 | Menor | Todo | "'Os incerto' / 'sem os incerto': usar incerto em itálico ou 'os pares incerto'" | (a) |
| P54 | 8 | Menor | Figura 3, p. 21 | "Limpar os rótulos e avaliar anonimizar as redes (Rede A–H) … Mostrar só o triângulo inferior" | (a) para os rótulos; (b) para anonimizar [🟢 ação 15] |
| P55 | 8 | Menor | Figura 7, p. 34 | "As curvas 'com' e 'sem adjudicação' … se sobrepõem, e a legenda anuncia 4 séries das quais só 2 são visíveis" | (a) [🟢 ação 15] |
| P56 | 8 | Menor | Figura 1, p. 8 | "Há hifenização dentro das caixas ('tex-tual', 'sorte-ados')" | (a) |
| P57 | 8 | Menor | Tabelas 12–17 e 24–25 | "52 páginas e 29 tabelas é muito. A versão 'sem adjudicação' … pode ir para um apêndice … cerca de 8 páginas" | (b) [🟢 ação 15] |
| P58 | 9 | §6.3 | 4.13 e validação (Tabela 10) | "Reportar o desempenho do Cross-Encoder por estrato na validação, sobretudo nos 1.000 pares do estrato < 0,50 … Acrescentar uma frase em 4.13 … alocação de Neyman" | (a) [🔴 ação 7, A1] |
| P59 | 9 | §6.2 | 4.4 e 4.6 | "Vale verificar se é o mesmo par … Se for o caso, o ΔF1 de +0,05 da ablação é, essencialmente, um par. Convém verificar e dizer" | (c) e (b) [A4] |
| P60 | 9 | §6.2 | 4.12 e 4.13 | "Revocação do sistema ≈ 0,913 × 0,938 ≈ 0,86, e isso ainda é um limite superior" | (d), com leitura alternativa (b): pôr no texto |
| P61 | 9 | §7 | 4.7 e 4.12 | "a economia de chamadas não estava no filtro de aceitação, e sim na profundidade da blocagem" | (b) |
| P62 | 9–10 | §8 | Nova subseção junto de 4.8, ou Discussão | "uma subseção curta, 'Composição do treino e perfil de erros', transforma a análise de erros … num diagnóstico causal" | (b) [🟡 ação 9, "ou só na defesa"] |
| P63 | 10 | §9 | 2 | Lacunas: Fellegi e Sunter; Christen; AnyMatch; Jellyfish; Lu et al.; LLM.int8(); GPTQ; AWQ; Kish ou Lohr; Northcutt. "devem ser conferidas pelo Pedro" | (b) |
| P64 | 11 | §9 | 2.4, `main.tex:197` | "honesta, mas autoderrotista. A solução é diversificar as fontes, não confessar a concentração" | (b) |
| P65 | 11 | §10 | 5, `main.tex:526-528` | "Sugiro um parágrafo assertivo de contribuições e outro de limitações, sem misturar os dois" | (b) |
| P66 | 11 | §10 | 5 | "Falta a resposta ao 'e daí?': uma frase sobre o que o ALTA pode fazer amanhã com o adaptador" | (a), o mesmo que I13 |
| P67 | 11 | §10 | 5, `main.tex:530` | "incluir (a) negativos contrastivos de variante, (b) agrupamento e transitividade, (c) uma nova alocação amostral do teste, (d) a volta ao dicionário canônico" | (b); a parte (d) **conflita** com o escopo |
| P68 | 11 | §10 | 5, `main.tex:528` | "acrescentar a seleção do checkpoint pela perda … (I7) e a composição do treino" | (a) |
| P69 | 11 | §11 | Capa | "Acrescentar a natureza do trabalho … a cidade (João Pessoa) e o ano. Retirar o número da página da capa" | (a) [🔴 ação 6] |
| P70 | 11 | §11 | Pré-textuais | "Verificar o modelo tcc_artigo. Se o modelo prevê sumário, incluir" | (c). **Conferido:** o modelo não tem sumário; sem ação. |
| P71 | 11 | §11 | `referencias.bib` | "(a) 'Acesso em' sem 'Disponível em' … (b) 'LIRA, H. N. d.' … (c) faltam a referência do modelo GPT-6 Luna e as de GPTQ, AWQ, MLX e Wilson; (d) maiúsculas: 'Match, compare, or select?'" | (a) [🟢 ação 14] |
| P72 | 12 | §11 | Todo | "52 páginas para a modalidade artigo. Mover as tabelas duplicadas para um apêndice" | (b), o mesmo que P57 |
| P73 | 12 | §12, pergunta 1 | Nova seção | "a declaração deve entrar" (traz um modelo de texto que cita "Claude (Anthropic) e Gemini (Google)") | (a) e (c): a lista real das ferramentas é do autor |
| P74 | 12 | §12, pergunta 2 | 3.8 | "Não vejo objeção … Recomendo que o Pedro tenha essas duas confirmações por escrito (e-mail basta) antes da defesa e as mencione numa frase na Seção 3.8" | (b) e (c) [🔴 ação 5] |
| P75 | 13 | §12, pergunta 3 | Depósito | Versão corrigida antes da defesa; ata e folha de aprovação na defesa; ficha catalográfica só depois das correções da banca | (d), informação |
| P76 | 13–16 | §13 | Defesa | Roteiro de slides, "jogo da banca", demonstração ao vivo, reenquadramento do Luna, 15 perguntas prováveis | (d) para o texto; (b) para a defesa |
| P77 | 16 | §14 | Defesa e texto | A1 a A7 (A1 = P58, A4 = P59, A7 = C3); A2, A3, A5 e A6 são para a defesa | (b) |
| P78 | 17 | §15 | — | 16 ações com prioridade e prazo, mais o cronograma até 14/12 | (d), usado na ordenação |
| P79 | 18 | §16 | — | Notas por dimensão | (d) |
| P80 | 19 | Nota final | — | "Primeiro, declare a retirada do dicionário canônico no texto … Segundo, leve para a defesa a leitura de que 'o modelo aprendeu o que lhe foi ensinado'" | (a) para C1; (b) para P62 |

---

## Parte 4. Ordenação dos ajustes

Ordem: urgência, depois criticidade, depois menor complexidade.

- **Urgência:** alta para o que o parecer marca 🔴 ou com prazo 10/12; média para 🟡 "Versão final"; baixa para 🟢.
- Comentários duplicados foram fundidos na mesma linha.
- **Aval necessário** indica quando a mudança toca número, tabela gerada, referência nova, rótulo ou taxonomia, escopo, veto da Dharma ou decisão registrada.

### Bloco 1: Fazer agora (urgência alta)

| ID | Onde (seção, página, arquivo) | O que o orientador pede | Urgência | Criticidade | Complexidade | Depende de | Aval necessário |
|---|---|---|---|---|---|---|---|
| P16 + P3 + P14 + P12 | Nova subseção "Desvios em relação ao projeto" (fim da Metodologia ou abertura dos Resultados), com tabela qualitativa | Consolidar os desvios numa tabela, cada linha com motivo e efeito sobre a validade: subtarefa (dicionário → produto × produto), modelo-base, supervisão distante, embeddings, reteste, segundo anotador e objetivos novos (inferência local e Luna) | Alta | Crítica (afirma o escopo) | Moderada (tabela digitada com números de registro: 39 min, 3,1%; o auditor dará INFO `tabela-manual-com-numeros`) | **D1** (o texto pode nomear o dicionário?); motivo dos embeddings (**D8**) | Sim: escopo; tabela digitada, com comentário de origem como o do Apêndice B |
| P20 + P21 (texto) | 4.13 "Poder e variação", p. 43, `main.tex:508`; 4.4 | Dizer claramente que um par pesa 2.089; que o estrato com 80% da população tem 8 pares; que a revocação supõe que ali não há positivo; que a leitura por estrato é a principal; frase da alocação de Neyman | Alta | Crítica (afirmação sobre resultado) | Moderada, se só com números já publicados: pesos da Tabela 1, 74% (`main.tex:508`), 7 em 1.000 da Tabela 10, 80% (`main.tex:432`) | Que números entram (ver a linha seguinte) | Sim: número |
| P58 + P20 + P59 (números novos) | 4.13 e 4.6; script 06 | Calcular \(n_{\text{eff}}\) ≈ 21 e o F1 de 0,74 a 0,92 conforme um par; o desempenho do Cross-Encoder por estrato na validação (A1); "é o mesmo par" e "a ablação o acerta" (A4) | Alta | Crítica | Alta (gerar no 06 ou num script de diagnóstico, como o D6 de vazamento, com saída em `resultados/metricas/`; registro de descongelamento; `make check`) | **D5** | Sim: número, tabela gerada, descongelamento |
| P26 + P68 | 3.3, `main.tex:294`; 4.13; 5, `main.tex:528` | Declarar como limitação a seleção do checkpoint pela perda numa validação com 0,4% de positivos | Alta (prazo 10/12) | Alta | Trivial (25 de 5.906, `main.tex:262`) | — | Não |
| P27 | 3.7, `main.tex:325`; 3.8, `main.tex:335`; `vieira2026modelo` no `.bib` | Dizer que o adaptador publicado (revisão `c2e1033…`) é o do passo 1.400 (`ff90bf2b…`) | Alta (prazo 10/12) | Alta | Trivial | **D6**: confirmação do autor de que a revisão do Hugging Face tem esse sha256 (`docs/plano_finalizacao_tcc_2026-12-07.md:53`, D42, mandava publicar o checkpoint 1.400) | Não, depois de conferido |
| P17 | Fim da Seção 3 (após 3.8) ou nota na capa | Um parágrafo "Declaração de vínculos", objetivo e sem defensividade: TAIL (57,8% do treino e conjunto externo), Dharma-AI (plataforma, orientação do modelo-base, ferramenta dos sintéticos com o GPT-6 Luna) | Alta | Alta | Trivial (os fatos já estão em `main.tex:135, 199, 280, 292, 296, 333`) | — | Sim, quanto ao **veto**: nada além do que o texto já diz da plataforma |
| P19 + P73 | Nova seção curta antes das Referências (`main.tex:533`) ou nota na Metodologia | Declaração de uso de IA (o parecer traz um modelo de texto) | Alta | Alta | Trivial | **D2**: ferramentas e usos reais (o modelo do orientador cita Claude e Gemini; o autor confirma) | Sim: conteúdo |
| P18 | 5, `main.tex:526`, × 3.8, `main.tex:335` | Publicar o teste anotado (290 pares) ou reescrever a 1ª contribuição como "protocolo de anotação documentado e estatísticas do teste" | Alta | Alta | Trivial (reescrever); alta (publicar: dataset, cartão, licença, ALTA) | **D3** | Sim: publicação de artefato |
| P10 + P74 | 3.8, `main.tex:335` (uma frase); fora do texto (e-mail) | Confirmar por escrito que a anuência da Dharma cobre o adaptador e que o ALTA concorda; mencionar numa frase | Alta (antes da defesa) | Alta | Trivial | **D7** | Sim: **conflita** com a decisão registrada de não exigir autorização escrita (Parte 5b) |
| P2 + P69 | Capa, `main.tex:65-90`, p. 1 | Natureza do trabalho, cidade (João Pessoa), ano; tirar o número da página da capa | Alta (depósito) | Baixa (forma) | Trivial (`\preambulo`/`\local` do abntex2 ou texto no `\autor`; `\thispagestyle{empty}`) | **D4**: o modelo do orientador não tem esses elementos; o parecer os pede | Sim: forma |
| P5 | Pré-textuais | Lista de siglas (mais de 25) | Alta (🔴 ação 6) | Baixa (forma) | Moderada (ambiente de siglas do abntex2; levantar as siglas; nova página) | **D4** (também diverge do modelo) | Sim: forma |

### Bloco 2: Fazer nesta rodada, se couber (urgência média)

| ID | Onde | O que pede | Urgência | Criticidade | Complexidade | Depende de | Aval necessário |
|---|---|---|---|---|---|---|---|
| P59 (frase) | 4.6, `main.tex:422` | Dizer que o ΔF1 de +0,050 da ablação se deve, essencialmente, a um par | Média | Crítica (afirmação sobre resultado) | Moderada; a frase é trivial, mas precisa de número com fonte (ver P58 no bloco 1) | D5 | Sim: número |
| P23a | 4.8, `main.tex:444` | Corrigir "a categoria mais frequente é a de variante", que contradiz T9 = 7 (Tabela 22) | Média | Alta | Trivial (ex.: "entre as categorias de erro do modelo, T1 a T8") | — | Não |
| P29 | 1.1, `main.tex:143`; 3.5, `main.tex:312` | Explicar por que não há PR-AUC no teste | Média | Alta | Trivial | **D8**: motivo. O pré-registro só põe a PR-AUC na validação (`configs/avaliacao.yaml`, P2); o score discreto é a razão candidata (`main.tex:510`: 31 valores, 130 em 1,0 e 108 em 0,0) | Não |
| P30 | 4.4 | Sensibilidade ao limiar sem pesos (0,531) no teste, declarada como não pré-registrada | Média | Alta | Trivial, se só se disser que os pares 10 e 14 têm score 0,7344 e 0,8281 (Apêndice C) e estariam acima de 0,531; alta, se for uma linha de métricas (06) | **D9**: revê a decisão D2 de 07/12, que não calculou no teste por ser *post hoc* | Sim: número e tabela gerada, se for métrica |
| P24 | 4.8, `main.tex:446`; 4.13; Apêndice C | Tratar 11 e 15 como lapsos; o 9 com cautela; declarar que a regra não define o nível da marca | Média | Alta | Trivial (texto) | **D10**: classificação do autor; o par 9 depende de fato externo não verificado (L7) | Sim: taxonomia do autor; rótulos ficam |
| P32 + P66 | 1 (Introdução) e 5, `main.tex:530` | Ponte com o negócio: o que o ALTA pode fazer com o adaptador (rodar em 8 bits localmente, sem enviar dados a terceiros) | Média | Alta (curso de CDN) | Trivial (sem número novo; 4.11 já sustenta) | — | Não; se citar custo, ver P76 |
| P8 | 3.3, `main.tex:292` | Pôr a inferência local (hardware modesto) como argumento principal do modelo-base | Média | Alta (recomendação 1 do avaliador) | Moderada | Manter a cronologia verdadeira: a troca foi por orientação do operador (ADR-0025); o hardware foi verificado depois | Não |
| P62 + P48 | Nova subseção junto de 4.8, ou na Discussão | "Composição do treino e perfil de erros": 95,7% dos negativos só diferem no tamanho, 93,8% dos positivos são cópias perturbadas, e isso explica os 0 erros de tamanho, os 5 de variante e a falta de transferência | Média | Alta | Moderada (aritmética sobre `resultados/metricas/treino_pxp_resumo.csv` e os 1.139 sintéticos; a causa entra como hipótese, não como resultado) | — | Sim: número derivado de CSV |
| P23b | Tabela 22 (06) e `dados/processados/taxonomia_erros_lora_pxp.csv` | Taxonomia em dois eixos: causa provável × validade do rótulo | Média | Alta | Alta (reclassificação pelo autor + 06 + regeneração) | D10 | Sim: tabela gerada, taxonomia do autor |
| P28 | 3.5, `main.tex:314`; 4.6, `main.tex:418` | Reformular as hipóteses da ablação (H₀: ΔF1 = 0; decide o IC) | Média | Média | Trivial | O pré-registro tem a forma criticada (`docs/preregistro_ablacao_sem_tail_2026-12-06.md:9`): manter a citação fiel e acrescentar a forma estatística | Não |
| P11 | 1.1, `main.tex:141`; 5, `main.tex:522` | "Sistema" → "classificador de pares", ou demonstração na base completa | Média | Média | Trivial (texto); alta (demonstração) | **D11**: o objetivo vem da proposta v3, que é a fonte de verdade dos objetivos | Sim: redação do objetivo |
| P65 + P67(a–c) + P68 | 5, `main.tex:526-530` | Contribuições assertivas e separadas das limitações; trabalhos futuros: negativos contrastivos de variante, agrupamento e transitividade, nova alocação amostral | Média | Média | Moderada | P67(d), a volta ao dicionário, depende de **D1** | Sim, para (d): escopo |
| P25 | 4.12, p. 41 | Ligar a Steiner et al. (2025), Peeters e Bizer (2023), Narayan et al. (2022) e Northcutt et al. (2021); reduzir a repetição de números | Média | Média | Moderada (as três primeiras estão no `.bib`, mas o que se atribui a elas tem de ser conferido); alta (Northcutt é referência nova) | Verificação (Parte 5c) | Sim: referência nova; afirmação atribuída a fonte |
| P31 | 2.4, `main.tex:201`; Introdução | Busca reprodutível (bases, strings, datas); ênfase no protocolo, e não na novidade do método | Média | Média | Moderada (ênfase); alta (busca) | O autor faz a busca; esta sessão não pode buscar nomes | Não, para a ênfase |

### Bloco 3: Depois da entrega (urgência baixa)

Vários itens são triviais e podem acompanhar um lote que já mexe na mesma linha (ver os lotes abaixo).

| ID | Onde | O que pede | Urgência | Criticidade | Complexidade | Depende de | Aval necessário |
|---|---|---|---|---|---|---|---|
| P36 | `main.tex:179, 312, 343, 526` | "Pós-estratificadas" → estimador estratificado (Horvitz–Thompson) | Baixa | Média (um estatístico da banca nota) | Trivial | Duas leituras: os estratos são *a priori* (estratificado), mas \(n_h\) é o realizado depois de excluir os 10 *incerto* (`scripts/harness_avaliacao.py:594-608`, `pesos_pos_estratificados`), o que dá um ajuste de não resposta. Decisão do autor | Não |
| P46 | 4.5, `main.tex:405-409` | ΔF1 com IC como principal; McNemar como complementar | Baixa | Média | Trivial | Coerente com o pré-registro (`configs/avaliacao.yaml`, P1: "McNemar exato … Efeito: ΔF1 ponderado com IC") | Não |
| P49 | 4.11, `main.tex:476` | O M4 reprova pelas trocas (5 > 3); o IC falha por 0,0002 | Baixa | Média | Trivial | — | Não |
| P39 | 3.2, `main.tex:262`; 3.5 | Os pesos da validação são uma aproximação (pool por âncoras) | Baixa | Média | Trivial | — | Não |
| P37 | 3.2, `main.tex:264` | Estratos mutuamente exclusivos | Baixa | Média | Trivial (fonte: `scripts/03_construcao_dataset.py:1523-1525`, com ordem de precedência texto idêntico > tamanho divergente com score ≥ 0,50 > faixa) | — | Não |
| P40 | 3.3, `main.tex:290` | Por que 64 amostras, e não log-probabilidades | Baixa | Média | Trivial | **D8**: o motivo (o ADR-0019 previa log-probabilidade, com a amostragem como reserva) e o **veto** (não descrever a plataforma por dentro) | Sim: veto |
| P42 | 3.3, `main.tex:288` | Justificar chamar de Cross-Encoder um decoder que responde A/B | Baixa | Média | Trivial | — | Não |
| P60 | 4.12 ou 4.13 | Revocação de ponta a ponta ≈ 0,86 (limite superior) | Baixa | Média | Trivial (produto de 0,913 por 0,938, os dois já publicados) | — | Sim: número derivado |
| P61 | 4.7, `main.tex:432`, ou 4.12 | A economia está na profundidade da blocagem (k = 10: 92,6%, 75 de 81, Tabela 3) | Baixa | Média | Trivial, **sem** "reduz pela metade": a contagem de pares em k = 10 não está em tabela | — | Sim: número |
| P13 | 3.4, `main.tex:303`; Tabela 3 (03) | IC de Wilson do recall (76/81 → [86,4%; 97,3%] [conferência]) | Baixa | Média | Moderada a alta (script 03 ou frase com número calculado; referência de Wilson nova) | P43 | Sim: número e referência |
| P33 | Resumo, `main.tex:104` | Definir TAIL e "fora da plataforma"; acrescentar "exploratório" | Baixa | Média | Trivial (reconferir 150 a 250 palavras) | — | Não |
| P35 | 1 | Pergunta de pesquisa explícita; frase de relevância aplicada | Baixa | Média | Trivial | — | Não |
| P34 | 1, `main.tex:135` | Mover o parágrafo da TAIL para 2.4 ou 3.2 | Baixa | Média | Moderada | Junto com P17 | Não |
| P52 | Todo | Ressalvas: "não equivale a afirmar equivalência" uma vez (4.13), com remissões; menos números por frase | Baixa | Média | Moderada (6 ocorrências; L5) | — | Não |
| P57 + P72 | Tabelas 12–17 e 24–25 | Versões "sem adjudicação" para um apêndice; Tabela 14 (redundante em parte) | Baixa | Média | Moderada (só mover `\input`; as tabelas não mudam) | Retoma o D8 de 07/12, não feito | Sim: estrutura |
| P4 | Novo apêndice | Casos-limite da regra de SKU | Baixa | Média | Moderada (a partir de `docs/protocolo_anotacao.md`, **só** produto × produto) | — | Sim: escopo (excluir as regras de produto × dicionário) |
| P63 + P64 | 2 | Diversificar a literatura; tirar a frase "autoderrotista" | Baixa | Média | Trivial (frase); alta (referências novas) | Verificação em fonte primária | Sim: referência nova |
| P43 + P71(c) | 3.5, 3.7, 5; `.bib` | Referências de GPTQ, AWQ, GGUF, TRL, MLX, mlx_lm, Wilson e do modelo GPT-6 Luna | Baixa | Média | Alta (verificação); alternativa trivial: retirar as menções a GPTQ, AWQ e GGUF | Verificação | Sim: referência nova |
| P45 | 4.5, `main.tex:405` | Frase sobre Holm ou Bonferroni | Baixa | Baixa | Trivial (o maior p das cinco comparações é \(3{,}16 \times 10^{-10}\), em `resultados/metricas/avaliacao_pxp_mcnemar.csv`; vezes 6 continua < 0,001) | — | Não |
| P47 | 4.9; tabelas da TAIL (`tab_tail_metricas.tex`, `tab_tail_mcnemar.tex`) | Definir "pares de sufixo" | Baixa | Baixa | Trivial (definição em `scripts/04_baselines.py:808-813`: prefixo comum ≥ 2 tokens e ≤ 1 token fora dele; o comentário diz "Definição do Claude, a confirmar pelo autor") | Confirmação do autor | Não |
| P38 | `main.tex:264, 440` | Unificar "tamanho divergente" e "dígito divergente" | Baixa | Baixa | Trivial no texto (as tabelas geradas dizem "dígito divergente") | — | Não, se o texto adotar o termo das tabelas |
| P41 | 3.3, `main.tex:292` | Tirar a frase dos < 1B da Metodologia (já está nos futuros, `main.tex:530`) | Baixa | Baixa | Trivial | — | Não |
| P44 | 3.7, `main.tex:325` | Quem aprovou o pré-registro; onde está; hash | Baixa | Baixa | Trivial ("aprovada pelo autor", `docs/preregistro_inferencia_local_2026-12-06.md:3`; o arquivo é versionado) | — | Não |
| P50 | Apêndice A, `main.tex:548` | Comentar a ausência de "composição" no prompt (o prompt é congelado e não muda) | Baixa | Baixa | Trivial | — | Não |
| P53 | `main.tex:262` | "os incerto" → "os pares *incerto*" | Baixa | Baixa | Trivial | — | Não |
| P56 | Figura 1, `main.tex:212-246` (TikZ escrito à mão) | Sem hifenização nas caixas | Baixa | Baixa | Trivial (`\hyphenpenalty=10000` ou `align=center` com texto ajustado) | — | Não |
| P71(a, b, d) | `referencias.bib` | "Acesso em" sem "Disponível em" (Cohen, Efron, McNemar, Jacob, Narayan, Papadakis, Robertson); `Lira, Humberto Nunes de` sai "d."; caixa do título de `wang2025` (`.bib:260`) | Baixa | Baixa | Trivial (forma; nenhum dado novo) | — | Não |
| P51 | Apêndice C, par 15 (gerado pelo 06 a partir do CSV de observações do autor) | "por que" → "porque", ou [sic] | Baixa | Baixa | Trivial a moderada (a observação é dado do autor; mudar o CSV regenera a tabela) | — | Sim: tabela gerada |
| P54 | Figura 3, p. 21 (script 02) | Rótulos limpos; anonimizar as redes (Rede A–H); só o triângulo inferior | Baixa | Baixa | Moderada | **D12**: anonimizar as redes (o texto cita "CE, Várias Unidades", `main.tex:351`) | Sim: figura gerada (02) |
| P55 | Figura 7, p. 34 (script 06) | Séries sobrepostas e legenda com 4 séries | Baixa | Baixa | Moderada | — | Sim: figura gerada (06) |
| P76 + P77 (A2, A3, A5, A6) | Defesa | Jogo da banca, segundo anotador relâmpago, demonstração de preços, ponto de operação | Baixa para o texto | — | Alta (A3, A5) | A3 e A6 **conflitam** com decisões registradas (Parte 5b) | Sim |

### Caminho sugerido de execução em lotes

O parecer pede as ações 1 a 7 e 11, mais A1 e A4, em 09/12, para enviar a versão corrigida em 10/12. O prazo informado pelo autor é 11/12. Recomendo mirar 10/12 nos lotes 1 a 3.

- **Lote 0: decisões, sem edição.** Responder às decisões **D1 a D12** da Parte 5. As que destravam mais são D1 (dicionário), D2 (IA), D3 (teste), D4 (capa e siglas), D5 (números novos por script) e D6 (sha do Hugging Face).
- **Lote 1: texto curto, sem número novo, só no `main.tex`.**
  - Itens: P17 (vínculos), P19 (IA), P18 (reescrita da contribuição, se D3 = não publicar), P26 e P68 (limitação do checkpoint), P27 (passo 1.400), P23a (categoria mais frequente), P29 (PR-AUC), P28 (hipóteses), P24 (frase sobre os lapsos e o nível da marca), P32 e P66 (frase do negócio), P11 (objetivo), P2 e P69 (capa).
  - Os triviais que vão junto: P56 (Figura 1), P53, P38, P37, P41, P44, P50, P45, P46, P49, P47 e P33.
  - Depois: compilar e auditar; ler como imagem as páginas 1, 2, 4, 8, 12 a 16, 33, 34, 41 e 44.
- **Lote 2: estrutura.** P16 (subseção e tabela de desvios, conforme D1) e P5 (lista de siglas). Depois: compilar e auditar (esperar o INFO `tabela-manual-com-numeros` da nova tabela e anotá-lo como exceção aprovada); ler os pré-textuais e a nova subseção; conferir o número de páginas.
- **Lote 3: fragilidade estatística só com números já publicados.** P20 e P21 em 4.13 (peso de 2.089 pela Tabela 1, 74%, 7 em 1.000 da Tabela 10, 80% da população), a frase de Neyman, P30 pela via do Apêndice C, P62 (composição do treino, com aval para a aritmética sobre o CSV), P61 (sem "metade") e P60. Depois: compilar, auditar e ler as páginas 27, 28, 33, 41 a 43.
- **Lote 4: scripts, só com aval e registro de descongelamento.**
  - Itens: P58 (A1: desempenho do Cross-Encoder por estrato na validação), o diagnóstico do par pesado (\(n_{\text{eff}}\), F1 contrafactual, ablação), P23b (dois eixos), P55 (Figura 7, script 06), P54 (Figura 3, script 02), P13 (Wilson, script 03) e P51.
  - Depois: regenerar; conferir que **nenhum número existente mudou**; registrar o descongelamento; rodar `make check`; compilar, auditar e ler as páginas das tabelas e figuras regeneradas.
- **Lote 5: Discussão e Considerações.** P25 (só com o que as fontes já verificadas sustentam), P65, P67 (a–c, e d conforme D1), P8, P31 (ênfase), P34 e P52. Depois: compilar, auditar e ler as Seções 4.12, 4.13 e 5.
- **Lote 6: referências.**
  - Primeiro P71 (a, b, d), que é só forma.
  - Depois as novas (P43, P63, Northcutt, Wilson), só quando o autor as verificar em fonte primária.
  - Depois: compilar e auditar (esperar zero `citacao-orfa`); ler a lista de referências.
- **Lote 7: depois da entrega.** P57 (extensão), P4 (apêndice de casos-limite) e P31 (busca); os itens de defesa (A2, A3, A5, A6) e a publicação do teste (A7), se aprovados.

### Ordem das verificações em cada lote

1. `make latex DOC=tcc_artigo`; procurar `Overfull`, `Underfull` e referências indefinidas no `main.log`.
2. `make auditar-tcc`: 0 ERRO; os mesmos 6 AVISO conhecidos; anotar qualquer INFO novo.
3. `make check`: obrigatório se o lote tocou script, config ou CSV (lote 4); recomendável no fim da rodada. Eram 2.479 testes em 07/12.
4. Ler como imagem as páginas alteradas (PyMuPDF, pois o `pdftoppm` não está instalado). Se o Resumo mudou, reconferir as 150 a 250 palavras, que o auditor mede.

---

## Parte 5. Perguntas e riscos

### (a) Perguntas do orientador que o autor precisa responder

| Pergunta (ID) | Resposta que o repositório sustenta | Fonte |
|---|---|---|
| A anuência da Dharma cobre a publicação do adaptador? (P10, P74) | Sim, segundo o registro de 07/12: a Dharma vetou o código de comunicação e "autorizou só o modelo (adaptador) no Hugging Face". Não há documento escrito no repositório. | `docs/memoria_claude/ocultacao-plataforma-veto-2026-12-07.md:11`; commit `608a2db` |
| Qual é a posição do ALTA sobre publicar o adaptador e o teste? (P10, P18, P74) | Registro do autor: "os dados são públicos; não é preciso autorização para … publicá-los" (C2, encerrada em 25/11). A nota mais antiga dizia "a conseguir". Não há confirmação da coordenação do ALTA. | `docs/pendencias_autor.md:39`; `docs/memoria_claude/pendencias-externas-parecer-tcc1.md:16` (histórica) |
| O pré-registro foi aprovado por quem? Onde está? (P44) | Pelo autor, em 06/12; arquivo versionado. O hash ou commit, o autor informa. | `docs/preregistro_inferencia_local_2026-12-06.md:3` |
| O adaptador publicado é o do passo 1.400? (P27) | O plano mandava publicar o checkpoint 1.400 (`ff90bf2b…`), nunca o 200. A ligação entre a revisão `c2e1033…` do Hugging Face e esse sha **não está registrada** no repositório. | `docs/plano_finalizacao_tcc_2026-12-07.md:53` (D42); `docs/preregistro_inferencia_local_2026-12-06.md:10`; `referencias.bib:388` |
| Os estratos são mutuamente exclusivos? (P37) | Sim. Cada par cai num só estrato, nesta ordem: texto idêntico, tamanho divergente com score ≥ 0,50, faixa de score. A soma dos \(N_h\) dá os 428.731 da Tabela 1. | `scripts/03_construcao_dataset.py:1515-1527`; `tab_composicao_teste_pxp.tex` |
| É o mesmo falso positivo nos três modelos? A ablação o acerta? (P59, A4) | **Sim**, nos dois casos [conferência]. Ver "Conferências" abaixo. | `resultados/metricas/avaliacao_pxp_por_estrato.csv:7,13,19`; predições em `resultados/predicoes/` |
| Por que os embeddings genéricos saíram? (P12) | Não há motivo registrado. A decisão P4 de 16/11 previa adicioná-los na T11, e o texto só diz "não foram avaliados". | `docs/memoria_claude/decisoes-harness-avaliacao-p1-p5.md:13`; `main.tex:310`. **Resposta do autor (D8)** |
| Por que não há PR-AUC no teste? (P29) | O pré-registro põe a PR-AUC na validação (P2) e define, para o teste, o relato por estrato, as métricas ponderadas e o McNemar (P1). O porquê não está escrito. | `configs/avaliacao.yaml` (comentários P1 e P2). **Resposta do autor (D8)** |
| Por que 64 amostras, e não log-probabilidades? (P40) | O ADR-0019 previa o score por log-probabilidade, com a amostragem como reserva; foi usada a reserva. A causa é do autor e precisa passar pelo veto. | `CLAUDE.md` (Maquinaria); `main.tex:290`. **Resposta do autor (D8)** |
| Que ferramentas de IA foram usadas e para quê? (P19, P73) | O texto já declara o uso de LLM na triagem da ordem de leitura (`main.tex:278`) e o Luna como gerador (`main.tex:280`). As ferramentas de escrita e de código, só o autor sabe. | **D2** |
| O par 9 (Choco Biscuit Garoto × Nestlé) é o mesmo produto? (P24) | A observação do próprio autor diz "Eu errei na anotação e o modelo acertou: as marcas são diferentes". O protocolo não define o nível da marca. | `tab_exemplos_erros_pxp.tex`, par 9; `docs/protocolo_anotacao.md:37, 70`. **D10** |
| "Por que o dicionário canônico saiu?" (P76, pergunta 11 da §13.5) | O motivo registrado no ADR-0023 é "por tempo". A frase que o parecer sugere ("um adaptador bem avaliado vale mais que dois mal avaliados") é outra justificativa; o autor escolhe qual dizer, coerente com o registro. | `docs/memoria_claude/decisoes-versao-final-07-12-e-corte-pxd-2026-12-06.md:19` |

### (b) Comentários que conflitam com decisão registrada ou com os dados

| # | Comentário | Conflita com | Recomendação |
|---|---|---|---|
| K1 | **C1 / P3 / P16 / P80**: declarar no texto a retirada do dicionário. **P67(d)**: "volta ao dicionário" nos trabalhos futuros | `CLAUDE.md`, "Fase final": produto × dicionário "não aparece, nem como análise de blocagem nem como trabalho futuro" (decisão do autor, 06/12; ADR-0023) | Declarar o corte **não reabre o escopo**: o TCC continua só produto × produto. Muda a regra de presença textual, que é do autor. **Opção A (recomendada):** uma linha na tabela de desvios ("subtarefa prevista: mapeamento ao dicionário; não executada; motivo; efeito: nenhum resultado de produto × dicionário é reportado"), sem análise; nos futuros, só se o autor quiser. É a prioridade nº 1 do orientador e foi notada por quem leu a proposta. **Opção B:** manter a regra e responder só na defesa, com o risco de o orientador reler isso como omissão. Se A, atualizar a frase do `CLAUDE.md` e anotar no ADR-0023 (pelo autor). |
| K2 | **P10 / P74**: confirmações **por escrito** da Dharma e do ALTA | `CLAUDE.md` e ADR-0021: "Não exigir autorização escrita"; pendências C1 e C2 encerradas | Quem pede é o orientador. O registro impede o assistente de exigir; não impede o autor de mandar um e-mail. A pendência "confirmação da Dharma (4 pontos) antes do push" já está aberta e pode cobrir o adaptador. A frase na 3.8 pode continuar dizendo "anuência". Decisão do autor (**D7**). |
| K3 | **I5 / P24**: chamar os pares 11 e 15 de "lapsos" e rever o 9. **I4 / P23b**: taxonomia em dois eixos | Rótulos de teste congelados; a classificação dos 18 erros é do autor (T9 em 7 pares) | Nenhum rótulo muda e nenhuma métrica é recalculada. O autor reclassifica, se quiser, como observação. Há uma inversão a notar: o autor já chama o par 9 de erro de anotação dele, enquanto o orientador sugere que o 9 pode estar certo e que os erros são o 11 e o 15. Definir o nível da marca na regra seria **critério novo**, proibido *ad hoc* (`CLAUDE.md`, passo 4): declarar como limitação do protocolo, não emendar a regra agora. |
| K4 | **I11 / P30**: sensibilidade ao limiar de 0,531 no teste | Decisão D2 de 07/12: não calcular no teste por ser *post hoc*; o pré-registro põe essa sensibilidade na validação (`configs/avaliacao.yaml`, P2) | O orientador pede que seja declarada como não pré-registrada, e nada será escolhido a partir dela. Isso é compatível com as salvaguardas. Via barata: dizer que os pares 10 e 14 têm scores acima de 0,531 (Apêndice C), sem métrica nova. Via completa: o 06 calcula, com aval. |
| K5 | **A3 / P9**: "segundo anotador relâmpago" | ADR-0005 e `docs/protocolo_anotacao.md:98`: "Não haverá segundo anotador"; os rótulos congelados | Seria uma análise *post hoc* nova, que pede decisão e nota no ADR-0005. Há uma ressalva de método: escolher os 10 pares em que o Cross-Encoder e o Luna erram juntos usa as saídas dos modelos para selecionar pares, de modo que o κ desse subconjunto é enviesado e não substitui o κ do teste. Os rótulos do teste não mudam. Não viola a regra de "nenhum LLM rotula" (o anotador é humano). Para depois da entrega, ou só na defesa. |
| K6 | **A6**: "ponto de operação com score = 64/64" | Limiar só a priori, escolhido na validação; nenhuma variante escolhida olhando o teste | Se entrar, só no slide, calculado na validação ou rotulado como *post hoc*. Nunca como resultado no texto. |
| K7 | **P8 e §13.5, pergunta 3**: "o argumento de hardware … deve ser o argumento principal" | ADR-0025: a troca foi por orientação do operador; o texto já admite isso (`main.tex:292`) | Pode-se dar mais peso à evidência local, mas sem reescrever a cronologia: o hardware foi verificado depois da escolha, não a motivou. |
| K8 | **C2 / P17**: vínculos, incluindo que a Dharma "recomendou o modelo-base e gerou os sintéticos" | Veto da Dharma (07/12) | O parágrafo pode repetir o que já está publicado (plataforma, orientação do operador, ferramenta de geração com o GPT-6 Luna). Não pode acrescentar detalhe de funcionamento interno. **Risco pré-existente, não levantado pelo parecer:** o texto traz "*tier* `h100-x1`" em `main.tex:374` e "Máquina `h100-x1`" no Apêndice B (`main.tex:582`), enquanto a regra 8 da nota de retomada inclui "tier" no veto. A revisão de 07/12 (§7.1) recolocou a H100 de 80 GB com a confirmação da Dharma; não está registrado se o rótulo do tier foi liberado. Conferir (**D13**). |
| K9 | **C3 / A7**: publicar o teste anotado | O teste não foi publicado como arquivo (`main.tex:335`); a decisão é do autor | Possível, já que os dados são públicos (pendência C2). Há um cuidado: o `anotacoes_amostra_cega.csv` já foi a um ramo remoto antigo (pendência B2, `docs/pendencias_autor.md:31`). Publicar ou não é **D3**. |
| K10 | **§13.4**: "custaria cerca de US$ 13" (Luna na população) e "0,3 kWh" | Decisão do autor: sem custo em dólar da **energia** | O US$ 13 é projeção do Luna, não da energia, e não está no texto; o 0,3 kWh é energia e não está em dólar. Os dois só servem para a defesa, se o autor quiser, derivados da Tabela 26 e de 4.11. Não vão para o texto sem aval. |
| K11 | **P4**: apêndice de casos-limite | Escopo: o protocolo ainda descreve produto × dicionário | Usar só a parte de produto × produto de `docs/protocolo_anotacao.md`. |

### (c) Comentários que dependem de conferência que não consegui fazer

| Item | Por que não conferi | Quem ou o quê resolve |
|---|---|---|
| A revisão `c2e1033…` do Hugging Face contém o adaptador `ff90bf2b…` (P27) | Exige abrir o Hugging Face; esta sessão não faz busca web com nome de projeto ou pessoa | O autor confere o sha no Hugging Face ou no registro de publicação (`~/tcc-publicacao/`) |
| O repositório público tem a *tag* v1.0.0 (§2, item 1) | A *tag* existe localmente (`git tag`); não consultei o remoto | O autor |
| Steiner et al. (2025) sustentam que "o ajuste fino … pode prejudicar a generalização para outros domínios" (I6) | Não há ficha para `steiner2025`; a referência consta como auditada (skill `verificacao-citacoes`), mas a afirmação nova não foi conferida | O autor, na fonte |
| Peeters e Bizer (2023) e Narayan et al. (2022) mostram LLMs grandes *zero-shot* "competitivos" (I6) | Não cotejado com as fichas nesta sessão | Fichas ou fonte primária |
| Referências novas: Northcutt et al. (2021), Fellegi e Sunter (1969), Christen (2012), AnyMatch, Jellyfish, Lu et al. (2024), Dettmers et al. (2022), Frantar et al. (2023), Lin et al. (2024), Kish (1965), Lohr, Wilson, GPTQ, AWQ, MLX e o modelo GPT-6 Luna | Regra desta sessão (sem busca web com nome de pessoa) e skill `verificacao-citacoes`. **Não verificadas.** O próprio parecer pede que o autor as confira. | O autor, em fonte primária |
| "A Garoto pertence ao grupo Nestlé" (I5) | Fato externo, sem fonte no repositório | O autor |
| Passar a blocagem de k = 20 para k = 10 "reduz o número de candidatos pela metade" (§7) | Nenhuma tabela ou CSV traz o número de pares em k = 10; só o recall (`recall_blocagem_pxp.csv`) | Contagem no script 03, se o autor quiser a frase com número |
| A Lei 9.279/1996 (arts. 10 e 12) e a Lei 9.609/1998 (§12, pergunta 2) | Questão jurídica, fora do repositório | O NIT/INOVA da UFPB, como o próprio parecer recomenda |
| "A SBC, a ACL e a maioria das editoras já exigem a declaração" (§12, pergunta 1) | Não verificado | Desnecessário para o texto |
| Se o curso exige declaração de IA, sumário e lista de siglas | O orientador vai confirmar com a coordenação | O orientador e a coordenação |
| Datas: 10/12 (parecer), 11/12 (autor), 14/12 (defesa no parecer), 18/12 (`docs/pendencias_autor.md:59`) | Divergência entre fontes | O autor fixa a data |

---

## Conferências feitas (o orientador recalculou; reproduzi)

Os itens marcados [conferência] vêm do script `/tmp/parecer/conferir.py`, que lê `dados/processados/teste_pxp.parquet` e as predições em `resultados/predicoes/`. **Não são fonte citável.**

| Afirmação do parecer | Resultado | Fonte |
|---|---|---|
| Pesos por estrato: 42.824, 2.089, 154, 26, 451 e 66 | **Confere**: \(N_h/n_h\) com os \(N_h\) e os pares finais da Tabela 1 | `latex/tcc_artigo/tabelas/tab_composicao_teste_pxp.tex` |
| P = 0,788, R = 0,913, F1 = 0,846 | **Confere** (0,7885; 0,9128; 0,8461) [conferência] | idem, e `resultados/metricas/avaliacao_pxp_ponderado.csv` |
| No estrato [0,50; 0,70), TP = 1 e FP = 1 no Cross-Encoder, no Qwen e no Luna | **Confere** | `resultados/metricas/avaliacao_pxp_por_estrato.csv`, linhas 7, 13 e 19 |
| É o mesmo par? | **Sim**: o falso positivo é o par 16 do Apêndice C ("Água Tônica com toque de Limão Siciliano FYs Lata 350ml" × "FYS TONICA LT 350ML"), classificado pelo autor como T3 | [conferência]; `tab_exemplos_erros_pxp.tex`, par 16 |
| F1 de 0,924, se o falso positivo fosse acerto; de 0,740, se o único positivo fosse errado | **Confere** (0,9241 e 0,7397) [conferência] | — |
| \(n_{\text{eff}}\) de Kish ≈ 21 | **Confere** (20,6 sobre 151 pares com y = 1 ou ŷ = 1) [conferência] | — |
| A ablação sem TAIL não comete o falso positivo pesado | **Sim**: score 0,796875, abaixo do limiar de 0,90625. Se o cometesse, o F1 dela seria 0,820, **abaixo** dos 0,846 do principal. O ΔF1 de +0,050 é, na prática, esse par. | [conferência]; `resultados/predicoes/ablacao_sem_tail/`; limiar em `docs/memoria_claude/ablacao-sem-tail-estado-2026-12-06.md` |
| 74% da massa ponderada de falsos positivos num par | **Confere** (2.088,65 de 2.807,46) [conferência], e já está no texto (`main.tex:508`) | — |
| 7 positivos em 1.000 no estrato < 0,50 da validação; cerca de 2.400 na população | **Confere** (7/1.000 × 342.588 ≈ 2.398) | `resultados/metricas/validacao_pxp_por_estrato.csv`; Tabela 10 |
| k = 10: recall de 92,6% (75 de 81) | **Confere** | `resultados/metricas/recall_blocagem_pxp.csv`; Tabela 3 |
| IC de Wilson de 76/81 ≈ [86%; 97%] | **Confere** ([86,4%; 97,3%]) [conferência] | — |
| 95,7% dos negativos de treino só diferem no tamanho; 895 negativos reais; 93,8% dos positivos são perturbações ou variantes sintéticas; 1.239 positivos reais | **Confere**: (8.200 + 11.879)/20.974; (6.000 + 11.719 + 1.139)/20.097; 1.079 + 160 | `resultados/metricas/treino_pxp_resumo.csv`; `main.tex:274-282` |
| Holm ou Bonferroni (6 comparações) mantêm p < 0,001 | **Confere**: o maior p das cinco comparações significativas é \(3{,}16 \times 10^{-10}\); vezes 6, cerca de \(1{,}9 \times 10^{-9}\) | `resultados/metricas/avaliacao_pxp_mcnemar.csv` |
| Na Tabela 12, TP = FP = FN = 0 no estrato < 0,50, de modo que a sensibilidade "sem < 0,50" é nula | **Confere**: os F1 pontuais da Tabela 14 são idênticos com e sem o estrato, para todos os métodos (os IC mudam, por reamostragem) | PDF p. 27; `avaliacao_pxp_por_estrato.csv:3,9,15` |
| A Figura 1 tem hifenização; a Figura 7 anuncia 4 séries e mostra 2; a capa tem número de página | **Confere** | PDF p. 1, 8 e 34, lidos como imagem |
| O Apêndice C traz "por que o sabor difere" | **Confere** (par 15) | `tab_exemplos_erros_pxp.tex` |
| O modelo do orientador prevê sumário? | **Não** (nem lista de siglas, natureza do trabalho ou cidade) | `modelo-academico/latex/tcc_artigo/main.tex` |

---

## Decisões do autor (D1 a D13)

| ID | Decisão |
|---|---|
| **D1** | C1: o texto pode nomear a retirada do dicionário (uma linha na tabela de desvios)? E nos trabalhos futuros? (K1) |
| **D2** | C4: quais ferramentas de IA, para quê, e onde entra a declaração (seção antes das Referências ou nota na Metodologia)? |
| **D3** | C3: publicar o teste anotado no Hugging Face ou reescrever a 1ª contribuição? |
| **D4** | Capa (natureza do trabalho, cidade, ano, sem número) e lista de siglas: seguir o parecer, contra o modelo? Qual é a fórmula exata da natureza do trabalho? |
| **D5** | Autorizar números novos por script, com descongelamento: A1 (validação por estrato do Cross-Encoder), \(n_{\text{eff}}\), F1 contrafactual e "a ablação é um par"? Ou só o texto com os números já publicados? |
| **D6** | Confirmar que a revisão `c2e1033…` do Hugging Face tem o sha `ff90bf2b…` (passo 1.400) |
| **D7** | Confirmações por escrito da Dharma e do ALTA (K2) |
| **D8** | Motivos: por que não embeddings; por que não PR-AUC no teste; por que 64 amostras e não log-probabilidades (com o veto em mente) |
| **D9** | Sensibilidade ao limiar de 0,531 no teste: pela via do Apêndice C (sem métrica nova) ou por métrica no 06? (K4) |
| **D10** | Taxonomia: reclassificar os pares 11 e 15 como lapsos, rever o 9, dois eixos? (K3) |
| **D11** | Objetivo geral: trocar "sistema" por "classificador de pares"? (O objetivo vem da proposta v3.) |
| **D12** | Figura 3: anonimizar as redes (Rede A–H)? |
| **D13** | O rótulo "*tier* `h100-x1`" (3.3, 4.2 e Apêndice B) está liberado pela Dharma? (K8) |

---

**Qual lote devo aplicar primeiro?**
