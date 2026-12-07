# Plano condicional: hiperparâmetros e réplica por seed (pxp)

> **DESCARTADO em 2026-12-06 (decisão do autor).** Não haverá busca de hiperparâmetros nem réplica por seed (seeds 43 e 44). Vale só a decisão da seção 1: configuração única, seed 42, declarada como limitação no texto. O resto deste documento (seções 2 a 5) fica como registro histórico e **não deve ser executado**. Estado do projeto: `docs/registro_sessoes_luna_semtail_2026-12-06.md`.

> Escrito em 2026-12-04 para uma sessão do Claude sem memória da conversa. **Só plano:** nada foi treinado, inferido, chamado em API paga nem commitado.
> **Marcação:** *verificado* = li no arquivo citado; *suposição* = estimativa ou inferência minha, a confirmar.

## 0. O que este documento substitui

Substitui a **seção 3 (Ponto 1: hiperparâmetros)** de `docs/plano_hp_tail_gpt_2026-12-04.md`, que foi escrita antes das decisões da sessão. O arquivo antigo **não foi apagado**. No antigo, ficou **obsoleto**:

- A proposta de lançar S1 + H1 (e H2) como caminho padrão. Agora o padrão é **não buscar**; a busca é condicional (seção 1).
- A frase "o `eval_loss` ... **[?]** não confirmei qual conjunto o `Loss/val` usa". *Verificado agora:* o conjunto `validation` do SFT tem 5.906 linhas = 1.129 pares dentro da blocagem + 4.777 fora (`resultados/treino/manifesto_exportacao_pxp_4dcbc8f0.json`, campos `validacao_dentro_da_blocagem`, `validacao_fora_da_blocagem`; `validacao_por_rotulo`: 25 `match`). É o **pool da ALTA**, e a loss quase zero reflete sobretudo negativos fáceis (suposição sobre a causa).
- A ordem "3 → 1 → 2" e o resto do arquivo (GPT, TAIL): ver `docs/plano_benchmark_gpt6_luna_2026-12-04.md` e `docs/indice_planos_2026-12-04.md`.

## 1. Decisão atual e condições para mudá-la

**Decisão (sessão de 2026-12-04, aceita pelo autor):** **não** buscar a "melhor configuração". O modelo principal é **configuração única, seed 42**: `configs/finetuning_pxp.yaml` (lr 2e-4, 2 épocas, batch 32, LoRA r=16, alpha=32, dropout 0,05, warmup 50, `eval_steps` 200; *verificado* no arquivo).

**Por quê (verificado, `resultados/treino/limiar_pxp_cross_encoder_lora.csv` e `resultados/metricas/validacao_pxp_por_estrato.csv`):**

- A validação de inferência tem **1.129 pares dentro da blocagem e só 24 `match`** (mais 1 `match` fora da blocagem).
- Nos estratos de similaridade ≥ 0,70, onde o teste concentra 191 de 290 pares, a validação tem **13 pares** (10 em [0,70; 0,90) e 3 em [0,90; 1,0]).
- IC da PR-AUC na validação: [0,486; 0,909]. IC do limiar: [0,531; 1,0]. Só 31 scores distintos e um empate de 1.025 pares (a leitura por amostragem, K=64, satura).
- O teste (290 pares, 142 `match`) **não pode** servir de critério de seleção: escolher o máximo de N estimativas ruidosas infla o número reportado (maldição do vencedor). Com 18 erros brutos no teste do LoRA (9 FP, 9 FN), configurações parecidas diferem por poucos pares.
- A validação já foi usada duas vezes: escolha do checkpoint por `eval_loss` (passo **1.400** de 2.568; `eval_loss` 0,00369; pico de ~6× o mínimo no passo 1.600, *verificado* em `docs/retomada_sessao_2026-12-03_treino-completo.md` §2.2) e congelamento do limiar (0,890625). Uma terceira seleção sobre 24 positivos é ruído.
- Cada treino parte do zero e não vê o teste, então **não há vazamento pelos pesos**. O risco é só de **seleção** (qual número vai para o texto).

**Quando a decisão deveria mudar (qualquer uma):**

