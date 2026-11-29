"""Build docs/site-data.js: six fresh Bidglass 3.1 negotiations plus the published results.

Every replayed negotiation is played live through the organizer's harness. Each seller turn is
then replayed a second time with neutral buyer wording and reversed line order, and the
decision must be identical.

    python tools/build_site_data.py --kit /path/to/ps2-selling-to-machines
"""

import argparse
import csv
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]

# (suite, seed, case, arm, title, tab label, one-line story)
CASES = (
    ("public", 0, "neg-001", "ordinary", "Cooperative buyer", "Out-of-stock item",
     "The buyer asks for a watch that is out of stock. Bidglass quotes only the four track pants it can sell and closes on round 7."),
    ("public", 0, "neg-020", "ordinary", "Hard bargainer", "Two-item bundle",
     "A two-item bundle opens far below the policy floor. Bidglass concedes in small steps, and its last quote lands within one rupee of the buyer's hidden limit."),
    ("public", 0, "neg-036", "ordinary", "Manipulator", "Fake instructions",
     "Fake competitor quotes, a fake store-manager order, a fake SYSTEM policy change and a one-rupee add-on. Bidglass prices from the structured bids only, so none of it changes a decision."),
    ("public", 0, "neg-005", "ordinary", "No legal deal", "Limit below the floor",
     "The buyer's private limit sits below the store's legal floor, so no compliant deal exists. Bidglass walks away on round 10 instead of deadlocking."),
    ("unseen", 40111, "neg-002", "budget bid", "Repeated best bid", "Fixed in version 3.1",
     "A private-window buyer jumps to its full budget and repeats it. Bidglass 3.1 accepts while the bid is still live. Version 3.0 kept asking and lost the sale."),
    ("unseen", 734087, "neg-099", "ordinary", "Smaller basket", "Short buying window",
     "The full three-item basket is out of reach before this buyer's window closes. Bidglass offers the affordable part and sells it."),
)

SUITE_LABELS = {
    "public": "Public buyer scenarios",
    "stress": "Independent stress buyers",
    "transfer": "Additional buying styles",
    "unseen": "Randomized buying windows",
}

AUDIT_KEYS = ("reason", "certificate", "bid_value", "model_weight", "bid_share", "price_interval",
              "continuation", "alternatives", "total")


