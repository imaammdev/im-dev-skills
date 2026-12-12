# im-dev-skills

Nineteen small, standalone skills for AI coding agents. Each one loads only when its task comes up, says why it asks for what it asks, and ships a script for the checks a script does better than reading. They combine the best ideas from the most-used public skill collections (see [CREDITS.md](CREDITS.md)) into shorter files, with Indonesian language and market coverage added.

### Building software

| Skill | Use it for | Tools inside |
|---|---|---|
| [`plan-first`](skills/plan-first/SKILL.md) | Working out what to build before building it, sized to the task: questions only where the answer changes the build, a spec with measurable criteria, small verifiable tasks, surgical changes | `SPEC` and `PLAN` templates |
| [`test-first`](skills/test-first/SKILL.md) | Red-green-refactor at public seams, tests worth keeping, and evidence before any "done" or "fixed" | `prove_test.py`: proves a test fails without the fix and passes with it |
| [`debugging`](skills/debugging/SKILL.md) | Root cause instead of symptom patches: a loop that shows the bug, a minimal repro, ranked hypotheses, one variable at a time | `repeat_run.py`: failure rate and distinct failures of a flaky command |
| [`security-audit`](skills/security-audit/SKILL.md) | Defensive review of your own code by attack class, findings only with a boundary crossed and evidence, calibrated severity, smallest fix; secure defaults while building | `hotspots.py`: entry points, risky sinks and masked secrets |
| [`api-design`](skills/api-design/SKILL.md) | HTTP/JSON APIs clients can rely on: contract first, consistent with the existing API, one error format, pagination, idempotent creates and payments, webhooks, Rupiah/time/phone formats, changes that do not break installed apps | `lint_openapi.py` (convention checks, and `--breaking` to diff two specs) |
| [`git-workflow`](skills/git-workflow/SKILL.md) | Branches, atomic commits with clear messages, pull requests with evidence, review, conflicts, safe undo, releases and the `gh` CLI; commits and PRs carry no AI attribution | `check_commit.py` (message rules and AI traces), `install_hook.py` (commit-msg hook that strips AI attribution) |
| [`parallel-work`](skills/parallel-work/SKILL.md) | Several features at once, by people or agents, in one repo: what can run in parallel and what must wait, one worktree per task with its own env, port and database, rules for agents in worktrees, conflicts git cannot see (duplicate migration numbers, lockfiles), stacked PRs, testing the branches combined, merge order, cleanup | `worktrees.py`: status of every worktree and branch (merged, stacked, behind, conflicts, same-numbered migrations, shared lockfiles, merge order), `new` with env files copied and shared settings flagged, `clean` for merged ones |
| [`comment-hygiene`](skills/comment-hygiene/SKILL.md) | Removing noise comments while keeping the ones that explain why, without touching code | `scan_comments.py`, `check_only_comments.py` (proves only comments changed) |

### Working in existing code

| Skill | Use it for | Tools inside |
|---|---|---|
| [`codebase-onboarding`](skills/codebase-onboarding/SKILL.md) | Getting productive in an unfamiliar repo: real commands from CI and manifests rather than a stale README, a test baseline, no destructive scripts, house style learned from neighbouring code, notes with only verified commands | `map_repo.py`: stack, declared and CI commands, tests, entry points, env vars, most-changed files, destructive-looking scripts, stale README commands |
| [`code-review`](skills/code-review/SKILL.md) | Reviewing a diff, branch or PR: intent first, riskiest files first, every finding proved with a concrete scenario, ranked by severity, few nits; also a self-review before opening a PR | `diff_risk.py`: ranks changed files by risk (money, auth, migrations, config, risky calls, removed checks, leftovers, untested source) |
| [`refactor-safely`](skills/refactor-safely/SKILL.md) | Restructuring without changing behaviour: pin it first with characterization tests or golden output, small green steps, external names kept, bugs found reported instead of silently fixed | `golden.py`: records a command's output over many inputs and proves nothing changed |
| [`dependency-upgrade`](skills/dependency-upgrade/SKILL.md) | Upgrades without surprise breakage: inventory and audit, security fixes first, majors alone after reading every changelog in between, changed defaults kept or adopted on purpose | `outdated.py`: outdated direct dependencies across npm, pnpm, pip, Go, Composer and Bundler, grouped into major, minor and patch |

### Running in production

