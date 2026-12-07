# Prompt: executar o plano da geração final de positivos sintéticos p×p

> Para colar numa sessão nova do Claude Code em `~/TCC` (branch `feat/blocagem-produto-x-produto`).
> Gerado em 2026-12-01. Plano de referência: `docs/plano_geracao_final_pxp.md`.

---

Você está em ~/TCC. Responda em português. Esta sessão não vê a conversa anterior: tudo o que você precisa está nos arquivos citados.

## OBJETIVO
Implementar, em passos pequenos e com TDD, o plano `docs/plano_geracao_final_pxp.md` (passos P1 a P7) e preparar o runbook (§7 do plano) para o autor rodar as chamadas pagas no terminal dele. A meta do TCC é ter positivos sintéticos de treino do adaptador produto × produto, com variabilidade real, antes da entrega de 18/12/2026. A GPU da plataforma não tem previsão.

## O QUE O AUTOR JÁ APROVOU (2026-12-01)
- O texto da emenda ao ADR-0022 e ao item 3 do ADR-0015 (§3 do plano) e o novo pré-registro curto do lote final (§5 do plano).
- O desenho B2′ + B1′, a descontinuação do braço 3 e o reaproveitamento dos 543 pares do piloto (§1.2 e §2 do plano).
- A decisão de seguir sem braço vencedor, com os cortes posteriores declarados como tal.

## O QUE AINDA DEPENDE DO AUTOR (não presuma nada)
- Preço real por 1M de tokens (entrada, cache, saída). Os valores 1,10 / 0,275 / 6,60 foram inferidos; ele confere no portal. Todo cálculo de custo é paramétrico em λ = preço real / preço inferido.
- Crédito de +US$ 3 da Dharma-AI. Sem confirmação escrita, o teto é o saldo (~US$ 3,8 de US$ 10). Cenário S1 do plano.
- Qualquer chamada paga. Você nunca roda o gerador nem usa a chave.

## LIMITES ABSOLUTOS
- Só treino. Validação, teste, amostra cega e TAIL nunca são gerados nem rotulados por gerador, LLM ou juiz (ADR-0004 e 0013). Não existe nenhum caminho de código que mande texto delas ao gerador.
- Nunca leia o `.env`. Nenhuma chave, URL, host ou nome de deployment em arquivo, log, payload, memória ou resposta. As variáveis são `TCC_GERADOR_API_KEY`, `TCC_GERADOR_BASE_URL` e `TCC_GERADOR_DEPLOYMENT`, exportadas só no terminal do autor.
- Você NÃO roda `executor_piloto.py` em etapa `amostra` ou `completo`, nem `rodar_braco.sh`, nem teste que chame rede. A etapa `verificar` (sem rede, chave falsa) é permitida.
- Não edite `configs/piloto_sintetico_pxp.yaml` (o sha 1346186d… é o do pré-registro do piloto) nem os arquivos em `~/tcc-generator-teste/piloto_sintetico/`, que são o registro do piloto. Confirme o sha antes e depois (`shasum -a 256`).
- Não edite `scripts/harness_avaliacao.py`, `04_baselines.py` nem `03_construcao_dataset.py`. Não rode o 03 nem o 04 com `--teste`, `--tail` ou `--congelar`.
- Sem commit e sem push, a menos que o autor peça. Proibidos: `git add -A`, `make clean`, `git clean`, `git stash -u`.
- Repositório PÚBLICO: nada de credencial, host ou rótulo do teste. As saídas do gerador ficam FORA do repositório (em `~/tcc-generator-teste/lote_final/`) até passarem nos gates.
- `dharma-ai` não entra no `pyproject.toml` nem no `uv.lock` (AGENTS.md §2). O gerador roda só no ambiente isolado `~/tcc-generator-teste/`.
- Antes de editar spec, CLAUDE.md, AGENTS.md, protocolo ou `main.tex`, proponha o texto na conversa e espere o aval. Exceção: a emenda ao ADR-0022 e ao item 3 do ADR-0015 já está aprovada (§3 do plano); aplique o texto como está, com a data, o status e a lista de sincronizações.

