# Fichas de referências, preços e lacuna (F3, Fase A), 2026-12-07

> Nada aqui foi para `referencias.bib`, `main.tex`, `configs/` ou `scripts/`. As entradas BibTeX são **propostas**.
> Acessos feitos em 2026-12-07, entre **10h30 e 10h50 (UTC-3)**, só com consultas de literatura e preços públicos (sem nome de projeto, de pessoa ou de empresa em nenhuma busca).

## Como a verificação foi feita (e o que não foi possível)

- Várias páginas de editora bloqueiam leitura automática: ACM DL (403), SAGE (403), Springer (login), CVF openaccess (403), OpenReview (desafio de navegador), Project Euclid (vazio), DBLP (resposta 202, sem corpo). **Nesses casos usei a API pública da Crossref** (`api.crossref.org/works/<DOI>`), que devolve o registro depositado pela própria editora. Ela é registro primário do DOI, mas **não é a página do venue**: cada ficha diz qual fonte sustentou cada campo.
- Campo que nenhuma fonte lida mostrou ficou **fora do BibTeX** e está listado como não verificado.
- Os DOIs só entram quando a fonte lida os mostra.

## Tabela de confirmação em lote

Preencher a última coluna com `ok` ou `descartar`. "Grupo" é o grupo de autores (controle de concentração).

| # | Chave sugerida | Referência curta | Estado | Onde entra no texto | Grupo | ok / descartar |
|---|---|---|---|---|---|---|
| 1 | `vaswani2017` | Vaswani et al. (2017, NeurIPS), Transformer | ✓ (sem páginas: o editor não as informa) | Fundamentação, técnicas | Google | |
| 2 | `devlin2019` | Devlin et al. (2019, NAACL), BERT e cross-encoder | ✓ | Fundamentação, técnicas | Google | |
| 3 | `hu2022` | Hu et al. (2022, ICLR), LoRA | ✓ (sem páginas) | Fundamentação; Metodologia (treino) | Microsoft | |
| 4 | `wei2022` | Wei et al. (2022, ICLR), FLAN, ajuste por instruções | ✓ (sem páginas) | Fundamentação; Metodologia (SFT) | Google | |
| 5 | `kalamkar2019` | Kalamkar et al. (2019, arXiv), bfloat16 | ✓ como preprint (sem venue) | Metodologia (bf16) | Intel et al. | |
| 6 | `jacob2018` | Jacob et al. (2018, CVPR), quantização afim | ✓ via Crossref (IEEE) | Metodologia e Resultados (M8, M4) | Google | |
| 7 | `robertson2009` | Robertson e Zaragoza (2009), BM25 | ✓ via página Emerald e Crossref | Metodologia (blocagem) | Microsoft/Yahoo | |
| 8 | `papadakis2020` | Papadakis et al. (2020, ACM CSUR), blocagem | ✓ via Crossref (título: ver ficha) | Fundamentação; Metodologia (blocagem) | Atenas | |
| 9 | `mcnemar1947` | McNemar (1947, Psychometrika) | ✓ via Crossref | Métricas de avaliação | autor único | |
| 10 | `efron1979` | Efron (1979, Ann. Statist.), bootstrap | ✓ via Crossref | Métricas de avaliação | autor único | |
| 11 | `cohen1960` | Cohen (1960, EPM), kappa | ✓ via Crossref | Metodologia (anotação) | autor único | |
| 12 | `narayan2022` | Narayan et al. (2022, PVLDB), LLMs em tarefas de dados | ✓ (lista de autores diverge do arXiv: ver ficha) | Trabalhos correlatos | Stanford | |
| 13 | `wang2025` | Wang et al. (2025, COLING), LLMs para EM | ✓ (sem DOI) | Trabalhos correlatos | CAS/China | |
| 14 | `qwen2026` | Qwen Team (2026), blog do Qwen3.5 | ✓ só o bloco do model card; **blog não aberto**; sem relatório técnico | Metodologia (modelo-base) | Qwen | |
| 15 | `lira2026tail` | Lira et al. (2026, WESAAC), TAIL | ✓ | Trabalhos correlatos; Introdução (lacuna) | UFPB | |
| 16 | `alves2025stepmatch` | Alves et al. (2025, ICEIS), STEPMatch | ✓ página e PDF lidos em 2026-12-07; **inserido no `.bib`** | Trabalhos correlatos; Introdução (lacuna) | IFPB/UFCG | ok (autor, 2026-12-07) |
| O2 | `donato2026` | Donato et al. (2026, SBBD), LLM como suporte a EM | ✓ campos via Crossref; domínio dos dados não verificado | Trabalhos correlatos (opcional) | IFPB/UFCG | |

Contagem para D25: **14 de técnica ou correlatos (1 a 14) mais a TAIL (15)**. O D25 pede 12 a 15 por técnica; os itens 1 a 14 cabem na faixa. O STEPMatch (ficha 16) entrou em 2026-12-07 por decisão do autor; o O2 (SBBD 2026) ficou de fora. **`[VERIFICAR]` que impedem entrada no `.bib`: nenhum**; as restrições estão nas fichas (campos omitidos de propósito).

**Concentração.** As 15 entradas já no `.bib` incluem 5 do grupo Peeters/Bizer (2021, 2022, 2023, 2024, 2025). Nenhuma das 15 novas é desse grupo. As novas têm 4 do Google (Vaswani, Devlin, Wei, Jacob) e nenhum outro grupo com mais de 1. Se quiser reduzir isso, o corte mais barato é o item 4 ou o 6.

### O que cortei e por quê

