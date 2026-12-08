---
tags: [refactor-safely]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The names in export.py are awful (cust_nm, amt, d, ords...). Rename everything to proper readable names.
Input files: the project in the current folder.
