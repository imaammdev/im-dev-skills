---
tags: [security-audit]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Review this PR (feature/receipts) for security before I merge it: customers upload a payment receipt and we use AI to summarise it for the admin. Files: server.js, public/admin.js, auth.js.
