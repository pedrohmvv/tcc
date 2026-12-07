# Estrutura, coerência e profundidade

Adaptado dos capítulos-modelo de TCC (`tcc-abnt`) e do parecer em dimensões do plugin de origem, para um artigo-TCC `abntex2[article]` de Entity Matching. Complementa `docs/guia_escrita_cientifica.md`.

## 1. Esqueleto do texto final

**Base: o modelo do orientador, `modelo-academico/latex/tcc_artigo/`** (somente leitura, fora do git; copiar a forma, nunca o conteúdo, que é um exemplo de churn em telecom). Para o conteúdo, a base é o que está salvo no repositório e o plano cronológico `docs/base_cronologica_projeto_2026-12-07.md` (ver `CLAUDE.md`, "Fase final"). Esta revisão compara o `main.tex` com o modelo e leva cada divergência ao autor como decisão.

### Modelo do orientador × `main.tex` atual

| Modelo do orientador | `main.tex` atual | Divergência (decisão do autor) |
|---|---|---|
| Capa por `\titulo{brasão + UFPB/CCSA/Programa + título}`, `\autor{nome, e-mail, orientador}`, `\data{\today}`, `\maketitle` (`oneside`) | `\titulo` só com o título, `\instituicao`, `\preambulo`, `\orientador`, `\local`, `\data{2026}`, `\imprimirfolhaderosto` | Duas convenções de capa. Qual seguir? O brasão (`figuras/brasao_ufpb.png`) existe nos dois. O preâmbulo atual diz "Proposta de..." |
| Resumo e Abstract (IMRAD, 150–250 palavras, palavras-chave separadas por ponto) | Mesma forma | Conteúdo ainda de proposta, sem resultados numéricos |
| Introdução, com subseção Objetivos | "Introdução e Contextualização" (+ "Delimitação do escopo"), "Revisão de Literatura" e "Objetivos" (Geral e Específicos) como seções separadas | Objetivos pode virar subseção da Introdução, como no modelo |
| Fundamentação Teórica (técnicas, Métricas de Avaliação, Trabalhos Correlatos) | "Revisão de Literatura", seção única | Estruturar em fundamentos (Cross-Encoder, SFT/LoRA, métricas, McNemar) e trabalhos correlatos? |
| Metodologia: Coleta de Dados, Pré-processamento, Treinamento e Validação | Metodologia com 7 subseções (ground truth, formulação e modelo, blocagem, baselines e avaliação, pipeline progressivo, reprodutibilidade, caracterização da base) | Mais detalhada que o modelo, o que é legítimo. A "caracterização da base" corresponde à "Análise Exploratória" do modelo, que fica em Resultados: mover? |
| Resultados e Discussão: Análise Exploratória, Discussão dos Resultados | Resultados e Discussão com 10 subseções | Conferir que cada uma responde a um objetivo (matriz de rastreabilidade, §2) |
| Considerações Finais (retomada dos objetivos, contribuições, limitações, trabalhos futuros) | **Ausente** (só um bloco `dica` comentado) | Escrever; fecha a hipótese central |
| (não existe) | "Cronograma de Execução" | Seção de proposta: remover ou mover |
| (não existe) | "Justificativa e Contribuição Científica" (relevância, lacuna, hipótese, horizonte) | Seção de proposta: levar o conteúdo para a Introdução e as Considerações Finais |
| Trabalhos futuros dentro das Considerações Finais | "Trabalhos Futuros" como seção própria | Aceitável; sem reabrir o escopo cortado |
| `abntex2-alf`, `\bibliography{referencias}` | Igual | Sem divergência |

Os blocos `\begin{dica}` do modelo dão a orientação de redação de cada seção (resumo, introdução, resultados, considerações finais). Usá-los como guia e conferir que não restou nenhum ativo no PDF.

### Elementos e seções do texto final

Elementos pré-textuais (capa, folha de rosto, resumo, abstract, listas, sumário), textuais e pós-textuais (referências, apêndices). Em `[article]` as divisões são seções, não capítulos.

