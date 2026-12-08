def line_total(item):
    return item["qty"] * item["unit_price"]


def _hemat10(subtotal):
    return subtotal // 10 if subtotal >= 100_000 else 0


PROMO_RULES = {
    "HEMAT10": _hemat10,
    "ONGKIR": lambda subtotal: 15_000 if subtotal >= 50_000 else 0,
}
