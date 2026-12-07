# Fichas de referências do M9, fase A (2026-12-07)

> Nada aqui foi para `referencias.bib` nem para `main.tex`. As entradas BibTeX são **propostas**, à espera do ok do autor.
> Consultas feitas em 2026-12-07, só de literatura e páginas públicas (Crossref, arXiv, proceedings da NeurIPS, repositórios públicos de software, Open Library), sem nome de projeto, pessoa ou empresa em nenhuma busca.
> **Limite da verificação:** conferi metadados (autores, título, venue, ano, páginas, DOI) e, onde havia, o resumo. **Não li o texto completo** de nenhum item; por isso cada ficha diz só o que o título e o resumo sustentam. Quem decidir citar para uma afirmação mais específica precisa ler o trecho.
> Locais do texto: `main.tex:174` e `256` (estimativa pós-estratificada), PR-AUC, `240` (Transformers, TRL, PEFT), `270` e `272` (PyTorch, MLX, `mlx_lm`, `powermetrics`). MLX, `mlx_lm` e `powermetrics` **ficam fora** desta rodada (ver o fim).

| # | Chave sugerida | Referência | Estado | Grupo de autores |
|---|---|---|---|---|
| 1 | `davis2006pr` | Davis e Goadrich (2006, ICML), curvas PR e ROC | ✓ via Crossref | Wisconsin |
| 1b | `saito2015pr` | Saito e Rehmsmeier (2015, PLOS ONE), PR em dados desbalanceados | ✓ via Crossref | Instituto Max Planck / Sul da Califórnia (não verificado) |
| 2 | `horvitz1952` | Horvitz e Thompson (1952, JASA) | ✓ via Crossref | autores avulsos (Iowa State, não verificado) |
| 2b | `cochran1977` | Cochran (1977), *Sampling Techniques*, 3.ª ed. | ✓ parcial (catálogo Open Library; sem DOI) | autor único |
| 3 | `sparckjones1972` | Spärck Jones (1972, J. Documentation) | ✓ via Crossref | autora única |
| 4 | `wolf2020` | Wolf et al. (2020, EMNLP, demos), Transformers | ✓ via Crossref | Hugging Face |
| 5 | `paszke2019` | Paszke et al. (2019, NeurIPS), PyTorch | ✓ página oficial da NeurIPS | Meta/Facebook e colaboradores |
| 6 | `mangrulkar2022peft` | Mangrulkar et al. (2022), PEFT | ✓ como software, entrada sugerida pelo próprio repositório; sem artigo | Hugging Face |
| 7 | `vonwerra2020trl` | von Werra et al., TRL | ✓ como software, `CITATION.cff` do repositório; sem artigo | Hugging Face |

**Concentração.** Wolf, Mangrulkar e von Werra são todos Hugging Face (3 de 9); nenhum é do grupo Peeters/Bizer. As três são citações de software, e não de literatura de EM, então não pesam na diversidade de fontes de EM.

## 1. `davis2006pr`, curvas de precisão-revocação e ROC

