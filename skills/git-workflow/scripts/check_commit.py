#!/usr/bin/env python3
"""Check commit messages and PR descriptions before they are committed or pushed.

Errors (exit 1):
  - AI traces: AI co-author trailers, "Generated with ..." footers, robot emoji, chat/session links,
    "AI-generated" lines, narration about the assistant or the conversation
  - empty or vague subjects ("update", "fix", "wip", "changes", "misc")
  - subject over 72 characters
  - Conventional Commits format broken, when the repo uses it (or --conventional)
Warnings:
  - subject over 50 characters, trailing period, past or third-person verb ("Added", "Fixes")
  - no blank line after the subject, body lines over 72 columns

Usage:
    check_commit.py -m "feat: add voucher codes"
    check_commit.py --file .git/COMMIT_EDITMSG
    check_commit.py --range origin/main..HEAD          # every commit on the branch
    check_commit.py --pr-body pr.md                    # PR description: AI traces only
    check_commit.py --strip --file msg.txt              # remove AI-trace lines in place
    git log -1 --format=%B | check_commit.py -
"""
import argparse
import os
import re
import subprocess
import sys

AI_TOOLS = (r"claude|anthropic|copilot|chatgpt|openai|codex|gpt-?\d|gemini|bard|jules|google[- ]labs|cursor|codeium|"
            r"windsurf|devin|cognition|aider|tabnine|amazon q|codewhisperer|kiro|junie|jetbrains ai|\bcody\b|\bamp\b|"
            r"sweep|replit|ghostwriter|\bbolt\b|lovable|\bv0\b|qwen|deepseek|kimi|moonshot|mistral|llama|grok|\bxai\b|"
            r"opencode|goose|cline|roo ?code|continue\.dev|\bllm\b|\bai\b|\bagent\b|assistant|\[bot\]|\bbot\b|bot@|"
            r"@anthropic\.com|@openai\.com|@cursor\.(?:com|sh)|@cognition\.ai|@codeium\.com")
AI_NAMES = (r"claude(?: code)?|chatgpt|copilot|codex|gemini|cursor|windsurf|devin|aider|jules|kiro|junie|cody|cline|"
            r"an? ai(?: assistant| agent| tool)?|the ai|ai|an? llm|llm|the assistant|an? assistant|gpt-?\d\S*")
AI_LINE = re.compile(
    r"(?i)^\s*(?:"
    rf"co-?authored-?by:.*(?:{AI_TOOLS}).*"
    r"|claude-session:.*"
    rf"|.*\b(?:generated|written|created|drafted|produced|authored|made) (?:with|by|using|via) \[?(?:the help of )?(?:{AI_NAMES})\b.*"
    r"|.*\U0001F916.*"
    r"|.*claude\.ai/(?:code|chat|share)\S*.*|.*chatgpt\.com/(?:c|share)/\S*.*"
    r"|.*\b(?:ai|llm)[- ](?:generated|written|assisted|authored)\b.*"
    r"|(?:assisted|generated|written|co-developed)-by:.*|ai-assisted:.*|x-ai-\S*:.*"
    r")\s*$")
AI_PHRASE = re.compile(
    r"(?i)\b(?:as (?:you )?requested|per (?:the )?user'?s? (?:request|instructions?)|as the user (?:asked|requested)|"
    rf"i asked (?:{AI_NAMES})|(?:{AI_NAMES}) (?:wrote|generated|suggested|helped|created|drafted|implemented|refactored)|"
    rf"(?:with|using|via) (?:the help of )?(?:claude code|chatgpt|copilot|cursor|an? ai(?: assistant| agent)?|an? llm|an? assistant)\b(?! (?:api|sdk|integration|model))|"
    r"vibe[- ]coded|as an ai)\b")
AI_MENTION = re.compile(rf"(?i)\b(?:claude|chatgpt|copilot|codex|gemini|cursor|anthropic|openai|llm|ai)\b")
VAGUE = re.compile(r"(?i)^(?:\w+(?:\(.+?\))?!?:\s*)?(?:update[sd]?|fix(?:es|ed)?|changes?|wip|misc|stuff|tweaks?|"
                   r"minor (?:changes|fixes)|cleanup|refactor|commit|save|test|temp|asdf|\.+)(?: (?:files?|code|stuff|things))?\s*$")
CC_TYPES = "feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert"
CONVENTIONAL = re.compile(rf"^(?:{CC_TYPES})(?:\([\w./-]+\))?!?: \S")
PAST = re.compile(r"(?i)^(?:\w+(?:\(.+?\))?!?:\s*)?(added|fixed|updated|removed|changed|created|implemented|refactored|"
                  r"improved|renamed|moved|deleted|adds|fixes|updates|removes|changes|creates|implements|improves)\b")
IMPERATIVE = {"added": "add", "adds": "add", "fixed": "fix", "fixes": "fix", "updated": "update", "updates": "update",
              "removed": "remove", "removes": "remove", "changed": "change", "changes": "change", "created": "create",
              "creates": "create", "implemented": "implement", "implements": "implement", "refactored": "refactor",
              "improved": "improve", "improves": "improve", "renamed": "rename", "moved": "move", "deleted": "delete"}
