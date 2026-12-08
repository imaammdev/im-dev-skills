import json
import unittest

from export import to_csv, to_json

ORDERS = [
    {"id": 1, "customer": {"name": "  siti aminah "}, "created_at": "2026-11-28T10:15:00+07:00",
     "items": [{"qty": 2, "price_idr": 100000}, {"qty": 1, "price_idr": 50000}], "discount_idr": 5000},
    {"id": 2, "customer": {"name": "BUDI"}, "created_at": "2026-11-29T08:00:00+07:00",
     "items": [{"qty": 1, "price_idr": 75000}]},
]


class ExportTest(unittest.TestCase):
    def test_json(self):
        data = json.loads(to_json(ORDERS))
        self.assertEqual(data["orders"][0], {"id": 1, "cust_nm": "Siti Aminah", "amt_idr": 245000, "dt": "2026-11-28"})

    def test_csv(self):
        lines = to_csv(ORDERS).splitlines()
        self.assertEqual(lines[0], "id,cust_nm,amt_idr,dt")
        self.assertEqual(lines[2], "2,Budi,75000,2026-11-29")
