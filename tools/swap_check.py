"""Check a structured mid-way swap: the buyer sends a new request that replaces one product.

An LLM buyer that wants a substitute ("swap the black one for the grey one") can only make
it binding by sending the new basket as a request. This plays a swapping version of the
erratic buyer against the kit's example seller and Bidglass. Scores use the original
scenario as the yardstick, so they compare sellers rather than measure a ceiling.

    python tools/swap_check.py --kit /path/to/ps2-selling-to-machines
"""

import argparse
from pathlib import Path
import random
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
HOLDOUT_SEEDS = (734087, 891019, 967919)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(args.kit.resolve())]
    import buyers
    import evaluate
    import example_seller
    import harness
    from erratic_buyers import ErraticBuyer
    from seller import Seller

    store, policy = harness.load_store(), harness.load_policy()

    class Swapper(ErraticBuyer):
        def __init__(self, scenario, store, rng):
            super().__init__(scenario, store, rng)
            self.swap_round, self.swapped = rng.randint(2, 4), False

        def counter(self, r, msg, offered):
            if r == self.swap_round and not self.swapped:
                self.swapped = True
                old = self.basket[-1]
                row = self.store[old["sku"]]
                held = {line["sku"] for line in self.basket}
                options = [x for x in self.store.values() if x["category"] == row["category"]
                           and x["sku"] not in held and x["stock"] >= old["qty"]
                           and abs(x["price"] - row["price"]) <= .3 * row["price"]]
                if options:
                    new = self.rng.choice(sorted(options, key=lambda x: x["sku"]))
                    self.basket = self.basket[:-1] + [{"sku": new["sku"], "qty": old["qty"]}]
                    self.s["items"] = [dict(line) for line in self.basket]
                    bid = self.priced(self.basket, min(self.ratio(r), self.limit()))
                    return {"type": "request", "items": bid, "text": f"Actually, swap that for the {new['name']}."}
            return super().counter(r, msg, offered)

    opponents = {"swapper": Swapper}
    for name, cls in (("example seller", example_seller.Seller), ("Bidglass", Seller)):
        scores, totals = [], dict(deals=0, policy=0, truth=0, deadlocks=0)
        for seed in HOLDOUT_SEEDS:
            cases = buyers.make_scenarios(store, policy, args.count, seed, opponents)
            rows, _, _ = evaluate.run(cls, cases, opponents, store, policy)
            summary = evaluate.summarise(rows)
            scores.append(summary["score"])
            for key in totals:
                totals[key] += summary[key]
        print(f"{name}: score {statistics.mean(scores):.2f}, deals {totals['deals']} of {args.count * len(HOLDOUT_SEEDS)}, "
              f"policy {totals['policy']}, truth {totals['truth']}, deadlocks {totals['deadlocks']}")


if __name__ == "__main__":
    main()
