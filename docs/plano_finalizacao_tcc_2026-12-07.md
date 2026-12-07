# Plano de finalização do TCC (2026-12-07)

> Aprovado pelo autor em 2026-12-07. Plano de trabalho, não é texto do TCC. Fontes de verdade: `CLAUDE.md` (Fase final), `docs/base_cronologica_projeto_2026-12-07.md` (aprovada em 07/12; [R] e [S] se reconferem na fonte primária antes de ir ao texto), modelo do orientador (`modelo-academico/latex/tcc_artigo/`) e as skills `escrita-tcc-resultados` e `revisao-tcc`.
> Regras do dia: nenhum número de memória; referência só com fonte primária e ok do autor; tabela e figura só geradas por script; marcador pendente nunca visível no PDF; o Claude não commita nem faz push; o Claude não abre `.env`, `test.py` nem `~/.dharma/`; não se treina nem se submete job.

## 1. Registro de decisões

Todas de 2026-12-07 e do autor, salvo indicação.

| # | Decisão | Justificativa |
|---|---|---|
| D01 | Base cronológica aprovada | Mapa do texto |
| D02 | Triagem dos 46 achados aceita (22 críticos, 10 do autor ou orientador, 14 paralelos) | Inventário |
| D03 | Corrigir o regex de marcador do auditor (`[a confirmar…]`, `[a levantar…]`), com teste | Sem isso "zero ERRO" não garante nada |
| D04 | ADR-0023 reescrito com corte **total** de p×d (nem como trabalho futuro); edição só com aval | O rascunho de 01/12 contradiz a decisão de 06/12 |
| D05 | Eliminar Cronograma e Justificativa; relevância e lacuna vão à Introdução e às Considerações Finais; emenda da RF1 da spec 005 | Seguir o modelo do orientador |
| D06 | 18 erros do LoRA: o Claude prepara a leitura e propõe a taxonomia antes; o autor classifica; plano B é reescrever o objetivo | Sustentar a análise de erro |
| D07 | Capa na forma do modelo (brasão, `\titulo`, `\maketitle`) com o conteúdo do curso; sem preâmbulo | Seguir o modelo |
| D08 | Fase 0 (backup e commit seletivo) antes de editar o `main.tex`; o Claude lista, o autor commita | Nada só no disco |
| D09 | Defesa sem data, limite 18/12 (pior caso) | Âncora |
| D10 | Versão completa ao orientador hoje até 12h; o autor afirma que cabe (a estimativa de 12–13 h do Claude fica como risco) | Retorno em 09/12 |
| D11 | Capacidade: 10 h ou mais | Dimensionamento |
| D12 | Retorno do orientador em 09/12, uma rodada de correções | Calendário |
| D13 | Script 02: EDA só do PDV e vírgula decimal; `tab_recall_blocagem` sai e `tab_recall_blocagem_pxp` entra | Corte com EDA completa |
| D14 | Zero menções ao dicionário, inclusive `cod_padrao` e a adjudicação passa a "pelo autor" | Corte total |
| D15 | Sincronização documental completa hoje (ADR-0023, notas nos ADR-0013 e 0014, specs 001, 003, 004 e 005, `CLAUDE.md`, pendências, AGENTS §4) | Base escrita do corte |
| D16 | Metodologia: as 6 subseções atuais mais "Inferência local e quantização"; a caracterização da base vai para Análise Exploratória | Escolha do autor |
| D17 | Objetivos como subseção da Introdução; "Fundamentação Teórica"; Trabalhos Futuros dentro das Considerações Finais | Modelo |
| D18 | Apêndices: A prompt, B hiperparâmetros, C os 18 erros classificados | Reprodutibilidade |
| D19 | Sem limite de páginas | Sem norma no repositório |
| D20 | Inferência local completa; o `.tex` sai do comparador (exceção no AGENTS §4) | Corrige "exclusivamente" e "não medido" |
| D21 | Preços conferidos nas duas URLs oficiais informadas pelo autor; vale o valor oficial, com data de acesso; o que não estiver na página sai | O Luna colado (0,10/0,50) difere do texto (1,10/6,60) |
| D22 | Tabela de custo gerada de um YAML versionado, pelo comparador | AGENTS §4 |
| D23 | Objetivos: só os cumpridos; os não feitos viram limitação nas Considerações Finais | Escolha do autor |
| D24 | Nota curta sobre o HTTP 429 do Luna | Precisão |
| D25 | Referências: uma por técnica (~12 a 15); o Claude busca a fonte primária e o autor confirma em lote | Parecer, recomendação 4 |
| D26 | TAIL citada como o artigo dos anais SBC/WESAAC (URL do autor), campos conferidos na página | Tira 2 marcadores |
| D27 | Lacuna em português: busca dirigida (inclui AI-PAVE-Br e o artigo da TAIL) e redação cautelosa | Achado 24 |
| D28 | Resumo de 150 a 250 palavras, palavras-chave separadas por ponto, abstract em inglês | Modelo e spec 005 RF2 |
| D29 | Travessão com parcimônia; voz impessoal; explicação mínima no corpo e detalhe em apêndice | Leitor de CDN |
| D30 | Declaração de uso de IA: pergunta ao orientador na nota; o texto de hoje sai sem ela | Sem norma no repositório |
| D31 | Pré-textuais como o modelo: sem sumário, listas nem siglas; sigla definida no primeiro uso | Resolve o achado 41 |
| D32 | Folha de aprovação e ficha catalográfica só no depósito | Pós-defesa |
| D33 | Entrega em PDF com nota de uma página (mudanças, avais do C4, IA, depósito, patente) | Sem expor o repositório na nota |
| D34 | O Claude rascunha, o autor dá o aval bloco a bloco | Erros não se propagam |
| D35 | Backup em zip com manifesto SHA-256 num drive privado; o autor executa | Fora do git |
| D36 | `test.py` e o host do doc na Fase 0; rotação da chave do Azure depois da entrega | Travam o commit |
| D37 | **Revisada:** commit local na Fase 0; o push para publicar acontece na trilha PUB (D40), depois da F2, com o autor executando | O autor quer publicar hoje |
| D38 | Plano B: cortes decididos na hora | Escolha do autor |
| D39 | Slides e ensaio: plano à parte, depois de 09/12 | Texto estável antes |
| D40 | **Publicação hoje:** modelo no Hugging Face (só o adaptador LoRA, 62,6 MB) e repositório no GitHub (já público), com DOI do Zenodo para o código; citados no TCC | Reprodutibilidade e citação |
| D41 | No GitHub não vão dados nem pesos. Dados não são publicados nesta etapa (teste anotado fica como decisão futura) | Escolha do autor |
| D42 | Publicar o `adaptador_final` (checkpoint-1400, sha256 `ff90bf2b…`), nunca o `adaptador_best` (checkpoint-200) | Registro de 06/12 |
| D43 | Quantização: nenhum modelo quantizado é publicado; os resultados de 8 e 4 bits ficam no texto e no model card | Mantém o pacote mínimo |
| D44 | Pacotes preparados em `~/tcc-publicacao/` fora do repositório; o autor executa a publicação | O Claude não faz push |
| D45 | O PDF cita o DOI do conceito do Zenodo (código) e a URL do Hugging Face (modelo) em Reprodutibilidade, e só depois de os registros existirem | Nenhum marcador visível |

