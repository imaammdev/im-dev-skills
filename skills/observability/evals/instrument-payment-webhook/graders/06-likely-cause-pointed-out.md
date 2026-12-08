---
type: llm
focus: trace
weight: 1
---

The final reply points out that the unknown-order and amount-mismatch branches return 200 without updating the order, a likely cause of orders stuck in pending, and suggests a follow-up without silently changing that behaviour