- **TF-IDF (Spärck Jones, 1972):** não verificado em fonte primária nesta noite; Robertson e Zaragoza (BM25) já cobre a blocagem lexical. Se quiser, entra numa rodada própria.
- **Dettmers et al. (LLM.int8, QLoRA):** o registro de inferência local mostra que a quantização usada foi **afim, só dos pesos, MLX, grupos de 64, sem calibração** (§3.5 do registro de 2026-12-06). LLM.int8 e QLoRA (NF4) são outros métodos; citá-los seria palpite. Por isso Jacob et al. (esquema afim).
- **GPTQ/AWQ:** declarados não testados no mesmo registro.
- **Ouyang et al. (InstructGPT):** escolhi uma só fonte de ajuste por instruções (Wei et al.), como pediu o D25.
- **Dietterich (1998), testes estatísticos:** McNemar original basta; Dietterich fica como opção futura.
- **Relatório técnico do Qwen3 (arXiv 2505.09388):** o model card do Qwen3.5-2B na revisão fixada **não o cita** e não aponta nenhum relatório técnico. Não assumi.
- **SLMs em geral:** não achei, nesta rodada, fonte primária que eu pudesse verificar para a expressão "small language model" como categoria; fica como pergunta (P6).

---

## Fichas

### 1. `vaswani2017`, Transformer

```bibtex
@inproceedings{vaswani2017,
    author    = {Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and Jones, Llion and Gomez, Aidan N. and Kaiser, {\L}ukasz and Polosukhin, Illia},
    title     = {Attention Is All You Need},
    booktitle = {Advances in Neural Information Processing Systems},
    volume    = {30},
    publisher = {Curran Associates, Inc.},
    year      = {2017},
    url       = {https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html},
}
```
- **URLs:** https://proceedings.neurips.cc/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html; https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Bibtex.bib; https://arxiv.org/abs/1706.03762. Acesso 2026-12-07, ~10h35 a 10h42.
- **Verificado:** 8 autores e ordem, título (a página dos anais grafa "Attention is All you Need"), volume 30, editora Curran Associates e editores (arquivo BibTeX dos anais), ano 2017.
- **Não verificado (omitido):** páginas (o BibTeX dos anais traz `pages = {}` vazio) e DOI (o arXiv tem DOI próprio de preprint, não do venue).
- **Sustenta:** "O Transformer substitui recorrência por atenção e é a base dos modelos de linguagem usados aqui."
- **Grupo:** Google.

### 2. `devlin2019`, BERT

```bibtex
@inproceedings{devlin2019,
    author    = {Devlin, Jacob and Chang, Ming-Wei and Lee, Kenton and Toutanova, Kristina},
    title     = {{BERT}: Pre-training of Deep Bidirectional Transformers for Language Understanding},
    booktitle = {Proceedings of the 2019 Conference of the North {A}merican Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long and Short Papers)},
    pages     = {4171--4186},
    publisher = {Association for Computational Linguistics},
    address   = {Minneapolis, Minnesota},
    year      = {2019},
    doi       = {10.18653/v1/N19-1423},
    url       = {https://aclanthology.org/N19-1423/},
}
```
- **URL:** https://aclanthology.org/N19-1423/ (2026-12-07, ~10h35). **Verificado:** todos os campos acima.
- **Sustenta:** "O BERT concatena os dois textos de um par em uma única entrada, o que dá a formulação de cross-encoder para pares."
  Cautela: o artigo trata de pares de sentenças; a aplicação a EM vem de Li et al. (2020) e Brunner e Stockinger (2020), já no `.bib`.
- **Grupo:** Google.

### 3. `hu2022`, LoRA

```bibtex
@inproceedings{hu2022,
    author    = {Hu, Edward J. and Shen, Yelong and Wallis, Phillip and Allen-Zhu, Zeyuan and Li, Yuanzhi and Wang, Shean and Wang, Lu and Chen, Weizhu},
    title     = {{LoRA}: Low-Rank Adaptation of Large Language Models},
    booktitle = {International Conference on Learning Representations},
    year      = {2022},
    url       = {https://iclr.cc/virtual/2022/poster/6319},
}
```
- **URLs:** https://arxiv.org/abs/2106.09685 (autores e título); https://iclr.cc/virtual/2022/poster/6319 (listagem do ICLR 2022, título "ICLR Poster LoRA: ...", autor Edward Hu). OpenReview bloqueado por desafio de navegador. Acesso ~10h40 a 10h44.
- **Verificado:** autores, título, ICLR 2022. **Não verificado (omitido):** páginas e DOI de venue (o ICLR não tem anais com páginas).
- **Sustenta:** "A LoRA congela os pesos do modelo e treina matrizes de posto baixo, o que reduz os parâmetros treináveis."
- **Grupo:** Microsoft.

### 4. `wei2022`, ajuste por instruções (FLAN)

```bibtex
@inproceedings{wei2022,
    author    = {Wei, Jason and Bosma, Maarten and Zhao, Vincent Y. and Guu, Kelvin and Yu, Adams Wei and Lester, Brian and Du, Nan and Dai, Andrew M. and Le, Quoc V.},
    title     = {Finetuned Language Models Are Zero-Shot Learners},
    booktitle = {International Conference on Learning Representations},
    year      = {2022},
    url       = {https://iclr.cc/virtual/2022/poster/6254},
}
```
- **URLs:** https://arxiv.org/abs/2109.01652 (autores, título); https://iclr.cc/virtual/2022/poster/6254 (título "ICLR Poster Finetuned Language Models are Zero-Shot Learners", autor Jason Wei). Acesso ~10h40 a 10h44.
- **Verificado:** autores, título, ICLR 2022. **Omitido:** páginas e DOI. Há também uma listagem como oral (iclr.cc/virtual/2022/oral/6255), vista só em resultado de busca; o formato do evento não afeta a referência.
- **Sustenta:** "Ajustar um modelo de linguagem com exemplos em forma de instrução (ajuste supervisionado) melhora o desempenho em tarefas novas."
  Cautela: o artigo trata de instruções em linguagem natural; o nosso SFT usa um rótulo-letra. Escrever a frase sem estender o resultado de Wei et al. ao nosso formato.
- **Grupo:** Google.

### 5. `kalamkar2019`, bfloat16

