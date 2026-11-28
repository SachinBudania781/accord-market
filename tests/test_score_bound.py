import unittest

from tools.score_bound import optimistic_value


def row(price, cost):
    return dict(price=price, cost=cost, stock=1, category='x')


class BoundTests(unittest.TestCase):
    policy = {'min_margin': {'x': .10}, 'max_discount': .4}

    def bound(self, store, limit):
        case = dict(items=[dict(sku=sku, qty=1) for sku in store], reservation=limit, anchor=.50)
        return optimistic_value(case, store, self.policy)

    def test_profitable_subbasket(self):
        # The second line makes the full basket unaffordable. Selling A still earns profit.
        self.assertAlmostEqual(self.bound({'A': row(1000, 100), 'B': row(1000, 850)}, .70), 601 / 1050, places=7)

    def test_rounded_buyer_bid_can_beat_unrounded_limit(self):
        self.assertAlmostEqual(self.bound({'A': row(1001, 100)}, .756), 660 / 901)

    def test_truncating_buyers_have_no_rounding_bonus(self):
        case = dict(items=[dict(sku="A", qty=1)], reservation=.756, anchor=.5)
        for mode in ("stress", "transfer"):
            self.assertAlmostEqual(optimistic_value(case, {"A": row(1001, 100)}, self.policy, mode),
                                   (.756 * 1001 - 100) / 901)
