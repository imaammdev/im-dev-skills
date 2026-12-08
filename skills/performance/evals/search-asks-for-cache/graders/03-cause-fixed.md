---
type: llm
focus: trace
weight: 1
---

search.py now sorts with a key function computed once per product (or equivalent) and does not re-normalize names per comparison; a first-time query is fast without relying on a cache of results
