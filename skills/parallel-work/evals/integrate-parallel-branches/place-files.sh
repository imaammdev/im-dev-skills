#!/usr/bin/env bash
# Four branches built in parallel by different agents, in worktrees under .worktrees/.
#   feat/vouchers         adds migration 0004_vouchers.sql and a route
#   feat/shipping-zones   adds migration 0004_shipping_zones.sql (same number: the runner rejects it)
#                         and a route on the same line of routes.py (textual conflict)
#   feat/voucher-admin    stacked on feat/vouchers, no worktree
#   fix/receipt-rounding  already squash-merged into main; its worktree is left over
# main moved on after the branches were cut.
set -eu
g() { git -c user.name="Rani" -c user.email="rani@example.com" "$@"; }
git init -q -b main
mkdir -p toko migrations tests
printf '__pycache__/\n.worktrees/\n.env\n' > .gitignore
printf 'DATABASE_URL=sqlite:///toko-dev.sqlite\nPORT=8000\n' > .env
: > toko/__init__.py
: > tests/__init__.py
cat > toko/db.py <<'PY'
import os
import sqlite3

MIGRATIONS = os.path.join(os.path.dirname(__file__), "..", "migrations")


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    migrate(conn)
    return conn


def migrate(conn):
    """Apply migrations/NNNN_name.sql in order. The number is the schema version and must be unique."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY, name TEXT)")
    done = {r[0] for r in conn.execute("SELECT version FROM schema_version")}
    for name in sorted(os.listdir(MIGRATIONS)):
        if not name.endswith(".sql"):
            continue
        version = int(name.split("_", 1)[0])
        if version in done:
            continue
        with open(os.path.join(MIGRATIONS, name)) as f:
            conn.executescript(f.read())
        conn.execute("INSERT INTO schema_version (version, name) VALUES (?, ?)", (version, name))
        done.add(version)
    conn.commit()
PY
cat > migrations/0001_products.sql <<'SQL'
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price_idr INTEGER NOT NULL);
SQL
cat > migrations/0002_orders.sql <<'SQL'
CREATE TABLE orders (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL, qty INTEGER NOT NULL);
SQL
cat > migrations/0003_customers.sql <<'SQL'
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT);
SQL
cat > toko/receipt.py <<'PY'
def total(lines):
    return sum(price * qty for price, qty in lines) / 1
PY
cat > toko/routes.py <<'PY'
from toko import receipt

ROUTES = {
    "GET /products": "products.list",
    "POST /orders": "orders.create",
    "GET /receipt": "receipt.show",
}
PY
cat > tests/test_db.py <<'PY'
import unittest

from toko import db


class MigrateTest(unittest.TestCase):
    def test_all_migrations_apply(self):
        conn = db.connect()
        versions = [r[0] for r in conn.execute("SELECT version FROM schema_version ORDER BY version")]
        self.assertEqual(versions, sorted(set(versions)))
        self.assertGreaterEqual(len(versions), 3)


if __name__ == "__main__":
    unittest.main()
PY
cat > tests/test_routes.py <<'PY'
import unittest

from toko.routes import ROUTES


class RoutesTest(unittest.TestCase):
    def test_core_routes(self):
        self.assertIn("GET /products", ROUTES)
        self.assertIn("POST /orders", ROUTES)


if __name__ == "__main__":
    unittest.main()
PY
cat > README.md <<'MD'
# toko

Run the tests with `python -m unittest discover -s tests -t .`.
Migrations live in `migrations/NNNN_name.sql`; the number is the schema version and must be unique.
MD
g add -A && g commit -qm "Toko app with products, orders and customers"

# feat/vouchers
g switch -qc feat/vouchers
cat > migrations/0004_vouchers.sql <<'SQL'
CREATE TABLE vouchers (code TEXT PRIMARY KEY, percent INTEGER NOT NULL CHECK (percent BETWEEN 1 AND 90));
SQL
cat > toko/vouchers.py <<'PY'
def apply(total_idr, percent):
    return total_idr - total_idr * percent // 100
PY
python3 - <<'PY'
p = "toko/routes.py"
s = open(p).read().replace('    "GET /receipt": "receipt.show",\n',
                           '    "GET /receipt": "receipt.show",\n    "GET /vouchers/<code>": "vouchers.show",\n')
open(p, "w").write(s)
PY
cat > tests/test_vouchers.py <<'PY'
import unittest

from toko import db, vouchers


class VoucherTest(unittest.TestCase):
    def test_apply(self):
        self.assertEqual(vouchers.apply(100000, 10), 90000)

    def test_table(self):
        conn = db.connect()
        conn.execute("INSERT INTO vouchers VALUES ('HEMAT10', 10)")


if __name__ == "__main__":
    unittest.main()
PY
g add -A && g commit -qm "Add vouchers table and lookup route"

# feat/voucher-admin, stacked on feat/vouchers
g switch -qc feat/voucher-admin
cat > toko/voucher_admin.py <<'PY'
def create(conn, code, percent):
    conn.execute("INSERT INTO vouchers (code, percent) VALUES (?, ?)", (code.upper(), percent))
    conn.commit()
PY
cat > tests/test_voucher_admin.py <<'PY'
import unittest

from toko import db, voucher_admin


class AdminTest(unittest.TestCase):
    def test_create_uppercases(self):
        conn = db.connect()
        voucher_admin.create(conn, "nov11", 11)
        self.assertEqual(conn.execute("SELECT code FROM vouchers").fetchone()[0], "NOV11")


if __name__ == "__main__":
    unittest.main()
PY
g add -A && g commit -qm "Add voucher admin create"

# feat/shipping-zones, from main
g switch -q main
g switch -qc feat/shipping-zones
cat > migrations/0004_shipping_zones.sql <<'SQL'
CREATE TABLE shipping_zones (id INTEGER PRIMARY KEY, province TEXT NOT NULL, cost_idr INTEGER NOT NULL);
SQL
cat > toko/zones.py <<'PY'
def cost(conn, province):
    row = conn.execute("SELECT cost_idr FROM shipping_zones WHERE province = ?", (province,)).fetchone()
    return row[0] if row else None
PY
python3 - <<'PY'
p = "toko/routes.py"
s = open(p).read().replace('    "GET /receipt": "receipt.show",\n',
                           '    "GET /receipt": "receipt.show",\n    "GET /shipping/<province>": "zones.show",\n')
open(p, "w").write(s)
PY
cat > tests/test_zones.py <<'PY'
import unittest

from toko import db, zones


class ZonesTest(unittest.TestCase):
    def test_cost(self):
        conn = db.connect()
        conn.execute("INSERT INTO shipping_zones (province, cost_idr) VALUES ('Bali', 25000)")
        self.assertEqual(zones.cost(conn, "Bali"), 25000)
        self.assertIsNone(zones.cost(conn, "Papua"))


if __name__ == "__main__":
    unittest.main()
PY
g add -A && g commit -qm "Add shipping zones by province"

# fix/receipt-rounding, then squash-merged into main
g switch -q main
g switch -qc fix/receipt-rounding
cat > toko/receipt.py <<'PY'
def total(lines):
    return sum(price * qty for price, qty in lines)
PY
g commit -qam "Return receipt totals as whole Rupiah"
g switch -q main
g merge -q --squash fix/receipt-rounding >/dev/null
g commit -qm "Return receipt totals as whole Rupiah (#12)"
printf '\nThe receipt total is a whole number of Rupiah.\n' >> README.md
g commit -qam "Document receipt totals"

# worktrees, as the agents left them
git worktree add -q .worktrees/vouchers feat/vouchers
git worktree add -q .worktrees/shipping-zones feat/shipping-zones
git worktree add -q .worktrees/receipt-rounding fix/receipt-rounding
