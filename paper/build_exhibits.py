"""Write paper/results.tex: every number in the abstract, read from the committed outputs."""
import json
from pathlib import Path
import re

PAPER = Path(__file__).resolve().parent
ROOT = PAPER.parent

default = json.loads((ROOT / "outputs" / "default-run.json").read_text(encoding="utf-8"))
holdout = json.loads((ROOT / "evidence" / "repair-comparison.json").read_text(encoding="utf-8"))["holdout"]["all"]
neutral = (ROOT / "outputs" / "neutral-text-check.txt").read_text(encoding="utf-8")
ours, base = default["bidglass"], default["baseline"]

turns = sum(int(n) for n in re.findall(r"(\d+) seller turns, all decisions identical", neutral))
cases = int(re.search(r"total: (\d+) negotiations", neutral).group(1))
lines = sum(len((ROOT / name).read_text(encoding="utf-8").splitlines())
            for name in ("seller.py", "forecast.py", "planner.py", "bid_trend.py"))
assert ours["policy"] == ours["truth"] == ours["deadlocks"] == 0
assert holdout["policy"] == holdout["truth"] == holdout["deadlocks"] == 0
assert ours["deals"] == ours["feasible"]

values = {
    "DefaultScore": f"{ours['score']:.2f}",
    "BaselineScore": f"{base['score']:.2f}",
    "DefaultCeiling": f"{default['ceiling']:.2f}",
    "DefaultDeals": f"{ours['deals']}",
    "DefaultMargin": f"{100 * ours['margin_kept']:.0f}\\%",
    "BaselineMargin": f"{100 * base['margin_kept']:.0f}\\%",
    "BaselineDeadlocks": f"{base['deadlocks']}",
    "HoldoutCases": f"{holdout['n']:,}",
    "HoldoutScore": f"{holdout['new']:.2f}",
    "HoldoutCeiling": f"{holdout['bound']:.2f}",
    "NeutralTurns": f"{turns:,}",
    "NeutralCases": f"{cases:,}",
    "CodeLines": f"{lines:,}",
}
rows = [
    f"Default run, Bidglass 3.1 & 210 & {ours['score']:.2f} & {default['ceiling']:.2f}" + r" \\",
    f"Default run, kit example seller & 210 & {base['score']:.2f} & {default['ceiling']:.2f}" + r" \\",
    f"Held-out seeds, fourteen buyer types & {holdout['n']:,} & {holdout['new']:.2f} & {holdout['bound']:.2f}" + r" \\",
]
with (PAPER / "results.tex").open("w", encoding="ascii", newline="\n") as output:
    for name, value in values.items():
        output.write(f"\\newcommand{{\\{name}}}{{{value}}}\n")
    output.write("\\newcommand{\\ScoreRows}{%\n" + "\n".join(rows) + "\n}\n")
print((PAPER / "results.tex").read_text(encoding="ascii"))
