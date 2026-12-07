# Prompt para a nova sessão: artefato "Plano de treino e tasks" (2026-12-02)

> Cole o bloco abaixo como primeira mensagem de uma sessão nova, aberta em `~/TCC`.
> O resultado esperado é um **artefato** (página privada) que descreve o plano completo e serve de fundamento para o plano de implementação dos treinos.

```
Você está em ~/TCC. Responda em português do Brasil. Esta sessão NÃO vê a conversa anterior: tudo de que precisa está nos arquivos e neste texto.

## OBJETIVO
Criar um ARTEFATO (página HTML publicada com a ferramenta Artifact, privada por padrão) com o PLANO COMPLETO DE TREINAMENTO E DE TASKS do meu TCC, em ordem cronológica, com diagramas. Ele descreve, antes de eu enviar qualquer coisa à plataforma: cada task, o que cada passo faz, como os dados estão estruturados, onde cada dado entra, onde a GPU é usada e onde não. Ele também será o FUNDAMENTO para, numa etapa seguinte, gerar o plano de implementação dos treinos. Esta sessão NÃO implementa nada: só lê, verifica e documenta.

## REGRAS (não negociáveis)
- NÃO envie nada à plataforma, NÃO chame a API da Samsara, NÃO leia nem imprima a chave (~/.dharma/samsara-proxy/broker.key), NÃO leia o .env, NÃO faça upload, NÃO submeta job, NÃO faça commit nem push, NÃO use rede, exceto o necessário para publicar o artefato. Pode ler arquivos do repositório e os payloads censurados em resultados/treino/.
- NÃO edite arquivos do repositório (se achar erro em documento, liste no artefato como "divergência encontrada"). Não rode `03` nem `04` com --teste, --tail ou --congelar.
- O artefato NÃO pode conter chave, URL ou host de recurso, nome de bucket, nome de deployment, nem credencial. Pode citar ids de dataset (tcc-em-pxp-…), nomes de campo e comandos do 05.
- Cross-Encoder é a única arquitetura (ADR-0001). Validação, teste, amostra cega e TAIL nunca são gerados nem rotulados por gerador ou LLM (ADR-0004, ADR-0013). Não use o Dataset Generator.
- Seja fiel: confira TODO número contra os arquivos (não confie neste prompt). Marque como "estimado" o que não foi medido e como "não verificado" o que ninguém confirmou. Não invente tempos, nomes de campo nem comportamentos da plataforma.

## LEIA, NESTA ORDEM
1. docs/estado_consolidado_para_subir_treinos_2026-12-02.md (porta de entrada) e CLAUDE.md, AGENTS.md.
2. docs/retomada_sessao_2026-12-01_noite.md (§1–§16, histórico), docs/migracao_samsara_proxy_2026-12-01.md, docs/formulario_upload_datasets_2026-12-02.md, docs/plano_treino_vpn_2026-12-01.md (gates G0/G1/G2/Gate A, cortes, riscos; é anterior à troca para o Qwen, use só a estrutura).
3. ADRs: docs/adr/0019, 0021 (com a emenda), 0022 (com emendas e desfecho), 0024, 0025, 0015, 0004, 0013; docs/rascunho_adr_0023_corte_adaptador_pxd.md.
4. specs/003-finetuning-cross-encoder/requirements.md e specs/004-avaliacao-e-ablacao/ (requirements.md e plano-harness.md); docs/propostas_aval_2026-12-01.md (P1–P8 ainda sem aval).
5. configs/finetuning_pxp.yaml, configs/finetuning_pxp_ablacao_sem_sintetico.yaml, configs/template_prompt_pxp.yaml, configs/congelamento_avaliacao.json.
6. scripts/05_finetuning.py (docstring do módulo, SUBCOMANDOS, montar_payload_treino, montar_payload_inferencia, importar, congelar_limiar, preparar_upload, registrar_datasets, baixar, exportar_run), scripts/06_avaliacao_exportacao.py (docstring e contrato de entradas) e scripts/harness_avaliacao.py (docstring).
7. resultados/treino/manifesto_exportacao_pxp.json e resultados/treino/payload_pxp_treino-smoke.json, payload_pxp_validacao-lora-smoke-r1.json (versões censuradas), dados/processados/treino_b2_triagem_manifesto.json.
8. Para exemplos reais de dados: dados/processados/plataforma_upload/*/metadata.json e uma amostra de 3 linhas de cada splits/*.parquet (via `uv run python`), sem imprimir rótulos de teste/validação/TAIL (eles só existem nos arquivos locais de validacao_pxp/teste_pxp; NÃO os abra).

## ESTADO (resumo; verifique tudo)
Acesso funcionando; 4 datasets registrados; dry runs de treino e inferência válidos em 2026-12-02; nada enviado ainda; make check verde (2.206 testes, 1 pulado). Modelo-base Qwen/Qwen3.5-2B (ADR-0025); treino principal COM os 1.139 sintéticos; B2 encerrada; 1 H100 (h100-x1), uma task por vez, priority LOW; ~9 tasks (2 de smoke, 1 treino, 6 inferências), 13 com ablação. Prazos: versão ao orientador 07/12, retorno 09/12, defesa até 18/12; SFT planejado ~04/12.

## CONTEÚDO OBRIGATÓRIO DO ARTEFATO
Título de 2–4 palavras (ex.: "Plano de Treino"). Seções, nesta ordem:
1. **Resumo executivo**: onde estamos, decisões vigentes (tabela decisão → ADR), números-chave, o que falta para enviar o primeiro job.
2. **Linha do tempo das tasks** (cronológica, T0…Tn, de "avisar o contato da Dharma-AI" até "exportar para o LaTeX"): para CADA task um cartão com: id, nome, o que faz, comando exato do 05, ONDE roda (máquina local / API / webapp / plataforma), USA GPU? (sim/não, tier), entradas (datasets e arquivos), saídas (artefatos, ids, arquivos em resultados/), duração (marcar estimada), critério de sucesso (gate), e o que fazer se falhar. Cartões expansíveis; filtro "só GPU" / "só local".
3. **Diagrama de fluxo de dados de ponta a ponta**: partições locais (script 03: treino_pxp, validacao_pxp, teste_pxp, TAIL) → 05 exportar → preparar-upload → upload no webapp → registrar (API) → catálogo/armazenamento da plataforma → submeter (treino LoRA) → adaptador → predizer → dataset de saída → baixar/download → importar → predições parquet → limiar → 06 → tabelas e figuras do LaTeX. Marque o que é local, o que é plataforma, e o que usa GPU.
4. **Estrutura dos dados**: tabela dos 4 datasets (id, splits, linhas, colunas, rótulo sim/não, onde entra no pipeline); composição do treino por origem (gráfico de barras com os números reais do manifesto/treino) e a razão positivo/negativo na região difícil; exemplo de uma linha `user` (template) e `assistant` (A/B) com a explicação de A=mesmo SKU; o que NÃO sobe à plataforma (rótulos de validação, teste e TAIL).
5. **Anatomia de uma task**: diagrama de sequência (05 → dry run → POST → status PENDING/QUEUED/RUNNING/DONE/FAILED → registro de execução) e diagrama de estados.
6. **Treino**: hiperparâmetros (tabela), cálculo dos passos (linhas de treino / batch, épocas), checkpoints e seleção por eval_loss, LoRA (alvos da arquitetura híbrida: 18 camadas Gated DeltaNet + 6 de atenção completa), perda só na resposta, o que o smoke de 20 passos valida.
7. **Inferência e score**: como P(A) sai de K=64 amostras de 1 token com allowed_token_ids, número de requisições por conjunto (validação, teste, TAIL), a regra de amostras válidas, a discretização do score (1/K) como ameaça à validade.
8. **Avaliação**: validação → escolha do limiar (regra P2) → congelamento (insumos com hash, inclusive script_05 e YAML: por isso nada no 05/YAML muda depois do primeiro congelar-limiar) → teste e TAIL → importar → 06 (métricas, McNemar, ablação, tabelas). Mostre a ordem obrigatória como diagrama.
9. **Mapa de GPU**: linha do tempo (Gantt) das tasks com tempo estimado e total de horas de h100-x1; destaque o que roda em paralelo no seu computador sem GPU. Deixe explícito que os tempos são estimativas e o smoke os mede.
10. **Cronograma e gates**: calendário de 02/12 a 18/12 (02–07/12 detalhado, 09/12 retorno, 18/12 defesa); gates G0/G1/G2/Gate A; ordem dos cortes (1º ablação, 2º pxd) e o plano de contingência se o treino não terminar até ~05/12.
11. **Riscos e lacunas**: tabela (risco, sinal, mitigação, dono) incluindo: carregar o Qwen3.5 multimodal como texto puro; PEFT e a atenção linear; kernel rápido; A/B como 1º token; chave que expira (30–60 min); como BAIXAR as saídas da inferência (lacuna aberta: a API não tem download; `05 baixar` exige credencial AWS); P1/P2 antes de congelar o 06; zero-shot com nome interno `llama_zero_shot` (harness congelado); B2 sem viés perdido; razão 2,48 com sintético; ausência de comparação publicada Qwen × Llama.
12. **Decisões abertas e ablações**: ADR-0023 (pxd), ablação sem_sintetico ou sem_triagem, auditoria cega de ~50 dos 670 match da triagem, mais sintéticos (não gerar).
13. **Checklist de execução**: comandos exatos, em ordem, com botão de copiar, SEM credenciais (use `source ~/.dharma/tcc-env.sh` como está).
14. **Lacunas para o plano de implementação**: lista curta e priorizada do que ainda falta decidir ou implementar antes de enviar os treinos (esta seção é a ponte para a próxima etapa).
15. **Apêndice**: glossário (SFT, LoRA, K, limiar, congelamento, A/B…), mapa de arquivos e a proveniência de cada número (arquivo ou comando que o produz).

## QUALIDADE E FORMATO
- Antes de escrever o arquivo, chame a ferramenta Artifact com action "quickstart" (intent "other") e carregue as skills `artifact-design` e `artifact-diagramming`; siga-as (diagramas em SVG inline legíveis em claro e escuro; tema claro/escuro; layout responsivo; gutters; sem barra de rolagem horizontal na página). Não precisa de capacidades de runtime.
- Escreva o HTML em arquivo no scratchpad da sessão e publique com Artifact. Português do Brasil, acentuação correta. Contraste e acessibilidade (texto alternativo nos diagramas, foco visível, navegação por teclado). Sumário lateral ou fixo, impressão amigável.
- Cada diagrama deve mostrar o mecanismo real (não decoração); rotule setas com o que trafega (dataset, id, arquivo).
- Valide: abra o HTML, confira que não há segredo/host/bucket, que os números batem com os arquivos e que cada afirmação "verificada" tem fonte; liste em "Não verificado" o que depende de execução na plataforma.

## ENTREGA
Ao terminar, comece a mensagem com uma linha "Written for: <público>" (o autor do TCC, com possível compartilhamento com o operador da plataforma e o orientador; pergunte-me se quiser restringir), depois dê o link do artefato, 5 linhas de resumo, a lista de divergências encontradas nos documentos (se houver) e o que ficou "não verificado". Não crie outros arquivos no repositório.
```
