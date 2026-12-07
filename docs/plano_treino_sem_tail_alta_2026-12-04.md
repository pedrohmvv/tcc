# Plano: treino e inferência só com dados da ALTA (ablação "sem TAIL" do pxp)

> **Decisões D1 a D8 fechadas pelo autor em 2026-12-04** (seção 1); falta só o pré-registro com sha, a aprovação para editar o 05 e a execução. Escrito em 2026-12-04 para uma sessão do Claude sem memória da conversa. **Só plano:** nada foi treinado, inferido, enviado nem commitado.
> **Marcação:** *verificado* = li no arquivo citado ou calculei a partir dele; *suposição* = estimativa minha; *a confirmar* = depende de leitura de código ou de resposta de terceiros.

## 0. O que este documento substitui

Não substitui uma seção de `docs/plano_hp_tail_gpt_2026-12-04.md`: **complementa** a seção 2 dele (Ponto 2, modelo para a TAIL). No antigo, ficou **obsoleto**: a fração "60% do treino é `tail_*`" (*verificado agora:* 23.758 de **41.071** linhas do SFT efetivamente treinado, **57,8%**; o antigo usava as 39.932 linhas de `treino_pxp.parquet`, que não contam os 1.139 sintéticos), e a recomendação "(B) trabalho futuro" para qualquer modelo de domínio. O desenho de validação cruzada na TAIL (adaptador treinado no benchmark) é outro experimento, **fechado como condicional** e registrado no índice (`docs/indice_planos_2026-12-04.md`).

**Motivação do autor:** a ALTA é supermercado, com padrão diferente do Mercado Livre. Quer ver o desempenho usando **só dados da ALTA** em treino, validação e teste, sem nenhum dado da TAIL.

## 1. Decisões abertas (cada uma com recomendação)

| # | Decisão | Recomendação |
|---|---|---|
| D1 | O que é este modelo: ablação "sem TAIL" do `pxp` ou adaptador novo que pode virar o principal? | **FECHADO em 2026-12-04 pelo autor: ablação.** O `pxp` continua principal, qualquer que seja o resultado. Detalhe na seção 2.1. |
| D2 | Com ou sem os 1.139 sintéticos? | **FECHADO em 2026-12-04 pelo autor: manter os sintéticos,** 1 treino só, (sem TAIL, com sintético). Detalhe na seção 2.2. |
| D3 | Mesmas partições e mesmos 290 pares de teste? Limiar novo? | **FECHADO (2026-12-04): sim, tudo igual**; limiar congelado de novo na validação. Seção 2.3. |
| D4 | Composição sem TAIL e desbalanço | **FECHADO (2026-12-04): sem ajuste**; declarar como limitação. Seção 2.4. |
| D5 | B2 restante (2.401 pares) | **FECHADO (2026-12-04): fora deste plano**; a premissa estava desatualizada (seção 2.5). |
| D6 | Hiperparâmetros | **FECHADO (2026-12-04): idênticos aos do `pxp`.** Seção 2.6. |
| D7 | Hipótese e como ler o resultado | **FECHADO em 2026-12-04 pelo autor:** hipótese, métrica (ΔF1 ponderado com IC bootstrap e McNemar exato nos 290 pares) e leitura da seção 3. Falta só gravar o pré-registro com sha antes de rodar. |
| D8 | Inferir também o benchmark da TAIL com o modelo sem TAIL | **FECHADO (2026-12-04): deixar para depois,** só se sobrar tempo (exige código novo no 06). Seção 6. |

## 2. Fatos e análise por decisão

### 2.0 Fatos de partida (verificados)

- **Treino atual (`pxp`, SFT `tcc-em-pxp-sft-4dcbc8f0`):** 41.071 linhas (`resultados/treino/manifesto_exportacao_pxp_4dcbc8f0.json`, `splits.train.linhas`). 20.097 `match` e 20.974 `nao_match`.
- **Origens e contagens** (`contagens.treino_por_origem` do mesmo manifesto; rótulos de `resultados/metricas/treino_pxp_resumo.csv`):

