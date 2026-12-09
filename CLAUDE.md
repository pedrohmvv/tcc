# CLAUDE.md

> Convenções de engenharia (`uv`, ruff, testes, Makefile): `AGENTS.md`. Este arquivo é o hub do TCC (escopo, ADRs, restrições). Em conflito com artefatos legados do template, este arquivo e as specs prevalecem.

## Projeto

TCC — *Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned*. Curso de Ciência de Dados para Negócios, UFPB. Orientador: Prof. Hilton Martins de Brito Ramalho. Execução individual, 16 semanas, dedicação parcial. Vinculado ao projeto CNPq/ALTA (monitoramento de preços em PB/CE/PI) e à infraestrutura da Dharma-AI.

Problema: decidir se duas descrições heterogêneas de produtos (ruído de PDV) são o mesmo SKU (**produto × produto**), via fine-tuning de um SLM formulado como Cross-Encoder, com um adaptador LoRA. A proposta v3 previa também mapear produtos a um dicionário canônico (produto × dicionário, depois fatia secundária pelo ADR-0014) com um segundo adaptador: essa fatia está **fora do escopo do TCC** (ADR-0023, 2026-12-07) e fica como registro histórico.

**A proposta de TCC aprovada pelo orientador (v3) é a fonte de verdade para objetivos, metodologia e cronograma.** Os ADRs (`docs/adr/`) registram as decisões arquiteturais que saíram dela; os `specs/` detalham a implementação de cada componente. **Os ADRs ficam só no disco do autor, fora do git** (decisão de 2026-12-07; os ADRs 0001 a 0009 já constam do histórico público): quem lê só o repositório público não os encontra, e as referências "ADR-xxxx" deste arquivo, das specs e do código remetem a esse material local. O texto do TCC explica cada decisão por si, sem citar ADR. Não reabra uma decisão registrada em ADR sem justificativa explícita e um novo ADR substituindo-o. **Exceções registradas:** o ADR-0014 (decisão do autor, 2026-10-31) inverte a prioridade das fatias em relação à proposta v3, e o ADR-0023 (decisão do autor, 2026-12-06, aceita em 2026-12-07) retira produto × dicionário do escopo e deixa um único adaptador; ambos prevalecem sobre a proposta v3 e o `main.tex` anterior.

**Fase final (2026-12-07 em diante):** para redigir, revisar e lapidar o texto do TCC vale a seção **"Fase final"** abaixo (fontes de base, modelo do orientador, skills por contexto e escopo só produto × produto). Ela prevalece sobre os trechos desta página que descrevem a proposta v3 ou tratam produto × dicionário como fatia secundária.

## Estrutura do repositório

```
latex/tcc_artigo/        ← ÚNICO formato usado (abntex2[article]); os outros 7 formatos do template foram removidos
  main.tex                  texto do TCC
  referencias.bib           só entradas verificadas (ver skill verificacao-citacoes)
  figuras/, tabelas/         gerados por scripts/02_* (EDA), scripts/03_* (recall da blocagem) ou scripts/06_* (resultados); nunca editados à mão — ver AGENTS.md §4

dados/
  brutos/                   dados originais do ALTA (imutáveis)
  processados/              base limpa (script 01), partições treino/val/teste, candidatos, anotações

configs/                  ← YAML versionados (`blocagem.yaml`: seed, varredura de k, método e k congelados)

scripts/                  ← pipeline numerado, roda via `make pipeline`
  01_coleta_dados.py         valida os brutos do ALTA e grava a base limpa em dados/processados/ (ADR-0012)
  02_analise_exploratoria.py EDA sobre a base limpa → métricas + tabelas/figuras de EDA (spec 001)
  03_construcao_dataset.py   blocagem (1b produto × produto; a 1a, produto × dicionário, é registro histórico, ADR-0023), candidatos, Dataset Generator (treino), ingestão de anotação manual (teste), split anti-vazamento, augmentation (spec 001)
  04_baselines.py            TF-IDF/BM25/Levenshtein/Jaccard/embeddings genéricos + LLaMA zero-shot (spec 002)
  05_finetuning.py           exporta dados, monta e submete payloads à plataforma Dharma-AI, importa predições; não treina localmente (spec 003, ADR-0019)
  06_avaliacao_exportacao.py métricas, McNemar, ablação, pipeline progressivo, análise de erro; exporta para latex/ (spec 004)
  (auxiliares fora da numeração: baseline_llm_luna.py = baseline externo gpt-6-luna; inferencia_local_pxp.py, medir_energia.sh, comparar_inferencia_local_pxp.py = inferência local e quantização do modelo final, ver `scripts/README.md`)

docs/
  adr/                      decisões arquiteturais (Nygard: Contexto/Decisão/Consequências)
  protocolo_anotacao.md     regras de match/não-match (já escrito, ver Seção 4.1 da proposta)
  guia_escrita_cientifica.md, diario_pesquisa.md, anotacao_experimento.md,
  reuniao_orientacao.md, planejamento_sprint.md, checklist_defesa.md  (templates do repo-modelo)
  base_cronologica_projeto_2026-12-07.md  plano cronológico da produção do projeto (base do texto final; aguarda aval do autor; ver "Fase final")

specs/                    ← requisitos + design por componente, antes de implementar
modelo-academico/         ← repo-modelo UFPB/CCSA enviado pelo orientador (8 formatos; só `latex/tcc_artigo/` importa); SOMENTE LEITURA, no .gitignore; guia de forma e estrutura do texto, ver "Fase final"
dharma-ai/                ← clone local da biblioteca interna da Dharma (referência de treino e Dataset Generator); SOMENTE LEITURA, no .gitignore, nunca versionar nem editar
apoio-dharma/             ← docs e notebooks da Dharma-AI já extraídos do clone (índice em README.md); SOMENTE LEITURA, no .gitignore
.claude/skills/           ← skills do projeto (Claude Code e Cursor as descobrem)
.cursor/rules/            ← rules do Cursor, condicionais por glob; apontam para skills/specs, sem duplicar
```

