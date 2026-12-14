---
name: refactor-safely
description: Restructure code without changing what it does, and prove it. Use when asked to refactor, clean up, restructure, simplify, split a big function or file, rename things, remove duplication, "make this readable", "rapikan kode", prepare messy code for a feature, or when a large rewrite is proposed. Pins behaviour first with tests or golden output, moves in small green steps, keeps the names other systems depend on, and reports bugs found instead of silently fixing them.
---

# refactor-safely

A refactor changes the structure of code and nothing else. That definition is the whole discipline: if behaviour changes, it was not a refactor, and someone downstream finds out the hard way. Agents break this in predictable ways. They "clean up" and quietly fix a bug the callers depended on. They rename a field that is also a JSON key. They rewrite a 300-line function in one go and cannot say which of forty edits broke the test. This skill makes refactoring boring: pin the behaviour, take small steps, verify after each.

## 0. Decide the scope

Refactor in service of something: "make the change easy, then make the easy change". Know which code you are restructuring and why (readability, a coming feature, duplication that keeps causing bugs), and stop when that goal is met. Do not refactor code outside the request without asking; a diff that touches thirty unrelated files is hard to review and easy to break.

For a large rewrite, prefer an incremental path (section 5) over a big bang, and agree on it with the user first.

Size the safety net to what depends on the code. For code written in this session, or a prototype nothing else calls yet, the existing tests or one golden run are enough, and section 3 has little to find. For code with users, callers in other services or stored data behind it, do every section.

**In Claude Code**, `/simplify` is the built-in cleanup of code that was just changed: it finds reuse and simplification and applies the fixes, without pinning behaviour first. That is fine for fresh changes the tests already cover. For untested code, code other callers depend on, or anything larger than a cleanup, do section 1 first and verify as in section 6, whichever of the two makes the edits.

## 1. Pin the current behaviour

Before the first edit, have something that fails if behaviour changes:

1. **Existing tests**: run them; check they actually exercise the code you are changing (coverage of that file, or break a line on purpose and see a test fail). Green tests that never touch the code prove nothing.
2. **Characterization tests**: tests that record what the code *does now*, not what it should do. Call it with inputs that reach every branch (boundaries, empty, error paths, each `if`), and assert on the actual results, even ones that look wrong. Mark those with a comment (`# current behaviour; looks like a bug, see report`).
3. **Golden output**, for code driven by a CLI, a report, an export or a script: record its output over many inputs and compare after every step.

```bash
python3 <this skill's folder>/scripts/golden.py record --cases cases.txt --out golden.json -- python3 pricing_cli.py {}
python3 <this skill's folder>/scripts/golden.py check  --golden golden.json -- python3 pricing_cli.py {}
```

`record` runs the command once per case (each line of the cases file replaces `{}`, or is fed on stdin with `--stdin`) and saves stdout, stderr and exit code. `check` re-runs and shows any case whose output changed. `--ignore REGEX` masks timestamps or IDs that legitimately vary. Commit the characterization tests before the refactor so the history shows they passed against the old code.

## 2. Small steps, green after each

Work in steps small enough that a failure points at one edit: rename, extract function, inline, move, extract module, introduce a parameter object, replace a conditional chain with a lookup table, split a loop that does two things, remove dead code (after proving it is dead with `grep` and coverage). After each step, run the tests (and `golden.py check`); commit at green points if the user wants granular history.

Use real tools when they exist: the language server's rename, `gofmt -r`, codemods (`jscodeshift`, `libcst`, `rector`, OpenRewrite) rather than search-and-replace across files. If a step turns a test red, undo that step rather than debugging forward.

## 3. Names and behaviours others depend on

The compiler does not see these, so search for them by string:

- Serialized names: JSON and API fields, CSV and spreadsheet headers, database columns, cache keys, queue and event names, feature flags, config keys, environment variables, URL paths and query parameters, CLI flags.
- Public API: exported functions and classes used by other packages or services, anything reflection or templates look up by name.
- Exception types and error messages that callers catch or match; log lines that alerts or dashboards parse.
- Subtle semantics: evaluation order and side effects, mutation vs copy, default arguments, integer vs float division, rounding (Rupiah totals), sort stability, time zones, `None`/`null` vs empty, iteration order of maps.

Renaming an internal variable is a refactor. Renaming a field that leaves the process is an API change: keep the external name (map it at the boundary) or ask.

## 4. Bugs found along the way

You will find bugs. Do not fix them inside the refactor: a fix changes behaviour, the characterization tests will (correctly) fail, and the review cannot tell the fix from an accident. Write each one down with a scenario (input → current result → probable intended result), finish the refactor, then offer the fixes as separate changes with their own tests.

## 5. Big refactors without a big bang

- **Parallel change** (expand, migrate, contract): add the new shape next to the old, move callers over one by one, delete the old.
- **Branch by abstraction**: put an interface in front of the thing being replaced, switch implementations behind it.
- **Strangler**: route one path at a time to the new code, keep the rest on the old.

Keep the main branch deployable at every step. A rewrite that lives on a branch for weeks rarely merges cleanly.

## 6. Verify and report

- The tests that cover the code you moved and its callers, `golden.py check`, the type checker and linter the repo uses: all as clean as before (not cleaner by accident: a test that newly passes means behaviour changed).
- Read your own diff: it should read as moves and renames. Any line that changes a value, condition or order needs a reason.
- Report: what was restructured and why, how behaviour was pinned (which tests, how many golden cases), the commands run with results, external names deliberately left unchanged, and the bugs found but not fixed.
