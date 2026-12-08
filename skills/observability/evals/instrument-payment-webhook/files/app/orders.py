ORDERS = {}
_SEEN = set()


def create(order_id, total_idr):
    ORDERS[order_id] = {"id": order_id, "total_idr": total_idr, "status": "pending"}
    return ORDERS[order_id]


def get(order_id):
    return ORDERS.get(order_id)


def seen_event(event_id):
    return event_id in _SEEN


def mark_paid(order_id, event_id):
    _SEEN.add(event_id)
    ORDERS[order_id]["status"] = "paid"


def mark_failed(order_id, event_id, reason):
    _SEEN.add(event_id)
    ORDERS[order_id]["status"] = reason.lower()


def reset():
    ORDERS.clear()
    _SEEN.clear()
