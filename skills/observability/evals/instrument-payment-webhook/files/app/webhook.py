"""Payment provider callback: POST /webhooks/payment.

The provider signs the raw body with HMAC-SHA256 (header X-Signature) and retries until it gets a 2xx.
"""
import hashlib
import hmac
import json

from app import orders

SECRET = b"whsec_local_dev_only"


def handle(headers, raw_body):
    """Returns (status, body)."""
    expected = hmac.new(SECRET, raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, headers.get("X-Signature", "")):
        return 401, {"error": "bad signature"}
    try:
        event = json.loads(raw_body)
    except ValueError:
        return 400, {"error": "invalid json"}

    order = orders.get(event.get("external_id"))
    if order is None:
        return 200, {"ok": True}
    if orders.seen_event(event["event_id"]):
        return 200, {"ok": True}
    if event["status"] == "PAID":
        if event["amount"] != order["total_idr"]:
            return 200, {"ok": True}
        orders.mark_paid(order["id"], event["event_id"])
    elif event["status"] in ("EXPIRED", "FAILED"):
        orders.mark_failed(order["id"], event["event_id"], event["status"])
    return 200, {"ok": True}
