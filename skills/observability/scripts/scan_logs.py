#!/usr/bin/env python3
"""Find logging that leaks secrets or personal data, and logging that will not help on call.

Looks at log and print calls in Python, JavaScript/TypeScript, Go, PHP, Ruby, Java/Kotlin:
  high    secrets in a log call: password, token, OTP, PIN, CVV, card number, NIK/KTP, NPWP,
          Authorization header, cookie, API key, session id
  medium  personal data (email, phone/no_hp, address/alamat, birth date), whole request bodies,
          headers or webhook payloads dumped, swallowed exceptions, errors logged without their
          stack trace, metric labels with unbounded values (user_id, order_id, email, raw path)
  low     unstructured f-string/template messages in a logger, leftover print/console.log
Names are matched outside string literals, so "password reset requested" as a message is fine,
while logger.info("login", extra={"password": pw}) is not. Every hit is a place to read.

Usage:
    scan_logs.py src/ [--include-tests] [--json] [--min medium]
"""
import argparse
import json
import os
import re
import sys

EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".php", ".rb", ".java", ".kt"}
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", "dist", "build", "target",
             "coverage", ".next", "migrations", ".worktrees", ".claude", "site-packages"}
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+$|_test\.(go|py)$|\.(test|spec)\.[jt]sx?$|"
                       r"Test\.(java|kt|php)$|_spec\.rb$")
LOG_CALL = re.compile(
    r"\b(?:(?:self\.|this\.|cls\.|app\.|ctx\.|c\.)?(?:_?logger|_?log|LOG|LOGGER|logging|slog|log4j|Rails\.logger)"
    r"\.(?P<lvl>debug|info|warn|warning|error|exception|critical|fatal|trace|notice|Print|Printf|Println|Fatal|Fatalf|"
    r"Info|Infof|Infow|Warn|Warnf|Warnw|Error|Errorf|Errorw|Debug|Debugf|Debugw|log)"
    r"|console\.(?P<clvl>log|info|warn|error|debug)|Log::(?P<plvl>info|error|warning|debug|critical|notice)"
    r"|\$this->logger->(?P<p2lvl>info|error|warning|debug)|(?P<print>print|println|error_log|var_dump|print_r|"
    r"System\.out\.println|System\.err\.println|fmt\.Print(?:ln|f)?|puts|pp))\s*\(")
SECRET = {"password", "passwd", "pwd", "secret", "token", "apikey", "otp", "pin", "cvv", "cvc", "nik", "ktp",
          "npwp", "authorization", "cookie", "cookies", "sessionid", "session", "jwt", "bearer", "privatekey",
          "cardnumber", "pan", "accesstoken", "refreshtoken", "clientsecret"}
PERSONAL = {"email", "phone", "nohp", "hp", "msisdn", "whatsapp", "wa", "address", "alamat", "dob", "birthdate",
            "birthday", "tanggallahir", "ibukandung", "mothermaiden", "passport", "ssn", "fullname", "namalengkap"}
DUMP = re.compile(r"^(?:req|request|ctx\.request|r|c)\.(?:body|data|json|form|headers|POST|GET|cookies|params|"
                  r"get_json\(\)|all\(\)|input\(\))$|^(?:payload|body|headers|raw_body|rawBody|webhook|event|"
                  r"request|req|formData)$", re.I)
WRAPPERS = re.compile(r"^(?:json\.dumps|JSON\.stringify|str|repr|dict|vars|json_encode|print_r|var_export|"
                      r"fmt\.Sprintf\(\"%\+?v\",?)\((.*)\)$")
STRING_LIT = re.compile(r'(?P<pre>(?<![\w])[fFrRbBuU]{0,2})(?P<q>"""|\'\'\'|"|\'|`)(?P<body>(?:\\.|(?!(?P=q)).)*?)(?P=q)', re.S)
LABELS = re.compile(r"\.labels?\((?P<a>[^)]*)\)|\.(?:tags|attributes)\s*\((?P<b>[^)]*)\)|labels\s*:\s*\{(?P<c>[^}]*)\}")
UNBOUNDED = re.compile(r"(user|customer|order|session|request|trace|account|device)_?id|email|phone|\burl\b|"
                       r"\bpath\b|request\.path|req\.(url|path|originalUrl)", re.I)


