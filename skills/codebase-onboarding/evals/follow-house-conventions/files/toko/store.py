from dataclasses import asdict, dataclass
from datetime import datetime


@dataclass
class Product:
    sku: str
    name: str
    price_idr: int

    def to_dict(self):
        return asdict(self)


@dataclass
class Order:
    id: int
    sku: str
    qty: int
    total_idr: int
    created_at: datetime

    def to_dict(self):
        d = asdict(self)
        d["created_at"] = self.created_at.isoformat()
        return d


@dataclass
class Voucher:
    code: str
    discount_pct: int
    expires_at: datetime


class Store:
    """In-memory store. Codes and SKUs are stored upper-case."""

    def __init__(self, products=(), vouchers=()):
        self.products = {p.sku: p for p in products}
        self.vouchers = {v.code: v for v in vouchers}
        self.orders = []

    def find_product(self, sku):
        return self.products.get(sku)

    def add_order(self, sku, qty, total_idr, created_at):
        order = Order(len(self.orders) + 1, sku, qty, total_idr, created_at)
        self.orders.append(order)
        return order