| Origem | Rótulo | Linhas | Fonte |
|---|---|---|---|
| `autor_b2` | 1.079 `match` + 895 `nao_match` | 1.974 | anotação do autor (ADR-0015; B2 encerrada em 2026-12-02, ADR-0022 desfecho) |
| `neg_tamanho` | `nao_match` | 8.200 | ALTA, tamanho diferente (ADR-0015 item 2) |
| `pos_abreviacao`, `pos_ordem`, `pos_ruido`, `pos_unidade` | `match` | 573 + 2.116 + 1.978 + 1.333 = 6.000 | ALTA, perturbação do próprio texto (ADR-0015 item 2) |
| `sintetico_gerador` | `match` | 1.139 | Dataset Generator, positivos derivados de produtos da ALTA (ADR-0022) |
| `tail_variante` | `match` | 11.719 | TAIL: `old_attack_dataset.csv`, `attack.csv` |
| `tail_nf` | `match` | 160 | TAIL: `itens_nf_normalizados.csv` |
| `tail_negativo` | `nao_match` | 11.879 | TAIL: títulos dos grupos mais slugs de URL do `octaprice_mercadolivre_{1,2}.json` (cerca de 65% dos negativos têm ao menos um título do octaprice; contagem aproximada) |

- **Natureza da TAIL no treino:** quase tudo é cosmético capilar de marketplace (amostra lida em `dados/processados/pares_tail_pxp.parquet`); só os 160 `tail_nf` parecem alimento. Positivos TAIL são ruído sintético (embaralhar, trocar letras, abreviar); negativos TAIL são só "tamanho diferente" (`configs/pares_tail_pxp.yaml`, D5). Nenhuma predição nem rótulo do benchmark da TAIL entra no treino (o `pairs_to_label.csv` só serve para excluir títulos, `scripts/03_construcao_dataset.py` `titulos_do_benchmark`).
- **O ADR-0013 previu a comparação "com/sem TAIL"** para o adaptador pxp (Consequências, item "Os dados da TAIL só alimentam o adaptador produto × produto": "a comparação 'com/sem TAIL' só se aplica ao adaptador produto × produto"). A spec 004 (`specs/004-avaliacao-e-ablacao/requirements.md`, RF3) lista "com/sem dados da TAIL, só no adaptador produto × produto" como **fator candidato**. A comparação **não foi feita**: o 05 só suporta a variante `sem_sintetico` (`VARIANTES_ABLACAO = ("sem_sintetico",)`, linha 173).
- **Estado da ablação `sem_sintetico`:** YAML pronto (`configs/finetuning_pxp_ablacao_sem_sintetico.yaml`), nunca rodada; o id do dataset dela mudou e só se regera sob pedido (`docs/pendencias_autor.md`, 2026-12-02).

### 2.1 D1: o que é este modelo

**Recomendação: ablação "sem TAIL" do `pxp`** (mesmo desenho, uma variável a menos). Motivos:

- É o desenho mais defensável: uma variável muda, o resto é idêntico (YAML, seed 42, template, modelo, validação, teste). O resultado é pareado com o `pxp` nos mesmos 290 pares.
- Atende à comparação prevista no ADR-0013 e ao RF3 da spec 004 sem reabrir decisão nenhuma.
- **Um adaptador novo como principal exigiria ADR novo:** emendaria o item 5 do ADR-0013 (a TAIL entra no treino) e o item 2 do ADR-0015 (lista a TAIL como fonte). Seria ainda **dois adaptadores** (não um terceiro), então o item 4 do ADR-0013 não é violado.
- **Escolher o principal depois de ver o teste é um problema:** é seleção usando o teste (viés otimista, a mesma lógica do plano de hiperparâmetros), e a validação (24 positivos) não pode arbitrar. Se o autor quiser manter a opção aberta, só com **regra pré-registrada antes de rodar** (por exemplo: adotar o `sem_tail` como principal somente se o IC do ΔF1 excluir 0 a favor dele **e** o McNemar exato der p < 0,05, via ADR novo). **Recomendo não** adotar regra de promoção: manter o `pxp` como principal e reportar a ablação.

### 2.2 D2: sintéticos

Combinações possíveis (TAIL × sintético):

| | Com sintético (1.139) | Sem sintético |
|---|---|---|
| **Com TAIL** | `pxp` principal (feito, `c55cf9cb…`) | ablação `sem_sintetico` (YAML pronto, nunca rodada) |
| **Sem TAIL** | **proposta: `sem_tail`** (novo) | "ALTA pura" (novo; exigiria as duas ablações juntas, que o overlay do 05 não permite hoje) |

