# Prompt da revisão final antes do envio (2026-12-07)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão nova do Claude Code aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`, HEAD `583cb15` ou posterior, árvore limpa). A sessão não vê as anteriores.

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Esta sessão não vê as anteriores: tudo de que precisa está nos arquivos citados. O objetivo é uma **leitura final completa do TCC, como se fosse a banca e o orientador, que deixe o PDF pronto para envio**. O produto desta sessão é um **relatório**; só se edita o texto depois do meu aval (CLAUDE.md, "Fase final").

**Regras**
- Não abra `.env`, `test.py` nem `~/.dharma/`. Não faça push, não treine, não chame plataforma nem API paga. Nenhuma busca web com nome de projeto, de pessoa ou de empresa.
- Não edite `main.tex`, `referencias.bib`, tabelas, scripts nem configs. Comite só o relatório.
- Nenhum número de memória: cada número se confere contra tabela gerada, CSV em `resultados/` ou registro em `docs/`. Referência só com fonte primária; o que não conseguir verificar vira "não verificado", nunca suposição.
- Rótulos de teste e validação congelados. A classificação dos 18 erros é do autor.
- Os ADRs existem só no disco e o texto não os cita.

**Skills (carregue cada uma antes do passo em que se aplica)**

| Skill | Passo |
|---|---|
| `revisao-tcc` | Condutora da revisão (referências, estrutura, profundidade, linguagem, formatação, simulação de banca). Use também `make auditar-tcc`. |
| `abnt-latex` | Formatação abntex2, tabelas, figuras, resumo, capa, referências. |
| `verificacao-citacoes` | Conferir cada `\cite` e cada entrada nova do `.bib` contra a ficha ou a fonte primária. |
| `avaliacao-baselines` | Métricas, McNemar, limiar, ablação, comparação com o Luna: o texto afirma só o que o teste sustenta. |
| `dominio-entity-matching` | Terminologia (blocagem, cross-encoder, SKU, recall, ponderação) e coerência conceitual. |
| `protocolo-anotacao-em` | Regra de SKU, `incerto`, reteste, adjudicação, os 18 erros e T9. |
| `reprodutibilidade-ml` | Seeds, congelamentos, shas, o que o texto diz ser reprodutível. |
| `maquinaria-dharma-ai` | Só para conferir o que o texto afirma da plataforma, do treino e da inferência. |
| `escrita-tcc-resultados` | Só na etapa seguinte (aplicar as correções aprovadas), não nesta. |

**Referência de estrutura, formatação, linguagem e profundidade: o modelo do orientador**
`modelo-academico/latex/tcc_artigo/` (`main.tex`, `referencias.bib`, `tabelas/`, `figuras/`). Somente leitura. **Copie a forma, nunca o conteúdo** (o exemplo dele é de churn em telecom, com dados fictícios). Leia-o inteiro, incluindo os blocos `\begin{dica}`, antes de revisar, e compare com `latex/tcc_artigo/main.tex` e mapeie divergências em quatro eixos:
1. **Estrutura:** capa, pré-textuais (sem sumário nem listas), Introdução com Objetivos, Fundamentação Teórica (técnicas, Métricas, Trabalhos Correlatos), Metodologia (Coleta, Pré-processamento, Treinamento e Validação), Resultados e Discussão (Análise Exploratória, Discussão), Considerações Finais (objetivos retomados, contribuições, limitações, trabalhos futuros), Referências, Apêndices. Cada seção cumpre o que a dica do modelo pede? Divergência justificada (por exemplo, "Inferência local e quantização") ou lacuna?
2. **Formatação:** preâmbulo e pacotes, formato da capa, fontes e legendas de tabelas e figuras (padrão do modelo), `\fonte`, numeração, citações (`abntex2cite`), referências (`abntex2-alf`), margens, espaçamento, resumo e abstract. Compare lado a lado.
3. **Linguagem:** voz impessoal, registro do modelo, siglas no primeiro uso, parágrafos com ideia única, sem primeira pessoa fora do Apêndice C, sem informalidade, sem "pioneiro", "inédito" nem "não existe".
4. **Profundidade técnica:** o nível de detalhe e de justificativa por seção em relação ao do modelo: o que está raso, o que está excessivo (cabe em apêndice) e o que a banca cobraria.

**Leitura em quatro passes**

