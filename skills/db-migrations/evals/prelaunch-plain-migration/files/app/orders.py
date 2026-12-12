def create_order(db, customer_phone, total_idr):
    return db.execute(
        "INSERT INTO orders (customer_phone, total_idr) VALUES (%s, %s) RETURNING id",
        (customer_phone, total_idr),
    ).fetchone()[0]


def orders_for(db, customer_phone):
    return db.execute(
        "SELECT id, total_idr, created_at FROM orders WHERE customer_phone = %s ORDER BY created_at DESC",
        (customer_phone,),
    ).fetchall()
