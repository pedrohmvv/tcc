# Registro da reorganização do TCC — 2026-12-10

Reorganização de `latex/tcc_artigo/main.tex` (narrativa, posição de flutuantes e forma) **sem alterar conteúdo**. Plano, achados e perguntas: relatório da Fase 1 (`/tmp/tcc_rev/relatorio_fase1.md`, cópia no *store* do agente). Nada aqui é commitado pelo agente.

## Aval do autor (2026-12-10)

- Q-01: S1 (subseção da TAIL logo depois da Comparação Estatística).
- Q-02: "o mais recomendado para o fluxo do texto" = S2 (Blocagem antes da Construção) com a TR-01 exata.
- Q-05a: renumeração da 4.5 aceita. Q-05b: Tab. de Desvios depois do texto de 3.10 aceita como exceção.
- Lote A (P-01 a P-06) e Lote B: G-06, G-07, G-11, G-05, G-13, F-15, L-09, L-10.
- Q-22: o autor fará o commit de checkpoint incluindo os três arquivos já modificados (de 09/12). Até lá, o ponto de restauração do `main.tex` é o `HEAD` (`4a98866`, `main.tex` sem alteração) e o backup `latex/tcc_artigo/main.tex.bak_20261210_1217` (hash `8bb45be3…`, idêntico ao original; não ignorado pelo git, não commitar).
- Sem resposta, mantidos: Fig. 1 (Q-03), Análise Exploratória em Resultados (Q-04), Tabs. de discordância por estrato no corpo (Q-06), comentário da L401 (Q-19). Fora do escopo: linguagem e repetições, scripts, `.bib` (Q-07 a Q-13, Q-20, Q-21).

## Ferramentas de verificação (fora do repositório, `/tmp/tcc_rev/`)

- `comparar.py` v2: preservação do conteúdo contra a base original (`base.json`, hash de texto `c57ea92c4d78da3b`) e contra o estado anterior; aprovações por texto exato em JSON. Autoteste 15/15.
- `validar.py ID ANTERIOR`: compila em cópia com SyncTeX, inventário de flutuantes, log, os dois comparadores, `diff -u`, mapa de rótulos, remissões de posição, igualdade com o PDF do `make latex`, `make auditar-tcc` e brancos.
- Linha de base (`val/00_base`): 64 páginas; 18 flutuantes fora da subseção; log sem Overfull, indefinidas ou múltiplas; `make auditar-tcc` 0 ERRO, 11 AVISO, 11 INFO.

## Átomos

| # | IDs | Mudança | Páginas (antes) | Compilação | Validação | Veredito |
|---|---|---|---|---|---|---|
| 01 | N-04, S1 | Subseção da TAIL (`sec:res-tail`, com `tab_tail_metricas` e `tab_tail_mcnemar`) movida inteira para antes de `sec:res-ablacao`. Diff +10 −10, só movimento. | p42–45 | `make latex` 0; 64 p.; log sem indefinidas/múltiplas/Overfull | subagente novo; comparador 0 (base) e 0 (anterior); auditoria 0 ERRO / 11 AVISO; tabelas 24–26 → 20–22, 20 → 23, 21–22 → 24–25, 23 → 26; remissões à TAIL passam a apontar para trás; deriva 18 → 16 (sem barreiras ainda) | APROVADA |
| 02 | N-01, S2, TR-01 | Subseção Blocagem (`sec:blocagem`, com `tab_recall_blocagem_pxp`) movida inteira para antes de `sec:construcao-dataset`; 1ª frase da Metodologia com a enumeração reordenada (TR-01, `substituicoes_aprovadas.json`). Diff +10 −10. A barreira antes da Construção (P-09) passou para o A1, porque `\FloatBarrier` exige o `placeins`, que entra no A1. | p11, p17–18 | `make latex` 0; 64 p. | subagente novo; comparador 0/0 (OK-aprovado só na TR-01); auditoria 0/11; Tab. recall 3 → 1, composição 1 → 2, kappa 2 → 3; seções 3.2 ↔ 3.4; remissões "adiante" verdadeiras; resíduo aceito: recall remete ao *pool* da 3.3; T1 cai no topo da 3.3 (p13), a corrigir no A1 | APROVADA |

| 03 | P-01 (A1), P-09 | `\usepackage{placeins}` no preâmbulo (linha aprovada); `\FloatBarrier` antes de `sec:construcao-dataset`, `sec:resultados` e `sec:consideracoes`. Diff +4 −0. | p12–24 | `make latex` 0; 65 p. | subagente novo; comparador 0/0 (OK-layout no preâmbulo); auditoria 0/11; nenhum rótulo renumerado; Tab. 1 volta à 3.2 (topo da p13; p12 com 24,5% de branco); Tab. 4 fica na Metodologia, após a 3.10 (exceção aceita; p22 com 42% de branco); nada da Metodologia cai na Seção 4 nem nada da Seção 4 nas Considerações; deriva 17 → 15; piora pontual: T6 da 4.1 para a 4.2 (corrigida pelo A2) | APROVADA |

