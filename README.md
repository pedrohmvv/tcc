# Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned

Trabalho de Conclusão de Curso do Curso de Ciência de Dados para Negócios da Universidade Federal da Paraíba (UFPB). Autor: Pedro Henrique Medeiros Vieira. Orientador: Prof. Hilton Martins de Brito Ramalho. Vinculado ao projeto CNPq/ALTA (monitoramento de preços de supermercados na Paraíba, no Ceará e no Piauí).

## O que é

Descrições do mesmo produto variam muito entre sistemas de ponto de venda (PDV): abreviações, ordem de palavras, unidades escritas de formas diferentes. O trabalho decide se duas descrições de lojas diferentes são o **mesmo SKU** (mesma marca, mesma variante e mesmo tamanho), ou seja, uma comparação produto × produto. Para isso ajusta, com LoRA, o **Qwen3.5-2B** como Cross-Encoder: o modelo recebe o par e responde com uma letra (`A`, mesmo produto; `B`, produtos diferentes), e o score é a probabilidade de `A`.

## Resultado principal

Teste anotado pelo autor com 290 pares, pela regra de SKU. F1 ponderado pelos estratos, com intervalo de confiança de 95% por *bootstrap* percentil (10.000 réplicas, semente 42), com adjudicação:

| Método | F1 ponderado [IC 95%] |
|---|---|
| Cross-Encoder LoRA (Qwen3.5-2B) | 0,846 [0,678; 0,957] |
| GPT-6 Luna (*zero-shot*, referência externa) | 0,845 [0,679; 0,955] |
| TF-IDF | 0,478 [0,381; 0,587] |
| BM25 | 0,475 [0,365; 0,609] |
| Qwen3.5-2B sem ajuste (*zero-shot*) | 0,477 [0,228; 0,701] |
| Levenshtein | 0,447 [0,275; 0,626] |
| Jaccard | 0,427 [0,331; 0,552] |

O adaptador supera o *zero-shot* e os quatro baselines lexicais (McNemar exato, p < 0,001 nas cinco comparações). Contra o GPT-6 Luna não há diferença detectável (p = 1,000), o que não prova equivalência. As tabelas completas, com e sem adjudicação, a análise por estrato e as limitações (teste de 290 pares com intervalos largos, anotador único, positivos sintéticos gerados por LLM, uma única execução com semente 42) estão no texto em `latex/tcc_artigo/`.

## Modelo publicado

O adaptador LoRA está no Hugging Face Hub, na revisão `c2e103331e9440f00a24bdce02914b0968f362bc`: [pedrohmvv/tcc-em-pxp-qwen3.5-2b-lora](https://huggingface.co/pedrohmvv/tcc-em-pxp-qwen3.5-2b-lora/tree/c2e103331e9440f00a24bdce02914b0968f362bc). É o checkpoint do passo 1.400, com sha256 `ff90bf2b5a922054ea50b6ff95f546401fadce593dded70b2c7c88f8d5fa2fde`. O cartão do modelo traz o enunciado, como carregar e pontuar, o treino e as limitações. Só o adaptador é publicado; o modelo-base é o Qwen3.5-2B, na revisão fixada no cartão.

## O que este repositório contém e o que não contém

**Contém:**

- o texto do TCC em LaTeX, com as tabelas e as figuras, que são geradas pelos scripts;
- os scripts de preparação dos dados (01 a 03), a análise exploratória (02), os baselines (04), a avaliação, a ablação e a exportação para o texto (06), e a inferência local e a quantização do modelo final;
- as configurações versionadas (YAML) com sementes fixas, os registros de congelamento dos protocolos (SHA-256 dos insumos), os pré-registros e os registros de execução;
- o protocolo de anotação (`docs/protocolo_anotacao.md`), as especificações (`specs/`) e os testes automatizados.

**Não contém:**

- os **dados**: a base do ALTA, as anotações, os pares de treino, validação e teste, e os dados da TAIL. O teste anotado não é publicado como arquivo; os 18 pares que o modelo errou aparecem no Apêndice C do texto, com a observação do autor;
- os **pesos** do modelo-base; o adaptador está no Hugging Face;
- o **código de comunicação com a plataforma de treino** da Dharma-AI (autenticação, transporte e envio das tarefas). Essa parte não é pública por restrição do operador da plataforma. O procedimento de treino está descrito no texto;
- o **YAML e os registros de execução do baseline GPT-6 Luna**, que ficam fora do repositório;
- credenciais de qualquer tipo.

Por isso, o treino na plataforma e a execução do baseline GPT-6 Luna **não são reexecutáveis a partir deste repositório**. O script 06 confere o registro de congelamento do Luna quando há predições dele e recusa rodar sem esse registro; como ele não é público, as comparações com o Luna não se refazem aqui. As demais tabelas e registros estão versionados para conferência.

## Como reproduzir o que é reproduzível

Testado em um clone limpo do repositório, sem os dados e sem o código de comunicação com a plataforma:

```bash
make check                     # instala as dependências com uv na primeira vez; lint, tipos e testes
make auditar-tcc               # audita o texto: citações, rótulos, tabelas e marcadores
make latex DOC=tcc_artigo      # compila o PDF do TCC (requer uma distribuição LaTeX com abntex2)
make finetuning                # lista os subcomandos do script 05
```

Resultado no clone limpo: `make check` passou, com 2.279 testes aprovados e 82 pulados (os que dependem dos dados ou do código de comunicação). `make auditar-tcc` ficou sem erros e `make latex` gerou o PDF.

O pipeline completo (`make pipeline`) começa pela base do ALTA, que não está no repositório: sem `dados/brutos/`, o script 01 para com uma mensagem que indica a origem esperada. Com os dados, os scripts 01 a 06 seguem a ordem do `Makefile`; essa execução de ponta a ponta não foi testada neste repositório público. A inferência local (`scripts/inferencia_local_pxp.py`) também depende do adaptador e dos dados de teste. Sem eles, o que se confere é o código, as configurações e os registros.

## Estrutura

```text
latex/tcc_artigo/   texto do TCC (abntex2, formato artigo); tabelas e figuras são geradas por script
scripts/            pipeline numerado (01 a 06) e auxiliares; ver scripts/README.md
configs/            YAML versionados (sementes, blocagem, treino, congelamento da avaliação)
docs/               protocolo de anotação, pré-registros e registros de execução
specs/              requisitos e desenho por componente
tests/              testes automatizados
```

Partes dos scripts e das especificações tratam do mapeamento a um dicionário canônico, previsto na proposta e fora do escopo do TCC; permanecem como registro histórico.

## Como citar

Use o arquivo [`CITATION.cff`](CITATION.cff) (o GitHub oferece "Cite this repository" na página do repositório) ou o DOI do registro no Zenodo, quando houver.

## Licença

O código e os textos deste repositório estão sob a licença MIT (arquivo `LICENSE`), com titular Pedro Henrique Medeiros Vieira. O adaptador no Hugging Face segue a Apache 2.0, a mesma do modelo-base Qwen3.5-2B.

## Agradecimentos

Ao projeto CNPq/ALTA, pela base de preços; à liga acadêmica TAIL/UFPB; e à Dharma-AI, pela plataforma de treino e inferência.
