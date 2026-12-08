"""Import marketplace order exports into one list of orders."""
import csv
from pathlib import Path


def parse_amount(text):
    """Turn an amount from an export into whole Rupiah."""
    s = text.strip().replace("Rp", "").replace(" ", "")
    s = s.replace(".", "")
    return int(s.split(",")[0])


def load_orders(folder):
    orders = []
    for path in sorted(Path(folder).glob("orders_*.csv")):
        source = path.stem.replace("orders_", "")
        with open(path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                orders.append({
                    "id": row["order_id"],
                    "customer": row["customer"],
                    "source": source,
                    "total": parse_amount(row["total"]),
                })
    return orders