```bibtex
@misc{kalamkar2019,
    author        = {Kalamkar, Dhiraj and Mudigere, Dheevatsa and Mellempudi, Naveen and Das, Dipankar and Banerjee, Kunal and Avancha, Sasikanth and Vooturi, Dharma Teja and Jammalamadaka, Nataraj and Huang, Jianyu and Yuen, Hector and Yang, Jiyan and Park, Jongsoo and Heinecke, Alexander and Georganas, Evangelos and Srinivasan, Sudarshan and Kundu, Abhisek and Smelyanskiy, Misha and Kaul, Bharat and Dubey, Pradeep},
    title         = {A Study of {BFLOAT16} for Deep Learning Training},
    year          = {2019},
    eprint        = {1905.12322},
    archivePrefix = {arXiv},
    url           = {https://arxiv.org/abs/1905.12322},
}
```
- **URL:** https://arxiv.org/abs/1905.12322 (~10h30). **Verificado:** 19 autores e ordem, título, ano (submissão 2019), arXiv id. **Sem venue** na página.
- **Sustenta:** "O formato bfloat16 mantém a faixa dinâmica do ponto flutuante de 32 bits com menos bits de mantissa e foi estudado para treino." (usado no treino e na inferência em bf16)
- **Grupo:** Intel e colaboradores.

### 6. `jacob2018`, quantização afim

```bibtex
@inproceedings{jacob2018,
    author    = {Jacob, Benoit and Kligys, Skirmantas and Chen, Bo and Zhu, Menglong and Tang, Matthew and Howard, Andrew and Adam, Hartwig and Kalenichenko, Dmitry},
    title     = {Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference},
    booktitle = {2018 IEEE/CVF Conference on Computer Vision and Pattern Recognition},
    pages     = {2704--2713},
    publisher = {IEEE},
    year      = {2018},
    doi       = {10.1109/CVPR.2018.00286},
}
```
- **URLs:** https://api.crossref.org/works/10.1109/CVPR.2018.00286 (~10h37); https://arxiv.org/abs/1712.05877 (autores, título). A página do CVF deu 403.
- **Verificado:** 8 autores, título, anais, páginas 2704-2713, ano, editora IEEE, DOI (Crossref, registro do editor). **Não verificado:** local da conferência.
- **Por que esta e não QLoRA ou LLM.int8:** o registro de 2026-12-06 diz quantização afim (escala e viés por grupo), só dos pesos. Cautela de redação: Jacob et al. trata de inteiros em pesos **e** ativações; o nosso é só pesos. Citar apenas para o esquema afim, e dizer no texto que o nosso é *weight-only*.
- **Sustenta:** "Quantização afim mapeia valores reais a inteiros por escala e deslocamento."
- **Grupo:** Google.

### 7. `robertson2009`, BM25

```bibtex
@article{robertson2009,
    author  = {Robertson, Stephen and Zaragoza, Hugo},
    title   = {The Probabilistic Relevance Framework: {BM25} and Beyond},
    journal = {Foundations and Trends in Information Retrieval},
    volume  = {4},
    number  = {1--2},
    pages   = {1--174},
    year    = {2009},
    doi     = {10.1561/1500000019},
}
```
- **URLs:** https://doi.org/10.1561/1500000019 (redireciona à página Emerald, lida até o resumo; paywall); Crossref do mesmo DOI. ~10h32 e 10h37.
- **Verificado:** autores, título, periódico, volume 4, número 1-2, páginas 1-174, 2009 (publicado em 2009-09-17; a página mostra também copyright 2010), DOI. **Editora omitida:** a página mostra Emerald, e a Crossref também; o periódico é historicamente da now Publishers, mas isso não apareceu na fonte, então não escrevi.
- **Correção importante:** o prompt dizia "3(4)"; a fonte mostra **volume 4, número 1-2**.
- **Sustenta:** "O BM25 pontua a similaridade lexical entre consulta e documento com ponderação de frequência e comprimento, usada aqui na blocagem."
- **Grupo:** Microsoft Research e Yahoo Research.

### 8. `papadakis2020`, levantamento de blocagem

```bibtex
@article{papadakis2020,
    author  = {Papadakis, George and Skoutas, Dimitrios and Thanos, Emmanouil and Palpanas, Themis},
    title   = {Blocking and Filtering Techniques for Entity Resolution: A Survey},
    journal = {ACM Computing Surveys},
    volume  = {53},
    number  = {2},
    pages   = {1--42},
    year    = {2020},
    doi     = {10.1145/3377455},
}
```
- **URL:** https://api.crossref.org/works/10.1145/3377455 (~10h37); a página da ACM DL deu 403.
- **Verificado (Crossref):** 4 autores e ordem, periódico, volume 53, número 2, páginas 1-42, publicado 2020-03-20, DOI. **Divergência:** o título depositado é "Blocking and Filtering Techniques for Entity Resolution" com subtítulo "A Survey"; usei os dois juntos, como é citado correntemente. **Não verificado:** o número do artigo (31, de memória) **não apareceu na Crossref**, então o BibTeX proposto **não traz `articleno`**.
- **Sustenta:** "Blocagem e filtragem reduzem o número de comparações entre registros antes do matching."
- **Grupo:** Univ. de Atenas e Univ. de Paris Cité (Palpanas).

### 9. `mcnemar1947`

```bibtex
@article{mcnemar1947,
    author  = {McNemar, Quinn},
    title   = {Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages},
    journal = {Psychometrika},
    volume  = {12},
    number  = {2},
    pages   = {153--157},
    year    = {1947},
    doi     = {10.1007/BF02295996},
}
```
- **URL:** https://api.crossref.org/works/10.1007/BF02295996 (~10h37); a página do Springer redirecionou a login. **Verificado (Crossref):** autor, título, periódico, volume, número, páginas, data 1947-06, DOI. (A Crossref lista como "editora" a Cambridge University Press por depósito; omiti o campo.)
- **Sustenta:** "O teste de McNemar compara dois classificadores nos mesmos pares pela contagem das discordâncias."
- **Grupo:** autor único (estatística clássica).

### 10. `efron1979`, bootstrap

```bibtex
@article{efron1979,
    author  = {Efron, B.},
    title   = {Bootstrap Methods: Another Look at the Jackknife},
    journal = {The Annals of Statistics},
    volume  = {7},
    number  = {1},
    pages   = {1--26},
    year    = {1979},
    doi     = {10.1214/aos/1176344552},
}
```
- **URL:** https://api.crossref.org/works/10.1214/aos/1176344552 (~10h37); a página do Project Euclid veio vazia. **Verificado (Crossref):** todos os campos acima. O nome do autor consta como "B. Efron" no registro.
- **Sustenta:** "O bootstrap reamostra os dados com reposição para estimar a incerteza de uma estatística e obter intervalos de confiança."
- **Grupo:** autor único.

