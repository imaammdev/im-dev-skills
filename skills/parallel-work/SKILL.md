---
name: parallel-work
description: Run several features at once in one repository, by people or AI agents, without them breaking each other. Use whenever the user wants more than one feature or fix worked on at the same time, agents or subagents in parallel, git worktree, a big change split across branches, stacked PRs, or branches built side by side merged, even for "do these three at once". Covers what can run in parallel, one worktree per task with its own env, port and database, conflicts git cannot see, merge order and cleanup.
---

# parallel-work

Running three agents at once is only faster if their work fits back together. The time saved in parallel is easily lost at the end: two branches that both edited the same function, two migrations numbered 0004, a lockfile merged by hand, one agent's dev server killing another's on port 3000, or an agent that ran `git checkout .` in the wrong folder and wiped someone else's work. Most of the work here is done before anyone starts coding, and the rest at the end, when the branches are put back together.

`scripts/worktrees.py` shows every worktree and branch and how they relate (merged, stacked, behind, conflicting) without changing anything, creates worktrees with their untracked config, and removes merged ones. Run it as `python3 <this skill's folder>/scripts/worktrees.py` from inside the repository; `worktrees.py` below means that.

**Size it to the stage.** Parallel branches need a working base to branch from and merge back into:

- **Design, or a repository with no working base yet**: do not split the build. In a new project every piece is shared (the schema, the layout, auth, the first route), so parallel branches collide on all of it. Parallelise what is independent now: research, a spec per area, design options. Build one thin slice end to end, land it, then start at section 1.
- **A base that builds and passes its tests**: everything below.

## 1. Decide what can run in parallel

Read the code each task will touch before splitting (`git grep` the names involved). Two tasks are independent only if they change different files and neither changes something the other relies on.

| Situation | Do |
|---|---|
| Tasks touch different modules | Parallel |
| Both need the same new thing (table, type, interface, config key, dependency) | Land that first as its own small PR, then branch both from it |
| One task renames, moves or reformats code the others use | Run it alone, before or after the others, never alongside |
| Both change the same file in small, separate places | Parallel is fine, but expect a conflict; name one owner for that file |
| Both change the same function or schema | Serialize, or make it one task |
| Each task adds a migration | Assign numbers up front, or let one branch own migrations |

**In Claude Code**, `/batch` is the built-in for one large uniform change (a rename, an API migration across the codebase): it splits the change into units and runs each in its own worktree agent. Use this skill when the tasks are different features or fixes, and for what `/batch` leaves to you: each worktree's env, port and database (section 2), conflicts git cannot see (section 4) and the merge order (section 5).

Write the split down (copy `assets/PARALLEL.template.md`) for anything over two tasks. For each task: branch, worktree, the files it owns, the files it must not touch, what it depends on, and how to know it is done. For agents, this is their brief. Two to four streams is usually the most a person can review; more just builds a merge queue.

## 2. One worktree per task

A worktree is a second working folder for the same repository: a different branch checked out, the same history and objects, no second clone. Unlike switching branches, no one's uncommitted work moves. Git refuses to check out one branch in two worktrees, and that rule is what keeps two agents off the same branch.

```bash
git fetch origin
python3 <this skill's folder>/scripts/worktrees.py new vouchers   # ../<repo>-wt/vouchers on feat/vouchers from the default branch
git worktree add ../shop-wt/qris -b feat/qris origin/main   # the same by hand
git worktree list
```

- Branch from a freshly fetched `origin/main`, not from whatever is checked out locally.
- Put worktrees beside the repo, or inside it in a folder that is gitignored (`.worktrees/`, or `.claude/worktrees/` for Claude Code). Otherwise test runners, linters and file watchers in the main folder pick up the copies.
- **Untracked files are not there.** `.env`, `node_modules`, virtualenvs, build caches and local databases stay behind. `worktrees.py new` copies what `.worktreeinclude` lists (gitignore-style lines, `.env*` by default). Install dependencies fresh from the lockfile in each worktree, because branches may have different lockfiles. Do not symlink `node_modules` between worktrees.
- **Isolate what runs.** Give each worktree its own port, its own database or schema, its own `COMPOSE_PROJECT_NAME` (or `docker compose -p`), Redis key prefix and temp folders. A copied `.env` that points at an absolute path or a shared dev database makes all the worktrees write to the same data, so check it and change it. Note anything that cannot be split (one webhook URL, one sandbox account) in the plan.
- Run the tests once in the new worktree before changing anything, so a later failure is known to be new. Run the tests for the task's area, not the whole suite.

