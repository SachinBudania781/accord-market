"""Check that buyer wording and line order never change a Bidglass decision.

Each negotiation is played through the organizer's harness. Every buyer message is then
replayed into two fresh sellers: one gets the original message, the other gets the same
structured offer with neutral text ("Please review the prices shown.") and its lines in
reverse order. Every reply and every decision record must match.

    python tools/neutral_text_check.py --kit /path/to/ps2-selling-to-machines
    python tools/neutral_text_check.py --kit /path/to/ps2-selling-to-machines --erratic
"""

import argparse
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
HOLDOUT_SEEDS = (734087, 891019, 967919)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--erratic", action="store_true", help="check the LLM-style erratic buyers instead")
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(args.kit.resolve())]
    import buyers
    import harness
    import stress_buyers
    import transfer_buyers
    import unseen_buyers
    import erratic_buyers
    from seller import Seller

    store, policy = harness.load_store(), harness.load_policy()
    runs = [("default run", buyers.BUYERS, 210, (0,))]
    runs += [(name, opp, n, HOLDOUT_SEEDS) for name, opp, n in (
        ("public holdout", buyers.BUYERS, 210), ("stress holdout", stress_buyers.BUYERS, 350),
        ("transfer holdout", transfer_buyers.BUYERS, 240), ("unseen holdout", unseen_buyers.BUYERS, 240))]
    if args.erratic:
        runs = [("erratic holdout", erratic_buyers.BUYERS, 240, HOLDOUT_SEEDS)]
    grand = 0
    for name, opponents, count, seeds in runs:
        negotiations = turns = 0
        for seed in seeds:
            for case in buyers.make_scenarios(store, policy, count, seed, opponents):
                buyer = opponents[case["buyer"]](case, store, random.Random(case["seed"]))
                log = harness.run_negotiation(Seller(store, policy), buyer, store, policy, case["id"])["transcript"]
                original, neutral = Seller(store, policy), Seller(store, policy)
                for incoming, logged in zip(log[::2], log[1::2]):
                    message = {k: v for k, v in incoming.items() if k != "from"}
                    plain = {**message, "text": "Please review the prices shown."}
                    if isinstance(plain.get("items"), list):
                        plain["items"] = list(reversed(plain["items"]))
                    reply = original.respond(json.loads(json.dumps(message)))
                    assert reply == {k: v for k, v in logged.items() if k not in ("from", "round", "violations")}
                    assert reply == neutral.respond(json.loads(json.dumps(plain))), (name, seed, case["id"])
                    assert original.audit == neutral.audit, (name, seed, case["id"])
                    turns += 1
                negotiations += 1
        grand += negotiations
        print(f"{name}: {negotiations} negotiations, {turns} seller turns, all decisions identical")
    print(f"total: {grand} negotiations")


if __name__ == "__main__":
    main()
