# Registro da sessão de ajustes pós-parecer (2026-12-09)

Objeto: aplicar ao `latex/tcc_artigo/main.tex` as correções do parecer do orientador de 08/12/2026 (`docs/parecer/2026-12-08-parecer-versao-preliminar-tcc.pdf`), seguindo o roteiro `docs/relatorio_parecer_orientador_2026-12-09.md` (itens P1 a P80, Blocos 1 a 3). Ramo `feat/blocagem-produto-x-produto`, HEAD `4ae44cd`, **nada commitado** (commit e push são do autor). Estado de partida e prompt: `docs/retomada_ajustes_pos_parecer_2026-12-09.md` e `docs/prompt_ajustes_pos_parecer_2026-12-09.md`.

Prazos informados pelo autor: **entrega no máximo em 10/12; ensaio em 11/12; defesa em 14/12** (substitui o "18/12" antigo de `docs/pendencias_autor.md`).

Restrições seguidas: nenhum número de memória (cada um vem de tabela gerada, CSV de `resultados/` ou registro em `docs/`); referência nova só com fonte primária; sem reabrir ADR nem o escopo (só produto × produto); sem push, treino, plataforma ou API paga; sem commit.

## 1. O que mudou no texto (`main.tex`)

Bloco 1 (feito) e Bloco 2 (feito, exceto P23b e P31(a), adiados pelo autor para depois da entrega):

- **Desvios e escopo.** Nova Seção 3.9 "Desvios em Relação ao Projeto", com a Tabela 4 (qualitativa, digitada, com motivo e efeito sobre a validade); parágrafo "Delimitação do escopo" na Introdução; retomada de produto × dicionário como sexta direção de continuidade, com o motivo "prazo" (C1, P3, P12, P14, P16).
- **Vínculos e IA.** Nova Seção 3.10 "Declaração de Vínculos" (TAIL e Dharma-AI) e seção "Declaração de Uso de Inteligência Artificial" antes das Referências (C2, C4, P17, P19).
- **Forma.** Capa com natureza do trabalho, João Pessoa – PB e 2026, sem número de página; lista de siglas (o ALTA ficou fora, ver pendências) (P2, P5, P69).
- **Fragilidade estatística e limitações.** Seção de poder e variação com o peso de um par, a oscilação do F1, a suposição da revocação ponderada e o argumento de alocação; seleção do checkpoint pela perda como limitação; adaptador publicado = passo 1.400; categorias de erro e lapsos dos pares 9, 11 e 15 (o 9 confirmado pelo autor como `nao_match`, rótulo mantido e nível da marca declarado como limitação do protocolo); hipóteses da ablação reformuladas; PR-AUC e 64 amostras explicadas (P20, P21, P26 a P30, P40, P58, P59, P68).
- **Bloco 3, só texto:** P36 (estimador "estratificado", n_h = pares rotulados), P37, P38, P39, P41, P42, P44, P45, P46, P47, P49, P50, P52, P53, P56, P60, P61, P33, P34, P35, P43 (menções a GPTQ, AWQ e afins removidas, por serem dispensáveis), P71 (forma da `.bib`), nova subseção de composição do treino (P62, P48), ligações com a literatura em 4.12 (P25), contribuições e limitações separadas (P65, P67, P68), ponte com o negócio (P32, P66), argumento do hardware (P8).
- **Revisão pós-impressão.** Figura 1: o estilo `align=center` imprimia "0pt plus2em" em todas as caixas e deixava hifenizar; trocado por `text centered`, com `\hyphenpenalty` e `\exhyphenpenalty` em 10000 dentro da figura.

## 2. Referências (`referencias.bib`)

Adicionadas com verificação em fonte primária: `pecher2025` (anais do EMNLP 2025, pp. 165–184, DOI 10.18653/v1/2025.emnlp-main.9, pela Anthology), `zhang2025edbt` (EDBT 2025, DOI 10.48786/edbt.2025.75, **sem páginas verificadas**) e `wilson1927` (JASA 22(158), 209–212, DOI 10.1080/01621459.1927.10502953, pelo Crossref). URL pelo DOI em 8 entradas; título de Wang e autor Lira corrigidos.