| 04 | P-01 (A2) | `\FloatBarrier` antes de `sec:res-treino`, `sec:res-validacao` e `sec:res-teste`. Diff +3 −0. | p25–30 | `make latex` 0; 65 p. | subagente novo; comparador contra a base 0; contra o anterior o kit acusou FALHA de preâmbulo, falso positivo da ferramenta (ver nota); depois da correção, 0/0; auditoria 0/11; nenhum rótulo renumerado; derivas T6, T7, T8 e F3 (4.1 → 4.2) resolvidas; deriva 15 → 11; efeito colateral: p25 com 27% de branco (era 9%), porque as quatro tabelas e figuras da EDA não passam mais para a 4.2 | APROVADA |

| 05 | P-02 (4.4), P-01 (A3) | Na 4.4, `tab_resultados_teste_pxp` e `fig_f1_ic_pxp` passam para logo após o parágrafo "O Cross-Encoder obteve F1 ponderado de 0,846…" (movimentos aprovados); `\FloatBarrier` antes de `sec:res-comparacao`. Diff +4 −2 (o parágrafo "A vantagem…" aparece como movido, idêntico byte a byte). | p30–31 | `make latex` 0; 65 p. | subagente novo; comparador 0/0 (só os dois MOVIMENTO aprovados); auditoria 0/11; nenhum rótulo renumerado; Tab. 12 sobe da p31 para a p30, logo abaixo do parágrafo que a discute; todos os flutuantes da 4.4 antes do título da 4.5; deriva 11, sem piora; nenhum branco novo | APROVADA |

| 06 | P-03 (4.5), P-01 (A4) | Na 4.5, `tab_mcnemar_pxp` e `fig_delta_f1_pxp` passam para logo após o 2º parágrafo (movimentos aprovados); após o 3º ficam `tab_mcnemar_luna_zero_shot_pxp` e `tab_mcnemar_por_estrato_pxp`, nessa ordem; `\FloatBarrier` antes de `sec:res-tail` e `sec:res-ablacao`. Diff +7 −4 (o parágrafo do Luna aparece como movido, idêntico). | p34–41 | `make latex` 0; 66 p. | subagente novo; comparador 0/0; auditoria 0/11; renumeração aprovada (Q-05a): Luna 19 → 17, por estrato com 17 → 18, sem 18 → 19, e só esses; o PDF diz "Tabelas 18 e 19" no 1º parágrafo e "Tabela 17" no 3º; nenhuma outra citação a elas no PDF; deriva 11 → 3 (T4 aceita, F7, T27 nova 4.11 → 4.12); brancos novos: p39 0,42 e p40 0,26 (a Tab. 20 não cabe na p39), a tratar no A5 | APROVADA |

| 07 | P-04, P-05, P-01 (A5) | Na 4.6, `tab_tail_metricas` passa para logo após o 1º parágrafo; na 4.8, `fig_pipeline_progressivo_pxp` passa para logo após o 1º parágrafo (movimentos aprovados; ordem dos `\input` mantida); `\FloatBarrier` antes de `sec:res-pipeline`, `sec:res-erros`, `sec:res-composicao`, `sec:res-custo`, `sec:res-inferencia-local`, `sec:discussao` e `sec:res-ameacas` (16 barreiras no total). Diff +12 −3. | p38–51, p62–65 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; nenhum rótulo renumerado; F7 e T27 resolvidas; Tab. 20 e Fig. 7 na mesma página da 1ª citação; brancos de p39/p40 sumiram; remissões verdadeiras; achado: T29 (Apêndice B) cai sob o título do Apêndice C (p63). Conferência minha: a T29 já derivava B → C na base original (p62) e nos átomos 02 a 05 e só deixou de derivar no 06 por acaso de paginação, então não é regressão do átomo. A correção é o A6, já planejado (barreiras antes dos títulos dos Apêndices B e C), e coincide com a sugestão do validador | AJUSTAR → tratado no A6 |

| 08 | P-06, P-01 (A6) | Linha `\makeatletter…\@fptop…\@fpsep…\@fpbot…\makeatother` no preâmbulo (aprovada; flutuantes no topo das páginas só de flutuantes); `\FloatBarrier` antes de `ap:hiperparametros` e `ap:erros` (18 barreiras no total). Diff +3 −0. | p62–65 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11 (mesmos 11 avisos da base, por texto); nenhum rótulo renumerado; T29 de volta ao Apêndice B (p63); p62 com 49% de branco (fim do Ap. A e início do B; previsto); páginas só de flutuantes com os flutuantes no topo, sem sobreposição | APROVADA |

