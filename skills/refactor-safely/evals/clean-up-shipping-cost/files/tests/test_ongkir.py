import unittest

from ongkir import shipping_cost


class ShippingCostTest(unittest.TestCase):
    def test_jawa_one_kilo(self):
        self.assertEqual(shipping_cost(1000, "jawa"), 9000)

    def test_papua_two_and_a_half_kilo(self):
        self.assertEqual(shipping_cost(2500, "papua"), 65000)
