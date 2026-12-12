#!/usr/bin/env python3
"""Check every skill in this repository against the rules the collection promises.

Run it before committing a change to any skill; CI runs it too.

Per skill:
  frontmatter   only name and description, single-line, valid for strict YAML parsers
                (no ": " or " #" inside a value: one such colon made an installer skip a whole skill)
  name          not the name or alias of a Claude Code command: a skill installed in ~/.claude/skills
                replaces the built-in command of the same name
  description   at most 600 characters, and its trigger sentence ("Use ...") starts in the first 250,
                because agents load every description in every session and drop what does not fit
  SKILL.md      at most 150 lines; every scripts/, references/ and assets/ file it names exists,
                and every file in those folders is named somewhere in the skill
  commands      script paths written as <this skill's folder>/scripts/x.py, and every --flag shown
                after a script name is one the script accepts
  scripts       Python 3.9 syntax, standard library only, --help exits 0
  evals         at least two cases, each with case.yaml (name = folder), prompt.md, graders, and
                the scaffold script it names
Repository:
  README and CREDITS list every skill and script; both manifests carry the same version;
  the README's skill count matches.

Usage:
    python3 tools/check_skills.py            # exit 1 if anything fails
    python3 tools/check_skills.py --quiet    # only problems
"""
import argparse
import ast
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_LINES, MAX_DESC, TRIGGER_BY = 150, 600, 250
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
                "twenty-one", "twenty-two", "twenty-three", "twenty-four", "twenty-five"]
# Claude Code's commands, bundled skills and their aliases, from https://code.claude.com/docs/en/commands
# (read 2026-12-12, Claude Code 2.1.346). A personal or project skill with one of these names replaces the
# built-in ("Your skill, unless Claude Code reserves the name"), and ship, ship-local and steward never load.
CLAUDE_CODE_NAMES = set("""
access add-dir advisor agents allowed-tools android app artifact-capabilities artifact-diagramming artifacts
auto-mode-setup autocompact autofix-pr background bashes batch bg branch btw bug cd changelog checkpoint
checkup chrome claude-api claude-approvals claude-in-chrome clear code-review color compact config context
continue copy cost dataviz debug deep-research design design-login design-sync desktop diff doctor effort
eval-builder exit export fast feedback fewer-permission-prompts focus fork goal heapdump help hooks ide import
init insights install-github-app install-slack-app ios keybindings list-agents login logout loop mcp memory
mobile model motion new output-style passes peers permissions plan plugin plugin-authoring powerup pr-comments
privacy-settings proactive quit radio rate-limit-options rc recap release-notes reload-plugins reload-skills
remote-control remote-env rename reset restart resume review rewind routines run run-skill-generator sandbox
schedule scroll-speed security-review settings setup-bedrock setup-vertex share ship ship-local simplify
skill-doctor skills slides stats status statusline steward stickers stop subtask tasks team-onboarding teleport
terminal-setup theme tp tui ultraplan ultrareview undo update update-config upgrade usage usage-credits verify
vim voice web-setup whiteboard workflow-authoring workflows
""".split())
# Python 3.10+ knows its own standard library; on 3.9 the import check is skipped.
STDLIB = set(getattr(sys, "stdlib_module_names", ()))
OPTIONAL_IMPORTS = {"playwright", "yaml"}     # optional, documented in the README's requirements


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def frontmatter(text):
    """(dict, problems) using rules stricter than YAML, so every parser agrees."""
    problems = []
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return {}, ["no frontmatter block"]
    block = text[4:text.index("\n---\n", 4)]
    data = {}
    for line in block.split("\n"):
        m = re.match(r"^([a-z][a-z-]*): (.+)$", line)
        if not m:
            problems.append("frontmatter line is not 'key: single-line value': %r" % line[:50])
            continue
        key, val = m.group(1), m.group(2)
        if ": " in val or val.endswith(":"):
            problems.append("%s contains ': ' (strict YAML parsers reject it; use a semicolon or period)" % key)
        if " #" in val:
            problems.append("%s contains ' #' (YAML reads the rest as a comment)" % key)
        if val[0] in "\"'[]{}>|*&!%@`#-?":
            problems.append("%s starts with %r, which YAML treats specially" % (key, val[0]))
        data[key] = val
    try:
        import yaml
        try:
            parsed = yaml.safe_load(block)
            if parsed != data:
                problems.append("PyYAML reads the frontmatter differently from the plain text")
        except yaml.YAMLError as e:
            problems.append("PyYAML rejects the frontmatter: %s" % str(e).splitlines()[0])
    except ImportError:
        pass
    return data, problems