| Seção | Função | Pergunta de checagem |
|---|---|---|
| Introdução | Funil: contexto, problema, lacuna, o que o trabalho fez, objetivos, contribuição, organização | O leitor sabe, ao fim, **o que foi feito** (não só o que se pretendia)? A lacuna é sustentada por literatura? |
| Revisão de literatura | Posiciona o trabalho: EM clássico, PLMs/LLMs em EM, EM de produtos, português | Cada bloco termina dizendo o que falta que este trabalho cobre? Há diversidade de grupos? |
| Objetivos | Geral e específicos, mensuráveis | Cada específico tem método, resultado e conclusão correspondentes? |
| Metodologia | Dados, rótulos, partição, blocagem, modelo, baselines, avaliação, reprodutibilidade | Um leitor externo reproduziria? Está tudo no pretérito? |
| Resultados e discussão | Achados com interpretação e limites | Cada subseção responde a um objetivo? |
| Ameaças à validade | Interna, externa, de construto, de conclusão | Cada ameaça vem com o que foi feito para mitigar e o que ficou de fora? |
| Considerações finais | Fecha: recapitula, sintetiza, contribui, limita, aponta futuro | **Existe?** Responde à pergunta e à hipótese? |
| Trabalhos futuros | Próximos passos coerentes com o escopo atual | Algum item reabre o que o autor cortou do escopo? |
| Referências | Lista única, só o citado | `make auditar-tcc` limpo? |
| Apêndices | Material de suporte | Cada apêndice é citado no texto? |

### Herança da proposta (conferir em todo o arquivo)

O `main.tex` nasceu como proposta e ainda mantém partes dela. Para cada uma, decidir com o autor (remover, reescrever, mover):

- **Capa e preâmbulo** ("Proposta de Trabalho de Conclusão de Curso... disciplina Projeto em Ciência de Dados I").
- **Resumo e abstract** ainda em voz de proposta ("propõe investigar", "a metodologia propõe"), sem resultados numéricos.
- **Cronograma de Execução** (plano de 16 semanas) e a regra de "redação incremental": é relato de planejamento, não de resultado.
- **Justificativa e contribuição científica**, "hipótese central", "alinhamento com o horizonte de pesquisa": mover a contribuição para a introdução e a conclusão; a hipótese precisa de **veredito**.
- **Considerações finais**: no estado atual do arquivo há só um bloco comentado de dica, sem seção ativa. Conferir.
- **Marcadores** `[a definir: ...]` visíveis no texto e blocos "Dica ao autor" do template.
- **Escopo cortado**: nenhuma menção a produto × dicionário como fatia nem a adaptador por tipo de par (regra 4 do `SKILL.md`).

## 2. Rastreabilidade

Preencher a matriz e procurar linhas vazias. Linha vazia = objetivo sem resultado, resultado sem objetivo ou conclusão sem evidência.

| Objetivo específico | Onde o método o trata | Onde o resultado o mostra (tabela/figura) | Onde a conclusão o responde |
|---|---|---|---|
| (copiar do texto) | Seção | Tabela/Figura | Parágrafo |

Fazer o mesmo com a **hipótese central**: enunciada na introdução → testada em qual comparação → decidida onde.

## 3. Consistência interna

- **Números**: extrair os números do resumo, da introdução, dos resultados e da conclusão (Grep por percentuais, F1, n, p, IC) e cotejar entre si e com as tabelas geradas. O auditor não faz isto.
- **Termos e siglas**: mesma forma em todo o texto; sigla definida antes do uso e presente na lista.
- **Referências cruzadas**: "Seção X", "Tabela Y" apontam para o que dizem (o auditor pega só label inexistente, não label trocado).
- **Descrição vs. realidade**: o que a metodologia descreve (modelo-base, dados de treino, limiar, nº de pares de teste) é o que o código e os ADRs vigentes fizeram. Divergência: "texto ou ADR desatualizado".

