# Parecer e simulação de banca

Adaptado de `revisor-pares-br` e de `tcc-abnt` (etapa "simulação de banca") do plugin de origem. Régua de **TCC de graduação**, não de periódico Qualis A: rigor e coerência pesam mais que originalidade.

## 1. Parecer em seis dimensões

Notas de 1 a 5 por dimensão, com **comentário localizado** (seção/tabela) e **uma melhoria concreta** por nota abaixo de 4.

| Dimensão | Peso | Pergunta |
|---|---|---|
| Originalidade e contribuição | 20% | A contribuição está dita, é proporcional e tem evidência? A lacuna é real? |
| Fundamentação teórica | 15% | Referencial adequado, atual, diverso; conceitos definidos? |
| Metodologia | 25% | Apropriada à pergunta, replicável, sem vazamento, com decisões justificadas? |
| Resultados e discussão | 25% | Resultados claros, estatística adequada, interpretação e limites honestos? |
| Estrutura e escrita | 10% | Coerente, claro, ABNT, sem resíduos de proposta? |
| Aderência ao curso | 5% | Cumpre o formato e o escopo exigidos (artigo científico, curso de Ciência de Dados para Negócios)? |

Média ponderada → decisão: ≥ 4,5 aprovar sem ressalvas; 4,0–4,4 ajustes menores; 3,0–3,9 ajustes maiores antes da defesa; abaixo disso, retrabalho. Não inflar: nota alta exige evidência no texto.

Formato do parecer:

```
# Parecer interno: <título>
## Resumo do trabalho (1 parágrafo, nas palavras do revisor)
## Avaliação por dimensão (nota + comentário localizado)
## Pontos fortes (3 a 5)
## Pontos a melhorar (seção/tabela, crítica, sugestão concreta)
## Decisão e checklist para a entrega
```

## 2. Ponto de partida: o parecer do avaliador de 2026-08-15

`docs/parecer/2026-08-15-parecer-avaliador.pdf` fez cinco recomendações; as duas primeiras foram de "maior peso". Conferir se o texto final **responde** a cada uma, e onde:

1. **Justificar o modelo-base** com apoio na literatura: por que este e não outros da mesma escala; por que não modelos de 10B a 30B (quantizados ou MoE) que também rodariam localmente; se a razão for não depender de infraestrutura robusta, **escrever isso**. (Há troca de modelo-base registrada em ADR; o texto precisa contar a história final, com a tabela de critérios consistente.)
2. **Reduzir o risco de vazamento na anotação**: anotador único que conhece o pipeline. Conferir como o texto trata: teste-reteste, kappa, adjudicação, desvio de protocolo, e o que isso limita nas conclusões. Se não houve segundo anotador, dizer e discutir.
3. **Autorizações e propriedade intelectual**: dados e plataforma, abertura do repositório e do teste anotado. Conferir se o texto declara o que foi autorizado e o que será aberto (decisão do autor; não exigir documento escrito, ver `CLAUDE.md`).
4. **Diagrama do pipeline e explicação dos procedimentos pouco usuais** (LoRA, bf16, supervisão distante, negativos difíceis, blocagem): cada um tem explicação mínima ou indicação de onde achar?
5. **Sustentar empiricamente a insuficiência dos métodos clássicos**: a afirmação deve aparecer como hipótese **testada** pelos baselines, com o resultado reportado.

## 3. Simulação de banca

Para cada pergunta, o relatório indica: **onde o texto responde** (seção/tabela), **a resposta curta** (30–60 s, ancorada em tabela ou figura), e o **ponto frágil** (o que a banca pode explorar). Não escrever números aqui de memória: lê-los do texto e das tabelas na hora.

### A. Escolhas de desenho

- Por que Cross-Encoder e não Bi-Encoder? (ADR-0001: Bi-Encoder e híbrido são trabalho futuro.)
- Por que um SLM de ~2B e por que ele? Por que LoRA e bf16, sem quantização no treino?
- Por que rótulo-letra e score pela probabilidade da letra? Que impacto na calibração e no limiar?
- Por que blocagem lexical clássica e não aprendida? Qual o recall da blocagem e o que se perde?

### B. Dados e rótulos

- Quem rotulou o teste? E se o autor conhece o pipeline? Como se mediu a consistência (reteste, kappa) e qual foi o desvio do protocolo?
- Como se garante que o treino não contém pares do teste, nem quase-duplicatas? Há vazamento residual? Quanto?
- Que parte do treino é sintética ou vem de outro domínio? Isso ajuda, atrapalha ou nada muda (ablação)?
- O teste é grande o bastante? Quantos positivos por estrato?

### C. Avaliação

- Por que esta métrica principal (F1 ponderado) e não só F1 da classe positiva? Como lida com o desbalanceamento?
- O limiar foi escolhido onde, com quantos positivos? Foi fixado antes de ver o teste?
- Os baselines são justos (mesmo critério de decisão, limiar ajustado na validação)? E o zero-shot, usa o mesmo enunciado?
- Por que McNemar? Foram feitas várias comparações: como se tratou a multiplicidade?
- A referência externa (LLM maior) entra como baseline de inferência, sem rótulo nem treino: está claro no texto?

### D. Resultados

- Quão grande é o ganho e quão incerto (IC)? O que a diferença permite concluir?
- A ablação sem dados da TAIL deu empate: o que o texto conclui e o que **não** conclui?
- No benchmark exploratório da TAIL o resultado foi pior: o texto o trata como resultado, sem maquiar? O que diz sobre generalização?
- Em que casos o modelo erra (taxonomia de erros)? Isso é limitação do modelo, do rótulo ou da descrição?
- Custo: quanto custa treinar e inferir, e o que a inferência local/quantizada muda para o ALTA?

### E. Contribuição, limites e ética

- O que este trabalho entrega que antes não existia (português, ruído de PDV, dado público)?
- Onde **não** se deve aplicar o resultado?
- Dados públicos e autorizações: o que foi autorizado, o que será aberto?
- Se o curso ou a IES exige declarar o uso de ferramentas de IA na redação ou na análise, onde isso consta? (Pergunta ao autor, ver `SKILL.md`.)

### Como responder em banca

Responder à pergunta feita, apontar a tabela/figura, dizer o limite sem rodeio ("o teste tem poucos positivos; o intervalo é largo; o que posso afirmar é...") e não prometer o que o trabalho não mostrou. Admitir limitação com precisão pesa a favor, não contra.

## 4. Antipadrões do revisor

- Aprovar para ser gentil; reprovar para parecer rigoroso.
- Crítica sem localização ("a metodologia é fraca").
- Sugestão sem alternativa concreta.
- Cobrar o que o escopo vigente excluiu (por exemplo, a fatia cortada).
- Tratar saída limpa do auditor como aprovação.
