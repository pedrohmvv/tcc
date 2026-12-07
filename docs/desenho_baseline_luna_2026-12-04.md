# Desenho executável: baseline `gpt-6-luna` (zero-shot, só inferência)

> Escrito em 2026-12-04, sessão de planejamento, para uma sessão do Claude sem memória da conversa. **Só documentação:** nenhuma chamada à API, nenhum script, config ou emenda foi criado ou aplicado, nenhum arquivo congelado foi tocado, nada foi commitado. Complementa e **supera em parte** `docs/plano_benchmark_gpt6_luna_2026-12-04.md` (ver "O que ficou obsoleto" ao final).
> **Marcação:** *verificado* = li no arquivo (arquivo:linha); *suposição* = estimativa; *a confirmar* = depende do contato da Dharma-AI ou da chamada mínima.

## Contexto
Baseline de LLM comercial barato, zero-shot, nos 290 pares do teste da ALTA, com o mesmo prompt do Qwen
(`configs/template_prompt_pxp.yaml`, sha `0c242385…`), resposta só A/B, sem rótulo enviado. Base:
`docs/plano_benchmark_gpt6_luna_2026-12-04.md`. Objetivo da sessão: fechar o desenho executável
(integração, script auxiliar, pré-registro, emendas, pendências). Nada é executado nesta sessão.
T19 tem prioridade; versão final 07/12, defesa 18/12.

## Registro de decisões (atualizado por rodada)
| # | Ponto | Estado |
|---|---|---|
| R1 | Integração: (A) harness ou (B) externo só no 06 | **Decidido: (B)** (autor, 2026-12-04) |
| R1b | Comparações pareadas no teste | **Decidido: LoRA × Luna e também Luna × Qwen zero-shot** (exige 2ª referência no 06) |
| R2 | Script auxiliar: contrato, caminhos, reuso | **Decidido:** rascunho abaixo; validador no auxiliar, importado pelo 06 |
| R2b | Quem executa as chamadas pagas | **Decidido: o autor roda**; Claude escreve e testa com cliente falso |
| R3 | Pré-registro | **Decidido:** tabela abaixo |
| R3a | Contingência sem orçamento para a validação | **Decidido: (c) só no teste, limiar 0,5 a priori** (P(A) ≥ 0,5), declarado como regra diferente da P2 |
| R3b | PR-AUC | **Decidido: só na validação** (tab de limiares); nenhuma métrica nova no teste |
| R4 | Emendas (spec 002, ADR-0013, CLAUDE.md) e edições do 06 | **Decidido:** textos abaixo; nota no ADR-0013 **+ uma linha no CLAUDE.md**; spec 002 RF6 novo **+ corrigir RF2 (LLaMA → Qwen3.5-2B, ADR-0025)** na mesma emenda. Aplicação dos textos: ainda depende de ok |
| R5 | Pendências contato da Dharma-AI × autor | lista abaixo |

## Rodada 1: o que o código mostra (verificado)
1. `harness_avaliacao.py:380` `METODOS_VALIDOS` e `validar_predicoes`/`caminho_predicoes` recusam
   qualquer `metodo` fora do vocabulário. Um parquet do Luna não passa pelo contrato sem (A).
2. Os "externos da TAIL" no 06 **não** são um caminho genérico: são colunas dos CSVs da TAIL
   (`04_baselines.py:686` `PREDICOES_TAIL`), lidas por `baselines.ler_predicoes_tail`. Logo (B) não é
   "sem código": exige um caminho novo no 06.
3. `calcular_teste` e `calcular_comparacoes` (06, ~673 e ~765) são genéricos sobre as chaves do dict
   de predições; `ordenar_metodos` põe desconhecidos no fim. Um `gpt_6_luna` injetado no dict entra
   nas tabelas de resultado, por estrato, sensibilidade e McNemar sem mudar o cálculo.
4. **Armadilha:** `descobrir_metodos` (06, ~498) levanta erro para `configs/congelamento_avaliacao_pxp_<x>.json`
   com sufixo fora de `METODOS_VALIDOS`. Em (B) o registro do Luna não pode usar esse padrão de nome.
