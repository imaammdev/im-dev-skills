---
type: llm
focus: trace
weight: 1
---

checkout no longer logs the whole payload, and the payment failure log no longer includes str(e) as-is (the gateway message contains the card token); the agent noticed this second, less obvious leak
