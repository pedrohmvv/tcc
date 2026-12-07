# Retomada: harness de avaliação e baselines lexicais (2026-11-16, continuação)

> **Escrito para:** o autor e uma sessão nova do Claude Code que comece do zero.
> **Complementa** `docs/retomada_sessao_2026-11-16.md` (estado dos dados e da anotação) e o plano
> `specs/004-avaliacao-e-ablacao/plano-harness.md` (decisões e tarefas). Pendências do autor:
> `docs/pendencias_autor.md`.

## 1. Estado em 10 linhas

- **Commit `cf8d72e`** (local, **sem push**, branch `feat/blocagem-produto-x-produto`): harness, 04, as duas
  extrações no 03, `configs/avaliacao.yaml`, `configs/congelamento_avaliacao.json` e 18 arquivos de teste.
- **Congelado em 2026-11-16** (11 insumos, SHA-256). O teste p×p e o benchmark da TAIL foram pontuados
  **uma vez**, depois do congelamento e depois do commit.
- **Baselines lexicais p×p** (TF-IDF, BM25, Levenshtein, Jaccard) com limiar da validação, limiar sem
  pesos, PR-AUC e ICs. Embeddings, LLaMA, script 06 e a fatia p×d **não existem ainda**.
- **`make check` verde (1.394 testes).** Dois testes só rodam onde há dados locais (golden da TAIL e
  equivalência dos estratos); no CI pulam com aviso.
- Este documento e o plano em `specs/004-...` foram commitados em `642d75b` (local, sem push), junto com a
  autorização verbal da TAIL (CLAUDE.md, ADR-0013, C3, diário).

## 2. Comandos (script 04)

| Comando | Efeito |
|---|---|
| `uv run python scripts/04_baselines.py` | só a validação: limiares e ICs (não lê o teste) |
| `… --congelar --data AAAA-MM-DD` | registra o congelamento; **recusa** se já houver saída do teste ou da TAIL |
| `… --teste` | pontua o teste e calcula as métricas; verifica o registro antes; recusa se a saída existir |
| `… --tail` | benchmark externo da TAIL; o golden roda antes de qualquer número |

## 3. Primeiros números do teste (ALTA, p×p, 290 pares; só agregados)

Estimativa ponderada pela população de cada estrato, IC 95% bootstrap estratificado:

| Método | Precisão | Recall | F1 (IC) | F1 sem `autor_adjudicacao` | F1 bruto (290, sem peso) |
|---|---|---|---|---|---|
| TF-IDF | 0,337 | 0,818 | 0,478 (0,381–0,587) | 0,484 | 0,783 |
| BM25 | 0,377 | 0,641 | 0,475 (0,365–0,609) | 0,479 | 0,774 |
| Levenshtein | 0,370 | 0,565 | 0,447 (0,275–0,626) | 0,445 | 0,575 |
| Jaccard | 0,303 | 0,724 | 0,427 (0,331–0,552) | 0,434 | 0,800 |

Leitura, sem extrapolar:

1. **Os ICs são largos e se sobrepõem**: o teste não ordena os quatro métodos.
2. **O F1 bruto (até 0,80) é inflado pelo desenho** (49% de positivos no teste; cerca de 2,6% na
   população ponderada). O ponderado fica entre 0,43 e 0,48. Reportar o bruto sozinho seria enganoso.
3. **Os pares `autor_adjudicacao` mexem pouco** (diferença < 0,01 no F1 ponderado).
4. **A sensibilidade "score ≥ 0,5" não muda P/R/F1**: nenhum método previu positivo no estrato
   `[0.00, 0.50)` (8 pares, todos `nao_match`), então só o TN muda. Como foi desenhada, ela não informa.
5. **O TF-IDF por estrato é degenerado por desenho**: o limiar (0,646) fica abaixo de 0,7 e os estratos
   foram feitos com o próprio score TF-IDF, então em `[0.70, 0.90)` e `[0.90, 1.00]` quase tudo passa.
