# Índice dos planos de 2026-12-04

> **Atualização de 2026-12-06:** os planos 2 (Luna) e 3 (sem TAIL) foram **executados** e o plano 1 foi **descartado** pelo autor. O estado atual está em `docs/registro_sessoes_luna_semtail_2026-12-06.md`; este índice é histórico.
> Para uma sessão do Claude sem memória da conversa. **Nada foi treinado, inferido, chamado em API paga (a chave só listou modelos) nem commitado.** Os três documentos abaixo nasceram de uma sessão de discussão ponto a ponto; as decisões estão neles. O plano antigo `docs/plano_hp_tail_gpt_2026-12-04.md` foi escrito **antes** dessas decisões e **não foi apagado**; cada novo documento diz o que dele ficou obsoleto.
> Antes de agir, ler `CLAUDE.md`, `AGENTS.md` e `docs/pendencias_autor.md`. Prazos: versão final ao orientador em **07/12**, retorno em 09/12, defesa até **18/12**. O texto de resultados (T19) é a prioridade.

## 1. Os três documentos

| # | Documento | Estado | O que decide |
|---|---|---|---|
| 1 | `docs/plano_hiperparametros_condicional_2026-12-04.md` | **DESCARTADO em 2026-12-06** (sem busca e sem réplica por seed; fica só a config única, seed 42) | protocolo mínimo, réplica por seed, custo, perguntas da banca |
| 2 | `docs/plano_benchmark_gpt6_luna_2026-12-04.md` | Escopo decidido; **faltam confirmações externas** e avais | `gpt-6-luna` zero-shot nos 290 pares do teste, prompt do Qwen, árvore (c)/(a), custo, estatística, código; **desenho fechado em `docs/desenho_baseline_luna_2026-12-04.md`** (opção B, pré-registro, emendas, edições do 06) |
| 3 | `docs/plano_treino_sem_tail_alta_2026-12-04.md` | **Decisões D1 a D8 fechadas em 2026-12-04**; faltam pré-registro, aval para editar o 05 e execução | ablação "sem TAIL" do `pxp` (com sintéticos, 1 treino), só dados da ALTA |

## 2. Ordem sugerida de execução (suposição minha, sujeita ao autor)

1. **T19** (texto da seção de resultados do `main.tex`) com as limitações já decididas (hiperparâmetros, TAIL, validação de 24 positivos). É o que o orientador lê em 07/12. Nenhum dos três planos deve competir com ele.
2. **Pendências baratas e de baixo risco:** `make check` completo (não rodado depois dos fixes do 06), e a varredura por "Llama" residual no repositório (`docs/retomada_sessao_2026-12-03_treino-completo.md` §10).
3. **Plano 2 (Luna):** é o mais barato e o que a banca mais provavelmente pergunta. Começa por perguntas ao contato da Dharma-AI e uma chamada mínima de teste (com ok explícito do autor).
4. **Plano 3 (sem TAIL):** decisões fechadas. Exige editar o 05 e o 06 e regerar registros de congelamento, então é trabalho de depois de 07/12, com alvo em 18/12.
5. ~~**Plano 1 (réplica por seed)**~~ **Descartado em 2026-12-06.**

## 3. Decisões que dependem do autor

**Plano 3:** todas as decisões D1 a D8 foram fechadas em 2026-12-04. Resta ao autor: avalizar a edição do 05 e do 06 com descongelamento registrado, aprovar o pré-registro com sha e executar os passos de upload, registro, treino e inferência.

**Plano 2:**
- Perguntar ao contato da Dharma-AI: `gpt-6-luna` ou `gpt-6-luna-BID`; logprobs e raciocínio mínimo; limites; preços; **teto numérico** (ele disse "pode rodar um tanto mais", sem número); custo da hora de GPU `h100-x1`.
- Dar "ok" explícito para a chamada mínima de teste (nesta sessão foi proibida).
- Escolher a integração no harness: (A) método novo, com descongelamento registrado, ou (B) baseline externo só no 06 (recomendação provisória: B).
- Avalizar a emenda à spec 002 e uma nota no ADR-0013 ("LLM remoto como baseline de inferência, sem rótulo").
- Anotar o tempo de GPU das 7 tasks no webapp (aba "resources", rota com o task id na URL).