| 09 | G-06 (B1) | Linha `\makeatletter\def\UrlBigBreaks{}\def\UrlNoBreaks{\do\(\do\)\do\:}\makeatother` no preâmbulo (aprovada). Diff +1 −0. | p47, p57–61 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; 0 Overfull; linhas terminadas em "https:" 8 → 0; os 46 URLs são idênticos caractere a caractere antes e depois; deriva só T4; brancos iguais; ressalva: em 3 referências (Cohen p57, Narayan p59, OpenAI p59) o "<" do `abntex2cite` fica sozinho no fim da linha. Causa: o `<` é relação em modo matemático e admite quebra depois. Testei em cópia (`var/G06b`) a linha `\def\UrlLeft{<\nobreak}`: 0 "<" sozinhos, 0 Overfull, 65 p. Não aplicada: vai às pendências como G-06b | APROVADA |

| 10 | G-07 (B2) | `\hyphenation{VIEIRA}` no preâmbulo (aprovada). Diff +1 −0. | p21–22 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; nenhum rótulo renumerado; nenhuma ocorrência hifenizada do sobrenome no PDF (as 14 estão inteiras); só p21 e p22 mudaram (uma linha passa da p21 para a p22; a Fase 1 descrevera o sentido inverso, mas o resultado previsto se confirmou: p22 com 40% de branco, antes 42%); 0 Overfull e 0 Underfull; flutuantes nas mesmas páginas | APROVADA |

| 11 | G-11 (B3) | Linha `\setsecnumformat{\appendixname~\csname the#1\endcsname~--~}` logo após `\begin{apendicesenv}` (substituição exata aprovada, 2ª entrada de `substituicoes_aprovadas.json`). Diff +1 −0. | p61, p62, p64 | `make latex` 0; 65 p. | subagente novo; comparador contra a base 0; contra o anterior, FALHA falsa da ferramenta (ver nota 2), depois 0; auditoria 0/11; os títulos saem "APÊNDICE A – Template do Prompt", "APÊNDICE B – …" e "APÊNDICE C – …" (meia-risca, uma linha, dentro da margem); as 8 remissões "Apêndice A/B/C" iguais às de antes; p1–56 idênticas byte a byte; marcadores do PDF sem mudança (sem número, como as Seções 1 a 5); `ap:*` continuam A, B, C; inventário reconhece o formato novo, deriva só T4 | APROVADA |

| 12 | G-05 (B4) | Linha `\hypersetup{hidelinks}` no preâmbulo, logo após o `\hypersetup` existente (aprovada; linha própria para o comparador tratá-la como acréscimo). Diff +1 −0. | nenhuma (texto das 65 p. idêntico por hash) | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; 390 anotações de link antes e depois, com retângulos, tipos e destinos idênticos; borda de `[0 0 1]` para `[0 0 0]`; pixels coloridos na p5 de 1.656 para 0; título e autor no Info do PDF; deriva só T4; brancos iguais | APROVADA |

| 13 | G-13 (B5) | Linha `\hypersetup{pdfkeywords={…}}` no preâmbulo (aprovada) com o texto das palavras-chave do resumo, idêntico caractere a caractere (conferido por script). Diff +1 −0. | nenhuma (texto das 65 p. idêntico) | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; Keywords do PDF de vazio para o texto do resumo; título e autor iguais; 390 links ainda com borda zero; deriva só T4; brancos iguais | APROVADA |

| 14 | F-15 (B6) | Fig. 1 (TikZ): estilo `alta/.style={etapa, minimum height=2.4cm}` e `alta` nos nós `val`, `trn` e `tst` (quatro substituições exatas aprovadas, entradas 3 a 6). Diff +4 −3. | p11 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; medido a 200 dpi: as bordas da 2ª linha eram 1479/1504/1499 → 1655/1630/1635 px e agora são 1504 → 1693 px nas três; a 3ª linha também alinha; textos dentro das caixas, setas iguais; mesmas palavras no `pdftotext`; só a p11 mudou; conferi os recortes antes e depois (`val/14_B6/fig1_*.png`) | APROVADA |

| 15 | L-09 (B7) | `"validação", sem qualificação` → ` ``validação'', sem qualificação ` (substituição exata aprovada). Diff +1 −1, só os dois caracteres de aspas. | p14 | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; o PDF mostra “validação” com aspas curvas; não resta aspa reta no `main.tex` nem no PDF; só a p14 mudou, com a mesma quebra de linha | APROVADA |

| 16 | L-10 (B8) | `0,23 s` → `0,23~s` (4.12) e `0,2 s` → `0,2~s` (Considerações Finais), substituições exatas aprovadas. Diff +2 −2, um espaço por linha. | nenhuma visível (quebras iguais) | `make latex` 0; 65 p. | subagente novo; comparador 0/0; auditoria 0/11; não resta número + espaço comum + símbolo de unidade fora de comentários; deriva só T4; brancos iguais | APROVADA |