## LEIA, NESSA ORDEM, ANTES DE EDITAR
1. `CLAUDE.md` e `AGENTS.md` (§2 e §3).
2. `docs/plano_geracao_final_pxp.md` inteiro. É a fonte de verdade: números, filtros, gates, passos P1 a P7, runbook, riscos.
3. `docs/adr/0022-positivos-sinteticos-de-treino-pxp-pelo-dataset-generator.md`, `docs/adr/0015-*.md`, `docs/adr/0013-*.md` e `docs/piloto_sintetico_pxp_preregistro_2026-11-27.md`.
4. O código do piloto, que você reaproveita sem quebrar (os testes dele devem seguir verdes):
   - `scripts/piloto_sintetico_pxp.py` (medidas, faixas, regras de SKU, filtros `aplicar_filtros`, preparar, avaliar, planilha, apurar, decidir);
   - `scripts/piloto_sintetico_orquestracao.py` (só stdlib: orçamento, parada no teto, redação de segredo, `executar_rotacoes`);
   - `tests/test_*piloto_sintetico*`;
   - `configs/piloto_sintetico_pxp.yaml` (só leitura);
   - `scripts/05_finetuning.py` (`exportar`, `verificar_vazamento`, `PREFIXOS_NAO_ALTA`, `_INSUMOS_DO_DATASET`) e `configs/finetuning_pxp.yaml`.
5. Fora do repositório (só leitura): `~/tcc-generator-teste/executor_piloto.py`, `~/tcc-generator-teste/rodar_braco.sh` e `~/tcc-generator-teste/piloto_sintetico/` (entrada, braco1/2/3, avaliacao, conferencia, decisao.json).
6. Memória: `~/.claude/projects/-Users-USUARIO-TCC/memory/piloto-sintetico-pxp-estado-2026-11-27.md`.

## LIÇÕES JÁ APRENDIDAS (não redescubra)
- O cliente HTTP do agente falha ("Connection error" no plano) quando reaproveitado numa 2ª rotação do mesmo processo. Regra: uma rotação ou lote por processo (`--por-processo 1`). Códigos de saída do executor: 10 = nada pendente, 11 = parou no teto, 2 = falha.
- O checkpoint de uma rotação com falha tem de ser renomeado. Se ficar no lugar, a retomada o reaproveita, gasta 0 token e repete a mesma falha (`isolar_checkpoint`).
- O `completo` sem histórico de custo para com `PARADA` (sem custo). Sempre uma amostra antes.
- Módulos carregados por `importlib` a partir de um caminho não aceitam `@dataclass` (o módulo não está em `sys.modules`). Use classes simples.
- O `python3` do sistema não lê parquet: use `uv run python`. O pandas converte `None` em `nan` na coluna `descarte`: force `dtype=object`.
- No zsh: `pipestatus[1]`; um glob sem correspondência dá o aviso cosmético "no matches found"; nunca `Ctrl-Z` (congela a chamada paga); a saída por pipe só aparece quando o processo termina.
- A 1ª conferência cega foi uma página (Artifact com `db`: coleção `anotacoes`, docs `item-NN`). URL: https://claude.ai/artifact/LGTzhEPhy3EUzUquQq6BPx. Leia o HTML com `Artifact action: "read"` para reaproveitá-lo na 2ª conferência (coleção `anotacoes2`; os 40 itens vêm da planilha da 2ª conferência, sem a chave das fontes). As respostas do autor se leem com a ferramenta `ArtifactData` (carregue-a por `ToolSearch select:ArtifactData`).

