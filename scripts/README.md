# Scripts do Pipeline — Entity Matching de Produtos de Supermercado

> Pipeline numerado e sequencial: cada script consome a saída do anterior. Executável ponta a
> ponta via `make pipeline` (ver `AGENTS.md` §2 para a regra completa e `CLAUDE.md` para o
> mapeamento canônico e as restrições inegociáveis do TCC).

## Visão geral

```
01_coleta_dados.py ──► 02_analise_exploratoria.py ──► 03_construcao_dataset.py
                                                              │
06_avaliacao_exportacao.py ◄── 05_finetuning.py ◄── 04_baselines.py
```

## Tabela de scripts

| # | Script | Spec | Entrada | Saída |
|---|--------|------|---------|-------|
| 01 | `01_coleta_dados.py` | 001 (RF0) | `dados/brutos/` (imutáveis) | base limpa: `produtos_limpos.parquet`, `dicionario_limpo.parquet`, `relatorio_limpeza.json` em `dados/processados/` (ver `docs/limpeza_dados.md`, ADR-0012) |
| 02 | `02_analise_exploratoria.py` | 001 | base limpa (`dados/processados/`); brutos só para `match_score` | métricas em `resultados/` (CSVs com as colunas do dicionário, registro histórico) e tabelas/figuras de EDA só do PDV em `latex/tcc_artigo/` (vírgula decimal, ponto de milhar) |
| 03 | `03_construcao_dataset.py` | 001 | base limpa (`dados/processados/`), anotação manual (`docs/protocolo_anotacao.md`) | candidatos, pool, teste e partição em `dados/processados/` (1a produto × dicionário feita, config em `configs/blocagem.yaml`; 1b produto × produto feita até a partição, config em `configs/blocagem_pxp.yaml`; pendentes: pares de treino, TAIL e ingestão do teste anotado; flags do 03, todas explícitas: `--reteste` (planilha do reteste), `--kappa-reteste [--aceitar-intervalo-curto]` (Kappa), `--adjudicacao` (planilha dos `incerto` do teste) e `--teste` (compõe `teste_pxp.parquet`); a TAIL (`pares_tail_pxp.parquet`) é gerada pelo `main()` quando `dados/brutos/tail` existe, só para uso local) |
| 04 | `04_baselines.py` | 002 | `dados/processados/` | baselines clássicos + LLaMA zero-shot em `resultados/metricas/` |
| 05 | `05_finetuning.py` | 003 | `dados/processados/`, `configs/finetuning_pxp.yaml` | não treina localmente (treino e inferência rodam na plataforma Dharma-AI). Implementados, sem rede: `exportar --adaptador pxp` (datasets `instruction` em `dados/processados/plataforma/` e `resultados/treino/manifesto_exportacao_pxp.json`), `importar --adaptador pxp --conjunto validacao\|teste\|tail_benchmark --variante lora\|zero_shot --saida <parquet>` (predições em `resultados/predicoes/`; a validação escolhe o limiar em `resultados/treino/limiar_pxp_<metodo>.csv`) e `congelar-limiar --adaptador pxp --variante ... --data AAAA-MM-DD` (registro `configs/congelamento_avaliacao_pxp_<metodo>.json`; sem ele o `importar` do teste e da TAIL recusa). Plataforma (sem GPU local): `subir` e `exportar-run` rodam em ambiente isolado (`dharma-ai`, SDK do ClearML); `payload`, `submeter`, `retomar`, `predizer [--enviar]` e `acompanhar` montam e enviam os payloads e gravam o registro de execução em `resultados/treino/` |
| 06 | `06_avaliacao_exportacao.py` | 004 | `dados/processados/`, `modelos/` | métricas, ablação, tabelas/figuras exportadas para `latex/tcc_artigo/` |

Cada spec em `specs/00X-*/requirements.md` detalha os requisitos funcionais e critérios de
aceite do script correspondente. Os ADRs relacionados a cada decisão estão listados no topo de
cada spec.

### Módulos auxiliares (fora da numeração)

