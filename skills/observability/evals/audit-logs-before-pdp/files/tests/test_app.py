import unittest

from app import auth, checkout, otp_sender


class AuthTest(unittest.TestCase):
    def setUp(self):
        auth.register(7, "Siti@Example.com", "3171234567890001")

    def test_login_wrong_password(self):
        self.assertIsNone(auth.login("siti@example.com", "salah"))

    def test_login_ok(self):
        self.assertEqual(auth.login("siti@example.com", "changeme"), 7)

    def test_otp_sent(self):
        self.assertTrue(auth.send_login_otp("+6281234567890", "481516"))
        self.assertIn(("+6281234567890", "481516"), otp_sender.SENT)


class CheckoutTest(unittest.TestCase):
    def test_paid(self):
        r = checkout.checkout(7, {"card_token": "tok_ok_1", "items": [{"qty": 2, "price_idr": 50000}]})
        self.assertEqual((r["ok"], r["total_idr"]), (True, 100000))

    def test_declined(self):
        r = checkout.checkout(7, {"card_token": "tok_declined_9", "items": [{"qty": 1, "price_idr": 1000}]})
        self.assertEqual(r, {"ok": False, "reason": "payment_failed"})