*Passe 1, o PDF como imagem (ninguém fez isso ainda).* Compile (`make latex DOC=tcc_artigo`), converta as páginas em PNG (por exemplo `pdftoppm -r 80 -png`, num diretório do scratchpad) e **leia cada página como imagem** com a ferramenta de leitura. Procure: capa, p. 2 (Resumo e Abstract), tabelas cortadas ou fora da margem, `longtable` quebrando mal, figuras ilegíveis, legendas longe do float, páginas quase vazias, caracteres quebrados, referências com formatação estranha (maiúsculas, "et al.", autor com "d."), numeração de seções. Liste por página.

*Passe 2, a leitura do texto, seção por seção, na ordem do documento.* Para cada seção: (a) cumpre o papel que o modelo dá a ela? (b) todo número tem fonte e bate (confira **todos** os números do Resumo, Abstract, Introdução, Discussão e Considerações contra as tabelas e CSV, e uma amostra aleatória de 15 números de Metodologia e Resultados); (c) toda afirmação sobre método, dado ou referência é sustentada pelo repositório ou pela ficha; (d) coerência entre as seções (objetivos × resultados × limitações; o veredito sobre o Luna é a mesma fórmula em todos os lugares: "0,846 [0,678; 0,957]; sem diferença detectável (Δ 0,002 [−0,041; 0,045]); não equivale a afirmar equivalência"); (e) promessa não cumprida, resíduo de proposta, menção a produto × dicionário, `cod_padrao`, ADR, "Será", marcador pendente.

*Passe 3, a banca.* Simule as perguntas mais duras e diga, para cada uma, se o texto já responde, onde, e o que falta: teste de 290 pares e IC largo; empate com o Luna; sete pares T9 (só limitação); o gerador dos sintéticos ser o mesmo Luna; vazamento (23 de 81 na validação, 8 de 290 com cosseno ≥ 0,9 no teste); reteste a 39 minutos e um só anotador; TAIL exploratória (30 positivos, outro domínio); custo só a preço de lista; a lacuna na literatura frente ao STEPMatch; escolha do Qwen3.5-2B; quantização M8 aceitável e M4 não; por que não Bi-Encoder; por que o limiar 0,890625.

*Passe 4, prontidão de envio.* Metadados do PDF; data da capa; nenhum marcador, `TODO` ou comentário que apareça no PDF; nenhum e-mail, token, caminho pessoal, host ou nome de colega no texto; `make auditar-tcc` com 0 ERRO; `make check` verde; greps de `ADR-`, `dicion`, `\[a `, `VERIFICAR`, `Proposta`, `Será`, `inédit`, `pioneir`; todo `\cite` resolve; toda tabela e figura tem `\label`, `\fonte` e é citada no corpo; Apêndices A e B batem com `configs/template_prompt_pxp.yaml` e `configs/finetuning_pxp.yaml`.

**Já conhecido e aceito (não reporte de novo, a menos que tenha piorado)**
Autor `lira2026tail` imprime "H. N. d."; `paszke2019`, Vaswani, Hu e Wei sem `pages`; a frase de publicação (Hugging Face, Zenodo) está só em comentário até a publicação existir; nome "TRL" na Metodologia sem referência; MLX, `mlx_lm` e `powermetrics` sem referência; Apêndice C com as observações do autor em primeira pessoa, transcritas; entrada do Luna com `s.d.`; adiados: confrontar os 7 pares T9 com os erros do Luna, e os números da EDA do M8 só pelo CSV. Já aplicados e fora do escopo: B1 e B2 da F6, a fórmula do veredito, I2 a I13, D6, M3, M8, M9.

**Saída**
Um relatório em `docs/relatorio_revisao_final_2026-12-07.md`, com:
1. Resumo: quantos achados por prioridade (**bloqueante** = não pode ir ao orientador; **importante**; **menor**) e um veredito honesto: "pronto para enviar", "pronto após os bloqueantes" ou "não pronto".
2. Tabela de divergências em relação ao modelo do orientador (estrutura, formatação, linguagem, profundidade), cada uma marcada como justificada, a corrigir ou decisão do autor.
3. Os achados dos quatro passes, numerados, cada um com página ou linha do `main.tex`, o trecho, a fonte conferida e a correção sugerida (sem aplicá-la).
4. A lista do que o autor precisa decidir, e a do que não foi verificado.
5. Um **prompt pronto de aplicação** para a etapa seguinte: apenas as correções que, em sua opinião, o autor deve aprovar, em ordem de prioridade, com o que não pode mudar (nenhum número, nenhuma tabela gerada).
Comite só o relatório (mensagem terminada em `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`). Não faça mais nada.