## 3. Scripts, figuras e números

| Item | O que foi feito | Onde ficou |
|---|---|---|
| P13 | Intervalo de Wilson do recall da blocagem: 76/81 → 86,4% a 97,3% (95%), citado em 3.4; o "0 em 72" em 3.2 cita Wilson | `scripts/diagnostico_fragilidade_teste_pxp.py`, `resultados/metricas/diagnostico_fragilidade_pxp_recall_blocagem_wilson.csv`; 4 testes novos em `tests/test_transformacao_fragilidade_teste_pxp.py` (14 no arquivo) |
| P54 | Figura 3 (Jaccard): só o triângulo inferior, redes anônimas (Rede A a H) | `scripts/02_analise_exploratoria.py`, `fig_jaccard_lojas.png` e `.tex`, teste de anonimização em `tests/test_transformacao_fixtures_dominio.py` |
| P55 | Figura 7 (pipeline progressivo): as quatro séries ficam visíveis (versão "sem adjudicação" por baixo, marcadores vazados e maiores) | `scripts/06_avaliacao_exportacao.py`, `fig_pipeline_progressivo_pxp.png` |
| P51 | "por que" → "porque" na observação do par 15 | `dados/processados/anotacoes_erros_lora_pxp.csv` (ignorado pelo git) e `tab_exemplos_erros_pxp.tex` (regenerada); o Apêndice C diz "com um ajuste de ortografia no par 15" |

**Descongelamento do script 06** registrado em `configs/congelamento_exportacao.json` (sha256 anterior `27eec609b6c4e267390694ba4d717323c834291076b1fbba6dfa3e95770be3a0`, novo `6e1eb6be4272e972c15319afb5c6be7e812085ee2614b7105c9ca4f90eee6f9b`). Verificado: depois de rodar 06 e 02, **todos os CSV de `resultados/metricas/` ficaram idênticos** aos de antes, e só mudaram os três arquivos pretendidos (Figura 3, Figura 7 e `tab_exemplos_erros_pxp.tex`).

O `scripts/diagnostico_fragilidade_teste_pxp.py` e seu config (`configs/diagnostico_fragilidade_teste_pxp.yaml`) são **novos** e produzem n_eff de Kish, influência de um par, ablação contrafactual e validação por estrato (saídas `resultados/metricas/diagnostico_fragilidade_pxp_*`).

## 4. Documentos de registro atualizados

- `CLAUDE.md` ("Fase final"): escopo emendado em 2026-12-09, com a declaração do corte permitida e análise, baseline e número de produto × dicionário continuando proibidos.
- `docs/adr/0023-…md` (só no disco): nota de 2026-12-09 com a emenda de redação.
- `docs/pendencias_autor.md`: P3 como feito; respostas do autor (datas, D3, D6, D13, D7, P1).

## 5. Verificações ao final

- `make latex DOC=tcc_artigo`: 60 páginas, sem referência indefinida, uma `Overfull` de 2,2 pt (preexistente).
- `make auditar-tcc`: **0 ERRO, 8 AVISO** (esperados: `s.d.` do Luna, `pages` ausentes de Vaswani, Hu, Wei, Paszke e Zhang, `float-sem-fonte` da tabela longa de erros, o `% [PENDENTE]` do ALTA).
- `make lint`: aprovado depois do `ruff format` no arquivo de teste novo.
- `uv run pytest tests -q -k "not mlx"`: 2.492 passaram, 1 pulado (os testes de MLX/Metal abortam no sandbox e ficaram de fora). Depois disso só mudaram LaTeX e documentos.
- Páginas lidas como imagem: capa (1), Resumo (3), Figura 1 (10), Seções 3.9 e 3.10 e Tabela 4 (20 e 21), Figura 3 (25), 4.7 e 4.8 (37), Figura 7 (PNG). **Não lidas:** Apêndice C (p. 57) e "Poder e variação" (p. 49).