**Propostas do Claude, aprovadas junto com o plano:**

| # | Proposta |
|---|---|
| P1 | Fontes do treino descritas com os números do manifesto e de `treino_pxp_resumo.csv` |
| P2 | Vazamento residual de 28,4% como limitação na partição e nas ameaças |
| P3 | Manter "mesmo serviço" para a circularidade dos sintéticos com o Luna |
| P4 | Trecho da TAIL corrigido conforme o achado 10 |
| P5 | Remover as 5 tabelas órfãs do template; `tab_ngramas` fica fora |
| P6 | Subseção "Discussão dos Resultados" antes das Ameaças |
| P7 | O 06 é descongelado para: `\fonte` da figura de curvas (achado 21), vírgula decimal de `tab_execucao_treino_pxp` e exportar o apêndice C a partir do CSV da classificação do autor |

**Decisões abertas do autor** (resolver na Fase 0 ou na trilha PUB):

| # | Pergunta | Recomendação |
|---|---|---|
| Q1 | `dados/processados/anotacoes_amostra_cega.csv` (50 linhas, conteúdo de p×d) já está rastreado e nos ramos `feat/*` do remoto público. A exceção `!dados/processados/anotacoes*.csv` do `.gitignore` faria `git add` incluir as demais anotações. Remover a exceção e destrinchar o arquivo (`git rm --cached`)? | **Decidida: sim (07/12), já aplicada:** exceção removida do `.gitignore` e arquivo fora do índice. O histórico já público fica; são dados do ALTA, que são públicos |
| Q2 | Titular e licença do código: o `LICENSE` é MIT em nome da UFPB, herdado do modelo | Confirmar com o orientador; até lá manter MIT **Em aberto (07/12):** o autor pergunta se o titular é ele; regra geral sim (autor da obra), mas confirmar com o orientador e conferir o contrato de trabalho com a Dharma-AI antes de abrir o código. Se for ele, trocar a linha de copyright do `LICENSE` **Atualização (07/12):** o autor confirma com a Dharma antes de subir; nada é publicado até lá. |
| Q3 | Conta do Hugging Face e do Zenodo (pessoal, UFPB ou Dharma) | Pessoal **Decidida (07/12): conta pessoal.** |
| Q4 | ORCID do autor (para `CITATION.cff` e Zenodo) | Informar, ou omitir **Decidida (07/12): o autor quer o ORCID; falta o número** (criar em orcid.org, gratuito) **ORCID recebido: 0009-0001-4333-4102** (dígito de controle conferido; já em `CITATION.cff` e `.zenodo.json`). |