**Plano 1:** descartado em 2026-12-06; nada a decidir.

**Gerais:** commit (nada foi commitado); qualquer edição no 05, no 06, em YAMLs congelados e em registros de congelamento exige aval e descongelamento registrado.

## 4. Registro do desenho condicional da TAIL (não tem documento próprio)

Decidido na sessão, **execução condicional** (o autor ainda não sabe se vai prosseguir):

- **Pergunta:** neste benchmark (1.200 pares, 30 positivos, 26 grupos de título), um adaptador novo treinado em validação cruzada agrupada supera Gemini, GPT e DeepSeek? Claim restrito e exploratório; sem generalização para a população (o dump de 20 milhões e o pool de 30 mil títulos da TAIL não estão em disco).
- **Desenho:** 5 dobras agrupadas por título (seed fixa) e balanceadas por positivos; versão **sem os pares só de sufixo `#xxxx`** (19 positivos) como principal e a completa (30) como secundária; treino = benchmark (fora da dobra) **mais** as 23.758 linhas `tail_*` já existentes; checkpoint final fixo; **PR-AUC** principal com bootstrap por grupo; F1 em limiar a priori (0,5 sobre P(A)); Qwen base (sem `model_ref`); comparadores: 3 LLMs, baselines clássicos e um baseline supervisionado barato nas mesmas dobras.
- **Condições:** ADR novo (exceção ao item 5 do ADR-0013 só para esse adaptador); YAML fixo com sha; aval para mexer no 05; só depois do T19 e do plano 2, alvo na versão de 18/12; senão, trabalho futuro com o texto de limitação (resultado da TAIL como exploratório, 57,8% do treino `tail_*`, tabela de dimensionamento).
- **Dimensionamento (estimativas do plano antigo, seção 2.3; Wilson reverificado para 60 e 245 positivos):** IC de recall a ±10 p.p. pede 60 a 120 positivos; a ±5 p.p., 245 a 490.
- **Diagnóstico com limiar oracle na TAIL:** recomendei **não** fazer; o autor não respondeu: tratar como **não feito**.

## 5. Correções a fatos que apareciam nos documentos anteriores

- **Fração TAIL no treino:** **57,8%** (23.758 de 41.071), não 59,5% nem 60%.
- **Saldo da chave:** ~US$ 9,27 de US$ 10 gastos (preço inferido); restam ~US$ 0,7, não ~US$ 7.
- **Conjunto de validação do SFT:** 5.906 linhas = pool da ALTA (1.129 dentro da blocagem + 4.777 fora; 25 `match`), não um conjunto de origens fáceis.
- **B2 restante:** encerrada em 2026-12-02 (ADR-0022, desfecho); a pendência "2.401 aguardando aval" é anterior.
- **Modelo GPT da TAIL:** `gpt-5.4-mini`; não está acessível pela chave. O modelo do benchmark é o `gpt-6-luna`.

## 6. Conflitos com ADRs ou CLAUDE.md, a levar ao autor (nenhum foi decidido)

1. **Congelamento do 05, do harness e do 06** × qualquer extensão (sem TAIL, réplica por seed, método novo no harness): exige descongelamento registrado.
2. **`CLAUDE.md` ("nunca ... LLM-as-judge ... para gerar ou rotular teste ou validação")** × Luna como baseline de inferência: o Luna **prediz** sem rotular, mas a redação pode induzir leitura errada; propor emenda.
3. **ADR-0013 item 5 / ADR-0015 item 2** × `sem_tail` como principal: só por ADR novo.
4. **Propósito original da chave** (validar o fluxo do Generator, D8) × uso como baseline: liberado verbalmente pelo contato da Dharma-AI em 2026-12-04, sem registro escrito.
5. **Spec 002** só prevê o zero-shot do LLaMA e as predições da TAIL: precisa de emenda para o Luna.
