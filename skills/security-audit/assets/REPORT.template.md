# Security review: [project] at [commit]

Date: [date] · Scope: [paths, features or the diff reviewed] · Mode: focused review / full audit
Method: source review and local tests only; no live systems were contacted.

## Summary
[Two or three sentences: the most serious confirmed problems in plain words, and what to fix first.]

| Status | Critical | High | Medium | Low |
|---|---|---|---|---|
| Confirmed | | | | |

Needs validation: [n] · Hardening notes: [n]

## System map
- **Assets**: [accounts, money, personal data, admin powers, secrets]
- **Actors**: [anonymous, user, other tenant, admin, webhook sender, LLM output]
- **Entry points**: [routes, webhooks, uploads, jobs]
- **Trust boundaries and where they are checked**: [middleware, policies, schemas]
- **Outside the repo** (not assumed either way): [proxy, WAF, IAM, bucket policies, database grants]

## Confirmed findings

### 1. [Short title: who can do what]
- **Severity**: [critical / high / medium / low], because [the concrete damage shown]
- **Who**: [less-trusted actor]
- **Input**: [what they control, how they send it]
- **Control**: [what the code meant to enforce]
- **Path**: [file:line → file:line → file:line]
- **Affected**: [whose data or which resource]
- **Result**: [what happens]
- **Evidence**: [local test name and how to run it, or the source trace]
- **Fix**: [the invariant, and the smallest change at the last trusted decision point]
- **Regression test**: [test that fails before the fix]

## Needs validation

### A. [Title]
- **Hypothesis**: [the path and what it depends on]
- **What would confirm or rule it out**: [a config value, a library behaviour, a test with access to X]

## Hardening notes
- [one line each: not a vulnerability on its own, worth doing]

## Coverage
- **Reviewed**: [directories, entry points, attack classes]
- **Not reviewed**: [what and why]
- **Rejected candidates**: [one line each, so they are not re-reported]

Finding nothing in an area means nothing was found by this review, not that the area is secure.
