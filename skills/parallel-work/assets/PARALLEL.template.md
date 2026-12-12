# Parallel plan: <what this batch delivers>

Base: origin/main at <sha>, <date>
Land first (shared pieces, one small PR): <the table / type / interface / dependency both tasks need, or "nothing">
Must run alone: <renames, moves, reformatting, and when: before or after the parallel tasks>

| Task | Branch | Worktree | Owns | Must not touch | Depends on | Port / DB / migration no. | Done when |
|---|---|---|---|---|---|---|---|
| | feat/ | ../<repo>-wt/ | | | | | |
| | feat/ | ../<repo>-wt/ | | | | | |

Shared files and their owner: <router, settings, lockfile, schema: one owner each; others ask>
Cannot be isolated: <one webhook URL, one sandbox account, ...> and how it is shared

Merge order: <1, 2, 3> (shared first, stack bases first, then smallest)
Integration check: merge all into a throwaway worktree in that order and run <full test command> before the first merge