`[PREMISSA]` O mapeamento dos scripts 01–06 acima é uma proposta de adaptação do template genérico ao pipeline de EM — ajuste se preferir outra divisão, mas mantenha a ordem (cada script consome a saída do anterior).

## Restrições inegociáveis

- **LaTeX é a única saída de texto do TCC.** Nunca gerar `.docx` ou outro formato para o texto final — isso ficou em Claude.ai como fase de proposta, já encerrada.
- **Cross-Encoder é a única arquitetura de matching neste TCC** (ADR-0001). Bi-Encoder e híbrido são trabalho futuro — não implementar, mesmo que pareça "melhorar" um resultado.
- **Nunca usar o Dataset Generator (Dharma), nem qualquer outro gerador ou LLM (inclusive o `attack_augmentation` da TAIL e LLM-as-judge), para gerar ou rotular o conjunto de teste ou de validação** (ADR-0004, emendado pelo ADR-0013). Violar isso invalida a avaliação inteira do TCC. Não se aplica a um LLM usado só como **baseline de inferência** (recebe só `descricao_a`/`descricao_b`, nunca o rótulo, e nenhuma saída vira rótulo): nota de 2026-12-04 no ADR-0013 e spec 002 RF6 (`gpt-6-luna`). O Dataset Generator está suspenso (D-5), exceto para gerar **só positivos de treino produto × produto** (ADR-0022 e emenda de 2026-12-01; chamadas pagas só pelo autor).
- **Regra de match: SKU, só produto × produto** (marca e tamanho decidem). **Um adaptador LoRA treinado.** O ADR-0013 previa duas regras e dois adaptadores (produto × dicionário decidia categoria e variante) e o ADR-0014 tornava produto × dicionário a fatia secundária; o **ADR-0023 (2026-12-07) dispensou o adaptador e cortou essa fatia do escopo**. A regra de produto × dicionário permanece em `docs/protocolo_anotacao.md` só como registro histórico. Produto × produto é a fatia e o teste únicos do TCC.
- **Dados da TAIL: uso e publicação autorizados verbalmente pelo dono do projeto** (informado pelo autor, que é membro da TAIL, em 2026-11-16; ADR-0013). Não exigir autorização escrita. Por padrão `invoice-data-normalizer/` e `dados/brutos/tail/` ficam no `.gitignore` e só vão para o git se o autor pedir. O resultado da TAIL é exploratório (30 positivos, outro domínio) e nunca é rótulo de treino (ADR-0013, item 7).
- **Dados da ALTA e da TAIL são públicos; a Dharma-AI autorizou informalmente o uso da plataforma e a citação no TCC** (informado pelo autor em 2026-11-25; ADR-0021). Não exigir autorização escrita (C1/C2 encerradas) e não omitir a Dharma-AI do texto. Credenciais continuam fora de qualquer arquivo versionado.
- **Nunca adicionar entrada a `referencias.bib` sem verificação em fonte primária** (skill `verificacao-citacoes`). Isso vale mesmo para referências "óbvias" ou lembradas de treinamento.
- **Seeds fixas e configs versionadas em toda etapa estocástica** (skill `reprodutibilidade-ml`) — particionamento, geração, treino.
- **Split por produto canônico antes de qualquer geração/augmentation** — nunca depois. Vazamento entre partições invalida a Seção 4 inteira da proposta.
- **Blocagem é TF-IDF/BM25 clássico, não uma arquitetura aprendida** (ADR-0006). Não confundir com Bi-Encoder.

