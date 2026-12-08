#!/usr/bin/env python3
"""Record what a command outputs for many inputs, then prove a refactor did not change any of it.

  record  runs the command once per case and saves stdout, stderr and the exit code to a JSON file
  check   runs it again for the same cases and shows every case whose result changed (exit 1 if any)

Cases come from --cases FILE (one per line; blank lines and lines starting with # are skipped) or
--glob PATTERN (each matching file path is a case). In the command, {} is replaced by the case
(split like a shell would, so "1200 jakarta member" becomes three arguments); without {}, the case
arguments go at the end. With --stdin the case is fed on standard input instead (for --glob, the
file's content).

Usage:
    golden.py record --cases cases.txt --out golden.json -- python3 pricing_cli.py {}
    golden.py check  --golden golden.json -- python3 pricing_cli.py {}
    golden.py record --glob 'fixtures/*.csv' --stdin --out golden.json -- python3 import.py
    golden.py check  --golden golden.json --ignore '\\d{4}-\\d\\d-\\d\\dT[\\d:.]+' -- node report.js {}

Exceptions and error exits are recorded too: a refactor must keep failing the same way.
"""
import argparse
import difflib
import glob
import json
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def load_cases(a):
    if a.cases:
        with open(a.cases, encoding="utf-8") as f:
            return [ln.rstrip("\n") for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    if a.glob:
        return sorted(glob.glob(a.glob, recursive=True))
    return None


def build(cmd, case, use_stdin, from_glob):
    if use_stdin:
        data = open(case, encoding="utf-8", errors="replace").read() if from_glob else case + "\n"
        return cmd, data
    args = [case] if from_glob else shlex.split(case)
    if any("{}" in c for c in cmd):
        out = []
        for c in cmd:
            if c == "{}":
                out.extend(args)
            else:
                out.append(c.replace("{}", " ".join(shlex.quote(x) for x in args)))
        return out, None
    return cmd + args, None


def run(cmd, case, a, from_glob):
    argv, data = build(cmd, case, a.stdin, from_glob)
    try:
        p = subprocess.run(argv, input=data, capture_output=True, text=True, timeout=a.timeout, errors="replace")
        return {"case": case, "stdout": p.stdout, "stderr": p.stderr, "exit": p.returncode}
    except subprocess.TimeoutExpired:
        return {"case": case, "stdout": "", "stderr": f"timed out after {a.timeout}s", "exit": "timeout"}
    except FileNotFoundError as exc:
        sys.exit(f"Cannot run the command: {exc}")


def mask(text, patterns):
    for rx in patterns:
        text = rx.sub("<masked>", text)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["record", "check"])
    ap.add_argument("--cases", help="file with one case per line")
    ap.add_argument("--glob", help="glob of input files, each one a case")
    ap.add_argument("--stdin", action="store_true", help="feed the case (or file content) on stdin")
    ap.add_argument("--out", help="record: where to write the JSON (default golden.json)")
    ap.add_argument("--golden", help="check: the JSON written by record (default golden.json)")
    ap.add_argument("--ignore", action="append", default=[], help="regex to mask before comparing (repeatable)")
    ap.add_argument("--ignore-stderr", action="store_true", help="compare stdout and exit code only")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--show", type=int, default=5, help="check: how many changed cases to print in full")
    argv = sys.argv[1:]
    cut = argv.index("--") if "--" in argv else len(argv)
    a = ap.parse_args(argv[:cut])
    cmd = argv[cut + 1:]
    if not cmd:
        ap.error("give the command after --")
    patterns = [re.compile(p) for p in a.ignore]

    if a.mode == "record":
        cases = load_cases(a)
        if not cases:
            ap.error("record needs --cases FILE or --glob PATTERN with at least one case")
        from_glob = bool(a.glob)
        with ThreadPoolExecutor(max_workers=max(1, a.parallel)) as pool:
            results = list(pool.map(lambda c: run(cmd, c, a, from_glob), cases))
        out = a.out or "golden.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"command": cmd, "stdin": a.stdin, "from_glob": from_glob, "cases": results}, f, indent=1,
                      ensure_ascii=False)
        codes = {}
        for r in results:
            codes[r["exit"]] = codes.get(r["exit"], 0) + 1
        print(f"Recorded {len(results)} cases to {out} (exit codes: "
              + ", ".join(f"{k}: {v}" for k, v in sorted(codes.items(), key=str)) + ")")
        distinct = len({r["stdout"] for r in results})
        if distinct < max(2, len(results) // 10):
            print(f"Note: only {distinct} distinct outputs across {len(results)} cases; add cases that reach other branches.")
        return

    path = a.golden or "golden.json"
    gold = json.load(open(path, encoding="utf-8"))
    if gold["command"] != cmd:
        print(f"Note: recorded with {gold['command']}\n      checking with {cmd}", file=sys.stderr)
    a.stdin = gold.get("stdin", a.stdin)
    from_glob = gold.get("from_glob", False)
    old = gold["cases"]
    with ThreadPoolExecutor(max_workers=max(1, a.parallel)) as pool:
        new = list(pool.map(lambda r: run(cmd, r["case"], a, from_glob), old))
    changed = []
    for o, n in zip(old, new):
        fields = ["stdout", "exit"] + ([] if a.ignore_stderr else ["stderr"])
        diffs = [f for f in fields if mask(str(o[f]), patterns) != mask(str(n[f]), patterns)]
        if diffs:
            changed.append((o, n, diffs))
    for o, n, diffs in changed[: a.show]:
        print(f"--- case: {o['case']}  (changed: {', '.join(diffs)})")
        if "exit" in diffs:
            print(f"    exit {o['exit']} -> {n['exit']}")
        for f in ("stdout", "stderr"):
            if f in diffs:
                d = difflib.unified_diff(mask(o[f], patterns).splitlines(), mask(n[f], patterns).splitlines(),
                                         f"golden {f}", f"now {f}", lineterm="", n=1)
                for line in list(d)[:30]:
                    print("    " + line)
    if len(changed) > a.show:
        print(f"... and {len(changed) - a.show} more changed cases")
    print(f"{len(old) - len(changed)}/{len(old)} cases unchanged" + ("" if changed else ": behaviour preserved"))
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
