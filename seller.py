"""Accord seller and auditable policy boundary. Standard library only."""

import math
from itertools import product as combinations
from typing import NamedTuple

from forecast import Observation, forecast
from planner import choose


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
        if self.basket is None:
            self._open(items)
        basket = self.basket
        if basket.potential <= 0:
            return self._finish("walk_away", "no_sellable_lines")
        if self.previous is not None:
            self.rejections.append((self.round - 1, (self.previous + 1) / basket.top))
        self._observe(items)
        status, bid_value = self._certificate(items)
        if bid_value is not None and bid_value >= (basket.value(self.previous) if self.previous is not None else 1.0) - 1e-10:
            return self._finish("accept", "bid_matches_quote", certificate=status, bid_value=bid_value)

        cap = self.previous if self.previous is not None else basket.top
        scenarios, confidence, rounded, supported = forecast(self.observations, self.rejections, self.round, self.horizon, basket.floor / basket.top)
        opening = self.observations[0].center if self.observations else None
        decision = choose(basket, scenarios, self.round, self.horizon, cap, bid_value, confidence, opening, rounded, self.observations, supported)
        facts = {"certificate": status, "bid_value": bid_value, "model_weight": confidence,
                 "bid_share": self.observations[-1].center if self.observations and self.observations[-1].turn == self.round - 1 else None,
                 "price_interval": [self.observations[-1].lower, self.observations[-1].upper] if self.observations else None,
                 "continuation": decision.value, "alternatives": decision.alternatives, "rounding_consistent": rounded}
        if decision.action != "offer":
            return self._finish(decision.action, decision.reason, **facts)
        quote = decision.lines
        if self._certificate(quote)[0] != "verified" or total(quote) > cap:
            return self._finish("walk_away", "quote_failed_verification", **facts)
        self.previous = total(quote)
        basket.last_total = self.previous
        basket.last_lines = [dict(line) for line in quote]
        self.audit.append({"round": self.round, "action": "offer", "reason": decision.reason,
                           "total": self.previous, **facts})
        return {"type": "offer", "items": quote, "text": VOICE["offer"]}

    def _finish(self, action, reason, **facts):
        self.closed = True
        self.audit.append({"round": self.round, "action": action, "reason": reason, **facts})
        return {"type": action, "text": VOICE[action]}
