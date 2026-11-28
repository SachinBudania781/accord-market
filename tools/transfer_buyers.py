"""Additional local validation buyers with distinct deadlines and concession schedules."""

import math
from buyers import Buyer


class BudgetBuyer(Buyer):
    feasible, zone, anchor = .87, (.10, .95), (.50, .69)
    deadline, stubborn = 7, 0

    def priced(self, items, ratio):
        return [dict(item, unit_price=max(1, math.floor(self.store[item["sku"]]["price"] * ratio))) for item in items]

    def respond(self, message):
        turn = message["round"]
        offer = self.usable(message.get("items")) if message["type"] == "offer" else None
        if offer:
            self.basket = [dict(sku=i["sku"], qty=i["qty"]) for i in offer]
            if self.total(offer) <= self.threshold(turn) * self.listed(offer):
                return {"type": "accept", "text": "Agreed."}
        if turn >= self.s["deadline"]:
            return {"type": "walk_away", "text": "My buying window has closed."}
        return {"type": "counter", "items": self.priced(self.basket, self.ratio(turn)), "text": "Here is my current bid."}

    def threshold(self, turn):
        return self.ratio(turn)

    def share(self, progress):
        return self.s["anchor"] + (self.s["reservation"] - self.s["anchor"]) * min(1, progress)


class EarlyPlateau(BudgetBuyer):
    deadline, anchor = 5, None

    def ratio(self, turn):
        return self.share((turn / self.deadline) ** .85)


class Staircase(BudgetBuyer):
    def ratio(self, turn):
        return self.share((turn // 2) / 3)


class SilentBudget(BudgetBuyer):
    deadline = 9

    def ratio(self, turn):
        return self.s["anchor"]

    def threshold(self, turn):
        return self.s["reservation"]


class LastCall(BudgetBuyer):
    deadline, anchor = 3, None

    def ratio(self, turn):
        return self.share(turn / self.deadline)


BUYERS = {"early_plateau": EarlyPlateau, "staircase": Staircase, "silent_budget": SilentBudget, "last_call": LastCall}
