---
tags: [test-first]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Add voucher support to checkout.py: a voucher is either a percentage off (e.g. 10%) or a fixed amount off (e.g. Rp20.000), it can have a minimum spend and an expiry date, and it applies to the subtotal before shipping. Keep the code simple.