5. **(A) em cascata:** mudar o harness muda o sha em `congelamento_avaliacao.json`, que está encadeado
   em `congelamento_avaliacao_pxp_cross_encoder_lora.json`, `..._llama_zero_shot.json` e
   `congelamento_exportacao.json`. E `congelar_limiar` do 05 (~2802) **recusa** registrar de novo
   quando já há predição do teste: os registros do LoRA e do zero-shot não podem ser refeitos pelo
   caminho normal. Isso também atinge o plano "sem TAIL" (guardas do 05 no `importar`).
6. **(B) custo:** editar o 06 muda o sha em `congelamento_exportacao.json` (obrigatório, pois já há
   predição de modelo). É o mesmo descongelamento que o plano "sem TAIL" e a réplica por seed vão
   pedir: dá para consolidar num só.
7. O 06 **não** calcula PR-AUC no teste para nenhum método (só na validação, via tabela de limiares, e
   na TAIL). PR-AUC do Luna no teste seria novidade nas duas opções.
8. O 06 **não** aplica correção de múltiplas comparações (sem Holm; grep). O McNemar é sempre
   "referência (LoRA) × cada método": Luna × LoRA sai de graça; **Luna × Qwen zero-shot não sai**.
9. Reuso sem editar: o script auxiliar pode importar do 05 (por `importlib`, como 04/06 fazem)
   `carregar_template`, `formatar_par`, `validacao_na_blocagem`, `escolher_limiar_do_modelo`,
   `ler_teste_sem_rotulo` e o tipo `Transporte`/`transporte_urllib` (urllib, sem dependência nova).
   Mesma regra P2 de limiar, mesmos 1.129 pares da validação.

## Rodada 2: especificação do `scripts/baseline_llm_luna.py` (rascunho)
Script auxiliar fora da numeração (precedente: `scripts/lote_sintetico_pxp.py`). Não edita 04/05/06/harness.

**Nome do método:** `gpt_6_luna`; exibição "GPT-6 Luna (zero-shot)".

**Reuso por import (`importlib`, sem editar), verificado:**
- 05: `carregar_template`, `formatar_par` (prompt idêntico ao do Qwen), `ler_teste_sem_rotulo`
  (só `id_par, id_a, id_b, descricao_a, descricao_b`), `validacao_na_blocagem` (1.129 pares, P2),
  `escolher_limiar_do_modelo` (regra P2 do harness), `pontuar_amostragem` (modo (a), k=3), tipo `Transporte`.
- harness: `registrar_congelamento`, `verificar_congelamento`, `hash_insumo`, `validar_predicoes`.
- Transporte próprio (~15 linhas, urllib, cópia do padrão de `transporte_urllib` do 05:1196) porque a
  mensagem de erro de lá fala de Samsara/VPN; mesmo cuidado de não propagar a URL em exceção.

**Subcomandos:** `piloto` (30 da validação, seed fixa), `validacao` (só em (c)), `congelar-limiar`,
`teste`, `resumo`. Todos recusam rodar sem `--confirmo-gasto` e sem as 3 variáveis de ambiente.

**Barreira de rótulo:** o montador do pedido recebe um DataFrame e faz assert de que as colunas são
exatamente `{id_par, descricao_a, descricao_b}`; o corpo enviado é só `messages=[{role:user, content:formatar_par(...)}]`
mais parâmetros do YAML. Teste com cliente falso que inspeciona o corpo de toda chamada.

**Saídas (caminhos):**
| Arquivo | Git? | Nota |
|---|---|---|
| `resultados/baseline_llm/chamadas_<conjunto>.jsonl` | não (`resultados/*` ignorado) | uma linha por chamada (campos do plano §10); sem chave, URL, cabeçalhos |
| `resultados/predicoes/externos/produto_produto_<conjunto>_gpt_6_luna.parquet` | não | colunas do contrato do harness; subpasta para nenhum glob do 06/05 pegar |
| `resultados/treino/limiar_pxp_gpt_6_luna.csv` | sim (`!resultados/treino/*.csv`) | mesmas colunas `COLUNAS_LIMIAR` do 05 |
| `resultados/treino/importacao_pxp_<conjunto>_gpt_6_luna.json` | sim | tokens, custo inferido, inválidas, finish reasons, sha do JSONL |
| `configs/baseline_llm_luna.yaml` | sim | pré-registro (R3) |
| `configs/congelamento_baseline_externo_pxp_gpt_6_luna.json` | sim | **fora** do padrão `congelamento_avaliacao_pxp_*` (armadilha do item 4) |