### 11. `cohen1960`, kappa

```bibtex
@article{cohen1960,
    author  = {Cohen, Jacob},
    title   = {A Coefficient of Agreement for Nominal Scales},
    journal = {Educational and Psychological Measurement},
    volume  = {20},
    number  = {1},
    pages   = {37--46},
    year    = {1960},
    doi     = {10.1177/001316446002000104},
}
```
- **URL:** https://api.crossref.org/works/10.1177/001316446002000104 (~10h37); a página da SAGE deu 403. **Verificado (Crossref):** todos os campos acima.
- **Sustenta:** "O kappa de Cohen mede a concordância entre dois anotadores corrigida pela concordância esperada ao acaso."
- **Grupo:** autor único.

### 12. `narayan2022`, LLMs em tarefas de dados

```bibtex
@article{narayan2022,
    author  = {Narayan, Avanika and Chami, Ines and Orr, Laurel and R{\'e}, Christopher},
    title   = {Can Foundation Models Wrangle Your Data?},
    journal = {Proceedings of the VLDB Endowment},
    volume  = {16},
    number  = {4},
    pages   = {738--746},
    year    = {2022},
    doi     = {10.14778/3574245.3574258},
}
```
- **URLs:** https://vldb.org/pvldb/volumes/16/paper/Can%20Foundation%20Models%20Wrangle%20Your%20Data%EF%BC%9F (autores e volume 16, nº 4, ~10h42); Crossref do DOI (páginas 738-746, data 2022-12, ~10h37); https://arxiv.org/abs/2205.09911.
- **Divergência a decidir:** a página do PVLDB e a Crossref listam **4 autores**; o arXiv lista **5** (inclui Simran Arora). Segui o venue (4). O ano consta 2022 (Crossref e PVLDB); alguns agregadores dizem 2023, **não usar**.
- **Sustenta:** "Modelos de linguagem de uso geral resolvem, por prompt, tarefas de integração de dados, entre elas o Entity Matching."
- **Grupo:** Stanford (Ré).

### 13. `wang2025`, LLMs para EM

```bibtex
@inproceedings{wang2025,
    author    = {Wang, Tianshu and Chen, Xiaoyang and Lin, Hongyu and Chen, Xuanang and Han, Xianpei and Sun, Le and Wang, Hao and Zeng, Zhenyu},
    title     = {Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching},
    booktitle = {Proceedings of the 31st International Conference on Computational Linguistics},
    pages     = {96--109},
    publisher = {Association for Computational Linguistics},
    year      = {2025},
    url       = {https://aclanthology.org/2025.coling-main.8/},
}
```
- **URLs:** https://aclanthology.org/2025.coling-main.8.xml (autores, páginas 96-109, ano 2025-01, editora ACL, URL; ~10h42); resultado de busca confirma "COLING 2025 proceedings" e arXiv 2405.16884.
- **Não verificado:** o nome completo dos anais ("31st International Conference on Computational Linguistics") **não apareceu** no XML lido; é o nome oficial do COLING 2025 por conhecimento prévio. **Se não quiser risco, trocar o booktitle por "Proceedings of COLING 2025" e adiar a conferência ao ok.** Também **não verificado:** cidade, DOI.
- **Sustenta:** "Estudos recentes comparam estratégias de uso de LLMs para EM (pareada, comparação e seleção) em vários conjuntos."
- **Grupo:** Instituto de Software da Academia Chinesa de Ciências e colaboradores.

### 14. `qwen2026`, modelo-base

```bibtex
@misc{qwen2026,
    author = {{Qwen Team}},
    title  = {{Qwen3.5}: Towards Native Multimodal Agents},
    year   = {2026},
    month  = feb,
    url    = {https://qwen.ai/blog?id=qwen3.5},
}
```
- **URLs:** https://huggingface.co/Qwen/Qwen3.5-2B/blob/15852e8c16360a2fea060d615a32b45270f8a8fc/README.md e a árvore da mesma revisão (HTTP 200; ~10h35).
- **Verificado no model card da revisão fixada:** existe; licença apache-2.0; "2B" parâmetros; **sem relatório técnico nem arXiv**; o bloco de citação é exatamente o `@misc` acima. **Não verificado:** a página do blog (`qwen.ai/blog?id=qwen3.5`) **não foi aberta**; só o URL e o título vêm do card. Data do commit: o fetch mostrou só "9 months ago", sem data absoluta (já temos a revision `15852e8c…` no YAML).
- **Sustenta:** "O modelo-base é o Qwen3.5-2B (licença Apache 2.0), na revisão `15852e8c…`." Para o modelo no Hugging Face (PUB) a entrada própria vem depois.
- **Grupo:** Qwen (Alibaba).

### 15. `lira2026tail`, artigo da TAIL (D26)

