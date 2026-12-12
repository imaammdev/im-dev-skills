#!/usr/bin/env python3
"""See, create and clean up parallel branches and worktrees in one repo.

status (default)
    Every worktree and local branch against the base: ahead/behind, uncommitted files,
    upstream state, already merged (squash merges included), stacked on another branch,
    and conflicts with the base. Then, for each pair of branches:
      conflict    git merge-tree finds a textual conflict (nothing is checked out or changed)
      same-number both add a new file with the same number prefix in the same folder
                  (migrations 0004_a.py and 0004_b.py): no textual conflict, broken at runtime
      lockfile    both change a lockfile or dependency manifest: regenerate, never hand-merge
      overlap     both change the same files (no conflict yet, but review them together)
    and a merge order: branches a stack depends on first, then smallest first.
new NAME
    Creates a worktree on a new branch from the base (fetched first when there is a remote),
    copies the untracked files that `.worktreeinclude` lists (or .env* by default), and prints
    what still needs doing in it: install, port, database, compose project name.
clean
    Lists worktrees and branches already merged into the base with nothing uncommitted
    (a branch with no commits yet is never treated as merged).
    Removes them only with --yes. Never touches the main worktree, a locked worktree,
    a dirty one, or an unmerged branch.

Usage:
    worktrees.py                         # status against origin/HEAD, main or master
    worktrees.py status --base develop --json
    worktrees.py new checkout-qris       # ../<repo>-wt/checkout-qris on branch feat/checkout-qris
    worktrees.py new fix-rounding --branch fix/rounding --dir /tmp/wt/fix --copy .env --copy config/local.yml
    worktrees.py clean                   # dry run
    worktrees.py clean --yes

Needs git 2.38+ for the conflict checks (git merge-tree --write-tree); older git skips them.
"""
import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time

LOCK_OR_MANIFEST = re.compile(
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|poetry\.lock|uv\.lock|Pipfile\.lock|"
    r"go\.sum|go\.mod|composer\.lock|Gemfile\.lock|Cargo\.lock|package\.json|requirements[^/]*\.txt|"
    r"pyproject\.toml|composer\.json|Gemfile|Cargo\.toml)$")
NUMBERED = re.compile(r"^(\d{3,14})[_\-.]")
DEFAULT_COPY = [".env", ".env.local", ".env.development", ".env.development.local", ".env.test"]


def git(args, cwd=None, check=True):
    p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.exit("git %s failed: %s" % (" ".join(args), p.stderr.strip() or p.stdout.strip()))
    return p


def out(args, cwd=None):
    return git(args, cwd).stdout.strip()


def ok(args, cwd=None):
    return git(args, cwd, check=False).returncode == 0


def git_version():
    m = re.search(r"(\d+)\.(\d+)", out(["--version"]))
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def ref_exists(ref):
    return ok(["rev-parse", "--verify", "--quiet", ref + "^{commit}"])