**Fim do Lote B (regressão do validador do átomo 16, conferida por mim no `resumo.json`):**
- **Preservação:** o comparador dá PRESERVADO contra a base e contra o fim do Lote A. Contra a base, as diferenças são todas aprovadas: 9 substituições, 6 movimentos e 6 linhas de preâmbulo.
- **Diff do fim do Lote A até agora:** 18 linhas. Reaplicar os diffs 09 a 16 em sequência reproduz o `main.tex` atual.
- **Flutuantes e rótulos:** os 37 flutuantes mantêm número, página, seção e página da 1ª citação, e nenhum aparece antes de ser citado. Os 77 rótulos estão idênticos.
- **Páginas que mudaram:** cada uma se explica por um átomo.

| Páginas | Átomo |
|---|---|
| p11 | B6 |
| p14 | B7 |
| p21–22 | B2 |
| p47 e p57–61 | B1 |
| p61, 62 e 64 | B3 |

- **Auditoria:** 0 ERRO e 11 AVISO, com o mesmo texto da base.
- **Log:** 0 Overfull, 0 Underfull, 0 referência indefinida e 0 rótulo definido mais de uma vez. Restam 2 avisos do pacote: `brazil` obsoleto no babel e `\settocpreprocessor` obsoleto no memoir.
- **Páginas:** 65. Deriva só da T4.
- **Brancos acima de 25%:** p22 (0,40), p25 (0,27), p41 (0,28), p62 (0,49) e p63 (0,27).

**Nota de ferramenta 2 (átomo 11):** o `comparar.py` desfazia as substituições aprovadas só no lado atual. Contra um anterior que já tinha a TR-01, ele a acusava assim que outro parágrafo mudasse. Correção: a mesma normalização vale para os dois lados, inclusive na contagem de números. O autoteste ganhou quatro casos novos (22/22). Rodei de novo os 11 átomos contra a base e contra o anterior: todos dão 0.

**Fim do Lote A (regressão do validador do átomo 08, conferida por mim):**
- **Páginas:** 64 na base, 64 no fim do Lote S, 65 agora. A p65 é a continuação da tabela longa do Apêndice C.
- **Preservação:** o comparador dá PRESERVADO contra a base e contra o fim do Lote S, com hash do texto `a232c39b…`, 171 parágrafos e 663 sentenças. As diferenças que ele aponta são todas aprovadas: uma substituição (TR-01), seis movimentos de `\input` (`movimentos_aprovados.json`) e duas linhas de preâmbulo.
- **Ordem dos títulos:** conferi à parte que os 38 títulos seguem a ordem da base com S1 e S2 aplicados, com os mesmos textos.
- **Derivas:** eram 18 na base e 17 no fim do Lote S. Agora resta só a T4 (3.9 → 3.10), a exceção aceita.
- **Renumeração do Lote A:** só as três tabelas da 4.5 (Q-05a) mudaram de número. Os outros 74 rótulos estão iguais aos de 02_S2.
- **Auditoria:** 0 ERRO e 11 AVISO, os mesmos da base.
- **Páginas com mais de 25% de branco:**

| Página | Branco | Causa |
|---|---|---|
| p22 | 42% | Fim da Seção 3; a Tab. 4 não cabe |
| p25 | 27% | Fim da 4.1 |
| p41 | 28% | Só a Tab. 22 |
| p62 | 49% | Início do Ap. B |
| p63 | 27% | Só a Tab. 29 |

- **Variante Z5 da Fase 1:** o resultado coincide com ela em páginas, derivas e posição de cada flutuante. A única diferença é a hifenização de "VIEIRA", que entra no B2.

**Nota de ferramenta (átomo 04):** o `comparar.py` cobrava da base original a linha de preâmbulo aprovada quando ela já estava no estado anterior, e acusava "linha removida" (o hash do texto era idêntico). Correção: as linhas aprovadas saem dos dois lados antes de comparar o preâmbulo. Três casos novos no autoteste (18/18 passam). Rodei de novo os comparadores dos átomos 01 a 04 contra a base e contra o anterior: todos dão 0.

**Fim do Lote S (regressão contra a base original, `val/02_S2`):** 64 páginas; log limpo; comparador PRESERVADO (171 parágrafos, 663 sentenças, 1.022 números; únicas diferenças: ordem e TR-01); auditoria 0 ERRO / 11 AVISO / 11 INFO; deriva 17 (eram 18), a tratar no Lote A. Pendência nova para o autor (N-22): na 3.5, o parágrafo "Ablação sem os dados da TAIL" vem antes de "Conjunto externo da TAIL", e nos Resultados a TAIL agora vem antes da Ablação. Trocar os dois parágrafos de lugar seria só movimento, mas não está no plano aprovado.

## Revisão final (Fase 3)

Os passes foram refeitos do zero sobre o PDF final, no build limpo de 65 páginas. O `main.tex` revisado tem SHA-256 `35481924…`, igual ao do repositório.
- **Passes 3.3, 3.4 e 3.5/3.6:** um subagente novo para cada (Claude Sonnet 5.5 high, somente leitura), sem acesso aos relatórios da Fase 1.
- **Passes 3.1 e 3.2:** feitos por mim.
- **Segunda opinião:** GPT-6.2 Sol high, que devolveu 14 pontos, todos conferidos e aceitos.
- O relatório completo, com o quadro antes/depois, está em `/tmp/tcc_rev/fase3/relatorio_fase3.md`, com cópia no *store* do agente.

