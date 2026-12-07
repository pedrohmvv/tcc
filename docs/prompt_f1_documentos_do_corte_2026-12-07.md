# Prompt da F1: documentos do corte de produto × dicionário (2026-12-07)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão nova do Claude Code aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`). A sessão não vê a conversa anterior.

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Esta sessão não vê as anteriores: tudo de que precisa está nos arquivos citados.

**Regras da sessão**
- Não abra `.env`, `test.py` nem `~/.dharma/`. Não faça push. **Não commite**: ao fim, proponha a mensagem e eu decido.
- Só edite os arquivos da lista abaixo, **um por vez, mostrando o diff e esperando o meu aval antes do próximo**. Não toque em `main.tex`, `referencias.bib`, `scripts/`, `tests/` nem `configs/` (são a F2 e a F4).
- Nenhum número de memória; não reabra ADR sem ADR novo (o ADR-0023 é o novo). Marcador pendente nunca fica visível: vira pergunta para mim.
- Comece lendo, nesta ordem: `docs/plano_finalizacao_tcc_2026-12-07.md` (seções 1, 3 e 5, e o "Registro da trilha PUB" no fim), o `CLAUDE.md` (inclusive "Fase final"), o `AGENTS.md`, a memória `f0-concluida-e-publicacao-2026-12-07` e o `docs/rascunho_adr_0023_corte_adaptador_pxd.md`.

**Contexto da decisão (minha, 06/12 à noite, registrada como D04, D05, D14 e D15 do plano)**
A versão final do TCC trata **só de produto × produto**. Produto × dicionário e "um adaptador por tipo de par" **não aparecem no texto**: nem como análise de blocagem, nem como trabalho futuro. Os documentos do repositório continuam como registro histórico datado, mas precisam deixar claro que a decisão vigente é essa. O rascunho do ADR-0023 (de 01/12) **contradiz** a decisão: o item 2 mantém a análise de blocagem de p×d no texto e o item 3 manda o adaptador e a amostragem A4 para "trabalho futuro". O corte agora é **total**.

**O que fazer, nesta ordem**
1. **ADR-0023 novo** (`docs/adr/0023-dispensa-do-adaptador-produto-x-dicionario.md`, formato Nygard: Contexto, Decisão, Consequências, Alternativas). Parta do rascunho, mas reescreva com corte total (D04) e com o estado de hoje: o ADR-0024 e o 0025 já existem, a GPU voltou, o treino e a inferência do adaptador p×p foram concluídos. Status: Aceito (decisão do autor, 07/12; a decisão original é de 06/12). Mostre o texto inteiro. Depois de aprovado, o rascunho em `docs/` vira registro: acrescente uma linha no topo dele dizendo que foi aplicado e por qual arquivo.
2. **Notas datadas, sem reescrever o corpo,** no fim do ADR-0013 (item 4, dois adaptadores) e do ADR-0014 (fatia secundária): "Substituído em parte pelo ADR-0023 em 2026-12-07". Diga se o ADR-0007 (escopo catálogo-dicionário) também precisa de nota; não edite sem o meu aval.
3. **`specs/005-escrita-latex-tcc/requirements.md`**, requisito 1 (estrutura de seções): alinhar ao modelo do orientador. Sem Cronograma e sem Justificativa (D05); Objetivos como subseção da Introdução; Fundamentação Teórica; Metodologia com as 6 subseções atuais mais "Inferência local e quantização"; Resultados e Discussão com Análise Exploratória e Discussão dos Resultados; Considerações Finais com contribuições, limitações e trabalhos futuros; Referências; Apêndices A, B e C (D16 a D18). Confira também o requisito do resumo (150 a 250 palavras, D28) e a ausência de lista de siglas (D31).
4. **Specs 001, 003 e 004:** retirar ou marcar como histórico o que trata de produto × dicionário e de dois adaptadores (por exemplo, spec 003 RF5(b) e o subcomando `--adaptador pxd`; spec 004 RF2, avaliação só da fatia principal; spec 001, a EDA só do PDV e a blocagem só p×p, conforme D13). Mostre cada spec em separado.
5. **`CLAUDE.md`:** o parágrafo "Projeto", o bloco "Duas regras de match por tipo de par" e a frase "fatia secundária" precisam refletir o corte (um adaptador treinado; p×d fora do escopo e registrado no ADR-0023). Mantenha a seção "Fase final" coerente. As ADRs agora **não estão no git** (ficam só no disco): se o `CLAUDE.md` as cita como se estivessem no repositório público, proponha a redação.
6. **`AGENTS.md` §4:** registrar a exceção da D20 e da D22: o comparador `scripts/comparar_inferencia_local_pxp.py` gera `.tex` (inferência local e tabela de custo, esta a partir de um YAML versionado), e remover da lista as tabelas qualitativas que serão eliminadas (cronograma). Não mude nada que dependa do script 02 ou 06 (F2).
7. **`docs/pendencias_autor.md`:** atualizar o que mudou desde 01/12: D5 e A4 (p×d) viram "cortadas pelo ADR-0023"; a rotação da chave do Azure é depois da entrega; entram as pendências novas (confirmação da Dharma antes de publicar, com os 4 pontos do `~/tcc-publicacao/PUBLICAR.md` passo "Pré-condições" item 5; titular da licença, Q2; nota ao orientador). Mantenha a lista única.

**Critério de saída**
- Cada arquivo com o meu aval.
- `grep -rniE 'fatia secundária|adaptador por tipo|dois adaptadores|produto × dicionário|pxd'` nos arquivos editados só encontra menções históricas datadas ou o próprio ADR-0023. Liste o que sobrou e classifique cada achado (histórico ou a corrigir).
- No fim, devolva: a lista dos arquivos alterados, o resultado do grep, o que ficou de fora de propósito e a mensagem de commit sugerida (para eu decidir).

**Fora do escopo desta sessão:** F2 (scripts e tabelas), F3 (referências), PUB (publicação) e F4 (redação). Se algo disso aparecer como dependência, registre como pergunta e siga.
