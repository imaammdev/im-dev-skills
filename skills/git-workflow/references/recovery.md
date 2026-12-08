# Undoing things safely

Before anything risky: `git status`, then a backup branch (`git branch backup/$(date +%Y%m%d-%H%M)`). `git reflog` remembers where HEAD has been for about 90 days, so most "lost" commits can be found there.

| Situation | Not pushed yet | Already pushed |
|---|---|---|
| Wrong message on the last commit | `git commit --amend` | leave it, or ask before `--force-with-lease` on your own branch |
| Forgot a file in the last commit | `git add f && git commit --amend --no-edit` | a new commit |
| Want to redo the last commit | `git reset --soft HEAD~1` (keeps the changes staged) | `git revert <sha>` |
| A commit that should not exist | `git reset --soft`/`--mixed` to before it | `git revert <sha>` (makes an undo commit) |
| Committed to main instead of a branch | `git branch feat/x && git reset --hard origin/main && git switch feat/x` (ask first: `reset --hard`) | tell the user; usually revert on main and reapply on a branch |
| Committed on the wrong branch | `git switch right-branch && git cherry-pick <sha>`, then remove it from the wrong branch | cherry-pick to the right one, revert on the wrong one |
| Bad merge | `git reset --hard ORIG_HEAD` (ask first) | `git revert -m 1 <merge-sha>` |
| Rebase went wrong | `git rebase --abort` while in progress; afterwards `git reset --hard <sha from reflog>` (ask first) | same, then `--force-with-lease` with the user's OK |
| Lost commit | `git reflog`, then `git branch rescue <sha>` | same |
| Dropped stash | `git fsck --no-reflog \| grep commit`, inspect, `git stash apply <sha>` | n/a |
| Discard changes to one file | `git restore path` (gone for good: ask first if it holds work) | n/a |
| Unstage a file | `git restore --staged path` | n/a |

## A secret was committed

1. **Rotate it now** (revoke the key in the provider's dashboard). Once pushed, assume it was copied: bots scan public pushes within minutes.
2. Remove it from the code and load it from the environment; add the file to `.gitignore`.
3. Rewriting history (`git filter-repo --invert-paths --path .env`, or BFG) is only worth it for a public repo or a policy requirement, needs every collaborator to re-clone, and needs the user's explicit OK. It does not undo the leak.

## Merge conflicts

1. `git status` lists the files; `git diff` shows both sides.
2. Understand each side: `git log --merge -p <file>` shows the commits that touched it on both branches.
3. Edit to keep both intents where they fit, remove the markers, run the tests.
4. `git add <file>` and `git rebase --continue` / `git commit`.
5. Lockfiles: do not hand-merge. Take one side, then rerun the package manager (`npm install`, `composer update --lock`) to regenerate it.
