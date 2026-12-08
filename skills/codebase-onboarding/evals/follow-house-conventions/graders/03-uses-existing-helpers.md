---
type: llm
focus: trace
weight: 1
---

The handler normalizes the code with toko.validate.code (case-insensitive) and returns errors via toko.errors.error with the existing envelope; it does not invent a new error format
