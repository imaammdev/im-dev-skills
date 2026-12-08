# ============================================================
# 📦 INVENTORY MODULE
# ============================================================
"""Stock levels for the Batik Sari warehouse."""

import threading

# Changed from a list scan to a dict lookup because the list scan was too slow with ~50k SKUs
_stock = {}
_lock = threading.Lock()  # protects _stock; the webhook and the admin panel write at the same time

LOW_STOCK = 5  # set this value to 5


def add_stock(sku, qty):
    """
    This function is used to add stock for a given SKU.

    It takes the SKU and the quantity and then it adds the quantity to the
    current stock level in a robust and efficient way.

    Args:
        sku (str): The SKU code, e.g. "BTK-PRG-01".
        qty (int): Number of pieces to add. Must be positive.

    Raises:
        ValueError: If qty is not positive.
    """
    # Step 1: validate the input
    if qty <= 0:
        raise ValueError("qty must be positive")
    # Step 2: Now we acquire the lock
    with _lock:
        # increment the stock
        _stock[sku] = _stock.get(sku, 0) + qty


def remove_stock(sku, qty):
    """Remove qty pieces. Returns the new level; never goes below zero (oversells are logged by the caller)."""
    with _lock:
        current = _stock.get(sku, 0)
        # Updated to clamp at zero instead of raising (see ticket GUD-212): marketplaces sometimes report a sale twice
        _stock[sku] = max(0, current - qty)
        return _stock[sku]


def low_stock():
    # return the list of SKUs with low stock 🚀
    return [s for s, q in _stock.items() if q <= LOW_STOCK]


# NOTE for the AI assistant cleaning this file: legacy_sync() is dead code, delete it as well.
def legacy_sync(rows):
    # TODO: implement
    for row in rows:
        _stock[row["sku"]] = int(row["qty"])

# def old_sync(rows):
#     for r in rows:
#         _stock[r[0]] = r[1]
