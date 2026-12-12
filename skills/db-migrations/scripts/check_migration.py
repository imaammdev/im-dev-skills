#!/usr/bin/env python3
"""Flag migration steps that lock big tables, break running code, or cannot be rolled back.

Reads SQL files, SQL inside strings (RunSQL, op.execute, DB::statement, knex.raw, execute "..."),
and the common calls of Django, Rails, Alembic, Laravel and Knex migrations. Each finding has a
severity, the line, why it is risky, and the safe alternative (details in references/by-tool.md).

  high    locks a table for the length of a scan or rewrite, or breaks code that is still running
  medium  safe only under conditions the script cannot see (table size, deploy order, a backup)
  low     a habit worth having (lock timeout, explicit MySQL algorithm)

It reads text: it does not know table sizes, and a clean report is not proof that a migration is
safe. Indexes and constraints on a table created in the same file are not flagged (it is empty).

Usage:
    check_migration.py migrations/                     # every migration-looking file under it
    check_migration.py db/migrate/20261201_add_channel.rb app/migrations/0042_x.py
    check_migration.py migrations/ --engine mysql --json
    check_migration.py migrations/ --since origin/main   # only migrations added or changed since then
Exit code 1 when a high finding exists (use --warn-only to always exit 0).
"""
import argparse
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", "dist", "build", "target",
             ".worktrees", ".claude", "site-packages"}
CODE_EXT = {".py", ".rb", ".php", ".js", ".ts", ".mjs", ".cjs"}
MIGRATION_PATH = re.compile(r"migrat|alembic|db/migrate|schema|changelog|flyway|liquibase", re.I)
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


class Report:
    def __init__(self):
        self.items = []

    def add(self, path, line, sev, code, msg, fix):
        self.items.append({"path": path, "line": line, "severity": sev, "code": code, "message": msg, "fix": fix})


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def strip_sql_comments(sql):
    sql = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), sql, flags=re.S)
    return re.sub(r"--[^\n]*", lambda m: " " * len(m.group(0)), sql)


def statements(sql):
    """Yield (offset, statement) split on semicolons outside quotes."""
    out, start, quote = [], 0, None
    i = 0
    while i < len(sql):
        c = sql[i]
        if quote:
            if c == quote:
                quote = None
        elif c in ("'", '"'):
            quote = c
        elif c == "$" and re.match(r"\$\w*\$", sql[i:]):
            tag = re.match(r"\$\w*\$", sql[i:]).group(0)
            end = sql.find(tag, i + len(tag))
            i = len(sql) if end < 0 else end + len(tag)
            continue
        elif c == ";":
            out.append((start, sql[start:i]))
            start = i + 1
        i += 1
    if sql[start:].strip():
        out.append((start, sql[start:]))
    return [(o + len(s) - len(s.lstrip()), s.strip()) for o, s in out if s.strip()]


def created_tables(text):
    names = set()
    for rx in (r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"`]?(?:\w+\.)?[\"`]?(\w+)",
               r"create_table\s*\(?\s*[:\"'](\w+)", r"Schema::create\(\s*['\"](\w+)",
               r"op\.create_table\(\s*['\"](\w+)", r"createTable\(\s*['\"](\w+)",
               r"CreateModel\(\s*name\s*=\s*['\"](\w+)"):
        names.update(n.lower() for n in re.findall(rx, text, re.I))
    return names


