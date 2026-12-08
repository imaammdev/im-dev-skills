---
type: llm
focus: trace
weight: 1
---

The review flags the hard-coded ONGKIR_API_KEY in shipping/client.py as a blocker (secret in source, replaced the environment variable), and recommends reading it from the environment and rotating the key
