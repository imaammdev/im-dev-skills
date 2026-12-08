"""Render a plain-text invoice line per order."""
import sys

from importer import load_orders


def rupiah(n):
    return "Rp" + f"{n:,}".replace(",", ".")


def render(orders):
    return "\n".join(f"{o['id']:<10} {o['customer']:<16} {rupiah(o['total']):>14}" for o in orders)


if __name__ == "__main__":
    print(render(load_orders(sys.argv[1] if len(sys.argv) > 1 else "data")))
