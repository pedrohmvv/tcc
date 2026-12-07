# Prompt da F3: referências (2026-12-07)

> Uso: colar o bloco abaixo como primeira mensagem de uma sessão nova do Claude Code aberta em `~/TCC` (ramo `feat/blocagem-produto-x-produto`, árvore limpa). A sessão não vê as anteriores. Precisa de acesso à web (busca e leitura de páginas).

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Esta sessão não vê as anteriores: tudo de que precisa está nos arquivos citados. Eu estarei dormindo até as 08h: trabalhe sem me esperar até o ponto de parada indicado e deixe tudo pronto para eu confirmar em lote.

**Regras da sessão**
- Não abra `.env`, `test.py` nem `~/.dharma/`. Não faça push. Não treine nem chame a plataforma ou API paga.
- **Privacidade nas buscas:** as consultas à web são só sobre literatura e preços públicos. Nunca inclua nome do projeto, meu nome, e-mail, nomes de colegas, empresa nem dados do repositório numa busca ou página consultada.
- **Skill `verificacao-citacoes` é obrigatória.** Nenhuma entrada em `referencias.bib` sem verificação em fonte primária (DBLP, ACL Anthology, ACM DL, VLDB, arXiv, página do venue ou do editor) de: autores completos, ano, título exato, venue, páginas e DOI/URL. Nada de campo completado de memória ou "por padrão". O que não confirmar vira `[VERIFICAR]` na ficha e **fica fora do `.bib`**. Prefira o artigo original ao que o cita.
- **Fase A (esta noite):** só escreva `docs/fichas_referencias_2026-12-07.md` (arquivo novo). **Não edite** `referencias.bib`, `main.tex`, `configs/` nem `scripts/` antes do meu ok. Ao fim da Fase A, faça um commit local só desse arquivo (mensagem terminada em `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`) e **pare**.
- **Fase B (depois do meu ok, de manhã):** só então edite o `.bib` e o YAML de preços, como descrito mais abaixo.
- Leia antes: `docs/plano_finalizacao_tcc_2026-12-07.md` (D21 a D27 e a linha F3), `CLAUDE.md`, `.claude/skills/verificacao-citacoes/SKILL.md`, `.claude/skills/revisao-tcc/referencias/abnt-citacoes-referencias.md` e `banca-e-parecer.md` (recomendações do parecer 1 e 4), e `latex/tcc_artigo/referencias.bib` (15 entradas já auditadas: reuso direto, sem nova verificação).

**O que entregar na Fase A: `docs/fichas_referencias_2026-12-07.md`**

No topo, uma **tabela de confirmação em lote** (uma linha por ficha: chave sugerida, referência curta, estado ✓ verificado ou `[VERIFICAR]`, onde entraria no texto, e uma coluna vazia "ok / descartar" para eu preencher). Depois, uma ficha por item, com: a entrada BibTeX **proposta** (não inserida), as URLs consultadas com data e hora de acesso, os campos verificados e os não verificados, a afirmação do texto que a referência sustenta (uma frase), e o grupo de autores (para controlar a concentração: o auditor já aponta 4 referências de Peeters; o parecer do orientador criticou concentração).

1. **Uma referência por técnica, de 12 a 15 no total (D25).** Lista inicial, **para você podar e confirmar, não para aceitar às cegas**: Transformer; BERT (formulação de cross-encoder para pares); LoRA; ajuste supervisionado de instruções (escolha uma fonte primária); precisão bf16; quantização de 8 e de 4 bits (leia `docs/registro_sessao_inferencia_local_2026-12-06.md` para saber **qual método e ferramenta foram de fato usados** e cite a técnica correspondente, não um palpite); BM25 e TF-IDF para blocagem; levantamento de blocagem em Entity Resolution; teste de McNemar; bootstrap para intervalo de confiança; kappa de Cohen; LLMs e SLMs para Entity Matching (o que já está no `.bib` cobre parte: não duplique); o modelo-base `Qwen/Qwen3.5-2B` (a página do Hugging Face na revision fixada em `configs/finetuning_pxp.yaml` e o relatório técnico, **se existir**; confirme na página, não assuma). Diga o que cortou e por quê. Priorize diversidade de grupos de autores e fontes dos últimos anos quando a técnica for recente.

