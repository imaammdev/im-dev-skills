#!/usr/bin/env python3
"""Rank the files in a diff by how much review attention they need.

Each changed file gets a score from:
  area      what the path touches: money, auth, data/migrations, infra/config, dependencies
  content   risky things in ADDED lines (raw SQL built from strings, shell, eval, HTML injection,
            disabled TLS checks, secrets) and checks in DELETED lines (auth, permission, validation)
  leftovers debug prints, debugger statements, TODO/FIXME, commented-out code, swallowed errors
  size      lines added and removed
It also says whether any test changed. Source changed with no test changed is worth a look.

A score is a reading order, not a verdict: read the top files in full, with their callers.

Usage:
    diff_risk.py                      # uncommitted changes (staged and not) against HEAD
    diff_risk.py main...HEAD          # a branch against its merge base with main
    diff_risk.py HEAD~3               # any range git diff accepts
    gh pr diff 123 | diff_risk.py --patch -
    diff_risk.py --patch change.diff --json
"""
import argparse
import json
import re
import subprocess
import sys

AREAS = [
    ("money", 4, re.compile(r"pay|billing|invoice|checkout|price|pricing|charge|refund|wallet|balance|ledger|"
                            r"transfer|payout|voucher|discount|tax|money|currency|midtrans|xendit|stripe|qris", re.I)),
    ("auth", 4, re.compile(r"auth|login|logout|session|password|passwd|permission|policy|acl|role|token|jwt|"
                           r"oauth|csrf|crypto|secret|middleware|guard", re.I)),
    ("data", 3, re.compile(r"migrat|schema|\.sql$|models?\b|models?/|alembic|prisma|seed", re.I)),
    ("infra", 3, re.compile(r"(^|/)\.env|dockerfile|docker-compose|compose\.ya?ml|\.github/workflows|\.gitlab-ci|"
                            r"k8s|kubernetes|helm|terraform|\.tf$|nginx|settings\.py|config/|\.ya?ml$|\.toml$|"
                            r"\.ini$|cors|webpack|vite\.config|next\.config", re.I)),
    ("deps", 2, re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|pyproject\.toml|go\.mod|composer\.json|"
                           r"Gemfile|Cargo\.toml|pom\.xml|build\.gradle(\.kts)?)$", re.I)),
]
LOCKFILES = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock|go\.sum|"
                       r"composer\.lock|Gemfile\.lock|Cargo\.lock)$")
GENERATED = re.compile(r"(^|/)(dist|build|vendor|node_modules|__generated__|generated)/|\.min\.(js|css)$|\.map$|"
                       r"\.pb\.go$|_pb2\.py$|\.snap$")
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec|specs)/|(^|/)test_[^/]+$|_test\.(go|py|rb)$|"
                       r"\.(test|spec)\.[jt]sx?$|Test\.(java|kt|php)$|_spec\.rb$")
DOC_PATH = re.compile(r"\.(md|rst|txt|adoc)$|(^|/)docs?/", re.I)

