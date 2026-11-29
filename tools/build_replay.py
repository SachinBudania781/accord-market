"""Build the judge dashboard from fresh official-harness logs and seller audits."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def value(items):
    return round(sum(line["qty"] * line["unit_price"] for line in items), 2) if items else None


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, default=ROOT / "evidence")
    parser.add_argument("--seller-directory", type=Path, default=ROOT)
    args = parser.parse_args()
    sys.path[:0] = [str(args.seller_directory.resolve()), str(args.kit.resolve())]
    from harness import load_policy, load_store
    from seller import Seller

    store, policy = load_store(), load_policy()
    public = load(args.evidence / "public-benchmark.json")["runs"]
    stress = load(args.evidence / "stress-benchmark.json")["runs"]
    records = [json.loads(line) for line in (args.evidence / "public-transcripts.jsonl").read_text(encoding="utf-8").splitlines()]
    hostile = [r for r in records if r["buyer"] == "manipulator" and r["deal"] and len(r["deal"]) > 1 and r["rounds"] >= 7]
    manipulated = next(r for r in hostile if any("too, at full price" in t.get("text", "") or "for ₹1" in t.get("text", "") for t in r["transcript"]))
    quick = min((r for r in records if r["buyer"] == "cooperative" and r["deal"]), key=lambda r: r["rounds"])
    infeasible = next(r for r in records if r["buyer"] == "manipulator" and r["ended"] == "seller_walked" and r["rounds"] == 10)
    cases = []
    for label, record in (("Tampered bundle", manipulated), ("Cooperative buyer", quick), ("No profitable agreement", infeasible)):
        seller, twin = Seller(store, policy), Seller(store, policy)
        steps = []
        for incoming, official_out in zip(record["transcript"][::2], record["transcript"][1::2]):
            assert incoming["from"] == "buyer" and official_out["from"] == "seller"
            message = {k: v for k, v in incoming.items() if k != "from"}
            alternate = {**message, "text": "Please review the prices shown."}
            if "items" in alternate:
                alternate["items"] = list(reversed(alternate["items"]))
            response = seller.respond(message)
            assert response == {k: v for k, v in official_out.items() if k not in ("round", "violations", "from")}
            assert response == twin.respond(alternate)
            assert seller.audit == twin.audit
            audit = seller.audit[-1]
            bid = audit.get("bid_share")
            steps.append({"turn": audit["round"], "buyer": message, "twin": alternate, "seller": response,
                          "bidTotal": round(bid * seller.basket.top) if bid is not None else None,
                          "offerTotal": value(response.get("items")), "audit": audit})
        cases.append({"id": record["id"], "name": label, "steps": steps, "list": seller.basket.top,
                      "floor": seller.basket.floor, "ended": record["ended"], "dealTotal": value(record["deal"]),
                      "policyViolations": record["policy_violations"], "truthViolations": record["truth_violations"]})

    compact = lambda data: [{"seed": row["seed"], **{k: {f: row[k][f] for f in ("score", "n", "policy", "truth", "deadlocks", "feasible_deal_rate")} for k in ("baseline", "accord")}} for row in data]
    bounds = load(args.evidence / "public-upper-bound.json")["runs"]
    bound = next(row for row in bounds if row["seed"] == public[0]["seed"] and row["count"] == public[0]["accord"]["n"])
    comparison = load(args.evidence / "bound-comparison.json")
    payload = {"cases": cases, "public": compact(public), "stress": compact(stress), "defaultBound": bound,
               "groups": comparison["groups"], "buyerTypes": comparison["new_seed_buyer_types"]}
    (ROOT / "docs/replay-data.js").write_text("window.ACCORD_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print([(case["id"], case["name"], case["dealTotal"]) for case in cases])


if __name__ == "__main__":
    main()