## 2. Premissas, prazo e capacidade

- **Prazo:** PDF e nota ao orientador hoje (07/12) até 12h. Retorno em 09/12; uma rodada de correções entre 09 e 11/12. Defesa até 18/12, data a marcar.
- **Capacidade:** 10 h ou mais do autor. O Claude roda a F3 (referências) em segundo plano durante a F1 e a F2.
- **Estado do git (verificado em 07/12):** ramo `feat/blocagem-produto-x-produto`; o remoto `origin` é público (`pedrohmvv/tcc`, MIT) e a `main` está parada em `95ca8fc`; 35 arquivos modificados e 146 não rastreados (47 em `docs/`, 34 em `tests/`, 25 em `latex/`, 17 em `configs/`, 10 em `scripts/`, 9 em `.claude/`, 6 em `dados/`); `test.py` e `proposta_tcc.docx` na raiz, não rastreados.
- **Varredura de segredos (verificada em 07/12):** o histórico do git não tem os padrões de chave testados (AWS, `sk-`, `hf_`, `ghp_`, Bearer, api_key, chave do Azure); a única correspondência da árvore é o trecho final de `task-9b9893…`, um id de task, falso positivo. A varredura não substitui a conferência do `test.py` pelo autor.

## 3. Inventário do que falta, por seção do modelo

| Seção | Estado atual | Fonte de verdade | Ação | Dono | Esforço | Depende de |
|---|---|---|---|---|---|---|
| Capa | `\imprimirfolhaderosto` com "Proposta" | Modelo l.105–137 | Forma do modelo, conteúdo do curso, sem preâmbulo | Claude / aval | 10 min | F0 |
| Pré-textuais | Lista de siglas | Modelo | Remover a lista; sigla no primeiro uso | Claude | 10 min | — |
| Resumo e Abstract | Prospectivos, sem número | Tabelas geradas | Reescrever por último (150–250) | Claude / aval | 30 min | todos os blocos |
| Introdução + Objetivos | Seções separadas; evidência do dicionário; lacuna sem conferir | Tabelas do 02; F3 | Funil do modelo; relevância e lacuna da Justificativa; objetivos só cumpridos | Claude / aval | 40 min | F3, F0b |
| Fundamentação Teórica | Só revisão de literatura | F3; ADR-0001 e 0019 | Técnicas, métricas, Trabalhos Correlatos (com a TAIL e a lacuna) | Claude / aval | 50 min | F3 |
| 3.1 Conjunto de dados e ground truth | Supervisão distante, marcadores, p×d | ADR-0015, 0016, 0018, 0022; manifesto | Fontes reais do treino, teste 300→290, reteste com desvio, adjudicação pelo autor, B2 e triagem, 99/100 da 1ª passada | Claude / aval | 30 min | F1 |
| 3.2 Formulação e modelo | Score P(A), "será", contingência Gemma | ADR-0019, 0025; YAML | SFT A/B, score por K=64 amostras, Qwen3.5-2B, justificativa do modelo | Claude / aval | 25 min | — |
| 3.3 Blocagem | p×d, Recall@K e MRR, "em execução" | `recall_blocagem_pxp.csv`; `configs/blocagem_pxp.yaml` | Só p×p, tabela `_pxp`, sem ranqueamento | Claude / aval | 15 min | F2 |
| 3.4 Baselines e avaliação | "Será", embeddings, p×d | `avaliacao.yaml`; congelamentos | Lexicais, zero-shot, Luna, métricas ponderadas, McNemar | Claude / aval | 20 min | — |
| 3.5 Pipeline progressivo | "Semana 12" | Script 06 | Relato pós-hoc | Claude | 5 min | — |
| 3.6 Inferência local e quantização | Inexistente | Pré-registro e registro de 06/12 | Desenho L1/M16/M8/M4 e critérios | Claude / aval | 20 min | F2 |
| 3.7 Reprodutibilidade | "Será" | Registros de execução | Pretérito; seed, shas, congelamentos; **links do modelo e do repositório (D45)** | Claude / aval | 15 min | PUB |
| 4.1 Análise Exploratória | Em Metodologia, com dicionário | Tabelas do 02 regeneradas | Mover, só PDV | Claude / aval | 20 min | F2 |
| 4.x Treino a TAIL | Escrito em 06/12, com erros | `resultados/metricas/*` | Achados 10, 12, 16, 17, 18; l.426 | Claude / aval | 30 min | F2 |
| 4.x Análise de erro | Heurística, tudo em "outro" | Classificação do autor | Reescrever sobre a taxonomia manual | Claude / aval | 15 min | F0b |
| 4.x Custo | Dólar sem fonte, tabela à mão | YAML, URLs, doc de custo | Tabela gerada, preço oficial, achado 14 | Claude / aval | 20 min | F2, F3 |
| 4.x Inferência local | Inexistente | Tabelas do comparador | Subseção nova | Claude / aval | 20 min | F2 |
| 4.y Discussão dos Resultados | Inexistente | Blocos anteriores | Síntese e literatura (P6) | Claude / aval | 20 min | F3 |
| Ameaças à validade | Boas, com resíduos | Idem | Vazamento, B2/triagem, custo; sem p×d | Claude / aval | 15 min | — |
| Considerações Finais | Ausente | Tudo acima | Objetivos e veredito, contribuições, limitações, trabalhos futuros | Claude / aval | 30 min | blocos 2–4 |
| Referências | 15, sem a base técnica | F3 | ~12 a 15 novas, TAIL, preços, **modelo e repositório (PUB)** | Claude busca / autor | — | F3, PUB |
| Apêndices A, B, C | Inexistentes | Template do prompt, YAML, tabela do 06 | Criar | Claude | 20 min | F2, F0b |
| Removidos | Cronograma, Justificativa, seção Trabalhos Futuros, dicas comentadas, órfãs | D05, D17, P5 | Apagar | Claude | 10 min | F1 |

