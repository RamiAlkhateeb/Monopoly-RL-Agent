# Paper

LaTeX source of the paper, in the style of Transactions on Machine Learning Research
(TMLR). `tmlr.sty` and `tmlr.bst` are the journal's style files (Apache License 2.0, see
`TMLR-STYLE-LICENSE`).

Built PDFs: [`main.pdf`](main.pdf) (anonymous submission) and
[`main-preprint.pdf`](main-preprint.pdf) (with the author's name, the acknowledgements and the
code link). For a double-blind submission, send an anonymised copy of the code as
supplementary material: the repository itself names the author.

The numbers in the tables and figures come from the result files in `results/`. To
regenerate them, run this from the repository root:

```bash
python paper/build_assets.py
```

To build the anonymous submission (`main.pdf`), run this in `paper/`:

```bash
latexmk -pdf main.tex
```

To build the preprint with the author's name and the acknowledgements, run this in `paper/`:

```bash
pdflatex -jobname=main-preprint "\def\PREPRINT{}\input{main}" && bibtex main-preprint && pdflatex -jobname=main-preprint "\def\PREPRINT{}\input{main}" && pdflatex -jobname=main-preprint "\def\PREPRINT{}\input{main}"
```