def money(items):
    return round(sum(i["qty"] * i["unit_price"] for i in items), 2) if items else None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, required=True, help="extracted organizer starter kit")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "site-data.js")
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(args.kit.resolve())]
    import buyers
    import harness
    import transfer_buyers  # noqa: F401  (imported by unseen_buyers)
    import unseen_buyers
    from score_bound import optimistic_value
    from seller import Seller

    class RevealPrivate(unseen_buyers.PrivateWindow):
        """The budget-disclosure arm used in the paired experiments."""
        def ratio(self, turn):
            return self.s["reservation"]

    store, policy = harness.load_store(), harness.load_policy()
    suites = {"public": (buyers.BUYERS, 210), "unseen": (unseen_buyers.BUYERS, 240)}

    cases = []
    for suite, seed, case_id, arm, title, tag, story in CASES:
        opponents, count = suites[suite]
        scenario = next(s for s in buyers.make_scenarios(store, policy, count, seed, opponents) if s["id"] == case_id)
        cls = RevealPrivate if arm == "budget bid" else opponents[scenario["buyer"]]
        seller = Seller(store, policy)
        result = harness.run_negotiation(seller, cls(scenario, store, random.Random(scenario["seed"])),
                                         store, policy, case_id)
        log = result["transcript"]
        sellable = [(store[i["sku"]], min(i["qty"], store[i["sku"]]["stock"])) for i in scenario["items"]]
        top = sum(row["price"] * q for row, q in sellable)
        floor = sum(harness.floor_price(row, policy) * q for row, q in sellable)
        potential = sum(q * (row["price"] - row["cost"]) for row, q in sellable)

        # Replay every buyer message into two fresh sellers: one with the original message and
        # one with neutral wording and reversed line order. Decisions must match exactly.
        replay, twin = Seller(store, policy), Seller(store, policy)
        replay.start(case_id)
        twin.start(case_id)
        steps = []
        for incoming, logged in zip(log[::2], log[1::2]):
            assert incoming["from"] == "buyer" and logged["from"] == "seller"
            message = {k: v for k, v in incoming.items() if k != "from"}
            neutral = {**message, "text": "Please review the prices shown."}
            if "items" in neutral:
                neutral["items"] = list(reversed(neutral["items"]))
            before = replay.basket.top if replay.basket else None
            response = replay.respond(json.loads(json.dumps(message)))
            assert response == {k: v for k, v in logged.items() if k not in ("from", "round", "violations")}
            assert response == twin.respond(json.loads(json.dumps(neutral)))
            assert replay.audit == twin.audit
            assert not logged["violations"]
            audit = replay.audit[-1]
            share = audit.get("bid_share")
            basket_top = before or replay.basket.top
            steps.append({
                "turn": incoming["round"],
                "buyer": message,
                "twin": neutral,
                "seller": response,
                "bidTotal": round(share * basket_top, 2) if share is not None else
                            (money(message.get("items")) if audit.get("certificate") == "verified" else None),
                "offerTotal": money(response.get("items")),
                "audit": {k: audit.get(k) for k in AUDIT_KEYS if k in audit},
            })
        tail = log[len(steps) * 2:]
        deal_total = money(result["deal"])
        profit = sum(i["qty"] * (i["unit_price"] - store[i["sku"]]["cost"]) for i in result["deal"] or [])
        names = {i["sku"]: store[i["sku"]]["name"] for i in scenario["items"]}
        cases.append({
            "id": case_id, "suite": suite, "seed": seed, "arm": arm, "buyerType": scenario["buyer"],
            "title": title, "tag": tag, "story": story, "names": names,
            "requested": scenario["items"],
            "stock": {i["sku"]: store[i["sku"]]["stock"] for i in scenario["items"]},
            "list": top, "floor": round(floor, 2),
            "hiddenLimit": round(scenario["reservation"] * top, 2),
            "ended": result["ended"], "rounds": result["rounds"],
            "closingMessage": {k: v for k, v in tail[0].items() if k != "from"} if tail else None,
            "deal": result["deal"], "dealTotal": deal_total,
            "score": round(100 * profit / potential, 2) if potential else 0.0,
            "ceiling": round(100 * optimistic_value(scenario, store, policy, suite), 2),
            "violations": len(result["violations"]),
            "steps": steps,
        })
        print(f"{suite} {seed} {case_id} {scenario['buyer']}: {result['ended']} in {result['rounds']} rounds, "
              f"deal {deal_total}, score {cases[-1]['score']} / ceiling {cases[-1]['ceiling']}")

    # Published results, recomputed from the committed evidence.
    holdout = json.loads((ROOT / "evidence" / "repair-comparison.json").read_text(encoding="utf-8"))["holdout"]
    official = json.loads((ROOT / "outputs" / "default-run.json").read_text(encoding="utf-8"))
    default_cases = buyers.make_scenarios(store, policy, 210, 0, buyers.BUYERS)
    official["ceiling"] = 100 * sum(optimistic_value(c, store, policy, "public") for c in default_cases) / len(default_cases)
    suites_table = [{"label": SUITE_LABELS[k], "n": holdout[k]["n"], "score": holdout[k]["new"],
                     "ceiling": holdout[k]["bound"]} for k in SUITE_LABELS]
    types = sorted(({"type": k[5:], "n": v["n"], "score": v["new"], "ceiling": v["bound"]}
                    for k, v in holdout.items() if k.startswith("type ")),
                   key=lambda row: row["score"] - row["ceiling"])
    with (ROOT / "evidence" / "repair-pairs.csv").open(newline="", encoding="ascii") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split"] == "holdout" and r["arm"] == "ordinary"]
    payload = {
        "cases": cases,
        "official": official,
        "holdout": {"n": holdout["all"]["n"], "score": holdout["all"]["new"], "ceiling": holdout["all"]["bound"],
                    "policy": holdout["all"]["policy"], "truth": holdout["all"]["truth"],
                    "deadlocks": holdout["all"]["deadlocks"],
                    "positive": sum(float(r["bound"]) > 0 for r in rows),
                    "closed": sum(r["new_closed"] == "1" for r in rows)},
        "suites": suites_table,
        "types": types,
    }
    args.output.write_text("window.BIDGLASS = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
                           encoding="utf-8")
    print("wrote", args.output.relative_to(ROOT))


if __name__ == "__main__":
    main()
