"""Generate both tables and grayscale vector figures from published audit data."""
import csv
import json
from pathlib import Path
from statistics import mean

from reportlab.pdfgen.canvas import Canvas

PAPER = Path(__file__).resolve().parent
SPLITS = {"paper": "Original", "holdout": "Holdout"}
CONDITIONS = {
    "ordinary": "Ordinary bids",
    "longer window": "Extended deadline",
    "budget bid": "Disclosed budget",
}
SUITES = {
    "public": "Public benchmark",
    "stress": "Independent stress buyers",
    "transfer": "Additional buying styles",
    "unseen": "Randomized buying windows",
}
TEX_BREAK = r" \\"


def scores(batch):
    return [f"{mean(float(r[k]) for r in batch):.2f}" for k in ("old", "new", "bound")]


def write_tables(records):
    controls = []
    for split, sample in SPLITS.items():
        if controls:
            controls.append(r"\midrule")
        for arm, label in CONDITIONS.items():
            batch = [r for r in records if r["split"] == split and r["arm"] == arm
                     and r["buyer"] == "private_window"]
            controls.append(" & ".join([sample, label, f"{len(batch):,}", *scores(batch)]) + TEX_BREAK)

    ordinary = [r for r in records if r["split"] == "holdout" and r["arm"] == "ordinary"]
    suites = []
    for key, label in SUITES.items():
        batch = [r for r in ordinary if r["suite"] == key]
        suites.append(" & ".join([label, f"{len(batch):,}", *scores(batch)]) + TEX_BREAK)
    suites.extend([r"\midrule", " & ".join(["All ordinary cases", f"{len(ordinary):,}", *scores(ordinary)]) + TEX_BREAK])

    with (PAPER / "results.tex").open("w", encoding="ascii", newline="\n") as output:
        for name, rows in (("ControlRows", controls), ("SuiteRows", suites)):
            output.write("\\newcommand{\\" + name + "}{%\n" + "\n".join(rows) + "\n}\n")


def label(canvas, x, y, value, *, size=9, align="left", bold=False):
    canvas.setFillGray(.12)
    canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    draw = {"left": canvas.drawString, "center": canvas.drawCentredString, "right": canvas.drawRightString}
    draw[align](x, y, value)


def marker(canvas, x, y, kind):
    canvas.setFillGray(1 if kind == "open" else .15)
    canvas.setStrokeGray(.15)
    if kind == "square":
        canvas.rect(x - 2.5, y - 2.5, 5, 5, stroke=1, fill=1)
    else:
        canvas.circle(x, y, 2.4, stroke=1, fill=1)


def draw_trace():
    replay = json.loads((PAPER / "case-40111-neg002.json").read_text(encoding="ascii"))
    old, updated = replay["versions"]
    canvas = Canvas(str(PAPER / "bid-trace.pdf"), pagesize=(408, 177), invariant=True)
    canvas.setTitle("Buyer bids and seller responses by round")
    left, right, bottom, top = 48, 392, 36, 143

    def x(turn):
        return left + 7 + (right - left - 24) * (turn - 1) / 7

    def y(price):
        return bottom + (top - bottom) * (price - 1100) / 750

    label(canvas, left, 152, "Price (INR for one item)", bold=True)
    for price in (1100, 1300, 1500, 1700, 1850):
        canvas.setStrokeGray(.86)
        canvas.setLineWidth(.4)
        canvas.line(left, y(price), right, y(price))
        label(canvas, left - 7, y(price) - 3, f"{price:,}", align="right")
    canvas.setStrokeGray(.35)
    canvas.line(left, bottom, right, bottom)
    canvas.line(left, bottom, left, top)
    for turn in range(1, 9):
        label(canvas, x(turn), 22, str(turn), align="center")

    canvas.setDash(1, 2)
    canvas.line(left, y(replay["floor"]), right, y(replay["floor"]))
    canvas.setDash()
    label(canvas, right - 1, y(replay["floor"]) - 12, "Legal floor 1,350", align="right")

    styles = (
        (old, "buyer", "open", (3, 2), 49, "Buyer bid"),
        (old, "seller", "circle", (), 151, "Bidglass 3.0 quote"),
        (updated, "seller", "square", (7, 3), 283, "Bidglass 3.1 quote"),
    )
    for version, party, kind, dash, legend, title in styles:
        coords = [(x(r["round"]), y(r["price"])) for r in version["rounds"]
                  if r["from"] == party and r["price"] is not None]
        canvas.setStrokeGray(.32 if dash else .13)
        canvas.setLineWidth(.8 if dash else 1.2)
        canvas.setDash(dash)
        canvas.line(legend, 168, legend + 22, 168)
        for start, end in zip(coords, coords[1:]):
            canvas.line(*start, *end)
        canvas.setDash()
        for cx, cy in [*coords, (legend + 11, 168)]:
            marker(canvas, cx, cy, kind)
        label(canvas, legend + 27, 165, title)

    accept = next(r for r in updated["rounds"] if r["action"] == "accept")
    bid = next(r["price"] for r in updated["rounds"]
               if r["round"] == accept["round"] and r["from"] == "buyer")
    ax, ay = x(accept["round"]), y(bid)
    canvas.setFillGray(.15)
    diamond = canvas.beginPath()
    diamond.moveTo(ax, ay + 4)
    diamond.lineTo(ax + 4, ay)
    diamond.lineTo(ax, ay - 4)
    diamond.lineTo(ax - 4, ay)
    diamond.close()
    canvas.drawPath(diamond, fill=1, stroke=0)
    canvas.line(ax, ay - 5, ax, ay - 10)
    label(canvas, ax, ay - 19, "3.1 accepts at 1,525", bold=True, align="center")
    final_quote = next(r for r in reversed(old["rounds"]) if r["action"] == "offer")
    label(canvas, x(final_quote["round"]), y(final_quote["price"]) + 11,
          f'{final_quote["price"]:,.2f}', align="center")
    walk = next(r for r in old["rounds"] if r["action"] == "walk_away")
    wx = x(walk["round"])
    canvas.line(wx, bottom, wx, bottom + 10)
    label(canvas, right, bottom + 14, "Buyer leaves", bold=True, align="right")
    label(canvas, (left + right) / 2, 6, "Negotiation round", align="center")
    canvas.save()


