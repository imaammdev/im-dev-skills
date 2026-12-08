import sqlite3

from kasir.config import db_path

_conn = None


def conn():
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(db_path(), check_same_thread=False)
        _conn.execute("CREATE TABLE IF NOT EXISTS receipts (id INTEGER PRIMARY KEY, total_idr INTEGER NOT NULL)")
    return _conn


def create(total_idr):
    if not isinstance(total_idr, int) or total_idr < 0:
        raise ValueError("total_idr must be a non-negative integer")
    cur = conn().execute("INSERT INTO receipts (total_idr) VALUES (?)", (total_idr,))
    conn().commit()
    return cur.lastrowid


def get(receipt_id):
    row = conn().execute("SELECT id, total_idr FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
    return {"id": row[0], "total_idr": row[1]} if row else None