- **Fonte lida:** registro Crossref do DOI `10.1145/1143844.1143874` (depositado pela ACM).
- **Campos verificados:** autores Jesse Davis e Mark Goadrich; título «The relationship between Precision-Recall and ROC curves»; *Proceedings of the 23rd International Conference on Machine Learning (ICML '06)*, Pittsburgh, 25 a 29 jun. 2006; páginas 233 a 240; editora ACM Press; ano 2006.
- **Não verificado:** o texto completo; vale só o que o título anuncia.
- **Sustenta:** que existe uma relação formal entre curvas PR e ROC e que a PR é usada para avaliar classificadores. **Não sustenta** (sem leitura) uma definição específica de PR-AUC como média de precisão nem a recomendação para dados desbalanceados: para isso serve a 1b.
- **BibTeX proposto:**

```bibtex
@inproceedings{davis2006pr,
    author    = {Davis, Jesse and Goadrich, Mark},
    title     = {The Relationship between Precision-Recall and {ROC} Curves},
    booktitle = {Proceedings of the 23rd International Conference on Machine Learning (ICML '06)},
    year      = {2006},
    address   = {Pittsburgh},
    publisher = {ACM Press},
    pages     = {233--240},
    doi       = {10.1145/1143844.1143874},
    url       = {https://doi.org/10.1145/1143844.1143874},
    note      = {Acesso em: 7 dez. 2026},
}
```

## 1b. `saito2015pr`, PR contra ROC com classes desbalanceadas

- **Fonte lida:** registro Crossref do DOI `10.1371/journal.pone.0118432`.
- **Campos verificados:** Takaya Saito e Marc Rehmsmeier; título «The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets»; *PLOS ONE* 10(3), e0118432; publicado em 4 mar. 2015; editora PLoS.
- **Sustenta:** o título afirma que o gráfico PR é mais informativo que a ROC em dados desbalanceados; serve para justificar o uso da PR-AUC num teste com proporção de positivos diferente de 50%.
- **Não verificado:** o texto completo e a filiação dos autores.
- **BibTeX proposto:**

```bibtex
@article{saito2015pr,
    author  = {Saito, Takaya and Rehmsmeier, Marc},
    title   = {The Precision-Recall Plot Is More Informative than the {ROC} Plot When Evaluating Binary Classifiers on Imbalanced Datasets},
    journal = {PLOS ONE},
    volume  = {10},
    number  = {3},
    pages   = {e0118432},
    year    = {2015},
    doi     = {10.1371/journal.pone.0118432},
    url     = {https://doi.org/10.1371/journal.pone.0118432},
    note    = {Acesso em: 7 dez. 2026},
}
```

## 2. `horvitz1952`, estimador de Horvitz e Thompson

- **Fonte lida:** Crossref, DOI `10.1080/01621459.1952.10483446`.
- **Campos verificados:** D. G. Horvitz e D. J. Thompson; título «A Generalization of Sampling Without Replacement from a Finite Universe»; *Journal of the American Statistical Association* 47(260), dez. 1952, páginas 663 a 685.
- **Sustenta:** a estimação de totais e médias de uma população finita por amostra de probabilidades desiguais, com peso igual ao inverso da probabilidade de inclusão. É a origem do estimador ponderado. **Não sustenta** a pós-estratificação do texto; a pós-estratificação é um uso do mesmo princípio e deve ser dita assim, sem atribuir ao artigo.
- **Não verificado:** o texto completo (a fórmula do estimador não foi conferida na fonte).
- **BibTeX proposto:**

```bibtex
@article{horvitz1952,
    author  = {Horvitz, D. G. and Thompson, D. J.},
    title   = {A Generalization of Sampling Without Replacement from a Finite Universe},
    journal = {Journal of the American Statistical Association},
    volume  = {47},
    number  = {260},
    pages   = {663--685},
    year    = {1952},
    doi     = {10.1080/01621459.1952.10483446},
    url     = {https://doi.org/10.1080/01621459.1952.10483446},
    note    = {Acesso em: 7 dez. 2026},
}
```

## 2b. `cochran1977`, *Sampling Techniques*

- **Fonte lida:** Open Library (registro da edição `OL4534980M`, ISBN-10 047116240X, LCCN 77000728) e a busca do Crossref, que só devolve resenhas da 1.ª edição (1953), não o livro.
- **Campos verificados:** William G. Cochran; *Sampling Techniques*; 3.ª ed.; Wiley, Nova York, 1977; 428 p.
- **Não verificado:** o conteúdo do livro, o capítulo e a página em que aparece a estratificação ponderada. **Fonte de catálogo, não da editora.** Se o autor quiser citá-lo, deve conferir a edição e o capítulo no exemplar, ou usar só a ficha 2.
- **Decisão sugerida:** usar a ficha 2 e deixar a 2b de fora, a menos que o autor tenha o livro à mão.
- **BibTeX, só se o autor confirmar a edição:**

```bibtex
@book{cochran1977,
    author    = {Cochran, William G.},
    title     = {Sampling Techniques},
    edition   = {3},
    publisher = {Wiley},
    address   = {Nova York},
    year      = {1977},
    note      = {Acesso ao registro em: 7 dez. 2026},
}
```

## 3. `sparckjones1972`, TF-IDF

- **Fonte lida:** Crossref, DOI `10.1108/eb026526` (Emerald).
- **Campos verificados:** Karen Spärck Jones; título «A statistical interpretation of term specificity and its application in retrieval»; *Journal of Documentation* 28(1), 1972, páginas 11 a 21.
- **Sustenta:** a ponderação de termos pela raridade (a ideia do inverso da frequência em documentos), base do TF-IDF. **Não sustenta** a fórmula TF-IDF exata usada pelo `scikit-learn`; o nome «TF-IDF» e a combinação com a frequência do termo não foram conferidos no texto.
- **Observação:** o Crossref tem também uma reedição de 2004 (`10.1108/00220410410560573`, vol. 60, n.º 5, p. 493 a 502). A sugerida é o original de 1972.
- **Nota sobre a ficha anterior:** a F3 tinha cortado este item por não verificação; agora há registro primário do DOI.
- **BibTeX proposto:**

```bibtex
@article{sparckjones1972,
    author  = {Sp{\"a}rck Jones, Karen},
    title   = {A Statistical Interpretation of Term Specificity and Its Application in Retrieval},
    journal = {Journal of Documentation},
    volume  = {28},
    number  = {1},
    pages   = {11--21},
    year    = {1972},
    doi     = {10.1108/eb026526},
    url     = {https://doi.org/10.1108/eb026526},
    note    = {Acesso em: 7 dez. 2026},
}
```

## 4. `wolf2020`, biblioteca Transformers

- **Fonte lida:** Crossref, DOI `10.18653/v1/2020.emnlp-demos.6` (ACL Anthology).
- **Campos verificados:** 22 autores (lista abaixo); título «Transformers: State-of-the-Art Natural Language Processing»; *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing: System Demonstrations*, Online, 2020; páginas 38 a 45; editora Association for Computational Linguistics.
- **Autores:** Thomas Wolf, Lysandre Debut, Victor Sanh, Julien Chaumond, Clement Delangue, Anthony Moi, Pierric Cistac, Tim Rault, Remi Louf, Morgan Funtowicz, Joe Davison, Sam Shleifer, Patrick von Platen, Clara Ma, Yacine Jernite, Julien Plu, Canwen Xu, Teven Le Scao, Sylvain Gugger, Mariama Drame, Quentin Lhoest, Alexander Rush.
- **Sustenta:** que a biblioteca Transformers existe e foi descrita neste artigo de demonstração; é a referência canônica para citar o uso da biblioteca. **Não sustenta** a versão usada no TCC (a versão vem do `uv.lock`).
- **BibTeX proposto:**

```bibtex
@inproceedings{wolf2020,
    author    = {Wolf, Thomas and Debut, Lysandre and Sanh, Victor and Chaumond, Julien and Delangue, Clement and Moi, Anthony and Cistac, Pierric and Rault, Tim and Louf, Remi and Funtowicz, Morgan and Davison, Joe and Shleifer, Sam and von Platen, Patrick and Ma, Clara and Jernite, Yacine and Plu, Julien and Xu, Canwen and Le Scao, Teven and Gugger, Sylvain and Drame, Mariama and Lhoest, Quentin and Rush, Alexander},
    title     = {Transformers: State-of-the-Art Natural Language Processing},
    booktitle = {Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing: System Demonstrations},
    year      = {2020},
    address   = {Online},
    publisher = {Association for Computational Linguistics},
    pages     = {38--45},
    doi       = {10.18653/v1/2020.emnlp-demos.6},
    url       = {https://doi.org/10.18653/v1/2020.emnlp-demos.6},
    note      = {Acesso em: 7 dez. 2026},
}
```

## 5. `paszke2019`, PyTorch

- **Fonte lida:** página oficial do artigo em proceedings.neurips.cc (metadados `citation_*`) e o registro do arXiv 1912.01703 (título e resumo).
- **Campos verificados:** 21 autores (lista abaixo); título «PyTorch: An Imperative Style, High-Performance Deep Learning Library»; *Advances in Neural Information Processing Systems* 32; ano 2019.
- **Não verificado:** páginas (a página oficial não as informa) e DOI (não há). O local de realização (Vancouver) não foi lido na fonte, **fica fora** do BibTeX.
- **Autores:** Adam Paszke, Sam Gross, Francisco Massa, Adam Lerer, James Bradbury, Gregory Chanan, Trevor Killeen, Zeming Lin, Natalia Gimelshein, Luca Antiga, Alban Desmaison, Andreas Kopf, Edward Yang, Zachary DeVito, Martin Raison, Alykhan Tejani, Sasank Chilamkurthy, Benoit Steiner, Lu Fang, Junjie Bai, Soumith Chintala.
- **Sustenta:** que o PyTorch é a biblioteca descrita neste artigo, usada no treino e na inferência. **Não sustenta** a versão.
- **BibTeX proposto:**

```bibtex
@inproceedings{paszke2019,
    author    = {Paszke, Adam and Gross, Sam and Massa, Francisco and Lerer, Adam and Bradbury, James and Chanan, Gregory and Killeen, Trevor and Lin, Zeming and Gimelshein, Natalia and Antiga, Luca and Desmaison, Alban and Kopf, Andreas and Yang, Edward and DeVito, Zachary and Raison, Martin and Tejani, Alykhan and Chilamkurthy, Sasank and Steiner, Benoit and Fang, Lu and Bai, Junjie and Chintala, Soumith},
    title     = {{PyTorch}: An Imperative Style, High-Performance Deep Learning Library},
    booktitle = {Advances in Neural Information Processing Systems},
    volume    = {32},
    year      = {2019},
    url       = {https://proceedings.neurips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html},
    note      = {Acesso em: 7 dez. 2026},
}
```

## 6. `mangrulkar2022peft`, PEFT (software)

- **Fonte lida:** `README.md` do repositório público `huggingface/peft`, seção «Citing PEFT», que traz a entrada BibTeX sugerida pelos mantenedores. O repositório **não tem** `CITATION.cff` (404) e **não há artigo** revisado por pares localizado.
- **Campos verificados (conforme a entrada do repositório):** Sourab Mangrulkar, Sylvain Gugger, Lysandre Debut, Younes Belkada, Sayak Paul, Benjamin Bossan, Marian Tietz; título «PEFT: State-of-the-art Parameter-Efficient Fine-Tuning methods»; ano 2022; URL `https://github.com/huggingface/peft`.
- **Sustenta:** só que a biblioteca existe e como os autores pedem para ser citada. O método LoRA é sustentado por `hu2022`, já na ficha F3; esta citação é da implementação.
- **Restrição:** é software, não literatura revisada; citar como `@misc`. Se o autor preferir não citar software sem artigo, o corte é seguro: a nota de `main.tex:240` pode nomear a biblioteca sem referência.
- **BibTeX proposto:**

```bibtex
@misc{mangrulkar2022peft,
    author       = {Mangrulkar, Sourab and Gugger, Sylvain and Debut, Lysandre and Belkada, Younes and Paul, Sayak and Bossan, Benjamin and Tietz, Marian},
    title        = {{PEFT}: State-of-the-art Parameter-Efficient Fine-Tuning methods},
    year         = {2022},
    howpublished = {\url{https://github.com/huggingface/peft}},
    note         = {Acesso em: 7 dez. 2026},
}
```

## 7. `vonwerra2020trl`, TRL (software)

- **Fonte lida:** `CITATION.cff` do repositório público `huggingface/trl` (ramo `main`).
- **Campos verificados:** título «TRL: Transformers Reinforcement Learning»; 12 autores; `type: software`; `date-released: 2020-03-27` (que é a data do primeiro lançamento, segundo o próprio arquivo); `version: 1.19` (a versão do arquivo na data da consulta, **não** a usada no TCC).
- **Autores:** Leandro von Werra, Younes Belkada, Lewis Tunstall, Edward Beeching, Tristan Thrush, Nathan Lambert, Shengyi Huang, Kashif Rasul, Quentin Gallouédec, Amine Dirhoussi, Albert Villanova del Moral, Sergio Paniego Blanco.
- **Não verificado:** se o `scripts/05` ou a plataforma usa o TRL de fato; o `main.tex:240` cita a biblioteca em nota, e **essa afirmação deve ser conferida no código antes de citar**.
- **Restrição:** software; mesma observação da ficha 6. A versão usada no treino da plataforma não consta no repositório do TCC; **não citar número de versão**.
- **BibTeX proposto:**

```bibtex
@misc{vonwerra2020trl,
    author       = {von Werra, Leandro and Belkada, Younes and Tunstall, Lewis and Beeching, Edward and Thrush, Tristan and Lambert, Nathan and Huang, Shengyi and Rasul, Kashif and Gallou{\'e}dec, Quentin and Dirhoussi, Amine and Villanova del Moral, Albert and Paniego Blanco, Sergio},
    title        = {{TRL}: Transformers Reinforcement Learning},
    year         = {2020},
    howpublished = {\url{https://github.com/huggingface/trl}},
    note         = {Acesso em: 7 dez. 2026},
}
```

## Fora desta rodada, com o motivo

- **MLX, `mlx_lm`, `powermetrics`:** o pedido do autor não os incluiu na fase A. Não pesquisados; ficam `[VERIFICAR]` e **sem referência** até decisão do autor. O `powermetrics` é ferramenta do macOS (página de manual), não literatura.
- **Estimador por estratificação ponderada (Cochran):** ver a ficha 2b; a verificação ficou parcial, por catálogo.
- **Levenshtein e Jaccard** (mencionados no relatório M9): não estão no pedido desta rodada; sem ficha.

## Perguntas para o autor

1. Aprova entrar no `.bib`: 1 e 1b (PR-AUC), 2 (Horvitz–Thompson), 3 (TF-IDF), 4, 5? Cada uma só depois do seu ok.
2. Cochran (2b): citar com verificação parcial, conferir o exemplar, ou ficar só com a 2?
3. PEFT e TRL: citar como software (`@misc`) ou nomear sem referência?
4. Confirma que o TRL é usado de fato (a nota de `main.tex:240`), antes da citação?
