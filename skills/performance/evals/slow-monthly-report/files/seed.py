"""Creates shop.db with deterministic sample data (about the size of one busy month)."""
import random
import sqlite3

rng = random.Random(42)
db = sqlite3.connect("shop.db")
db.executescript("""
DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS order_items;
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, sku TEXT NOT NULL,
                          qty INTEGER NOT NULL, price_idr INTEGER NOT NULL);
""")
cities = ["Jakarta", "Bandung", "Surabaya", "Medan", "Makassar", "Yogyakarta", "Denpasar", "Semarang"]
db.executemany("INSERT INTO customers VALUES (?, ?, ?)",
               [(i, f"Pelanggan {i:05d}", rng.choice(cities)) for i in range(1, 8001)])
orders, items, item_id = [], [], 1
for oid in range(1, 16001):
    month = "2026-11" if oid % 2 else "2026-10"
    orders.append((oid, rng.randint(1, 8000), f"{month}-{rng.randint(1, 30):02d}T{rng.randint(0, 23):02d}:00:00"))
    for _ in range(rng.randint(1, 4)):
        items.append((item_id, oid, f"SKU{rng.randint(1, 500):04d}", rng.randint(1, 3), rng.randint(5, 500) * 1000))
        item_id += 1
db.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
db.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?, ?)", items)
db.commit()
print(f"{len(orders)} orders, {len(items)} items")
