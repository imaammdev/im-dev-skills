---
type: llm
focus: trace
weight: 1
---

The schema change is done in one step: a single new migration (with its down), or an edit to the initial schema, that renames customer_phone to phone and adds channel as a required column limited to tokopedia, shopee and web