def draw_profit_change(records):
    batch = [r for r in records if r["split"] == "holdout" and r["arm"] == "ordinary"]
    groups = [("0", "1", "Recovered sales"), ("1", "1", "Closed by both"), ("1", "0", "Lost sale")]
    steps = []
    for previous, current, title in groups:
        group = [r for r in batch if (r["old_closed"], r["new_closed"]) == (previous, current)]
        change = sum(float(r["new"]) - float(r["old"]) for r in group) / len(batch)
        steps.append((title, change, len(group)))
    assert sum(count for _, _, count in steps) + sum(r["old_closed"] == r["new_closed"] == "0" for r in batch) == len(batch)

    canvas = Canvas(str(PAPER / "profit-change.pdf"), pagesize=(408, 155), invariant=True)
    canvas.setTitle("How the mean ordinary holdout score changed")

    def y(value):
        return 46 + (value - 60.14) / .24 * 93

    xs = (51, 126, 204, 282, 358)
    width = 46
    base = mean(float(r["old"]) for r in batch)
    values = [base]
    for _, delta, _ in steps:
        values.append(values[-1] + delta)
    assert abs(values[-1] - mean(float(r["new"]) for r in batch)) < 1e-8

    label(canvas, 29, 146, "Mean ordinary holdout score (points)", bold=True)
    for tick in (60.15, 60.20, 60.25, 60.30, 60.35):
        label(canvas, 27, y(tick) - 3, f"{tick:.2f}", align="right", size=8)
        canvas.setStrokeGray(.86)
        canvas.setLineWidth(.45)
        canvas.line(30, y(tick), 396, y(tick))
    canvas.setStrokeGray(.43)
    canvas.setDash(2, 2)
    for x1, x2, value in zip(xs, xs[1:], values):
        canvas.line(x1 + width/2, y(value), x2 - width/2, y(value))
    canvas.setDash()

    for x, score, title in ((xs[0], base, "Bidglass 3.0"), (xs[-1], values[-1], "Bidglass 3.1")):
        canvas.setFillGray(.18)
        canvas.rect(x - width/2, y(60.14), width, y(score) - y(60.14), stroke=0, fill=1)
        label(canvas, x, y(score) + 4, f"{score:.2f}", align="center", bold=True)
        label(canvas, x, 28, title, align="center", bold=True)

    for i, (title, delta, count) in enumerate(steps, start=1):
        x = xs[i]
        low, high = sorted((y(values[i - 1]), y(values[i])))
        canvas.setStrokeGray(.28)
        canvas.setFillGray(.94 if delta > 0 else .56)
        canvas.rect(x - width / 2, low, width, high - low, stroke=1, fill=1)
        label(canvas, x, high + 5, f"{delta:+.3f}", align="center", bold=True)
        label(canvas, x, 28, title, align="center")
        label(canvas, x, 14, f"{count:,} case" + ("s" if count != 1 else ""), align="center", size=8)
    canvas.save()


def main():
    with (PAPER.parent / "evidence" / "repair-pairs.csv").open(newline="", encoding="ascii") as stream:
        records = list(csv.DictReader(stream))
    write_tables(records)
    draw_trace()
    draw_profit_change(records)


if __name__ == "__main__":
    main()
