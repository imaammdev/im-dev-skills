import unittest

from tests.helpers import make_ctx
from toko.routes import dispatch


class GetProductTest(unittest.TestCase):
    def test_found_case_insensitive(self):
        status, body = dispatch(make_ctx(), "GET", "/products/tas-01")
        self.assertEqual((status, body["sku"], body["price_idr"]), (200, "TAS-01", 150_000))

    def test_not_found(self):
        status, body = dispatch(make_ctx(), "GET", "/products/NOPE-99")
        self.assertEqual((status, body["error"]["code"]), (404, "not_found"))

    def test_invalid_sku(self):
        status, body = dispatch(make_ctx(), "GET", "/products/x")
        self.assertEqual((status, body["error"]["code"]), (400, "invalid_sku"))
