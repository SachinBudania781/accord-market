"""Finite-horizon price ladders with explicit accept and walk alternatives."""

from typing import NamedTuple


class Decision(NamedTuple):
    action: str
    reason: str
    lines: list
    value: float
    alternatives: list


def quantiles(points, levels):
    ordered = sorted(points)
    result = []
    running = 0.0
    levels = iter(levels)
    current_level = next(levels, None)
    for point, weight in ordered:
        running += weight
        while current_level is not None and running >= current_level - 1e-10:
            result.append(point)
            current_level = next(levels, None)
        if current_level is None:
            break
    return result


def choose(basket, worlds, turn, horizon, cap, bid_value, confidence, opening, rounded):
    floor, top = basket.floor, basket.top
    first = [(w.thresholds[0] * top, w.weight) for w in worlds]
    candidates = {floor, cap}
    candidates.update(floor + (cap - floor) * i / 10 for i in range(1, 10))
    candidates.update(x + .72 for x in quantiles(first, (.04, .12, .22, .35, .5, .65, .80, .92, .98)))
    tails = {floor}
    tails.update(x + .72 for x in quantiles([(w.thresholds[-1] * top, w.weight) for w in worlds], (.15, .45, .70)))
    tails = sorted(tails)
    turns_left = horizon - turn
    pace_guard = 0.92 if opening is None or opening < floor / top - .04 else 1.8
    protected = floor + (top - floor) * (turns_left / max(1, horizon - 1)) ** pace_guard
    quote_minimum = min(cap, int(protected))
    quote_maximum = cap
    if not rounded and 1 < turn < horizon:
        # Collect actual accept/reject evidence when bids are a poor valuation signal.
        progress = (turn - 1) * 9 / max(1, horizon - 1)
        fraction = .75 ** progress * (.91 if progress <= 3 else 1.05)
        center = floor + (top - floor) * fraction
        side = (top - floor) * .022
        if turn == horizon - 1:
            center, side = floor, 0
        quote_minimum = min(cap, max(floor, int(center - side)))
        quote_maximum = min(cap, max(quote_minimum, int(center + side)))
    candidates.add(quote_minimum)
    best_value, best_amount, alternatives = -1, None, []
    quote_cache = {}

    def quote_at(amount):
        amount = max(floor, min(cap, int(amount)))
        if amount not in quote_cache:
            lines = basket.quote(amount)
            actual = sum(line["qty"] * line["unit_price"] for line in lines)
            quote_cache[amount] = actual, lines
        return quote_cache[amount]

    thresholds = [tuple(p * top + .95 for p in w.thresholds) for w in worlds]
    for wanted in sorted({max(quote_minimum, min(quote_maximum, int(x))) for x in candidates}, reverse=True):
        amount, lines = quote_at(wanted)
        value = basket.value(amount)
        cohort = [(w, limits) for w, limits in zip(worlds, thresholds) if limits[0] < amount]
        p_accept = 1 - sum(w.weight for w, _ in cohort)
        immediate = value * p_accept
        if not turns_left:
            expected = immediate - .25 * sum(w.weight * (1 - w.exit_chance if w.deadline == horizon else 1) for w, _ in cohort)
        elif turn == 1:
            # The opening quote buys an observation while preserving future room.
            if amount != cap:
                continue
            expected = max(immediate, .93)
        else:
            expected = immediate
            for target in tails:
                for pace in (.75, 2.6, 5.0):
                    ladder = []
                    for offset in range(1, turns_left + 1):
                        aim = wanted - (wanted - min(wanted, target)) * (offset / turns_left) ** pace
                        actual, _ = quote_at(aim)
                        ladder.append((actual, basket.value(actual) * .989 ** offset))
                    recovery = 0.0
                    for world, limits in cohort:
                        mass = world.weight * (1 - world.exit_chance if world.deadline == turn else 1)
                        for offset, (actual, payoff) in enumerate(ladder, 1):
                            if limits[offset] >= actual:
                                recovery += mass * payoff
                                break
                            if world.deadline == turn + offset:
                                mass *= 1 - world.exit_chance
                        else:
                            recovery -= mass * .25
                    expected = max(expected, immediate + recovery)
        alternatives.append({"total": amount, "p_accept": round(max(0, p_accept), 4), "score": round(expected, 5)})
        if expected > best_value:
            best_value, best_amount = expected, wanted

    alternatives.sort(key=lambda item: (item["score"], item["total"]), reverse=True)
    alternatives = alternatives[:5]
    # At lower confidence a certain legal payment carries a modest risk premium.
    premium = .005 + (1 - confidence) * .009 if turn < horizon else 0
    if bid_value is not None and bid_value >= max(0.0, best_value - premium):
        return Decision("accept", "binding_bid_wins", [], best_value, alternatives)
    if turn == horizon and best_value <= 0:
        return Decision("walk_away", "final_quote_has_nonpositive_value", [], best_value, alternatives)
    return Decision("offer", "terminal_offer" if turn == horizon else "priced_continuation",
                    quote_at(best_amount)[1], best_value, alternatives)