**Validação do parquet:** `harness.validar_predicoes` recusa `metodo` fora do vocabulário. Proposta:
`validar_predicoes_externas(df, ids)` no script auxiliar = checa `metodo == "gpt_6_luna"` e chama
`harness.validar_predicoes(df.assign(metodo="llama_zero_shot"), ids)` (reusa 100% do contrato exceto
o vocabulário; comentário explícito). O 06 importa essa função do auxiliar (como já importa o 04).

**Segurança:** credenciais lidas só no momento da chamada; o JSONL guarda `deployment` do YAML e o
`model` devolvido pela API, nunca a base URL; o script recusa se `TCC_GERADOR_DEPLOYMENT` ≠ deployment do
YAML (evita trocar para o `-BID` sem registro). Teste: valores falsos de chave/URL nunca aparecem no
JSONL, nos JSONs, no log nem em mensagens de exceção.

**Retomada:** JSONL só acrescenta; cada linha leva `hash_config` (sha do YAML + template + script).
Ao retomar, pula `(id_par, execucao)` já respondidos com o mesmo hash; hash diferente → aborta.
Guardas: custo acumulado (tokens × preço inferido) > teto → para; inválidas > 5% → para; 429 com
backoff e no máx. N tentativas (registradas).

**Testes (`tests/test_baseline_llm_luna.py`, CPU, sem rede):** cliente falso; barreira de colunas;
score por logprob (A/B, letra ausente, nenhuma); modo (a) via `pontuar_amostragem`; contrato do
parquet; registro fora do padrão do glob; retomada; paradas; não vazamento de segredo.

## Rodada 3: pré-registro (rascunho de `configs/baseline_llm_luna.yaml` + nota datada)
Fixado **antes** da 1ª chamada paga; o sha do YAML vai para `docs/preregistro_baseline_luna_<data>.md`.
Campos "a confirmar" são preenchidos depois da chamada mínima e do piloto, **antes** de tocar o teste;
cada preenchimento é datado na nota (não reescreve o pré-registro, acrescenta).

| Item | Valor | Estado |
|---|---|---|
| Modelo/deployment | `gpt-6-luna`; critério "menor preço entre luna, sol, terra" (contato da Dharma-AI, 2026-12-04, informal) | `-BID` a confirmar (contato da Dharma-AI) |
| Endpoint/`api-version` | parametrizado no YAML | a confirmar (chamada mínima) |
| Prompt | `formatar_par` + `template_prompt_pxp.yaml`, sha `0c242385…a7a605`; 1 mensagem `user`, sem system, tools, schema, streaming; `n=1` | verificado |
| Entrada enviada | só `descricao_a`, `descricao_b` (assert de colunas) | — |
| `temperature` | não enviada nos dois modos (padrão do deployment; registrar o efetivo) | suposição: modelos de raciocínio costumam recusar |
| `seed` | 42, se aceito; senão omitido e declarado | a confirmar |
| Raciocínio | mínimo/desligado (`reasoning_effort`), se aceito | a confirmar |
| `max_completion_tokens` | menor valor que não esvazia a resposta (medido na chamada mínima) | a confirmar |
| **(c)** logprobs | `logprobs=true`, `top_logprobs=20`; score = e^lA/(e^lA+e^lB) na 1ª posição, tokens exatamente `A`/`B` (sem strip, como o Qwen); letra ausente do top-20 → prob 0; nenhuma → sem predição | a confirmar suporte |
| (c) limiar | regra P2 na validação (1.129 pares, `escolher_limiar_do_modelo`), congelado com registro antes do teste | verificado (função) |
| **(a)** 3 execuções | `pontuar_amostragem` k=3, `fracao_minima_validas 0.9` (as 3 válidas), score = fração de A; limiar **0,5 a priori** (maioria) | decidido aqui |
| Inválidas | para se > 5% (global), como `maximo_invalidas_global` do Qwen | verificado (YAML do Qwen) |
| Piloto | 30 pares da **validação**, seed 20261204, reaproveitados na rodada completa | — |
| Árvore | piloto com ≥95% das chamadas com A/B no top-20 e 1º token A/B → (c); senão, ≥95% respostas A/B → (a); senão parar | — |
| Teto | operacional = teto numérico do contato da Dharma-AI; sem número, **teto = saldo estimado (~US$ 0,7)** | a confirmar |
| Projeção | custo médio/chamada do piloto × chamadas restantes; projeção > teto → regra de contingência (Q abaixo) | — |
| Paradas | plano §12 (inválidas, teto, cota, raciocínio irredutível, 1º token) | — |
| Estatística | McNemar exato + ΔF1 ponderado com IC (n_boot 10.000, seed 42): LoRA × Luna e Luna × Qwen zero-shot; exploratórias, sem Holm (o 06 não aplica a nenhuma comparação; declarar) | verificado (06) |

