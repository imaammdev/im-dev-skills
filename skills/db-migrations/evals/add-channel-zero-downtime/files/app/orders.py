"""Order queries. `db` is any DB-API connection (psycopg in production)."""


def create_order(db, customer_name, customer_phone, total_idr):
    cur = db.cursor()
    cur.execute(
        "INSERT INTO orders (customer_name, customer_phone, total_idr) VALUES (%s, %s, %s) RETURNING id",
        (customer_name, customer_phone, total_idr),
    )
    return cur.fetchone()[0]


def find_by_phone(db, customer_phone):
    cur = db.cursor()
    cur.execute("SELECT id, customer_name, total_idr FROM orders WHERE customer_phone = %s", (customer_phone,))
    return cur.fetchall()
