#!/usr/bin/env python3
"""Run a command many times and report how often it fails, how, and how long it takes.

Use it to measure a flaky bug's failure rate, to check that a feedback loop is deterministic,
and to confirm a fix (the failure rate should drop to zero over enough runs).

Usage:
    repeat_run.py -n 50 -- npm test -- cart.test.ts
    repeat_run.py -n 200 --parallel 8 --timeout 30 -- ./repro.sh
    repeat_run.py -n 20 --fail-on "TypeError" -- python3 repro.py   # count runs whose output matches

A run fails when the exit code is not 0 (or, with --fail-on, when the output matches the regex).
Failure outputs are grouped by their last few non-empty lines, with numbers and hex ids masked, so
the same failure with a different timestamp counts once.
"""
import argparse
import re
import statistics
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def run_once(cmd, timeout):
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or ""), time.monotonic() - start
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"").decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return "timeout", out + f"\n[timed out after {timeout}s]", time.monotonic() - start


def signature(output, lines=3):
    tail = [ln.strip() for ln in output.splitlines() if ln.strip()][-lines:]
    sig = "\n".join(tail)
    sig = re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{8,}\b", "<id>", sig)
    sig = re.sub(r"\d+(?:\.\d+)?", "<n>", sig)
    return sig or "(no output)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", type=int, default=20, help="number of runs (default 20)")
    ap.add_argument("--parallel", type=int, default=1, help="runs at the same time (adds load; default 1)")
    ap.add_argument("--timeout", type=float, default=120, help="seconds per run before it counts as failed")
    ap.add_argument("--fail-on", help="regex: a run whose output matches counts as failed, whatever its exit code")
    ap.add_argument("--stop-after", type=int, default=0, help="stop once this many failures were seen")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="the command, after --")
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("give the command after --")
    fail_rx = re.compile(a.fail_on) if a.fail_on else None

    results = []
    failures = 0
    with ThreadPoolExecutor(max_workers=max(1, a.parallel)) as pool:
        pending = [pool.submit(run_once, cmd, a.timeout) for _ in range(a.n)]
        for fut in pending:
            code, out, secs = fut.result()
            failed = bool(fail_rx.search(out)) if fail_rx else code != 0
            results.append((failed, code, out, secs))
            failures += failed
            print("F" if failed else ".", end="", flush=True)
            if a.stop_after and failures >= a.stop_after:
                for f in pending:
                    f.cancel()
                break
    print()

    total = len(results)
    times = [r[3] for r in results]
    print(f"\n{total} runs: {total - failures} passed, {failures} failed ({100 * failures / total:.0f}% failure rate)")
    print(f"time per run: median {statistics.median(times):.2f}s, min {min(times):.2f}s, max {max(times):.2f}s")
    if failures:
        groups = Counter(signature(r[2]) for r in results if r[0])
        codes = Counter(str(r[1]) for r in results if r[0])
        print("exit codes of failed runs: " + ", ".join(f"{c} x{n}" for c, n in codes.most_common()))
        print(f"\n{len(groups)} distinct failure output(s), most common first:")
        for sig, n in groups.most_common(5):
            print(f"\n  x{n}:")
            for line in sig.splitlines():
                print(f"    {line[:200]}")
        example = next(r for r in results if r[0])
        print("\nlast lines of the first failed run (unmasked):")
        for line in [ln for ln in example[2].splitlines() if ln.strip()][-8:]:
            print(f"    {line[:200]}")
    if 0 < failures < total:
        print("\nThe result changes between runs: the bug (or the loop) is not deterministic.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
