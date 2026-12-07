# Prompt de fechamento da F3 (2026-12-07)

> Uso: colar o bloco abaixo na sessão da F3 (a que fez a Fase B) ou numa sessão nova em `~/TCC`, ramo `feat/blocagem-produto-x-produto`. Preencha `[CONFIRMAÇÃO STEPMATCH]` antes de colar.

---

Você está em ~/TCC (ramo `feat/blocagem-produto-x-produto`). Responda em português do Brasil. Leia `docs/fichas_referencias_2026-12-07.md` (itens 15, O1 e as perguntas P4, P5, P7) e `.claude/skills/verificacao-citacoes/SKILL.md`.

**Regras:** não abra `.env`, `test.py` nem `~/.dharma/`; não faça push; sem nome de projeto, de pessoa ou de empresa em buscas; nenhuma entrada no `.bib` sem fonte primária; um commit local por item, com `git add` arquivo por arquivo e mensagem terminada em `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`. Não toque em `main.tex`.

**Respostas do autor (07/12)**
- P4: a grafia é "Brenno Henrique".
- P5: o artigo da WESAAC é o trabalho da TAIL (o mesmo ao qual o `CLAUDE.md` e os registros se referem).
- P7: [CONFIRMAÇÃO STEPMATCH: escreva "confirmo" e o que o resumo diz, ou "não confirmo", ou "deixe de fora"].

**Itens**
1. **TAIL (grafia).** Em `latex/tcc_artigo/referencias.bib`, trocar `BrennoHenrique` por `Brenno Henrique` na entrada da TAIL (única mudança). Na ficha 15 e na P4, registrar que a grafia vem do autor e do PDF, e que a página da SBC e a Crossref trazem "BrennoHenrique" (provável erro de metadado). Registrar a resposta da P5 na ficha. Commit.
2. **STEPMatch.**
   - Abra https://www.scitepress.org/PublishedPapers/2025/132850 (e o DOI 10.5220/0013285000003929) e leia o resumo e, se o texto estiver acessível, as seções de método e resultados. Registre na ficha O1, **em citação literal curta**, o que o resumo afirma sobre: línguas, dados (notas fiscais?), blocagem, modelo do reranking, fine-tuning, comparação com LLMs e métrica. Confira também os nomes completos dos 5 autores na página.
   - Só o que a página confirmar entra como fato. Se a sua leitura divergir da confirmação do autor acima, **pare e me avise**.
   - Se a confirmação for "confirmo" e a página sustentar: inserir `alves2025stepmatch` no `.bib` (campos verificados; autores como na página) e reescrever, na ficha, a frase da lacuna para a Introdução e as Considerações Finais reconhecendo o trabalho ("não encontramos, nas bases e termos consultados, ..." com a diferença: o que ele usa, o que o nosso usa). Marcar as diferenças só se a leitura as confirmar (modelo, domínio dos dados, LoRA).
   - Se "não confirmo" ou "deixe de fora": não inserir; deixar a ficha com o motivo.
   - Commit.
3. **Fechamento.** `make check` e `make auditar-tcc`: mostre se algum achado de bibliografia mudou (esperado: +1 `referencia-nao-citada` se o STEPMatch entrar). Atualize a linha da F3 em `docs/plano_finalizacao_tcc_2026-12-07.md` (no fim da tabela do registro) dizendo o desfecho do STEPMatch, e faça o commit.

**Entrega:** a lista de commits (hash e arquivos), a frase da lacuna proposta (se houver) e `git status`. Não comece a F4.