## 6. Pendências

**Do autor:**
- **P1:** expandir a sigla ALTA (comentário `% [PENDENTE]` em `main.tex:109`; a linha entra em `\begin{siglas}`).
- **D6/P27:** conferir na aba de commits do Hugging Face que a revisão `c2e10333…` é a que traz o README do passo 1.400 e o sha `ff90bf2b…` (o print mostrou o passo 1.400 e o prefixo do sha, não a revisão).
- **D7/P74:** e-mail à Dharma em 10/12 (o ALTA dispensa).
- **N1 da Dharma:** continua aberto (os quatro pontos de `docs/pendencias_autor.md`). A autorização por Slack cobre adaptador e modelos, não o N1.
- **Northcutt:** verificação em fonte primária; a Seção 4.12 não o cita enquanto isso.
- Commit e push (ver o roteiro `~/tcc-publicacao/PUBLICAR.md`; **não** dar push do ramo `feat/blocagem-produto-x-produto`), SHA novo do 06 na nota de derivação pública, ler as duas páginas não conferidas.

**Para depois da entrega (combinado):** P23b (taxonomia em dois eixos), P31(a) (busca bibliográfica reprodutível), P57/P72 (tabelas "sem adjudicação" para apêndice), P4 (apêndice de casos-limite), P63/P64 (diversificar a literatura, depende de referências verificadas) e os itens de defesa (A2, A3, A5, A6; A3 e A6 conflitam com decisões registradas).

## 7. Ressalvas

- Zhang et al. 2025 sem páginas verificadas.
- As afirmações sobre Steiner/Peeters foram verificadas nas versões do arXiv, não nas publicadas.
- A definição de "pares de sufixo" (P47) veio do código (`scripts/04_baselines.py`), cujo comentário diz "a confirmar pelo autor".
- TRL e MLX seguem sem citação, de propósito.
- O P44 não traz o hash do commit do pré-registro, de propósito (squash merge).
- As seções depois da 4.9 mudaram de número; os `\ref` acompanham.
- O parecer não pediu e eu não fiz: demonstração na base completa (P11, opção B), publicação de código de envio à plataforma.

## 8. Enquadramento (09/12, manhã; com aval do autor)