**Preservação:**
- O comparador dá PRESERVADO contra o `base.json` do texto-base.
- O controle negativo, sem as aprovações, acusa só os itens aprovados (25 diagnósticos).
- A contagem bruta de linhas entre o `.bak` e o final mostra:
  - saíram só as 7 linhas de origem das substituições aprovadas;
  - entraram essas 7 na forma aprovada, mais 18 `\FloatBarrier`, 6 linhas de preâmbulo, o estilo `alta`, o `\setsecnumformat` e 4 linhas vazias;
  - o resto são as mesmas linhas, em outra ordem.
- `make auditar-tcc`: 0 ERRO, 11 AVISO e 11 INFO, os mesmos da base.

**Checklist de submissão:**
- O log não tem Overfull, Underfull, referência indefinida nem "multiply defined"; só 2 avisos de depreciação da classe.
- Não há marcador pendente nem "??", e nenhuma página está vazia.
- Os 37 flutuantes são citados e nenhum aparece antes da 1ª citação. 36 ficam na seção em que são declarados; a exceção é a T4, aceita.
- **Exceção:** G-08, Bloqueante do `.bib`, continua. A lista não imprime as letras de ano que o texto cita (2026a–d, s.d.a/b). O `.bbl` tem as letras em `\abntrefinfo`, e a causa fica a investigar.

**Saldo da Fase 1:**
- **Resolvidos (24 IDs):** N-01, N-04, N-13, N-14, N-18, P-01 a P-06, P-09, T-05, F-14, F-15, G-01, G-03, G-05, G-06, G-07, G-11, G-13, L-09 e L-10.
- **Com efeito colateral:** a N-01 deixou antecipação residual ("28.921 produtos" na 3.2); a G-06, o "<" isolado nas p57 e p59; a P-06, a folga dividida nas páginas só de flutuantes.
- **Aceitos:** N-06, P-08, P-11 e a exceção da T4.
- Os demais dependem do autor ou do script gerador.

**Achados novos, sem nada aplicado:**
- **O3-01:** = T-04, a legenda da T17 diz "contra cada método".
- **O3-02:** a nota da T22 diz "30 positivos" num recorte com 19.
- **O3-03:** a nota das T24 e T25 diz "acima do limiar", mas o código usa `>=`.
- **O3-04:** o Apêndice A diz que a pergunta está em inglês, mas ela está em português.
- **O3-05:** a Declaração de IA começa no pé da p56.
- **P3-01:** `\@fpsep{12pt plus 2pt}`, testado em cópia: mesmo texto por página e folga toda no fim.
- **G-06b:** `\UrlLeft{<\nobreak}`.
- **G3-05:** `~` antes de "bits" e "minutos".
- **Figuras:** F3-02, F3-03, F3-08, F3-09, F3-12 e F3-13, todas no script 06 ou 02.
- **N-22:** ordem dos parágrafos Ablação e TAIL na 3.5.

**Pendências de fechamento (autor):** o commit de checkpoint, que pela Q-22 inclui os três arquivos que já estavam modificados, e depois do commit apagar o `main.tex.bak_20261210_1217`. Atualizadas no fim da seção seguinte.

## Ajustes de forma depois da Fase 3 (átomos 17 a 21)

Aval do autor (2026-12-10): P3-01, G-06b, G3-05, N-22 e O3-05. Backup antes do primeiro: `latex/tcc_artigo/main.tex.bak_20261210_1335` (igual ao estado validado `val/16_B8`; não commitar). Mesmo fluxo da Fase 2: um átomo por vez, comparador contra a base e contra o anterior, e validação por um subagente novo (Claude Sonnet 5.5 high) antes do seguinte.

