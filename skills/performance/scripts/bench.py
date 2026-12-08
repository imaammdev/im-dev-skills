#!/usr/bin/env python3
"""Time a command or an HTTP GET over many runs, save the result, and compare against a baseline.

Reports min, median, p95, max and spread of wall time (plus CPU time and peak memory for commands).
--compare tells whether the difference from a saved baseline is larger than the run-to-run noise
(Mann-Whitney U test on the samples), so "faster" is a measurement, not an impression.

Usage:
    bench.py -n 10 --warmup 2 --save before.json -- python3 report.py --month 2026-11
    # ... change one thing ...
    bench.py -n 10 --warmup 2 --compare before.json -- python3 report.py --month 2026-11
    bench.py -n 50 --url http://localhost:8000/products --header "Authorization: Bearer $T" --save before.json

To see the noise floor, compare the unchanged code against its own baseline once (an A/A run): a
"difference" of that size later is not an improvement.

A failing run (non-zero exit or HTTP status >= 400) stops the benchmark: timing a failure measures
the wrong thing. Use --allow-fail to time it anyway. Same machine, same data, same command each time.
"""
import argparse
import json
import math
import os
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

try:
    import resource
except ImportError:  # Windows
    resource = None


def pct(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def run_cmd(cmd, timeout, show):
    before = resource.getrusage(resource.RUSAGE_CHILDREN) if resource else None
    start = time.perf_counter()
    try:
        p = subprocess.run(cmd, stdout=None if show else subprocess.DEVNULL, stderr=subprocess.PIPE,
                           timeout=timeout, text=True, errors="replace")
        code, err = p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        code, err = "timeout", f"timed out after {timeout}s"
    wall = time.perf_counter() - start
    cpu = None
    if before is not None:
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return wall, cpu, code, (err or "").strip()[-500:]


def run_url(url, headers, timeout):
    req = urllib.request.Request(url, headers=headers)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read()
            code = resp.status
        err = ""
    except urllib.error.HTTPError as exc:
        code, err = exc.code, str(exc)
    except Exception as exc:  # connection refused, timeout
        code, err = "error", str(exc)
    return time.perf_counter() - start, None, code, err


def failed(code, is_url):
    return (code != 0) if not is_url else not (isinstance(code, int) and code < 400)


def summary(samples):
    s = sorted(samples)
    return {"n": len(s), "min": s[0], "median": statistics.median(s), "p95": pct(s, 0.95), "max": s[-1],
            "mean": statistics.fmean(s) if hasattr(statistics, "fmean") else statistics.mean(s),
            "stdev": statistics.stdev(s) if len(s) > 1 else 0.0}


def mann_whitney_p(a, b):
    """Two-sided p-value, normal approximation with tie correction. Good enough for n >= 5 each."""
    n1, n2 = len(a), len(b)
    combined = sorted([(v, 0) for v in a] + [(v, 1) for v in b])
    ranks, i, ties = [0.0] * len(combined), 0, 0.0
    while i < len(combined):
        j = i
        while j + 1 < len(combined) and combined[j + 1][0] == combined[i][0]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[k] = r
        t = j - i + 1
        ties += t ** 3 - t
        i = j + 1
    r1 = sum(r for r, (_, g) in zip(ranks, combined) if g == 0)
    u1 = r1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2
    n = n1 + n2
    sigma = math.sqrt(n1 * n2 / 12 * ((n + 1) - ties / (n * (n - 1)))) if n > 1 else 0
    if sigma == 0:
        return 1.0
    z = (abs(u1 - mu) - 0.5) / sigma
    return math.erfc(max(z, 0) / math.sqrt(2))


def fmt(sec):
    if sec != sec:
        return "n/a"
    if sec < 1e-3:
        return f"{sec * 1e6:.0f} µs"
    if sec < 1:
        return f"{sec * 1e3:.1f} ms"
    return f"{sec:.3f} s"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", type=int, default=10, help="measured runs (default 10)")
    ap.add_argument("--warmup", type=int, default=1, help="unmeasured runs first (caches, JIT; default 1)")
    ap.add_argument("--timeout", type=float, default=300, help="seconds per run")
    ap.add_argument("--url", help="time HTTP GET requests to this URL instead of a command")
    ap.add_argument("--header", action="append", default=[], help="'Name: value' for --url (repeatable)")
    ap.add_argument("--save", help="write samples and summary to this JSON file")
    ap.add_argument("--compare", help="compare with a JSON file written by --save")
    ap.add_argument("--allow-fail", action="store_true", help="keep timing runs that fail")
    ap.add_argument("--show-output", action="store_true", help="let the command print to the terminal")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="the command, after --")
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if bool(cmd) == bool(a.url):
        ap.error("give either a command after -- or --url")
    headers = dict(h.split(":", 1) for h in a.header)
    headers = {k.strip(): v.strip() for k, v in headers.items()}
    once = (lambda: run_url(a.url, headers, a.timeout)) if a.url else (lambda: run_cmd(cmd, a.timeout, a.show_output))

    for _ in range(a.warmup):
        _, _, code, err = once()
        if failed(code, bool(a.url)) and not a.allow_fail:
            sys.exit(f"Warmup run failed (exit/status {code}). Fix it first or use --allow-fail.\n{err}")
    walls, cpus = [], []
    for i in range(a.n):
        wall, cpu, code, err = once()
        if failed(code, bool(a.url)) and not a.allow_fail:
            sys.exit(f"Run {i + 1} failed (exit/status {code}). Fix it first or use --allow-fail.\n{err}")
        walls.append(wall)
        if cpu is not None:
            cpus.append(cpu)
        if sys.stderr.isatty():
            print(f"\r{i + 1}/{a.n}", end="", file=sys.stderr, flush=True)
    if sys.stderr.isatty():
        print("\r" + " " * 20 + "\r", end="", file=sys.stderr)

    result = {"target": a.url or " ".join(cmd), "wall": summary(walls), "samples": walls}
    if cpus:
        result["cpu"] = summary(cpus)
    if resource and not a.url:
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        result["peak_rss_mb"] = round(rss / (1024 * 1024 if sys.platform == "darwin" else 1024), 1)

    cmp = None
    if a.compare:
        base = json.load(open(a.compare))
        if base.get("target") != result["target"]:
            print(f"WARNING: baseline was for a different target:\n  {base.get('target')}", file=sys.stderr)
        bm, nm = base["wall"]["median"], result["wall"]["median"]
        p = mann_whitney_p(base["samples"], walls)
        change = (nm - bm) / bm * 100 if bm else float("nan")
        separated = (max(walls) < min(base["samples"]) or min(walls) > max(base["samples"])) and \
            max(bm, nm) / max(min(bm, nm), 1e-12) >= 1.10
        clear = p < 0.05 or separated
        verdict = ("no clear difference (within noise)" if not clear else
                   f"{bm / nm:.2f}x faster" if nm < bm else f"{nm / bm:.2f}x slower")
        cmp = {"baseline_median": bm, "median": nm, "baseline_p95": base["wall"]["p95"], "p95": result["wall"]["p95"],
               "change_pct": round(change, 1), "p_value": round(p, 4), "separated": separated, "verdict": verdict}
        result["comparison"] = cmp
    if a.save:
        with open(a.save, "w") as f:
            json.dump(result, f, indent=2)

    if a.json:
        print(json.dumps(result, indent=2))
        return
    w = result["wall"]
    print(f"{result['target']}\n{w['n']} runs: min {fmt(w['min'])}  median {fmt(w['median'])}  p95 {fmt(w['p95'])}  "
          f"max {fmt(w['max'])}  stdev {fmt(w['stdev'])} ({w['stdev'] / w['mean'] * 100 if w['mean'] else 0:.0f}% of mean)")
    if cpus:
        print(f"cpu (user+sys) median {fmt(result['cpu']['median'])}"
              + (f", peak memory {result['peak_rss_mb']} MB" if "peak_rss_mb" in result else ""))
    if cmp:
        print(f"\nvs {a.compare}: median {fmt(cmp['baseline_median'])} -> {fmt(cmp['median'])} ({cmp['change_pct']:+.1f}%), "
              f"p95 {fmt(cmp['baseline_p95'])} -> {fmt(cmp['p95'])}\n=> {cmp['verdict']} (p = {cmp['p_value']}"
              + ("; every run of one beat every run of the other" if cmp["separated"] else "") + ")")
    if w["n"] < 5:
        print("Note: fewer than 5 runs; the comparison is weak.")
    if a.save:
        print(f"saved to {a.save}")


if __name__ == "__main__":
    main()
