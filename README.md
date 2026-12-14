# im-dev-skills

Nineteen small, standalone skills for AI coding agents. Each one loads only when its task comes up, says why it asks for what it asks, and ships a script for the checks a script does better than reading. They combine the best ideas from the most-used public skill collections (see [CREDITS.md](CREDITS.md)) into shorter files, with Indonesian language and market coverage added.

### Building software

| Skill | Use it for | Tools inside |
|---|---|---|
| [`plan-first`](skills/plan-first/SKILL.md) | Working out what to build before building it, sized to the task: questions only where the answer changes the build, a spec with measurable criteria, small verifiable tasks, surgical changes | `SPEC` and `PLAN` templates |
| [`test-first`](skills/test-first/SKILL.md) | Red-green-refactor at public seams, tests worth keeping, and evidence before any "done" or "fixed", with the test run sized to the change | `prove_test.py`: proves a test fails without the fix and passes with it |
| [`debugging`](skills/debugging/SKILL.md) | Root cause instead of symptom patches: a loop that shows the bug, a minimal repro, ranked hypotheses, one variable at a time | `repeat_run.py`: failure rate and distinct failures of a flaky command |
| [`security-audit`](skills/security-audit/SKILL.md) | Defensive review of your own code by attack class, findings only with a boundary crossed and evidence, calibrated severity, smallest fix; secure defaults while building | `hotspots.py`: entry points, risky sinks and masked secrets |
| [`api-design`](skills/api-design/SKILL.md) | HTTP/JSON APIs clients can rely on: contract first, consistent with the existing API, one error format, pagination, idempotent creates and payments, webhooks, Rupiah/time/phone formats, changes that do not break installed apps | `lint_openapi.py` (convention checks, and `--breaking` to diff two specs) |
| [`git-workflow`](skills/git-workflow/SKILL.md) | Branches, atomic commits with clear messages, pull requests with evidence, review, conflicts, safe undo, releases and the `gh` CLI; commits and PRs carry no AI attribution | `check_commit.py` (message rules and AI traces), `install_hook.py` (commit-msg hook that strips AI attribution) |
| [`parallel-work`](skills/parallel-work/SKILL.md) | Several features at once, by people or agents, in one repo: what can run in parallel and what must wait, one worktree per task with its own env, port and database, rules for agents in worktrees, conflicts git cannot see (duplicate migration numbers, lockfiles), stacked PRs, testing the branches combined, merge order, cleanup | `worktrees.py`: status of every worktree and branch (merged, stacked, behind, conflicts, same-numbered migrations, shared lockfiles, merge order), `new` with env files copied and shared settings flagged, `clean` for merged ones |
| [`comment-hygiene`](skills/comment-hygiene/SKILL.md) | Removing noise comments while keeping the ones that explain why, without touching code | `scan_comments.py`, `check_only_comments.py` (proves only comments changed) |

### Working in existing code

| Skill | Use it for | Tools inside |
|---|---|---|
| [`codebase-onboarding`](skills/codebase-onboarding/SKILL.md) | Getting productive in an unfamiliar repo: real commands from CI and manifests rather than a stale README, a test baseline, no destructive scripts, house style learned from neighbouring code, notes with only verified commands | `map_repo.py`: stack, the project's stage with its evidence, declared and CI commands, tests, entry points, env vars, most-changed files, destructive-looking scripts, stale README commands |
| [`diff-review`](skills/diff-review/SKILL.md) | Reviewing a diff, branch or PR: intent first, riskiest files first, every finding proved with a concrete scenario, ranked by severity, few nits; also a self-review before opening a PR | `diff_risk.py`: ranks changed files by risk (money, auth, migrations, config, risky calls, removed checks, leftovers, untested source) |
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
| [`ui-ship-check`](skills/ui-ship-check/SKILL.md) | Building UI that works for people, and checking it in a real browser before calling it done; a small edit gets a short check of that one page | `check_page.py` (overflow, console errors, dead links and controls, labels, contrast, tap targets, content without JavaScript, generated-look signs), `contrast.py` |
| [`honest-content`](skills/honest-content/SKILL.md) | Keeping pages, READMEs and copy free of invented stats, testimonials, badges, features, contacts and links | `find_claims.py` (English and Indonesian) |
| [`plain-copy`](skills/plain-copy/SKILL.md) | Writing and editing text so it does not read as machine-written, in English and Bahasa Indonesia | `scan_copy.py` |

