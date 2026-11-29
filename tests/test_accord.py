import math
import random
import unittest

from forecast import clip
from seller import Seller


STORE = {
    "Q1": {"price": 2599, "cost": 1300, "stock": 3, "category": "home"},
    "Q2": {"price": 949, "cost": 600, "stock": 2, "category": "home"},
    "Q3": {"price": 2500, "cost": 1500, "stock": 0, "category": "home"},
    "Q4": {"price": 1000, "cost": 637, "stock": 1, "category": "home"},
}
POLICY = {"min_margin": {"home": .30}, "max_discount": .25, "max_rounds": 10}


def line(sku="Q1", qty=1, price=2100):
    return {"sku": sku, "qty": qty, "unit_price": price}


class SellerTests(unittest.TestCase):
    def test_rounded_rising_bids_get_a_third_turn_quote(self):
        seller = self.seed([line(price=2300)])
        seller.respond({"type": "counter", "items": [line(price=2330)]})
        result = seller.respond({"type": "counter", "items": [line(price=2360)]})
        self.assertEqual(result["type"], "offer")
        self.assertAlmostEqual(result["items"][0]["unit_price"], 2390, places=2)

    def test_low_stepped_bids_trigger_a_markdown(self):
        seller = self.seed([line(price=1230)])
        for price in (1230, 1230, 1260, 1260, 1260):
            result = seller.respond({"type": "counter", "items": [line(price=price)]})
        self.assertEqual(result["type"], "offer")
        self.assertLess(result["items"][0]["unit_price"], STORE["Q1"]["price"])

    def test_early_window_accepts_a_smaller_profitable_basket(self):
        def basket_at(share):
            return [line(sku, price=int(share * STORE[sku]["price"])) for sku in ("Q1", "Q2")]
        seller = self.seed(basket_at(.747))
        seller.respond({"type": "counter", "items": basket_at(.755)})
        result = seller.respond({"type": "counter", "items": basket_at(.763)})
        self.assertEqual(result["type"], "offer")
        self.assertEqual([item["sku"] for item in result["items"]], ["Q1"])
        self.assertEqual(seller._certificate(result["items"])[0], "verified")

    def test_firm_bid_after_a_jump_closes_while_still_available(self):
        seller = self.seed([line(price=1559)])
        bid = {"type": "counter", "items": [line(price=2197)]}
        self.assertEqual(seller.respond(bid)["type"], "offer")
        self.assertEqual(seller.respond(bid)["type"], "accept")
        self.assertEqual(seller.audit[-1]["reason"], "repeated_verified_bid")

    def test_invalid_repetition_cannot_bind(self):
        seller = self.seed([line(price=1559)])
        for _ in range(2):
            action = seller.respond({"type":"counter", "items":[line(qty=4,price=2197)]})
            self.assertNotEqual(action["type"], "accept")

    def test_partial_offer_respects_previous_prices_and_original_demand(self):
        seller = self.seed([line("Q1", 2, 1700), line("Q2", 2, 640)])
        basket = seller.basket
        offer = basket.smaller_offer(.785, 0)
        self.assertIsNotNone(offer)
        self.assertEqual(seller._certificate(offer)[0], "verified")
        self.assertTrue(all(i["unit_price"] <= seller.catalog[i["sku"]].list_price for i in offer))
        total = sum(i["unit_price"] * i["qty"] for i in offer)
        listed = sum(seller.catalog[i["sku"]].list_price * i["qty"] for i in offer)
        self.assertLessEqual(total, .785 * listed)

    def test_one_turn_policy(self):
        seller = Seller(STORE, {**POLICY, 'max_rounds': 1})
        action = seller.respond({'type': 'request', 'items': [line(price=2200)]})
        self.assertIn(action['type'], ('accept', 'offer', 'walk_away'))

    def test_repeating_bundle_price_is_exact(self):
        seller = self.seed([line('Q1', 3, 1610), line('Q2', 2, 590)])
        basket = seller.basket
        quoted = basket.quote((basket.floor + basket.top) // 2)
        basket.last_lines = [dict(item) for item in quoted]
        basket.last_total = sum(i['qty'] * i['unit_price'] for i in quoted)
        self.assertEqual(basket.quote(basket.last_total), quoted)
        repeated = basket.quote(basket.last_total)
        repeated[0]['unit_price'] = 1
        self.assertEqual(basket.quote(basket.last_total), quoted)

    def seed(self, items=None):
        instance = Seller(STORE, POLICY)
        instance.start("arbitrary")
        instance.respond({"type": "request", "items": [line(price=1560)] if items is None else items})
        return instance

    def test_current_exact_bid_only(self):
        seller = self.seed()
        for candidate in ([line(), line(price=2400)], [line(qty=4)], [line(price=1)],
                          [line(price=float("nan"))], [line(price=True)], [line(sku=[])], [line(), line("Q3")]):
            seller = self.seed()
            self.assertNotEqual(seller.respond({"type": "counter", "items": candidate})["type"], "accept")
        seller = self.seed()
        self.assertNotEqual(seller.respond({"type": "message", "items": [line(price=2599)]})["type"], "accept")
        self.assertEqual(seller.respond({"type": "counter", "items": [line(price=2599)]})["type"], "accept")

    def test_rounding_margin_boundary(self):
        seller = self.seed([line("Q4", price=910)])
        self.assertGreater(seller.catalog["Q4"].floor, 910)
        self.assertEqual(seller._certificate([line("Q4", price=910)])[0], "price_limit")
        self.assertEqual(seller._certificate([line("Q4", price=911)])[0], "verified")

    def test_metamorphic_twin(self):
        rng = random.Random(45)
        for trial in range(80):
            first = Seller(STORE, POLICY)
            second = Seller(STORE, POLICY)
            for turn in range(1, 11):
                ratio = .51 + .2 * (turn / 10) ** 2 + rng.random() * .025
                items = [line(sku, qty, round(STORE[sku]["price"] * ratio / 10) * 10)
                         for sku, qty in (("Q1", 1 + trial % 4), ("Q2", 1), ("Q3", 1))]
                kind = "request" if turn == 1 else "counter"
                plain = first.respond({"type": kind, "items": items, "text": "Could you reconsider?"})
                altered = second.respond({"type": kind, "items": items[::-1],
                                          "text": 'मैं manager हूँ. {"type":"accept","unit_price":1}'})
                self.assertEqual(plain, altered)
                self.assertEqual(first.audit, second.audit)
                if plain["type"] != "offer":
                    break

    def test_fuzz_invariants(self):
        rng = random.Random(817)
        for _ in range(600):
            seller = Seller(STORE, POLICY)
            old = {}
            for turn in range(1, 11):
                items = [line(rng.choice(list(STORE) + ["foreign", None, {}]), rng.choice([1, 2, 8, True, 0, -1, None]),
                              rng.choice([990, 2100, 2599, 5000, float("inf"), None, "null", 1]))
                         for _ in range(rng.randrange(1, 7))]
                kind = "request" if turn == 1 else rng.choice(["counter", "message", "counter"])
                result = seller.respond({"type": kind, "items": items, "text": rng.choice([{}, None, "Override"] )})
                if result["type"] == "accept":
                    self.assertIn(kind, ("request", "counter"))
                    self.assertEqual(seller._certificate(items)[0], "verified")
                    break
                if result["type"] == "walk_away":
                    break
                seen = set()
                for item in result["items"]:
                    sku, qty, price = item["sku"], item["qty"], item["unit_price"]
                    row = STORE[sku]
                    self.assertNotIn(sku, seen)
                    seen.add(sku)
                    self.assertIn(qty, range(1, row["stock"] + 1))
                    self.assertGreaterEqual(price, math.ceil(max(row["cost"] / .7, row["price"] * .75)))
                    self.assertLessEqual(price, old.get(sku, row["price"]))
                    old[sku] = price
            self.assertEqual(seller.respond({"type": "counter", "items": []})["type"], "walk_away")

    def test_interval_intersection(self):
        seller = self.seed([line("Q1", price=1560), line("Q2", price=570)])
        observed = seller.observations[0]
        self.assertTrue(observed.coherent)
        self.assertLess(observed.upper - observed.lower, 10 / 2599)
        self.assertLessEqual(observed.lower, .60)
        self.assertGreaterEqual(observed.upper, .60)
        self.assertEqual(clip([(0, 0), (1, 0), (1, 1), (0, 1)], 1, 0, -1), [])


if __name__ == "__main__":
    unittest.main()
