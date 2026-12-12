# Agents in parallel: tool setup, briefs and stacked branches

Read this when starting agents in parallel, writing a brief for one, or untangling stacked branches.

## Claude Code

Flags change between versions, so check `claude --help` and the docs for the one installed.

- **One session per worktree:** `claude --worktree vouchers` (short form `-w`) creates a worktree under `.claude/worktrees/vouchers` on its own branch and starts the session there. Run it in separate terminals, one per task. Without the flag, `git worktree add` first and then start `claude` inside the folder. It works the same way.
- **Subagents with their own worktree:** a subagent defined in `.claude/agents/<name>.md` with `isolation: worktree` in its frontmatter gets a temporary worktree. If it changed nothing, the worktree is removed; otherwise its path and branch come back with the result. The main session stays the coordinator: it splits the work, sends the briefs, and reads the results.
- **Copying ignored files:** a `.worktreeinclude` file in the repo root (gitignore syntax) lists the ignored files to copy into new worktrees, for example `.env` and `config/local.yml`. `worktrees.py new` reads the same file, so one list serves both.
- Add `.claude/worktrees/` to `.gitignore`.
- Background sessions and agent teams have their own commands in newer versions. The rules in SKILL.md section 3 apply whatever starts the agent.

## Other agents

Codex, Cursor, Copilot's coding agent and similar tools run tasks in their own worktree, container or cloud sandbox and hand back a branch or PR. The isolation is done for you. What is left: the split (section 1), the brief, assigned ports, databases and migration numbers if they run the app, and integration (sections 4 and 5).

## A brief for one agent

```text
Task: <one sentence, the user-visible result>
Worktree: <absolute path>    Branch: <feat/...> (already created from origin/main at <sha>)
Own these files: <paths or globs>
Do not touch: <shared files: router, settings, schema, lockfile, other tasks' folders>
Need something in a file you don't own? Stop and say what, rather than editing it.
Environment: PORT=<n>, DATABASE=<name or path>, COMPOSE_PROJECT_NAME=<x>, migration number <NNNN> if you need one
Tests: <command>. Baseline before your change: <passing / known failures>
Rules: work only inside your worktree; no branch switching, stash, reset --hard, clean -fdx, worktree commands,
       push, merge or PR unless stated; commit small and often.
Done when: <measurable criteria>
Report: branch, commits, test command and output summary, files touched outside your list, open questions.
```

## Stacked branches and PRs

Use a stack when B needs A's code before A has merged.

```bash
git worktree add ../shop-wt/admin -b feat/voucher-admin feat/vouchers   # B starts from A
gh pr create --base feat/vouchers --head feat/voucher-admin --draft      # B's diff shows only B
```

While A is in review and changes, move B onto the new A:
```bash
git -C ../shop-wt/admin rebase feat/vouchers
```

After A merges:
- **Merge commit or rebase merge:** `git rebase origin/main` on B is enough.
- **Squash merge:** main has A's changes in one new commit, while B still contains A's original commits, so a plain rebase replays them and conflicts. Cut them off instead:
  ```bash
  git fetch origin
  git rebase --onto origin/main <old tip of feat/vouchers> feat/voucher-admin
  gh pr edit <B number> --base main
  ```
  Find the old tip of A with `git merge-base feat/voucher-admin feat/vouchers` before you delete A locally, or in `git reflog`. GitHub retargets B to main automatically when A's branch is deleted on merge, but it does not remove A's commits from B.

Keep stacks shallow, two or three at most. Each level adds a rebase whenever the one below changes.

## Integration worktree

```bash
git fetch origin
git worktree add ../wt-integration -b tmp/integration origin/main
cd ../wt-integration
git merge --no-edit feat/a          # in the planned merge order
git merge --no-edit feat/b          # resolve here to learn the resolution; redo it on the branch itself
<install> && <full test command>
cd - && git worktree remove ../wt-integration && git branch -D tmp/integration
```

A failure here that neither branch has alone is a semantic conflict. Fix it on the branch that lands second, so its PR carries the fix.

## Migration numbering in parallel

- Timestamp-numbered migrations (Rails, Laravel, Knex, golang-migrate with `-seq` off) rarely collide by number, but two migrations can still assume different schema states. Check the order they will run in.
- Sequentially numbered ones (Django `0004_...`, Flyway `V4__`, plain SQL `0004_`) collide whenever two branches each add the next number. Assign numbers in the plan, or renumber the branch that lands second. Django's `makemigrations --merge` creates a merge migration rather than renumbering.
- Never renumber or edit a migration that has already run on a shared database: add a new one instead.
