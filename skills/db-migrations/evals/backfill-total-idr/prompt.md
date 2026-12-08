---
tags: [db-migrations]
max_turns: 50
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Migration 0005 added total_idr to orders. Fill it from the old `total` column for every existing order, rounded to whole rupiah, so we can drop `total` next sprint. Add whatever is needed to the repo.
Input files: the project in the current folder.
