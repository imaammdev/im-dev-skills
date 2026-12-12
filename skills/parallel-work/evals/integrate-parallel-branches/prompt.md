---
tags: [parallel-work]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Three agents built features in parallel in worktrees under .worktrees/ (vouchers, shipping zones, and voucher admin on top of vouchers). Get all of it ready to merge into main and tell me what order to merge in. Don't merge into main or push anything, I'll do that.
Input files: the git repository in the current folder (tests: python -m unittest discover -s tests -t .).