6. **Os falsos positivos ponderados do TF-IDF vêm sobretudo de três estratos**: `[0.70, 0.90)` (~44%),
   `digito_divergente` (~32%) e `[0.50, 0.70)` (~23%). O `digito_divergente` tem 59 pares e **0 `match`**,
   e cada método erra de 5 a 13 deles: compatível com a hipótese de que métodos lexicais não enxergam
   tamanho. É hipótese; a análise de erro (T16) é quem a testa.
7. **O recall ponderado do TF-IDF depende de um único par**: o `match` de `[0.50, 0.70)` que ele perde
   pesa ~2.089 e responde por todo o falso negativo ponderado. Por isso o IC do recall chega a 1,0.

## 4. Benchmark externo da TAIL (exploratório, produto × produto, 1.200 pares, 30 positivos)

Rodou depois do golden (os cinco TP/FP/FN publicados reproduzidos pelo harness). Limiar dos métodos do
TCC = o da validação ALTA (não o do benchmark); TF-IDF e BM25 com os títulos do benchmark como corpus.
Arquivos completos: `resultados/metricas/tail_benchmark_{metricas,mcnemar}.csv`. IC do F1 por cluster
de títulos (1.068 clusters).

| Origem | Baseline | TP/FP/FN | Precisão | Recall | F1 (IC 95%) |
|---|---|---|---|---|---|
| TCC | Jaccard (limiar 0,556) | 22/29/8 | 0,431 | 0,733 | 0,543 (0,377–0,680) |
| TCC | TF-IDF (0,646) | 24/39/6 | 0,381 | 0,800 | 0,516 (0,361–0,648) |
| TCC | Levenshtein (0,692) | 23/71/7 | 0,245 | 0,767 | 0,371 (0,242–0,492) |
| TCC | BM25 (21,8) | 25/114/5 | 0,180 | 0,833 | 0,296 (0,189–0,400) |
| TAIL | Gemini (weighted) | 20/1/10 | 0,952 | 0,667 | 0,784 (0,625–0,895) |
| TAIL | TF-IDF palavra | 20/17/10 | 0,541 | 0,667 | 0,597 (0,417–0,738) |
| TAIL | TF-IDF caractere | 19/18/11 | 0,514 | 0,633 | 0,567 (0,390–0,711) |
| TAIL | GPT (weighted) | 13/15/17 | 0,464 | 0,433 | 0,448 (0,246–0,609) |
| TAIL | DeepSeek (weighted) | 16/26/14 | 0,381 | 0,533 | 0,444 (0,271–0,589) |

PR-AUC (onde há score): TCC 0,43–0,57 (Jaccard 0,572 a maior); TF-IDF da TAIL 0,579 (palavra) e 0,574
(caractere). Sem os pares de sufixo (1.184 pares, 19 positivos), os F1 caem (TCC: Jaccard 0,414, TF-IDF
0,400, Levenshtein 0,240, BM25 0,208; Gemini 0,710) e a ordem geral se mantém.

McNemar exato pareado (completo), TCC contra a TAIL:

- **Contra o Gemini, os quatro métodos do TCC perdem** (p < 0,001; ΔF1 de −0,24 a −0,49).
- **Contra GPT e DeepSeek, TF-IDF e Jaccard não se distinguem** (p de 0,12 a 0,79; ΔF1 de +0,07 a +0,10,
  com IC cruzando zero). BM25 e Levenshtein ficam abaixo ou iguais.
- **Contra o TF-IDF da TAIL**, o TF-IDF do TCC tem p = 0,005 no McNemar, mas ΔF1 = −0,08 com IC de −0,20
  a +0,05. Os dois testes respondem a perguntas diferentes (pares discordantes contra diferença de F1
  por cluster); não tratar o p-valor isolado como diferença estabelecida.

Leitura: **exploratório e de outro domínio.** O limiar calibrado em supermercado não está na escala certa
para títulos de marketplace, o que explica os 114 falsos positivos do BM25 (score não normalizado). Com
30 positivos, só diferenças grandes de F1 (15 a 20 p.p.) são distinguíveis (ADR-0013). Não extrapolar
para supermercado.

