"""Finite-horizon price ladders with explicit accept and walk alternatives."""

from typing import NamedTuple
from bid_trend import interval_limit, probe_amount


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


def choose(basket, worlds, turn, horizon, cap, bid_value, confidence, opening, rounded, observations, supported):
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
    # Each markdown caps every later offer. Reserve room for the predicted
    # price at the next exit checkpoint while recent bids follow the fitted curves.
    near_floor_opening = opening is not None and opening >= floor / top - .075
    checkpoint = min(horizon, max(2, round(horizon * .60))) if near_floor_opening else horizon
    learning = rounded and (confidence > 0 or turn == 1) and turn < checkpoint
    if learning:
        outlook = [(w.thresholds[checkpoint - turn] * top, w.weight) for w in worlds]
        future_quote = quantiles(outlook, (.78,))[0]
        quote_minimum = min(cap, max(quote_minimum, int(future_quote + .022 * top)))
    if not rounded and 1 < turn < horizon:
        center = probe_amount(basket, observations, turn, horizon)
        quote_minimum = quote_maximum = min(cap, max(floor, center))
    if supported is not None and turn in (checkpoint, horizon) and supported * top >= floor:
        quote_minimum = quote_maximum = min(cap, max(floor, supported * top + .99))
    candidates.add(quote_minimum)
    best_value, best_amount, alternatives = -1, None, []
    quote_cache = {}

    def quote_at(amount):
        amount = max(floor, min(cap, round(amount, 4)))
        if amount not in quote_cache:
            lines = basket.quote(amount)
            actual = round(sum(line["qty"] * line["unit_price"] for line in lines), 8)
            quote_cache[amount] = actual, lines
        return quote_cache[amount]

    estimate = None
    if turn == horizon:
        estimate = interval_limit([o for o in observations if o.coherent], horizon, turn) if not rounded else None
        limit = supported if rounded else (estimate[0] if estimate and estimate[1] else None)
        if limit is None and observations:
            limit = min(observations[-1].center, observations[-1].lower)
        if limit is not None:
            subset = basket.smaller_offer(limit, .98 if rounded else 0)
            if subset:
                profit = sum(i["qty"] * (i["unit_price"] - p.cost)
                             for i in subset for p, _ in basket.lines if p.sku == i["sku"])
                value = profit / basket.potential
                if bid_value is None or value > bid_value:
                    return Decision("offer", "affordable_subbasket", subset, value, [])
    if turn == horizon and not rounded:
        if estimate and estimate[0] * top >= floor and estimate[1]:
            actual, lines = quote_at(estimate[0] * top)
            if bid_value is not None and bid_value >= basket.value(actual):
                return Decision("accept", "final_verified_bid", [], bid_value, [])
            return Decision("offer", "fitted_terminal_quote", lines, basket.value(actual), [])
        if bid_value is not None:
            return Decision("accept", "final_verified_bid", [], bid_value, [])
        return Decision("walk_away", "no_supported_final_price", [], 0, [])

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
    take_threshold = max(0.0, best_value - premium)
    if learning:
        take_threshold = max(take_threshold, basket.value(quote_minimum))
    if supported is not None and turn in (checkpoint, horizon) and supported * top >= floor:
        take_threshold = basket.value(quote_at(quote_minimum)[0])
    if not rounded and turn < horizon:
        # A binding bid below the next posted probe would prematurely give up
        # the option of learning from the response to that probe.
        take_threshold = max(take_threshold, basket.value(quote_at(quote_minimum)[0]))
    if bid_value is not None and bid_value >= take_threshold:
        return Decision("accept", "binding_bid_wins", [], best_value, alternatives)
    if turn == horizon and best_value <= 0:
        return Decision("walk_away", "final_quote_has_nonpositive_value", [], best_value, alternatives)
    return Decision("offer", "terminal_offer" if turn == horizon else "priced_continuation",
                    quote_at(best_amount)[1], best_value, alternatives)
