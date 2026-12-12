#!/usr/bin/env python3
"""List code comments that are likely noise, so each can be cut, kept, or rewritten.

A hit is a candidate, not a verdict. Flags: decorative banners, emoji, step-by-step
narration, comments that repeat the next line of code, changelog notes, AI leftovers,
placeholder stubs, and commented-out code.

Usage:
    scan_comments.py PATH [PATH ...] [--json]
"""
import argparse
import json
import os
import re
import sys

HASH = {".py", ".sh", ".bash", ".zsh", ".rb", ".yaml", ".yml", ".toml", ".r", ".pl", ".ps1",
        ".dockerfile", ".mk", ".cfg", ".ini", ".conf", ".nix", ".ex", ".exs"}
SLASH = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java", ".kt", ".kts", ".c", ".h",
         ".cc", ".cpp", ".hpp", ".cs", ".rs", ".swift", ".php", ".scala", ".dart", ".scss", ".less",
         ".css", ".vue", ".svelte", ".astro", ".groovy", ".zig"}
DASH = {".sql", ".lua", ".hs", ".elm"}
MARKUP = {".html", ".htm", ".xml", ".svg", ".vue", ".svelte", ".astro", ".md"}
SPECIAL = {"Dockerfile": ".dockerfile", "Makefile": ".mk"}
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".next", "out", "coverage", "vendor",
             ".venv", "venv", "__pycache__", "target", ".svelte-kit", ".worktrees", ".claude", "site-packages"}

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌]")
BANNER = re.compile(r"([=\-*#~_+/\\]|[─-╿▀-▟])\1{5,}")
NARRATION = re.compile(
    r"^(?:step\s*\d+\s*[:.)-]|first,? (?:we|let'?s)|now,? (?:we|let'?s)|next,? (?:we|let'?s)|then,? we|"
    r"finally,? we|here,? we|here'?s|let'?s |we (?:now|then|first|will|can now)|"
    r"this (?:function|method|class|code|block|line|section|component) (?:is used to|will|handles|is responsible for|basically))",
    re.I)
# Past tense or an explicit marker: "Updated to use X", "Fixed bug where". An imperative description
# ("Update the device info") is not a changelog note, and neither is "Fixed-size buffer".
CHANGELOG = re.compile(
    r"^(?:(?:updated|changed|fixed|added|modified|refactored|removed|renamed|moved|replaced|improved|"
    r"optimi[sz]ed|previously)(?=[\s:,])|fix(?:es)?:|new:|now (?:uses|returns|handles|supports)\b|"
    r"was (?:changed|updated)\b|update to (?:use|support)\b|change(?:d)? from\b|"
    r"replaces the (?:old|previous|original)\b|no longer (?:uses|needed|required)\b|"
    r"[(\[](?:new|updated|fixed|changed)[)\]])", re.I)
AI_LEFTOVER = re.compile(
    r"\b(?:as requested|as you (?:asked|requested)|per your request|you can (?:now )?(?:replace|adjust|customi[sz]e|modify) this|"
    r"feel free to|i(?:'ve| have) (?:added|updated|changed)|for (?:better|improved) (?:readability|clarity|maintainability)|"
    r"clean(?:er)? and (?:readable|maintainable)|robust (?:and|error handling)|best practices?|enhanced? (?:error handling|functionality)|"
    r"(?:this|the) (?:above|below) code)\b", re.I)
STUB = re.compile(
    r"\b(?:todo:? implement|implement (?:this|me|logic here)|your (?:code|logic) here|add (?:your|more) .{0,20}here|"
    r"rest of (?:the )?(?:code|implementation)|\.\.\. ?existing code|placeholder (?:implementation|logic))\b", re.I)
CODE_LIKE = re.compile(
    r"(?:^\s*(?:return|if|for|while|const|let|var|def|class|import|from|print|console\.\w+|await)\b.*[(:=;{]|"
    r"[;{}]\s*$|^\s*[\w.\[\]]+\s*(?:=|\+=|-=|==)\s*[\w\"'(\[{-]|^\s*\w+(?:\.\w+)*\(.*\)\s*;?\s*$)")