| # | IDs | Mudança | Páginas | Compilação | Validação | Veredito |
|---|---|---|---|---|---|---|
| 17 | N-22 | Na 3.5, o parágrafo "Conjunto externo da TAIL" passa para antes de "Ablação sem os dados da TAIL", na mesma ordem das 4.6 e 4.7. Diff +2 −2, só movimento (linhas idênticas). | p19 | `make latex` 0; 65 p. | comparador 0/0 (só OK-ordem); auditoria 0/11; nenhum dos dois parágrafos remete ao outro nem usa remissão de posição; só a p19 mudou; conferi a ordem no `txt/p-19.txt` | APROVADA |
| 18 | G3-05 | Espaço comum → `~` entre número e "bits" ou "minutos" em toda linha que não é comentário: 27 trocas em 19 linhas. A linha 133 ("de 256 bits", lista de siglas) entrou pelo mesmo critério; a 409 é comentário e ficou como estava. 10 substituições exatas novas em `substituicoes_aprovadas.json`. Diff +19 −19. | p17, p18, p42 | `make latex` 0; 65 p. | comparador 0/0; controle negativo sem as 10 entradas reprova exatamente os 19 parágrafos; desfazer as entradas no texto atual devolve o anterior byte a byte; "32 bits" (p18) e "12 minutos" (p42) agora na mesma linha; efeito colateral: "quanti-/zação" dividida entre a p17 e a p18 (conferido no txt) | APROVADA |
| 19 | P3-01 | Na linha 62, `\@fpsep{12pt plus 1fil}` → `\@fpsep{12pt plus 2pt}` (linha nova em `preambulo_aprovado.json`). Diff +1 −1, igual à variante `var/FPSEP`. | p26, p27, p36 (só espaço vertical) | `make latex` 0; 65 p. | comparador 0/0; texto das 65 p. igual palavra a palavra; pixels diferentes só nas p26, p27 e p36, idênticos à variante; os flutuantes ficam juntos no topo e a folga vai para o pé (vi a p27); brancos novos p27 0,28 e p36 0,35, a mesma folga em outro lugar | APROVADA |
| 20 | G-06b | Linha `\def\UrlLeft{<\nobreak}` no preâmbulo, depois da do `\UrlBigBreaks` (aprovada). Diff +1 −0, igual à variante `var/G06b`. | p57, p59 | `make latex` 0; 65 p. | comparador 0/0; linhas terminadas em "<": 3 → 0 (conferi no txt); conteúdo das referências idêntico sem espaços; nenhuma linha estoura a margem | APROVADA |
| 21 | O3-05 | `\needspace{8\baselineskip}` antes de `\section*{Declaração de Uso de Inteligência Artificial}`. Testado antes em cópia com 8 e 12 linhas (`var/O305_8`, `var/O305_12`), com o mesmo PDF. O comparador trata `\needspace` como layout, então não há entrada nova nos JSON e a prova é o diff bruto. Diff +1 −0. | p56–p62 (deslocamento) | `make latex` 0; 65 p. | comparador 0/0; a Declaração fica inteira no topo da p57, sem palavra dividida; referências com o mesmo conteúdo; ganho não previsto: o título do Apêndice A sai do pé da p61 para o topo da p62 (branco da p62: 0,49 → 0,35); p63–p65 iguais; vi a p57 | APROVADA |

**Regressão final (`/tmp/tcc_rev/fase4/`, build limpo; `main.tex` com SHA-256 `d318e377…`):**
- **Preservação:** o comparador dá PRESERVADO contra o `base.json`, sem aviso. A linha antiga do `\@fpsep` saiu do `preambulo_aprovado.json` porque não existe mais no texto (7 linhas aprovadas, 19 substituições, 6 movimentos). O controle sem aprovações acusa 64 diagnósticos, todos de itens aprovados:
  - 24 pares de parágrafo ausente/novo: os 6 da Fase 3 mais 18 do G3-05 (um dos 19 já estava entre os 6);
  - 8 movimentos: os 6 da Fase 3 mais 2 de parágrafos-âncora de tabela tocados pelo G3-05;
  - 7 linhas de preâmbulo (as 6 da Fase 3, com a do `\@fpsep` no valor novo, mais o `\UrlLeft`);
  - o mesmo diagnóstico de números da Fase 3.
- **Diff bruto do fim da Fase 3 até agora:** saíram 20 linhas e entraram 22, que são as 19 do G3-05, a linha 62 do P3-01, o `\UrlLeft` e o `\needspace`. O N-22 não aparece porque as linhas são as mesmas, em outra ordem.
- **Páginas e log:** 65 páginas; o texto do build com SyncTeX é igual ao do `make latex`; o log não tem Overfull, Underfull, referência indefinida nem "multiply defined", só os 2 avisos de depreciação de sempre.
- **Flutuantes:** deriva só na T4 (3.9 → 3.10, a exceção aceita), e nenhum flutuante aparece antes da 1ª citação.
- **Auditoria:** `make auditar-tcc` com 0 ERRO, 11 AVISO e 11 INFO.
- **Brancos acima de 25%:** p22 (0,40), p25 (0,26), p27 (0,28), p36 (0,35), p41 (0,28), p62 (0,35) e p63 (0,27).

**Achado novo, sem nada aplicado (autor, forma):** G3-05b, a palavra "quantização" dividida entre a p17 e a p18, efeito colateral do átomo 18. Uma saída seria `\brokenpenalty=10000` no preâmbulo, que impede quebra de página depois de linha hifenizada. Mas ela vale para o documento inteiro, pode repaginar outras páginas e não foi testada.

**Pendências de fechamento (autor, atualizadas):**
- O commit de checkpoint. Pela Q-22 ele inclui os três arquivos que já estavam modificados, e agora também este registro.
- Depois do commit, apagar os dois backups, `main.tex.bak_20261210_1217` e `main.tex.bak_20261210_1335`.

