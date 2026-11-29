"""Paired seller audit. Run once per implementation, with identical suite and seeds."""
import argparse
import csv
from pathlib import Path
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path)
    parser.add_argument("--seller", required=True, type=Path)
    parser.add_argument("--suite", required=True, choices=("public","stress","transfer","unseen"))
    parser.add_argument("--seeds", required=True, type=int, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.seller.resolve()), str(args.kit.resolve())]
    import buyers, evaluate, harness, seller, stress_buyers, transfer_buyers, unseen_buyers
    from score_bound import optimistic_value

    class RevealShaded(stress_buyers.Shaded):
        def ratio(self, turn):
            return self.s["reservation"]

    class RevealPrivate(unseen_buyers.PrivateWindow):
        def ratio(self, turn):
            return self.s["reservation"]

    class ExtendPrivate(unseen_buyers.PrivateWindow):
        def __init__(self, scenario, store, rng):
            super().__init__(scenario, store, rng)
            self.s["deadline"] = min(10, self.s["deadline"] + 3)

    opponents, count = {"public":(buyers.BUYERS,210),"stress":(stress_buyers.BUYERS,350),
                        "transfer":(transfer_buyers.BUYERS,240),"unseen":(unseen_buyers.BUYERS,240)}[args.suite]
    store,policy=harness.load_store(),harness.load_policy()
    args.output.mkdir(exist_ok=True, parents=True)
    with (args.output / (args.suite + ".csv")).open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["suite","seed","case","buyer","arm","score","bound","closed","ending","policy","truth","deadlock"])
        for seed in args.seeds:
            cases=buyers.make_scenarios(store,policy,count,seed,opponents)
            batches=[("ordinary",cases,opponents)]
            for buyer, arm, cls in (("shaded","budget bid",RevealShaded),("private_window","budget bid",RevealPrivate),
                                    ("private_window","longer window",ExtendPrivate)):
                if buyer in opponents:
                    batches.append((arm,[c for c in cases if c["buyer"]==buyer],{buyer:cls}))
            for arm,subset,classes in batches:
                rows,traces,_=evaluate.run(seller.Seller,subset,classes,store,policy)
                for case,row,trace in zip(subset,rows,traces):
                    bound=100*optimistic_value(case,store,policy,args.suite)
                    assert row["id"]==case["id"] and row["score"]*100<=bound+1e-6
                    assert not any("error" in m for m in trace["transcript"] if m["from"]=="seller")
                    writer.writerow([args.suite,seed,case["id"],case["buyer"],arm,row["score"]*100,bound,
                                     int(bool(row["deal"])),row["ended"],row["policy_violations"],
                                     row["truth_violations"],int(row["deadlock"])])

if __name__=="__main__":
    main()