STOP = {"the", "a", "an", "to", "of", "and", "or", "in", "on", "for", "with", "by", "is", "it", "this",
        "that", "we", "be", "as", "at", "from", "into", "then", "get", "value", "variable", "each", "all",
        "our", "your", "here", "its", "given", "current", "simply", "just"}


def lang_of(path):
    base = os.path.basename(path)
    if base in SPECIAL:
        return SPECIAL[base]
    return os.path.splitext(path)[1].lower()


def comments(path, text):
    """Yield (line_number, comment_text, next_code_line) for each comment line."""
    ext = lang_of(path)
    lines = text.split("\n")
    in_block = False
    prev_comment = False
    for i, line in enumerate(lines):
        s = line.strip()
        body = None
        if ext in MARKUP and "<!--" in s:
            body = re.sub(r"<!--|-->", "", s).strip()
        elif ext in SLASH:
            if in_block:
                body = s.rstrip("*/").lstrip("*").strip()
                if "*/" in s:
                    in_block = False
            elif s.startswith("/*") or s.startswith("/**"):
                body = s.lstrip("/*").rstrip("*/").strip()
                in_block = "*/" not in s[2:]
            else:
                m = re.search(r"(?:^|\s)//+(.*)$", line)
                if m and not re.search(r"https?:$", line[:m.start() + 1]) and line[:m.start()].count('"') % 2 == 0 \
                        and line[:m.start()].count("'") % 2 == 0 and line[:m.start()].count("`") % 2 == 0:
                    body = m.group(1).strip()
        elif ext in HASH:
            if s.startswith("#!"):
                continue
            m = re.search(r"(?:^|\s)#+(.*)$", line)
            if m and line[:m.start()].count('"') % 2 == 0 and line[:m.start()].count("'") % 2 == 0:
                body = m.group(1).strip()
        elif ext in DASH:
            m = re.search(r"(?:^|\s)--+(.*)$", line)
            if m:
                body = m.group(1).strip()
        if body is None:
            prev_comment = False
            continue
        cont = prev_comment
        # The line after a divider starts a new comment, not a continuation of the divider.
        prev_comment = not (BANNER.search(body) or not re.search(r"[A-Za-z0-9]", body))
        nxt = ""
        before = line.split(body)[0] if body else line
        before = re.sub(r"(#+|//+|/\*+|--+|<!--)\s*$", "", before.rstrip()).strip()
        if before:  # inline comment: it describes this line
            prev_comment = False
            yield i + 1, body, before, cont
            continue
        for j in range(i + 1, min(i + 4, len(lines))):
            cand = lines[j].strip()
            if cand and not cand.startswith(("#", "//", "/*", "*", "--", "<!--")):
                nxt = cand
                break
        yield i + 1, body, nxt, cont


ABBREV = {"max": "maximum", "min": "minimum", "num": "number", "cnt": "count", "init": "initialize",
          "cfg": "config", "conf": "configuration", "msg": "message", "btn": "button", "idx": "index",
          "len": "length", "str": "string", "arr": "array", "obj": "object", "res": "response",
          "req": "request", "err": "error", "val": "value", "tmp": "temporary", "db": "database",
          "url": "address", "fn": "function", "cb": "callback", "auth": "authentication"}
OPS = [(r"\+=|\+\+", ("increment", "increase", "add", "plus")), (r"-=|--", ("decrement", "decrease", "subtract")),
       (r"\breturn\b", ("return", "returns")), (r"\bfor\b|\.forEach|\.map\(", ("loop", "iterate", "over", "through")),
       (r"\bif\b", ("check", "whether")), (r"(?<![=!<>])=(?!=)", ("set", "assign", "store", "define", "create")),
       (r"\bimport\b|\brequire\(", ("import", "load")), (r"\bnew\b", ("create", "instantiate")),
       (r"\bprint|console\.log|log\(", ("print", "log", "output"))]


