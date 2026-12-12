#!/usr/bin/env python3
"""Map an unfamiliar repository from its files, without running any of its code.

Reports: languages; the stage the project looks to be in (design, in development, released or deployed)
with the evidence; package managers, lockfiles and pinned runtimes; commands declared in manifests
(package.json, Makefile, justfile, pyproject, composer, deno, Compose services, Procfile); what CI
runs; tests and the likely framework; entry points; docs and agent instructions; env var names from
.env.example; the most-changed files in the last 6 months; scripts that look destructive; and README
commands that point at scripts, targets or files that do not exist (a stale README).

Usage:
    map_repo.py [repo]            # default: current folder
    map_repo.py . --json
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "env", "__pycache__", "dist", "build", ".next",
             ".nuxt", "target", "coverage", ".mypy_cache", ".pytest_cache", ".tox", ".idea", ".vscode", "out",
             ".turbo", ".svelte-kit", "storage", ".gradle", ".worktrees", "site-packages"}
LANG = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".php": "PHP",
        ".java": "Java", ".kt": "Kotlin", ".cs": "C#", ".swift": "Swift", ".dart": "Dart", ".ex": "Elixir",
        ".exs": "Elixir", ".scala": "Scala", ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".vue": "Vue",
        ".svelte": "Svelte", ".sql": "SQL", ".sh": "Shell", ".html": "HTML", ".css": "CSS", ".scss": "CSS"}
LOCKS = {"package-lock.json": "npm", "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "bun.lockb": "bun",
         "bun.lock": "bun", "poetry.lock": "poetry", "uv.lock": "uv", "Pipfile.lock": "pipenv", "go.sum": "go",
         "Cargo.lock": "cargo", "composer.lock": "composer", "Gemfile.lock": "bundler", "mix.lock": "mix"}
PINS = [".nvmrc", ".node-version", ".python-version", ".tool-versions", ".ruby-version", "rust-toolchain",
        "rust-toolchain.toml", ".java-version", ".go-version"]
DOCS = ["README.md", "README.rst", "README", "CONTRIBUTING.md", "AGENTS.md", "CLAUDE.md", ".cursorrules",
        ".github/copilot-instructions.md", "CHANGELOG.md", "ARCHITECTURE.md", "docs/onboarding.md"]
ENTRY_NAMES = ["main.py", "app.py", "manage.py", "wsgi.py", "asgi.py", "server.py", "cli.py", "__main__.py",
               "main.go", "server.js", "server.ts", "index.js", "index.ts", "app.js", "app.ts", "main.ts",
               "main.js", "artisan", "Program.cs", "main.rs", "config/routes.rb", "routes/web.php",
               "routes/api.php", "next.config.js", "next.config.mjs", "vite.config.ts", "vite.config.js"]
DESTRUCTIVE = re.compile(r"\b(reset|drop|truncate|seed|migrate|deploy|release|publish|destroy|nuke|wipe|purge|"
                         r"flush|prod|production)\b|terraform\s+(apply|destroy)|kubectl\s+(apply|delete)|rm\s+-rf|"
                         r"--force\b|helm\s+(install|upgrade)|db:(drop|reset|seed)|migrate:fresh", re.I)


def read(path, limit=2_000_000):
    try:
        if os.path.getsize(path) > limit:
            return ""
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def list_files(root):
    if os.path.isdir(os.path.join(root, ".git")):
        p = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard"], capture_output=True,
                           text=True, errors="replace")
        if p.returncode == 0:
            return sorted(f for f in p.stdout.splitlines() if f and os.path.isfile(os.path.join(root, f)))
    out = []
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in names:
            out.append(os.path.relpath(os.path.join(dirpath, n), root))
    return sorted(out)


def toml_load(text):
    if tomllib:
        try:
            return tomllib.loads(text)
        except Exception:
            return {}
    return {}


def make_targets(text):
    targets = []
    for m in re.finditer(r"^([A-Za-z0-9][\w.-]*)\s*:(?!=)([^\n]*)\n((?:\t[^\n]*\n?)*)", text, re.M):
        name = m.group(1)
        if name.startswith(".") or "%" in name:
            continue
        recipe = [ln.strip().lstrip("@") for ln in m.group(3).splitlines() if ln.strip()]
        targets.append((name, "; ".join(recipe)[:160]))
    return targets


def just_recipes(text):
    out = []
    for m in re.finditer(r"^@?([A-Za-z_][\w-]*)(?:\s+[^\n:=]*)?:(?!=)[^\n]*\n((?:[ \t]+[^\n]*\n?)*)", text, re.M):
        body = [ln.strip() for ln in m.group(2).splitlines() if ln.strip()]
        out.append((m.group(1), "; ".join(body)[:160]))
    return out


def compose_services(text):
    m = re.search(r"^services:\s*\n((?:[ \t]+[^\n]*\n?|\n)*)", text, re.M)
    if not m:
        return []
    return re.findall(r"^  ([A-Za-z0-9_.-]+):", m.group(1), re.M)


def ci_commands(root, files):
    cmds = []
    for f in files:
        if not (f.startswith(".github/workflows/") and f.endswith((".yml", ".yaml"))) and \
                f not in (".gitlab-ci.yml", ".circleci/config.yml", "bitbucket-pipelines.yml", "Jenkinsfile"):
            continue
        text = read(os.path.join(root, f))
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            ln = lines[i]
            m = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", ln)
            if m:
                indent, val = len(m.group(1)), m.group(2).strip()
                if val in ("|", ">", "|-", ">-", ""):
                    i += 1
                    while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
                        if lines[i].strip():
                            cmds.append((f, lines[i].strip()))
                        i += 1
                    continue
                cmds.append((f, val.strip("'\"")))
            m = re.match(r"^\s*-\s+(?!uses:|name:|run:)(.+)$", ln)
            if m and f in (".gitlab-ci.yml", "bitbucket-pipelines.yml"):
                cmds.append((f, m.group(1).strip()))
            m = re.search(r"\bsh\s+['\"](.+?)['\"]", ln)
            if m and f == "Jenkinsfile":
                cmds.append((f, m.group(1)))
            m = re.search(r"uses:\s*(actions/setup-[\w-]+)@\S+", ln)
            if m:
                cmds.append((f, "(" + m.group(1) + ")"))
            i += 1
    return cmds


def churn(root, files):
    p = subprocess.run(["git", "-C", root, "log", "--since=6.months", "--name-only", "--pretty=format:"],
                       capture_output=True, text=True, errors="replace")
    if p.returncode != 0:
        return []
    existing = set(files)
    c = Counter(f for f in p.stdout.splitlines() if f in existing and not any(f.endswith(k) for k in LOCKS))
    top = c.most_common(10)
    return top if top and top[0][1] > 1 else []


DEPLOY_FILES = {"fly.toml", "vercel.json", "netlify.toml", "render.yaml", "Procfile", "app.yaml", "railway.json",
                "railway.toml", "wrangler.toml", "serverless.yml", "serverless.yaml", "Capfile", "skaffold.yaml",
                "docker-compose.prod.yml", "docker-compose.production.yml"}
DEPLOY_DIRS = re.compile(r"^(?:k8s|kubernetes|helm|charts|deploy|deployment|infra|terraform)/.+\.(?:ya?ml|tf)$")
DEPLOY_STEP = re.compile(r"\b(?:flyctl|vercel|netlify|kubectl|helm|terraform apply|docker push|npm publish|"
                         r"twine upload|cargo publish|gh release|aws s3 sync|gcloud (?:app|run) deploy)\b")
MIGRATION = re.compile(r"(?:^|/)(?:migrations|db/migrate|alembic/versions|prisma/migrations/[^/]+)/"
                       r"(?!__init__)[^/]+\.(?:py|sql|rb|php|js|ts)$")
RELEASE_TAG = re.compile(r"^v?\d+\.\d+")


def stage(root, files, code_files, test_files, has_ci):
    """Guess how far along the project is. The guess decides nothing by itself: it is evidence to confirm."""
    def git(*args):
        p = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, errors="replace")
        return p.stdout.strip() if p.returncode == 0 else ""

    signals = sorted(f for f in files if f.count("/") <= 1 and os.path.basename(f) in DEPLOY_FILES)
    signals += sorted({f.split("/")[0] + "/" for f in files if DEPLOY_DIRS.match(f)})
    for f in files:
        if re.match(r"\.github/workflows/[^/]+\.ya?ml$|\.gitlab-ci\.yml$", f):
            name = os.path.basename(f).lower()
            if re.search(r"deploy|release|publish", name) or DEPLOY_STEP.search(read(os.path.join(root, f))):
                signals.append(f"{f} (deploys or publishes)")
    tags = [t for t in git("tag", "--list").splitlines() if RELEASE_TAG.match(t)]
    if tags:
        signals.append(f"{len(tags)} release tag{'s' if len(tags) != 1 else ''}")
    commits = git("rev-list", "--count", "HEAD")
    first = min(git("log", "--max-parents=0", "--format=%as").split() or [""])
    migrations = sum(1 for f in files if MIGRATION.search(f))
    if not code_files:
        guess, why = "design", "no source code yet"
    elif signals:
        guess, why = "released or deployed", ", ".join(signals[:5])
    else:
        guess, why = "in development", "source code, but no deploy config, publish step or release tag found"
    facts = []
    if commits:
        facts.append(f"{commits} commit{'s' if commits != '1' else ''}" + (f" since {first[:7]}" if first else ""))
    facts.append(f"{migrations} migration file{'s' if migrations != 1 else ''}")
    facts.append(f"{test_files} test file{'s' if test_files != 1 else ''}")
    facts.append("CI" if has_ci else "no CI")
    return {"guess": guess, "why": why, "signals": signals, "commits": int(commits or 0),
            "first_commit": first, "release_tags": len(tags), "migrations": migrations, "facts": facts}


def readme_checks(root, files, scripts, targets, recipes):
    text = read(os.path.join(root, "README.md")) or read(os.path.join(root, "README"))
    if not text:
        return []
    fileset = set(files)
    blocks = re.findall(r"```[\w-]*\n(.*?)```", text, re.S) + re.findall(r"`([^`\n]+)`", text)
    issues = []
    for block in blocks:
        for raw in block.splitlines():
            cmd = raw.strip().lstrip("$ ").strip()
            for m in re.finditer(r"\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?([\w:.-]+)", cmd):
                name = m.group(1)
                builtin = {"install", "i", "ci", "test", "start", "add", "exec", "dlx", "x", "init", "create", "run"}
                if name not in builtin and scripts is not None and name not in scripts:
                    issues.append(f"README runs `{cmd}` but package.json has no script '{name}'")
            for m in re.finditer(r"\bmake\s+([\w.-]+)", cmd):
                if targets is not None and m.group(1) not in targets:
                    issues.append(f"README runs `{cmd}` but the Makefile has no target '{m.group(1)}'")
            for m in re.finditer(r"\bjust\s+([\w-]+)", cmd):
                if recipes is not None and m.group(1) not in recipes:
                    issues.append(f"README runs `{cmd}` but the justfile has no recipe '{m.group(1)}'")
            for m in re.finditer(r"(?:^|\s)(?:python3?|node|bash|sh|php|ruby|go run|deno run|bun|uv run|poetry run)"
                                 r"\s+(?:-m\s+)?([\w./-]+\.(?:py|js|ts|mjs|sh|php|rb|go))\b", cmd):
                if m.group(1).lstrip("./") not in fileset:
                    issues.append(f"README runs `{cmd}` but {m.group(1)} does not exist")
            for m in re.finditer(r"(?:^|\s)\./([\w./-]+)", cmd):
                if m.group(1) not in fileset and not os.path.isdir(os.path.join(root, m.group(1))):
                    issues.append(f"README runs `{cmd}` but ./{m.group(1)} does not exist")
    return sorted(set(issues))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.repo)
    files = [f for f in list_files(root) if not any(part in SKIP_DIRS for part in f.split("/")[:-1])]
    has = lambda name: name in files
    R = {"root": root, "files": len(files)}

    langs = Counter()
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext in LANG:
            langs[LANG[ext]] += 1
    R["languages"] = langs.most_common(8)

    R["lockfiles"] = {f: LOCKS[os.path.basename(f)] for f in files if os.path.basename(f) in LOCKS and "/" not in f}
    R["runtime_pins"] = {p: read(os.path.join(root, p)).strip()[:80] for p in PINS if has(p)}

    commands, scripts, targets, recipes = [], None, None, None
    if has("package.json"):
        try:
            pkg = json.loads(read(os.path.join(root, "package.json")) or "{}")
        except ValueError:
            pkg = {}
        scripts = pkg.get("scripts", {}) or {}
        pm = (pkg.get("packageManager") or "").split("@")[0] or next(
            (v for k, v in R["lockfiles"].items() if v in ("npm", "pnpm", "yarn", "bun")), "npm")
        for k, v in scripts.items():
            commands.append(("package.json", f"{pm} run {k}", v))
        if pkg.get("engines"):
            R["runtime_pins"]["package.json engines"] = json.dumps(pkg["engines"])
        if pkg.get("workspaces"):
            R["workspaces"] = pkg["workspaces"]
    for mk in ("Makefile", "makefile", "GNUmakefile"):
        if has(mk):
            targets = {}
            for t, recipe in make_targets(read(os.path.join(root, mk))):
                targets[t] = recipe
                commands.append((mk, f"make {t}", recipe))
    if has("justfile") or has("Justfile"):
        jf = "justfile" if has("justfile") else "Justfile"
        recipes = {}
        for t, body in just_recipes(read(os.path.join(root, jf))):
            recipes[t] = body
            commands.append((jf, f"just {t}", body))
    if has("pyproject.toml"):
        text = read(os.path.join(root, "pyproject.toml"))
        py = toml_load(text)
        for k, v in (py.get("project", {}).get("scripts", {}) or {}).items():
            commands.append(("pyproject.toml", k, f"entry point {v}"))
        for k, v in (py.get("tool", {}).get("poetry", {}).get("scripts", {}) or {}).items():
            commands.append(("pyproject.toml", f"poetry run {k}", f"entry point {v}"))
        tools = sorted(py.get("tool", {}).keys()) if py else re.findall(r"^\[tool\.([\w-]+)", text, re.M)
        if tools:
            R["python_tools"] = sorted(set(tools))
        rp = py.get("project", {}).get("requires-python") if py else None
        if rp:
            R["runtime_pins"]["requires-python"] = rp
    if has("composer.json"):
        try:
            for k, v in (json.loads(read(os.path.join(root, "composer.json"))).get("scripts", {}) or {}).items():
                commands.append(("composer.json", f"composer run {k}", json.dumps(v)[:120]))
        except ValueError:
            pass
    for dj in ("deno.json", "deno.jsonc"):
        if has(dj):
            try:
                for k, v in (json.loads(re.sub(r"//[^\n]*", "", read(os.path.join(root, dj)))).get("tasks", {}) or {}).items():
                    commands.append((dj, f"deno task {k}", v))
            except ValueError:
                pass
    for f in files:
        if re.fullmatch(r"(docker-)?compose(\.[\w-]+)?\.ya?ml", os.path.basename(f)) and "/" not in f:
            R.setdefault("compose_services", {})[f] = compose_services(read(os.path.join(root, f)))
    if has("Procfile"):
        for ln in read(os.path.join(root, "Procfile")).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                commands.append(("Procfile", k.strip(), v.strip()))
    for f in ("go.mod", "Cargo.toml", "Gemfile", "pom.xml", "build.gradle", "build.gradle.kts", "mix.exs",
              "requirements.txt", "requirements-dev.txt", "setup.py", "tox.ini", "noxfile.py", "Dockerfile"):
        if has(f):
            R.setdefault("manifests", []).append(f)
    if has("go.mod"):
        m = re.search(r"^module\s+(\S+)", read(os.path.join(root, "go.mod")), re.M)
        if m:
            R["go_module"] = m.group(1)
    R["commands"] = commands
    R["ci"] = ci_commands(root, files)

    test_files = [f for f in files if re.search(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$|_test\.(go|py)$|"
                                                r"\.(test|spec)\.[jt]sx?$|Test\.(java|php|kt)$|_spec\.rb$", f)]
    fw = []
    pkg_text = read(os.path.join(root, "package.json"))
    pyproj = read(os.path.join(root, "pyproject.toml"))
    if has("pytest.ini") or has("conftest.py") or any(f.endswith("conftest.py") for f in files) or "[tool.pytest" in pyproj:
        fw.append("pytest")
    elif any(f.endswith(".py") for f in test_files):
        fw.append("unittest or pytest (no pytest config found)")
    for name in ("vitest", "jest", "mocha", "playwright", "cypress"):
        if re.search(rf'"{name}"|"@{name}', pkg_text) or any(os.path.basename(f).startswith(f"{name}.config") for f in files):
            fw.append(name)
    if any(f.endswith("_test.go") for f in files):
        fw.append("go test")
    if has("phpunit.xml") or has("phpunit.xml.dist"):
        fw.append("phpunit")
    if has(".rspec"):
        fw.append("rspec")
    R["tests"] = {"files": len(test_files), "frameworks": fw,
                  "folders": sorted({f.split("/")[0] for f in test_files if "/" in f})[:8]}

    entries = [f for f in files if f in ENTRY_NAMES or any(f.endswith("/" + n) and f.count("/") <= 2 for n in ENTRY_NAMES)
               or re.fullmatch(r"cmd/[\w-]+/main\.go", f) or re.fullmatch(r"bin/[\w.-]+", f)]
    R["entry_points"] = entries[:20]
    R["docs"] = [d for d in DOCS if has(d)] + sorted({f.split("/")[0] + "/" for f in files if f.startswith(("docs/", "doc/"))})
    R["adr"] = [f for f in files if re.search(r"(^|/)(adr|adrs|decisions)/", f, re.I)][:10]
    envs = {}
    for f in files:
        if re.fullmatch(r"(.*/)?\.env\.(example|sample|template|dist)", f):
            envs[f] = re.findall(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=", read(os.path.join(root, f)), re.M)
    R["env_examples"] = envs
    R["most_changed_6mo"] = churn(root, files)

    risky = []
    for src, name, body in commands:
        if DESTRUCTIVE.search(name) or DESTRUCTIVE.search(body or ""):
            risky.append(f"{src}: {name}  ->  {body}"[:200])
    for f in files:
        if re.match(r"(scripts|bin|tools|ops)/", f) and DESTRUCTIVE.search(re.sub(r"[_.-]", " ", os.path.basename(f))):
            risky.append(f"{f}")
    R["looks_destructive"] = risky
    R["readme_mismatches"] = readme_checks(root, files, scripts, targets, recipes)
    sizes = []
    for f in files:
        if os.path.basename(f) in LOCKS:
            continue
        try:
            sizes.append((os.path.getsize(os.path.join(root, f)), f))
        except OSError:
            pass
    R["largest_files"] = [(f, s) for s, f in sorted(sizes, reverse=True)[:5]]
    R["stage"] = stage(root, files, sum(langs.values()), R["tests"]["files"], bool(R["ci"]))

    if a.json:
        print(json.dumps(R, indent=2, default=list))
        return
    out = print
    out(f"# {root}  ({len(files)} files)\n")
    out("Languages: " + (", ".join(f"{k} ({v})" for k, v in R["languages"]) or "none detected"))
    if R["lockfiles"]:
        out("Lockfiles: " + ", ".join(f"{k} ({v})" for k, v in R["lockfiles"].items()))
    if R.get("manifests"):
        out("Other manifests: " + ", ".join(R["manifests"]))
    if R["runtime_pins"]:
        out("Runtime pins: " + "; ".join(f"{k}: {v}" for k, v in R["runtime_pins"].items()))
    if R.get("python_tools"):
        out("Python tool config: " + ", ".join(R["python_tools"]))
    if R.get("workspaces"):
        out(f"Workspaces: {R['workspaces']}")
    st = R["stage"]
    out(f"\n## Stage (a guess from the files; confirm it when a decision depends on it)\n  {st['guess']}: {st['why']}")
    out("  " + ", ".join(st["facts"]))
    out("\n## Declared commands")
    for src, name, body in commands or [("", "(none found)", "")]:
        out(f"  {name:<28} {body[:110]}" + (f"   [{src}]" if src else ""))
    out("\n## CI runs")
    for f, c in R["ci"] or [("", "(no CI config found)")]:
        out(f"  {c[:130]}" + (f"   [{f}]" if f else ""))
    if R.get("compose_services"):
        for f, s in R["compose_services"].items():
            out(f"\nCompose services ({f}): {', '.join(s)}")
    t = R["tests"]
    out(f"\n## Tests\n  {t['files']} test files in {', '.join(t['folders']) or '-'}; framework: "
        f"{', '.join(t['frameworks']) or 'unknown'}")
    out("\n## Entry points\n  " + (", ".join(R["entry_points"]) or "none obvious"))
    out("\n## Docs and agent instructions\n  " + (", ".join(R["docs"]) or "none"))
    if R["adr"]:
        out("  ADRs: " + ", ".join(R["adr"]))
    for f, names in R["env_examples"].items():
        out(f"\nEnv vars ({f}): " + ", ".join(names))
    if R["most_changed_6mo"]:
        out("\n## Most changed in the last 6 months")
        for f, n in R["most_changed_6mo"]:
            out(f"  {n:>4}  {f}")
    if R["looks_destructive"]:
        out("\n## Read before running (look destructive)")
        for r in R["looks_destructive"]:
            out("  " + r)
    if R["readme_mismatches"]:
        out("\n## README may be stale")
        for r in R["readme_mismatches"]:
            out("  " + r)
    out("\nNothing was run. Verify each command before writing it down as working.")


if __name__ == "__main__":
    main()