## 3. Agents in worktrees

Give each agent its own worktree, and put these rules in its brief. Each one prevents a way agents damage each other's work:

- Work and run commands only inside your worktree path. Do not `cd` into, edit, or run git in another worktree or the main folder.
- Do not switch branches, and do not run `git worktree remove/prune`, `git clean -fdx`, `git reset --hard`, `git stash` or `git checkout .` beyond your own changes.
- Change only the files you own. If you need to change a shared file (a router, config, schema, lockfile), stop and report what you need.
- Use your assigned port, database and migration number.
- Commit small and often on your branch. Do not push, merge, rebase onto others' branches or open PRs unless the brief says so.
- Finish with: branch, commits, test command and result, and any file you touched outside your list.

The coordinating session does not edit inside a worktree while its agent is still working there. Run `worktrees.py` from time to time: overlapping files show up there days before they become a merge conflict. Tool-specific setup (Claude Code's `--worktree`, subagents with `isolation: worktree`, other agents' sandboxes) is in `references/agents.md`, with a brief you can fill in.

## 4. Stay close to main

- `git fetch` and bring main into each branch at least daily and before any PR: `git rebase origin/main` for a branch only you use (then `git push --force-with-lease` on that branch only), or `git merge origin/main` if others share it. Rerun the branch's own tests after every update; the combined run is in section 5.
- `git config rerere.enabled true` records how you resolved a conflict and reapplies it on the next rebase.
- `worktrees.py` (or `git merge-tree --write-tree --name-only A B`) tests a merge without touching any folder.
- **Git only sees conflicts in text.** The ones that break production are semantic: two migrations with the same number (the runner skips or rejects one), two features registering the same route, enum value, event name or config key, a function renamed on one branch and newly called on another, and a lockfile that merges cleanly but is inconsistent. `worktrees.py` flags same-numbered new files and shared lockfiles. Only running the tests on the combined branches proves the rest.

## 5. Land in order

1. Shared foundations first, then a stack's base before the branches on top of it, then the smallest and least risky. `worktrees.py` prints a suggested order.
2. Before merging several branches, test them together in a throwaway worktree: `git worktree add ../wt-integration -b tmp/integration origin/main`, merge each branch in order, run the tests that cover what the branches changed, then remove it. Never push that branch.
3. After each merge, update every remaining branch from main and rerun the tests for what that branch changed. Then fix what landing changed: renumber the later branch's migration (never one that has already been applied anywhere), regenerate a lockfile with the package manager instead of hand-merging it, and rename a clashing route or key.
4. One PR per branch, opened as a draft early so others see what is coming.
5. **Stacked PRs:** open B with `gh pr create --base feat/a`. After A is squash-merged, B still carries A's original commits. Run `git rebase --onto origin/main <old tip of feat/a> feat/b`, then retarget with `gh pr edit <B> --base main`. The details are in `references/agents.md`.
6. The user decides when anything merges into main, and how. Get the branches ready, show the order and the evidence, and ask before merging or pushing to shared branches. `git-workflow` covers commits and PRs themselves.

## 6. Clean up

`worktrees.py clean` lists worktrees and branches already merged into main, including squash merges, which `git branch -d` does not recognise. It removes them only with `--yes` and keeps anything with uncommitted work, a lock, or no commits yet. By hand: `git worktree remove <path>`, then `git branch -d <branch>`. Do not `rm -rf` a worktree folder: git keeps its record and the branch stays blocked until `git worktree prune`. Ignored files in a removed worktree (its `.env`, local database) are deleted with it. Delete remote branches only if the repo does not do it automatically on merge, and only when asked.

## Report

End with a table, one row per branch: worktree, state (working, ready, merged), tests and their result, conflicts or semantic clashes found and how they were resolved, PR, and the next step. Then the merge order. Say what was not run, for example "the combined branches were not tested together".