def ident_words(code):
    parts = re.findall(r"[A-Za-z][A-Za-z0-9]*", code)
    out = set()
    for p in parts:
        for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", p):
            w = w.lower()
            out.add(w)
            if w in ABBREV:
                out.add(ABBREV[w])
    for rx, ws in OPS:
        if re.search(rx, code):
            out.update(ws)
    return out


def restates(comment, code):
    if not code:
        return False
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", comment)]
    content = [w for w in words if w not in STOP and len(w) > 2]
    if not content or len(words) > 7:
        return False
    ids = ident_words(code)
    stems = {w.rstrip("s") for w in ids} | {w[:5] for w in ids if len(w) > 5}
    hit = sum(1 for w in content if w in ids or w.rstrip("s") in stems or w[:5] in stems
              or (w.endswith("ing") and w[:-3] in ids) or (w.endswith("e") and w[:-1] in ids))
    return hit / len(content) >= 0.6


PROSE = re.compile(r"(?:\b[A-Za-z']{2,}\b,?\s+){4}[A-Za-z']{2,}")


def classify(body, nxt, cont=False):
    kinds = []
    if BANNER.search(body) or (body and not re.search(r"[A-Za-z0-9]", body) and len(body) >= 3):
        kinds.append("banner")
    if EMOJI.search(body):
        kinds.append("emoji")
    if not cont and NARRATION.search(body):
        kinds.append("narration")
    if not cont and CHANGELOG.search(body):
        kinds.append("changelog")
    if AI_LEFTOVER.search(body):
        kinds.append("ai-leftover")
    if STUB.search(body):
        kinds.append("stub")
    if CODE_LIKE.search(body) and len(body) > 3 and not PROSE.search(body):
        kinds.append("commented-out-code")
    elif restates(body, nxt):
        kinds.append("restates-code")
    return kinds


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for f in sorted(files):
                ext = lang_of(f)
                if ext in HASH | SLASH | DASH | MARKUP and not f.endswith(".min.js") and ext != ".md":
                    yield os.path.join(root, f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--max", type=int, default=100, help="hits to print (default 100; 0 = all)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    hits, total = [], 0
    for path in iter_files(args.paths):
        if not os.path.exists(path):
            print(f"not found: {path}", file=sys.stderr)
            return 2
        text = open(path, encoding="utf-8", errors="replace").read()
        for lineno, body, nxt, cont in comments(path, text):
            total += 1
            kinds = classify(body, nxt, cont)
            if kinds:
                hits.append({"file": path, "line": lineno, "kinds": kinds, "comment": body[:140],
                             "next_code": nxt[:100]})
    if args.json:
        print(json.dumps({"comment_lines": total, "hits": hits}, ensure_ascii=False, indent=2))
        return 0
    if not hits:
        print(f"No noise found in {total} comment lines.")
        return 0
    kinds, files = {}, {}
    for h in hits:
        files[h["file"]] = files.get(h["file"], 0) + 1
        for k in h["kinds"]:
            kinds[k] = kinds.get(k, 0) + 1
    print(f"{len(hits)} of {total} comment lines flagged in {len(files)} files: "
          + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])))
    if len(files) > 3:
        top = sorted(files.items(), key=lambda kv: -kv[1])[:5]
        print("Most hits: " + ", ".join(f"{f} ({n})" for f, n in top))
    shown = hits if args.max <= 0 else hits[:args.max]
    for h in shown:
        extra = f"   -> next: {h['next_code']}" if "restates-code" in h["kinds"] else ""
        print(f"{h['file']}:{h['line']}: [{', '.join(h['kinds'])}] {h['comment']}{extra}")
    rest = len(hits) - len(shown)
    if rest:
        print(f"... {rest} more not shown. Narrow the paths, or pass --max 0 for all of them (--json for machine output).")
    print("Candidates, not verdicts: cut, rewrite to say why, or keep. Commented-out code: confirm before deleting.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
