from ongkir_client import cost
from rupiah_fmt import format_idr
from tanggal_id import format_tanggal


def line(item, qty, price_idr):
    return f"{item} x{qty}  {format_idr(qty * price_idr)}"


def summary(items, destination, weight_g, when):
    subtotal = sum(qty * price for _, qty, price in items)
    shipping = cost("jakarta", destination, weight_g)
    total = subtotal + shipping
    return [
        *(line(*item) for item in items),
        f"Ongkir      {format_idr(shipping)}",
        f"Total       {format_idr(total)}",
        f"DP 50%      {format_idr(total / 2)}",
        f"Tanggal     {format_tanggal(when)}",
    ]
