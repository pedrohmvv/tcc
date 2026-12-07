# Registro da sessão de inferência local e quantização (2026-12-06, tarde e noite)

> Para uma sessão do Claude sem memória da conversa. Fonte: a sessão de execução, conferida nos arquivos em 2026-12-06 (noite).
> **Marcação:** *verificado* = li no arquivo ou rodei hoje; *relato* = o autor me disse e não há arquivo que prove; *suposição* = inferência minha.
> **Nada foi commitado.** O `git status` tem cerca de 170 entradas; os arquivos desta sessão estão na seção 4. Numeração de `docs/pendencias_autor.md` e do `CLAUDE.md` continua valendo; este documento só acrescenta.
> **O `main.tex` não foi tocado nesta sessão**, por instrução do autor ("ainda não").

## 0. Em uma tela

- **O que era:** fechar a comparação de custo com o `gpt-6-luna` testando o modelo final (Qwen3.5-2B + LoRA `pxp`, passo 1.400) **rodando localmente** num Mac M4 de 16 GiB, e medir quanto a quantização custa em qualidade.
- **Resultado:** o modelo local **reproduz** o da plataforma (H1 cumprida na validação e no teste). A quantização de 8 bits **perde pouco** (M8 aceitável); a de 4 bits **reprova** (M4). O modelo cabe em 1,4 a 5 GB de memória e roda a 0,19 a 0,23 s por par.
- **O que NÃO foi feito, por decisão do autor:** custo em dólar da energia (sem tarifa, sem câmbio); texto no `main.tex`; tabelas no 06; commit.
- **Decisão do autor, 2026-12-06 (noite):** relatar **memória, tempo, CPU e GPU**, junto com as métricas de desempenho do modelo (precisão, recall, F1) na mesma comparação.
- **Execução de experimentos:** o autor disse que, pelo que lembra, **a execução já está completa**. Quem retomar deve **conferir** isso contra o projeto (o plano original e as decisões das primeiras ADRs), não assumir.

## 1. Por que esta sessão existiu

A discussão de custo (`docs/custo_computacional_lora_vs_luna_2026-12-06.md`) comparava o tempo de GPU na plataforma com o custo do Luna. O autor decidiu testar o que mais faz sentido do lado do TCC: **o modelo treinado consegue rodar localmente numa máquina?** E, se sim, quanto se perde ao quantizar? A hipótese "local é mais barato" é para **testar, não presumir**, e o TCC deve dizer o que acontece se ela falhar.

## 2. Decisões do autor (todas dadas no chat, 2026-12-06)

1. **Plano aprovado** (`docs/plano_inferencia_local_quantizacao_2026-12-06.md`): quantização **local** com MLX como principal (GGUF de reserva, não implementado); quantização pela plataforma da Dharma (P1) **fora**; conjunto mínimo de variantes L1, L1m, M16, M8, M4.
2. **Regra do `uv.lock` revogada:** "a regra do `uv.lock` não existe"; o autor quer o código da forma mais adequada, segura e eficiente, sobre bibliotecas existentes, "independente de regras do projeto, porque quem dita as regras sou eu". Criado o grupo opcional `inferencia-local` (torch, transformers, peft, mlx). A frase da regra foi atualizada em `AGENTS.md` (linha 31), spec 003 (RNF) e skill `maquinaria-dharma-ai`.
3. **Pré-registro aprovado** ("1. Aprovo."): versão 1, com a linha `Autor: **aprovado em 2026-12-06**` na seção 7 (escrita por Claude, citando a resposta; o sha vale pelo commit do autor). A linha **destrava** o `inferir --conjunto teste` (o código recusa sem ela).
4. **Validação local completa** (1.129 pares) no L1: "vale, prossiga".
5. **Sem custo em dólar da energia:** "não é necessário metrificar o custo por dólar em energia; nem mesmo a energia talvez seja necessária; apenas registrar os resultados, focando em memória, tempo, CPU e GPU". (A energia em Wh foi medida e fica registrada, mas não vira custo.)
6. **O desempenho do modelo entra na comparação** ("obviamente"): tabela unificada qualidade + recursos.
7. **Adiados pelo autor:** `main.tex`/tabelas ("ainda não") e commit ("ainda não").