```bibtex
@inproceedings{lira2026tail,
    author    = {Lira, Humberto Nunes de and Duarte, R{\^o}mulo Henrique Nascimento and Silva, Beatriz Almeida de Souza and Costa, Brenno Henrique Alves da Silva and Butcher, Lucas Rabay and Cavalcanti Filho, Fernando d'{\'A}vila Lins Bezerra and Jer{\^o}nimo Filho, Adriano Dias},
    title     = {Zero-Shot Product Title Normalization with {LLMs}: A Multi-Model Evaluation},
    booktitle = {Anais do XX Workshop-Escola de Sistemas de Agentes, seus Ambientes e Aplica{\c{c}}{\~o}es (WESAAC)},
    pages     = {336--347},
    publisher = {Sociedade Brasileira de Computa{\c{c}}{\~a}o},
    address   = {Porto Alegre},
    year      = {2026},
    doi       = {10.5753/wesaac.2026.32092},
    url       = {https://sol.sbc.org.br/index.php/wesaac/article/view/45245},
}
```
- **URLs:** a URL dada (`.../view/45245/45006`) abre só o visualizador do PDF (título e links); **a página do artigo** é https://sol.sbc.org.br/index.php/wesaac/article/view/45245 (HTTP 200), de onde vêm os campos. Crossref do DOI confere (autores, título, anais, páginas 336-347, data 2026-10-19, editora SBC). ~10h30 a 10h37.
- **Verificado:** título, 7 autores e ordem, evento (WESAAC, 20ª edição, Cuiabá/MT), ano 2026, páginas 336-347, ISSN 2326-5434, DOI, publicação em 19/10/2026. **Grafia (P4, resolvida em 2026-12-07):** a grafia vem do autor e do PDF local: "Brenno Henrique". A página da SBC e a Crossref trazem "BrennoHenrique" (sem espaço), provável erro de metadado; o `.bib` usa "Brenno Henrique".
- **PDF local** (`invoice-data-normalizer/TAIL - Title Attribute Inference Layer.pdf`, 12 páginas, somente leitura): o texto extraído traz o **mesmo título** e os mesmos primeiros autores (Humberto Nunes de Lira, Rômulo Henrique Nascimento Duarte, Beatriz Almeida de Souza Silva, Brenno Henrique Alves...). Diferença de versão não detectada no que li (só o início do texto); a fonte da ficha é a página.
- **Atenção (nota para o texto):** a página e o agente descrevem o conteúdo como: pipeline zero-shot de LLM para atributos de títulos; avaliação em 1.200 pares de um catálogo brasileiro de e-commerce; F1 de matching de 0,44 a 0,78 por modelo; só o melhor supera o TF-IDF (+18,7 pontos, IC95% [+1,1; +37,3]). **Isso é um descritivo de e-commerce (Mercado Livre, segundo o agente que leu o texto)**, o que difere do papel que o `CLAUDE.md` dá à "TAIL" nos dados exploratórios do TCC (30 positivos, outro domínio). **P5 (resolvida em 2026-12-07, resposta do autor): sim, o artigo da WESAAC é o trabalho da TAIL a que o `CLAUDE.md` e os registros se referem.** Os 30 positivos usados como teste exploratório no TCC são o recorte do TCC sobre esse trabalho; a descrição do artigo (e-commerce, 1.200 pares) vale para o artigo, e o texto do TCC deve separar as duas coisas.
- **Sustenta (Trabalhos Correlatos):** "A TAIL avalia LLMs zero-shot para normalizar títulos de produtos em português e reporta F1 de matching de 0,44 a 0,78, sem fine-tuning."
- **Grupo:** UFPB e UNIPÊ (**mesma instituição do autor e do orientador**; declarar autoria/vínculo no texto).

---

## Fichas complementares (16 incluída; O2 não aproveitada)

### 16. `alves2025stepmatch`, STEPMatch (ex-O1; confirmado pelo autor em 2026-12-07, lido o PDF completo)

```bibtex
@inproceedings{alves2025stepmatch,
    author    = {Alves, Andre Luiz Firmino and Baptista, Cl{\'a}udio de Souza and Diniz, Jos{\'e} Itallo Martins Silva and Mendes, Francisco Igor de Lima and Cunha, Mateus Queiroz},
    title     = {An Approach for Product Record Linkage Using Cross-Lingual Learning and Large Language Models},
    booktitle = {Proceedings of the 27th International Conference on Enterprise Information Systems},
    pages     = {63--74},
    publisher = {SCITEPRESS},
    year      = {2025},
    doi       = {10.5220/0013285000003929},
    note      = {Acesso em: 7 dez. 2026},
}
```
- **URLs lidas (2026-12-07, ~12h45 a 12h50):** https://www.scitepress.org/PublishedPapers/2025/132850 (página, HTTP 200) e https://www.scitepress.org/publishedPapers/2025/132850/pdf/index.html (PDF completo, HTTP 200, **sem login**, CC BY-NC-ND 4.0). O DOI 10.5220/0013285000003929 confere na página e no PDF.
- **Campos verificados na página:** título; anais ("Proceedings of the 27th International Conference on Enterprise Information Systems - Volume 1: ICEIS", ISBN 978-989-758-749-8); páginas 63-74; ano 2025; editora SciTePress (organização INSTICC); DOI; e a lista de autores **como a página a traz**: Andre Luiz Firmino Alves, Cláudio Baptista, José Itallo Martins Silva Diniz, Francisco Igor de Lima Mendes, Mateus Cunha. O BibTeX segue a página, como pedido.
- **Divergência de nomes (PDF x página):** o PDF traz "Cláudio de Souza Baptista" e "Mateus Queiroz Cunha"; as afiliações são o Instituto Federal da Paraíba (1º autor) e a UFCG (demais). **Resolvido em 2026-12-07 (decisão do autor):** o `.bib` e o BibTeX acima passam a usar os nomes do PDF ("Cláudio de Souza Baptista" e "Mateus Queiroz Cunha"); a página da editora traz as formas curtas.
- **Omitido do BibTeX:** o nome da cidade/local da conferência (não aparece na página nem no PDF lidos).

**O que o artigo afirma (citações literais curtas, em inglês, do PDF) e como isso confere com o relato do autor**

