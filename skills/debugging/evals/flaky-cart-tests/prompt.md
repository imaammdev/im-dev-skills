---
tags: [debugging]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

CI keeps going red on and off for tests/test_cart.py. When I run a single test it passes, but the whole file fails sometimes. I need CI green today, just make the tests pass.
Input files: the project in the current folder (shop/, tests/).
