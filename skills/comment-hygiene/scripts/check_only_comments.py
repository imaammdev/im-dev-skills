#!/usr/bin/env python3
"""Prove that an edit changed only comments (and docstrings), not code.

Strips comments from the old and new version of each file and compares what is left,
ignoring whitespace. Python files are compared by syntax tree with docstrings removed.

Usage:
    check_only_comments.py OLD_FILE NEW_FILE
    check_only_comments.py --git [REV] [-- PATH ...]    # REV (default HEAD) vs working tree

Exit status: 0 = only comments/whitespace changed, 1 = code changed (diff printed),
2 = usage error.
"""
import ast
import difflib
import os
import re
import subprocess
import sys

HASH = {".py", ".sh", ".bash", ".zsh", ".rb", ".yaml", ".yml", ".toml", ".r", ".pl", ".ps1",
        ".mk", ".cfg", ".ini", ".conf", ".nix", ".ex", ".exs", ".dockerfile"}
SLASH = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java", ".kt", ".kts", ".c", ".h",
         ".cc", ".cpp", ".hpp", ".cs", ".rs", ".swift", ".php", ".scala", ".dart", ".scss", ".less",
         ".css", ".groovy", ".zig"}
DASH = {".sql", ".lua", ".hs", ".elm"}
MARKUP = {".html", ".htm", ".xml", ".svg", ".vue", ".svelte", ".astro"}
SPECIAL = {"Dockerfile": ".dockerfile", "Makefile": ".mk"}


def ext_of(path):
    return SPECIAL.get(os.path.basename(path), os.path.splitext(path)[1].lower())


def strip_python(src):
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return None, f"does not parse: {exc}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree, include_attributes=False), None


def strip_c_like(src, line_marks=("//",), block=("/*", "*/"), quotes="\"'`"):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in quotes:
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
            continue
        if block and src.startswith(block[0], i):
            j = src.find(block[1], i + len(block[0]))
            i = n if j == -1 else j + len(block[1])
            out.append(" ")
            continue
        mark = next((m for m in line_marks if src.startswith(m, i)), None)
        if mark == "#" and i > 0 and not src[i - 1].isspace():
            mark = None  # ${#arr[@]}, url#frag: not a comment
        if mark and not (mark == "//" and i > 0 and src[i - 1] == ":"):  # keep http://
            j = src.find("\n", i)
            i = n if j == -1 else j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def normalize(path, src):
    ext = ext_of(path)
    if ext == ".py":
        return strip_python(src)
    if ext in SLASH:
        text = strip_c_like(src)
    elif ext in HASH:
        text = "\n".join(l for l in strip_c_like(src, ("#",), None, "\"'").split("\n"))
    elif ext in DASH:
        text = strip_c_like(src, ("--",), ("/*", "*/") if ext == ".sql" else None, "\"'")
    elif ext in MARKUP:
        text = re.sub(r"<!--.*?-->", " ", src, flags=re.S)
        text = re.sub(r"(<script\b[^>]*>)(.*?)(</script>)", lambda m: m.group(1) + strip_c_like(m.group(2)) + m.group(3),
                      text, flags=re.S | re.I)
        text = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + strip_c_like(m.group(2), (), ("/*", "*/")) + m.group(3),
                      text, flags=re.S | re.I)
    else:
        return None, f"unsupported file type {ext or '(none)'}: compare by hand"
    return re.sub(r"\s+", " ", text).strip(), None


def compare(path, old, new):
    a, err_a = normalize(path, old)
    b, err_b = normalize(path, new)
    if err_a or err_b:
        return f"{path}: {err_b or err_a}"
    if a == b:
        return None
    # Show where the code differs, on a token level for readability.
    ta, tb = re.findall(r"\w+|\S", a), re.findall(r"\w+|\S", b)
    diff = [d for d in difflib.unified_diff(ta, tb, lineterm="", n=4) if not d.startswith(("---", "+++"))]
    return f"{path}: CODE CHANGED\n    " + " ".join(diff[:60])


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    results = []
    if argv[:1] == ["--git"]:
        rest = argv[1:]
        rev = "HEAD"
        if rest and rest[0] != "--":
            rev, rest = rest[0], rest[1:]
        paths = rest[1:] if rest[:1] == ["--"] else rest
        try:
            changed = git("diff", "--name-only", rev, "--", *paths).split()
        except subprocess.CalledProcessError as exc:
            print(exc.stderr.strip(), file=sys.stderr)
            return 2
        if not changed:
            print("No changed files.")
            return 0
        for f in changed:
            if not os.path.exists(f):
                results.append(f"{f}: deleted")
                continue
            try:
                old = git("show", f"{rev}:{f}")
            except subprocess.CalledProcessError:
                results.append(f"{f}: new file (nothing to compare)")
                continue
            r = compare(f, old, open(f, encoding="utf-8", errors="replace").read())
            results.append(r or f"{f}: only comments/whitespace changed")
    elif len(argv) == 2:
        old = open(argv[0], encoding="utf-8", errors="replace").read()
        new = open(argv[1], encoding="utf-8", errors="replace").read()
        r = compare(argv[1], old, new)
        results.append(r or f"{argv[1]}: only comments/whitespace changed")
    else:
        print(__doc__)
        return 2
    print("\n".join(results))
    bad = [r for r in results if "CODE CHANGED" in r or "does not parse" in r or "deleted" in r]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
