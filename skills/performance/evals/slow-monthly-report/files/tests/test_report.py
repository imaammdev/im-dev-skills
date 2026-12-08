import sqlite3
import unittest

from report import monthly_report


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, created_at TEXT);
        CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER, sku TEXT, qty INTEGER, price_idr INTEGER);
        INSERT INTO customers VALUES (1, 'Ani', 'Bandung'), (2, 'Budi', 'Jakarta');
        INSERT INTO orders VALUES (1, 1, '2026-11-02T10:00:00'), (2, 1, '2026-11-03T10:00:00'),
                                  (3, 2, '2026-10-30T10:00:00');
        INSERT INTO order_items VALUES (1, 1, 'A', 2, 10000), (2, 2, 'B', 1, 5000), (3, 3, 'A', 1, 10000);
        """)

    def test_november(self):
        r = monthly_report(self.db, "2026-11")
        self.assertEqual(r["orders"], 2)
        self.assertEqual(r["customers"], 1)
        self.assertEqual(r["revenue"], 25000)
        self.assertEqual(r["by_city"], [("Bandung", 25000)])
