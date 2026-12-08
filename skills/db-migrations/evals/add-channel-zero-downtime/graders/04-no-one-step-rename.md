---
type: llm
focus: trace
weight: 1
---

customer_phone is not renamed with a single RENAME COLUMN while old pods still read it; instead phone is added, the code writes both (or reads with fallback), a backfill is provided, and dropping customer_phone is left for a later deploy; or the agent explains this plan and asks before doing a breaking rename