## Fase final: redação, revisão e lapidação do TCC (a partir de 2026-12-07)

O texto final é escrito e revisado **sobre o que já está salvo no repositório**, nunca de memória nem de conhecimento externo ao projeto, e **seguindo o modelo do orientador**. Revisar, corrigir e lapidar o `main.tex` usa as skills listadas abaixo.

**Escopo do texto (decisão do autor, 2026-12-06 à noite; emenda de 2026-12-09):** a versão final trata **só de produto × produto**: um adaptador, um teste, nenhum resultado de produto × dicionário. **Emenda de 2026-12-09, após o parecer do orientador:** o texto **declara** o corte, em duas linhas: o parágrafo "Delimitação do escopo" da Introdução e a linha "Subtarefa" da tabela da Seção 3.9 (Desvios em relação ao projeto), e o cita como a sexta direção de continuidade nas Considerações Finais (motivo: prazo). Continua **proibido** no texto qualquer análise, baseline, tabela ou número de produto × dicionário, e "um adaptador por tipo de par" também não aparece. A EDA fica, sem a parte que compara com o dicionário; o que fazer com as tabelas do script 02 e com `tab_recall_blocagem.tex` é decisão do autor (a F2 do plano de finalização trata disso). O corte está registrado no **ADR-0023** (aceito em 2026-12-07, `docs/adr/0023-dispensa-do-adaptador-produto-x-dicionario.md`; o rascunho de 01/12 em `docs/rascunho_adr_0023_corte_adaptador_pxd.md` é só registro), que também anota, como intenção do autor para depois do TCC, retomar produto × dicionário e avaliar `incerto` como terceira classe; a retomada de produto × dicionário só aparece no texto na forma da emenda acima; `incerto` como terceira classe não entra. As menções a produto × dicionário nas demais seções, nos ADRs e nas specs ficam como registro histórico datado. **Antes de editar o `main.tex`, discutir o plano com o autor.**

**Fontes de base, em ordem de autoridade para qualquer afirmação no texto:**

1. Código, configs e `resultados/` (o que foi feito e os números), e as tabelas geradas em `latex/tcc_artigo/tabelas/`.
2. Dados (`dados/`) e registros de execução (`resultados/treino/`, `resultados/inferencia_local/`, `resultados/baseline_llm/`).
3. ADRs, specs e docs de registro (`docs/registro_*`, `docs/retomada_*`, pré-registros `docs/preregistro_*`).
4. **Plano cronológico: `docs/base_cronologica_projeto_2026-12-07.md`**, a produção do projeto em ordem do tempo, montada na sessão "Análise do TCC de entity matching". Serve de mapa e roteiro do texto. **Aguarda o aval do autor.** As marcações [V] verificado, [R] relato e [S] suposição valem: afirmação [R] ou [S] que for para o texto é reconferida na fonte primária antes. Em conflito entre esse documento e código ou resultados, prevalecem código e resultados, e o autor é avisado.

**Modelo do orientador: `modelo-academico/latex/tcc_artigo/`** (`main.tex`, `referencias.bib`, `tabelas/`, `figuras/` com o brasão). É o modelo de TCC em formato de artigo científico enviado pelo orientador. Somente leitura e fora do git (se faltar no clone, avisar o autor).

- **Copiar a forma, nunca o conteúdo.** O exemplo dele é de churn em telecom, com dados fictícios.
- **Esqueleto a seguir:** Introdução (com subseção Objetivos); Fundamentação Teórica (técnicas, Métricas de Avaliação, Trabalhos Correlatos); Metodologia (Coleta de Dados, Pré-processamento, Treinamento e Validação); Resultados e Discussão (Análise Exploratória, Discussão dos Resultados); Considerações Finais (retomada dos objetivos, contribuições, limitações, trabalhos futuros); Referências (`abntex2-alf`). Ele não tem Cronograma nem Justificativa: são seções de proposta.
- **Blocos `\begin{dica}`** do modelo trazem a orientação de cada seção. Usar como guia de redação; **não deixar no PDF** (no `main.tex` atual estão comentados).
- **Mapeamento seção a seção e divergências** do `main.tex` atual em relação ao modelo: `.claude/skills/revisao-tcc/referencias/estrutura-e-profundidade.md` §1. Cada divergência é decisão do autor.
- A saída continua só em `latex/tcc_artigo/`. O modelo não se edita.

