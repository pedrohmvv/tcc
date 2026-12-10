# Regras e Diretrizes do Projeto (AGENTS.md)

Convenções de engenharia para qualquer agente ou pessoa que altere este repositório.

**Escopo do TCC, restrições inegociáveis, ADRs e mapeamento canônico dos scripts 01–06:** `CLAUDE.md`. Este arquivo não reabre essas decisões. Em conflito com o template legado (`scripts/README.md`, I/O de churn/`tex/`), prevalecem `CLAUDE.md` e as specs.

## 1. Ferramentas e dependências

- Gerenciador exclusivo: `uv`. Fonte da verdade: `pyproject.toml` + `uv.lock`.
- Não criar nem atualizar `requirements.txt`.
- Instalar: `uv sync` ou `make setup` / `make setup-dev`.
- Lint e formatação: `ruff` via `make lint` e `make format`. Estilo: aspas duplas, line-length 100, indentação de 4 espaços (`pyproject.toml`).
- Type hints em código novo; checagem com `make typecheck` (mypy).
- Antes de um comando ad-hoc, verificar se o `Makefile` já cobre (`make help`).

## 2. Pipeline

Scripts numerados em `scripts/`, sequenciais, executáveis ponta a ponta com `make pipeline`. Cada script consome a saída do anterior.

Mapeamento canônico (implementar nesta direção; ver `CLAUDE.md` e `specs/`):

| Script                         | Spec      | Saída esperada                                                                                       |
| ------------------------------ | --------- | ----------------------------------------------------------------------------------------------------- |
| `01_coleta_dados.py`         | 001 (RF0) | valida `dados/brutos/` (imutáveis) e grava a base limpa em `dados/processados/` (ADR-0012)       |
| `02_analise_exploratoria.py` | 001       | EDA da base limpa do PDV (só produto × produto no texto): estatísticas em `resultados/` + tabelas/figuras de EDA em `latex/tcc_artigo/` |
| `03_construcao_dataset.py`   | 001       | partições e candidatos em `dados/processados/`                                                    |
| `04_baselines.py`            | 002       | preditores clássicos + LLaMA zero-shot                                                               |
| `05_finetuning.py`           | 003       | LoRA do Cross-Encoder                                                                                 |
| `06_avaliacao_exportacao.py` | 004       | métricas + exportação para `latex/tcc_artigo/`                                                   |

**Treino (script 05):** a referência é a biblioteca `dharma-ai` (clone local `dharma-ai/`, somente leitura, fora do git). Antes de escrever o 05 ou configs de treino, ler `.claude/skills/maquinaria-dharma-ai/SKILL.md` e os ADRs 0019–0021. O treino e a inferência do modelo rodam só na plataforma Dharma-AI. Os testes do 05 rodam em CPU sem `torch`: montagem e allowlist do payload, exportação, asserts de vazamento e importação de predições, com cliente HTTP falso. Nenhuma dependência de `dharma-ai`, `torch` ou `clearml` no `uv.lock`; upload e download do storage rodam com a `dharma-ai` por cima do ambiente do projeto (`uv run --with`), sem entrar no `uv.lock`. O envio de datasets é a pasta gerada por `05 preparar-upload`, subida pelo autor no webapp (a API não recebe arquivo); estado em `docs/retomada_sessao_2026-12-01_noite.md`. O Dataset Generator segue suspenso, exceto para os positivos sintéticos de treino produto × produto do ADR-0022 (emenda de 2026-12-01), que rodam só no ambiente isolado `~/tcc-generator-teste/`, pelo autor (`CLAUDE.md`).

Não criar subdiretórios fora das saídas esperadas em `dados/`, `modelos/`, `resultados/` e `latex/tcc_artigo/`. Configs de etapas estocásticas ficam em `configs/` (YAML versionados).

## 3. Testes (`tests/`)

`pytest`, três camadas. Rodar com `make test` ou `uv run pytest tests/ -v`.

1. **Unitários puros:** lógica e bordas, sem I/O de disco.
2. **Transformação em memória:** fixtures do `conftest.py`, sem I/O de disco.
3. **Integração leve:** um teste de pipeline em `tmp_path` que verifica a passagem de artefatos 01→06.

Matplotlib/Seaborn em teste: backend `Agg` ou mock de `savefig`.

## 4. LaTeX

Única saída de texto do TCC: `latex/tcc_artigo/` (`abntex2[article]`). Compilar com `make latex DOC=tcc_artigo` (`latexmk`).

Três categorias de arquivo em `latex/tcc_artigo/figuras/` e `tabelas/`, com regras distintas:

