"""Regression tests for the scripts the skills ship.

Each test feeds a script a small input with a known problem and checks that the script reports it
(and stays quiet on the clean version). They guard the behaviour the SKILL.md files promise.

    python3 -m unittest discover -s tests -v

Standard library only. The browser test is skipped when Playwright or Chromium is missing.
"""
import glob
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.com",
               GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.com",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)


def script(skill, name):
    return os.path.join(SKILLS, skill, "scripts", name)


def run(skill, name, *args, cwd=None, stdin=None, timeout=120):
    p = subprocess.run([sys.executable, script(skill, name)] + [str(a) for a in args], cwd=cwd, input=stdin,
                       capture_output=True, text=True, timeout=timeout, env=GIT_ENV)
    return p.returncode, p.stdout + p.stderr


def git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, env=GIT_ENV)
    if p.returncode != 0:
        raise AssertionError("git %s: %s" % (" ".join(args), p.stderr))
    return p.stdout.strip()


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def repo(self, files, message="base"):
        git(self.dir, "init", "-q", "-b", "main")
        for rel, text in files.items():
            write(self.dir, rel, text)
        git(self.dir, "add", "-A")
        git(self.dir, "commit", "-q", "-m", message)


class EveryScript(unittest.TestCase):
    def test_help_exits_zero(self):
        for path in sorted(glob.glob(os.path.join(SKILLS, "*", "scripts", "*.py"))):
            with self.subTest(script=os.path.relpath(path, ROOT)):
                p = subprocess.run([sys.executable, path, "--help"], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertIn("sage", p.stdout)

    def test_collection_is_valid(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_skills.py"), "--quiet"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_validator_rejects_a_claude_code_command_name(self):
        spec = importlib.util.spec_from_file_location("check_skills", os.path.join(ROOT, "tools", "check_skills.py"))
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        with tempfile.TemporaryDirectory() as tmp:
            for name, clashes in (("simplify", True), ("review", True), ("diff-review", False)):
                write(tmp, name + "/SKILL.md", "---\nname: %s\ndescription: Use when testing.\n---\n" % name)
                problems = checker.check_skill(os.path.join(tmp, name), "", "")[3]
                found = any("Claude Code's /" + name in line for line in problems)
                self.assertEqual(found, clashes, (name, problems))


class CommentHygiene(Base):
    SOURCE = ("import os\n"
              "# ====== HELPERS ======\n"
              "# Updated to use the new client\n"
              "client = make()\n"
              "# Update the device info.\n"
              "refresh()\n"
              "# We need to hold the lock here: the cache is shared between workers.\n"
              "lock()\n"
              "# Step 1: Now we loop over the users\n"
              "TIMEOUT = 30  # gateway drops idle sockets at 35s\n"
              "def f(users):\n"
              "    # loop over users\n"
              "    for user in users:\n"
              "        print(user)\n")

    def test_flags_noise_and_keeps_reasons(self):
        path = write(self.dir, "a.py", self.SOURCE)
        rc, out = run("comment-hygiene", "scan_comments.py", path, "--json")
        hits = {h["line"]: h["kinds"] for h in json.loads(out)["hits"]}
        self.assertIn("banner", hits[2])
        self.assertIn("changelog", hits[3], "the line after a divider is its own comment")
        self.assertNotIn(5, hits, "an imperative description is not a changelog note")
        self.assertNotIn(7, hits, "'we need to ... because' is a reason, not narration")
        self.assertIn("narration", hits[9])
        self.assertNotIn(10, hits)
        self.assertIn("restates-code", hits[12])

    def test_summary_comes_first_and_output_is_capped(self):
        path = write(self.dir, "b.py", "".join("# ====== S%d ======\nx%d = 1\n" % (i, i) for i in range(30)))
        rc, out = run("comment-hygiene", "scan_comments.py", path, "--max", 5)
        lines = out.strip().splitlines()
        self.assertTrue(lines[0].startswith("30 of 30 comment lines flagged"), lines[0])
        self.assertIn("25 more not shown", out)
        self.assertLess(len(lines), 12)

    def test_guard_tells_comment_edits_from_code_edits(self):
        old = write(self.dir, "old.py", "x = 1  # set x\ny = 2\n")
        same = write(self.dir, "same.py", "x = 1\ny = 2  # the gateway needs 2\n")
        changed = write(self.dir, "changed.py", "x = 1\ny = 3\n")
        self.assertEqual(run("comment-hygiene", "check_only_comments.py", old, same)[0], 0)
        rc, out = run("comment-hygiene", "check_only_comments.py", old, changed)
        self.assertEqual(rc, 1, out)


class Observability(Base):
    def test_secret_in_log_is_high_and_listed_first(self):
        write(self.dir, "app/auth.py", "import logging\nlog = logging.getLogger()\n"
                                       "def login(email, password):\n"
                                       "    log.info('login %s %s', email, password)\n"
                                       "    try:\n        pass\n    except Exception:\n        pass\n")
        rc, out = run("observability", "scan_logs.py", self.dir)
        self.assertEqual(rc, 1)
        self.assertIn("1 high", out.splitlines()[0])
        for code in ("secret-in-log", "personal-data-in-log", "swallowed-exception"):
            self.assertIn(code, out)

    def test_clean_structured_log_passes(self):
        write(self.dir, "app/pay.py", "import logging\nlog = logging.getLogger()\n"
                                      "def paid(order_id):\n"
                                      "    log.info('payment.paid', extra={'order_id': order_id})\n")
        rc, out = run("observability", "scan_logs.py", self.dir)
        self.assertEqual(rc, 0, out)

    def test_cap_keeps_the_most_severe(self):
        body = "".join("print('debug %d')\n" % i for i in range(80)) + "print('token', token)\n"
        write(self.dir, "app/x.py", body)
        rc, out = run("observability", "scan_logs.py", self.dir, "--max", 3)
        self.assertIn("secret-in-log", out)
        self.assertIn("more not shown", out)


class HonestContent(Base):
    def test_finds_unsourced_claims(self):
        write(self.dir, "index.html", "<h1>Kopi</h1>\n<p>Trusted by 10,000+ happy users.</p>\n"
                                      "<p>SOC 2 compliant.</p>\n<a href=\"#\">Docs</a>\n<p>Open 08.00 daily.</p>\n")
        rc, out = run("honest-content", "find_claims.py", self.dir, "--json")
        by_line = {h["line"]: h["kinds"] for h in json.loads(out)}
        self.assertIn("social-proof", by_line[2])
        self.assertIn("compliance", by_line[3])
        self.assertIn("dead-link", by_line[4])
        self.assertNotIn(1, by_line)

    def test_summary_first(self):
        write(self.dir, "index.html", "<p>Trusted by 500+ teams</p>\n" * 20)
        rc, out = run("honest-content", "find_claims.py", self.dir, "--max", 4)
        self.assertTrue(out.startswith("20 lines to check"), out[:80])
        self.assertIn("16 more not shown", out)


class PlainCopy(Base):
    def test_english_and_indonesian_tells(self):
        en = write(self.dir, "en.md", "In today's fast-paced world, shipping matters.\n\n"
                                      "It's not just fast, it's seamless.\n")
        idn = write(self.dir, "id.md", "Di era digital saat ini, bisnis perlu solusi yang tepat untuk pelanggan.\n\n"
                                       "Tunggu apa lagi? Hubungi kami sekarang juga untuk informasi lebih lanjut.\n")
        rc, out = run("plain-copy", "scan_copy.py", en, idn, "--json")
        data = json.loads(out)
        self.assertEqual(data["languages"][en], "en")
        self.assertEqual(data["languages"][idn], "id")
        kinds = {(os.path.basename(h["file"]), h["kind"]) for h in data["hits"]}
        self.assertIn(("en.md", "opener"), kinds)
        self.assertIn(("en.md", "contrast-formula"), kinds)
        self.assertTrue(any(f == "id.md" for f, _ in kinds), kinds)

    def test_plain_text_is_left_alone(self):
        path = write(self.dir, "ok.md", "The export takes about 3 seconds for a 40-page report.\n")
        rc, out = run("plain-copy", "scan_copy.py", path)
        self.assertIn("No common tells", out)


class SecurityAudit(Base):
    def test_sinks_entries_and_masked_secrets(self):
        secret = "sk_live_" + "9f8e7d6c5b4a3f2e1d0c"
        write(self.dir, "app.py", "import os\nfrom flask import Flask, request\napp = Flask(__name__)\n"
                                  "@app.route('/run')\ndef run():\n    os.system(request.args['cmd'])\n"
                                  "STRIPE = '%s'\n" % secret)
        rc, out = run("security-audit", "hotspots.py", self.dir, "--secrets")
        self.assertIn("shell command", out)
        self.assertIn("stripe key", out)
        self.assertNotIn(secret, out, "a found secret must never be printed in full")

    def test_skips_vendored_code(self):
        write(self.dir, "node_modules/x/index.js", "eval(input)\n")
        rc, out = run("security-audit", "hotspots.py", self.dir)
        self.assertIn("No candidates", out)


class DbMigrations(Base):
    def test_locking_index_fails_and_concurrent_passes(self):
        bad = write(self.dir, "migrations/0002_idx.sql", "CREATE INDEX idx_orders_user ON orders (user_id);\n")
        rc, out = run("db-migrations", "check_migration.py", bad)
        self.assertEqual(rc, 1)
        self.assertIn("index-locks-writes", out)
        good = write(self.dir, "migrations/0003_idx.sql", "CREATE INDEX CONCURRENTLY idx_o ON orders (user_id);\n")
        rc, out = run("db-migrations", "check_migration.py", good)
        self.assertEqual(rc, 0, out)
        mixed = write(self.dir, "migrations/0004_idx.sql",
                      "ALTER TABLE orders ADD COLUMN note text;\nCREATE INDEX CONCURRENTLY idx_n ON orders (note);\n")
        rc, out = run("db-migrations", "check_migration.py", mixed)
        self.assertIn("concurrently-in-transaction", out, "CONCURRENTLY next to other statements runs in one transaction")

    def test_index_on_table_created_in_same_file_is_fine(self):
        path = write(self.dir, "migrations/0001_init.sql",
                     "CREATE TABLE t (id int primary key, a int);\nCREATE INDEX idx_t_a ON t (a);\n")
        rc, out = run("db-migrations", "check_migration.py", path)
        self.assertEqual(rc, 0, out)

    def test_since_checks_only_new_migrations(self):
        self.repo({"migrations/0001_old.sql": "CREATE INDEX idx_a ON a (x);\n"})
        write(self.dir, "migrations/0002_new.sql",
              "ALTER TABLE a ADD CONSTRAINT fk FOREIGN KEY (b) REFERENCES b (id);\n")
        rc, out = run("db-migrations", "check_migration.py", "migrations", "--since", "main", cwd=self.dir)
        self.assertIn("1 file changed since main", out)
        self.assertIn("constraint-validates-under-lock", out)
        self.assertNotIn("index-locks-writes", out)

    def test_repeated_finding_is_explained_once(self):
        for i in range(25):
            write(self.dir, "migrations/%04d_i.sql" % i, "CREATE INDEX idx_%d ON orders (c%d);\n" % (i, i))
        rc, out = run("db-migrations", "check_migration.py", os.path.join(self.dir, "migrations"))
        self.assertEqual(out.count("blocks writes"), 1)
        self.assertIn("(25 places)", out)
        self.assertIn("15 more", out)


class DiffReview(Base):
    PATCH = ("diff --git a/app/payments/charge.py b/app/payments/charge.py\n"
             "--- a/app/payments/charge.py\n+++ b/app/payments/charge.py\n@@ -1,3 +1,4 @@\n"
             " def charge(user, amount):\n-    check_permission(user)\n+    print('debug', amount)\n"
             "+    db.execute(\"UPDATE t SET a = \" + amount)\n     return amount\n"
             "diff --git a/docs/notes.md b/docs/notes.md\n--- a/docs/notes.md\n+++ b/docs/notes.md\n"
             "@@ -1 +1,2 @@\n hello\n+world\n")

    def test_ranks_money_code_above_docs(self):
        path = write(self.dir, "c.diff", self.PATCH)
        rc, out = run("diff-review", "diff_risk.py", "--patch", path, "--json")
        files = json.loads(out)["files"]
        self.assertEqual(files[0]["path"], "app/payments/charge.py")
        reasons = " ".join(files[0]["reasons"])
        for expected in ("money", "debug-print", "sql-string"):
            self.assertIn(expected, reasons)
        self.assertGreater(files[0]["score"], files[-1]["score"])

    def test_notes_untested_source(self):
        path = write(self.dir, "c.diff", self.PATCH)
        rc, out = run("diff-review", "diff_risk.py", "--patch", path)
        self.assertIn("no test file changed", out)


class ApiDesign(Base):
    SPEC = {"openapi": "3.0.3", "info": {"title": "t", "version": "1"},
            "paths": {"/orders": {"get": {"operationId": "listOrders", "responses": {"200": {
                "description": "ok", "content": {"application/json": {"schema": {
                    "type": "object", "properties": {"data": {"type": "array", "items": {"type": "object", "properties": {
                        "id": {"type": "string"}, "total": {"type": "integer"}}}}}}}}}}}}}}

    def test_breaking_change_is_reported(self):
        old = write(self.dir, "old.json", json.dumps(self.SPEC))
        spec = json.loads(json.dumps(self.SPEC))
        items = spec["paths"]["/orders"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        del items["properties"]["data"]["items"]["properties"]["total"]
        new = write(self.dir, "new.json", json.dumps(spec))
        rc, out = run("api-design", "lint_openapi.py", "--breaking", old, new)
        self.assertEqual(rc, 1, out)
        self.assertIn("total", out)
        rc, out = run("api-design", "lint_openapi.py", "--breaking", old, old)
        self.assertEqual(rc, 0, out)


class GitWorkflow(Base):
    def test_message_rules(self):
        self.assertEqual(run("git-workflow", "check_commit.py", "--no-conventional", "-m", "update")[0], 1)
        trailer = "Add voucher codes to checkout\n\nCo-authored-by: Claude <noreply@anthropic.com>\n"
        rc, out = run("git-workflow", "check_commit.py", "--no-conventional", "-m", trailer)
        self.assertEqual(rc, 1, out)
        rc, out = run("git-workflow", "check_commit.py", "--no-conventional", "-m", "Add voucher codes to checkout")
        self.assertEqual(rc, 0, out)

    def test_hook_strips_ai_trailers_from_commits(self):
        self.repo({"a.txt": "1\n"})
        rc, out = run("git-workflow", "install_hook.py", cwd=self.dir)
        self.assertEqual(rc, 0, out)
        write(self.dir, "a.txt", "2\n")
        git(self.dir, "commit", "-qam", "Change a to 2\n\nCo-authored-by: Claude <noreply@anthropic.com>")
        message = git(self.dir, "log", "-1", "--format=%B")
        self.assertIn("Change a to 2", message)
        self.assertNotIn("Co-authored-by", message)


class TestFirst(Base):
    def test_proves_a_real_guard_and_rejects_a_fake_one(self):
        self.repo({"calc.py": "def add(a, b):\n    return a - b\n",
                   "check.py": "import calc, sys\nsys.exit(0 if calc.add(2, 2) == 4 else 1)\n",
                   "always.py": "import sys\nsys.exit(0)\n"})
        write(self.dir, "calc.py", "def add(a, b):\n    return a + b\n")
        rc, out = run("test-first", "prove_test.py", "--test", "%s check.py" % sys.executable, "calc.py", cwd=self.dir)
        self.assertEqual(rc, 0, out)
        rc, out = run("test-first", "prove_test.py", "--test", "%s always.py" % sys.executable, "calc.py", cwd=self.dir)
        self.assertNotEqual(rc, 0, "a test that passes without the fix is not a guard")
        with open(os.path.join(self.dir, "calc.py")) as f:
            self.assertIn("a + b", f.read(), "the fix must be restored")

    def test_same_size_fix_is_not_hidden_by_stale_bytecode(self):
        # The fix has the same length as the bug and everything happens within one second, so a
        # cache keyed on size and mtime would run the old code. Repeat to make a timing fluke unlikely.
        self.repo({"calc.py": "def add(a, b):\n    return a - b\n",
                   "check.py": "import calc, sys\nsys.exit(0 if calc.add(2, 2) == 4 else 1)\n"})
        write(self.dir, "calc.py", "def add(a, b):\n    return a + b\n")
        before = os.stat(os.path.join(self.dir, "calc.py")).st_mtime_ns
        for _ in range(3):
            rc, out = run("test-first", "prove_test.py", "--test", "%s check.py" % sys.executable, "calc.py",
                          cwd=self.dir)
            self.assertEqual(rc, 0, out)
        self.assertEqual(os.stat(os.path.join(self.dir, "calc.py")).st_mtime_ns, before,
                         "the fix file gets its original timestamp back")


class Debugging(Base):
    def test_counts_failures_of_a_flaky_command(self):
        flaky = write(self.dir, "flaky.py", "import os, sys\np = 'n.txt'\n"
                                            "n = int(open(p).read()) if os.path.exists(p) else 0\n"
                                            "open(p, 'w').write(str(n + 1))\nsys.exit(1 if n % 2 else 0)\n")
        rc, out = run("debugging", "repeat_run.py", "-n", 4, "--", sys.executable, flaky, cwd=self.dir)
        self.assertIn("4 runs: 2 passed, 2 failed (50% failure rate)", out)


class Performance(Base):
    def test_compare_calls_a_big_difference_and_ignores_noise(self):
        slow = write(self.dir, "slow.py", "import time\ntime.sleep(0.12)\n")
        fast = write(self.dir, "fast.py", "pass\n")
        base = os.path.join(self.dir, "before.json")
        run("performance", "bench.py", "-n", 5, "--warmup", 0, "--save", base, "--", sys.executable, slow)
        rc, out = run("performance", "bench.py", "-n", 5, "--warmup", 0, "--compare", base, "--", sys.executable, fast)
        self.assertIn("faster", out)
        rc, out = run("performance", "bench.py", "-n", 5, "--warmup", 0, "--compare", base, "--", sys.executable, slow)
        self.assertNotIn("x faster", out)


class RefactorSafely(Base):
    def test_golden_catches_a_changed_case(self):
        cases = write(self.dir, "cases.txt", "1\n2\n3\n")
        prog = write(self.dir, "p.py", "import sys\nprint(int(sys.argv[1]) * 2)\n")
        gold = os.path.join(self.dir, "g.json")
        rc, out = run("refactor-safely", "golden.py", "record", "--cases", cases, "--out", gold, "--",
                      sys.executable, prog, "{}")
        self.assertEqual(rc, 0, out)
        rc, out = run("refactor-safely", "golden.py", "check", "--golden", gold, "--", sys.executable, prog, "{}")
        self.assertEqual(rc, 0, out)
        write(self.dir, "p.py", "import sys\nn = int(sys.argv[1])\nprint(n * 2 if n != 3 else 7)\n")
        rc, out = run("refactor-safely", "golden.py", "check", "--golden", gold, "--", sys.executable, prog, "{}")
        self.assertEqual(rc, 1)
        self.assertIn("2/3 cases unchanged", out)


class CodebaseOnboarding(Base):
    def test_reads_commands_from_manifests_and_flags_destructive_scripts(self):
        write(self.dir, "package.json", json.dumps({"scripts": {"test": "vitest run", "dev": "vite"}}))
        write(self.dir, "Makefile", "lint:\n\truff check .\n")
        write(self.dir, "scripts/reset_db.sh", "#!/bin/sh\npsql -c 'DROP DATABASE app'\n")
        write(self.dir, ".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: npm test\n")
        write(self.dir, "src/index.js", "console.log(1)\n")
        rc, out = run("codebase-onboarding", "map_repo.py", self.dir)
        self.assertEqual(rc, 0, out)
        for expected in ("vitest run", "lint", "npm test", "reset_db.sh"):
            self.assertIn(expected, out)

    def stage_of(self):
        rc, out = run("codebase-onboarding", "map_repo.py", self.dir, "--json")
        self.assertEqual(rc, 0, out)
        return json.loads(out)["stage"]

    def test_stage_is_design_when_there_is_no_source_code(self):
        write(self.dir, "README.md", "# Toko\n")
        write(self.dir, "docs/SPEC.md", "Goal: sell kopi online.\n")
        self.assertEqual(self.stage_of()["guess"], "design")

    def test_stage_is_in_development_without_deploy_or_release_signals(self):
        write(self.dir, "app/main.py", "print('halo')\n")
        write(self.dir, "Dockerfile", "FROM python:3.13\n")
        write(self.dir, "app/migrations/0001_initial.py", "operations = []\n")
        stage = self.stage_of()
        self.assertEqual(stage["guess"], "in development")
        self.assertEqual(stage["migrations"], 1)

    def test_stage_is_released_when_a_workflow_deploys_or_a_version_is_tagged(self):
        write(self.dir, "app/main.py", "print('halo')\n")
        write(self.dir, ".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: pytest\n")
        self.assertEqual(self.stage_of()["guess"], "in development")
        write(self.dir, ".github/workflows/ship.yml", "jobs:\n  d:\n    steps:\n      - run: flyctl deploy\n")
        stage = self.stage_of()
        self.assertEqual(stage["guess"], "released or deployed")
        self.assertIn("ship.yml", stage["why"])
        os.remove(os.path.join(self.dir, ".github/workflows/ship.yml"))
        git(self.dir, "init", "-q")
        git(self.dir, "add", "-A")
        git(self.dir, "commit", "-qm", "First version")
        git(self.dir, "tag", "v1.0.0")
        stage = self.stage_of()
        self.assertEqual((stage["guess"], stage["release_tags"], stage["commits"]), ("released or deployed", 1, 1))


class DependencyUpgrade(Base):
    def test_no_manifest_is_reported_not_crashed(self):
        rc, out = run("dependency-upgrade", "outdated.py", self.dir)
        self.assertEqual(rc, 0, out)
        self.assertIn("No supported manifest", out)


class ParallelWork(Base):
    def make(self):
        self.repo({"migrations/0001_a.sql": "CREATE TABLE a (id int);\n", "routes.py": "ROUTES = [\n    'a',\n]\n",
                   ".gitignore": ".wt/\n.env\n"})
        write(self.dir, ".env", "DATABASE_PATH=/tmp/shared.sqlite\nPORT=8000\n")
        for name in ("vouchers", "zones"):
            git(self.dir, "switch", "-qc", "feat/" + name, "main")
            write(self.dir, "migrations/0002_%s.sql" % name, "CREATE TABLE %s (id int);\n" % name)
            write(self.dir, "routes.py", "ROUTES = [\n    'a',\n    '%s',\n]\n" % name)
            git(self.dir, "add", "-A")
            git(self.dir, "commit", "-qm", "Add " + name)
        git(self.dir, "switch", "-q", "main")

    def test_status_finds_textual_and_same_number_conflicts(self):
        self.make()
        rc, out = run("parallel-work", "worktrees.py", cwd=self.dir)
        self.assertEqual(rc, 0, out)
        self.assertIn("CONFLICT: routes.py", out)
        self.assertIn("SAME NUMBER", out)
        self.assertIn("suggested merge order", out)

    def test_new_copies_env_and_warns_about_shared_settings(self):
        self.make()
        rc, out = run("parallel-work", "worktrees.py", "new", "loyalty", "--dir", ".wt/loyalty", cwd=self.dir)
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.exists(os.path.join(self.dir, ".wt", "loyalty", ".env")))
        self.assertIn("DATABASE_PATH=/tmp/shared.sqlite", out)
        self.assertIn("PORT=8000", out)

    def test_clean_removes_merged_but_never_an_empty_new_branch(self):
        self.make()
        run("parallel-work", "worktrees.py", "new", "spare", "--dir", ".wt/spare", cwd=self.dir)
        git(self.dir, "merge", "-q", "--squash", "feat/vouchers")
        git(self.dir, "commit", "-qm", "Add vouchers (#1)")
        rc, out = run("parallel-work", "worktrees.py", "clean", "--yes", cwd=self.dir)
        branches = git(self.dir, "branch", "--format=%(refname:short)").split()
        self.assertNotIn("feat/vouchers", branches, out)
        self.assertIn("feat/spare", branches, "a new branch with no commits is someone's workspace")
        self.assertIn("feat/zones", branches)


class Design(Base):
    def test_contrast_ratio(self):
        rc, out = run("ui-ship-check", "contrast.py", "#000", "#fff", "#777", "#fff")
        self.assertIn("21.00:1", out)
        self.assertIn("4.48:1", out)

    def test_palette_prints_steps_with_contrast(self):
        rc, out = run("ux-ui-design", "palette.py", "#2563eb")
        self.assertEqual(rc, 0, out)
        self.assertIn("oklch(", out)
        self.assertIn("vs white", out)


class UiShipCheck(Base):
    PAGE = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'><title>Narrow</title>"
            "<style>body{margin:0;font:16px system-ui;color:#111;background:#fff}"
            ".box{width:350px;box-sizing:border-box}</style></head>"
            "<body><header><h1>Toko</h1></header><main><div class='box'>Fits at 375 but not at 320.</div></main></body></html>")

    def test_default_widths_include_320(self):
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("Playwright is not installed")
        path = write(self.dir, "p.html", self.PAGE)
        rc, out = run("ui-ship-check", "check_page.py", path, timeout=180)
        if "Executable doesn't exist" in out or "playwright install" in out:
            self.skipTest("Chromium is not installed for Playwright")
        self.assertIn("@ 320px", out)
        self.assertIn("Horizontal overflow", out)
        self.assertIn("[light @ 375px] nothing new", out)


if __name__ == "__main__":
    unittest.main()