- **Mínimo que responde à pergunta: 1 treino, (sem TAIL, com sintético).** Isola o efeito da TAIL mantendo tudo o mais do `pxp`. Os sintéticos são derivados de produtos da ALTA (ADR-0022) e foram decisão do autor para o modelo principal.
- **Opcional:** o 2º treino "ALTA pura" (sem TAIL e sem sintético), só se o autor quiser a leitura "nenhum dado externo nem gerado por LLM". Não é necessário para a pergunta "efeito da TAIL" e dobra o custo.
- Os 2 efeitos (TAIL e sintético) são de tamanhos muito diferentes: a TAIL é 57,8% das linhas; o sintético, 2,8%. Por isso a ablação `sem_tail` tende a ser a mais informativa (*suposição*).

### 2.3 D3: validação, teste, partições e limiar

- **Partições (verificado):** `resultados/metricas/particao_pxp.csv` (treino 12.656 produtos em 8.682 componentes; validação 9.953 produtos em 3.650; teste 6.312 produtos em 175). O ADR-0015 (item 4) diz que a partição por componente conexo acontece **antes de qualquer geração**, e `montar_treino_pxp` recebe só `produtos_treino` (`scripts/03_construcao_dataset.py`). Os pares da TAIL têm ids `tail_…` que nunca coincidem com produto real (asserts em `montar_treino_pxp`). **Remover a TAIL não altera nenhuma partição, nem a validação, nem o teste. Nada precisa ser refeito.**
- **Teste:** os mesmos **290 pares** (`teste_pxp.parquet`), para o resultado ser pareado com o `pxp`.
- **Limiar (o que muda):** o modelo `sem_tail` é outro adaptador, então precisa de **novo congelamento do limiar na validação** (`congelar-limiar`), com os mesmos 1.129 pares dentro da blocagem e **24 `match`** (IC do limiar do `pxp`: [0,531; 1,0]). Nunca olhando o teste. O registro novo seguiria o padrão `configs/congelamento_avaliacao_pxp_cross_encoder_lora_sem_tail.json` (por analogia com o da `sem_sintetico`).
- **Ordem protegida pelo código (verificado nos docs):** o `importar` do teste recusa rodar sem o registro do método.

### 2.4 D4: composição sem a TAIL

Cálculo sobre o manifesto (verificado; contagens somam 41.071 − 23.758 = 17.313):

| | Linhas | `match` | `nao_match` | % `match` |
|---|---|---|---|---|
| `pxp` atual (com TAIL, com sintético) | 41.071 | 20.097 | 20.974 | 48,9% |
| **Sem TAIL, com sintético** | **17.313** | **8.218** | **9.095** | **47,5%** |
| Sem TAIL, sem sintético | 16.174 | 7.079 | 9.095 | 43,8% |

- **Balanceamento:** sem TAIL a fração de `match` fica em 47,5%, quase igual à de hoje. **Não pede ajuste.** (O limite de fração de `match` ≤ 0,55 da fonte sintética não é violado.)
- **O que não muda e merece declarar:** 90,2% dos negativos (8.200 de 9.095) são `neg_tamanho`, e os negativos difíceis reais são só os 895 `autor_b2`. Os negativos da TAIL também eram só "tamanho diferente", então **tirar a TAIL não remove negativos difíceis**. O risco de atalho "mesmo tamanho ⇒ match" já está declarado no ADR-0015 (Consequências). Os positivos são 6.000 perturbações (73% dos positivos sem TAIL), mais 1.079 da B2 e 1.139 sintéticos.
- **Ajuste de desbalanço (pesos, reamostragem):** **não fazer.** Seria um hiperparâmetro novo (viola "só uma coisa muda") e não há como escolhê-lo sem olhar o teste. Declarar como limitação.
- **Passos de treino:** 41.071 / 32 → 2.568 passos em 2 épocas (verificado, bate com a retomada de 03/12). Sem TAIL: ~1.084 passos (*cálculo:* 17.313 / 32 arredondado para cima × 2). O número de passos muda como consequência de menos dados; declarar.

### 2.5 D5: B2 restante