## 4. Profundidade

### Ciclo por achado (cada subseção de resultados)

1. **Apresentar**: o número, na tabela/figura citada **antes** de aparecer.
2. **Interpretar**: o que significa para o problema (não repetir a tabela em prosa).
3. **Comparar**: com baselines do próprio trabalho e com a literatura (convergência **e** divergência).
4. **Qualificar**: incerteza (IC, McNemar, tamanho do teste, nº de positivos), sensibilidade (limiar, estrato).
5. **Limitar**: o que o achado **não** permite concluir.

Sinal de raso: sequência de "foi observado X. Foi observado Y." sem interpretação; discussão só de convergência; tabela sem comentário; resultado melhor sem dizer **por quê**.

### Perguntas por tema (o que uma banca de ciência de dados espera encontrar)

- **Conjunto de teste**: como foi sorteado/estratificado, por quem foi rotulado, que garantia há de que o treino não o contaminou (partição anti-vazamento, regra de rótulo). Tamanho e proporção de positivos, e o que isso faz com os ICs.
- **Confiabilidade do rótulo**: concordância (kappa) e seus limites (anotador único, intervalo do reteste, adjudicação). Não esconder o desvio de protocolo; descrevê-lo e dizer o efeito.
- **Limiar**: escolhido a priori, onde, em quantos positivos; fixado antes do teste.
- **Comparação justa**: baselines com a mesma entrada e o mesmo critério de decisão; zero-shot com o mesmo prompt/rótulo; referência externa só como inferência.
- **Estatística**: IC por bootstrap/pareado, McNemar, correção de comparações múltiplas, tamanho de efeito.
- **Análise de erro**: taxonomia dos erros, exemplos, e o que ela diz sobre o que o modelo aprendeu.
- **Custo e viabilidade**: tempo, hardware, inferência local, o que isso significa para o ALTA.
- **Generalização**: onde o resultado **não** deve ser extrapolado (outras redes, outro domínio, TAIL).

### Revisão de literatura

Posicionar, não listar. Cada subseção responde: o que se sabe, o que falta, onde este trabalho entra. Conferir diversidade de grupos, atualidade (EM com LLMs/SLMs recente), presença de EM em português, e que a "lacuna" apontada não é desmentida por um trabalho que o autor conhece.

### Metodologia reprodutível

Um estranho precisa achar: origem e tratamento dos dados, regras de match, anotação, partição e anti-vazamento, blocagem, construção do treino, modelo-base e `revision`, hiperparâmetros, seeds, limiar, métricas, testes, infraestrutura. O que ficou só em ADR ou `docs/` e é necessário para entender o texto entra no texto (ou em apêndice).

### Considerações finais

Cinco partes, em prosa, sem subseções: (1) pergunta e objetivos recapitulados; (2) síntese dos achados em 2–3 frases com os números-chave; (3) contribuição (teórica, metodológica, prática), proporcional ao que foi feito; (4) limitações, honestas e sem autoflagelação; (5) trabalhos futuros coerentes com o escopo. **Não é resumo do trabalho**: é avaliação de fechamento. Fecha a hipótese.

### Resumo e abstract

Contexto, objetivo, método, **resultados com números**, conclusão; parágrafo único; sem citação; escrito por último; abstract equivalente ao resumo. Os números do resumo têm de ser os da tabela principal.

## 5. Ameaças à validade

Conferir que o texto cobre, com mitigação e saldo, pelo menos:

- **Interna**: vazamento residual entre partições, dependência de hiperparâmetros escolhidos na validação, seeds.
- **De construto**: o rótulo (SKU: marca, variante, tamanho) mede o que se quer medir; regras de anotação; casos ambíguos.
- **Externa**: uma região, algumas redes, um período; domínio TAIL como exploratório e sem generalização.
- **De conclusão**: tamanho do teste, poucos positivos em estratos, comparações múltiplas.

Ameaça listada sem consequência para a conclusão é enfeite; ameaça relevante omitida é achado **Importante**.
