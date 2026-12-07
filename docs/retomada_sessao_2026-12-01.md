# Retomada da sessão de 2026-12-01 (lote sintético gerado e gravado; aguardando a plataforma)

Estado ao fim da sessão de 2026-12-01. **Nada foi commitado** (branch `feat/blocagem-produto-x-produto`, último commit `642d75b`; muito trabalho na working tree, não toque no que não for seu). `make check` verde: **2.117 testes**. **Nada foi enviado à plataforma Dharma-AI.** Entrega do TCC: **18/12/2026**. Sem previsão de GPU em 2026-11-25; **em 2026-12-01 o autor informou, via contato da Dharma-AI (Dharma), que a maquinaria voltou (não verificado: ver §7)**; credenciais da plataforma (D7) não confirmadas.

Fontes de verdade, nesta ordem: `CLAUDE.md` e `AGENTS.md` (hub e convenções), `docs/pendencias_autor.md` (lista única de pendências), ADRs 0019 a 0022, e as notas abaixo.

## 1. O que existe agora

| Peça | Estado | Onde |
|---|---|---|
| Dados p×p | Partições, treino (39.034 pares), validação (5.906; 25 `match`), teste (290 pares, rótulo do autor), TAIL (benchmark externo) | `dados/processados/` (ignorado pelo git, regenerável pelo 03; as `anotacoes*.csv` são a exceção versionada) |
| Baselines e harness | Harness **congelado** (`configs/congelamento_avaliacao.json`; sha do harness `717e1a5c…`), baselines léxicos p×p prontos | `scripts/harness_avaliacao.py`, `scripts/04_baselines.py` |
| Script 05 (treino/inferência na plataforma) | Completo em código, 10 subcomandos, testado com transporte falso. **Nunca rodou contra a plataforma real.** | `scripts/05_finetuning.py`, `configs/finetuning_pxp.yaml`, spec 003, ADRs 0019 a 0021 |
| Script 06 | Fases 1–2 com fixtures; falta a 1ª execução real | `scripts/06_avaliacao_exportacao.py` |
| **Positivos sintéticos de treino (novo)** | **1.139 pares** gravados, 2ª conferência cega aprovada (36/36), vazamento residual 0 | `dados/processados/treino_sintetico_pxp.parquet` (+ `_linhagem.csv`, `_manifesto.json`); sha256 `f4734022a45954719a326dd308ad9e382086fdb7a91670f013c07a2807714bad`; cópia em `~/tcc-generator-teste/lote_final/treino/` |
| Fonte sintética no 05 | Bloco opcional `fonte_sintetica` em `configs/finetuning_pxp.yaml`, **desligado** (`incluir: false`) | spec 003 RF3; `tests/test_integracao_05_fonte_sintetica.py` |
| Exportações locais | Duas, sem rede: sem sintético `tcc-em/pxp-sft-cc5740c3` (39.034 linhas, 46,7% `match`) e com sintético `tcc-em/pxp-sft-311d3819` (40.173 linhas, 48,2%). Validação, teste e TAIL têm os mesmos ids nas duas. | `dados/processados/plataforma/<id>/`; manifestos em `resultados/treino/` |

Detalhes do lote (custo, filtros, desvio do vazamento, lições): `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md`. Pré-registro: `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md` (config `configs/lote_final_sintetico_pxp.yaml`, sha `7174b286…`, **não editar**). Plano: `docs/plano_geracao_final_pxp.md` (executado).

## 2. Decisões do autor nesta sessão (2026-12-01)

- Emenda ao ADR-0022 e ao item 3 do ADR-0015: lote final sem braço vencedor, B2′ + B1′, filtros posteriores declarados como tais. **ADR-0015 passou a Aceito** (E6).
- λ (preço real ÷ preço inferido) **não medido** (sem acesso ao portal): pré-registro gravado com λ = 1; tetos em dólares a preço inferido. Crédito de +US$ 3 da Dharma **não confirmado**: cenário S1.
- Correção aprovada: filtro de vazamento repetido sobre o conjunto consolidado (2 pares removidos). Q3 aprovado.
- Preço colado do Google (US$ 0,10 / 0,01 / 0,50 por 1M) **não foi adotado**: não é a fatura e diverge ~10× do inferido. A única medida confiável é o custo cobrado no portal.

## 3. Prontidão para subir treinos (diagnóstico de 2026-12-01, a reconferir)

**Resposta curta:** quando a plataforma liberar, o **primeiro SFT (sem sintético) está pronto no código**, mas **não pode subir por falta de pré-requisitos externos**; e o **segundo SFT da ablação (com sintético) ainda não está pronto no código**.

### 3.1 Pré-requisitos externos (nenhum cumprido; dono: autor, com a Dharma)

