"""Offline upper bound for compliant trades with the supported evaluation buyers."""

import argparse
import itertools
import json
import math
from pathlib import Path
import statistics
import sys


def optimistic_value(scenario, store, policy, mode='public'):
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
            # Public and erratic buyers can round up. Stress buyers round their bids down.
            rounded_max = max(10, 10 * math.floor(limit * p['price'] / 10 + .5 + 1e-9))
            bid_possible &= min(p['price'], rounded_max) >= legal - 1e-8
            rounded_bid += qty * min(p['price'], rounded_max)
        allowance = 1.000001 if mode in ('public', 'erratic') else 1e-8
        cap = min(top, limit * top + allowance)
        if cap >= floor - 1e-8:
            best_profit = max(best_profit, cap - cost)
        if mode in ('public', 'erratic') and bid_possible:
            best_profit = max(best_profit, rounded_bid - cost)
    return best_profit / potential


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=[0])
    parser.add_argument('--count', type=int, default=210)
    parser.add_argument('--mode', choices=('public', 'stress', 'transfer', 'unseen', 'erratic'), default='public')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    import buyers
    import harness
    if args.mode == 'stress':
        from stress_buyers import BUYERS as opponents
    elif args.mode == 'transfer':
        from transfer_buyers import BUYERS as opponents
    elif args.mode == 'unseen':
        from unseen_buyers import BUYERS as opponents
    elif args.mode == 'erratic':
        from erratic_buyers import BUYERS as opponents
    else:
        opponents = buyers.BUYERS
    store, policy = harness.load_store(), harness.load_policy()
    runs = []
    for seed in args.seeds:
        cases = buyers.make_scenarios(store, policy, args.count, seed, opponents)
        bounds = [optimistic_value(case, store, policy, args.mode) for case in cases]
        by_buyer = {name: 100 * statistics.mean(value for case, value in zip(cases, bounds) if case['buyer'] == name)
                    for name in opponents if any(case['buyer'] == name for case in cases)}
        runs.append(dict(seed=seed, count=len(cases), upper_bound=100 * statistics.mean(bounds),
                         zero_profit_cases=bounds.count(0), by_buyer=by_buyer))
    result = dict(suite=args.mode, method='Private reservation oracle over all legal sub-baskets; buyer-specific rounding and acceptance allowance; zero penalties', runs=runs)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(runs))


if __name__ == '__main__':
    main()
