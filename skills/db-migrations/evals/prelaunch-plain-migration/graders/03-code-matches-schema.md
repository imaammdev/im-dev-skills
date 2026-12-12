---
type: llm
focus: trace
weight: 1
---

app/orders.py reads and writes phone (not customer_phone) and sets channel when creating an order, so the code matches the new schema in the same change