- **A premissa do pedido está desatualizada.** A pendência A5 foi **encerrada em 2026-12-02**: o autor parou com 1.087 `match`, 899 `nao_match` e 17 `incerto`; os pares sem rótulo ficam fora do treino. O ADR-0022, "Desfecho (2026-12-02, noite)", registra: a triagem por LLM **só ordenou a leitura do autor**, o grupo `RESTANTE` (1.103 pares) ficou **fora** do treino, nenhum rótulo de LLM entrou no treino, e a B2 do treino tem **1.974 pares**. A emenda de 2026-12-02 ao ADR-0022 já existe (a "emenda de ADR" não é mais pendente).
- **Decisão:** eles **ficam fora deste plano** (a B2 está encerrada), o que é **consistente** com as regras de anotação: só rótulo do autor entra (`autor_b2`), e par sem rótulo nunca vira `nao_match` por inferência.
- Se o autor reabrir a B2, isso é outro trabalho e exige as mesmas regras do ADR-0022.

### 2.6 D6: hiperparâmetros

Os mesmos de `configs/finetuning_pxp.yaml` (lr 2e-4, 2 épocas, batch 32, r=16, alpha=32, dropout 0,05, warmup 50, `eval_steps` 200, seed 42, `data_seed` 42, template com `template_sha256` `0c242385b03d5179d09434215a7c14534d512fded35fd94279d3627db8a7a605`, modelo `Qwen/Qwen3.5-2B` com `revision` `15852e8c16360a2fea060d615a32b45270f8a8fc`). Coerente com `docs/plano_hiperparametros_condicional_2026-12-04.md`: a decisão é **não buscar**. A ablação muda só a fonte dos dados (e, por consequência, o número de passos).

## 3. D7: hipótese e leitura do resultado (pré-registrar antes de rodar)

- **Hipótese (H1):** a TAIL (57,8% do treino, quase toda de outro domínio e de ruído sintético) **não ajuda** (ou prejudica) o desempenho na ALTA. **H0:** ajuda ou é neutra.
- **Métrica que decide:** **ΔF1 ponderado** (estimativa pós-estratificada) do teste, `sem_tail` menos `pxp`, **com IC por bootstrap** (`configs/avaliacao.yaml`: `n_boot: 10000`, `seed: 42`, *verificado*). **Teste pareado:** McNemar exato nos 290 pares, sem peso (já é o desenho do 06, `configs/avaliacao.yaml`). Secundárias: relato por estrato, precisão e recall, PR-AUC da validação (24 positivos, ruidosa).
- **Se melhorar** (IC do ΔF1 exclui 0 a favor do `sem_tail`): a TAIL atrapalha, por ruído sintético, por atalho ou por diluir a B2. Reportar; **o `pxp` continua principal** (D1); discutir a diferença no texto e propor ADR só se o autor quiser adotar.
- **Se piorar** (IC exclui 0 a favor do `pxp`): a TAIL ajuda **mesmo sendo de outro domínio** (mais volume, regularização, variedade de ruído). É o resultado que justifica manter a TAIL.
- **Se empatar** (IC inclui 0, McNemar não significativo): o teste não detecta efeito. **Não é evidência de equivalência**: com 290 pares e 142 `match`, o IC do F1 do `pxp` no teste é [0,678; 0,957] e só diferenças grandes são detectáveis (a menor diferença detectável pareada não foi calculada; *suposição:* da ordem de 0,10 a 0,15). Dizer isso no texto.
- **Não decidir nada pelos números da validação** (24 positivos).

## 4. Fluxo ponta a ponta e quem executa

Regra do projeto: **o Claude nunca lê a chave da Samsara nem submete job.** Quem submete, sobe pasta no webapp e baixa do S3 é o autor.