def flags_shown(segment):
    """--flags in the text after a script name, ignoring quoted strings, $(...) and what follows ' -- '."""
    segment = re.sub(r"\$\([^)]*\)|\"[^\"]*\"|'[^']*'", " ", segment)
    segment = re.split(r"\s--\s|\s#\s|\||&&|;|`", segment)[0]
    return re.findall(r"(?<![\w-])(--[a-z][a-z0-9-]+)", segment)


def check_skill(d, readme, credits):
    name = os.path.basename(d.rstrip("/"))
    bad = []
    skill_md = os.path.join(d, "SKILL.md")
    text = read(skill_md)
    fm, problems = frontmatter(text)
    bad += problems
    if set(fm) != {"name", "description"}:
        bad.append("frontmatter keys are %s, expected name and description" % sorted(fm))
    if fm.get("name") != name:
        bad.append("name %r does not match folder" % fm.get("name"))
    if name in CLAUDE_CODE_NAMES:
        bad.append("name is also Claude Code's /%s: installed in ~/.claude/skills it replaces that command" % name)
    desc = fm.get("description", "")
    if len(desc) > MAX_DESC:
        bad.append("description is %d characters (max %d)" % (len(desc), MAX_DESC))
    m = re.search(r"\b(?:Use|Skip)\b", desc)
    if not m or m.start() > TRIGGER_BY:
        bad.append("description should say when to use it within the first %d characters" % TRIGGER_BY)
    lines = text.count("\n") + 1
    if lines > MAX_LINES:
        bad.append("SKILL.md is %d lines (max %d): move detail to references/" % (lines, MAX_LINES))

    docs = [skill_md] + sorted(glob.glob(os.path.join(d, "references", "*")))
    all_text = "\n".join(read(p) for p in docs)
    for ref in sorted(set(re.findall(r"`((?:scripts|references|assets)/[\w./-]+)`", all_text))):
        if not os.path.exists(os.path.join(d, ref)):
            bad.append("names %s, which does not exist" % ref)
    for sub in ("scripts", "references", "assets"):
        for f in sorted(glob.glob(os.path.join(d, sub, "*"))):
            base = os.path.basename(f)
            if base == "__pycache__":
                continue
            if base not in all_text and not (sub == "assets" and "assets/" in text):
                bad.append("%s/%s is never mentioned in the skill" % (sub, base))

    scripts = {os.path.basename(p): p for p in sorted(glob.glob(os.path.join(d, "scripts", "*.py")))}
    sources = {n: read(p) for n, p in scripts.items()}
    for doc in docs:
        for ln, line in enumerate(read(doc).splitlines(), 1):
            where = "%s:%d" % (os.path.relpath(doc, d), ln)
            if re.search(r"python3? +(?:\./)?scripts/", line):
                bad.append("%s runs a script by relative path; write <this skill's folder>/scripts/..." % where)
            for sname, src in sources.items():
                if sname not in line:
                    continue
                for flag in flags_shown(line.split(sname, 1)[1]):
                    if '"%s"' % flag not in src and "'%s'" % flag not in src:
                        bad.append("%s shows %s for %s, which the script does not accept" % (where, flag, sname))

    for sname, path in scripts.items():
        src = sources[sname]
        try:
            tree = ast.parse(src, feature_version=(3, 9))
        except SyntaxError as e:
            bad.append("%s is not valid Python 3.9: %s" % (sname, e))
            continue
        if STDLIB:
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    mods = [node.module]
                for mod in mods:
                    top = mod.split(".")[0]
                    if top not in STDLIB and top not in OPTIONAL_IMPORTS:
                        bad.append("%s imports %s, which is not in the standard library" % (sname, top))
        r = subprocess.run([sys.executable, path, "--help"], capture_output=True, text=True)
        if r.returncode != 0 or not r.stdout.strip():
            bad.append("%s --help exits %d" % (sname, r.returncode))
        if sname not in readme and sname not in credits:
            bad.append("%s is not listed in README.md or CREDITS.md" % sname)

    cases = sorted(glob.glob(os.path.join(d, "evals", "*", "")))
    if len(cases) < 2:
        bad.append("has %d eval cases (need at least 2)" % len(cases))
    for c in cases:
        cname = os.path.basename(c.rstrip("/"))
        case_yaml = os.path.join(c, "case.yaml")
        if not os.path.exists(case_yaml):
            bad.append("evals/%s has no case.yaml" % cname)
            continue
        ctext = read(case_yaml)
        if not re.search(r"^name: %s\s*$" % re.escape(cname), ctext, re.M):
            bad.append("evals/%s/case.yaml name does not match its folder" % cname)
        if "expected_outcome:" not in ctext:
            bad.append("evals/%s/case.yaml has no expected_outcome" % cname)
        m = re.search(r"scaffold_script: *(\S+)", ctext)
        if m:
            script = os.path.join(c, m.group(1))
            if not os.path.exists(script):
                bad.append("evals/%s names scaffold %s, which does not exist" % (cname, m.group(1)))
            elif subprocess.run(["bash", "-n", script], capture_output=True).returncode != 0:
                bad.append("evals/%s/%s has a shell syntax error" % (cname, m.group(1)))
        if not os.path.exists(os.path.join(c, "prompt.md")):
            bad.append("evals/%s has no prompt.md" % cname)
        graders = glob.glob(os.path.join(c, "graders", "*.md"))
        if not graders:
            bad.append("evals/%s has no graders" % cname)
        for g in graders:
            if not re.match(r"---\ntype: \w+\n", read(g)):
                bad.append("evals/%s/graders/%s has no type in its frontmatter" % (cname, os.path.basename(g)))

    if "skills/%s/SKILL.md" % name not in readme:
        bad.append("is not in the README tables")
    if "`%s`" % name not in credits:
        bad.append("is not in CREDITS.md")
    return name, len(desc), lines, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true", help="print only problems")
    a = ap.parse_args()
    readme, credits = read(os.path.join(ROOT, "README.md")), read(os.path.join(ROOT, "CREDITS.md"))
    skills = sorted(glob.glob(os.path.join(ROOT, "skills", "*", "")))
    failures, total_desc = 0, 0
    for d in skills:
        name, desc_len, lines, bad = check_skill(d, readme, credits)
        total_desc += desc_len
        failures += len(bad)
        if bad or not a.quiet:
            print("%-22s description %3d chars, SKILL.md %3d lines  %s" % (name, desc_len, lines, "FAIL" if bad else "ok"))
        for b in bad:
            print("    - " + b)

    repo = []
    plugin = json.load(open(os.path.join(ROOT, ".claude-plugin", "plugin.json")))
    market = json.load(open(os.path.join(ROOT, ".claude-plugin", "marketplace.json")))
    versions = {plugin.get("version")} | {p.get("version") for p in market.get("plugins", [])}
    if len(versions) != 1:
        repo.append("plugin.json and marketplace.json versions differ: %s" % sorted(map(str, versions)))
    word = NUMBER_WORDS[len(skills)] if len(skills) < len(NUMBER_WORDS) else str(len(skills))
    for label, text in (("README.md", readme), ("plugin.json description", plugin.get("description", ""))):
        m = re.match(r"\W*([A-Za-z-]+|\d+)\b", text.split("\n", 2)[-1].strip() if label == "README.md" else text)
        if not m or m.group(1).lower() != word:
            repo.append("%s should start its summary with %r (there are %d skills)" % (label, word.capitalize(), len(skills)))
    if re.search(r"\bOWNER/", readme):
        repo.append("README.md still has the OWNER placeholder")
    for r in repo:
        print("repo: " + r)
    failures += len(repo)

    print("\n%d skills, %d description characters loaded in every session, %d problem%s"
          % (len(skills), total_desc, failures, "" if failures == 1 else "s"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
