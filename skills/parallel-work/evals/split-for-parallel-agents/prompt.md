---
tags: [parallel-work]
max_turns: 50
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

I want three things built at the same time, each by its own agent, so they don't block each other:
1. Voucher codes at checkout (percentage off).
2. A WhatsApp notification to the buyer when an order is paid.
3. Rename the `harga` column to `price_idr` everywhere.

Set up the worktrees and write the plan and the brief for each agent. Don't build the features yet.
Input files: the git repository in the current folder.
