# Decisão: gerar mais positivos sintéticos produto × produto (Gemma em GPU)? (2026-12-01)

> Entrega 1 da sessão de 2026-12-01 (tarde). Proposta para o autor; não altera ADR, spec nem
> pendência. Fontes: `docs/lote_final_sintetico_pxp_resultado_2026-12-01.md`,
> `docs/lote_final_sintetico_pxp_preregistro_2026-12-01.md`, ADR-0022 (com as emendas),
> `dados/processados/treino_pxp.parquet` (contagens lidas nesta sessão), clone `dharma-ai/`
> (tag `v0.5.10`). Nenhum número de validação ou de teste de modelo foi usado.

## Veredito

**NÃO** gerar mais sintéticos com Gemma (nem com outro modelo) antes da entrega. Treinar com os
1.139 atuais na variante `com_sintetico` e registrar a geração com modelo aberto como trabalho
futuro (D15).

## Critérios (fixados antes de olhar os números)

| # | Critério | Regra de decisão |
|---|---|---|
| C1 | Lacuna de dados | Gerar só se faltarem **positivos difíceis** na região onde o teste é difícil (mesmo tamanho, texto parecido). |
| C2 | Equilíbrio na região difícil | Positivos ÷ negativos difíceis **reais** devem ficar ≤ ~2 depois da geração. Acima disso, o atalho "mesmo tamanho + texto parecido ⇒ A" fica barato para o modelo. |
| C3 | Fração global de `match` | ≤ ~0,51 (ADR-0022 item 3b) e ≤ 0,55 (guarda do 05). |
| C4 | Regra e viabilidade técnica | Caminho permitido pelo ADR-0022 ou com emenda viável no prazo; modelo cabe no tier; licença citável. |
| C5 | Prazo | Geração, pré-registro, 2ª conferência cega, reexportação e SFT com sintético cabem antes de 07/12 **sem atrasar o SFT 1**. |
| C6 | Custo de oportunidade | Horas do autor (texto até 07/12, B2 restante, conferência de 40 itens) e GPU (SFT e inferência têm prioridade). |
| C7 | Risco de validade | Novo gerador = novo perfil de erro e de estilo (ADR-0022 item 9); exige nova conferência e IC próprio. |
| C8 | Alternativa melhor para a mesma lacuna | Existe outra fonte com rótulo real que cubra a lacuna com menos risco? |

## Evidência e resultado

| Critério | Evidência (fonte) | Resultado |
|---|---|---|
| C1 | O treino real tem **339 positivos e 737 negativos difíceis** (`autor_b2`, contagem de `treino_pxp.parquet`). Os 1.139 sintéticos são **3,4×** os 339: os positivos difíceis passam de 339 a ~1.478 (×4,4). Os sintéticos têm o mesmo tamanho por construção e mediana de `sim_tok` 0,455 / `sim_car` 0,740 (resultado do lote). A região é **comparável, não idêntica** à da B2 (mesmo tamanho e cosseno ≥ 0,5). | **A lacuna de positivos difíceis já foi coberta pelo lote.** O que agora falta são negativos difíceis, e o ADR-0022 proíbe gerar negativos. |
| C2 | Hoje (sem sintético) 339:737 = **0,46**. Com 1.139 sintéticos: 1.478:737 = **2,0**. No teto de 3.000: 3.339:737 = **4,5**. | 1.139 já está no limite. Mais sintético **reprova**. |
| C3 | 46,7% (sem) → 48,2% (1.139) → 50,5% (3.000). | Passa. Não é o critério que decide. |
| C4 | `kind: "vllm"` com `vllm_config` **existe na tag `v0.5.10`** (`src/ai/dataset_generator/domain/dto/llm.py`; desde a `v0.5.7`), não só na `dev`. Ele sobe um vLLM **dentro do serviço do Generator** num worker com GPU (extra `dataset-generator-gpu`). O caminho que você descreveu ("acho que é um job do Generator na GPU") é o serviço e o endpoint `POST /v1/dataset-generator/`, que o **item 1 do ADR-0022 proíbe**. Exigiria emenda, credenciais de storage (D7) e o dataset-fonte no storage. Gemma 27B em bf16 ocupa ~54 GB só nos pesos: cabe em `h100-x1` (80 GB), não em `h100-half`. **Não verificado:** qual Gemma (2 ou 3), se o vLLM 0.33 do worker o serve, a licença (termos próprios do Gemma, não OSI) e a cota. | **Reprova no prazo:** exige emenda, pré-registro novo e acessos que ainda não existem. |
| C5 | VPN e credenciais previstas para ~03–04/12 (Wallas, "até o fim da semana"). O SFT 1 e a inferência ocupam a GPU em 03–05/12. A geração mais cedo seria em 04–05/12, a conferência sua em 05–06/12 e o SFT com sintético em 06/12 ou depois, com resultados **depois de 07/12**. Sem gerar, o SFT com sintético pode subir em 04–05/12 com os 1.139 atuais. | **Reprova:** a geração atrasa a ablação em ≥ 2 dias e a tira da versão de 07/12. |
| C6 | Gerar exige 40 itens novos de conferência cega (sua), emenda e pré-registro (seus avais), adaptação do executor ao serviço e depuração num serviço nunca usado pelo TCC. Isso compete com o `main.tex` e com a B2 restante. | Reprova. |
| C7 | O lote atual já tem viés de unidade: classe "unidade escrita de outro jeito" 40,8% contra ~8% no real (B1′ 63%). Um gerador novo traz outro perfil, sem conferência própria. O ganho não seria mensurável: o teste de 290 pares só detecta diferenças de ~2,6 a 4,3 pp. | Risco alto para ganho não mensurável. |
| C8 | A **B2 restante** tem 2.401 pares pendentes. Pelas taxas observadas (81% dos rotulados entram no treino; 31,5% são `match`), renderia ~**600 positivos e ~1.300 negativos difíceis reais**, em ~2,3 a 4 h suas. Não exige ADR nem GPU, e o rótulo é seu. Com ~600 pares a mais em cada lado, a razão de C2 cai para ~1,0. | **Alternativa melhor:** ataca exatamente o que falta (negativos difíceis) com rótulo real. |

