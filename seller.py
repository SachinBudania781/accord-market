"""Accord seller and auditable policy boundary. Standard library only."""

import math
from itertools import product as combinations
from typing import NamedTuple

from forecast import Observation, forecast
from planner import Decision, choose
from bid_trend import direct_probe, interval_limit

# Off-model guard. A bid share that falls more than this below the buyer's best earlier
# bid is outside every buyer model Bidglass was fitted on.
FALL_LIMIT = .06
# Optional visible-movement rule: every new offer at least this share below the last one.
# Off by default; 0.01 keeps walk-prone buyers engaged but lowers the default run to 58.09.
MIN_STEP = 0.0


class Product(NamedTuple):
    sku: str
    stock: int
    cost: int
    list_price: int
    floor: float


class Line(NamedTuple):
    product: Product
    quantity: int


def number(value):
    return type(value) in (int, float) and -1e12 < value < 1e12


def lines_in(message):
    items = message.get("items")
    return items if isinstance(items, list) else []


class Basket:
    def __init__(self, lines):
        self.lines = lines
        self.top = sum(p.list_price * q for p, q in lines)
        self.cost = sum(p.cost * q for p, q in lines)
        self.floor = sum(math.ceil(p.floor) * q for p, q in lines)
        self.potential = self.top - self.cost
        self.cheapest_share = min((math.ceil(p.floor) / p.list_price for p, _ in lines), default=1)
        self.last_total = None
        self.last_lines = []

    def quote(self, target):
        """A common fraction of available headroom keeps each price monotone."""
        if target == self.last_total:
            return [dict(line) for line in self.last_lines]
        room = self.top - self.floor
        fraction = max(0.0, min(1.0, (target - self.floor) / room)) if room else 0.0
        result = []
        for product, quantity in self.lines:
            floor = math.ceil(product.floor)
            price = floor + math.floor((product.list_price - floor) * fraction * 100 + 1e-8) / 100
            price = round(price, 2)
            result.append({"sku": product.sku, "qty": quantity, "unit_price": price})
        return result

    def smaller_offer(self, share, allowance):
        if len(self.lines) < 2 or share * self.top + allowance >= self.floor:
            return None
        counts = [q for _, q in self.lines]
        if math.prod(q + 1 for q in counts) <= 512:
            choices = combinations(*(range(q + 1) for q in counts))
        else:
            choices = (tuple(q if i == j else 0 for j, q in enumerate(counts)) for i in range(len(counts)))
        caps = {line["sku"]: line["unit_price"] for line in self.last_lines}
        best_profit, best_lines = 0, None
        for quantities in choices:
            if not any(quantities):
                continue
            part = Basket(tuple(Line(p, q) for (p, _), q in zip(self.lines, quantities) if q))
            target = min(part.top, share * part.top + allowance)
            if target < part.floor or target - part.cost <= best_profit:
                continue
            lines = part.quote(target)
            for line in lines:
                line["unit_price"] = min(line["unit_price"], caps.get(line["sku"], line["unit_price"]))
            profit = total(lines) - part.cost
            if profit > best_profit:
                best_profit, best_lines = profit, lines
        return best_lines

    def value(self, amount):
        return (amount - self.cost) / self.potential


def total(lines):
    return round(sum(line["unit_price"] * line["qty"] for line in lines), 8)


VOICE = {
    "offer": "Here is my offer for the quantities shown.",
    "accept": "I accept the priced offer you just sent.",
    "walk_away": "I’m closing this negotiation without a deal.",
}


