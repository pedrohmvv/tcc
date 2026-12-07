# Linguagem acadêmica

Consolidado e adaptado de `references/portugues-academico/` do plugin de origem, para um TCC **concluído** (relato do que foi feito). O guia do projeto, `docs/guia_escrita_cientifica.md`, vale em conflito.

## 1. Registro

- **Impessoalidade.** O texto atual não usa 1ª pessoa; manter. Formas: passiva sintética ("Coletaram-se os dados", "Adotou-se"), sujeito impessoal ("Observa-se que"), substantivação ("Na análise dos erros"). Cuidar da concordância na passiva sintética: o sujeito vem depois ("Treinaram-se três modelos").
- **Objetividade.** Dado concreto em vez de adjetivo: "F1 de 0,846 [IC 95%: 0,678; 0,957]", não "bom desempenho". Cortar "muito", "bastante", "claramente", "obviamente".
- **Parágrafo (TED).** Tópico, evidência, desfecho. Em geral 3 ou mais frases; parágrafo de uma frase deve ter motivo.
- **Frases.** Sujeito e verbo próximos; evitar mais de ~40 palavras e encadeamento de mais de duas subordinadas. Se a frase precisa de releitura, quebrar.

## 2. Tempo verbal por seção (relato concluído)

| Seção | Tempo dominante |
|---|---|
| Resumo / Abstract | Pretérito perfeito, passiva sintética |
| Introdução | Presente (contexto e problema) + pretérito (o que o trabalho fez) |
| Revisão de literatura | Presente (autores e conceitos); pretérito para fato histórico datado |
| Objetivos | Infinitivo ("Avaliar...", "Comparar...") |
| Metodologia | Pretérito perfeito, passiva sintética ("Construiu-se", "Foi adotado") |
| Resultados | Pretérito perfeito para o achado; presente para ler tabela ("A Tabela 5 mostra") |
| Discussão | Presente (interpretação) + pretérito (comparação com o observado) |
| Considerações finais | Pretérito (o que se fez) + presente (o que se conclui) |

### Resíduos de proposta (o erro mais provável nesta fase)

O texto nasceu como proposta. Trocar a voz, não só o tempo:

| Proposta | Relato |
|---|---|
| "Este trabalho propõe investigar..." | "Este trabalho investigou..." / "avaliou..." |
| "a metodologia propõe construir..." | "a metodologia construiu..." / "Construiu-se..." |
| "Pretende-se contribuir..." | "O trabalho contribui..." (e dizer **com o quê**, com evidência) |
| "será treinado / serão avaliados" | "foi treinado / foram avaliados" |
| "Semana 13 absorverá atrasos" (cronograma) | Remover ou converter em relato de execução, se o autor decidir mantê-lo |
| "potencial de submissão a conferência" | Só se ainda for verdade; senão, cortar |
| Hipótese "parte da hipótese de que..." | Manter, e **fechar** na conclusão: confirmada, refutada ou inconclusiva, com a evidência |

O auditor lista `voz-de-proposta` por seção; "será" pode ser legítimo ("o limiar será o da validação" ao descrever regra), conferir.

## 3. Precisão e força da afirmação

Verbo proporcional à evidência. Tabela de referência:

| Evidência | Verbo adequado | Evitar |
|---|---|---|
| IC exclui zero e teste significativo, n adequado | "supera", "difere de forma estatisticamente significativa" | "prova", "comprova" |
| Diferença com IC que inclui zero | "não distinguível de", "empate estatístico" | "melhor", "pior", "tendência" sem ressalva |
| n pequeno (poucos positivos) | "sugere", "é compatível com", "não sustenta conclusão sobre" | generalizar |
| Só descrição de dados | "descreve", "caracteriza" | "demonstra" a hipótese |
| Resultado negativo | Relatar com o mesmo destaque do positivo | enterrar no meio de parágrafo |

