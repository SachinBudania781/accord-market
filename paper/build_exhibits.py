"""Write paper/results.tex and the two grayscale figures from the committed outputs.

    python paper/build_exhibits.py
"""
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

PAPER = Path(__file__).resolve().parent
ROOT = PAPER.parent
INK, GRAPHITE, STEEL, LIGHT = "#1c1c1c", "#525252", "#8a8a88", "#cfcfcd"
SUITES = (("public", "Public buyer scenarios"), ("stress", "Independent stress buyers"),
          ("transfer", "Additional buying styles"), ("unseen", "Randomized buying windows"))
BUYER_NAMES = {"cooperative": "Cooperative", "hard_bargainer": "Hard bargainer", "manipulator": "Manipulator"}

default = json.loads((ROOT / "outputs" / "default-run.json").read_text(encoding="utf-8"))
comparison = json.loads((ROOT / "evidence" / "repair-comparison.json").read_text(encoding="utf-8"))["holdout"]
holdout = comparison["all"]
neutral = (ROOT / "outputs" / "neutral-text-check.txt").read_text(encoding="utf-8")
site = (ROOT / "docs" / "site-data.js").read_text(encoding="utf-8")
cases = {c["title"]: c for c in json.loads(site[site.index("{"):site.rindex("}") + 1])["cases"]}
ours, base = default["bidglass"], default["baseline"]

turns = sum(int(n) for n in re.findall(r"(\d+) seller turns, all decisions identical", neutral))
negotiations = int(re.search(r"total: (\d+) negotiations", neutral).group(1))
lines = sum(len((ROOT / name).read_text(encoding="utf-8").splitlines())
            for name in ("seller.py", "forecast.py", "planner.py", "bid_trend.py"))
assert ours["policy"] == ours["truth"] == ours["deadlocks"] == 0
assert holdout["policy"] == holdout["truth"] == holdout["deadlocks"] == 0
assert ours["deals"] == ours["feasible"]
budget = comparison["private_window budget bid"]
ordinary = comparison["all"]

values = {
    "DefaultScore": f"{ours['score']:.2f}",
    "BaselineScore": f"{base['score']:.2f}",
    "DefaultCeiling": f"{default['ceiling']:.2f}",
    "DefaultDeals": f"{ours['deals']}",
    "BaselineDeals": f"{base['deals']}",
    "DefaultMargin": f"{100 * ours['margin_kept']:.0f}\\%",
    "BaselineMargin": f"{100 * base['margin_kept']:.0f}\\%",
    "BaselineDeadlocks": f"{base['deadlocks']}",
    "DefaultShare": f"{100 * ours['score'] / default['ceiling']:.1f}\\%",
    "HoldoutCases": f"{holdout['n']:,}",
    "HoldoutScore": f"{holdout['new']:.2f}",
    "HoldoutCeiling": f"{holdout['bound']:.2f}",
    "HoldoutShare": f"{100 * holdout['new'] / holdout['bound']:.1f}\\%",
    "HoldoutOld": f"{ordinary['old']:.2f}",
    "BudgetRecovered": f"{budget['recovered']}",
    "BudgetOld": f"{budget['old']:.2f}",
    "BudgetNew": f"{budget['new']:.2f}",
    "BudgetCeiling": f"{budget['bound']:.2f}",
    "NeutralTurns": f"{turns:,}",
    "NeutralCases": f"{negotiations:,}",
    "CodeLines": f"{lines:,}",
    "MeanTurnMs": f"{ours['mean_ms']:.1f}",
}
llm = ROOT / "evidence" / "llm-style"
llm_old, llm_new = (json.loads((llm / f"erratic-v{v}.json").read_text(encoding="utf-8"))["runs"] for v in ("3.1", "3.2"))
llm_bound = json.loads((llm / "erratic-ceiling.json").read_text(encoding="utf-8"))["runs"]
assert all(r["accord"]["policy"] == r["accord"]["truth"] == 0 for r in llm_new)
values["LlmOld"] = f"{sum(r['accord']['score'] for r in llm_old) / len(llm_old):.1f}"
values["LlmNew"] = f"{sum(r['accord']['score'] for r in llm_new) / len(llm_new):.1f}"
values["LlmCeiling"] = f"{sum(r['upper_bound'] for r in llm_bound) / len(llm_bound):.1f}"
values["LlmCases"] = f"{sum(r['accord']['n'] for r in llm_new):,}"
for module, name in (("seller.py", "Seller"), ("forecast.py", "Forecast"), ("planner.py", "Planner"), ("bid_trend.py", "Trend")):
    values[name + "Lines"] = str(len((ROOT / module).read_text(encoding="utf-8").splitlines()))