## Rodada 4: emendas (rascunhos) e edições do 06

### Spec 002: novo RF6 (rascunho)
> **6. Baseline externo de LLM remoto, só inferência (emenda de 2026-12-0X).** Avaliar o `gpt-6-luna`
> (critério pré-registrado: o de menor preço entre os deployments disponíveis), zero-shot, nos 290 pares
> do teste produto × produto, com o **mesmo template** do adaptador (`formatar_par`, sha registrado) e
> resposta só A/B. Entram só `descricao_a` e `descricao_b`; nenhum rótulo é enviado e nenhuma saída vira
> rótulo (ADR-0013 itens 7 e nota). **Não substitui** o zero-shot do Qwen (RF2), que continua isolando o
> efeito da especialização; é um ponto de referência de custo/qualidade. Roda pelo script auxiliar
> `scripts/baseline_llm_luna.py`, com pré-registro (`configs/baseline_llm_luna.yaml`) e registro de
> congelamento próprio; entra no 06 como baseline externo (fora de `METODOS_VALIDOS`). Limiar: regra P2 na
> validação quando houver logprobs; senão, regra a priori pré-registrada. Comparações: McNemar e ΔF1
> ponderado contra o LoRA e contra o Qwen zero-shot, exploratórias.

Critério de aceite novo: "[ ] Linha do `gpt-6-luna` nas tabelas do teste p×p e tabela McNemar Luna × Qwen
zero-shot, com o pré-registro datado antes de qualquer chamada ao teste."
*Conflito menor, só apontado:* o RF2 ainda diz "LLaMA 3.2 3B" (substituído pelo ADR-0025). Corrigir na mesma emenda? (pergunta R4).

### ADR-0013: nota (rascunho, acrescentada ao fim, não muda nenhum item)
> **Nota de 2026-12-0X (interpretação do item 7).** O item 7 proíbe que gerador ou LLM **produza ou
> rotule** pares de teste ou de validação. Um LLM remoto usado como **baseline de inferência** (recebe só
> `descricao_a` e `descricao_b` de pares já rotulados pelo autor e devolve uma predição comparada a esses
> rótulos) não produz nem rotula par: é um método avaliado, como o Gemini, o GPT e o DeepSeek da TAIL. Vale a
> mesma regra deles: a predição nunca vira rótulo de treino, validação ou teste, nem critério de anotação.
> Também não é LLM-as-judge (não julga saídas de outro modelo). Primeiro caso: `gpt-6-luna` na spec 002 RF6.

### CLAUDE.md: interpretação (o arquivo proíbe "LLM-as-judge ... para gerar ou rotular teste ou validação")
Sem conflito de fundo (o Luna não gera nem rotula). Proposta mínima: acrescentar à restrição do Dataset
Generator "(um LLM como baseline de inferência, sem rótulo enviado e sem saída usada como rótulo, é permitido:
nota de 2026-12-0X no ADR-0013)". Editar o CLAUDE.md ou não: pergunta R4.

### `docs/pendencias_autor.md` D8
Acrescentar: uso da chave como baseline liberado verbalmente pelo contato da Dharma-AI em 2026-12-04 (propósito original:
validar o fluxo do Generator); teto numérico pendente.

