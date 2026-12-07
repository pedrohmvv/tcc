# Retomada da sessão de 2026-11-27 (script 05 completo, `exportar` rodado, aguardando credenciais)

Estado ao fim da sessão de 2026-11-27. Nada foi commitado (branch `feat/blocagem-produto-x-produto`, último commit `642d75b`; muito trabalho na working tree). **Nada foi executado contra a plataforma real**: sem rede, sem credencial, sem GPU. O prompt pronto para colar numa sessão nova está na seção 6.

## 1. O que foi feito (verificado em 2026-11-27)

- `scripts/05_finetuning.py` (~3.160 linhas) com os dez subcomandos: `exportar`, `subir`, `payload`, `submeter`, `acompanhar`, `retomar`, `predizer`, `importar`, `congelar-limiar`, `exportar-run`. Bloco 1 (payloads, cliente HTTP com transporte injetável, score por amostragem), bloco 2 (`exportar`, `importar`, `congelar-limiar`) e bloco 3 (`subir`, submissão, acompanhamento, `exportar-run`).
- `make check` verde: 1.906 testes, lint e mypy (testes do 05 em `tests/test_unitario_05_finetuning.py`, `tests/test_integracao_05_finetuning.py`, `tests/test_exportacao_05_local.py`, com transporte, serviço de datasets e SDK do ClearML falsos).
- **Harness, 03 e 04 intactos.** Os hashes do harness (`717e1a5c…`; descongelamento de 2026-11-25 só para `cross_encoder_lora`) e dos baselines (`43c67800…`) conferem com `configs/congelamento_avaliacao.json`.
- **O autor rodou `exportar --adaptador pxp`** (local, sem rede). Manifesto `resultados/treino/manifesto_exportacao_pxp.json`: SFT com `train` 39.034 (18.218 `match`) e `validation` 5.906 (25 `match`); validação de inferência 1.129 pares (os dentro da blocagem congelada; 4.777 fora); teste 290 e TAIL 1.200, ambos só com `id` e `user` (sem rótulo). Ids: `tcc-em/pxp-sft-cc5740c3`, `tcc-em/pxp-validacao-5ef1f236`, `tcc-em/pxp-teste-50ea0002`, `tcc-em/pxp-tail-5307ad04`. Datasets em `dados/processados/plataforma/` (fora do git: `dados/processados/*`).
- **Desenho do limiar do modelo** (incorporado no código e nas specs 002, 003 e 004): o limiar sai da validação pela regra P2 do harness, em `resultados/treino/limiar_{adaptador}_{metodo}.csv`, com registro próprio `configs/congelamento_avaliacao_{adaptador}_{metodo}.json` (um por método), que encadeia o registro da avaliação sem alterá-lo. O `importar` do teste e da TAIL recusa rodar sem ele. O zero-shot (T12) usa o mesmo caminho.

## 2. O que ficou de fora de propósito

- Nenhum ADR editado. Nada de `main.tex`, skill ou harness nesta sessão.
- Modo `logprob` do `importar`: `NotImplementedError` até o PR de logprobs (D6); por ora só amostragem K = 64, que satura (CD-39).
- `exportar --adaptador pxd`: `NotImplementedError` (depende do D-5); `configs/finetuning_pxd.yaml` não existe.
- Script 06: não iniciado.
- Dataset Generator: pausado desde 2026-11-26; nada do 05 depende dele.

## 3. Comandos de retomada

```bash
uv run python scripts/05_finetuning.py exportar --adaptador pxp                  # local; idempotente (mesmos ids)
uv run python scripts/05_finetuning.py subir --adaptador pxp --so-verificar      # local: relê e confere os datasets
uv run python scripts/05_finetuning.py payload --adaptador pxp --smoke           # prévia censurada, sem rede; exige modelo.revision (D3)
make check                                                                       # lint + mypy + testes
```

Com as credenciais **só no ambiente do seu shell** (nunca em arquivo; `read -s`), na ordem do D10 e do D11 de `docs/pendencias_autor.md`:

```bash
# subir e exportar-run rodam em ambiente isolado (Python 3.12; subir com a dharma-ai, exportar-run com o SDK do
# clearml; os dois precisam de numpy, pandas e pyyaml; fora do uv.lock)
subir --adaptador pxp [--dataset sft|validacao|teste|tail]
submeter --adaptador pxp --smoke            ->  acompanhar --adaptador pxp --task-id <id da Samsara>
predizer --adaptador pxp --variante lora --conjunto validacao --smoke --enviar [--rodada N]
# run real
submeter --adaptador pxp                    ->  acompanhar ...  ->  exportar-run --adaptador pxp --task-id <id do ClearML>
predizer --variante lora --conjunto validacao --enviar     # baixar o saida.parquet do storage
importar --adaptador pxp --conjunto validacao --variante lora --saida <parquet>
congelar-limiar --adaptador pxp --variante lora --data AAAA-MM-DD
predizer ... --conjunto teste --enviar            ->  importar ... --conjunto teste
predizer ... --conjunto tail_benchmark --enviar   ->  importar ... --conjunto tail_benchmark
# zero-shot (T12): a mesma sequência com --variante zero_shot (não depende do treino)
```
(Fora `subir` e `exportar-run`, que rodam no ambiente isolado, todos são `uv run python scripts/05_finetuning.py <subcomando>`; `--rodada` muda a pasta de saída porque a inferência pula em silêncio uma execução repetida, CD-23.)

## 4. Pendências com dono e ordem de execução