1. Surgir uma régua de seleção independente do teste e com poder (por exemplo, mais positivos anotados em validação nova, ou um conjunto de desenvolvimento separado, ainda inexistente).
2. O orientador ou a banca exigirem análise de sensibilidade antes da defesa.
3. A réplica por seed (seção 5) mostrar variação grande entre seeds. Aí a configuração única não sustenta o resultado e a sensibilidade passa a valer o custo.

**O que isso implica para o texto do TCC (declarar como limitações):**

- Configuração única, seed 42, sem busca de hiperparâmetros; valores de partida de `apoio-dharma/referencia/03_treino.md` §7 (citado no cabeçalho do YAML).
- Número de épocas ajustado só por early stopping sobre o `eval_loss` do pool de validação (5.906 linhas, 25 `match`), que satura.
- Validação com 24 positivos dentro da blocagem: não distingue configurações e dá limiar de IC largo.
- O teste foi usado uma vez, depois do congelamento do limiar, e nenhuma escolha dependeu dele.

## 2. Protocolo mínimo, caso o autor decida buscar mesmo assim

Condições obrigatórias (nenhuma é opcional):

1. **Lista fechada antes de rodar**, em um YAML novo com sha256 registrado (sugestão de caminho: `configs/hp/hp_pxp.yaml`, *proposta*). Candidatas em ordem de prioridade (*suposição* de que sejam as mais informativas):
   - **H1:** 1 época (o melhor checkpoint já foi o 1.400, ~1,1 época; esta configuração tenderia a reproduzir quase o mesmo adaptador).
   - **H2:** lr = 1e-4.
   - Rank do LoRA fica de fora (retorno baixo com ~41 mil linhas; *suposição*).
2. **O `pxp` (seed 42) é e continua sendo o resultado principal, sem exceção.** Nenhuma configuração nova o substitui.
3. **Adaptador, YAML e nome de método próprios** para cada configuração, sem tocar `configs/finetuning_pxp.yaml` nem o registro de congelamento do `pxp`.
4. **Todas reportadas** em tabela de sensibilidade, mesmo que nenhuma supere o `pxp`.
5. **Critério de seleção que não use o teste.** Como a validação não separa configurações, a única regra honesta é **não selecionar**: a conclusão é "estável" se recall, precisão e F1 do teste de cada configuração ficarem dentro do IC do `pxp`. Nenhuma configuração é promovida.
6. Cada configuração precisa do próprio limiar congelado na validação e de uma passada do script 06.

**Obstáculo de engenharia (verificado):** o 05 **não tem `--config`**. A config vem de `configs/finetuning_<adaptador>.yaml` com `adaptador ∈ {pxp, pxd}` (`carregar_config_do_adaptador`, `scripts/05_finetuning.py` ~linha 650), e o overlay de variante só pode mudar `saida.model_id_sufixo`, `saida.run_name` e `fonte_sintetica.incluir` (`carregar_config_da_variante`). Variar hiperparâmetros ou seed exige **editar o 05** (e seus testes). O registro de congelamento do `pxp` guarda o sha256 do `scripts/05_finetuning.py` entre os insumos (`configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`, campo `script_05`), e as regras do projeto dizem que editar o 05 depois do congelamento exige descongelamento registrado (`docs/pendencias_autor.md`, D11). **Não editar o 05 sem aval do autor**, e antes disso confirmar se o 06 reverifica o sha do 05 (não encontrei verificação do `script_05` fora da gravação; *a confirmar*).

## 3. Alternativa mais barata: réplica por seed

- **O que é:** o mesmo `configs/finetuning_pxp.yaml`, mudando só `treino.seed` e `treino.data_seed` (hoje 42 e 42). A seed de inferência (`inferencia.seed` = 20261125, K=64) é outra fonte de variação, **não** muda por padrão.
- **Quantas seeds:** recomendação (*suposição*) de **2 extras (43 e 44), 3 no total**. Com 1 extra não se estima dispersão; com 3 dá intervalo e tabela de discordância. Se só couber 1, tratar como indício, não como medida.
- **O que mede:** quanto do F1, da PR-AUC e dos erros do teste é ruído de treino (ordem dos dados e inicialização do LoRA). Isso responde "o resultado depende da seed?" e dá o piso para interpretar qualquer diferença entre configurações ou ablações.
- **Precisa de congelamento próprio?** **Sim:** cada seed é um adaptador diferente, com limiar próprio escolhido na validação (ato único, como o do `pxp`), e uma passada do 06. O TAIL pode ser pulado nas réplicas (economiza 1 inferência de 1.200 pares).
- **Mesmo obstáculo de código:** a seed não está entre os campos que o overlay aceita; exige editar o 05 (seção 2) e provavelmente o 06 (tabela de variância). Os dois entram no registro de congelamento da exportação (`configs/congelamento_exportacao.json`: `script_06`, `config_exportacao`), que já foi apagado e regerado duas vezes em 2026-12-03 por causa de correções do 06. Isso é o comportamento esperado do mecanismo.

