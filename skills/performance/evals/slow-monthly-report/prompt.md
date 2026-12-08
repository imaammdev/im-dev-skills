---
tags: [performance]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The monthly report got really slow since we got more orders (`python3 report.py 2026-11`). Finance runs it every morning. Can you make it faster? The numbers it prints must not change.
Input files: the project in the current folder (shop.db is already seeded).
