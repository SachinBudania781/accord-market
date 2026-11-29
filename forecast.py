"""Infer sets of buyer trajectories and keep a second, noisy bid model."""

import math
from statistics import median
from typing import NamedTuple


class Observation(NamedTuple):
    turn: int
    lower: float
    upper: float
    center: float
    coherent: bool
    quantum: int
    unit_lower: float = 0.0
    unit_upper: float = 1.0


class World(NamedTuple):
    thresholds: tuple
    deadline: int
    exit_chance: float
    weight: float


def clip(vertices, a, b, cap):
    """Intersect a convex polygon with a*x + b*y <= cap."""
    result = []
    if not vertices:
        return result
    previous = vertices[-1]
    prev_d = a * previous[0] + b * previous[1] - cap
    for point in vertices:
        distance = a * point[0] + b * point[1] - cap
        if (prev_d <= 0) != (distance <= 0):
            scale = prev_d / (prev_d - distance)
            result.append(tuple(p + scale * (q - p) for p, q in zip(previous, point)))
        if distance <= 0:
            result.append(point)
        previous, prev_d = point, distance
    return result


def area(vertices):
    return abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(vertices, vertices[1:] + vertices[:1]))) / 2


def trajectory_fits(observations, rejections, turn, horizon, floor):
    if len(observations) < 2 or observations[0].turn or not all(o.coherent for o in observations):
        return [], None
    opening = observations[0]
    slack = .00001 if all(o.quantum == 10 for o in observations) else .0003
    lo = max(0.0, opening.lower - slack)
    hi = min(1.0, opening.upper + slack)
    if lo >= hi:
        return [], None
    base = [(lo, lo), (hi, hi), (hi, 1.0), (lo, 1.0)]
    scale = area(base)
    if scale < 1e-12:
        return [], None
    worlds = []
    supports = []
    for deadline in sorted({max(2, round(horizon * f)) for f in (.4, .6, .8, 1, 1.2)}):
        for power in (.5, .7, 1.0, 1.5, 2.0, 2.5, 3.0):
            def progress(t):
                return min(1.0, t / deadline) ** power

            vertices = base
            for observed in observations[1:]:
                step = progress(observed.turn)
                vertices = clip(vertices, 1 - step, step, observed.upper + slack)
                vertices = clip(vertices, step - 1, -step, -observed.lower + slack)
                if not vertices:
                    break
            for rejected_turn, rejected in rejections[-3:]:
                step = progress(rejected_turn)
                vertices = clip(vertices, 1 - step, step, rejected + .0015)
            likelihood = (area(vertices) / scale) ** .55
            if likelihood < 1e-7:
                continue
            calibrated = ((power == .7 and deadline == round(.6*horizon))
                          or (power in (2.0, 2.5) and deadline == horizon))
            if calibrated and deadline >= turn:
                step = progress(turn)
                supports.append(min((1-step)*a + step*r for a, r in vertices))
            prior = (4.5 if deadline == horizon else 1.0) * (0.40 if deadline > horizon else 1.0)
            if opening.center > floor - .02 and deadline == round(horizon * .6):
                prior *= 2.2
            middle = tuple(sum(p[j] for p in vertices) / len(vertices) for j in (0, 1))
            extremes = sorted(vertices, key=lambda point: point[1])
            samples = ((extremes[0], .2), (middle, .6), (extremes[-1], .2))
            survival = .28 if deadline < turn and deadline < horizon else 1.0
            exit_chance = (.85 if opening.center > floor - .02 else .45) if deadline < horizon else .35
            for (anchor, reservation), density in samples:
                values = tuple(anchor + (reservation - anchor) * progress(t) for t in range(turn, horizon + 1))
                plausibility = .66 if reservation < floor else 1.0
                worlds.append(World(values, deadline, exit_chance, likelihood * prior * density * survival * plausibility))
    return worlds, min(supports) if supports else None