| # | Passo | Comando / arquivo (*confirmar flags com `--help` de cada subcomando*) | Quem |
|---|---|---|---|
| 0 | Decidir D1 a D8, pré-registrar hipótese e regra de leitura | este documento; novo doc de pré-registro com sha | autor decide; Claude redige |
| 1 | Avalizar editar o 05 e os testes (e o descongelamento) | ver seção 5 | **autor** |
| 2 | Estender o 05: variante `sem_tail` em `VARIANTES_ABLACAO`; chave nova `fonte_tail.incluir` no overlay (hoje o overlay só aceita `saida.model_id_sufixo`, `saida.run_name`, `fonte_sintetica.incluir`); filtro das origens `tail_*` no `exportar`; `configs/finetuning_pxp_ablacao_sem_tail.yaml`; testes em CPU com cliente falso; `make check` | `scripts/05_finetuning.py`, `tests/` | Claude (com aval) |
| 3 | Manifesto e exportação | `uv run python scripts/05_finetuning.py exportar --adaptador pxp --ablacao sem_tail`. Conferir 17.313 linhas, 8.218 `match` e 9.095 `nao_match`, asserts de vazamento verdes. O script 03 não precisa ser rodado de novo (*suposição:* o filtro é no 05, sobre `treino_pxp.parquet`) | Claude (local, sem rede) |
| 4 | Pasta de upload | `05 preparar-upload --adaptador pxp --ablacao sem_tail` → `dados/processados/plataforma_upload/` | Claude (local) |
| 5 | Subir a pasta pelo webapp (a API não recebe arquivo) | webapp | **autor** |
| 6 | Registrar o dataset | `05 registrar --adaptador pxp --ablacao sem_tail` (API Samsara, proxy Keycloak, VPN) | **autor** |
| 7 | Dry run do payload de treino e revisão | `05 payload --adaptador pxp --ablacao sem_tail` | Claude (local); autor revisa |
| 8 | Submeter o treino e acompanhar | `05 submeter … --ablacao sem_tail`, `05 acompanhar --task-id …` | **autor** |
| 9 | Baixar o `trainer_state.json` do checkpoint **final** (nunca o `-best.json`, errado) e gerar curvas | `aws sso login --profile dharma-nonprod-datascientist`; `05 exportar-run` | autor baixa; Claude roda o local |
| 10 | Inferência na **validação** | `05 predizer --adaptador pxp --variante lora --ablacao sem_tail --conjunto validacao --enviar`; baixar `…/saida/data.parquet` do S3 | **autor** |
| 11 | Importar e **congelar o limiar** (só validação) | `05 importar …`, `05 congelar-limiar …` | Claude (local) |
| 12 | Inferência no **teste** | `05 predizer … --conjunto teste --enviar`; baixar | **autor** |
| 13 | Importar o teste (o código recusa sem o registro do passo 11) | `05 importar … --conjunto teste` | Claude (local) |
| 14 | Opcional (D8): inferência TAIL | `--conjunto tail_benchmark` | autor; exige código novo no 06 |
| 15 | Script 06: incluir `sem_tail` em `ablacao.variantes` de `configs/exportacao_resultados.yaml` (o 06 aceita nomes `[a-z0-9_]+`, *verificado*), regerar `configs/congelamento_exportacao.json`, rodar e gerar `tab_ablacao_pxp.tex` e `avaliacao_pxp_ablacao.csv` | `scripts/06_avaliacao_exportacao.py` | Claude (com aval) |
| 16 | Texto: tabela de ablação e leitura conforme a seção 3. **Nunca editar tabela gerada à mão** | `latex/tcc_artigo/main.tex` | Claude (com aval) |

*A confirmar:* o comportamento do 06 quando uma variante de ablação existe e a outra (`sem_sintetico`) não foi rodada.

## 5. Obstáculos de congelamento e engenharia (verificados)

- O 05 **não tem como excluir a TAIL hoje**: o overlay de variante é restrito de propósito a três campos (`carregar_config_da_variante`, comentário "o 05 recusa qualquer outro"). Estendê-lo é mudança de projeto, com emenda à spec 003/004 (RF3).
- Editar o 05 muda o sha256 dele, que consta nos registros de congelamento do `pxp` (`configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`, campo `script_05`). Pelas regras do projeto (`docs/pendencias_autor.md` D11), isso exige **descongelamento registrado**. *A confirmar:* se o 06 reverifica esse sha (não achei verificação fora da gravação).
- Editar o 06 ou `configs/exportacao_resultados.yaml` invalida `configs/congelamento_exportacao.json` (já regerado duas vezes em 2026-12-03); é esperado.

## 6. Tempo, custo e calendário (todas as durações são suposição)