ADDED_RISK = [
    ("sql-string", 3, re.compile(r"\b(select|insert|update|delete)\b[^\n]*(\+\s*\w|%s|\$\{|\{\w+\}|f[\"'])|"
                                 r"\b(execute|query|raw)\(\s*f[\"']|\.raw\(|\bRawSQL\b|whereRaw|DB::raw", re.I)),
    ("shell", 3, re.compile(r"shell\s*=\s*True|os\.system\(|child_process|\bexec\(|execSync|popen\(|`[^`]*\$\(")),
    ("eval", 3, re.compile(r"\beval\(|new Function\(|pickle\.loads|yaml\.load\((?![^)]*SafeLoader)|unserialize\(")),
    ("html", 3, re.compile(r"dangerouslySetInnerHTML|\.innerHTML\s*=|v-html|\|\s*safe\b|mark_safe\(|\{!!|html_safe")),
    ("tls-off", 3, re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|"
                              r"NODE_TLS_REJECT_UNAUTHORIZED")),
    ("secret", 4, re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token|private[_-]?key)\s*[:=]\s*[\"'][^\"'\s]{8,}"
                             r"|AKIA[0-9A-Z]{16}|sk_(live|test)_[0-9a-zA-Z]{10,}|ghp_[0-9a-zA-Z]{20,}|xox[bp]-")),
    ("float-money", 2, re.compile(r"(?i)(price|amount|total|harga|saldo|balance)\w*\s*[:=]\s*float\(|parseFloat\(\s*\w*"
                                  r"(price|amount|total)")),
    ("cors-any", 2, re.compile(r"Access-Control-Allow-Origin[\"']?\s*[,:]\s*[\"']\*|origin\s*:\s*[\"']\*[\"']|"
                               r"CORS_ALLOW_ALL_ORIGINS\s*=\s*True")),
    ("no-timeout", 1, re.compile(r"requests\.(get|post|put|patch|delete)\((?![^)]*timeout)[^)]*\)$|"
                                 r"urlopen\((?![^)]*timeout)[^)]*\)")),
]
DELETED_RISK = [
    ("check-removed", 4, re.compile(r"(?i)@login_required|@permission|@requires|authorize|can\(|policy|"
                                    r"is_authenticated|has_perm|owner|user_id\s*[!=]=|verify_signature|"
                                    r"check_permission|csrf|ensureAuth|requireAuth|guard")),
    ("validation-removed", 2, re.compile(r"(?i)raise\s+\w*(Validation|Value)Error|throw new \w*Error|"
                                         r"\bvalidate\w*\(|\bif\s+not\s+\w+\s*:|assert\s")),
]
LEFTOVERS = [
    ("debug-print", re.compile(r"^\s*(print\(|console\.(log|debug)\(|var_dump\(|dd\(|dump\(|fmt\.Print|"
                               r"System\.out\.print|pp\s|binding\.pry|debugger;?|breakpoint\(\)|import pdb)")),
    ("todo", re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")),
    ("commented-code", re.compile(r"^\s*(#|//)\s*(def |class |return\b|if\s*\(|for\s*\(|const |let |var |import |"
                                  r"from \w+ import|\w+\s*=\s*\w+\(|\w+(\.\w+)*\(.*\)\s*;?\s*$)")),
    ("swallowed-error", re.compile(r"except(\s+\w+(\s+as\s+\w+)?)?\s*:\s*pass\b|catch\s*(\(\w*\))?\s*\{\s*\}")),
]


def git(args):
    p = subprocess.run(["git"] + args, capture_output=True, text=True, errors="replace")
    if p.returncode != 0:
        sys.exit("git " + " ".join(args) + " failed: " + p.stderr.strip())
    return p.stdout


def read_diff(a):
    if a.patch:
        return sys.stdin.read() if a.patch == "-" else open(a.patch, encoding="utf-8", errors="replace").read()
    rng = a.range or "HEAD"
    text = git(["diff", "--no-color", "--no-ext-diff", "-U0", "-M", rng])
    if not a.range and not text.strip():
        for base in ("origin/HEAD", "origin/main", "main", "origin/master", "master"):
            if subprocess.run(["git", "rev-parse", "--verify", "-q", base], capture_output=True).returncode == 0:
                head = git(["rev-parse", "HEAD"]).strip()
                if git(["rev-parse", base]).strip() != head:
                    print(f"(no uncommitted changes: comparing {base}...HEAD)", file=sys.stderr)
                    return git(["diff", "--no-color", "--no-ext-diff", "-U0", "-M", f"{base}...HEAD"])
    return text


def parse(diff):
    files, cur = [], None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*) b/(.*)$", line)
            cur = {"path": m.group(2) if m else line[11:], "added": [], "deleted": [], "status": "modified"}
            files.append(cur)
        elif cur is None:
            continue
        elif line.startswith("new file mode"):
            cur["status"] = "added"
        elif line.startswith("deleted file mode"):
            cur["status"] = "deleted"
        elif line.startswith("rename from "):
            cur["status"] = "renamed"
        elif line.startswith("Binary files"):
            cur["status"] = "binary"
        elif line.startswith("+++ ") or line.startswith("--- ") or line.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", line)
            if m:
                cur["_ln"] = int(m.group(1))
        elif line.startswith("+"):
            cur["added"].append((cur.get("_ln", 0), line[1:]))
            cur["_ln"] = cur.get("_ln", 0) + 1
        elif line.startswith("-"):
            cur["deleted"].append(line[1:])
    return files