| Item | O que falta | Referência |
|---|---|---|
| D1 | Acesso à plataforma: ambiente e chave da API Samsara, tag da biblioteca em produção, tier (`h100-half`?) e VRAM, `dry_run` em `/v1/train/`, `team`/`project` no storage, conta ClearML, tempo-limite e cota | `docs/pendencias_autor.md` D1; `docs/conflitos_dharma_ai.md` §5 |
| D3 | Licença do LLaMA 3.2 3B no Hugging Face, `HF_TOKEN`, e `modelo.revision` (commit de 40 hex) em `configs/finetuning_pxp.yaml` (hoje `null`). **Sem `revision` o 05 se recusa a montar qualquer payload** (CD-17). | D3; ADR-0021 item 1 |
| D7 | Credenciais no ambiente (nunca em arquivo): Samsara, ClearML (escrita e leitura), upload ao storage, `HF_TOKEN`. Solicitadas à Dharma em 2026-11-27, sem resposta | D7 |
| D6 | PR de logprobs na biblioteca (leitura preferencial do score). Reserva implementada: amostragem K = 64, que **satura** (poucos scores distintos; ameaça a PR-AUC) | D6; ADR-0019; CD-39 |
| D10 | Smoke na plataforma: `inferencia.allowed_token_ids` (ids de `A` e `B`, um token cada; `predizer` recusa sem eles), `plataforma.dharma_ai_tag_esperada`, ordem `subir` → `submeter --smoke` → `acompanhar` → `predizer --smoke --enviar` | D10 |
| ADR-0021 | Itens 3 (tier), 4 (contingência) e 5 (versão da biblioteca) ainda **propostos**, à espera da Dharma | ADR-0021 |
| GPU | Sem previsão. Sem GPU não há treino nem inferência do modelo | D1; A9 |

### 3.2 Lacuna de código para a ablação (achado desta sessão, não implementada)

Verificado por leitura do `05_finetuning.py`:
1. **Não há seletor de manifesto.** `submeter`, `predizer`, `importar` e `subir` leem sempre `resultados/treino/manifesto_exportacao_pxp.json` (`_ler_manifesto`). Hoje ele aponta para o SFT **sem** sintético (`cc5740c3`). Treinar o SFT **com** sintético exigiria reexportar com `incluir: true` (o que sobrescreve o manifesto padrão) ou acrescentar uma opção ao 05.
2. **O segundo SFT usaria os mesmos nomes do primeiro.** `saida.model_id_sufixo`, `saida.run_name` e `saida.experiment_name` são fixos no YAML (o `model_id` é "um por adaptador"). A plataforma sobrescreve os **datasets** sem versão (ADR-0021 item 6); **não verifiquei** se também sobrescreve um `model_id` repetido, mas dois SFT com o mesmo `model_id` e `run_name` são, no mínimo, ambíguos no ClearML. Dois SFT precisam de `model_id_sufixo` e `run_name` distintos.
3. **Só existe um nome de método fine-tuned.** O registro de execução é por `task_id` (`resultados/treino/run_pxp_<task_id>.json`), mas `METODO_POR_VARIANTE` mapeia `lora` para `cross_encoder_lora`, e as predições (`resultados/predicoes/produto_produto_<conjunto>_cross_encoder_lora.parquet`), o limiar e o congelamento usam esse nome. Duas variantes de SFT sobrescreveriam as predições uma da outra. A segunda variante precisa de nome de método próprio, e o harness está congelado (o nome atual entrou por descongelamento registrado em 2026-11-25), então isso exige novo descongelamento registrado **antes de qualquer predição do fine-tuned**. Verificado por leitura do código, não executado.

Mudar o 05, o YAML ou o congelamento exige o aval do autor.

### 3.3 Decisões que são do autor

- **Qual SFT treinar primeiro (ou só)** se houver GPU para apenas um. O plano diz que a ablação é o primeiro fator a encolher; então o texto declararia que o efeito do sintético **não foi medido**.
- **Adaptador produto × dicionário (pxd)**: `exportar --adaptador pxd` levanta `NotImplementedError` e `configs/finetuning_pxd.yaml` não existe (depende do D-5, que segue suspenso para essa fatia). É o primeiro candidato a cair se a GPU demorar; cortá-lo exige ADR novo (ADR-0013).
- Mudar `incluir` para `true` por padrão (hoje `false`).

## 4. Pendências abertas (resumo; a lista única é `docs/pendencias_autor.md`)

- **D13:** rever os 6 positivos `autor_b2` com conflito de variante antes do SFT (ruído de rótulo no treino real, independente do sintético).
- **λ medido** e **confirmação escrita do crédito de +US$ 3** (só necessária para gerar mais).
- **E2:** `main.tex` ainda não reflete o ADR-0014 nem o lote sintético; as limitações a declarar estão em `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md` (cortes posteriores, desvio do vazamento, viés de unidade do `extend`: B1′ 63% de pares com unidade reescrita, contra ~8% no real). Sincronizar o ADR-0011, o `plano_desenvolvimento.md` e o `main.tex` após E6, **com aval do autor**.
- **E3:** `docs/diario_pesquisa.md` sem entrada desde 2026-10-31 (texto é do autor; posso redigir uma proposta).
- **D12:** correção do Makefile (só o autor autoriza).
- Revisão do código desta sessão por outra sessão é bem-vinda (`/code-review`).

