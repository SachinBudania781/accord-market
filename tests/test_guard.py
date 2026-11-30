import unittest

from seller import Seller


STORE = {
    "Q1": {"price": 2599, "cost": 1300, "stock": 3, "category": "home"},
    "Q2": {"price": 949, "cost": 600, "stock": 2, "category": "home"},
    "Q5": {"price": 2399, "cost": 1200, "stock": 2, "category": "home"},
}
POLICY = {"min_margin": {"home": .30}, "max_discount": .25, "max_rounds": 10}


def line(sku="Q1", qty=1, price=2100):
    return {"sku": sku, "qty": qty, "unit_price": price}


class GuardTests(unittest.TestCase):
    def start(self, items):
        seller = Seller(STORE, POLICY)
        seller.start("guard")
        seller.respond({"type": "request", "items": items})
        return seller

    def test_steadily_rising_bids_leave_the_guard_off(self):
        seller = self.start([line(price=1700)])
        for price in (1760, 1820, 1880):
            seller.respond({"type": "counter", "items": [line(price=price)]})
        self.assertIsNone(seller.off_model)

    def test_a_large_fall_turns_the_guard_on_and_the_price_moves(self):
        seller = self.start([line(price=1700)])
        seller.respond({"type": "counter", "items": [line(price=2200)]})
        result = seller.respond({"type": "counter", "items": [line(price=1800)]})
        self.assertEqual(seller.off_model, "falling_bid")
        self.assertEqual(result["type"], "offer")
        self.assertLess(result["items"][0]["unit_price"], STORE["Q1"]["price"])

    def test_a_text_only_counter_turns_the_guard_on(self):
        seller = self.start([line(price=1700)])
        seller.respond({"type": "counter", "text": "Can you do better?"})
        self.assertEqual(seller.off_model, "no_priced_bid")

    def test_a_dropped_line_turns_the_guard_on(self):
        seller = self.start([line(price=2000), line("Q2", price=740)])
        seller.respond({"type": "counter", "items": [line(price=2050)]})
        self.assertEqual(seller.off_model, "basket_shrunk")

    def test_round_ten_takes_a_legal_bid_instead_of_walking(self):
        seller = self.start([line(price=600)])
        for _ in range(8):
            seller.respond({"type": "counter", "items": [line(price=610)]})
        result = seller.respond({"type": "counter", "items": [line(price=1960)]})
        self.assertEqual(seller.off_model, "very_low_anchor")
        self.assertEqual(result["type"], "accept")

    def test_a_new_request_replaces_the_basket(self):
        seller = self.start([line(price=2000)])
        seller.respond({"type": "counter", "items": [line(price=2050)]})
        seller.respond({"type": "request", "items": [line("Q5", price=1700)]})
        self.assertEqual(seller.off_model, "new_request")
        self.assertEqual([product.sku for product, _ in seller.basket.lines], ["Q5"])
        result = seller.respond({"type": "counter", "items": [line("Q5", price=1900)]})
        self.assertIn(result["type"], ("offer", "accept"))
        if result["type"] == "offer":
            self.assertEqual([i["sku"] for i in result["items"]], ["Q5"])


if __name__ == "__main__":
    unittest.main()