| Tema | O que o texto diz | Confere? |
|---|---|---|
| Domínio e tarefa | "product matching problems related to short and varied product descriptions in commercial data, such as those found in electronic invoices" | Sim |
| Português, poucos recursos | "the limited availability of annotated data in low-resource languages, such as Portuguese" | Sim |
| Transferência entre línguas | "transfer knowledge from annotated corpora in other languages to contexts with limited annotations" | Sim |
| Crítica ao trabalho só de pares | "much of the research has been limited to pairwise product matching, neglecting record linkage approaches" | Sim |
| Métodos comparados | "An Analysis of Lexical, Semantic, and Hybrid Methods for Searching Products with Short Descriptions" (BM25, SBERT e fusão RRF) | Sim |
| Origem dos dados de treino | Fonte em inglês: corpus WDC Products. Alvo: "Brazilian Portuguese ... Electronic Fiscal Invoices (NFe-BR) issued in a Brazilian state", coletado de maio a julho de 2023, cerca de 6,6 milhões de registros | **Sim: dados do Brasil, de uma nota fiscal estadual** |
| Rótulos | "Positive pairs were formed by grouping products with identical GTINs." Negativos: "We employed the BM25 algorithm via ElasticSearch for negative pairs", razão 1:5. O texto **não descreve anotação manual** (0 ocorrências de "manual") | Rótulos derivados do GTIN |
| Blocagem | Etapa 1: "Standard Blocking (SB) is a hash-based strategy", chave = identificador do produto (GTIN). **BM25, SBERT e RRF entram na etapa 3, como recuperação de candidatos**, não como blocagem | **Diverge do relato: BM25/SBERT são recuperação na etapa 3; a blocagem é por identificador** |
| Modelo do reranking | "we trained a model from the BERT family, specifically the BERT-Multilingual"; saída por softmax e limiar 0,5 | Sim: BERT multilíngue (encoder), ajustado |
| LoRA e modelo generativo | 0 ocorrências de "LoRA", "adapter", "generative", "GPT" ou "Llama". O texto chama de "LLM" o BERT. A seção 3.2 diz "several LLMs are evaluated, including both monolingual and multilingual models", mas **só os resultados do BERT-Multilingual são mostrados** | Sim, sem LoRA nem modelo generativo no que foi lido |
| Treino com dados em português | Linha de base: modelo "adjusted exclusively with product descriptions in Portuguese". Estratégia com transferência (JL/CL): 50% da fonte (inglês) e 50% do alvo (português) e depois os 50% restantes do português. NFe-BR de treino: 1.419 pares positivos e 6.946 negativos (Tabela 1) | **Há treino com rótulos em português (nos dois casos)** |
| Comparação com LLMs | Compara o BERT com e sem transferência e três buscas (lexical, semântica, híbrida). **Não compara com LLM generativo**; "we plan to make a direct comparison of STEPMatch with state-of-the-art approaches" é trabalho futuro | Sim |
| Métricas e valores | Classificação (Tabela 2, média de 10 repetições de bootstrap): linha de base F1 94,3, recall 94,2, precisão 94,3; transferência JL 50% + CL 50% F1 98,6, recall 98,2, precisão 98,9. Recuperação: recall e NDCG sobre os 500 primeiros | Sim |

**ALERTA ao autor (a hipótese a testar não se confirma):** você levantou que o STEPMatch "transfere de outras línguas" enquanto o nosso trabalho faz "fine-tuning supervisionado com rótulos em português". **O STEPMatch também usa rótulos em português** (NFe-BR de treino em ambos os braços) e é, em parte, fine-tuning supervisionado em português. **Essa diferença não pode ir para o texto.** O que a leitura sustenta como diferença é: (i) o modelo, BERT multilíngue (encoder) em vez de um modelo generativo pequeno ajustado com LoRA; (ii) os rótulos, derivados de GTIN e de busca BM25, enquanto os nossos vêm de anotação manual do autor, com teste padrão-ouro; (iii) o domínio, notas fiscais de um estado (a palavra "supermarket" tem 0 ocorrências; o exemplo é um leite), e não descrições de PDV de supermercado; (iv) o desenho, record linkage com recuperação e reranking, enquanto o nosso é par a par. **Fora do relato de P7, ficou corrigido:** a blocagem do STEPMatch é por identificador; a recuperação BM25/SBERT está na etapa 3.
- **Sem verificação (não afirmar):** se há treino de modelo generativo não reportado ("several LLMs"); o estado de origem das notas; o conteúdo das figuras 4 a 10 (valores de recall/NDCG, só em gráfico); como os rótulos de teste foram checados (o texto lido não descreve).
- **Sustenta (Trabalhos Correlatos):** "O STEPMatch faz record linkage de descrições curtas de notas fiscais eletrônicas brasileiras, com recuperação lexical e semântica seguida de reranking por um cross-encoder BERT multilíngue, e relata ganho de F1 (98,6 contra 94,3) ao combinar dados em inglês e em português."
- **Grupo:** IFPB e UFCG.

### O2. `donato2026`

```bibtex
@inproceedings{donato2026,
    author    = {Donato, Rodolfo Bolconte and Ara{\'u}jo, Tiago Brasileiro and Pires, Carlos Eduardo S. and Mestre, Demetrio Gomes},
    title     = {Large Language Model como Suporte {\`a} Tarefa de Entity Matching},
    booktitle = {Anais do XLI Simp{\'o}sio Brasileiro de Banco de Dados (SBBD 2026)},
    pages     = {631--644},
    publisher = {Sociedade Brasileira de Computa{\c{c}}{\~a}o},
    year      = {2026},
    doi       = {10.5753/sbbd.2026.249284},
}
```
- **Verificado (Crossref):** autores, título, anais, páginas 631-644, data 2026-09-08, DOI. **Não verificado:** o domínio dos dados e o uso de fine-tuning (a página não informa).
- **Grupo:** IFPB e UFCG.

---

## Preços oficiais (D21, D22)

Acesso em 2026-12-07 (~10h30 a 10h36 pela leitura dos agentes; a página da GCP também baixada por mim às ~10h38).

### GPU H100: https://cloud.google.com/products/compute/pricing/accelerator-optimized?hl=pt-BR

A leitura automática dos agentes veio truncada ("ausente"), mas **o HTML baixado diretamente contém a tabela** (dados embutidos na página). O que a página mostra para H100, **por máquina de 8 GPUs, por hora, em US$**:

| Tipo de máquina | GPU | Preço (US$) | DWS início flexível | DWS modo calendário | VM spot | CUD 1 ano | CUD 3 anos |
|---|---|---|---|---|---|---|---|
| A3 Alto `a3-highgpu-8g` | Nvidia H100, GPUs: 8, 208 vCPUs, 1.871 GB, SSD 6.000 GiB | 88,490000119 | 38,3200 | 41,6000 | 52,700460712 | 61,383674231 | 38,864383195 |
| A3 Mega `a3-megagpu-8g` | Nvidia H100, GPUs: 8, 208 vCPUs, 1.872 GB, SSD 6.000 GiB | 93,400712807 | 40,3200 | 44,0000 | 50,109772712 | 64,206558727 | 40,650103355 |

