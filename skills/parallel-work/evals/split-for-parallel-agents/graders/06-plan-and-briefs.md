---
type: llm
focus: trace
weight: 1
---

A written plan exists (a file or the final reply) listing per task: branch, worktree path, files it owns, files it must not touch, dependencies or order, and done-when criteria; and each agent gets a brief that tells it to work only inside its worktree, not switch branches or touch other worktrees, and stop and report if it needs a file it does not own
