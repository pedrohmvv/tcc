# Base cronológica do projeto — TCC "Entity Matching em Produtos de Supermercado com SLMs Fine-Tuned"

> **Documento interno de apoio, não é texto do TCC.** Versão de 2026-12-07 (madrugada, Brasília), **aguardando o aval do autor** para virar a referência do projeto. Escopo do TCC conforme decisão do autor de 2026-12-06 (23:28 e 23:31): **só produto × produto**; produto × dicionário aparece apenas no Apêndice 10, rotulado "CORTADO".
> Nenhum arquivo existente foi alterado para produzir esta base. Nada foi commitado.

## 0. Como ler

**Marcações** (em cada afirmação ou linha de tabela):
- **[V] verificado** — lido no arquivo, código ou `resultados/`, ou comando de leitura rodado em 2026-12-06/07.
- **[R] relato** — está num documento do projeto (retomada, registro, memória, pendências), mas não foi reconferido na fonte primária.
- **[S] suposição** — inferência de quem montou a base.

**Fontes de data**, sempre indicadas entre parênteses na linha: `(git <hash>)` para os commits (só existem até 2026-11-16 13:46; o resto não foi commitado); `(ADR-00xx)`; `(diário)`; `(doc <arquivo>)`; `(mtime)` = data de modificação do arquivo no disco; `(transcrição <8 caracteres do id>)` = sessões do Claude Code em `~/.claude/projects/-Users-USUARIO-TCC/`, com o horário convertido de UTC para Brasília (UTC−3). O índice das sessões e das decisões datadas está na seção 2.5.

**Como foi feito.** Leitura por fase e por eixo (fase 1 até 31/10, fase 2 de 01 a 25/11, fase 3 de 26/11 a 03/12, fase 4 de 04 a 06/12; referências e fundamentos; livro de resultados e auditoria; inventário; índice de sessões), por subagentes só de leitura sob as mesmas regras, e consolidação com reconferência pontual dos pontos mais sensíveis (números do teste, McNemar, TAIL, shas dos scripts congelados, `make check`).

**Limites da verificação.**
- Nada da plataforma Dharma-AI foi reconsultado: estados de task, tempos de GPU, versões da biblioteca e preços vêm dos registros em `resultados/treino/` ou de prints/documentos ([V] quando há arquivo; [R] quando só há o documento).
- Credenciais, `.env`, `~/.dharma/` e o conteúdo de `test.py` não foram lidos nem reproduzidos. Endpoints, contas e buckets foram omitidos.
- Os pesos locais (`~/tcc-local-inferencia/`) foram só listados.
- Referências: nenhuma foi verificada em fonte primária nesta base; o estado (a/b/c/d) diz só onde ela aparece. Nenhum campo bibliográfico foi preenchido de memória.
- **Produto × dicionário (cortado):** os resultados, fundamentos e referências dele estão só no Apêndice 10. Na linha do tempo (2), no registro de ADRs (3), no inventário (6) e na auditoria (8) ele aparece apenas como fato histórico ou como item a remover, porque esses quadros são registro fiel do que aconteceu e a cadeia de ADRs depende dele.
- "Data" de um evento sem commit é a melhor fonte disponível (mtime, transcrição, documento); quando divergem, a divergência está registrada.

---

## 1. Estado em uma página (2026-12-07, madrugada)

**O que o TCC é hoje.** Decidir se duas descrições de PDV de lojas diferentes são o **mesmo SKU** (marca, variante e tamanho decidem), com um **Cross-Encoder** implementado como ajuste supervisionado (SFT) do **Qwen3.5-2B + LoRA** em bf16 com rótulo-letra A/B e score P(A), treinado na plataforma Dharma-AI, comparado a 4 baselines lexicais, ao mesmo modelo sem ajuste (zero-shot) e, como referência externa, ao GPT-6 Luna, sobre um **teste padrão-ouro de 290 pares** anotado pelo autor [V].

**Pronto e verificado.**
| Item | Estado | Marca |
|---|---|---|
| Dados e EDA | Base ALTA 30.259 → 29.130 registros (script 01); EDA do script 02 | [V] |
| Blocagem p×p | TF-IDF k=20 congelada em 2026-11-03; recall 93,8% por par (76/81), 97,0% por âncora | [V] |
| Teste | 300 pares sorteados em 6 estratos; 1ª passada 15–16/11; 9 adjudicados pelo autor; **290 pares (142 match / 148 não-match)**; reteste 39 min depois (κ 0,8125 / 0,8955) | [V] |
| Partição | Componente conexo τ=0,7; validação = pool (5.906 pares, 25 match; 24 dentro da blocagem); vazamento residual 23/81 = 28,4% | [V] |
| Treino | SFT `4dcbc8f0`: 41.071 pares (1.974 do autor/B2, 1.139 sintéticos, 23.758 TAIL, resto perturbação e negativos por tamanho) | [V] |
| Execução na plataforma | 11 tasks (1 falhou por GPU, 10 ok); treino real `c55cf9cb` em 03/12, melhor passo 1.400 de 2.568; limiares congelados antes do teste (LoRA 0,890625; zero-shot 0,671875) | [V] arquivos / [R] tempos |
| Resultado principal (teste, ponderado) | LoRA **F1 0,846 [0,678; 0,957]**; Qwen zero-shot 0,477; lexicais 0,427–0,478; McNemar p<0,001 contra todos | [V] |
| Referência externa | GPT-6 Luna F1 0,845; ΔF1 +0,002 [−0,041; 0,045], McNemar 7/8, p=1,0: **sem diferença detectável** | [V] |
| Ablação sem TAIL | F1 0,896; ΔF1 +0,050 [−0,070; +0,204], p=0,81: **empate** pela regra pré-registrada; o pxp segue principal | [V] |
| TAIL (exploratório) | LoRA F1 0,318 (30 positivos); sem sinal de transferência | [V] |
| Inferência local | Mac M4 reproduz a plataforma (H1); 8 bits aceitável (ΔF1 −0,006), 4 bits reprova | [V] |
| Integridade | `make check`: 2.403 testes ok, 1 pulado; shas de 05, 06, harness e inferência local batem com os registros de congelamento | [V] |
| Texto | Seção de Resultados escrita (T19) em 06/12; PDF de 47 páginas sem referência indefinida | [V] |

**O que falta para encerrar o TCC** (ordem de importância; detalhes na seção 9):
1. **Reescrever o `main.tex` como TCC final**, só p×p (decisão de 06/12): resumo/abstract com resultados, preâmbulo de TCC (hoje "Proposta… Projeto I"), Conclusão (não existe), cronograma como relato, metodologia no passado, remoção do p×d e da EDA contra o dicionário, recall da blocagem p×p no texto, inferência local, correção de 2 erros de leitura na TAIL (l.508), "supervisão distante" (abandonada pelo ADR-0015 mas ainda no texto), descrição do score (64 amostras), "desempenho equivalente" (l.543), marcadores abertos. *Autor decide; Claude redige com aval.*
2. **Formalizar o corte do p×d** (ADR-0023 ainda rascunho) e sincronizar ADRs 0013/0014, specs, `CLAUDE.md`. *Autor aprova; Claude escreve.*
3. **Commit e backup**: último commit 16/11; 33 arquivos modificados e 140 não rastreados; `resultados/` é ignorado pelo git; anotações do autor sem cópia remota; `test.py` na raiz com string de aparência de credencial. *Só o autor.*
4. **Referências**: o .bib tem 15 entradas, todas citadas, mas LoRA, Qwen, McNemar, Kappa, bootstrap, TF-IDF/BM25 etc. não têm citação; TAIL sem forma de citação. *Autor verifica em fonte primária.*
5. **Externos**: aval formal do orientador (C4, nunca registrado), preços com fonte (contato da Dharma-AI), rotação da chave do Azure, aviso sobre `revisions/best/`. *Autor, orientador, Dharma.*
6. **Defesa (18/12)**: sem slides; checklist ainda template. *Autor.*

**Datas-limite** [R] (docs de pendências e índice de 04/12): versão ao orientador 07/12, retorno 09/12, defesa até 18/12. O cronograma do TCC só traz semanas; pela regra dele, 07/12 é o início da semana 15 (rascunho completo ao orientador) [S].

### 1.1 Fatos de cada fase (base do resumo acima)

#### Fase 1 (até 31/10)
- Proposta v3 aprovada (parecer de 2026-08-15, nota 10,0) entrou no repo em 2026-09-17 (`9bb66d5`); `main.tex` foi atualizado para p×p em 2026-10-31 (`dea0757`), sem tag `proposta-v3` [V].
- Base ALTA: 30.259 registros brutos → 29.130 após remover 1.129 duplicatas exatas (script 01, ADR-0012); 8 redes, 7 locais, PB 10.286 / PI 9.881 / CE 8.963 [V].
- EDA do script 02 pronta e regenerada sobre a base limpa em 2026-10-31: ruído de PDV medido (unidade colada 90,3%, sem acento 74,2%, inversão entre lojas 1,35%, 21 grafias de unidade, 3.723 hapax) [V].
- Colunas do matcher ALTA (`codg_item`, `desc_ref`, `match_score`) fora de `dados/processados/` por assert, proibidas como rótulo (ADR-0010/0011/0012) [V].
- Regra de match p×p = mesmo SKU (marca, variante e tamanho decidem), no protocolo desde 2026-10-31 (ADR-0013) [V].
- Produto × produto virou a fatia e o teste principais em 2026-10-31 (ADR-0014) [V].
- Nenhum gerador ou LLM rotula teste ou validação (ADR-0004 emendado pelo ADR-0013); Dataset Generator suspenso em 31/10 [V].
- Benchmark da TAIL (1.200 pares, 30 positivos) definido como teste externo exploratório só p×p; TAIL também como treino p×p (ADR-0013) [V].
- Confiabilidade só por teste-reteste intra-anotador; o segundo anotador pedido pelo parecer foi recusado e declarado como limitação [V].
- Ao fim de 31/10: anotação do teste, partição, treino e baselines ainda não começados; 1.2b (blocagem p×p) era o próximo passo do caminho crítico [R].

---

#### Fase 2 (01–25/11)
- Pool cego p×p anotado pelo autor numa tarde (2026-11-03): 75 âncoras, 11.002 pares únicos, 81 `match`, 37 `incerto`; blocagem congelada em TF-IDF k=20, recall 93,8% (76/81) por par, 97% por âncora [V].
- Teste p×p: 300 pares sorteados em 2026-11-04 (6 estratos, `prob_inclusao` por par); 1ª passada 15–16/11 (140/141/19); teste final **290 pares (142 `match`, 148 `nao_match`)**, 9 deles `autor_adjudicacao` (ADR-0018) [V].
- Reteste feito 39 min depois da 1ª passada (desvio do ADR-0005, ADR-0016 ainda "Proposto"): κ 3 classes 0,8125, binário 0,8955 — só limite superior de consistência [V].
- Partição por componente conexo, τ = 0,7: treino 12.656 / validação 9.953 / teste 6.312 produtos; validação = pool, **5.906 pares com só 25 `match`**; vazamento residual 23/81 = 28,4% [V].
- 5.929 (linhas do pool com os dois lados na validação) − 2 pares duplicados − 21 `incerto` = 5.906 (os docs de 11-13 explicam errado) [V].
- Supervisão distante por marca+tamanho abandonada (precisão 3,1%); treino p×p = parte A (14.200: 8.200 `neg_tamanho` + 6.000 perturbados) + TAIL (23.758) + B2 do autor; em 11-16 o treino tinha 37.958 pares, 63% da TAIL [V]/[R].
- Auditoria cega da parte A (11-22): positivos 99/100, negativos 50/50 na 1ª passada [V].
- Harness congelado em 2026-11-16 (11 insumos por SHA-256) antes de pontuar o teste uma única vez; baselines lexicais com F1 ponderado 0,43–0,48 e ICs sobrepostos; F1 bruto até 0,80 é artefato do desenho [V].
- 2026-11-25: varredura da Dharma-AI (CD-01..39) leva ao ADR-0019 (SFT com rótulo A/B, score P(A)), ADR-0020/0021; harness descongelado só para `cross_encoder_lora`; GPUs sem previsão; dados declarados públicos (C1/C2 encerradas) [V].
- Só d88b755 foi ao remoto (16/11 13:46); cf8d72e e 642d75b estão locais e tudo de 17/11 em diante está sem commit [V].

---

#### Fase 3 (26/11–03/12)
- Modelo final: `Qwen/Qwen3.5-2B` (revision `15852e8c…`, ADR-0025, troca decidida em 2026-12-01) + LoRA r16/α32, treinado na plataforma Dharma em 2026-12-03 (task `c55cf9cb`, 2.568 passos, 2 épocas, ~20 min); melhor checkpoint passo 1.400 (eval_loss 0,0037).
- SFT usado: `tcc-em-pxp-sft-4dcbc8f0` — 41.071 pares de treino (48,9% match), dos quais 1.974 B2 do autor, 1.139 sintéticos e 23.758 `tail_*`; validação/teste/TAIL `30b26cd4`/`60c94a8a`/`9a9b5ce7` (1.129/290/1.200, sem rótulo na plataforma).
- 1.139 positivos sintéticos de treino (Dataset Generator, deployment "Luna", lote final 2026-12-01), gerados **depois** de o piloto pré-registrado dar `nenhum_passa`; filtros posteriores declarados; 2ª conferência cega 36/36; custo ≈ US$ 9,27 de 10 a preço inferido.
- B2 encerrada em 2026-12-02 (planilha: 1.087 match, 899 nao_match, 17 incerto); triagem por LLM (Claude) só ordenou a leitura de pares de treino, nenhum rótulo de LLM entrou; a B2 deixou de ser amostra sem viés.
- Limiares congelados em 2026-12-03 antes de qualquer inferência de teste: LoRA 0,890625; zero-shot 0,671875 (registros `configs/congelamento_avaliacao_pxp_*.json`, shas conferem hoje).
- 11 tasks na plataforma (1 FAILED por GPU defeituosa, 10 DONE): 2 treinos de smoke, 1 treino real, 8 inferências (2 smoke, 3 LoRA, 3 zero-shot); score por amostragem K = 64 satura (LoRA validação: 1.025 de 1.129 pares com score 0).
- Acesso migrado em 2026-12-01 para proxy Keycloak/VPN, sem ClearML (ADR-0024); download das saídas só resolvido em 2026-12-03 via perfil SSO da Dharma.
- 06 rodou de verdade em 2026-12-03 com 2 bugs corrigidos (gate BM25 sem escala; "LLaMA" → "Qwen zero-shot"); exportação congelada nessa data; relatório atual é de 12-06.
- Ablação `sem_sintetico` nunca rodada: o efeito dos sintéticos não foi medido (ADR-0022, emenda 12-01 noite).
- Nada do período foi commitado (último commit 2026-11-16); diário sem entradas de 11-16 a 12-06.

---

#### Fase 4 (04–06/12)
- Luna (`gpt-6-luna-2026-09-22`, zero-shot, modo (a) 3 execuções + maioria, limiar 0,5 a priori — desvio declarado do modo (c) por logprobs saturados no piloto): F1 pond. 0,845 [0,679; 0,955] contra 0,846 do LoRA; ΔF1 +0,002 [−0,041; 0,045], McNemar 7/8, p=1,0 → **sem diferença detectável**, não "equivalente" [V].
- Custo do Luna no teste: 870 chamadas válidas, 75.534 + 3.480 tokens, 0 de raciocínio, US$ 0,106 a **preço inferido**; gasto total da fase US$ 0,110. Chamadas feitas pelo Claude a pedido explícito do autor em 12-06 [V].
- Ablação sem TAIL (pré-registrada, aprovada 12-06 14:36): SFT 17.313 linhas, 1.084 passos, ckpt 400; F1 0,896 vs 0,846; ΔF1 +0,050 [−0,070; +0,204], McNemar 8/10 p=0,81 → **empate**; o pxp segue principal [V].
- Descongelamentos registrados: 06 `28b0caec→717c0d92` (12-04, antes do Luna); 05 `2dc1b16c→7d4f3a92` e config de exportação `23b50cf8→0b73facd` (12-06, antes da variante); todos os shas atuais conferem com os registros [V].
- Plano 1 (busca de HP e réplica por seed) descartado pelo autor em 12-06 16:11; vale config única, seed 42, declarada como limitação [V].
- T19 escrito em 12-06 (~14:19) + subseção de ablação (16:08); PDF de 47 páginas sem referência indefinida; marcadores abertos nas l.196, 278, 280, 295, 333, 346, 416, 518 [V].
- Inferência local (Mac M4 16 GiB): L1 reproduz a plataforma (H1 cumprida na validação e no teste; F1 0,847); M8 aceitável (ΔF1 −0,006, 2 trocas, 2,30 GB); M4 reprova (5 trocas, limite −0,0502); 0,19–0,23 s/par; quantização reduz memória, não tempo [V].
- Custo em dólar só para a plataforma, a preços de lista colados sem fonte primária (US$ 4,79–11,06/GPU-h); sem custo em dólar da energia local (decisão do autor 12-06 23:08) [V/R].
- O `main.tex` não reflete a inferência local e tem trechos defasados (l.318/320, 541–543) e uma frase "desempenho equivalente" (l.543) a corrigir [V].
- Nada commitado; `resultados/` ignorado pelo git; `configs/template_prompt_pxp.yaml` não rastreado; chave do Azure a rotacionar; preços a confirmar com o contato da Dharma-AI [V/R].


---

## 2. Linha do tempo por fases

Cada fase traz primeiro a tabela cronológica (| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |) e depois o detalhe de cada frente. As tabelas de ADRs foram para a seção 3; contradições, pendências e o produto × dicionário, para as seções 8, 9 e 10.

### 2.1 Fase 1 — da proposta (jun/2026) até 31/10/2026

#### 1. Linha do tempo

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| F1-0 template | 2026-06-07 18:56–20:15 | Primeiro commit: repositório-modelo genérico (churn de telecom, 8 formatos abnTeX2, notebooks, scripts de churn). Nada de EM. | (git 565139d, 809bb69, 2ec1f0a, 56b1288); `git grep 'entity matching\|ALTA'` vazio nesses commits | — | — | [V] |
| F1-a proposta v1/v2 | 2026-06-16 12:02 | `proposta_tcc.docx` (fora do LaTeX): EM em produtos ALTA; 2 subtarefas (intra-base e catálogo–dicionário ~1.500 entradas); candidatos Phi-3 Mini / Gemma 2 2B / LLaMA 3.2 3B; comparar Cross-Encoder, Bi-Encoder e híbrido; hipótese "superará de forma estatisticamente significativa"; 3 mecanismos de dados (semi-automático, supervisão distante pelo dicionário, perturbação de tokens); alvo BRACIS/ENIAC/PROPOR. Rodapé diz "Junho de 2025". | (mtime proposta_tcc.docx); `pandoc proposta_tcc.docx -t plain` | autor | ~1.500 entradas no dicionário | [V] |
| F1-a | 2026-08-13 09:14–11:57 | Repo-modelo: suíte de testes em 3 camadas, `uv`, CI do GitHub Actions, Python 3.14, pre-commit; `8bbe54c` des-rastreou Makefile/pyproject/uv.lock (quebrou o CI, achado em 17/09) e templates LaTeX não usados. | (git 115b947, 4a8ed81, 0de6836, ceb6ae7, 55aae7b, 868c3a2, 15ca3ec, 8bbe54c) | autor | — | [V] |
| F1-a | ~2026-08-13 11:13 | ADRs 0001–0009 redigidos (mtime de 0001, 0003, 0008, 0009 = 08-13 11:13); docs-modelo `reuniao_orientacao`, `brainstorm`, `fichamento` criados e **nunca preenchidos**. | (mtime docs/adr/0001,0003,0008,0009; mtime docs/reuniao_orientacao.md etc. 08-13 09:50) | autor | 9 ADRs | [V] datas; [S] que foram redigidos nesse dia |
| F1-a parecer | 2026-08-15 | Parecer de "Projetos em Ciência de Dados I" (avaliador Prof. Jorge Henrique Norões Viana; orientador Prof. Hilton Ramalho): **Aprovado, nota 10,0**, modalidade artigo científico; 5 recomendações (ver §3). PDF no disco desde 09-10 08:43. | (doc docs/parecer/2026-08-15-parecer-avaliador.pdf, 2 págs., texto extraído com PyMuPDF); (mtime PDF) | avaliador | 5 recomendações; rec. 1 e 2 "de maior peso" | [V] |
| F1-a proposta v3 | 2026-09-17 15:02–15:15 | Proposta v3 entra no repo como `latex/tcc_artigo/main.tex` (Cross-Encoder único; LLaMA 3.2 3B principal, Gemma 2 2B secundário; foco catálogo–dicionário com fatia suplementar p×p de ~50–100 pares "sem retreinamento"; teste 300–500 pares; teste-reteste; respostas ao parecer: tabela de critérios do SLM, argumento contra 10–30B, `fig_pipeline.tex`, LoRA/bf16 explicados; marcadores `[a confirmar]`/`[a levantar]`). Também: ADRs 0001–0009, specs 001–005, protocolo, skills, rules; scripts renomeados (02–06 esqueletos `NotImplementedError`); templates LaTeX extras removidos; CI re-rastreado. | (git 9bb66d5, 4e3020d, 6caa3cb, ce5d700, f3982e4, c4afa04, fbfafa8, 0509845, 970354a, 91ea306, 95ca8fc) | autor | v3: "30.260 registros", 1.593 entradas, 8 redes | [V] |
| F1-a | 2026-09-17 | 1ª entrada do diário: MLflow escolhido para tracking; formatos LaTeX legados removidos; risco aberto: acesso à GPU Dharma; achado: CI dependia de arquivos des-rastreados. `make check` verde (9 passed, 1 xfailed), CI verde run `35257779601`. | (diário 2026-09-17); (doc plano_desenvolvimento.md §1.0) | autor | 9 testes | [R] (CI e testes não reconferidos) |
| F1-a plano | 2026-09-17 (escrito) / 2026-10-31 (commit) | `docs/plano_desenvolvimento.md`: Fases 0–6, 16 semanas, conflitos D1–D19 (D1 dicionário sem marca/tamanho; D2 colunas do matcher ALTA; D7 autorizações; D8 gatilho do modelo; D13 30.259 ≠ 30.260; D14 tag `proposta-v3`). Declara que "a proposta v3 é o `main.tex`". | (doc plano_desenvolvimento.md, linhas 7, 17, 37–245); (git bca0bb0 adiciona 747 linhas em 10-31) | autor + agente (Cursor) | 30.259 registros, 1.593 entradas, PI 10.909 / PB 10.387 / CE 8.963 (base bruta) | [V] |
| F1-b higiene | 2026-09-28 08:34–08:44 | Resolve D1 (dicionário = produto genérico, "tamanho diferente é match" no p×canônico), D2 → **ADR-0010** (colunas `codg_item`/`desc_ref`/`match_score` proibidas como rótulo), D10 (MLflow em spec/skill), D4 (parecer versionado), D5 (exceção `anotacoes*.csv` no .gitignore), D6 (regra tabela gerada × manual), D17 (`ruff format --check` no `make lint`), D18/D19 (resíduos de churn, `核心`, erratas). | (git b224d8d, 069df7f, 7c1818a, e1c715b, 4fa9c36, 6014ee0, e98f4ed, 6cc3ebd, f98a277) | autor aprova; agente redige | — | [V] |
| F1-b EDA | 2026-09-28 08:52–16:24 | Script 02 implementado por tarefas 1.1.1–1.1.5: contagens, taxonomia de ruído, `match_score`, tabela de heterogeneidade **gerada de dados reais** (substitui a tabela manual da v3, que mostrava entradas canônicas com marca e tamanho inexistentes — D1 conflito 3), figura por `source`, sobreposição entre lojas. | (git 38be9ab, a20c557, 2e6adda, b5d3c9c, f0ad1b7, 9d2c563, 129748d) | agente implementa; autor interpreta (1.1.7 pendente no docstring) | — | [V] |
| F1-b EDA textual | 2026-09-30 11:42–12:09 | EDA "PLN 1/6–6/6": comprimento bruto × dicionário, n-gramas com anotação de ruído, vocabulário/hapax/Jaccard entre lojas, inversão de ordem entre lojas, grafias de unidade, exemplos reais de ruído; fix de `≥` no LaTeX. | (git 858d3c2, 53fd50d, d43725f, ece6182, 4cfd4a6, 1557fbc, 1d08e3f, 730b358) | agente | — | [V] |
| F1-c dados | 2026-10-06 11:13 | **ADR-0011**: verificação mostrou `codg_item` preenchido em 80,8%, 100% dos códigos existem no dicionário e `desc_ref` = `desc_alim` → as colunas são predições de um matcher em produção; passam a ser permitidas como baseline "ALTA atual" (só fatia p×dicionário), proibidas como rótulo/treino/validação/anotação/seleção de pares; papéis das colunas (só `description`/`desc_alim` entram no modelo). | (git 99e391f); (ADR-0011) | autor | 80,8% / 19,2% sem predição | [R] percentuais |
| F1-c | 2026-10-06 11:15 | Notebook de sanity check dos brutos (veredito: 0 bloqueantes, 8 warnings); ADR-0011 emendado para permitir diagnóstico estrutural agregado; jupyter no grupo dev. | (git fe67bb1, 7947c64, dcc4753); (doc limpeza_dados.md cabeçalho) | autor | 0 bloqueantes, 8 warnings | [R] veredito |
| F1-c limpeza | 2026-10-06 11:44 | Limpeza C1–C5 implementada **no script 03** (RF0) + notebook de EDA narrativa + `docs/limpeza_dados.md`; pyarrow declarado. | (git aa2bffd, f48401b, be7a379, f79d717) | autor | 30.259 → 29.130 | [V] |
| F1-c desvio | 2026-10-06 12:04–12:11 | **Mesmo dia, limpeza movida para o script 01 (ADR-0012)**: EDA passa a descrever a base limpa (com duplicatas, PI era o maior estado; sem elas PB passa à frente). Saídas `produtos_limpos`/`dicionario_limpo`/`relatorio_limpeza.json` gravadas às 12:11. **Só commitado em 10-31.** | (mtime ADR-0012 12:04, script 01 12:06, dados/processados/*.parquet e relatorio 12:11); (git 2be7ee6 e a8f428c, 10-31) | autor (rejeitou EDA sobre a base bruta) | PB 10.286 / PI 9.881 / CE 8.963 | [V] |
| F1-d TAIL | 2026-10-31 16:23–17:37 | Varredura somente leitura do clone da TAIL (`invoice-data-normalizer/`, commit `9d010ec`) → `docs/relatorio_impacto_tail.md`; prompt da análise; rascunho de e-mail de autorização (**não enviado**). Achados: benchmark de 1.200 pares MeLi com 30 positivos (12 de 3 famílias, 9 quase idênticos), 0 positivos de supermercado, 2 versões de rótulos divergentes em 4 linhas, sem LICENSE, nenhum conjunto de pares de treino. Cenários A–D; recomendado D. | (mtime prompt 16:38, rascunho_email 17:25, relatório 17:37, dados/brutos/tail/baseline_predictions.csv 16:23); (doc relatorio_impacto_tail.md §0–§1) | autor decide cenário D | 1.200 pares, 30 positivos; F1 Gemini 0,784 (recomputado no relatório) | [R] números da TAIL |
| F1-d | 2026-10-31 | Decisões do autor (relatório, "Decisões 1–6"; diário): **cenário D** (ALTA domínio/teste principal; TAIL só treino p×p + teste externo exploratório); **duas regras de match** (p×dicionário = categoria e variante; p×p = SKU); kit/promoção e marca própria **declarada no texto** = não-match em p×d; **dois adaptadores LoRA** (contra a recomendação de modelo único); **Dataset Generator suspenso (D-5)**; **sem segundo anotador** (D-6); plano da blocagem (amostra cega, varredura de k). Aval do orientador "informado pelo autor, não formalizado"; autorização da TAIL só verbal. | (diário 2026-10-31 #1); (doc relatorio_impacto_tail.md "Decisões do autor"); (ADR-0013) | autor | — | [V] (registro documental) |
| F1-d blocagem 1a | 2026-10-31 ~18:30–19:29 | Blocagem p×dicionário no script 03 (TF-IDF e BM25 sobre tokens de palavra, dedupe por texto normalizado). Autor anotou amostra cega de 50 produtos sem ver candidatos. **TF-IDF, k=20 congelados** em `configs/blocagem.yaml`. | (mtime configs/blocagem.yaml 18:35, resultado_blocagem_amostra_cega.md 19:29); (git a8f428c); `resultados/metricas/recall_blocagem.csv` | autor (método e k) | 42 com entrada, 8 `sem_entrada`; recall@20 85,7%; teto 90,5% | [V] |
| F1-d inversão | 2026-10-31 19:14 | **ADR-0014**: produto × produto passa a ser fatia e teste principais; p×dicionário vira secundária completa (adaptador, blocagem 1a e teste menor). Motivo: a blocagem lexical contra o dicionário perde abreviação/morfologia (4/42 = 9,5% na amostra; 1.959/28.240 = 6,9% da base sem nenhum candidato). Reverte parcialmente o ADR-0007. | (ADR-0014; mtime 19:14); (diário 2026-10-31 #2) | autor | 9,5%; 6,9% | [V] |
| F1-d tabela | 2026-10-31 19:26 | Tabela de heterogeneidade da Introdução regenerada só com **6 pares do mesmo SKU conferidos pelo autor** (`configs/eda.yaml`), substituindo pares "mesma entrada do dicionário" (que são SKUs diferentes sob a nova regra). Todas as métricas de EDA regeneradas às 19:26. | (configs/eda.yaml; mtime resultados/metricas/*.csv 19:26; latex/tcc_artigo/tabelas/tab_heterogeneidade_exemplos.tex) | autor (confirma pares) | 20 candidatos → 6 confirmados | [V] |
| F1-d commits | 2026-10-31 19:31–19:32 | 5 commits: .gitignore do clone TAIL; blocagem + tabela; ADRs 0012–0014 e emendas a 0004/0006/0007/0011; sincronização de specs, skills, protocolo, plano, diário, pauta do orientador; `main.tex` reescrito para o ADR-0014 (Resumo, §1, objetivos, §4.1–4.4, §4.7 com 30.259 → 29.130, hipótese, trabalhos futuros, figura do pipeline, cronograma; marcadores `[a definir]`/`[a confirmar]`). | (git 76c4b3e, a8f428c, 2be7ee6, bca0bb0, dea0757) | autor | — | [V] |
| F1-d estado | 2026-10-31 | Estado no fim do dia: M1 (ground truth, fim da Semana 6) **não cumprido**; anotação do teste, partição e geração de treino não iniciadas; scripts 04–06 esqueletos; 1.2b (blocagem p×p) aberta no caminho crítico. O relatório assume Semana 1 = 14/set (hoje = fim da Semana 7), "a confirmar". | (doc plano_desenvolvimento.md §6 log 2026-10-31); (doc relatorio_impacto_tail.md §0); (diário) | — | — | [R] |
| F1→F2 | 2026-10-31 20:13 → | Sessão do Claude Code começa a 1.2b (p×p) na branch `feat/blocagem-produto-x-produto`; pertence à fase seguinte. | (transcrição 9305b0f2, 1º timestamp 2026-10-31T23:13Z) | — | — | [V] |

---

#### 2. Commits do git até 2026-10-31, por tema

Total no repositório: 66 commits (`git log --all`); 60 até 31/10 [V]. `origin/main` parou em `95ca8fc` (2026-09-17); o `main` local está em `dea0757` e nunca foi empurrado; o trabalho de 28/09 a 31/10 foi publicado via `origin/feat/blocagem-e-fatia-principal` [V]. Nenhuma tag git (a `proposta-v3` do D14 nunca foi criada) [V].

| Tema | Data | Commits | Marca |
|---|---|---|---|
| A. Repositório-modelo (churn), sem nada de EM | 06-07 | 565139d first commit; 809bb69 scripts de pipeline; 2ec1f0a tabelas LaTeX de comparação; 56b1288 config e docs | [V] |
| A. Infra do modelo (testes, uv, CI, Python 3.14) | 08-13 | 115b947 suíte 3 camadas + uv; 4a8ed81 pre-commit; 0de6836 Makefile = CI; ceb6ae7 ruff; 55aae7b/15ca3ec tipagem; 868c3a2 Python 3.14; 8bbe54c des-rastreia arquivos pessoais e templates | [V] |
| B. Adaptação ao EM e proposta v3 | 09-17 15:02–15:15 | 4e3020d ADRs 0001–0009; 6caa3cb specs 001–005; ce5d700 protocolo; f3982e4 skills e rules; c4afa04 AGENTS/CLAUDE/README; fbfafa8 remove notebooks e testes de churn; 9bb66d5 **proposta v3 em main.tex** + figura do pipeline e tabelas; 0509845 remove 7 formatos abnTeX2; 970354a scripts renomeados e esqueletos; 91ea306 diário; 95ca8fc re-rastreia Makefile/pyproject/uv.lock | [V] |
| C. Higiene e decisões do plano | 09-28 08:34–08:44 | b224d8d granularidade do dicionário = produto genérico; 069df7f ADR-0010; 7c1818a MLflow; e1c715b .gitignore (parecer, anotações); 4fa9c36 parecer PDF; 6014ee0 regra tabela gerada × manual; e98f4ed erratas; 6cc3ebd resíduos de churn; f98a277 `make lint` = CI | [V] |
| D. EDA (script 02) | 09-28 08:52–16:24; 09-30 11:42–12:09 | 38be9ab contagens; a20c557 taxonomia de ruído; 2e6adda `match_score`; b5d3c9c heterogeneidade de dados reais; f0ad1b7 figura por source; 9d2c563 docstring; 129748d sobreposição entre lojas; 858d3c2 regra de artefatos do 02; 53fd50d comprimento (PLN 1/6); d43725f n-gramas (2/6); ece6182 vocabulário/Jaccard (4/6); 4cfd4a6 inversão (5/6); 1557fbc unidades (6/6); 1d08e3f exemplos de ruído (3/6); 730b358 fix LaTeX | [V] |
| E. Colunas do ALTA, sanity check e limpeza | 10-06 11:13–11:44 | 99e391f ADR-0011; dcc4753 jupyter; 7947c64 ADR-0011 permite diagnóstico estrutural; fe67bb1 notebook sanity check; f79d717 pyarrow; aa2bffd limpeza RF0 (no script 03); f48401b notebook EDA narrativa; be7a379 `limpeza_dados.md` | [V] |
| F. TAIL, blocagem 1a, ADRs 0012–0014, proposta atualizada | 10-31 19:31–19:32 | 76c4b3e ignora clone TAIL; a8f428c blocagem lexical + tabela de mesmo SKU (inclui limpeza no 01 e `anotacoes_amostra_cega.csv`); 2be7ee6 ADRs 0012–0014 e emendas a 0004/0006/0007/0011; bca0bb0 sincroniza specs/skills/protocolo/plano/diário/pauta; dea0757 main.tex conforme ADR-0014 | [V] |

##### Commits de 2026-11-01 a 2026-11-16 (só listados, sem análise)

| Hash | Data | Assunto |
|---|---|---|
| ed73c66 | 2026-11-16 13:44:49 | docs: registra ADRs 0015, 0016 e 0018, emenda ao protocolo e retomada de 2026-11-16 |
| 4501620 | 2026-11-16 13:44:59 | docs(latex): declara o desvio do reteste e a adjudicacao pelo autor na secao 4.1 |
| d88b755 | 2026-11-16 13:44:59 | feat(pipeline): blocagem produto x produto, particao, teste final, reteste, adjudicacao e pares da TAIL |
| 68e948a | 2026-11-16 14:04:06 | Merge pull request #2 from pedrohmvv/feat/blocagem-produto-x-produto |
| cf8d72e | 2026-11-16 16:48:45 | feat(avaliacao): harness congelado, baselines lexicos p x p e registro de congelamento |
| 642d75b | 2026-11-16 17:08:16 | docs: plano do harness, retomada, diario e autorizacao verbal da TAIL |

---

#### 3. Proposta, parecer e plano

##### 3.1 Versões da proposta
| Versão | Onde | Data | Conteúdo-chave | Marca |
|---|---|---|---|---|
| docx (v1 ou v2) | `proposta_tcc.docx` (raiz) | mtime 2026-06-16; texto diz "Junho de 2025" | 3 SLMs candidatos sem escolha; comparar Cross/Bi/híbrido; hipótese com significância garantida; "métodos clássicos foram analisados e mostram-se insuficientes" sem evidência | [V] |
| "v2" com parecer do orientador | não está no repo | antes de 08-15 [S] | ADR-0007 e ADR-0008 citam "parecer do orientador (v2)" (ambiguidade de foco; hipótese forte demais) | [R] |
| v3 (aprovada) | `git show 9bb66d5:latex/tcc_artigo/main.tex` (427 linhas) | commit 2026-09-17 | LLaMA 3.2 3B + LoRA bf16; Cross-Encoder único (Bi/híbrido = trabalho futuro); foco catálogo–dicionário + fatia p×p ~50–100 pares; teste 300–500; teste-reteste ≥50%/≥7 dias; McNemar + efeito + IC; "30.260 registros" (errado); marcadores `[a confirmar]` (Dharma por escrito, abertura de dados, 4-bit) e `[a levantar]` (patente) | [V] |
| v3 + ADR-0014 | `dea0757` | 2026-10-31 19:32 | p×p principal, 2 adaptadores, Generator não assumido, recall da blocagem por tabela gerada, 30.259 → 29.130 | [V] |

`main.tex` foi reescrito no lugar; sem a tag `proposta-v3`, a v3 só existe em `9bb66d5` [V].

##### 3.2 Parecer do avaliador (2026-08-15) — pontos e atendimento até 31/10 (e situação hoje, só indicada)
| # | Recomendação | Atendimento até 2026-10-31 | Situação posterior (não analisada aqui) | Marca |
|---|---|---|---|---|
| Apreciação | Problema relevante, lacuna PT-BR/PDV, ground truth como contribuição, baselines congelados, redação incremental (60% na Semana 8) como pontos fortes; ponto mais frágil = escolha do modelo-base | — | — | [V] |
| Factibilidade | Caminho crítico = padrão-ouro (Semanas 3–5); antecipar a caracterização quantitativa | EDA feita em 09-28/09-30, limpeza em 10-06 | M1 não cumprido em 31/10 | [V] |
| 1 | Justificar modelo-base, por que só 3 candidatos, descartar 10–30B/MoE com argumento | v3 (09-17): tabela de critérios + argumento de portabilidade para o ALTA; ADR-0002 "Revisão": reafirmado sem alteração | Modelo trocado para Qwen3.5-2B (ADR-0025, 2026-12-01): a justificativa original ficou defasada | [V] |
| 2 | Segundo anotador (Kappa inter-anotador) | **Não atendido**: ADR-0005 "Revisão" reafirma teste-reteste; 10-31 decide não usar anotador da TAIL (D-6); limitação declarada no `main.tex` §4.1 | Sem mudança | [V] |
| 3 | Autorização formal da empresa, abertura do repo/teste, avaliar patente antes da defesa | **Aberto** em 31/10 (D7; marcadores na v3; rascunho de e-mail à TAIL não enviado) | Dharma informal e dados públicos (2026-11-25, ADR-0021); TAIL verbal (11-16); patente: `main.tex` linha 416 ainda diz "a conversa ainda não ocorreu" | [V] |
| 4 | Diagrama único do pipeline + explicar LoRA, bf16, supervisão distante, negativos difíceis, blocagem | `fig_pipeline.tex` na v3 (09-17), revisado em 10-31; LoRA/bf16 e blocagem explicados na v3 §4.2–4.3 | — | [V] (negativos difíceis não conferido) |
| 5 | Sustentar empiricamente a insuficiência dos métodos clássicos ou reapresentar como hipótese | v3 deixou "[resultado sumário ... a inserir]"; em 10-31 reescrito como hipótese, com evidência descritiva da EDA | Baselines lexicais rodaram em 11-16 (fase seguinte) | [V] |

##### 3.3 Outros documentos pedidos
| Documento | Estado | Marca |
|---|---|---|
| `docs/reuniao_orientacao.md` | Modelo vazio (placeholders `_DD/MM/AAAA_`, exemplo de LightGBM). **Não há ata de nenhuma reunião de orientação no repositório.** | [V] |
| `docs/brainstorm.md` | Modelo vazio (exemplo de churn) | [V] |
| `docs/fichamento.md` | Modelo vazio (exemplo Hastie et al.) | [V] |
| `docs/pauta_reuniao_orientador_tail.md` | Pauta para validar cenário D, duas regras, 2 adaptadores, ADR-0014; data "[a marcar]" | [V] |
| `docs/plano_desenvolvimento.md` | Status "proposto — aguarda validação"; cabeçalho "Última revisão 2026-09-17", mas tem log de 10-31 (D20–D22); não foi tocado depois de 10-31 18:49 | [V] |

---

#### 5. Dados (ALTA) e EDA

##### 5.1 Brutos e limpeza
| Item | Valor | Fonte | Marca |
|---|---|---|---|
| Extrato | `dados/brutos/todos_mercados_2026-09-10.csv`, coleta pontual de 10/09/2026 (12h28–12h40 segundo o `main.tex` §4.7), 8 APIs/redes | (doc dados/brutos/README.md; mtime 09-10 09:42) | [V] arquivo; [R] horário |
| Registros brutos | 30.259 × 13 colunas (v3 dizia 30.260, erro corrigido em 10-31) | relatorio_limpeza.json | [V] |
| C1 duplicatas exatas | 1.129 removidas (3,7%), concentradas em `extra_api` 1.028 e `chegou_a_feira_api` 100 | relatorio_limpeza.json; limpeza_dados.md | [V] total; [R] por fonte |
| Base limpa | **29.130** registros, 12 colunas (sem `codg_item`/`desc_ref`/`match_score`) | `.venv/bin/python` sobre produtos_limpos.parquet | [V] |
| C2 texto repetido na mesma loja | 185 grupos / 394 linhas marcados (não removidos) | relatorio_limpeza.json | [V] |
| C3 preço inválido | 1 marcado | idem | [V] |
| C4 dicionário | remove `Unnamed: 3`, `Unnamed: 4`; 1.593 entradas × 3 colunas | idem; parquet | [V] |
| L1–L4 | `codg_item` ausente 19,2%; `cod_padrao` 82,7% = 99 (não usado); unidade estruturada ausente 5,8% (und) / 2,0% (unit); um único dia de coleta | limpeza_dados.md | [R] |
| SHA-256 extrato | `8f6e566f…344a841b` = registrado no relatório | `shasum` agora | [V] |
| SHA-256 dicionário | **registrado `5348868e…` ≠ atual `0e53255c…`** (ver Contradições) | `shasum` agora | [V] |

Scripts: **01** (`scripts/01_coleta_dados.py`) valida schema mínimo dos brutos, aplica C1–C5 e grava `produtos_limpos.parquet`, `dicionario_limpo.parquet`, `relatorio_limpeza.json`; brutos imutáveis [V]. **02** (`scripts/02_analise_exploratoria.py`, 1.337 linhas) lê a base limpa e só lê o bruto para `match_score` (deduplicado por C1); produz os CSVs de `resultados/metricas/`, tabelas/figuras `tab_*`/`fig_*` em `latex/tcc_artigo/` e `resultados/figuras/distribuicao_source.png`; `configs/eda.yaml` fixa seed 42, 20 candidatos e 6 pares confirmados [V]. `resultados/metricas/` não é versionado (só `.gitkeep`) [V].

##### 5.2 Métricas de EDA (base limpa, geradas em 2026-10-31 19:26) — só ALTA, sem dicionário
| Métrica | Valor | Arquivo | Marca |
|---|---|---|---|
| Registros; `product_id` distintos; descrições distintas | 29.130; 26.016; 28.602 | estatisticas_descritivas.csv | [V] |
| "Estabelecimentos" (valores de `location`); redes (`source`) | 7; 8 (ajuba e chegou_a_feira dividem "PB, João Pessoa, Pedro Gondim" = 3.343) | estatisticas_descritivas.csv; distribuicoes_categoricas.csv | [V] |
| Por estado | PB 10.286; PI 9.881; CE 8.963 | distribuicoes_categoricas.csv | [V] |
| Por rede | extra 9.206; guedes 6.943; pinheiro 6.045; chegou_a_feira 1.851; diniz 1.625; ajuba 1.492; atacadao 1.293; mateus 675 | idem | [V] |
| Sobreposição ingênua entre lojas (texto normalizado idêntico em >1 `source`) | 2,1% (piso, subestima) | estatisticas_descritivas.csv; docstring | [V] |
| Taxonomia de ruído (fração dos 29.130) | unidade colada 90,3%; sem acentuação 74,2%; caixa alta 24,0%; abreviatura 3,4% (detector só pega `C/`, `S/`, `aprox.`, `und.`) | taxonomia_ruido.csv; script 02 | [V] |
| Comprimento das descrições da base | média 38,7 caracteres (mediana 36); 6,28 tokens (mediana 6) | comprimento_descricoes.csv (séries `_bruto`) | [V] |
| Vocabulário da base | 13.846 tipos brutos; 10.031 normalizados; 3.723 hapax; 1.397 dis legomena; 5.976 tokens exclusivos de uma loja (2.253 com freq ≥ 2) | vocabulario.csv | [V] |
| Jaccard de vocabulário entre lojas | 0,078 (guedes × mateus) a 0,369 (extra × pinheiro) | jaccard_lojas.csv | [V] |
| Inversão de ordem entre lojas | 376 de 27.814 grupos (1,35%) | inversoes_ordem.csv | [V] |
| Grafias de unidade | 21 formas; grama: g 12.397, G 3.122, GR 1.091, gr 27, Gr 1; ml/ML/Ml/mL; kg/Kg/KG; l/L/LT/lt; und/UN/un/Und/UND | formas_unidade.csv | [V] |
| N-gramas | top-10 de 1, 2 e 3-gramas com exemplo e marca de ruído (top: `750ML` 2.326, `VINHO` 1.960) | ngramas.csv | [V] |
| Exemplos de ruído | 12 (3 por tipo: abreviação, tipografia, unidade, inversão) | exemplos_ruido.csv | [V] |
| Heterogeneidade (Introdução) | 20 candidatos de mesmo SKU entre lojas → 6 confirmados pelo autor | candidatos_heterogeneidade.csv; configs/eda.yaml | [V] |

Saídas de EDA que comparam com o dicionário (comprimento bruto × dicionário, cobertura/OOV do vocabulário canônico, `match_score` do matcher ALTA) foram para o bloco PXD no fim.

---

#### 6. TAIL (essencial)
| Item | Conteúdo | Marca |
|---|---|---|
| O que é | Liga acadêmica de IA da UFPB (o autor é membro); pipeline zero-shot de normalização de títulos com LLMs; repositório `TailUFPB/invoice-data-normalizer`, commit `9d010ec` | [R] |
| Benchmark | 1.200 pares de anúncios do Mercado Livre, rótulo "mesmo SKU", um anotador, **30 positivos** (300 aleatórios + 900 estratificados por `difflib`); predições salvas de Gemini, GPT, DeepSeek e TF-IDF; o próprio artigo diz que 30 positivos não bastam para ajustar um cross-encoder (TAIL p.9) | [R] (relatorio_impacto_tail.md §1) |
| Limites achados | 0/30 positivos de supermercado; 12 de 3 famílias; 9 quase idênticos; arquivo de rótulos versionado diverge em 4 linhas; sem LICENSE; sem pares de treino; `reproduce.py` não reproduz a Tabela 2 | [R] |
| Decisão (ADR-0013, 10-31) | ALTA = domínio; TAIL só no treino p×p (positivos de variantes + negativos minerados, partição por grupo de título) e como teste externo exploratório p×p (McNemar contra predições salvas, bootstrap por cluster, limiar da validação do TCC); predições da TAIL nunca são rótulo; nada versionado até autorização escrita | [V] |
| Depois | Autorização verbal registrada em 11-16 (fora da fase) | [V] |

---

#### 7. Protocolo de anotação (`docs/protocolo_anotacao.md`)

Regra vigente para a fatia que fica no TCC (p×p): match só se **mesmo SKU** — mesma composição, marca, variante e tamanho/quantidade; unidade equivalente exata (0,9L = 900ML) é match; abreviação, inversão e ruído tipográfico não impedem match; marca diferente (inclusive própria × nacional), tamanho diferente, kit/promoção × avulso, variante diferente e categoria diferente da mesma marca são não-match; sem informação suficiente → `incerto` [V]. Kappa calculado por tipo de par; sem segundo anotador [V].

| Data | Mudança | Evidência | Marca |
|---|---|---|---|
| 2026-08-13 (data no texto) / 09-17 (commit) | v1: uma regra para os dois tipos (SKU com marca), tamanho `[DECISÃO PENDENTE]`; ~250–450 p×canônico, ~50–100 p×p; caractere espúrio `核心` | (git ce5d700) | [V] |
| 2026-09-28 | Granularidade resolvida: dicionário = produto genérico, tamanho diferente = match no p×canônico; erratas | (git b224d8d, e98f4ed) | [V] |
| 2026-10-31 | Regras separadas por tipo de par (ADR-0013); kit/promoção e marca própria declarada = não-match em p×d; §2.1 amostra cega e `sem_entrada`; p×p vira fatia principal (ADR-0014) | (git bca0bb0) | [V] |
| 2026-11-16 | Adjudicação pelo autor (`autor:` / `autor_adjudicacao`, ADR-0018) | (git ed73c66) — fora da fase | [V] |
| hoje | Arquivo idêntico ao `HEAD` (`git diff` vazio); cabeçalho ainda diz "Última atualização 2026-10-31" e "ainda não validado com o orientador" | `git diff HEAD` | [V] |

---

#### 8. Diário de pesquisa até 31/10
| Entrada | Conteúdo essencial | Marca |
|---|---|---|
| 2026-09-17 | Status do repo; commits organizados; LaTeX legado removido; pyproject com dependências reais; scripts renomeados; 01 reescrito; testes 3 camadas. Decisões: MLflow; remover formatos LaTeX. Riscos: GPU Dharma não confirmada; CI quebrado por arquivos des-rastreados. | [V] |
| 2026-10-31 (#1) | Análise de impacto da TAIL; cenário D; duas regras; ADR-0013; protocolo revisado; pauta e e-mail (não enviado); plano da blocagem. Decisões: 2 adaptadores; Generator suspenso; sem 2º anotador; aval do orientador não formalizado; TAIL verbal. Riscos: cronograma atrasado; sem fonte de treino p×d. | [V] |
| 2026-10-31 (#2) | Blocagem 1.2a (TF-IDF, k=20), amostra cega anotada, teto 90,5%; ADR-0014. Achado: 1.959/28.240 sem candidato. Riscos: ADR-0007 revertido; 1.2b não medida. | [V] |
| Lacuna | Nenhuma entrada para 09-28, 09-30 e 10-06 (EDA, ADR-0010/0011/0012, sanity check, limpeza) | [V] |

---

#### 9. Decisões revogadas, desvios e falhas da fase
| Data | Item | Marca |
|---|---|---|
| 08-13 → 09-17 | Makefile/pyproject/uv.lock des-rastreados quebraram o CI; re-rastreados em `95ca8fc` | [V] |
| 09-17 → 09-28 | Tabela de heterogeneidade da v3 escrita à mão com entradas canônicas inexistentes (marca e tamanho); substituída por dados reais | [V] |
| 09-17 | v3 com "30.260 registros" (off-by-one); corrigido em 10-31 | [V] |
| 09-17 | MLflow decidido; depois substituído (ClearML no ADR-0020 e sem ClearML no payload no ADR-0024, fora da fase) | [V] |
| 09-28 → 10-06 | ADR-0010 previa assert de descarte das colunas na ingestão; ADR-0011 troca o mecanismo e abre o uso como baseline | [V] |
| 10-06 11:44 → 12:04 | Limpeza implementada no 03 e movida para o 01 no mesmo dia (ADR-0012); a mudança só foi commitada em 10-31 | [V] |
| 09-28 → 10-31 | Tabela de heterogeneidade com pares "mesma entrada do dicionário" trocada por pares do mesmo SKU (regra p×p) | [V] |
| 09-17 → 10-31 | Foco p×dicionário (v3, ADR-0007) invertido para p×p (ADR-0014) | [V] |
| 10-31 | Generator suspenso (D-5); recomendação de modelo único rejeitada pelo autor (2 adaptadores) | [V] |
| até 10-31 | M1 (ground truth fechado, fim da Semana 6) não cumprido | [R] |

---

### 2.2 Fase 2 — 01/11 a 25/11/2026

#### 1. Linha do tempo

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| 2 | 2026-11-03 16:18–16:46 | Anotação do lote 1 do pool cego p×p (âncora + lista, `ferramentas/anotador_pool.html`) | `dados/processados/pool_cego/lote_01.csv` timestamps min/max | autor anota | 25 âncoras, 3.825 linhas, 30 `match`, 20 `incerto`, todas âncoras concluídas | [V] |
| 2 | 2026-11-03 16:47 / 17:10–17:58 | Lote 2 gerado e anotado | `ancoras_lote_02.csv` (mtime 16:47); `lote_02.csv` timestamps | regra de parada Q2 (alvo 30 âncoras com positivo) | 3.464 linhas, 22 `match`, 8 `incerto` | [V] |
| 2 | 2026-11-03 17:59 / 18:05–18:21 | Lote 3 gerado e anotado; parada do pool por alvo | `ancoras_lote_03.csv` (mtime 17:59); `lote_03.csv` timestamps | parada por alvo (autor) | 3.719 linhas, 29 `match`, 9 `incerto`. Pool: 11.008 linhas = 11.002 pares únicos (6 vistos dos dois lados), 8.598 produtos, 75 âncoras, 33 com positivo, 81 `match`, 37 `incerto` | [V] |
| 2 | 2026-11-03 | Congelamento da blocagem p×p: TF-IDF, k=20 (mesmo da 1a) | comentário de `configs/blocagem_pxp.yaml`; `resultados/metricas/recall_blocagem_pxp.csv` | autor congela método e k | recall por par 93,8% (76/81); acerto por âncora 97,0% (32/33); BM25 k=20 95,1% (77/81); k=100 TF-IDF 100% | [V] números; IC95% bootstrap por âncora 88,9–98,6% só no YAML [R] |
| 2 | 2026-11-03 18:28 | T9: taxas de positivos por faixa de score (top-20 do pool) para calibrar o teste | `resultados/metricas/taxas_positivos_por_faixa_pxp.csv` (mtime) | — | 1.479 pares no top-20, 76 `match`, 24 `incerto`; taxa de match 0,4% em [0;0,3) até 72% em [0,9;1]; 586 pares de dígito divergente, 0 `match` | [V] |
| 2 | 2026-11-03 | D-13: alocação do teste "cenário C", ~45% positivos esperados (faixa 33–53%); estratos exclusivos incluindo `texto_identico` e `digito_divergente` (20%) | `configs/blocagem_pxp.yaml` (`n_por_estrato`) | autor | 12 / 60 / 100 / 100 / 20 / 8 = 300 | [V] config; ~45% é estimativa [R] |
| 2 | 2026-11-03/04 | Conversa com contato da Dharma-AI sobre CPT: 4 condições de ablação, ganho esperado pequeno | memória `cpt-condicoes-experimentais-gustavo.md` | sem decisão; CPT opcional, ADR-0017 reservado e nunca escrito | ~29 mil descrições, 0,4–0,6 M tokens (não medido) | [R] |
| 2 | 2026-11-04 00:01 | T10: sorteio estratificado dos 300 pares do teste p×p (sem rótulo) | `dados/processados/pares_teste_pxp.csv` (mtime; 300 linhas, colunas `id_a,id_b,estrato,prob_inclusao`) | — | 600 produtos distintos (cada produto em ≤ 1 par); `prob_inclusao` 2,34e-05 a 0,0397 | [V] |
| 2 | 2026-11-13 (madrugada) | Sessão longa (Claude): T10b planilha do teste + `anotador_teste.html`; T11 partição por componente; T12 conjuntos; B2; parte A; medição da TAIL; montagem do treino | `docs/retomada_sessao_2026-11-13.md` §3.2; `pares_b2_pxp.csv` (mtime 11-13 02:11); `configs/pares_treino_pxp.yaml` (mtime 02:30) | autor aprova cada bloco (D1–D12) | 746 testes verdes (doc) | [R] testes; mtimes [V] |
| 2 | 2026-11-13 | D1: partição por componente conexo, τ = 0,7 mantido; teste = componentes que tocam os 300 pares; validação = componentes do pool fora do teste; treino = resto; sem 80/20 (`proporcao_treino` obsoleta). τ = 0,8 e ampliar o pool medidos e descartados | `configs/blocagem_pxp.yaml`; `resultados/metricas/particao_pxp.csv`; código `particionar_componentes` (scripts/03, l. 2512) | autor | treino 8.682 comp./12.656 prod. (43,8%, maior 50); validação 3.650/9.953 (34,4%, maior 132); teste 175/6.312 (21,8%, maior 452) | [V]; τ=0,8 (52 `match`, vazamento 56,8%) [R] |
| 2 | 2026-11-13 | Vazamento residual medido | `resultados/metricas/vazamento_residual_pxp.csv` | aceito como limitação (autor) | 23 de 81 `match` do pool com lados em componentes diferentes = 28,4%; 56 dos 81 `match` caem em componentes do teste; só 25 sobram para a validação | [V] |
| 2 | 2026-11-13 | D2/D3: validação = pool anotado, rótulo do autor; limiar nunca por F1 bruto na validação | `validacao_pxp.parquet`; requirements spec 001 | autor | 5.906 pares, 25 `match`, 5.881 `nao_match` (ver §3) | [V] contagem; decisão [R] |
| 2 | 2026-11-13 | Investigação de viabilidade da supervisão distante (só leitura): inviável | `specs/001-…/design-treino-pxp.md` §2–3; ADR-0015 Contexto | autor abandona a RF2 (D6) | tamanho texto×coluna 11.279/11.280; tamanho diferente ⇒ não-match 3.283/3.283; marca+tamanho precisão 3,1% (350 disparos, 11 `match`); cos≥0,7+tamanho 15,7%; só tamanho 1,6% | [R] (scripts de medição ficaram no scratchpad, não versionados — design §2) |
| 2 | 2026-11-13 | D5: opção B2 (autor anota pares do treino com mesmo tamanho e cosseno ≥ 0,5); planilha gerada | `pares_b2_pxp.csv` (3.974 pares, 3.072 produtos, score 0,500–1,0); `anotacoes_treino_b2_pxp.csv` | autor | faixas 1.648/930/1.013/383; estimativa 1,5–5,5 h e ~430 positivos (extrapolado de 25) | [V] contagens; estimativas [R] |
| 2 | 2026-11-13 | ADR-0015 redigido (Proposto): rótulos de treino p×p sem supervisão distante; 4 fontes (`neg_tamanho`, `pos_*`, `autor_b2`, TAIL) | `docs/adr/0015-…md`; commit ed73c66 | direção aprovada pelo autor em 11-13; texto só aceito em 2026-12-01 | — | [V] |
| 2 | 2026-11-13 | Parte A gerada (receita aprovada D7; mesma loja incluída D8; tabela fechada de abreviações D9) | `pares_treino_auto_pxp.parquet`; `configs/pares_treino_pxp.yaml` | autor | 14.200 pares: 8.200 `neg_tamanho` (1.500/3.000/3.000/700 por faixa; 5.107 = 62% da mesma loja [R]) + 6.000 positivos (ordem 2.116, ruído 1.978, unidade 1.333, abreviação 573) | [V] totais por origem |
| 2 | 2026-11-13 | Bugs/erros corrigidos na sessão: contagens de negativos infladas (linhas direcionadas: 127 mil → 91.916 únicos); `gravar_planilha_teste_pxp` ignorava `nome_arquivo`; 13 `pos_ordem` mudavam o tamanho (barrados pela barreira crítica, corrigido com blocos de tamanho); alocação [0,5;0,7) inviável (3.099 com teto → 3.000); fixture de integração vazia; mineração de abreviações com ~50% de lixo descartada | `docs/retomada_sessao_2026-11-13.md` §12; design-treino-pxp §8–9 | Claude corrige, autor informado | — | [R] |
| 2 | 2026-11-13 | Treino montado só com a parte A; medição do clone TAIL (`invoice-data-normalizer/`, commit 9d010ec) | retomada 11-13 §7.5–7.6 | autor: TAIL "só uso local" naquele dia (D4) | treino 14.200; TAIL: 26.927 pares únicos de variante, 11.543 preservam tamanho, 13.085 sem tamanho; benchmark 1.200 pares/2.267 títulos | [R] |
| 2 | 2026-11-15 19:03 → 2026-11-16 11:30:50 | A1: primeira passada dos 300 pares do teste p×p | `anotacoes_teste_pxp.csv` (mtime 11-16 11:30) | autor anota | 140 `match`, 141 `nao_match`, 19 `incerto`; 11 pares em 15/11, 289 em 16/11; tempo ativo ~28,5 min (mediana 4 s entre salvamentos; 5,7 s/par segundo o diagnóstico) | [V] |
| 2 | 2026-11-16 (manhã) | T10c reteste implementado; planilha gerada no mesmo dia **sem trava de data** (erro do Claude) e anotada | `anotacoes_teste_pxp_reteste.csv` (150 pares, timestamps 12:09:50–12:18:50); `configs/blocagem_pxp.yaml` (`n_reteste: 150`, `seed_reteste: 43`) | R1: 150 pares estratificados, `incerto` no sorteio, Kappa 3 classes e binário (autor); R2: seguir sem esperar 7 dias por prazo (autor) | intervalo 39 min (0,65 h); 70 `match`, 72 `nao_match`, 8 `incerto`; 9 min (3,6 s/par) | [V] |
| 2 | 2026-11-16 12:25–12:27 | Kappa do reteste com `--aceitar-intervalo-curto`; ADR-0016 (Proposto) redigido: desvio do ADR-0005 | `resultados/metricas/kappa_reteste_pxp.csv` (mtime 12:25); ADR-0016 (mtime 12:27) | autor aceita como "consistência de curto prazo", não teste-reteste | κ 3 classes 0,8125 (concord. 89,3%, n=150); κ binário 0,8955 (94,8%, n=134); `intervalo_minimo_cumprido=False`; matriz: dos 15 `incerto`, 7 repetiram, 3→`match`, 5→`nao_match` | [V] (matriz recalculada das planilhas) |
| 2 | 2026-11-16 | `incerto` não vira 3ª classe do modelo; reavaliar após contar `incerto` da B2 | memória `decisao-incerto-como-classe-adiada.md` (mtime 11:56) | autor (R3) | pool 37, teste 19 | [R] |
| 2 | 2026-11-16 12:56–13:22 | A2: adjudicação dos 19 `incerto` em arquivo separado; fonte nova `autor:`; 2 pares "Não é possível saber…" voltam a `incerto` por ordem do autor; ADR-0018 aceito; protocolo §3.5 emendado | `anotacoes_teste_pxp_adjudicacao.csv` (19 linhas, todas com prefixo `autor:`, timestamps 12:56:42–13:08:21; mtime 13:22); ADR-0018 | autor (R4, R5) | 2 `match`, 7 `nao_match`, 10 `incerto` mantidos (6 em [0,7;0,9), 3 em [0,9;1], 1 dígito divergente) | [V] |
| 2 | 2026-11-16 13:35 | Teste final p×p composto (`--teste`) | `teste_pxp.parquet` (290 linhas); `resultados/metricas/teste_pxp_resumo.csv` | — | 290 pares: 142 `match`, 148 `nao_match`; `fonte_rotulo` 281 `autor_primeira_passada` + 9 `autor_adjudicacao`; 580 produtos; por estrato ver §4 | [V] |
| 2 | 2026-11-16 | P5 TAIL: D1–D6 aprovados (tamanho vale para variantes e NF; sem tamanho fica fora; quase-duplicata ≥0,9 contra benchmark; sem holdout; teto 10 pares/grupo NF; negativos só tamanho diferente 1:1; marca trocada pelo LLM aceita e declarada) | `configs/pares_tail_pxp.yaml`; `resultados/metricas/pares_tail_pxp_resumo.csv` | autor | 23.758 pares: 11.719 `tail_variante` (11.543 old_attack + 176 attack.csv [R]), 160 `tail_nf` (de 694 após filtro), 11.879 `tail_negativo`; 0 grupos excluídos por quase-duplicata; maior cosseno com benchmark 0,684 [R] | [V] contagens |
| 2 | 2026-11-16 | Treino p×p montado (parte A + TAIL + 0 da B2) | retomada 11-16 §1 | — | 37.958 pares = 14.200 + 23.758 + 0 (TAIL = 63% do treino); 982 testes | [R] (o `treino_pxp.parquet` atual foi regerado em 12-02 com B2: 39.932) |
| 2 | 2026-11-16 13:44:49–13:44:59 | Commits ed73c66 (docs/ADRs/specs), 4501620 (`main.tex` §4.1: desvio do reteste e adjudicação), d88b755 (pipeline 1b, +14.419 linhas) | `git log`, `git show --stat` | autor pediu o commit | ver §8 | [V] |
| 2 | 2026-11-16 13:46:22 | **d88b755 enviado ao remoto** (`update by push` no reflog de `origin/feat/blocagem-produto-x-produto`) | `git reflog show origin/feat/blocagem-produto-x-produto` | — | branch local hoje "ahead 2" (cf8d72e, 642d75b não enviados) | [V]; ver CONTRADIÇÃO 2 |
| 2 | 2026-11-16 | Plano do harness: decisões P1–P5 (métrica por estrato + ponderada; limiar só na validação dentro do top-20, reponderado; Recall@K/MRR não se aplicam ao p×p; embeddings em CPU com modelo a escolher; predições da TAIL copiadas para `dados/brutos/tail/`) | memória `decisoes-harness-avaliacao-p1-p5.md` (mtime 16:56); `configs/avaliacao.yaml` (comentários); `specs/004-…/plano-harness.md` | autor | `seed 42`, `n_boot 10000`, `nivel 0,95`, 4 métodos lexicais | [V] config; decisões [R] |
| 2 | 2026-11-16 16:11 | Script 04 na validação: limiares por método (validação restrita à blocagem) | `resultados/metricas/limiares_pxp.csv`, `validacao_pxp_por_estrato.csv` (mtime 16:11) | regra P2 | 1.129 pares dentro da blocagem (24 `match`), 4.777 fora (1 `match`); limiar TF-IDF 0,646 (F1 pond. 0,505, PR-AUC 0,398); BM25 21,8; Levenshtein 0,692; Jaccard 0,556 | [V] |
| 2 | 2026-11-16 16:48:45 | Commit cf8d72e: harness, 04, extrações `atribuir_estratos` e `pares_unicos_do_ranking` no 03, `avaliacao.yaml`, `congelamento_avaliacao.json` (11 insumos SHA-256) e 18 arquivos de teste | `git show --stat cf8d72e` | autor | +6.268 linhas | [V] |
| 2 | 2026-11-16 16:49 | Teste p×p e benchmark TAIL pontuados **uma vez**, depois do congelamento e do commit | mtime de `baselines_pxp_*.csv`, `tail_benchmark_*.csv` = 16:49 | — | ver §5 | [V] |
| 2 | 2026-11-16 17:08:16 | Commit 642d75b: plano-harness, retomada do harness, diário (entrada 11-16), autorização **verbal** da TAIL em CLAUDE.md/ADR-0013/C3 | `git show 642d75b` | autor (membro da TAIL) declara autorização verbal do dono do projeto | 1.394 testes (doc) | [V] commit; testes [R] |
| 2 | 2026-11-16 (rodada), registrada 11-25 | Sessão de diagnóstico somente leitura | `docs/retomada_sessao_2026-11-25_diagnostico.md` | — | confirma 1.394 testes, κ, backup `~/Desktop/TCC_backup_2026-11-16/`, repo público | [R] |
| 2 | 2026-11-20 14:57–17:32 | B2: autor anota na planilha original | `anotacoes_treino_b2_pxp.csv` (mtime 17:32, congelada desde então) | autor | 617 anotados: 203 `match`, 403 `nao_match`, 11 `incerto`; 3.357 pendentes | [V] |
| 2 | 2026-11-20 | Achado: pares da B2 repetem o mesmo par de textos; emenda ao ADR-0015 (um par por par de textos, `chave_texto_par` estrita); planilha derivada `--b2-restante` (3.725 linhas = 617 copiadas + 3.108 pendentes); `consolidar_planilhas_b2` | ADR-0015 "Emenda de 2026-11-20"; design-treino-pxp §11 | autor | 549 de 3.974 pares repetidos (214 grupos); 249 pendentes deixam de precisar de anotação; transitividade decidiria 126 pendentes, não aprovada [R] | [V] linhas; resto [R] |
| 2 | 2026-11-20 a 11-23 | B2 restante anotada | `anotacoes_treino_b2_pxp_restante.csv` timestamps por dia | autor | até 11-25: 417 `match`, 891 `nao_match`, 16 `incerto` (~1.324 pares únicos); 11-20: +70/+114/+2 além dos 617 copiados; 11-22: 74/223/1; 11-23: 70/151/2. O desfecho final é de 2026-12-02 (fora da fase) | [V] |
| 2 | 2026-11-22 12:14–12:28 | Auditoria humana às cegas da parte A (seed 44) | `configs/auditoria_parte_a_pxp.yaml`; `anotacoes_auditoria_parte_a_pxp.csv`; `resultados/metricas/auditoria_parte_a_pxp*_1a_passada.csv` e sem sufixo | autor | 1ª passada: positivos 99/100 (IC95% exato 0,946–0,9997; 24/25 em `pos_ordem`), `neg_tamanho` 50/50 (IC 0,929–1,0), 0 `incerto`; após ver a chave o autor declarou lapso no único erro → arquivo sem sufixo 100/100. ~8,6 min ativos | [V] |
| 2 | 2026-11-25 13:05 | Clone `dharma-ai/` e varredura (6 leituras por área, sem executar): `docs/conflitos_dharma_ai.md` (CD-01..35) e `apoio-dharma/referencia/` | `docs/conflitos_dharma_ai.md` cabeçalho; memória `varredura-dharma-ai-conflitos.md` | — | main `9599560f4` = v0.5.10; dev `3de434897` | [R] |
| 2 | 2026-11-25 | Aprovadas A1, A2, A6, A8, A10; ADR-0019 (SFT rótulo A/B, score P(A)), ADR-0020 (ClearML), ADR-0021 (aceito em parte), emenda ADR-0002 (Instruct + revision); MLflow e extra `finetuning` saem; script 05 vira esqueleto montar/submeter/importar; `main.tex` atualizado | ADRs 0019–0021; `docs/retomada_sessao_2026-11-25.md` | autor | — | [V] ADRs; resto [R] |
| 2 | 2026-11-25 15:49 | Descongelamento pontual do harness: `METODOS_VALIDOS` + `cross_encoder_lora` | `configs/congelamento_avaliacao.json` (`descongelamentos[0]`, mtime 15:49); `git diff HEAD -- scripts/harness_avaliacao.py` (+2 linhas) | autor (A10), antes de qualquer predição do fine-tuned | sha harness 61565098… → 717e1a5c… (confere com o arquivo atual) | [V] |
| 2 | 2026-11-25 | C1 (Dharma) e C2 (ALTA) encerradas: dados públicos, autorização informal da Dharma, pode citar a plataforma | ADR-0021 itens 6–7; `pendencias_autor.md` C1/C2; memória `dados-publicos-e-autorizacao-informal-dharma.md` | autor | — | [V] |
| 2 | 2026-11-25 13h34–15h24 | Conversa com contato da Dharma-AI: `HFDecisionSFT` ainda esqueleto, seguir com modelo de linguagem; probabilidade satura ~99%; GPUs fora sem previsão; chave GPT (US$ 10) para "validar o fluxo" do Generator → CD-36..39 | memória `conversa-treuke-2026-11-25-decisao-gpt-gpu.md`; conflitos CD-36..39 | autor mantém ADR-0019; modelo de decisão = trabalho futuro | — | [R] |
| 2 | 2026-11-25 | Emenda ao ADR-0013 (D-5): só teste de fluxo isolado (≤30 docs, ≤3 exemplos/doc, entrada só do treino, saída fora do repo e de partições) | ADR-0013 "Emenda de 2026-11-25" | autor | — | [V] |
| 2 | 2026-11-25 ~17:35–17:55 | Backup `~/Desktop/TCC_backup_2026-11-25/`; chave GPT recebida e posta no `.env` da raiz (valor [omitido]); teste de conectividade a pedido do autor | memória `conversa-treuke…`; `pendencias_autor.md` B1, D8 | autor | 3 deployments listados | [R] |
| 2 | 2026-11-25 19:01–20:41 | Teste de fluxo do Generator (`generate`) local em memória com `gpt-6-luna`: rodada 1 reprovada pelo autor (c1 ≈ cópia, Jaccard 1,00; c2 genérico); rodada 2 concluída com metas pré-registradas falhando | `scripts/teste_fluxo_generator.py`, `configs/teste_fluxo_generator.yaml` (19:01), `…_rodada2.yaml` (19:59); memória `teste-fluxo-generator-estado-2026-11-25.md` | autor: "deixar como teste" | r2: 90 exemplos, US$ 0,013–0,17; Jaccard c3 0,91 / c4 1,00 (B2 real 0,62); tokens novos 0,00 (B2 0,20); 15/45 negativos copiados da instrução; `strict_context` impede negativos válidos (0/6 no piloto) | [R] |
| 2 | 2026-11-25 ~21:15–21:20 | Teste do `extend` implementado (2ª emenda ao ADR-0013 em rascunho); rodado em 26/11 (fora da fase) | `scripts/teste_fluxo_extend.py`, `configs/teste_fluxo_extend.yaml` (mtimes 21:19/21:15) | 2ª emenda retirada sem vigorar em 2026-11-30, substituída pelo ADR-0022 | base 40 pares B2 (20/20); teto 60 gerados, US$ 2; suíte 1.818 testes (doc) | [V] arquivos; resto [R] |

#### 2. Blocagem p×p e pool cego (detalhe)

| Item | Valor | Marca |
|---|---|---|
| Arquivos do pool | `pool_cego/lote_01..03.csv` (15 colunas, `origem=amostra_cega`, `tipo_par=produto_produto`, todas `ancora_concluida=sim`) + `ancoras_lote_01..03.csv` (25 ids cada) | [V] |
| Universo 1b | 28.921 produtos (texto normalizado × loja) em 8 lojas | [V] (`componentes_pxp.parquet` tem 28.921 linhas) |
| Pool | 11.008 linhas, 11.002 pares únicos, 8.598 produtos, 81 `match` (81 únicos), 37 `incerto`, resto vazio = não-match implícito | [V] |
| Recall@k TF-IDF por par | k=1 32,1%; 5 74,1%; 10 92,6%; **20 93,8%**; 50 96,3%; 100 100% | [V] |
| Recall@k BM25 por par | 30,9%; 80,2%; 92,6%; 95,1%; 97,5%; 98,8% | [V] |
| Tabela LaTeX | `latex/tcc_artigo/tabelas/tab_recall_blocagem_pxp.tex` gerada pelo script 03 (mtime atual 12-02 por regeneração; commitada em d88b755); **não incluída no `main.tex`** segundo o diagnóstico de 11-25 | [V] arquivo; inclusão [R] |
| Composição do pool | 53,6% candidatos com tamanho diferente, 33,0% mesmo, 13,4% sem tamanho num lado; os 81 `match` todos de mesmo tamanho | [R] |
| Tempo de anotação do pool | 11-03, 16:18 a 18:21 (lote 1 ~28 min, lote 2 ~48 min, lote 3 ~17 min). Pergunta G1 ("tempo real") segue aberta | [V] timestamps |

#### 3. Partição, vazamento e a origem de 5.929 vs 5.906

| Número | De onde vem (código `scripts/03_construcao_dataset.py`) | Marca |
|---|---|---|
| **5.929** | `n_pares_validacao` em `_calcular_particao_pxp` (l. 2639–2655): conta **linhas do pool** (uma por âncora→candidato) cujos dois produtos estão na partição `validacao`. Inclui `incerto` e inclui duas vezes o par visto dos dois lados. Gravado em `vazamento_residual_pxp.csv` | [V] |
| **5.906** | `montar_validacao_pxp` (l. 2739–2803): ordena o par (`id_a < id_b`), `drop_duplicates()` e remove `incerto`; vazio vira `nao_match`. Recontado com pandas: 5.929 linhas → 5.927 pares únicos (**2 pares vistos dos dois lados**, sem conflito de rótulo) → menos **21 `incerto`** = 5.906 (25 `match`, 5.881 `nao_match`) | [V] |
| Linhas do pool por partição dos lados | val×val 5.929; teste×teste 1.540; teste×val 1.560; val×teste 1.979 | [V] |
| `match` do pool por partição | val×val 25; teste×teste 49; cruzando teste/val 7 → 56 tocam o teste | [V] |
| Vazamento residual | 23/81 = 28,4% de positivos com lados em **componentes** diferentes (`vazamento_residual`, l. 2545) | [V] |
| Validação dentro da blocagem (harness) | 1.129 pares (24 `match`); 4.777 fora (1 `match`) | [V] |
| Validação por estrato (pesos) | [0;0,5) 1.000 pares/7 `match`; [0,5;0,7) 70/10; [0,7;0,9) 10/4; [0,9;1] 3/2; dígito div. 45/0; texto idêntico 1/1 | [V] (`validacao_pxp_por_estrato.csv`) |

CONTRADIÇÃO 1 registrada abaixo: o doc de 11-13 atribui os 23 removidos a "pares vistos dos dois lados".

#### 4. Teste p×p

| Estrato | Sorteados | `incerto` excl. | Final | `match` | `nao_match` | adjudicados | N_h | Marca |
|---|---|---|---|---|---|---|---|---|
| [0,00;0,50) | 8 | 0 | 8 | 0 | 8 | 0 | 342.588 | [V] |
| [0,50;0,70) | 20 | 0 | 20 | 1 | 19 | 0 | 41.773 | [V] |
| [0,70;0,90) | 100 | 6 | 94 | 41 | 53 | 4 | 14.451 | [V] |
| [0,90;1,00] | 100 | 3 | 97 | 88 | 9 | 4 | 2.519 | [V] |
| dígito divergente | 60 | 1 | 59 | 0 | 59 | 1 | 26.611 | [V] |
| texto idêntico | 12 | 0 | 12 | 12 | 0 | 0 | 789 | [V] |
| **Total** | 300 | 10 | **290** | **142** | 148 | 9 | 428.731 | [V] |

- `tab_composicao_teste_pxp.tex` existe, mas é gerada pelo script 06 em 2026-12-06 (fora da fase); números batem com `teste_pxp_resumo.csv` [V].
- Prevalência: 49% no teste vs ~2,6% na população ponderada (por isso o F1 bruto engana) [R] (retomada harness §3).
- ~80% do peso populacional está nos 8 pares de [0;0,5) [R] (memória P1–P5).
- Backup local `~/Desktop/TCC_backup_2026-11-16/` (13 arquivos, `SHA256SUMS`) [R].

#### 5. Harness e baselines lexicais (congelados em 2026-11-16)

| Item | Valor | Marca |
|---|---|---|
| Arquivos | `scripts/harness_avaliacao.py` (sha 717e1a5c…), `scripts/04_baselines.py` (sha 43c67800…), `configs/avaliacao.yaml` (0e1cda2c…), `configs/congelamento_avaliacao.json` (`congelado_em: 2026-11-16`, versão 1, 11 insumos; parquet hasheado por conteúdo) | [V] shas conferem hoje |
| Histórico de descongelamentos no registro | só 1: 2026-11-25, `cross_encoder_lora` em `METODOS_VALIDOS`, "antes de qualquer predição do fine-tuned". Os registros por método (`congelamento_avaliacao_pxp_*.json`) são de dezembro | [V] |
| Comandos do 04 | sem flag (validação/limiares), `--congelar --data`, `--teste`, `--tail`; recusam se a saída já existir | [R] |
| F1 ponderado no teste (com adjudicados), IC95% | TF-IDF 0,478 (0,381–0,587; P 0,337, R 0,818); BM25 0,475 (0,365–0,609); Levenshtein 0,447 (0,275–0,626); Jaccard 0,427 (0,331–0,552). Sem `autor_adjudicacao`: 0,484 / 0,479 / 0,445 / 0,434. F1 bruto: 0,783 / 0,774 / 0,575 / 0,800 | [V] `baselines_pxp_ponderado.csv` |
| Sensibilidade "score ≥ 0,5" | P/R/F1 idênticos (nenhum método previu positivo em [0;0,5)) | [V] |
| Por estrato | dígito divergente (59, 0 `match`): FP TF-IDF 13, BM25 6, Lev 7, Jaccard 5; TF-IDF degenerado em ≥ 0,7 (limiar 0,646 < 0,7; estratos feitos com o próprio score) | [V] |
| Benchmark TAIL (exploratório, 1.200 pares, 30 positivos; IC por cluster, 1.068 clusters) | TCC: Jaccard 0,543, TF-IDF 0,516, Lev 0,371, BM25 0,296 (114 FP). TAIL: Gemini 0,784, TF-IDF palavra 0,597, caractere 0,567, GPT 0,448, DeepSeek 0,444. McNemar: os 4 do TCC perdem do Gemini (p < 0,001); TF-IDF TCC × GPT p = 0,124, × DeepSeek p = 0,625 | [V] `tail_benchmark_*.csv` |
| Vínculo "arquivo sem sufixo = Gemini" | inferência por eliminação; golden reproduz 20/1/10; benchmark tem 2 cópias que diferem em 4 rótulos (30 vs 28 positivos), usada a de 30 | [R] |
| Tarefas | T1–T10, T13 feitas; pendentes na fase: T11 (embeddings, modelo não escolhido), T12 (zero-shot), T14 (06), T15 (p×d), T16 (Cross-Encoder) | [R] plano-harness §4 |
| Edições de spec pendentes (plano-harness §5) | 7 itens (6 vs 7 baselines; Recall@K p×p; "generalização sem retreino"; `baselines_comparacao.csv`; cluster/sufixo na RF7; `teste.parquet`; ADR do congelamento?) | [R] |

#### 6. Plataforma Dharma-AI (2026-11-25)

##### 6.1 Conflitos CD-01..CD-39 (`docs/conflitos_dharma_ai.md`), agrupados

| CDs | P | Tema | Desfecho no período | Marca |
|---|---|---|---|---|
| 01, 03, 36 | P0/P1 | Sem cabeça de classificação; API valida contra tag fixada; `HFDecisionSFT` esqueleto | SFT `HFLanguage` com rótulo-letra (ADR-0019) | [V] |
| 02, 39 | P0 | Inferência descarta logprobs; amostragem K=64 satura (empates achatam PR-AUC) | PR de logprob (D6) preferido + amostragem de reserva; em 12-01 o logprob vira trabalho futuro | [V] |
| 04, 05, 32, 33 | P0/P2 | Dados no storage da Dharma; licença de uso interno; o que vai ao PDF; metadados no otimizador | Encerrados por C1/C2 (autorização informal) | [V] |
| 06, 07, 11, 12, 22 | P0/P1 | Envelope/rotas ≠ Trilha; 05 não treina local; payload valida pouco; `ai.dataset` kind `instruction`; chat template idêntico treino/inferência | 05 reescrito como montador/cliente | [R] |
| 08, 38 | P0/P1 | Credenciais no payload, `.env` fora do `.gitignore`; chave GPT cedida | `.gitignore` com `.env` (não commitado na fase) e pre-commit `detect-private-key` | [R] |
| 09, 17, 19, 34 | P0/P1 | LLaMA gated; versão sem commit, seed implícita, sem `revision`; datasets sem versão; `warmup_ratio` | `revision` obrigatória; dataset_id imutável (ADR-0021 item 6) | [R] |
| 10, 13, 14 | P0/P1 | Sem monitor nada é registrado; MLflow removido; curvas só no ClearML | ADR-0020 (ClearML); substituído em 12-01 pelo ADR-0024 (sem ClearML) | [V] |
| 15, 16, 21 | P1 | Checkpoint só por `eval_loss`; 2 adaptadores = 2 runs; harness não aceita nome do método | ADR-0019 itens 6–7; descongelamento 11-25 | [V] |
| 18, 25, 24 | P1 | Split 80/10/10 do Generator ligado por padrão; Model Evaluator/juízes/Trainer Optimizer proibidos | regra em CLAUDE.md/skill | [V] |
| 20, 28, 29 | P1/P2 | VRAM real ~40 GB (H100 MIG); fallback Gemma frágil; 4-bit é fixture morta (fecha D2) | ADR-0021 itens 3–4 propostos; D2 encerrada | [V] |
| 23, 26, 27, 35, 37 | P1/P2 | Sem batch invariance/dedup silencioso; ciclo de vida; contrato Decisions instável; LoRA ignorado no vLLM; vLLM de decisões sem LLaMA | só registro | [R] |
| 30, 31 | P2 | CPT (LoRA empilhado); skill com afirmações erradas | skill reescrita | [R] |

_(Tabela dos ADRs 0015–0021: seção 3.2.)_

##### 6.3 Teste de fluxo do Generator (contexto do ADR-0022, que é de 11-27)

- Código no repo: `scripts/teste_fluxo_generator.py` (CLI `preparar|avaliar|apurar` e `*-rodada2`), `scripts/teste_fluxo_extend.py` (`preparar-extend|avaliar-extend|apurar-extend`), 6 arquivos de teste em `tests/`, configs com `seed: 20261125`/`20261126`, `limiar_quase_duplicata: 0.9`, `teto_custo_usd: 2.0`, `supports_temperature: false` [V].
- Execução fora do repo (`~/tcc-generator-teste/`, Python 3.12, cópia da `dev` 3de43489…), pelo autor no próprio shell; Claude não lê a chave [R] (não abri a pasta).
- Achados de biblioteca: o plano do Generator descarta exemplos concretos da instrução; `strict_context` impede inventar marca/variante; positivos só reordenam palavras [R].
- Planilhas cegas (45 itens do `generate` r2, 39 do `extend`) não preenchidas até 11-27; pausa do Generator em 26/11 [R].

#### 7. Documentos e memórias do período

| Documento | Data | Papel | Marca |
|---|---|---|---|
| `docs/retomada_sessao_2026-11-13.md` | 11-13 (git ed73c66) | estado completo, D1–D12, armadilhas, erros corrigidos; substituído pelo de 11-16 | [V] |
| `docs/retomada_sessao_2026-11-16.md` | 11-16 (ed73c66) | reteste, adjudicação, teste final, TAIL; R1–R7, P5 | [V] |
| `docs/retomada_sessao_2026-11-16_harness.md` | 11-16 (642d75b) | harness, primeiros números | [V] |
| `docs/retomada_sessao_2026-11-25.md` | 11-25 (sem commit) | varredura Dharma, ADRs 0019–0021 | [V] |
| `docs/retomada_sessao_2026-11-25_diagnostico.md` | rodado 11-16, escrito 11-25 | diagnóstico verificado + divergências | [V] |
| `docs/pendencias_autor.md` | criado 11-13 (ed73c66), vivo | A1 ✓11-16, A2 ✓11-16 (caixa marcada 11-25), A3 ✓ com desvio 11-16, A4 aberta, A5 aberta na fase (encerrada 12-02); B1–B5 abertas (B1 backups 11-16 e 11-25); C1/C2 ✓11-25, C3 ✓11-16, C4 aberta; D1 reescrita 11-25, D2/D4 ✓11-25, D3/D5/D6/D7 abertas, D8 nova 11-25; E1–E7 abertas na fase (E6 aceito 12-01); F1 ✓11-13; G1 aberta, G2 ✓11-16 | [V] |
| `docs/diario_pesquisa.md` | única entrada do período: 2026-11-16 (harness) | sem entradas de 11-03, 11-13, 11-20–25 | [V] |
| `docs/prompt_planejamento_harness.md` | 11-16 (ed73c66) | prompt do plano do harness | [V] |
| Memórias com mtime no período | `decisao-incerto-como-classe-adiada` (11-16), `decisoes-harness-avaliacao-p1-p5` (11-16), `tail-autor-e-da-tail-autorizacao-verbal` (11-16), `estado-b2-restante-e-auditoria-parte-a` (11-22), `dados-publicos-e-autorizacao-informal-dharma`, `pendencias-externas-parecer-tcc1`, `cpt-…`, `referencia-trilha-…`, `varredura-…` (11-25); `conversa-treuke-…`, `teste-fluxo-generator-…`, `retomada-1-2b-…`, `pendencias-do-autor-docs` tratam do período mas foram editadas em 11-27 | [V] mtimes |
| Contagem de testes (`make check`) | 746 (11-13) → 982 (11-16 manhã) → 1.394 (11-16 harness) → 1.467 (11-25) → 1.650/1.735/1.818 (11-25 noite, teste de fluxo) | [R] (não rodei) |

#### 8. Commits 2026-11-01 a 2026-11-16 (`git log --date=iso`, `git show --stat`)

Nenhum commit entre dea0757 (2026-10-31 19:32) e ed73c66 (2026-11-16 13:44): todo o trabalho de 11-03 a 11-16 entrou de uma vez. Depois de 642d75b nada foi commitado até hoje. [V]

| Hash | Data | Conteúdo | Marca |
|---|---|---|---|
| ed73c66 | 11-16 13:44:49 | ADRs 0015 (novo, 46 l.), 0016, 0018; cabeçalhos 0004/0005; protocolo §3.5; retomadas 11-13 (422 l.) e 11-16; `pendencias_autor.md` (novo); `prompt_planejamento_harness.md`; specs `design-1b.md`, `design-treino-pxp.md`, `tasks-1b.md`, `requirements.md`; READMEs | [V] |
| 4501620 | 11-16 13:44:59 | `main.tex` +3/−1: desvio do reteste e adjudicação pelo autor (§4.1) | [V] |
| d88b755 | 11-16 13:44:59 | `scripts/03` +4.118; `configs/blocagem_pxp.yaml`, `pares_treino_pxp.yaml`, `pares_tail_pxp.yaml`; `ferramentas/anotador_pool.html`, `anotador_teste.html`; `tab_recall_blocagem_pxp.tex`; `conftest.py` e 19 arquivos de teste (+14.419 l. no total). **Enviado ao remoto às 13:46:22** | [V] |
| cf8d72e | 11-16 16:48:45 | `harness_avaliacao.py` (1.018 l.), `04_baselines.py` (+1.165), `avaliacao.yaml`, `congelamento_avaliacao.json`, 03 (+102: extrações), 18 arquivos de teste (+6.268) | [V] |
| 642d75b | 11-16 17:08:16 | `plano-harness.md`, `retomada_…_harness.md`, diário (+27), `pendencias_autor.md`, CLAUDE.md e ADR-0013 (autorização verbal TAIL), `pares_tail_pxp.yaml`, `main.tex` (4 l.), skill `reprodutibilidade-ml` | [V] |

Nenhum dado anotado entrou nos commits (só `anotacoes_amostra_cega.csv`, já versionado antes) [V] (`git ls-tree d88b755`).

### 2.3 Fase 3 — 26/11 a 03/12/2026

#### 1. Linha do tempo

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| F3 | 2026-11-26 | Dataset Generator pausado (fora do teste de fluxo de 25/11) | `docs/pendencias_autor.md` D5 ("pausado desde 2026-11-26") | autor | — | [R] |
| F3 | 2026-11-27 | Script 05 concluído: 10 subcomandos (`exportar`, `subir`, `payload`, `submeter`, `acompanhar`, `retomar`, `predizer`, `importar`, `congelar-limiar`, `exportar-run`), transporte HTTP injetável, nada contra plataforma real | `docs/retomada_sessao_2026-11-27.md` §1 | Claude implementa, autor aprova | ~3.160 linhas; `make check` 1.906 testes | [R] |
| F3 | 2026-11-27 | Autor roda `05 exportar --adaptador pxp` (local): SFT `tcc-em/pxp-sft-cc5740c3` (train 39.034, 18.218 match; validation 5.906, 25 match), validação de inferência 1.129 (4.777 fora da blocagem), teste 290 e TAIL 1.200 sem rótulo | retomada 11-27 §1; `resultados/treino/manifesto_exportacao_pxp_cc5740c3.json` (mtime 2026-12-01 04:07, arquivado) | autor executa | ids `cc5740c3`, `5ef1f236`, `50ea0002`, `5307ad04` | [V] manifesto |
| F3 | 2026-11-27 | Desenho do limiar do modelo: escolhido na validação pela regra P2 do harness, registro próprio `configs/congelamento_avaliacao_pxp_<metodo>.json` encadeado; `importar` de teste/TAIL recusa sem registro | retomada 11-27 §1; código `congelar_limiar` (`scripts/05_finetuning.py` l. 2852–2896) | autor (spec 002/003/004) | — | [V] código |
| F3 | 2026-11-27 | Script 06 implementado (fases 1–2 com fixtures; fase 3 contrato) e rodado pelo autor uma 1ª vez só com baselines (26 arquivos); Makefile e `main.tex` (seção Resultados com `% [PREENCHER]`) ajustados com aval | memória `script-06-implementado-estado-2026-11-27.md` | autor aprova | 1.960 testes; 14 tabelas, 3 figuras, 8 CSV | [R] |
| F3 | 2026-11-27 | ADR-0022 aprovado (positivos sintéticos p×p de treino pelo Dataset Generator; piloto de 3 braços) e pré-registro do piloto gravado antes de qualquer chamada paga | `docs/adr/0022-…md` (Status); `docs/piloto_sintetico_pxp_preregistro_2026-11-27.md` (mtime 2026-11-27 18:33); `configs/piloto_sintetico_pxp.yaml` (mtime 18:29) | autor | sha config `1346186d…` (conferido agora), `limites.json` `af5f35a2…`; 2.015 testes | [V] sha/mtime |
| F3 | 2026-11-27 | `preparar` do piloto: pool B2 409 positivos → 406 (3 vazamento, 6 conflito de variante); hold-out 61; sementes 288; 250 âncoras; 6 positivos B2 com possível erro de rótulo listados (D13) | pré-registro do piloto | Claude roda (sem rede) | seed 20261127 | [R] |
| F3 | 2026-11-27 | Credenciais e respostas pedidas à Dharma (D1/D7) | pendências D1 "Atualização de 2026-11-27" | autor | — | [R] |
| F3 | 2026-11-30 | Texto do ADR-0022 confirmado e gravado; preços inferidos confirmados pelo autor (1,10 / 0,275 / 6,60 US$ por 1M tokens) | ADR-0022 Status; memória `piloto-sintetico-pxp-estado-2026-11-27.md` | autor | — | [R] |
| F3 | 2026-11-30 23:58 → 2026-12-01 01:14 | Piloto pago rodado pelo autor (braços 1, 2, 3) | mtimes de `~/tcc-generator-teste/piloto_sintetico/braco*/` (1º checkpoint 11-30 23:58/23:59; último stdout braço 3 12-01 01:14) | autor executa (chave só no shell dele) | braço 1: 405 brutos → 241, US$ 2,58; braço 2: 482 → 242, US$ 1,04; braço 3: 360 → 199, US$ 2,17 | [V] mtime / [R] números |
| F3 | 2026-12-01 (madrugada) | Resultado pré-registrado do piloto: **`nenhum_passa`** (G3 25,7/29,9/30,0% vs 20%; G7d 12,4/15,6% vs 5%; G7b braço 2 0,847 vs 0,678; G4 braço 2 16,8% vs 15%); conferência cega G10: 36/36 mesmo SKU, 35/36 plausíveis, controles 4/4 | ADR-0022 emenda 2026-12-01 "Contexto"; memória do piloto | regra pré-registrada (não revista) | gasto da chave ~US$ 6,2 de 10 | [R] |
| F3 | 2026-12-01 | **Emenda ao ADR-0022** (e ao item 3 do ADR-0015): lote final **sem braço vencedor**, B2′ (`generate` revisto) + B1′ (`extend` revisto), braço 3 descontinuado, sobreviventes do piloto reaproveitáveis, filtros posteriores declarados; ADR-0015 passa a Aceito (E6) | ADR-0022 §"Emenda de 2026-12-01"; ADR-0015 Status | autor (decisão posterior ao resultado, declarada) | teto US$ 3,8 (S1) | [V] ADR |
| F3 | 2026-12-01 02:53 | Pré-registro do lote final gravado antes da 1ª chamada paga (1º checkpoint B1′ 02:58) | `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md` (mtime 02:53); `configs/lote_final_sintetico_pxp.yaml` (mtime 02:18) | autor | sha `7174b286…` (conferido agora); λ não medido (=1) | [V] |
| F3 | 2026-12-01 02:58 → 04:06 | Lote final pago: B2′ 42/80 lotes (parou no teto), US$ 2,131, 840 → 533 úteis; B1′ 22/45 rotações, US$ 0,901, 132 → 73 úteis; 2ª conferência cega Q3 36/36 mesmo SKU e 36/36 plausíveis, controles 4/4 | `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md`; mtimes `~/tcc-generator-teste/lote_final/` | autor executa e confere | total lote US$ 3,032; acumulado da chave ≈ US$ 9,27 de 10 (preço inferido) | [R] números / [V] mtimes |
| F3 | 2026-12-01 ~04:00 | **Desvio**: 1º `gravar-treino` abortou (2 textos do `extend` com cosseno 0,9002 e 0,9026 contra o teste); filtro de vazamento repetido no conjunto consolidado (`vazamento_global`) | resultado do lote §"Desvio declarado" | autor aprova a correção | 1.141 → 1.139 | [R] |
| F3 | 2026-12-01 04:06 | Gravado `dados/processados/treino_sintetico_pxp.parquet` | arquivo + `treino_sintetico_pxp_manifesto.json` | — | **1.139 linhas**, todas `match`, `origem = sintetico_gerador`; por fonte piloto b1/b2/b3 213/159/172, B2′ 533, B1′ 62; sha bytes `f4734022…`, sha de conteúdo `4b09fff8…` | [V] contado agora |
| F3 | 2026-12-01 04:07 | Duas exportações locais: sem sintético `tcc-em/pxp-sft-cc5740c3` (39.034; 46,7% match) e com sintético `tcc-em/pxp-sft-311d3819` (40.173; 48,2%); YAML fica `incluir: false` | `manifesto_exportacao_pxp_{cc5740c3,311d3819}.json` (mtime 04:07) | autor | — | [V] |
| F3 | 2026-12-01 (manhã/tarde) | Recomendação de **não gerar mais sintéticos** (Gemma em GPU): critério C2 (razão positivo:negativo na região difícil 339:737 = 0,46 → 2,0 com 1.139 → 4,5 com 3.000) + prazo + proibição do serviço no item 1 do ADR-0022 | `docs/decisao_mais_sinteticos_pxp_2026-12-01.md` (mtime 11:49) | Claude recomenda; autor não registrou ADR (D15) | — | [V] doc |
| F3 | 2026-12-01 11:50 | Rascunho do ADR-0023 (pxd) — ver bloco PXD | `docs/rascunho_adr_0023_corte_adaptador_pxd.md` | proposto, sem decisão no período | — | [V] |
| F3 | 2026-12-01 (tarde) | Autor informa (via contato da Dharma-AI) que a maquinaria voltou, atrás de VPN; prazos: versão final ao orientador 07/12, retorno 09/12, defesa até 18/12; tier `h100-x1` | `docs/retomada_sessao_2026-12-01.md` §7; memória `status-prontidao-treino-2026-12-01.md` | autor | — | [R] |
| F3 | 2026-12-01 (tarde) | D14 implementado como `--ablacao com_sintetico` (overlay; sem descongelar harness), `ambiente_opcional: [hf_token]`, subcomando `tokens-ab`; plano de treino com gates G0–G2 e Gate A; propostas P1–P8 | memória `status-prontidao…` (atualização tarde); `docs/plano_treino_vpn_2026-12-01.md`; `docs/propostas_aval_2026-12-01.md` | autor aprova (TDD) | 2.168 testes | [R] |
| F3 | 2026-12-01 | **Migração do 05 para o proxy Keycloak**: `Bearer <chave>:<grupo>`, chave relida a cada chamada, 1 retentativa no 401; sem ClearML (`monitors: []`, `report_to: none`); `priority: LOW`; dry run antes de todo envio; `PENDING`; `enable_lora`; `blob_path_saved_model`; `importar` aceita `<id>:<split>`; novos `baixar`, `registrar`; `exportar-run --trainer-state` | `docs/migracao_samsara_proxy_2026-12-01.md` §1; cabeçalho do 05 (l. 47–50) | autor aprova | 2.197 testes | [V] código/[R] testes |
| F3 | 2026-12-01 18:12 | **ADR-0024** aceito: tracking sem ClearML no payload; curvas do `trainer_state.json`; estado/tier/versão pelo status da task | `docs/adr/0024-…md` (mtime 18:12) | autor | substitui item 1 do ADR-0020 | [V] |
| F3 | 2026-12-01 19:40 | Dry runs (`/v1/train/` e `/v1/inference-engine/`) válidos **com o Llama 3.2 3B-Instruct** (revision `0cb88a4…`, ids [32, 33]) | migração §7; pendências "Atualização 2026-12-01 (noite)" D3/D10 | autor executa | — | [R] |
| F3 | 2026-12-01 noite | Descoberta: API Samsara não tem upload/download de arquivo; upload é a **pasta pelo webapp** (nome = id do dataset); prefixos de dataset passam a 1 segmento (`tcc-em-pxp-*`), o que muda todos os ids; subcomando `preparar-upload` | retomada 12-01 noite §2–§3 | autor/Claude | 2.204–2.205 testes | [R] |
| F3 | 2026-12-01 noite | **Decisão: modelo principal treina COM os 1.139 sintéticos** (`incluir: true`); ablação vira `sem_sintetico` (overlay), opcional. O overlay `com_sintetico` deixou de existir | ADR-0022 "Emenda (2026-12-01, noite)"; `configs/finetuning_pxp_ablacao_sem_sintetico.yaml` (mtime 20:17); nenhum `*com_sintetico*` em `configs/` | autor | sem ablação ⇒ efeito do sintético "não medido" | [V] |
| F3 | 2026-12-01 19:52 | Exportação com os prefixos novos: SFT `tcc-em-pxp-sft-a5cd877f` (40.173 linhas, com sintético) e `…-88d77d31` (ablação sem sintético, 39.034); validação `30b26cd4`, teste `60c94a8a`, TAIL `9a9b5ce7` | `manifesto_exportacao_pxp_{a5cd877f,88d77d31}.json` (mtime 19:52) | — | ambos com `autor_b2` = 1.076 e `treino_pxp` sha `ba5ecaa1…` (o de 22/11) | [V] |
| F3 | 2026-12-01 20:18 | **ADR-0025**: modelo-base `Qwen/Qwen3.5-2B` substitui Llama 3.2 3B (conselho operacional do contato da Dharma-AI, sem comparação publicada); `target_modules` da arquitetura híbrida; método interno `llama_zero_shot` mantido = zero-shot do Qwen | `docs/adr/0025-…md` (mtime 20:18) | autor, a pedido do contato da Dharma-AI | contingência Qwen3.5-4B; plano B VRAM Gemma 2 2B | [V] |
| F3 | 2026-12-01 23:28Z (≈20:28) | Registro de dataset pela API (`POST /v1/datasets/ai-dataset` com o `root_prefix` certo) funciona; botão "Register" do webapp procura em prefixo errado (defeito da Dharma, contornado pelo `05 registrar`); dataset de teste `zz-tcc-teste-rotulado` ficou registrado | retomada 12-01 noite §10–§11 | autor executa | — | [R] |
| F3 | 2026-12-02 (manhã) | `preparar-upload` passa a gravar `splits`, `columns`, `row_count`, `schema_version` no `metadata.json`; coluna `origem` sai da pasta do SFT (tela exige mesmas colunas em todo split) | retomada 12-01 noite §12 | Claude, com aval | — | [R] |
| F3 | 2026-12-02 ~11:33–11:39 | **Triagem por LLM da B2 restante** (piloto de 100, depois 2.401 pendentes + 300 calibração cega em 14 lotes, 14 instâncias do Claude) — ver §5 | `dados/processados/triagem_b2/` (mtimes 11:33–11:39); `triagem_b2_manifesto.json` | autor pede; emenda ADR-0022 de 2026-12-02 | P 774, D 524, R 1.103; recall P∪D 82/85 | [V] manifesto |
| F3 | 2026-12-02 ~11:44–13:59 | Autor anota 679 pares do grupo POSITIVO_PROVAVEL; mescla na planilha `anotacoes_treino_b2_pxp_restante.csv`; **B2 encerrada** | `treino_b2_triagem_manifesto.json`; planilha (mtime 13:59) | autor | planilha final: 1.087 match, 899 nao_match, 17 incerto, 1.722 sem rótulo (3.725) | [V] contado agora |
| F3 | 2026-12-02 14:01–14:02 | 03 rodado sem flags (validação, teste, componentes, produtos idênticos) + `exportar`: SFT novo **`tcc-em-pxp-sft-4dcbc8f0`** (train 41.071 + validation 5.906); validação/teste/TAIL com ids inalterados | `dados/processados/treino_pxp.parquet` (mtime 14:01; 39.932 linhas); `manifesto_exportacao_pxp.json` = `…_4dcbc8f0.json` (mtime 14:02, sha `0d9eba92…`) | autor | B2 no treino 1.974 (1.079 match / 895 nao_match), 12 descartes por texto repetido; 48,9% match global | [V] |
| F3 | 2026-12-02 | Os 4 datasets enviados pelo webapp e registrados no catálogo (`4dcbc8f0`, `30b26cd4`, `60c94a8a`, `9a9b5ce7`); `a5cd877f` nunca enviado | retomada 12-01 noite §14 | autor executa | 46.977 / 1.129 / 290 / 1.200 linhas | [R] |
| F3 | 2026-12-02 (até 14:30) | `modelo.revision` = `15852e8c16360a2fea060d615a32b45270f8a8fc` (conferido pelo autor) e `allowed_token_ids` = [32, 33] (`05 tokens-ab`, tokenizer BPE 248.044 entradas, sha `5f9e4d49…`) | `configs/finetuning_pxp.yaml` (mtime 14:30) | autor confere o commit | — | [V] YAML |
| F3 | 2026-12-02 14:36 | Dry runs válidos com o Qwen (treino smoke e inferência smoke) | retomada 12-01 noite §16; registros `dry_run_valido: true` em todas as execuções | autor | — | [R]/[V] campo |
| F3 | 2026-12-02 17:51 (20:51:26Z) | **Smoke de treino 1 FALHOU** (task `9b9893c1`): pod sem GPU real (`Can't initialize NVML`, "doesn't support bf16/gpu"); contato da Dharma-AI confirmou "GPU que tinha dado pau" | `execucao_pxp_treino-smoke_9b9893c1-….json` (`status_final: FAILED`, terminou 20:58:24Z); retomada 12-02 noite §2 | incidente da Dharma | — | [V] status / [R] causa (o `erro_final` gravado é só o fim do log de download, sem a mensagem NVML) |
| F3 | 2026-12-02 20:04 (23:04:23Z) | **Smoke de treino 2 DONE** (task `313df968`), 20 passos, `h100-x1`, sem `HF_TOKEN` no payload | `execucao_pxp_treino-smoke_313df968-….json` (DONE 23:11:41Z) | autor executa com ok | ~5 min RUNNING; versão logada `v0.5.9+unknown` | [V] |
| F3 | 2026-12-02 20:15 (23:15:53Z) | **Smoke de inferência LoRA DONE** (task `a8af331e`): 640 linhas (10 × 64), `num_output_tokens` sempre 1, A 11 / B 629, 0 erro, `dataset_id` `…:validation` | registro + retomada 12-02 noite §4 | autor | startup 258,65 s; 6,43 s para 640 req | [V] registro / [R] conteúdo da saída |
| F3 | 2026-12-02 | **Download bloqueado**: `05 baixar` (dharma-ai[runtime] instala no Python 3.14, fecha CD-46) dá 403 (credencial AWS local de outra conta, sem relação com a Dharma); webapp mostra saída como "Legacy (deprecated)", 0 linhas (CD-43); contornado à mão pela equipe da Dharma | retomada 12-02 noite §4 | Dharma | — | [R] |
| F3 | 2026-12-02 21:35 (00:35:07Z 12-03) | **Smoke de inferência zero-shot DONE** (task `0812cf75`): A 188 / B 452; zero-shot > LoRA em 10/10 pares | registro (DONE 00:40:49Z) + retomada 12-02 noite §5 | autor | fecha critério "base ≠ adaptador" | [V]/[R] |
| F3 | 2026-12-02 noite | Pedido do autor para editar `CLAUDE.md` (liberar Model Evaluator determinístico) **recusado** pelo Claude; nada alterado | retomada 12-02 noite §7 | Claude recusa; sem ADR novo | — | [R] |
| F3 | 2026-12-03 01:35 (04:35:43Z) | **T5 — SFT principal DONE** (task `c55cf9cb`), `qwen35-2b-pxp-lora-r16-s42`, 2.568 passos, 2 épocas | `execucao_pxp_treino_c55cf9cb-….json` (DONE 04:56:11Z) | autor | ~20 min do envio ao fim | [V] |
| F3 | 2026-12-03 01:58 (04:58:09Z) | **T7 — inferência validação LoRA DONE** (task `ac451718`) | registro (DONE 05:15:05Z) | autor | 72.256 linhas | [V] |
| F3 | 2026-12-03 (dia) | **Download resolvido**: perfil SSO "DataScientist" em conta "nonprod" da Dharma liberado por contato da Dharma-AI; leitura direta do bucket; saída real sempre `data.parquet` (não o nome pedido) | retomada 12-03 §5 (conta, URL SSO e bucket [omitido]) | Dharma | — | [R] |
| F3 | 2026-12-03 16:07 (19:07:29Z) | **T6 — `exportar-run`** com o `trainer_state.json` do checkpoint 2568 (o `-best.json` enviado pela Dharma estava errado = checkpoint 200) | `run_pxp_c55cf9cb-….json`, `curvas_pxp_c55cf9cb-….csv` (mtime 16:07) | autor | 271 linhas (129 train, 13 val, 129 lr); melhor checkpoint 1.400 (eval_loss 0,003694); pico 0,022378 no passo 1.600 | [V] |
| F3 | 2026-12-03 16:09 | **T8 — `importar` validação + `congelar-limiar` LoRA** (ponto sem volta) | `limiar_pxp_cross_encoder_lora.csv`, `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json` (`congelado_em: 2026-12-03`) | autor | limiar 0,890625 (57/64); F1 pond. 0,7757; 31 scores distintos; maior empate 1.025/1.129 (score 0) | [V] |
| F3 | 2026-12-03 | Decisão: busca de hiperparâmetros só depois do resultado principal, com adaptador e YAML próprios; não iniciada (GPU "rápida e barata" autorizada verbalmente por contato da Dharma-AI, sem ADR) | retomada 12-03 §3.1 | autor | — | [R] |
| F3 | 2026-12-03 16:20–16:39 (19:20:59Z / 19:21:04Z) | **T9/T10 — teste e TAIL LoRA DONE** (tasks `0f317924`, `4a435c0b`; enviadas com 5 s de diferença) | registros (DONE 19:31:36Z e 19:39:19Z) | autor | 18.560 e 76.800 linhas | [V] |
| F3 | 2026-12-03 16:48 | **T11 — `importar` teste e TAIL LoRA** com limiar congelado | `importacao_pxp_{teste,tail_benchmark}_cross_encoder_lora.json` | — | 0 sem predição; teste: 31 scores distintos, 130 pares em 1,0, 142 previstos positivos; TAIL: 1.138/1.200 em 0,0, 14 previstos positivos | [V] |
| F3 | 2026-12-03 16:53–17:11 | **T12/T13 — zero-shot validação** (task `340bfe1b`) + limiar congelado | registro (19:53:02Z→20:09:24Z); `limiar_pxp_llama_zero_shot.csv`; `configs/congelamento_avaliacao_pxp_llama_zero_shot.json` | autor | limiar 0,671875; F1 pond. 0,2966; 48 scores distintos | [V] |
| F3 | 2026-12-03 17:12–17:35 | **T14–T16 — zero-shot teste e TAIL** (tasks `5e2193f5`, `280a856a`) + `importar` | registros (DONE 20:21:58Z, 20:29:47Z); `importacao_pxp_*_llama_zero_shot.json` (mtime 17:35) | autor | `modelo` = `Qwen/Qwen3.5-2B`, `lora_path` null | [V] |
| F3 | 2026-12-03 (após 17:35) | **T17 — 06 congelado** (`configs/congelamento_exportacao.json`, `congelado_em: 2026-12-03`), apagado e regerado 2× por causa dos fixes; antes, `exportacao_resultados.yaml` corrigido (`variantes` [sem_augmentation, sem_negativos_dificeis, sem_tail] → [sem_sintetico]) | retomada 12-03 §7.1–7.2; registro atual (sha anterior do 06 no descongelamento de 12-04: `28b0caec…`) | autor | — | [V] registro / [R] histórico |
| F3 | 2026-12-03 | **T18 — 1ª execução real do 06**, com 2 bugs corrigidos: (1) gate do pipeline progressivo escolhia BM25 (escala ilimitada; F1 val 0,5106 vs TF-IDF 0,5052) → `LEXICAIS_ESCALA_01 = ("tfidf","jaccard","levenshtein")`; (2) exibição "LLaMA zero-shot" → "Qwen zero-shot" | `scripts/06_avaliacao_exportacao.py` l. 134–135, 807, 2091–2092; retomada 12-03 §7.3 | autor aprova | antes do fix: 93,8% dos pares "resolvidos sem SLM" com 2,9% de precisão; depois: TF-IDF ≥ 0,90 resolve 0,8% com 92,9%; 28 arquivos, 6 métodos | [V] código / [R] números |

#### 2. Script 05 (`scripts/05_finetuning.py`) — só leitura

Estado atual: 4.019 linhas, mtime 2026-12-06 14:29, sha `7d4f3a92…` [V]. O sha vigente em 2026-12-03 (no congelamento) era `2dc1b16c…`; mudou em 2026-12-06 por descongelamento registrado (ablação sem TAIL, fase posterior) [V] (`configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`).

| Subcomando | Rede | Consome | Produz | Marca |
|---|---|---|---|---|
| `exportar` | não | `dados/processados/{treino,validacao,teste,componentes}_pxp.parquet`, `dados/brutos/tail/pairs_to_label.csv` (títulos), `configs/finetuning_pxp.yaml`, template, `treino_sintetico_pxp.parquet` (se `incluir`) | 4 datasets `instruction` em `dados/processados/plataforma/<id>/`, `resultados/treino/manifesto_exportacao_pxp.json` (+ arquivo `_<id8>.json`); asserts de vazamento, ids por hash do conteúdo | [V] cabeçalho/código |
| `preparar-upload` | não | manifesto + datasets | pastas `dados/processados/plataforma_upload/<id>/` com `metadata.json` completo (sem `origem`) | [V] |
| `subir` | sim (dharma-ai, AWS) | datasets | `subida_pxp.json`; reserva, não usado (upload foi pelo webapp) | [V] código / [R] não usado |
| `registrar` | sim | manifesto | `POST /v1/datasets/ai-dataset` | [V] |
| `payload` | não | YAML + manifesto | payload censurado `resultados/treino/payload_pxp_<rotulo>.json` | [V] |
| `submeter` / `retomar` | sim | idem | dry run + envio; `execucao_pxp_<rotulo>_<task_id>.json` | [V] |
| `acompanhar` | sim | task id | atualiza estado, `tier_executado`, `versoes_logadas`, `mensagem_final`/`erro_final` (mascarados) | [V] |
| `predizer` | sim com `--enviar`/`--dry-run` | YAML, manifesto, variante (`lora`/`zero_shot`), conjunto (`validacao`/`teste`/`tail_benchmark`), `--rodada` | payload de inferência e registro de execução | [V] |
| `baixar` | sim (dharma-ai, AWS) | task id | `dados/processados/plataforma/saidas/<task>.parquet`; falhou com 403 em 12-02; na prática usou-se `aws s3 cp` com o perfil SSO | [V] código / [R] uso |
| `importar` | não | parquet da inferência, limiar (teste/TAIL) | `resultados/predicoes/produto_produto_<conj>_<metodo>.parquet`, `importacao_pxp_<conj>_<metodo>.json`; na validação, `limiar_pxp_<metodo>.csv` | [V] |
| `congelar-limiar` | não | limiar, importação e predições da validação, manifesto, YAML, template, 05, registro do harness | `configs/congelamento_avaliacao_pxp_<metodo>.json` (ato único; recusa se já houver predição de teste/TAIL) | [V] l. 2852–2896 |
| `exportar-run` | não | `--trainer-state` | `curvas_pxp_<task>.csv`, `run_pxp_<task>.json` | [V] |
| `tokens-ab` | não | `tokenizer.json` | ids de A e B | [V] |

Evolução no período: 10 subcomandos em 11-27 (1.906 testes) [R] → `fonte_sintetica` opcional (P7) em 12-01 [R] → `--ablacao com_sintetico`, `tokens-ab`, `ambiente_opcional` (2.168) [R] → migração Keycloak, `baixar`, `registrar`, sem ClearML (2.197) [R] → `preparar-upload`, prefixos de um segmento (2.204/2.205) [R] → `metadata.json` completo e `sem_sintetico` (2.206 + 1 pulado, 12-02) [R]. Hoje: 14 subcomandos (`SUBCOMANDOS`, l. 3863–3878) [V]; `VARIANTES_ABLACAO = ("sem_sintetico", "sem_tail")` (o `sem_tail` é de 12-06) [V].

#### 3. Sintéticos (positivos de treino p×p)

- Gerador: Dataset Generator (biblioteca `dharma-ai`, agentes chamados localmente, nunca o serviço/endpoint), **deployment "Luna"** (cabeçalho de `configs/piloto_sintetico_pxp.yaml` e `configs/lote_final_sintetico_pxp.yaml`) [V]. Que "Luna" é o deployment Azure `gpt-6-luna` (devolve `gpt-6-luna-2026-09-22`) está só na memória `conversa-treuke-2026-11-25-decisao-gpt-gpu.md` e em `teste-fluxo-generator-estado-2026-11-25.md` [R]. É o **mesmo modelo** usado depois como baseline externo (fase 4) — ver Contradições/pendências.
- Temperatura: só a padrão (`supports_temperature: false`) [V]; `max_concurrent: 4`; cache de prompt `explicit` (cached_input = 0 em todas as chamadas) [V] config / [R] cache.
- Piloto (pré-registro 11-27): braço 1 `extend` 30 rot. × 15; braço 2 `generate` 25 lotes × 10 doc × 2; braço 3 híbrido 27 × 15; tetos US$ 3,00/2,00/2,50; gates G1–G10 e regra de decisão por diversidade [V] doc. Resultado `nenhum_passa` [R].
- Lote final (pré-registro 12-01 02:53, seed 20261201): reaproveita 543 do piloto (→ 544 no fim por desempate de TF-IDF); filtros posteriores (artefato `|`/"categoria", `sim_tok` < 0,10, `sim_car` ≥ 0,90, dedup entre fontes, texto igual a produto real); gates de qualidade Q1 vazamento = 0, Q2 ≤ 15% abaixo de 0,20 (deu 5,8%), Q3 2ª conferência cega 40 itens [V] docs.
- Consolidação: 1.288 → 1.260 → 1.243 → 1.233 → 1.141 → 1.141 → **1.139** [R]; contagem final verificada **1.139** (`match` 1.139, `sintetico_gerador` 1.139, 12 colunas) [V].
- Monitoramento: faixas A 52% / B 37% / C 11%; mediana `sim_tok` 0,455, `sim_car` 0,740; classe "unidade reescrita" 40,8% (B1′ 63%, piloto braço 1 79%, braço 3 87%) contra ~8% no real [R].
- Custo: piloto US$ 5,79 + teste de fluxo ~0,45 + lote 3,03 ≈ US$ 9,27 de 10, a preço inferido, λ não medido; uma tentativa interrompida (r018) sem custo registrado (~US$ 0,04) [R].
- Manifesto `dados/processados/treino_sintetico_pxp_manifesto.json`: `n_pares` 1.139, `fracao_abaixo_0_20` 0,0579, `checagem_final_vazamento` 0, sha da config `7174b286…`, nenhuma fonte excluída na Q3; **não registra o nome do modelo/deployment** [V].
- Arquivo ignorado pelo git (`dados/processados/*`) [V]; cópia fora do repo em `~/tcc-generator-teste/lote_final/treino/` [R].
- ADR-0022 e emendas [V]: 11-27 (aceito: só positivos, só treino, piloto 3 braços, teto 3.000, sementes só `autor_b2` de treino); 12-01 (lote sem vencedor, filtros posteriores, ablação obrigatória se houver GPU para dois SFT); 12-01 noite (principal COM sintético; ablação `sem_sintetico` opcional); 12-02 (triagem por LLM da B2 restante; ver §4).
- Não gerar mais: recomendação de 12-01 (critério C2) [V] doc; o autor manteve [R] memória.

#### 4. B2: desfecho (2026-12-02) e triagem por LLM no treino

| Item | Valor | Marca |
|---|---|---|
| Planilha em uso antes (sha `ab68c69d…`) | 417 match, 891 nao_match, 16 incerto, 2.401 sem rótulo | [V] manifesto |
| Planilha depois (sha `f8eab3ac…`, conferido agora) | **1.087 match, 899 nao_match, 17 incerto, 1.722 sem rótulo (3.725)** | [V] contado agora |
| Planilha original `anotacoes_treino_b2_pxp.csv` (congelada em 11-20) | 203 match, 403 nao_match, 11 incerto, 3.357 vazias (3.974) | [V] contado agora |
| B2 no `treino_pxp.parquet` atual | **1.974** (1.079 match, 895 nao_match) | [V] contado agora |
| Treino atual total | 39.932 (+1.139 sintéticos = 41.071 no SFT) | [V] |
| B2 no SFT obsoleto `a5cd877f` | 1.076 (339/737), treino de 22/11 | [V] manifesto / [R] 339/737 |

Triagem por LLM (o que foi feito, exatamente):
- Quem: o Claude (Anthropic), 14 instâncias com as mesmas instruções (sha `498c93ae…`), em 14 lotes; sem acesso aos rótulos [V] manifesto `triagem_b2/triagem_b2_manifesto.json` / [R] "sem acesso".
- Sobre o quê: 2.401 pares **pendentes da partição de treino** + 300 já anotados com rótulo oculto (calibração, seed 47), misturados (seed 48) [V].
- Saída: `POSITIVO_PROVAVEL` 774, `DUVIDA` 524 (inclui 99 promovidos de RESTANTE média), `RESTANTE` 1.103 (só confiança alta) [V].
- Calibração cega (300; 85 match): recall P∪D 82/85 = 96,5% (IC95% inf. 91,1%); 3 positivos em R; precisão de P 73/84 [V] `calibracao.json`.
- Anotado pelo autor: 679 pares, todos `POSITIVO_PROVAVEL` (661 alta: 654 match, 6 nao_match, 1 incerto; 18 média: 16 match, 2 nao_match) [V] manifesto.
- **Nenhum rótulo de LLM entrou no treino**: origem `triagem_llm_restante` não usada; RESTANTE (1.103) e amostra cega do RESTANTE (100, seed 49) **não** usados; DUVIDA não anotada [V] manifesto (`decisao_do_autor`) + ADR-0022 desfecho.
- Conformidade: ADR-0004 e item 7 do ADR-0013 proíbem LLM em validação/teste/amostra cega/TAIL; a triagem tocou só pares de treino, e o escopo foi aberto por emenda datada (ADR-0022 de 2026-12-02 e ADR-0015 item 3) **antes** do uso; respeita as regras [V] ADRs / [S] avaliação. Ressalvas registradas no próprio ADR: B2 deixou de ser amostra sem viés; risco de ancoragem (prefixo da triagem visível; 654/660 do autor vs 73/84 na calibração); auditoria cega de ~50 dos 670 não executada [V].
- `docs/triagem*`: não existe arquivo em `docs/` com esse nome; o material está em `dados/processados/triagem_b2/` (scripts auxiliares em `auxiliares/`, piloto em `piloto_superado/`) [V].

#### 5. Exportações e manifestos (`resultados/treino/manifesto_exportacao_pxp*.json`)

| Id do SFT | Quando (mtime) | Treino | B2 | Sintético | Val./teste/TAIL | Situação | Marca |
|---|---|---|---|---|---|---|---|
| `tcc-em/pxp-sft-cc5740c3` | 11-27 (arquivo 12-01 04:07) | 39.034 (18.218 match) | 1.076 | não | `tcc-em/pxp-validacao-5ef1f236`, `-teste-50ea0002`, `-tail-5307ad04` | histórico; ids com "/" nunca enviados | [V] |
| `tcc-em/pxp-sft-311d3819` | 12-01 04:07 | 40.173 (19.357 match) | 1.076 | sim (1.139) | idem | histórico | [V] |
| `tcc-em-pxp-sft-a5cd877f` | 12-01 19:52 | 40.173 | 1.076 | sim | `tcc-em-pxp-validacao-30b26cd4`, `-teste-60c94a8a`, `-tail-9a9b5ce7` | obsoleto, nunca enviado | [V] |
| `tcc-em-pxp-sft-88d77d31` | 12-01 19:52 | 39.034 | 1.076 | não | idem | ablação `sem_sintetico` com treino antigo; id obsoleto, não regerado | [V] |
| **`tcc-em-pxp-sft-4dcbc8f0`** | 12-02 14:02 | **41.071** (20.097 match / 20.974 nao_match) + validation 5.906 (25 match) | 1.974 | sim (1.139) | idem (`30b26cd4` 1.129, `60c94a8a` 290, `9a9b5ce7` 1.200) | **usado no treino real**; = `manifesto_exportacao_pxp.json` (sha `0d9eba92…`, igual nos registros de execução e congelamento) | [V] |

Composição do treino `4dcbc8f0` [V]: `autor_b2` 1.974, `neg_tamanho` 8.200, `pos_ordem` 2.116, `pos_ruido` 1.978, `pos_unidade` 1.333, `pos_abreviacao` 573, `tail_variante` 11.719, `tail_negativo` 11.879, `tail_nf` 160, `sintetico_gerador` 1.139.
Hashes vale-notar: os parquets de validação/teste/TAIL têm o mesmo sha em todos os manifestos (`20a10e71…`, `e4db1c2f…`, `f045809d…`) [V]; o split `validation` do SFT é o mesmo (`5921527e…`) [V].

Configs [V]:
- `configs/finetuning_pxp.yaml` (sha `51c3aa4b…`, mtime 12-02 14:30): Qwen3.5-2B, revision `15852e8c…`, bf16; `h100-x1`, `LOW`; LoRA r 16, alpha 32, dropout 0,05, 10 módulos; lr 2e-4, 2 épocas, batch 32/64, warmup 50, `max_length` 256, eval/ckpt a cada 200, `load_best_model_at_end`, `eval_loss`, seed/data_seed 42; smoke 20 passos; inferência amostragem K = 64, seed 20261125, ids [32, 33], ≥ 90% válidas, ≤ 5% inválidas globais; `fonte_sintetica.incluir: true`.
- `configs/finetuning_pxp_ablacao_sem_sintetico.yaml` (mtime 12-01 20:17): só nomes (`…-semsint-…`) e `incluir: false`; nunca rodado.
- `configs/template_prompt_pxp.yaml` (sha `0c242385…`, mtime 11-25): A = match, B = nao_match; pergunta em PT e instrução final em inglês; igual em todos os registros (`template_sha256`).

#### 6. Tasks na plataforma (`resultados/treino/execucao_*`, `payload_*`, `run_*`, `curvas_*`, `importacao_*`, `limiar_*`)

Todas `h100-x1`, `priority LOW`, `dry_run_valido: true`, revision `15852e8c…`, `template_sha256` `0c242385…`, `manifesto_sha256` `0d9eba92…`, `hf_token_no_payload: false`, `dharma_ai_version` logada `v0.5.9+unknown` [V].

| Task (8) | Tipo / rótulo | Enviado (UTC) | Terminou (UTC) | Estado | Produziu | Marca |
|---|---|---|---|---|---|---|
| `9b9893c1` | treino smoke | 12-02 20:51:26 | 20:58:24 | **FAILED** | nada (pod sem GPU real) | [V] estado / [R] causa |
| `313df968` | treino smoke (20 passos) | 12-02 23:04:23 | 23:11:41 | DONE | adaptador `…-smoke`; sem `trainer_state` nem log | [V] |
| `a8af331e` | inferência LoRA smoke, validação (10 linhas) | 12-02 23:15:53 | 12-03 00:36:09 (registro) / 23:22:37 (doc) | DONE | 640 linhas, saída copiada à mão para `saidas/` | [V]/[R] |
| `0812cf75` | inferência zero-shot smoke, validação | 12-03 00:35:07 | 00:40:49 | DONE | 640 linhas | [V] |
| `c55cf9cb` | **treino principal** | 12-03 04:35:43 | 04:56:11 | DONE | adaptador `<org>/tcc-em/qwen35-2b-pxp-lora-s42`; `run_pxp_c55cf9cb…json` (passos 2.568, melhor `checkpoint-1400`, `trainer_state` sha `46dd62aa…`), `curvas_…csv` | [V] |
| `ac451718` | inferência LoRA validação | 12-03 04:58:09 | 05:15:05 | DONE | 72.256 linhas (sha saída `926af3d8…`); `importacao_pxp_validacao_cross_encoder_lora.json`; `limiar_pxp_cross_encoder_lora.csv` | [V] |
| `0f317924` | inferência LoRA teste | 12-03 19:20:59 | 19:31:36 | DONE | 18.560 linhas (`cc05d6cb…`); importação teste | [V] |
| `4a435c0b` | inferência LoRA TAIL | 12-03 19:21:04 | 19:39:19 | DONE | 76.800 linhas (`51e47944…`); importação TAIL | [V] |
| `340bfe1b` | inferência zero-shot validação | 12-03 19:53:02 | 20:09:24 | DONE | 72.256 linhas (`e01e2fb1…`); limiar zero-shot | [V] |
| `5e2193f5` | inferência zero-shot teste | 12-03 20:12:29 | 20:21:58 | DONE | 18.560 linhas (`90739a5d…`) | [V] |
| `280a856a` | inferência zero-shot TAIL | 12-03 20:13:14 | 20:29:47 | DONE | 76.800 linhas (`55667960…`) | [V] |

Curvas (`curvas_pxp_c55cf9cb…csv`) [V]: `Loss/val` 0,014659 (200), 0,012343 (400), 0,004305 (600), 0,010857 (800), 0,009868 (1000), 0,007756 (1200), **0,003694 (1400)**, 0,022378 (1600), 0,005189 (1800), 0,006020 (2000), 0,005372 (2200), 0,005766 (2400), 0,004122 (2568). `Loss/train` inicial 0,187 (passo 1).
Ordem de congelamento verificada pelos horários [V]: limiar LoRA congelado (16:09 BRT = 19:09Z) antes do envio do teste LoRA (19:20:59Z); limiar zero-shot (17:11 BRT = 20:11Z) antes do teste zero-shot (20:12:29Z).
Payloads censurados [V]: treino com `monitors: []`, `model_id` `<DHARMA_ORG>/…`, `dataset_id` `tcc-em-pxp-sft-4dcbc8f0`; inferência com `folder_df_inferences` `tcc-em/inferencias/<rótulo>-<hash>` e `file_name_df_inferences` `saida.parquet`.

##### Falhas e resoluções
| Falha | Data | Resolução | Marca |
|---|---|---|---|
| Pod sem GPU real (NVML, bf16/gpu) no smoke `9b9893c1` | 12-02 | Dharma ("os nós voltaram"); reenvio `313df968` DONE | [R] |
| 403 no `05 baixar` (credencial AWS local de outra conta) | 12-02 | 12-03: perfil SSO DataScientist na conta "nonprod" da Dharma; `aws s3 cp` direto | [R] |
| CD-43: saída de inferência registrada como "Legacy (deprecated)", 0 linhas, sem download; arquivo real é `data.parquet`, não o nome pedido | 12-02/03 | contorno: leitura direta do S3; bug não corrigido pela plataforma | [R] |
| Webapp "Register" procura em prefixo errado | 12-01 | `05 registrar` pela API | [R] |
| Tela de upload exigia `metadata.json` completo e mesmas colunas por split | 12-02 | `preparar-upload` corrigido; `origem` fora da pasta | [R] |
| `trainer_state-best.json` enviado pela Dharma = checkpoint 200 | 12-03 | usado o do checkpoint 2568 | [R] |
| Logs do pod (`/v1/k8s/logs`) vazios após o fim | 12-02 | não resolvido: bf16 só confirmado indiretamente | [R] |
| Versão da biblioteca: API `v0.5.9+unknown` vs webapp `v0.5.10+unknown` | 12-03 | não resolvido | [V] API / [R] webapp |

#### 7. Registros de congelamento

| Registro | `congelado_em` | Insumos (sha) | Descongelamentos | Marca |
|---|---|---|---|---|
| `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json` | 2026-12-03 | config `51c3aa4b…`, template `0c242385…`, manifesto `0d9eba92…`, limiar `07483af6…`, importação val. `fcac59f1…`, predições val. `0e9a96e5…` (hash de conteúdo do parquet), registro do harness `44f8e5a0…`, script 05 hoje `7d4f3a92…` | 1, em 2026-12-06 (05 `2dc1b16c…` → `7d4f3a92…`, ablação sem TAIL; fora do período) | [V] todos conferem hoje (parquet via `harness.hash_insumo`) |
| `configs/congelamento_avaliacao_pxp_llama_zero_shot.json` | 2026-12-03 | mesmos config/template/manifesto/05/harness; limiar `89b46707…`, importação `7a126ff8…`, predições `f9358d82…` | 1, em 2026-12-06 (mesmo motivo) | [V] |
| `configs/congelamento_exportacao.json` | 2026-12-03 | hoje: 06 `717c0d92…`, `exportacao_resultados.yaml` `0b73facd…`, `avaliacao.yaml` `0e1cda2c…`, harness `44f8e5a0…` | 2026-12-04 (06 `28b0caec…` → `717c0d92…`, Luna) e 2026-12-06 (yaml `23b50cf8…` → `0b73facd…`, sem TAIL); os shas de 12-03 são os "anteriores" | [V] |
| `configs/congelamento_avaliacao.json` (harness) | 2026-11-16 | — | 2026-11-25 (nome `cross_encoder_lora`); nenhum no período | [V] |

Limiar LoRA: 0,890625 (IC 0,53125–1,0), F1 pond. 0,7757, PR-AUC pond. 0,7036, 1.129 pares (24 match; 1 match fora da blocagem). Zero-shot: 0,671875 (IC 0,546875–0,78125), F1 pond. 0,2966, PR-AUC pond. 0,2422 [V] CSVs.

#### 8. Script 06 (`scripts/06_avaliacao_exportacao.py`)

- 1ª execução real em 2026-12-03 (T18), 6 métodos (`cross_encoder_lora`, `llama_zero_shot`, `tfidf`, `bm25`, `levenshtein`, `jaccard`), 3 conjuntos, 28 arquivos; aviso único: ablação ausente [R] retomada 12-03 §7.4.
- Fixes presentes no código atual [V]: `NOMES_METODOS["llama_zero_shot"] = "Qwen zero-shot"` (l. 134–135) e `LEXICAIS_ESCALA_01` usado no gate (l. 807, 2091–2092). `make check` completo **não** rodado após os fixes em 12-03 [R].
- `resultados/relatorios/exportacao_06.json` atual é de **2026-12-06 16:05**, não da 1ª execução: 7 métodos (inclui `gpt_6_luna`), 31 arquivos, gate `tfidf`, referência do McNemar `cross_encoder_lora`, `sem_sintetico` ausente [V]. O relatório de 12-03 foi sobrescrito [V] mtime.
- P1 (`exportacao_resultados.yaml` com `sem_sintetico`) aplicado em 12-03 [V]; **P2 (legenda "vs. completo" → "vs. principal") não aplicado** (l. 1807, 1810) [V].

#### 9. Memórias, pendências e diário do período

- Memórias datadas no período [V] (lidas): `piloto-sintetico-pxp-estado-2026-11-27`, `script-06-implementado-estado-2026-11-27`, `lote-final-sintetico-pxp-estado-2026-12-01`, `status-prontidao-treino-2026-12-01`, `decisao-nao-gerar-mais-sinteticos-gemma`, `migracao-samsara-proxy-keycloak-2026-12-01`, `triagem-b2-restante-llm-piloto-2026-12-02` (parada no piloto de 100; superada pelo ADR), `estado-pos-smoke-2026-12-02-noite`, `pipeline-treino-completo-pxp-2026-12-03`.
- `docs/pendencias_autor.md`: blocos datados de 11-27 (D1, D3, D6, D7, D10, D11), 12-01 (D5, D13–D15, D16, D17–D20), 12-02 (A5 encerrada, D19, D21, D22, D3 fechada) e 12-03 (D22 resolvida, T5–T18, D20 parcial) [V].
- `docs/diario_pesquisa.md`: **nenhuma entrada entre 2026-11-16 e 2026-12-06** (pula de "2026-11-16 — Harness" para "2026-12-06 — Inferência local") [V].

### 2.4 Fase 4 — 04/12 a 06/12/2026

#### 1. Linha do tempo

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| 4 | 2026-12-04 11:24 | `docs/plano_hp_tail_gpt_2026-12-04.md` escrito antes das decisões (HP, modelo p/ TAIL, GPT na ALTA); depois superado em partes por 3 docs | mtime; cabeçalhos dos docs novos | Claude (redação) | fração TAIL citada 60% (depois corrigida p/ 57,8%) | [V] |
| 4 | 2026-12-04 11:46 | HP: não buscar "melhor configuração"; config única seed 42 | transcrição `f4e18113` ("1. Aceito. 2. Pode ser.") | autor aceitou recomendação | — | [V] |
| 4 | 2026-12-04 11:58 | Desenho condicional da TAIL (5 dobras agrupadas, ADR novo) "fechado", execução incerta; nunca executado | `f4e18113` ("Feche dessa forma, ainda não sei se vou prosseguir"); `docs/indice_planos_2026-12-04.md` §4 | autor | 30 positivos, 26 grupos | [V] transcrição / [R] desenho |
| 4 | 2026-12-04 12:04–12:08 | Chave Azure usada só para listar modelos; sem `gpt-5.4-mini`; autor decide não pedir deployment novo → `gpt-6-luna` | `f4e18113`; `docs/plano_benchmark_gpt6_luna_2026-12-04.md` §0 | autor | deployments: `gpt-6-luna`, `gpt-6-sol`, `gpt-5.6-terra`, `gpt-6-luna-BID` | [V] transcrição / [R] lista |
| 4 | 2026-12-04 ~15:14 | Contato da Dharma-AI libera verbalmente a chave como baseline ("pode rodar um tanto mais", sem teto numérico); sem registro escrito | `f4e18113` (colagem de conversa às 15:14); `docs/pendencias_autor.md` D8 | Contato da Dharma-AI (verbal) | saldo estimado ~US$ 0,7 de 10 | [R] |
| 4 | 2026-12-04 15:41–15:48 | Sem TAIL: D1 ablação (pxp segue principal), D2 manter 1.139 sintéticos, D3–D8 fechadas | `f4e18113` ("Concordo", "Mantenho", "Aceito"); `docs/plano_treino_sem_tail_alta_2026-12-04.md` (mtime 15:48) | autor | 23.758/41.071 = 57,8% TAIL | [V] |
| 4 | 2026-12-04 15:51–15:52 | Autor decide rodar 3 planos em 3 sessões; sessão "réplica por seed" (`2ec51277`) aberta e interrompida na 1ª mensagem; nada feito | transcrições `f4e18113`, `2ec51277` (1 mensagem, 15:52) | autor | — | [V] |
| 4 | 2026-12-04 15:55–16:04 | Luna: R1 (B) externo só no 06; validador no auxiliar; "o autor roda"; contingência (c) só no teste c/ limiar 0,5; nota ADR-0013 + linha CLAUDE.md; spec 002 RF2 LLaMA→Qwen | `f1507943` (respostas a AskUserQuestion 15:55, 16:00, 16:02, 16:04) | autor (todas "Recomendado") | — | [V] |
| 4 | 2026-12-04 16:08 / 16:27 | Deployment `gpt-6-luna`; pré-registro Luna **aprovado** ("Aprovo"), teto US$ 5, thinking desligado | `f1507943`; `docs/preregistro_baseline_luna_2026-12-04.md` §5 | autor | teto US$ 5 | [V] |
| 4 | 2026-12-04 16:29 | 06 editado só para o Luna; descongelamento `script_06` `28b0caec…`→`717c0d92…` (antes de qualquer predição do Luna); 06 sem Luna regerou 28 saídas byte a byte | `configs/congelamento_exportacao.json` (`descongelamentos[0]`); mtime do 06 = 12-04 16:29; sha atual = `717c0d92…` | autor ("Ok") | — | [V] registro/sha; [R] byte a byte |
| 4 | 2026-12-06 12:33 | R4 revisto: autor pede que o Claude rode `minima` (depois `piloto`, `congelar`, `teste`), `.env` carregado só no subprocesso | `f1507943` ("Prossiga, rode `minima`") | autor | — | [V] |
| 4 | 2026-12-06 12:39–12:41 | Chamada mínima: 4 registros — HTTP 400 (`top_logprobs`=20), 400 (`max_completion_tokens`=1), 429 (TPM eastus), 200 (resposta A, 0 tokens de raciocínio) | `resultados/baseline_llm/chamadas_minima.jsonl` (4 linhas) | — | 89 tokens entrada, 4 saída, US$ 0,000124 | [V] |
| 4 | 2026-12-06 12:44–12:45 | Piloto modo (c), 30 pares da validação (seed 20261204): 30/30 HTTP 200, `top_logprobs` com **1 entrada** em 30/30 → score saturado 0/1 | `chamadas_piloto_c.jsonl` (30 linhas); `resultados/treino/piloto_pxp_gpt_6_luna_c.json` (`modo_sugerido` "c") | — | 29 B / 1 A; US$ 0,003718 | [V] |
| 4 | 2026-12-06 12:48 | **Desvio declarado**: modo (a) (3 execuções, maioria, limiar 0,5 a priori) no lugar de (c) que a árvore mandava; sem validação inteira; Luna sem PR-AUC | `f1507943` (resposta "(a) 3 execuções, maioria, limiar 0,5 (Recomendado)"); pré-registro §4 | autor (por recomendação do Claude) | — | [V] |
| 4 | 2026-12-06 12:51–12:52 | 1º `teste` barrado pela barreira de rótulo (CLI passava `id_a`,`id_b`), sem chamada; corrigido; congelamento refeito: sha do script `0a1ed258…`→`13718b0a…` | `f1507943` ("Pode, e em seguida, rode `teste`"); `configs/congelamento_baseline_externo_pxp_gpt_6_luna.json` (mtime 12:52; script `13718b0a…` = sha atual) | autor/Claude | config `21c82405…` (= sha atual) | [V] sha/mtime; [R] bloqueio |
| 4 | 2026-12-06 12:54–13:48 | Teste Luna: 290 pares × 3 execuções. 871 registros = 870 HTTP 200 + 1 HTTP 429 (2º par esgotou 6 tentativas às 12:56 e foi reemitido com sucesso). Exec. 1 12:54–13:23, 2 13:23–13:35, 3 13:35–13:48 | `chamadas_teste.jsonl` (871 linhas, `hash_config` `396d375f…`), `resultados/treino/importacao_pxp_teste_gpt_6_luna.json` | — | entrada 75.534; saída 3.480; raciocínio 0; US$ 0,106055 (preço inferido); latência média 1,45 s; 4 scores distintos (0: 145, ⅓: 2, ⅔: 3, 1: 140); predito match 143 | [V] |
| 4 | 2026-12-06 13:48–16:05 | Parquet do Luna e 06 regerado com Luna (LoRA×Luna, Luna×Qwen zero-shot) | `resultados/predicoes/externos/produto_produto_teste_gpt_6_luna.parquet` (13:48); `resultados/metricas/avaliacao_pxp_mcnemar*.csv` (16:05) | — | ver §2 | [V] |
| 4 | 2026-12-06 13:55–14:12 | Autor envia prints da aba *Resources*; escopo do custo só o modelo final (sem Qwen zero-shot); `docs/custo_computacional_lora_vs_luna_2026-12-06.md` escrito | `f1507943` (14:09 "Vamos focar nas métricas apenas do modelo final"); doc | autor | ver §5 | [V] |
| 4 | 2026-12-06 14:14–14:20 | **T19**: autor autoriza ("Pode escrever… considerar o preço geral, pois a Dharma tem parceria com GCP e Azure"); texto preparado em scratchpad e aplicado ao `main.tex` por script; LLaMA→Qwen3.5-2B em objetivo, resumos, escolha do SLM, zero-shot, tabela de critérios; PDF compilado | `f1507943` (Bash `aplicar.py` 14:19, `make latex` 14:19); `latex/tcc_artigo/tabelas/tab_criterios_selecao_slm.tex` mtime 14:19 | autor (pedido) / Claude (redação) | PDF 46 p. nessa compilação (relato em `pendencias_autor.md`) | [V] transcrição; [R] 46 p. |
| 4 | 2026-12-06 14:26–14:27 | Sem TAIL: R1 `fonte_tail.incluir` só no overlay, R6 IC do ΔF1 decide, R7 `com_adjudicacao` primária; plano aprovado | `599a1229` (AskUserQuestion 14:26; "Execute o plano" 14:27) | autor | — | [V] |
| 4 | 2026-12-06 14:27–14:35 | 05 editado (variante `sem_tail`, `excluir_fonte_tail`); overlay criado; `exportacao_resultados.yaml` ganha `sem_tail`; descongelamentos registrados; exportação SFT `7aa8ce2b`; não regressão do pxp (manifesto `0d9eba92…` igual) | mtimes: overlay 14:27, 05 14:29, `exportacao_resultados.yaml` e registros 14:32, `resultados/treino/ablacao_sem_tail/manifesto_exportacao_pxp.json` 14:35 | autor (plano aprovado 14:27) | 17.313 linhas (8.218 match / 9.095 não) | [V] shas/mtimes/linhas; [R] prova byte a byte |
| 4 | 2026-12-06 14:36 | Pré-registro sem TAIL **aprovado** ("1. Aprovo.") antes do 1º upload | `599a1229`; `docs/preregistro_ablacao_sem_tail_2026-12-06.md` §5 | autor | — | [V] |
| 4 | 2026-12-06 15:06:59–15:18:42 | Treino sem TAIL (task `96dd05c5…`), h100-x1; 1.084 passos; melhor checkpoint 400 | `resultados/treino/ablacao_sem_tail/execucao_pxp_treino_96dd05c5….json`, `run_pxp_96dd05c5….json`, `curvas_…csv` | autor (submissão) | `eval_loss`: 200 0,00891; **400 0,00428**; 600 0,01064; 800 0,00441; 1000 0,00435; 1084 0,00621 | [V] |
| 4 | 2026-12-06 15:24:58–15:41:18 | Inferência validação sem TAIL (`7473a35f…`), 1.129 pares, 0 sem predição | `execucao_pxp_validacao-lora-r1_7473a35f….json`; `importacao_pxp_validacao_cross_encoder_lora.json` | autor | limiar P2 0,90625 (IC [0,484; 1,0]); F1 pond. 0,767; PR-AUC 0,690 [0,460; 0,917]; 41 scores distintos | [V] |
| 4 | 2026-12-06 15:51 | `congelar-limiar --ablacao sem_tail` com aval ("Pode") | `599a1229`; `configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json` (mtime 15:51; hashes conferem, inclusive hash de conteúdo do parquet `c9c1b6ad…`) | autor | — | [V] |
| 4 | 2026-12-06 15:52:11–16:01:27 | Inferência teste sem TAIL (`71ec6dcd…`), 290 pares; TAIL de inferência fora (D8) | `execucao_pxp_teste-lora-r1_71ec6dcd….json`; `importacao_pxp_teste_cross_encoder_lora.json` (16:04) | autor | 0 sem predição | [V] |
| 4 | 2026-12-06 16:05 | 06 roda com a variante: `avaliacao_pxp_ablacao.csv` e `tab_ablacao_pxp.tex` | mtimes | Claude | ΔF1 +0,050 [−0,070; +0,204]; b/c 8/10; p 0,815 → **empate** | [V] |
| 4 | 2026-12-06 16:08 | Subseção "Ablação: treino sem os dados da TAIL" inserida no `main.tex` (cópia de segurança em scratchpad); PDF recompilado | `599a1229` (Bash 16:08:28); mtime `main.tex`/`main.pdf`/`main.log` 16:08 | Claude (a pedido, "Prossiga" 16:07) | PDF **47 páginas** | [V] |
| 4 | 2026-12-06 16:11 | **Plano 1 (HP condicional + réplica por seed 43/44) descartado** | `f4e18113` ("Não quero incluir nem fazer nada do `Plano 1`… Quero descartar"); aviso no topo de `docs/plano_hiperparametros_condicional_2026-12-04.md` (16:16) | autor | — | [V] |
| 4 | 2026-12-06 16:16 | `docs/registro_sessoes_luna_semtail_2026-12-06.md` e `docs/prompt_retomada_2026-12-06.md` escritos | `f4e18113` (Write 16:16) | Claude | `make check` 2.294 ok, 1 pulado | [V] doc; [R] testes |
| 4 | 2026-12-06 16:26–16:56 | Autor propõe testar o modelo final localmente; planejamento; **plano aprovado** ("Aprovo o plano") | `3b509cda` (16:26, 16:56); `docs/plano_inferencia_local_quantizacao_2026-12-06.md` | autor | — | [V] |
| 4 | 2026-12-06 16:57–17:11 | T0: `revisions/best/` = checkpoint-200 (não o melhor); `weights/` = checkpoint-1400 (sha `ff90bf2b…`) | pré-registro local §3 e §5 (shas em fluxo do storage) | autor baixou; Claude comparou | best `eval_loss` 0,0147 vs 0,00369 | [R] (storage não reconferido) |
| 4 | 2026-12-06 17:36–17:42 | Regra "sem torch no `uv.lock`" **revogada**; grupo opcional `inferencia-local` | `3b509cda`; `pyproject.toml` (grupo com torch, transformers, peft, safetensors, huggingface_hub, mlx, mlx-lm) | autor ("quem dita as regras sou eu") | — | [V] |
| 4 | 2026-12-06 18:11–18:17 | Fumaça só na validação (5, 40 e 122 pares) + controle negativo checkpoint-200 | pré-registro §5; `resultados/inferencia_local/fumaca/` (existe) | Claude | ckpt-200: 56/122 com p<0,001; final: 0 | [R] números / [V] pasta |
| 4 | 2026-12-06 18:20–18:26 | L1 na validação inteira ("Vale, prossiga") → H1 cumprida | `resultados/inferencia_local/equivalencia_validacao_L1.json` (18:26) | autor | 0 p<0,001; razão 0,94; 2 decisões (IC99 0–2); massa ≥ 0,9985 | [V] |
| 4 | 2026-12-06 18:28 | **"1. Aprovo."** do pré-registro de inferência local — dado **antes** da v1 final (Claude disse que ainda preencheria shas) e antes das últimas edições do script (até 18:33); v1 e sha `b5503a7a…` gravados ~18:57 | `3b509cda` (mensagem do assistente 18:26 e Bash 18:29–18:57); mtime `scripts/inferencia_local_pxp.py` 18:33 | autor | — | [V] |
| 4 | 2026-12-06 18:32–18:54 | Mesclagem, conversões MLX (bf16, q8, q4, `dtype=bfloat16`), variantes na validação | `variantes_vs_L1_validacao.json` (18:55); `logits_validacao_*.jsonl` (1.129 linhas cada) | Claude | M4: 4 decisões trocadas, dif. máx. 0,711 | [V] |
| 4 | 2026-12-06 19:01–19:19 | L1 e M16 no teste com `medir_energia.sh` (sudo, autor) | `logits_teste_L1.jsonl` 19:01; `…M16` 19:05; `energia/` | autor | 290 linhas cada | [V] |
| 4 | 2026-12-06 22:51 | 1ª tentativa M8 no teste **interrompida** (Chrome aberto), 50/290; movida para `descartadas/` | `resultados/inferencia_local/descartadas/M8_teste_interrompida_2026-12-06/` (50 linhas + plist) | autor/Claude | — | [V] |
| 4 | 2026-12-06 22:55–23:01 | M8 refeito, M4, L1m no teste; equivalência L0×L1 no teste; variantes×L1 | `logits_teste_M8` 22:55, `M4` 22:58, `L1m` 23:01; `equivalencia_teste_L1.json`, `variantes_vs_L1_teste_sem_rotulo.json` (23:01) | — | H1 teste ok; M8 2 trocas; M4 5 | [V] |
| 4 | 2026-12-06 23:02–23:10 | `comparacao_teste.csv` (23:02); autor: **sem custo em dólar da energia** (23:08) e desempenho entra na comparação (23:09); `comparar_inferencia_local_pxp.py` editado (23:09) e `comparacao_teste_completa.csv` gerado (23:10) | `3b509cda`; mtimes | autor | ver §6 | [V] |
| 4 | 2026-12-06 23:13–23:16 | "Registre tudo": registro, diário, pendências, custo, plano, prompt de nova sessão atualizados; `main.tex` não tocado ("ainda não") | mtimes 23:15–23:16; `main.tex` 16:08 | autor | — | [V] |
| 4 | 2026-12-06 ~23:31 | Decisão: versão de 07/12 é o TCC final; pxd cortado (ver bloco PXD) | memória `decisoes-versao-final-07-12-e-corte-pxd-2026-12-06.md` (mtime 23:31) | autor | — | [R] |

#### 2. Baseline GPT-6 Luna — conferência na fonte primária

| Item | Valor | Fonte | Marca |
|---|---|---|---|
| Script | `scripts/baseline_llm_luna.py` sha `13718b0a…` (= registro de congelamento); subcomandos `minima`, `piloto`, `validacao`, `congelar`, `teste`, `resumo`; pastas fixas `resultados/baseline_llm`, `resultados/predicoes/externos` | `shasum`; grep l.62–65 | [V] |
| Config | `configs/baseline_llm_luna.yaml` sha `21c82405…` (versão 4, `modo: a`, `regra_limiar: a_priori`, `seed: null`) | `shasum` = registro | [V] sha / [R] versão |
| Template | `configs/template_prompt_pxp.yaml` sha `0c242385…` (o mesmo do LoRA e da inferência local) — **arquivo não rastreado pelo git** (`??`) | `shasum`; `git status` | [V] |
| Parâmetros efetivos do teste | `max_completion_tokens` 16, `n` 1, `reasoning_effort` "none", sem logprobs | `params` no JSONL | [V] |
| Modelo devolvido | `gpt-6-luna-2026-09-22` (870/870) | JSONL | [V] |
| Gasto total da chave nesta fase | minima 0,000124 + piloto 0,003718 + teste 0,106055 = **US$ 0,1099** (preço inferido 1,10/6,60 por 1M, nunca medido) | soma dos `custo_inferido` | [V] soma / [R] preço |
| Score | 4 níveis {0, ⅓, ⅔, 1}; maior empate 145; limiar 0,5 a priori | parquet + importação | [V] |
| Resultado (com adjudicação, 290) | P 0,776 / R 0,926 / F1 0,845 [0,679; 0,955]; bruto TP134 FP9 FN8 TN139 | `avaliacao_pxp_ponderado.csv` | [V] |
| LoRA (referência) | P 0,788 / R 0,913 / F1 0,846 [0,678; 0,957]; bruto 133/9/9/139 | idem | [V] |
| Qwen zero-shot | P 0,670 / R 0,370 / F1 0,477 [0,228; 0,701]; bruto 36/1/106/147 | idem | [V] |
| LoRA × Luna | ΔF1 +0,0015 [−0,041; +0,045]; b=7, c=8, p=1,000; sem adjudicação ΔF1 −0,011 [−0,052; 0,028], b=5, c=8, p=0,581 | `avaliacao_pxp_mcnemar.csv` | [V] |
| Luna × Qwen zero-shot | ΔF1 +0,368 [0,212; 0,588]; b=98, c=8, p≈8e−21 | `avaliacao_pxp_mcnemar_luna_zero_shot.csv` | [V] |
| PR-AUC do Luna | inexistente (sem score contínuo, sem validação) | pré-registro §4 | [V] |
| Testes | `tests/test_baseline_llm_luna.py` 44 funções de teste (+parametrize; doc diz 50); `tests/test_integracao_06_luna.py` 16 | grep `def test_` | [V] contagem de funções / [R] 50 |
| Emendas | spec 002 RF6 (l.15) e critério de aceite (l.25); nota de 2026-12-04 no ADR-0013 (l.82); linha no `CLAUDE.md` (l.55) | grep | [V] |
| Sintéticos e Luna | cabeçalhos de `configs/piloto_sintetico_pxp.yaml` e `configs/lote_final_sintetico_pxp.yaml` dizem "deployment Luna"; o nome efetivo vem da variável `TCC_GERADOR_DEPLOYMENT` → não é possível provar que foi `gpt-6-luna` e não `gpt-6-luna-BID` | grep | [V] |

#### 3. Ablação sem TAIL — conferência

| Item | Valor | Fonte | Marca |
|---|---|---|---|
| Overlay | `configs/finetuning_pxp_ablacao_sem_tail.yaml` sha `3145edcf…` (= pré-registro e registro) | `shasum` | [V] |
| Config base inalterada | `configs/finetuning_pxp.yaml` sha `51c3aa4b…` (mtime 12-02 14:30) | `shasum`/`stat` | [V] |
| 05 | sha `7d4f3a92…` (= registros); 06 `717c0d92…`; harness `717e1a5c…`; `configs/exportacao_resultados.yaml` `0b73facd…`; `configs/avaliacao.yaml` `0e1cda2c…`; `configs/congelamento_avaliacao.json` `44f8e5a0…` | `shasum` | [V] |
| Treino | 17.313 linhas; validação SFT 5.906; 1.084 passos; melhor ckpt 400 (`eval_loss` 0,004278) vs pxp ckpt 1.400 (0,003694) em 2.568 passos; `versao_dharma_ai` v0.5.9+unknown | `run_pxp_96dd05c5….json`, `run_pxp_c55cf9cb….json`, `execucao_…json` | [V] |
| Composição | 8.200 neg_tamanho + 895 autor_b2 negativos ⇒ 90,2% `neg_tamanho`; origens somam 17.313 | pré-registro §1 (aritmética conferida) | [R] contagens / [V] aritmética |
| Limiar | 0,90625 (pxp 0,890625; IC pxp [0,531; 1,0], sem TAIL [0,484; 1,0]) | `limiar_pxp_cross_encoder_lora.csv` (dois) | [V] |
| Teste (com adj.) | F1 0,896 [0,824; 0,946] vs 0,846; ΔF1 +0,0503 [−0,0696; +0,2038]; b=8, c=10, p=0,8145 | `resultados/metricas/avaliacao_pxp_ablacao.csv` | [V] |
| Sensibilidade (sem adj., 281) | F1 0,908; ΔF1 +0,062 [−0,053; +0,216]; b=c=8, p=1,0 | idem | [V] |
| Desfecho | empate pela regra R6 (IC inclui 0); pxp segue principal | pré-registro §1 | [V] |
| Fora | inferência da TAIL com `sem_tail` (D8), "ALTA pura", `sem_sintetico` (YAML pronto, nunca rodado) | pré-registro; `configs/finetuning_pxp_ablacao_sem_sintetico.yaml` existe | [V] |
| Testes | `test_unitario_05_sem_tail.py` 11 funções; `test_integracao_05_sem_tail.py` 6 | grep | [V] |

##### Descongelamentos registrados nesta fase (shas antes → depois)

| Registro | Insumo | Antes → depois | Data | Flags | Marca |
|---|---|---|---|---|---|
| `configs/congelamento_exportacao.json` | `script_06` | `28b0caec…` → `717c0d92…` | 2026-12-04 | `antes_de_qualquer_predicao_do_luna` | [V] |
| `configs/congelamento_exportacao.json` | `config_exportacao` | `23b50cf8…` → `0b73facd…` (doc) | 2026-12-06 | `antes_de_qualquer_predicao_da_variante_sem_tail`, `depois_de_predicao_do_pxp` | [V] registro (sha antigo [R]) |
| `configs/congelamento_avaliacao_pxp_cross_encoder_lora.json` | `script_05` | `2dc1b16c…` → `7d4f3a92…` | 2026-12-06 | idem | [V] |
| `configs/congelamento_avaliacao_pxp_llama_zero_shot.json` | `script_05` | `2dc1b16c…` → `7d4f3a92…` | 2026-12-06 | idem | [V] |
| Novos registros | `congelamento_baseline_externo_pxp_gpt_6_luna.json` (12-06 12:52); `congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json` (12-06 15:51) | — | — | — | [V] |

Todos os shas atuais dos insumos conferem com os registros (parquets por hash de conteúdo, `hash_insumo` em `scripts/harness_avaliacao.py:923`) [V].

#### 4. Plano 1 (hiperparâmetros condicional e réplica por seed)

- Decisão de 2026-12-04 11:46: não buscar HP; config única seed 42 [V `f4e18113`].
- 2026-12-06 16:11: descartado por completo (sem busca, sem seeds 43/44); sessão `2ec51277` nunca passou da 1ª mensagem [V].
- Justificativas registradas: validação com 24 positivos dentro da blocagem, 1.025 empates, teste não pode selecionar [R `docs/plano_hiperparametros_condicional_2026-12-04.md` §1].
- O `main.tex` declara a limitação ("Uma execução, sem busca de hiperparâmetros") e lista réplica por semente da ablação como trabalho futuro [V l.553, l.571].

#### 5. Custo computacional (plataforma × Luna)

| Item | Valor | Origem | Marca |
|---|---|---|---|
| Tempos de GPU (fila / execução) | treino `c55cf9cb` 3/16 min; validação `ac451718` 1/15; teste `0f317924` 2/7; TAIL `4a435c0b` 2/15; 1× H100 80 GB, tier `h100-x1` | prints da aba *Resources* enviados pelo autor (não estão no repo) | [R] |
| Coerência com registros | enviado→terminou: treino 20,5 min; validação 16,9; teste 10,6; TAIL 18,3 | `resultados/treino/execucao_pxp_*.json` | [V] |
| "Total" 69–84 h do webapp | ignorado (não é tempo de computação) | doc de custo §1 | [R] |
| Modelo de custo fixo | ~4 min de carga + ~105 pares/min (regressão grosseira de 3 pontos) | doc de custo §1 | [R] |
| Preços GPU | GCP us-central1 por H100: sob demanda 11,06; Spot 6,59; DWS Flex 4,79; CUD 3a 4,86 US$/h — **colados pelo autor, sem fonte primária** (texto de assistente de IA) | doc de custo §3.2 | [R] |
| Preços Luna | 1,10/6,60 US$/1M (inferido de `configs/lote_final_sintetico_pxp.yaml` l.132) ou 0,10/0,50 ("visão geral por IA", sem fonte) | YAML [V]; o resto [R] | [V]/[R] |
| No `main.tex` (l.513–543) | tabela `tab:custo-computacional`: treino 1,28–2,95; validação 1,20–2,77; teste 0,56–1,29; TAIL 1,20–2,77; cadeia mínima 3,03–7,00; Luna 0,11. Por par em lote: US$ 0,0008–0,0018 (conferido: 1/(105·60) h × 4,79–11,06) vs Luna 0,0004 | `main.tex` | [V] |
| Marcador | `[a confirmar: fonte oficial e data dos preços de lista da GPU e do GPT-6 Luna…]` (l.518) | grep | [V] |
| Desatualizado frente à inferência local | (a) l.318 "O treino e a inferência serão executados na infraestrutura da Dharma-AI" e l.320 "o treino ocorre exclusivamente…"; (b) l.543 "operar dentro da infraestrutura… Esses argumentos não foram medidos aqui" — a inferência local mediu que o modelo roda num Mac M4 (5,04 GB, 0,229 s/par); (c) a seção não tem linha do custo local (por decisão do autor, sem dólar; só memória/tempo/CPU/GPU) | `main.tex`; `resultados/inferencia_local/` | [V] |

#### 6. Inferência local e quantização — conferência

| Item | Valor | Fonte | Marca |
|---|---|---|---|
| Scripts | `scripts/inferencia_local_pxp.py` sha `b5503a7a…` (= pré-registro v1; mtime 18:33); `scripts/medir_energia.sh` `b2b7c8d5…` (= pré-registro; 18:31); `scripts/comparar_inferencia_local_pxp.py` `44558c09…` (**sem sha no pré-registro**; mtime 23:09, depois dos resultados) | `shasum`/`stat` | [V] |
| Grupo `inferencia-local` | torch≥2.8, transformers≥5.2, peft≥0.17, safetensors≥0.5, huggingface_hub≥1.0, mlx/mlx-lm (só darwin arm64) | `pyproject.toml` l.64–74 | [V] |
| Modelo | Qwen3.5-2B rev. `15852e8c…` + adaptador `weights/` = ckpt-1400 (`ff90bf2b…`); limiar 0,890625 a priori; score = softmax entre tokens 32/33 | pré-registro §1 | [R] (pesos fora do repo) |
| H1 validação (1.129) | 0 p<0,001; dif. média 0,00241/0,00256 (razão 0,94); 2 decisões (IC99 0–2); massa mín. 0,9985; Pearson 0,998; Spearman 0,49 | `equivalencia_validacao_L1.json` | [V] |
| H1 teste (290) | 0 p<0,001; razão 0,80; 1 decisão (IC99 0–4); massa 0,9989; Pearson 0,9997 | `equivalencia_teste_L1.json` | [V] |
| H2 (teste, com adj.) | L0 0,846 (133/9/9/139); L1 = L1m = M16 0,847 (134/9/8/139); M8 0,841, 2 trocas, ΔF1 −0,0064 [−0,0209; 0,0] → aceitável; **M4 0,826, 5 trocas, ΔF1 −0,0217 [−0,0502; −0,0047] → NÃO aceitável**; Luna 0,845 (14 decisões ≠ L1; b=c=7) | `comparacao_teste_completa.csv` | [V] |
| H2 (sem adj., 281) | M8 −0,0066 [−0,0211; 0] aceitável; M4 −0,0223 [−0,0516; −0,0048] não | idem | [V] |
| Recursos (teste) | memória pico L1 5,04 / M16 3,98 / M8 2,30 / M4 1,36 GB; s/par 0,229 / 0,190 / 0,189 / 0,190; GPU 11,24 / 16,82 / 17,09 / 16,48 W; CPU 0,55 / 0,32 / 0,32 / 0,31 W; ANE 0; GPU máx. M8 33,9 W (amostra isolada) | `recursos_teste.csv` | [V] |
| "Potência incremental" do registro | = `total_w` − repouso (L1 11,79−0,12 = 11,67) | aritmética | [V] |
| Validação, variantes×L1 | L1m/M16/M8 0 decisões; M4 4 (dif. máx. 0,711) | `variantes_vs_L1_validacao.json` | [V] |
| Arquivos | `logits_validacao_*` 1.129 linhas ×5; `logits_teste_*` 290 ×5; descartada M8 50 linhas | `wc -l` | [V] |
| Testes | unit 40 funções, transformação 45, integração 8 (doc: 50/51/8; suíte 2.403 ok, 1 pulado) | grep | [V] funções / [R] suíte |
| Tipo de quantização | afim weight-only, `mlx_lm.convert`, grupo 64, sem calibração, bf16 | registro §3.5 | [R] |
| Custo em dólar | não calculado (decisão do autor 23:08); linha H3 do pré-registro com tarifa/câmbio ilustrativos fica só como registro, **não citar** | `3b509cda`; pré-registro §5 | [V] |
| Ambiente | torch 2.15.0, transformers 5.26.0, peft 0.22.0, mlx 0.32.5, mlx-lm 0.32.2, Python 3.14.6, macOS 27.0.1, M4 16 GiB | pré-registro §3/§5 | [R] |

#### 7. T19 e estado do `main.tex`

| Item | Valor | Marca |
|---|---|---|
| `git diff HEAD --stat` | +165 / −11 linhas (acumula sessões de 25/11 a 06/12); hunks: l.102/109 (resumos), 244 (objetivo), 282–302, 316–320, 340, 354, 416, **421–562 (Resultados e Discussão, novo)**, 571 (trabalhos futuros) | [V] |
| Quando | T19 aplicado ~14:19 de 12-06 (`f1507943`); subseção 7.5 (ablação) às 16:08 (`599a1229`); mtime final 16:08; nada depois (inferência local não entrou) | [V] |
| Conteúdo | Resultados: treino, limiar/validação, teste, comparação estatística, ablação sem TAIL, pipeline progressivo, análise de erro, benchmark TAIL, referência externa e custo, ameaças (11 itens) | [V] |
| PDF | `main.log`: 47 páginas, 739.094 bytes; 2 avisos (deprecação `\settocpreprocessor`, babel `brazil`); 1 overfull, 24 underfull; nenhuma referência indefinida | [V] |
| Marcadores | `[a definir]` l.196, 278, 280, 295; `[a confirmar]` l.278, 346, 518; `[a levantar]` l.416 (patente, com o orientador); l.333 "a medição do seu recall é etapa em execução" (blocagem p×p, embora `tab_recall_blocagem_pxp.tex` exista desde 12-02) | [V] |
| Figura com `\fonte` errado | `latex/tcc_artigo/figuras/fig_curvas_treino_pxp.tex` l.9: "a partir do teste produto × produto anotado" (figura de curvas de treino; bug do 06) | [V] |
| Números do texto conferidos | F1 0,846/0,845/0,477; ΔF1 0,002 [−0,041; 0,045]; b/c 7/8; sem adj. −0,011, p 0,581; Luna×Qwen 0,368 [0,212; 0,588]; ablação 0,896 vs 0,846, +0,050 [−0,070; 0,204], 8/10, p 0,815; limiar 0,906; 1.084 passos; ckpt 400 (≈¾ da 1ª época: 400/542); pico 2,5× no passo 600; 18 discordantes; 31 scores distintos e maior empate 130 no teste LoRA | [V] |

### 2.5 Índice das sessões do Claude Code e datas das decisões

#### 1. Sessões, por início

| Sessão | Início (BRT) | Fim (BRT) | Msgs do usuário | Tema (paráfrase) |
|---|---|---|---|---|
| 9305b0f2 | 2026-10-31 20:13 | 2026-11-04 00:52 | 42 (42) | 1.2b: blocagem produto × produto em TDD (spec antes, RED/GREEN); anotação do pool em lotes (03/11); congela TF-IDF k=20 (03/11 18:25); Q7/Q8 (cenário C) [V] |
| 30ef2bdf | 2026-11-03 17:19 | 2026-11-04 11:22 | 3 (3) | Como incluir CPT no treino (SFT vs CPT+SFT) [V] |
| 9944e597 | 2026-11-12 23:26 | 2026-11-13 00:19 | 5 (5) | Status e próximos passos; confirma 80/20 (Q9), destino do pool e rótulo da validação [V] |
| 125051a0 | 2026-11-13 00:20 | 2026-11-13 02:57 | 20 (20) | Retomada 1.2b → treino: escolha da B2, aval à direção do ADR-0015 e à receita de perturbação, negativos da mesma loja, montagem do treino [V] |
| d22c6925 | 2026-11-15 18:49 | 2026-11-16 12:22 | 17 (17) | Retomada (leitura): reteste A3, `incerto` como classe (adiado em duas etapas) [V] |
| 707b2814 | 2026-11-15 18:49 | 2026-11-16 13:02 | 23 (7) | Fork de d22c6925 (própria desde 16/11 12:23): reteste sem esperar 7 dias, aprova adjudicação dos 19 `incerto`, ADR-0016 [V] |
| 5296d986 | 2026-11-15 18:49 | 2026-11-16 14:04 | 34 (12) | Fork de 707b2814 (própria desde 16/11 13:06): adjudicação anotada, aprova ADR-0018 e §4.1, compõe `teste_pxp.parquet`, prompt do harness [V] |
| 71cae333 | 2026-11-16 14:05 | 2026-11-16 17:16 | 36 (36) | Planejamento e execução do harness de avaliação e baselines (P1–P5), validação, TAIL pontuada [V] |
| 9351b43d | 2026-11-16 14:05 | 2026-11-16 17:18 | 36 (1) | Fork de 71cae333: só o pedido de prompt de encerramento (17:18) [V] |
| 646380b4 | 2026-11-16 17:18 | 2026-11-25 17:13 | 2 (2) | Diagnóstico do TCC em sessão nova (16/11); retomada em 25/11 só para encerrar [V] |
| 4fdfa039 | 2026-11-19 16:03 | 2026-11-25 13:31 | 45 (45) | GPU/Samsara: mensagem a contato da Dharma; anotação da B2 (20–23/11), deduplicação, auditoria da parte A (22/11); Dataset Generator; Trilha da Dharma (25/11) [V] |
| c687f58c | 2026-11-19 16:03 | 2026-11-25 13:32 | 46 (2) | Fork de 4fdfa039: 2 mensagens em 25/11 13:31–13:32 [V] |
| 0eba9960 | 2026-11-25 13:28 | 2026-11-25 17:05 | 6 (6) | Varredura do `dharma-ai`: conflitos TCC × plataforma e referência técnica [V] |
| c181f4fe | 2026-11-25 17:14 | 2026-11-25 17:17 | 1 (1) | Retomada: Dataset Generator vs SLM (prompt colado, sem continuação) [V] |
| 1a0d732d | 2026-11-25 17:21 | 2026-11-25 17:38 | 3 (3) | Mesmo prompt; autor propõe usar o Generator para não terminar a B2 [V] |
| c9426fa9 | 2026-11-25 17:21 | 2026-11-27 17:39 | 29 (27) | Fork de 1a0d732d (própria desde 25/11 17:39): Generator, `extend` vs `generate`, proposta do piloto de 3 caminhos (27/11) [V] |
| 078db3eb | 2026-11-25 18:25 | 2026-11-25 18:40 | 2 (2) | Plano do Bloco 1 do `05_finetuning` [V] |
| 05099db6 | 2026-11-25 18:51 | 2026-11-26 10:26 | 34 (34) | Teste de fluxo do Dataset Generator (generate, depois `extend`) com o modelo da API [V] |
| 5fec373b | 2026-11-26 10:43 | 2026-11-27 11:57 | 5 (5) | Plano e implementação do Bloco 2 do `05_finetuning` [V] |
| 192e5799 | 2026-11-27 12:02 | 2026-11-27 17:24 | 8 (8) | Planejamento e implementação do script 06; slides de status para o orientador [V] |
| 2d543345 | 2026-11-27 17:15 | 2026-11-27 17:23 | 2 (2) | Prompt de geração sintética p×p (`generate` vs `extend`) [V] |
| c421d384 | 2026-11-27 17:40 | 2026-12-01 02:09 | 28 (28) | Piloto sintético de 3 braços: aval ao ADR-0022, execução (30/11–01/12), conferência cega, decisão de seguir mesmo com "nenhum passa" [V] |
| eb73e971 | 2026-12-01 01:43 | 2026-12-01 01:44 | 1 (1) | Melhorar prompt para a sessão do piloto [V] |
| eed45563 | 2026-12-01 02:00 | 2026-12-01 10:30 | 13 (13) | Lote final sintético p×p (P1–P7, runbook, λ), anotação da amostra, aprovação [V] |
| 607b4cdc | 2026-12-01 02:36 | 2026-12-01 02:41 | 5 (5) | Custo cobrado do lote (preço do modelo) [V] |
| 1b180e98 | 2026-12-01 10:30 | 2026-12-01 10:31 | 1 (1) | Diagnóstico e plano de treino SFT (prompt sem continuação) [V] |
| 361af296 | 2026-12-01 10:31 | 2026-12-01 18:33 | 16 (16) | Prontidão do fine-tuning: novos prazos (07/12 e 18/12), VPN, migração para o proxy Keycloak, aval às propostas (ADR de tracking etc.) [V] |
| b17f6f58 | 2026-12-01 10:31 | 2026-12-01 19:44 | 54 (39) | Fork de 361af296 (própria desde 01/12 18:37): broker key, `tcc-env`, listagem de datasets, `revision` e tokenizer, dry runs [V] |
| ccb8165f | 2026-12-01 10:31 | 2026-12-02 15:31 | 87 (33) | Fork de b17f6f58 (própria desde 01/12 19:44): treino com sintético, troca para Qwen3.5-2B, upload e registro dos datasets, fim da B2 e SFT novo, dry runs [V] |
| 7ee4c06a | 2026-12-01 11:19 | 2026-12-01 17:29 | 2 (2) | Melhorar prompts da sessão de prontidão [V] |
| 304fc2f7 | 2026-12-02 11:28 | 2026-12-02 13:56 | 5 (5) | Melhorar prompts: triagem da B2 restante e fechamento da anotação (679 pares) [V] |
| 87a0ca23 | 2026-12-02 11:31 | 2026-12-02 11:47 | 4 (4) | Triagem da B2 restante por LLM (piloto de 100, grupos, anotador) [V] |
| 6e9899e2 | 2026-12-02 15:57 | 2026-12-02 17:54 | 8 (8) | Artefato do plano de treino; início da fase de treinos; dry runs e 1º envio do smoke [V] |
| 7e909650 | 2026-12-02 15:57 | 2026-12-02 21:57 | 54 (48) | Fork de 6e9899e2 (própria desde 02/12 17:57): smoke real (falha de nó, reenvio 20:04, OK 20:11), download S3, Evaluator, zero-shot smoke [V] |
| 64b80777 | 2026-12-02 22:23 | 2026-12-04 11:02 | 36 (36) | T5–T18: treino principal (03/12 01:36–01:56), inferências, acesso AWS SSO, script 06 [V] |
| 0e5487b8 | 2026-12-03 01:33 | 2026-12-03 01:33 | 1 (1) | Como renovar a chave do broker [V] |
| b3d5dd6f | 2026-12-04 11:03 | 2026-12-04 11:24 | 2 (2) | Retomada 04/12: três pontos (hiperparâmetros, TAIL, LLM de referência) [V] |
| a1d74ab7 | 2026-12-04 11:03 | 2026-12-04 15:40 | 20 (19) | Fork de b3d5dd6f (própria desde 04/12 11:41): discussão; escolha do Luna como baseline; custo de GPU [V] |
| f4e18113 | 2026-12-04 11:03 | 2026-12-06 16:16 | 31 (11) | Fork de a1d74ab7 (própria desde 04/12 15:41): plano sem TAIL (D1/D2/D7), prompts de 3 sessões; descarte do Plano 1 (06/12) [V] |
| 1a1bad07 | 2026-12-04 11:11 | 2026-12-04 11:12 | 1 (1) | Melhorar prompt ditado (3 pontos) [V] |
| 006770e4 | 2026-12-04 11:16 | 2026-12-04 15:27 | 3 (3) | Melhorar prompt ditado: discutir antes de planejar [V] |
| 2ec51277 | 2026-12-04 15:52 | 2026-12-04 15:52 | 1 (1) | Planejamento da réplica por seed (prompt colado, sem continuação) [V] |
| f1507943 | 2026-12-04 15:53 | 2026-12-06 14:20 | 19 (19) | Baseline `gpt-6-luna`: plano, pré-registro (04/12), execução (06/12), custo de GPU [V] |
| 599a1229 | 2026-12-06 14:21 | 2026-12-06 16:09 | 15 (15) | Ablação sem TAIL: pré-registro, treino e inferências na plataforma [V] |
| 3b509cda | 2026-12-06 16:20 | 2026-12-06 23:16 | 39 (39) | Inferência local e quantização (L0, L1, M16, M8, M4), energia; registro de fechamento [V] |
| 66b9b1a3 | 2026-12-06 16:38 | 2026-12-06 16:40 | 1 (1) | Prompt do plano de testes locais [V] |
| df952625 | 2026-12-06 17:13 | 2026-12-06 17:17 | 4 (4) | Token do Hugging Face para download [V] |
| 5c6eb344 | 2026-12-06 23:21 | 2026-12-06 23:41 | 4 (4) | Análise do estado do TCC; decisões da noite de 06/12; pedido desta base cronológica [V] |
| 2305baab | 2026-12-06 23:35 | 2026-12-06 23:38 | 2 (2) | Melhorar o prompt da base cronológica [V] |

Notas [V]: nenhuma sessão entre 2026-11-04 11:22 e 2026-11-12 23:26, nem entre 2026-11-04 e 2026-11-12 em geral (lacuna de 8 dias). 646380b4 e 4fdfa039 ficaram abertas por dias, com mensagens espaçadas. A sessão 5c6eb344 é provavelmente a que originou esta tarefa [S].

#### 2. Decisões-chave

| Decisão | Data/hora BRT | Sessão | Paráfrase | Marca |
|---|---|---|---|---|
| Escolha da opção B2 | 2026-11-13 02:01 | 125051a0 | "Vamos de B2": anotar os 3.974 pares de mesmo tamanho e cosseno ≥ 0,5 | [V] |
| Aval à direção do ADR-0015 (RF2 por ADR novo, perturbação) | 2026-11-13 02:09 | 125051a0 | "Dou aval" ao rascunho de ADR e à receita de perturbação | [V] |
| Aceite formal do ADR-0015 (E6) | 2026-12-01 (sem hora) | — | Status mudou para Aceito, pendência E6 (ADR-0015, `docs/pendencias_autor.md` E6); frase de aceite não achada nas transcrições | [R] |
| Reteste sem esperar 7 dias | 2026-11-16 12:23 | 707b2814 | Esperar 7 dias custaria tempo demais; reteste feito assim mesmo | [V] |
| Adjudicação pelo autor (aprovação) | 2026-11-16 12:33 | 707b2814 | Aprova a adjudicação dos 19 `incerto`, a emenda ao ADR-0005 e o desenho da TAIL | [V] |
| Adjudicação pelo autor (execução) | 2026-11-16 13:01 / 13:06 | 707b2814 / 5296d986 | "Anotei os 19 pares" | [V] |
| Aprovação do ADR-0018 e da emenda ao protocolo §3.5 | 2026-11-16 13:21 | 5296d986 | Aprova a emenda; "não é possível saber" vira `incerto` | [V] |
| Aval ao ADR-0022 (texto) | 2026-11-27 18:14 | c421d384 | "Aprovo" ao texto do ADR-0022 e aos arquivos do piloto, antes de qualquer chamada paga | [V] |
| ADR-0022: decisões recomendadas | 2026-11-30 23:46 | c421d384 | Aprova as decisões recomendadas e manda rodar os testes | [V] |
| ADR-0022: emenda do lote final | 2026-12-01 01:45 → 01:56 | c421d384 | Seguir com a geração apesar de "nenhum braço passa"; "Eu aprovo" o plano | [V] |
| Troca para Qwen3.5-2B (ADR-0025) | 2026-12-01 20:09 | ccb8165f | Por sugestão da Dharma, trocar o Llama 3.2 3B por Qwen3.5-2B | [V] |
| Ok para redigir ADR-0025, config e 05 | 2026-12-01 20:15 | ccb8165f | "Ok" à ordem: ADR, config, ajuste do 05 | [V] |
| Revision do Qwen informada | 2026-12-02 14:27 | ccb8165f | Autor cola o hash do commit do modelo (`15852e8c…`) | [V] |
| Encerramento da B2 | 2026-12-02 13:50 | 304fc2f7 | Para em 679 pares anotados (670 match, 8 nao_match, 1 incerto) | [V] |
| Encerramento da B2 (registro) | 2026-12-02 13:57 | ccb8165f | Pede SFT novo, triagem só como ordem de leitura, registrar B2 encerrada | [V] |
| Ok para o smoke | 2026-12-02 17:47 | 6e9899e2 | "Vamos dar início à fase de treinos"; smoke enviado ~17:52 (falhou por nó de GPU) | [V] |
| Smoke reenviado | 2026-12-02 20:04 | 7e909650 | Nós de GPU de volta; smoke reenviado, DONE às 20:11 | [V] |
| Ok para o treino real (T5) | 2026-12-03 01:31 | 64b80777 | "Vamos prosseguir, mande os comandos"; treino QUEUED 01:36, DONE 01:56 | [V] |
| Escolha do `gpt-6-luna` como baseline externo | 2026-12-04 12:08 | a1d74ab7 | Usar um modelo já liberado na chave; Luna por ser o mais barato | [V] |
| Aprovação do pré-registro do Luna | 2026-12-04 16:27 | f1507943 | "Aprovo", teto de US$ 5, thinking desligado | [V] |
| Hipótese/leitura do sem TAIL (D7) | 2026-12-04 15:48 | f4e18113 | "Aceito" hipótese, métrica (ΔF1 com IC, McNemar) e leitura | [V] |
| Aprovação do pré-registro do sem TAIL | 2026-12-06 14:36 | 599a1229 | "1. Aprovo" ao pré-registro da ablação | [V] |
| Descarte do Plano 1 (réplica por seed) | 2026-12-06 16:11 | f4e18113 | Não quer incluir nem fazer nada do Plano 1; descartar | [V] |
| Plano de inferência local aprovado | 2026-12-06 16:56 | 3b509cda | "Aprovo o plano", vamos iniciar | [V] |
| Revogação da regra do `uv.lock` | 2026-12-06 17:36 | 3b509cda | Quem dita as regras é o autor; usar as bibliotecas mais adequadas | [V] |
| Propostas de instalação aprovadas | 2026-12-06 17:42 | 3b509cda | Aprova editar, instalar o grupo e atualizar a frase | [V] |
| Aprovação do pré-registro da inferência local | 2026-12-06 18:28 | 3b509cda | "1. Aprovo" à versão final do pré-registro | [V] |
| Quantização só local (M8/M4), sem a plataforma | 2026-12-06 18:48 | 3b509cda | Confirma quantizar localmente, não pela plataforma | [V] |
| "Sem custo em dólar da energia" | 2026-12-06 23:08 | 3b509cda | Não medir custo em dólar; registrar memória, tempo, CPU, GPU | [V] |
| Métricas do modelo na comparação local | 2026-12-06 23:09 | 3b509cda | Desempenho do modelo também entra na comparação | [V] |
| Versão de 07/12 = TCC final | 2026-12-06 23:28 | 5c6eb344 | A versão de 07/12 é o TCC final para revisão do orientador | [V] |
| Produto × dicionário cortado | 2026-12-06 23:28 | 5c6eb344 | Não considerar pxd em nenhum momento do TCC | [V] |
| EDA sem a parte do dicionário | 2026-12-06 23:31 | 5c6eb344 | Manter a EDA, sem a parte que envolve produto × dicionário | [V] |

##### Outras decisões achadas na varredura (úteis como datas)

| Decisão | Data/hora BRT | Sessão | Paráfrase | Marca |
|---|---|---|---|---|
| Blocagem: método e k congelados | 2026-11-03 18:25 | 9305b0f2 | TF-IDF, k=20 | [V] |
| Prevalência-alvo do teste (Q8) | 2026-11-03 23:54 | 9305b0f2 | Cenário C | [V] |
| Partição treino/validação | 2026-11-12 23:41 | 9944e597 | Confirma 80/20 | [V] |
| `incerto` como classe adiado | 2026-11-16 11:56 | d22c6925 | Decisão em duas etapas; nada de código agora | [V] |
| Deduplicação da B2 | 2026-11-20 17:36 | 4fdfa039 | Remover duplicatas anotadas e pendentes | [V] |
| Novos prazos | 2026-12-01 11:12 | 361af296 | Versão final ao orientador em 07/12, retorno em 09/12, defesa até 18/12 | [V] |
| Aval às propostas de tracking/proxy | 2026-12-01 18:12 | 361af296 | "Dou aval" ao ADR de tracking, emendas, spec, skill, CLAUDE e main.tex | [V] |
| Treino principal com sintético | 2026-12-01 19:47 | ccb8165f | "Quero só com o sintético" | [V] |
| Model Evaluator determinístico liberado | 2026-12-02 20:57 | 7e909650 | Pede editar o CLAUDE.md para liberar o Evaluator determinístico ("Eu dou o aval") | [V] |
| Só métricas do modelo final no custo | 2026-12-06 14:09 | f1507943 | Focar só no modelo final, sem o Qwen zero-shot | [V] |
| Preço de lista geral no custo | 2026-12-06 14:14 | f1507943 | Considerar o preço geral, não o preço da parceria | [V] |


---

## 3. Registro de ADRs

### 3.1 ADRs 0001–0014

| ADR | Data | Decisão | Status hoje (cabeçalho + corpo) | Emendas posteriores | O que ficou defasado | Marca |
|---|---|---|---|---|---|---|
| 0001 | ~08-13 (mtime), commit 09-17 | Cross-Encoder único; Bi-Encoder e híbrido fora | "Aceito", sem emenda no cabeçalho | Implementado como SFT com rótulo-letra A/B (ADR-0019, 11-25), que diz não reabri-lo; reafirmado no ADR-0025 | Cabeçalho não cita o ADR-0019; "classificação binária de pares" virou SFT gerativo com score P(A) | [V] |
| 0002 | commit 09-17 (com "Revisão" pós-parecer) | LLaMA 3.2 3B; Gemma 2 2B fallback; 10–30B descartados por portabilidade | **Substituído pelo ADR-0025 (2026-12-01)**, Qwen3.5-2B | ADR-0021 (11-25) fixou o checkpoint `Llama-3.2-3B-Instruct`; ADR-0025 substitui | Todo o conteúdo; justificativa da rec. 1 do parecer precisa ser refeita para o Qwen | [V] |
| 0003 | ~08-13, commit 09-17 | LoRA bf16 sem 4-bit; VRAM 48 GB (L40S) a 141 GB (H200) | "Aceito"; ainda com `[a confirmar]` sobre `load_in_4bit` | ADR-0021 (11-25): 4-bit era fixture de teste; L40S saiu, H200 desatualizada; bf16 sem `quantization_config` mantido; ADR-0025 mantém | Contexto de VRAM e a pendência do 4-bit (ADR-0021 diz que a emenda entra "quando os itens 3 e 4 forem aceitos") | [V] |
| 0004 | commit 09-17 | Treino via Generator + supervisão distante + perturbação; teste 300–500 manual, independente | "Aceito — CRÍTICO" | 0013 (10-31: proibição vale para qualquer gerador/LLM; TAIL), 0014 (10-31: tamanho por fatia), 0015 (11-13: sem supervisão distante p×p); 0022 retoma o Generator só para positivos de treino p×p | "Treino via Generator (paráfrases do dicionário)" e "supervisão distante" não valem mais; 300–500 era p×d | [V] |
| 0005 | commit 09-17 (com "Revisão" pós-parecer) | Teste-reteste intra-anotador ≥50%, ≥7 dias, Kappa ≥ 0,75; sem 2º anotador | "Aceito", emendado | 0016 (11-16, reteste com intervalo de 39 min, desvio) e 0018 (11-16, adjudicação pelo autor) | Intervalo ≥7 dias não cumprido no teste p×p | [V] |
| 0006 | commit 09-17; emenda 10-31 | Blocagem TF-IDF/BM25 sobre o dicionário; emenda: amostra cega ~50, k ∈ {1,5,10,20,50,100}, congelar antes do teste | "Aceito" (emenda no corpo) | Escopo p×p (1.2b) tratado fora deste ADR | A decisão inteira é sobre p×dicionário (cortado em 12-06); a blocagem p×p não tem ADR próprio | [V] |
| 0007 | commit 09-17 | Foco catálogo–dicionário; intra-base "por transitividade", fatia p×p ~50–100 sem retreino | Aceito, mas esvaziado por emendas | 0013 (transitividade só de categoria; adaptador p×p próprio), 0014 (foco passa a p×p; volta "duas avaliações completas") | Praticamente tudo; com o corte do p×d (12-06) fica obsoleto | [V] |
| 0008 | ~08-13, commit 09-17 | McNemar + tamanho de efeito + IC; hipótese sem significância garantida; zero-shot = LLaMA 3.2 3B | "Aceito" | Nenhuma explícita; ADR-0025 troca o modelo do zero-shot | "LLaMA 3.2 3B zero-shot" → Qwen3.5-2B zero-shot; "N=300–500" | [V] |
| 0009 | ~08-13, commit 09-17 | Contingência: Colab Pro/nuvem; Gemma 2 2B | "Aceito" | ADR-0021 item 4 (proposto): treino fora da plataforma deixa de ser mitigação; ADR-0025: Qwen3.5-4B como contingência, Gemma como plano B de VRAM | Mitigação (1) e o gatilho; cabeçalho sem emendas | [V] |
| 0010 | 09-28 (git 069df7f) | `codg_item`/`desc_ref`/`match_score` nunca como rótulo; só `match_score` na EDA; assert de descarte no 01 | "Aceito — CRÍTICO", emendado pelo 0011 | 0011 (10-06), 0012 (10-06/10-31) | Mecanismo de descarte na ingestão para todos (substituído por ausência em `dados/processados/`) | [V] |
| 0011 | 10-06 (git 99e391f) | Papéis das colunas; matcher ALTA como baseline "ALTA atual" (só p×d), lido após congelar o teste | "Aceito", emendado pelo 0012 | — | Baseline "ALTA atual" **nunca implementado** (`scripts/04_baselines.py`:28–30 o lista como pendente) e só se aplicava ao p×d (cortado) | [V] |
| 0012 | 10-06 (datado no 0011; mtime 12:04), commit 10-31 | Limpeza no script 01; EDA sobre a base limpa (29.130) | "Aceito" | — | Em vigor | [V] |
| 0013 | 10-31 (commit 2be7ee6) | Cenário D; duas regras de match; transitividade só de categoria; 2 adaptadores; TAIL só treino p×p + teste externo exploratório; nenhum gerador/LLM rotula teste/validação | "Aceito, com duas condições abertas" (aval formal do orientador; autorização escrita da TAIL) | 0014 (10-31, parcial); emenda 11-16 (TAIL verbal, condição 2 cai); emenda 11-25 (teste de fluxo do Generator); 2ª emenda 11-25 retirada em 11-30 → ADR-0022; nota 12-04 (LLM como baseline de inferência) | Item 4 cita LLaMA 3.2 3B; 2 adaptadores (p×d cortado); condição (1) continua aberta | [V] |
| 0014 | 10-31 19:14 | p×p fatia/teste principal; p×d secundária completa | "Aceito" | Rascunho ADR-0023 (12-01, "Proposto", não aplicado): dispensa do adaptador p×d | Cabeçalho diz que os demais documentos "ainda descrevem o desenho anterior", mas as Consequências dizem que foram atualizados no mesmo dia; decisões abertas (tamanhos, recall 1.2b) resolvidas depois | [V] |

---

### 3.2 ADRs 0015–0021
| ADR | Data | Decisão | Status real hoje | Emendas / defasagens | Marca |
|---|---|---|---|---|---|
| 0015 | rascunho 2026-11-13 | Rótulos de treino p×p sem supervisão distante; 4 fontes; nenhum LLM rotula treino enquanto D-5 suspenso | **Aceito em 2026-12-01** (Proposto durante toda a fase) | emenda 11-20 (dedup B2); 12-01 (sintéticos, ADR-0022); 12-02 (triagem LLM da B2; origem não usada). "~430 positivos" superado | [V] |
| 0016 | 2026-11-16 | Reteste de 39 min aceito só como consistência de curto prazo | **Proposto** até hoje | texto diz que o cabeçalho do ADR-0005 "ainda não aponta" — já aponta (defasado); trava em `--reteste` proposta e não implementada; complemento de 150 pares (válido a partir de 11-23) nunca anotado [S: não achei arquivo] | [V] |
| 0017 | — | reservado ao CPT | **não existe** | — | [V] (ausente em `docs/adr/`) |
| 0018 | 2026-11-16 | Fonte `autor:` / `autor_adjudicacao`; reportar com e sem | **Aceito** | texto diz que ADR-0005 e `main.tex` §4.1 "ainda não foram atualizados" — ambos foram (4501620 e cabeçalho do 0005) | [V] |
| 0019 | 2026-11-25 | Cross-Encoder como SFT `HFLanguage`, letra A/B, score P(A) | **Aceito** | nota 12-01: logprob vira trabalho futuro, fica amostragem K=64; contexto ainda fala de LLaMA | [V] |
| 0020 | 2026-11-25 | ClearML + registro de execução versionado; MLflow sai | Aceito; **itens 1 e 3 substituídos pelo ADR-0024 (12-01)**, item 2 vigente | — | [V] |
| 0021 | 2026-11-25 | Execução na plataforma; dados no storage com teste/TAIL sem rótulo; publicação de payloads | **Aceito em parte** | emenda 12-01 (proxy Keycloak, tier `h100-x1`); item 1 (LLaMA Instruct) substituído pelo ADR-0025 (Qwen3.5-2B) | [V] |

### 3.3 ADRs 0022–0025 e números livres

| ADR | Data | Decisão | Status real hoje | Emendas / defasagens | Marca |
|---|---|---|---|---|---|
| 0022 | aprovado 2026-11-27 18:14; texto confirmado 2026-11-30 23:46 (transcrição c421d384; ADR) | Positivos sintéticos de **treino** p×p pelo Dataset Generator; só treino; teto 3.000; piloto pré-registrado de 3 braços | **Aceito** | Emenda 12-01 (lote final sem braço vencedor, depois de o piloto dar `nenhum_passa`; filtros posteriores declarados); emenda 12-01 noite (o modelo principal treina **com** os 1.139 sintéticos; `sem_sintetico` vira ablação opcional, nunca rodada); emenda 12-02 (triagem por LLM da B2 restante, só para ordenar a leitura de pares de treino; nenhum rótulo de LLM entra). "Contexto" descreve o treino de 22/11 (39.034 linhas), não o usado (41.071). O gerador foi o deployment "Luna" (cabeçalho do YAML), possivelmente o mesmo modelo do baseline externo: não registrado em ADR | [V] |
| 0023 | rascunho 2026-12-01 11:50 (mtime) | Dispensa do adaptador produto × dicionário | **Não escrito** (só `docs/rascunho_adr_0023_corte_adaptador_pxd.md`, "Proposto"). O corte foi **decidido pelo autor em 2026-12-06 23:28** (transcrição 5c6eb344), de forma mais ampla que o rascunho: o p×d sai de todo o TCC, inclusive como análise de blocagem e trabalho futuro. **Pendente de escrita** | Ver Apêndice 10 | [V] |
| 0024 | 2026-12-01 18:12 (mtime) | Tracking sem ClearML no payload; curvas do `trainer_state.json`; estado, tier e versão lidos do status da task | **Aceito**; substitui o item 1 do ADR-0020 | Skill `reprodutibilidade-ml` e spec 004 RF10 ainda dizem ClearML | [V] |
| 0025 | decisão 2026-12-01 20:09 (transcrição ccb8165f); arquivo 20:18 (mtime) | Modelo-base `Qwen/Qwen3.5-2B` (revision `15852e8c…`) no lugar do Llama 3.2 3B, por conselho do operador da plataforma, sem comparação publicada; zero-shot = mesmo modelo; método interno segue `llama_zero_shot` | **Aceito**; substitui o ADR-0002 e o item 1 do ADR-0021 | Diz que os ids A/B 32/33 "do Llama deixam de valer", mas os do Qwen são os mesmos 32/33 (lidos do `tokenizer.json`): texto induz a erro. ADR-0008, ADR-0013 item 4, ADR-0019 (contexto), skills `avaliacao-baselines` e `maquinaria-dharma-ai` ainda dizem LLaMA | [V] |
| 0017 | — | Reservado ao CPT (ablação opcional) | **Não existe** | CPT nunca foi feito | [V] |

**Resumo de status (2026-12-07).** Aceitos e vigentes: 0001, 0003, 0004 (emendado), 0005 (emendado), 0006 (só p×d, ver Ap. 10), 0008, 0009, 0010–0013, 0015, 0018–0022, 0024, 0025. Substituído: 0002 (pelo 0025); 0020 em parte (pelo 0024). Esvaziados pelo corte do p×d: 0007 e a parte "fatia secundária" de 0013/0014. **Proposto há três semanas:** 0016 (reteste com intervalo curto). **Pendente de escrita:** 0023 (corte do p×d). Inexistente: 0017 [V].


---

## 4. Fundamentos técnicos e teóricos (só produto × produto)

Formato: conceito → formulação adotada (fonte); origem; código; texto; referência e estado. Marca por linha.

##### B.1 Problema, regra de match e dados

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Entity matching (EM) | "decidir se duas descrições referem-se à mesma entidade do mundo real" (`main.tex:215`); no TCC, pares produto × produto entre lojas distintas | ADR-0001, ADR-0014 | — | 170, 194, 215 | mudgal2018 (a) próximo, mas a definição em si fica sem `\cite` (d) | [V] |
| SKU (definição adotada) | "mesmo SKU: mesma composição, mesma marca, mesma variante e mesmo tamanho/quantidade" (`docs/protocolo_anotacao.md:37`); prompt: "mesma marca, mesma variante e mesmo tamanho" (`configs/template_prompt_pxp.yaml:20`) | ADR-0013 item 2, ADR-0014 | `configs/template_prompt_pxp.yaml:16-23`; `05_finetuning.formatar_par` (l.353) | 194, 293 | Nenhuma (d): definição operacional do projeto | [V] |
| Regra de match p×p (protocolo §3) | Match: abreviação/truncamento, inversão de ordem, ruído tipográfico, unidade equivalente exata (0,9L = 900ML) (`protocolo:41-50`). Não-match: variante de composição diferente; marca diferente (inclui própria × nacional); tamanho diferente (1 kg ≠ 5 kg); kit/promoção × avulsa; mesma marca, categoria diferente (`protocolo:65-73`) | ADR-0013 | não codificada como regra (decisão do anotador); estrato `digito_divergente` em `03.atribuir_estratos` (l.1515) | 293 | (d) | [V] |
| `incerto` e adjudicação | Rótulo transitório quando a informação não permite decidir; não integra o teste se não resolvido (`protocolo:85`); adjudicação por `dicionario:`, `alta:` ou `autor:` (desvio), fonte em `fonte_rotulo`; ausência de informação não vira `nao_match` (`protocolo:87`; `ADR-0018:16-21`) | ADR-0005, ADR-0018 | `harness_avaliacao.sem_adjudicacao` (l.612), `ADJUDICACAO` (l.543) | 291, 424, 551 | (d) | [V] |
| Números do teste | 300 anotados → 19 `incerto` → 9 adjudicados pelo autor (2 `match`, 7 `nao_match`) → 290 pares (142 `match`, 148 `nao_match`); 10 `incerto` fora | ADR-0018:9-13 | `03` (planilhas de adjudicação) | 551 | — | [R] |
| Heterogeneidade/ruído de PDV (taxonomia da EDA) | Abreviação/truncamento, inversão de tokens, unidades alternativas, granularidade, marcas regionais, ruído tipográfico (`main.tex:176-183`); medidas: 90,3% quantidade colada à unidade, 74,2% sem acento, 24,0% caixa alta, 3,4% abreviação marcada (piso), 376 grupos com ordem invertida, 10.031 tipos de token, 37% hapax, 60% em uma só rede, Jaccard entre redes 0,08–0,37 (`main.tex:369,375`) | ADR-0012 | `02_analise_exploratoria.py`: `tem_unidade_colada` (l.108), `esta_em_caixa_alta` (l.113), `tem_abreviatura` (l.147), `medir_vocabulario` (l.362), `calcular_jaccard_entre_lojas` (l.419), `contar_formas_de_unidade` (l.541), `detectar_inversoes_de_ordem` (l.575) | 174-189, 359-381 | (d); hipótese do parecer p2:26-30 tratada como hipótese (l.189) | [V] código e texto; números [R] (não reconferidos nos resultados) |
| Dados TAIL (treino e benchmark externo) | Treino: positivos de variantes do mesmo título e negativos minerados, partição por grupo de título original antes de gerar (`ADR-0013:24`); benchmark: 1.200 pares de marketplace, 30 positivos, exploratório, sem blocagem, limiar da validação do TCC (`ADR-0013:25`); nunca rótulo de treino (item 7) | ADR-0013 | `04_baselines.py` cluster por componente de títulos (l.850-866); `06.calcular_tail` (l.997) | 278, 346, 431, 474-481, 503-508 | artigo TAIL (c) `[a confirmar]` | [V] |

##### B.2 Blocagem e ranqueamento

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Blocagem lexical TF-IDF/BM25 | Filtro lexical clássico, não Bi-Encoder; top-k candidatos por similaridade; mesma blocagem para todos os métodos (`ADR-0006:9-13`). p×p: TF-IDF entre lojas, **k = 20**, congelado em 2026-11-03 (`configs/blocagem_pxp.yaml:3-6,16-17`) | ADR-0006, ADR-0014 | `03_construcao_dataset.py` (`TfidfVectorizer`, `BM25Okapi`, l.81-85, 224, 235); pool com n-gramas [3,5] só para formar o pool (`blocagem_pxp.yaml:14`; `03`:478) | 322-333 | thirumuruganathan2021 (a) para "etapa independente"; TF-IDF e BM25 em si (d) | [V] |
| Recall da blocagem isolada (p×p) | Recall por *pooling*: 75 âncoras sorteadas (seed 42), 33 com positivo, 81 pares positivos no pool de profundidade 100; TF-IDF k=20: 76/81 = 0,938; BM25 k=20: 77/81 = 0,951; acerto por âncora 32/33 nos dois; 37 pares `incerto` no pool | spec 001 RF1 1b; `blocagem_pxp.yaml:3-8` | `resultados/metricas/recall_blocagem_pxp.csv` (lido); `03.montar_pool` (l.829), `resumir_ancoras_pool` (l.979) | 333 diz "etapa em execução"; `tab_recall_blocagem_pxp.tex` existe e **não** é `\input` no main.tex | (d) | [V] |
| Recall@K e MRR | Recall@K = match verdadeiro entre os k candidatos após reranqueamento; MRR sobre a posição na lista reordenada (`ADR-0006:14`; skill avaliacao-baselines:13-14); posto pessimista em empate, positivo fora da blocagem conta 1/∞ = 0 | ADR-0006 | `harness_avaliacao.avaliar_ranking` (l.302-363) | 245, 331, 342 (prometidos); 426 ("não são reportados") | (d) | [V] |
| Recall@K/MRR não reportados | "Não se aplicam ao teste p×p (um produto por par)" (`configs/avaliacao.yaml:29`; o resto da frase remete à fatia cortada, Ap. 10) | decisão P3 (2026-11-16) | — | 426 | — | [V] |

##### B.3 Modelo, formulação e treino

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Cross-Encoder | O par é codificado conjuntamente e o modelo decide sobre o par (`ADR-0019:3`); custo O(n²) mitigado por blocagem (`ADR-0001:13`); única arquitetura do TCC | ADR-0001 | — | 300, 329 | (d); peeters2022/reimers2019 só para o Bi-Encoder (trabalho futuro) | [V] |
| Implementação como SFT com rótulo-letra | SFT `HFLanguage` (LoRA bf16); par na mensagem `user`, sem `system`; resposta = uma letra, `A` (mesmo produto) ou `B` (diferentes); perda só na resposta (`assistant_only_loss_configuration`, estratégia `prompt_completion`) (`ADR-0019:13-14`); template único versionado (`configs/template_prompt_pxp.yaml`) | ADR-0019 | `05_finetuning.formatar_par` (l.353) | 302 | (d); TRL (c) para "perda só na completion" (`03_treino.md:148`) | [V] |
| Score P(A) no primeiro token | Ideal: `score = exp(lp_A)/(exp(lp_A)+exp(lp_B))` (`ADR-0019:15`). **Plataforma (usado no TCC):** logprob indisponível (`ADR-0019:38-39`), amostragem K = 64 com `allowed_token_ids` [32, 33], temperatura 1, semente 20261125 (amostra i usa seed+i), score = fração de `A`; `tem_predicao` se válidas ≥ ⌈0,9·64⌉; >5% inválidas aborta (`configs/finetuning_pxp.yaml:113-125`). Limiar escolhido 0,891 = 57/64 (`main.tex:441`). **Local (L1):** P(A) exato = softmax só entre os logits dos tokens 32 e 33; massa A+B gravada (`preregistro_inferencia_local:14`) | ADR-0019, ADR-0025 item 3 | `05_finetuning.pontuar_amostragem` (l.1473-1536); `inferencia_local_pxp.score_ab` (l.118), `massa_ab` (l.127) | 302 (descreve o ideal), 557 (fração de 64, 31 valores distintos, até 130 empates) | (d) | [V] |
| SLM e critérios de seleção | Faixa 2–4 B parâmetros por portabilidade operacional do ALTA, não por capacidade (`ADR-0002:8,21`); critérios: tamanho, português, custo de fine-tuning, licença, documentação | ADR-0002 (substituído), ADR-0025 | — | 304, tab_criterios | (d); parecer pede literatura (c) | [V] |
| Qwen3.5-2B (revision) | `Qwen/Qwen3.5-2B` pós-treinado, revision `15852e8c16360a2fea060d615a32b45270f8a8fc` (commit de 2 de março, conferido pelo autor em 2026-12-02), `torch_dtype: bfloat16` (`finetuning_pxp.yaml:13-19`); escolha por conselho do operador, sem comparação publicada; português não nomeado (`ADR-0025:7,11,26`) | ADR-0025 | `configs/finetuning_pxp.yaml:11-19` | 304 | cartão do modelo (c) | [V] |
| Fine-tuning supervisionado (SFT) com LoRA | r = 16, lora_alpha = 32, lora_dropout = 0,05, bias none; target_modules: q_proj, k_proj, v_proj, o_proj, in_proj_qkv, in_proj_z, out_proj, gate_proj, up_proj, down_proj (torre de visão intocada); lr 2e-4, 2 épocas, batch 32 (eval 64), grad. accum. 1, weight decay 0, warmup 50 passos, scheduler linear, max_length 256, eval/save a cada 200 passos, logging 20, seleção por menor `eval_loss`, `load_best_model_at_end`, seed e data_seed 42, tier `h100-x1` (`finetuning_pxp.yaml:66-110`) | ADR-0003, ADR-0019 item 6, ADR-0025 item 2 | `05_finetuning.py` (payload a partir do YAML) | 316, 431-433; `tab_execucao_treino_pxp.tex` | LoRA "Hu et al., ICLR 2022" (c) `[VERIFICAR]` | [V] |
| Execução real do treino | 1 execução, seed 42, 2.568 passos/2 épocas, menor eval_loss 0,0037 no passo 1.400 (checkpoint usado), pico 39,5 GB, 16 min (20 com fila); versão registrada v0.5.9+unknown (web mostrou v0.5.10) | ADR-0020/0024 | — | 431-433; tab_execucao | — | [R] (texto e tabela, não reconferido no `trainer_state.json`) |
| bf16 | "formato de ponto flutuante de 16 bits com a mesma faixa dinâmica do float32" (`main.tex:316`); treino em bf16 sem `quantization_config` (não QLoRA) | ADR-0003, ADR-0021 item 2 | `finetuning_pxp.yaml:19,94` | 316, 318, 354 | (d) | [V] |
| Quantização (só inferência local) | Afim, só dos pesos (weight-only), `mlx_lm.convert`, grupos de 64, sem calibração, `dtype` bf16; pesos em inteiros de 8 (M8) ou 4 (M4) bits empacotados em `uint32`, escala e viés por grupo em bf16; o cálculo segue em bf16 (reduz memória, não tempo) (`registro_sessao_inferencia_local:78,84`). Critério H2: aceitável se ≤ 3 decisões trocadas vs L1 **e** limite inferior do IC do ΔF1 ≥ −0,05 → M8 aceitável (2 trocas; ΔF1 −0,0064 [−0,0210; 0,0000]); M4 reprovado (5 trocas; −0,0217 [−0,0502; −0,0047]) | pré-registro v1 (2026-12-06); quantização na plataforma (P1) fora | `inferencia_local_pxp.converter_para_mlx` (l.810-826) | **ausente** do main.tex | MLX (c) | [V] |
| Baselines lexicais | TF-IDF: cosseno com vocabulário/IDF do corpus, tokens da blocagem; BM25 Okapi simetrizado (média das duas direções), k1 = 1,5, b = 0,75; Levenshtein normalizado (1 − distância/maior tamanho) sobre texto normalizado; Jaccard dos conjuntos de tokens normalizados (`04_baselines.py:116-175`; `avaliacao.yaml:31-32`) | spec 002 RF1, ADR-0006 | `04.pontuar_jaccard` (l.116), `pontuar_levenshtein` (l.128), `pontuar_tfidf` (l.140), `pontuar_bm25` (l.167) | 340, 424 | (d) | [V] |
| Embeddings genéricos | Previstos (spec 002 RF1), não implementados (`avaliacao.yaml:8-9`: métodos = 4 lexicais) | spec 002 | — | 241, 340 (prometidos); 426 ("não constam") | (d) | [V] |
| Zero-shot do mesmo modelo-base | Mesmo checkpoint, mesmo template e mesma leitura de score, sem adaptador; nome interno `llama_zero_shot` mantido por causa do harness congelado (`ADR-0019:20`; `ADR-0025:21`) | ADR-0008, ADR-0019 item 5, ADR-0025 item 6 | `05_finetuning.py` (predizer sem adaptador) | 302, 340, 424, 451 | (d) | [V] |
| Referência externa GPT-6 Luna | Só inferência, recebe só `descricao_a`/`descricao_b`; 3 execuções por par, decisão por maioria, score com 4 valores, limiar 0,5 a priori, raciocínio desligado (`reasoning_effort: none`), temperatura não enviada (`baseline_llm_luna.yaml:14-36`; `main.tex:516`) | ADR-0013 nota 2026-12-04; spec 002 RF6 | `scripts/baseline_llm_luna.py` (`pontuar` l.622, `score_logprob` l.413) | 340, 451, 467, 516, 556 | (c) sem documentação citada | [V] |

##### B.4 Construção do treino

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Supervisão distante (prevista, abandonada) | Prevista: "pares com correspondência de marca + unidade normalizada recebem rótulo provisório automático"; medida em 2026-11-13: precisão 3,1% (recall 44%) para marca+tamanho; 15,7% para tamanho+cosseno ≥ 0,7 → abandonada (`ADR-0015:10-21`) | ADR-0004 (emendado), ADR-0015 | — | 102, 109, 240, 278, 291, 369, 431 ainda a citam | (d) | [V] |
| Negativos por tamanho (`neg_tamanho`) | Pares com tamanho reconhecível e diferente nos dois lados, entre lojas e da mesma loja, amostrados por faixa de cosseno ([0,0.3), [0.3,0.5), [0.5,0.7), [0.7,1]) com teto por produto (`ADR-0015:23`; `design-treino-pxp.md:45,82`): 8.200 negativos | ADR-0015 item 2 | `03.selecionar_negativos_tamanho` (l.3166), `gerar_negativos_tamanho` (l.3224) | 481 (90,2% dos negativos restantes sem TAIL) | (d); conceito de negativo difícil (d) | [V] |
| Aumentação por perturbação (`pos_*`) | Positivo = produto × sua versão perturbada: unidade (900ML ↔ 0,9L), inversão parcial de ordem, abreviação por tabela fechada, ruído tipográfico; sempre preservando marca e tamanho; só no treino, após a partição (`ADR-0015:24`; spec 001 RF7) | ADR-0015, spec 001 RF7 | `03.perturbar_unidade` (l.2981), `perturbar_ordem` (l.3043), `perturbar_abreviacao` (l.3071), `perturbar_ruido_tipografico` (l.3096), `_preserva_tamanhos` (l.3036) | 278 | (d); li2020 cita aumentação (a) | [V] |
| Anotação B2 do autor | Pares do treino com mesmo tamanho e cosseno TF-IDF ≥ 0,5 (3.974), rotulados pelo autor; dedup por par de textos (`ADR-0015:25,48-54`) | ADR-0015 | `blocagem_pxp.yaml:47` | 431 ("1.974 foram rotulados pelo autor") | (d) | [V] ADR; número 1.974 [R] |
| Positivos sintéticos (ADR-0022) | Dataset Generator gera **só positivos** de treino p×p, sementes = positivos `autor_b2` do treino, hold-out de 15%, filtros determinísticos, conferência cega, teto 3.000, `origem = sintetico_gerador`; nunca validação/teste/amostra cega/TAIL (`ADR-0022:14-40`); deployment Luna (`lote_final_sintetico_pxp.yaml:1`); 1.139 no treino principal (`finetuning_pxp.yaml:136-139`) | ADR-0022, ADR-0015 emenda | `05` (`fonte_sintetica`, fração de match ≤ 0,55, l.2220) | 431, 555 | (d) | [V] |
| Composição do treino | 41.071 pares (20.097 match, 20.974 não-match); 23.758 (57,8%) da TAIL; validação de treino 5.906 pares (25 positivos) | — | — | 431 | — | [R] |

##### B.5 Partição e amostragem do padrão-ouro

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Partição anti-vazamento por componente | Unidade = componente conexo (union-find) do grafo de produtos com cosseno TF-IDF ≥ τ = 0,7 (inclusive mesma loja) mais as arestas dos pares do teste; componente que toca o teste → teste; que toca o pool → validação; resto → treino; antes de qualquer geração (`spec 001 requirements:27-28`; `blocagem_pxp.yaml:37-42`) | spec 001 RF1 1b; ADR-0004 | `03.componentes_conexos` (l.2447), `particionar_componentes` (l.2512), `verificar_particao_por_componente` (l.2498); `05.verificar_vazamento` (l.1797) | 280, 295 ("[a definir: unidade de partição]") | (d) | [V] |
| Vazamento residual | Fração dos positivos do pool cujos dois lados caem em componentes diferentes (spec 001 CA-1b-06); medido 28,4% em τ = 0,7; partição: teste 21,8%, validação 34,4%, treino 43,8% da base (`blocagem_pxp.yaml:41-42`) | spec 001 | `03.vazamento_residual` (l.2545) | ausente | (d) | [V] |
| Padrão-ouro e amostragem estratificada por score | Teste de 300 pares sorteados da população top-20 congelada, estratos exclusivos: texto idêntico 12; dígito divergente 60 (score ≥ 0,5, tokens numéricos diferentes após normalizar unidade); [0.90,1.00] 100; [0.70,0.90) 100; [0.50,0.70) 20; [0.00,0.50) 8; alocação calibrada no pool, nunca no teste (`blocagem_pxp.yaml:22-35`; spec 001:24-26) | spec 001 RF1 1b, D-13 | `03.atribuir_estratos` (l.1515) | 280-284 (`tab_composicao_teste_pxp`) | (d) | [V] |
| Pós-estratificação (pesos por estrato) | N_h = n_sorteados_h / prob_inclusao_h (conferido contra `teste_pxp_resumo.csv`); peso do par = N_h / n_h, com n_h contado na amostra recebida (absorve exclusões) (`avaliacao.yaml:14-16`) | decisão P1 (2026-11-16) | `harness_avaliacao.populacao_do_teste` (l.553), `pesos_pos_estratificados` (l.594), `metricas_ponderadas` (l.670) | 424, 550 | (d) | [V] |
| Teste-reteste intra-anotador | ≥ 50% do teste reanotado às cegas após ≥ 7 dias (`ADR-0005:9`; `protocolo:91-96`); feito com 150 pares (seed 43, estratificado pelo estrato original, `incerto` incluído), intervalo de 39 min (0,65 h), `intervalo_minimo_cumprido = False` | ADR-0005, ADR-0016 (Proposto) | `03.calcular_kappa_reteste` (l.1956) | 286-289 | (d); ADR-0016:6 "nenhuma fonte primária" | [V] |
| Kappa de Cohen (3 classes e binário) | κ = (p_o − p_e)/(1 − p_e), p_e = Σ_c p1(c)·p2(c) (implementação própria, sem sklearn); 3 classes (`match`, `nao_match`, `incerto`): 0,8125, concordância 89,3%, n = 150; binário (sem `incerto` em nenhuma passada): 0,8955, 94,8%, n = 134 | ADR-0005, ADR-0016 | `03._kappa_cohen` (l.1942-1953); `resultados/metricas/kappa_reteste_pxp.csv` | 286-289 | (d); faixa 0,75 sem fonte | [V] |

##### B.6 Métricas e inferência estatística

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Precisão, revocação, F1 | P = TP/(TP+FP); R = TP/(TP+FN); F1 = 2TP/(2TP+FP+FN); NaN (nunca 0 silencioso) se o denominador for 0 | spec 002 RNF | `harness_avaliacao.precisao` (l.106), `recall` (l.111), `f1` (l.116) | 245, 342, 451 | (d) | [V] |
| F1 ponderado | Mesmas fórmulas com contagens ponderadas pelos pesos N_h/n_h | P1 | `metricas_ponderadas` (l.670), `contar_confusao` com pesos (l.72) | 441, 451 | (d) | [V] |
| PR-AUC | Average precision ponderada: Σ (R_n − R_{n−1})·P_n sobre limiares distintos; empates de score formam um limiar | P2 | `pr_auc_ponderada` (l.785), `ic_pr_auc_ponderada` (l.892) | 441, 508 | (d) | [V] |
| Limiar escolhido na validação (P2) | Só na validação, restrita aos pares dentro do top-20 TF-IDF congelado, reponderada por N_h; maximiza F1 ponderado; empate → maior limiar; mesma regra para todos os métodos; sensibilidade: limiar sem pesos (`avaliacao.yaml:21-27`) | P2 | `escolher_limiar` (l.805), `pesos_da_validacao` (l.833), `ic_limiar` (l.875) | 441, 549 | (d) | [V] |
| IC bootstrap estratificado | Percentil, nível 0,95, n_boot = 10.000, seed 42 (`avaliacao.yaml:5-7`); reamostragem estratificada com n_h fixo, ou por cluster inteiro (TAIL), ou simples; réplicas NaN descartadas | ADR-0008; P1 | `reamostrar_indices` (l.220), `ic_bootstrap` (l.242), `ic_ponderado` (l.687) | 424, 451 | (d) | [V] |
| McNemar exato | Binomial bilateral sobre os discordantes: p = binomtest(min(b,c), b+c, 0,5); sem pesos; 290 pares; também por estrato (contagens) | ADR-0008 | `mcnemar_exato` (l.171), `_pvalor_exato` (l.164), `mcnemar_por_estrato` (l.183) | 412, 463-467, 479 | (d) | [V] |
| ΔF1 com IC | Métrica ponderada de A menos a de B, IC bootstrap estratificado **pareado** (mesmos índices nos dois) | ADR-0008 | `diferenca_ponderada_ic` (l.711) | 463-467, 479 | (d) | [V] |
| Sensibilidade pré-registrada | Com e sem `autor_adjudicacao`; sem o estrato [0.00, 0.50) (`avaliacao.yaml:18-19`) | ADR-0018; P1 | `sem_adjudicacao` (l.612), `restringir_estratos` (l.618); `06.tab_sensibilidade` (l.1351) | 449-451 | (d) | [V] |
| Bonferroni | Mencionada como checagem ("limite de 0,01" para 5 comparações); p-valores sem correção | — | não implementada | 463, 465 | (d) | [V] |

##### B.7 Análises complementares, reprodutibilidade e custo

| Conceito | Formulação adotada (fonte) | Origem | Código | main.tex | Referência (estado) | Marca |
|---|---|---|---|---|---|---|
| Ablação | Previstos: aumentação e negativos difíceis (spec 004 RF3); executada só "sem TAIL" (uma execução, seed 42; overlay `configs/finetuning_pxp_ablacao_sem_tail.yaml`); critério pré-registrado: decide o IC do ΔF1, McNemar confirma; desfecho empate (+0,050 [−0,070; 0,204]; 8 × 10, p = 0,815) | spec 004 RF3; `docs/preregistro_ablacao_sem_tail_2026-12-06.md` | `06.calcular_ablacao` (l.1112), `tab_ablacao` (l.1786) | 474-483, 554 | (d) | [V] spec; números [R] |
| Pipeline progressivo | Pós-hoc, grade fixa de limiares sobre o score TF-IDF (0,50; 0,70; 0,90): acima do limiar o lexical decide sem SLM; mede fração de chamadas evitadas, precisão do filtro e F1 combinado vs SLM sozinho; reaproveita predições (spec 004 RF4) | spec 004 RF4 | `06.calcular_pipeline` (l.884), `tab_pipeline` (l.1586), `figura_pipeline` (l.1877) | 348-350, 485-493 | (d) | [V] |
| Análise de erro heurística | Categoria automática: `unidade` se divergência numérica (módulo 03), `abreviacao` se `tem_abreviatura` em algum lado (módulo 02), senão `outro` (marca, categoria, variante); "não um julgamento" | spec 004 RF5 | `06.classificar_erro` (l.947-955), `calcular_erros` (l.958) | 495-501 | (d) | [V] |
| Reprodutibilidade | Seeds fixas (partição 42, reteste 43, treino 42, amostragem 20261125, bootstrap 42); configs YAML versionadas; registro de congelamento com SHA-256 (`hash_dataframe`, `hash_insumo`, `registrar_congelamento`, `verificar_congelamento`); registro de execução por run (payload censurado, revision, sha256 das partições, tier) (ADR-0020 item 2, ADR-0024); pré-registros datados (Luna, sem TAIL, inferência local); reprodutível no nível do protocolo, não bit a bit | skill reprodutibilidade-ml; ADR-0020/0024 | `harness_avaliacao.py:917-1018` | 352-354, 560 | (d) | [V] |
| Custo da plataforma | Minutos da interface × preço de lista por GPU-hora (US$ 4,79–11,06); Luna por tokens a preço assumido | — | `06` (tabela de custo escrita à mão no `main.tex:520-539`, não gerada por script) | 513-543 | (c) sem fonte primária | [V] |
| Custo e energia da inferência local | Memória de pico (L1: `torch.mps.driver_allocated_memory`; MLX: `mx.get_peak_memory`, métricas diferentes); s/par: L1 0,229; M16 0,190; M8 0,189; M4 0,190; pico de memória L1 5,04 GB, M16 3,98, M8 2,30, M4 1,36; energia por `powermetrics -f plist` (cpu_power, gpu_power, intervalo 1 s), estimativa; decisão do autor: sem custo em dólar da energia | pré-registro v1; decisão do autor 2026-12-06 | `inferencia_local_pxp.py:692,807`, `energia_por_par_wh` (l.244); `scripts/medir_energia.sh:22,47` | **ausente** | (d) | [V] código; números [R] (`registro_sessao_inferencia_local:66-80`) |

---


---

## 5. Referências

Estados: **(a)** no `referencias.bib` e citada no `main.tex`; **(b)** no .bib sem citação; **(c)** mencionada em ADR, spec, skill, proposta, parecer ou docs, fora do .bib, **sem verificação em fonte primária**; **(d)** conceito usado sem referência. Nenhum campo bibliográfico foi preenchido de memória; itens (c) e (d) só listados.

#### Linha do tempo das referências e dos fundamentos

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| Proposta inicial | mtime 2026-06-16 (rodapé do arquivo diz "Junho de 2025") | `proposta_tcc.docx` sem seção de referências; candidatos Phi-3 Mini, Gemma 2 2B, LLaMA 3.2 3B; menciona WDC Product Corpus, Amazon-Google, DBLP-ACM sem citação; "métodos tradicionais foram analisados" | `proposta_tcc.docx` (pandoc, l.57, l.41, l.75, l.91) | autor | 0 referências | [V] |
| .bib criado | 2026-08-13 09:14 (git 115b947) | `referencias.bib` com as 15 entradas; cabeçalho diz "todas verificadas em fonte primária" | `referencias.bib:5-7`; mtime 2026-08-13 11:35; sem diff não commitado | autor | 15 entradas; só 2 com DOI (brunner2020, steiner2025, nota "Acesso em: 13 ago. 2026") | [V] |
| Parecer TCC I | 2026-08-15 (parecer) | Avaliador pede justificar o modelo-base "preferencialmente com apoio na literatura" e explicar LoRA, bf16, supervisão distante, negativos difíceis, blocagem, objetivo duplo; pede sustentar empiricamente a insuficiência dos clássicos | `docs/parecer/2026-08-15-parecer-avaliador.pdf` p1:45–p2:8, p2:20–30 | avaliador (Jorge H. N. Viana) | nota 10,0 | [V] |
| Skill de citações | 2026-09-17 15:02 (git f3982e4) | Skill `verificacao-citacoes` com "lista auditada" de 15 referências; texto do main.tex reescrito 15:03 (git 9bb66d5) | `.claude/skills/verificacao-citacoes/SKILL.md:18` | autor | 15/15 do .bib estão na lista | [V] |
| TAIL entra | 2026-10-31 (doc relatorio_impacto_tail; ADR-0013) | Relatório lista 8 referências candidatas da bibliografia da TAIL, "não verificadas"; artigo da TAIL "não verificável" (BibTeX com placeholders) | `docs/relatorio_impacto_tail.md:223-234` | autor (nenhuma adicionada) | 0 adicionadas | [V] |
| Supervisão distante abandonada | rascunho 2026-11-13; aceito 2026-12-01 (ADR-0015) | Regra marca+unidade descartada (precisão 3,1%) | `docs/adr/0015-...md:3,10-21` | autor | 3,1% precisão; 96,9% falsos | [V] |
| Reteste sem fonte para 7 dias | 2026-11-16 (ADR-0016) | ADR admite "nenhuma fonte primária sobre o intervalo foi verificada"; Kappa 0,8125 / 0,8955 | `docs/adr/0016-...md:6,16-19`; `resultados/metricas/kappa_reteste_pxp.csv` | autor (aceita desvio; ADR ainda "Proposto") | 150 pares; 39 min (0,65 h) | [V] |
| Plataforma: o que citar | 2026-11-25 (mtime 07_como_descrever 2026-11-25 14:00) | Recomenda citar LoRA, Transformers, TRL, PEFT (e ClearML se nomeado) **após verificação**; biblioteca Dharma não vai ao .bib | `apoio-dharma/referencia/07_como_descrever_no_tcc.md:12-16,72` | recomendação (não executada) | 0 entradas adicionadas | [V] |
| SFT rótulo-letra | 2026-11-25 (ADR-0019); nota 2026-12-01 | Cross-Encoder implementado como SFT com A/B; logprob indisponível → amostragem K=64 | `docs/adr/0019-...md:13-19,38-39` | autor | K=64 | [V] |
| Troca para Qwen3.5-2B | 2026-12-01 (ADR-0025) | Fatos lidos no cartão `Qwen/Qwen3.5-2B` e no anúncio da Alibaba Cloud de 2026-02-17; "conselho operacional, não resultado publicado" | `docs/adr/0025-...md:7-13` | autor, por conselho de contato da Dharma-AI | 201 idiomas; 24 camadas | [V] |
| Resultados escritos | 2026-12-06 (mtime main.tex; pendencias_autor:167) | Seção Resultados com McNemar exato, bootstrap estratificado, PR-AUC, Bonferroni, preços de lista — tudo sem `\cite` | `main.tex:421-561` | autor (T19) | 0 citações novas | [V] |
| Inferência local | 2026-12-06 (registro_sessao_inferencia_local) | MLX afim weight-only 8/4 bits, grupos de 64; M8 aceitável, M4 não; **não está no main.tex** | `docs/registro_sessao_inferencia_local_2026-12-06.md:11,84` | autor | M8 ΔF1 −0,0064; M4 −0,0217 | [V] |

---

#### A) Referências

##### A.1 Entradas do `referencias.bib` (todas no estado (a): no .bib e citadas no `main.tex`)

Resultado da varredura: 15 entradas no .bib, 15 chaves distintas citadas no `main.tex` (15 ocorrências de `\cite`/`\citeonline`, todas nas linhas 215–225 e 329). **Estado (b) (no .bib e não citada): nenhuma.** Nenhuma tabela ou figura em `latex/tcc_artigo/{tabelas,figuras}` tem `\cite`. [V]
Lista auditada da skill `verificacao-citacoes` (`SKILL.md:18`): as 15 entradas do .bib estão nela, uma a uma, e ela não tem nenhuma a mais. [V] A skill não registra data, fonte primária consultada nem quem verificou; só brunner2020 e steiner2025 têm "Acesso em: 13 ago. 2026" no .bib. [V]
Nenhuma das 15 tem fichamento: `docs/fichamento.md` é o template vazio (exemplo Hastie 2009). [V]

| Chave/nome | Estado | Onde aparece (arquivo:linha) | O que o texto/projeto afirma com base nela | Pendência de verificação |
|---|---|---|---|---|
| `mudgal2018` — Mudgal and others, "Deep Learning for Entity Matching: A Design Space Exploration", SIGMOD 2018, Houston, ACM, pp. 19–34 (bib:55-63) | (a) [V] | `main.tex:215`; skill verificacao-citacoes:18 | Espaço de projeto de arquiteturas neurais para EM, origem do DeepMatcher; neurais eficazes para atributos textuais heterogêneos; dependem de muitos rótulos | Autores truncados em "and others" (skill exige autores completos); sem DOI; sem número da edição do evento (skill abnt-latex:16). [V] |
| `brunner2020` — Brunner, Stockinger, "Entity Matching with Transformer Architectures…", EDBT 23, 2020, Copenhagen, OpenProceedings, pp. 463–473, DOI 10.5441/002/edbt.2020.58 (bib:10-22) | (a) [V] | `main.tex:217` | Transformers superam métodos clássicos de aprendizado profundo "por uma margem média de 27,5%" | Número 27,5% sem página; conferir no PDF. [V] |
| `li2020` — Li, Li, Suhara, Doan, Tan, "Deep Entity Matching with Pre-Trained Language Models", PVLDB 14(1):50–60, 2020 (bib:45-53) | (a) [V] | `main.tex:217`; `relatorio_impacto_tail.md:223` (citada também pela TAIL) | Ditto: EM como classificação de pares de sequências sobre PLMs; 3 otimizações; "ganhos de até 29% em F1" e "metade dos dados rotulados" | Sem DOI; números 29% e "metade" sem página. [V] |
| `peeters2021` — Peeters, Bizer, "Dual-Objective Fine-Tuning of BERT for Entity Matching", PVLDB 14(10):1913–1921, 2021 (bib:65-73) | (a) [V] | `main.tex:217` | Fine-tuning de BERT com objetivo duplo (match + identificação da entidade) em produtos | Sem DOI. Parecer p2:24 pede explicar "fine-tuning com objetivo duplo" (o texto explica em uma oração). [V] |
| `peeters2022` — Peeters, Bizer, "Supervised Contrastive Learning for Product Matching", Companion Proceedings of the Web Conference, 2022, New York, ACM, pp. 248–251 (bib:75-83) | (a) [V] | `main.tex:217` | Aprendizado contrastivo supervisionado; "fundamenta a via de bi-encoder" (trabalho futuro) | Sem DOI; sem número da edição. [V] |
| `wang2023sudowoodo` — Wang, Li, Wang, "Sudowoodo…", ICDE 39, 2023, Anaheim, IEEE, pp. 1502–1515 (bib:160-169) | (a) [V] | `main.tex:217` | Contrastivo auto-supervisionado de propósito múltiplo; reduz dependência de rótulos | Sem DOI. [V] |
| `reimers2019` — Reimers, Gurevych, "Sentence-BERT…", EMNLP-IJCNLP 2019, Hong Kong, ACL, pp. 3982–3992 (bib:107-115) | (a) [V] | `main.tex:219` | Bi-encoder siamesa; "de 65 horas para cerca de 5 segundos"; sustenta a viabilidade de ANN | Sem DOI; número 65 h→5 s sem página. Só sustenta trabalho futuro (Bi-Encoder fora do escopo, ADR-0001). [V] |
| `peeters2023` — Peeters, Bizer, "Using ChatGPT for Entity Matching", ADBIS 2023, Cham, Springer, CCIS, pp. 221–230 (bib:85-94) | (a) [V] | `main.tex:221` | ChatGPT em EM de produtos: geralmente inferior a RoBERTa fine-tuned, sem treino | Sem DOI; sem volume da série CCIS. [V] |
| `steiner2025` — Steiner, Peeters, Bizer, "Fine-Tuning Large Language Models for Entity Matching", ICDEW 41, 2025, IEEE, pp. 9–17, DOI 10.1109/ICDEW67478.2025.00006 (bib:127-138) | (a) [V] | `main.tex:221` | Fine-tuning de LLMs generativos para EM; "trabalho de referência mais próximo" | Nenhuma de campo; não é citada na seção de Resultados (onde a comparação seria natural). [V] |
| `peeters2024wdc` — Peeters, Der, Bizer, "WDC Products…", EDBT 27, 2024, Paestum, OpenProceedings, pp. 22–33 (bib:96-105) | (a) [V] | `main.tex:221` | Benchmark multidimensional de product matching | Sem DOI. [V] |
| `kasai2019` — Kasai, Qian, Gurajada, Li, Popa, "Low-resource Deep Entity Resolution with Transfer and Active Learning", ACL 57, 2019, Florence, ACL, pp. 5851–5861 (bib:24-33) | (a) [V] | `main.tex:223` | Regime de baixo recurso; transfer + active learning | Sem DOI. [V] |
| `tu2022` — Tu, Fan, Tang, Wang, Chai, Li, Fan, Du, "Domain Adaptation for Deep Entity Resolution", SIGMOD 2022, Philadelphia, ACM, pp. 443–457 (bib:150-158) | (a) [V] | `main.tex:223` | Adaptação de domínio com poucos/nenhum rótulo no alvo | Sem DOI; sem número da edição. [V] |
| `konda2016` — Konda and others, "Magellan…", PVLDB 9(12):1197–1208, 2016 (bib:35-43) | (a) [V] | `main.tex:223` (`\cite`) | Pipeline canônico blocagem → matching | Autores truncados ("and others"); sem DOI. [V] |
| `silva2021` — Silva, Diego Furtado and others, "Named Entity Recognition for Brazilian Portuguese Product Titles", BRACIS 2021, Cham, Springer, pp. 526–541 (bib:117-125) | (a) [V] | `main.tex:225` | NER em títulos de produtos do "maior e-commerce de varejo brasileiro"; pipeline clássico mais útil que PLMs por throughput | Autores truncados; sem DOI; afirmação "maior e-commerce" sem página. [V] |
| `thirumuruganathan2021` — Thirumuruganathan, Li, Tang, Ouzzani, Govind, Paulsen, Fung, Doan, "Deep Learning for Blocking in Entity Matching…", PVLDB 14(11):2459–2472, 2021 (bib:140-148) | (a) [V] | `main.tex:329` | Blocagem tratada como etapa independente do modelo de matching | Sem DOI. Única referência para blocagem; nada cita TF-IDF/BM25 em si. [V] |

Observação de composição (só contagem no .bib, sem juízo externo): 5 das 15 entradas têm Bizer como coautor (peeters2021, peeters2022, peeters2023, peeters2024wdc, steiner2025). A skill `verificacao-citacoes:21` diz que "o parecer do orientador" já apontou concentração num único grupo; esse parecer não está em `docs/parecer/` (só há o do avaliador, que não fala disso). [V]
Nenhuma das 15 referências trata de: LoRA, SFT/instrução, quantização, bf16, SLMs, Qwen/LLaMA/Gemma, rótulo verbalizado, McNemar, Kappa, bootstrap, PR-AUC, TF-IDF, BM25, Levenshtein, Jaccard, supervisão distante, amostragem estratificada/pós-estratificação [S — pelo título e pelo uso no main.tex; nenhuma é citada nesses pontos].

##### A.2 Estado (c): mencionadas em ADR, spec, skill, docs, proposta, parecer ou apoio-dharma, fora do .bib

| Chave/nome | Estado | Onde aparece (arquivo:linha) | O que o texto/projeto afirma com base nela | Pendência de verificação |
|---|---|---|---|---|
| LoRA — "Hu et al., ICLR 2022" | (c) [V] | `apoio-dharma/referencia/07_como_descrever_no_tcc.md:16` (marcado `[VERIFICAR]`); usado em `main.tex:316` sem citação | Base do ajuste por adaptadores | Verificar em fonte primária antes do .bib (skill). Não existe entrada. [V] |
| Transformers — "Wolf et al., EMNLP 2020 System Demonstrations" | (c) [V] | `07_como_descrever_no_tcc.md:16` (`[VERIFICAR]`); `main.tex:318` (rodapé, nome só) | Biblioteca aberta subjacente ao treino | Idem. Versões divergentes nos docs (ver Contradições). [V] |
| TRL e PEFT (software Hugging Face) | (c) [V] | `07_como_descrever_no_tcc.md:16` ("citáveis como software com versão e URL", `[VERIFICAR]`); `03_treino.md:8-9`; `ADR-0025:13`; `main.tex:318` | SFT (`SFTTrainer`) com LoRA via PEFT; perda só na completion (`03_treino.md:148`) | Forma de citação de software não definida; versões a confirmar no run. [V] |
| ClearML (software) | (c) [V] | `07_como_descrever_no_tcc.md:16`; ADR-0020, ADR-0024 | Tracking; removido do payload (ADR-0024) | Não é nomeado no `main.tex` → não precisa de entrada. [V] |
| vLLM (documentação/biblioteca) | (c) [V] | `ADR-0019:10` ("a documentação do vLLM não lista a arquitetura do LLaMA"); `ADR-0025:13` (`vllm==0.33.0` na v0.5.10); `03_treino.md:159` | Motor da inferência em lote (K=64 amostras) | Não nomeado no `main.tex`; se a seção de score citar a amostragem, decidir se cita. [V] |
| Cartão do modelo `Qwen/Qwen3.5-2B` e anúncio da Alibaba Cloud (2026-02-17) | (c) [V] | `ADR-0025:8-12`; `main.tex:304`; `tab_criterios_selecao_slm.tex:11-14,19` ("documentação oficial dos modelos") | Apache 2.0; pós-treinado; 201 idiomas e dialetos, português não nomeado; sem relatório técnico; arquitetura híbrida 24 camadas (18 Gated DeltaNet + 6 atenção completa) | Nenhuma entrada; URL e data de acesso não registradas no .bib. [V] |
| Documentação oficial de LLaMA 3.2 3B, Gemma 2 2B, Phi-3 Mini | (c) [V] | `ADR-0002:8,14,19-20`; `tab_criterios_selecao_slm.tex:9-14` | Licenças (Llama Community License, Gemma Terms of Use, MIT); "Explícito (8 idiomas)" para LLaMA | Nenhuma fonte registrada (só "documentação oficial"). [V] |
| Artigo da TAIL ("TAIL - Title Attribute Inference Layer.pdf"), repo `invoice-data-normalizer`, commit `9d010ec` | (c) [V] | `main.tex:278,346` (`[a confirmar: forma de citação da TAIL]`); `relatorio_impacto_tail.md:5,64,234`; `ADR-0013:7-8,37` | Benchmark de 1.200 pares (30 positivos); "30 positivos não bastam para ajustar um cross-encoder" (TAIL p.9); predições de Gemini, GPT, DeepSeek, TF-IDF | BibTeX com placeholders (`README.md:128-133` da TAIL), PDF não versionado, sem venue; fica `[VERIFICAR]` até haver forma aprovada pela TAIL. [R] (relatório) |
| Bibliografia da TAIL, candidatas: Zhang, Groth, Calixto, Schelter (2025, EDBT, pp. 922–934); Brinkmann, Baumann, Bizer (2024, ADBIS, LNCS 14918, pp. 217–230); Brinkmann, Shraga, Bizer (2023, arXiv:2310.12537); Fan et al. (2024, ICDE, pp. 3696–3709); Gazzola et al. (2025, STIL, pp. 149–160, AI-PAVE-Br); More (2016, arXiv:1608.04670); Neres de Sousa et al. (2025, SBBD); Zheng et al. (2023, NeurIPS) | (c) [V] que estão listadas; dados "conforme a TAIL, não verificados" | `docs/relatorio_impacto_tail.md:227-233` | Relevância: Zhang et al. "Alta (SLMs em EM)"; Gazzola et al. "afeta a lacuna" (PT-BR, produtos) | Nenhuma verificada; Gazzola et al. pode enfraquecer a afirmação de lacuna do `main.tex:225,407` [R]. |
| Benchmarks WDC Product Corpus, Amazon-Google, DBLP-ACM | (c) [V] | `proposta_tcc.docx` (pandoc l.75); `main.tex:225` (Amazon-Google, DBLP-ACM sem `\cite`; WDC Products tem `peeters2024wdc`) | Benchmarks consolidados em inglês | Sem referência para Amazon-Google e DBLP-ACM. [V] |
| Biblioteca interna `dharma-ai` (v0.5.9/v0.5.10) | (c), não citável [V] | `main.tex:318` (rodapé); `apoio-dharma/referencia/07_como_descrever_no_tcc.md:12-15`; `01_visao_geral.md:8-9` | Proprietária, sem DOI/CITATION.cff; identificar em rodapé, não no .bib | Nenhuma (decisão: rodapé). [V] |
| Skill `dharma-samsara-api` v0.3.0 (poc-template, commit `1aa0cf7`) | (c), interna [V] | `ADR-0024:7` | Payload sem ClearML | Interna; não vai ao texto. [V] |
| GPT-6 Luna (`gpt-6-luna-2026-09-22`, Azure) e preços | (c) [V] | `main.tex:340,516,518`; `configs/baseline_llm_luna.yaml:17-20`; `docs/custo_computacional_lora_vs_luna_2026-12-06.md:36-39` | Baseline externo; preço US$ 1,10/6,60 por 1M tokens "inferido" (copiado de `lote_final_sintetico_pxp.yaml:132`) | Sem fonte de preço; escolha "menor preço" vem de conversa com contato da Dharma-AI (yaml:18), "não é tabela de preços". [V] |
| Preços de lista GCP H100 (US$ 11,06 / 6,59 / 4,79 / 4,86) | (c) [V] | `docs/custo_computacional_lora_vs_luna_2026-12-06.md:42,55`; `main.tex:518` | Faixa de custo por GPU-hora | "Colada sem fonte primária (texto de assistente de IA)"; plataforma parece rodar na AWS (`custo_...:55`; `pendencias_autor.md:166`). [V] |
| MLX / mlx-lm, torch, transformers, peft (inferência local) | (c) [V] | `docs/preregistro_inferencia_local_2026-12-06.md:17,42`; `registro_sessao_inferencia_local_2026-12-06.md:84,99`; `pyproject.toml:67-73` | Quantização afim weight-only, `mlx_lm.convert`; versões torch 2.15.0, transformers 5.26.0, peft 0.22.0, mlx 0.32.5, mlx-lm 0.32.2 | Ainda não entra no `main.tex`; quando entrar, decidir citação de software. [V] |
| Bibliotecas da avaliação clássica: `rank_bm25` (BM25Okapi), `rapidfuzz` (Levenshtein), `scikit-learn` (`TfidfVectorizer`), `scipy` (`binomtest`, `connected_components`) | (c) só no código/deps [V] | `scripts/04_baselines.py:57-61`; `scripts/03_construcao_dataset.py:81-85`; `scripts/harness_avaliacao.py:29`; `pyproject.toml:27-32` | Implementam BM25, Levenshtein, TF-IDF, McNemar exato, componentes conexos | Nenhuma menção em docs nem no texto. [V] |
| Parecer do avaliador (2026-08-15) | (c), documento institucional [V] | `docs/parecer/2026-08-15-parecer-avaliador.pdf`; ADR-0002:23-24; ADR-0005:19-20; ADR-0025:6 | Não cita trabalhos; pede justificativa do modelo "com apoio na literatura" (p2:1-2) | A troca para Qwen se apoia em conselho operacional, não em literatura (ADR-0025:7) → pedido do parecer segue aberto. [V] |
| "Parecer do orientador (v2)" | (c), documento ausente [V] | `ADR-0005:13`; `ADR-0007:6`; `ADR-0008:6`; skill `verificacao-citacoes:21` | Hipótese "estatisticamente significativa" forte demais; concentração de fontes num grupo | Não está no repositório (`docs/parecer/` só tem o do avaliador). [V] |
| `docs/guia_escrita_cientifica.md` (Hastie 2009, Breiman 2001, Silva/Santos/Oliveira fictícios) | não são referências do TCC [V] | `guia_escrita_cientifica.md:92-95,139,224-231,321` | Exemplos de template | Nenhuma. [V] |
| `docs/glossario_termos.md` | template genérico [V] | 133 linhas (AUC-ROC, LightGBM, SMOTE…) | Não define nenhum conceito de EM do projeto | Nenhuma. [V] |

##### A.3 Estado (d) e afirmações do `main.tex` sem citação

Afirmações técnicas que dependem de fonte externa e não têm `\cite` (linha do `main.tex`):

| Linha | Afirmação | Observação | Marca |
|---|---|---|---|
| 215 | Definição de EM ("decidir se duas descrições referem-se à mesma entidade… etapa central em pipelines de integração") | O `\citeonline{mudgal2018}` vem na frase seguinte e sustenta o DeepMatcher, não a definição | [V] |
| 189, 241, 340, 424 | TF-IDF, BM25, Levenshtein, Jaccard, "embeddings semânticos genéricos" | Nenhum método tem referência | [V] |
| 219 | Busca de vizinhos aproximados (ANN) "viável sobre milhares de produtos" | Ancorado em reimers2019, mas ANN em si sem fonte | [V] |
| 225, 407 | "A literatura de EM concentra-se predominantemente em dados em inglês"; benchmarks Amazon-Google e DBLP-ACM; "Não foi identificado trabalho de EM… em português" | Afirmação de lacuna sem busca registrada; candidata Gazzola et al. (2025, AI-PAVE-Br) não verificada | [V] |
| 246, 426, 481, 554 | Negativos difíceis ("mais informativos ao treino do que negativos amostrados aleatoriamente") | Sem fonte; parecer p2:24 pede explicação | [V] |
| 278 | Supervisão distante "técnica que deriva rótulos automaticamente de uma fonte estruturada preexistente" | Sem fonte; e a técnica foi abandonada (ADR-0015) | [V] |
| 278, 346 | TAIL/UFPB | `[a confirmar: forma de citação da TAIL]` | [V] |
| 286 | Cohen's Kappa; teste-reteste intra-anotador; intervalo de 7 dias; faixa desejável Kappa > 0,75 | ADR-0016:6 admite que o 7 não tem fonte; a faixa 0,75 também não tem | [V] |
| 300 | "custo de inferência quadrático" do Cross-Encoder | Sem fonte | [V] |
| 302 | Rótulo verbalizado (A/B), perda só na resposta, score no primeiro token; "não… cabeça de classificação calibrada" | Método do projeto (ADR-0019); nenhuma referência de literatura sobre rótulo verbalizado/score por token | [V] |
| 304 | Qwen3.5-2B "versão pós-treinada, licença Apache 2.0", "201 idiomas e dialetos"; LLaMA 3.2 3B "licença comunitária"; Gemma 2 2B; modelos 10–30B "quantizados e/ou com arquitetura de mistura de especialistas" | Fonte só nos ADRs (cartão do modelo); tabela diz "documentação oficial dos modelos" sem referência | [V] |
| `tab_criterios_selecao_slm.tex:11-14` | Licenças dos 4 modelos; LLaMA "Explícito (8 idiomas)"; Phi-3 "Multilíngue, sem foco declarado"; Gemma "Multilíngue amplo" | Sem fonte por célula | [V] |
| 304, 354 | Hugging Face Hub (revisão fixada) | Sem referência | [V] |
| 316 | LoRA ("matrizes treináveis de baixo posto… pesos originais congelados"); bf16 ("mesma faixa dinâmica do float32, evitando overflow comum em fp16") | Sem fonte; candidata LoRA em `07_como_descrever:16` | [V] |
| 318 | Transformers, TRL, PEFT (rodapé); NVIDIA H100, "cerca de 40 GB de memória de vídeo por fração" | Sem fonte; frações vêm de doc interna (ADR-0021:6) | [V] |
| 331 | Definições de Recall@K e MRR | Sem fonte; e não reportados (l.426) | [V] |
| 354 | "operações em GPU com bf16 não são determinísticas" | Sem fonte | [V] |
| 412, 463, 465, 479, 508 | Teste de McNemar (exato), correção de Bonferroni, "tamanho do efeito e intervalos de confiança" | Sem fonte; ADR-0008:18 chama o McNemar de "teste padrão" sem fonte | [V] |
| 424 | Pós-estratificação pelos estratos de score; IC bootstrap estratificado | Sem fonte | [V] |
| 441, 508, 557 | F1 ponderado, PR-AUC | Sem fonte (definição operacional só no código) | [V] |
| 340, 516 | GPT-6 Luna, versão `gpt-6-luna-2026-09-22`; "o serviço não devolve probabilidades utilizáveis para a segunda alternativa" | Sem documentação citada | [V] |
| 508 | Gemini, GPT, DeepSeek (predições da TAIL) | Depende da citação da TAIL | [V] |
| 518, 538 | Preços de lista US$ 4,79 a 11,06 por GPU-hora; Luna US$ 1,10 / 6,60 por 1M tokens | `[a confirmar: fonte oficial e data]`; o doc de custo diz que não há fonte primária | [V] |
| 541 | ~4 min fixos de carga do modelo, utilização média de GPU de 4% a 11% | Da interface da plataforma (interno), não de referência | [R] |
| 168, 102 | Projeto ALTA/CNPq | Nenhuma referência institucional (processo, página) | [V] |
| 127, 130, 131, 134 | Siglas QLoRA, NDCG, MAP, VRAM definidas e não usadas no corpo (QLoRA só l.127; NDCG l.130; MAP l.131; VRAM l.134) | Lista de siglas com termos sem uso | [V] |

---


---

## 6. Inventário técnico

> Nota de consolidação [V]: há **14** registros `execucao_*.json` em `resultados/` (11 tasks até 03/12 + 3 da ablação sem TAIL); onde o inventário abaixo diz "17 tasks", leia 14. O pico de 65,7 GB é das inferências (vLLM), o de 39,5 GB é do treino; não são contraditórios.

#### Linha do tempo técnica (código, configs e congelamentos)

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| Base limpa | 2026-10-06 12:11 | 01 grava `produtos_limpos.parquet` e `dicionario_limpo.parquet` | mtime; `scripts/01_coleta_dados.py` (mtime 10-06 12:06) | — | 29.130 produtos; 1.593 entradas no dicionário | [V] |
| Blocagem 1a (pxd) | 2026-10-31 18:35 | `configs/blocagem.yaml` congela TF-IDF k=20 | mtime; comentário do YAML | autor (ADR-0006, emenda) | — | [V]/[R] |
| Blocagem pxp | 2026-11-03 | método e k da 1b congelados (TF-IDF, k=20) | comentário de `configs/blocagem_pxp.yaml` | autor | recall por par 93,8% (relato) | [R] |
| Treino parte A | 2026-11-13 | receita da parte A (`pares_treino_pxp.yaml`) | comentário do YAML; mtime 11-13 02:30 | autor | 6.000 positivos e 8.200 negativos (alvo) | [R] |
| Congelamento da avaliação | 2026-11-16 16:48 | `configs/congelamento_avaliacao.json` v1 (harness `61565098…`) | git `cf8d72e` | autor | 11 insumos | [V] |
| Último commit | 2026-11-16 17:08 | `642d75b`; depois disso nada mais foi commitado | `git log` | — | HEAD 2 commits à frente de `origin/feat/blocagem-produto-x-produto` (não enviados) | [V] |
| Descongelamento do harness | 2026-11-25 | `METODOS_VALIDOS` ganha `cross_encoder_lora` (+2 linhas) | `congelamento_avaliacao.json` (`descongelamentos[0]`); `git diff HEAD -- scripts/harness_avaliacao.py` | autor (ADR-0019 item 7, A10) | `61565098…` → `717e1a5c…` | [V] |
| Piloto sintético | 2026-11-27 | pré-registro do piloto (config `1346186d…`) | `docs/piloto_sintetico_pxp_preregistro_2026-11-27.md` | autor (ADR-0022) | — | [R] |
| Lote final sintético | 2026-12-01 02:53 | pré-registro do lote (config `7174b286…`, `lote_sintetico_pxp.py` `e45ea01b…`) | `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md` | autor | — | [V] (shas lidos) |
| Desvio do lote | 2026-12-01 ~04:03 | `gravar-treino` abortou por 2 quase-duplicatas do teste; `consolidar --final` passou a refazer o filtro de vazamento no conjunto inteiro (`vazamento_global`). O script mudou para `8291f0ee…` sem novo sha registrado | `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md` §"Desvio declarado"; mtime `scripts/lote_sintetico_pxp.py` 12-01 04:03; `tests/test_unitario_lote_sintetico_vazamento_global.py` (12-01 04:02) | autor (aval) | 1.139 sintéticos gravados (12-01 04:06) | [V]/[R] |
| Reexecução do 03 | 2026-12-02 14:00 | `candidatos_blocagem`, `componentes_pxp`, `validacao_pxp`, `produtos_treino_pxp`, `pares_treino_auto_pxp`, `pares_tail_pxp` e `treino_pxp` regravados; o conteúdo do teste e da validação continua batendo com o congelamento | mtime; `hash_insumo` | — | treino_pxp com 39.932 linhas | [V] |
| Export SFT principal | 2026-12-02 14:02 | manifesto `4dcbc8f0` (com sintético) | `resultados/treino/manifesto_exportacao_pxp.json` | autor (ADR-0022, emenda) | train 41.071 / validation 5.906 | [V] |
| Smoke com falha | 2026-12-02 17:51 (20:51Z) | `treino-smoke` `9b9893c1` FAILED | `execucao_pxp_treino-smoke_9b9893c1….json` `status_final` | — | — | [V] |
| Smoke OK | 2026-12-02 20:04 (23:04Z) | `treino-smoke` `313df968` DONE | registro de execução | — | — | [V] |
| Treino principal | 2026-12-03 01:35 (04:35Z) | `c55cf9cb` DONE, h100-x1 | `execucao_pxp_treino_c55cf9cb….json`; `run_pxp_c55cf9cb….json` | — | 2.568 passos; melhor `checkpoint-1400`, eval_loss 0,00369 | [V] |
| Congelamento dos limiares | 2026-12-03 | registros `…cross_encoder_lora.json`, `…llama_zero_shot.json`, `congelamento_exportacao.json` | `congelado_em` | autor | 05 em `2dc1b16c…`; 06 em `28b0caec…` | [V] |
| Descongelamento do 06 | 2026-12-04 | o 06 lê o Luna (externo) | `congelamento_exportacao.json` `descongelamentos[0]` | autor (R1, R1b, R3b) | `28b0caec…` → `717c0d92…` | [V] |
| Luna congelado (e refeito) | 2026-12-06 12:52 | registro `congelamento_baseline_externo_pxp_gpt_6_luna.json`; refeito antes do teste porque a barreira de rótulo barrou `id_a` e `id_b` | registro; `docs/preregistro_baseline_luna_2026-12-04.md` §4 | autor | script `0a1ed258…` → `13718b0a…` | [V]/[R] |
| Descongelamento do 05 | 2026-12-06 ~14:29 | `VARIANTES_ABLACAO` ganha `sem_tail` | `descongelamentos` dos dois registros pxp | autor (D1–D8, 2026-12-04) | `2dc1b16c…` → `7d4f3a92…`; prova de não regressão: manifesto `0d9eba92…` byte a byte (relato) | [V]/[R] |
| Descongelamento da config do 06 | 2026-12-06 14:32 | `ablacao.variantes` ganha `sem_tail` | `congelamento_exportacao.json` `descongelamentos[1]` | autor | `23b50cf8…` → `0b73facd…` | [V] |
| Treino sem TAIL | 2026-12-06 15:06 (18:06Z) | `96dd05c5` DONE | `resultados/treino/ablacao_sem_tail/execucao_pxp_treino_96dd05c5….json` | autor | 1.084 passos; melhor `checkpoint-400`; train 17.313 | [V] |
| Limiar sem TAIL congelado | 2026-12-06 15:51 | `congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json` | mtime; `congelado_em` | autor | — | [V] |
| Inferência local | 2026-12-06 18:33 | `inferencia_local_pxp.py` congelado no pré-registro v1 (`b5503a7a…`) | `docs/preregistro_inferencia_local_2026-12-06.md` | autor (aprovou a v1) | — | [V] |
| Comparação local | 2026-12-06 23:02–23:10 | `comparar_inferencia_local_pxp.py` editado às 23:09, entre `comparacao_teste.csv` (23:02) e `comparacao_teste_completa.csv` (23:10); sem sha registrado | mtime | — | — | [V] |

---

#### A) Scripts

Todos em `scripts/`. "Em git": rastreado = igual ao HEAD; M = modificado e não commitado; novo = não rastreado. A última coluna diz se o sha atual bate com o registrado.

| Script | Linhas | sha256 (12) | mtime | Em git? | O que faz | Consome | Produz | Subcomandos/flags | Congelado? (registro, sha registrado, data) | Marca |
|---|---|---|---|---|---|---|---|---|---|---|
| `01_coleta_dados.py` | 244 | `819e91d83bc0` | 2026-10-06 12:06 | rastreado | valida os brutos do ALTA e grava a base limpa (C1–C5) | `dados/brutos/todos_mercados_*.csv`, `dicionario_canonico.csv` | `produtos_limpos.parquet`, `dicionario_limpo.parquet`, `relatorio_limpeza.json` | nenhum | não por script; a saída `produtos_limpos` está em `congelamento_avaliacao.json` (conteúdo `242466ee…`, **bate**) | [V] |
| `02_analise_exploratoria.py` | 1.337 | `10223dbc436d` | 2026-10-31 19:22 | rastreado | EDA: heterogeneidade, ruído, `match_score`, vocabulário, cobertura do dicionário | base limpa; brutos (só `match_score`); `configs/eda.yaml` | `resultados/metricas/*.csv`, `latex/…/tabelas/tab_*.tex`, `figuras/fig_*`, `resultados/figuras/distribuicao_source.png` | nenhum | não | [V] |
| `03_construcao_dataset.py` | 5.026 | `c844eebc3999` | 2026-11-22 12:24 | M (HEAD `9f2481c3…`) | blocagem 1a (pxd) e 1b (pxp), pool cego, teste, reteste, adjudicação, partição por componente, B2, parte A, TAIL, `treino_pxp` | base limpa; `configs/blocagem*.yaml`, `pares_treino_pxp.yaml`, `pares_tail_pxp.yaml`, `auditoria_parte_a_pxp.yaml`; anotações; `dados/brutos/tail/` | ver docstring (candidatos, pool, planilhas, `componentes_pxp`, `validacao_pxp`, `treino_pxp`, `teste_pxp`, métricas de recall, partição e kappa) | sem flag (etapas automáticas); grupo exclusivo `--reteste`, `--adjudicacao`, `--b2-restante`, `--auditoria-parte-a`, `--auditoria-parte-a-resultado`, `--teste`, `--kappa-reteste` (+`--aceitar-intervalo-curto`) | script **não** registrado em lugar nenhum; saídas congeladas por conteúdo: teste `75e9e319…` e validação `28d5d74b…` (**batem**); `treino_pxp` `4a4cce58…` no pré-registro sem TAIL (**bate**) | [V] |
| `04_baselines.py` | 1.193 | `43c67800695c` | 2026-11-16 16:43 | rastreado | TF-IDF, BM25, Levenshtein e Jaccard na validação, no teste e na TAIL; congelamento | `produtos_limpos`, `validacao_pxp`, `teste_pxp`, `configs/avaliacao.yaml`, `blocagem_pxp.yaml`, `dados/brutos/tail/` | `resultados/predicoes/produto_produto_*_{metodo}.parquet`, `limiares_pxp.csv`, `validacao_pxp_por_estrato.csv`, `baselines_pxp_*.csv`, `tail_benchmark_*.csv`, `congelamento_avaliacao.json` | `--validacao` (padrão), `--congelar --data`, `--teste`, `--tail` | `congelamento_avaliacao.json` (2026-11-16): `43c67800…`, **bate**. `rodar_llama_zero_shot` continua `NotImplementedError` (o zero-shot saiu pelo 05) | [V] |
| `05_finetuning.py` | 4.019 | `7d4f3a926598` | 2026-12-06 14:29 | M (HEAD `9498d8e4…`) | exporta datasets `instruction`, monta, censura e submete payloads à Samsara pelo proxy, acompanha, baixa, importa predições, congela o limiar, exporta curvas; ablações | `treino/validacao/teste/componentes_pxp.parquet`, `treino_sintetico_pxp.parquet`, `dados/brutos/tail/pairs_to_label.csv`, `configs/finetuning_pxp*.yaml`, `template_prompt_pxp.yaml` | `dados/processados/plataforma*/`, `resultados/treino/{manifesto,payload,execucao,subida,registro_datasets,importacao,limiar,curvas,run}_*`, `resultados/predicoes/produto_produto_*_{cross_encoder_lora,llama_zero_shot}.parquet`, `configs/congelamento_avaliacao_pxp_*.json` | `exportar`, `subir`, `payload`, `submeter`, `acompanhar`, `retomar`, `predizer`, `importar`, `congelar-limiar`, `exportar-run`, `tokens-ab`, `registrar`, `baixar`, `preparar-upload`; `--adaptador {pxp,pxd}` (obrigatório), `--variante {lora,zero_shot}`, `--conjunto {validacao,teste,tail_benchmark}`, `--ablacao {sem_sintetico,sem_tail}`, `--smoke`, `--dry-run`, `--enviar`, `--rodada`, `--task-id`, `--trainer-state`, `--so-verificar`, `--dataset`, `--intervalo`, `--max-espera`, `--tokenizer`, `--data`, `--saida` | três registros (`…cross_encoder_lora.json` 12-03, `…llama_zero_shot.json` 12-03, `…sem_tail.json` 12-06): `7d4f3a92…`, **bate** nos três | [V] |
| `06_avaliacao_exportacao.py` | 2.302 | `717c0d923c43` | 2026-12-04 16:29 | M (HEAD `b69ed112…`) | consolida as predições congeladas, McNemar, ΔF1 ponderado com IC, estratos, sensibilidades, pipeline progressivo, ablação, Luna; exporta para LaTeX (allowlist) | configs de avaliação e exportação, todos os registros de congelamento, `teste_pxp.parquet`, métricas do 03/04, predições, `resultados/treino/{limiar,curvas,run}_*`, `dados/brutos/tail/` | `latex/tcc_artigo/{tabelas,figuras}/`, `resultados/metricas/avaliacao_*.csv`, `resultados/relatorios/exportacao_06.json` | `--raiz` | `congelamento_exportacao.json` (12-03; descongelado 12-04): `717c0d92…`, **bate** | [V] |
| `harness_avaliacao.py` | 1.020 | `717e1a5c7d03` | 2026-11-25 15:49 | M (+2 linhas sobre o HEAD `61565098…`) | métricas, estimador estratificado, limiar P2, McNemar, bootstrap, Recall@K/MRR, contrato de predições, congelamento por hash | contrato de predições, `avaliacao.yaml`, registros | — (módulo) | — | `congelamento_avaliacao.json`: `717e1a5c…`, **bate** (descongelado em 2026-11-25) | [V] |
| `baseline_llm_luna.py` | 1.134 | `13718b0afa9b` | 2026-12-06 12:52 | novo | baseline `gpt-6-luna` zero-shot, só inferência, JSONL só-acrescenta, teto de gasto | `configs/baseline_llm_luna.yaml`, template, validação e teste (sem rótulo na chamada) | `resultados/baseline_llm/chamadas_*.jsonl`, `resultados/predicoes/externos/produto_produto_teste_gpt_6_luna.parquet`, `resultados/treino/{piloto,importacao}_pxp_*gpt_6_luna*.json`, registro | `minima --passo --effort`, `piloto [--sem-logprobs]`, `validacao`, `teste` (os quatro pagos exigem `--confirmo-gasto`), `congelar --data`, `resumo`; `--raiz`, `--config` | `congelamento_baseline_externo_pxp_gpt_6_luna.json` (12-06): `13718b0a…`, **bate**. O pré-registro v0 tinha `b84bf864…` (supera-se pelo registro, como o próprio doc diz) | [V] |
| `inferencia_local_pxp.py` | 1.348 | `b5503a7a0932` | 2026-12-06 18:33 | novo | inferência local Qwen3.5-2B + LoRA (transformers/PEFT em MPS/CPU; mlx-lm), mesclagem, conversão MLX 16/8/4 bits, energia | `~/tcc-local-inferencia/{base,adaptador_final,mesclado,mlx_*}`, template, validação e teste | `resultados/inferencia_local/*`, `resultados/predicoes/externos/*_local_*.parquet` | `verificar-ambiente`, `fumaca --n --altos-a-partir-de`, `mesclar`, `converter --bits {16,8,4} --destino`, `energia --powermetrics --janela`, `inferir`/`gravar --conjunto {validacao,teste} --variante {L1,L1m,M16,M8,M4,G8,G4} --mlx-dir`; globais `--raiz --base --adaptador --mesclado --dispositivo --dtype` | pré-registro v1 (2026-12-06): `b5503a7a…`, **bate**. Limiar 0,890625 e sha do adaptador `ff90bf2b…` fixados no código | [V] |
| `comparar_inferencia_local_pxp.py` | 137 | `44558c0910ca` | 2026-12-06 23:09 | novo | F1 ponderado com IC, ΔF1 contra o L1 e McNemar (só funções do harness), critério H2 | predições L0, L1, L1m, M16, M8, M4 e Luna; rótulo do teste via `carregar_teste` do 06 | `resultados/inferencia_local/comparacao_teste*.csv` | `--raiz` | **não registrado** | [V] |
| `medir_energia.sh` | 60 | `b2b7c8d586e7` | 2026-12-06 18:31 | novo | `sudo powermetrics` em volta de um `inferir` (60 s de repouso antes e depois); recusa bateria e não sobrescreve | — | `resultados/inferencia_local/energia/{pm,janela}_*.{plist,json}` e chama `energia` | `--teste-rapido` ou `<conjunto> <variante> [extras]` | pré-registro v1: `b2b7c8d5…`, **bate** | [V] |
| `lote_sintetico_pxp.py` | 1.177 | `8291f0ee5e4d` | 2026-12-01 04:03 | novo | lote final de positivos sintéticos (consolidar, preparar, avaliar, planilha, apurar, gravar-treino) | sobreviventes do piloto e lote fora do repo (`--base`), `configs/lote_final_sintetico_pxp.yaml` | `dados/processados/treino_sintetico_pxp.parquet` (+ linhagem e manifesto) | `consolidar [--final]`, `preparar-lote`, `avaliar-lote --braco`, `planilha2`, `apurar2`, `gravar-treino`; `--base` obrigatório, `--config` | pré-registro do lote (12-01): `e45ea01b…`, **NÃO bate** (atual `8291f0ee…`). Mudança coberta pelo desvio declarado `vazamento_global` [R], sem sha novo registrado | [V] |
| `piloto_sintetico_pxp.py` | 1.913 | `8cfbdaa55f36` | 2026-12-01 02:15 | novo | piloto de 3 braços do Dataset Generator (só positivos de treino) | B2 consolidada, partições (como textos proibidos), `configs/piloto_sintetico_pxp.yaml` | arquivos em `--base` (fora do repo) | `preparar`, `preparar-braco3`, `avaliar --braco`, `planilha`, `apurar`, `decidir`; `--base`, `--config` | pré-registro do lote (12-01): `8cfbdaa5…`, **bate** (o pré-registro do piloto de 11-27 não lista sha de código) | [V] |
| `piloto_sintetico_orquestracao.py` | 201 | `9ca1a945a58b` | 2026-12-01 00:19 | novo | orçamento, parada no teto, redação de segredo, rotações (só stdlib, importado pelo executor externo) | — | — | nenhum (módulo) | pré-registro do lote: `9ca1a945…`, **bate** | [V] |
| `teste_fluxo_generator.py` | 1.513 | `846cbc5658c4` | 2026-11-25 20:11 | novo | teste de fluxo do Generator (rodadas 1 e 2): sorteio, vazamento, avaliação, apuração | `dados/processados/`, `dados/brutos/tail`, `configs/teste_fluxo_generator*.yaml` | pastas em `~/tcc-generator-teste/` | `preparar`, `preparar-rodada2`, `avaliar`, `apurar`, `avaliar-rodada2`, `apurar-rodada2` | não. Usa `except A, B:` sem parênteses (linha 909), sintaxe que só o Python 3.14 aceita: não importa em 3.12 | [V] |
| `teste_fluxo_extend.py` | 634 | `ecc1a6287e97` | 2026-11-25 21:19 | novo | teste de fluxo do `extend` (ExtensionAgent) | B2 do treino, `configs/teste_fluxo_extend.yaml` | `~/tcc-generator-teste/extend/` | `preparar-extend`, `avaliar-extend`, `apurar-extend` | não | [V] |

Totais: 16 arquivos de código (15 `.py` e 1 `.sh`); `git diff --stat HEAD -- scripts/` dá 6.740 inserções e 68 remoções em 5 arquivos rastreados [V].

---

#### B) Configs e congelamento

##### B.1 Configs

| Config | Papel | sha256 (12) | Registrado em qual congelamento (sha registrado, bate?) | Datas | Marca |
|---|---|---|---|---|---|
| `avaliacao.yaml` (rastreado) | seed 42, n_boot 10.000, nível 0,95, métodos lexicais; decisões P1–P3 em comentário | `0e1cda2cbc37` | `congelamento_avaliacao.json` e `congelamento_exportacao.json` (`0e1cda2c…`, **bate**); pré-registro sem TAIL | mtime 2026-11-16 15:51; valores confirmados em 11-16 (comentário) | [V] |
| `blocagem_pxp.yaml` (rastreado) | blocagem 1b, teste (300 → n_por_estrato), τ 0,7, B2, reteste (n 150, seed 43) | `8d25c367e1c7` | `congelamento_avaliacao.json` (**bate**) | mtime 11-16 12:03; método e k em 11-03; partição em 11-13; reteste em 11-16 | [V] |
| `pares_treino_pxp.yaml` (rastreado) | parte A: negativos por faixa de cosseno, positivos por perturbação, tabela fechada de abreviações | `06079a2e6e1f` | nenhum | mtime 11-13 02:30 | [V] |
| `pares_tail_pxp.yaml` (rastreado) | pares da TAIL para treino (D1–D6) | `803469523b6a` | nenhum | mtime 11-16 17:04; D1–D6 aprovadas em 11-16 | [V] |
| `auditoria_parte_a_pxp.yaml` (novo) | auditoria cega da parte A (seed 44; 25 por tipo + 50 negativos) | `368ca7270659` | nenhum | mtime 11-22 11:59 | [V] |
| `template_prompt_pxp.yaml` (novo) | prompt A/B do pxp (v1) | `0c242385b03d` | 4 registros pxp e Luna + `template_sha256` do YAML do Luna (**bate** em todos) | mtime 11-25 17:37 | [V] |
| `finetuning_pxp.yaml` (novo) | Qwen/Qwen3.5-2B rev `15852e8c…`, bf16, tier h100-x1, prioridade LOW, LoRA r16/α32/drop 0,05, 10 módulos-alvo, lr 2e-4, 2 épocas, batch 32, seeds 42, inferência por amostragem k=64, ids [32, 33], `fonte_sintetica.incluir: true` | `51c3aa4b5c7a` | três registros pxp (**bate**) | mtime 12-02 14:30; revision confirmada 12-02; sintético decidido 12-01 | [V] |
| `finetuning_pxp_ablacao_sem_sintetico.yaml` (novo) | overlay: `fonte_sintetica.incluir: false` | `ecce7eb020ae` | nenhum (variante **nunca rodada**; não há registro `…_sem_sintetico.json`) | mtime 12-01 20:17 | [V] |
| `finetuning_pxp_ablacao_sem_tail.yaml` (novo) | overlay: `fonte_tail.incluir: false` (tira 23.758 linhas `tail_*`) | `3145edcf2d00` | `…_sem_tail.json` (**bate**) | mtime 12-06 14:27 | [V] |
| `exportacao_resultados.yaml` (novo) | grade do gate [0,5, 0,7, 0,9], estratos sempre ao SLM, `curvas.task_id: null`, variantes [sem_sintetico, sem_tail] | `0b73facd981b` | `congelamento_exportacao.json` (**bate**; antes `23b50cf8…`) | mtime 12-06 14:32 | [V] |
| `baseline_llm_luna.yaml` (novo) | deployment gpt-6-luna, modo `a` (3 execuções, maioria), limiar a priori 0,5, teto US$ 5, `reasoning_effort: none`, `seed: null` | `21c824054769` | `congelamento_baseline_externo…luna.json` (**bate**); v0 do pré-registro era `c3064555…` | mtime 12-06 12:48; aprovado em 12-04; modo decidido em 12-06 | [V] |
| `piloto_sintetico_pxp.yaml` (novo) | piloto do Generator (seed 20261127) | `1346186d970f` | pré-registro do piloto e herança do lote (**bate**) | mtime 11-27 18:29 | [V] |
| `lote_final_sintetico_pxp.yaml` (novo) | lote final (seed 20261201; orçamento S1, saldo US$ 3,80) | `7174b2869d34` | pré-registro do lote (**bate**) | mtime 12-01 02:18 | [V] |
| `teste_fluxo_generator.yaml`, `teste_fluxo_generator_rodada2.yaml`, `teste_fluxo_extend.yaml` (novos) | testes de fluxo do Generator (tetos US$ 2) | `73401303d52e`, `dbc647ed58dd`, `b8b63092f2c2` | nenhum | mtime 11-25 19:01, 19:59, 21:15 | [V] |
| `eda.yaml` (rastreado) | seed 42 e 6 ids confirmados de heterogeneidade | `3713cb1ce1d5` | nenhum | mtime 10-31 19:26 | [V] |
| `blocagem.yaml` (rastreado) | **pxd** (ver bloco final) | `9552ffb17e1d` | nenhum | mtime 10-31 18:35 | [V] |
| `congelamento_avaliacao.json` (M) | registro raiz | `44f8e5a01e38` | citado pelos 5 outros registros (**bate**) | `congelado_em` 2026-11-16 | [V] |
| `congelamento_avaliacao_pxp_cross_encoder_lora.json` (novo) | limiar do LoRA | `3385146156ae` | — | `congelado_em` 2026-12-03; mtime 12-06 14:32 | [V] |
| `congelamento_avaliacao_pxp_llama_zero_shot.json` (novo) | limiar do Qwen zero-shot | `13b6c891c1e0` | — | 2026-12-03; mtime 12-06 14:32 | [V] |
| `congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json` (novo) | limiar da ablação sem TAIL | `56d4c47663ba` | — | 2026-12-06; mtime 15:51 | [V] |
| `congelamento_baseline_externo_pxp_gpt_6_luna.json` (novo) | Luna | `2c5b2d9c0c4b` | — | 2026-12-06; mtime 12:52 | [V] |
| `congelamento_exportacao.json` (novo) | script e config do 06 | `a1e434484a5f` | — | 2026-12-03; mtime 12-06 14:32 | [V] |

##### B.2 Conferência dos insumos de cada registro (feita agora com `hash_insumo`)

| Registro | Insumos | Resultado | Marca |
|---|---|---|---|
| `congelamento_avaliacao.json` | baselines, benchmark_tail (`pairs_to_label.csv`), config_avaliacao, config_blocagem, harness, limiares (`limiares_pxp.csv` `c1997798…`), manifest_tail, produtos_limpos, resumo_teste, teste, validacao | 11 de 11 **batem** | [V] |
| `…_cross_encoder_lora.json` | config, importacao_validacao, limiar `07483af6…`, manifesto `0d9eba92…`, predicoes_validacao, registro_avaliacao, script_05, template | 8 de 8 **batem** | [V] |
| `…_llama_zero_shot.json` | os mesmos 8 (limiar `89b46707…`) | 8 de 8 **batem** | [V] |
| `…_cross_encoder_lora_sem_tail.json` | 9 (inclui config_ablacao; manifesto `e0e6a620…`; limiar `4817199b…`) | 9 de 9 **batem** | [V] |
| `…_gpt_6_luna.json` | config, registro_avaliacao, script, template | 4 de 4 **batem** | [V] |
| `congelamento_exportacao.json` | config_avaliacao, config_exportacao, registro_avaliacao, script_06 | 4 de 4 **batem** | [V] |

Atenção: um `shasum` simples dos bytes dá "diferente" para os 6 `.parquet` registrados (produtos_limpos, teste, validacao e 3 predições de validação). Não é quebra, porque o harness compara o conteúdo. Quem conferir à mão precisa usar `hash_insumo` [V].

##### B.3 Cadeia de descongelamentos (ordem cronológica)

| # | Data | Registro(s) | Insumo | sha antes → depois | Motivo | Garantia declarada | Marca |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-25 | `congelamento_avaliacao.json` | `harness` | `61565098…` → `717e1a5c…` | o nome `cross_encoder_lora` não estava previsto (ADR-0019 item 7, A10) | antes de qualquer predição do fine-tuned; diff de +2 linhas (conferido no `git diff`) | [V] |
| 2 | 2026-12-04 | `congelamento_exportacao.json` | `script_06` | `28b0caec…` → `717c0d92…` | o 06 precisa ler o Luna e comparar Luna × LoRA e Luna × zero-shot | antes de qualquer predição do Luna; nenhuma métrica nova | [V] |
| 3 | 2026-12-06 (refeito, não é "descongelamento" formal) | `congelamento_baseline_externo…luna.json` | `script` | `0a1ed258…` → `13718b0a…` | o CLI passava `id_a` e `id_b` e a barreira de rótulo barrou o 1º `teste` antes de qualquer chamada | antes de qualquer chamada do teste | [R] (`docs/preregistro_baseline_luna_2026-12-04.md`) |
| 4 | 2026-12-06 | `…_cross_encoder_lora.json` e `…_llama_zero_shot.json` | `script_05` | `2dc1b16c…` → `7d4f3a92…` | ablação sem TAIL (excluir `tail_*` do treino) | depois da predição do pxp e antes da variante; manifesto do principal byte a byte igual (`0d9eba92…`) | [V] (texto) / [R] (a prova em si) |
| 5 | 2026-12-06 | `congelamento_exportacao.json` | `config_exportacao` | `23b50cf8…` → `0b73facd…` | `variantes` precisa listar `sem_tail` antes do `congelar-limiar` da variante | 06 inalterado (`717c0d92…`) | [V] |

Não há descongelamento registrado para o 03, que mudou depois de 11-16 (HEAD `9f2481c3…` → `c844eebc…`) mas nunca foi insumo de registro. As saídas dele que estão registradas continuam batendo [V].

---

#### C) Testes

- 78 arquivos `tests/test_*.py` + `conftest.py`; 1.835 `def test_` (contagem por `grep`). Coleta real: **2.404 testes (2.403 passed, 1 skipped, 1 warning) em 82 s** (`uv run pytest tests/ -q -p no:cacheprovider`, 2026-12-06, Python 3.14.6, com o grupo `inferencia-local` instalado). `ruff check` e `ruff format --check` passaram; mypy não foi rodado [V].
- O único teste pulado: `test_transformacao_piloto_sintetico_pxp.py:318`, "entrada real do piloto ausente, ou o treino mudou desde o piloto (2026-12-02)" [V].
- Os documentos citam contagens anteriores: 1.906 → 2.015 → 2.110 → … → 2.294 testes. O número atual (2.403 passando) não aparece em nenhum doc [V].

| Camada | Arquivos | `def test_` | Marca |
|---|---|---|---|
| unitário (`test_unitario_*`) | 33 | 767 | [V] |
| transformação (`test_transformacao_*`) | 25 | 627 | [V] |
| integração (`test_integracao_*`) | 15 | 389 | [V] |
| locais com dados reais (`golden_06_local` 2, `golden_tail_local` 3, `equivalencia_estratos_local` 2, `exportacao_05_local` 1) | 4 | 8 | [V] |
| fora do padrão de nome (`test_baseline_llm_luna.py`) | 1 | 44 | [V] |

Contagem por arquivo (`def test_`): baseline_llm_luna 44; integracao: 04_metricas_teste 16, 04_tail 20, 04_teste 11, 04_validacao 13, 05_ablacao 13, 05_finetuning 65, 05_fonte_sintetica 10, 05_sem_tail 6, 06_exportacao 24, 06_luna 16, harness_congelamento 17, harness_predicoes 13, inferencia_local_pxp 8, pipeline 143, predicoes_tail 14; transformacao: adjudicacao 30, auditoria_parte_a 21, auditoria_resultado 19, b2_dedup 31, b2 26, blocagem_pxp 72, conjuntos 16, estratos 12, fixtures_dominio 19, inferencia_local 45, lote_sintetico 17, pares_treino 27, pares_unicos 10, particao 15, piloto_sintetico 8, planilha_teste 22, reteste 28, tail_pares 33, tail 28, teste_fluxo_extend 27, teste_fluxo_generator 37, teste_fluxo_generator_rodada2 27, teste 20, treino 21, validacao_ponderada 16; unitario: 04_cli 18, 05_finetuning 97, 05_operacional 20, 05_sem_tail 11, 06_exportacao 27, analise_exploratoria 23, anotador_teste 3, baselines_lexicos 25, blocagem 26 (pxd), blocagem_pxp 78, coleta_dados 4, harness_congelamento 8, harness_contagens 14, harness_estatistica 24, harness_estratificado 22, harness_limiar 19, harness_predicoes 16, harness_ranking 11, heterogeneidade 10, inferencia_local 40, limpeza 11, lote_sintetico_conferencia2 13, lote_sintetico 20, lote_sintetico_teto_absurdo 12, lote_sintetico_vazamento_global 6, particao 21, perturbacoes 19, piloto_sintetico_orquestracao 16, piloto_sintetico 28, tail 9, teste_fluxo_extend 27, teste_fluxo_generator 47, teste_fluxo_generator_rodada2 42 [V].

O que pula e por quê:

| Arquivo | Condição | Efeito sem a condição | Marca |
|---|---|---|---|
| `test_integracao_inferencia_local_pxp.py` | `importorskip` de torch, transformers, peft e `safetensors.torch` no módulo; 2 testes também pedem `mlx_lm` | sem o grupo `inferencia-local`, pulam os 8. O CI roda `uv sync --group dev` (`.github/workflows/ci.yml`), então eles **sempre pulam no CI** | [V] |
| `test_unitario_inferencia_local_pxp.py`, `test_transformacao_inferencia_local_pxp.py` | nenhuma (backend falso) | rodam sem torch | [V] |
| `test_equivalencia_estratos_local.py`, `test_exportacao_05_local.py`, `test_golden_06_local.py`, `test_golden_tail_local.py` | `skipif` sem os dados locais | pulam no CI | [V] |
| `test_unitario_04_cli.py:129`, `test_unitario_06_exportacao.py:185` (LaTeX ausente), `test_unitario_lote_sintetico_pxp.py:296` (`~/tcc-generator-teste`), `test_transformacao_piloto_sintetico_pxp.py:318` | dados fora do repo | pulam conforme a máquina | [V] |

---

#### D) Makefile

| Alvo | O que faz | Marca |
|---|---|---|
| `help` (padrão) | lista os alvos | [V] |
| `setup` / `setup-dev` / `update` | `uv sync` / `uv sync --group dev` / `uv lock --upgrade && uv sync` | [V] |
| `pipeline` | `coleta eda construir-dataset baselines avaliar` (01 → 04 e 06, **sem o 05**) | [V] |
| `coleta`, `eda`, `construir-dataset`, `baselines`, `avaliar` | rodam 01, 02, 03 (sem flag), 04 (sem flag = validação) e 06 | [V] |
| `finetuning` | **só imprime `05 --help`**; não roda o 05 | [V] |
| `latex`, `latex-clean`, `latex-all`, `latex-clean-all` | `latexmk` em `latex/tcc_artigo` | [V] |
| `list-docs`, `new-doc TYPE=` | herança do template | [V] |
| `lint`, `format`, `typecheck`, `test` (`pytest -v`), `check` (lint + typecheck + test) | qualidade | [V] |
| `clean` | apaga `resultados/figuras/*.png|*.eps`, `resultados/metricas/avaliacao_*.csv`, `resultados/relatorios/*`, `__pycache__`, `.pytest_cache` | [V] |
| `clean-dados CONFIRMA=sim` | apaga `dados/processados/*.csv|*.parquet` e `resultados/metricas/*.csv`; **recusa** se existir `configs/congelamento_avaliacao.json` ou `dados/processados/anotacoes*.csv` | [V] |
| `clean-all` | `clean` + `latex-clean` | [V] |
| `info` | versões do ambiente | [V] |

Problemas (conferidos lendo o Makefile e o `git diff HEAD -- Makefile`):
- CONTRADIÇÃO com o briefing: "o alvo `finetuning` roda o 05 sem subcomando" e "`make clean` apaga `dados/processados/*.csv`, incluindo anotações e `limiares_pxp.csv`" **valem só para o HEAD (`642d75b`)**. Na árvore de trabalho (não commitada), `finetuning` só imprime o `--help`, `pipeline` não chama o 05 e `clean` não toca `dados/processados/` nem `limiares_pxp.csv`; a remoção em massa foi para `clean-dados`, que tem guarda. Quem clonar o remoto hoje recebe o Makefile antigo e perigoso [V].
- `make pipeline` (e `make baselines`) roda o 04 sem flag, que **regrava `resultados/metricas/limiares_pxp.csv`**, insumo congelado por **bytes** (`c1997798…`), sem conferir o registro. Ela também roda o 01 (regrava `produtos_limpos`) e o 03 sem flag (regrava blocagem 1a pxd, `candidatos_blocagem`, pares de treino, TAIL e `treino_pxp`). Se a saída não for byte a byte idêntica, os registros quebram [V] (código) / [S] (determinismo).
- `make update` faz `uv lock --upgrade`, que muda as versões travadas (torch, transformers etc.) que a reprodução local usa [V]/[S].
- Textos defasados: o `help` de `baselines` diz "Baselines clássicos + LLaMA zero-shot" (o zero-shot é Qwen e sai pelo 05); o cabeçalho e o `info` dizem "Repositório-Modelo"; o comentário da seção LaTeX cita `DOC=tcc|artigo|tese|livro`, formatos removidos [V].
- `make test` usa `pytest -v` (uma linha por teste, 2.404) [V].

---

#### E) Dependências e ambiente

##### E.1 `pyproject.toml` e `uv.lock`

- Python: `requires-python = ">=3.14"`; `.venv` com **Python 3.14.6**; ruff `target-version py314`; CI com 3.14 [V].
- Dependências principais (piso no pyproject → versão travada no lock): pandas ≥2.0 → 3.0.5; numpy ≥1.24 → 2.5.2; rank-bm25 → 0.2.2; rapidfuzz → 3.14.6; scikit-learn → 1.9.0; scipy → 1.18.0; statsmodels → 0.15.0; pyyaml → 6.0.3; matplotlib → 3.11.1; seaborn → 0.13.2; joblib → 1.5.3; openpyxl → 3.1.5; pyarrow → 25.0.1 [V].
- Grupo `dev`: ruff 0.16.2, pytest 9.1.1, mypy 2.3.0, pre-commit, ipykernel, nbconvert, nbformat, nbclient [V].
- Grupo `inferencia-local`: torch ≥2.8 → **2.15.0**; transformers ≥5.2 → **5.26.0**; peft ≥0.17 → **0.22.0**; safetensors → 0.8.0; huggingface-hub → 2.6.0; mlx → **0.32.5** (mlx-metal 0.32.5); mlx-lm → **0.32.2** (mlx e mlx-lm só em darwin/arm64); tokenizers 0.23.3; accelerate 1.16.0. Lock com 157 pacotes. Versões importadas no `.venv` conferem: torch 2.15.0, transformers 5.26.0, peft 0.22.0 [V].
- `git diff --stat HEAD -- uv.lock pyproject.toml`: 2 arquivos, +497/−1.582 linhas (pyproject 35 linhas mudadas, uv.lock 2.044). Saíram `mlflow` e o extra `finetuning` (torch/transformers/peft/accelerate/datasets); entrou o grupo `inferencia-local` [V].
- `dharma-ai` e `clearml` não estão no lock. O executor do Generator roda num ambiente isolado em Python 3.12 (`~/tcc-generator-teste/`, que tem `dharma-ai-dev/`) [V] (ls) / [R] (AGENTS.md §2, `scripts/README.md`).
- `.pre-commit-config.yaml` ganhou o hook `detect-private-key` [V].

##### E.2 Ambiente de treino e inferência oficial (Dharma-AI)

| Item | Valor | Fonte | Marca |
|---|---|---|---|
| Biblioteca | `dharma-ai` **v0.5.9+unknown** em todas as 17 tasks registradas; `dharma_ai_branch` e `dharma_ai_tag_esperada` nulos (tag de produção) | `resultados/treino/**/execucao_*.json` (`versoes_logadas.dharma_ai_version`) | [V] |
| GPU/tier | `h100-x1` pedido e executado em todas as tasks | `tier`, `tier_executado`; `run_*.json` `gpu_registrada` | [V] |
| GPU física e VRAM | 1× H100 80 GB; pico de 39,5 GB no treino e 65,7–65,8 GB nas inferências | `docs/custo_computacional_lora_vs_luna_2026-12-06.md` §1 (prints do webapp) | [R] |
| Tempo | treino 16 min de execução (0,27 GPU-h); inferências de 7 a 15 min | idem | [R] |
| Modelo-base | `Qwen/Qwen3.5-2B` rev `15852e8c…`, bf16, sem quantização | `configs/finetuning_pxp.yaml` | [V] |
| Submissão | `05 submeter`/`predizer --enviar` contra a API Samsara **pelo proxy Keycloak (VPN)**, `Bearer <chave>:<grupo>`, `priority LOW`; datasets enviados **pelo webapp** (`preparar-upload`) e registrados pela API (`registrar`); saída baixada por `baixar` em ambiente com `dharma-ai`. Payloads gravados censurados (`<DHARMA_ORG>`, `<DHARMA_S3_BUCKET>`, `<DHARMA_S3_ROOT_PREFIX>`) | docstring do 05; `payload_pxp_treino.json` | [V] |
| Tasks registradas | principal: 2 smokes de treino (1 FAILED em 12-02, 1 DONE), treino `c55cf9cb`, validação/teste/TAIL × {LoRA, zero-shot} + 2 smokes de validação; sem TAIL: treino `96dd05c5`, validação, teste | `resultados/treino/` e `ablacao_sem_tail/` | [V] |

##### E.3 Inferência local

| Item | Valor | Marca |
|---|---|---|
| Máquina | Apple M4, 16 GiB (`hw.memsize` 17.179.869.184) | [V] |
| Backends | transformers + PEFT em MPS/CPU; mlx-lm (MLX bf16, q8, q4); GGUF só de reserva, sem código | [V] (docstring) |
| `~/tcc-local-inferencia/` (15 GB) | `base/` 4,3 G; `mesclado/` 4,1 G; `mlx_bf16/` 3,5 G; `mlx_q8/` 1,9 G; `mlx_q4/` 1,0 G; `adaptador_final/` 79 M; `adaptador_best/` 79 M (mtimes de 12-06, 16:59 a 18:34; pesos não abertos) | [V] |
| Saídas | `resultados/inferencia_local/` (logits JSONL por variante, energia, equivalência, comparações; `descartadas/M8_teste_interrompida_2026-12-06/`) e `resultados/predicoes/externos/` (L1, L1m, M16, M8, M4, Luna) | [V] |

---

#### F) Dados processados (`dados/processados/`)

"Manual" = trabalho do autor, não regenerável. "Regenerável" = sai do pipeline a partir dos brutos e das anotações. O git só deixa de ignorar `dados/processados/anotacoes*.csv` **no nível de cima** (`.gitignore`).

| Arquivo | Tamanho (B) | Linhas | mtime | git | Natureza | Marca |
|---|---|---|---|---|---|---|
| `anotacoes_teste_pxp.csv` (`;`) | 56.969 | 300 | 11-16 11:30 | não ignorado, **novo** | **manual** (1ª passada do teste) | [V] |
| `anotacoes_teste_pxp_reteste.csv` | 28.816 | 150 | 11-16 12:18 | não ignorado, novo | **manual** (reteste) | [V] |
| `anotacoes_teste_pxp_adjudicacao.csv` | 5.026 | 19 | 11-16 13:22 | não ignorado, novo | **manual** (adjudicação) | [V] |
| `anotacoes_treino_b2_pxp.csv` | 665.562 | 3.974 | 11-20 17:32 | não ignorado, novo | **manual** (B2 original) | [V] |
| `anotacoes_treino_b2_pxp_restante.csv` | 671.636 | 3.725 | 12-02 13:59 | não ignorado, novo | **manual** (B2 restante) | [V] |
| `anotacoes_auditoria_parte_a_pxp.csv` | 32.621 | 150 | 11-22 12:27 | não ignorado, novo | **manual** (auditoria) | [V] |
| `pool_cego/lote_01..03.csv` | 744.178 / 664.671 / 726.520 | 3.825 / 3.464 / 3.719 | 11-03 | **ignorado** | **manual** (pool anotado; origem da validação) e **fora do git** | [V] / [R] (README do diretório) |
| `pool_cego/ancoras_lote_01..03.csv` | 335 cada | 25 cada | 10-31 e 11-03 | ignorado | regenerável (seed) | [V] |
| `triagem_b2/triagem_b2_revisar_anotador*.csv`, `triagem_b2_revisar.csv`, `triagem_b2_cega_*` etc. (+ `auxiliares/*.py`, `lotes/*.txt`) | — | 1.298 em `revisar*`, 100 na cega | 12-02 | ignorado | triagem por LLM (ordem de leitura) com decisões do autor; a parte anotada é **manual** e está fora do git | [V] / [R] (ADR-0022, emenda de 12-02) |
| `produtos_limpos.parquet` | 984.712 | 29.130 | 10-06 12:11 | ignorado | regenerável (01) | [V] |
| `relatorio_limpeza.json` | 725 | — | 10-06 12:11 | ignorado | regenerável | [V] |
| `pares_teste_pxp.csv` | 18.860 | 300 | 11-04 00:01 | ignorado | regenerável (sorteio com seed) | [V] |
| `teste_pxp.parquet` | 40.257 | 290 | 11-16 13:35 | ignorado | regenerável a partir das anotações (`03 --teste`) | [V] |
| `validacao_pxp.parquet` | 327.170 | 5.906 | 12-02 14:00 | ignorado | regenerável a partir do pool anotado | [V] |
| `componentes_pxp.parquet` | 608.246 | 28.921 | 12-02 14:00 | ignorado | regenerável | [V] |
| `produtos_treino_pxp.parquet` | 1.074.255 | 12.656 | 12-02 14:00 | ignorado | regenerável | [V] |
| `pares_b2_pxp.csv` | 160.334 | 3.974 | 11-13 02:11 | ignorado | regenerável | [V] |
| `pares_treino_auto_pxp.parquet` | 1.167.591 | 14.200 | 12-02 14:00 | ignorado | regenerável (parte A) | [V] |
| `pares_tail_pxp.parquet` | 1.767.038 | 23.758 | 12-02 14:01 | ignorado | regenerável (TAIL) | [V] |
| `treino_pxp.parquet` | 3.197.875 | 39.932 | 12-02 14:01 | ignorado | regenerável; origens: tail_negativo 11.879, tail_variante 11.719, neg_tamanho 8.200, pos_ordem 2.116, pos_ruido 1.978, autor_b2 1.974, pos_unidade 1.333, pos_abreviacao 573, tail_nf 160; sem `triagem_llm_restante` | [V] |
| `treino_sintetico_pxp.parquet` (+ `_linhagem.csv` 1.139, `_manifesto.json`) | 130.543 | 1.139 | 12-01 04:06 | ignorado | **não regenerável sem nova chamada paga** (saída do Generator) | [V] / [S] |
| `treino_b2_triagem_linhagem.csv`, `treino_b2_triagem_manifesto.json` | 67.328 / 1.672 | 679 | 12-02 13:59 | ignorado | registro da triagem | [V] |
| `auditoria_parte_a_pxp_chave.csv` | 5.117 | 150 | 11-22 12:00 | ignorado | regenerável (seed 44) | [V] |
| `arquivo/treino_pxp_2026-11-22_antes_triagem_b2.parquet` | 3.157.139 | 39.034 | 11-22 12:28 | ignorado | cópia histórica | [V] |
| `plataforma/` (31 arquivos: 7 ids `tcc-em-pxp-*`, 5 ids antigos `tcc-em__pxp-*`, `saidas/` 10, `checkpoints/` 2) | — | — | 12-01 a 12-06 | ignorado | exportações e saídas baixadas | [V] |
| `plataforma_upload/` (4dcbc8f0 train 41.071; a5cd877f 40.173 obsoleto; 7aa8ce2b sem TAIL 17.313; validação 1.129, teste 290, TAIL 1.200) | — | — | 12-02 e 12-06 | ignorado | pastas para o webapp | [V] |
| `plataforma_teste/zz-tcc-teste-*` | — | 8/4/6 | 12-01 19:11 | ignorado | testes de upload | [V] |
| `dicionario_limpo.parquet`, `candidatos_blocagem.parquet`, `anotacoes_amostra_cega.csv` | — | — | — | — | **pxd**, ver bloco final | [V] |

Manifestos de exportação em `resultados/treino/`: `311d3819` e `a5cd877f` (com sintético, train 40.173), `cc5740c3` e `88d77d31` (sem sintético, train 39.034), `4dcbc8f0` (vigente, com sintético, train 41.071); `ablacao_sem_tail/` `7aa8ce2b` (train 17.313, `fonte_tail.n_excluidas` 23.758) [V].

---

#### G) Estado do git

- Branch `feat/blocagem-produto-x-produto`; HEAD `642d75b` (2026-11-16 17:08); 65 commits; **2 commits locais não enviados** (`cf8d72e`, `642d75b`); remoto `origin` por SSH (alias `github.com-personal`, repositório pessoal); ramos `main` e `feat/blocagem-e-fatia-principal`; 0 stashes [V].
- Não commitado: 33 arquivos rastreados modificados (+7.918/−1.749) e 178 arquivos novos (`--untracked-files=all`), cerca de 4,7 MiB [V].

| Diretório | Modificados | Novos | Marca |
|---|---|---|---|
| raiz | 7 (`.gitignore`, `.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`, `Makefile`, `pyproject.toml`, `uv.lock`) | 2 (`test.py`, `proposta_tcc.docx`) | [V] |
| `.claude/`, `.cursor/` | 2 | 1 + 1 (skill `maquinaria-dharma-ai`, rule `treino-dharma-ai.mdc`) | [V] |
| `configs/` | 1 | 17 | [V] |
| `dados/` | 1 (README) | 6 (as anotações) | [V] |
| `docs/` | 6 | 45 | [V] |
| `latex/` | 2 (`main.tex`, `tab_criterios_selecao_slm.tex`) | 25 (tabelas e figuras do 06) | [V] |
| `resultados/` | 0 | 39 (`resultados/treino/*.json|*.csv` do nível de cima) | [V] |
| `scripts/` | 5 | 9 | [V] |
| `specs/` | 6 | 0 | [V] |
| `tests/` | 3 | 33 | [V] |

O que um `git add -A` exporia hoje (o repositório é público, segundo os comentários do `.gitignore`):
- as 6 planilhas `anotacoes_*.csv` novas (cerca de 1,46 MB, texto do ALTA com os rótulos do autor). É a exceção intencional do `.gitignore` [V];
- `test.py` (57 B, 2026-12-01 18:44, não ignorado; **conteúdo não lido**, por regra) [V];
- `proposta_tcc.docx` (15.566 B, mtime 2026-06-16; `.docx` não ignorado) [V];
- os 39 registros de `resultados/treino/` (payloads censurados com placeholders; nenhum `s3://`, `amazonaws`, `Bearer` nem número de 12 dígitos encontrado; 1 URL pública em um registro de smoke) [V];
- `docs/plano_benchmark_gpt6_luna_2026-12-04.md`, linha 92: **host de produção da Dharma-AI** ([omitido]). É o único achado desse tipo nos arquivos novos ou modificados [V];
- o que **não** entraria: `resultados/treino/ablacao_sem_tail/` inteiro (o padrão `!resultados/treino/*.json` só vale para o nível de cima), embora o registro `…_sem_tail.json` aponte para esses caminhos; `resultados/predicoes/`, `resultados/inferencia_local/`, `resultados/baseline_llm/`, `resultados/metricas/`; `pool_cego/` e `triagem_b2/` (trabalho manual) [V].
- `.gitignore` relevante: `dados/processados/*` e `dados/brutos/*` ignorados, com a exceção `!dados/processados/anotacoes*.csv`; `resultados/*` ignorado, com exceção para `resultados/treino/*.csv|*.json`; `.env*`; `dharma-ai/`, `apoio-dharma/`, `samsara-api/`, `poc-template/`, `invoice-data-normalizer/` ignorados; `*.pdf` ignorado (exceto `docs/parecer/*.pdf`) [V].

---


---

## 7. Livro de resultados

#### 0. Linha do tempo da geração dos resultados

| Fase | Data | O que foi feito | Evidência | Decisão (quem) | Números | Marca |
|---|---|---|---|---|---|---|
| EDA | 2026-10-31 19:26 (mtime) | 02 gerou métricas e tabelas/figuras de EDA | `resultados/metricas/{estatisticas_descritivas,vocabulario,taxonomia_ruido,...}.csv`; `tab_vocabulario.tex` etc. | — | 29.130 registros, 10.031 tipos | [V] |
| Pool cego p×p | 2026-11-03 16:18 a 18:21 (mtime lotes; timestamps na planilha) | 3 lotes do pool cego anotados | `dados/processados/pool_cego/lote_0{1,2,3}.csv` | autor | 11.008 linhas | [V] |
| Kappa reteste | 2026-11-16 12:25 (mtime) | Kappa intra-anotador, intervalo 0,65 h | `resultados/metricas/kappa_reteste_pxp.csv` | autor (desvio declarado) | κ3 0,8125; κ2 0,8955; n 150/134 | [V] |
| Teste final | 2026-11-16 13:35 (mtime) | 290 pares finais (300 sorteados, 10 incerto fora, 9 adjudicados) | `resultados/metricas/teste_pxp_resumo.csv`, `dados/processados/teste_pxp.parquet` | autor (ADR-0018) | 142 match / 148 não | [V] |
| Baselines lexicais p×p | 2026-11-16 16:11–16:49 (mtime) | limiares e métricas dos 4 lexicais; TAIL lexical | `limiares_pxp.csv`, `baselines_pxp_*.csv`, `tail_benchmark_*.csv` | — | idênticos aos números de 06/12 | [V] |
| Auditoria parte A | 2026-11-22 12:26/12:28 (mtime) | 150 pares auto-rotulados conferidos; 1ª passada 99/100 positivos, 2ª 100/100 | `auditoria_parte_a_pxp*.csv` | autor | 1 discordância (`pos_ordem`, `315dc44c2f07`) na 1ª passada | [V] |
| Partição, blocagem p×p, treino | 2026-12-02 14:00–14:01 (mtime) | particao, vazamento, recall blocagem p×p, resumo do treino | `particao_pxp.csv`, `vazamento_residual_pxp.csv`, `recall_blocagem_pxp.csv`, `treino_pxp_resumo.csv` | — | 5.929 linhas do pool na validação; 39.932 pares sem sintéticos | [V] |
| Smoke de treino FALHOU | 2026-12-02 17:51–17:58 BRT (registro, UTC 20:51–20:58) | status FAILED durante carga de pesos | `resultados/treino/execucao_pxp_treino-smoke_9b9893c1-….json` | — | 7,0 min | [V] |
| Smoke de treino OK | 2026-12-02 20:04–20:11 BRT | DONE | `execucao_pxp_treino-smoke_313df968-….json` | — | 7,3 min | [V] |
| Smoke inferência validação LoRA | 2026-12-02 20:15 a 21:36 BRT | DONE, 80,3 min do envio ao fim (outlier) | `execucao_pxp_validacao-lora-smoke-r1_a8af331e-….json` | — | 1.129 linhas | [V] |
| Treino principal | 2026-12-03 01:35–01:56 BRT | SFT LoRA r16, 2 épocas, seed 42, h100-x1 | `execucao_pxp_treino_c55cf9cb-….json`, `run_pxp_c55cf9cb-….json` | — | 41.071/5.906; 2.568 passos; melhor ckpt 1.400 | [V] |
| Inferência validação LoRA | 2026-12-03 01:58–02:15 BRT | 64 amostras/par | `execucao_pxp_validacao-lora-r1_ac451718-….json` | — | 1.129 | [V] |
| Limiar LoRA congelado | 2026-12-03 16:09 (mtime) | antes do envio do teste (16:21 BRT) | `resultados/treino/limiar_pxp_cross_encoder_lora.csv` | — | 0,890625 | [V] |
| Teste e TAIL LoRA | 2026-12-03 16:21–16:39 BRT | inferência sem rótulo | `execucao_pxp_teste-lora-r1_0f317924-…`, `execucao_pxp_tail-benchmark-lora-r1_4a435c0b-…` | — | 290 / 1.200 | [V] |
| Zero-shot val/teste/TAIL | 2026-12-03 16:53–17:29 BRT; limiar ZS 17:11 antes do teste (17:12) | — | `execucao_pxp_*zero-shot-r1_*.json`, `limiar_pxp_llama_zero_shot.csv` | — | limiar 0,671875 | [V] |
| Luna | 2026-12-06 12:45 (piloto) → 12:52 (congelamento) → 13:48 (importação) | 870 chamadas | `resultados/treino/importacao_pxp_teste_gpt_6_luna.json`, `configs/congelamento_baseline_externo_pxp_gpt_6_luna.json` | autor (pré-registro, limiar a priori) | US$ 0,106 inferido | [V] |
| Ablação sem TAIL | 2026-12-06 15:07–16:01 BRT; limiar 15:48 antes do teste (15:52) | treino, validação, teste | `resultados/treino/ablacao_sem_tail/*` | autor (pré-registro) | 17.313; 1.084 passos; ckpt 400 | [V] |
| Exportação 06 | 2026-12-06 16:05 (mtime) | 31 artefatos; pxd "ausente"; `sem_sintetico` ausente | `resultados/relatorios/exportacao_06.json` | — | 7 métodos | [V] |
| main.tex | 2026-12-06 16:08 (mtime) | Resultados (T19) escritos | `latex/tcc_artigo/main.tex` | autor pediu | — | [V] |
| Inferência local | 2026-12-06 23:02–23:10 (mtime) | L0/L1/L1m/M16/M8/M4 no Mac | `resultados/inferencia_local/*` | autor | ausente do main.tex | [V] |

---

#### A) Livro de resultados

Arredondamento como no texto (3 casas); valor do arquivo entre parênteses quando difere. "Texto" = linha do `main.tex`. Marca [V] em todas as linhas salvo indicação.

##### A.1 Dados (treino, validação, teste, partição, vazamento, kappa)

| Grupo | Métrica | Método/variante | Valor | IC 95% | n | Arquivo de origem (coluna/linha) | Trecho do main.tex | Marca |
|---|---|---|---|---|---|---|---|---|
| dados | pares de treino (total) | principal | 41.071 | — | — | `resultados/treino/manifesto_exportacao_pxp.json` (`datasets…train.linhas`); `execucao_pxp_treino_c55cf9cb-….json` | l.431 "41.071 pares" | [V] |
| dados | treino por rótulo | principal | 20.097 match / 20.974 não | — | — | manifesto `contagens.treino_por_rotulo` | l.431 | [V] |
| dados | treino por origem | principal | autor_b2 1.974 (1.079 m / 895 n); neg_tamanho 8.200; pos_abreviacao 573; pos_ordem 2.116; pos_ruido 1.978; pos_unidade 1.333; tail_negativo 11.879; tail_nf 160; tail_variante 11.719; sintetico_gerador 1.139 | — | — | `resultados/metricas/treino_pxp_resumo.csv` (sem sintéticos, soma 39.932) + manifesto (com sintéticos) | l.431 (1.974; 1.139; "restante" = 14.200 = 8.200 + 6.000) | [V] |
| dados | fração TAIL no treino | principal | 23.758 / 41.071 = 57,8% (0,5785) | — | — | `pares_tail_pxp_resumo.csv` (11.719+160+11.879) | l.431, l.477, l.508 | [V] |
| dados | treino sem TAIL | sem_tail | 17.313 (8.218 m / 9.095 n) | — | — | `resultados/treino/ablacao_sem_tail/manifesto_exportacao_pxp.json` | l.477 | [V] |
| dados | negativos só-tamanho no sem_tail | sem_tail | 8.200 / 9.095 = 90,2% (0,9016) | — | — | manifesto sem_tail | l.481 | [V] |
| dados | validação de treino (SFT) | — | 5.906 (25 match / 5.881 não) | — | — | `dados/processados/validacao_pxp.parquet` (contado: 5.906 linhas); manifesto `validacao_por_rotulo` | l.431 "5.906 pares, dos quais 25 positivos" | [V] |
| dados | validação dentro / fora da blocagem | — | 1.129 (24 match) / 4.777 (1 match) | — | — | `resultados/treino/limiar_pxp_cross_encoder_lora.csv` (`n_pares`, `n_match`, `n_fora_da_blocagem`, `n_match_fora_da_blocagem`) | l.431 (1.129), l.441/l.481/l.549 (24) | [V] |
| dados | validação por estrato | — | [0,0;0,5) 1.000 (7 m); [0,5;0,7) 70 (10); [0,7;0,9) 10 (4); [0,9;1] 3 (2); dígito div. 45 (0); idêntico 1 (1) | — | 1.129 | `resultados/metricas/validacao_pxp_por_estrato.csv` | l.490 ("7 em 1.000"); tabela | [V] |
| dados | população da blocagem (N_h) | — | 342.588; 41.773; 14.451; 2.519; 26.611; 789; total 428.731 | — | — | `validacao_pxp_por_estrato.csv` (`populacao`); `tab_composicao_teste_pxp.tex` | l.490 (80% abaixo de 0,50: 0,799); l.550 (28 pares = 90%: 0,8965) | [V] |
| dados | teste: composição | — | 300 sorteados; 10 incerto excluídos (6/3/1); 290 finais; 142 match; 9 adjudicados (4/4/1) | — | 290 | `resultados/metricas/teste_pxp_resumo.csv`; `dados/processados/teste_pxp.parquet` (`fonte_rotulo`: 281 primeira passada, 9 adjudicação) | l.551, l.516 | [V] |
| dados | teste por estrato | — | [0,0;0,5) 8 (0 m); [0,5;0,7) 20 (1); [0,7;0,9) 94 (41); [0,9;1] 97 (88); dígito div. 59 (0); idêntico 12 (12) | — | 290 | `teste_pxp_resumo.csv` | l.453 (41; 59; 88 de 97), l.550 (28) | [V] |
| dados | partição por produto | — | treino 12.656 prod. (43,8%, 8.682 comp.); validação 9.953 (34,4%, 3.650); teste 6.312 (21,8%, 175 comp., maior 452) | — | 28.921 | `resultados/metricas/particao_pxp.csv` | ausente do texto | [V] |
| dados | vazamento residual (τ=0,7) | — | 23 de 81 positivos do pool separados entre partições = 28,4% | — | 81 | `resultados/metricas/vazamento_residual_pxp.csv` | ausente do texto | [V] |
| dados | linhas do pool na validação | — | 5.929 (25 match, 21 incerto) | — | — | `vazamento_residual_pxp.csv` (`n_pares_validacao`) | ausente (texto usa 5.906; ver B.1) | [V] |
| dados | Kappa reteste | p×p | κ3 0,8125 (tabela 0,812); κ2 0,8955 (0,896); concordância 89,3% / 94,8% | — | 150 / 134 | `resultados/metricas/kappa_reteste_pxp.csv` | só na tabela (l.289); intervalo 0,65 h (tabela 0,7) | [V] |
| dados | auditoria parte A | auto-rótulos | positivos 100/100 (IC 0,964–1,000) na 2ª passada, 99/100 na 1ª; neg_tamanho 50/50 | IC Wilson [S: método não conferido] | 150 | `auditoria_parte_a_pxp.csv`, `_1a_passada.csv` | ausente do texto | [V] |
| dados | pares TAIL de treino | — | variante 11.719; nf 694 após filtro, 160 positivos; negativos 11.879; 0 grupos excluídos do benchmark | — | — | `resultados/metricas/pares_tail_pxp_resumo.csv` | l.477 (23.758) | [V] |
| dados | taxa de positivos por faixa (pool) | — | 1.479 pares, 76 match, 24 incerto; taxa 5,2%; 586 dígito divergente, 0 match | — | 1.479 | `taxas_positivos_por_faixa_pxp.csv` (mtime 2026-11-03 18:28) | ausente do texto | [V] |

##### A.2 Blocagem produto × produto

| Grupo | Métrica | Método/variante | Valor | IC 95% | n | Arquivo | Trecho do main.tex | Marca |
|---|---|---|---|---|---|---|---|---|
| blocagem p×p | recall por par, k=20 (congelado) | TF-IDF | 0,938 (76/81) | — | 81 pos., 33 âncoras | `resultados/metricas/recall_blocagem_pxp.csv` (linha tfidf,20) | ausente; l.333 diz "medição … etapa em execução" (defasado) | [V] |
| blocagem p×p | recall por âncora, k=20 | TF-IDF | 0,970 (32/33) | — | 33 | idem | ausente | [V] |
| blocagem p×p | recall k=1/5/10/50/100 | TF-IDF | 0,321 / 0,741 / 0,926 / 0,963 / 1,000 | — | 81 | idem | ausente | [V] |
| blocagem p×p | recall k=1/5/10/20/50/100 | BM25 | 0,309 / 0,802 / 0,926 / 0,951 / 0,975 / 0,988 | — | 81 | idem | ausente | [V] |
| blocagem p×p | âncoras | — | 75 sorteadas e concluídas; 42 sem positivo; 37 pares incerto | — | — | idem | ausente | [V] |
| blocagem p×p | config congelada | — | TF-IDF, k=20, n-gramas [3,5], τ_partição 0,7, n_teste 300 | — | — | `configs/blocagem_pxp.yaml` | ausente | [V] |

##### A.3 Validação (limiar, F1, PR-AUC), dentro da blocagem (1.129 pares, 24 positivos)

| Grupo | Métrica | Método | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| validação | limiar ponderado | Cross-Encoder | 0,891 (0,890625 = 57/64) | 0,531–1,000 | 1.129 | `resultados/treino/limiar_pxp_cross_encoder_lora.csv` | l.441 | [V] |
| validação | F1 / P / R ponderados | Cross-Encoder | 0,776 / 0,732 / 0,825 | — | 1.129 | idem | l.441 (F1) | [V] |
| validação | PR-AUC | Cross-Encoder | 0,704 | 0,486–0,909 | 1.129 | idem | l.441 | [V] |
| validação | limiar sem pesos / F1 sem pesos | Cross-Encoder | 0,531 / 0,737 | — | — | idem | l.441 | [V] |
| validação | scores distintos / maior empate | Cross-Encoder | 31 / 1.025 (em 0,0) | — | — | idem; `importacao_pxp_validacao_cross_encoder_lora.json` | ausente (texto fala só do teste) | [V] |
| validação | limiar / F1 / PR-AUC | Qwen zero-shot | 0,672 (0,671875) / 0,297 / 0,242 (IC PR-AUC 0,126–0,440) | limiar 0,547–0,781 | 1.129 | `resultados/treino/limiar_pxp_llama_zero_shot.csv` | l.441 | [V] |
| validação | limiar / F1 / PR-AUC | TF-IDF | 0,646 / 0,505 / 0,398 (0,269–0,573) | limiar 0,646–0,922 | 1.129 | `resultados/metricas/limiares_pxp.csv` | l.441 faixas | [V] |
| validação | limiar / F1 / PR-AUC | BM25 | 21,817 / 0,511 / 0,444 (0,255–0,684) | limiar 19,28–28,58 | 1.129 | idem | l.441 ("0,255 a 0,684") | [V] |
| validação | limiar / F1 / PR-AUC | Levenshtein | 0,692 / 0,270 / 0,259 (0,144–0,412) | — | 1.129 | idem | l.441 ("0,270"; "0,259") | [V] |
| validação | limiar / F1 / PR-AUC | Jaccard | 0,556 / 0,472 / 0,323 (0,221–0,496) | — | 1.129 | idem | l.441 | [V] |
| validação | limiar / F1 / PR-AUC | sem_tail | 0,906 (0,90625) / 0,767 / 0,690 (0,460–0,917) | limiar 0,484–1,000 | 1.129 | `resultados/treino/ablacao_sem_tail/limiar_pxp_cross_encoder_lora.csv` | l.477 (0,906), l.481 (0,767) | [V] |

##### A.4 Teste (290 pares, ponderado, com adjudicação salvo indicação)

| Grupo | Métrica | Método | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| teste | F1 / P / R ponderados | Cross-Encoder | 0,846 / 0,788 / 0,913 | F1 0,678–0,957; P 0,545–0,974; R 0,836–0,970 | 290 | `resultados/metricas/avaliacao_pxp_ponderado.csv` (com_adjudicacao, todos_os_estratos) | l.451, l.550 | [V] |
| teste | bruto TP/FP/FN/TN; P bruta | Cross-Encoder | 133/9/9/139; 0,937 | — | 290 | idem | l.498 (9 FP, 9 FN), l.550 (133 de 142 = 0,94) | [V] |
| teste | F1 / P / R | Qwen zero-shot | 0,477 / 0,670 / 0,370; bruto 36/1/106/147 | F1 0,228–0,701 | 290 | idem | l.451 | [V] |
| teste | F1 / P / R | GPT-6 Luna | 0,845 (0,8445) / 0,776 / 0,926; bruto 134/9/8/139 | F1 0,679–0,955 | 290 | idem | l.451 | [V] |
| teste | F1 | TF-IDF / BM25 / Levenshtein / Jaccard | 0,478 / 0,475 / 0,447 / 0,427 | sup. 0,588 / 0,609 / 0,626 / 0,552 | 290 | idem (iguais a `baselines_pxp_ponderado.csv` de 16/11) | l.451 ("0,427 a 0,478", "no máximo 0,626") | [V] |
| teste sens. | F1 sem adjudicação | Cross-Encoder | 0,845 (0,8453) | 0,682–0,955 | 281 | idem (sem_adjudicacao) | l.451 ("entre 0,845 e 0,846") | [V] |
| teste sens. | F1 score ≥ 0,5 com / sem adj. | Cross-Encoder | 0,846 / 0,845 | 0,679–0,956 / 0,681–0,955 | 282 / 273 | idem (score_minimo_0_5) | l.451 | [V] |
| teste sens. | F1 sem adj. | Luna / ZS / TF-IDF | 0,856 / 0,477 / 0,484 | — | 281 | idem | só na tabela | [V] |
| teste estrato | F1 [0,7;0,9) | CE / TF-IDF / Luna / ZS | 0,875 / 0,607 / 0,867 / 0,255 | — | 94 | `resultados/metricas/avaliacao_pxp_por_estrato.csv` | l.453 (0,875 vs 0,607) | [V] |
| teste estrato | FP TF-IDF em [0,7;0,9) | TF-IDF | 53 FP, 41 TP | — | 94 | idem | l.453 | [V] |
| teste estrato | erros em dígito divergente | CE 0; TF-IDF 13; BM25 6; Lev. 7; Jaccard 5 | — | — | 59 | idem | l.453 ("de 5 a 13") | [V] |
| teste estrato | F1 [0,9;1] | CE / TF-IDF | 0,960 / 0,951 | — | 97 (88 pos.) | idem | l.453 | [V] |
| teste estrato | recall ZS | [0,7;0,9) / [0,9;1] | 0,146 / 0,193 | — | 94 / 97 | idem | l.451 | [V] |
| teste estrato | FP do CE por estrato | CE | [0,9;1] 4; [0,7;0,9) 4; [0,5;0,7) 1 | — | — | idem | l.550 | [V] |
| teste | massa ponderada de FP | CE | 2.807,46; o FP de [0,5;0,7) pesa 2.088,65 (= 41.773/20) → 74,4% | — | — | `avaliacao_pxp_ponderado.csv` (`fp`) + pesos 1/`prob_inclusao` em `teste_pxp.parquet` | l.550 "cerca de 74%" | [V] |
| teste | scores distintos / maior empate | CE | 31 / 130 (em 1,0) | — | 290 | `resultados/predicoes/produto_produto_teste_cross_encoder_lora.parquet`; `importacao_pxp_teste_cross_encoder_lora.json` | l.557 | [V] |
| teste | scores distintos | Luna / ZS / sem_tail | 4 (maior empate 145) / 47 / 34 (116) | — | 290 | predições e `importacao_pxp_teste_gpt_6_luna.json` | l.516 (Luna: 4 valores) | [V] |

##### A.5 McNemar e ΔF1 (ΔF1 = referência − comparado)

| Grupo | Métrica | Comparação | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| McNemar | b/c, p; ΔF1 | CE × Qwen ZS | 98/9, p<0,001; 0,369 | 0,212–0,594 | 290 | `resultados/metricas/avaliacao_pxp_mcnemar.csv` | l.465 | [V] |
| McNemar | b/c, p; ΔF1 | CE × TF-IDF | 70/10, p<0,001; 0,368 | 0,156–0,537 | 290 | idem | l.465 ("0,368 a 0,419") | [V] |
| McNemar | b/c, p; ΔF1 | CE × BM25 | 62/10; 0,371 | 0,139–0,555 | 290 | idem | l.465 | [V] |
| McNemar | b/c, p; ΔF1 | CE × Levenshtein | 97/7; 0,399 | 0,205–0,610 | 290 | idem | l.465 | [V] |
| McNemar | b/c, p; ΔF1 | CE × Jaccard | 57/8; 0,419 | 0,193–0,587 | 290 | idem | l.465 | [V] |
| McNemar | b/c, p; ΔF1 | CE × Luna | 7/8, p=1,000; 0,002 (0,0015) | −0,041–0,045 | 290 | idem | l.467 | [V] |
| McNemar | b/c, p; ΔF1 | CE × Luna, sem adj. | 5/8, p=0,581; −0,011 | −0,052–0,028 | 281 | idem | l.467 | [V] |
| McNemar | erros conjuntos | CE e Luna | 10 pares (CE erra 18, Luna 17) | — | 290 | recalculado de `teste_pxp.parquet` + predições | l.467 | [V] |
| McNemar | b/c, p; ΔF1 | Luna × Qwen ZS | 98/8, p<0,001; 0,368 | 0,212–0,588 | 290 | `avaliacao_pxp_mcnemar_luna_zero_shot.csv` | l.467 | [V] |
| McNemar | b/c, ΔF1 sem adj. | Luna × ZS | 97/7; 0,380 | 0,224–0,599 | 281 | idem | só tabela | [V] |
| McNemar estrato | b/c CE × ZS | [0,7;0,9) 30/5; [0,9;1] 68/4 | — | — | 290 | `avaliacao_pxp_mcnemar_por_estrato.csv` | só tabela | [V] |
| McNemar estrato | b/c CE × Luna | [0,7;0,9) 6/5; [0,9;1] 1/3 | — | — | 290 | idem | só tabela | [V] |

##### A.6 Ablação sem TAIL

| Grupo | Métrica | Variante | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| ablação | F1 ponderado | sem_tail, com adj. | 0,896 | 0,824–0,946 | 290 | `resultados/metricas/avaliacao_pxp_ablacao.csv` | l.479 | [V] |
| ablação | ΔF1 vs principal; b/c; p | sem_tail, com adj. | +0,050; 8/10; 0,815 | −0,070–0,204 | 290 | idem | l.479, l.481, l.554 | [V] |
| ablação | F1; ΔF1; b/c; p | sem_tail, sem adj. | 0,908 (0,840–0,955); +0,062 (−0,053–0,216); 8/8; 1,000 | — | 281 | idem | l.479 (ΔF1 e p; F1 0,908 ausente) | [V] |
| ablação | treino: passos; melhor ckpt; eval_loss mín. | sem_tail | 1.084; 400; 0,0043 (0,004278) | — | — | `resultados/treino/ablacao_sem_tail/run_pxp_96dd05c5-….json`, `curvas_pxp_96dd05c5-….csv` | l.477 | [V] |
| ablação | pico eval_loss | sem_tail | passo 600: 0,01064 = 2,49× mínimo; passo 800: 0,00441 | — | — | curvas sem_tail | l.477 | [V] |
| ablação | eval_loss final | sem_tail | 0,00621 (passo 1.084) | — | — | curvas | ausente | [V] |

##### A.7 Pipeline progressivo (gate TF-IDF; com adj.)

| Grupo | Métrica | Limiar do gate | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| pipeline | fração resolvida pond.; precisão gate; ΔF1 | 0,90 | 0,8% (0,0077); 0,929; −0,001 (−0,0008) | ΔF1 −0,007–0,005 | 290 (109 resolvidos) | `resultados/metricas/avaliacao_pxp_pipeline.csv` | l.490 | [V] |
| pipeline | idem | 0,70 | 4,1%; 0,528; −0,160 (−0,1595) | ΔF1 −0,257–−0,087 | 290 (203) | idem | l.490 | [V] |
| pipeline | idem | 0,50 | 13,9%; 0,193; −0,523 | ΔF1 −0,660–−0,376 | 290 (223) | idem | l.490 | [V] |
| pipeline | sem adj., 0,90 | — | ΔF1 +0,002 (−0,003–0,008) | — | 281 | idem | ausente | [V] |

##### A.8 Erros (heurística automática)

| Grupo | Métrica | Método | Valor | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|
| erros | FP/FN por categoria | CE | FP: 0 unidade, 0 abreviação, 9 outro; FN: 9 outro | 18 | `resultados/metricas/avaliacao_pxp_erros.csv` | l.498 | [V] |
| erros | FP/FN por categoria | TF-IDF | FP: 13 unidade, 3 abreviação, 61 outro; FN: 1 outro | 78 | idem | l.498 (13 e 3) | [V] |
| erros | exemplos | CE | vinho Cabernet × Gran Reserva (FP); Kiwi Sungold Embalado × Zespri (FN) | — | `tab_exemplos_erros_pxp.tex` | l.498 | [V] |

##### A.9 Benchmark TAIL (exploratório; 1.200 pares, 30 positivos)

| Grupo | Métrica | Método | Valor | IC 95% | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|
| TAIL | F1 / R / PR-AUC | CE | 0,318 / 0,233 (7/30) / 0,434 | F1 0,129–0,485; PR-AUC 0,263–0,635 | `resultados/metricas/avaliacao_tail_metricas.csv` | l.508 | [V] |
| TAIL | F1 / PR-AUC | Qwen ZS | 0,408 / 0,406 | F1 0,182–0,591 | idem | l.508 (só F1) | [V] |
| TAIL | F1 / PR-AUC | TF-IDF / BM25 / Lev. / Jaccard | 0,516/0,527; 0,296/0,503; 0,371/0,429; 0,543/0,572 | — | idem | l.508 | [V] |
| TAIL | F1 | Gemini / GPT / DeepSeek (predições da TAIL) | 0,784 (0,625–0,895) / 0,448 / 0,444 | — | idem | l.508 | [V] |
| TAIL | F1 | tfidf_palavra / tfidf_caractere (TAIL) | 0,597 / 0,567 | — | idem | ausente (só "os dois TF-IDF") | [V] |
| TAIL | McNemar CE × Gemini | — | 4/23, p=3,1e-4; ΔF1 −0,466 (−0,702–−0,216) | — | `avaliacao_tail_mcnemar.csv` | l.508 | [V] |
| TAIL | CE × GPT / DeepSeek | — | ΔF1 −0,130 (−0,371–0,105), p 0,86 / −0,126 (−0,372–0,127), p 0,17 | — | idem | l.508 | [V] |
| TAIL | CE × tfidf_palavra / caractere | — | ΔF1 −0,279 (−0,512–−0,043), p 0,73 / −0,249 (−0,464–−0,030), p 1,00 | — | idem | l.508 | [V] |
| TAIL | F1 sem pares de sufixo | CE | 0,267 (0,067–0,462), 19 positivos | — | `avaliacao_tail_metricas.csv` | l.508 | [V] |
| TAIL | arquivos antigos | lexicais e TAIL | idênticos aos de 06/12 | — | `tail_benchmark_metricas.csv`, `tail_benchmark_mcnemar.csv` (16/11) | — | [V] |

##### A.10 GPT-6 Luna (referência externa)

| Grupo | Métrica | Valor | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|
| Luna | versão; chamadas; HTTP 200; erros | `gpt-6-luna-2026-09-22`; 870; 870; 0 | `resultados/treino/importacao_pxp_teste_gpt_6_luna.json` | l.516 | [V] |
| Luna | tokens médios entrada/saída/raciocínio | 86,82 / 4,0 / 0,0 → totais 75.534 / 3.480 | idem (× 870) | l.538 | [V] |
| Luna | custo inferido | US$ 0,1061 (preços 1,10/6,60 por 1M de `configs/baseline_llm_luna.yaml` e `configs/lote_final_sintetico_pxp.yaml`, `precos_inferidos_por_1m`) | idem `custo_inferido_usd` | l.518, l.534, l.541 | [V] arquivo; preço é inferido, não oficial [R] |
| Luna | custo por par | 0,106/290 = US$ 0,00037 | calculado | l.541 "US$ 0,0004" | [V] |
| Luna | latência média | 1,45 s/chamada | idem | ausente | [V] |
| Luna | chamadas brutas | 871 linhas (`chamadas_teste.jsonl`), 30 piloto, 4 mínima | `resultados/baseline_llm/*.jsonl` | ausente | [V] |

##### A.11 Treino (passos, loss), execução e custo

| Grupo | Métrica | Variante | Valor | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|
| treino | passos totais; épocas | principal | 2.568 (1.284/época); 2 | `resultados/treino/run_pxp_c55cf9cb-….json` | l.433 | [V] |
| treino | eval_loss mínimo; passo; ckpt | principal | 0,0037 (0,0036939); 1.400; checkpoint-1400 | run json; `curvas_pxp_c55cf9cb-….csv` (Loss/val) | l.433; `tab_execucao_treino_pxp.tex` | [V] |
| treino | pico eval_loss | principal | passo 1.600: 0,02238 = 6,06× mínimo; próximos: 0,00519 (1.800) | curvas | l.433 "cerca de seis vezes" | [V] |
| treino | série completa eval_loss | principal | 200: 0,01466; 400: 0,01234; 600: 0,00431; 800: 0,01086; 1.000: 0,00987; 1.200: 0,00776; 1.400: 0,00369; 1.600: 0,02238; 1.800: 0,00519; 2.000: 0,00602; 2.200: 0,00537; 2.400: 0,00577; 2.568: 0,00412 | curvas | ausente | [V] |
| treino | hiperparâmetros | principal | LoRA r16, α32, dropout 0,05, 10 módulos-alvo; lr 2e-4 linear, warmup 50; batch 32/64; max_length 256; bf16; seed/data_seed 42; eval/save 200; load_best_model_at_end | `execucao_pxp_treino_c55cf9cb-….json` (`payload_censurado`) | l.431 e tabela (parcial) | [V] |
| treino | modelo-base; revisão | — | Qwen/Qwen3.5-2B; 15852e8c… | idem | l.304 | [V] |
| treino | tier; versão biblioteca | — | h100-x1; v0.5.9+unknown | idem | l.318, l.560 | [V] |
| tempo | envio→fim (inclui fila e fechamento) | treino principal | 20,5 min | idem (`enviado_em`/`terminou_em`) | l.431 "20 minutos contando a fila" | [V] |
| tempo | execução, fila, VRAM pico, util. GPU | treino principal | 16 min; 3 min; 39,5 GB; 44% | só `docs/custo_computacional_lora_vs_luna_2026-12-06.md` (prints do webapp) | l.318, l.431, tabela custo | [R] |
| tempo | execução (webapp) | val / teste / TAIL LoRA | 15 / 7 / 15 min; util. 10% / 4% / 11%; VRAM 65,7–65,8 GB | idem (doc) | tabela custo; l.541 | [R] |
| tempo | envio→fim (registro) | val / teste / TAIL LoRA | 16,9 / 10,6 / 18,2 min | `execucao_pxp_{validacao,teste,tail-benchmark}-lora-r1_*.json` | coerente com fila+execução | [V] |
| tempo | envio→fim | ZS val / teste / TAIL | 16,4 / 9,5 / 16,6 min | `execucao_pxp_*zero-shot-r1_*.json` | ausente | [V] |
| tempo | envio→fim | sem_tail treino / val / teste | 11,7 / 16,3 / 9,3 min | `ablacao_sem_tail/execucao_*.json` | l.477 "cerca de dez minutos" [R doc] | [V] |
| custo | GPU-h e US$ (lista GCP) | ver B.2 | treino 0,27 h → 1,28–2,95; val 0,25 → 1,20–2,77; teste 0,12 → 0,56–1,29; TAIL 0,25 → 1,20–2,77; cadeia 0,63 → 3,03–7,00 | recalculado: min/60 × {4,79; 11,06} | l.529–533 | aritmética [V]; insumos [R] |

##### A.12 Inferência local (Mac M4) — ausente do main.tex

| Grupo | Métrica | Variante | Valor | IC 95% | n | Arquivo | Trecho | Marca |
|---|---|---|---|---|---|---|---|---|
| local H1 | equivalência L1 × L0 (teste) | L1 | aceita_h1 True; 1 decisão trocada (IC99 esperado 0–4); Pearson 0,9997; Spearman 0,922; dif. média 0,0047, máx. 0,087; massa A/B mín. 0,9989 | — | 290 | `resultados/inferencia_local/equivalencia_teste_L1.json` | ausente | [V] |
| local H1 | idem validação | L1 | aceita_h1 True; 2 decisões (IC99 0–2); Pearson 0,998; Spearman 0,494; dif. máx. 0,164 | — | 1.129 | `equivalencia_validacao_L1.json` | ausente | [V] |
| local | F1 ponderado | L0 / L1 / L1m / M16 / M8 / M4 / Luna | 0,846 / 0,847 / 0,847 / 0,847 / 0,841 / 0,826 / 0,845 | L1 0,679–0,958 | 290 | `comparacao_teste_completa.csv` | ausente | [V] |
| local H2 | ΔF1 vs L1; decisões trocadas; McNemar p | M8 | −0,006 (−0,021–0,000); 2; 0,5; h2_aceitavel True | — | 290 | idem | ausente | [V] |
| local H2 | idem | M4 | −0,022 (−0,050–−0,005); 5; 0,0625; h2_aceitavel False | — | 290 | idem | ausente | [V] |
| local H2 | idem | L1m, M16 | 0,000; 0 trocas; True | — | 290 | idem | ausente | [V] |
| local recursos | tempo total; s/par; pares/s; memória pico | L1 | 66,5 s; 0,229; 4,36; 5,04 GB | — | 290 | `recursos_teste.csv`; `energia/energia_teste_L1.json` | ausente | [V] |
| local recursos | idem | M16 / M8 / M4 | 55,2/54,9/55,1 s; 0,19 s/par; 5,25–5,28 pares/s; 3,98 / 2,30 / 1,36 GB | — | 290 | idem | ausente | [V] |
| local energia | potência total; Wh/par | L1 / M16 / M8 / M4 | 11,79 W, 0,00074 / 17,14 W, 0,00090 / 17,42 W, 0,00091 / 16,79 W, 0,00088 | — | 290 | `energia/energia_teste_*.json` | ausente; sem custo em dólar (decisão do autor [R]) | [V] |
| local validação | decisões trocadas vs L1 | L1m/M16/M8/M4 | 0/0/0/4; dif. máx. M4 0,711 | — | 1.129 | `variantes_vs_L1_validacao.json` | ausente | [V] |
| local fumaça | controle negativo | adaptador "best" × "final" | `revisions/best/` contém o checkpoint-200, não o melhor; o "final" (`weights/`) é o checkpoint-1400 | — | 122 | `fumaca/resumo_*.json` + doc | ausente | [V] arquivos / [R] interpretação |
| local descartada | M8 interrompida | M8 | arquivada | — | — | `descartadas/M8_teste_interrompida_2026-12-06/` | — | [V] |

---


---

## 8. Auditoria de coerência

Cada item traz uma **proposta de correção, não aplicada**. Os detalhes por fonte (listas completas de cada leitura) vêm depois da tabela consolidada.

### 8.1 Tabela consolidada

| # | Tipo | Achado | Evidência | Proposta de correção (não aplicada) | Quem | Marca |
|---|---|---|---|---|---|---|
| 1 | Segurança | `test.py` na raiz, não rastreado e **não ignorado**, contém uma string de 43 caracteres com aparência de chave; um `git add .` a publicaria no repositório público | `git status`, `git check-ignore`; conteúdo não reproduzido | Autor confere se é credencial (comando que só imprime True/False, dado no chat de 06/12); apagar o arquivo; rotacionar se for real | autor | [V] |
| 2 | Segurança | O conteúdo do `.env` (chave do Azure) entrou no contexto de uma sessão de 12-06 e está na transcrição em disco; `pendencias_autor.md` l.164 ainda diz que a chave "nunca foi lida" | `docs/registro_sessoes_luna_semtail_2026-12-06.md` §4.3 | Rotacionar a chave; corrigir a frase das pendências | autor | [R] |
| 3 | Git | Último commit 2026-11-16; 33 modificados + 140 não rastreados; `d88b755` **foi ao remoto público** em 16/11 13:46 (as retomadas e B5 dizem que nada foi enviado); `cf8d72e` e `642d75b` só locais | reflog; `git status` | Commit seletivo por caminho (nunca `git add -A`); corrigir B5 | autor | [V] |
| 4 | Git | `dados/processados/anotacoes*.csv` é exceção do `.gitignore` (entraria num `git add -A`); `resultados/` é ignorado, então toda a evidência de execução só existe no disco; `configs/template_prompt_pxp.yaml`, cujo sha três pré-registros fixam, está não rastreado | `.gitignore`; `git status` | Decidir B1/B3 (backup remoto privado); incluir `template_prompt_pxp.yaml` e os registros de congelamento no commit; backup de `resultados/` | autor | [V] |
| 5 | Proposta | A "proposta v3 aprovada" só existe no commit `9bb66d5` (2026-09-17); o `main.tex` foi reescrito no lugar (`dea0757`, 31/10) e não há tag `proposta-v3`; `proposta_tcc.docx` é uma versão anterior (rodapé "Junho de 2025") | git; pandoc do docx | Criar a tag `proposta-v3` em `9bb66d5` (ou registrar o hash no `CLAUDE.md`); tirar o docx da raiz (B4) | autor | [V] |
| 6 | Escopo | Corte do p×d decidido em 06/12 e não registrado em lugar nenhum (`CLAUDE.md`, ADR-0013/0014, specs 001/003/004, `pendencias_autor.md`, `main.tex`) | transcrição 5c6eb344; grep | Escrever o ADR-0023 com o corte total; sincronizar os demais com aval | autor aprova; Claude escreve | [V] |
| 7 | Texto | `main.tex` ainda é a proposta: preâmbulo "Proposta… Projeto em Ciência de Dados I"; resumo/abstract prospectivos e sem resultado; sem Conclusão (exigida pela spec 005); cronograma prospectivo; metodologia no futuro (l.316, 318); comentário "% 7. TRABALHOS FUTUROS" acima de Resultados | `main.tex` | Reescrita do TCC final (plano a discutir) | autor + Claude | [V] |
| 8 | Texto × ADR | O texto diz que o treino usa **supervisão distante** (l.102, 109, 240, 278, 431); o ADR-0015 a abandonou (precisão 3,1%) e o código não a tem | ADR-0015; origens no `treino_pxp_resumo.csv` | Descrever as fontes reais: perturbação (parte A), negativos por tamanho, B2 do autor, TAIL, sintéticos | autor | [V] |
| 9 | Texto × código | l.302 descreve P(A) normalizado no primeiro token; o modelo reportado usa a **fração de 64 amostras** (score com 31 valores no teste; até 130 empates); P(A) exato só existe na inferência local | ADR-0019 nota de 12-01; `finetuning_pxp.yaml` | Reescrever o parágrafo: amostragem K=64 na plataforma; P(A) exato reproduz o resultado localmente | autor | [V] |
| 10 | Texto × resultados | **TAIL, l.508**: "abaixo… dos baselines lexicais (0,296 a 0,543)" é falso para o BM25 (0,296 < 0,318 do Cross-Encoder); "com a PR-AUC o resultado é o mesmo" é falso para Qwen zero-shot (0,406) e Levenshtein (0,429), abaixo de 0,434 | `avaliacao_tail_metricas.csv` (reconferido) | Reescrever: abaixo de TF-IDF, Jaccard, Levenshtein e Qwen em F1, acima do BM25; em PR-AUC, abaixo de TF-IDF, BM25 e Jaccard | autor | [V] |
| 11 | Texto | l.333 "etapa em execução" para o recall da blocagem p×p, que existe (0,938 / 0,970) com tabela gerada sem `\input`; marcadores vencidos `[a definir]` l.196, 280, 295 (290 pares; componente τ=0,7) | `recall_blocagem_pxp.csv`; `tab_recall_blocagem_pxp.tex` | Incluir a tabela p×p, trocar o parágrafo, preencher os marcadores | autor | [V] |
| 12 | Texto | l.543 "Com desempenho equivalente" contradiz a regra dos pré-registros e o próprio texto ("não há diferença detectável", l.467/552) | `main.tex` | Trocar por "sem diferença detectável" | autor | [V] |
| 13 | Texto | l.318/320 dizem que treino e inferência rodam "exclusivamente" na plataforma; l.541–543 dizem que o argumento operacional "não foi medido" — a inferência local mediu memória, tempo e qualidade | `resultados/inferencia_local/` | Levar a inferência local ao texto (decisão do autor sobre tabelas: 06 com descongelamento ou script auxiliar) | autor | [V] |
| 14 | Texto | l.541 trata 4–11% como uso da GPU "depois" da carga; o doc de custo diz que é a média da execução e que depois da carga o uso é 15–18%; "~105 pares/min" é a inclinação entre dois pontos (regressão nos três dá ~110) | `docs/custo_computacional_lora_vs_luna_2026-12-06.md` | Corrigir a frase ou retirá-la | autor | [R] |
| 15 | Sem fonte | Preços de GPU-hora (US$ 4,79–11,06, colados de texto gerado por IA, sem fonte primária) e do Luna (1,10/6,60 por 1M tokens, inferido); minutos e VRAM só em prints do webapp; a tabela de custo foi digitada no `main.tex` | doc de custo; `main.tex` l.518–539 | Obter preço com fonte (contato da Dharma-AI) ou retirar os valores em dólar e manter minutos e GPU-h; registrar os tempos num arquivo versionado | autor / Dharma | [V] |
| 16 | Texto | Luna: "870 chamadas, todas bem-sucedidas" omite um HTTP 429 que esgotou as tentativas e foi reemitido (JSONL com 871 registros) | `resultados/baseline_llm/chamadas_teste.jsonl` | Nota curta ou manter (os 870 válidos estão corretos) | autor | [V] |
| 17 | Texto | l.431 "16 minutos (20 contando a fila)": webapp dá 3+16 = 19 min; o registro dá 20,5 min | `execucao_pxp_treino_c55cf9cb….json` | Usar o registro ou "cerca de 20 minutos" | autor | [V] |
| 18 | Texto | Validação com 25 (l.431) e 24 (l.441, 481, 549) positivos: ambos certos (5.906 pares × 1.129 dentro da blocagem), mas o texto não os liga | `validacao_pxp.parquet`; `limiares_pxp.csv` | Uma frase ligando os dois | autor | [V] |
| 19 | Dados | 5.929 (`vazamento_residual_pxp.csv`) × 5.906 (parquet): **não é erro** — 5.929 − 2 pares vistos nos dois sentidos − 21 `incerto` = 5.906. A retomada de 13/11 explica errado ("23 vistos dos dois lados") | script 03 l.2639–2655, 2764–2782 | Corrigir a frase da retomada ou anotar esta explicação | Claude com aval | [V] |
| 20 | Texto | Vazamento residual de 28,4% (23/81 pares positivos com produtos em partições diferentes) não aparece no texto; l.295 "nenhum produto aparece em mais de uma partição" vale por produto, não por SKU | `vazamento_residual_pxp.csv` | Declarar como limitação na metodologia | autor | [V] |
| 21 | Figura | `\fonte` de `fig_curvas_treino_pxp.tex` diz "a partir do teste anotado"; a figura vem do `trainer_state.json`. Bug do 06 (`FONTE_FIGURA` única, l.2023/2143) | 06; tabela gerada | Editar o 06 com descongelamento registrado e regerar | autor aprova; Claude edita | [V] |
| 22 | Texto | Recall@K, MRR e embeddings genéricos prometidos (l.241, 245, 331, 340, 342) e não entregues; specs 002 e 004 ainda pedem 7 métodos e Recall@K | `avaliacao.yaml`; specs | Tirar das promessas (Recall@K/MRR eram da fatia p×d) e declarar embeddings como não feitos | autor | [V] |
| 23 | Referências | Base técnica sem citação: LoRA, bf16, Qwen3.5-2B e licença, Hugging Face/Transformers/TRL/PEFT, McNemar, Kappa e faixa 0,75, bootstrap, pós-estratificação, PR-AUC, TF-IDF, BM25, Levenshtein, Jaccard; TAIL `[a confirmar]` (l.278, 346); 3 entradas com autores truncados; 13 de 15 sem DOI | seção 5 | Verificar em fonte primária (skill `verificacao-citacoes`) e decidir o que entra | autor | [V] |
| 24 | Referências | Possível enfraquecimento da lacuna em português (l.225, 407): a bibliografia da TAIL lista trabalhos em português (ex.: AI-PAVE-Br) não verificados | `docs/relatorio_impacto_tail.md` l.227–233 | Verificar antes de afirmar "não foi identificado trabalho…" | autor | [R] |
| 25 | ADR | ADR-0016 "Proposto" desde 16/11 (o reteste já foi aceito pelo autor); ADR-0016 e 0018 dizem que o ADR-0005 e o `main.tex` "ainda não" foram atualizados (já foram) | ADRs | Autor revisa e aceita o 0016; corrigir as frases | autor | [V] |
| 26 | ADR | Cabeçalhos defasados: 0001, 0003, 0008, 0009, 0013 (item 4 LLaMA; "autorização escrita da TAIL"), 0014 ("demais documentos ainda descrevem o desenho anterior"), 0019 (contexto LLaMA), 0021 (itens aceitos inconsistentes: 1, 2, 6 × 7), 0022 (contexto de 22/11), 0025 (ids A/B) | seção 3 | Notas de atualização datadas nos cabeçalhos | autor aprova; Claude edita | [V] |
| 27 | CLAUDE.md | "Estado em 2026-12-02… nenhum job real enviado" defasado; "**Nunca** usar Model Evaluator" mantido, embora o autor tenha autorizado em 02/12 20:57 liberar o Evaluator determinístico (a edição não aconteceu ou foi revertida); p×d ainda "fatia secundária" | transcrição 7e909650; `CLAUDE.md` | Atualizar o bloco de estado; autor decide o Evaluator; registrar o corte do p×d | autor | [V] |
| 28 | Skills/specs | Skills `avaliacao-baselines`, `maquinaria-dharma-ai` (LLaMA), `reprodutibilidade-ml` (ClearML), `protocolo-anotacao-em` (sem a fonte `autor:`); spec 004 RF10 (ClearML); critérios de aceite das specs 001–005 quase todos desmarcados, inclusive os cumpridos | skills; specs | Atualizar com aval | autor aprova; Claude edita | [V] |
| 29 | Docs | `pendencias_autor.md`: D3/D7/D10/D11 abertos com texto de 27/11 apesar de cumpridos; sem entrada para a ablação sem TAIL e o descarte do Plano 1; D8 diz que o autor roda o Luna (o Claude rodou, a pedido); "46 páginas" (são 47); E3 diz que o diário não tem entradas (tem); A5 "amostra sem viés" (deixou de ser após a triagem) | `pendencias_autor.md` | Reorganizar com as datas e marcar o que fechou | Claude com aval | [V] |
| 30 | Docs | Diário sem entradas de 09-28, 09-30, 10-06 e de 16/11 a 05/12; nenhuma ata de orientação (`reuniao_orientacao.md`, `fichamento.md`, `brainstorm.md` são modelos vazios) | `docs/` | Entradas retroativas datadas a partir desta base | autor | [V] |
| 31 | Orientação | O aval do orientador aos ADRs 0013/0014, ao protocolo, à partição, à validação de 25 positivos e ao desvio do reteste nunca foi registrado (C4), embora o `main.tex` tenha sido reescrito em 31/10 | `pendencias_autor.md` C4; diário de 31/10 | Levar a lista ao orientador junto com a versão de 07/12 | autor + orientador | [V] |
| 32 | Parecer | Recomendação 1 (justificar o modelo com literatura) ficou defasada com o Qwen (escolha por conselho operacional); recomendação 3 (patente/registro) segue aberta (l.416) | parecer de 2026-08-15 | Reescrever a justificativa do modelo; conversa sobre patente antes da defesa | autor + orientador | [V] |
| 33 | Dados | SHA do dicionário bruto mudou em 31/10 18:30 (`5348868e…` → `0e53255c…`) embora `dados/brutos/` seja imutável; o conteúdo é igual (provável final de linha) e o `relatorio_limpeza.json` não foi regerado | `relatorio_limpeza.json`; pandas | Regerar o relatório ou restaurar o arquivo (afeta só a EDA/p×d) | autor | [V] fato / [S] causa |
| 34 | Pré-registro | Inferência local: o "Aprovo" (18:28) veio antes da v1 final (~18:57) e da última edição do script (18:33); `comparar_inferencia_local_pxp.py` não tem sha no pré-registro e foi editado às 23:09, depois do primeiro resultado | transcrição; mtimes | Declarar no diário do pré-registro; fixar o sha atual do comparador | autor | [V] |
| 35 | Treino | Possível circularidade: os 1.139 sintéticos foram gerados pelo deployment "Luna" (cabeçalho do YAML), e o GPT-6 Luna é a referência externa; que seja o mesmo modelo está só em memória | `configs/lote_final_sintetico_pxp.yaml` | Manter a redação "mesmo serviço" (defensável) e a ameaça à validade já escrita | autor | [V]/[R] |
| 36 | Treino | B2 deixou de ser amostra sem viés depois da triagem por LLM (só ordenou leitura); auditoria cega de ~50 dos 670 `match` da triagem não foi feita; 6 positivos `autor_b2` com conflito de variante (D13) seguem no treino | ADR-0022 emenda 12-02; manifesto | Declarar como limitação; auditoria opcional | autor | [V] |
| 37 | Plataforma | `revisions/best/` guarda o checkpoint-200, não o melhor (1.400); a inferência na plataforma usou o 1.400 segundo os docs, e a local confirmou pelo controle negativo | registro da inferência local | Avisar a Dharma | autor | [R] |
| 38 | Arquivo | `resultados/metricas/auditoria_parte_a_pxp.csv` (sem sufixo) mostra 100/100 (após correção vendo a chave); o número principal é 99/100 (`…_1a_passada.csv`) | CSVs | Citar sempre a 1ª passada | autor | [V] |
| 39 | Tabelas | 5 tabelas órfãs do template (Regressão Logística, "Dataset de Clientes") e `tab_ngramas.tex` fora do texto; a tabela de custo é digitada à mão no `main.tex` | `latex/tcc_artigo/tabelas/` | Remover as órfãs; decidir `tab_ngramas`; custo como arquivo gerado | autor | [V] |
| 40 | Makefile | Os dois defeitos de D12 (alvo `finetuning` roda o 05 sem subcomando; `make clean` apaga anotações e `limiares_pxp.csv`) existem só no HEAD `642d75b`: **na árvore de trabalho já estão corrigidos, sem commit**. Risco que resta: `make pipeline`/`make baselines` rodam o 04 sem flag e **regravam `limiares_pxp.csv`** (congelado por bytes, sem checagem do registro), além das saídas do 01 e do 03 | Makefile; inventário | Não rodar `make pipeline` até o 04 conferir o registro antes de gravar (ou ganhar flag); commitar o Makefile corrigido | autor aprova; Claude edita | [V] |
| 41 | Siglas | QLoRA, NDCG, MAP e VRAM na lista de siglas sem uso no texto (VRAM aparece como "memória de vídeo") | `main.tex` l.119–140 | Remover ou usar | autor | [V] |
| 42 | Execução | Horário do smoke `a8af331e` diverge entre doc e registro (o campo `terminou_em` parece medir a observação); a causa do smoke falho (NVML) não está no `erro_final` gravado; versão da biblioteca v0.5.9 (API) × v0.5.10 (webapp) | `resultados/treino/execucao_*` | Já declarado no texto (versão); os demais só nesta base | — | [V] |
| 43 | Segurança | Um host de produção da Dharma-AI aparece em `docs/plano_benchmark_gpt6_luna_2026-12-04.md` l.92 e iria a público num commit desse doc | inventário (valor omitido) | Remover ou mascarar a linha antes do commit | autor | [V] |
| 44 | Congelamento | `scripts/lote_sintetico_pxp.py` está em `8291f0ee…`; o pré-registro do lote congela `e45ea01b…`; a mudança é explicada pelo desvio `vazamento_global` (declarado), mas o sha novo não está registrado em doc | inventário; pré-registro do lote | Anotar o sha novo no relatório do lote, com data | Claude com aval | [V] |
| 45 | Código | Docstrings defasadas em scripts congelados (03, 04, 05, `inferencia_local`: "LLaMA 3.2 3B", "pré-registro v0", p×d "secundário"); `pyproject.toml` ainda cita ClearML; `dados/processados/README.md` diz "abertura não autorizada"; `finetuning_pxp.yaml` comenta "train 39.034" (vigente: 41.071) | inventário | Deixar as docstrings congeladas como estão (editar quebra o sha) e registrar aqui; corrigir os não congelados com aval | autor | [V] |
| 46 | Integridade | Os registros de congelamento conferem todos os insumos (11+8+8+9+4+4); os `.parquet` batem pelo `hash_insumo` (conteúdo), não pelo sha dos bytes — não é divergência | `configs/congelamento_*.json` | Nenhuma; só saber ler | — | [V] |

### 8.2 Auditoria número a número do `main.tex`

##### B.1 Divergência 5.929 × 5.906 (explicada) [V]

| Passo | Contagem | Como foi obtido |
|---|---|---|
| Linhas do pool cego (3 lotes) com âncora e candidato na partição validação | 5.929 (5.883 vazio = não-match, 25 match, 21 incerto) | `dados/processados/pool_cego/lote_0{1,2,3}.csv` × `componentes_pxp.parquet` (`particao`); é o que `scripts/03_construcao_dataset.py` grava em `n_pares_validacao` (l.2639–2655): conta linhas orientadas âncora→candidato, sem deduplicar |
| Deduplicar o par não ordenado (`id_a` < `id_b`) | 5.927 (2 pares, ambos não-match, apareciam dos dois lados: 4 linhas → 2) | `montar_validacao_pxp`, l.2764–2780 (`drop_duplicates`) |
| Remover `incerto` | 5.906 (5.881 não-match + 25 match) | l.2781 |
| `dados/processados/validacao_pxp.parquet` | 5.906 linhas, rótulos {nao_match 5.881, match 25}, origem `amostra_cega` | contado agora |

Explicação: 5.929 − 2 duplicatas de sentido − 21 incerto = 5.906. O CSV de vazamento conta linhas do pool, o parquet conta pares únicos rotulados. Não há perda de dados nem erro; falta só uma nota (o texto não cita 5.929, então não há contradição no main.tex).

##### B.2 Verificações pedidas

| Item | Resultado | Fonte | Marca |
|---|---|---|---|
| 24 × 25 positivos na validação | Ambos corretos, escopos diferentes: 25 nos 5.906 pares (validação do SFT); 24 nos 1.129 dentro da blocagem congelada (o 25º está entre os 4.777 fora da blocagem). l.431 usa 25 e l.441/l.481/l.549 usam 24; o texto não diz que 24 dos 25 estão dentro | `limiar_pxp_cross_encoder_lora.csv` (`n_match` 24, `n_match_fora_da_blocagem` 1); `validacao_pxp_por_estrato.csv` (soma 24) | [V] |
| 41.071 e frações | 41.071 = 39.932 (`treino_pxp_resumo.csv`) + 1.139 sintéticos; 20.097/20.974; TAIL 23.758 = 57,85%; autor 1.974; resto 14.200 (8.200 neg_tamanho + 6.000 pos_*). Passos: ceil(41.071/32) = 1.284 × 2 = 2.568 | manifesto e run | [V] |
| "1 FP em [0,50;0,70) ≈ 74% da massa ponderada de FP" | Correto: FP ponderado CE = 2.807,46; o FP desse estrato pesa 41.773/20 = 2.088,65 → 74,4%. Os outros 8 FP (4 em [0,9;1], peso 25,97; 4 em [0,7;0,9), peso 153,73) somam 718,8 | `avaliacao_pxp_ponderado.csv` (`fp`), `avaliacao_pxp_por_estrato.csv`, `teste_pxp.parquet` (`prob_inclusao`) | [V] |
| "31 valores distintos e até 130 empatados" | Correto para o teste (130 pares com score 1,0). Na validação também 31 distintos, mas 1.025 empatados em 0,0 (não citado) | predições do teste; `importacao_pxp_teste_cross_encoder_lora.json` | [V] |
| "105 pares por minuto" | Sem fonte em arquivo; vem de `docs/custo_computacional_lora_vs_luna_2026-12-06.md` (l.22), "regressão grosseira" sobre as durações do webapp (290/1.129/1.200 pares em 7/15/15 min). Recalculado: mínimos quadrados dá ~110 pares/min e ~4,4 min fixos; 105 é a inclinação entre 290 e 1.129 pares (839 pares em 8 min). Ordem de grandeza ok; três pontos com resolução de ±1 min | doc + cálculo | [R]/[V] |
| "4 a 11% de utilização da GPU" | Sem fonte em arquivo; prints do webapp no doc de custo (teste 4%, validação 10%, TAIL 11%; treino 44%). IMPRECISÃO: o texto (l.541) diz que a GPU "fica ociosa no começo da execução e depois opera a 4% a 11% de utilização média", mas o doc (l.22) diz que 4–11% é a média da execução inteira, e que depois da carga a GPU sobe a 15–18% | doc de custo | [R] |
| Custos em dólar | Preços por GPU-hora (4,79 DWS Flex-start a 11,06 sob demanda, GCP us-central1) foram "colados pelo autor", sem fonte primária (doc de custo l.42 e l.55: "texto de assistente de IA"). Minutos e GPU-h: prints do webapp. Aritmética confere: 16 min → 0,267 h → 1,28–2,95; 15 → 0,25 → 1,20–2,77; 7 → 0,117 → 0,56–1,29; 38 → 0,633 → 3,03–7,00; por par em lote (1/105 min) → 0,00076–0,00176 = "0,0008 a 0,0018". Luna: 75.534 × 1,10/1M + 3.480 × 6,60/1M = 0,1061, preço "inferido" do YAML do lote sintético. O texto já marca "[a confirmar: fonte oficial e data dos preços]" | doc de custo; `importacao_pxp_teste_gpt_6_luna.json`; configs | [V] aritmética / [R] insumos |

##### B.3 Auditoria por linha (texto corrido)

Legenda de "Bate?": sim; ~ (arredondamento ou aproximação aceitável); NÃO; s/f (sem fonte em arquivo); PXD (vai para o bloco cortado); bib (número de artigo citado, fora do escopo).

| Linha | Afirmação | Valor no texto | Valor na fonte | Fonte | Bate? |
|---|---|---|---|---|---|
| 172, 300 | dicionário | ~1.500 entradas | 1.593 | `estatisticas_descritivas.csv` | ~ / PXD |
| 189 | descrições repetidas entre lojas | 2,1% | 0,02103 | `estatisticas_descritivas.csv` (`taxa_sobreposicao_lojas`) | sim |
| 189, 375 | tipos de token em uma única rede | 60% | 5.976/10.031 = 59,6% | `vocabulario.csv` | sim |
| 189, 369 | grupos com inversão de ordem | 376 | 376 | `inversoes_ordem.csv` | sim |
| 189, 375 | tipos fora do vocabulário do dicionário | 92% | 0,9203 = 1 − 799/10.031 (tipos normalizados) | `vocabulario.csv`; `scripts/02_analise_exploratoria.py` l.403 | sim (PXD; rótulo da tabela "Tokens brutos" é impreciso, ver C) |
| 189 | blocagem contra o dicionário, 100 candidatos | — | `recall_blocagem.csv` | PXD |
| 217 | transformers superam por 27,5%; Ditto 29% | 27,5%; 29% | — | artigos citados | bib |
| 219 | SBERT 65 h → 5 s | — | — | artigo citado | bib |
| 286 | reteste ≥ 50% do teste; Kappa > 0,75 | 50%; 0,75 | 150/300 = 50%; κ 0,8125/0,8955 | `kappa_reteste_pxp.csv`; `configs/blocagem_pxp.yaml` (`n_reteste: 150`) | sim |
| 295 | proporção 70/15/15 (pxd) | — | — | — | PXD |
| 295, 381 | cod_padrao: 82,7% de 1.593 em 99 | 82,7% | 1.317/1.593 = 0,8267 | `dados/processados/dicionario_limpo.parquet` | sim (PXD) |
| 304 | 201 idiomas; faixa 2–4 B | — | — | `tab_criterios_selecao_slm.tex` / doc do modelo, não auditado | s/f em resultados |
| 318 | fração ~40 GB; H100 80 GB; pico 39,5 GB | 39,5 GB | doc de custo (print) | `docs/custo_computacional_lora_vs_luna_2026-12-06.md` l.11 | s/f [R] |
| 318, 560 | v0.5.9 API, v0.5.10 web | v0.5.9 | v0.5.9+unknown (registro); v0.5.10 só em doc | `execucao_pxp_treino_c55cf9cb-….json`; `docs/registro_sessoes_luna_semtail_2026-12-06.md` l.59 | sim / s/f |
| 333 | amostra cega 50, k=20 | — | `configs/blocagem.yaml` | PXD |
| 346, 506, 558 | 30 positivos TAIL | 30 | 30 | `avaliacao_tail_metricas.csv` | sim |
| 359 | coleta 10/09/2026 12h28–12h40 | — | `collected_at` 2026-09-10 12:28:58 a 12:40:16 | `produtos_limpos.parquet` | sim |
| 359 | dicionário 1.593 | 1.593 | 1.593 | `estatisticas_descritivas.csv` | sim (PXD) |
| 359 | 30.259 brutos; 1.129 duplicatas (3,7%); 29.130 limpos | — | 30.259; 1.129 (3,73%); 29.130 | `dados/processados/relatorio_limpeza.json` | sim |
| 361 | 8 redes, 7 localizações; agregado CE 1.625 | — | 8 `source`; 7 `location`; 1.625 | `distribuicoes_categoricas.csv` | sim |
| 361 | PB 10.286, PI 9.881, CE 8.963 | — | iguais | idem | sim |
| 361 | 2,1% descrições idênticas em mais de uma rede | 2,1% | 0,0210 | `estatisticas_descritivas.csv` | sim |
| 363 | PDV 38,7 car./6,3 tokens vs dicionário 18,0/2,9 | — | 38,70/6,3 vs 18,0/2,9 | `comprimento_descricoes.csv`; `tab_comprimento_descricoes.tex` | sim (PXD: compara com o dicionário) |
| 369 | 90,3% unidade colada; 74,2% sem acento; 24,0% caixa alta; 3,4% abreviação | — | 0,9032; 0,7422; 0,2400; 0,0338 | `taxonomia_ruido.csv` | sim |
| 369 | grama em cinco grafias | 5 | g, G, GR, gr, Gr | `formas_unidade.csv` | sim |
| 369 | unidade estruturada ausente | 5,9% | 0,0591 (`und_val`/`und_med` nulos) | `produtos_limpos.parquet` | sim (não há CSV de métricas com esse número) |
| 375 | 10.031 tipos; 37% hapax | — | 10.031; 3.723/10.031 = 37,1% | `vocabulario.csv` | sim |
| 375 | Jaccard entre redes 0,08–0,37 | — | 0,0782 (guedes×mateus) a 0,3690 (extra×pinheiro) | `jaccard_lojas.csv` | sim |
| 388–390 | 16 semanas, semanas 8/12/13/15, 60% | — | — | cronograma | s/f (planejamento) |
| 431 | semente 42; H100 80 GB | — | seed 42; h100-x1 | `execucao_pxp_treino_c55cf9cb-….json` | sim |
| 431 | 16 min execução; 20 min com fila | 16; 20 | 16 (print); 20,5 (registro) | doc de custo; registro | s/f (16) / sim (20) |
| 431 | pico 39,5 GB | 39,5 | print | doc de custo | s/f |
| 431 | 41.071 (20.097/20.974); 23.758 (57,8%); 1.974; 1.139 | — | iguais | manifesto; `treino_pxp_resumo.csv` | sim |
| 431 | validação 5.906, 25 positivos; limiar em 1.129 | — | 5.906/25; 1.129 | parquet; limiar csv | sim |
| 433 | menor eval_loss 0,0037 no passo 1.400 de 2.568, 2 épocas | — | 0,003694; 1.400; 2.568 | run e curvas | sim |
| 433 | pico no passo 1.600, ~6× o mínimo, "início da segunda época" | 6× | 0,02238/0,003694 = 6,06; época 2 começa no passo 1.285, 1.600 é 1,25 época | curvas | sim / ~ |
| 441 | CE F1 0,776, PR-AUC 0,704 | — | 0,7757; 0,7036 | limiar csv | sim |
| 441 | ZS 0,297 e 0,242 | — | 0,2966; 0,2422 | limiar ZS | sim |
| 441 | lexicais F1 0,270–0,511; PR-AUC 0,259–0,444 | — | 0,2698–0,5106; 0,2589–0,4445 | `limiares_pxp.csv` | sim |
| 441 | 24 positivos; IC limiar 0,531–1,000; IC PR-AUC 0,486–0,909; BM25 0,255–0,684 | — | iguais | limiar csv; `limiares_pxp.csv` | sim |
| 441 | limiar 0,891 = 57/64; sem pesos 0,531 | — | 0,890625; 0,53125 | limiar csv | sim |
| 451 | CE 0,846 (0,678–0,957); P 0,788; R 0,913 | — | 0,8461 (0,6780–0,9566); 0,7885; 0,9128 | `avaliacao_pxp_ponderado.csv` | sim |
| 451 | lexicais 0,427–0,478; IC máx. 0,626 | — | 0,4274–0,4776; 0,6261 | idem | sim |
| 451 | ZS 0,477; 106 FN e 1 FP | — | 0,4767; 106; 1 | idem | sim |
| 451 | ZS revocação 0,146 / 0,193 | — | 0,146 / 0,193 | `avaliacao_pxp_por_estrato.csv` | sim |
| 451 | Luna 0,845 (0,679–0,955) | — | 0,8445 (0,6793–0,9546) | ponderado | sim |
| 451 | sensibilidade CE entre 0,845 e 0,846 | — | 0,8461; 0,8461; 0,8453; 0,8453 | ponderado | sim |
| 453 | [0,7;0,9): 0,875 vs 0,607; TF-IDF 53 FP para 41 positivos | — | iguais | por estrato | sim |
| 453 | dígito divergente 59 pares, 0 match; CE 0 erros; lexicais 5 a 13 | — | 59; 0; 13/6/7/5 | por estrato | sim |
| 453 | [0,9;1]: 88 de 97 positivos; 0,960 vs 0,951 | — | iguais | por estrato | sim |
| 465 | 98 contra 9; p<0,001 nas cinco; ΔF1 0,368–0,419 | — | 98/9; todos ~0; 0,3684–0,4187 | `avaliacao_pxp_mcnemar.csv` | sim |
| 465 | Bonferroni, limite 0,01 | 0,01 | 0,05/5 | cálculo | sim |
| 467 | 7 e 8, p=1,000; ΔF1 0,002 (−0,041 a 0,045) | — | 7/8; 1,0; 0,0015 (−0,0410–0,0450) | mcnemar | sim |
| 467 | sem adj. −0,011 (−0,052 a 0,028; p=0,581) | — | −0,0110 (−0,0520–0,0280); 0,5811 | mcnemar | sim |
| 467 | erram juntos em 10 pares | 10 | 10 (CE 18, Luna 17) | recalculado | sim |
| 467 | Luna × ZS 0,368 (0,212 a 0,588) | — | 0,3679 (0,2116–0,5882) | `avaliacao_pxp_mcnemar_luna_zero_shot.csv` | sim |
| 467 | "exclui desvios maiores que cerca de 0,05" | 0,05 | IC −0,041 a 0,045 | mcnemar | ~ |
| 477 | 23.758 (57,8%); 17.313 (8.218/9.095); 1.139; 290 | — | iguais | manifestos | sim |
| 477 | limiar 0,906 vs 0,891 | — | 0,90625 vs 0,890625 | limiares | sim |
| 477 | 1.084 vs 2.568 passos; ~10 min | 10 | 1.084; registro 11,7 min envio→fim; "~10 min" só no doc | run sem_tail; `docs/registro_sessoes_luna_semtail_2026-12-06.md` l.72 | sim / s/f (10 min) |
| 477 | eval_loss 0,0043 no passo 400, ~¾ da 1ª época | — | 0,004278; 400/542 = 0,74 | run/curvas | sim |
| 477 | pico passo 600, ~2,5×; volta perto do mínimo no 800 | — | 0,01064/0,004278 = 2,49; 800: 0,00441 | curvas | sim |
| 479 | 0,896 (0,824–0,946) vs 0,846 (0,678–0,957) | — | 0,8963 (0,8243–0,9460) | `avaliacao_pxp_ablacao.csv` | sim |
| 479 | Δ 0,050 (−0,070 a 0,204); 8 vs 10, p=0,815 | — | 0,0503 (−0,0696–0,2038); 8/10; 0,8145 | idem | sim |
| 479 | sem adj. 0,062 (−0,053 a 0,216), 8/8, p=1,000 | — | 0,0623 (−0,0533–0,2164); 8/8; 1,0 | idem | sim |
| 481 | 18 de 290 discordam; −0,07 a 0,20; +0,05 | — | 8+10 = 18 | idem | sim |
| 481 | validação 0,767 vs 0,776; 24 positivos | — | 0,7673 vs 0,7757 | limiares | sim |
| 481 | 90,2% dos negativos restantes só-tamanho; 895 do autor | — | 8.200/9.095 = 0,9016; 895 | manifesto; `treino_pxp_resumo.csv` | sim |
| 488–490 | grade 0,50/0,70/0,90; 0,90: Δ −0,001 (−0,007 a 0,005), 0,8% | — | −0,0008 (−0,0070–0,0053); 0,0077 | `avaliacao_pxp_pipeline.csv` | sim |
| 490 | 0,70: 4,1%, −0,160; 0,50: 13,9%, −0,523 | — | 0,0414, −0,1595; 0,1389, −0,5231 | idem | sim |
| 490 | 80% dos pares da blocagem abaixo de 0,50 | 80% | 342.588/428.731 = 0,799 | `validacao_pxp_por_estrato.csv` | sim |
| 490 | precisão lexical 0,193 com limiar 0,50 | — | 0,1926 | pipeline | sim |
| 490 | validação: 7 positivos em 1.000 | — | 7/1.000 | `validacao_pxp_por_estrato.csv` | sim |
| 498 | CE 18 erros (9 FP, 9 FN), todos "outro"; TF-IDF 13 FP tamanho e 3 abreviação | — | iguais | `avaliacao_pxp_erros.csv` | sim |
| 508 | CE F1 0,318 (0,129–0,485); revocação 0,233 (7/30) | — | 0,318 (0,129–0,485); 7/30 | `avaliacao_tail_metricas.csv` | sim |
| 508 | CE "abaixo do Qwen zero-shot (0,408) e dos baselines lexicais (0,296 a 0,543)" | abaixo | BM25 tem F1 0,296 < 0,318: o CE está ACIMA do BM25 | idem | NÃO |
| 508 | PR-AUC "o resultado é o mesmo (0,434 contra 0,527 do TF-IDF e 0,572 do Jaccard)" | — | PR-AUC do CE 0,434 é MAIOR que a do Qwen ZS (0,406) e a do Levenshtein (0,429); só TF-IDF, BM25 (0,503) e Jaccard ficam acima | idem | NÃO (parcial: a conclusão "não é só calibração" vale contra TF-IDF/BM25/Jaccard, não contra todos) |
| 508 | Gemini 0,784 (0,625–0,895); Δ −0,466, p<0,001 | — | iguais (p 3,1e-4) | tail metricas/mcnemar | sim |
| 508 | GPT 0,448, DeepSeek 0,444; Δ −0,130 e −0,126, IC inclui 0 | — | iguais | idem | sim |
| 508 | dois TF-IDF da TAIL: IC exclui 0, McNemar não | — | IC sup. −0,043 e −0,030; p 0,73 e 1,0 | `avaliacao_tail_mcnemar.csv` | sim |
| 508 | sem sufixo CE 0,267 | — | 0,267 | tail metricas | sim |
| 516 | versão `gpt-6-luna-2026-09-22`; 870 chamadas, todas ok, 0 raciocínio; 4 valores; limiar 0,5 | — | iguais | `importacao_pxp_teste_gpt_6_luna.json` | sim |
| 516, 556, 557 | CE 64 amostras por par | 64 | k = 64 | `importacao_pxp_teste_cross_encoder_lora.json` | sim |
| 518 | US$ 4,79–11,06 por GPU-h; Luna 1,10/6,60 por 1M | — | doc de custo (colado sem fonte); YAML (`precos_inferidos_por_1m`) | doc; `configs/baseline_llm_luna.yaml` | s/f (preço GPU) / [V] YAML (preço inferido) |
| 529–533 | tabela de custo (min, GPU-h, US$) | — | aritmética confere (B.2); minutos são prints | doc de custo | s/f nos minutos; aritmética sim |
| 534, 538 | Luna US$ 0,11; 75.534 e 3.480 tokens | — | 0,1061; 86,8207×870 = 75.534; 4,0×870 = 3.480 | importação Luna | sim |
| 541 | ~4 min fixos de carga; 4–11% util.; ~105 pares/min; 0,0008–0,0018 por par; Luna 0,0004 | — | ver B.2 | doc de custo | s/f / ~ / imprecisão na leitura da utilização |
| 550 | 28 pares < 0,70 = 90% da população; 1 FP = ~74%; P pond. 0,788 vs bruta 133/142 = 0,94 | — | 0,8965; 74,4%; 0,7885; 0,9366 | ponderado, por estrato | sim |
| 551 | 10 de 300 incerto excluídos; 9 adjudicados | — | 10; 9 | `teste_pxp_resumo.csv` | sim |
| 554 | 18 discordantes; −0,07 a 0,20; 1.084 vs 2.568; ckpt 400 vs 1.400 | — | iguais | ablação, runs | sim |
| 555 | 1.139 sintéticos do mesmo serviço do Luna | — | 1.139; o "mesmo serviço" só no cabeçalho do YAML (`configs/lote_final_sintetico_pxp.yaml` l.1: "deployment Luna") | manifesto; YAML | sim / [R] |
| 557 | 31 valores distintos; até 130 empatados | — | 31; 130 | predições do teste | sim |
| 560 | v0.5.9 vs v0.5.10; commit não informado | — | registro: v0.5.9+unknown, branch None | execução | sim / s/f (v0.5.10) |

##### B.4 Números do texto sem fonte em arquivo de `resultados/`

| Número | Linha(s) | Onde está | Marca |
|---|---|---|---|
| 16 min de execução do treino; 3 min de fila | 431, 529 | só print do webapp, transcrito em `docs/custo_computacional_lora_vs_luna_2026-12-06.md` | [R] |
| Pico de 39,5 GB de VRAM | 318, 431 | idem | [R] |
| 15 / 7 / 15 min das inferências (val/teste/TAIL) | 530–532 | idem | [R] |
| 4% a 11% de utilização da GPU; ~4 min fixos de carga | 541 | idem (e lido de gráfico) | [R] |
| ~105 pares/min | 541 | idem (regressão sobre três pontos de minutos inteiros) | [R] |
| US$ 4,79 e 11,06 por GPU-hora | 518, 538 | idem, preço GCP colado sem fonte primária | [R] |
| US$ 1,10 / 6,60 por 1M tokens (Luna) | 518 | `configs/*.yaml` como "precos_inferidos"; não é preço oficial do deployment | [V] arquivo / [R] validade |
| ~10 min do treino sem TAIL | 477 | `docs/registro_sessoes_luna_semtail_2026-12-06.md` l.72 | [R] |
| v0.5.10 pela interface web | 318, 560 | `docs/registro_sessoes_luna_semtail_2026-12-06.md` l.59 | [R] |
| ~40 GB por fração de GPU | 318 | plataforma (não auditado aqui) | [R] |
| 201 idiomas | 304 | documentação do modelo (não auditado aqui) | [R] |
| Cronograma (16 semanas, 60% na semana 8) | 388–390 | planejamento, não resultado | — |

---

### 8.3 Tabelas e figuras geradas

Inclusão = `\input` no main.tex. mtime em Brasília.

| Arquivo | Incluído? (linha) | Gerado por (cabeçalho) | mtime | \fonte / legenda | Observação | Marca |
|---|---|---|---|---|---|---|
| tabelas/tab_heterogeneidade_exemplos.tex | sim (187) | 02 | 2026-10-31 19:26 | ok | 7 linhas com `&` | [V] |
| tabelas/tab_composicao_teste_pxp.tex | sim (284) | 06 | 2026-12-06 16:05 | ok | totais 300/10/290/142/9/428.731 batem | [V] |
| tabelas/tab_kappa_reteste_pxp.tex | sim (289) | 06 | 2026-12-06 16:05 | cita ADR-0016 | horas 0,7 (arquivo 0,65) | [V] |
| tabelas/tab_criterios_selecao_slm.tex | sim (306) | sem cabeçalho (manual) | 2026-12-06 14:19 | ok | editada à mão (git status: modificada) | [V] |
| figuras/fig_pipeline.tex | sim (327) | sem cabeçalho (TikZ manual) | 2026-10-31 19:13 | ok | — | [V] |
| tabelas/tab_recall_blocagem.tex | sim (335) | 03 | 2026-12-02 14:00 | ok | PXD (dicionário): deveria sair do texto | [V] |
| tabelas/tab_comprimento_descricoes.tex | sim (365) | 02 | 2026-10-31 19:26 | ok | PXD (compara com o dicionário); decimais com ponto (38.7) | [V] |
| figuras/fig_comprimento_descricoes.tex | sim (367) | 02 | 2026-10-31 19:26 | ok | PXD (compara com o dicionário) | [V] |
| tabelas/tab_formas_unidade.tex | sim (371) | 02 | 2026-10-31 19:26 | ok | — | [V] |
| tabelas/tab_exemplos_ruido.tex | sim (373) | 02 | 2026-10-31 19:26 | ok | — | [V] |
| tabelas/tab_vocabulario.tex | sim (377) | 02 | 2026-10-31 19:26 | ok | 3 linhas sobre o dicionário (PXD); rótulo "Tokens brutos fora do dicionário (OOV, %)" é impreciso: o cálculo é sobre tipos normalizados (02, l.403); decimais com ponto (73.0, 92.0) | [V] |
| figuras/fig_jaccard_lojas.tex | sim (379) | 02 | 2026-10-31 19:26 | ok | — | [V] |
| tabelas/tab_cronograma_execucao.tex | sim (392) | sem cabeçalho (manual) | 2026-10-31 19:13 | ok | — | [V] |
| tabelas/tab_execucao_treino_pxp.tex | sim (435) | 06 | 2026-12-06 16:05 | ok (registro + trainer_state) | não traz tempo nem VRAM; mistura vírgula (0,0037) e ponto (0.0002, 0.05) | [V] |
| figuras/fig_curvas_treino_pxp.tex | sim (436) | 06 | 2026-12-06 16:05 | ERRADO: "a partir do teste produto × produto anotado"; deveria ser trainer_state.json do run. Causa: constante única `FONTE_FIGURA` em `scripts/06_avaliacao_exportacao.py` l.2023, usada em l.2143 para todas as figuras | bug do 06 | [V] |
| tabelas/tab_limiares_validacao_pxp.tex | sim (443) | 06 | 2026-12-06 16:05 | ok (2 tabelas) | — | [V] |
| tabelas/tab_validacao_por_estrato_pxp.tex | sim (444) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_resultados_teste_pxp.tex | sim (455) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| figuras/fig_f1_ic_pxp.tex | sim (456) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_teste_por_estrato_pxp.tex | sim (457) | 06 | 2026-12-06 16:05 | ok (com/sem) | — | [V] |
| tabelas/tab_sensibilidade_teste_pxp.tex | sim (458) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_mcnemar_pxp.tex | sim (469) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| figuras/fig_delta_f1_pxp.tex | sim (470) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_mcnemar_por_estrato_pxp.tex | sim (471) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_mcnemar_luna_zero_shot_pxp.tex | sim (472) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_ablacao_pxp.tex | sim (483) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_pipeline_progressivo_pxp.tex | sim (492) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| figuras/fig_pipeline_progressivo_pxp.tex | sim (493) | 06 | 2026-12-06 16:05 | ok ("a partir do teste anotado") | — | [V] |
| tabelas/tab_taxonomia_erros_pxp.tex | sim (500) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_exemplos_erros_pxp.tex | sim (501) | 06 | 2026-12-06 16:05 | ok | — | [V] |
| tabelas/tab_tail_metricas.tex | sim (510) | 06 | 2026-12-06 16:05 | "benchmark de pares do Mercado Livre da TAIL" | o texto diz "marketplace" | [V] |
| tabelas/tab_tail_mcnemar.tex | sim (511) | 06 | 2026-12-06 16:05 | ok (2 tabelas) | — | [V] |
| Tabela de custo `tab:custo-computacional` | inline no main.tex (520–539) | escrita à mão | — | "a partir dos registros de execução e da interface da plataforma" | números vêm de prints, não de arquivo gerado; foge da regra "tabelas geradas por script" (AGENTS.md §4) | [V] |

Órfãs (existem, não incluídas):

| Arquivo | Origem | mtime | Marca |
|---|---|---|---|
| tabelas/tab_coeficientes_modelo.tex | template (Regressão Logística) | 2026-08-13 09:50 | [V] |
| tabelas/tab_comparacao_modelos.tex | template | 2026-08-13 09:50 | [V] |
| tabelas/tab_dicionario_dados.tex | template ("Dataset de Clientes") | 2026-08-13 09:50 | [V] |
| tabelas/tab_estatisticas_descritivas.tex | template | 2026-08-13 09:50 | [V] |
| tabelas/tab_matriz_confusao.tex | template | 2026-08-13 09:50 | [V] |
| tabelas/tab_ngramas.tex | 02 (EDA, 3 tabelas) | 2026-10-31 19:26 | [V] |
| tabelas/tab_recall_blocagem_pxp.tex | 03 (blocagem p×p) | 2026-12-02 14:00 | [V] — deveria entrar no lugar da `tab_recall_blocagem` (pxd), e l.333 ainda diz "etapa em execução" |
| figuras/brasao_ufpb.png | template | 2026-08-13 | não referenciada por \input [V] |

Que comparam com o dicionário (vão para PXD): `tab_recall_blocagem.tex`, `tab_comprimento_descricoes.tex`, `fig_comprimento_descricoes.tex`, 3 linhas de `tab_vocabulario.tex` (vocabulário do dicionário, presentes na base, cobertura, OOV). [V]

---

### 8.4 Contradições e itens defasados, por fonte (listas completas)

#### Fase 1
- CONTRADIÇÃO: `proposta_tcc.docx` termina com "Junho de 2025"; o mtime é 2026-06-16 e todo o projeto é de 2026 (`proposta_tcc.docx`). Provável erro de digitação [S].
- CONTRADIÇÃO: SHA-256 do dicionário bruto registrado em `dados/processados/relatorio_limpeza.json` (`5348868e…`, 10-06) ≠ atual (`0e53255c…`); mtime do bruto 2026-10-31 18:30, embora `dados/brutos/` seja "imutável". O conteúdo lido por pandas é idêntico ao `dicionario_limpo.parquet` (comparação feita agora), então a mudança é de bytes, não de dados (provavelmente final de linha) [V fato; S causa]. O relatório não foi regenerado.
- CONTRADIÇÃO: diário de 2026-10-31 (#2) diz que a mudança foi propagada "exceto o `main.tex`" e o #1 diz "editar o `main.tex` só depois do aval formal do orientador"; o commit `dea0757` do mesmo dia reescreveu o `main.tex`, e o aval formal ainda não existe (`docs/pendencias_autor.md` C4) [V].
- CONTRADIÇÃO: ADR-0014 diz no cabeçalho que os demais documentos "ainda descrevem o desenho anterior" e, nas Consequências, que foram atualizados em 2026-10-31 (`docs/adr/0014-…md`) [V].
- CONTRADIÇÃO: CLAUDE.md trata a "proposta v3 aprovada" como fonte de verdade e o plano diz que ela é o `main.tex`; o `main.tex` foi reescrito no lugar e a v3 só existe no commit `9bb66d5` (sem tag) [V].
- CONTRADIÇÃO: ADR-0007 e ADR-0008 citam um "parecer do orientador (v2)" que não está no repositório; o único parecer versionado é o do avaliador (2026-08-15) [V].
- Defasado: cabeçalhos "Aceito" dos ADRs 0001, 0003, 0008 e 0009 não citam ADR-0019, 0021 e 0025 (SFT A/B, 4-bit resolvido, zero-shot passa a ser Qwen3.5-2B, contingência nova); ADR-0013 item 4 ainda diz LLaMA 3.2 3B [V].
- Defasado: `docs/plano_desenvolvimento.md` (status "proposto", "Última revisão 2026-09-17", MLflow, LLaMA, Gemma, Semanas) não foi tocado depois de 2026-10-31 [V].
- Defasado: `dados/brutos/README.md` e `docs/limpeza_dados.md` §2.5 condicionam a abertura dos dados a autorização (D7); desde 2026-11-25 os dados são tratados como públicos (ADR-0021, `pendencias_autor.md` C2) [V].
- Defasado: cabeçalho do protocolo diz "Última atualização 2026-10-31", mas contém a emenda de 2026-11-16; §5 cita `dados/processados/anotacoes.csv`, nome que não existe [V].
- Defasado: estatística "numero_estabelecimentos = 7" conta locais, não redes (8); o texto da v3 fala em "oito redes" (ver `distribuicoes_categoricas.csv`) [V].
- Ressalva: a prevalência de "abreviatura" (3,4%) mede só quatro padrões (`C/`, `S/`, `aprox.`, `und.`) e subestima a abreviação real (script 02, `tem_abreviatura`) [V].
- Lacuna: o diário não tem entradas de 09-28, 09-30 e 10-06; não há ata de reunião de orientação (`docs/reuniao_orientacao.md` é modelo vazio) [V].
- Lacuna: `dados/processados/anotacoes_amostra_cega.csv` tem `timestamp_anotacao` vazio nas 50 linhas, contra o protocolo §5 [V].
- Registro: `origin/main` está em `95ca8fc` (2026-09-17); o `main` local (`dea0757`) nunca foi empurrado; o trabalho saiu por `origin/feat/blocagem-e-fatia-principal`, inclusive o CSV da amostra cega com 50 descrições reais da ALTA [V].

#### Fase 2
1. **CONTRADIÇÃO (5.929 → 5.906).** `docs/retomada_sessao_2026-11-13.md` §7.4: "5.929 linhas do pool, 5.906 pares únicos (23 vistos dos dois lados, sem conflito)". Código (`montar_validacao_pxp`) e recontagem: só **2** pares vistos dos dois lados; os outros **21** são `incerto` removidos (2 + 21 = 23). Árbitro: código e dados [V].
2. **CONTRADIÇÃO (push).** `docs/retomada_sessao_2026-11-16.md` §9 ("commitados localmente, sem push"), `retomada_…_harness.md` §5 ("nenhum commit foi enviado ao remoto") e `pendencias_autor.md` B5 (11-25: d88b755, cf8d72e, 642d75b "sem push") × reflog: `origin/feat/blocagem-produto-x-produto` = d88b755 "update by push" em 2026-11-16 13:46:22; só cf8d72e e 642d75b estão sem push ("ahead 2"). O diagnóstico de 11-25 ("os 2 commits locais cf8d72e, 642d75b continuam sem push") está correto [V]. O remoto é público [R].
3. **CONTRADIÇÃO (datas da 1b).** `design-1b.md` (status: "T0 a T11 implementadas em 2026-11-13") e `tasks-1b.md` ("T0 a T12 … em 2026-11-13") × arquivos: pool anotado em 11-03, taxas T9 gravadas 11-03 18:28, sorteio T10 em 11-04 00:01; a retomada de 11-13 §3.1 diz que T0–T10 já estavam prontas antes de 11-13. Vale o mtime [V].
4. **Defasado:** `pendencias_autor.md` E3 ("diário sem entrada depois de 2026-10-31") × diário tem entrada de 2026-11-16 (commit 642d75b) [V].
5. **Defasado:** ADR-0016 e ADR-0018 dizem que o cabeçalho do ADR-0005 e o `main.tex` §4.1 "ainda não" foram atualizados; ambos foram (cabeçalho do 0005 cita 0016/0018; 4501620 alterou §4.1) [V]. ADR-0016 segue "Proposto" e o critério de aceite do Kappa na spec 001 continua desmarcado [R].
6. **Ambiguidade de arquivo:** `resultados/metricas/auditoria_parte_a_pxp.csv` (sem sufixo) mostra 100/100 (após correção pós-chave); o número principal combinado é o da 1ª passada, 99/100, que está em `auditoria_parte_a_pxp_1a_passada.csv` [V]. Quem citar o arquivo sem sufixo reporta o número errado.
7. **Inconsistência interna do ADR-0021:** linha de status "Itens 1, 2 e 6 aceitos"; corpo marca o item 7 "(aceito)"; `retomada_sessao_2026-11-25.md` diz "1, 2, 6, 7 aceitos" [V].
8. **Defasado:** `conflitos_dharma_ai.md` §0 item 3 ("C1/C2 viram bloqueio P0") × §4 do mesmo arquivo e ADR-0021 (C1/C2 encerradas no mesmo dia) [V].
9. **Defasado:** `pendencias_autor.md` A5 ("a planilha é embaralhada, então um pedaço anotado é amostra sem viés") × design-treino-pxp §11 (após a dedup de 11-20 a amostra é uniforme sobre pares de textos distintos, não sobre os 3.974) e ADR-0015 desfecho de 12-02 (B2 deixou de ser amostra sem viés) [V].
10. **Defasado:** ADR-0013 cabeçalho abre com "autorização escrita da TAIL pendente" e só depois traz a emenda de 11-16 que a dispensa; CLAUDE.md já reflete a emenda [V].
11. **Não comparável no tempo:** `treino_pxp.parquet` e `treino_pxp_resumo.csv` atuais (39.932 linhas, com 1.974 `autor_b2`) foram regerados em 2026-12-02; o valor do período (11-16) é 37.958 sem B2 [V] arquivo / [R] valor de 11-16. Idem `recall_blocagem_pxp.csv`, `particao_pxp.csv`, `vazamento_residual_pxp.csv`, `pares_tail_pxp*` (regerados 12-02 com os mesmos números).
12. **Estimativa superada:** "~430 positivos" da B2 (ADR-0015, design §8) — em 11-25 já havia 417 `match` com ~1/3 anotado; terminou com 1.087 (12-02) [V].
13. **Defasado:** ADR-0019 Contexto e ADR-0021 item 1 falam de LLaMA; modelo virou Qwen3.5-2B (ADR-0025, 12-01) [V].

#### Fase 3
- CONTRADIÇÃO (horário do smoke LoRA `a8af331e`): `docs/retomada_sessao_2026-12-02_noite.md` §4 diz DONE 23:22:37Z; o registro `execucao_pxp_validacao-lora-smoke-r1_a8af331e….json` diz `terminou_em` 2026-12-03T00:36:09Z (provavelmente hora do `acompanhar`). O registro é o árbitro do arquivo, mas o campo parece medir a observação, não o fim [V]/[S].
- CONTRADIÇÃO (causa do smoke falho): a retomada cita `Can't initialize NVML`; o `erro_final` gravado no registro é só a cauda do log de download do modelo, sem essa mensagem [V]. Causa fica [R].
- CONTRADIÇÃO (sha do sintético): docs citam `f4734022…`, manifestos do 05 citam `4b09fff8…`. Não é divergência: o primeiro é sha dos bytes, o segundo do conteúdo (`hash_insumo`); ambos conferem hoje [V].
- CONTRADIÇÃO (versão da biblioteca): API registra `v0.5.9+unknown` em todas as tasks; webapp mostrou `v0.5.10+unknown` para o mesmo modelo [V]/[R]. ADR-0021 item 5 (versão) segue proposto.
- CONTRADIÇÃO (triagem, ADR-0022 vs `calibracao.json`): o ADR diz "3 de 152 pares… IC95% superior 5,0%" (RESTANTE só alta); o `calibracao.json` traz `fn_no_R_sobre_positivos` 3/85 = 3,5% com IC sup. 8,9% e R = 159 na calibração. Métricas diferentes (denominadores diferentes); o número 152 não está no JSON [V]/[R].
- Defasado: `docs/formulario_upload_datasets_2026-12-02.md` marca teste, TAIL e SFT como "a fazer"; a retomada 12-01 noite §14 diz os 4 registrados no catálogo [V]/[R].
- Defasado: comentário em `configs/finetuning_pxp.yaml` diz "splits train (39.034)"; o SFT usado tem 41.071 [V].
- Defasado: `docs/retomada_sessao_2026-12-03_treino-completo.md` §7.1 diz `VARIANTES_ABLACAO = ("sem_sintetico",)`; hoje inclui `sem_tail` (mudança de 12-06) [V].
- Defasado: `docs/decisao_mais_sinteticos_pxp_2026-12-01.md` fala em "variante `com_sintetico`" e razão 2,0; depois da reconstrução da B2 a razão com sintético é 2,48 (estado consolidado 12-02) e a variante é `sem_sintetico` [V].
- Defasado: ADR-0022 "Contexto" (18.218 positivos em 39.034; 339 `autor_b2`) descreve o treino de 22/11, não o usado (41.071; 1.079 match `autor_b2`) [V].
- Defasado: `pendencias_autor.md` D3, D7 (ClearML, `SAMSARA_PUBLIC_KEY`), D10/D11 ainda abertos (`[ ]`) com texto de 11-27, embora cumpridos/obsoletos pelas atualizações datadas no fim do arquivo [V].
- Potencial circularidade não registrada em ADR: o gerador dos 1.139 positivos de treino é o deployment "Luna" (= `gpt-6-luna`, [R] memória), o mesmo modelo usado na fase 4 como baseline externo; `pendencias_autor.md` (12-06) pede ao autor para confirmar essa afirmação no texto [V]/[R].
- Item para a fase 5 (não verificado aqui): `pendencias_autor.md` (12-06) diz que `revisions/best/` na plataforma guarda o checkpoint-200; a retomada 12-03 afirma que o adaptador usado é o do passo 1.400 por `load_best_model_at_end`. O `lora_path` das importações é a raiz do `model_id`, sem `revisions/…` [V]; qual peso o vLLM carregou não foi conferido nesta fase.

#### Fase 4
1. CONTRADIÇÃO — quem rodou as chamadas do Luna: memória `baseline-luna-script-pronto-2026-12-04.md` ("Teste do Luna rodado pelo autor") e `docs/pendencias_autor.md` D8 ("Quem roda as chamadas é o autor… o Claude só escreve e testa") × `docs/registro_sessoes_luna_semtail_2026-12-06.md` §1.1 R4 e transcrição `f1507943` (12:33 "rode `minima`", 12:51 "rode `teste`"): **o Claude rodou, a pedido explícito do autor**. Árbitro: transcrição [V].
2. CONTRADIÇÃO — exposição da chave: `docs/pendencias_autor.md` l.164 ("a chave nunca foi lida nem gravada pelo Claude") × registro §4 item 3 e memória ("o conteúdo do `.env` entrou no contexto… consta na transcrição em disco"). Vale o registro mais recente; rotação recomendada [R].
3. CONTRADIÇÃO (nuance) — "870 de 870 chamadas HTTP 200" (registro, `main.tex` l.516 "todas bem-sucedidas") × JSONL com 871 registros, um HTTP 429 que esgotou 6 tentativas e foi reemitido. Os 870 registros válidos estão corretos; o texto omite a falha transitória [V].
4. DEFASADO — PDF "46 páginas" (`pendencias_autor.md`, compilação das 14:19) × `main.log` atual: 47 páginas (compilação das 16:08 com a ablação) [V].
5. CONTRADIÇÃO de redação — `main.tex` l.543 "Com desempenho equivalente…" × l.467/552 ("não há diferença detectável", "ausência de evidência") e regra dos pré-registros ("nunca escrever equivalente") [V].
6. DEFASADO — `main.tex` l.318/320 (treino e inferência "na infraestrutura da Dharma-AI", "exclusivamente") e l.541–543 (custo e argumento operacional "não medido") frente à inferência local medida (L1 reproduz L0; M8 aceitável) [V].
7. Imprecisão — `main.tex` l.431 "16 minutos de execução (20 minutos contando a fila)": webapp dá 3+16 = 19 min; o registro dá 20,5 min (inclui fechamento) [V].
8. DEFASADO — `docs/pendencias_autor.md` não tem entrada sobre a ablação sem TAIL nem sobre o descarte do Plano 1; l.160 (seção de 12-03) ainda fala em "trilha de busca de hiperparâmetros (combinada para depois…)" [V].
9. DEFASADO — `CLAUDE.md`, bloco "Estado em 2026-12-02": "nenhum job real enviado ainda" [V].
10. DEFASADO — `docs/diario_pesquisa.md` só tem entrada de 12-06 para a inferência local; nada de 12-04, do Luna nem da ablação [V].
11. Fragilidade de pré-registro (inferência local): "1. Aprovo." às 18:28 veio antes da v1 final (~18:57) e da última edição do script (18:33); o sha registrado é o final. `scripts/comparar_inferencia_local_pxp.py` não tem sha no pré-registro e foi editado às 23:09, depois de `comparacao_teste.csv` (23:02); o pré-registro §1 cita `metricas_binarias`/`ic_bootstrap`, o script usa `metricas_ponderadas`/`ic_ponderado` (coerente com o ΔF1 ponderado do H2, mas não é o texto literal) [V].
12. Ambiguidade — registro §2.2: "limiar P2 0,90625 (`pxp`: 0,891; IC [0,484; 1,0])": o IC [0,484; 1,0] é da `sem_tail`; o do `pxp` é [0,531; 1,0] [V].
13. Não verificável — "sintéticos gerados pelo mesmo serviço/deployment do Luna" (memória: "deployment Luna"; `main.tex` l.555: "mesmo serviço"): só o cabeçalho dos YAMLs diz "deployment Luna"; o deployment real vinha de variável de ambiente (`gpt-6-luna` ou `gpt-6-luna-BID`). A redação do `main.tex` ("mesmo serviço") é a defensável [V].
14. Pequena — `docs/pendencias_autor.md` D8 fala em "três deployments (Luna, Terra e Sol)"; `docs/plano_benchmark_gpt6_luna_2026-12-04.md` lista quatro (inclui `gpt-6-luna-BID`) [R].
15. DEFASADO — `docs/indice_planos_2026-12-04.md` corpo ("Nada foi… chamado em API paga") e `docs/desenho_baseline_luna_2026-12-04.md` R2b ("o autor roda"): têm aviso de atualização no topo ou seção final, mas o corpo ficou histórico [V].
16. Risco de commit — `configs/template_prompt_pxp.yaml` (sha fixado por três pré-registros) está **não rastreado**; `dados/processados/anotacoes*.csv` está des-ignorado (`.gitignore:81`) → `git add -A` levaria as planilhas [V].

#### Referências e fundamentos
- CONTRADIÇÃO (supervisão distante): `ADR-0015:21` abandona a regra marca+unidade; o `main.tex` ainda a declara como mecanismo de treino em 102, 109, 240, 278 e diz em 431 que "o restante vem da supervisão distante e da aumentação". Árbitro: código (`03`, origens `neg_tamanho`, `pos_*`, `autor_b2`, `tail_*`, `sintetico_gerador`) — não há supervisão distante. [V]
- CONTRADIÇÃO (score): `main.tex:302` descreve a probabilidade de A "normalizada entre as duas alternativas" (o ideal do ADR-0019 item 3); o modelo reportado usa a fração de 64 amostras (`ADR-0019:38-39`; `finetuning_pxp.yaml:113-114`; `main.tex:557`). P(A) exato só existe na inferência local (L1), que não está no texto. [V]
- CONTRADIÇÃO (recall da blocagem p×p): `main.tex:333` diz "etapa em execução"; `resultados/metricas/recall_blocagem_pxp.csv` já tem TF-IDF k=20 = 0,938 (congelado em 2026-11-03, `blocagem_pxp.yaml:3-6`), e `tab_recall_blocagem_pxp.tex` existe sem `\input`. [V]
- CONTRADIÇÃO (marcadores vencidos no `main.tex`): "[a definir: unidade de partição dessa fatia]" (295) e "[a definir: tamanho]" (196, 280) já estão decididos (componente conexo τ = 0,7; 290 pares). [V]
- CONTRADIÇÃO (métricas prometidas × entregues): Recall@K/MRR e embeddings genéricos prometidos em 241, 245, 331, 340, 342; não reportados (426; `avaliacao.yaml:8-9,29`). Spec 002 e 004 ainda pedem 7 métodos e Recall@K. [V]
- Defasado: skill `avaliacao-baselines:22,24,25` e `ADR-0008:15` dizem LLaMA 3.2 3B zero-shot e "5 baselines clássicos"; vigente é Qwen3.5-2B (ADR-0025) e 4 lexicais. Skill `maquinaria-dharma-ai:28` ainda diz `meta-llama/Llama-3.2-3B-Instruct`. [V]
- Defasado: skill `reprodutibilidade-ml:11` diz "Tracking do treino: ClearML da plataforma"; ADR-0024 tirou o ClearML; spec 004 RF10 ainda diz "exportado do ClearML (ADR-0020)". [V]
- CONTRADIÇÃO (ids A/B): `ADR-0025:19` diz que "os do Llama (32 e 33) deixam de valer"; `finetuning_pxp.yaml:120-122` e `CLAUDE.md` registram A = 32 e B = 33 lidos do `tokenizer.json` do Qwen (sha 5f9e4d49…). Os valores coincidem; o ADR não foi atualizado e pode induzir leitura errada. [V]
- CONTRADIÇÃO (versões da plataforma): `03_treino.md:8` dá torch 2.11.0 e transformers 5.20.2 no lock da `main`; `07_como_descrever:16` dá torch 2.14.0 no lock de v0.5.10; `ADR-0025:13` fala em `transformers>=5.16.1`; `main.tex:318` e `tab_execucao_treino_pxp` registram v0.5.9 (API) e v0.5.10 (web). Nenhuma versão de TRL/PEFT efetivamente executada foi lida de run. [V]
- CONTRADIÇÃO (o que pode ir ao PDF): `apoio-dharma/referencia/07_como_descrever_no_tcc.md:10,58` exige consentimento escrito e diz que nomes de tiers (`h100-half` etc.) são confidenciais; `ADR-0021:8,17` e `CLAUDE.md` registram autorização informal suficiente e permitem descrever a plataforma; o `main.tex:318` e `tab_execucao_treino_pxp.tex` imprimem o tier `h100-x1` e o id da task. Vale o ADR-0021 (mais recente, decisão do autor), mas o doc 07 está defasado. [V]
- Defasado: `proposta_tcc.docx` (rodapé "Junho de 2025", mtime 2026-06-16) não é a "proposta v3" que o `CLAUDE.md` chama de fonte de verdade: tem 3 candidatos SLM, compara Bi-Encoder e híbrido e não tem referências. A v3 com referências só existe como `main.tex` versionado. [V]
- Pequena divergência: `main.tex:286` "Kappa superior a 0,75"; `protocolo:96` e `ADR-0005:9` "≥ 0,75". [V]
- `main.tex:286` ainda descreve o intervalo planejado de sete dias como se fosse norma; ADR-0016 (que registra o desvio) segue "Proposto", e o cabeçalho do ADR-0005 já cita o ADR-0016 como emenda. [V]
- Skill `protocolo-anotacao-em:42` diz que `incerto` é adjudicado "por consulta ao dicionário canônico oficial"; não menciona a fonte `autor:` do ADR-0018. [V]

#### Resultados
- CONTRADIÇÃO (TAIL, l.508): o texto diz que o Cross-Encoder ficou "abaixo … dos baselines lexicais (0,296 a 0,543)", mas o BM25 tem F1 0,296 < 0,318 do CE (`avaliacao_tail_metricas.csv`). E "com a PR-AUC … o resultado é o mesmo": a PR-AUC do CE (0,434) supera a do Qwen ZS (0,406) e a do Levenshtein (0,429). Árbitro: o CSV. [V]
- CONTRADIÇÃO leve (custo, l.541 × `docs/custo_computacional_lora_vs_luna_2026-12-06.md` l.22–23): o texto põe 4–11% como a utilização "depois" da carga; o doc diz que 4–11% é a média da execução e que, depois da carga, a GPU fica em 15–18%. [R]
- CONTRADIÇÃO de legenda: `fig_curvas_treino_pxp.tex` diz "a partir do teste … anotado"; a figura vem do `trainer_state.json`. Bug em `scripts/06_avaliacao_exportacao.py` l.2023/2143. [V]
- Validação com 25 (l.431) e 24 (l.441, 481, 549) positivos: os dois estão certos (5.906 contra 1.129 dentro da blocagem), mas o texto não liga um ao outro. [V]
- 5.929 (`vazamento_residual_pxp.csv`) × 5.906 (parquet): explicado em B.1 (2 pares duplicados por sentido + 21 incerto). Não é erro. [V]
- Defasados no main.tex: l.196 e l.280 "[a definir: tamanho do conjunto de teste de cada fatia]" (o p×p tem 290); l.295 "[a definir: unidade de partição dessa fatia]" (componentes conexos com τ=0,7, `particao_pxp.csv`); l.333 "a medição do seu recall é etapa em execução" (feita em 2026-12-02, `recall_blocagem_pxp.csv`: 0,938 por par e 0,970 por âncora com TF-IDF k=20); l.381 "a proporção entre match e não-match será conhecida somente após…" (já conhecida); l.316/318 em tempo futuro ("será conduzido", "serão executados") para algo já feito; Resumo e Abstract (l.102, 109) sem nenhum resultado e ainda com a fatia produto × dicionário como secundária "avaliada separadamente" (decisão de 06/12: pxd cortado). [V]
- Ausentes do texto, com resultado em arquivo: vazamento residual de 28,4% (23 de 81 pares positivos do pool cego caem em partições diferentes; relevante para a frase "nenhum produto aparece em mais de uma partição", l.295, que vale por produto e não por SKU); recall da blocagem p×p; tamanhos da partição; auditoria parte A (99–100%); inferência local (H1 aceita; M8 aceitável, M4 não). [V]
- Templates não removidos: 5 tabelas do template (Regressão Logística, "Dataset de Clientes") seguem em `latex/tcc_artigo/tabelas/`, órfãs. [V]
- `revisions/best/` da plataforma guarda o checkpoint-200, não o 1.400; a inferência local usou `weights/` (= 1.400). As inferências na plataforma usaram o modelo salvo com `load_best_model_at_end` (1.400) [R] (docs/registro_sessao_inferencia_local_2026-12-06.md l.35–36).

#### Inventário
- CONTRADIÇÃO (Makefile): o briefing diz que `finetuning` roda o 05 sem subcomando e que `clean` apaga anotações e `limiares_pxp.csv`. Isso vale no HEAD `642d75b`; na árvore de trabalho já foi corrigido, mas não commitado (`git diff HEAD -- Makefile`) [V].
- CONTRADIÇÃO (`lote_sintetico_pxp.py`): o pré-registro do lote congela `e45ea01b…`; o arquivo atual é `8291f0ee…`. A explicação está em `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md` (desvio `vazamento_global`), mas nenhum documento registra o sha novo [V]/[R].
- Defasado: o comentário de `configs/finetuning_pxp.yaml` diz "splits train (39.034)", mas o SFT vigente `4dcbc8f0` tem 41.071 linhas (39.034 era o treino sem sintético antes da triagem B2). O YAML está congelado e não pode ser editado sem descongelamento [V].
- Defasado: as docstrings do 03 ("teste_pxp pendente"; "Pendentes: … TAIL e ingestão do teste anotado"), do 04 ("LLaMA 3.2 3B zero-shot", "Pendentes … T12"), do 05 ("Dois adaptadores … pxd secundário"; o modelo do zero-shot é Qwen, mas o método se chama `llama_zero_shot`), do `inferencia_local_pxp.py` ("pré-registro (versão 0, rascunho)", quando a v1 foi aprovada; a lista do CLI omite `energia`), do harness ("T1 a T7") e a tabela do `scripts/README.md` (04 "+ LLaMA zero-shot"; 06 consome `modelos/`). Os scripts 04, 05, 06, o harness e o `inferencia_local` estão congelados: mexer na docstring quebra o sha [V].
- CONTRADIÇÃO (ClearML): `pyproject.toml` diz "o tracking do treino é o ClearML da plataforma, ADR-0020", e o comentário `curvas.task_id` de `exportacao_resultados.yaml` fala em "Task id do ClearML". Já o CLAUDE.md, `finetuning_pxp.yaml` (`report_to: none`) e o 05 dizem que não há ClearML (ADR-0024; curvas pelo `trainer_state.json`) [V].
- CONTRADIÇÃO (VRAM): o ADR-0021 e o CD-20 (`docs/conflitos_dharma_ai.md`) falam em "VRAM real ~40 GB (H100 MIG)", e o doc de custo registra H100 80 GB inteira (`h100-x1`, confirmada pelo autor em 2026-12-01 no comentário do YAML) com pico de 65,7 GB na inferência [R].
- CONTRADIÇÃO (abertura dos dados): `dados/processados/README.md` diz "abertura ainda não autorizada", e o CLAUDE.md diz que os dados do ALTA e da TAIL são públicos (2026-11-25) [V].
- Defasado: a contagem de testes nos documentos para em 2.294; hoje são 2.403 passando e 1 pulado [V].
- Defasado: `scripts/README.md` diz que o `.gitignore` deixa versionar `anotacoes*.csv` como "única exceção", mas `pool_cego/lote_*.csv` (a anotação que gerou a validação) fica fora do git [V].
- Observação: `teste_fluxo_generator.py` só faz parse em Python ≥ 3.14 (`except A, B:`). O executor externo roda em 3.12; hoje ele só importa `piloto_sintetico_orquestracao.py`, que faz parse em 3.12 [V].

#### Sessões
- CONTRADIÇÃO: o `CLAUDE.md` (seção Maquinaria) ainda diz "**Nunca** usar Model Evaluator…", mas em 2026-12-02 20:57 (7e909650) o autor deu aval para editar o CLAUDE.md e liberar o Evaluator determinístico. Ou a edição não foi feita, ou foi revertida. Árbitro: o texto atual do `CLAUDE.md`, que mantém a proibição. [V]
- CONTRADIÇÃO: o `CLAUDE.md` e o ADR-0013/0014 ainda tratam produto × dicionário como "fatia secundária", mas em 2026-12-06 23:28 (5c6eb344) o autor cortou o pxd do TCC. Nenhum doc registra o corte ainda (busca em `docs/pendencias_autor.md` e `docs/diario_pesquisa.md` sem resultado). [V]
- ADR-0015: o aceite formal (2026-12-01, E6) está só nos docs. Nas transcrições aparece apenas o aval à direção em 2026-11-13 e a aprovação da emenda do item 3 (via ADR-0022) em 2026-12-01 01:56. [V] para a ausência na transcrição, [R] para a data do aceite.
- ADR-0016 (reteste com intervalo curto) segue com status **Proposto**: o autor aceitou o reteste em 2026-11-16 mas não revisou o texto do ADR (cabeçalho do ADR-0016). [R]
- A data do ADR-0022 no cabeçalho ("aprovada em 2026-11-27; confirmada em 2026-11-30") bate com as transcrições (27/11 18:14 e 30/11 23:46). [V]
- A data do ADR-0025 (2026-12-01) bate com a transcrição (01/12 20:09). [V]
- As datas dos pré-registros (Luna 2026-12-04, sem TAIL 2026-12-06, inferência local 2026-12-06) batem com as linhas "Autor: aprovado em…" dos docs e com as transcrições. [V]
- O descarte do Plano 1 bate com `docs/registro_sessoes_luna_semtail_2026-12-06.md`. Esse doc diz que a sessão 2ec51277 "foi interrompida logo no início"; a transcrição mostra 1 mensagem só, às 15:52 de 04/12. [V]
- "Encerramento da B2": o doc fala em "B2 encerrada"; a transcrição mostra que a decisão foi dada às 13:50 de 02/12 numa sessão de preparar prompt (304fc2f7) e repassada às 13:57 à sessão de trabalho (ccb8165f). [V]


---

## 9. Pendências abertas

Números entre parênteses remetem à auditoria (seção 8) ou aos itens de `docs/pendencias_autor.md`.

### 9.1 Só o autor (decisão ou execução)

| Pendência | Por que importa | Marca |
|---|---|---|
| Aval a esta base (para ela virar a referência) e ao plano de reescrita do `main.tex` | Pré-condição combinada em 07/12 | [V] |
| Conferir e apagar `test.py`; rotacionar o que for credencial real; rotacionar a chave do Azure (8.1 #1, #2) | Repositório público | [V]/[R] |
| Commit seletivo e push; backup fora da máquina de anotações e `resultados/` (B1, B3, B5; #3, #4) | Três semanas de trabalho e toda a evidência sem cópia; shas dos pré-registros valem pelo commit | [V] |
| Aprovar o ADR-0023 com o corte total do p×d (#6) | Base documental da reescrita | [V] |
| Aceitar ou revisar o ADR-0016 (#25) | Desvio do reteste citado no texto | [V] |
| Decidir o que entra da inferência local no texto e por onde saem as tabelas (06 com descongelamento ou script auxiliar) (#13) | Seção de custo desatualizada | [V] |
| Decidir os preços: obter fonte ou retirar dólares (#15) | Números sem fonte no texto | [V] |
| Verificar referências em fonte primária (LoRA, Qwen, McNemar, Kappa, bootstrap, métodos lexicais, software) e a forma de citar a TAIL (#23, #24) | Texto técnico sem citação | [V] |
| Revisão manual dos 18 erros do LoRA (opcional; a análise de erro é só heurística) | Objetivo específico de análise de erro qualitativa | [V] |
| Decidir o Model Evaluator determinístico (#27) | `CLAUDE.md` × aval de 02/12 | [V] |
| Destino do `proposta_tcc.docx` e tag `proposta-v3` (#5) | Régua da proposta | [V] |
| Preparar a defesa (slides, ensaio; checklist é template) | Defesa até 18/12 | [V] |

### 9.2 Orientador e terceiros

| Pendência | Com quem | Marca |
|---|---|---|
| Aval formal (C4): ADR-0013/0014 e o corte do p×d, protocolo, partição τ=0,7, validação de 25 positivos, vazamento 28,4%, desvio do reteste, versão de 07/12 (#31) | orientador | [V] |
| Patente/registro antes da defesa (#32) | orientador | [V] |
| Preço da hora `h100-x1`, preços e cota do `gpt-6-luna`, teto numérico da chave | Contato da Dharma-AI (Dharma) | [R] |
| Aviso: `revisions/best/` guarda o checkpoint-200 (#37); aviso de que o download foi resolvido | Dharma (contatos da Dharma-AI) | [R] |
| Forma de citação da TAIL | TAIL | [V] |
| Descadastrar `zz-tcc-teste-rotulado` do catálogo | Dharma / autor | [R] |

### 9.3 O que o Claude pode executar com o aval do autor

| Tarefa | Restrição | Marca |
|---|---|---|
| Escrever o ADR-0023 (corte total) e as sincronizações (ADR-0013/0014, specs 001/003/004, `CLAUDE.md`, `pendencias_autor.md`) | aval por arquivo | [V] |
| Reescrever o `main.tex` como TCC final, por blocos revisados (itens #7–#22) | skill `abnt-latex`; compilar com `make latex DOC=tcc_artigo` | [V] |
| Ajustar o script 02 para tirar a comparação com o dicionário das tabelas de EDA e regerar | 02 não está congelado; tabelas geradas nunca à mão | [V] |
| Corrigir o `\fonte` da figura de curvas no 06 (#21) e, se decidido, gerar as tabelas de custo/inferência local | descongelamento registrado + aval | [V] |
| Notas de atualização nos ADRs, skills e specs defasados (#26, #28) | aval | [V] |
| Atualizar `pendencias_autor.md` e o diário a partir desta base (#29, #30) | aval | [V] |
| Buscar referências em fonte primária para o autor verificar (#23) | nunca de memória; nada no `.bib` sem verificação | [V] |
| Preparar a lista para o orientador (#31) e um roteiro de slides | — | [S] |

### 9.4 Pendências por fonte (listas completas)

#### Fase 1
| Pendência | Quem decide / executa | Marca |
|---|---|---|
| Aval formal do orientador ao ADR-0013/0014 e ao protocolo (ata ou e-mail) | autor + orientador | [V] (C4 aberta) |
| Conversa sobre patente/registro antes da defesa (rec. 3 do parecer) | autor + orientador | [V] (`main.tex` linha 416) |
| Refazer a justificativa do modelo-base para o Qwen3.5-2B (rec. 1 do parecer) | autor; Claude redige | [S] |
| Criar ou dispensar a tag `proposta-v3` (D14) | autor | [V] |
| Destino de `proposta_tcc.docx` na raiz (B4) | autor | [V] |
| Amostra cega publicada no remoto (B2): manter ou remover | autor | [V] |
| Dicionário bruto com SHA divergente: regenerar `relatorio_limpeza.json` (rodar o 01) ou restaurar o arquivo | autor decide; execução fora desta varredura | [V] |
| Atualizar cabeçalhos dos ADRs 0001, 0003, 0007, 0008, 0009, 0013, 0014 | autor aprova; Claude edita | [V] |
| Formalizar o corte do p×d (rascunho ADR-0023 ainda "Proposto"; corte decidido em 12-06) | autor | [V] |
| Entradas do diário que faltam (09-28, 09-30, 10-06) e atas de orientação | autor | [V] |

---

#### Fase 2
| Pendência | Origem | Quem decide/executa | Estado | Marca |
|---|---|---|---|---|
| Aval formal do orientador (C4): ADR-0013, 0014, 0016, 0018, partição τ=0,7, validação com 25 `match`, vazamento 28,4%, protocolo | pendencias C4 | autor + orientador | aberta | [V] |
| ADR-0016 de "Proposto" para decisão final (ou anotar o complemento de 150 pares com intervalo válido) | ADR-0016 | autor | aberta | [V] |
| Trava de data no `--reteste` | ADR-0016 Consequências | Claude, com aval | não implementada | [R] |
| Push de cf8d72e/642d75b e commit de tudo que é posterior a 11-16 (B5); nunca `git add -A` | pendencias B5, B3 | autor | aberto | [V] |
| Backup fora da máquina (B1); amostra cega pública (B2); `proposta_tcc.docx` na raiz (B4) | pendencias B | autor | abertas | [R] |
| E1 (T13: protocolo §2.2, plano 1.4.3, `docs/resultado_blocagem_pxp.md`), E2 (`main.tex` com limitações da validação e vazamento), E3 (diário), E4 (ADR da partição?), E7 (tabela de abreviações) | pendencias E | autor | abertas | [V] |
| `tab_recall_blocagem_pxp.tex` fora do `main.tex`; parágrafo da blocagem p×p diz "etapa em execução" | diagnóstico §4; pendencias (12-06, item 5) | autor | aberta | [R] |
| Tabela do Kappa no `main.tex` (`% [VERIFICAR]`), declarando os 39 min | retomada harness §5 | Claude via 06, com aval | [R] não verifiquei se feita |
| 7 edições de spec do plano-harness §5 e decisão sobre ADR do congelamento | plano-harness §5 | autor | parte emendada em 11-27 [R]; sem verificação item a item | [R] |
| G1 tempo real do pool | pendencias G1 | autor | aberta (timestamps: ~1,5 h ativas em 11-03) | [V] timestamps |
| E8: conferir que as origens `tail_*` não usam resultado do benchmark como rótulo (ADR-0013 item 7) | pendencias E8 (11-27) | autor | aberta | [R] |
| Poder estatístico do teste (290) e da TAIL (30 positivos) não calculado | plano-harness §6 | Claude/autor | aberto | [R] |
| Planilhas cegas do teste de fluxo (45 + 39 itens) e nota datada em `docs/` | memória teste-fluxo | autor | não preenchidas até 11-27; superado pelo ADR-0022 | [R] |

#### Fase 3
| Pendência | Quem decide/executa | Marca |
|---|---|---|
| `make check` completo após os fixes do 06 (12-03) e antes de commit | Claude roda, autor pede | [R] |
| Commit de todo o trabalho (nada commitado desde 11-16), por caminho, sem `anotacoes*.csv`/`proposta_tcc.docx` | autor | [V] |
| Ablação `sem_sintetico`: id `88d77d31` obsoleto (treino antigo), nunca rodada; sem ela o efeito do sintético é "não medido" | autor | [V] |
| D13: 6 positivos `autor_b2` com conflito de variante seguem no treino | autor | [R] |
| Auditoria cega de ~50 dos 670 `match` da triagem (ancoragem) | autor | [R] |
| P2 (legenda da ablação no 06) não aplicado | autor (aval), exige descongelamento do 06 | [V] |
| λ (preço real) não medido; crédito +US$ 3 não confirmado | autor/Dharma | [R] |
| Descadastrar `zz-tcc-teste-rotulado` do catálogo | autor | [R] |
| Declarar no texto: cortes posteriores do lote, desvio do vazamento global, viés de unidade (40,8% vs ~8%), B2 enviesada pela triagem, escolha do Qwen sem comparação publicada, saturação do score (LoRA: 31 scores distintos; 1.025/1.129 em 0 na validação) | autor (texto) | [V]/[R] |
| Confirmar e declarar que o gerador dos sintéticos é o mesmo `gpt-6-luna` do baseline externo | autor | [R] |
| Entrada do diário para 11-26 a 12-03 | autor (Claude pode propor) | [V] |
| Busca de hiperparâmetros: combinada, não iniciada (sem ADR) | autor | [R] |
| Avisar os contatos da Dharma-AI e "acessos" que o download foi resolvido | autor | [R] |

#### Fase 4
| # | Pendência | Quem decide / executa | Marca |
|---|---|---|---|
| 1 | Levar a inferência local ao `main.tex` (custo, l.318/320, l.541–543) e decidir tabelas (06 com descongelamento × script auxiliar) | autor decide; Claude redige com aval | [V] |
| 2 | Corrigir "desempenho equivalente" (l.543) e resolver marcadores l.196, 278, 280, 295, 333, 346, 416, 518 | autor | [V] |
| 3 | Fonte primária dos preços (hora `h100-x1`, Luna/Azure) ou rebaixar o trecho a faixa/limite superior | Contato da Dharma-AI / autor | [R] |
| 4 | Rotacionar a chave do Azure | autor | [R] |
| 5 | Commit e push seletivos (nunca `git add -A`; incluir `template_prompt_pxp.yaml`, `.env` no `.gitignore`; os shas dos pré-registros valem pelo commit) | autor | [V] |
| 6 | Backup de `resultados/` (ignorado pelo git; contém toda a evidência desta fase) e dos pesos em `~/tcc-local-inferencia/` | autor | [V] |
| 7 | Avisar os contatos da Dharma-AI: `revisions/best/` guarda o checkpoint-200 | autor | [R] |
| 8 | Notas de aval em ADR-0019/0021, AGENTS §2, CLAUDE.md (estado de 12-02 defasado), spec 004 RF11 refletindo inferência local | autor (aval) | [R] |
| 9 | `\fonte` errado em `fig_curvas_treino_pxp.tex` (exige editar o 06 com descongelamento) | autor (aval) / Claude | [V] |
| 10 | Atualizar `docs/pendencias_autor.md` (ablação, Plano 1) e `docs/diario_pesquisa.md` (12-04, Luna, ablação) | Claude com aval | [V] |
| 11 | Opcionais fora dos pré-registros: `sem_tail` no benchmark da TAIL (D8), `sem_sintetico` (YAML pronto), GGUF, quantização pela plataforma (P1) | autor | [R] |
| 12 | Revisão manual dos 18 erros do LoRA (a análise de erro é só heurística) | autor | [V] texto l.498 |
| 13 | Preparar a defesa (18/12); `docs/checklist_defesa.md` ainda é template | autor | [R] |

#### Referências e fundamentos
| Pendência | Quem decide/executa | Marca |
|---|---|---|
| Verificar em fonte primária e decidir se entram no .bib: LoRA, Transformers, TRL, PEFT (como software), Qwen3.5-2B (cartão), MLX, McNemar, Kappa de Cohen, bootstrap, TF-IDF, BM25, Levenshtein, Jaccard, PR-AUC/average precision, supervisão distante, negativos difíceis, pós-estratificação — hoje todos sem `\cite` (A.3) | autor (verificação pela skill `verificacao-citacoes`); Claude pode buscar, nunca de memória | [V] |
| Forma de citar a TAIL (`main.tex:278,346`), sem venue nem BibTeX válido | autor com a TAIL | [V] |
| Completar autores truncados ("and others") de konda2016, mudgal2018, silva2021 e checar DOIs das 13 entradas sem DOI; registrar onde/quando cada uma foi verificada (a skill só lista) | autor | [V] |
| Conferir no PDF os números atribuídos a brunner2020 (27,5%), li2020 (29%, metade dos dados), reimers2019 (65 h → 5 s), silva2021 ("maior e-commerce") | autor | [V] |
| Verificar a bibliografia candidata da TAIL, em especial Zhang et al. (2025, EDBT) e Gazzola et al. (2025, STIL, AI-PAVE-Br), que podem afetar a afirmação de lacuna (`main.tex:225,407`) | autor | [R] |
| Parecer rec. 1: justificar o modelo-base "com apoio na literatura" — hoje a escolha é por conselho operacional (ADR-0025:7) | autor com orientador | [V] |
| Fontes de preço: GPU-hora do `h100-x1` e preço real do Luna no Azure (`main.tex:518` `[a confirmar]`) | Contato da Dharma-AI (Dharma) / autor | [V] |
| Fonte para a faixa Kappa ≥ 0,75 e para o intervalo de 7 dias, ou declará-los convenção do projeto no texto (ADR-0016:6) | autor | [V] |
| Sincronizar `main.tex` com ADR-0015 (supervisão distante), recall da blocagem p×p, marcadores `[a definir]` vencidos, Recall@K/MRR e embeddings, descrição do score (K=64) | autor (aval) / Claude (redação) | [V] |
| Incluir no `main.tex` (se o autor quiser) a inferência local e a quantização M8/M4, com suas cautelas (memória por métricas diferentes; energia estimada) | autor | [V] |
| Atualizar skills `avaliacao-baselines`, `maquinaria-dharma-ai`, `reprodutibilidade-ml`, `protocolo-anotacao-em`, spec 004 RF10 e ADR-0008/ADR-0025 item 4 | autor (aval) / Claude | [V] |
| Remover siglas não usadas (QLoRA, NDCG, MAP, VRAM) ou usá-las | autor | [V] |
| Fichamentos: nenhum dos 15 trabalhos tem fichamento (`docs/fichamento.md` é template) | autor | [V] |

#### Resultados
| Pendência | Quem decide/executa | Marca |
|---|---|---|
| Corrigir l.508 (BM25 e PR-AUC na TAIL) | autor (texto) | [V] |
| Corrigir `FONTE_FIGURA` no 06 para a figura de curvas e regenerar | autor aprova; Claude pode editar o 06 | [V] |
| Ajustar l.541 sobre a utilização da GPU (média da execução, não "depois da carga") | autor | [R] |
| Fonte primária dos preços de GPU-hora e do Luna (já marcada "[a confirmar]" em l.518) | autor / contato da Dharma-AI | [R] |
| Decidir se a tabela de custo inline vira arquivo gerado (minutos e VRAM hoje só em print) | autor | [V] |
| Ligar 25 e 24 positivos numa frase (l.431) | autor | [V] |
| Remover do texto o que é PXD (tab_recall_blocagem, comprimento vs dicionário, linhas do dicionário no vocabulário, 1.500/1.593, cod_padrao, Resumo/Abstract) e trocar l.333 pelo recall p×p (`tab_recall_blocagem_pxp.tex`) | autor (decisão de 06/12) | [V] |
| Preencher os "[a definir]" defasados (l.196, 280, 295) e reportar o vazamento residual de 28,4% | autor | [V] |
| Levar a inferência local e a quantização ao main.tex (hoje ausentes) | autor (adiado por decisão dele) | [R] |
| Apagar as 5 tabelas órfãs do template; decidir sobre `tab_ngramas.tex` | autor | [V] |
| Avisar a Dharma de que `revisions/best/` contém o checkpoint-200 | autor | [R] |
| Rótulo "Tokens brutos fora do dicionário" no 02 (é sobre tipos normalizados) e decimais com ponto nas tabelas do 02 e no `tab_execucao_treino_pxp.tex` | autor (vai para PXD em parte) | [V] |

---

#### Inventário
| Pendência | Quem decide | Quem executa | Marca |
|---|---|---|---|
| Commitar a árvore (o HEAD tem o Makefile perigoso e o harness/registros antigos). Os registros de congelamento dizem valer "só se commitados" | autor | autor | [V] |
| Antes de qualquer `git add -A`: tirar `test.py`, `proposta_tcc.docx` e o host da linha 92 de `docs/plano_benchmark_gpt6_luna_2026-12-04.md`; decidir se as anotações sobem | autor | autor | [V] |
| `.gitignore`: decidir se `resultados/treino/ablacao_sem_tail/` (e `resultados/predicoes/ablacao_sem_tail/`) entram, para o registro `…_sem_tail.json` ter os insumos versionados | autor | Claude, com aval | [V] |
| Backup de `pool_cego/lote_*.csv` e das planilhas anotadas de `triagem_b2/` (manuais, fora do git) | autor | autor | [V] |
| Registrar o sha atual de `lote_sintetico_pxp.py` (`8291f0ee…`) junto do desvio `vazamento_global` | autor | Claude | [V] |
| Registrar o sha de `comparar_inferencia_local_pxp.py` (`44558c09…`) como o que gerou `comparacao_teste_completa.csv` | autor | Claude | [V] |
| Blindar `make pipeline`/`baselines` contra a regravação de `limiares_pxp.csv` e das saídas do 01 e do 03 quando houver congelamento (ou documentar que não se roda mais) | autor | Claude | [V]/[S] |
| Rodar `make typecheck` (mypy não foi rodado neste inventário) | — | Claude | [V] |
| Variante `sem_sintetico`: config pronta e nunca rodada; declarar no TCC que o efeito do sintético não foi medido, ou rodar | autor | autor | [V] |

---

#### Sessões
- Registrar em doc as decisões da noite de 06/12 (07/12 = versão final; pxd cortado; EDA sem dicionário) e atualizar `CLAUDE.md`/ADRs. Precisa de ADR novo ou nota substituindo o ADR-0014 na parte da fatia secundária. Quem decide: autor; quem executa: Claude, com aval. [V]
- Decidir se o Evaluator determinístico está liberado (aval de 02/12) e alinhar o `CLAUDE.md`. Quem decide: autor. [V]
- Revisar o texto do ADR-0016 (status Proposto). Quem decide: autor. [R]


---

## 10. Apêndice interno — produto × dicionário (CORTADO, fora do TCC)

> **CORTADO, fora do TCC.** Decisão do autor em 2026-12-06 23:28 e 23:31 (transcrição 5c6eb344) [V]: o TCC é só produto × produto; o produto × dicionário não aparece em nenhum texto utilizável pelo TCC, nem como análise de blocagem nem como trabalho futuro; a EDA fica sem a parte que compara com o dicionário. **O ADR-0023 que registra o corte ainda não foi escrito (pendente).** Este apêndice existe só para a cadeia de ADRs (0004, 0006, 0007, 0011, 0013, 0014) fazer sentido. Nenhum resultado daqui entra nas seções 1, 4, 5 ou 7.

### 10.1 Fase 1
Registro do que, nesta fase, diz respeito a produto × dicionário. Nada daqui entra nos resultados ou fundamentos.

| Item | Data | Conteúdo | Evidência | Marca |
|---|---|---|---|---|
| Foco original | 06-16 / 09-17 | Docx e v3: subtarefa principal = mapear produto ao dicionário canônico (~1.500 entradas; real 1.593); p×p resolvido "por transitividade" | proposta_tcc.docx; `9bb66d5`; ADR-0007 | [V] |
| Dicionário | — | 1.593 entradas genéricas sem marca nem tamanho (`ARROZ BRANCO`); `codg_item1`; `cod_padrao` 1–9 e 99 (82,7% = 99), significado não confirmado, não usado | dados/brutos/README.md; limpeza_dados.md | [V]/[R] |
| Regra p×d | 09-28; 10-31 | Decide categoria e variante; marca e tamanho não decidem; kit/promoção e marca própria declarada no texto = não-match; `sem_entrada` na amostra cega | protocolo §3; ADR-0013 | [V] |
| EDA vs. dicionário | 09-30; regen. 10-31 | Comprimento: base 38,7 caracteres / 6,28 tokens × dicionário 18,0 caracteres / 2,94 tokens; vocabulário do dicionário 1.095 tipos, 799 presentes na base (cobertura 73,0%); 92,0% do vocabulário da base fora do dicionário; `tab_comprimento_descricoes`, `fig_comprimento_descricoes`, `tab_vocabulario` | comprimento_descricoes.csv; vocabulario.csv | [V] |
| `match_score` do matcher ALTA | 09-28 | Sobre 29.130 registros: média 0,659, dp 0,224, mín 0,050, p25 0,511, mediana 0,716, p75 0,828, máx 1,0; `codg_item` preenchido em 80,8% | distribuicao_match_score.csv; ADR-0011 | [V] score; [R] 80,8% |
| Baseline "ALTA atual" | 10-06 | Previsto pelo ADR-0011 (só p×d); nunca implementado | scripts/04_baselines.py:28–30 | [V] |
| Heterogeneidade antiga | 09-28 → 10-31 | Tabela com pares de lojas na mesma entrada do dicionário (heurística de prefixo do `desc_alim`, sem `codg_item`); trocada por pares do mesmo SKU | git b5d3c9c, a8f428c | [V] |
| Blocagem 1a | 10-31 | TF-IDF × BM25 sobre o dicionário, tokens de palavra; amostra cega de 50 (seed 42) sobre 28.240 textos distintos; 42 com entrada, 8 `sem_entrada` (16%); TF-IDF k=1/5/10/20/50/100 = 45,2/81,0/83,3/85,7/90,5/90,5%; BM25 = 42,9/73,8/81,0/83,3/90,5/90,5%; **TF-IDF, k=20 congelados**; 4 falhas em qualquer k (`NESCAFE`⊃`CAFE` ×2, `CERV`, `COXINHA`×`COXA`); 1.959 dos 28.240 produtos sem candidato (26.281 com candidato no parquet) | configs/blocagem.yaml; recall_blocagem.csv; resultado_blocagem_amostra_cega.md; candidatos_blocagem.parquet | [V] |
| Pendências p×d em 31/10 | 10-31 | Tamanho do teste p×d (~250–450 na v3); se a amostra cega entra no teste; D-5 bloqueava o treino do adaptador p×d | ADR-0014; protocolo §2.1 | [V] |
| Desfecho | 12-01 / 12-06 | Rascunho ADR-0023 (dispensa do adaptador p×d, "Proposto"); corte do p×d decidido pelo autor em 2026-12-06 (REGRAS.md) | docs/rascunho_adr_0023_corte_adaptador_pxd.md | [R] |

### 10.2 Fase 2
| Item do período | Estado | Marca |
|---|---|---|
| A4: teste produto × dicionário (amostragem `[DECISÃO PENDENTE]` da spec 001 Q3, ~100 pares) | nunca decidido nem anotado; CA-1b-05 parcial por isso | [V] pendencias A4 |
| RF6 `particionar_por_produto_canonico` | `NotImplementedError` em 11-13 | [R] |
| Blocagem 1a (fase 1): TF-IDF k=20; 1.959 de 28.240 produtos (6,9%) sem candidato; amostra cega 4 de 42 sem a entrada correta no top-100 | herdado | [R] |
| P3 do harness: Recall@K e MRR só fariam sentido na p×d (T15, `avaliar_ranking` pronto) | T15 nunca feita | [R] |
| D5/D-5: fonte de pares de treino p×d dependia do Dataset Generator (suspenso); em 11-25 o Claude recomendou a p×d como "primeiro candidato a cair" se a GPU demorasse; decisão adiada; ADR-0013 exige ADR para dispensar um adaptador | corte decidido em 2026-12-06 (rascunho `docs/rascunho_adr_0023_corte_adaptador_pxd.md`, fora da fase) | [R] |
| ADR-0013/CLAUDE.md "dois adaptadores LoRA, um por tipo de par" e ADR-0019 "complementa ADR-0013 (dois adaptadores)" | defasados pelo corte | [V] texto |

### 10.3 Fase 3
Registro do que apareceu na fase 3 sobre produto × dicionário; não entra em resultados nem fundamentos.
- `exportar --adaptador pxd` levanta `NotImplementedError`; `configs/finetuning_pxd.yaml` não existe (11-27 e ainda hoje) [R] retomada 11-27 / [V] ausência do arquivo em `configs/`.
- D5: Generator segue suspenso para pxd; ADR-0022 cobre só positivos p×p [V].
- A4 (teste pxd, 100 pares): não feito [V] pendências.
- Rascunho ADR-0023 (2026-12-01 11:50, "Proposto"): dispensa o treino do adaptador pxd; a fatia fica como análise de blocagem já medida (`tab_recall_blocagem.tex`) e trabalho futuro; sem decisão no período (estado consolidado 12-02: "provavelmente não treinado") [V].
- `resultados/relatorios/exportacao_06.json`: `fatia_produto_dicionario` = "ausente (T15 bloqueada: sem teste produto x dicionário nem adaptador)" [V].
- `FATIA_POR_ADAPTADOR` no 05 ainda mapeia `pxd` → `produto_canonico` (código dormente) [V].
- O corte definitivo é decisão do autor de 2026-12-06 (fora do período) [R] REGRAS.

### 10.4 Fase 4
- `main.tex` l.426: "A fatia produto–dicionário (hipótese secundária) não foi avaliada nesta versão: depende de um teste próprio ainda não construído" — texto do T19 (12-06 14:19), anterior ao corte [V].
- `main.tex` ainda menciona pxd em l.196, 280, 295, 333 (marcadores `[a definir]` ligados às duas fatias e recall da blocagem pxd) [V].
- `docs/registro_sessoes_luna_semtail_2026-12-06.md` §4 item 1 pedia "declarar o que ficou de fora (… fatia produto × dicionário)" [R].
- Decisão de ~23:31 de 12-06: versão de 07/12 é a final; pxd sai de todo o TCC (resumo, escopo, regras por tipo de par, partição, blocagem incl. `tab_recall_blocagem.tex`, cronograma); EDA fica sem a comparação com o dicionário; ADR-0023 só em rascunho (`docs/rascunho_adr_0023_corte_adaptador_pxd.md`, existe) [R memória; V arquivo existe].
- Nenhum experimento desta fase tocou pxd (Luna, sem TAIL e inferência local são só pxp) [V].

### 10.5 Referências e fundamentos
Só listado; não entra nos resultados nem nos fundamentos acima. [V] para a localização.
- Dicionário canônico ALTA (1.593 entradas de dados, produto genérico sem marca nem tamanho): `protocolo_anotacao.md:18,81`; `main.tex:170,172,194,293,359,363`.
- Regra produto × dicionário (categoria e variante; marca não decide, exceto marca própria declarada no texto; kit/promoção = não-match): `protocolo_anotacao.md:36,56-63`; `ADR-0013:16-21`; `main.tex:194,293`.
- Transitividade só para categoria: `ADR-0013:22`; `ADR-0007` (emendado); `main.tex:196`.
- Blocagem contra o dicionário (TF-IDF, k = 20, amostra cega de 50 produtos, `sem_entrada`, 4/42 fora do top-100): `configs/blocagem.yaml`; `ADR-0006` emenda; `ADR-0014:9-10`; `docs/resultado_blocagem_amostra_cega.md`; `main.tex:189,329,333-335` (`tab_recall_blocagem`); `03_construcao_dataset.py:189-286`.
- Recall@K e MRR "valem na p×d": `configs/avaliacao.yaml:29`; `harness_avaliacao.avaliar_ranking`.
- Baseline "ALTA atual" (`desc_ref`/`codg_item`/`match_score`): `ADR-0011`; spec 002 RF4; `main.tex:344`.
- `cod_padrao` (82,7% num único valor): `main.tex:295,381`.
- EDA comparada ao dicionário: comprimento PDV × dicionário (38,7 × 18,0 caracteres): `main.tex:363-367`; 92% dos tipos de token fora do vocabulário do dicionário: `main.tex:189,375`.
- Segundo adaptador LoRA, Dataset Generator para pxd (D-5), particionamento 70/15/15 por produto canônico: `main.tex:196,278 (iv),295,300`; `ADR-0013 item 4`; rascunho `docs/rascunho_adr_0023_corte_adaptador_pxd.md`.
- Referências usadas só pela pxd: nenhuma das 15 é exclusiva da pxd (thirumuruganathan2021 e konda2016 servem às duas blocagens). [S]

---

### 10.6 Resultados
Só listagem dos arquivos existentes, sem detalhar resultados.

| Arquivo | O que é | mtime | Marca |
|---|---|---|---|
| `resultados/metricas/recall_blocagem.csv` | recall da blocagem produto × dicionário (TF-IDF/BM25 × k) na amostra cega | 2026-12-02 14:00 | [V] |
| `latex/tcc_artigo/tabelas/tab_recall_blocagem.tex` | tabela do recall acima (incluída no main.tex l.335, citada em l.189) | 2026-12-02 14:00 | [V] |
| `resultados/metricas/comprimento_descricoes.csv`, `tabelas/tab_comprimento_descricoes.tex`, `figuras/fig_comprimento_descricoes.{tex,png}` | comprimento PDV × dicionário (l.363–367) | 2026-10-31 19:26 | [V] |
| `resultados/metricas/vocabulario.csv` (linhas `vocabulario_dicionario`, `tokens_dicionario_presentes_na_base`, `fracao_cobertura_dicionario`, `fracao_oov_bruto`) e as linhas correspondentes de `tab_vocabulario.tex` | vocabulário do dicionário (l.189, l.375: 92%) | 2026-10-31 19:26 | [V] |
| `resultados/metricas/estatisticas_descritivas.csv` (`total_entradas_dicionario`) | 1.593 entradas | 2026-10-31 19:26 | [V] |
| `dados/processados/dicionario_limpo.parquet` (`cod_padrao`) | 82,7% em 99 (l.295, l.381) | 2026-10-06 | [V] |
| `dados/processados/anotacoes_amostra_cega.csv`; `configs/blocagem.yaml` | amostra cega de 50 produtos e k=20 da blocagem pxd | 2026-10-31 | [V] |
| `resultados/relatorios/exportacao_06.json` | registra `fatia_produto_dicionario` = "ausente (T15 bloqueada: sem teste produto x dicionário nem adaptador)" | 2026-12-06 16:05 | [V] |
| Trechos do main.tex com pxd | l.102, 109, 170–172, 189, 194–196, 234, 240, 278 (iv), 280, 293, 295, 300, 329, 333–335, 342, 344, 363, 375, 381, 412, 426 | — | [V] |

### 10.7 Inventário
Artefatos que só servem ao produto × dicionário, só listados:

| Artefato | Detalhe | Marca |
|---|---|---|
| `configs/blocagem.yaml` | blocagem 1a, TF-IDF k=20 congelado em 2026-10-31; sha `9552ffb17e1d`; rastreado | [V] |
| `dados/processados/dicionario_limpo.parquet` | 1.593 entradas, 31.462 B, 2026-10-06; ignorado (o 01 grava; a EDA usa a cobertura) | [V] |
| `dados/processados/candidatos_blocagem.parquet` | 376.263 linhas, 2.386.331 B; regravado pelo 03 em 2026-12-02 14:00; ignorado | [V] |
| `dados/processados/anotacoes_amostra_cega.csv` | 50 linhas, 2026-10-31; **rastreado no git** (anotação manual da 1a) | [V] |
| `resultados/metricas/recall_blocagem.csv`, `latex/tcc_artigo/tabelas/tab_recall_blocagem.tex` | recall da 1a | [V] |
| `scripts/03_construcao_dataset.py` | `executar_blocagem` (1a) roda em todo `03` sem flag; `particionar_por_produto_canonico` → `NotImplementedError` | [V] |
| `scripts/05_finetuning.py` | `ADAPTADORES = ("pxp", "pxd")`, `FATIA_POR_ADAPTADOR["pxd"] = "produto_canonico"`; `exportar --adaptador pxd` → `NotImplementedError("exportar: só o adaptador pxp (o pxd depende do D-5).")` (linha 2296); a docstring do 05 lista `configs/finetuning_pxd.yaml` e `template_prompt_pxd.yaml`, que **não existem** | [V] |
| `scripts/06_avaliacao_exportacao.py` | `fatia_produto_dicionario` registrada como ausente quando não há `produto_canonico_*.parquet` (T15) | [V] |
| `scripts/harness_avaliacao.py` / `configs/avaliacao.yaml` | Recall@K e MRR (P3) "valem na p×d"; não se aplicam ao teste pxp | [V] |
| `scripts/02_analise_exploratoria.py` | medida e linha de tabela "Cobertura do dicionário na base"; `carregar_dicionario` | [V] |
| `scripts/04_baselines.py` (docstring) | baseline "ALTA atual" da fatia pxd pendente | [V] |
| `tests/test_unitario_blocagem.py` | 26 testes da blocagem 1a; outros arquivos de teste também tocam `blocagem.yaml`/`dicionario_limpo`/`candidatos_blocagem` via `conftest.py` e `test_integracao_pipeline.py` | [V] |

### 10.8 Sessões
- 2026-12-01 19:55 (ccb8165f): o autor pede para avisar a Dharma que está pensando em não treinar o segundo adaptador (produto × dicionário), "só se der tempo". É o primeiro sinal do corte. [V]
- 2026-12-02: existe `docs/rascunho_adr_0023_corte_adaptador_pxd.md`, citado no prompt de 02/12 15:57 (6e9899e2). [R]
- 2026-12-06 23:28 (5c6eb344): corte definitivo, "não o considere em nenhum momento do TCC". 23:31: a EDA fica, mas sem a parte que compara com o dicionário (ex.: tokens fora do vocabulário do dicionário). [V]
- 2026-11-25 18:51 (05099db6): o prompt do teste de fluxo citava a decisão D5 (fonte de pares do adaptador pxd); histórico só. [V]
