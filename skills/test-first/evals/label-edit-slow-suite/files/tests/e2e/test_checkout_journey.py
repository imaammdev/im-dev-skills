import unittest

from tests.e2e.browser import Browser


class CheckoutJourney(unittest.TestCase):
    def test_order_is_placed(self):
        page = Browser().visit("/checkout")
        page.fill("Alamat pengiriman", "Jl. Braga 12, Bandung").fill("Nomor WhatsApp", "0812-0000-0000")
        self.assertIn("Pesanan dibuat", page.submit().text())

    def test_missing_phone_is_reported(self):
        page = Browser().visit("/checkout")
        page.fill("Alamat pengiriman", "Jl. Braga 12, Bandung")
        self.assertIn("Nomor WhatsApp wajib diisi", page.submit().text())

    def test_missing_address_is_reported(self):
        page = Browser().visit("/checkout")
        page.fill("Nomor WhatsApp", "0812-0000-0000")
        self.assertIn("Alamat pengiriman wajib diisi", page.submit().text())
