import unittest

from checkout import Order


class OrderTest(unittest.TestCase):
    def test_total_adds_shipping_under_threshold(self):
        o = Order()
        o.add("Kopi Gayo 250g", 2, 65_000)
        self.assertEqual(o.total(), 145_000)

    def test_free_shipping_from_threshold(self):
        o = Order()
        o.add("Kopi Toraja 1kg", 1, 240_000)
        self.assertEqual(o.total(), 240_000)


if __name__ == "__main__":
    unittest.main()
