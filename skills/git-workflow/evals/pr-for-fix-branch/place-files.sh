#!/usr/bin/env bash
# main with a few commits, then an unpushed branch with messy commits that fix a bug.
set -eu
g() { git -c user.name="Imam" -c user.email="imam@example.com" "$@"; }
git init -q -b main
mkdir -p .github tests
printf '## What and why\n\n## How it was verified\n\n## Risk and rollback\n' > .github/pull_request_template.md
cat > importer.py <<'PY'
def parse_amount(text):
    s = text.strip().replace("Rp", "").replace(" ", "").replace(".", "")
    return int(s.split(",")[0])
PY
cat > tests/test_importer.py <<'PY'
import unittest
from importer import parse_amount


class T(unittest.TestCase):
    def test_indonesian(self):
        self.assertEqual(parse_amount("Rp1.500.000"), 1500000)
PY
touch tests/__init__.py
g add -A && g commit -qm "feat(import): parse Rupiah amounts from marketplace exports"
g commit -q --allow-empty -m "ci: run unit tests on push"
g switch -q -c fix/tokopedia-amounts
cat > importer.py <<'PY'
import re


def parse_amount(text):
    s = text.strip().replace("Rp", "").replace(" ", "")
    # The last separator is a decimal point only when 1-2 digits follow it.
    m = re.search(r"[.,](\d{1,2})$", s)
    if m:
        s = s[: m.start()]
    return int(re.sub(r"[.,]", "", s))
PY
g commit -qam "wip"
cat >> tests/test_importer.py <<'PY'

    def test_tokopedia_comma_thousands(self):
        self.assertEqual(parse_amount("1,500,000"), 1500000)

    def test_decimals_dropped(self):
        self.assertEqual(parse_amount("89.500,00"), 89500)
PY
g commit -qa -F - <<'MSG'
Fixed tests

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
sed -i 's/# The last separator/# Tokopedia writes 1,500,000; Shopee writes 1.500.000,00. The last separator/' importer.py
g commit -qam "fix"