They work alone or together: `codebase-onboarding` gets you oriented, `plan-first` decides what to build, `test-first` and `debugging` keep it correct, `refactor-safely` reshapes it without changing it, `api-design` and `db-migrations` keep contracts and data safe through change, `security-audit` keeps it safe, `diff-review` catches what slipped through, `git-workflow` lands it cleanly, `parallel-work` lets several features and agents move at once without colliding, `performance` and `observability` keep it fast and explainable in production, `dependency-upgrade` keeps it current, `ux-ui-design` shapes it, `ui-ship-check` verifies it, and `honest-content` and `plain-copy` keep the words true and human.

## Which skills fit which stage

Most of the weight in these skills protects real users and real data. A project that has neither does not need it yet, so each skill sizes itself to the stage and says what it skipped. `map_repo.py` (in `codebase-onboarding`) guesses the stage from deploy config, release tags and history; the agent confirms it with you when a decision depends on it.

| Skill | Design (no code yet) | In development (code, no real users or data) | Live (real users or data) |
|---|---|---|---|
| `plan-first` | Yes | Yes; the plan leaves out deployment, monitoring and scaling tasks | Yes |
| `ux-ui-design` | Yes; stops at `DESIGN.md` and the flows | Yes | New screens follow the existing system |
| `api-design` | The contract | Everything but versioning: reshape freely | Everything; breaking changes go the additive way |
| `honest-content`, `plain-copy` | Yes, for any text a reader will see | Yes | Yes |
| `git-workflow` | When committing | Yes | Yes |
| `test-first` | No: nothing to test | Logic and bug fixes; not throwaway spikes | Yes; a small edit runs only the tests that cover it |
| `ui-ship-check` | Mockups: contrast and the 320px layout only | Yes | Yes; a small edit gets a check of that page only |
| `security-audit` | Trust boundaries on paper, added to the spec | Secure defaults while building, a secrets scan; full audit before launch | Yes |
| `debugging`, `comment-hygiene` | No | Yes | Yes |
| `diff-review` | No | Correctness and security; no findings about locks or metrics | Everything |
| `refactor-safely` | No | Light: existing tests or one golden run | Everything |
| `codebase-onboarding` | No: nothing to onboard to | When the repo is new to you | When the repo is new to you |
| `db-migrations` | No | Plain one-step migrations | Everything |
| `performance` | Set the target; avoid designs that are costly to undo | Only with data at realistic size | Everything |
| `observability` | No | Event names, a correlation ID, nothing personal in logs | Everything, with metrics and alerts |
| `dependency-upgrade` | No | Bigger batches are fine | Everything |
| `parallel-work` | Not for the build: research and specs in parallel, one thin slice first | Once a base builds and passes its tests | Yes |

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
npx skills add imaammdev/im-dev-skills --skill parallel-work --skill diff-review   # only some
npx skills update                                          # later, to get new versions
```

It works with a local clone too: `npx skills add ./im-dev-skills`. Without `-g` the skills go into the current project; `--copy` copies instead of symlinking.

Or copy the folders you want from `skills/` into your agent's skills directory (for Claude Code: `.claude/skills/` in a project, or `~/.claude/skills/` for every project).

### claude.ai

Zip a skill folder (for example `skills/plain-copy/`) and upload it under Settings > Capabilities > Skills.

## Next to Claude Code's built-in commands

Claude Code ships commands that cover some of the same ground. No skill here shares a name with one. That matters because a skill in `~/.claude/skills/` replaces a built-in command of the same name, which is why the review skill is `diff-review` and not `code-review`; `tools/check_skills.py` checks every name. Installed as a plugin, the skills are namespaced (`/im-dev-skills:diff-review`) and cannot replace anything.

Where the jobs overlap, the skill says how the two fit:

| Skill | Built-in | How they fit |
|---|---|---|
| `diff-review` | `/code-review` | The built-in runs the bug-finding pass and sets the output format; the skill adds the intent check, contracts and tests, proof for each finding and a verdict |
| `security-audit` | `/security-review` | The built-in covers the pending diff; the skill covers a feature, a service or the whole codebase, and secure defaults while building |
| `refactor-safely` | `/simplify` | The built-in cleans up fresh changes that tests cover; the skill pins behaviour first for anything riskier |
| `codebase-onboarding` | `/init` | The skill verifies the commands; `/init` writes them to `CLAUDE.md` |
| `git-workflow` | `/ship`, `/steward` | Only the user starts the built-ins; the skill decides how each commit and PR is written |
| `parallel-work` | `/batch` | The built-in splits one uniform change across the codebase; the skill handles different features side by side and merging them |
| `plan-first` | plan mode (`/plan`) | The skill's spec and task list go into the plan the user approves |
| `ui-ship-check` | `/run`, `/verify` | The built-ins start the app; the skill is what to check in it |
| `ux-ui-design` | `/design` | The skill decides the job, the patterns and the direction; `/design` draws mockups from them |
| `debugging` | `/debug` | The skill is for your program; `/debug` is for Claude Code itself |

Upgrading from 0.7.0 or earlier with `npx skills`: the review skill was called `code-review` and took over Claude Code's `/code-review`. Remove it and add the renamed one:

```bash
npx skills remove code-review -g -y
npx skills add imaammdev/im-dev-skills -g -a claude-code --skill diff-review -y
```

### Running a review on a cheaper model

The skills set no model, so each runs on whatever model the session uses, and the same files work in every agent and upload to claude.ai, which rejects frontmatter fields outside the Agent Skills spec. In Claude Code there are three ways to spend less on a routine review:

- **Switch for the job.** `/model sonnet`, ask for the review, then `/model` to switch back.
- **Pin it in your own copy.** Add `model: sonnet` to the frontmatter of `~/.claude/skills/diff-review/SKILL.md`. It applies to the turn when you type `/diff-review`; when Claude picks the skill up on its own, the session keeps its model. Add `context: fork` as well and the review runs in a subagent on that model. Updating the skill can replace the file, so check the line is still there afterwards.
- **Use the built-in at a low effort level.** `/code-review low`.

A smaller model reads a diff well and judges it less well, so expect it to miss more and to report more findings that do not hold up. `diff_risk.py` costs nothing to run and shows which case you are in: keep the strongest model for a diff with high-scoring files (money, auth, migrations) and use the cheaper one for the rest.

## Requirements

- Python 3.9+ for the scripts (standard library only).
- `check_page.py` also needs Playwright: `pip install playwright && python -m playwright install chromium`.
- `lint_openapi.py` needs PyYAML for YAML specs (`pip install pyyaml`); JSON specs work without it.

## Design notes

- **Small on purpose.** Each SKILL.md is under 150 lines; detail lives in `references/` and is read only when needed. Descriptions, which an agent loads in every session, are under 600 characters and say when to use the skill in the first two sentences.
- **Scripts are written for an agent to read.** Totals come first, output is capped with a note on what was left out, and a repeated finding is explained once, so a scan of a large repository does not flood the context.
- **Sized to the stage.** A skill asks the one question that decides how much of it applies (is anything deployed, who calls this API, is anyone on call) and skips the rest, saying so.
- **Sized to the change.** A check runs when the change could make it fail. In `test-first` and `ui-ship-check` a label edit gets the tests that mention that label and a look at that one page; the agent always runs the tests that cover the change and never the whole suite, and never adds or triggers a CI workflow to do it.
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