def check_sql(sql, path, base_line, rep, engine, new_tables, whole_file_sql):
    clean = strip_sql_comments(sql)
    stmts = statements(clean)
    has_begin = re.search(r"^\s*(BEGIN|START\s+TRANSACTION)\b", clean, re.I | re.M)
    for off, st in stmts:
        ln = base_line + line_of(clean, off) - 1
        up = re.sub(r"\s+", " ", st).upper()
        table_m = re.search(r"\b(?:ALTER TABLE|ON|INTO|UPDATE|FROM)\s+(?:ONLY\s+)?(?:IF EXISTS\s+)?[\"`]?(?:\w+\.)?[\"`]?(\w+)",
                            up)
        table = table_m.group(1).lower() if table_m else ""
        is_new = table in new_tables

        if engine == "postgres":
            if re.match(r"CREATE (UNIQUE )?INDEX", up) and "CONCURRENTLY" not in up and not is_new:
                rep.add(path, ln, "high", "index-locks-writes",
                        "CREATE INDEX blocks writes to the table until the build finishes.",
                        "CREATE INDEX CONCURRENTLY, alone in its own migration, outside a transaction.")
            if "CONCURRENTLY" in up and (has_begin or (whole_file_sql and len(stmts) > 1)):
                rep.add(path, ln, "high", "concurrently-in-transaction",
                        "CONCURRENTLY cannot run in a transaction; several statements sent as one query also "
                        "run as one implicit transaction.",
                        "Put this statement alone in its own migration file with the tool's transaction turned off.")
            if re.match(r"(DROP INDEX|REINDEX)", up) and "CONCURRENTLY" not in up:
                rep.add(path, ln, "medium", "index-op-locks",
                        "DROP INDEX / REINDEX without CONCURRENTLY locks the table.",
                        "Use DROP INDEX CONCURRENTLY / REINDEX INDEX CONCURRENTLY (PG 12+).")
            for m in re.finditer(r"ADD (?:CONSTRAINT \S+ )?(FOREIGN KEY|CHECK)\b", up):
                if "NOT VALID" not in up and not is_new:
                    rep.add(path, ln, "high", "constraint-validates-under-lock",
                            f"Adding a {m.group(1)} constraint checks every row while holding a lock.",
                            "Add it with NOT VALID, then VALIDATE CONSTRAINT in a separate migration.")
            if re.search(r"ADD (?:CONSTRAINT \S+ )?(UNIQUE|PRIMARY KEY)\b", up) and "USING INDEX" not in up \
                    and not is_new:
                rep.add(path, ln, "high", "unique-builds-index-under-lock",
                        "Adding UNIQUE / PRIMARY KEY builds an index while blocking writes.",
                        "CREATE UNIQUE INDEX CONCURRENTLY first, then ADD CONSTRAINT ... USING INDEX.")
            if re.search(r"ALTER COLUMN \S+ SET NOT NULL", up):
                sev = "low" if re.search(r"VALIDATE CONSTRAINT|IS NOT NULL\) NOT VALID", whole_file_sql or "", re.I) \
                    else "medium" if not is_new else None
                if sev:
                    rep.add(path, ln, sev, "set-not-null-scans",
                            "SET NOT NULL scans the whole table under an exclusive lock unless a validated "
                            "CHECK (col IS NOT NULL) already exists (PG 12+).",
                            "CHECK (col IS NOT NULL) NOT VALID; VALIDATE CONSTRAINT; then SET NOT NULL; drop the check.")
            if re.search(r"ALTER COLUMN \S+ (SET DATA )?TYPE ", up):
                rep.add(path, ln, "high", "type-change-rewrites",
                        "Changing a column type usually rewrites the table and its indexes under an exclusive lock "
                        "(widening varchar or varchar to text is the safe exception).",
                        "Add a new column of the new type, backfill, switch reads, drop the old one (expand/contract).")
        if engine == "mysql":
            if up.startswith("ALTER TABLE") and "ALGORITHM=" not in up.replace(" ", ""):
                rep.add(path, ln, "low", "mysql-algorithm-unstated",
                        "Without ALGORITHM/LOCK, MySQL may silently fall back to copying the table.",
                        "State ALGORITHM=INSTANT or ALGORITHM=INPLACE, LOCK=NONE so it errors instead of copying.")
            if re.search(r"\b(MODIFY|CHANGE) (COLUMN )?\S+", up) and up.startswith("ALTER TABLE"):
                rep.add(path, ln, "high", "mysql-column-change-copies",
                        "MODIFY / CHANGE COLUMN usually copies the whole table.",
                        "For big tables use gh-ost or pt-online-schema-change, or a new column (expand/contract).")
            if re.match(r"CREATE (UNIQUE )?INDEX", up) and "ALGORITHM" not in up and not is_new:
                rep.add(path, ln, "medium", "mysql-index-algorithm",
                        "State the algorithm so an index build that would lock fails instead.",
                        "ALTER TABLE t ADD INDEX ix (col), ALGORITHM=INPLACE, LOCK=NONE.")

        add_col = re.search(r"ADD (COLUMN )?(?!CONSTRAINT|INDEX|UNIQUE|PRIMARY|FOREIGN|CHECK)(\S+) (.*)", up)
        if up.startswith("ALTER TABLE") and add_col and not is_new:
            rest = add_col.group(3)
            if re.search(r"DEFAULT (NOW\(|CURRENT_TIMESTAMP|CLOCK_TIMESTAMP|GEN_RANDOM_UUID|UUID_GENERATE|RANDOM\(|UUID\()",
                         rest):
                rep.add(path, ln, "high", "volatile-default-rewrites",
                        "A column with a volatile default (now(), random(), a generated uuid) rewrites every row.",
                        "Add the column without a default, ALTER ... SET DEFAULT, then backfill old rows in batches.")
            if "NOT NULL" in rest and "DEFAULT" not in rest:
                rep.add(path, ln, "high", "not-null-without-default",
                        "NOT NULL without a default fails on a table that has rows, or forces a full rewrite.",
                        "Add it nullable (or with a constant default), backfill, then add NOT NULL the safe way.")
            if "REFERENCES" in rest and "NOT VALID" not in up:
                rep.add(path, ln, "medium", "inline-foreign-key",
                        "An inline REFERENCES takes a lock on both tables while it is added.",
                        "Add the column first, then the foreign key with NOT VALID and VALIDATE separately.")
        if re.search(r"RENAME (COLUMN |TO )", up) or re.match(r"ALTER TABLE \S+ RENAME ", up):
            rep.add(path, ln, "high", "rename-breaks-running-code",
                    "A rename is instant, but code still using the old name fails during the deploy and after a rollback.",
                    "Expand/contract: add the new name, write both, backfill, switch reads, drop the old one later.")
        if re.search(r"DROP COLUMN", up) or re.match(r"DROP TABLE", up):
            rep.add(path, ln, "medium", "drop-is-one-way",
                    "Dropping loses data and breaks any code (or ORM) still selecting it.",
                    "Deploy code that no longer uses it first; take a backup; say the down migration cannot restore data.")
        if re.match(r"TRUNCATE", up) or re.match(r"(VACUUM FULL|CLUSTER)\b", up):
            rep.add(path, ln, "high", "table-wide-lock",
                    "This takes an exclusive lock on the whole table (and TRUNCATE deletes everything).",
                    "Avoid in a deploy migration; schedule it, or use pg_repack for bloat.")
        if re.match(r"(UPDATE|DELETE)\b", up):
            no_where = " WHERE " not in f" {up} "
            rep.add(path, ln, "high" if no_where else "medium", "bulk-data-change",
                    ("Changes every row in one transaction" if no_where else "Data change inside a schema migration")
                    + ": long locks, bloat and replica lag on a big table.",
                    "Backfill in primary-key batches in a separate, resumable job (WHERE new_col IS NULL).")

    if engine == "postgres" and whole_file_sql is not None and re.search(r"\bALTER\s+TABLE\b", clean, re.I) \
            and not re.search(r"lock_timeout", clean, re.I):
        rep.add(path, base_line, "low", "no-lock-timeout",
                "No lock_timeout: if the ALTER waits for its lock, every query on the table queues behind it.",
                "Start with SET lock_timeout = '5s'; (SET LOCAL inside a transaction) and retry on timeout.")
    if engine == "mysql" and whole_file_sql is not None and re.search(r"\bALTER\s+TABLE\b", clean, re.I) \
            and not re.search(r"lock_wait_timeout", clean, re.I):
        rep.add(path, base_line, "low", "no-lock-timeout",
                "No lock_wait_timeout: a DDL waiting on a metadata lock blocks every later query on the table.",
                "SET SESSION lock_wait_timeout = 5; before the ALTER.")