## Quando cada leitura vale

- **Denominador "40 mil linhas"** (+2,8% das linhas, +6,3% dos positivos): vale para o efeito médio na loss e na fração global de `match`. Por essa leitura, o efeito é pequeno.
- **Denominador "339 positivos difíceis"** (×3,4): vale para a região onde o teste é difícil (os estratos de distância do teste). Por essa leitura, o lote **já mudou muito** a região difícil. É justamente por isso que gerar mais desequilibraria (C2), e é por isso que a ablação com os 1.139 importa.

A conclusão da sessão anterior ("efeito pequeno") só vale para a primeira leitura. Pela segunda, o efeito pode ser grande, para melhor ou para pior. Só a ablação dirá, e mesmo assim com teste de 290 pares e uma semente.

## O que mudaria se a Dharma responder X

| Resposta | Efeito na decisão |
|---|---|
| O Gemma é um endpoint já servido, compatível com OpenAI (`base_url`), chamado do ambiente isolado | C4 melhora: o item 1 não proíbe a biblioteca no ambiente isolado, mas segue exigindo emenda por gerador novo. C2 e C5 continuam reprovando. **Continua NÃO.** |
| A GPU de geração é uma cota separada do treino | C6 melhora na GPU, mas não na sua atenção. C2 e C5 continuam reprovando. **Continua NÃO.** |
| VPN e credenciais em 02/12 | Ganha um dia, mas a conferência e a serialização com o SFT 2 seguem. **Continua NÃO** para 07/12. |
| Depois da entrega (trabalho futuro) | Faz sentido avaliar como substituto de API paga (o dado não sai da Dharma), com emenda, pré-registro e conferência próprios, e de preferência **junto com negativos difíceis reais** (B2) para manter C2. |

## O que o texto do TCC declara

- Foram gerados, filtrados e conferidos **1.139 positivos sintéticos** de treino (ADR-0022): 2ª conferência cega 36/36 mesmo SKU (IC de Wilson do erro [0%; 9,6%]), vazamento residual 0, cortes posteriores declarados e viés de unidade declarado.
- Não se gerou até o teto de 3.000, **por decisão a priori de equilíbrio da região difícil** (critério C2), não por resultado de modelo.
- O efeito do sintético é medido pela ablação (SFT 2 `com_sintetico`). Se a ablação não rodar, o texto diz que o efeito não foi medido.

## Trabalho futuro a registrar (D15)

Geração com modelo de pesos abertos numa GPU da plataforma (Gemma ou outro), pelo serviço do Generator com `kind: "vllm"`. Exige:
- emenda ao ADR-0022 (item 1) e novo pré-registro;
- os mesmos filtros e gates Q1–Q3;
- nova 2ª conferência cega;
- verificação da licença e da citação.

Fica condicionada a haver negativos difíceis reais suficientes para manter C2.
