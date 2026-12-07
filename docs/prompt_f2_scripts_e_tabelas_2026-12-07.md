# Prompt da F2: scripts e tabelas (2026-12-07)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão nova do Claude Code aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`, HEAD `2231a90`, árvore limpa). A sessão não vê as anteriores.

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Esta sessão não vê as anteriores: tudo de que precisa está nos arquivos citados.

**Regras da sessão**
- Não abra `.env`, `test.py` nem `~/.dharma/`. Não faça push. Não treine, não chame a plataforma Dharma-AI nem API paga (Luna, Azure): tudo roda local, sobre os resultados que já existem.
- Mostre **cada diff e espere o meu aval antes de gravar**. Depois do aval e com `make check` verde, faça um commit local por item (`git add` arquivo por arquivo, sem `-A`; mensagem terminada em `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`). Nada de `docs/adr/` (ignorado). No último commit, inclua `docs/prompt_f2_scripts_e_tabelas_2026-12-07.md` (hoje sem rastreio).
- Nenhum número de memória. **Nenhum número muda**: se uma métrica ou tabela mudar além de formato (vírgula decimal, cabeçalho, `\fonte`) ou de linha removida por corte, pare e me avise. Seeds fixas e configs versionadas.
- Não toque em `main.tex`, `referencias.bib` nem nos ADRs. Use as skills `reprodutibilidade-ml` e `avaliacao-baselines`.
- Leia primeiro: `docs/plano_finalizacao_tcc_2026-12-07.md` (decisões D03, D13, D14, D20 a D22, P5, P7, e a linha "F2" da seção 5), `CLAUDE.md`, `AGENTS.md` (§4) e `scripts/README.md`.

**Contexto.** O texto final trata só de produto × produto (ADR-0023, `docs/adr/0023-*.md`, só no disco). A F2 prepara os scripts e as tabelas que a escrita (F4) vai usar. Estado conferido hoje: `make auditar-tcc` falha por motivos do texto (cronograma sem fonte, capa "Proposta"); isso é F4 e F5, **não** F2.

**Itens, nesta ordem**

1. **Auditor (D03).** `scripts/auditoria_tcc.py`, `_RE_MARCADOR` (linhas ~472 a 473): hoje cobre `VERIFICAR`, `DECISÃO PENDENTE`, `HIPÓTESE`, `PENDENTE` e `a definir`, mas **não pega `[a confirmar…]` nem `[a levantar…]`**. Escreva primeiro o teste que falha (`tests/test_auditoria_tcc.py`), depois corrija. Antes de fixar o padrão, rode-o contra o `main.tex` atual e me mostre os acertos e possíveis falsos positivos. Se achar necessário um padrão mais geral (`[a …]`), proponha como pergunta.

2. **Script 06 (P7) e órfãs (P5), juntos.** O 06 está congelado: o registro é `configs/congelamento_exportacao.json` (`insumos.script_06.sha256`) e o **precedente de descongelamento de 2026-12-04** (campos `data`, `insumo`, `motivo`, `mudanca`, `sha256_anterior`, `sha256_novo`, ...) é o molde. Antes de editar, leia esse registro e o código que verifica o hash. Mudanças, todas sem alterar nenhuma métrica:
   - `\fonte` na figura `fig_curvas_treino_pxp` (hoje sem fonte).
   - Vírgula decimal em `tab_execucao_treino_pxp` (linhas 18 e 21 usam ponto).
   - **Apêndice C:** substituir `tab_taxonomia_erros_pxp` e `tab_exemplos_erros_pxp`, hoje heurísticos (tudo caiu em "outro"), pela taxonomia **manual do autor**, lida de `dados/processados/anotacoes_erros_lora_pxp.csv` e `taxonomia_erros_lora_pxp.csv` (insumos privados e ignorados pelo git: o 06 deve dar erro claro se faltarem, e os testes usam fixtures; só o `.tex` gerado é versionado). A taxonomia tem T1 a T9, e T8 "Outro" ficou com 0 pares. **Antes de escrever**, me proponha as colunas da tabela dos 18 pares (as descrições são texto dos dados; a observação é texto meu), a tabela-resumo por categoria e se T8 aparece com zero. Não classifique nada: a classificação é minha.
   - **Órfãs:** remover `tab_coeficientes_modelo`, `tab_comparacao_modelos`, `tab_dicionario_dados`, `tab_estatisticas_descritivas` e `tab_matriz_confusao` (referência zero no `main.tex`). **O 06 ainda as gera** e há uma lista de "resíduos do template" na allowlist (linha ~203, com teste), então remova também geradores, entradas e testes correspondentes (`tab_estatisticas_descritivas` tem 1 teste). **Não remova** `tab_ngramas`, `tab_cronograma_execucao` (o `main.tex` ainda a usa; sai na F4) nem `tab_recall_blocagem*`.
   - Registre o descongelamento: nova entrada em `descongelamentos` no molde de 04/12, `sha256_novo` e o `insumos.script_06.sha256` atualizados, e as saídas novas na allowlist. Rode o 06 sobre os resultados existentes e prove que **os CSVs de `resultados/metricas/` não mudaram** (compare hashes antes e depois).

