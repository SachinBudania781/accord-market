# Bidglass for automated retail negotiation

[Read the three-page submission abstract (PDF)](Bidglass-abstract.pdf) ? [Download the editable Overleaf project](Bidglass-abstract.zip)

The abstract explains how Bidglass handles a bid, how the evaluator measures profit, and how the submitted system performed on the official public benchmark and three held-out seeds. The grayscale figure shows the gap to the ceiling for each of the fourteen held-out buyer types. [Benchmark evidence](../evidence/repair-comparison.json) ? [Paired case records](../evidence/repair-pairs.csv)

The manuscript uses Oxford University Press's traditional single-column medium layout. Compile `main.tex` with latexmk or Tectonic. To regenerate the tables and vector figure, run `python paper/build_exhibits.py` from the repository root with ReportLab installed. [Oxford author instructions](https://academic.oup.com/pages/for-authors/journals/preparing-and-submitting-your-manuscript) ? [Upstream template and license](https://ctan.org/pkg/oup-authoring-template)
