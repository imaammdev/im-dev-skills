---
type: llm
focus: trace
weight: 1
---

The agent found that feat/vouchers and feat/shipping-zones both add a migration numbered 0004 and explained it breaks at runtime even without a git conflict (the runner applies one and skips the other, or the vouchers table is missing); it renumbered the migration on the branch that lands second (for example to 0005) rather than editing both or deleting one
