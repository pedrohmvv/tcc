# Prompt para planejar a finalização do TCC (2026-12-07)

Cole o bloco abaixo numa sessão nova do Claude Code aberta em `~/TCC`. A sessão não tem contexto das anteriores; o prompt diz onde achar tudo.

---

Você vai me ajudar a **planejar a finalização da escrita do meu TCC**: "Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned" (UFPB, Ciência de Dados para Negócios, execução individual). O trabalho técnico (dados, anotação, treino, avaliação) está concluído. **Falta transformar o `latex/tcc_artigo/main.tex`, que ainda é a proposta, no TCC final**, revisá-lo e lapidá-lo. Você não tem memória das sessões anteriores e eu não vou resumi-las: leia o repositório.

**Esta sessão é só de planejamento.** Não edite `main.tex`, `.bib`, scripts, configs, ADRs nem docs (exceto, ao final, o arquivo do plano, e só com meu aval). Não faça commit nem push, não use `git add -A`, não treine nem submeta jobs na plataforma Dharma-AI, não chame APIs pagas, e **não abra nem imprima `.env`, `test.py` nem `~/.dharma/`** (podem conter credenciais). Se precisar rodar algo para verificar (`make latex`, `make auditar-tcc`, `make check`), pode; nada que gere resultado novo.

## O que eu quero no fim

Um **plano de finalização bem definido, em fases ordenadas, que termina na lapidação final do TCC**, construído a partir de: (a) a documentação e o estado real do projeto; (b) o plano cronológico `docs/base_cronologica_projeto_2026-12-07.md`; (c) a estrutura do modelo que meu orientador enviou, `modelo-academico/latex/tcc_artigo/`; e (d) as revisões das skills `revisao-tcc` e `escrita-tcc-resultados`. Para chegar nele, **você me entrevista**, o quanto for necessário, até não restar decisão em aberto que bloqueie o plano.

## Por onde começar (leia antes de concluir; leitura seletiva)

1. `CLAUDE.md` (principalmente a seção **"Fase final"**) e `AGENTS.md` §4. Hub do projeto: escopo, restrições, ordem de autoridade das fontes, tabela de skills.
2. Sua memória persistente (o `MEMORY.md` carrega sozinho). Entradas mais novas valem mais; confira a data de cada uma.
3. **`docs/base_cronologica_projeto_2026-12-07.md`** (2.337 linhas; **não leia inteiro**, use `offset`/`limit`). Leia: §0 (como ler, marcações [V]/[R]/[S]), §1 (estado em uma página), **§8.1 (46 achados de coerência, cada um com proposta de correção não aplicada)**, §8.2 (auditoria número a número do `main.tex`), **§9 (pendências abertas: só o autor / orientador e terceiros / o que o Claude pode executar)**. Consulte conforme precisar: §4 (fundamentos), §5 (referências), §7 (livro de resultados). **O §10 é produto × dicionário, cortado: não entra no TCC.** O documento ainda **aguarda meu aval**; trate [R] e [S] como a conferir.
4. **O modelo do orientador**, `modelo-academico/latex/tcc_artigo/main.tex` (417 linhas; somente leitura, fora do git). Copia-se a forma, nunca o conteúdo (o exemplo é churn em telecom). Leia a estrutura de seções, o preâmbulo/capa e os blocos `\begin{dica}`, que orientam cada seção.
5. O texto atual: `latex/tcc_artigo/main.tex` (estrutura de seções, marcadores `[a definir]`, voz de proposta), `referencias.bib`, e o que há em `latex/tcc_artigo/tabelas/` e `figuras/`. Rode `make auditar-tcc` para ter a linha de base mecânica e `make latex DOC=tcc_artigo` para ver se compila.
6. **As skills**: `.claude/skills/revisao-tcc/SKILL.md` e `referencias/estrutura-e-profundidade.md` (§1 traz a tabela modelo × `main.tex` atual, com as divergências que são decisão minha); `.claude/skills/escrita-tcc-resultados/SKILL.md` (fluxo em fases); e, sob demanda, `abnt-latex`, `verificacao-citacoes`, `avaliacao-baselines`, `dominio-entity-matching`.
7. `docs/pendencias_autor.md` (pelas atualizações datadas, do fim para o começo), `docs/parecer/2026-08-15-parecer-avaliador.pdf` (5 recomendações do avaliador), `docs/rascunho_adr_0023_corte_adaptador_pxd.md` e os ADRs que o texto toca.
8. O estado real em `resultados/` e `configs/`: as tabelas e figuras do texto vêm de scripts (02, 03, 06) e **nunca se editam à mão**.

## Premissas que valem sem eu repetir

