"""Replay the default run and the held-out sets with two seller versions and compare transcripts.

    python tools/replay_compare.py --kit /path/to/kit --old /path/to/old/seller.py
"""

import argparse
import importlib.util
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
HOLDOUT_SEEDS = (734087, 891019, 967919)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--old", type=Path, required=True, help="seller.py of the earlier version")
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(args.kit.resolve())]
    import buyers
    import harness
    import stress_buyers
    import transfer_buyers
    import unseen_buyers
    import seller as new
    spec = importlib.util.spec_from_file_location("old_seller", args.old)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)

    store, policy = harness.load_store(), harness.load_policy()
    runs = [("default run", buyers.BUYERS, 210, (0,))]
    runs += [(name, opp, n, HOLDOUT_SEEDS) for name, opp, n in (
        ("public holdout", buyers.BUYERS, 210), ("stress holdout", stress_buyers.BUYERS, 350),
        ("transfer holdout", transfer_buyers.BUYERS, 240), ("unseen holdout", unseen_buyers.BUYERS, 240))]
    total = 0
    for name, opponents, count, seeds in runs:
        played = 0
        for seed in seeds:
            for case in buyers.make_scenarios(store, policy, count, seed, opponents):
                logs = []
                for module in (old, new):
                    buyer = opponents[case["buyer"]](case, store, random.Random(case["seed"]))
                    logs.append(json.dumps(harness.run_negotiation(module.Seller(store, policy), buyer, store, policy, case["id"])))
                assert logs[0] == logs[1], (name, seed, case["id"])
                played += 1
        total += played
        print(f"{name}: {played} negotiations, identical transcripts")
    print(f"total: {total} negotiations")


if __name__ == "__main__":
    main()