| Módulo | Papel | Notas |
|---|---|---|
| `harness_avaliacao.py` | Harness de avaliação congelado (métricas, limiar, McNemar, congelamento por sha). | Congelado: ver `configs/congelamento_avaliacao.json`. Não editar. |
| `piloto_sintetico_pxp.py` | Medidas, regras de SKU, filtros determinísticos, preparar/avaliar/planilha/apurar/decidir do **piloto** de positivos sintéticos p×p (ADR-0022). | Config `configs/piloto_sintetico_pxp.yaml` (sha do pré-registro de 2026-11-27; não muda). Sem rede. |
| `piloto_sintetico_orquestracao.py` | Orçamento, parada no teto, redação de segredo e `executar_rotacoes` (só biblioteca padrão; o executor fora do repositório o importa). | Sem rede, sem chave. |
| `lote_sintetico_pxp.py` | **Lote final** (ADR-0022, emenda de 2026-12-01): `consolidar`, `preparar-lote`, `avaliar-lote`, `planilha2`, `apurar2`, `gravar-treino`; filtros posteriores, gates Q1–Q3, vazamento sobre o conjunto consolidado. | Config `configs/lote_final_sintetico_pxp.yaml` (pré-registro `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md`). Grava fora do repositório (`~/tcc-generator-teste/lote_final/`), exceto `treino_sintetico_pxp.*` em `dados/processados/` (ignorado pelo git). Sem rede. |
| `baseline_llm_luna.py` | Baseline externo `gpt-6-luna` (zero-shot, só inferência; subcomandos `minima`, `piloto`, `validacao`, `congelar`, `teste`, `resumo`; os que chamam a API exigem `--confirmo-gasto`). | Config `configs/baseline_llm_luna.yaml`; o 06 importa o validador do parquet. Não lê rótulo. |
| `inferencia_local_pxp.py` | **Inferência local** do modelo final (transformers + PEFT em MPS; mlx-lm; mesclagem e quantização MLX 16/8/4 bits) e relatório de equivalência L0 × L1. Subcomandos: `verificar-ambiente`, `fumaca` (só validação), `mesclar`, `converter`, `inferir`, `gravar`, `energia`. | Congelado pelo pré-registro `docs/preregistro_inferencia_local_2026-12-06.md` (v1, aprovado). Exige `uv sync --group dev --group inferencia-local`. O teste só abre com a aprovação na seção 7 do pré-registro. Saídas em `resultados/inferencia_local/` e `resultados/predicoes/externos/`. |
| `auditoria_tcc.py` | Auditoria determinística do texto do TCC (`main.tex` + `referencias.bib`): citação ↔ referência, `\ref`/`\label`, legenda e «Fonte:» de tabelas e figuras, marcadores pendentes, resumo, preâmbulo de proposta e heurísticas de linguagem. | Só leitura, sem rede. `make auditar-tcc`; usada pela skill `revisao-tcc`. ERRO reprova; `--estrito` reprova também AVISO. |
| `medir_energia.sh` | Medição de potência CPU/GPU com `sudo powermetrics` (plist) em volta de um `inferir`: 60 s de repouso, inferência, 60 s de repouso. | Roda no terminal do autor; recusa bateria; não sobrescreve. Estimativas, não tomada. |
| `comparar_inferencia_local_pxp.py` | Comparação pré-registrada no teste: precisão, recall e F1 ponderados com IC, ΔF1 e McNemar contra o L1, veredito H2 e recursos (memória, tempo, CPU, GPU). | Só funções do harness e `carregar_teste` do 06; lê o rótulo do teste. Saída `resultados/inferencia_local/comparacao_teste_completa.csv`. |
| `diagnostico_vazamento_teste_pxp.py` | **Diagnóstico posterior e descritivo** (D6): máxima similaridade de cosseno TF-IDF de cada descrição do teste com o treino (vocabulário só do treino), fração de pares com lado ≥ 0,9 e ≥ 0,7, desempenho bruto do modelo final nesses pares e o recorte dos sintéticos contra o teste. | Config `configs/diagnostico_vazamento_teste_pxp.yaml`, seed 42 (nada estocástico). Não altera nenhuma métrica nem o 03 congelado. Saída `resultados/metricas/diagnostico_vazamento_teste_pxp*.csv` e `.json` (hashes dos insumos). |
| `teste_fluxo_generator.py`, `teste_fluxo_extend.py` | Teste de fluxo do Dataset Generator (emenda de 2026-11-25 ao ADR-0013) e utilitários de vazamento reaproveitados pelo piloto e pelo lote. | Não chamam modelo. |

As chamadas pagas ao gerador **não** estão neste repositório: o executor (`executor_piloto.py`,
`rodar_braco.sh`) fica em `~/tcc-generator-teste/`, num ambiente isolado com a `dharma-ai` (fora do
`uv.lock`), e só o autor o roda, com a chave em variável de ambiente.

## Como executar

Pipeline completo:
```bash
make pipeline
```

Scripts individuais (ordem importa — cada um depende da saída do anterior):
```bash
uv run python scripts/01_coleta_dados.py
uv run python scripts/02_analise_exploratoria.py
# ... e assim por diante
```

## Restrições que valem para qualquer script deste pipeline

Ver `CLAUDE.md` para a lista completa; as mais relevantes para quem for editar código aqui:

- Cross-Encoder é a única arquitetura de matching (ADR-0001) — não implementar Bi-Encoder/híbrido.
- Nunca usar o Dataset Generator (Dharma) para gerar ou rotular o conjunto de teste (ADR-0004).
- Treino, validação e teste usam só o texto dos nomes (`description` e `desc_alim`). As colunas
  `codg_item`, `desc_ref` e `match_score` nunca alimentam rótulo, treino, validação, blocagem nem
  anotação (ADR-0010/0011); só os scripts 02, 04 (baseline "ALTA atual", após congelar o teste) e
  06 as leem, direto dos brutos. O 01 as remove ao gravar a base limpa; nada em
  `dados/processados/` pode contê-las (ADR-0011/0012).
- Split por produto canônico sempre **antes** de qualquer geração/aumentação (script 03).
- Seeds fixas e configs versionadas em toda etapa estocástica (skill `reprodutibilidade-ml`).
- Tabelas/figuras de **resultado** em `latex/tcc_artigo/` são geradas pelo script 06, nunca
  editadas à mão (ver `AGENTS.md` §4 para a distinção com tabelas de conteúdo qualitativo).

## Debug

- **`NotImplementedError`:** scripts ainda esqueleto (ver estado de implementação em
  `docs/plano_desenvolvimento.md` §1.0). Implementar seguindo a spec correspondente.
- **`FileNotFoundError`:** execute os scripts na ordem (01 → 06); cada um depende da saída do
  anterior.
- **`ModuleNotFoundError`:** rode `uv sync`.
- **Figuras/tabelas não aparecem no PDF:** confira se o script 06 rodou e recompile com
  `make latex DOC=tcc_artigo`.