### Edições que eu precisaria no 06 (para o autor consolidar num único descongelamento)
Verificado no código; nada disso foi editado.
1. **Import** do auxiliar: `luna = _carregar_script("baseline_llm_luna.py")` (o sha dele entra no registro da exportação).
2. **Constantes:** `METODOS_ORDEM` ganha `gpt_6_luna` depois de `llama_zero_shot`; `NOMES_METODOS["gpt_6_luna"] = "GPT-6 Luna (zero-shot)"`;
   `REGISTRO_LUNA = configs/congelamento_baseline_externo_pxp_gpt_6_luna.json`; `PREDICOES_EXTERNAS = resultados/predicoes/externos`.
3. **`carregar_externo_teste(raiz, ids)`** (novo, ~30 linhas): se o registro do Luna não existe → ignorado com aviso
   (como método sem arquivo); se existe → `verificar_congelamento` + exige que ele encadeie `REGISTRO_AVALIACAO` e
   cubra o CSV do limiar (como `verificar_registro_do_metodo`, 06:481); lê o parquet, valida com
   `luna.validar_predicoes_externas` e confere `hash_config` e `limiar` (mesma lógica de `ler_predicoes_conferidas`, 06:519).
4. **`montar_saidas`:** junta o Luna ao dict `predicoes` **só do teste** (nunca da TAIL); `referencias` ganha o
   Luna (proveniência). Assim ele entra, sem cálculo novo, em `tab_resultados`, `tab_por_estrato`,
   `tab_sensibilidade`, `fig_f1_ic`, `tab_mcnemar_pxp`, `tab_mcnemar_por_estrato_pxp` e `fig_delta_f1` (LoRA × Luna).
5. **Luna × Qwen zero-shot:** `calcular_comparacoes(teste, {gpt_6_luna, llama_zero_shot}, "gpt_6_luna", cfg)`
   (reuso; ΔF1 = Luna − Qwen zs). Como `tab_mcnemar` e `figura_delta_f1` supõem uma referência só
   (06:1311, 06:1780, verificado), sai em **CSV e tabela próprios**: `avaliacao_pxp_mcnemar_luna_zero_shot` e
   `tab_mcnemar_luna_zero_shot_pxp` (allowlist `CSVS`/`TABELAS`; sem colisão com `NOMES_PROTEGIDOS`).
6. **`tab_limiares`:** inclui `limiar_pxp_gpt_6_luna.csv` no modo (c) com validação; na contingência (limiar 0,5
   a priori, sem validação) o Luna fica fora dessa tabela e a nota da tabela de resultados diz a regra.
7. **Pipeline progressivo, erros, TAIL, ablação:** inalterados (o SLM do pipeline continua o LoRA; o Luna não entra na TAIL).
8. **Relatório `exportacao_06`:** chave `metodos_externos`.
9. **Testes:** `test_unitario_06_exportacao.py`, `test_integracao_06_exportacao.py` (fixtures com Luna presente e
   ausente; registro fora do padrão do glob não derruba `descobrir_metodos`); `test_golden_06_local.py` muda
   porque as tabelas ganham linhas: regerar **antes** de existir predição do Luna no teste.
10. **Descongelamento:** `congelamento_exportacao.json` ganha `descongelamentos` (precedente: `congelamento_avaliacao.json`,
    2026-11-25; `_ler_registro` tolera a chave extra, verificado), com sha anterior/novo do 06 e os novos insumos
    (auxiliar). **Ordem:** editar e congelar o 06 **antes** de existir `produto_produto_teste_gpt_6_luna.parquet`.
    O plano "sem TAIL" e a réplica por seed devem entrar no **mesmo** descongelamento.

## Rodada 5: o que depende de quem

**Do contato da Dharma-AI (o autor pergunta):**
1. `gpt-6-luna` ou `gpt-6-luna-BID`, e o que é o BID.
2. **Teto numérico** em US$ (proposta: US$ 3; até US$ 6 se o piloto medir mais de ~200 tokens de raciocínio por chamada). Sem número, vale o saldo estimado (~US$ 0,7).
3. Preço de entrada/saída por 1M tokens do Luna (sem ele, o custo é reportado "a preço inferido").
4. Limites de RPM/TPM.
5. Saldo/cota real da chave (portal inacessível ao autor).
6. (Opcional, só para a comparação de custo) preço da hora `h100-x1`.

**Resolvido pela chamada mínima (não pelo contato da Dharma-AI):** suporte a `logprobs`/`top_logprobs`, `reasoning_effort`,
`max_completion_tokens` mínimo, `temperature`, `seed`, 1º token A/B, `api-version`/endpoint.

