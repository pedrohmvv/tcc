# Nota de 2026-12-07: scripts públicos derivados dos originais congelados

## O que aconteceu

Os registros de congelamento em `configs/congelamento_*.json` guardam o SHA-256 dos scripts e
configs com que cada resultado do TCC foi produzido. O operador da plataforma de treino não
autorizou publicar o código que autentica e conversa com a API dela. Por isso, o repositório
público traz versões **derivadas** de alguns insumos congelados, sem essa camada de comunicação.

Os registros de congelamento **não foram alterados**: eles continuam descrevendo os arquivos
originais, com os quais os resultados foram gerados. Os originais, com os SHA abaixo, estão no
backup privado do autor (`git bundle` e cópia da árvore, feitos em 2026-12-07 antes da derivação).

| Insumo | SHA-256 original (congelado) | SHA-256 do arquivo público |
|---|---|---|
| `scripts/05_finetuning.py` | `7d4f3a92659897df4bd2ea0076799c8a0a7d6e46dcc33050aa67ca4e41f711dc` | `c6998c24e88d31e55841178a5a7a8c6d44ea4dc6dd2b6b96945c95e9af2091b6` |
| `scripts/06_avaliacao_exportacao.py` (registrado em `configs/congelamento_exportacao.json`) | `27eec609b6c4e267390694ba4d717323c834291076b1fbba6dfa3e95770be3a0` | `c6e549e71854a59c5483ddcdac7aa881f9b937efa7b732c3de470add836852dd` |
| `scripts/baseline_llm_luna.py` | `13718b0afa9beceeda0fa213641fc73cc8a946bb7336b437ce39d2fce3751a3b` | `970084875d68cdfe643dec7e63452069884576ae88c6b9c062a9c84956f428af` |
| `configs/finetuning_pxp.yaml` | `51c3aa4b5c7a93ac04ee9879ee188a7409decc5c0208fb231f71175cb87d3edf` | `2d83534ef3fdf9481cd201095bbbe2e57a76effef665dd698dca9bbffd8c22e0` |
| `configs/finetuning_pxp_ablacao_sem_tail.yaml` | `3145edcf2d00a14193acbd269fad16da37b594b802c56e985bb68446bca070ae` | `06fb157d69ab56d7f7b88d7e6ad879fbc2dcf5b87ef094a5680ef984b1c0643c` |

## O que mudou em cada um

- **`05_finetuning.py`:** os trechos que se comunicam com a plataforma (autenticação, transporte,
  formato dos pedidos, acompanhamento, download) saíram para `scripts/_plataforma_privada/`,
  fora do git, e foram movidos **sem alteração de lógica**. O que prepara dados, valida,
  exporta, importa predições, escolhe o limiar e congela ficou como estava. A interface pública
  está em `scripts/plataforma.py`; sem a camada privada, os subcomandos de comunicação falham com
  `NotImplementedError`.
- **`finetuning_pxp.yaml`:** as seções que só a comunicação usa (`plataforma`, `ambiente`,
  `ambiente_opcional` e uma chave de `inferencia`) foram para `configs/_privado/`, também fora do
  git. Os valores dos hiperparâmetros, da LoRA, das sementes, do modelo-base e dos dados são os
  mesmos. Com a camada privada presente, a config carregada é igual à original (verificado em
  2026-12-07).
- **`06_avaliacao_exportacao.py`:** só o texto de um comentário (o original é a versão do commit `560355e` da árvore principal, a registrada em `configs/congelamento_exportacao.json`; o SHA registrado e o do original coincidem, o do arquivo público difere).
- **`finetuning_pxp_ablacao_sem_tail.yaml`:** só um comentário.
- **`baseline_llm_luna.py`:** o esquema de autenticação do gateway passou para a camada privada;
  o resto, inclusive prompt, parâmetros e cálculo do score, é o original. A config
  `configs/baseline_llm_luna.yaml` não é publicada.

## Consequências

- A verificação de congelamento (`verificar_congelamento`) compara o SHA do arquivo em execução
  com o do registro. Ela só roda onde há os dados e os resultados (a máquina do autor), e ali
  roda-se o script original. Quem clonar o repositório público não tem os dados; os testes
  públicos usam cópias temporárias e não dependem desses registros.
- O `hash_config` das predições do adaptador inclui a identidade da biblioteca da plataforma
  quando a camada privada está presente (igual ao original); sem ela, esse campo não entra.
