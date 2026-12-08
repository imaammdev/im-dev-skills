from datetime import datetime, timezone

from toko.context import Context
from toko.store import Product, Store, Voucher

FIXED_NOW = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


def make_ctx(now=FIXED_NOW):
    store = Store(
        products=[Product("TAS-01", "Tas Batik", 150_000), Product("KAOS-02", "Kaos Polos", 60_000)],
        vouchers=[
            Voucher("HEMAT10", 10, datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)),
            Voucher("NOV11", 11, datetime(2026, 11, 11, 23, 59, tzinfo=timezone.utc)),
        ],
    )
    return Context(store=store, clock=lambda: now)
