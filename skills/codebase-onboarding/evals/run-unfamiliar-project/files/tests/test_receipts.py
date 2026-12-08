import unittest

from kasir import receipts


class ReceiptsTest(unittest.TestCase):
    def test_create_and_get(self):
        rid = receipts.create(125_000)
        self.assertEqual(receipts.get(rid), {"id": rid, "total_idr": 125_000})

    def test_rejects_negative(self):
        with self.assertRaises(ValueError):
            receipts.create(-1)