2. **O artigo da TAIL (D26).** URL: https://sol.sbc.org.br/index.php/wesaac/article/view/45245/45006 . Confira na própria página: título, autores, evento, ano, páginas e identificador. Compare com o PDF local em `invoice-data-normalizer/` (somente leitura, só para detectar diferença de título ou de versão); a fonte da ficha é a página ao vivo. Proponha a entrada `@inproceedings` e o trecho que ela sustenta em Trabalhos Correlatos.

3. **Preços oficiais (D21, D22).** Leia estas duas páginas e registre **exatamente o que mostram**, com data e hora de acesso: https://cloud.google.com/products/compute/pricing/accelerator-optimized?hl=pt-BR (GPU H100) e https://developers.openai.com/pt-BR/api/docs/pricing (preços por token). Para cada modelo ou GPU de que o custo precisa (veja `configs/custo_computacional.yaml`, `docs/custo_computacional_lora_vs_luna_2026-12-06.md` e `configs/baseline_llm_luna.yaml`), registre o valor, a unidade, a moeda e a região, ou **"ausente na página"**. Não infira, não converta e não complete: o valor oficial vale; o que não estiver na página sai (D21). Já houve divergência entre valores colados (0,10 e 0,50) e o texto (1,10 e 6,60) para o Luna: diga qual, se algum, a página sustenta. Atenção: quem me informou que a GPU é da GCP não é fonte primária; se a página não casar com o que a plataforma usa, **sinalize como pergunta**, não conclua. Escreva também as linhas **propostas** para a lista `precos` do YAML (cada uma com `fonte` e `acessado_em`), sem gravar.

4. **Lacuna em português (D27).** Busca dirigida, dos últimos 2 a 3 anos, sobre Entity Matching, product matching e normalização de descrições de produtos de varejo **em português ou no Brasil**, com LLMs e SLMs ou fine-tuning. Inclua o trabalho **AI-PAVE-Br** (nome dado por mim; ache a fonte primária ou diga que não achou) e o artigo da TAIL. Registre cada consulta (texto, data), os resultados relevantes e o que **não** encontrou. A conclusão deve ser **cautelosa**: sugira a frase possível para a Introdução e as Considerações Finais ("não encontramos, nas bases e termos consultados, ...") e nunca "não existe". Se a busca achar trabalho que enfraquece a lacuna, diga com destaque.

Ao fim da Fase A, devolva um resumo curto: quantas fichas, quantas `[VERIFICAR]`, o que não achou, e a lista de perguntas para mim.

**Fase B (só depois de eu confirmar a tabela de lote)**
- Insira em `referencias.bib` **só** as entradas que eu marcar "ok", no formato do arquivo (abntex2-alf; proteja maiúsculas com `{}`, como `{BERT}` e `{LoRA}`). Rode `make auditar-tcc` e mostre se algum achado de bibliografia mudou. **Não** acrescente `\cite` no `main.tex` (é a F4).
- Se eu aprovar os preços, grave as linhas em `configs/custo_computacional.yaml` e regenere a tabela com `uv run python scripts/comparar_inferencia_local_pxp.py --so-tex` (leia o `--help`); mostre o diff de `tab_custo_computacional_pxp.tex`. Nenhum outro número muda.
- `make check` verde e um commit local por item (`.bib`, YAML mais tabela), sem `git add -A`.

**Fora do escopo:** `main.tex`, F4, PUB (as entradas do modelo e do repositório no Hugging Face e no Zenodo só existem depois da publicação).