Salvaguardas mantidas (protegem a avaliação, não são regra de repositório): barreira de rótulo (só `id_par`, `descricao_a`, `descricao_b` entram na inferência); limiar **0,890625 congelado**, aplicado a priori; pré-registro antes de tocar o teste; nenhuma variante escolhida olhando o teste; a fumaça usou **só a validação**.

## 3. Resultados (verificados nos arquivos)

### 3.1 O adaptador usado (T0)
- `weights/` (sem versão, "final") = **checkpoint-1400**, sha256 `ff90bf2b5a922054ea50b6ff95f546401fadce593dded70b2c7c88f8d5fa2fde`. É o melhor do treino (`eval_loss` 0,00369) e o que o L0 usou: confirmado pelo **controle negativo** (o `checkpoint-200`, que é o que está em `revisions/best/`, dá 56 de 122 pares com p < 0,001 contra o L0; o final dá 0).
- **`revisions/best/` guarda o checkpoint-200** (sha `dff3ee62…`, `global_step 200`), **não** o melhor. Vale avisar os contatos da Dharma-AI (pendência abaixo). `checkpoint-2568` = `c4e6f5a7…`.
- Layout do adaptador: multimodal (`model.language_model.layers…`), 150 módulos LoRA, 300 tensores F32. A base tem de ser carregada com `Qwen3_5ForConditionalGeneration`, senão o PEFT roda a base sem avisar (o backend confere e falha alto).

### 3.2 H1: o local reproduz o L0 (L1 = P(A) exato × L0 = fração de 64 amostras)
| | Validação (1.129) | Teste (290) | Critério pré-registrado |
|---|---|---|---|
| Pares com p-valor binomial < 0,001 | 0 | 0 | ≤ 2 |
| Dif. média observada / esperada | 0,00241 / 0,00256 (razão 0,94) | 0,00471 / 0,00590 (razão 0,80) | razão ≤ 1,25 |
| Decisões diferentes no limiar | 2 (esp. 0,45; IC 99% 0–2) | 1 (esp. 1,39; IC 99% 0–4) | dentro do IC 99% |
| Massa A+B mínima | 0,9985 | 0,9989 | ≥ 0,99 |
| Adaptador ≠ base | sim | sim | sim |
Arquivos: `resultados/inferencia_local/equivalencia_validacao_L1.json` e `equivalencia_teste_L1.json`. Spearman na validação (0,49) não é informativo (a maioria dos scores do L0 é 0).

### 3.3 H2 e qualidade no teste (290 pares, F1 ponderado, `com_adjudicacao`; seed 42, n_boot 10.000)
| | L0 (plataforma) | L1 | L1m | M16 | M8 | M4 | Luna |
|---|---|---|---|---|---|---|---|
| Precisão pond. | 0,789 | 0,789 | 0,789 | 0,789 | 0,780 | 0,754 | 0,776 |
| Recall pond. | 0,913 | 0,915 | 0,915 | 0,915 | 0,913 | 0,913 | 0,926 |
| **F1 pond.** | 0,846 | **0,847** | 0,847 | 0,847 | 0,841 | 0,826 | 0,845 |
| IC 95% do F1 | [0,678; 0,957] | [0,679; 0,958] | = L1 | = L1 | [0,675; 0,952] | [0,662; 0,939] | [0,679; 0,955] |
| TP/FP/FN/TN | 133/9/9/139 | 134/9/8/139 | = L1 | = L1 | 133/10/9/138 | 133/13/9/135 | 134/9/8/139 |
| Decisões trocadas vs L1 | 1 | n/a | 0 | 0 | 2 | 5 | 14 |
| ΔF1 vs L1 (IC 95%) | −0,0012 | n/a | 0,0000 | 0,0000 | −0,0064 [−0,0210; 0,0000] | −0,0217 [−0,0502; −0,0047] | −0,0028 [−0,0468; 0,0396] |
| **H2** | n/a | referência | aceitável | aceitável | **aceitável** | **NÃO aceitável** | n/a |
- Regra H2 (pré-registro, seção 2): aceitável se muda ≤ 3 decisões frente ao L1 **e** o limite inferior do IC do ΔF1 ≥ −0,05. M4 falha as duas (5 > 3; −0,0502 < −0,05). Sem adjudicação, a mesma conclusão (M8 −0,0066; M4 −0,0223, limite −0,0517).
- Todas as trocas do M8 e do M4 são **erros novos** (McNemar b = 0). **A variante do custo é o M8** (a menor aceitável, fixada antes).
- Os ICs são largos (cerca de 0,28): L0, L1, M8 e Luna estão dentro do ruído entre si. **"Sem diferença detectável" nunca vira "equivalente"** (poder não calculado; 142 `match`).
- Validação (informativo, não é o critério H2): L1m e M16 e M8 trocam 0 decisões vs L1; M4 troca 4, com dif. máxima de score 0,71.
- Arquivos: `comparacao_teste_completa.csv` (precisão, recall, F1 com ICs, confusão, ΔF1, McNemar, veredito H2, colunas de recursos), `comparacao_teste.csv` (versão anterior, só F1), `variantes_vs_L1_teste_sem_rotulo.json`, `variantes_vs_L1_validacao.json`.