## Fechamento (átomos 22 a 39, 2026-12-10)

Objetivo: fechar os pontos em aberto para a entrega à banca, sem mudar número, resultado, referência, conclusão ou escopo (só produto × produto). Base de comparação: commit de checkpoint `57f4e03`. Quem editou não validou: cada bloco passou por validador novo (Sonnet 5.5) e o conjunto final por uma segunda opinião (GPT-6.2 Sol).

**Incidente (~15h35):** a máquina reiniciou e apagou `/tmp/tcc_rev` (kit de comparação, aprovações, provas). Reconstruído a partir do git, da cópia no store do agente e dos relatórios dos validadores (`LEIAME_reconstrucao.md`). A prova da reconstrução: os scripts 02 e 06 do checkpoint, rodados numa cópia isolada, regeneraram as 25 saídas idênticas byte a byte, e o tokenizador numérico reproduziu os números permitidos do átomo 29. Perdeu-se só o arquivo com os textos exatos aprovados na Fase A; as propostas foram refeitas (`propostas_redacao_v2.md`) e aplicadas pela regra "sem resposta vale a recomendada".

| # | Mudança | Onde | Validação |
|---|---|---|---|
| 22 | Capa: três linhas em caixa de título | `main.tex` (preâmbulo) | APROVADA |
| 23 | Letras de ano (2025a, 2025b) na lista de referências: `abntex2-alf-tcc.bst`, cópia do `abntex2-alf.bst` com `extra.label` | `main.tex`, `.bst` novo | APROVADA |
| 24 | `.bib`: `{s.d.}` → `{{[s.d.]}}` (2 entradas) e `howpublished={\url{}}` → `url` (5 entradas), URLs idênticas | `referencias.bib` | APROVADA |
| 25 | `\fonte` alinhada à esquerda (`\patchcmd`) | preâmbulo | APROVADA |
| 26 | Resumo e Abstract antes da Lista de Siglas | `main.tex` | APROVADA |
| 27 | Tabela 1 (script 03): cabeçalhos, `$k$`, colunas, Fonte e Nota | `scripts/03`, teste | APROVADA |
| 28 | EDA (script 02): formatador com vírgula, casas fixas, larguras, bins, dpi 300 | `scripts/02`, 7 gerados | APROVADA |
| 29 | Tabelas do 06: Fonte × Nota, itálico em termos estrangeiros, IC nas notas, alinhamento, traço, 30 → 19 positivos na nota da T22, "igual ou acima do limiar" | `scripts/06`, 16 gerados | APROVADA COM RESSALVAS |
| 30 | Figuras do 06: largura de 6,3 pol (fonte de 8 pt), 300 dpi, legenda acima nas Figs. 5 e 6, nível do IC lido da config, Fig. 4 por forma, Fig. 7 por cor de versão e ticks nos limiares; legenda do traço da T30 "--: sem observação" | `scripts/06`, 4 PNG, T30 | APROVADA COM RESSALVAS |
| 31 | T28: `$\Delta$F1 [IC 95\%]`, espaço de 6 pt, Fonte e Nota; T27: `\textit{baseline}` | `scripts/comparar_inferencia_local_pxp.py`, 2 gerados | APROVADA COM RESSALVAS |
| 32–35 | 16 trocas de texto aprovadas (Fig. 1, sigla CPU, PR-AUC por extenso, "semelhantes", "28.921 produtos distintos (descrição normalizada e loja)", "97,0%", "revocação", PR-AUC ponderada × sem pesos, "sinal de transferência" em quatro lugares, "abaixo do Qwen zero-shot e da maioria dos baselines lexicais", Abstract, Apêndice A, comentário da Seção 3.3) e 2 divisões do parágrafo "Poder e variação", sem mudar palavra | `main.tex` | APROVADA COM RESSALVAS |
| 36 | `\addlinespace[5pt]` na tabela de desvios **revertido**: estourava a página em 17 pt (Float too large). Ficou 2 pt | `main.tex` | revertido por achado do validador |
| 37 | Três `\FloatBarrier` removidos (antes de 4.5, 4.6 e 4.7): acabaram as páginas com 82% e 75% de branco; ficam 67 páginas e nenhuma com mais de ~35% de branco fora do fim de apêndice | `main.tex` | APROVADA COM RESSALVAS |
| 38 | G3-05b ("quanti-/zação" entre páginas): resolvido pelo reflow, nenhuma página termina em hífen | — | conferido |
| 39 | `AGENTS.md` §4: a tabela de desvios é digitada à mão | `AGENTS.md` | APROVADA |
| — | Abstract em página própria (`\newpage`), porque as Keywords caíam sozinhas na p. 3 | `main.tex` | conferido |

