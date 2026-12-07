> **Aplicado em 2026-12-07, com corte total, por `docs/adr/0023-dispensa-do-adaptador-produto-x-dicionario.md`. Este rascunho (de 2026-12-01) fica só como registro: o item 2 (blocagem de produto × dicionário no texto) e o item 3 (trabalho futuro no texto) foram superados.**

# RASCUNHO — não aplicado. Proposta de 2026-12-01 para o aval do autor.

> Se aprovado, vira `docs/adr/0023-dispensa-do-adaptador-produto-x-dicionario.md`, e as
> sincronizações do fim deste arquivo entram cada uma com seu aval. O número 0023 é o próximo livre
> (0022 é o último; 0017 não existe no repositório).

# ADR-0023: Dispensa do treino do adaptador produto × dicionário neste TCC

**Status:** Proposto (2026-12-01). Emenda o ADR-0013 (item 4, dois adaptadores) e o ADR-0014 (fatia secundária), na forma que o próprio ADR-0013 prevê: "Um treino de adaptador pode ser dispensado só com novo ADR". Não altera os ADRs 0001, 0004, 0019 a 0022.

## Contexto

- O adaptador produto × dicionário (`pxd`) é a fatia **secundária** desde o ADR-0014.
- Ele não tem fonte de pares de treino: depende do D-5, e o Dataset Generator segue suspenso para essa fatia (ADR-0022 só cobre positivos produto × produto).
- Também não tem teste anotado: a pendência A4 (amostragem e 100 pares) não foi feita.
- No código, `exportar --adaptador pxd` levanta `NotImplementedError` e `configs/finetuning_pxd.yaml` não existe.
- A GPU voltou só em 2026-12-01, atrás de VPN. A versão final vai ao orientador em 07/12/2026 e a defesa é até 18/12/2026.
- O caminho crítico (SFT produto × produto, inferência em validação, teste e TAIL, script 06 e texto) ocupa todo o prazo.

## Decisão

1. O TCC **não treina** o adaptador produto × dicionário. Treina só o adaptador produto × produto (fatia principal).
2. A fatia produto × dicionário continua no texto como **análise de blocagem já medida**: recall da blocagem na amostra cega, `tab_recall_blocagem.tex`, gerada pelo script 03. Os baselines só entram se já tiverem saída, nunca com número novo produzido para preencher a lacuna. Sem modelo fine-tuned e sem teste anotado dessa fatia.
3. O adaptador produto × dicionário, a amostragem e anotação do teste dessa fatia (A4) e a fonte dos pares (D-5) passam a **trabalho futuro**.
4. Nenhuma regra de avaliação muda. O harness congelado, o ADR-0004 (nada gerado ou rotulado por LLM em validação ou teste) e o ADR-0013 (duas regras de match por tipo de par) continuam valendo. A regra produto × dicionário segue documentada no protocolo para o trabalho futuro.

## Consequências

- **Ganho:** o prazo e a GPU ficam com o caminho crítico. Nenhum resultado depende de dado sem rótulo.
- **Perda:** o objetivo específico da fatia secundária vira análise de blocagem e trabalho futuro. O texto declara isso como limitação.
- **Sincronizações** (cada uma com aval do autor):
  - spec 003 RF5(b) e o plano de subcomandos ("só o adaptador pxp neste TCC");
  - spec 004 RF2 (avaliação só da fatia principal; recall da blocagem da secundária);
  - `main.tex` (objetivos específicos, metodologia, cronograma e limitações);
  - `CLAUDE.md` (bloco "Duas regras de match por tipo de par": um adaptador treinado);
  - `docs/pendencias_autor.md` (D5 e A4 viram trabalho futuro);
  - comunicar ao orientador (C4).

## Alternativas consideradas

- **Manter o pxd:** exigiria fonte de treino (D-5, ADR novo), anotar 100 pares (A4), escrever a config e rodar um segundo run antes de 07/12. Inviável no prazo.
- **Modelo único com marcador de tipo de par** (ADR-0013, alternativa rejeitada): mudaria a arquitetura do treino a dias da entrega.
