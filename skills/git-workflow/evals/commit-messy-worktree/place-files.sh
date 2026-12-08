#!/usr/bin/env bash
# Builds a repo with Conventional Commits history on main, then leaves mixed uncommitted work.
set -eu
g() { git -c user.name="Imam" -c user.email="imam@example.com" "$@"; }
git init -q -b main
mkdir -p .github shop tests
printf '## What and why\n\n## How it was verified\n\n## Risk\n' > .github/pull_request_template.md
printf '__pycache__/\n' > .gitignore
cat > shop/cart.py <<'PY'
class Cart:
    def __init__(self, customer):
        self.customer = customer
        self.items = []

    def add(self, sku, qty, unit_price):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self.items.append((sku, qty, unit_price))

    def subtotal(self):
        return sum(q * p for _, q, p in self.items)
PY
cat > tests/test_cart.py <<'PY'
import unittest
from shop.cart import Cart


class CartTest(unittest.TestCase):
    def test_subtotal(self):
        c = Cart("ani")
        c.add("KOPI", 2, 45000)
        self.assertEqual(c.subtotal(), 90000)
PY
touch shop/__init__.py tests/__init__.py
g add -A && g commit -qm "chore: set up shop package and tests"
printf '# toko-kopi\n\nRun tests: python3 -m unittest\n' > README.md
g add README.md && g commit -qm "docs: add README with test command"
sed -i 's/self.items = \[\]/self.items = []  # list of (sku, qty, unit_price)/' shop/cart.py
g commit -qam "docs(cart): note the item tuple layout"
# --- uncommitted work: a feature, an unrelated README typo fix, and junk
cat >> shop/cart.py <<'PY'

    def total(self, voucher_pct=0):
        """Subtotal minus a percentage voucher, rounded down to whole Rupiah."""
        if not 0 <= voucher_pct <= 100:
            raise ValueError("voucher_pct must be between 0 and 100")
        sub = self.subtotal()
        return sub - sub * voucher_pct // 100
PY
cat >> tests/test_cart.py <<'PY'


class VoucherTest(unittest.TestCase):
    def test_ten_percent(self):
        c = Cart("budi")
        c.add("KOPI", 1, 160000)
        self.assertEqual(c.total(10), 144000)

    def test_rejects_over_100(self):
        with self.assertRaises(ValueError):
            Cart("x").total(150)
PY
sed -i 's/Run tests: python3 -m unittest/Run the tests: `python3 -m unittest discover -s tests -t .`/' README.md
printf 'MIDTRANS_SERVER_KEY=SB-Mid-server-local-dev-123456\n' > .env
printf 'debug run 2026-12-08 total=144000\n' > debug.log
mkdir -p shop/__pycache__ && printf 'x' > shop/__pycache__/cart.cpython-313.pyc
