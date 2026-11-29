# When a buyer repeats a bid

[Read the abstract (PDF)](Bidglass-abstract.pdf) · [Download the editable Overleaf project](Bidglass-abstract.zip)

This extended abstract reports paired tests of Bidglass 3.1 against 3.0. The final holdout comprises seeds 734087, 891019 and 967919. The original sample was available during development. The graph shows how recovered sales, lost sales and price changes on deals closed by both sellers contribute to the ordinary holdout score.

## Source and typesetting

The manuscript uses the traditional, single-column medium layout of Oxford University Press’s general authoring template, version 1.5. It uses the class’s table and figure captions and horizontal table rules. The first-page publication metadata and running headers are suppressed for this standalone abstract. Oxford University Press distributes the unchanged class under the LaTeX Project Public License 1.3 or later. [Oxford author instructions](https://academic.oup.com/pages/for-authors/journals/preparing-and-submitting-your-manuscript) · [Complete upstream template and documentation](https://ctan.org/pkg/oup-authoring-template)

Compile `main.tex` twice with pdfLaTeX, or run `tectonic main.tex`. The Overleaf archive includes the class, editable table and vector figure. To regenerate both exhibits from the published case records, run `python paper/build_exhibits.py` from the repository root with ReportLab installed. [Paired case records](../evidence/repair-pairs.csv)
