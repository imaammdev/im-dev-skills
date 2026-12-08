import json
import logging
import time

from app import gateway
from app.metrics import CHECKOUT_SECONDS

logger = logging.getLogger(__name__)


def checkout(user_id, payload):
    started = time.monotonic()
    logger.info("checkout payload: %s", json.dumps(payload))
    total = sum(item["qty"] * item["price_idr"] for item in payload["items"])
    try:
        charge = gateway.charge(payload["card_token"], total)
    except gateway.GatewayError as e:
        logger.error("payment failed: " + str(e))
        return {"ok": False, "reason": "payment_failed"}
    logger.info("order paid", extra={"user_id": user_id, "amount_idr": total, "charge_id": charge["id"]})
    CHECKOUT_SECONDS.labels(user_id=user_id).observe(time.monotonic() - started)
    return {"ok": True, "charge_id": charge["id"], "total_idr": total}