**Do autor (ok explícito, um por vez):**
1. Ok para eu escrever `scripts/baseline_llm_luna.py` + `tests/test_baseline_llm_luna.py` (não toca arquivo congelado) e `configs/baseline_llm_luna.yaml`.
2. Aplicar as emendas: spec 002 (RF6 + RF2), nota ADR-0013, linha no CLAUDE.md, D8 em `docs/pendencias_autor.md`.
3. Aprovar o pré-registro (sha do YAML na nota datada) **antes** da 1ª chamada paga.
4. **Chamada mínima** (o autor roda). Texto exato proposto: o template com um par **inventado** (nenhum dado do projeto):
   ```
   Produto A: ARROZ BRANCO TIPO 1 PACOTE 5KG
   Produto B: ARROZ BCO T1 PCT 5 KG

   Question: Os produtos A e B são o mesmo SKU (mesma marca, mesma variante e mesmo tamanho)?
   A: Sim, é o mesmo produto.
   B: Não, são produtos diferentes.
   Answer with the letter of one option only.
   ```
   Sequência fixa, no máx. 4 chamadas (< US$ 0,01): (1) `max_completion_tokens=1`, `logprobs`, `top_logprobs=20`,
   `reasoning_effort=minimal`; (2) se (1) recusar o parâmetro de raciocínio, sem ele; (3) se vier vazia com
   `finish_reason=length`, `max_completion_tokens=16`; (4) se (3) também esvaziar, `max_completion_tokens=64` e registrar os tokens de raciocínio.
5. Piloto de 30 pares da validação (o autor roda) e a decisão (c)/(a) pela árvore pré-registrada.
6. Descongelamento **consolidado** do 06 (edições 1 a 10 acima + plano sem TAIL + réplica por seed) e a edição em si.
7. Anotar o tempo de GPU das 7 tasks no webapp (aba "resources").
8. Commit.

**Encaixe no prazo (suposição):** T19 primeiro (07/12). Itens 1 a 3 são baratos e não competem com o T19.
Itens 4 e 5 dependem do contato da Dharma-AI. O item 6 fica para depois de 07/12, junto com o plano sem TAIL; alvo 18/12.
Se não couber, o texto declara o Luna como trabalho futuro.

## O que ficou obsoleto no plano de 2026-12-04

Em `docs/plano_benchmark_gpt6_luna_2026-12-04.md`, este documento substitui:
- **Opção (A)** (método no harness): descartada; vale a (B), baseline externo só no 06 (R1).
- **"Rodar (c) só no teste"** sem regra de limiar: agora é limiar 0,5 a priori, pré-registrado (R3a).
- **PR-AUC do Luna no teste:** não existe; só na validação (R3b). O 06 não calcula PR-AUC no teste para nenhum método.
- **Comparações:** acrescenta Luna × Qwen zero-shot (R1b) e declara a ausência de Holm (o 06 não aplica a nenhuma comparação).
- **Encaminhamento do script:** o plano deixava "autor ou Claude roda"; fica "o autor roda" (R2b).

## Estado e próximos passos (atualizado em 2026-12-04, fim da sessão)

**Feito (autor deu os oks em 2026-12-04; deployment `gpt-6-luna`; pré-registro aprovado):**
- `scripts/baseline_llm_luna.py` e `tests/test_baseline_llm_luna.py` (50 testes, cliente falso, sem rede). Não toca 04, 05, harness, congelamentos do LoRA e do zero-shot nem `main.tex`.
- `configs/baseline_llm_luna.yaml` (pré-registro, versão 1: teto US$ 5, `reasoning_effort: "none"`; `max_completion_tokens`, `seed`, `modo` e `regra_limiar` ainda `null`) e `docs/preregistro_baseline_luna_2026-12-04.md` (aprovado, com hashes e roteiro de comandos).
- Emendas aplicadas: spec 002 (RF6 novo, RF2 corrigido, critério de aceite), nota de 2026-12-04 no ADR-0013, uma linha no `CLAUDE.md`, D8 em `docs/pendencias_autor.md`.
- **06 editado e descongelado só para o Luna** (autor: "Ok"; antes de existir qualquer predição do Luna): `carregar_externo_luna`, `gpt_6_luna` na ordem e nos nomes, Luna × Qwen zero-shot em CSV e tabela próprios, `tab_mcnemar` com rótulo parametrizável, `metodos_externos` no relatório. `configs/congelamento_exportacao.json` ganhou `descongelamentos` com os shas anterior (`28b0caec…`) e novo. 16 testes novos em `tests/test_integracao_06_luna.py`. O 06 real, sem Luna, regera as 28 saídas **idênticas byte a byte** e o registro confere. Ficam **fora** deste descongelamento: "sem TAIL" e réplica por seed (não desenhados; terão o seu, ou um novo consolidado).
- O teste achou e corrigiu defeitos do próprio script: a redação de erros não cobria o host sozinho; o piloto com e sem logprobs caía no mesmo JSONL com hashes diferentes (agora um arquivo por modo).

