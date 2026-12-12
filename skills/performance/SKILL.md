---
name: performance
description: Make slow code, queries, endpoints and pages faster with measurements instead of guesses. Use when something is slow, times out, got slower, uses too much memory or CPU, a page loads slowly on phones, or the user says "optimize", "speed up", "lemot", "lambat" or asks to add caching, even if they already named the fix. Sets a target, takes a baseline, profiles, fixes the biggest cause first (N+1 queries, missing indexes, quadratic loops) and reports before and after from the same command.
---

# performance

Performance work fails in a familiar way: someone reads the code, decides which part looks slow, rewrites it, and declares it faster. Usually the time was going somewhere else, the rewrite made the code harder to read, and nobody measured. The slow part is rarely where it looks like it is. This skill measures first, fixes the biggest cause, and proves the result with numbers.

Correctness comes first: a faster wrong answer is a bug. Keep the tests green and the output identical at every step.

**Size it to the stage.** What decides is whether there is something running to measure:

- **Design, nothing runs yet**: do not optimise what does not exist. Set the target (section 1) and avoid the choices that are expensive to undo: lists without pagination, a query per row, slow work inside a request.
- **Prototype on toy data**: a profile of ten rows says nothing. Generate data at the size the target assumes first, or wait.
- **Live**: all of it, with production numbers as the baseline where you can get them.

## 1. Pin down the problem

Before touching code, get answers (from the user or by measuring):

- **What** operation: a request, a job, a query, a page load, a build.
- **How slow now, and how fast it needs to be**: a target like "p95 under 300 ms" or "the nightly job under 10 minutes". Without a target there is no "done", and work continues past the point where it pays.
- **Under what conditions**: data size, concurrency, device and network. Many performance bugs grow with data: ten rows on a laptop hide what 200,000 rows in production show. Test at realistic size; generate data if you must.

If the user already named a fix ("add Redis", "rewrite it in Go"), measure first anyway. Say so in one line, and if the numbers support their fix, use it.

## 2. Take a baseline

```bash
python3 <this skill's folder>/scripts/bench.py -n 10 --warmup 2 --save before.json -- python3 report.py --month 2026-11
python3 <this skill's folder>/scripts/bench.py -n 50 --url http://localhost:8000/products --save before.json
```

It runs a command (or HTTP GET) repeatedly and reports min, median, p95 and spread. Later, `--compare before.json` says whether a change is faster beyond the noise. Use the same machine, data and command for every measurement. Close other heavy work. Note the noise: if two runs of the unchanged code differ by 15%, a 10% "improvement" means nothing.

## 3. Find where the time goes

Profile; do not read code for theories. A profile often points somewhere nobody suspected.

| Stack | Tool |
|---|---|
| Python | `python -m cProfile -s cumtime script.py`, `py-spy record -o out.svg -- python script.py` (sampling, safe for running services) |
| Node.js | `node --cpu-prof script.js` (open in Chrome DevTools), `clinic flame` |
| Go | `pprof` (`go test -cpuprofile`, `net/http/pprof`) |
| JVM | async-profiler, Java Flight Recorder |
| PHP | Xdebug profiler, Blackfire, SPX |
| SQL | `EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL, `EXPLAIN ANALYZE` in MySQL 8; slow query log; `pg_stat_statements` |
| Browser | DevTools Performance panel and Lighthouse, on a throttled mid-range phone profile |

For anything that talks to a database, **count the queries per request** (SQL logging, Django Debug Toolbar, Laravel Debugbar, an ORM event hook). Three hundred queries for one page is the answer by itself.

## 4. The usual causes, biggest payoff first

1. **N+1 queries and chatty calls**: a query or HTTP call inside a loop. Fix with a join, `IN (...)`, eager loading (`select_related`/`prefetch_related`, `includes`, `with`), or a batch API.
2. **Missing index or a full scan**: `Seq Scan` on a big table in the plan, filters or sorts on unindexed columns, `LIKE '%x%'`, functions on an indexed column. Add the index safely (see the `db-migrations` skill).
3. **Quadratic work**: `x in list` inside a loop, nested loops to match records, repeated string concatenation, sorting inside a loop. Build a dict or set once.
4. **Unbounded results**: no `LIMIT`, loading a whole table to count or filter it in code, selecting every column. Paginate, push filtering and aggregation into the database.
5. **Serial I/O that could overlap**: independent network calls made one after another. Run them concurrently, with a limit and timeouts.
6. **Repeated expensive work**: the same parse, regex compile, normalization or remote call done again for every item. Do it once per input.
7. **Work in the request path that could wait**: emails, image processing, reports. Move to a background job and return early.
8. **Heavy pages**: large JavaScript bundles, unoptimized images, render-blocking resources, layout shifts. Targets: LCP under 2.5 s, INP under 200 ms, CLS under 0.1 (Core Web Vitals). Test on a mid-range Android profile with a throttled 4G connection, not a developer laptop on office Wi-Fi; that is what many users, especially in Indonesia, actually have.

## 5. Change one thing, measure, keep or revert

Make one change, run the tests, re-run the same benchmark with `--compare`. Keep the change only if it helps beyond the noise. Revert it if it does not, even if it "should" help. Stop when the target is met; further gains cost readability that someone will pay for later.

**Caching is the last resort, not the first.** It hides the slow path instead of fixing it, and it adds invalidation bugs and stale data. If you do cache: say what the key is (and whether it includes the user, so one customer never sees another's data), how long entries live, what invalidates them, and what happens on a cold cache.

Leave cold code alone. Micro-optimizations in code that takes 1% of the time are not worth the readability they cost.

## 6. Report

- The target, and the baseline and result from the **same command**, as numbers (median and p95, with run counts).
- What the profile showed, what you changed, and why that was the cause.
- Evidence the behaviour did not change (tests, identical output diff).
- Trade-offs (memory, an index's write cost, a cache's staleness) and what is left if the target is not yet met.

Never claim "faster" without numbers, and never present a number from a different dataset or machine as the baseline.
