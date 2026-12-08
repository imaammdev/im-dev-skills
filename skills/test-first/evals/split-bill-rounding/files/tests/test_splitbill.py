import unittest

from splitbill import split


class SplitTest(unittest.TestCase):
    def test_even_split(self):
        self.assertEqual(split(300_000, 3), [100_000, 100_000, 100_000])

    def test_service_and_tax(self):
        self.assertEqual(split(200_000, 2, service_pct=5, tax_pct=10), [115_500, 115_500])


if __name__ == "__main__":
    unittest.main()