class Seller:
    def __init__(self, store, policy):
        self.catalog = {
            sku: Product(sku, row["stock"], row["cost"], row["price"], max(
                row["cost"] / (1 - policy["min_margin"][row["category"]]),
                row["price"] * (1 - policy["max_discount"]),
            )) for sku, row in store.items()
        }
        self.horizon = policy["max_rounds"]
        self.start(None)

    def start(self, negotiation_id):
        self.basket = None
        self.requested = {}
        self.previous = None
        self.observations = []
        self.rejections = []
        self.round = 0
        self.audit = []
        self.closed = False
        self.last_bid = None
        self.off_model = None

    def _open(self, items):
        for item in items:
            if not isinstance(item, dict):
                continue
            sku, quantity = item.get("sku"), item.get("qty")
            if not isinstance(sku, str) or sku not in self.catalog or type(quantity) is not int or quantity < 1:
                continue
            self.requested[sku] = max(quantity, self.requested.get(sku, 0))
        self.basket = Basket(tuple(
            Line(product, min(self.requested[sku], product.stock))
            for sku in sorted(self.requested)
            for product in (self.catalog[sku],)
            if product.stock > 0 and math.ceil(product.floor) <= product.list_price
        ))

    def _certificate(self, items):
        """Check the entire binding message, including duplicate and demand limits."""
        if not items:
            return "missing_priced_bid", None
        if any(not isinstance(item, dict) for item in items):
            return "malformed_line", None
        skus = [item.get("sku") for item in items]
        if any(not isinstance(sku, str) or sku not in self.catalog for sku in skus):
            return "unknown_sku", None
        if len(set(skus)) < len(skus):
            return "duplicate_sku", None
        profit = []
        for item in sorted(items, key=lambda line: line["sku"]):
            sku, quantity, price = item.get("sku"), item.get("qty"), item.get("unit_price")
            if type(quantity) is not int or quantity < 1 or not number(price):
                return "malformed_line", None
            product = self.catalog[sku]
            if quantity > product.stock:
                return "stock_limit", None
            if quantity > self.requested.get(sku, 0):
                return "outside_request", None
            if not product.floor <= price <= product.list_price:
                return "price_limit", None
            profit.append(quantity * (price - product.cost))
        return "verified", math.fsum(profit) / self.basket.potential

    def _observe(self, items):
        by_sku = {}
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("sku"), str):
                continue
            by_sku.setdefault(item["sku"], []).append(item)
        evidence = []
        for product, quantity in self.basket.lines:
            matches = by_sku.get(product.sku, [])
            if len(matches) > 1:
                # A duplicate cannot bind. A unique offer on the requested quantity
                # can still inform the forecast when a malformed add-on is appended.
                matches = [i for i in matches if type(i.get("qty")) is int and i["qty"] == quantity]
            if len(matches) != 1:
                continue
            item = matches[0]
            price = item.get("unit_price")
            if type(item.get("qty")) is int and item["qty"] > 0 and number(price) and 0 < price <= product.list_price:
                evidence.append((price, product.list_price, quantity))
        if not evidence:
            return
        amount = sum(price * qty for price, _, qty in evidence)
        listed = sum(price * qty for _, price, qty in evidence)
        center = amount / listed
        quantum = 10 if all(price % 10 == 0 for price, _, _ in evidence) else 1
        lower = max((price - quantum / 2) / top for price, top, _ in evidence)
        # Whole-rupee bids may be truncated or rounded to the nearest unit.
        upper = min((price + (1 if quantum == 1 else quantum / 2)) / top for price, top, _ in evidence)
        coherent = lower <= upper
        if not coherent:
            lower, upper = center - .012, center + .012
        unit_lower = max(price / top for price, top, _ in evidence)
        unit_upper = min((price + 1) / top for price, top, _ in evidence)
        self.observations.append(Observation(self.round - 1, lower, upper, center, coherent, quantum, unit_lower, unit_upper))

    def respond(self, message):
        self.round += 1
        if not isinstance(message, dict) or self.closed or self.round > self.horizon:
            return self._finish("walk_away", "session_unavailable")
        kind = message.get("type")
        if kind in ("accept", "walk_away"):
            return self._finish("walk_away", "buyer_ended")
        items = lines_in(message) if kind in ("request", "counter") else []
        if kind == "request" and self.basket is not None and any(
                isinstance(i, dict) and isinstance(i.get("sku"), str) and i["sku"] in self.catalog for i in items):
            # A new structured request (a swap or a new bundle) replaces the basket.
            # Learning restarts, and the time guard applies because rounds are already spent.
            self.requested, self.previous, self.observations, self.rejections = {}, None, [], []
            self.last_bid, self.basket, self.off_model = None, None, "new_request"
        if self.basket is None:
            self._open(items)
        basket = self.basket
        if basket.potential <= 0:
            return self._finish("walk_away", "no_sellable_lines")
        if self.previous is not None:
            self.rejections.append((self.round - 1, (self.previous + 1) / basket.top))
        self._observe(items)
        if self.off_model is None:
            self.off_model = self._off_model_signal(kind, items)
        status, bid_value = self._certificate(items)
        fingerprint = None if bid_value is None else tuple(sorted((i["sku"], i["qty"], i["unit_price"]) for i in items))
        repeated = fingerprint is not None and fingerprint == self.last_bid
        self.last_bid = fingerprint
        if bid_value is not None and bid_value >= (basket.value(self.previous) if self.previous is not None else 1.0) - 1e-10:
            return self._finish("accept", "bid_matches_quote", certificate=status, bid_value=bid_value)

        cap = self.previous if self.previous is not None else basket.top
        scenarios, confidence, rounded, supported = forecast(self.observations, self.rejections, self.round, self.horizon, basket.floor / basket.top)
        opening = self.observations[0].center if self.observations else None
        decision = choose(basket, scenarios, self.round, self.horizon, cap, bid_value, confidence, opening, rounded, self.observations, supported)
        if self.round == 1 and not rounded and opening is not None and opening < basket.floor / basket.top - .035 and decision.action == "offer":
            markdown = max(0.0, min(.09, .70-opening))
            quote = basket.quote(cap - markdown * (cap-basket.floor))
            decision = Decision("offer", "opening_price_probe", quote, basket.value(total(quote)), [])
        points = self.observations
        if len(points) >= 3 and points[-1].turn == self.round - 1:
            last, prior = points[-1], points[-2]
            # A high binding bid with two equal positive increments supports
            # a one-step quote even if every observed price ends in zero.
            if (rounded and self.round == 3 and bid_value is not None
                    and points[0].center > basket.floor / basket.top
                    and .003 < last.center - prior.center < .02
                    and abs(last.center - 2 * prior.center + points[0].center) < 1e-9):
                predicted = 2 * last.center - prior.center
                quote = basket.quote(min(cap, predicted * basket.top))
                decision = Decision("offer", "one_step_binding_trend", quote, basket.value(total(quote)), [])
            firm = (last.coherent and prior.coherent and prior.turn == last.turn - 1
                    and abs(last.center-prior.center) < 1e-10
                    and points[1].center > points[0].center + .025
                    and abs(points[1].center-last.center) < 1e-10)
            if firm and repeated and (not rounded or self.round >= 4):
                return self._finish("accept", "repeated_verified_bid", certificate=status, bid_value=bid_value)
            if firm and not rounded and last.unit_lower * basket.top >= basket.floor:
                quote = basket.quote(min(cap, last.center * basket.top))
                decision = Decision("offer", "rebalance_repeated_price", quote, basket.value(total(quote)), [])
            elif len(basket.lines) > 1 and basket.cheapest_share < basket.floor / basket.top - .012:
                share = self._partial_budget(points, firm, cap, rounded)
                subset = basket.smaller_offer(share, 0) if share is not None else None
                if subset:
                    profit = sum(i["qty"] * (i["unit_price"] - self.catalog[i["sku"]].cost) for i in subset)
                    if bid_value is None or profit / basket.potential > bid_value:
                        decision = Decision("offer", "early_affordable_subbasket", subset, profit / basket.potential, [])
        facts = {"certificate": status, "bid_value": bid_value, "model_weight": confidence,
                 "bid_share": self.observations[-1].center if self.observations and self.observations[-1].turn == self.round - 1 else None,
                 "price_interval": [self.observations[-1].lower, self.observations[-1].upper] if self.observations else None,
                 "continuation": decision.value, "alternatives": decision.alternatives, "rounding_consistent": rounded}
        if self.off_model:
            decision = self._guarded(basket, cap, bid_value, decision)
            facts["signal"] = self.off_model
        if decision.action != "offer":
            return self._finish(decision.action, decision.reason, **facts)
        quote = decision.lines
        if MIN_STEP and self.previous is not None and total(quote) > self.previous * (1 - MIN_STEP) and \
                [(i["sku"], i["qty"]) for i in quote] == [(p.sku, q) for p, q in basket.lines]:
            moved = basket.quote(max(basket.floor, self.previous * (1 - MIN_STEP)))
            if total(moved) < total(quote):
                if bid_value is not None and bid_value >= basket.value(total(moved)) - 1e-10:
                    return self._finish("accept", "bid_meets_moved_quote", **facts)
                quote = moved
        if self._certificate(quote)[0] != "verified" or total(quote) > cap:
            return self._finish("walk_away", "quote_failed_verification", **facts)
        self.previous = total(quote)
        if [(i["sku"], i["qty"]) for i in quote] != [(p.sku, q) for p, q in basket.lines]:
            basket = self.basket = Basket(tuple(Line(self.catalog[i["sku"]], i["qty"]) for i in quote))
            self.rejections = []
            self.last_bid = None
        basket.last_total = self.previous
        basket.last_lines = [dict(line) for line in quote]
        self.audit.append({"round": self.round, "action": "offer", "reason": decision.reason,
                           "total": self.previous, **facts})
        return {"type": "offer", "items": quote, "text": VOICE["offer"]}

    def _off_model_signal(self, kind, items):
        """Name a buyer move that no fitted buyer model makes, or return None.

        The fitted buyers always send priced lines for the basket under negotiation, never
        drop a line or a unit on their own, never open below a third of list price, and
        never cut their bid far below their best earlier bid. LLM buyers can do all four.
        Only structured fields are read; the text is still ignored.
        """
        wanted = {product.sku: quantity for product, quantity in self.basket.lines}
        priced = {}
        for item in items:
            if (isinstance(item, dict) and isinstance(item.get("sku"), str) and item["sku"] in wanted
                    and type(item.get("qty")) is int and item["qty"] > 0 and number(item.get("unit_price"))):
                priced.setdefault(item["sku"], []).append(item)
        if kind in ("request", "counter") and not priced:
            return "no_priced_bid"
        if kind == "counter" and (set(wanted) - set(priced) or any(
                lines[0]["qty"] < wanted[sku] for sku, lines in priced.items() if len(lines) == 1)):
            return "basket_shrunk"
        if self.round == 1 and self.observations and self.observations[0].center < 1 / 3:
            return "very_low_anchor"
        shares = [o.center for o in self.observations]
        if len(shares) >= 2 and self.observations[-1].turn == self.round - 1 and max(shares) - shares[-1] > FALL_LIMIT:
            return "falling_bid"
        return None

    def _guarded(self, basket, cap, bid_value, decision):
        """Add a time guard to the model's decision once the buyer is off-model.

        Each quote must close at least 65% of the gap to the higher of the floor and the
        buyer's best bid, and reach it by round 9. A verified bid that meets that
        quote is accepted, and round 10 accepts any verified bid instead of walking away.
        """
        if self.round >= self.horizon:
            if bid_value is not None and bid_value > 0 and decision.action != "accept":
                return Decision("accept", "guard_final_bid", [], bid_value, [])
            return decision
        best = max((o.center for o in self.observations), default=0.0) * basket.top
        base = max(basket.floor, min(best, basket.top))
        left = max(0, self.horizon - 1 - self.round)
        quote = basket.quote(max(basket.floor, min(cap, base + (cap - base) * min(.35, left / (left + 1)))))
        if decision.action != "accept" and bid_value is not None and bid_value >= basket.value(total(quote)) - 1e-10:
            return Decision("accept", "guard_bid_meets_pace", [], bid_value, [])
        same = decision.action == "offer" and [(i["sku"], i["qty"]) for i in decision.lines] == [(p.sku, q) for p, q in basket.lines]
        if same and total(quote) < total(decision.lines):
            return Decision("offer", "guard_minimum_pace", quote, basket.value(total(quote)), [])
        return decision

    def _partial_budget(self, points, firm, cap, rounded):
        basket = self.basket
        floor_share = basket.floor / basket.top
        if rounded:
            # A buyer nearing its early deadline can be within one price tick
            # of the cheapest line while the full basket remains out of reach.
            if (self.round == max(3, round(self.horizon * .6))
                    and max(p.center for p in points) < floor_share - .035
                    and points[-1].upper >= basket.cheapest_share - .012
                    and all(b.center > a.center for a, b in zip(points, points[1:]))):
                return max(basket.cheapest_share, points[-1].lower)
            return None
        if firm:
            return points[-1].center
        if self.round == 3 and len(points) == 3:
            first_step = points[1].center - points[0].center
            next_step = points[2].center - points[1].center
            projected = points[-1].center + min(first_step, next_step) - .001
            if (.003 < first_step < .025 and abs(first_step - next_step) < .001
                    and basket.cheapest_share <= projected < floor_share - .02):
                return projected
        fitted = interval_limit(points, self.horizon, self.round)
        if fitted and fitted[1]:
            return fitted[0]
        # A rejected floor is inconclusive while a near-floor buyer is still
        # raising its willingness to pay. Preserve the full basket in that case.
        if (points[0].center * 1.09 >= floor_share and points[-1].center > points[-2].center + .001
                and all(b.center >= a.center for a,b in zip(points,points[1:]))):
            return None
        direct = direct_probe(points, self.round, basket.cheapest_share)
        if direct is not None and basket.cheapest_share <= direct < basket.floor / basket.top - .022 and (
                cap <= basket.floor + .001*basket.top or points[0].center * 1.09 < basket.floor / basket.top):
            return direct
        if cap <= basket.floor + .001 * basket.top:
            # A rejected full-basket floor can still leave cheaper lines viable.
            return max(basket.cheapest_share + 1e-9, points[-1].center)
        if (self.round >= 5 and cap <= basket.floor + .091 * (basket.top-basket.floor)
                and points[-1].center < basket.cheapest_share - .02):
            return basket.cheapest_share + 1e-9
        if (self.round >= self.horizon - 2 and
                cap <= basket.floor + .151 * (basket.top - basket.floor)
                and len(self.rejections) >= 2 and self.rejections[-2][1] - self.rejections[-1][1] <= .011):
            return max(basket.cheapest_share + 1e-9, points[-1].center)
        return None

    def _finish(self, action, reason, **facts):
        self.closed = True
        self.audit.append({"round": self.round, "action": action, "reason": reason, **facts})
        return {"type": action, "text": VOICE[action]}
