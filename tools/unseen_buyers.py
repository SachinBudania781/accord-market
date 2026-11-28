"""Frozen-policy challenge: variable buying windows and private willingness to pay."""

from transfer_buyers import BudgetBuyer


class VariableWindow(BudgetBuyer):
    anchor = None

    def __init__(self, scenario, store, rng):
        super().__init__(dict(scenario), store, rng)
        self.s["deadline"] = rng.randint(4, 9)
        self.power = rng.uniform(.65, 1.4)

    def ratio(self, turn):
        return self.share((turn / self.s["deadline"]) ** self.power)


class PrivateWindow(BudgetBuyer):
    def __init__(self, scenario, store, rng):
        super().__init__(dict(scenario), store, rng)
        self.s["deadline"] = rng.randint(5, 10)
        self.increment = rng.uniform(.001, .006)

    def ratio(self, turn):
        return min(self.s["reservation"], self.s["anchor"] + self.increment * turn)

    def threshold(self, turn):
        return self.s["reservation"]


BUYERS = {"variable_window": VariableWindow, "private_window": PrivateWindow}