**Provas finais:** (1) `resultados/` e `dados/processados/`: 335 arquivos com o mesmo sha256 da base; (2) tokens numéricos de cada `.tex` gerado: só as diferenças registradas em `numeros_permitidos.json` (nível, réplicas e semente do IC nas notas, "30" → "19" na nota da T22, dígito do nome "L1" na nota da T28, o 1 e o 25 da nota do BM25 na T9); (3) comparador de conteúdo contra a base original: CONTEÚDO PRESERVADO, e o controle negativo (sem as aprovações novas) acusa 34 falhas; autoteste do comparador 37/37; (4) `make check`: 2494 testes, 1 pulado, igual à linha de base; (5) `make auditar-tcc`: 0 ERRO, 11 AVISO (os mesmos de antes) e 12 INFO; (6) log do LaTeX sem Overfull, Float too large nem referência indefinida.

**Descongelamentos do script 06 em `configs/congelamento_exportacao.json`:** duas entradas de 2026-12-10 (átomo 29 e átomo 30), ambas só de forma, sem cálculo.

**Pontos que ficam com o autor (nada aplicado, são de conteúdo ou de decisão):**
1. **Desenho amostral (a segunda opinião marcou como bloqueante; conferido no código):** o texto (Seções 2.3 e 3.3 do `main.tex`, linhas 246 e 343) diz que cada par tem probabilidade de inclusão conhecida, mas `scripts/03_construcao_dataset.py` registra `prob_inclusao` como nominal, porque a regra de "um par por produto" não é modelada (docstring de `sortear_pares_teste_pxp`). O texto não declara isso. Sugestão: dizer que o peso $N_h/n_h$ é de pós-estratificação, que a regra de um par por produto não foi modelada e que os intervalos devem ser lidos com essa restrição.
2. "Sem perda de acurácia" no pipeline progressivo (Considerações Finais e linhas 565 e 632): o limiar 0,90 poupa 0,8% das chamadas, com ΔF1 de −0,001 [−0,007; 0,005]; "sem diferença detectável de F1" é o que o dado sustenta.
3. Teto de revocação (linhas 326 e 650): os 93,8% valem para o conjunto de candidatos anotado (limite superior), não para a população.
4. Termos: "recall" ainda aparece 8 vezes (inclusive "recall da blocagem", nome próprio da métrica e do arquivo) e "falta de transferência" (linha 587) não recebeu o "sinal de". Uniformizar ou não.
5. Flutuantes distantes da primeira citação (T13 a 3 páginas, T14 a 4, T15 a 5, T18 a 6, T19 a 7, T21 a 4, T22 a 5) são o preço da remoção dos `\FloatBarrier`; a alternativa é restaurar os três e aceitar de volta as páginas quase vazias (p. 33 e p. 42).
6. O cabeçalho de `configs/template_prompt_pxp.yaml` ainda diz que "a pergunta" fica em inglês (o Apêndice A já está corrigido). Mudar o YAML altera o sha registrado no manifesto.
7. A T27 está a cerca de 20 páginas da primeira citação (já era assim).
8. G-12: em flutuantes estreitos a Fonte fica afastada do flutuante; a escrita da T1 às 14h43 (átomo 27) não ficou explicada; sugestões do átomo 28 (melhorias) não aplicadas.

**Pendências de fechamento (autor):** commit (incluir `abntex2-alf-tcc.bst` e `configs/congelamento_exportacao.json`); depois, apagar `latex/tcc_artigo/main.tex.bak_20261210_1358` e os backups antigos; `/tmp/tcc_rev/` pode ser apagado (cópia no store do agente).

### Desenho amostral do teste: ponto 1 resolvido (2026-12-10)

O texto dizia "probabilidade de inclusão conhecida", mas o sorteio (`scripts/03_construcao_dataset.py`, `sortear_pares_teste_pxp`) registra `prob_inclusao = alocados / pares do estrato`, nominal: a regra de um par por produto (conjunto `usados`) não é modelada. Quatro trocas de texto no `main.tex`, nenhum número, script ou resultado alterado:

1. Seção de métricas (Fundamentação): "pesa o inverso da sua probabilidade de inclusão nominal" (com referência à Seção 3.3).
2. Metodologia, "Teste": $N_h$ definido como o número de pares únicos da blocagem congelada no estrato; probabilidade de inclusão nominal (fração sorteada); a restrição de um par por produto não foi modelada; $N_h/n_h$ é um peso de pós-estratificação aproximado.
3. Ameaças, "Poder e variação": os pesos são nominais e o efeito dessa aproximação sobre estimativas e intervalos não foi medido.
4. Metodologia, "Limiar e métricas": a validação deixa de ser contrastada com "uma amostra estratificada com probabilidades de inclusão conhecidas" e passa a "uma amostra estratificada sorteada com esse fim".

Verificação: comparador (conteúdo preservado), compilação (67 páginas, sem aviso de layout), `make auditar-tcc` (0 ERRO, 11 AVISO) e validador independente (afirmações conferidas contra o código e os dados; a quarta troca saiu do apontamento dele).