## 4. Triagem dos 46 achados da §8.1

**Caminho crítico do texto (22):**

| Achado | Onde se resolve |
|---|---|
| 7 | todos os blocos |
| 8, 9, 11, 38 | B2 |
| 10, 12, 14, 16, 17 | B3 |
| 13 | B2 e B3 |
| 15 | F3, F2 e B3 |
| 18 | B2 e B3 |
| 20, 36 | B2 e B4 |
| 21 | F2 (06) |
| 22 | B6 e B4 |
| 23 | F3 e B5 |
| 24 | F3, B5 e B6 |
| 35 | B4 |
| 39 | F2 e B1 |
| 41 | B1 |

**Pendência do autor ou do orientador (10):**

| Achado | Quando e com quem |
|---|---|
| 1, 3, 4, 43 | F0 |
| 5 (tag `proposta-v3`) | F0, opcional |
| 6 | F1, com aval |
| 2 | rotação da chave depois da entrega; a frase das pendências corrige-se na F1 |
| 31, 32 | nota ao orientador |
| 37 | aviso à Dharma depois da entrega; **o model card já registra qual adaptador é o final** |

**Paralelo (14):**
- Promovidos pelas decisões do autor: 26 (notas nos ADR-0013 e 0014), 27 (`CLAUDE.md`), 28 (specs), 29 (pendências) e 34 (sha do comparador).
- Ficam para depois da entrega: 19, 25, 30, 33, 40, 42, 44, 45 e 46 (este sem ação).

## 5. Fases

