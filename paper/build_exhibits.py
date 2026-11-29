"""Generate the final results table and grayscale figure from the benchmark summary."""
import csv
import json
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

PAPER = Path(__file__).resolve().parent
BENCHMARK = json.loads((PAPER.parent / "evidence" / "repair-comparison.json").read_text(encoding="utf-8"))
HOLDOUT = BENCHMARK["holdout"]

SUITES = {
    "public": "Public buyer scenarios",
    "stress": "Independent stress buyers",
    "transfer": "Additional buying styles",
    "unseen": "Randomized buying windows",
}


def table_row(label, row):
    score, ceiling = row["new"], row["bound"]
    return f"{label} & {row['n']:,} & {score:.2f} & {ceiling:.2f} & {ceiling - score:.2f}" + r" \\"


rows = [table_row("Official public benchmark",
                  {"n": 210, "new": 59.4042729988998, "bound": 59.98302575219552}), r"\midrule"]
rows.extend(table_row(label, HOLDOUT[key]) for key, label in SUITES.items())
rows += [r"\midrule", table_row("All held-out cases", HOLDOUT["all"])]
with (PAPER.parent / "evidence" / "repair-pairs.csv").open(newline="", encoding="ascii") as stream:
    cases = [r for r in csv.DictReader(stream) if r["split"] == "holdout" and r["arm"] == "ordinary"]

outcome_rows = []
for label, closed, has_profit in (
    ("Sale completed", "1", True),
    ("No sale, positive ceiling", "0", True),
    ("No sale, zero ceiling", "0", False),
):
    group = [r for r in cases if r["new_closed"] == closed and (float(r["bound"]) > 0) == has_profit]
    gap = sum(float(r["bound"]) - float(r["new"]) for r in group) / len(cases)
    outcome_rows.append(f"{label} & {len(group):,} & {gap:.2f}" + r" \\")

with (PAPER / "results.tex").open("w", encoding="ascii", newline="\n") as output:
    for command, contents in (("ScoreRows", rows), ("OutcomeRows", outcome_rows)):
        output.write("\\newcommand{\\" + command + "}{%\n" + "\n".join(contents) + "\n}\n")

fig = Canvas(str(PAPER / "buyer-gaps.pdf"), pagesize=(408, 355), invariant=True)
fig.setTitle("Mean gap to the oracle ceiling by buyer type")
gaps = sorted(((key[5:].replace("_", " ").capitalize(), row["bound"] - row["new"])
               for key, row in HOLDOUT.items() if key.startswith("type ")), key=lambda item: -item[1])
left, right, bottom, top = 101, 372, 30, 345
scale = (right - left) / 4.6
for tick in range(5):
    x = left + tick * scale
    fig.setStrokeGray(.42 if tick == 0 else .86)
    fig.setLineWidth(.6 if tick == 0 else .4)
    fig.line(x, bottom, x, top)
    fig.setFillGray(.12)
    fig.setFont("Helvetica", 9)
    fig.drawCentredString(x, 18, str(tick))
for index, (name, gap) in enumerate(gaps):
    y = top - 12 - 22.8 * index
    fig.setFont("Helvetica", 9)
    fig.setFillGray(.12)
    fig.drawRightString(left - 7, y - 3, name)
    fig.setFillGray(.32)
    fig.rect(left, y - 4.5, gap * scale, 9, fill=1, stroke=0)
    fig.setFillGray(.12)
    fig.drawString(left + gap * scale + 5, y - 3, f"{gap:.2f}")
fig.setFont("Helvetica", 9)
fig.drawCentredString((left + right) / 2, 3, "Mean ceiling minus realized score (points)")
fig.save()
