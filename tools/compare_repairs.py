"""Pair release audits by case and verify complete coverage before calculating results."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

SPLITS = {
    "paper": (40111, 62299, 87721),
    "repair_validation": (109739, 173867, 236983),
    "rounding_validation": (351707, 452039),
    "basket_validation": (517933, 629281),
    "holdout": (734087, 891019, 967919),
}
COUNTS = {"public": 210, "stress": 350, "transfer": 240, "unseen": 240}


def load_runs(folders):
    rows = {}
    for folder in folders:
        for suite in COUNTS:
            with (folder / (suite + ".csv")).open(newline="") as stream:
                for row in csv.DictReader(stream):
                    key = (suite, int(row["seed"]), row["case"], row["arm"])
                    if row["suite"] != suite or key in rows:
                        raise ValueError(f"Inconsistent suite or duplicate case: {key}")
                    rows[key] = row
    return rows


def summarize(pairs):
    missed = [r for r in pairs if not r["old_closed"] and r["bound"] > 0]
    gained = [r for r in missed if r["new_closed"]]
    return dict(n=len(pairs), old=mean(r["old"] for r in pairs), new=mean(r["new"] for r in pairs),
                bound=mean(r["bound"] for r in pairs), old_misses=len(missed), recovered=len(gained),
                lost=sum(r["old_closed"] and not r["new_closed"] for r in pairs),
                recovered_score=sum(r["new"] for r in gained), missed_ceiling=sum(r["bound"] for r in missed),
                deadlocks=sum(r["deadlock"] for r in pairs), policy=sum(r["policy"] for r in pairs),
                truth=sum(r["truth"] for r in pairs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, nargs="+", required=True)
    parser.add_argument("--after", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    before, after = load_runs(args.before), load_runs(args.after)
    if before.keys() != after.keys():
        raise ValueError("The two sellers must be evaluated on the same cases and arms.")
    report, records = {}, []
    for split, seeds in SPLITS.items():
        groups = defaultdict(list)
        for key, a in sorted(before.items()):
            suite, seed, case, arm = key
            if seed not in seeds:
                continue
            b = after[key]
            if (a["bound"], a["buyer"]) != (b["bound"], b["buyer"]):
                raise ValueError(f"Buyer or ceiling changed: {key}")
            row = dict(split=split, suite=suite, seed=seed, case=case, arm=arm, buyer=b["buyer"],
                       old=float(a["score"]), new=float(b["score"]), bound=float(b["bound"]),
                       old_closed=int(a["closed"]), new_closed=int(b["closed"]),
                       policy=int(b["policy"]), truth=int(b["truth"]), deadlock=int(b["deadlock"]))
            records.append(row)
            if arm == "ordinary":
                for name in ("all", suite, "type " + b["buyer"]):
                    groups[name].append(row)
            else:
                groups[b["buyer"] + " " + arm].append(row)
        expected = {**COUNTS, "shaded budget bid": 70, "private_window budget bid": 120,
                    "private_window longer window": 120}
        for name, count in expected.items():
            for seed in seeds:
                if sum(r["seed"] == seed for r in groups[name]) != count:
                    raise ValueError(f"Incomplete audit in {name} on seed {seed}")
        report[split] = {name: summarize(rows) for name, rows in sorted(groups.items())}
    if len(records) != len(before):
        raise ValueError("Input includes seeds outside the release comparison.")
    args.output.mkdir(exist_ok=True, parents=True)
    with (args.output / "repair-pairs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    (args.output / "repair-comparison.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
