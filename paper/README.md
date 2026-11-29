# When a buyer repeats a bid

[Read the three-page extended abstract (PDF)](Bidglass-abstract.pdf) · [Download the editable Overleaf project](Bidglass-abstract.zip)

The abstract explains how Bidglass checks bids, evaluates counteroffers and scores the outcome. The two tables compare the private-deadline controls and the ordinary holdout suites. A replay chart shows where the two seller versions diverged, and a waterfall chart accounts for the change in average profit. The holdout uses seeds 734087, 891019 and 967919. The original sample informed policy development.

## Source and typesetting

The manuscript uses the traditional, single-column medium layout of Oxford University Press’s general authoring template, version 1.5. It uses the class’s table and figure captions and horizontal table rules. Oxford University Press distributes the class under the LaTeX Project Public License 1.3 or later. [Oxford author instructions](https://academic.oup.com/pages/for-authors/journals/preparing-and-submitting-your-manuscript) · [Complete upstream template and documentation](https://ctan.org/pkg/oup-authoring-template)

Compile `main.tex` with latexmk or Tectonic. The Overleaf archive includes the class, editable tables and vector figures. Run `python paper/build_exhibits.py` from the repository root with ReportLab installed to regenerate the exhibits from the paired case records and the single-case replay. [Paired case records](../evidence/repair-pairs.csv) · [Replay trace](case-40111-neg002.json)