- **Tabelas/figuras de EDA** (caracterização da base, spec 001 — comprimento de descrições, n-gramas, vocabulário, formas de unidade, exemplos de ruído, heterogeneidade) — geradas pelo script 02, **nunca editadas à mão**. As do texto descrevem só o PDV (decimal com vírgula, milhar com ponto); as medidas contra o dicionário seguem nos CSVs de `resultados/metricas/`, fora do texto (ADR-0023). Hoje: `tab_heterogeneidade_exemplos.tex`, `tab_comprimento_descricoes.tex`, `tab_ngramas.tex`, `tab_vocabulario.tex`, `tab_formas_unidade.tex`, `tab_exemplos_ruido.tex`, `fig_comprimento_descricoes.tex`, `fig_jaccard_lojas.tex`.
- **Tabelas/figuras de resultado** (números de experimento: métricas, comparações, ablação) — geradas pelo script 06, **nunca editadas à mão**. É aqui que a regra evita número digitado errado. Exceções:
  - `tab_recall_blocagem_pxp.tex` (recall da blocagem produto × produto, por *pooling*) é gerada pelo script 03, junto com `resultados/metricas/recall_blocagem_pxp.csv`. O script 03 também gera `tab_recall_blocagem.tex` (produto × dicionário, amostra cega), que é registro histórico: a fatia foi cortada pelo ADR-0023 e a tabela deixa de ser referenciada pelo texto.
  - **Inferência local e custo (decisão do autor, 2026-12-07; D20 e D22 do plano de finalização):** o comparador `scripts/comparar_inferencia_local_pxp.py` gera `.tex` (tabela da inferência local e tabela de custo, esta a partir de um YAML versionado), além dos CSVs. Os arquivos gerados nunca se editam à mão.
- **Tabelas/figuras de conteúdo qualitativo** (não derivam de dado real: critérios de seleção, diagrama do pipeline) — escritas à mão, versionadas normalmente. Hoje: `tab_criterios_selecao_slm.tex`, `fig_pipeline.tex`. A tabela de cronograma (`tab_cronograma_execucao.tex`) deixa de ser usada: o texto final não tem Cronograma (D05, spec 005), e o arquivo sai na remoção dos órfãos.
- **Exceção à regra de não digitar tabela (decisão do autor, 2026-12-07):** a tabela de hiperparâmetros do Apêndice B do `main.tex` é digitada a partir de `configs/finetuning_pxp.yaml` e dos registros de `resultados/treino/`, sem gerador; o comentário no `.tex` registra a origem.
- **A tabela de desvios em relação ao projeto também é digitada à mão** (Seção 3.9 do `main.tex`, `tab:desvios-projeto`; aprovada pelo autor em 2026-12-09), sem gerador: o conteúdo é qualitativo e os poucos números que traz já estão publicados no texto e em `tab_kappa_reteste_pxp.tex`; o comentário no `.tex` registra a origem.

Strings LaTeX exportadas do Pandas precisam preservar escapes (`replace("_", r"\_")` e equivalentes).

Não gerar `.docx` nem outros formatos para o texto final.

**Texto final (fase de redação e revisão):** seguir o modelo do orientador em `modelo-academico/latex/tcc_artigo/` (somente leitura, fora do git; copiar a forma, nunca o conteúdo) e partir do plano cronológico `docs/base_cronologica_projeto_2026-12-07.md`. Skills por contexto: `escrita-tcc-resultados` (escrever), `revisao-tcc` (revisar e simular banca), `abnt-latex` (convenções) e `verificacao-citacoes` (toda referência nova). A tabela "quando usar cada skill", a ordem de autoridade das fontes e o escopo do texto (só produto × produto) estão em `CLAUDE.md`, seção "Fase final". `make auditar-tcc` (`scripts/auditoria_tcc.py`, só leitura, sem rede) confere citação × `.bib`, labels, legenda e "Fonte:" de tabelas e figuras, marcadores pendentes e resumo; ERRO reprova, `--estrito` reprova também AVISO. Revisão gera relatório: o texto só é editado com o aval do autor.

## 5. Comandos

| Comando                               | Efeito                         |
| ------------------------------------- | ------------------------------ |
| `make setup` / `make setup-dev`   | dependências (`uv`)         |
| `make pipeline`                     | scripts 01→06                 |
| `make latex DOC=tcc_artigo`         | PDF do TCC                     |
| `make auditar-tcc`                  | audita o texto do TCC (só leitura) |
| `make check`                        | lint + typecheck + testes (CI) |
| `make test`                         | pytest                         |
| `make typecheck`                    | mypy                           |
| `make format` / `make lint`       | ruff                           |
| `make clean` / `make latex-clean` | caches / auxiliares LaTeX      |
