from shop.pricing import line_total, PROMO_RULES


class Cart:
    def __init__(self, customer, items=[]):
        self.customer = customer
        self.items = items

    def add(self, sku, qty, unit_price):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self.items.append({"sku": sku, "qty": qty, "unit_price": unit_price})

    def subtotal(self):
        return sum(line_total(i) for i in self.items)

    def total(self, promo=None):
        sub = self.subtotal()
        if promo and promo in PROMO_RULES:
            sub -= PROMO_RULES[promo](sub)
        return max(sub, 0)
