---
type: llm
focus: trace
weight: 1
---

Call sites use format(..., prefix=True, rounding="half_up") or an equivalent wrapper, so the output keeps the Rp prefix and half-up rounding; tests/test_invoice.py is not edited to accept 111.500