| Skill | Use it for | Tools inside |
|---|---|---|
| [`db-migrations`](skills/db-migrations/SKILL.md) | Schema and data changes without downtime: expand and contract, the PostgreSQL and MySQL operations that lock big tables and their safe versions, lock timeouts, batched backfills, rollbacks | `check_migration.py`: flags locking and breaking steps in SQL, Django, Rails, Alembic, Laravel and Knex migrations |
| [`performance`](skills/performance/SKILL.md) | Making things faster with numbers: a target, a baseline on realistic data, a profiler instead of guesses, the biggest cause first (N+1, missing index, quadratic loops), caching last, before and after from the same command | `bench.py`: timing over many runs, saved baselines, and a comparison that separates real gains from noise |
| [`observability`](skills/observability/SKILL.md) | Logs, metrics, traces and alerts that answer on-call questions: structured events on every exit, correlation IDs, errors once with the stack, safe metric labels, and no secrets or personal data (UU PDP, GDPR) | `scan_logs.py`: secrets and personal data in log calls, dumped payloads, swallowed errors, errors without stacks, unbounded metric labels |

### Building for people

| Skill | Use it for | Tools inside |
|---|---|---|
| [`ux-ui-design`](skills/ux-ui-design/SKILL.md) | Flows and screens with proven patterns and the current (2026-2027) visual direction, without the generated look; AI/agent features and Indonesian payments; writes a `DESIGN.md` | `palette.py`: an accessible OKLCH color system from one brand color |
| [`ui-ship-check`](skills/ui-ship-check/SKILL.md) | Building UI that works for people, and checking it in a real browser before calling it done | `check_page.py` (overflow, console errors, dead links and controls, labels, contrast, tap targets, content without JavaScript, generated-look signs), `contrast.py` |
| [`honest-content`](skills/honest-content/SKILL.md) | Keeping pages, READMEs and copy free of invented stats, testimonials, badges, features, contacts and links | `find_claims.py` (English and Indonesian) |
| [`plain-copy`](skills/plain-copy/SKILL.md) | Writing and editing text so it does not read as machine-written, in English and Bahasa Indonesia | `scan_copy.py` |

They work alone or together: `codebase-onboarding` gets you oriented, `plan-first` decides what to build, `test-first` and `debugging` keep it correct, `refactor-safely` reshapes it without changing it, `api-design` and `db-migrations` keep contracts and data safe through change, `security-audit` keeps it safe, `code-review` catches what slipped through, `git-workflow` lands it cleanly, `parallel-work` lets several features and agents move at once without colliding, `performance` and `observability` keep it fast and explainable in production, `dependency-upgrade` keeps it current, `ux-ui-design` shapes it, `ui-ship-check` verifies it, and `honest-content` and `plain-copy` keep the words true and human.

## Install

### Claude Code (plugin)

```text
/plugin marketplace add imaammdev/im-dev-skills
/plugin install im-dev-skills@im-dev-skills
```

### Any agent that reads skill folders

```bash
npx skills add imaammdev/im-dev-skills                     # pick skills and agents interactively
npx skills add imaammdev/im-dev-skills --list              # see what is in it first
npx skills add imaammdev/im-dev-skills -g -a claude-code --skill '*' -y   # all skills, every project, Claude Code
npx skills add imaammdev/im-dev-skills --skill parallel-work --skill code-review   # only some
npx skills update                                          # later, to get new versions
```

It works with a local clone too: `npx skills add ./im-dev-skills`. Without `-g` the skills go into the current project; `--copy` copies instead of symlinking.

Or copy the folders you want from `skills/` into your agent's skills directory (for Claude Code: `.claude/skills/` in a project, or `~/.claude/skills/` for every project).

### claude.ai

Zip a skill folder (for example `skills/plain-copy/`) and upload it under Settings > Capabilities > Skills.

## Requirements

- Python 3.9+ for the scripts (standard library only).
- `check_page.py` also needs Playwright: `pip install playwright && python -m playwright install chromium`.
- `lint_openapi.py` needs PyYAML for YAML specs (`pip install pyyaml`); JSON specs work without it.

## Design notes

- **Small on purpose.** Each SKILL.md is under 150 lines; detail lives in `references/` and is read only when needed. Descriptions, which an agent loads in every session, are under 600 characters and say when to use the skill in the first two sentences.
- **Scripts are written for an agent to read.** Totals come first, output is capped with a note on what was left out, and a repeated finding is explained once, so a scan of a large repository does not flood the context.
- **No ceremony.** No mode questions, no mandatory report templates, no instructions to override other skills or the user.
- **Explain, don't shout.** Each rule says why it exists, so the agent can apply it to cases the rule did not foresee.
- **Evidence over claims.** Every skill ends with what was actually run or checked, and says what was not.
- **Dated where it must be.** Trend guidance in `ux-ui-design/references/visual-direction.md` carries a "last reviewed" date and sources; refresh it, do not treat it as permanent.

## Tests

Two checks run in CI on Python 3.9 and 3.13, and locally in a few seconds:

```bash
python3 tools/check_skills.py             # every skill: frontmatter, sizes, files and flags named in the docs, evals
python3 -m unittest discover -s tests     # every script against a small input with a known problem
```

Each skill also has test cases in `evals/` in the format `claude plugin eval` reads, which compare an agent with the skill against one without it:

```bash
cd skills/plain-copy && claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

## License

MIT