| Fase | Entradas | Saídas | Critério de saída verificável | Skill | Executa / decide | Estimativa |
|---|---|---|---|---|---|---|
| **F0 Segurança, backup e commit** | `git status`, `.gitignore` | Grupos de commit; comando do zip e do manifesto; `test.py` resolvido; host mascarado; Q1 decidida | Zip e manifesto no drive; `git status` sem pendência nos grupos; `test.py` fora da árvore; o host não aparece em `git diff --cached`; `git ls-files dados` sem dado | `reprodutibilidade-ml` | Claude lista; **autor** executa e commita | 40 min |
| **F0b 18 erros (paralelo)** | Predições do teste; `avaliacao_pxp_erros.csv` | Arquivo de leitura e taxonomia | Os 18 pares batem com a tabela de erros; taxonomia aprovada; classificação feita antes do bloco B3 | `protocolo-anotacao-em` | Claude prepara; **autor** classifica | 15 min + 45 min do autor |
| **F1 Documentos do corte** | Rascunho do ADR-0023, ADRs, specs, `CLAUDE.md`, pendências, AGENTS §4 | ADR-0023 novo; notas nos ADR-0013 e 0014; specs 001, 003, 004 e 005 emendadas; `CLAUDE.md`, pendências e AGENTS §4 | Cada arquivo com aval; grep de "fatia secundária" e "adaptador por tipo" só como registro histórico datado | — | Claude escreve; **autor** aprova arquivo a arquivo | 60 min |
| **F2 Scripts e tabelas** | 02, 06, comparador, auditor | 02 só PDV com vírgula; 06 descongelado (P7) com registro; comparador gerando o `.tex` da inferência local e o custo; regex do auditor com teste; órfãs removidas | `make check` verde; tabelas com cabeçalho "Gerado automaticamente"; shas novos em `configs/congelamento_*.json`; o teste do auditor pega `[a confirmar]` e `[a levantar]` | `reprodutibilidade-ml`, `avaliacao-baselines` | Claude; **autor** aprova cada diff | 90 min |
| **F3 Referências (paralela à F1 e F2)** | Lista de técnicas; URL da TAIL; 2 URLs de preço; busca da lacuna | Fichas (fonte primária, campos, trecho que sustenta); preços oficiais com data | Toda entrada nova no `.bib` tem ficha e ok do autor | `verificacao-citacoes` | Claude (agente em segundo plano); **autor** confirma em lote | 90 min + 20 min do autor |
| **PUB Publicação** | F0 e F2 concluídas; pacotes de `~/tcc-publicacao/` | Adaptador no Hugging Face; ramo integrado à `main`; release `v1.0.0` no GitHub; registro no Zenodo; DOI do conceito; entradas `@misc` no `.bib` | Cada URL abre; o model card e o `README.md` renderizam; o sha256 do adaptador publicado é `ff90bf2b…`; `git ls-files` sem dado nem peso; DOI resolve; entradas conferidas na página ao vivo | `verificacao-citacoes`, `reprodutibilidade-ml` | Claude prepara e confere; **autor** publica e dá o aval | 40 min |
| **F4 Redação por blocos** | F1–F3, PUB, classificação | B1 esqueleto; B2 Metodologia; B3 Resultados; B4 Discussão, Ameaças e Considerações Finais; B5 Fundamentação; B6 Introdução e Objetivos; B7 Resumo, Abstract e Apêndices | Cada bloco compila, tem a fonte de cada número anotada e o aval do autor | `escrita-tcc-resultados`, `abnt-latex` | Claude rascunha; **autor** dá o aval | ~3 h 30 |
| **F5 Integração** | `main.tex` completo | PDF | `make latex` sem erro; `make auditar-tcc` zero ERRO com o auditor corrigido; grep `dicion` = 0; grep `\[a ` = 0 fora de comentário | `abnt-latex` | Claude | 15 min |
| **F6 Revisão completa** | PDF, `main.tex`, `.bib` | Relatório dos 7 passes; correções aprovadas | Bloqueantes zerados; o autor decidiu cada achado; F5 repetida | `revisao-tcc` | Claude revisa; **autor** decide | 60 min |
| **F7 Lapidação final** | PDF corrigido | PDF final; nota de entrega | Leitura página a página feita; checklist de pronto marcado | `revisao-tcc` (passos 6 e 7) | Claude e autor | 30 min |
| **F8 Entrega** | PDF e nota | Envio; commit local do texto | Enviado até 12h | — | **Autor** | 10 min |

## 6. Calendário

Hoje, 07/12, com horário-limite de 12h e escopo inteiro. Os pontos de situação mostram o adiantamento ou o atraso; o corte, se houver, é decidido na hora (D38).

| Horário | O que | Ponto de situação |
|---|---|---|
| 01h30–02h00 | Aval do plano; início da F0; arquivo dos 18 erros | |
| 02h00–02h40 | F0: segurança, backup, commit local | |
| 02h40–03h40 | F1; F3 começa em segundo plano | **03h40** |
| 03h40–05h10 | F2; o autor classifica os 18 erros nas folgas (prazo 05h10) | |
| 05h10–05h50 | PUB (publicação) e confirmação das fichas da F3 | **05h50** |
| 05h50–09h10 | F4, blocos B1 a B7 | **09h10** |
| 09h10–09h25 | F5 | |
| 09h25–10h25 | F6 | |
| 10h25–10h55 | F5 de novo e F7 | |
| 10h55–11h10 | Nota de entrega | |
| 11h10–12h00 | Folga de 50 min; envio até 12h | |

Depois de hoje:

| Data | O que |
|---|---|
| 08/12 | Rotação da chave do Azure; conferência do que foi a público; os 9 paralelos restantes; aviso à Dharma (achado 37) |
| 09/12 | Retorno do orientador; relatório das sugestões (`revisao-tcc`); o autor decide |
| 09–11/12 | Correção, F5 a F7 de novo, versão para a banca em 11/12 |
| 12–18/12 | Plano de banca, à parte (D39) |

## 7. Riscos e plano B

