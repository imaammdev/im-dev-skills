import unittest

from tests.e2e.browser import Browser


class SignupJourney(unittest.TestCase):
    def test_new_customer_creates_an_account(self):
        page = Browser().visit("/signup")
        page.fill("Nama lengkap", "Sari Wulandari").fill("Email", "sari@example.com").fill("Kata sandi", "rahasia-123")
        self.assertIn("Akun dibuat", page.submit().text())

    def test_bad_email_is_rejected_next_to_the_field(self):
        page = Browser().visit("/signup")
        page.fill("Nama lengkap", "Sari Wulandari").fill("Email", "sari-at-example").fill("Kata sandi", "rahasia-123")
        self.assertIn("Email tidak valid", page.submit().text())
