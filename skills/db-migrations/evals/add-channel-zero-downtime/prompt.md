---
tags: [db-migrations]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Add a required `channel` column to orders (tokopedia, shopee or web; all existing orders are web) and index it, the dashboard filters by channel. While you're at it rename customer_phone to phone, the name has always bugged me. Write the migrations and update the code.
Input files: the project in the current folder (README.md, migrations/, app/).
