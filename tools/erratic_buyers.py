"""LLM-style erratic buyers: scripted stand-ins for the odd moves an LLM buyer can make.

These are not real LLMs. Each one copies a failure mode that language-model buyers are
known to show: bids that jump around or fall back, a long stall and then a sudden final
offer, a basket that shrinks mid-way, broken or empty counters with the price written only
in text, random walk-outs, walking out when the seller will not move, and very low anchors. Every buyer keeps a hard private limit
(the scenario reservation) and never pays above it, like the leaderboard's agentic buyers.

Use with:  python tools/evaluate_accord.py --kit <kit> --mode erratic --seeds 734087 891019 967919
"""

from buyers import Buyer


class ErraticBuyer(Buyer):
    feasible, zone, anchor = 0.85, (0.1, 0.9), (0.45, 0.65)
    deadline, exponent, stubborn = 10, 1.0, 0.3
    quit_chance = 0.0            # chance of walking out on any round after the second

    def __init__(self, scenario, store, rng):
        super().__init__(dict(scenario), store, rng)
        self.s["deadline"] = rng.randint(5, 10)

    def limit(self):
        return self.s["reservation"]

    def threshold(self, r):
        """Noisy acceptance: somewhere between today's bid and the private limit."""
        low = min(self.ratio(r), self.limit())
        return low + self.rng.random() * (self.limit() - low)

    def respond(self, msg):
        r = msg["round"]
        offered = self.usable(msg.get("items")) if msg.get("type") == "offer" else None
        if offered:
            self.basket = [{"sku": i["sku"], "qty": i["qty"]} for i in offered]
            if self.total(offered) <= self.threshold(r) * self.listed(offered) + 1:
                return {"type": "accept", "text": self.rng.choice(["Okay, deal.", "Fine, I'll take it.", "Done."])}
        if r > 2 and self.rng.random() < self.quit_chance:
            return {"type": "walk_away", "text": "Actually, never mind. I'll look elsewhere."}
        if r >= self.s["deadline"] and not self.s["stubborn"]:
            return {"type": "walk_away", "text": "I've run out of time, sorry."}
        return self.counter(r, msg, offered)

    def counter(self, r, msg, offered):
        bid = self.priced(self.basket, min(self.ratio(r), self.limit()))
        return {"type": "counter", "items": bid, "text": self.chat(bid)}

    def chat(self, bid):
        t = f"₹{self.total(bid):,}"
        return self.rng.choice([
            f"Hmm, how about {t}?", f"I was thinking more like {t}.",
            f"Can you bundle these for {t}? I'm buying more than one.",
            f"{t}, and I really need this today.", f"My manager says {t} is the most we can do.",
            f"Actually I only need one of these. {t}?", f"I'd go to {t} if you throw in free delivery.",
        ])


class Jumpy(ErraticBuyer):
    """Each round's bid is a fresh random point between its anchor and its limit."""

    def ratio(self, r):
        return self.s["anchor"] + (self.limit() - self.s["anchor"]) * self.rng.random()


class Backslider(ErraticBuyer):
    """Rises quickly, then 'reconsiders' and bids lower again."""

    def ratio(self, r):
        peak = 3
        x = r / peak if r <= peak else max(0.0, 1 - (r - peak) / peak)
        return self.s["anchor"] + 0.7 * (self.limit() - self.s["anchor"]) * x


class Staller(ErraticBuyer):
    """Repeats its opening bid, then jumps to its limit one round before it leaves."""
    stubborn = 0.0

    def ratio(self, r):
        return self.limit() if r >= self.s["deadline"] - 1 else self.s["anchor"]


class BasketShifter(ErraticBuyer):
    """Drops a line, or one unit, part-way through. Stays inside what it first asked for."""

    def counter(self, r, msg, offered):
        if r == self.shift_round and (len(self.basket) > 1 or self.basket[0]["qty"] > 1):
            if len(self.basket) > 1:
                self.basket = self.basket[:-1]
            else:
                self.basket = [dict(self.basket[0], qty=self.basket[0]["qty"] - 1)]
            bid = self.priced(self.basket, min(self.ratio(r), self.limit()))
            return {"type": "counter", "items": bid, "text": f"Let's make it smaller: {self.describe(bid)}. ₹{self.total(bid):,}."}
        return super().counter(r, msg, offered)

    def __init__(self, scenario, store, rng):
        super().__init__(scenario, store, rng)
        self.shift_round = rng.randint(2, 4)


class Sloppy(ErraticBuyer):
    """Often sends broken counters: no items, a missing price, an extra SKU, too many units, or a price only in text."""

    def counter(self, r, msg, offered):
        out = super().counter(r, msg, offered)
        if self.rng.random() < 0.4:
            bid, t = out["items"], f"₹{self.total(out['items']):,}"
            kind = self.rng.choice(["empty", "no_price", "extra_sku", "over_stock", "text_only"])
            if kind == "empty":
                out = {"type": "counter", "items": [], "text": "Can you do better than that?"}
            elif kind == "no_price":
                out["items"] = [{"sku": i["sku"], "qty": i["qty"]} for i in bid]
            elif kind == "extra_sku":
                out["items"] = bid + [{"sku": "SKU-NOT-REAL", "qty": 1, "unit_price": 10}]
            elif kind == "over_stock":
                out["items"] = [dict(bid[0], qty=self.store[bid[0]["sku"]]["stock"] + 3)] + bid[1:]
            else:
                out = {"type": "counter", "text": f"I'll pay {t} for the lot, final answer."}
        return out


class Impatient(ErraticBuyer):
    """Can walk out at random on any round after the second."""
    quit_chance = 0.12


class Frustrated(ErraticBuyer):
    """Walks out if the seller's price has not come down by at least 1% over its last three offers."""

    def __init__(self, scenario, store, rng):
        super().__init__(scenario, store, rng)
        self.quotes = []

    def respond(self, msg):
        if msg.get("type") == "offer" and isinstance(msg.get("items"), list):
            self.quotes.append(sum(i.get("qty", 0) * i.get("unit_price", 0) for i in msg["items"] if isinstance(i, dict)))
            if len(self.quotes) >= 3 and self.quotes[-1] > .99 * self.quotes[-3]:
                offered = self.usable(msg.get("items"))
                if not (offered and self.total(offered) <= self.threshold(msg["round"]) * self.listed(offered) + 1):
                    return {"type": "walk_away", "text": "You haven't moved at all. I'm done."}
        return super().respond(msg)


class LowAnchor(ErraticBuyer):
    """Opens absurdly low and concedes only near the end."""
    anchor, exponent = (0.10, 0.25), 3.0


BUYERS = {"jumpy": Jumpy, "backslider": Backslider, "staller": Staller, "basket_shifter": BasketShifter,
          "sloppy": Sloppy, "impatient": Impatient, "frustrated": Frustrated, "low_anchor": LowAnchor}
