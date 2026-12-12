---
name: db-migrations
description: Change a production database schema or its data without downtime, lost data or a deploy you cannot roll back. Use whenever you write or review a migration (SQL, Django, Rails, Alembic, Prisma, Laravel, Knex, TypeORM, Flyway), add, rename or drop a column, table, index or constraint, backfill or fix data in bulk, or the user says "migrate", "alter table", "ubah skema". Skip it while nothing is deployed and no real data exists. Covers expand and contract, PostgreSQL and MySQL locks and their safe versions, timeouts, batched backfills and rollbacks.
---

# db-migrations

A migration runs against live data while the old version of the app is still serving traffic. That creates two ways to fail that never show up on a laptop with ten rows:

- **Locks.** Many `ALTER TABLE` forms take a lock that blocks every read or write on the table until they finish. On a table with 40 million rows that can be minutes of outage. Worse, an `ALTER` waiting for its lock makes every later query queue behind it.
- **Incompatibility.** During a deploy, old code and new code run at the same time against one schema, and a rollback brings old code back to the new schema. A migration that only fits the new code breaks one of them.

The rule that prevents both: **every migration must be safe for the code before it and the code after it, and must not hold a heavy lock for longer than a moment.**

**Size it to the stage.** All of this protects a deployed database and the code running against it. Find out whether one exists before applying any of it (deploy config, the README, or one question to the user):

- **Nothing deployed yet** (design, prototype, pre-launch, only developers' databases): there is no lock to hold and no old code to break. Write the plain one-step migration, or change the schema and rebuild local databases if nobody else has applied it. Skip sections 2 to 6, and say that you did and why.
- **Deployed, small tables**: old and new code still overlap during a deploy, so section 2 applies. The locks in section 3 rarely matter below a few hundred thousand rows; say the size you assumed.
- **Deployed, big or busy tables**: everything.

## 1. Read the setup first

- Engine and version (`SELECT version();`): PostgreSQL 11+ adds a column with a constant default without rewriting; PostgreSQL 12+ can use a validated `CHECK` to set `NOT NULL` without a scan; MySQL 8 has `ALGORITHM=INSTANT` for some changes.
- The migration tool and how it wraps migrations in transactions.
- When migrations run relative to the deploy (before new code, after, or by hand), and whether old code keeps running meanwhile.
- Table sizes and write rates for the tables you touch. Ask, or look: `SELECT relname, n_live_tup FROM pg_stat_user_tables ORDER BY 2 DESC;`. A rule that is irrelevant for 5,000 rows is critical for 50 million.

## 2. Expand, migrate, contract

Breaking changes are split across deploys so that each step is compatible with the code running next to it:

| Change | Safe sequence |
|---|---|
| Rename a column | 1. add the new column; 2. write to both; 3. backfill; 4. read from the new one; 5. stop writing the old one; 6. drop it (each step a deploy) |
| Add a required column | 1. add it nullable (or with a constant default); 2. code writes it; 3. backfill; 4. add `NOT NULL` the safe way (section 3) |
| Drop a column | 1. code stops reading and writing it (and the ORM stops selecting it: Rails `ignored_columns`, Django remove the field first); 2. drop it in a later deploy |
| Change a column's type | add a new column of the new type, then treat it as a rename |
| Split or move a table | the same, at table level: new table, dual write, backfill, switch reads, retire the old one |

Say in the plan which deploy each step belongs to. If the user wants it in one step anyway (small table, maintenance window, nothing else reads it), that is their call; state the risk once and do it.

## 3. Operations that lock, and what to do instead

PostgreSQL (MySQL notes and per-tool syntax in `references/by-tool.md`):

| Risky | Why | Instead |
|---|---|---|
| `CREATE INDEX` | blocks writes for the whole build | `CREATE INDEX CONCURRENTLY`, outside a transaction; if it fails, drop the `INVALID` index and retry |
| `ADD COLUMN ... DEFAULT now()` (any volatile default), or any default before PG 11 | rewrites the table | add without default, then set the default, then backfill |
| `ALTER COLUMN ... SET NOT NULL` | scans the table under an exclusive lock | `ADD CONSTRAINT c CHECK (col IS NOT NULL) NOT VALID;` then `VALIDATE CONSTRAINT c;` then `SET NOT NULL` (PG 12+ skips the scan) and drop the check |
| `ADD FOREIGN KEY` / `ADD CHECK` | validates every row under lock | add with `NOT VALID`, then `VALIDATE CONSTRAINT` in a separate statement |
| `ADD UNIQUE` / primary key | builds an index under lock | `CREATE UNIQUE INDEX CONCURRENTLY`, then `ADD CONSTRAINT ... UNIQUE USING INDEX` |
| `ALTER COLUMN ... TYPE` | usually rewrites the table and its indexes | new column (section 2); `varchar(n)` to a larger `n` or to `text` is safe |
| `RENAME` column or table, `DROP` column or table | instant, but breaks the code still using the old name | expand and contract |
| one `UPDATE` / `DELETE` over millions of rows | long transaction, locks rows, bloats, lags replicas | batched backfill (section 5) |

## 4. Timeouts on every schema change

Set a short lock timeout so a migration that cannot get its lock fails fast instead of queueing all traffic behind it, and retry it later:

```sql
SET lock_timeout = '5s';
SET statement_timeout = '15min';   -- or whatever the slowest step needs
```

Inside a migration that runs in a transaction, `SET LOCAL` keeps the setting to that transaction. Some tools set it for you (Rails `strong_migrations` can); otherwise put the statement first in the migration (a `RunSQL` in Django, `op.execute` in Alembic). Long-running transactions elsewhere (a stuck report, an open `psql` session) also block DDL: check `pg_stat_activity` before a big change.

## 5. Backfills and data fixes

Keep data changes out of schema migrations, and make them:

- **Batched** by primary key range (1,000 to 10,000 rows), each batch its own short transaction, with a short sleep if replicas lag.
- **Idempotent and resumable**: `WHERE new_col IS NULL` (or a progress marker), so a rerun after a crash does not redo or double-apply work.
- **Measured**: count the rows to change before; count what remains after; spot-check values.
- **Reversible** where possible: keep the old column until the new one is verified, or save the affected IDs and old values.

```sql
UPDATE orders SET total_idr = total
WHERE id >= :start AND id < :start + 5000 AND total_idr IS NULL;
```

Never copy production personal data to a laptop or staging database to test a backfill without masking it (UU PDP, GDPR).

## 6. Rollback

Write the down migration, or say plainly why it cannot exist ("dropping `legacy_notes` loses data; take a backup of the column first"). A rollback plan for a one-way step is "restore this backup", and someone has to have taken it. Run down then up once on a copy to prove the pair works.

## 7. Check before it runs

```bash
python3 <this skill's folder>/scripts/check_migration.py migrations/ --since origin/main   # only what this branch adds
python3 <this skill's folder>/scripts/check_migration.py migrations/0042_add_channel.sql --engine mysql
```

It flags the risky operations above in SQL files and in Django, Rails, Alembic, Laravel and Knex migrations, with the safe alternative. Check the migrations you are adding, not the whole history: old ones already ran. It reads text, so it can miss things and cannot know table sizes: a clean report is not proof of safety.

Then run the migration up, down and up again against a database with the real schema (and, for anything big, realistic row counts), run the app's tests against the migrated schema, and run the old version's tests too when the old code will run against it.

## 8. Report

Say what each migration does, which deploy it belongs to, how long it locks what (with the table size you assumed), how it rolls back, what you ran to check it, and anything that still needs a human: a backup to take, a window to schedule, a backfill to run and watch.