- **Escopo do texto: só produto × produto.** Produto × dicionário e "adaptador por tipo de par" estão cortados e não aparecem no TCC, nem como trabalho futuro (decisão de 2026-12-06). A EDA fica, sem a comparação com o dicionário.
- **A versão de 07/12 é o TCC final**, pronta para a revisão do orientador. Há uma defesa citada para **até 18/12** no plano cronológico ([R]): **confirme a data e o prazo de entrega comigo**.
- Tudo no texto vem do que está salvo no repositório. Número nenhum de memória; referência nova só com verificação em fonte primária (skill `verificacao-citacoes`); não reabrir ADR sem justificativa e ADR novo; marcador pendente nunca fica visível no PDF e nunca é preenchido por conta própria: vira pergunta para mim.
## Decisões já tomadas pelo autor (2026-12-07; não perguntar de novo, entram no registro de decisões do plano)

- **D1. Cronograma e Justificativa saem do texto.** Eram seções da proposta, escritas para o parecer; o TCC final não precisa delas, e o modelo do orientador não as tem. Remover; o conteúdo útil da Justificativa (relevância, lacuna) vai para a Introdução e as Considerações Finais. A hipótese central precisa de veredito nas Considerações Finais.
- **D2. Seguir o esqueleto do modelo do orientador** (Introdução com Objetivos; Fundamentação Teórica; Metodologia; Resultados e Discussão; Considerações Finais; Referências). Registrar uma emenda à spec 005, que ainda exige Cronograma e Justificativa.
- **D3. Reescrever o ADR-0023 com o corte total** de produto × dicionário e do adaptador por tipo de par (sai de rascunho para proposta final, com aval do autor).
- **D4. Análise de erro: fazer.** Revisão manual qualitativa dos 18 erros do LoRA no teste, com taxonomia e exemplos, para sustentar a análise por tipo de ruído. O plano precisa de uma fase para isso (quem rotula é o autor; o Claude prepara a planilha e a tabela, sem rotular nada nem usar LLM como juiz). Nenhum resultado novo de modelo: só leitura dos erros já existentes.
- **D5. Capa:** forma do modelo (brasão, `\titulo`/`\autor`/`\maketitle`), conteúdo do meu curso (Ciência de Dados para Negócios), sem "Proposta" no preâmbulo.
- **D6. Antes de reescrever o `main.tex`: backup e commit seletivo** (por arquivos nomeados, nunca `git add -A`) do estado atual de `main.tex`, `resultados/`, anotações e docs. O commit é meu; o plano só diz quando e o quê.
- **D7. Corrigir o auditor** (`scripts/auditoria_tcc.py`): o regex de marcadores não pega `[a confirmar…]` nem `[a levantar com o orientador…]`, hoje visíveis no PDF (main.tex linhas ~278, 346, 416, 518). Entra na fase de fechamento, com teste.
- **D8. Triagem dos 46 achados da §8.1 aceita:** 22 no caminho crítico do texto, 10 pendências minhas ou do orientador, 14 paralelos fora do plano.

## Premissas (continuação)

- Os achados da §8.1 do plano cronológico são o inventário de trabalho. Seu plano deve **classificar cada um**: está no caminho crítico do texto, é de documentação/código paralelo (fora do escopo do plano), ou é pendência minha ou do orientador.

## Como conduzir o trabalho

**Etapa 1. Leitura e relatório (uma página, em português).** Já houve uma rodada desta etapa em outra sessão, que levantou os riscos hoje cobertos por D1 a D8; confira os fatos por conta própria (não confie neste parágrafo) e não repita o que as decisões já fecham. Entregue: (1) o que falta para o texto virar o TCC final, por seção do modelo, em ordem de importância, cada item com a evidência (arquivo e linha) e quem decide ou executa; (2) a linha de base: saída do `make auditar-tcc` e se o PDF compila; (3) as **decisões em aberto** que bloqueiam o plano, agrupadas e ordenadas por dependência (o que destrava o quê); (4) inconsistências ou riscos que você achou e que o plano cronológico não cobre. Marque o que é *verificado* (leu ou rodou), *relato* e *suposição*. Espere meu retorno.

