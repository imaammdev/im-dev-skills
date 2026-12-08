import unittest

from search import normalize, search

PRODUCTS = [
    {"id": 1, "name": "Tas Kulit Café", "sold": 10, "price_idr": 100000},
    {"id": 2, "name": "Dompet Tas Mini", "sold": 99, "price_idr": 50000},
    {"id": 3, "name": "Tas Batik", "sold": 10, "price_idr": 80000},
    {"id": 4, "name": "Sepatu Denim", "sold": 500, "price_idr": 300000},
]


class SearchTest(unittest.TestCase):
    def test_normalize_strips_accents(self):
        self.assertEqual(normalize("Café  Señorita!"), "cafe senorita")

    def test_prefix_first_then_sold_then_name(self):
        self.assertEqual([p["id"] for p in search(PRODUCTS, "tas")], [3, 1, 2])

    def test_all_words_must_match(self):
        self.assertEqual([p["id"] for p in search(PRODUCTS, "kulit cafe")], [1])


class BrowseTest(unittest.TestCase):
    def test_empty_query_lists_best_sellers_first(self):
        self.assertEqual([p["id"] for p in search(PRODUCTS, "")], [4, 2, 3, 1])