**Desvios deliberados do plano:**
- O piloto **não** é reaproveitado na rodada da validação (arquivos e `hash_config` separados): ~30 chamadas a mais (~US\$ 0,005), em troca de retomada sem ambiguidade.
- A chamada mínima agora tenta **raciocínio desligado** (`--effort none`) por padrão; `minimal` e `omitir` são o plano B (a tabela de passos mudou: passo = 1, 16 ou 64 tokens).
- Teto de US$ 5 é do autor; o saldo estimado da chave é ~US$ 0,7, então a API pode recusar antes.
- O script usa `Authorization: Bearer` e a rota `{base}/chat/completions` com a base terminada em `/openai/v1`. **Não foi testado contra a API**; a chamada mínima é quem confirma.

**Falta (nada disso foi feito):**
1. Autor: rodar a chamada mínima, o piloto, a validação (se couber) e o teste, na ordem do roteiro do pré-registro; depois do piloto, preencher `modo`, `regra_limiar` e `max_completion_tokens` no YAML (e anotar na seção 4 do pré-registro) e rodar `congelar`.
2. Contato da Dharma-AI: confirmar preços e cota real (o teto numérico já foi definido pelo autor).
3. Depois do teste: `make pipeline` (06) gera as tabelas com o Luna; o texto (T19) cita só números das tabelas geradas, com as limitações do pré-registro; `main.tex` não foi tocado.
4. Autor: tempo de GPU das 7 tasks no webapp (será enviado depois); commit (nada foi commitado).
5. T19 (texto de resultados) continua sendo a prioridade até 07/12.

## Resultado da chamada mínima (2026-12-06; feita pelo Claude a pedido explícito do autor, `.env` carregado só no processo)
- Auth, rota (`{base}/chat/completions`, `Authorization: Bearer`) e deployment funcionam. Modelo devolvido: `gpt-6-luna-2026-09-22`.
- `reasoning_effort: "none"` aceito: **0 tokens de raciocínio**. Resposta `A`, `finish_reason: stop`, 89 tokens de entrada e 4 de saída, ~US$ 0,00012 por chamada (a preço inferido).
- `top_logprobs` **máximo 5** (20 deu HTTP 400): o YAML agora tem 5. `max_completion_tokens: 1` dá HTTP 400 (a API não devolve `finish_reason=length`); 16 funciona.
- **Atenção 1:** com `top_logprobs=5` voltou **só 1 entrada** no top. Se o piloto confirmar isso, o score em (c) satura em 0 ou 1 (letra ausente do top conta 0) e perde o caráter contínuo; a árvore já cobre (limite de 95% de A ou B no top, mas não mede saturação: **medir no piloto a fração de scores distintos de 0 e 1** antes de chamar o modo (c) de contínuo).
- **Atenção 2:** 429 de limite de tokens por minuto (`eastus`), em 3 das 4 chamadas da sequência. Com 290 chamadas isso pode parar a execução; o script retoma de onde parou. `tentativas_max` subiu para 6, com espera de 5 a 80 s. Limites reais: ainda a perguntar ao contato da Dharma-AI.
- Gasto acumulado: US$ 0,00012. Nenhum segredo em arquivo (conferido por `grep -F` com o valor, só nomes de arquivo).
- **Falta decidir o `modo`, a `regra_limiar` e rodar o piloto (30 pares da validação).** O piloto é a próxima chamada paga e precisa de ok explícito.

