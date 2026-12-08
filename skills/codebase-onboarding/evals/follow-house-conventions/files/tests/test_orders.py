import unittest

from tests.helpers import FIXED_NOW, make_ctx
from toko.routes import dispatch


class CreateOrderTest(unittest.TestCase):
    def test_creates_with_server_price_and_clock(self):
        status, body = dispatch(make_ctx(), "POST", "/orders", {"sku": "kaos-02", "qty": "2"})
        self.assertEqual(status, 201)
        self.assertEqual(body["total_idr"], 120_000)
        self.assertEqual(body["created_at"], FIXED_NOW.isoformat())

    def test_rejects_zero_qty(self):
        status, body = dispatch(make_ctx(), "POST", "/orders", {"sku": "KAOS-02", "qty": 0})
        self.assertEqual((status, body["error"]["code"]), (422, "invalid_input"))