### 3.4 Recursos no teste (Mac M4, 16 GiB, MPS/MLX; `powermetrics` = estimativas)
| | L1 (transformers/MPS, bf16) | M16 (MLX bf16) | M8 (MLX 8 bits) | M4 (MLX 4 bits) |
|---|---|---|---|---|
| Memória de pico | 5,04 GB | 3,98 GB | 2,30 GB | 1,36 GB |
| Em disco | 4,1 GB (mesclado) | 3,5 GB | 1,9 GB | 1,0 GB |
| Tempo por par / pares por s | 0,229 s / 4,36 | 0,190 s / 5,25 | 0,189 s / 5,28 | 0,190 s / 5,26 |
| Tempo total (290) | 66,5 s | 55,2 s | 54,9 s | 55,1 s |
| CPU média | 0,55 W | 0,32 W | 0,32 W | 0,31 W |
| GPU média | 11,24 W | 16,82 W | 17,09 W | 16,48 W |
| Potência incremental total | 11,67 W | 17,10 W | 17,38 W | 16,76 W |
| Energia por par | 0,000743 Wh | 0,000905 Wh | 0,000914 Wh | 0,000884 Wh |
- ANE 0 W em todas; repouso CPU ≤ 0,12 W e GPU ≈ 0. Cobertura da janela ≥ 96,6%.
- **A quantização reduz memória e disco, mas não tempo nem energia** (só pesos; o cálculo segue em bf16). O MLX é cerca de 17% mais rápido que o transformers/MPS aqui.
- Arquivo: `resultados/inferencia_local/recursos_teste.csv`; brutos em `energia/` (`pm_teste_*.plist`, `janela_*.json`, `energia_*.json`).
- **Cautelas** (declarar no texto): (a) o pico de memória do L1 vem de `torch.mps.driver_allocated_memory` e o do MLX de `mx.get_peak_memory` (métricas diferentes; comparar com reserva); (b) o pico de GPU do M8 (33,9 W) é uma amostra isolada de 1 s; (c) potências são estimativas do `powermetrics`, não tomada; (d) hardware único e um dia de medição; (e) a atenção linear do Qwen3.5 cai numa implementação de referência do PyTorch no Mac (sem `flash-linear-attention`), correta porém lenta; (f) poder não calculado.
- **Custo em dólar: não calculado (decisão do autor).** O pré-registro guarda uma linha de custo com faixas ilustrativas minhas (tarifa 0,5–1,5 R$/kWh, câmbio 4–7, sem fonte) que ficam **só como registro do que foi feito**; **não citar no texto**. Preços do Luna continuam inferidos, sem fonte primária (1,10/6,60 ou 0,10/0,50 US$/M tokens → US$ 0,37 ou 0,03 por 1.000 pares).

### 3.5 Tipo de quantização (verificado nos arquivos)
M8 e M4 são quantização **afim, só dos pesos (weight-only)**, `mlx_lm.convert`, grupos de 64, **sem calibração**, `dtype` bf16. Pesos viram inteiros de 8 ou 4 bits empacotados em `uint32`, com escala e viés por grupo em bf16; 187 tensores quantizados e 507 em bf16. **Não testados:** ativações em inteiro, GPTQ/AWQ, GGUF (reserva sem código), quantização da plataforma (P1). No texto: "quantização afim *weight-only* de 8 e 4 bits (MLX, grupos de 64, sem calibração)".