def pick_base(given):
    if given:
        if not ref_exists(given):
            sys.exit("base %r does not exist" % given)
        return given
    p = git(["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], check=False)
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip()
    for cand in ("origin/main", "origin/master", "main", "master", "develop"):
        if ref_exists(cand):
            return cand
    sys.exit("could not find a base branch; pass --base")


def worktrees():
    items, cur = [], {}
    for line in out(["worktree", "list", "--porcelain"]).splitlines() + [""]:
        if not line:
            if cur:
                items.append(cur)
            cur = {}
            continue
        key, _, val = line.partition(" ")
        if key == "worktree":
            cur = {"path": val, "branch": None, "detached": False, "locked": False, "prunable": False, "bare": False}
        elif key == "HEAD":
            cur["head"] = val
        elif key == "branch":
            cur["branch"] = val.replace("refs/heads/", "", 1)
        elif key in ("detached", "locked", "prunable", "bare"):
            cur[key] = True
    if items:
        items[0]["main"] = True
    return items


def tree(ref):
    return out(["rev-parse", ref + "^{tree}"])


def merge_tree(a, b):
    """(clean, tree, conflicted files) for merging a and b, without touching any worktree."""
    p = git(["merge-tree", "--write-tree", "--name-only", "--no-messages", a, b], check=False)
    lines = p.stdout.strip().splitlines()
    if p.returncode not in (0, 1) or not lines:
        return None, None, []
    return p.returncode == 0, lines[0], lines[1:]


def changed(base, br):
    """{path: status letter} for what br changed since its merge base with base."""
    res = {}
    for line in out(["diff", "--name-status", "--no-renames", base + "..." + br]).splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            res[parts[-1]] = parts[0][0]
    return res


def age(ts):
    d = time.time() - ts
    for unit, sec in (("d", 86400), ("h", 3600), ("m", 60)):
        if d >= sec:
            return "%d%s ago" % (d // sec, unit)
    return "just now"


def collect(base, include_all):
    can_merge_tree = git_version() >= (2, 38)
    wts = worktrees()
    by_branch = {w["branch"]: w for w in wts if w.get("branch")}
    base_short = re.sub(r"^origin/", "", base)
    names = []
    for w in wts:
        if w.get("branch") and w["branch"] not in names:
            names.append(w["branch"])
    if include_all:
        for b in out(["for-each-ref", "--format=%(refname:short)", "refs/heads/"]).splitlines():
            if b not in names:
                names.append(b)
    base_tree = tree(base)
    rows = []
    for b in names:
        if b in (base, base_short):
            w = by_branch.get(b)
            if w is not None:
                w["is_base"] = True
            continue
        behind, ahead = out(["rev-list", "--left-right", "--count", base + "..." + b]).split()
        r = {"branch": b, "ahead": int(ahead), "behind": int(behind), "worktree": None, "dirty": 0,
             "upstream": None, "merged": False, "base_conflicts": [], "stacked_on": None}
        w = by_branch.get(b)
        if w:
            r["worktree"] = w["path"]
            if os.path.isdir(w["path"]):
                st = git(["status", "--porcelain"], cwd=w["path"], check=False).stdout
                r["dirty"] = len([x for x in st.splitlines() if x.strip()])
            else:
                r["missing"] = True
        up = git(["rev-parse", "--abbrev-ref", b + "@{upstream}"], check=False)
        if up.returncode == 0:
            u = up.stdout.strip()
            ub, ua = out(["rev-list", "--left-right", "--count", u + "..." + b]).split()
            r["upstream"] = {"ref": u, "ahead": int(ua), "behind": int(ub)}
        r["last"] = age(int(out(["log", "-1", "--format=%ct", b])))
        r["subject"] = out(["log", "-1", "--format=%s", b])
        r["empty"] = r["ahead"] == 0
        if r["empty"]:
            pass                            # new branch with no commits yet: someone may be about to work in it
        elif can_merge_tree:
            clean, t, files = merge_tree(base, b)
            if clean and t == base_tree:
                r["merged"] = True          # squash or rebase merged: merging adds nothing
            elif clean is False:
                r["base_conflicts"] = files
        r["files"] = {} if r["merged"] else changed(base, b)
        rows.append(r)
    live = [r for r in rows if not r["merged"] and not r["empty"]]
    for r in live:
        best = None
        for o in live:
            if o is r or o["ahead"] == 0:
                continue
            if ok(["merge-base", "--is-ancestor", o["branch"], r["branch"]]) and \
                    not ok(["merge-base", "--is-ancestor", o["branch"], base]):
                if best is None or o["ahead"] > best["ahead"]:
                    best = o
        if best:
            r["stacked_on"] = best["branch"]
    pairs = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            if a["stacked_on"] == b["branch"] or b["stacked_on"] == a["branch"]:
                continue
            p = {"a": a["branch"], "b": b["branch"], "findings": []}
            if can_merge_tree:
                clean, _, files = merge_tree(a["branch"], b["branch"])
                if clean is False:
                    p["findings"].append({"code": "conflict", "files": files})
            added_a = {f for f, s in a["files"].items() if s == "A"}
            added_b = {f for f, s in b["files"].items() if s == "A"}
            same = []
            for fa in sorted(added_a):
                ma = NUMBERED.match(os.path.basename(fa))
                if not ma:
                    continue
                for fb in sorted(added_b):
                    mb = NUMBERED.match(os.path.basename(fb))
                    if mb and fa != fb and os.path.dirname(fa) == os.path.dirname(fb) and \
                            int(ma.group(1)) == int(mb.group(1)):
                        same.append([fa, fb])
            if same:
                p["findings"].append({"code": "same-number", "files": same})
            locks = sorted(f for f in set(a["files"]) & set(b["files"]) if LOCK_OR_MANIFEST.search(f))
            if locks:
                p["findings"].append({"code": "lockfile", "files": locks})
            overlap = sorted(set(a["files"]) & set(b["files"]))
            conflicted = set(sum([f["files"] for f in p["findings"] if f["code"] == "conflict"], []))
            rest = [f for f in overlap if f not in conflicted and f not in locks]
            if rest:
                p["findings"].append({"code": "overlap", "files": rest})
            if p["findings"]:
                pairs.append(p)
    # a stacked branch inherits its base's findings; report only what it adds
    seen = {}
    for p in pairs:
        for f in p["findings"]:
            seen.setdefault((p["a"], p["b"]), set()).add((f["code"], json.dumps(f["files"])))
    stack = {r["branch"]: r["stacked_on"] for r in live if r["stacked_on"]}
    kept = []
    for p in pairs:
        inherited = set()
        for me, other in ((p["a"], p["b"]), (p["b"], p["a"])):
            if me in stack:
                inherited |= seen.get((stack[me], other), set()) | seen.get((other, stack[me]), set())
        p["findings"] = [f for f in p["findings"] if (f["code"], json.dumps(f["files"])) not in inherited]
        if p["findings"]:
            kept.append(p)
    pairs = kept
    order, placed = [], set()

    def place(r):
        if r["branch"] in placed:
            return
        dep = next((x for x in live if x["branch"] == r["stacked_on"]), None)
        if dep:
            place(dep)
        placed.add(r["branch"])
        order.append(r["branch"])

    for r in sorted(live, key=lambda r: (len(r["files"]), r["ahead"])):
        place(r)
    others = [w for w in wts if not w.get("branch") or w.get("main") or w.get("is_base")]
    return {"base": base, "branches": rows, "pairs": pairs, "merge_order": order,
            "other_worktrees": others, "conflict_checks": can_merge_tree}


def print_status(d):
    print("base: %s" % d["base"])
    if not d["conflict_checks"]:
        print("(git older than 2.38: conflict checks skipped)")
    for w in d["other_worktrees"]:
        label = "main worktree" if w.get("main") else "worktree"
        what = w.get("branch") or ("detached at %s" % w.get("head", "")[:9])
        flags = [f for f in ("locked", "prunable") if w.get(f)]
        print("%s: %s (%s)%s" % (label, w["path"], what, " [%s]" % ", ".join(flags) if flags else ""))
    if not d["branches"]:
        print("no branches besides the base")
        return
    print()
    for r in d["branches"]:
        bits = ["+%d/-%d vs base" % (r["ahead"], r["behind"])]
        if r["merged"]:
            bits.append("MERGED into base")
        if r["empty"]:
            bits.append("no commits yet")
        if r["dirty"]:
            bits.append("%d uncommitted" % r["dirty"])
        if r["upstream"]:
            u = r["upstream"]
            if u["ahead"] or u["behind"]:
                bits.append("%s: %d to push, %d to pull" % (u["ref"], u["ahead"], u["behind"]))
            else:
                bits.append("pushed")
        else:
            bits.append("not pushed")
        if r["stacked_on"]:
            bits.append("stacked on %s" % r["stacked_on"])
        bits.append(r["last"])
        print("%s  %s" % (r["branch"], ", ".join(bits)))
        print("    %s" % (r["worktree"] + (" (folder missing: git worktree prune)" if r.get("missing") else "")
                          if r["worktree"] else "(no worktree)"))
        print("    last commit: %s" % r["subject"])
        if r["base_conflicts"]:
            print("    CONFLICTS with base in: %s" % ", ".join(r["base_conflicts"]))
        if r["behind"] and not r["merged"]:
            print("    base moved on by %d commits: rebase or merge it in and re-run the tests" % r["behind"])
    if d["pairs"]:
        print("\nbetween branches:")
        notes = {"conflict": "CONFLICT", "same-number": "SAME NUMBER (no git conflict, breaks at runtime)",
                 "lockfile": "both change dependencies (regenerate the lockfile, do not hand-merge)",
                 "overlap": "both change"}
        for p in d["pairs"]:
            for f in p["findings"]:
                files = ["%s + %s" % tuple(x) for x in f["files"]] if f["code"] == "same-number" else f["files"]
                print("  %s <-> %s  %s: %s" % (p["a"], p["b"], notes[f["code"]], ", ".join(files)))
    live = [r for r in d["branches"] if not r["merged"] and not r["empty"]]
    if live:
        print("\nsuggested merge order: %s" % " -> ".join(d["merge_order"]))
        print("  (stacked bases first, then smallest; after each merge, update the rest and re-run the tests)")
    merged = [r["branch"] for r in d["branches"] if r["merged"]]
    if merged:
        print("\nalready merged, can be cleaned up: %s  (worktrees.py clean)" % ", ".join(merged))


def read_include(root):
    path = os.path.join(root, ".worktreeinclude")
    if not os.path.isfile(path):
        return None
    pats = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(line.lstrip("/"))
    return pats


def files_to_copy(root, patterns):
    found = []
    ignored = set(out(["ls-files", "--others", "--ignored", "--exclude-standard", "--directory"], cwd=root).splitlines())
    untracked = set(out(["ls-files", "--others", "--exclude-standard"], cwd=root).splitlines())
    candidates = sorted(ignored | untracked)
    for pat in patterns:
        hits = [c.rstrip("/") for c in candidates if fnmatch.fnmatch(c.rstrip("/"), pat)]
        if not hits and os.path.exists(os.path.join(root, pat)) and not ok(["ls-files", "--error-unmatch", pat], cwd=root):
            hits = [pat]
        found.extend(h for h in hits if h not in found)
    return found


def install_hint(path):
    checks = [("pnpm-lock.yaml", "pnpm install --frozen-lockfile"), ("yarn.lock", "yarn install --frozen-lockfile"),
              ("package-lock.json", "npm ci"), ("bun.lockb", "bun install"), ("bun.lock", "bun install"),
              ("uv.lock", "uv sync"), ("poetry.lock", "poetry install"), ("Pipfile.lock", "pipenv sync"),
              ("requirements.txt", "python -m venv .venv && .venv/bin/pip install -r requirements.txt"),
              ("go.mod", "go mod download"), ("composer.lock", "composer install"),
              ("Gemfile.lock", "bundle install"), ("Cargo.lock", "cargo fetch")]
    return [cmd for f, cmd in checks if os.path.exists(os.path.join(path, f))]


def cmd_new(a):
    root = out(["rev-parse", "--show-toplevel"])
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", a.name).strip("-")
    branch = a.branch or "feat/" + name
    if ok(["rev-parse", "--verify", "--quiet", "refs/heads/" + branch]):
        sys.exit("branch %s already exists; pick another name or use: git worktree add <dir> %s" % (branch, branch))
    if git(["remote"]).stdout.strip() and not a.no_fetch:
        git(["fetch", "--quiet", "--prune"], check=False)
    base = pick_base(a.base)
    main_root = worktrees()[0]["path"]
    path = os.path.abspath(a.dir or os.path.join(os.path.dirname(main_root),
                                                   os.path.basename(main_root) + "-wt", name))
    if os.path.exists(path):
        sys.exit("%s already exists" % path)
    git(["worktree", "add", "--no-track", "-b", branch, path, base])
    pats = a.copy if a.copy else (read_include(main_root) or DEFAULT_COPY)
    copied = []
    if not a.no_copy:
        for rel in files_to_copy(main_root, pats):
            src, dst = os.path.join(main_root, rel), os.path.join(path, rel)
            if os.path.exists(dst):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isdir(src):
                shutil.copytree(src, dst, symlinks=True)
            else:
                shutil.copy2(src, dst)
            copied.append(rel)
    shared = []
    for rel in copied:
        full = os.path.join(path, rel)
        if not (os.path.isfile(full) and os.path.basename(rel).startswith(".env")):
            continue
        with open(full, errors="replace") as f:
            for line in f:
                key, _, val = line.strip().partition("=")
                val = val.strip().strip("'\"")
                if not val or key.startswith("#"):
                    continue
                if re.search(r"(^|[_])PORT$", key) or re.match(r"^(/|[A-Za-z]:\\)", val) or \
                        re.search(r"://[^/]*(localhost|127\.0\.0\.1)[^/]*/\w", val) or \
                        re.search(r"(DB|DATABASE|SCHEMA|PREFIX|QUEUE|BUCKET)", key):
                    shared.append("%s: %s=%s" % (rel, key, val))
    inside = os.path.commonpath([path, main_root]) == main_root
    unignored = inside and not ok(["check-ignore", "-q", os.path.relpath(path, main_root)], cwd=main_root)
    n = len([w for w in worktrees() if not w.get("main")])
    print("worktree: %s" % path)
    print("branch:   %s (from %s)" % (branch, base))
    print("copied:   %s" % (", ".join(copied) if copied else "nothing (no untracked files matched %s)" % ", ".join(pats)))
    if shared:
        print("\nSHARED with the main folder and every other worktree until you change them:")
        for x in shared:
            print("  " + x)
    if unignored:
        print("\nWARNING: the worktree is inside the repo but not gitignored; add %s/ to .gitignore"
              % os.path.relpath(os.path.dirname(path), main_root))
    print("\nstill to do in the new worktree:")
    print("  cd %s" % path)
    for cmd in install_hint(path) or ["install dependencies (no lockfile found)"]:
        print("  %s" % cmd)
    print("  give it its own port, database and compose project if the app uses them, e.g.")
    print("    PORT=%d  DATABASE_NAME=<app>_%s  COMPOSE_PROJECT_NAME=%s"
          % (3000 + 10 * n, re.sub(r"[^a-z0-9]", "_", name.lower()), re.sub(r"[^a-z0-9]", "", name.lower())))
    print("  run the tests once before changing anything, so you know the starting point")
    print("  push with: git push -u origin %s" % branch)


def cmd_clean(a):
    base = pick_base(a.base)
    d = collect(base, include_all=True)
    wts = {w["branch"]: w for w in worktrees() if w.get("branch")}
    current = out(["rev-parse", "--abbrev-ref", "HEAD"])
    todo = []
    for r in d["branches"]:
        if not r["merged"]:
            continue
        w = wts.get(r["branch"])
        why = None
        if w and w.get("main"):
            why = "it is the main worktree"
        elif w and w.get("locked"):
            why = "worktree is locked"
        elif r["dirty"]:
            why = "%d uncommitted files" % r["dirty"]
        elif r["branch"] == current and not w:
            why = "it is checked out here"
        elif r["upstream"] and r["upstream"]["ahead"]:
            why = "has commits not on its upstream"
        todo.append((r, w, why))
    if not todo:
        print("nothing merged into %s to clean up" % base)
        return
    for r, w, why in todo:
        what = "%s%s" % (r["branch"], " + worktree " + w["path"] if w else "")
        if why:
            print("keep    %s  (%s)" % (what, why))
            continue
        if not a.yes:
            print("remove  %s" % what)
            continue
        if w and not w.get("prunable"):
            git(["worktree", "remove", w["path"]])
        git(["worktree", "prune"])
        git(["branch", "-D" if r["ahead"] else "-d", r["branch"]])
        print("removed %s" % what)
    if not a.yes:
        print("\ndry run: nothing removed. Re-run with --yes to remove the lines marked remove.")
        print("Ignored files inside a removed worktree (.env, local databases, build output) go with it.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("status", help="branches, worktrees, conflicts and merge order")
    s.add_argument("--base")
    s.add_argument("--worktrees-only", action="store_true", help="skip local branches without a worktree")
    s.add_argument("--json", action="store_true")
    n = sub.add_parser("new", help="create a worktree on a new branch")
    n.add_argument("name")
    n.add_argument("--branch", help="branch name (default feat/NAME)")
    n.add_argument("--base")
    n.add_argument("--dir", help="where to put it (default ../<repo>-wt/NAME)")
    n.add_argument("--copy", action="append", help="untracked file or glob to copy (repeatable)")
    n.add_argument("--no-copy", action="store_true")
    n.add_argument("--no-fetch", action="store_true")
    c = sub.add_parser("clean", help="remove merged worktrees and branches (dry run unless --yes)")
    c.add_argument("--base")
    c.add_argument("--yes", action="store_true")
    argv = sys.argv[1:]
    if not argv or argv[0] not in ("status", "new", "clean", "-h", "--help"):
        argv = ["status"] + argv
    a = ap.parse_args(argv)
    if not ok(["rev-parse", "--git-dir"]):
        sys.exit("not inside a git repository")
    if a.cmd == "new":
        return cmd_new(a)
    if a.cmd == "clean":
        return cmd_clean(a)
    base = pick_base(getattr(a, "base", None))
    d = collect(base, include_all=not getattr(a, "worktrees_only", False))
    if getattr(a, "json", False):
        print(json.dumps(d, indent=1))
    else:
        print_status(d)


if __name__ == "__main__":
    main()