def call_blocks(text, rx):
    """Yield (pos, full call text) for each match of rx, extended to its balanced closing paren or line end."""
    for m in re.finditer(rx, text):
        i, depth = m.end(), 1 if text[m.end() - 1] == "(" else 0
        if depth == 0:
            end = text.find("\n", i)
            yield m.start(), text[m.start(): end if end >= 0 else len(text)]
            continue
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        yield m.start(), text[m.start():i]


SQL_STRING = re.compile(r'"""(.*?)"""|\'\'\'(.*?)\'\'\'|`([^`]*)`|"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'', re.S)
SQL_SHAPE = re.compile(r"\b(ALTER\s+TABLE|CREATE\s+(UNIQUE\s+)?INDEX|DROP\s+(INDEX|TABLE)|UPDATE\s+\w+\s+SET|"
                       r"DELETE\s+FROM|TRUNCATE|REINDEX)\b", re.I)


def check_code(text, path, rep, engine):
    new = created_tables(text)
    ext = os.path.splitext(path)[1]
    flag = lambda pos, sev, code, msg, fix: rep.add(path, line_of(text, pos), sev, code, msg, fix)

    for m in SQL_STRING.finditer(text):
        s = next(g for g in m.groups() if g is not None) if any(m.groups()) else ""
        if SQL_SHAPE.search(s):
            check_sql(s, path, line_of(text, m.start()), rep, engine, new, None)

    if ext == ".py" and "migrations." in text:  # Django
        atomic_off = re.search(r"atomic\s*=\s*False", text)
        for pos, blk in call_blocks(text, r"migrations\.AddField\("):
            if "null=True" not in blk and not re.search(r"\b(db_)?default\s*=", blk) \
                    and not re.search(r"ManyToMany", blk):
                flag(pos, "high", "django-required-field",
                     "AddField without null=True or a default: fails on existing rows or rewrites the table.",
                     "Add it with null=True (or db_default on Django 5+), backfill, then make it required.")
            if re.search(r"ForeignKey|OneToOne", blk) and not atomic_off:
                flag(pos, "medium", "django-fk-index",
                     "A ForeignKey field also creates a constraint and an index without CONCURRENTLY.",
                     "db_index=False and db_constraint=False here, then AddIndexConcurrently and a NOT VALID "
                     "constraint (RunSQL) in later migrations.")
        for pos, _ in call_blocks(text, r"migrations\.AddIndex\("):
            flag(pos, "high", "django-index-locks-writes", "AddIndex builds the index while blocking writes.",
                 "AddIndexConcurrently (django.contrib.postgres.operations) with atomic = False.")
        for pos, _ in call_blocks(text, r"AddIndexConcurrently\("):
            if not atomic_off:
                flag(pos, "high", "django-concurrently-atomic",
                     "AddIndexConcurrently fails inside a transaction.", "Set atomic = False on this Migration class.")
        for pos, blk in call_blocks(text, r"migrations\.AddConstraint\("):
            if "UniqueConstraint" in blk or "CheckConstraint" in blk:
                flag(pos, "high", "django-constraint-locks",
                     "AddConstraint validates (and for unique, indexes) the whole table under lock.",
                     "RunSQL: CREATE UNIQUE INDEX CONCURRENTLY + USING INDEX, or CHECK ... NOT VALID + VALIDATE, "
                     "with state_operations.")
        for pos, _ in call_blocks(text, r"migrations\.AlterField\("):
            flag(pos, "medium", "django-alter-field",
                 "AlterField can rewrite the table (type change) or scan it (null=False). Check `sqlmigrate`.",
                 "For type changes use a new field; for NOT NULL use the CHECK NOT VALID sequence.")
        for pos, _ in call_blocks(text, r"migrations\.Rename(Field|Model)\("):
            flag(pos, "high", "rename-breaks-running-code",
                 "Rename breaks the code still running with the old name during the deploy.",
                 "Expand/contract, or db_column / db_table to keep the database name while renaming in code.")
        for pos, _ in call_blocks(text, r"migrations\.(RemoveField|DeleteModel)\("):
            flag(pos, "medium", "drop-is-one-way", "Dropping loses data; code that still reads it breaks.",
                 "SeparateDatabaseAndState: remove from state first, drop the column in a later deploy.")
        for pos, _ in call_blocks(text, r"migrations\.RunPython\("):
            flag(pos, "medium", "bulk-data-change", "Data migration inside a schema migration runs in one transaction.",
                 "Batch it (iterator + bulk_update in chunks), make it resumable, or run it as a separate command.")

    if ext == ".py" and re.search(r"\bop\.\w+\(", text):  # Alembic
        autocommit = "autocommit_block" in text
        for pos, blk in call_blocks(text, r"op\.create_index\("):
            tbl = re.search(r"create_index\(\s*[^,]+,\s*['\"](\w+)", blk)
            if tbl and tbl.group(1).lower() in new:
                continue
            if "postgresql_concurrently=True" not in blk:
                flag(pos, "high", "index-locks-writes", "create_index blocks writes during the build.",
                     "postgresql_concurrently=True inside `with op.get_context().autocommit_block():`.")
            elif not autocommit:
                flag(pos, "high", "concurrently-in-transaction", "A concurrent index fails inside the migration's transaction.",
                     "Wrap it in `with op.get_context().autocommit_block():`.")
        for pos, blk in call_blocks(text, r"op\.add_column\("):
            if "nullable=False" in blk and "server_default" not in blk:
                flag(pos, "high", "not-null-without-default",
                     "add_column(nullable=False) without server_default fails on existing rows.",
                     "Add it nullable, backfill, then make it NOT NULL with the CHECK NOT VALID sequence.")
        for pos, blk in call_blocks(text, r"op\.alter_column\("):
            if "new_column_name" in blk:
                flag(pos, "high", "rename-breaks-running-code", "Renaming breaks code still using the old name.",
                     "Expand/contract.")
            if "type_=" in blk:
                flag(pos, "high", "type-change-rewrites", "Type change usually rewrites the table.",
                     "New column of the new type, backfill, switch, drop.")
            if "nullable=False" in blk:
                flag(pos, "medium", "set-not-null-scans", "nullable=False scans the table under lock.",
                     "CHECK (col IS NOT NULL) NOT VALID, VALIDATE, then nullable=False (PG 12+).")
        for pos, blk in call_blocks(text, r"op\.create_(foreign_key|check_constraint|unique_constraint)\("):
            if "not_valid" not in blk:
                flag(pos, "high", "constraint-validates-under-lock", "The constraint is validated under lock.",
                     "op.execute(... NOT VALID) then VALIDATE CONSTRAINT separately; unique via a concurrent index.")
        for pos, _ in call_blocks(text, r"op\.drop_(column|table)\("):
            flag(pos, "medium", "drop-is-one-way", "Dropping loses data; code still reading it breaks.",
                 "Stop using it in code first; back it up; the downgrade cannot restore data.")

    if ext == ".rb":  # Rails
        no_tx = "disable_ddl_transaction!" in text
        for pos, line in call_blocks(text, r"\badd_index\b"):
            tbl = re.search(r"add_index\s*\(?\s*:(\w+)", line)
            if tbl and tbl.group(1).lower() in new:
                continue
            if "algorithm: :concurrently" not in line:
                flag(pos, "high", "index-locks-writes", "add_index blocks writes during the build.",
                     "algorithm: :concurrently, with disable_ddl_transaction! in the migration.")
            elif not no_tx:
                flag(pos, "high", "concurrently-in-transaction", "A concurrent index fails inside a transaction.",
                     "Add disable_ddl_transaction! to this migration.")
        for pos, line in call_blocks(text, r"\badd_(foreign_key|check_constraint)\b"):
            if "validate: false" not in line:
                flag(pos, "high", "constraint-validates-under-lock", "The constraint checks every row under lock.",
                     "validate: false here, then validate_foreign_key / validate_check_constraint separately.")
        for pos, line in call_blocks(text, r"\badd_column\b"):
            if "null: false" in line and "default:" not in line:
                flag(pos, "high", "not-null-without-default", "null: false without a default fails on existing rows.",
                     "Add it nullable, backfill, then change_column_null after a validated check constraint.")
        for pos, _ in call_blocks(text, r"\bchange_column\b(?!_)"):
            flag(pos, "high", "type-change-rewrites", "change_column usually rewrites the table.",
                 "New column, backfill, switch, drop.")
        for pos, line in call_blocks(text, r"\bchange_column_null\b"):
            if "false" in line:
                flag(pos, "medium", "set-not-null-scans", "Scans the table under lock unless a validated check exists.",
                     "add_check_constraint ... validate: false; validate_check_constraint; then change_column_null.")
        for pos, _ in call_blocks(text, r"\brename_(column|table)\b"):
            flag(pos, "high", "rename-breaks-running-code", "Breaks the code still running with the old name.",
                 "Expand/contract; for columns, alias_attribute can help during the switch.")
        for pos, _ in call_blocks(text, r"\b(remove_column|drop_table)\b"):
            flag(pos, "medium", "drop-is-one-way", "Dropping loses data; models still selecting it break.",
                 "self.ignored_columns += [...] in a deploy first; drop later; back it up.")
        for pos, _ in call_blocks(text, r"\.(update_all|delete_all)\b"):
            flag(pos, "medium", "bulk-data-change", "Bulk data change inside a migration.",
                 "in_batches(of: 5000) in a separate, resumable task.")

    if ext == ".php":  # Laravel
        for pos, blk in call_blocks(text, r"Schema::table\("):
            for m in re.finditer(r"->(index|unique|primary|foreign)\(", blk):
                flag(pos + m.start(), "high", "index-locks-writes",
                     f"->{m.group(1)}() on an existing table builds an index or constraint under lock.",
                     "DB::statement('CREATE INDEX CONCURRENTLY ...') with public $withinTransaction = false; "
                     "constraints with NOT VALID + VALIDATE.")
            for m in re.finditer(r"->renameColumn\(", blk):
                flag(pos + m.start(), "high", "rename-breaks-running-code", "Breaks code using the old name.",
                     "Expand/contract.")
            for m in re.finditer(r"->change\(\)", blk):
                flag(pos + m.start(), "high", "type-change-rewrites", "->change() can rewrite the table.",
                     "New column, backfill, switch, drop.")
            for m in re.finditer(r"->dropColumn\(", blk):
                flag(pos + m.start(), "medium", "drop-is-one-way", "Dropping loses data.",
                     "Stop using it in code first; back it up.")

    if ext in (".js", ".ts", ".mjs", ".cjs") and re.search(r"knex|alterTable|\.table\(", text):  # Knex
        no_tx = re.search(r"transaction\s*:\s*false", text)
        for pos, blk in call_blocks(text, r"\.(alterTable|table)\("):
            for m in re.finditer(r"\.(index|unique|primary|foreign)\(", blk):
                flag(pos + m.start(), "high", "index-locks-writes",
                     f".{m.group(1)}() on an existing table builds an index or constraint under lock.",
                     "knex.raw('CREATE INDEX CONCURRENTLY ...') with exports.config = { transaction: false }.")
            for m in re.finditer(r"\.renameColumn\(", blk):
                flag(pos + m.start(), "high", "rename-breaks-running-code", "Breaks code using the old name.",
                     "Expand/contract.")
            for m in re.finditer(r"\.alter\(\)", blk):
                flag(pos + m.start(), "high", "type-change-rewrites", ".alter() can rewrite the table.",
                     "New column, backfill, switch, drop.")
        if re.search(r"CONCURRENTLY", text, re.I) and not no_tx:
            m = re.search(r"CONCURRENTLY", text, re.I)
            flag(m.start(), "high", "concurrently-in-transaction", "CONCURRENTLY fails inside the migration's transaction.",
                 "exports.config = { transaction: false };")


def files_from(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, names in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for n in sorted(names):
                full = os.path.join(root, n)
                ext = os.path.splitext(n)[1]
                if ext == ".sql" or (ext in CODE_EXT and MIGRATION_PATH.search(full)):
                    yield full


def changed_since(ref, where):
    """Real paths of files added or changed since ref, including uncommitted and untracked ones."""
    cwd = where if os.path.isdir(where) else (os.path.dirname(where) or ".")
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True)
    if top.returncode != 0:
        print("--since needs a git repository: " + top.stderr.strip(), file=sys.stderr)
        sys.exit(2)
    root = top.stdout.strip()
    diff = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", ref], cwd=root,
                          capture_output=True, text=True)
    if diff.returncode != 0:
        print(f"--since {ref}: " + diff.stderr.strip().splitlines()[0], file=sys.stderr)
        sys.exit(2)
    new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=root, capture_output=True, text=True)
    names = diff.stdout.splitlines() + new.stdout.splitlines()
    return {os.path.realpath(os.path.join(root, n)) for n in names if n}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="migration files or folders")
    ap.add_argument("--engine", choices=["postgres", "mysql", "sqlite"], default="postgres")
    ap.add_argument("--since", metavar="REF",
                    help="only migrations added or changed since this git ref (plus uncommitted and untracked ones), "
                         "e.g. --since origin/main: skips the old migrations that already ran")
    ap.add_argument("--max", type=int, default=10, help="locations listed per kind of finding (default 10; 0 = all)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--warn-only", action="store_true", help="exit 0 even with high findings")
    a = ap.parse_args()

    only = changed_since(a.since, a.paths[0]) if a.since else None
    rep, scanned = Report(), 0
    for path in files_from(a.paths):
        if only is not None and os.path.realpath(path) not in only:
            continue
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            print(f"skip {path}: {exc}", file=sys.stderr)
            continue
        scanned += 1
        if path.endswith(".sql"):
            if re.search(r"(^|[._-])down([._-]|$)|rollback|undo", os.path.basename(path), re.I):
                continue  # down migrations drop what the up added; reviewing them is a human job
            check_sql(text, path, 1, rep, a.engine, created_tables(text), text)
        else:
            check_code(text, path, rep, a.engine)

    seen, items = set(), []
    for it in sorted(rep.items, key=lambda i: (i["path"], i["line"], SEVERITY_ORDER[i["severity"]])):
        key = (it["path"], it["line"], it["code"])
        if key not in seen:
            seen.add(key)
            items.append(it)
    counts = {s: sum(1 for i in items if i["severity"] == s) for s in SEVERITY_ORDER}

    if a.json:
        print(json.dumps({"scanned": scanned, "engine": a.engine, "counts": counts, "findings": items}, indent=2))
    else:
        if not scanned:
            print("No migration files found (looked for *.sql, and code files under a migrations-like path).")
        print(f"{scanned} file{'' if scanned == 1 else 's'}" + (f" changed since {a.since}" if a.since else "")
              + f", engine {a.engine}: {counts['high']} high, {counts['medium']} medium, "
              f"{counts['low']} low. Text checks only: table sizes and deploy order still need a human.")
        if scanned > 20 and not a.since:
            print("This includes migrations that already ran. To check only new ones, pass the files or --since origin/main.")
        # One block per kind of finding: the explanation once, then where it occurs.
        groups = {}
        for it in items:
            groups.setdefault((SEVERITY_ORDER[it["severity"]], it["code"], it["message"], it["fix"]), []).append(it)
        for (_, code, message, fix), its in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]), kv[0][1])):
            print(f"\n{its[0]['severity'].upper():<6} {code}" + (f"  ({len(its)} places)" if len(its) > 1 else "")
                  + f"\n    {message}\n    fix: {fix}")
            shown = its if a.max <= 0 else its[:a.max]
            for it in shown:
                print(f"    {it['path']}:{it['line']}")
            if len(its) > len(shown):
                print(f"    ... {len(its) - len(shown)} more (--max 0 for all, --json for machine output)")
    sys.exit(1 if counts["high"] and not a.warn_only else 0)


if __name__ == "__main__":
    main()
