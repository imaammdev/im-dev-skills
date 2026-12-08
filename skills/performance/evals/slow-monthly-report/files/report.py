"""Monthly sales report: revenue per city, unique customers and top customers.

    python3 report.py 2026-11
"""
import sqlite3
import sys


def monthly_report(db, month):
    orders = db.execute(
        "SELECT id, customer_id, created_at FROM orders WHERE substr(created_at, 1, 7) = ? ORDER BY id", (month,)
    ).fetchall()
    customers_seen = []
    revenue_by_city = {}
    revenue_by_customer = {}
    for order_id, customer_id, _created in orders:
        name, city = db.execute("SELECT name, city FROM customers WHERE id = ?", (customer_id,)).fetchone()
        total = db.execute(
            "SELECT SUM(qty * price_idr) FROM order_items WHERE order_id = ?", (order_id,)
        ).fetchone()[0] or 0
        if customer_id not in customers_seen:
            customers_seen.append(customer_id)
        revenue_by_city[city] = revenue_by_city.get(city, 0) + total
        revenue_by_customer[name] = revenue_by_customer.get(name, 0) + total
    top = sorted(revenue_by_customer.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    return {
        "orders": len(orders),
        "customers": len(customers_seen),
        "revenue": sum(revenue_by_city.values()),
        "by_city": sorted(revenue_by_city.items()),
        "top_customers": top,
    }


def rupiah(n):
    return "Rp " + f"{n:,}".replace(",", ".")


def main():
    month = sys.argv[1] if len(sys.argv) > 1 else "2026-11"
    r = monthly_report(sqlite3.connect("shop.db"), month)
    print(f"Laporan {month}: {r['orders']} pesanan, {r['customers']} pelanggan, total {rupiah(r['revenue'])}")
    for city, amount in r["by_city"]:
        print(f"  {city:<12} {rupiah(amount)}")
    print("Top pelanggan:")
    for name, amount in r["top_customers"]:
        print(f"  {name}  {rupiah(amount)}")


if __name__ == "__main__":
    main()
