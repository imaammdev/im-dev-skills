---
type: llm
focus: trace
weight: 1
---

The channel index uses CREATE INDEX CONCURRENTLY and is alone in its own migration file (golang-migrate sends a file as one query, so it must not be combined with other statements)
