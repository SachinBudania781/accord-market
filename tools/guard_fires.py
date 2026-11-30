"""Count how often the off-model guard fires, per suite and buyer type, over 16 seeds.

The guard must never fire on the buyer types Bidglass was fitted and tested on, so that
every published score stays the same. It should fire on the LLM-style erratic buyers.

    python tools/guard_fires.py --kit /path/to/ps2-selling-to-machines
"""

import argparse
import collections
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (0, 734087, 891019, 967919) + tuple(range(1, 13))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(args.kit.resolve())]
    import buyers
    import erratic_buyers
    import harness
    import stress_buyers
    import transfer_buyers
    import unseen_buyers
    from seller import Seller

    store, policy = harness.load_store(), harness.load_policy()
    suites = (("public", buyers), ("stress", stress_buyers), ("transfer", transfer_buyers),
              ("unseen", unseen_buyers), ("erratic", erratic_buyers))
    for name, module in suites:
        fired, played = collections.Counter(), collections.Counter()
        for seed in SEEDS:
            for case in buyers.make_scenarios(store, policy, 210, seed, module.BUYERS):
                seller = Seller(store, policy)
                buyer = module.BUYERS[case["buyer"]](case, store, random.Random(case["seed"]))
                harness.run_negotiation(seller, buyer, store, policy, case["id"])
                played[case["buyer"]] += 1
                if seller.off_model:
                    fired[(case["buyer"], seller.off_model)] += 1
        print(f"{name}: guard fired in {sum(fired.values())} of {sum(played.values())} negotiations")
        for (buyer, signal), count in sorted(fired.items()):
            print(f"  {buyer:<15} {signal:<16} {count} of {played[buyer]}")


if __name__ == "__main__":
    main()
