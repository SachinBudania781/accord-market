"""Price discovery when counters are given in single currency units."""

from math import sqrt
from functools import lru_cache
from forecast import clip


@lru_cache(maxsize=128)
def patient_ladder(small_cut, turns):
    """Choose test prices for an opaque budget, in 2% steps of legal headroom.

    A small reduction gets an immediate decision. Budget two turns for a
    larger cut so a patient buyer can take the same price on the next turn.
    Minimize expected underpricing for a uniform range of feasible budgets.
    """
    bottom, upper = 7, 49

    @lru_cache(None)
    def plan(previous, left):
        if previous <= bottom:
            return 0, (previous,) * left
        best = float("inf"), ()
        for price in range(bottom, previous):
            duration = 1 if previous - price <= small_cut else 2
            if duration > left:
                continue
            future, tail = plan(price, left-duration)
            cost = max(0, min(previous,upper)-price)**2 + future
            if cost < best[0]:
                best = cost, (price,) * duration + tail
        return best

    return plan(41, turns)[1]


def direct_probe(points, turn, floor_share):
    """Look for a short buying window or regularly spaced jumps in binding bids."""
    if len(points) < 3 or points[0].turn != 0:
        return None
    changes = [(b.turn, b.center - a.center) for a, b in zip(points, points[1:])]
    if min(delta for _, delta in changes) < -.001:
        return None
    jumps = [(t, delta) for t, delta in changes if delta > .02]
    if abs(changes[0][1]) < .001 and jumps:
        if len(jumps) < 2:
            return 1.0
        (before, first), (latest, last) = jumps[-2:]
        if abs(first-last) < .20 * max(first, last):
            if turn < latest + (latest-before):
                return 1.0
            return min(1.0, points[-1].unit_lower + min(first, last) - .002)
    if changes[0][1] <= .001 or points[0].center < floor_share - .09:
        return None
    supports = {}
    for power in (n/40 for n in range(20, 65)):
        opening = points[0]
        vertices = [(opening.unit_lower, opening.unit_lower), (opening.unit_upper, opening.unit_upper),
                    (opening.unit_upper, 1), (opening.unit_lower, 1)]
        for p in points[1:]:
            w = (p.turn / turn) ** power
            vertices = clip(vertices, 1-w, w, p.unit_upper + 1e-9)
            vertices = clip(vertices, w-1, -w, -p.unit_lower + 1e-9)
        if vertices:
            supports[power] = min(r for a, r in vertices)
    if not supports:
        # A continuous exponent can fall between two grid points. A current
        # whole-unit bid is still a conservative quote for a rising sequence.
        return points[-1].unit_lower if turn >= 4 else None
    if turn == 3 and 1.0 not in supports:
        return 1.0
    if max(supports.values()) < points[0].unit_lower * 1.018 and turn < 7:
        return 1.0
    if 1.0 in supports and turn == 3:
        return supports[1.0] - .0005
    return min(min(supports.values()), points[-1].unit_lower + max(0, changes[-1][1]) * .95) - .0005


def interval_limit(points, horizon, turn):
    """Try the calibrated smooth curve against every unit-price interval.
    Keeping the open and final prices as intervals handles cheap products too."""
    if len(points) < 4 or points[0].turn != 0:
        return None
    opening = points[0]
    fits = []
    for deadline in sorted({max(2, round(horizon * f)) for f in (.4, .8, 1)}):
        lo, hi = opening.unit_lower, opening.unit_upper
        vertices = [(lo, lo), (hi, hi), (hi, 1), (lo, 1)]
        for point in points[1:]:
            step = min(1, point.turn / deadline)
            weight = step ** 1.5
            shade = .04 * (1 - step)
            vertices = clip(vertices, 1-weight, weight, point.unit_upper + shade + 1e-9)
            vertices = clip(vertices, weight-1, -weight, -point.unit_lower - shade + 1e-9)
            if not vertices:
                break
        if vertices:
            limits = [r for _, r in vertices]
            fits.append((deadline, min(limits), max(limits)))
    if not fits:
        return None
    due = [low for d, low, _ in fits if d <= turn]
    incomplete = any(b.turn - a.turn > 1 for a, b in zip(points, points[1:]))
    if due and incomplete and turn < horizon and any(d > turn for d, _, _ in fits):
        return max(high for _, _, high in fits), False
    if due:
        return min(due), True
    return max(high for _, _, high in fits), False


def shaded_limit(points, horizon, turn):
    """Fit a rising bid with a temporary opening discount. Return a conservative
    limit from curves that also explain the first few observed increments."""
    if len(points) < 4 or points[0].turn != 0 or points[1].turn != 1:
        return None
    anchor = points[0].center
    if points[1].center >= anchor - .003:
        return None
    later = points[1:]
    if any(b.center < a.center - .002 for a, b in zip(later, later[1:])):
        return None
    fits = []
    for deadline in sorted({max(2, round(horizon * f)) for f in (.4, .6, .8, 1, 1.2)}):
        for power in (1.2, 1.5, 1.8):
            rows = []
            for point in later:
                step = min(1.0, point.turn / deadline)
                rows.append((step ** power, step - 1, (point.lower + point.upper) / 2 - anchor))
            # Fit the final increment and opening discount, with a weak prior
            # on discount size to stabilize extrapolation from very short runs.
            xx = sum(x*x for x,y,z in rows)
            xy = sum(x*y for x,y,z in rows)
            yy = .025 + sum(y*y for x,y,z in rows)
            xz = sum(x*z for x,y,z in rows)
            yz = .025 * .04 + sum(y*z for x,y,z in rows)
            det = xx*yy - xy*xy
            if det < 1e-10:
                continue
            gain, shade = (xz*yy - yz*xy)/det, (yz*xx - xz*xy)/det
            if not -.004 <= gain <= 1.005 - anchor or not .012 <= shade <= .08:
                continue
            error = sqrt((sum((gain*x + shade*y - z)**2 for x,y,z in rows)
                          + .025 * (shade - .04)**2) / len(rows))
            fits.append((error, deadline, anchor + gain))
    if not fits:
        return None
    best = min(row[0] for row in fits)
    if best > .002:
        return None
    width = min(.0018, min(p.upper - p.lower for p in later) / 2)
    plausible = [row for row in fits if row[0] <= best + max(.00009, width * .35)]
    due = [limit for _, deadline, limit in plausible if deadline <= turn]
    limits = due or [limit for _, _, limit in plausible]
    return min(limits) - max(.0006, 1.4 * width), bool(due)


