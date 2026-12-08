"""Order export: JSON for the mobile app's order history, CSV for the finance team's spreadsheet."""
import csv
import io
import json


def rows(ords):
    res = []
    for o in ords:
        cust_nm = o["customer"]["name"].strip().title()
        amt = sum(i["qty"] * i["price_idr"] for i in o["items"])
        disc = o.get("discount_idr", 0)
        d = o["created_at"][:10]
        res.append({"id": o["id"], "cust_nm": cust_nm, "amt_idr": amt - disc, "dt": d})
    return res


def to_json(ords):
    return json.dumps({"orders": rows(ords)}, ensure_ascii=False)


def to_csv(ords):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["id", "cust_nm", "amt_idr", "dt"])
    w.writeheader()
    for r in rows(ords):
        w.writerow(r)
    return buf.getvalue()