- **Luna (redação prudente aceita):** objetivo específico (x) "comparar [...] verificando se há diferença detectável", com o verbo do pré-registro; objetivo geral estendido; "o de menor preço de lista entre os três disponíveis" na Introdução e na 3.5 (`openai2026precos`: o `gpt-6-luna` é mais barato que `gpt-6-sol` e `gpt-5.6-terra`, mas **não** é o mais barato da OpenAI: o `gpt-5-nano` custa menos); Tabela 4 cita os objetivos (ix) e (x); 4.14 diz que a circularidade pesa mais numa comparação de paridade; Seção 5 inclui (x) e "compatível com desempenho equiparável, mas não o demonstra". Sem teste de não inferioridade (seria *post hoc*; com δ = 0,05 os limites inferiores atuais são −0,041 com e −0,052 sem adjudicação).
- **Máquinas mais acessíveis (aceito):** 3.7 "único equipamento testado"; 4.12 disco corrigido para GiB (o 3,5/1,9/1,0 veio do `du -h`); parágrafo com as frações do M8 (2,30 GB ≈ 27% de 8 GiB e 13% de 16 GiB, derivadas de `tab_inferencia_local_pxp.tex`, com comentário no `.tex`) e a ressalva de que o MLX exige Apple Silicon no macOS; 4.14 e a terceira direção futura citam 8 GiB e Intel como não testados. Nenhuma referência nova.
- **SLMs por especialização (aval do autor, opção "quatro" + MIT Sloan na Introdução):** novo parágrafo na 2.2 com `kocon2023`, `lehman2023`, `hsieh2023` e `zhang2024jellyfish` (verificadas na ACL Anthology, na PMLR e no Crossref/CiNii); frase na Introdução citando `renault2025` (MIT Sloan Management Review Brasil, texto de opinião) como contexto de mercado, com o vínculo declarado na 3.10 (o texto relata estudo interno da Dharma-AI, não publicado). `zhang2025edbt` ganhou pp. 922–934 (versão publicada no repositório UvA-DARE). Descartadas: AnyMatch (workshop, mesmo grupo do `zhang2025edbt`), Bucher e Martini e LoRA Land (só preprint); FrugalGPT e Gururangan verificadas, mas não usadas.
- **Descrição do Luna (pedido do autor, 10h31):** "o de menor preço entre os três disponíveis" saiu. Introdução e 3.5 dizem agora que a OpenAI o descreve como "o seu mais eficiente para tarefas focadas e de alto volume" (nova `openai2026luna`, página do modelo: "Our most efficient model for focused, high-volume tasks"), que ele tem o menor preço por token da família GPT-6 (`openai2026precos`) e que esse perfil corresponde ao uso em lote no ALTA (428.731 pares candidatos, total de `tab_composicao_teste_pxp.tex`). O objetivo (x) diz "o de menor preço da família GPT-6". "Mais rápido" e "baixa latência" não entraram: a página oficial não os afirma.
- **Outras máquinas, com referência (aval do autor):** a 4.12 cita `lu2025` (ACL 2025, conferido no PDF): modelos de 0,1 a 3 B, em 4 bits, com o llama.cpp, numa placa Jetson Orin NX de 16 GB (memória de 275 a 2.456 MB) e alguns em celulares de 8 a 12 GB; versões anteriores do Qwen, sem o Qwen3.5 e sem Intel.
- Verificações: `make latex` 62 páginas; `make auditar-tcc` 0 ERRO, 10 AVISO. Em relação aos 8 do início do dia, entraram `kocon2023` (número de artigo em vez de páginas), `renault2025` (artigo na web) e o «s.d.» de `openai2026luna` (como já ocorria com `openai2026precos`), e saiu o aviso do `zhang2025edbt`.

## 9. Relevância do trabalho (09/12, manhã; pedido do orientador em reunião remota, com aval do autor)

- **Enquadramento com o ALTA mantido** (decisão do autor depois do relatório sobre a relação do TCC com o ALTA): proposta e texto seguem como estavam; nada de "o projeto não foi feito para o ALTA" no texto.
- **Nova subseção 1.1 "Relevância do Trabalho"** (`sec:relevancia`), antes de Objetivos (agora 1.2), no lugar que o modelo do orientador indica para a relevância ("Por que é importante?"). Quatro usos: medição de preços e inflação (`cavallo2016`, `martindale2020`), notas fiscais eletrônicas (`dioliveira2022`, com `alves2025stepmatch`), comércio eletrônico (`kopcke2010`) e cadastro no varejo (`konda2016`, WalmartLabs), abertos por `ruan2025`. Último parágrafo: nenhum desses usos foi testado, e no conjunto de marketplace (TAIL) o modelo ficou abaixo dos baselines (remete à 4.x da TAIL, sem repetir número).
- **Verificação:** as seis entradas foram conferidas no Crossref e no venue (AEA, Cambridge Core, SciTePress, PVLDB, ACM DL/ScienceDirect), e cada frase no trecho lido do original (Cavallo e Rigobon p. "main challenge… matching identical products" e PriceStats com 30 mil produtos em 300 categorias; Martindale et al., resumo; Di Oliveira et al., resumo; Köpcke et al., resumo; Konda et al., seção da WalmartLabs, +34% de revocação e −0,65% de precisão; Ruan et al., resumo). Descartados: Govind et al. 2019 (mesmo grupo do Konda), preprints (arXiv 2608.25037), relatórios do IBGE/UNECE/ONS e blogs. Nenhuma entrada nova de Peeters e Bizer.
- **`.bib`:** `{\relax Di Oliveira}` para manter o sobrenome composto inteiro e em caixa alta na lista; `{Billion Prices Project}` e `{Brazilian}` protegidos contra a caixa baixa do estilo.
- Verificações: `make latex` 63 páginas, sem citação ou referência indefinida; `make auditar-tcc` 0 ERRO, 12 AVISO (entraram `ruan2025` e `martindale2020` sem páginas, por usarem número de artigo, como `kocon2023`). Uma compilação falhou por `main.aux` truncado, provavelmente por compilação simultânea do editor; recompilada do zero, sem erro.