3. **Script 02 (D13).** EDA só do PDV, com vírgula decimal. O 02 gera hoje `fig_comprimento_descricoes`, `fig_jaccard_lojas`, `tab_comprimento_descricoes`, `tab_exemplos_ruido`, `tab_formas_unidade`, `tab_heterogeneidade_exemplos`, `tab_ngramas` e `tab_vocabulario`, e o arquivo cita "dicion" em dezenas de pontos. Mapeie quais saídas comparam PDV com o dicionário e proponha, saída por saída, se ficam (só PDV), mudam ou saem; só depois edite. A base limpa está em `dados/processados/` (local). O `make auditar-tcc` hoje aponta ponto decimal em `tab_comprimento_descricoes.tex`: deve sumir. Depois de regenerar, `git diff` das tabelas deve mostrar só formato e linhas cortadas. Zero menção ao dicionário no que for gerado (D14).

4. **Comparador (D20, D22).** `scripts/comparar_inferencia_local_pxp.py` só escreve CSV hoje. Faça-o gerar `.tex`: (a) a tabela da inferência local (L1, M16, M8, M4: de `resultados/inferencia_local/comparacao_teste.csv` e dos registros de equivalência); (b) a tabela de custo, **a partir de um YAML versionado novo** (`configs/custo_computacional.yaml`). Os números de tempo, energia e tokens vêm de `resultados/inferencia_local/` e de `docs/custo_computacional_lora_vs_luna_2026-12-06.md`, conferidos na fonte. **Preços em dólar: não preencha de memória.** Cada linha com preço exige `fonte` e `acessado_em` no YAML; o gerador **omite** linha sem fonte verificada (D21) e isso tem teste. Os preços oficiais chegam da F3 (outra sessão); deixe a estrutura e os testes prontos, sem valores. Ambos os `.tex` com cabeçalho "Gerado automaticamente", vírgula decimal, `\label` e `\fonte`. Os CSVs que o comparador já gera têm de sair **byte a byte idênticos** (compare hashes). Confira se o `docs/preregistro_inferencia_local_2026-12-06.md` ou o registro de 06/12 cita o hash do comparador; se citar, acrescente uma nota datada com o novo, sem reescrever o antigo.

**Critério de saída**
- `make check` verde; o novo teste do auditor passa; testes dos itens 2 a 4 incluídos.
- Toda tabela gerada tem cabeçalho "Gerado automaticamente"; nenhuma `.tex` gerada foi editada à mão.
- Registro de descongelamento do 06 feito, sem mudança em `resultados/metricas/*.csv` (hashes iguais).
- `grep -rniE 'dicion'` nos `.tex` gerados vazio.
- No fim: lista de commits (hash e arquivos), o que ficou de fora de propósito (preços da F3, remoção do cronograma no F4) e `git status`.

**Pergunte-me, não decida:** colunas e formato do apêndice C; quais saídas do 02 ficam; qualquer coisa que altere número; qualquer preço.

**Fora do escopo:** F3 (referências), PUB, F4 (redação) e qualquer edição de `main.tex`.
