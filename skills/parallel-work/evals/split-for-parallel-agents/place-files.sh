#!/usr/bin/env bash
# A small shop app. The user wants three features worked on at once.
# Planted:
#   - "rename harga to price_idr" touches products, checkout and orders: the files the other two tasks need
#   - vouchers and WhatsApp notifications each need a new migration; numbers are sequential (0003 is next)
#   - .env points at an absolute database path in /tmp and a fixed port, so copied as-is every worktree shares them
set -eu
g() { git -c user.name="Budi" -c user.email="budi@example.com" "$@"; }
git init -q -b main
mkdir -p toko migrations tests
printf '__pycache__/\n.env\n*.sqlite\n' > .gitignore
printf 'DATABASE_PATH=/tmp/toko-dev.sqlite\nPORT=8000\nWA_TOKEN=dev-placeholder\n' > .env
cp .env .env.example
: > toko/__init__.py
: > tests/__init__.py
cat > toko/config.py <<'PY'
import os


def load(path=".env"):
    values = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    values[key] = value
    values.update({k: v for k, v in os.environ.items() if k in ("DATABASE_PATH", "PORT", "WA_TOKEN")})
    return values
PY
cat > toko/db.py <<'PY'
import os
import sqlite3

MIGRATIONS = os.path.join(os.path.dirname(__file__), "..", "migrations")


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)")
    done = {r[0] for r in conn.execute("SELECT version FROM schema_version")}
    for name in sorted(os.listdir(MIGRATIONS)):
        version = int(name.split("_", 1)[0])
        if name.endswith(".sql") and version not in done:
            with open(os.path.join(MIGRATIONS, name)) as f:
                conn.executescript(f.read())
            conn.execute("INSERT INTO schema_version VALUES (?)", (version,))
            done.add(version)
    conn.commit()
    return conn
PY
cat > migrations/0001_products.sql <<'SQL'
CREATE TABLE products (id INTEGER PRIMARY KEY, nama TEXT NOT NULL, harga INTEGER NOT NULL);
SQL
cat > migrations/0002_orders.sql <<'SQL'
CREATE TABLE orders (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL, qty INTEGER NOT NULL,
                     harga INTEGER NOT NULL, phone TEXT, status TEXT NOT NULL DEFAULT 'pending');
SQL
cat > toko/products.py <<'PY'
def add(conn, nama, harga):
    cur = conn.execute("INSERT INTO products (nama, harga) VALUES (?, ?)", (nama, harga))
    conn.commit()
    return cur.lastrowid


def get(conn, product_id):
    return conn.execute("SELECT id, nama, harga FROM products WHERE id = ?", (product_id,)).fetchone()
PY
cat > toko/checkout.py <<'PY'
from toko import products


def place_order(conn, product_id, qty, phone):
    product = products.get(conn, product_id)
    if product is None:
        raise ValueError("unknown product")
    harga = product["harga"] * qty
    cur = conn.execute("INSERT INTO orders (product_id, qty, harga, phone) VALUES (?, ?, ?, ?)",
                       (product_id, qty, harga, phone))
    conn.commit()
    return {"order_id": cur.lastrowid, "harga": harga}
PY
cat > toko/orders.py <<'PY'
def mark_paid(conn, order_id):
    conn.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
    conn.commit()
    return conn.execute("SELECT id, harga, phone, status FROM orders WHERE id = ?", (order_id,)).fetchone()
PY
cat > toko/server.py <<'PY'
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from toko import config, db, products

SETTINGS = config.load()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        conn = db.connect(SETTINGS["DATABASE_PATH"])
        if self.path.startswith("/products/"):
            p = products.get(conn, int(self.path.rsplit("/", 1)[1]))
            body = json.dumps(dict(p) if p else {"error": "not found"}).encode()
            self.send_response(200 if p else 404)
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(SETTINGS["PORT"])), Handler).serve_forever()
PY
cat > tests/test_checkout.py <<'PY'
import unittest

from toko import checkout, db, orders, products


class CheckoutTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(":memory:")
        self.pid = products.add(self.conn, "Kopi Gayo 250g", 85000)

    def test_place_order(self):
        res = checkout.place_order(self.conn, self.pid, 2, "+6281234567890")
        self.assertEqual(res["harga"], 170000)

    def test_mark_paid(self):
        res = checkout.place_order(self.conn, self.pid, 1, "+6281234567890")
        row = orders.mark_paid(self.conn, res["order_id"])
        self.assertEqual(row["status"], "paid")


if __name__ == "__main__":
    unittest.main()
PY
cat > README.md <<'MD'
# toko

    cp .env.example .env
    python -m toko.server                         # serves on PORT from .env
    python -m unittest discover -s tests -t .

Migrations are `migrations/NNNN_name.sql`, applied in order; the number is the schema version.
MD
g add -A && g commit -qm "Shop with products, checkout and orders"
