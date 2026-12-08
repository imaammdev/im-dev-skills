#!/usr/bin/env python3
"""List outdated direct dependencies across ecosystems, grouped by how big the jump is.

Detects the project's ecosystems and runs each one's own command (nothing is installed or changed):
  npm / pnpm   npm outdated --json, pnpm outdated --format json
  Python       <python> -m pip list --outdated --format=json, filtered to the packages declared in
               requirements*.txt or pyproject.toml when those exist
  Go           go list -m -u -json all (direct requirements only)
  Composer     composer outdated --direct --format=json
  Bundler      bundle outdated --parseable
Groups: major, minor, patch. A minor bump of a 0.x version counts as major (semver allows breaking
changes there). Also prints the security audit command for each ecosystem found.

Usage:
    outdated.py [project]                       # default: current folder
    outdated.py . --python .venv/bin/python     # check the project's virtualenv, not the system Python
    outdated.py . --pip-args "--no-index --find-links ./wheels"
    outdated.py . --json
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys

AUDIT = {"npm": "npm audit", "pnpm": "pnpm audit", "python": "pip-audit (pip install pip-audit)",
         "go": "govulncheck ./... (go install golang.org/x/vuln/cmd/govulncheck@latest)",
         "composer": "composer audit", "bundler": "bundle audit (gem install bundler-audit)"}


def run(cmd, cwd):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=300)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return None, "", f"{cmd[0]} not found"
    except subprocess.TimeoutExpired:
        return None, "", f"{' '.join(cmd)} timed out"


def vparts(v):
    nums = re.findall(r"\d+", (v or "").split("+")[0].split("-")[0])
    return [int(n) for n in nums[:3]] + [0] * (3 - len(nums[:3]))


def kind(current, latest):
    c, l = vparts(current), vparts(latest)
    if l <= c:
        return None
    if l[0] != c[0]:
        return "major"
    if c[0] == 0 and l[1] != c[1]:
        return "major"
    if l[1] != c[1]:
        return "minor"
    return "patch"


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def declared_python(root):
    names = set()
    for f in os.listdir(root):
        if re.fullmatch(r"requirements[\w.-]*\.(txt|in)", f):
            for ln in open(os.path.join(root, f), encoding="utf-8", errors="replace"):
                ln = ln.split("#")[0].strip()
                m = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)", ln)
                if m and not ln.startswith("-"):
                    names.add(norm(m.group(1)))
    pp = os.path.join(root, "pyproject.toml")
    if os.path.exists(pp):
        text = open(pp, encoding="utf-8", errors="replace").read()
        for block in re.findall(r"dependencies\s*=\s*\[(.*?)\]", text, re.S):
            names.update(norm(n) for n in re.findall(r"[\"']([A-Za-z0-9][A-Za-z0-9._-]*)", block))
        m = re.search(r"\[tool\.poetry\.dependencies\](.*?)(\n\[|\Z)", text, re.S)
        if m:
            names.update(norm(n) for n in re.findall(r"^([A-Za-z0-9][\w.-]*)\s*=", m.group(1), re.M) if n != "python")
    return names


def check_node(root, pm, notes):
    cmd = ["pnpm", "outdated", "--format", "json"] if pm == "pnpm" else ["npm", "outdated", "--json"]
    code, out, err = run(cmd, root)
    if code is None:
        notes.append(err)
        return []
    try:
        data = json.loads(out or "{}")
    except ValueError:
        notes.append(f"{' '.join(cmd)}: could not parse output: {err.strip()[:200]}")
        return []
    rows = []
    for name, info in data.items():
        info = info[0] if isinstance(info, list) else info
        cur = info.get("current") or info.get("wanted")
        rows.append({"ecosystem": pm, "name": name, "current": cur, "latest": info.get("latest"),
                     "wanted": info.get("wanted"), "dev": "dev" in str(info.get("type", info.get("dependencyType", "")))})
    return rows


def check_python(root, python, pip_args, notes):
    cmd = [python, "-m", "pip", "list", "--outdated", "--format=json", "--disable-pip-version-check"] + pip_args
    code, out, err = run(cmd, root)
    if code is None or code != 0:
        notes.append(f"pip list --outdated failed: {err.strip()[:300]}")
        return []
    declared = declared_python(root)
    rows = []
    for item in json.loads(out or "[]"):
        if declared and norm(item["name"]) not in declared:
            continue
        rows.append({"ecosystem": "python", "name": item["name"], "current": item["version"],
                     "latest": item["latest_version"]})
    if not declared:
        notes.append("python: no requirements*.txt or pyproject dependencies found; listing everything installed "
                     f"in {python}")
    return rows


def check_go(root, notes):
    code, out, err = run(["go", "list", "-m", "-u", "-json", "all"], root)
    if code is None or code != 0:
        notes.append(f"go list failed: {err.strip()[:300]}")
        return []
    rows, dec = [], json.JSONDecoder()
    i = 0
    while i < len(out):
        while i < len(out) and out[i].isspace():
            i += 1
        if i >= len(out):
            break
        obj, i = dec.raw_decode(out, i)
        if obj.get("Main") or obj.get("Indirect") or not obj.get("Update"):
            continue
        rows.append({"ecosystem": "go", "name": obj["Path"], "current": obj.get("Version"),
                     "latest": obj["Update"].get("Version")})
    return rows


def check_composer(root, notes):
    code, out, err = run(["composer", "outdated", "--direct", "--format=json"], root)
    if code is None:
        notes.append(err)
        return []
    try:
        data = json.loads(out or "{}")
    except ValueError:
        notes.append(f"composer outdated: could not parse output: {err.strip()[:200]}")
        return []
    return [{"ecosystem": "composer", "name": p["name"], "current": p.get("version"), "latest": p.get("latest")}
            for p in data.get("installed", [])]


def check_bundler(root, notes):
    code, out, err = run(["bundle", "outdated", "--parseable"], root)
    if code is None:
        notes.append(err)
        return []
    rows = []
    for ln in out.splitlines():
        m = re.match(r"(\S+) \(newest ([^,]+), installed ([^,)]+)", ln)
        if m:
            rows.append({"ecosystem": "bundler", "name": m.group(1), "current": m.group(3), "latest": m.group(2)})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--python", help="Python interpreter whose packages to check (default: .venv/bin/python if it "
                                     "exists, else this Python)")
    ap.add_argument("--pip-args", default="", help="extra arguments for pip list, e.g. an index or --find-links")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    has = lambda f: os.path.exists(os.path.join(root, f))
    rows, notes, found = [], [], []

    if has("package.json"):
        pm = "pnpm" if has("pnpm-lock.yaml") else "npm"
        if has("yarn.lock"):
            notes.append("yarn.lock found: run `yarn outdated` (classic) or `yarn upgrade-interactive` (berry) yourself")
        else:
            found.append(pm)
            rows += check_node(root, pm, notes)
    py_markers = [f for f in os.listdir(root) if re.fullmatch(r"requirements[\w.-]*\.(txt|in)", f)]
    if py_markers or has("pyproject.toml") or has("setup.py"):
        found.append("python")
        venv = next((p for p in (".venv/bin/python", "venv/bin/python", ".venv/Scripts/python.exe")
                     if has(p)), None)
        python = a.python or (os.path.join(root, venv) if venv else sys.executable)
        rows += check_python(root, python, shlex.split(a.pip_args), notes)
    if has("go.mod"):
        found.append("go")
        rows += check_go(root, notes)
    if has("composer.json"):
        found.append("composer")
        rows += check_composer(root, notes)
    if has("Gemfile"):
        found.append("bundler")
        rows += check_bundler(root, notes)
    if has("Cargo.toml"):
        notes.append("Cargo.toml found: run `cargo outdated` (cargo install cargo-outdated) and `cargo audit`")

    for r in rows:
        r["kind"] = kind(r["current"], r["latest"]) or "other"
    order = {"major": 0, "minor": 1, "patch": 2, "other": 3}
    rows.sort(key=lambda r: (order[r["kind"]], r["ecosystem"], r["name"].lower()))

    if a.json:
        print(json.dumps({"ecosystems": found, "outdated": rows, "audit": {k: AUDIT[k] for k in found if k in AUDIT},
                          "notes": notes}, indent=2))
        return
    if not found:
        print("No supported manifest found (package.json, requirements*.txt, pyproject.toml, go.mod, composer.json, Gemfile).")
    for k in ("major", "minor", "patch", "other"):
        group = [r for r in rows if r["kind"] == k]
        if not group:
            continue
        title = {"major": "MAJOR: one at a time, read every changelog in between",
                 "minor": "MINOR: small batches, check for deprecations and changed defaults",
                 "patch": "PATCH: batch, run the tests", "other": "OTHER (could not compare versions)"}[k]
        print(f"\n{title}")
        for r in group:
            extra = f" (wanted {r['wanted']})" if r.get("wanted") and r["wanted"] not in (r["current"], r["latest"]) else ""
            print(f"  {r['name']:<32} {r['current']} -> {r['latest']}{extra}   [{r['ecosystem']}{', dev' if r.get('dev') else ''}]")
    if found and not rows:
        print("Everything checked is up to date.")
    if found:
        print("\nSecurity audit: " + "; ".join(AUDIT[k] for k in found if k in AUDIT))
    for n in notes:
        print("NOTE: " + n)


if __name__ == "__main__":
    main()