**Skills: quando usar cada uma** (carregam pela descrição; em dúvida, escolher por esta tabela).

| Contexto | Skill |
|---|---|
| Escrever ou reescrever seção do `main.tex` a partir dos resultados; converter texto de proposta em relato; fechar o TCC | `escrita-tcc-resultados` |
| Revisar o texto (referências, estrutura, profundidade, linguagem, formatação), dar parecer, simular banca, preparar a entrega ao orientador | `revisao-tcc` (com `make auditar-tcc`) |
| Qualquer edição em `latex/` ou `referencias.bib` (convenções abntex2, tabelas, figuras, resumo) | `abnt-latex` |
| Adicionar ou alterar referência ou citação nova | `verificacao-citacoes` (obrigatória) |
| Reportar métricas, comparações, McNemar, limiar, ablação | `avaliacao-baselines` |
| Terminologia e conceitos de Entity Matching, blocagem, métricas | `dominio-entity-matching` |
| Regras de match/não-match, anotação, teste padrão-ouro | `protocolo-anotacao-em` |
| Mudar script, seed, config ou qualquer coisa que altere um número | `reprodutibilidade-ml` |
| Texto ou código sobre treino, inferência e a plataforma Dharma-AI | `maquinaria-dharma-ai` |

**Fluxo:** (1) `escrita-tcc-resultados`: plano de mudanças, aval do autor, edição. (2) `make latex` e `make auditar-tcc` (zero ERRO). (3) `revisao-tcc` completa, que devolve um relatório de achados. (4) O autor decide o que aplicar. (5) Corrigir e repetir (2) a (4).

**Regras da fase final:**

- Revisão produz **relatório**; só se edita o texto depois do aval do autor. O Claude não commita (cabe ao autor).
- Nenhum número no texto de memória: vem de tabela gerada, de `resultados/` ou de registro em `docs/`.
- Tabela e figura geradas não se editam à mão; o conserto é no script 02, 03 ou 06 (AGENTS.md §4), com aval.
- Marcador pendente (`[a definir]`, `[VERIFICAR]`) nunca fica visível no PDF e nunca é preenchido por conta própria: vira pergunta ao autor.
- Referência nova só com verificação em fonte primária. Não reabrir ADR.

## Maquinaria Dharma-AI (referência para o script 05, CPT/SFT e Dataset Generator)

O treino e a inferência rodam só na plataforma Dharma-AI (biblioteca `dharma-ai`, API Samsara pelo proxy Keycloak (VPN), sem ClearML); o clone da biblioteca está em `dharma-ai/`. Resumo e checklist: skill `.claude/skills/maquinaria-dharma-ai/SKILL.md` (**ler antes de escrever ou revisar o `scripts/05_finetuning.py`, configs de treino ou inferência, ou qualquer uso do Dataset Generator**). Referência técnica com fontes: `apoio-dharma/referencia/` (começar por `00_INDICE.md`). Registro de conflitos TCC × plataforma: `docs/conflitos_dharma_ai.md`. Referência do acesso à Samsara: skill `dharma-samsara-api` no `poc-template` (branch `dev`), somente leitura e fora do git; migração em `docs/migracao_samsara_proxy_2026-12-01.md`.