**Autor, aguardando a Dharma** (credenciais e respostas pedidas em 2026-11-27): URL e chave da Samsara (`SAMSARA_BASE_URL`, `SAMSARA_PUBLIC_KEY`); bucket, região e `root_prefix`; `DHARMA_ORG`; credencial de escrita no storage (`subir`) e de leitura (baixar o `saida.parquet`); conta ClearML (escrita para o treino, leitura para o `exportar-run`); tag da `dharma-ai` em produção; tier e VRAM; se `dharma_ai_branch` aceita tag ou sha; se `/v1/train/` aceita `dry_run`; cota, tempo-limite e cancelamento; janela de GPU (sem previsão). Pela referência (`apoio-dharma/referencia/02_plataforma_samsara.md`, linhas 44–63), a API só exige URL e chave da Samsara e o bloco de storage; chaves AWS, monitor ClearML e `hf_token` são opcionais para ela (o ClearML é necessário ao TCC, ADR-0020; o `hf_token`, só dispensável se o worker já tiver token).

Ordem:
1. **D1/D7:** respostas e credenciais da Dharma.
2. **D3:** aceitar a licença do Llama, criar o `HF_TOKEN`, fixar `modelo.revision` (hoje `null`; sem ela o 05 não monta nenhum payload).
3. **Decisão com aval do autor, antes do primeiro `congelar-limiar`:** hoje `resolver_ambiente` (`scripts/05_finetuning.py`, ~linha 598) exige as 12 variáveis do YAML para `submeter` e `predizer --enviar`, e `validar_config` exige as 12 chaves. Se a Dharma confirmar que algumas são opcionais, o ajuste (pequeno) é no 05 e no YAML. O 05 e o YAML entram no registro do limiar: depois de congelar, qualquer edição exige descongelamento registrado.
4. **D10 (smoke):** preencher `inferencia.allowed_token_ids` (ids de `A` e `B`, um token cada) **antes** de qualquer `predizer`, que recusa montar sem eles; `subir`; `submeter --smoke`; `predizer --smoke --enviar`; depois `plataforma.dharma_ai_tag_esperada`.
5. **D11:** run real, `importar` da validação, `congelar-limiar`, `importar` do teste e da TAIL; zero-shot (T12).
6. Script 06 (Claude, quando pedido): lê `curvas_*` e `run_*` (task id no nome) e as predições.

Sem ordem fixa: D6 (PR de logprobs, Dharma); decisão de manter ou cortar o adaptador produto × dicionário (cortar exige ADR; depende da previsão de GPU); D12 (Makefile: o eco "Adaptador LoRA salvo em modelos/" é falso e `make pipeline` sai com erro 2 no 05; só o autor autoriza a correção); higiene do `.env` (remover o U+00A0 no início do valor de `SAMSARA_URL`, `chmod 600`; o autor faz, ninguém abre o arquivo); B5 (commits por caminho, nunca `git add -A`: há `anotacoes*.csv` e `proposta_tcc.docx`; a regra `.env` do `.gitignore` ainda não foi commitada); E8 (conferir as 23.758 linhas `tail_*` do treino contra o item 7 do ADR-0013 e o ADR-0015; os asserts do `exportar` passaram, a leitura do ADR é do autor); plano reserva com o orientador se não houver GPU até cerca de 08/12 (entrega em 18/12/2026).

**A confirmar só no primeiro uso real:** a coluna `origem` aceita no `save()` só no split `train` (reserva: `origem` constante na validação); os nomes dos parâmetros do ClearML que o `exportar-run` usa para a versão da biblioteca e a GPU (palavra-chave); `dry_run` em `/v1/train/`; a `revision` chegando ao vLLM com `model_ref`; as colunas reais da saída da inferência; o discriminador do monitor ClearML (`monitor` contra `name`).

## 5. Restrições que continuam valendo

- Cross-Encoder é a única arquitetura (ADR-0001); SFT com rótulo-letra A/B e score = P(`A`) (ADR-0019). Harness congelado: só se descongela com registro.
- Nenhum LLM, gerador ou juiz rotula teste ou validação; teste e TAIL vão à plataforma **sem rótulo** (ADR-0021 item 6). Model Evaluator, juízes LLM e Trainer Optimizer da plataforma: proibidos sobre dados do TCC.
- Credenciais, URL da plataforma, bucket e prefixo **nunca** em arquivo versionado, memória ou chat; o payload versionado sai censurado (segredos e infraestrutura mascarados). Ids de dataset e hashes podem ser citados.
- Sem commit nem push sem pedido; nunca `git add -A`, `make clean`, `git clean` nem `git stash -u`.

## 6. Onde ler e prompt para a sessão nova

Ordem: `CLAUDE.md`, `AGENTS.md`, esta nota; `.claude/skills/maquinaria-dharma-ai/SKILL.md`; ADRs 0019, 0020 e 0021; `specs/003-finetuning-cross-encoder/requirements.md` e `specs/004-avaliacao-e-ablacao/plano-harness.md` (T12 e T16); `docs/pendencias_autor.md` (D1, D3, D6, D7, D10 a D12, E8); o cabeçalho de `scripts/05_finetuning.py`.

```
Você está retomando o TCC em ~/TCC (branch feat/blocagem-produto-x-produto; nada commitado). Responda em português.
Leia, sem editar, na ordem: CLAUDE.md, AGENTS.md, docs/retomada_sessao_2026-11-27.md, docs/pendencias_autor.md (D1, D3, D6, D7, D10-D12, E8) e o cabeçalho de scripts/05_finetuning.py. Resuma em 10 linhas o estado e o que depende da Dharma.
Regras: não abra o .env; nenhuma credencial, URL de plataforma, bucket ou prefixo em arquivo, memória ou resposta; sem rede, commit ou push; não edite ADR, spec, skill, main.tex, harness, 03 nem 04 sem o meu aval.
Contexto novo desta sessão: [COLE AQUI o que a Dharma respondeu sobre credenciais, tier, tag e dry_run].
```
