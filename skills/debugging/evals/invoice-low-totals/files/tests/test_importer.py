import unittest

from importer import parse_amount


class ParseAmountTest(unittest.TestCase):
    def test_manual_format(self):
        self.assertEqual(parse_amount("Rp1.500.000"), 1_500_000)

    def test_shopee_format(self):
        self.assertEqual(parse_amount("89.500,00"), 89_500)


if __name__ == "__main__":
    unittest.main()