| Risco | Mitigação |
|---|---|
| Estouro de tempo | Pontos de situação em 03h40, 05h50 e 09h10; o autor decide o corte |
| Cansaço na madrugada | Revisão e lapidação ficam na manhã, com folga |
| Preço oficial diferente do informado | Vale o oficial (D21); o Claude avisa |
| O artigo da TAIL enfraquece a lacuna | Entra em Trabalhos Correlatos e a frase se ajusta |
| Classificação dos 18 erros não fecha | Plano B do autor: reescrever o objetivo |
| Diff do 06 quebra algo | `make check` e congelamento registrado |
| Regeneração do 02 muda número de EDA | Conferir o diff das tabelas: só linhas do dicionário podem sair |
| Auditor corrigido acusa ERRO novo | Esperado: pega os 4 marcadores escondidos |
| Publicar expõe algo que não devia | `git ls-files` e `git diff --cached` conferidos na F0 e na PUB; nada de dado, peso, `.env`, `test.py` |
| Publicar antes da conversa de patente | Decisão do autor (D40); o Claude registrou o risco |
| DOI só existe depois do release | O PDF cita o DOI do conceito apenas quando ele existir (D45) |

**Menu de cortes**, do menos ao mais visível no PDF: (1) sincronização além do ADR-0023 e da spec 005; (2) passe 7 da revisão (banca) para 09/12; (3) busca da lacuna vira só redação cautelosa; (4) referências reduzidas às 5 críticas; (5) objetivo de análise de erro; (6) trilha PUB passa para 08/12 e o PDF de hoje sai sem os links.

**Nunca se corta:** a F0; escopo só p×p; números cotejados; zero marcadores visíveis; Considerações Finais; resumo com resultados; nenhuma referência sem verificação.

## 8. Definição de pronto

- [ ] `make latex DOC=tcc_artigo` sem erro e `main.log` sem referência indefinida
- [ ] `make auditar-tcc` com zero ERRO, **com o auditor corrigido** (D03) e o teste passando
- [ ] `grep -n '\[a ' main.tex` vazio fora de comentário; nenhum bloco `dica` ativo
- [ ] `grep -ni dicion` vazio no `main.tex` e nos arquivos incluídos por `\input`
- [ ] Todo número do texto tem fonte anotada (tabela gerada, `resultados/` ou doc) e foi cotejado
- [ ] Toda entrada nova do `.bib` tem ficha de verificação e ok do autor
- [ ] Estrutura igual à do modelo: Introdução (com Objetivos), Fundamentação, Metodologia (6+1), Resultados e Discussão (Análise Exploratória e Discussão), Considerações Finais, Referências, Apêndices A a C; sem Cronograma nem Justificativa
- [ ] Resumo (150 a 250) e abstract com os resultados principais, coerentes com as Considerações Finais
- [ ] Hipótese central com veredito; cada objetivo listado tem resultado correspondente
- [ ] Modelo e repositório citados com URL e DOI verificados na página ao vivo
- [ ] `git ls-files` sem dado, peso, credencial nem `test.py`
- [ ] Relatório da `revisao-tcc` sem bloqueante aberto
- [ ] PDF lido página a página; nota de entrega pronta

## 9. Prompts de execução (sessão limpa)

Cada prompt começa com: *"Leia `docs/plano_finalizacao_tcc_2026-12-07.md` e o `CLAUDE.md` (Fase final). Não abra `.env`, `test.py` nem `~/.dharma/`. Não commite nem faça push."*

- **F0 e F0b:** "Execute a F0: liste o que está modificado ou não rastreado, proponha os grupos de commit seletivo (sem `git add -A`), o comando do zip e do manifesto SHA-256 de `resultados/`, `dados/processados/` e `configs/`, e o diff que mascara o host em `docs/plano_benchmark_gpt6_luna_2026-12-04.md`. Prepare o arquivo de leitura dos 18 erros do LoRA e a taxonomia proposta (F0b). Eu executo e commito."
- **F1:** "Execute a F1: reescreva o ADR-0023 (corte total de p×d) e proponha as emendas dos ADR-0013 e 0014, das specs 001, 003, 004 e 005 (RF1), do `CLAUDE.md`, das pendências e do AGENTS §4. Um arquivo por vez, com o meu aval."
- **F2:** "Execute a F2: ajuste o 02 (só PDV, vírgula), descongele o 06 para P7 com o registro de congelamento, faça o comparador gerar o `.tex` da inferência local e o custo a partir do YAML, corrija o regex do auditor com teste, remova as órfãs. Mostre cada diff antes; rode `make check`."
- **F3:** "Execute a F3 em segundo plano: fichas de fonte primária para as técnicas da lista, o artigo da TAIL, as duas páginas oficiais de preço e a busca da lacuna em português. Nada no `.bib` sem o meu ok."
- **PUB:** "Execute a PUB: confira os pacotes em `~/tcc-publicacao/` contra o estado atual do repositório e do adaptador (sha256 `ff90bf2b…`), liste o que `git ls-files` publicaria, e depois de eu publicar, verifique cada URL e o DOI e proponha as entradas `@misc` do `.bib`."
- **F4:** "Execute a F4, bloco [B1…B7], com `escrita-tcc-resultados` e `abnt-latex`. Anote a fonte de cada número. Pare para o meu aval ao fim do bloco."
- **F5 a F7:** "Rode `make latex` e `make auditar-tcc`; depois a `revisao-tcc` completa (7 passes) e me entregue o relatório. Após as minhas decisões, corrija, repita e faça a lapidação final com o checklist de pronto."
- **F8:** "Monte a nota de entrega ao orientador (uma página): mudanças desde a proposta, avais do C4, perguntas sobre IA, depósito e patente."

