import unittest

from tests.e2e.browser import Browser


class LoginJourney(unittest.TestCase):
    def test_customer_signs_in(self):
        page = Browser().visit("/login")
        page.fill("Email", "sari@example.com").fill("Kata sandi", "rahasia-123")
        self.assertIn("Selamat datang kembali", page.submit().text())

    def test_missing_password_is_reported(self):
        page = Browser().visit("/login")
        page.fill("Email", "sari@example.com")
        self.assertIn("Kata sandi wajib diisi", page.submit().text())