## COMO PROCEDER
1. **Ponto de partida.** Rode `git status --short` (há muito trabalho sem commit; não toque no que não for seu) e `make check`. A linha de base é **2.015 testes verdes**; registre o número. Confira o sha da config do piloto.
2. **Aplique a emenda aprovada** ao ADR-0022 e ao item 3 do ADR-0015 (texto da §3 do plano, com a data de hoje). Proponha na conversa os textos das sincronizações da lista da §3 (CLAUDE.md, AGENTS.md, spec 001 RF2/RF3/CA, `design-treino-pxp.md`, spec 003 RF3, spec 004 RF3, `docs/pendencias_autor.md`) e espere o aval antes de editar cada um.
3. **Implemente P1 a P7**, na ordem da tabela da §6 do plano, **TDD com parada no RED**:
   - escreva os testes do passo, rode e mostre-os vermelhos;
   - só então implemente até o verde;
   - ao fim de cada passo, rode `uv run ruff check`, `uv run ruff format --check`, `uv run mypy scripts/` e a suíte; pare e relate em poucas linhas.
   - Critério de aceitação do P1: `consolidar_piloto` reproduz **682 → 662 → 645 → 543** (sobreviventes do piloto → sem duplicatas entre braços → sem artefato `|`/"categoria" → sem `sim_tok` < 0,10 e sem `sim_car` ≥ 0,90), lendo só `~/tcc-generator-teste/piloto_sintetico/avaliacao/`.
   - A config nova é `configs/lote_final_sintetico_pxp.yaml` (arquivo novo); `piloto_sintetico_pxp.py` só ganha parâmetros opcionais, e o comportamento padrão continua byte a byte o mesmo (teste que roda o `preparar` do piloto antes e depois).
4. **P4 e P7 mexem em arquivos sensíveis** (executor e `rodar_braco.sh` fora do repositório; `05_finetuning.py` e `configs/finetuning_pxp.yaml`). Peça aval a cada um antes de editar. O `exportar` com `incluir: false` não pode mudar nenhum `dataset_id` existente, e `verificar_congelamento` deve continuar cobrindo o que cobria.
5. **Pré-registro do lote final.** Com `configs/lote_final_sintetico_pxp.yaml` pronto, grave a nota `docs/lote_final_sintetico_pxp_preregistro_<data>.md` com o sha256 da config e do `limites.json`, ANTES de qualquer chamada paga. Peça o aval do autor à nota.
6. **Preparação sem rede.** Rode `consolidar`, `preparar-lote` e a etapa `verificar` de cada braço (R1 do plano). Mostre ao autor: contagens, faixas, exemplos de documento e de instrução, e as projeções de custo para os três cenários com o λ que ele informar.
7. **Entrega ao autor dos comandos pagos** (R2 a R4 do plano), um bloco por vez, parando a cada ponto de verificação. Quem roda é ele, no próprio terminal, com as variáveis exportadas num subshell. Depois de cada etapa paga, ele avisa e você roda o `avaliar-lote` (sem rede) e confere:
   - o `c` medido na amostra contra o central do plano (B2′ US$ 0,0042; B1′ US$ 0,0117 por par útil). Se passar de 1,5×, pare e recalcule a alocação com ele;
   - os tetos por braço (cenário S1: B2′ US$ 2,3 e B1′ US$ 1,0; S2: US$ 4,1 e US$ 1,75);
   - a regra de parada: 3 falhas seguidas, vazamento residual > 0 (aborta) ou gasto acumulado igual ao saldo.
8. **2ª conferência cega** (P6): publique a página, o autor anota, você lê com `ArtifactData`, grava a planilha e roda `apurar2` e a regra Q3 do plano (fonte com 2 ou mais `n` em `mesmo_sku` sai inteira; controles abaixo de 3/4 invalidam a sessão).
9. **Integração ao treino** (P5 e P7): grave `dados/processados/treino_sintetico_pxp.parquet` (ignorado pelo git; confira o `.gitignore`), com `origem = sintetico_gerador`, rótulo `match`, ids `sint_ger_<hash>` e partição `treino`. Faça as duas exportações para a ablação (`incluir: false` e `incluir: true`, dois `dataset_id`). Não submeta nada à plataforma sem o autor pedir.
10. **Registro final.** Nota datada em `docs/` (resultados, custo real, λ, contagem final de pares únicos, resultado da 2ª conferência, lições novas) e atualização da memória em `~/.claude/projects/-Users-USUARIO-TCC/memory/` (sem credencial). Sem commit.

## O QUE PERGUNTAR AO AUTOR SE NÃO ESTIVER CLARO
- Preço real e crédito (acima).
- Se o ADR-0015 passa a Aceito junto com a emenda (pendência E6).
- Se faltar GPU para dois SFT: a ablação é o primeiro fator a encolher; a decisão é dele.

## FORMATO DAS RESPOSTAS
Curtas e diretas. A cada ponto de verificação: o que foi feito, o número que prova, o que vem a seguir, e o que você precisa do autor. Nunca imprima valores de variáveis de ambiente, URL de recurso ou nome de deployment.
