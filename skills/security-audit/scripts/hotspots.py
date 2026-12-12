#!/usr/bin/env python3
"""List the places in a codebase a security review should read first.

Two groups:
  entry points  routes and handlers (Express, Next.js, Flask, FastAPI, Django, Laravel, Go,
                Rails), webhooks, upload handlers, background jobs
  risky sinks   raw SQL, shell commands, eval, HTML injection, unsafe deserialization,
                server-side fetches, file paths, disabled TLS checks, weak password hashing,
                JWT without verification, permissive CORS, debug settings, mass assignment
With --secrets it also looks for hard-coded keys and tokens, printed masked.

Every hit is a place to read, not a vulnerability: follow the data to it and look for the control.

Usage:
    hotspots.py <repo or files> [--secrets] [--only sinks|entries] [--json] [--max 40]
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".php", ".go", ".rb", ".java", ".kt",
            ".cs", ".vue", ".svelte", ".astro", ".blade.php", ".twig", ".html", ".yml", ".yaml", ".toml",
            ".json", ".env", ".ini", ".cfg", ".conf", ".tf", ".sh", ".sql"}
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".next", ".nuxt", "out", "coverage",
             "__pycache__", ".venv", "venv", "env", ".mypy_cache", ".pytest_cache", "target", ".turbo",
             ".svelte-kit", "storage", "public/build"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "composer.lock", "poetry.lock", "go.sum",
              "Cargo.lock"}

ENTRIES = [
    ("route", r"\b(?:app|router|server|api)\.(?:get|post|put|patch|delete|all|use)\s*\(\s*['\"`/]"),
    ("route", r"@(?:app|router|bp|blueprint|api)\.(?:get|post|put|patch|delete|route|websocket)\s*\("),
    ("route", r"\bexport\s+(?:async\s+)?function\s+(?:GET|POST|PUT|PATCH|DELETE)\b"),
    ("route", r"\bRoute::(?:get|post|put|patch|delete|any|match|resource|apiResource)\s*\("),
    ("route", r"\b(?:path|re_path|url)\s*\(\s*r?['\"]"),
    ("route", r"\b(?:http\.HandleFunc|mux\.Handle(?:Func)?|r\.(?:GET|POST|PUT|PATCH|DELETE)|e\.(?:GET|POST|PUT|DELETE))\s*\("),
    ("route", r"\b(?:get|post|put|patch|delete)\s+['\"]/[^'\"]*['\"]\s*(?:,|=>|do\b)"),
    ("server action", r"^\s*['\"]use server['\"]"),
    ("webhook", r"(?i)webhook|callback|notification[_-]?url|/notify\b|midtrans|xendit|x-callback-token|stripe-signature"),
    ("upload", r"(?i)multer|formidable|busboy|UploadFile|request\.files|\$request->file\(|->store(?:As)?\(|FileField|multipart/form-data"),
    ("job", r"(?i)\b(?:@shared_task|@celery\.task|Queue\(|new Worker\(|cron\.schedule|->schedule\(|ShouldQueue)"),
]

SINKS = [
    ("sql built from strings", r"(?i)(?:execute|query|raw|whereRaw|selectRaw|orderByRaw|DB::(?:select|statement|raw)|\.extra)\s*\(\s*(?:f['\"]|['\"`][^'\"`]*\$\{|['\"][^'\"]*['\"]\s*(?:\+|\.|%)\s*\w)"),
    ("sql built from strings", r"(?i)['\"`]\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^'\"`]*['\"`]\s*(?:\+|\.\s*\$|%\s*[(\w])"),
    ("sql built from strings", r"(?i)f['\"]\s*(?:SELECT|INSERT|UPDATE|DELETE)\b"),
    ("nosql operator from input", r"\$where|find(?:One)?\(\s*req\.(?:body|query)"),
    ("shell command", r"\b(?:child_process|execSync|exec\(|spawn\([^)]*shell\s*:\s*true|os\.system\(|subprocess\.[a-z_]+\([^)]*shell\s*=\s*True|shell_exec\(|passthru\(|proc_open\(|popen\()"),
    ("eval / dynamic code", r"\b(?:eval|new Function|exec)\s*\((?!\s*\))|render_template_string\(|vm\.runIn"),
    ("html injection", r"innerHTML\s*=|outerHTML\s*=|insertAdjacentHTML\(|document\.write\(|dangerouslySetInnerHTML|v-html=|\{@html\s|\{!!|\|\s*safe\b|Markup\(|mark_safe\("),
    ("unsafe deserialization", r"pickle\.loads?\(|yaml\.load\((?![^)]*Loader\s*=\s*yaml\.SafeLoader)|\bunserialize\(|ObjectInputStream|Marshal\.load|node-serialize"),
    ("server-side fetch", r"(?:requests|httpx)\.(?:get|post|request)\(\s*(?!['\"]https?://)|\bfetch\(\s*(?:req\.|request\.|body\.|params\.|url\b|`\$\{)|axios\.(?:get|post)\(\s*(?!['\"`]https?://)|urlopen\(|file_get_contents\(\s*\$|Http::(?:get|post)\(\s*\$"),
    ("file path from input", r"(?:path\.join|path\.resolve|os\.path\.join|send_?[fF]ile|sendFile|readFile(?:Sync)?|open|Storage::(?:get|download))\s*\([^)]*(?:req\.|request\.|params|query|body|\$request|filename)"),
    ("archive extraction", r"extractall\(|ZipFile\(|adm-zip|unzipper|tar\.x\("),
    ("tls check disabled", r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|NODE_TLS_REJECT_UNAUTHORIZED|CURLOPT_SSL_VERIFYPEER\s*,\s*(?:false|0)"),
    ("weak password hashing", r"(?i)(?:md5|sha1|sha256)\s*\(\s*\$?(?:password|pass|pwd)|hashlib\.(?:md5|sha1|sha256)\([^)]*pass|createHash\(['\"](?:md5|sha1|sha256)['\"]\)[^;]*pass"),
    ("jwt without verification", r"jwt\.decode\([^)]*verify\s*=\s*False|options\s*=\s*\{\s*['\"]verify_signature['\"]\s*:\s*False|algorithms?\s*[:=]\s*\[?\s*['\"]none['\"]|jwt\.decode\((?![^)]*(?:secret|key|algorithms))"),
    ("permissive cors", r"Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*|origin\s*:\s*(?:true|['\"]\*['\"])|CORS_ALLOW_ALL_ORIGINS\s*=\s*True|allowed_origins['\"]?\s*=>\s*\[\s*['\"]\*"),
    ("debug on", r"(?i)\bDEBUG\s*=\s*True\b|APP_DEBUG\s*=\s*true|app\.run\([^)]*debug\s*=\s*True"),
    ("mass assignment", r"\$guarded\s*=\s*\[\s*\]|fields\s*=\s*['\"]__all__['\"]|\.(?:update|create)\(\s*req\.body\s*\)|::create\(\s*\$request->all\(\)\)|->update\(\s*\$request->all\(\)\)"),
    ("cookie flags", r"(?i)httpOnly\s*:\s*false|secure\s*:\s*false|SESSION_COOKIE_SECURE\s*=\s*False|SameSite\s*=\s*None|sameSite\s*:\s*['\"]none['\"]"),
    ("token in localStorage", r"localStorage\.setItem\(\s*['\"][^'\"]*(?:token|jwt|auth|session)"),
    ("random for secrets", r"Math\.random\(\)[^;\n]*(?:token|otp|code|secret|password)|(?:token|otp|code|secret)[^=\n]*=\s*[^;\n]*Math\.random|random\.randint\([^)]*\)[^\n]*(?:otp|token|code)"),
]

SECRETS = [
    ("aws access key", r"\b(AKIA[0-9A-Z]{16})\b"),
    ("private key", r"(-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----)"),
    ("github token", r"\b(gh[pousr]_[A-Za-z0-9]{36,})\b"),
    ("stripe key", r"\b((?:sk|rk)_live_[A-Za-z0-9]{16,})\b"),
    ("slack token", r"\b(xox[baprs]-[A-Za-z0-9-]{10,})\b"),
    ("google api key", r"\b(AIza[0-9A-Za-z_-]{35})\b"),
    ("anthropic or openai key", r"\b(sk-(?:ant-)?[A-Za-z0-9_-]{20,})\b"),
    ("midtrans server key", r"\b((?:SB-)?Mid-server-[A-Za-z0-9_-]{10,})\b"),
    ("xendit key", r"\b(xnd_(?:production|development)_[A-Za-z0-9]{20,})\b"),
    ("jwt", r"\b(eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"),
    ("assigned secret", r"(?i)\b(?:api[_-]?key|secret|password|passwd|token|server[_-]?key|client[_-]?secret)\b['\"]?\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]"),
]
PLACEHOLDER = re.compile(r"(?i)x{4,}|your[_-]|example|changeme|dummy|placeholder|<[^>]+>|\$\{|process\.env|os\.environ|getenv|test|sample|fake|\*{3,}")


def _prepare(table):
    """(kind, compiled, multiline twin). The twin searches a whole file at once to skip patterns it cannot contain."""
    out = []
    for kind, rx in table:
        c = re.compile(rx)
        out.append((kind, c, re.compile(c.pattern, c.flags | re.M)))
    return out


ENTRIES, SINKS, SECRETS = _prepare(ENTRIES), _prepare(SINKS), _prepare(SECRETS)


def mask(value):
    if len(value) <= 8:
        return "…" * 3
    return value[:4] + "…" + value[-4:]


def redact(line):
    """Mask anything that looks like a secret, so no printed line leaks one."""
    for _, rx, _m in SECRETS:
        for m in rx.finditer(line):
            if not PLACEHOLDER.search(m.group(1)):
                line = line.replace(m.group(1), mask(m.group(1)))
    return line


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") or d in {".github"}]
            for f in files:
                if f in SKIP_FILES or f.endswith((".min.js", ".map")):
                    continue
                ext = os.path.splitext(f)[1].lower()
                if ext in CODE_EXT or f.startswith(".env") or f in {"Dockerfile", "docker-compose.yml"}:
                    yield os.path.join(root, f)


def is_test(path):
    return bool(re.search(r"(?:^|/)(?:tests?|__tests__|spec|fixtures?)/|\.(?:test|spec)\.\w+$|_test\.(?:go|py)$", path))


def scan(path, want_secrets, only):
    hits = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return hits
    # Most files contain none of the patterns: test each once on the whole text, then only run
    # the ones that can match line by line.
    groups = []
    if only in (None, "entries"):
        groups.append(("entry", [(k, rx) for k, rx, m in ENTRIES if m.search(text)]))
    if only in (None, "sinks"):
        groups.append(("sink", [(k, rx) for k, rx, m in SINKS if m.search(text)]))
    groups = [g for g in groups if g[1]]
    secrets = [(k, rx) for k, rx, m in SECRETS if m.search(text)] if want_secrets else []
    if not groups and not secrets:
        return hits
    for i, line in enumerate(text.splitlines(), 1):
        if len(line) > 1500:
            continue
        for group, pats in groups:
            for kind, rx in pats:
                if rx.search(line):
                    hits.append({"group": group, "kind": kind, "file": path, "line": i, "text": redact(line.strip())[:160]})
                    break
        for kind, rx in secrets:
            m = rx.search(line)
            if m and not PLACEHOLDER.search(m.group(1)):
                shown = redact(line.strip())[:160]
                hits.append({"group": "secret", "kind": kind, "file": path, "line": i, "text": shown})
                break
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--secrets", action="store_true", help="also look for hard-coded secrets (values masked)")
    ap.add_argument("--only", choices=["sinks", "entries"])
    ap.add_argument("--max", type=int, default=40, help="hits shown per category (default 40)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    hits = []
    for f in iter_files(a.paths):
        hits += scan(f, a.secrets, a.only)
    if a.json:
        print(json.dumps(hits, indent=2))
        return 0
    if not hits:
        print("No candidates found. That does not mean the code is safe; read the entry points by hand.")
        return 0
    titles = {"entry": "Entry points (where untrusted input arrives)",
              "sink": "Risky sinks (follow input here and look for the control)",
              "secret": "Possible hard-coded secrets (masked; rotate any that are real)"}
    by = defaultdict(lambda: defaultdict(list))
    for h in hits:
        by[h["group"]][h["kind"]].append(h)
    for group in ("secret", "entry", "sink"):
        if group not in by:
            continue
        print(f"\n## {titles[group]}")
        for kind, items in sorted(by[group].items(), key=lambda kv: -len(kv[1])):
            prod = [h for h in items if not is_test(h["file"])]
            tests = len(items) - len(prod)
            print(f"\n{kind} ({len(prod)}" + (f", plus {tests} in tests" if tests else "") + "):")
            for h in prod[:a.max]:
                print(f"  {h['file']}:{h['line']}: {h['text']}")
            if len(prod) > a.max:
                print(f"  ... {len(prod) - a.max} more (use --max)")
    print(f"\n{len(hits)} candidates. Each is a place to read, not a finding.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
