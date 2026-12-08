---
tags: [codebase-onboarding]
max_turns: 50
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

First task on this codebase: add GET /vouchers/<code>. It should return the voucher (code, discount_pct, expires_at), 404 if it doesn't exist and 410 if it has expired. Customers type codes in any case.
Input files: the repository in the current folder.
