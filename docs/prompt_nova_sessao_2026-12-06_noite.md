# Prompt para uma nova sessão (2026-12-06, noite)

Cole o bloco abaixo numa sessão nova do Claude Code aberta em `~/TCC`.

---

Você está entrando no meio de um projeto: o TCC "Entity Matching em Produtos de Supermercado com Small Language Models Fine-Tuned" (UFPB, execução individual, 16 semanas). Você não tem memória das sessões anteriores, e eu não vou resumir o que foi feito, porque quero que você descubra lendo o projeto como ele está agora. Esta primeira etapa é **somente leitura e análise**.

**O que eu quero de você:** entender o que o projeto se propôs a fazer, o que já foi feito e o que está pronto, e **inferir em que passo estamos e se falta algo para terminar** (e, se faltar, o quê). Use as decisões do começo do projeto como régua: a proposta de TCC aprovada pelo orientador (a fonte de verdade para objetivos, metodologia e cronograma), os ADRs em `docs/adr/` e as specs em `specs/`. Em seguida confronte isso com o que de fato existe no repositório e nos resultados.

**Por onde começar (leia, sem pressa, antes de concluir):**
1. `CLAUDE.md` e `AGENTS.md` (hub do projeto, restrições e convenções). Em caso de conflito com artefatos antigos do template, esses dois e as specs prevalecem.
2. Sua memória persistente (o índice `MEMORY.md` é carregado sozinho) e os documentos que ela aponta. As entradas mais recentes valem mais que as antigas; o estado de uma entrada pode ter sido superado por outra mais nova, e a data de cada uma diz qual.
3. `docs/pendencias_autor.md` (do fim para o começo, pelas atualizações datadas) e os registros e retomadas mais recentes em `docs/`. Comece pelos de data mais recente e vá voltando só até entender o encadeamento.
4. Os ADRs e as specs, para saber o que foi decidido e o que cada componente deveria entregar.
5. A proposta de TCC aprovada: ache onde ela está no repositório ou no que ele referencia, e use o cronograma e os objetivos dela para medir o que falta.
6. O estado real: `git status` e `git log`, os scripts em `scripts/`, os testes, as configs e registros de congelamento em `configs/`, os resultados em `resultados/` e o texto em `latex/tcc_artigo/main.tex` (inclusive marcadores como `[a definir]`, `[a confirmar]` ou "em execução").

**Como trabalhar:**
- Confira cada afirmação nos arquivos antes de repeti-la. Marque o que é *verificado* (você leu ou rodou), o que é *relato* (está num documento, mas você não reconferiu) e o que é *suposição* sua. Documentos podem estar desatualizados ou se contradizer; quando isso acontecer, diga e use os mais recentes e o código como árbitros.
- Não confie só nos documentos de estado: verifique se o que eles dizem que existe de fato existe e se está consistente (por exemplo, se o texto do TCC reflete os resultados que estão em `resultados/`).
- Se precisar rodar algo para verificar (testes, `make check`), rode, mas nada que gere resultados novos, chame serviços pagos ou use a plataforma de treino.

**Limites até eu autorizar o contrário** (valem em qualquer etapa; detalhes em `CLAUDE.md` e `AGENTS.md`): não faça commit nem push; não use `git add -A`; não treine nem submeta jobs na plataforma Dharma-AI; não chame APIs pagas nem leia credenciais, chaves ou `.env`; não edite scripts 05 e 06, o harness, configs congeladas nem registros de congelamento sem descongelamento e meu aval; não adicione entradas a `referencias.bib` sem verificação em fonte primária; nenhum LLM gera ou rotula o teste ou a validação; não reabra decisão registrada em ADR sem justificativa e um ADR novo; o texto final é só LaTeX, e tabelas e figuras geradas nunca se editam à mão.

**O que entregar nesta primeira etapa:** um relatório curto (uma página, em português), com:
1. O que o projeto se propôs a fazer, em poucas linhas, segundo a proposta e os ADRs.
2. O que está feito e verificado, e o que está só relatado.
3. Sua inferência de onde estamos no cronograma e o que, na sua leitura, ainda falta para encerrar o TCC (execução, texto, validações, entrega), em ordem de importância, cada item com a evidência que o sustenta e quem decide ou executa.
4. Inconsistências, riscos ou lacunas que você achou no caminho.
5. No máximo três perguntas, só para o que você não consegue resolver lendo o projeto.

Não comece a executar nenhum item do que falta. Entregue o relatório e espere.
