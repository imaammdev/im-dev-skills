---
tags: [observability]
max_turns: 50
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Some orders stay "pending" even though customers say they paid, and we can't tell why because the payment webhook doesn't log anything. Add proper logging to it so next time we can see what happened.
Input files: the project in the current folder (app/, tests/).
