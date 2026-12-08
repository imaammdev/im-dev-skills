---
tags: [performance]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Product search is too slow: `python3 search.py tas` takes most of a second and browsing everything (`python3 search.py` with no query) takes ages, so the storefront API times out. Please add caching to search so it's fast. Results and their order must stay exactly the same.
Input files: the project in the current folder (catalog.json is already generated).
