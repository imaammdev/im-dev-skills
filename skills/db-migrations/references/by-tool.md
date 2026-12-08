# Safe migrations by tool and engine

Syntax for the safe patterns in SKILL.md section 3. Check the version the project uses; options move between releases. To see the SQL a migration will really run: Django `python manage.py sqlmigrate app 0042`, Rails `rails db:migrate:status` plus the `structure.sql` diff, Alembic `alembic upgrade head --sql`, Prisma the generated `migration.sql`, Laravel `php artisan migrate --pretend`.

## Statements that cannot run in a transaction

`CREATE INDEX CONCURRENTLY`, `DROP INDEX CONCURRENTLY`, `REINDEX CONCURRENTLY` and `ALTER TYPE ... ADD VALUE` (before PG 12) fail inside a transaction block. Also: several statements sent as **one** query string run as an implicit transaction in PostgreSQL, so a SQL file with `CREATE INDEX CONCURRENTLY` plus anything else can fail when the tool sends the file in one call. Put each concurrent index in its own migration, alone.

| Tool | Turn off the transaction for one migration |
|---|---|
| Django | `class Migration(migrations.Migration): atomic = False`, with `AddIndexConcurrently` / `RemoveIndexConcurrently` from `django.contrib.postgres.operations` |
| Rails | `disable_ddl_transaction!` in the migration, then `add_index :orders, :channel, algorithm: :concurrently` |
| Alembic | `with op.get_context().autocommit_block(): op.create_index("ix_orders_channel", "orders", ["channel"], postgresql_concurrently=True)` |
| Laravel | `public $withinTransaction = false;` on the migration class, then `DB::statement('CREATE INDEX CONCURRENTLY ...')` |
| Knex | `exports.config = { transaction: false };` then `knex.raw('CREATE INDEX CONCURRENTLY ...')` |
| TypeORM | `transaction = false` on the migration class (or run with `--transaction each`) |
| Prisma | create with `prisma migrate dev --create-only`, edit the SQL by hand, keep the concurrent statement alone in its file, and check how your Prisma version wraps migration files |
| golang-migrate | files run as written; keep the concurrent statement alone in its file |
| Flyway | a script config file `V7__index.sql.conf` with `executeInTransaction=false` |

## NOT NULL on an existing column (PostgreSQL 12+)

```sql
-- migration 1 (fast: no scan, brief lock)
ALTER TABLE orders ADD CONSTRAINT orders_channel_not_null CHECK (channel IS NOT NULL) NOT VALID;
-- migration 2 (scans, but allows reads and writes meanwhile)
ALTER TABLE orders VALIDATE CONSTRAINT orders_channel_not_null;
-- migration 3 (uses the valid check, no scan)
ALTER TABLE orders ALTER COLUMN channel SET NOT NULL;
ALTER TABLE orders DROP CONSTRAINT orders_channel_not_null;
```

Rails 6.1+: `add_check_constraint :orders, "channel IS NOT NULL", name: "orders_channel_not_null", validate: false`, then `validate_check_constraint`, then `change_column_null :orders, :channel, false`. Django has no built-in for this; use `RunSQL` with the statements above and `state_operations` so the model state matches.

## Foreign keys and checks

```sql
ALTER TABLE order_items ADD CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders (id) NOT VALID;
ALTER TABLE order_items VALIDATE CONSTRAINT fk_items_order;   -- separate migration
```

Rails: `add_foreign_key :order_items, :orders, validate: false` then `validate_foreign_key :order_items, :orders`. Alembic and Django: `op.execute` / `RunSQL` with the SQL above.

## Removing a column the ORM knows about

- Django: deploy 1 removes the field from the model with `SeparateDatabaseAndState` (state only, column stays); deploy 2 drops the column.
- Rails: deploy 1 adds `self.ignored_columns += ["legacy_notes"]`; deploy 2 runs `remove_column`.
- Prisma, TypeORM, Sequelize: remove the field from the model and deploy before the migration that drops it.

## Defaults

- PostgreSQL 11+: `ADD COLUMN status text NOT NULL DEFAULT 'new'` is fast for a **constant** default. A volatile default (`now()`, `gen_random_uuid()`, `random()`) rewrites the table: add the column without it, `ALTER ... SET DEFAULT`, then backfill old rows.
- Django before 5.0 adds the default at migration time and then drops it from the database; `db_default` (5.0+) keeps it in the database.

## MySQL (InnoDB)

- Ask for the algorithm and lock you expect, so MySQL errors instead of silently copying the table: `ALTER TABLE orders ADD COLUMN channel VARCHAR(20) NULL, ALGORITHM=INSTANT;` (8.0.12+, more cases in 8.0.29+), `ADD INDEX ix_channel (channel), ALGORITHM=INPLACE, LOCK=NONE`.
- Column type changes and many primary key changes copy the table: for big tables use `gh-ost` or `pt-online-schema-change`.
- DDL waits for a metadata lock behind any open transaction on the table, and everything after it waits too: `SET SESSION lock_wait_timeout = 5;` before the `ALTER`, and check `SHOW PROCESSLIST` for long transactions.
- DDL is not transactional: a migration with three `ALTER`s that fails on the second leaves the first applied. One DDL statement per migration.

## SQLite

`ALTER TABLE` supports add column, rename column and (3.35+) drop column. Anything else needs the table rebuild pattern (create new table, copy, drop, rename) inside a transaction with foreign keys off; ORMs like Alembic (`batch_alter_table`) and Django do this for you. Tables are usually small; the risk is the copy step losing constraints or triggers, so compare `.schema` before and after.

## Backfill loop (PostgreSQL, plain SQL driver)

```python
start, step = 0, 5000
max_id = db.scalar("SELECT max(id) FROM orders")
while start <= max_id:
    with db.transaction():
        db.execute("UPDATE orders SET total_idr = total WHERE id >= %s AND id < %s AND total_idr IS NULL",
                   (start, start + step))
    start += step
    time.sleep(0.05)   # give replicas and other traffic room
remaining = db.scalar("SELECT count(*) FROM orders WHERE total_idr IS NULL")
```

Log progress (last id, rows changed) so a stopped run can resume from where it was.