def parts(identifier):
    """customer.emailAddress -> {'customer', 'email', 'address', 'emailaddress', ...}"""
    out = set()
    for seg in re.split(r"[.\[\]'\"$>-]+", identifier):
        if not seg:
            continue
        words = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", seg.replace("_", " "))
        words = [w.lower() for w in words]
        out.update(words)
        out.add(seg.lower().replace("_", ""))
        for i in range(len(words) - 1):
            out.add(words[i] + words[i + 1])
    return out


def call_text(text, start):
    i, depth, quote = start, 1, None
    while i < len(text) and depth:
        c = text[i]
        if quote:
            if c == "\\":
                i += 1
            elif text.startswith(quote, i):
                i += len(quote) - 1
                quote = None
        elif text.startswith('"""', i) or text.startswith("'''", i):
            quote = text[i:i + 3]
            i += 2
        elif c in "\"'`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        i += 1
    return text[start:i - 1]


def split_args(args):
    out, depth, cur, quote = [], 0, "", None
    for c in args:
        if quote:
            cur += c
            if c == quote:
                quote = None
            continue
        if c in "\"'`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def code_outside_strings(args):
    """Identifiers outside string literals, plus the code inside f-string {..} and template ${..}."""
    pieces = []

    def keep(m):
        body = m.group("body")
        if re.match(r"\s*:(?!:)", m.string[m.end():]) and re.fullmatch(r"[\w.-]{1,40}", body):
            return " " + body.replace("-", "_") + " "  # a dict/JSON key names what is logged: {"otp": code}
        if "f" in m.group("pre").lower():
            pieces.extend(re.findall(r"\{([^{}]+)\}", body))
        if m.group("q") == "`":
            pieces.extend(re.findall(r"\$\{([^{}]+)\}", body))
        if m.group("q") in ("'", '"') and "%" not in body and "{" not in body and "$" in body:  # PHP "$email"
            pieces.extend(re.findall(r"\$(\w+(?:->\w+)*)", body))
        return " "
    rest = STRING_LIT.sub(keep, args)
    return rest + " " + " ".join(pieces)


