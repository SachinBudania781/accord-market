"""Write the editable table and vector figure from the paired negotiation records."""
import csv
from pathlib import Path
from statistics import mean

from reportlab.pdfgen.canvas import Canvas

paper = Path(__file__).resolve().parent
with (paper.parent / "evidence" / "repair-pairs.csv").open(newline="") as stream:
    records = list(csv.DictReader(stream))


def panel(split, arm):
    return [r for r in records if r["split"] == split and r["arm"] == arm and
            (arm == "ordinary" or r["buyer"] == "private_window")]


rows = []
for split, name in [("paper", "Original"), ("holdout", "Holdout")]:
    for arm, label in [("ordinary", "Ordinary"), ("longer window", "Extended deadline"),
                       ("budget bid", "Disclosed budget")]:
        batch = panel(split, arm)
        scores = [mean(float(r[key]) for r in batch) for key in ("old", "new", "bound")]
        rows.append(" & ".join([name, label, f"{len(batch):,}", *(f"{v:.2f}" for v in scores)]) + r" \\")
    if split == "paper":
        rows.append(r"\midrule")
(paper / "results.tex").write_text("\n".join(rows) + "\n", encoding="ascii")

batch = panel("holdout", "ordinary")
def contribution(previous, current):
    return sum(float(r["new"]) - float(r["old"]) for r in batch
               if (r["old_closed"], r["new_closed"]) == (previous, current)) / len(batch)

values = [contribution("0", "1"), contribution("1", "1"), contribution("1", "0")]
values.append(sum(values))
canvas = Canvas(str(paper / "profit-change.pdf"), pagesize=(380, 108), invariant=True)
canvas.setTitle("Contributions to the change in mean holdout score")
left, right = 111, 343
def position(value):
    return left + (value + .20) * (right - left) / .35

for tick in (-.20, -.15, -.10, -.05, 0, .05, .10, .15):
    x = position(tick)
    canvas.setStrokeGray(.35 if tick == 0 else .86)
    canvas.setLineWidth(.7 if tick == 0 else .3)
    canvas.line(x, 26, x, 100)
    canvas.setFillGray(.20)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(x, 14, f"{tick:+.2f}" if tick else "0")
for i, (label, value) in enumerate(zip(("Recovered sales", "Sales closed by both", "Lost sale", "Net change"), values)):
    y = 92 - i * 19
    canvas.setFont("Helvetica-Bold" if i == 3 else "Helvetica", 9)
    canvas.setFillGray(.08)
    canvas.drawRightString(left - 9, y - 3, label)
    zero, end = position(0), position(value)
    canvas.setFillGray(.13 if i == 3 else .49)
    canvas.rect(min(zero, end), y - 3.4, abs(end - zero), 6.8, fill=1, stroke=0)
    canvas.setFillGray(.08)
    canvas.setFont("Helvetica", 8.4)
    if value > 0:
        canvas.drawString(end + 4, y - 3, f"{value:+.3f}")
    else:
        canvas.drawRightString(end - 4, y - 3, f"{value:+.3f}")
canvas.setFont("Helvetica", 8.5)
canvas.drawCentredString((left + right)/2, 1, "Change in mean score (points per negotiation)")
canvas.save()