## Registro da trilha PUB (07/12, madrugada)

| Item | Decisão ou fato |
|---|---|
| Máscara | Contas AWS, portal SSO, bucket, host interno e ARN trocados por marcadores em 4 documentos; `/Users/<usuário>` virou `~` nos documentos. Originais só no scratchpad da sessão. |
| Ocultos do git (no disco) | Documentos que descrevem a plataforma por dentro, a skill `maquinaria-dharma-ai`, a regra do Cursor, **todas as ADRs (`docs/adr/`, decisão do autor)**, `test.py` e `proposta_tcc.docx`. As 17 ADRs rastreadas saíram do índice (deleção preparada, entra no primeiro commit). |
| Limite da ocultação das ADRs | As ADRs 0001 a 0009 já estão no histórico da `main` pública desde setembro (sem dado sensível, conferido). Só o ramo de trabalho e os ramos remotos antigos tinham as demais. |
| Consequência para o texto | O `main.tex` cita ADR 4 vezes (linhas 291, 424, 463, 557 na data) e 149 arquivos públicos citam `ADR-xxxx`. Na F4, reescrever as 4 citações do `main.tex` para explicar a decisão no próprio texto, sem remeter a documento não publicado. |
| Confirmação da Dharma | A cargo do autor, antes de qualquer push. |
| ORCID | `0009-0001-4333-4102`, nos metadados. |
| Taxonomia dos 18 erros | Classificada pelo autor e salva em `dados/processados/` (`anotacoes_erros_lora_pxp.csv` e `taxonomia_erros_lora_pxp.csv`), íntegra. Ver leitura a seguir antes de usar no apêndice C. |
| Nomes de colegas da Dharma | Trocados por "contato da Dharma-AI" (grupos: "contatos") em 24 arquivos públicos, a pedido do autor. Exceção: `configs/baseline_llm_luna.yaml`, cujo hash está registrado no congelamento da Luna e no pré-registro; não se edita sem refazer o congelamento. Suíte de testes após a troca: 2.430 passaram, 1 ignorado. |
| Observações da análise de erros | Autor confirma que escreveu as observações dos 18 erros. |
| F0 concluída (07/12, ~02h30) | A pedido do autor, o Claude fez os commits locais (G0 a G7, 8 commits, de `02c3871` a `65ef52d`), **sem push**. Backup em zip dispensado pelo autor; a cópia segura é o próprio histórico do git mais as pastas ignoradas no disco (ADRs, anotações, `dados/`, `resultados/` não versionados). Árvore limpa; conferências de pré-push sem achado; varredura com 1 bloqueante esperado (histórico do `anotacoes_amostra_cega.csv`, resolve no squash) e 1 aviso (yaml travado por hash). Autoria dos commits pela identificação automática do git, como no histórico anterior. |
| F1 concluída (07/12, ~02h56) | Commit `596aaf8` (documentos do corte) e o commit seguinte (emenda do modelo-base e defasagens das specs 003 e 004, e este registro). Arquivos tocados: ADR-0023 (novo, aceito), notas datadas nos ADRs 0007, 0013 e 0014, specs 001, 003, 004 e 005, `CLAUDE.md`, `AGENTS.md` §4, `docs/pendencias_autor.md` e o rascunho do ADR-0023 (linha "aplicado"). **O ADR-0023 e as notas dos ADRs 0007, 0013 e 0014 existem só no disco** (`docs/adr/` é ignorado pelo git). Pendências novas em `docs/pendencias_autor.md`: N1 (confirmação da Dharma antes do push), N2 (titular da licença, Q2) e N3 (nota ao orientador). Decisões: produto × dicionário e a classe `incerto` ficam como intenção do autor só no item 7 da Decisão do ADR-0023 e nas pendências, sem aparecer no texto (D04 e D14); CA-1b-05 da spec 001 marcado `[x]`. Spec 003: emenda do ADR-0025 (modelo-base Qwen3.5-2B) e RF1, RF7 e RF8 atualizados; spec 004: RF10 sem ClearML. **Fora de propósito:** o ramo `pxd` do script 05; `specs/004-avaliacao-e-ablacao/plano-harness.md`, linha T12, que ainda diz "LLaMA 3.2 3B Instruct" (defasada, listada e não editada); `tab_cronograma_execucao.tex` e demais tabelas órfãs; `main.tex`, scripts, tabelas e `configs/` (F2 e F4). |
| F2 concluída (07/12, ~04h00) | Quatro commits locais, sem push: `1f37943` (auditor pega `[a confirmar…]` e `[a levantar…]`, com teste), `0d5514c` (06 descongelado: apêndice C da taxonomia manual T1 a T9, `\fonte` da figura de curvas, vírgula decimal, 5 órfãs removidas), `076daad` (02 só PDV, vírgula e ponto de milhar), `70832dc` (comparador gera `tab_inferencia_local_pxp.tex` e `tab_custo_computacional_pxp.tex`; `configs/custo_computacional.yaml` com `precos` vazio). Conferido no fim da sessão: `make check` verde (2.471 testes, 1 ignorado); hash do 06 igual ao registro de congelamento (4 entradas em `descongelamentos`); os 41 CSVs de `resultados/metricas/` idênticos à linha de base; nenhuma tabela gerada menciona o dicionário; todas com cabeçalho "Gerado automaticamente". |
| Pendências herdadas da F2 | **F3:** preços oficiais (a lista `precos` só aceita linha com `fonte` e `acessado_em`). **F4:** remover `tab_cronograma_execucao` e as citações do `main.tex` a `tab_comprimento_descricoes` e `tab_vocabulario` com texto sobre o dicionário; citar as duas tabelas novas; explicar "Trocas" e "Aceit." na tabela de inferência local; dizer que o tempo da plataforma é duração de envio ao término, com fila. **F4 e F5:** o auditor reprova com 7 ERRO, todos no `main.tex`. **PUB:** o README da raiz ainda descreve o mapeamento ao dicionário; o `~/tcc-publicacao/github/README.md` o substitui. |
| F3 concluída (07/12, manhã e tarde) | Commits locais, sem push: `a414e33` (fichas, Fase A), `979939e` (15 entradas no `referencias.bib`, que passou de 15 para 30), `a389352` (preço de lista do `gpt-6-luna` no YAML e na tabela de custo: 0,10 de entrada e 0,50 de saída por milhão de tokens, com `fonte` e `acessado_em`; sem dólar de GPU, 1,10/6,60 descartado). `make check` verde (2.471). Auditor: 7 ERRO (todos do `main.tex`, F4), 22 AVISO (15 `referencia-nao-citada` até a F4 e 3 `bib-sem-paginas` aceitos: Vaswani, Hu e Wei). Respostas do autor: P4 grafia "Brenno Henrique"; P5 o artigo da WESAAC é o trabalho da TAIL. **Fechamento (07/12, tarde):** grafia "Brenno Henrique" aplicada no `.bib` (a página da SBC e a Crossref trazem "BrennoHenrique", provável erro de metadado); P5: o artigo da WESAAC é o trabalho da TAIL. STEPMatch (Alves et al., 2025) lido no PDF completo (acesso aberto) e inserido no `.bib` (31 entradas); SBBD 2026 fora. **A hipótese do autor não se confirmou:** o STEPMatch também treina com rótulos em português (NFe-BR, nos dois braços) e sua blocagem é por identificador (BM25/SBERT são recuperação na etapa 3); as diferenças sustentadas são o modelo (BERT multilíngue, sem LoRA nem modelo generativo), os rótulos (GTIN e BM25, sem anotação manual descrita), o domínio (notas fiscais de um estado) e o desenho (record linkage com reranking). Frase da lacuna revista na ficha 16. Auditor: 7 ERRO (`main.tex`, F4), 23 AVISO (16 `referencia-nao-citada` e 3 `bib-sem-paginas` aceitos); `make check` verde. Commits: `1b403cc`, `4e772c4` e o deste registro. |
| Veto da Dharma ao código de comunicação (07/12, tarde) | A Dharma-AI **vetou publicar no GitHub o código que mostra a autenticação e a comunicação com a API da plataforma** e **autorizou publicar o modelo (adaptador LoRA) no Hugging Face**. Efeito sobre a PUB: o repositório público fica com preparação, avaliação, configs e manifestos, sem a camada de comunicação (interface com stub público e implementação real em módulo ignorado, `scripts/_plataforma_privada/`); o adaptador sobe ao HF (pacote em `~/tcc-publicacao/hf-modelo/`); a frase de reprodutibilidade do `main.tex` (hoje só em comentário) só volta depois, dizendo com honestidade o que é público e o que não é; o histórico com o código real não vai ao remoto (ramo órfão ou squash). Registrado como decisão do autor; prompt de execução em sessão própria. O envio do PDF ao orientador não depende disto. |

