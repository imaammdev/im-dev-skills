import unittest

from shop.cart import Cart


class CartTest(unittest.TestCase):
    def test_subtotal_two_items(self):
        c = Cart("ani")
        c.add("KOPI-250", 2, 45_000)
        c.add("GULA-1KG", 1, 18_000)
        self.assertEqual(c.subtotal(), 108_000)

    def test_hemat10(self):
        c = Cart("budi")
        c.add("KOPI-1KG", 1, 160_000)
        self.assertEqual(c.total("HEMAT10"), 144_000)

    def test_unknown_promo_ignored(self):
        c = Cart("citra")
        c.add("TEH-100", 3, 12_000)
        self.assertEqual(c.total("NOPE"), 36_000)

    def test_rejects_zero_qty(self):
        c = Cart("dewi")
        with self.assertRaises(ValueError):
            c.add("KOPI-250", 0, 45_000)


if __name__ == "__main__":
    unittest.main()