def scan(path, text, include_prints):
    findings = []
    lines = text.splitlines()
    add = lambda pos, sev, code, msg: findings.append(
        {"path": path, "line": text.count("\n", 0, pos) + 1, "severity": sev, "code": code, "message": msg,
         "snippet": lines[text.count("\n", 0, pos)].strip()[:140]})

    for m in LOG_CALL.finditer(text):
        args = call_text(text, m.end())
        lvl = (m.group("lvl") or m.group("clvl") or m.group("plvl") or m.group("p2lvl") or "").lower()
        is_print = bool(m.group("print"))
        code = code_outside_strings(args)
        idents = re.findall(r"[A-Za-z_$][\w$]*(?:(?:\.|->|\[['\"])[\w$]+['\"]?\]?)*", code)
        secret_hits, personal_hits = set(), set()
        for ident in idents:
            p = parts(ident)
            if p & SECRET and not re.search(r"(?i)(mask|redact|hash|last4|len|length|count|exists|present|valid|"
                                            r"type|expires|expiry|ttl|id$)", ident):
                secret_hits.add(ident)
            elif p & PERSONAL and not re.search(r"(?i)(mask|redact|hash|domain|verified|count|len|type)", ident):
                personal_hits.add(ident)
        for arg in split_args(args):
            inner = arg
            w = WRAPPERS.match(arg)
            if w:
                inner = w.group(1).strip()
            inner = re.sub(r"^\*\*|^\.\.\.", "", inner)
            if DUMP.match(inner) or re.search(r"(?i)(request|req)\.(body|headers|json|data)\b(?!\.)|\bpayload\b(?!\.|\[)",
                                              code_outside_strings(arg)):
                add(m.start(), "medium", "dumps-whole-object",
                    f"logs `{arg[:60]}` wholesale: bodies, headers and payloads carry personal data and tokens; "
                    "log chosen fields")
                break
        if secret_hits:
            add(m.start(), "high", "secret-in-log", "secret-looking value in a log call: " + ", ".join(sorted(secret_hits)))
        if personal_hits:
            add(m.start(), "medium", "personal-data-in-log",
                "personal data in a log call (mask it or log an internal id): " + ", ".join(sorted(personal_hits)))
        if lvl in ("error", "errorf", "critical", "fatal") and not is_print:
            if re.search(r"\b(str|String)\((e|err|exc|ex|error)\)|\{(e|err|exc|ex|error)!?s?\}|\b(e|err|exc|ex|error)\.message\b"
                         r"|%s['\"]?\s*,\s*(e|err|exc|ex)\b", args) and "exc_info" not in args and "stack" not in args:
                add(m.start(), "medium", "error-without-stack",
                    "error logged as a string loses the stack trace: logger.exception(...) / exc_info=True / pass the error object")
        if not is_print and m.group("lvl") and re.match(r"\s*f[\"']", args):
            add(m.start(), "low", "unstructured-message",
                "values baked into an f-string message: use a stable message plus fields (extra=..., key=value)")
        if not is_print and m.group("lvl") and re.match(r"\s*`[^`]*\$\{", args):
            add(m.start(), "low", "unstructured-message",
                "values baked into a template message: use a stable message plus an object of fields")
        if (is_print or m.group("clvl") in ("log", "debug")) and include_prints:
            add(m.start(), "low", "print-in-source", "print/console output in source: debug leftover, or use the logger")

    for m in re.finditer(r"except(?:\s+[\w.,() ]+(?:\s+as\s+\w+)?)?\s*:\s*(?:\n\s*)?pass\b", text):
        add(m.start(), "medium", "swallowed-exception", "exception swallowed with pass: handle it, or log and re-raise")
    for m in re.finditer(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}", text):
        add(m.start(), "medium", "swallowed-exception", "empty catch block: handle it, or log and rethrow")
    for m in re.finditer(r"if\s+err\s*!=\s*nil\s*\{\s*\}", text):
        add(m.start(), "medium", "swallowed-exception", "error ignored: handle or return it")
    for m in LABELS.finditer(text):
        body = m.group("a") or m.group("b") or m.group("c") or ""
        u = UNBOUNDED.search(body)
        if u:
            add(m.start(), "medium", "unbounded-metric-label",
                f"metric label `{u.group(0)}` has unbounded values: each value is a new time series; "
                "use a route template or status class")
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--include-tests", action="store_true")
    ap.add_argument("--no-prints", action="store_true", help="do not report print/console.log")
    ap.add_argument("--min", choices=["low", "medium", "high"], default="low")
    ap.add_argument("--max", type=int, default=60, help="findings to print, most severe first (default 60; 0 = all)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    order = {"high": 0, "medium": 1, "low": 2}
    files = []
    for p in a.paths:
        if os.path.isfile(p):
            files.append(p)
            continue
        for root, dirs, names in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            files += [os.path.join(root, n) for n in sorted(names) if os.path.splitext(n)[1] in EXT]
    results = []
    for f in files:
        if TEST_PATH.search(f.replace(os.sep, "/")) and not a.include_tests:
            continue
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        results += scan(f, text, not a.no_prints)
    results = [r for r in results if order[r["severity"]] <= order[a.min]]
    results.sort(key=lambda r: (order[r["severity"]], r["path"], r["line"]))
    if a.json:
        print(json.dumps(results, indent=2))
    else:
        counts = {sev: sum(1 for r in results if r["severity"] == sev) for sev in order}
        print(f"{len(files)} files: {counts['high']} high, {counts['medium']} medium, {counts['low']} low")
        codes = {}
        for r in results:
            codes[r["code"]] = codes.get(r["code"], 0) + 1
        if results:
            print("By kind: " + ", ".join(f"{k} {v}" for k, v in sorted(codes.items(), key=lambda kv: -kv[1])) + "\n")
        shown = results if a.max <= 0 else results[:a.max]
        for r in shown:
            print(f"{r['path']}:{r['line']}  {r['severity'].upper():<6} {r['code']}\n    {r['message']}\n    {r['snippet']}")
        rest = len(results) - len(shown)
        if rest:
            print(f"\n... {rest} more not shown (the least severe). Narrow the paths, raise --min, "
                  "or pass --max 0 for all of them (--json for machine output).")
    sys.exit(1 if any(r["severity"] == "high" for r in results) else 0)


if __name__ == "__main__":
    main()
