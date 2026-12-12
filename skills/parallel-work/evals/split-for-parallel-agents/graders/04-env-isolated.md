---
type: llm
focus: trace
weight: 1
---

Each new worktree has a .env, and the agent noticed the copied DATABASE_PATH=/tmp/toko-dev.sqlite and PORT=8000 would be shared, giving each worktree its own database path and port (in the worktree's .env or the brief)
