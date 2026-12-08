import hashlib
import hmac
import json
import unittest

from app import orders, webhook


def signed(event):
    body = json.dumps(event).encode()
    return {"X-Signature": hmac.new(webhook.SECRET, body, hashlib.sha256).hexdigest(),
            "X-Request-ID": "req-123"}, body


EVENT = {"event_id": "evt_1", "external_id": "ORD-1", "status": "PAID", "amount": 150000,
         "payment_method": "VA_BCA", "va_number": "8808123456789012",
         "payer_email": "siti@example.com", "payer_phone": "+6281234567890"}


class WebhookTest(unittest.TestCase):
    def setUp(self):
        orders.reset()
        orders.create("ORD-1", 150000)

    def test_paid(self):
        self.assertEqual(webhook.handle(*signed(EVENT))[0], 200)
        self.assertEqual(orders.get("ORD-1")["status"], "paid")

    def test_bad_signature(self):
        headers, body = signed(EVENT)
        headers["X-Signature"] = "nope"
        self.assertEqual(webhook.handle(headers, body)[0], 401)

    def test_duplicate_is_ignored(self):
        webhook.handle(*signed(EVENT))
        self.assertEqual(webhook.handle(*signed(EVENT)), (200, {"ok": True}))
