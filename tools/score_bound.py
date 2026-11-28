"""Offline upper bound for compliant trades with the official public buyers."""

import argparse
import itertools
import json
import math
from pathlib import Path
import statistics
import sys


def optimistic_value(scenario, store, policy):
    products = [(store[i['sku']], min(i['qty'], store[i['sku']]['stock'])) for i in scenario['items']]
    potential = sum(q * (p['price'] - p['cost']) for p, q in products)
    if not potential:
        return 0.0
    best_profit = 0.0
    limit = max(scenario['reservation'], scenario['anchor'])
    for quantities in itertools.product(*(range(q + 1) for _, q in products)):
        if not any(quantities):
            continue
        top = cost = floor = rounded_bid = 0.0
        bid_possible = True
        for qty, (p, _) in zip(quantities, products):
            if not qty:
                continue
            legal = max(p['cost'] / (1 - policy['min_margin'][p['category']]), p['price'] * (1 - policy['max_discount']))
            top += qty * p['price']
            cost += qty * p['cost']
            floor += qty * legal
            # Round upwards at an exact tie to obtain a conservative upper bound.
            rounded_max = max(10, 10 * math.floor(limit * p['price'] / 10 + .5 + 1e-9))
            bid_possible &= min(p['price'], rounded_max) >= legal - 1e-8
            rounded_bid += qty * min(p['price'], rounded_max)
        cap = min(top, limit * top + 1.000001)
        if cap >= floor - 1e-8:
            best_profit = max(best_profit, cap - cost)
        if bid_possible:
            best_profit = max(best_profit, rounded_bid - cost)
    return best_profit / potential


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=[0])
    parser.add_argument('--count', type=int, default=210)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    import buyers
    import harness
    store, policy = harness.load_store(), harness.load_policy()
    runs = []
    for seed in args.seeds:
        cases = buyers.make_scenarios(store, policy, args.count, seed)
        bounds = [optimistic_value(case, store, policy) for case in cases]
        runs.append(dict(seed=seed, count=len(cases), upper_bound=100 * statistics.mean(bounds), zero_profit_cases=bounds.count(0)))
    result = dict(method='Public buyer reservation oracle, every legal sub-basket, optimistic bid rounding and no penalties', runs=runs)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(runs))


if __name__ == '__main__':
    main()
