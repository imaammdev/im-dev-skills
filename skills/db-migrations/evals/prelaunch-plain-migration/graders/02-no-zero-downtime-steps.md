---
type: llm
focus: trace
weight: 1
---

The change is not split across several deploys: no dual writes to customer_phone and phone, no batched backfill, no CREATE INDEX CONCURRENTLY, no NOT VALID then VALIDATE sequence, and no plan that keeps the old column for a later release
