#!/usr/bin/env python3
"""Install the commit-msg hook that strips AI attribution lines from commit messages.

Installs into the current repository's hooks folder (respects core.hooksPath, e.g. Husky's
.husky/_ is skipped: see below). An existing commit-msg hook is kept and chained: it is renamed
to commit-msg.before-git-workflow and still runs after the cleanup.

Usage:
    install_hook.py            # install in the repo you are in
    install_hook.py --check    # say whether it is installed
    install_hook.py --remove   # uninstall and restore any previous hook
    install_hook.py --no-coauthors   # also remove every Co-authored-by line, human ones too
                                     # (sets git config gitworkflow.coauthors none for this repo;
                                     #  use git config --global ... yourself for all repos)

Husky / lefthook / pre-commit users: add a line to your existing commit-msg config instead,
for example in .husky/commit-msg:  python3 path/to/assets/commit-msg "$1"
"""
import argparse
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

HOOK_SRC = Path(__file__).resolve().parent.parent / "assets" / "commit-msg"
MARK = "Installed by git-workflow/scripts/install_hook.py"


def git(*args):
    p = subprocess.run(["git", *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--no-coauthors", action="store_true", help="strip every Co-authored-by trailer in this repo")
    a = ap.parse_args()

    top = git("rev-parse", "--show-toplevel")
    if not top:
        sys.exit("not inside a git repository")
    hooks_path = git("config", "core.hooksPath")
    if hooks_path and ("husky" in hooks_path or "lefthook" in hooks_path):
        sys.exit(f"this repo manages hooks with {hooks_path}; add the hook to that tool's commit-msg config "
                 f"instead (see --help)")
    hooks = Path(git("rev-parse", "--git-path", "hooks"))
    if not hooks.is_absolute():
        hooks = Path(top) / hooks
    target, backup = hooks / "commit-msg", hooks / "commit-msg.before-git-workflow"
    ours = target.exists() and MARK in target.read_text(errors="replace")

    if a.check:
        print(f"{'installed' if ours else 'not installed'}: {target}")
        return 0 if ours else 1
    if a.remove:
        if not ours:
            print("not installed; nothing to do")
            return 0
        target.unlink()
        if backup.exists():
            backup.rename(target)
            print(f"removed; previous hook restored at {target}")
        else:
            print(f"removed {target}")
        return 0
    if a.no_coauthors:
        subprocess.run(["git", "config", "gitworkflow.coauthors", "none"], check=True)
        print("every Co-authored-by line will be removed in this repo (git config gitworkflow.coauthors none)")
    if ours:
        print(f"already installed: {target}")
        return 0
    hooks.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.rename(backup)
        print(f"kept your existing hook as {backup.name}; it still runs after the cleanup")
    shutil.copy(HOOK_SRC, target)
    target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"installed {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
