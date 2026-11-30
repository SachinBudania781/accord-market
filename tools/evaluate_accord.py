"""Run the unchanged evaluator engine against an external organizer kit."""

import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="extracted organizer kit directory")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    parser.add_argument("--seller-directory", type=Path, default=ROOT, help="seller source directory for comparing releases")
    parser.add_argument("--mode", choices=("public", "stress", "transfer", "unseen", "erratic"), default="public")
    parser.add_argument("--audit-bound", action="store_true", help="Check every recorded seller score against the offline oracle")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--count", type=int, default=210)
    parser.add_argument("--prior", type=Path, help="optional local prior seller, loaded by module path")
    options = parser.parse_args()
    sys.path[:0] = [str(options.seller_directory.resolve()), str(options.kit.resolve())]
    import buyers
    import evaluate
    import example_seller
    import harness
    import seller
    import stress_buyers
    import transfer_buyers
    import unseen_buyers
    import erratic_buyers
    from score_bound import optimistic_value

    if not options.kit.joinpath("evaluate.py").is_file():
        parser.error("--kit must point to the extracted organizer starter kit")
    classes = {"baseline": example_seller.Seller, "accord": seller.Seller}
    if options.prior:
        sys.path.append(str(options.prior.resolve().parent))
        import importlib
        classes["prior"] = importlib.import_module(options.prior.stem).Seller

    store, policy = harness.load_store(), harness.load_policy()
    opponents = {"public": buyers.BUYERS, "stress": stress_buyers.BUYERS, "transfer": transfer_buyers.BUYERS,
                 "unseen": unseen_buyers.BUYERS,
                 "erratic": erratic_buyers.BUYERS}[options.mode]
    options.output.mkdir(exist_ok=True, parents=True)
    runs = []
    for seed in options.seeds:
        scenarios = buyers.make_scenarios(store, policy, options.count, seed, opponents)
        summaries = {}
        for key, cls in classes.items():
            rows, transcripts, times = evaluate.run(cls, scenarios, opponents, store, policy)
            if options.audit_bound and key == "accord":
                for row, case, trace in zip(rows, scenarios, transcripts):
                    assert row["id"] == case["id"] and row["score"] <= optimistic_value(case, store, policy, options.mode) + 1e-7
                    assert not any("error" in m for m in trace["transcript"] if m["from"] == "seller")
            summary = evaluate.summarise(rows)
            summary["p95_ms"] = sorted(times)[int(.95 * (len(times) - 1))] * 1000
            summary["mean_ms"] = statistics.mean(times) * 1000
            summary["by_buyer"] = {buyer: evaluate.summarise([r for r in rows if r["buyer"] == buyer]) for buyer in opponents}
            summaries[key] = summary
            if key == "accord" and seed == options.seeds[0]:
                with (options.output / f"{options.mode}-transcripts.jsonl").open("w", encoding="utf-8") as output:
                    for row, run in zip(rows, transcripts):
                        output.write(json.dumps({**row, "transcript": run["transcript"]}, ensure_ascii=False) + "\n")
        print(seed, {key: round(value["score"], 2) for key, value in summaries.items()}, flush=True)
        runs.append({"seed": seed, **summaries})
    save(options.output / f"{options.mode}-benchmark.json", {"suite": options.mode, "runs": runs})


if __name__ == "__main__":
    main()