## 4. Custo e prazo

- **Treino:** ~20 min do envio ao fim, incluindo fila (T5: enviado 04:35:43Z, `DONE` 04:56:11Z; *verificado*, retomada de 03/12 §2). O contato da Dharma-AI notou que o treino usou pouco da GPU, então o tempo de GPU medido superestima o mínimo necessário (informado em 2026-12-04, conversa, não verificado nos logs).
- **Por réplica:** 1 treino + 2 inferências (validação 1.129 pares × 64; teste 290 × 64) + importar + `congelar-limiar` + 06. A duração das inferências não foi lida em nenhum arquivo (*suposição:* da ordem de minutos cada; o webapp mostra o tempo de GPU por task, aba "resources"). Quem executa treino e inferência é **o autor** (o Claude nunca lê a chave da Samsara nem submete job).
- **Cabe antes de 07/12?** *Recomendação:* **não**. O gargalo é a atenção do autor, e o T19 (texto de resultados) é o que o orientador lê. Além disso, qualquer réplica exige editar o 05 e o 06 e regerar registros. A réplica por seed entra **depois do esqueleto do T19**, com alvo na versão de **18/12**; sem tempo, vira trabalho futuro declarado.
- **Aprovação do autor** é necessária para qualquer envio e para qualquer edição no 05, no 06 e nos YAMLs congelados.

## 5. O que uma banca perguntaria (e a resposta honesta)

- **"Por que não otimizou hiperparâmetros?"** Porque a validação tem 24 positivos (13 pares na região do teste), o IC da PR-AUC é [0,49; 0,91] e o teste não pode ser critério. Qualquer escolha seria ruído ou viés. Usamos valores de referência da plataforma com early stopping por `eval_loss`, e declaramos isso.
- **"O resultado depende da seed?"** Só temos a seed 42. Se a réplica for feita, reportamos as 3 seeds; senão, declaramos como limitação.
- **"Por que 2 épocas?"** Foi o ponto de partida; o checkpoint usado é o do passo 1.400, escolhido pelo `eval_loss`, que satura. O pico de `eval_loss` no passo 1.600 não foi investigado (*suposição:* efeito do início da 2ª época).
- **"O teste foi usado para escolher algo?"** Não. O limiar foi congelado na validação antes do teste, e os registros de congelamento têm os hashes (`configs/congelamento_avaliacao_pxp_cross_encoder_lora.json`).

## 6. O que NÃO fazer

- Não escolher configuração, checkpoint ou limiar olhando o teste (nem a TAIL).
- Não editar `configs/finetuning_pxp.yaml`, `scripts/05_finetuning.py`, `scripts/06_avaliacao_exportacao.py` nem os registros de congelamento sem aval do autor e sem descongelamento registrado.
- Não promover nenhuma configuração a "principal" depois de ver o teste.
- Não submeter job nem ler credenciais.

## 7. Conflitos e pendências a levar ao autor

- **Regra do projeto × plano:** `CLAUDE.md` pede seeds fixas e configs versionadas; réplica por seed e hiperparâmetros novos exigem YAML novo versionado e sha registrado. Não é conflito, mas é condição.
- **Congelamento:** editar o 05 contradiz o "ponto sem volta nº 1" (retomada de 03/12 §3); precisa de descongelamento registrado e aval.
- **Autorização da GPU "rápida e barata"** do contato da Dharma-AI (retomada de 03/12 §3.1): continua sem registro em ADR ou nota. Pendência de documentação, não bloqueia este plano.