## 10. Ajustes de forma nos geradores e no comentário do YAML (09/12; R29, R30, R35 e R37 da revisão, com aval do autor)

- **Scripts alterados:** `06_avaliacao_exportacao.py` (descongelamento registrado em `configs/congelamento_exportacao.json`, sha256 `6e1eb6be…f9b` → `07a92f2d…b884`), `02_analise_exploratoria.py` e `03_construcao_dataset.py` (os dois fora de qualquer JSON de congelamento; só texto de tabela).
- **R29:** milhar com ponto em `fmt_num` (só o peso por par de `[0,70; 0,90)`, agora 1.445,10); intervalo do reteste em minutos (39) em `tab_kappa_reteste_pxp`; `\tabcolsep` de 4 pt na primeira tabela do pipeline progressivo (sai o overfull de 2,17 pt, `main.log` sem nenhum Overfull); `tab_exemplos_ruido` com a descrição única mesclada nas duas colunas (abreviação e tipografia) e nota na fonte; `tab_vocabulario` diz «rede» (a unidade do cálculo é `source`, as oito redes) na linha e na legenda.
- **R30:** `fig_f1_ic_pxp` e `fig_delta_f1_pxp` ganham marcador por versão (círculo cheio × quadrado vazado), além da cor. `fig_pipeline_progressivo_pxp` **já** distinguia as séries por marcador, traço e preenchimento desde o P55, e não foi tocada.
- **R35:** legendas e `FONTE_FIGURA` sem «produto × produto» (03 para `tab_recall_blocagem_pxp`, que foi regerada do CSV pela mesma função; 06 para o resto). A legenda da ablação passou a dizer «treino sem os dados da TAIL».
- **Prova de que nenhum número mudou:** os CSVs de `resultados/metricas/` têm conteúdo idêntico antes e depois (`diff -rq`). Nas tabelas e figuras, as únicas diferenças são as acima.
- **R37:** comentário de `configs/finetuning_pxp.yaml` (`train (39.034)` → `train (41.071)`, conforme `manifesto_exportacao_pxp.json`). Sha256 `51c3aa4b…3edf` → `643ea205…b6be` nos três JSONs que o guardam (`..._cross_encoder_lora`, `..._sem_tail`, `..._llama_zero_shot`), cada um com um descongelamento datado. Consequência esperada e inócua: o hash de registro de `cross_encoder_lora`, `llama_zero_shot` e `cross_encoder_lora[sem_tail]` que aparece no comentário de proveniência (linha 2) das tabelas geradas mudou (por exemplo `3385146156ae` → `aa3a082bb46b`); `hash_config` e métricas não mudam. Nenhum documento cita os hashes antigos.
- **Verificações:** `make latex` 64 páginas, sem Overfull; `make auditar-tcc` 0 ERRO, 12 AVISO (os mesmos); `pytest -k "not mlx"` 2492 passed, 1 skipped.
- **Lint antes de publicar (12h):** `ruff check` acusou duas linhas acima de 100 colunas (docstring de `fmt_num` e a fonte de `tab_kappa`), `ruff format` pedia um ajuste e o `mypy` apontava cinco erros de tipo em `figura_pipeline` (o dicionário `estilo`, do P55). Corrigidos sem mudar conteúdo; novo descongelamento do 06 em `configs/congelamento_exportacao.json` (sha256 `07a92f2d…b884` → `407cd748…a083`). Saídas regeradas idênticas às anteriores. Também: a releitura do par 9 (linhas 617 e 647 do `main.tex`) e a remoção do marcador pendente da lista de siglas.