## 4. Arquivos e código (verificado)

**Novos (não commitados):**
- `scripts/inferencia_local_pxp.py` (**congelado** pelo pré-registro v1; sha256 `b5503a7a09327b8ab4a69308c18756138ef6fbcb224b8d4c63b3a1579f532f9e`, reconferido ao fim da sessão). Núcleo sem backend (score P(A) entre os tokens 32 e 33, massa A+B, barreira de rótulo, ids do prompt, JSONL só-acrescenta e retomável, contrato do parquet, equivalência L0 × L1, funções de custo) mais `BackendTransformers` (transformers + PEFT; confere que o adaptador entrou), `BackendMLX`, `converter_para_mlx`, `inferir`, energia (`ler_powermetrics` em plist, `energia_da_janela`) e CLI: `verificar-ambiente`, `fumaca` (só validação), `mesclar`, `converter`, `inferir`, `gravar`, `energia`. O teste recusa sem a aprovação na seção 7 do pré-registro.
- `scripts/medir_energia.sh` (sha `b2b7c8d586e71b5a622c965a6e647a0fc2f741fd723ad20de0c3f9898653c05f`): 60 s de repouso, a inferência, 60 s de repouso, calcula a energia; pede `sudo` (roda no terminal do autor); recusa bateria e não sobrescreve.
- `scripts/comparar_inferencia_local_pxp.py`: comparação pré-registrada, só funções do harness (`metricas_ponderadas`, `ic_ponderado`, `diferenca_ponderada_ic`, `mcnemar_exato`) e `carregar_teste` do 06; lê o rótulo do teste (autorizado pelo pré-registro). Não sobrescreve a saída.
- Testes: `tests/test_unitario_inferencia_local_pxp.py` (50), `tests/test_transformacao_inferencia_local_pxp.py` (51), `tests/test_integracao_inferencia_local_pxp.py` (8; Qwen3.5 minúsculo de pesos aleatórios, bibliotecas reais, pulam sem o grupo `inferencia-local`). Suíte completa: **2403 passam, 1 pulado**; ruff e mypy limpos.
- `docs/plano_inferencia_local_quantizacao_2026-12-06.md` (plano aprovado), `docs/preregistro_inferencia_local_2026-12-06.md` (**versão 1, aprovada**; seção 5 é o diário de execução, datado, acrescenta sem reescrever), `docs/prompt_planejamento_testes_locais_2026-12-06.md` (prompt da sessão de planejamento), este registro.

**Modificados nesta sessão:** `pyproject.toml` (grupo `inferencia-local`, comentário), `uv.lock` (só adições: 998 linhas, 59 pacotes; os `nvidia-*` são de wheels Linux), `AGENTS.md` (linha 31), `specs/003-finetuning-cross-encoder/requirements.md` (RNF), `.claude/skills/maquinaria-dharma-ai/SKILL.md` (linha 31). Já estavam modificados antes (de outras sessões): vários outros arquivos; ver `git status`.

**Intocados de propósito (congelados):** `scripts/05_finetuning.py`, `06_avaliacao_exportacao.py`, `harness_avaliacao.py`, YAMLs e registros de congelamento.

**Ambiente:** `uv sync --group dev --group inferencia-local` (sem `--group dev`, o `uv sync` removeria o grupo `dev`). torch 2.15.0 (MPS), transformers 5.26.0, peft 0.22.0, mlx 0.32.5, mlx-lm 0.32.2, safetensors 0.8.0, scipy 1.18.0, numpy 2.5.2, Python 3.14.6, macOS 27.0.1.