def score(f):
    path = f["path"]
    reasons, s = [], 0
    if GENERATED.search(path):
        return 0, ["generated or vendored: skim"], "generated"
    if LOCKFILES.search(path):
        return 1, ["lockfile: check it matches a manifest change"], "lockfile"
    kind = "test" if TEST_PATH.search(path) else "doc" if DOC_PATH.search(path) else "source"
    for name, w, rx in AREAS:
        if rx.search(path):
            s += w
            reasons.append(name)
    if f["status"] == "deleted":
        s += 1
        reasons.append("file deleted")
    hits = {}
    for ln, text in f["added"]:
        for name, w, rx in ADDED_RISK:
            if rx.search(text):
                hits.setdefault(name, [w, []])[1].append(ln)
        if kind == "source":
            for name, rx in LEFTOVERS:
                if rx.search(text):
                    hits.setdefault(name, [1, []])[1].append(ln)
    for text in f["deleted"]:
        for name, w, rx in DELETED_RISK:
            if rx.search(text) and not any(rx.search(t) for _, t in f["added"]):
                hits.setdefault(name, [w, []])
    for name, (w, lines) in hits.items():
        s += w
        where = (" at +" + ",".join(str(n) for n in lines[:5])) if lines else ""
        reasons.append(name + where)
    squash = lambda lines: re.sub(r"\s+", "", "".join(lines))
    if f["added"] and f["deleted"] and squash(t for _, t in f["added"]) == squash(f["deleted"]):
        reasons.append("whitespace-only change: unrelated to the PR?")
    size = len(f["added"]) + len(f["deleted"])
    s += 3 if size > 300 else 2 if size > 100 else 1 if size > 20 else 0
    if kind == "test":
        s = max(0, s - 3)
    elif kind == "doc":
        s = 0
    return s, reasons, kind


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("range", nargs="?", help="anything git diff accepts (default: uncommitted changes)")
    ap.add_argument("--patch", help="read a unified diff from this file ('-' for stdin) instead of running git")
    ap.add_argument("--max", type=int, default=40, help="files to list, riskiest first (default 40; 0 = all)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    files = parse(read_diff(a))
    if not files:
        print("No changes found.")
        return
    rows = []
    for f in files:
        s, reasons, kind = score(f)
        rows.append({"path": f["path"], "score": s, "kind": kind, "status": f["status"],
                     "added": len(f["added"]), "deleted": len(f["deleted"]), "reasons": reasons})
    rows.sort(key=lambda r: (-r["score"], r["path"]))
    total = sum(r["added"] + r["deleted"] for r in rows if r["kind"] not in ("generated", "lockfile"))
    src = [r for r in rows if r["kind"] == "source"]
    tests_changed = any(r["kind"] == "test" for r in rows)
    notes = []
    if total > 400:
        notes.append(f"{total} changed lines: large for one review; suggest splitting, and say what got less attention")
    if src and not tests_changed:
        notes.append("source changed but no test file changed: check how this change is tested")
    if any(r["kind"] == "lockfile" for r in rows) and not any("deps" in r["reasons"] for r in rows):
        notes.append("a lockfile changed without a manifest change: intended?")

    if a.json:
        print(json.dumps({"files": rows, "changed_lines": total, "tests_changed": tests_changed, "notes": notes},
                         indent=2))
        return
    print(f"{len(rows)} files, {total} changed lines (excluding lockfiles and generated), "
          f"tests changed: {'yes' if tests_changed else 'no'}\n")
    width = min(60, max(len(r["path"]) for r in rows))
    shown = rows if a.max <= 0 else rows[:a.max]
    for r in shown:
        print(f"{r['score']:>3}  {r['path']:<{width}}  +{r['added']}/-{r['deleted']}  {r['kind']}"
              + (f" ({r['status']})" if r["status"] != "modified" else ""))
        if r["reasons"]:
            print(" " * 5 + "; ".join(r["reasons"]))
    if len(rows) > len(shown):
        rest = rows[len(shown):]
        print(f"... {len(rest)} more files, all scoring {rest[0]['score']} or less (--max 0 to list them)")
    for n in notes:
        print("\nNOTE: " + n)


if __name__ == "__main__":
    main()