- **Treino:** o `pxp` levou ~20 min do envio ao fim, incluindo fila (T5, *verificado*). Com ~42% das linhas, o treino em si deve levar bem menos (*suposição:* ~8 a 10 min de GPU), mais fila. O contato da Dharma-AI notou baixa utilização da GPU.
- **Inferências:** validação (1.129 pares × 64 amostras) e teste (290 × 64). A duração de cada task não foi lida em arquivo; o webapp mostra o tempo de GPU na aba "resources" (rota com o task id na URL). TAIL (1.200 × 64) é opcional.
- **Dólar:** não há dólar por task. Custo em **tempo de GPU** (tier `h100-x1`, prioridade LOW), a menos que o contato da Dharma-AI informe o preço da hora.
- **Tempo do autor** (o gargalo): upload no webapp, registro, 3 envios (treino, validação, teste), 3 downloads do S3 (renovar o SSO a cada sessão), e a leitura dos resultados. *Suposição:* meio dia de atenção distribuída, dominado por fila e espera.
- **Tempo do Claude:** estender o 05 com testes, regerar registros, rodar o 06, escrever o texto. *Suposição:* uma a duas sessões.
- **Calendário (proposta):** **não** cabe com folga antes de **07/12** (exige editar o 05 e o 06, descongelar e regerar registros, mais o T19 ainda por fazer). Sugestão: T19 primeiro; código e upload em 08-09/12; GPU em 10-11/12; 06 e texto em 12-14/12; folga até a defesa de **18/12**. Se o autor quiser antes de 07/12, só se o T19 estiver pronto até 05/12.

## 7. O que acontece com a TAIL no texto

- A TAIL **continua como teste externo exploratório, só da fatia produto × produto** (ADR-0013 item 6): reportada em tabela separada, com PR-AUC e IC, McNemar contra as predições salvas dos LLMs, limiar vindo da validação da ALTA, nunca do benchmark. Esse resultado independe do `sem_tail`.
- Se o modelo `sem_tail` for usado, a ablação mede o efeito da TAIL **como fonte de treino** na ALTA. Declarar que o `pxp` principal treinou com 57,8% de linhas `tail_*` (variantes sintéticas, negativos de tamanho diferente com ~65% de títulos de slugs do octaprice, origem não verificada), mas **sem** nenhum título do benchmark (grupos excluídos: 0, quase-duplicata a cosseno ≥ 0,9) e sem predições nem rótulos dele.
- Com D8 (opcional): o `sem_tail` no benchmark da TAIL tornaria a leitura "fora do domínio" mais limpa (o `pxp` viu dados em estilo TAIL). Entraria na mesma tabela exploratória como linha rotulada "sem TAIL no treino". Exige código novo no 06 (a maquinaria de ablação só compara no teste da ALTA, *a confirmar* lendo `calcular_ablacao`).
- Declarar também: rótulos TAIL por construção (não humanos), a marca pode ter sido trocada pelo LLM da TAIL nas variantes sem verificação (`configs/pares_tail_pxp.yaml`, D6), e o uso e a publicação autorizados verbalmente pelo dono do projeto (ADR-0013, emenda de 2026-11-16).

## 8. Conflitos com ADRs e CLAUDE.md (apontados, não decididos)

1. **Congelamento × extensão do 05:** o 05 está congelado para o `pxp` (ponto sem volta nº 1). Estendê-lo exige descongelamento registrado e aval.
2. **ADR-0013 item 5 e ADR-0015 item 2 × `sem_tail` como principal:** só por ADR novo (D1). Como ablação, não há conflito.
3. **Pedido do autor (B2 restante) × ADR-0022 (desfecho de 2026-12-02):** a premissa "2.401 aguardando aval" está desatualizada; a B2 está encerrada (D5).
4. **`CLAUDE.md` ("Split por produto canônico antes de qualquer geração"):** respeitado; nada muda nas partições.

## 9. O que NÃO fazer

- Não escolher o principal pelo teste; não promover o `sem_tail` sem regra pré-registrada e ADR.
- Não mudar hiperparâmetros, template, seed, modelo ou partições para "compensar" menos dados.
- Não ajustar pesos ou reamostrar classes para corrigir desbalanço.
- Não usar o teste nem a TAIL para escolher limiar.
- Não reabrir a B2 nem rodar o Dataset Generator.
- Não editar o 05, o 06 nem registros de congelamento sem aval e sem descongelamento registrado.
- Não submeter job nem ler credenciais da Samsara.