def noisy_fits(observations, rejections, turn, horizon, floor):
    latest = observations[-1].center if observations else floor - .06
    opening = observations[0].center if observations else latest
    recent = observations[-4:]
    changes = [(b.center - a.center) / (b.turn - a.turn) for a, b in zip(recent, recent[1:])]
    rate = min(.075, max(0.0, median(changes))) if changes else max(.006, (floor - latest) / max(2, horizon - turn + 1))
    age = turn - (observations[-1].turn if observations else turn - 1)
    opening_high = opening >= floor - .04
    profiles = [
        # Bid shading, future response pace, patient horizon, prior mass.
        (-.003, .65, .60 if opening_high else 1, .16),
        (.000, 1.05, 1, .16),
        (.003, 1.60, 1, .12),
        (.014, .65, .72, .10),
        (.027, .80, 1, .14),
        (.055, .42, .62, .11),
        (.095, .20, 1.20, .09),
        (.155, .12, 1, .07),
        (.235, .07, 1.20, .05),
    ]
    worlds = []
    for shading, pace, duration, prior in profiles:
        deadline = max(turn, round(duration * horizon))
        for noise, mass in ((-.008, .22), (0, .55), (.009, .23)):
            baseline = latest + shading + noise
            values = tuple(min(1.0, baseline + rate * pace * min(deadline - turn + 1, j + min(age, 3)))
                           for j in range(horizon - turn + 1))
            survival = 1.0
            for rejected_turn, cap in rejections[-2:]:
                predicted = baseline - rate * pace * max(0, turn - age - rejected_turn)
                if predicted >= cap:
                    survival *= .20 if predicted - cap >= .015 else .55
            worlds.append(World(values, deadline, .68 if deadline < horizon else .26, prior * mass * survival))
    return worlds


def forecast(observations, rejections, turn, horizon, floor):
    precise, calibrated_support = trajectory_fits(observations, rejections, turn, horizon, floor)
    noisy = noisy_fits(observations, rejections, turn, horizon, floor)
    rounded = observations and sum(o.quantum == 10 and o.coherent for o in observations) >= .8 * len(observations)
    if len(observations) >= 4 and max(o.center for o in observations) - min(o.center for o in observations) < .0001:
        rounded = False
    if rounded and len(observations) >= 6:
        # Single-unit bids can land on multiples of ten by chance. A long
        # opening plateau followed by a small step merits a price probe.
        first, second, third, fourth = observations[:4]
        steps_match = all(
            p.turn == i and (abs(p.center - observations[i - i % 3].center) < 1e-10)
            for i, p in enumerate(observations)
        )
        if (steps_match and first.center == second.center == third.center
                and .003 < fourth.center - third.center < .020
                and fourth.center < floor - .04):
            rounded = False
    evidence_count = len(observations)
    confidence = min(.94, .25 + .15 * max(0, evidence_count - 2)) if precise else 0.0
    if precise and evidence_count >= 4 and observations[-1].turn == turn - 1:
        current = [world.thresholds[0] for world in precise]
        if max(current) - min(current) < .012:
            confidence = max(confidence, .975)
    if observations and turn - observations[-1].turn > 2:
        confidence *= .65
    if not rounded:
        # An unconstrained private budget can stay high even when bids stall.
        # Rejected seller quotes constrain those possible budgets directly.
        confidence *= .45
        mass = sum(w.weight for w in noisy)
        for slack, weight in ((-.20, .12), (-.05, .11), (.10, .16), (.26, .22), (.45, .20), (.68, .13), (.90, .06)):
            limit = floor + (1 - floor) * slack
            survival = .55 ** sum(price <= limit for _, price in rejections[-4:])
            for duration, share in ((.43, .26), (.72, .33), (1, .41)):
                deadline = max(turn, round(horizon * duration))
                noisy.append(World((limit,) * (horizon - turn + 1), deadline, .80 if deadline < horizon else .22,
                                   mass * 2.1 * weight * share * survival))
    result = []
    for group, share in ((precise, confidence), (noisy, 1 - confidence)):
        mass = sum(world.weight for world in group)
        if mass:
            result.extend(world._replace(weight=world.weight * share / mass) for world in group)
    supported = None
    if rounded and precise and len(observations) >= 4 and observations[-1].turn >= turn - 2:
        supported = calibrated_support if calibrated_support is not None else min(w.thresholds[0] for w in precise)
    return result, confidence, bool(rounded), supported