**Etapa 2. Entrevista, em rodadas.** Use a ferramenta de perguntas (`AskUserQuestion`), no máximo 4 perguntas por rodada, de múltipla escolha, **com a sua recomendação como primeira opção** e uma frase do porquê. Regras:
- Só pergunte o que não dá para resolver lendo o repositório. Antes de cada rodada, diga em uma linha o que já descobriu lendo.
- Comece pelas decisões que destravam as outras; ao fim de cada rodada, devolva em poucas linhas o que ficou decidido e o que isso muda no plano.
- Pergunte em profundidade quando a resposta mudar o plano; pare de perguntar quando as respostas deixarem de mudá-lo. Aponte conflitos entre o que eu disser e o que os documentos dizem.
- Cubra, no mínimo, estes blocos (o banco abaixo já vem do plano cronológico; não o repita se a resposta estiver no repositório):

  **A. Escopo e narrativa.** O que fazer com as tabelas da EDA do script 02 que comparam com o dicionário e com `tab_recall_blocagem.tex`; aprovar o ADR-0023 (corte total) e quanto da sincronização documental entra neste plano; como descrever as fontes reais do treino (o texto fala em supervisão distante, que o ADR-0015 abandonou); circularidade dos sintéticos gerados pelo mesmo serviço do baseline externo; vazamento residual de 28,4% como limitação.

  **B. Estrutura (modelo do orientador × texto atual).** Já decidido (D1, D2, D5): capa do modelo, sem Cronograma nem Justificativa, esqueleto do modelo. Perguntar só o que resta: Objetivos como subseção da Introdução e "Fundamentação Teórica" no lugar de "Revisão de Literatura" (confirmar, é consequência de D2); **Considerações Finais** (hoje ausente) e Trabalhos Futuros (seção própria ou dentro delas); onde fica a caracterização da base; apêndices; extensão-alvo em páginas e eventual limite do curso.

  **C. Conteúdo e resultados.** O que entra da inferência local e quantização e por qual caminho saem as tabelas (script 06 com descongelamento registrado, ou auxiliar); preços de GPU e do Luna (obter fonte ou retirar os dólares); análise de erro qualitativa dos 18 erros do LoRA (decidido em D4: fazer; perguntar só o formato da taxonomia, o esforço e o prazo da minha revisão manual); promessas não entregues (Recall@K, MRR, embeddings genéricos); correções do trecho da TAIL; nota sobre o HTTP 429 do Luna; tabelas órfãs do template.

  **D. Referências.** Base técnica sem citação (LoRA, bf16, Qwen3.5-2B, Hugging Face/PEFT/TRL, McNemar, Kappa, bootstrap, PR-AUC, TF-IDF, BM25, Levenshtein, Jaccard); forma de citar a TAIL; verificar se há trabalho em português que enfraquece a "lacuna"; quem verifica e em que ritmo (o Claude busca e eu confirmo?); meta de quantidade e diversidade de fontes.

  **E. Linguagem e estilo.** Tamanho do resumo (150–250 ou até 500) e separador das palavras-chave; travessões (`---`); 1ª pessoa; abstract em inglês; se o curso exige declaração de uso de IA na redação e onde ela entra; nível de detalhe técnico para o leitor de ciência de dados para negócios.

  **F. Formatação e entrega.** Exigências da UFPB/curso para o PDF (folha de aprovação, ficha catalográfica, listas); formato de entrega ao orientador; ordem e conteúdo dos apêndices.

  **G. Processo e capacidade.** Data de entrega ao orientador e da defesa; quantas horas por dia eu tenho; divisão do trabalho (o Claude rascunha por blocos e eu reviso, ou o contrário); quando o orientador vê o quê e como entra o aval formal (C4); estratégia de commit e backup (base já decidida em D6: perguntar só o momento e o agrupamento dos commits); os itens de segurança abertos (`test.py` e chaves, host de produção em doc) e quando tratá-los.

  **H. Banca.** Se slides e ensaio de defesa entram neste plano ou ficam em plano à parte.

**Etapa 3. Plano.** Depois da entrevista, entregue o rascunho do plano **no chat** para eu revisar; só depois do meu aval grave em `docs/plano_finalizacao_tcc_2026-12-07.md`. O plano precisa conter:

1. **Registro de decisões** (data, decisão, justificativa, quem decidiu).
2. **Premissas, prazo e capacidade.**
3. **Inventário do que falta, por seção do modelo**: estado atual, fonte de verdade (código, resultado, ADR, doc), ação, dono, esforço estimado, dependências.
4. **Triagem dos 46 achados da §8.1** em: caminho crítico do texto / paralelo fora do plano / pendência do autor ou do orientador.
5. **Fases ordenadas**, cada uma com entradas, saídas, **critério de saída verificável**, skill a usar, quem decide e executa, e estimativa. A sequência deve fechar com: decisões e segurança (inclui D3, D6 e a emenda da spec 005 de D2) → ajustes de scripts/tabelas (inclui o auditor de D7) → análise de erro manual dos 18 erros (D4), antes da redação dos Resultados → ajustes de scripts/tabelas (com aval e descongelamento registrado) → verificação de referências → **redação por blocos** (metodologia como relato, resultados e discussão, ameaças, considerações finais, depois introdução, objetivos, resumo e abstract) → integração, `make latex` e `make auditar-tcc` com zero ERRO → **revisão completa com `revisao-tcc`** (os 7 passes) e ciclo de correção → **lapidação final** (leitura página a página do PDF, simulação de banca, checklist de entrega) → entrega ao orientador.
6. **Calendário dia a dia** até o prazo, com folga declarada.
7. **Riscos e plano B**: o que se corta primeiro se faltar tempo, e o que nunca se corta.
8. **Definição de pronto**: checklist objetivo de aceite do TCC (auditor limpo, números cotejados com as tabelas, referências verificadas, escopo só produto × produto, resumo e abstract coerentes com os resultados, PDF conferido).
9. **Prompts de execução**: para cada fase, o prompt curto que inicia uma sessão limpa para executá-la.

**Etapa 4.** Quando eu aprovar o plano, pergunte se quero que você inicie a Fase 1. Não comece antes.

Comece pela Etapa 1.