def probe_amount(basket, observations, turn, horizon):
    """Use dated bids to distinguish sustained movement from an isolated jump."""
    floor, top = basket.floor, basket.top
    age = (turn - 1) * 9 / max(1, horizon - 1)
    observations = [point for point in observations if point.coherent]
    post_open = [point for point in observations if point.turn > 0]
    slopes = [(b.center - a.center) / (b.turn - a.turn) for a, b in zip(post_open, post_open[1:])]
    # A tiny second cut after each discovery quote makes waiting for a large
    # discount less rewarding while still allowing a hesitant buyer to settle.
    fractions = (1, .84, .82, .62, .60, .42, .40, .18, .15, 0)
    reversals = any(rate < -.004 for rate in slopes) and any(rate > .004 for rate in slopes)
    if reversals:
        fractions = (1, 1, 1, 1, 1, 1, 1, 1, 1, 0)
    index = min(8, int(age))
    fraction = fractions[index] + (age - index) * (fractions[index + 1] - fractions[index])
    probe = floor + (top - floor) * fraction
    flat_start = len(observations) >= 2 and abs(observations[0].center-observations[1].center) < .0001
    if flat_start and top > floor and post_open and max(p.center for p in observations) < floor/top - .02:
        small_cut = int(.011 * top * 50 / (top-floor))
        last_test = horizon - (3 if floor/top - basket.cheapest_share > .012 else 1)
        schedule = patient_ladder(min(50, small_cut), max(2,min(12,last_test-3)))
        if schedule and turn >= 4 and any(.003 < rate < .02 for rate in slopes) and max(slopes)<.02:
            step = schedule[min(turn-4, len(schedule)-1)]
            return floor + (top-floor)*step/50
    calibrated = interval_limit(observations, horizon, turn)
    if not calibrated and len(observations) >= 2:
        initial = observations[0].center
        rates = [(b.center-a.center)/(b.turn-a.turn) for a, b in zip(observations, observations[1:])]
        if min(rates) >= 0 and max(rates) < .008 and rates[-1] > .00015 and initial < floor/top - .035:
            # Small, persistent increments reveal little about the private limit.
            # Probe earlier to leave time for a buyer with a short buying window.
            spread = floor/top - basket.cheapest_share
            if spread > .012 and age == 3 and initial + max(rates) * horizon < basket.cheapest_share:
                return floor + .09 * (top-floor)
            fraction = max(.025, .90 - .20 * age)
            return floor + fraction * (top-floor)
    direct = None if calibrated else direct_probe(observations, turn, floor/top)
    if direct is not None:
        return max(floor, direct * top)
    if age >= 3 and observations and max(p.center for p in observations) - min(p.center for p in observations) < .001:
        if floor/top - basket.cheapest_share > .012 and age >= 6:
            return floor
        return floor + max(0, (.82 - .14 * (age - 2))) * (top - floor)
    if len(observations) in (2, 3) and abs(observations[0].center - observations[1].center) > .003:
        return top
    estimate = calibrated or shaded_limit(observations, horizon, turn)
    if estimate:
        limit, due = estimate
        if due or turn >= horizon - 1:
            return max(floor, limit * top)
        return max(probe, min(top, (limit + .012) * top))
    if not slopes:
        return probe
    if age >= 5 and floor/top - basket.cheapest_share > .012 and max(abs(r) for r in slopes) < .02:
        return floor + (top-floor) * (.18 if age < 6 else .15)

    latest = post_open[-1]
    recent = slopes[-3:]
    if len(recent) >= 2 and min(recent) > .001 and max(recent) < 2.5 * min(recent):
        last_rate = recent[-1]
        dt = post_open[-1].turn - post_open[-3].turn
        curvature = max(-.004, min(.012, 2 * (last_rate - recent[-2]) / dt))

        def projected(t):
            ahead = max(0, t - latest.turn)
            return latest.center + last_rate * ahead + curvature * ahead * (ahead + 1) / 2

        # Take a conservative next-bid estimate at an early exit checkpoint.
        # Between checkpoints preserve room for the next few observed increments.
        early = max(2, round(.4 * horizon))
        late = max(early + 1, round(.8 * horizon))
        next_bid = projected(turn)
        likely_early_exit = projected(late) > 1.005 or (observations[0].center >= .67 and post_open[0].center >= observations[0].center - .022)
        if (turn == early and likely_early_exit or turn == late) and next_bid >= floor / top - .006:
            return max(floor, (next_bid - .0035) * top)
        if turn < late:
            return max(probe, min(top, (projected(late) - .006) * top))

    if reversals and age >= 7:
        if age >= 8:
            return max(floor, latest.unit_lower * top)
        return max(floor, min(top, (latest.center + .05) * top))
    if age >= 8 and (not slopes or max(abs(rate) for rate in slopes) > .022):
        return floor
    if len(slopes) == 1 and slopes[-1] > .007 and age < 3:
        return max(probe, floor + .94 * (top - floor))
    return probe