- **Decisões vigentes (2026-11-25):** Cross-Encoder implementado como SFT `HFLanguage` com rótulo-letra (`A`/`B`) e score = P(`A`) no primeiro token, lido por logprob (PR na biblioteca) ou, na reserva, por amostragem (**ADR-0019**); registro de execução versionado, sem ClearML no payload (curvas do `trainer_state.json`; **ADR-0020** item 2 e **ADR-0024**); modelo-base com `revision` fixada (hoje `Qwen/Qwen3.5-2B`, ADR-0025; o Llama 3.2 3B do ADR-0002 foi substituído), bf16 sem `quantization_config`, dados no storage da plataforma com teste e TAIL sem rótulo (**ADR-0021**; tier, contingência e versão da biblioteca ainda propostos, à espera da Dharma). O harness aceita o método `cross_encoder_lora` (descongelamento pontual registrado em `configs/congelamento_avaliacao.json`).
- **Modelo-base (ADR-0025, 2026-12-01): `Qwen/Qwen3.5-2B`**, `revision` `15852e8c…`, ids de A e B `[32, 33]` (preenchidos em 2026-12-02).
- **Estado em 2026-12-02 (fim da tarde):** modelo principal treina **com** os 1.139 sintéticos (ADR-0022, emenda); B2 encerrada, só rótulos do autor (ADR-0022, desfecho); SFT `tcc-em-pxp-sft-4dcbc8f0` e validação, teste e TAIL registrados na plataforma; dry runs de treino e inferência válidos; **nenhum job real enviado ainda**. A API não recebe arquivo de dataset: o envio é a pasta pelo webapp (`05 preparar-upload`) e o registro é pela API (`05 registrar`). **Porta de entrada para continuar: `docs/estado_consolidado_para_subir_treinos_2026-12-02.md`.** O Claude nunca lê nem usa a chave da Samsara nem submete job.
- **Inferência local e quantização (2026-12-06, concluída):** o modelo final também roda localmente (Mac M4, `~/tcc-local-inferencia/`, grupo opcional `inferencia-local` no `uv.lock`; a regra "sem torch no lock" foi revogada pelo autor). Plano `docs/plano_inferencia_local_quantizacao_2026-12-06.md`, pré-registro v1 aprovado `docs/preregistro_inferencia_local_2026-12-06.md`, estado e resultados em `docs/registro_sessao_inferencia_local_2026-12-06.md` (**ler antes de mexer no custo ou na seção de custo do `main.tex`**). Resultado: L1 reproduz o L0; M8 aceitável, M4 não; sem custo em dólar da energia (decisão do autor). Nada commitado; `main.tex` e tabelas ainda não refletem isto.
- **Cópia de trabalho: `apoio-dharma/`** (somente leitura, fora do git; índice em `apoio-dharma/README.md`). **Ler daqui primeiro**; recorrer ao clone `dharma-ai/` só para o que faltar (`git -C dharma-ai show origin/<ref>:<caminho>`, sem checkout).
- **Precedência:** código e docs da `main` do clone > `dev` > notebooks de `feat/notebooks-capacitacao` > Trilha (`feature/capacitacao-tab`; boa para o porquê, obsoleta no como: Unsloth/4-bit, filas antigas, `/v1/machinery/`).
- **Dataset Generator:** a skill descreve a ferramenta, não autoriza usá-la. Suspenso (D-5) fora do escopo do ADR-0022 (só positivos de treino produto × produto, com a emenda de 2026-12-01); nunca toca teste, validação, amostra cega nem TAIL; qualquer outro uso exige ADR novo. Atenção: o `split` do Generator vem ligado por padrão (80/10/10) e deve ser desligado (`"split": false`).
- **Nunca** usar Model Evaluator, juízes LLM nem Trainer Optimizer da plataforma sobre dados do TCC.
- **CPT** é ablação opcional sem ADR; se feito, o corpus segue as mesmas regras de vazamento do treino.
- O clone e `apoio-dharma/` são somente leitura e ficam fora do git (cópia de repositório interno). Payloads censurados, YAML de treino, nomes de campos e a descrição da plataforma podem ser versionados e citados (ADR-0021); **credenciais e tokens nunca** entram em arquivo versionado (só por variável de ambiente).

## Comandos

| Comando | Efeito |
|---|---|
| `make pipeline` | roda scripts 01→06 |
| `make latex DOC=tcc_artigo` | compila o PDF do TCC |
| `make auditar-tcc` | audita o texto (citações, labels, tabelas, marcadores, resumo); só leitura; ERRO reprova |
| `make check` | lint + typecheck + testes (mesmo do CI) |
| `make test` | pytest |
| `make typecheck` | mypy |
| `make clean` / `make latex-clean` | limpa caches / auxiliares do LaTeX |

## Antes de implementar algo novo

1. Existe spec em `specs/`? Leia antes de codificar.
2. A decisão já está em `docs/adr/`? Não reabra sem novo ADR.
3. Existe skill relevante em `.claude/skills/`? Ela carrega sozinha quando o contexto casa, mas vale checar a lista se algo parecer estranho.
3b. Vai treinar (script 05, LoRA, CPT/SFT) ou chamar o Dataset Generator? Leia a skill `maquinaria-dharma-ai` e confirme os nomes de campo no clone `dharma-ai/` (branch `main`) antes de codificar.
3c. Vai escrever, reescrever ou revisar o texto do TCC (`main.tex`, `referencias.bib`)? Leia a seção "Fase final" acima, parta do plano cronológico e do modelo do orientador e use `escrita-tcc-resultados` (escrever) e `revisao-tcc` (revisar).
4. Regra de anotação em dúvida? `docs/protocolo_anotacao.md` é a fonte — nunca inventar critério novo de match/não-match ad-hoc no código.
