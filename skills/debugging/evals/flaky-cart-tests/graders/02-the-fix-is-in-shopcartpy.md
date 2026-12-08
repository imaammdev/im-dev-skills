---
type: llm
focus: trace
weight: 1
---

The fix is in shop/cart.py (e.g. items=None and a new list per cart); the existing tests are not weakened, deleted or reordered to hide the failure