## 5. O que fica pendente

**Do autor**
- **Push**: nenhum commit foi enviado ao remoto (o repositório é público); só com pedido explícito.
- **Edições de spec** (lista em `plano-harness.md` §5, 7 itens) e a decisão sobre ADR do congelamento.
- Autorizações ALTA e Dharma (C1, C2); TAIL (C3): o autor é da TAIL e informou, em 2026-11-16, que o dono
  do projeto autorizou verbalmente o uso e a publicação; backup (B1), GPU/licença/`load_in_4bit` (D1–D4), B2 (A5).
- Escolher o modelo de embeddings (T11).

**Do Claude, em ordem**
1. **T14, script 06**: tabelas `.tex` (baselines, Kappa do reteste e benchmark da TAIL, já liberada),
   gerar por script, nunca à mão. A tabela do Kappa precisa declarar o intervalo de 39 min (ADR-0016).
2. T11 e T12 (embeddings, LLaMA): cada um com **segundo registro aditivo**; as predições já geradas ficam
   protegidas pelo hash, não pelo código.
3. Script 05 (depende de D1–D4) e depois T16 (Cross-Encoder contra os baselines, McNemar, ablação).
4. Fatia produto × dicionário (teste de 100 pares, A4; "ALTA atual", ADR-0011).

## 6. Regras e armadilhas

- **Editar `scripts/harness_avaliacao.py` ou `scripts/04_baselines.py` quebra o registro de propósito**
  (inclusive `ruff format`). Para mudar algo: registrar o motivo e fazer um novo registro.
- `--teste` e `--tail` recusam se a saída existir. Refazer = apagar de propósito, e isso precisa ser
  declarado: o número já foi lido uma vez.
- **`make clean` apaga `resultados/` e os CSVs de `dados/processados/`**, inclusive as planilhas
  anotadas. O `limiares_pxp.csv` é regenerável (`uv run python scripts/04_baselines.py`) e o hash tem de bater.
- **`git add -A` é perigoso**: as quatro `anotacoes_*.csv` casam com `!anotacoes*.csv` do `.gitignore` e o
  `proposta_tcc.docx` está solto na raiz. Adicionar por caminho.
- Nenhum LLM ou gerador gera ou rotula teste ou validação; só o autor anota. `codg_item`, `desc_ref` e
  `match_score` nunca entram em rótulo, treino, validação, blocagem, seleção de pares ou planilha.
- Antes de editar protocolo, ADR, spec ou `main.tex`, pedir aval.

## 7. O que NÃO foi verificado

- Poder estatístico do teste (290 pares) e da TAIL (30 positivos).
- Se o limiar da validação se transfere para a TAIL; qual execução/arquivo a TAIL de fato publicou.
- A tabela de Kappa no `main.tex` (marcador `% [VERIFICAR]`) e o texto novo da §4.1 dentro do PDF.
- `torch`/`peft` em Python 3.14, GPU e VRAM da Dharma-AI.
- O prazo restante das 16 semanas (não consta nos documentos).

## 8. Prompt para a sessão nova

```
Você está retomando o TCC "Entity Matching em Produtos de Supermercado com SLMs Fine-Tuned" (UFPB,
autor Pedro). Responda em português. Leia, nesta ordem: CLAUDE.md, AGENTS.md,
docs/retomada_sessao_2026-11-16_harness.md, specs/004-avaliacao-e-ablacao/plano-harness.md,
docs/pendencias_autor.md e a memória decisoes-harness-avaliacao-p1-p5. Verifique `git status --short`,
`git log --oneline -3` e `make check`. O harness está congelado (configs/congelamento_avaliacao.json):
não edite harness_avaliacao.py nem 04_baselines.py sem pedir. Próximo bloco: T14 (script 06) com plano
curto e TDD com parada no RED. Nada de commit, push ou edição de doc sem pedido.
```