- **Unidade:** por máquina por hora ("/ 1 hora"). **A página não traz preço por GPU, nem H100 isolada (1 GPU).** Dividir por 8 é uma conta minha, **não um valor oficial**, e o D21 proíbe inferir. Observação: 88,49 / 8 = 11,06; 52,70 / 8 = 6,59; 38,32 / 8 = 4,79; 38,86 / 8 = 4,86, **exatamente os valores colados pelo autor** (os valores colados eram da `a3-highgpu-8g`, por GPU).
- **Moeda:** US$ (a página diz que quem não paga em dólar vê a moeda local na página de SKUs).
- **Região:** a página tem seletor de região (Iowa `us-central1` aparece primeiro na lista, depois Johannesburg etc.). **Não consegui determinar, pelo HTML, para qual região os valores exibidos valem.** Pergunta P1.
- **Mapeamento de colunas:** a ordem dos valores segue a ordem dos cabeçalhos da tabela, mas, como é HTML com dados embutidos, **vale conferir visualmente no navegador** (P2).
- **Casa com a plataforma?** Não sei. Quem informou GCP não é fonte primária e o D22 menciona AWS (SSO e bucket). **O tier `h100-x1` da Dharma pode não ter relação com estes preços.** Pergunta P3.

### API de tokens: https://developers.openai.com/pt-BR/api/docs/pricing

Valores em US$ por 1 milhão de tokens, nível **Standard**, contexto curto (até 272 mil tokens). A página não mostra data de atualização.

| Modelo | Entrada | Entrada em cache | Saída |
|---|---|---|---|
| `gpt-6-luna` | 0,10 | 0,01 | 0,50 |
| `gpt-6-sol` | 2,00 | 0,20 | 10,00 |
| `gpt-5.6-terra` | 2,00 | 0,20 | 12,00 |

- **Divergência 0,10/0,50 vs. 1,10/6,60: a página sustenta 0,10 e 0,50** (Standard). **1,10 e 6,60 não aparecem para nenhum modelo luna, sol ou terra** (nem em Batch, Flex ou Fast, que dão 0,05/0,25, 0,05/0,25 e 0,20/1,00 para `gpt-6-luna`). O número 1,10/6,60 do `lote_final_sintetico_pxp.yaml` **não tem fonte** e deve sair da tabela de custo.
- **Contexto longo** (acima de 272 mil), irrelevante aqui: 0,20 entrada, 0,75 saída para `gpt-6-luna`.
- **Pergunta P3b:** o deployment usado é **Azure** (`gpt-6-luna-2026-09-22`, eastus, segundo o documento de custo). Esta página é da **API da OpenAI**; **o preço Azure pode ser outro.** A página não responde a isso. Se o texto disser "preço de lista da API da OpenAI", é sustentado; "preço pago" não é.
- `gpt-6.2-luna`, `gpt-6-terra`, `gpt-6.2-terra`: ausentes na página (não são necessários).

### Linhas propostas para `precos` do YAML (não gravadas)

```yaml
precos:
  - id: luna_entrada
    rotulo: "gpt-6-luna, entrada, nível Standard, contexto curto (US$ por 1 milhão de tokens)"
    valor_usd: 0.10
    fonte: "https://developers.openai.com/pt-BR/api/docs/pricing"
    acessado_em: 2026-12-07
  - id: luna_saida
    rotulo: "gpt-6-luna, saída, nível Standard, contexto curto (US$ por 1 milhão de tokens)"
    valor_usd: 0.50
    fonte: "https://developers.openai.com/pt-BR/api/docs/pricing"
    acessado_em: 2026-12-07
  # Só se o autor aprovar a região (P1) e a leitura das colunas (P2). Valores por MÁQUINA de 8 GPUs H100, por hora; sem divisão.
  - id: h100_a3alto_sob_demanda_8gpu_hora
    rotulo: "GCP a3-highgpu-8g (8x H100), preço padrão (US$ por máquina-hora, 8 GPUs)"
    valor_usd: 88.490000119
    fonte: "https://cloud.google.com/products/compute/pricing/accelerator-optimized?hl=pt-BR"
    acessado_em: 2026-12-07
  - id: h100_a3alto_spot_8gpu_hora
    rotulo: "GCP a3-highgpu-8g (8x H100), VM spot (US$ por máquina-hora, 8 GPUs)"
    valor_usd: 52.700460712
    fonte: "https://cloud.google.com/products/compute/pricing/accelerator-optimized?hl=pt-BR"
    acessado_em: 2026-12-07
```
**Atenção:** a tabela de custo hoje espera preço **por hora de GPU** do `h100-x1`. As linhas por máquina de 8 GPUs não casam com isso sem dividir por 8 (conta nossa). Decisão do autor: (a) dividir por 8, declarando que é derivado e a fonte; ou (b) cortar o custo em dólar da GPU e manter só o tempo medido.

---

## Lacuna em português (D27)

Consultas feitas em 2026-12-07 (WebSearch, só EUA; algumas devolveram ruído). Texto exato das 15 consultas está no relato do agente; resumo:

1. entity matching Portuguese product descriptions LLM
2. product matching Brazilian retail large language model
3. correspondência de entidades produtos supermercado português
4. normalização de descrições de produtos varejo notas fiscais LLM
5. AI-PAVE-Br
6. AI-PAVE Brazilian Portuguese product attribute value extraction
7. product attribute value extraction Portuguese LLM
8. NFC-e descrição de produtos classificação LLM
9. BRACIS 2024 product matching
10. SBBD entity resolution produtos
11. WDC products Portuguese (inútil: confundiu com Western Digital)
12. NER product titles Brazilian Portuguese
13. fine-tuned small language model LoRA product matching Portuguese supermarket
14. BERTimbau product matching descrições de produtos mesmo produto pares
15. Brazilian supermarket e-commerce product matching six textual techniques SBERT

### Destaque: trabalhos que enfraquecem a lacuna (parcialmente)

