# Rascunho da nota ao orientador (uma página), 2026-12-07

> Para o autor revisar e enviar com o PDF. Não faz parte do TCC. Fontes: `docs/pendencias_autor.md` (N3, C4), plano de finalização (D30, D33, D40), `main.tex` e tabelas geradas.

---

**Assunto:** TCC, versão completa para leitura (07/12/2026)

Prof. Hilton,

Segue o TCC completo em PDF (52 páginas). O texto trata só de produto × produto: a proposta aprovada previa também o mapeamento a um dicionário canônico, e essa parte saiu do escopo por decisão minha, tomada ao fim do trabalho (um adaptador LoRA treinado, não dois).

**Resultado principal.** No teste anotado manualmente (290 pares), o Cross-Encoder ajustado (Qwen3.5-2B com LoRA) obteve F1 ponderado de 0,846 [0,678; 0,957], acima dos baselines lexicais (0,427 a 0,478) e do modelo-base sem ajuste (0,477). Contra o GPT-6 Luna (0,845) não houve diferença detectável (Δ 0,002 [−0,041; 0,045]), o que o texto não apresenta como equivalência. A ablação sem os dados da TAIL e o conjunto externo da TAIL (exploratório) não confirmaram o que eu esperava, e estão relatados assim.

**Mudanças em relação à proposta.** O modelo-base passou de LLaMA 3.2 3B para Qwen3.5-2B; a supervisão distante para o treino foi medida e abandonada (precisão de 3,1%); entraram uma inferência local com quantização, um baseline externo (GPT-6 Luna) e uma análise dos 18 erros do modelo.

**Pontos em que preciso do seu aval (pendência C4).**
1. O desvio do reteste: foi feito 39 minutos depois da primeira passada, e não após sete dias (κ de 0,812 em três classes e 0,896 binário), por falta de prazo. O texto declara o limite.
2. O protocolo de anotação e a decisão de usar um único anotador (eu), com adjudicação feita por mim.
3. A partição por componente conexo (corte 0,7) e o vazamento residual de 28,4% no pool de validação.

**Perguntas.**
- O curso exige declaração de uso de ferramentas de IA no texto? Hoje o PDF não traz uma.
- O adaptador está publicado no Hugging Face e o código e os textos, no GitHub (os links estão na seção de Reprodutibilidade do TCC). Há alguma objeção de patente ou de registro sobre o que já está publicado?
- Sobre o depósito: quais são os elementos que faltam (folha de aprovação e ficha catalográfica) e quando?

Aguardo as correções até 11/12, conforme combinado.

Pedro