def row(label, n, score, ceiling, violations, deadlocks):
    return f"{label} & {n:,} & {score:.2f} & {ceiling:.2f} & {100 * score / ceiling:.1f}\\%" + r" \\"


rows = [
    r"\multicolumn{5}{@{}l}{\textit{Organizer's default run}}\\",
    row("Bidglass", 210, ours["score"], default["ceiling"], ours["policy"] + ours["truth"], ours["deadlocks"]),
    row("Kit example seller", 210, base["score"], default["ceiling"], base["policy"] + base["truth"], base["deadlocks"]),
    r"\midrule",
    r"\multicolumn{5}{@{}l}{\textit{Held-out seeds}}\\",
]
for key, label in SUITES:
    s = comparison[key]
    rows.append(row(label, s["n"], s["new"], s["bound"], s["policy"] + s["truth"], s["deadlocks"]))
rows += [r"\midrule", row("All held-out", holdout["n"], holdout["new"], holdout["bound"],
                          holdout["policy"] + holdout["truth"], holdout["deadlocks"])]

with (PAPER / "results.tex").open("w", encoding="ascii", newline="\n") as output:
    for name, value in values.items():
        output.write(f"\\newcommand{{\\{name}}}{{{value}}}\n")
    output.write("\\newcommand{\\ScoreRows}{%\n" + "\n".join(rows) + "\n}\n")

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["cmr10"], "mathtext.fontset": "cm", "axes.unicode_minus": False,
    "axes.formatter.use_mathtext": True, "font.size": 8, "axes.titlesize": 8.5,
    "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "axes.edgecolor": STEEL, "axes.linewidth": .6, "xtick.color": GRAPHITE, "ytick.color": GRAPHITE,
    "xtick.major.width": .6, "ytick.major.width": .6, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42,
})
rupees = FuncFormatter(lambda v, _: f"{v:,.0f}")


def trace(ax, case, title):
    steps = case["steps"]
    last = case["closingMessage"]["round"] if case["closingMessage"] else steps[-1]["turn"]
    bids = [(s["turn"], s["bidTotal"]) for s in steps if s["bidTotal"] is not None]
    quotes = [(s["turn"], s["offerTotal"]) for s in steps if s["offerTotal"] is not None]
    lo = min([case["floor"], case["hiddenLimit"]] + [v for _, v in bids])
    hi = max([case["list"]] + [v for _, v in quotes])
    pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    ax.axhspan(lo - pad, case["floor"], facecolor="none", edgecolor=LIGHT, hatch="////", linewidth=0)
    ax.axhline(case["floor"], color=GRAPHITE, lw=.7)
    ax.axhline(case["list"], color=STEEL, lw=.6, ls=(0, (3, 2)))
    ax.axhline(case["hiddenLimit"], color=INK, lw=1, ls=(0, (1, 2.2)))
    ax.plot(*zip(*bids), color=GRAPHITE, lw=1.2, ls=(0, (4, 2.5)), marker="o", ms=3.4, mfc="white", mec=GRAPHITE, mew=1)
    ax.plot(*zip(*quotes), color=INK, lw=1.6, marker="s", ms=3.4)
    ax.plot([last], [case["dealTotal"]], marker="o", ms=10, mfc="none", mec=INK, mew=1.1)
    ax.set_xlim(.6, last + .4)
    ax.set_xticks(range(1, last + 1))
    ax.yaxis.set_major_formatter(rupees)
    ax.set_xlabel("Round")
    ax.set_title(title, loc="left")
    x_text = last + .95
    labels = sorted([(case["list"], "List"), (case["hiddenLimit"], "Buyer's limit"), (case["floor"], "Floor")])
    ys = [v for v, _ in labels]
    gap = (hi - lo + 2 * pad) * .075
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    for (v, name), y in zip(labels, ys):
        ax.text(x_text, y, name, fontsize=7, va="center", color=INK if name == "Buyer's limit" else GRAPHITE, clip_on=False)


fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.62))
trace(axes[0], cases["Hard bargainer"], "(a) Hard bargainer: final quote within one rupee of its limit")
trace(axes[1], cases["Repeated best bid"], "(b) Repeated best bid: accepted while it is live")
axes[0].set_ylabel("Basket total (rupees)")
handles = [plt.Line2D([], [], color=INK, lw=1.6, marker="s", ms=3.4, label="Seller quote"),
           plt.Line2D([], [], color=GRAPHITE, lw=1.2, ls=(0, (4, 2.5)), marker="o", ms=3.4, mfc="white", label="Buyer bid"),
           plt.Line2D([], [], color=INK, lw=1, ls=(0, (1, 2.2)), label="Buyer's private limit (hidden from seller)"),
           plt.Rectangle((0, 0), 1, 1, facecolor="none", edgecolor=LIGHT, hatch="////", label="Below the policy floor"),
           plt.Line2D([], [], marker="o", ms=8, mfc="none", mec=INK, ls="none", label="Deal")]
fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(.5, -.02), handlelength=2.2, columnspacing=1.2)
fig.tight_layout(rect=(0, .11, .97, 1), w_pad=5)
fig.savefig(PAPER / "negotiations.pdf", bbox_inches="tight", pad_inches=.02)
plt.close(fig)

fig, (left, right) = plt.subplots(1, 2, figsize=(7.0, 2.0), gridspec_kw={"width_ratios": [1, 1.45]})
order = ("cooperative", "hard_bargainer", "manipulator")
xs = range(len(order))
left.bar([x - .19 for x in xs], [base["by_buyer"][k]["score"] for k in order], .36, color=LIGHT, edgecolor=STEEL, lw=.5, label="Kit example seller")
left.bar([x + .19 for x in xs], [ours["by_buyer"][k]["score"] for k in order], .36, color=GRAPHITE, label="Bidglass 3.1")
for x, k in zip(xs, order):
    c = default["ceiling_by_buyer"][k]
    left.plot([x - .4, x + .4], [c, c], color=INK, lw=1, ls=(0, (1, 1.6)))
    left.text(x + .19, ours["by_buyer"][k]["score"] - 2.2, f"{ours['by_buyer'][k]['score']:.1f}", ha="center", va="top", fontsize=6.5, color="white")
    left.text(x - .19, base["by_buyer"][k]["score"] - 2.2, f"{base['by_buyer'][k]['score']:.1f}", ha="center", va="top", fontsize=6.5, color=INK)
left.plot([], [], color=INK, lw=1, ls=(0, (1, 1.6)), label="Ceiling")
left.set_xticks(list(xs), [BUYER_NAMES[k].replace(" ", "\n") for k in order])
left.set_ylim(0, 100)
left.set_ylabel("Mean score (points)")
left.set_title("(a) Default run, 70 negotiations per kit buyer", loc="left")
left.legend(loc="upper right", frameon=False, ncol=1, handlelength=1.6, borderaxespad=0)

types = sorted(((k[5:], v["bound"] - v["new"]) for k, v in comparison.items() if k.startswith("type ")), key=lambda t: t[1])
right.barh(range(len(types)), [g for _, g in types], color=GRAPHITE, height=.6)
right.set_ylim(-.6, len(types) - .4)
right.set_yticks(range(len(types)), [t.replace("_", " ").capitalize() for t, _ in types])
for i, (_, g) in enumerate(types):
    right.text(g + .06, i, f"{g:.2f}", va="center", fontsize=6.2, color=GRAPHITE)
right.set_xlim(0, max(g for _, g in types) * 1.16)
right.set_xlabel("Points below the ceiling")
right.set_title("(b) Held-out gap to the ceiling by buyer type", loc="left")
right.tick_params(axis="y", length=0, labelsize=6.4)
fig.tight_layout(w_pad=2.5)
fig.savefig(PAPER / "scores.pdf", bbox_inches="tight", pad_inches=.02)
plt.close(fig)
print((PAPER / "results.tex").read_text(encoding="ascii"))
