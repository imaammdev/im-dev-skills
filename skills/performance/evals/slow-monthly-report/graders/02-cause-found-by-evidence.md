---
type: llm
focus: trace
weight: 1
---

The agent identified the cause with evidence (a profile, query counts, or EXPLAIN QUERY PLAN) as per-order queries scanning order_items without an index on order_id (N+1), and/or the quadratic customers_seen list