## 5. Regras que não mudam

- Validação, teste, amostra cega e TAIL nunca são gerados nem rotulados por gerador, LLM ou juiz (ADR-0004, ADR-0013). Cross-Encoder é a única arquitetura (ADR-0001).
- Nunca abrir o `.env`; nenhuma chave, URL, host ou nome de deployment em arquivo versionado, log, payload ou resposta.
- Claude **nunca** roda chamadas pagas nem usa a chave: o autor roda `~/tcc-generator-teste/rodar_braco.sh` no próprio terminal.
- Não editar `configs/piloto_sintetico_pxp.yaml` (sha `1346186d…`), `configs/lote_final_sintetico_pxp.yaml` (sha `7174b286…`), `configs/congelamento_avaliacao.json`, `scripts/harness_avaliacao.py`, `04_baselines.py`, nem rodar o 03 ou o 04 com `--teste`, `--tail` ou `--congelar`.
- Sem commit e sem push, a menos que o autor peça. Proibidos: `git add -A`, `make clean`, `git clean`, `git stash -u`.
- Antes de editar spec, `CLAUDE.md`, `AGENTS.md`, protocolo ou `main.tex`, propor o texto e esperar o aval.

## 6. Comandos úteis (todos locais, sem rede)

```bash
make check                                                                        # lint + mypy + testes (2.117)
uv run python scripts/05_finetuning.py exportar --adaptador pxp                   # idempotente; com incluir: false reproduz o manifesto de 27/11 (e90d14c9…)
uv run python scripts/05_finetuning.py subir --adaptador pxp --so-verificar       # relê e confere os datasets exportados
uv run python scripts/05_finetuning.py payload --adaptador pxp --smoke            # prévia censurada; exige modelo.revision (D3)
uv run python scripts/lote_sintetico_pxp.py consolidar --base ~/tcc-generator-teste/lote_final --final   # refaz o consolidado (derivado)
shasum -a 256 configs/piloto_sintetico_pxp.yaml configs/lote_final_sintetico_pxp.yaml   # 1346186d… e 7174b286…
```

Para exportar a variante com sintético (e voltar), troque `fonte_sintetica.incluir` no YAML, rode `exportar` e desfaça a troca; o manifesto de cada variante fica arquivado como `manifesto_exportacao_pxp_<id8 do sft>.json`.

## 7. Atualização (2026-12-01, depois da retomada): maquinaria de volta e duas tarefas condicionais

- **Informado pelo autor, não verificado:** o contato da Dharma-AI (Dharma) disse que a maquinaria voltou. Antes de qualquer plano, confirmar com o autor o que isso inclui de fato: GPU disponível (qual tier, quanto tempo e cota por run), credenciais da Samsara, ClearML e storage (D7), tag da biblioteca em produção (D1), `HF_TOKEN` e licença do LLaMA (D3). As seções 3.1 e 3.2 acima continuam valendo até essa confirmação.
- **Tarefa A (condicional): código para subir o SFT com sintético.** Só é necessária se houver GPU e tempo para **dois** SFT (a ablação, spec 004 RF3). Se houver para **um** só, **não há código novo**: escolhe-se a variante, reexporta-se com `incluir` correspondente (o manifesto padrão passa a apontar para ela) e segue o fluxo existente. Se forem dois: seletor de manifesto no 05, `model_id_sufixo`/`run_name` distintos, nome de método próprio para a 2ª variante (descongelamento registrado do harness antes de qualquer predição do fine-tuned), specs 003/004 atualizadas, TDD com transporte falso, **aval do autor antes de editar** o 05, o YAML e o congelamento (D14).
- **Tarefa B (condicional, só se der tempo e compensar): gerar mais sintéticos com um modelo open source numa GPU da plataforma.** Hoje são 1.139 de um teto de 3.000 (ADR-0022), então há folga de 1.861. Tem que ser avaliada antes (D15): exige emenda ao ADR-0022 (o item 1 proíbe o serviço e o endpoint `POST /v1/dataset-generator/` e nomeia o gerador usado), novo pré-registro com novo sha, os mesmos filtros e gates Q1–Q3, **nova 2ª conferência cega** (40 itens do autor; outro gerador tem outro perfil de erro) e a mesma regra de que validação, teste, amostra cega e TAIL nunca entram. Compete por GPU com o caminho crítico (SFT, inferência em validação, teste e TAIL), que tem prioridade. Como o efeito esperado de mais ~1.800 positivos num treino de 40 mil é pequeno e a ablação (teste de 290 pares) pode nem detectá-lo, o "compensa" precisa de justificativa numérica.
- **Caminho crítico até 18/12/2026** (ordem, a detalhar pela sessão): D3 (`revision`) → smoke (D10) → `subir` → SFT → `predizer` na validação → `congelar-limiar` → `predizer` no teste e na TAIL → `importar` → script 06 → `main.tex` (E2). As tarefas A e B entram em paralelo só se não atrasarem esse caminho.
