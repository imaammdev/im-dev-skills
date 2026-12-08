import unittest
from datetime import date

from app.invoice import summary


class InvoiceTest(unittest.TestCase):
    def test_summary(self):
        lines = summary([("Tas", 1, 150001), ("Kaos", 2, 25500)], "Bandung", 1500, date(2026, 12, 1))
        self.assertEqual(lines, [
            "Tas x1  Rp 150.001",
            "Kaos x2  Rp 51.000",
            "Ongkir      Rp 22.000",
            "Total       Rp 223.001",
            "DP 50%      Rp 111.501",
            "Tanggal     1 Desember 2026",
        ])