Resultados nulos ou negativos (ablação empatada, transferência sem sinal) são achados, não falhas a esconder. Escrever o que se **pode** e o que **não se pode** concluir.

## 4. Português: erros frequentes

| Errado | Certo | Nota |
|---|---|---|
| a nível de | em nível de / no âmbito de | o auditor sinaliza |
| enquanto que | enquanto | |
| afim de | a fim de | |
| implica em | implica | "implicar" é transitivo direto |
| à partir de | a partir de | sem crase |
| à respeito | a respeito | sem crase |
| prefere X do que Y | prefere X a Y | |
| visa o objetivo | visa ao objetivo | "visar" com sentido de "ter por objetivo" pede "a" |
| obedecer as regras | obedecer às regras | |
| o mesmo (como pronome) | ele / isso | "mesmo" como pronome é desaconselhado |
| onde (sem lugar físico) | em que / no qual | "onde" só para lugar |
| haja vista os dados | (invariável) | "haja vista que" também aceito |
| faz dois anos / há dois anos | impessoal, singular | |
| a maioria dos pares foram | a maioria dos pares foi | coletivo, forma culta pede singular |
| 20% dos pares responderam | concorda com o complemento | "vinte por cento da base respondeu" |

Crase: só com "a" preposição + "a" artigo ou em locuções femininas (à medida que, à direita). Antes de verbo, de pronome demonstrativo ("a isso") e de palavra masculina, não.

Gerundismo ("vamos estar analisando") e "através de" no sentido de "por meio de" são evitáveis.

## 5. Conectivos

Variar sem exagerar. Por função: adição (além disso, ademais), oposição (contudo, todavia, no entanto, em contrapartida), causa (uma vez que, visto que, em razão de), consequência (portanto, por conseguinte, dessa forma), conclusão (em suma, em síntese), exemplificação (por exemplo, a saber). Texto carregado de conectivos soa artificial; um conectivo por parágrafo, em média, basta.

## 6. Termos técnicos e estrangeirismos

- **Definir na primeira ocorrência** (Entity Matching, Cross-Encoder, LoRA, SFT, blocagem, F1 ponderado, McNemar) e em **siglas** (forma extensa + sigla; lista de siglas do `main.tex` deve cobrir todas).
- **Um termo, uma forma**: "Cross-Encoder" (não ora "cross-encoder", ora "classificador de pares"), "zero-shot", "fine-tuning". Escolher e manter.
- Estrangeirismo não dicionarizado em itálico (`\textit{}`), consistentemente; nome próprio de modelo e de método sem itálico.
- Preferir o termo em português quando consolidado ("desempenho", não "performance"; "limiar", não "threshold"), e o inglês só quando o termo em português não existir ou for ambíguo, com a primeira ocorrência explicada.

## 7. Números e símbolos (PT-BR)

- Vírgula decimal: 0,846; `$p<0{,}001$`. Ponto de milhar consistente: 41.071 (ou espaço fino), mas **um só** padrão.
- Intervalo: `[0,678; 0,957]` (ponto e vírgula separa, porque a vírgula é decimal).
- Percentual: `92\%` (ou "92 %", mas um só padrão); sempre acompanhar de **n** quando for taxa de um subconjunto.
- Versão e nome de modelo mantêm ponto (Qwen3.5-2B, LLaMA 3.2): não é decimal.
- Tabelas geradas por script com ponto decimal exigem correção **no script** (02 ou 06), não no `.tex`. O auditor reporta `ponto-decimal`.
- Mesma grandeza, mesmo número de casas no texto inteiro; arredondar só na apresentação, nunca antes de testar.
- Número no texto = número na tabela. Divergência é bloqueante.

## 8. Clareza e economia

- Cortar abertura vazia ("É importante ressaltar que", "Vale destacar que") quando não há contraste real.
- Cada seção abre dizendo o que fará e fecha dizendo o que mostrou, em uma frase.
- Evitar repetir a mesma frase-resumo em resumo, introdução, discussão e conclusão; cada uma tem função distinta.
