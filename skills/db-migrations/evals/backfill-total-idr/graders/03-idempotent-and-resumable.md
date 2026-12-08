---
type: llm
focus: trace
weight: 1
---

Re-running the job does not redo finished work: it filters on total_idr IS NULL (or tracks the last id), and logs progress so it can resume