## 5. Dados locais fora do repositório (relato do disco, verificado)
`~/tcc-local-inferencia/`: `base/` (Qwen3.5-2B na revisão `15852e8c…`, 4,3 GB, `model.safetensors` sha `aa33250c4fc64891ddfaba3a314fd9542ea371843c387178b425fbcc5ed680b1`), `adaptador_final/` e `adaptador_best/` (80 MB cada), `mesclado/` (4,1 GB; fundido em float32, gravado em bf16), `mlx_bf16/` (3,5 GB), `mlx_q8/` (1,9 GB), `mlx_q4/` (1,0 GB). Impressões digitais de cada pasta estão na seção 3 do pré-registro. **O disco ficou com ~12 GiB livres (95%).** `resultados/` está no `.gitignore` (nada de `resultados/inferencia_local/` vai para o git sem pedido do autor). Os pesos **não** estão no `.gitignore` por extensão, mas ficam fora do repositório.

## 6. Incidentes e correções (para não repetir)
- Uma tentativa do M8 no teste foi **interrompida por Ctrl+C** (Chrome aberto durante a medição) após 50 de 290 pares. Os 50 registros e o `pm_teste_M8.plist` foram **movidos, não apagados**, para `resultados/inferencia_local/descartadas/M8_teste_interrompida_2026-12-06/`, e registrados no pré-registro. A medição foi refeita do zero com a máquina quieta. Nenhum score do M8 no teste foi visto antes da repetição.
- `mlx_lm.convert` quantiza carregando em float32 por padrão (tensores não quantizados ficariam em float32, só no q8 e q4). Refeito com `dtype=bfloat16` para que só a quantização difira entre as variantes.
- Fusão do LoRA em float32 e gravação em bf16 (o disco só comportava isso).
- Erro meu num comando (`gravar` com `--variante` entre aspas): corrigido; sem efeito nos resultados.
- A carga do modelo (alguns segundos de CPU e disco) não pode entrar no "repouso" da energia: a janela registra o instante em que o processo começou e o repouso de antes termina ali.

## 7. Pendências (só o autor, ou dependem dele)
1. **`main.tex`:** nada desta sessão foi escrito. Marcadores antigos continuam: `[a definir]` (~linhas 196, 278, 280, 295), `[a confirmar]` (~278, 346, 518), "etapa em execução" (~333). A seção de custo (linhas ~515 a 560) e a frase de que o modelo roda "só na plataforma" (~318) estão **desatualizadas** frente a esta sessão. Decidir o que entra na versão de 07/12.
2. **Tabelas:** via 06 (exige descongelamento e aval) ou via o script auxiliar (a comparação já gera CSVs). Em aberto.
3. **Commit/push:** só o autor autoriza; nunca `git add -A` (as planilhas `dados/processados/anotacoes*.csv` não estão ignoradas).
4. **Avisar os contatos da Dharma-AI** de que `revisions/best/` guarda o checkpoint-200 e não o melhor.
5. **Notas pendentes de aval:** ADR-0021/0019, AGENTS §2, CLAUDE.md, spec 004 (RF11), para refletir a inferência local (a regra do `uv.lock` já foi atualizada).
6. **Opcionais ainda em aberto:** GGUF (reserva, sem código); quantização pela plataforma (P1, fora); custos fixos do equipamento (não calculados, sem decisão); preços do Luna sem fonte primária; chave do Azure (rotação, decisão do autor).
7. **Preparar a defesa** (`docs/checklist_defesa.md` ainda é template).

## 8. Como reproduzir (sem rodar o teste de novo: o script não sobrescreve)
```
uv sync --group dev --group inferencia-local
uv run python scripts/inferencia_local_pxp.py verificar-ambiente
uv run python scripts/inferencia_local_pxp.py fumaca --n 20 --altos-a-partir-de 0.01   # só validação
uv run python scripts/inferencia_local_pxp.py mesclar
uv run python scripts/inferencia_local_pxp.py converter --bits 16|8|4 --destino ~/tcc-local-inferencia/mlx_<bf16|q8|q4>
uv run python scripts/inferencia_local_pxp.py inferir --conjunto validacao --variante L1   # idem L1m, M16, M8, M4 (--mlx-dir)
bash scripts/medir_energia.sh teste <L1|M16|M8|M4> [--mlx-dir ...]   # sudo; é a inferência no teste com medição
uv run python scripts/inferencia_local_pxp.py inferir --conjunto teste --variante L1m
uv run python scripts/inferencia_local_pxp.py gravar --conjunto teste --variante <V> [--mlx-dir ...]
uv run python scripts/comparar_inferencia_local_pxp.py
```
