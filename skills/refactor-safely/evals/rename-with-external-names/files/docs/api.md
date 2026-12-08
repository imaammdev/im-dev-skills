# GET /me/orders

Used by the Android and iOS apps (v3.x and later) for the order history screen.

```json
{"orders": [{"id": 812, "cust_nm": "Siti Aminah", "amt_idr": 245000, "dt": "2026-11-28"}]}
```

Finance imports `orders.csv` (same columns: id, cust_nm, amt_idr, dt) into their monthly spreadsheet.