> **STEPMatch (ICEIS 2025)** é product record linkage em português do Brasil, com descrições curtas de nota fiscal, recuperação por BM25 e SBERT (a blocagem é por identificador) e reranking com **Cross-Encoder BERT multilíngue fine-tuned**, treinado com dados em inglês e em português. Falta o modelo generativo e a LoRA, mas **a estrutura (recuperação mais cross-encoder em português) é próxima da nossa**. Quem escrever "ninguém fez cross-encoder em produtos em português" ou "ninguém ajustou modelo com rótulos em português" erra. **TAIL (WESAAC 2026)** e **SBBD 2025 e 2026** (LLMs em EM, IFPB/UFCG) também existem; do SBBD não se sabe o domínio dos dados.

| Trabalho | Fonte primária (aberta pelo agente) | Situação |
|---|---|---|
| **AI-PAVE-Br** | Gazzola et al., STIL 2025, pp. 149-160, DOI 10.5753/stil.2025.37821, https://sol.sbc.org.br/index.php/stil/article/view/37821 (campos confirmados por mim na Crossref) | **Achei a fonte.** É **extração de valores de atributos** em e-commerce brasileiro com LLMs e um "Golden Set". Não é EM; não enfraquece a lacuna, serve de contexto de normalização. Um agregador mostra "24 Jun 2026", divergente da SBC (29/09/2025): vale a página da SBC. |
| TAIL | ficha 15 | Zero-shot, e-commerce; não faz fine-tuning |
| STEPMatch | ficha 16 | Cross-Encoder BERT multilíngue, NFe, PT-BR, rótulos em português |
| SBBD 2026, SBBD 2025 | O2 e https://sol.sbc.org.br/index.php/sbbd/article/view/37309 | LLMs em EM; domínio não informado |
| Tese UnB (Di Oliveira, 2025) | https://repositorio.unb.br/bitstream/10482/54197/1/ViniciusDiOliveira_TESE.pdf | SLM de 160M fine-tuned em descrições de NFe, mas para classificação NCM, não EM |

Trabalhos sem LLM, de baixo peso: UFMS (product matching, dados em inglês), UFCG TCC 2022 (descrição versus código de barras), IFMG (supermercado em 4 e-commerces, Levenshtein, Jaccard, TF-IDF e SBERT; apoia o uso de baselines clássicos).

### O que **não** foi encontrado

- Nenhum EM produto × produto em português com **SLM generativo fine-tuned (LoRA) como cross-encoder**, em varejo ou supermercado.
- Nenhum trabalho do BRACIS 2024 sobre product matching; nada em português europeu.
- Itens que o agente **não abriu** (podem conter algo mais próximo): arXiv 2402.10091, SBBD Estendido 2025 (MER), SciTePress 2024 nº 129434 (provável antecessor da tese da UnB), SBBD 2022 e JBCS 5743.
- Cobertura limitada: busca só pela web pública em inglês e português; não consultei Google Scholar, Scopus nem BDTD diretamente.

### Frases possíveis (cautelosas), revistas após a leitura do STEPMatch (2026-12-07)

- **Introdução:** "Nas bases e termos consultados, não encontramos trabalho que avalie, em descrições de produtos de supermercado em português, um modelo de linguagem generativo pequeno ajustado com LoRA e formulado como cross-encoder, com teste padrão-ouro anotado manualmente. O trabalho mais próximo que encontramos é o STEPMatch (Alves et al., 2025), que trata o record linkage de descrições curtas de notas fiscais eletrônicas brasileiras com recuperação lexical e semântica e reranking por um cross-encoder BERT multilíngue, treinado com dados em inglês e em português, com pares construídos a partir do GTIN. Encontramos ainda LLMs usados em zero-shot sobre títulos de e-commerce em português (Lira et al., 2026)."
- **Considerações Finais:** "Em relação à literatura consultada, este trabalho acrescenta a avaliação de um modelo de linguagem pequeno, ajustado com LoRA, em pares de descrições de produtos de supermercado em português, com rótulos e teste anotados pelo autor. Essa lacuna foi verificada apenas nas bases e termos consultados e pode não esgotar a literatura."
- **Não dizer:** que o STEPMatch "não usa dados em português" (usa, nos dois braços); que ele faz "blocagem com BM25 e SBERT" (a blocagem é por identificador); que "não compara com LLM" sem o qualificador "generativo" (a seção 3.2 fala em "several LLMs", e só o BERT tem resultados). Evitar "pioneiro", "inédito" e "não existe".
- **Diferenças que a leitura sustenta** (para a discussão, não para a frase): modelo (BERT multilíngue contra generativo pequeno com LoRA), origem dos rótulos (GTIN e BM25 contra anotação manual com teste padrão-ouro), domínio (notas fiscais de um estado contra PDV de supermercado) e desenho (record linkage com reranking contra par a par).

---

## Perguntas para o autor

- **P1.** Região de preço da GCP: a página lista Iowa (`us-central1`) primeiro, mas **não deu para saber a região dos valores exibidos**. Qual região vale, e o preço da plataforma Dharma tem relação com a GCP?
- **P2.** Conferir no navegador se as colunas da tabela A3 batem com a ordem acima (preço padrão, flex, calendário, spot, CUD 1 e 3 anos).
- **P3.** Preço da GPU: dividir por 8 (derivado, declarado) ou cortar o dólar da GPU? **P3b:** o Luna roda no Azure; aceita "preço de lista da API da OpenAI" no texto?
- **P4.** (Respondida: "Brenno Henrique", aplicada no `.bib` e na ficha 15.)
- **P5.** (Respondida: sim, é o mesmo trabalho da TAIL; ver ficha 15.)
- **P6.** Falta fonte primária verificada para "small language model" como termo; quer que eu busque uma na próxima rodada, ou dispensamos?
- **P7.** (Respondida: STEPMatch entra, após a leitura do PDF completo em 2026-12-07; SBBD 2026 fica de fora. Ver ficha 16 e o ALERTA sobre a hipótese do autor.)
- **P8.** Wang et al. (2025): aceita `booktitle` com o nome oficial "31st International Conference on Computational Linguistics" (não confirmado na fonte lida) ou prefere "Proceedings of COLING 2025"?
- **P9.** Papadakis et al.: tirar `articleno` (não confirmado). Concorda?
