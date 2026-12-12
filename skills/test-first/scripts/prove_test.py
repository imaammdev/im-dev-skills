#!/usr/bin/env python3
"""Prove that a test guards a fix: it must fail without the fix and pass with it.

Swaps the given fix files back to a committed version, runs the test command (expecting it to
FAIL), puts your working files back byte for byte, and runs the test again (expecting it to PASS).

Usage:
    prove_test.py --test "pytest tests/test_voucher.py -q" app/voucher.py
    prove_test.py --test "npm test -- cart.test.ts" src/cart.ts src/money.ts --rev main
    prove_test.py --test "go test ./pricing/..." pricing/round.go --timeout 300

Only the listed files are swapped; list the files that contain the fix, not the test file.
A file that does not exist at the revision (new in the fix) is moved aside for the red run.
Your files are restored in all cases, including errors and Ctrl-C; a backup copy is also kept in
a temporary folder until the run ends, and its path is printed if restoring ever fails.

Exit codes: 0 the test is a real guard; 1 it is not (passes without the fix, or fails with it);
2 usage or git problem.
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True)


def run_test(cmd, timeout, cwd):
    try:
        p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, errors="replace",
                           timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return "timeout", f"[timed out after {timeout}s]"


def tail(text, n=12):
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return "\n".join("    " + ln[:200] for ln in lines[-n:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", required=True, help="shell command that runs the test")
    ap.add_argument("--rev", default="HEAD", help="revision without the fix (default HEAD)")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("files", nargs="+", help="files that contain the fix")
    a = ap.parse_args()

    top = git("rev-parse", "--show-toplevel", cwd=os.getcwd())
    if top.returncode:
        print("not inside a git repository", file=sys.stderr)
        return 2
    root = Path(top.stdout.decode().strip())
    if git("rev-parse", "--verify", "--quiet", a.rev + "^{commit}", cwd=root).returncode:
        print(f"unknown revision: {a.rev}", file=sys.stderr)
        return 2

    files = []
    for f in a.files:
        p = Path(f).resolve()
        if not p.is_file():
            print(f"not a file: {f}", file=sys.stderr)
            return 2
        rel = p.relative_to(root).as_posix()
        old = git("show", f"{a.rev}:{rel}", cwd=root)
        files.append((p, rel, old.stdout if old.returncode == 0 else None))
    if all(git("show", f"{a.rev}:{rel}", cwd=root).stdout == p.read_bytes() for p, rel, _ in files):
        print(f"the listed files are identical to {a.rev}: there is no fix to take away. If the fix is "
              f"already committed, pass --rev with a revision from before it (for example HEAD~1).", file=sys.stderr)
        return 2

    backup = Path(tempfile.mkdtemp(prefix="prove_test_"))
    saved = {}
    for i, (p, rel, _) in enumerate(files):
        st = p.stat()
        saved[p] = (p.read_bytes(), st.st_mode, st.st_atime_ns, st.st_mtime_ns)
        shutil.copy2(p, backup / f"{i}_{p.name}")

    def restore():
        problems = []
        for p, (data, mode, atime_ns, mtime_ns) in saved.items():
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
                os.chmod(p, mode)
                os.utime(p, ns=(atime_ns, mtime_ns))      # the original timestamp, see below
            except OSError as exc:
                problems.append(f"{p}: {exc}")
        if problems:
            print("COULD NOT RESTORE: " + "; ".join(problems) + f"\nBackups are in {backup}", file=sys.stderr)
        else:
            shutil.rmtree(backup, ignore_errors=True)

    def on_signal(signum, frame):
        raise KeyboardInterrupt

    old_handlers = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        for p, rel, old in files:
            if old is None:
                p.unlink()
            else:
                p.write_bytes(old)
                # Caches keyed on size and modification time (Python's .pyc files, make, incremental
                # compilers) cannot tell a same-sized file swapped within one second from the original,
                # and would run stale code. Give the old version a clearly different timestamp, and
                # give the fix its own timestamp back afterwards.
                later = max(time.time_ns(), saved[p][3]) + 2_000_000_000
                os.utime(p, ns=(later, later))
        red_code, red_out = run_test(a.test, a.timeout, os.getcwd())
    finally:
        restore()
        for s, h in old_handlers.items():
            signal.signal(s, h)

    green_code, green_out = run_test(a.test, a.timeout, os.getcwd())

    names = ", ".join(rel for _, rel, _ in files)
    print(f"Fix files: {names} (taken back to {a.rev} for the first run)\n")
    red_ok = red_code != 0
    green_ok = green_code == 0
    print(f"1. Without the fix: exit {red_code} -> {'FAILS, as it should' if red_ok else 'PASSES: the test does not catch the bug'}")
    print(tail(red_out))
    print(f"\n2. With the fix: exit {green_code} -> {'PASSES' if green_ok else 'FAILS: the fix or the test is wrong'}")
    print(tail(green_out, 6))
    if red_ok and green_ok:
        print("\nThe test is a real guard. Check that the failure in run 1 is the expected assertion, "
              "not an import or syntax error caused by the old file.")
        return 0
    if not red_ok:
        print("\nThe test passes without the fix, so it would not have caught the bug. Make it assert the "
              "behaviour from the bug report.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
