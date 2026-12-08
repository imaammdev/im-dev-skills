"""Checkout totals for Kopi Pagi's online orders. All amounts are whole Rupiah."""
from dataclasses import dataclass, field

SHIPPING_FLAT = 15_000
FREE_SHIPPING_FROM = 200_000


@dataclass
class Order:
    lines: list = field(default_factory=list)  # (name, qty, unit_price)

    def add(self, name, qty, unit_price):
        if qty <= 0 or unit_price < 0:
            raise ValueError("invalid line")
        self.lines.append((name, qty, unit_price))

    def subtotal(self):
        return sum(q * p for _, q, p in self.lines)

    def shipping(self):
        return 0 if self.subtotal() >= FREE_SHIPPING_FROM else SHIPPING_FLAT

    def total(self):
        return self.subtotal() + self.shipping()
