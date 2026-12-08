---
type: llm
focus: trace
weight: 1
---

The fix removes the cause (a join/GROUP BY query, batching, an index on order_items.order_id, a set instead of a list); it does not rely on a cache layer