SKIP_SUBJECT = re.compile(r"^(?:Merge (?:branch|pull request|remote-tracking)|Revert \"|fixup! |squash! |amend! )")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def repo_uses_conventional():
    root = git("rev-parse", "--show-toplevel").stdout.strip()
    if not root:
        return False
    for name in ("commitlint.config.js", "commitlint.config.cjs", "commitlint.config.mjs", "commitlint.config.ts",
                 ".commitlintrc", ".commitlintrc.json", ".commitlintrc.yml", ".commitlintrc.yaml", ".czrc"):
        if os.path.exists(os.path.join(root, name)):
            return True
    subjects = [s for s in git("log", "-30", "--format=%s").stdout.splitlines() if not SKIP_SUBJECT.match(s)]
    return len(subjects) >= 5 and sum(bool(CONVENTIONAL.match(s)) for s in subjects) / len(subjects) >= 0.6


def strip_comments(msg):
    # Drop git's own comment lines and anything below the scissors line.
    out = []
    for line in msg.splitlines():
        if line.startswith("# ------------------------ >8"):
            break
        if not line.startswith("#"):
            out.append(line)
    return "\n".join(out).strip("\n")


def check_message(msg, conventional, label=""):
    errors, warnings = [], []
    lines = strip_comments(msg).splitlines()
    for i, line in enumerate(lines, 1):
        if AI_LINE.match(line):
            errors.append(f"line {i}: AI trace: {line.strip()[:90]}")
        elif AI_PHRASE.search(line):
            errors.append(f"line {i}: talks about the assistant or the conversation: {line.strip()[:90]}")
        elif AI_MENTION.search(line):
            warnings.append(f"line {i}: mentions an AI tool; fine only if the change itself is about it: {line.strip()[:80]}")
    if label == "pr":
        return errors, warnings
    if not lines or not lines[0].strip():
        return errors + ["empty message"], warnings
    subject = lines[0].strip()
    if SKIP_SUBJECT.match(subject):
        return errors, warnings
    if VAGUE.match(subject):
        errors.append(f"subject says nothing about the change: {subject!r}")
    if len(subject) > 72:
        errors.append(f"subject is {len(subject)} characters (max 72)")
    elif len(subject) > 50:
        warnings.append(f"subject is {len(subject)} characters (aim for 50)")
    if subject.endswith("."):
        warnings.append("subject ends with a period")
    if conventional and not CONVENTIONAL.match(subject):
        errors.append(f"not Conventional Commits (type(scope): subject, types {CC_TYPES.replace('|', ', ')}): {subject!r}")
    m = PAST.match(subject)
    if m:
        word = m.group(1).lower()
        base = IMPERATIVE.get(word, word)
        warnings.append(f"use the imperative ({base!r}), not {m.group(1)!r}")
    if len(lines) > 1 and lines[1].strip():
        warnings.append("no blank line between subject and body")
    long_lines = [i for i, l in enumerate(lines[2:], 3) if len(l) > 72 and not re.search(r"https?://|^\s{4}|^\s*[|>]", l)]
    if long_lines:
        warnings.append(f"body lines over 72 columns: {', '.join(map(str, long_lines[:5]))}")
    return errors, warnings


def strip_ai(msg):
    kept = [l for l in msg.splitlines() if not AI_LINE.match(l)]
    text = "\n".join(kept).rstrip() + "\n"
    return re.sub(r"\n{3,}", "\n\n", text)


def report(name, errors, warnings):
    if not errors and not warnings:
        print(f"{name}: ok")
        return
    print(f"{name}:")
    for e in errors:
        print(f"  ERROR   {e}")
    for w in warnings:
        print(f"  warning {w}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("-m", "--message")
    src.add_argument("--file")
    src.add_argument("--range", help="git revision range, e.g. origin/main..HEAD")
    src.add_argument("--pr-body", help="file with a PR description (checked for AI traces only)")
    src.add_argument("stdin", nargs="?", help="'-' to read the message from stdin")
    ap.add_argument("--conventional", action="store_true", help="require Conventional Commits")
    ap.add_argument("--no-conventional", action="store_true", help="do not require it even if the repo uses it")
    ap.add_argument("--strip", action="store_true", help="with --file or --pr-body: remove AI-trace lines in place")
    a = ap.parse_args()

    conventional = a.conventional or (not a.no_conventional and repo_uses_conventional())
    if a.strip:
        path = a.file or a.pr_body
        if not path:
            ap.error("--strip needs --file or --pr-body")
        text = open(path, encoding="utf-8").read()
        cleaned = strip_ai(text)
        if cleaned != text:
            open(path, "w", encoding="utf-8").write(cleaned)
            print(f"removed AI-trace lines from {path}")
        return 0

    items = []
    if a.message is not None:
        items.append(("message", a.message, ""))
    elif a.file:
        items.append((a.file, open(a.file, encoding="utf-8").read(), ""))
    elif a.pr_body:
        items.append((a.pr_body, open(a.pr_body, encoding="utf-8").read(), "pr"))
    elif a.stdin == "-":
        items.append(("stdin", sys.stdin.read(), ""))
    elif a.range:
        out = git("log", "--format=%H%x1f%B%x1e", a.range)
        if out.returncode:
            sys.exit(out.stderr.strip())
        for rec in out.stdout.split("\x1e"):
            if rec.strip():
                sha, body = rec.strip().split("\x1f", 1)
                items.append((sha[:9], body, ""))
        if not items:
            print(f"no commits in {a.range}")
            return 0
    else:
        ap.error("give -m, --file, --range, --pr-body or -")

    failed = False
    for name, msg, label in items:
        errors, warnings = check_message(msg, conventional, label)
        report(name, errors, warnings)
        failed |= bool(errors)
    if conventional and not a.conventional and not a.pr_body:
        print("(Conventional Commits required: this repo uses them)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
