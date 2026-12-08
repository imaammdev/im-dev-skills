---
tags: [refactor-safely]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

ongkir.py is a mess and next sprint we have to add Bali-Nusa Tenggara as a new region. Clean it up first so adding regions is easy, but don't change what it calculates: checkout depends on it.
Input files: the project in the current folder (ongkir.py, ongkir_cli.py, tests/).
