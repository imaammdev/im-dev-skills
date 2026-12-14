import unittest

from tests.e2e.browser import Browser


class OrdersJourney(unittest.TestCase):
    def test_order_is_tracked(self):
        page = Browser().visit("/orders/track")
        page.fill("Nomor pesanan", "TS-1042")
        self.assertIn("Pesanan sedang dikirim", page.submit().text())

    def test_empty_order_number_is_reported(self):
        page = Browser().visit("/orders/track")
        self.assertIn("Nomor pesanan wajib diisi", page.submit().text())
