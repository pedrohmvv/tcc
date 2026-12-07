# Spec 002: Baselines clássicos e zero-shot

**Script correspondente:** `scripts/04_baselines.py`
**ADRs relacionados:** 0002, 0006, 0008, 0011, 0013, 0014

## Objetivo
Estabelecer o piso de comparação obrigatório antes de qualquer modelo especializado, com protocolo de avaliação congelado e reutilizado por todos os métodos subsequentes.

## Requisitos funcionais
1. Implementar TF-IDF, BM25, Levenshtein, Jaccard e um método de embeddings genéricos (sem fine-tuning) para o mesmo conjunto de teste.
2. Implementar avaliação zero-shot do Qwen3.5-2B (`Qwen/Qwen3.5-2B`, ADR-0025, que substituiu o Llama 3.2 3B do ADR-0002; mesmo checkpoint-base que será fine-tuned na spec 003) via prompt estruturado para decisão match/não-match — não usar um modelo diferente para este baseline (ver ADR-0002 e ADR-0008: isola o efeito da especialização). O zero-shot roda pelo script 05 (ADR-0019 item 5: mesmo template e mesma leitura de score do fine-tuned, sem adaptador), com limiar e registro próprios; o stub do 04 não é implementado.
3. Usar a mesma blocagem da fatia correspondente (spec 001 / ADR-0006: 1a produto × dicionário, 1b produto × produto) para gerar candidatos antes de aplicar qualquer baseline de ranqueamento.
4. Implementar o baseline "ALTA atual" (ADR-0011): `desc_ref`/`codg_item` como predição de entrada canônica e `match_score` como score de confiança, lidos direto dos brutos **somente após o congelamento do teste**, avaliados no mesmo harness. Vale só para a fatia produto × canônico (secundária, ADR-0014). Reportar duas versões — condicionada aos registros com predição e sobre o total (sem predição = falha) — sem escolher a favorável depois.
5. **Benchmark externo TAIL (ADR-0013), só produto × produto.** Avaliar os baselines clássicos e o LLaMA zero-shot sobre os 1.200 pares da TAIL, **sem blocagem** (os pares já são dados). Importar as predições salvas da TAIL (Gemini, GPT, DeepSeek, TF-IDF) como baselines externos, nunca como substitutos do zero-shot do LLaMA. O limiar vem da validação do TCC, nunca do benchmark; reportar também o TF-IDF "como publicado" e a PR-AUC. Um *golden test* deve reproduzir TP/FP/FN publicados (Gemini Weighted 20/1/10, GPT 13/15/17, DeepSeek 16/26/14, TF-IDF palavra 20/17/10, caractere 19/18/11) antes de qualquer número novo.
6. **Baseline externo de LLM remoto, só inferência (emenda de 2026-12-04).** Avaliar o `gpt-6-luna` (critério pré-registrado: o de menor preço entre os deployments disponíveis), zero-shot, nos 290 pares do teste produto × produto, com o **mesmo template** do adaptador (`formatar_par` do script 05, sha registrado) e resposta só A/B. Entram só `descricao_a` e `descricao_b`; nenhum rótulo é enviado e nenhuma saída vira rótulo (ADR-0013, item 7 e nota de 2026-12-04). **Não substitui** o zero-shot do Qwen (RF2), que continua isolando o efeito da especialização; é um ponto de referência de custo e qualidade contra uma camada de preço, não contra todo LLM. Roda pelo script auxiliar `scripts/baseline_llm_luna.py` (fora da numeração), com pré-registro (`configs/baseline_llm_luna.yaml`) e registro de congelamento próprio; entra no 06 como baseline externo, fora de `METODOS_VALIDOS`. Limiar: regra P2 na validação quando houver logprobs; senão, regra a priori pré-registrada. Comparações: McNemar e ΔF1 ponderado contra o LoRA e contra o Qwen zero-shot, exploratórias e sem correção para múltiplas comparações. Desenho: `docs/desenho_baseline_luna_2026-12-04.md`.

## Requisitos não funcionais
- Harness de avaliação único e congelado: a spec 003/004 deve reutilizar exatamente o mesmo código de cálculo de métricas, não reimplementar.
- Métricas obrigatórias: Precision, Recall, F1 (decisão binária); MRR, Recall@K (ranqueamento pós-blocagem).

## Critérios de aceite
- [ ] Tabela comparativa reprodutível (mesmo seed, mesmo conjunto de teste) para os 7 métodos (5 clássicos + zero-shot + ALTA atual na fatia produto × canônico).
- [ ] Recall@K reportado junto ao recall da blocagem isolada (spec 001), para diferenciar erro de blocagem de erro de ranqueamento.
- [ ] Tabela separada do benchmark externo TAIL, com o *golden test* passando, rotulada como exploratória e como produto × produto.
- [ ] Linha do `gpt-6-luna` nas tabelas do teste produto × produto e tabela de McNemar Luna × Qwen zero-shot, com o pré-registro datado antes de qualquer chamada ao teste (RF6).
