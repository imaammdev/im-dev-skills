#!/usr/bin/env python3
"""List lines that look like factual claims, so each one can be checked for a source.

This is a search, not a verdict: a hit means "look at this line", not "this is false".

Usage:
    find_claims.py PATH [PATH ...] [--json]

PATH can be a file or a folder. Folders are walked, skipping dependency and build
folders. Exit status is always 0 unless a path is missing.
"""
import argparse
import json
import os
import re
import sys

EXTENSIONS = {
    ".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".astro",
    ".md", ".mdx", ".txt", ".json", ".yaml", ".yml", ".php", ".erb", ".hbs",
    ".njk", ".liquid", ".twig", ".py", ".rb",
}
SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", ".next", ".nuxt", ".output", "out",
    "coverage", "vendor", ".venv", "venv", "__pycache__", ".svelte-kit", ".astro",
    ".cache", ".turbo", ".worktrees", ".claude", "site-packages",
}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"}

COUNT_WORDS = (
    r"users?|customers?|clients?|teams?|companies|businesses|brands|developers|"
    r"creators|members|downloads|installs|subscribers|students|reviews|orders|"
    r"transactions|countries|cities|stores|partners|projects|"
    r"pengguna|pelanggan|klien|tim|perusahaan|bisnis|brand|developer|kreator|"
    r"anggota|unduhan|pelajar|siswa|mahasiswa|ulasan|pesanan|transaksi|negara|"
    r"kota|toko|mitra|proyek|UMKM"
)

PERCENT = re.compile(r"\b\d+(?:[.,]\d+)?\s*%(?![0-9A-Fa-f]{2})")

PATTERNS = [
    ("count", re.compile(
        r"\b\d[\d.,]*\s*(?:k|K|M|B|rb|ribu|jt|juta|million|billion|thousand)?\s*\+?\s*"
        r"(?:happy\s+|active\s+|satisfied\s+|aktif\s+|puas\s+)?(?:" + COUNT_WORDS + r")\b",
        re.I)),
    ("count", re.compile(r"\b\d[\d.,]*\s*(?:k|K|M|B|rb|ribu|jt|juta)\s*\+")),
    ("percent", PERCENT),
    ("multiplier", re.compile(
        r"\b\d+(?:[.,]\d+)?\s*[x×]\s*(?:faster|quicker|more|better|cheaper|lebih)\b|"
        r"\b\d+\s*kali\s+lebih\b", re.I)),
    ("rating", re.compile(
        r"\b[1-5](?:[.,]\d)?\s*/\s*5\b|★{3,}|\b[45](?:[.,]\d)?\s*(?:stars?|bintang)\b|"
        r"\b5-star\b", re.I)),
    ("speed", re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:ms|milliseconds?|detik|seconds?)\b", re.I)),
    ("social-proof", re.compile(
        r"\b(?:trusted|used|loved|chosen|relied on|backed)\s+by\b|"
        r"\bas\s+(?:seen|featured)\s+(?:in|on)\b|\bfeatured\s+in\b|"
        r"\bdipercaya\s+oleh\b|\bdigunakan\s+oleh\b|\bdipilih\s+oleh\b|"
        r"\btelah\s+diliput\b|\bdiliput\s+oleh\b|\bdidukung\s+oleh\b", re.I)),
    ("testimonial", re.compile(
        r"testimonials?|testimoni|\bclass(?:Name)?=[\"'][^\"']*(?:review|quote)[^\"']*[\"']|"
        r"[\"“][^\"”]{20,}[\"”]\s*(?:<[^>]*>\s*)*(?:—|–|-)\s*[A-Z][a-z]+", re.I)),
    ("compliance", re.compile(
        r"\bSOC\s?-?\s?[12]\b|\bISO\s?\d{4,5}\b|\bHIPAA\b|\bGDPR\b|\bPCI[\s-]?DSS\b|"
        r"\bCCPA\b|\bFedRAMP\b|\b(?:bank|military|enterprise)[\s-]grade\b|"
        r"\bend-to-end\s+encrypt|\bOJK\b|\bterdaftar\s+(?:dan\s+diawasi\s+)?(?:di|oleh)\b", re.I)),
    ("superlative", re.compile(
        r"#\s?1\b|\bno\.\s?1\b|\bnumber\s+one\b|\baward[\s-]winning\b|\bbest[\s-]in[\s-]class\b|"
        r"\bindustry[\s-]leading\b|\bworld[\s-]class\b|\bmarket\s+leader\b|"
        r"\bnomor\s+1\b|\bperingkat\s+(?:1|pertama)\b|\bterbaik\s+di\b|\bterpercaya\s+di\b|"
        r"\bpemenang\s+penghargaan\b", re.I)),
    ("history", re.compile(
        r"\b(?:since|founded\s+in|established\s+in|sejak|berdiri\s+(?:sejak|tahun))\s+(?:19|20)\d\d\b",
        re.I)),
    ("dead-link", re.compile(
        r"""\b(?:href|to)\s*=\s*\{?\s*["'](?:#|javascript:void\(0\);?)?["']""", re.I)),
    ("filler-name", re.compile(
        r"\blorem\s+ipsum\b|\bJohn\s+Doe\b|\bJane\s+Doe\b|\bAcme\b|\bSarah\s+[A-Z]\.|"
        r"\bBudi\s+Santoso\b|\bSiti\s+Nurhaliza\b", re.I)),
]


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name in SKIP_FILES or name.endswith(".min.js"):
                    continue
                if os.path.splitext(name)[1].lower() in EXTENSIONS:
                    yield os.path.join(root, name)


def scan(path):
    hits = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        print(f"skip {path}: {exc}", file=sys.stderr)
        return hits
    for lineno, line in enumerate(lines, 1):
        if len(line) > 2000:  # minified or data blob
            continue
        kinds = []
        for kind, rx in PATTERNS:
            if kind not in kinds and rx.search(line):
                kinds.append(kind)
        # Percentages inside CSS functions (gradients, colors, transforms, calc) are not claims.
        if "percent" in kinds:
            prose = re.sub(r"[A-Za-z-]+\((?:[^()]|\([^()]*\))*\)", " ", line)
            if not PERCENT.search(prose):
                kinds.remove("percent")
        # CSS-ish percent values (width: 50%) are layout, not claims.
        if "percent" in kinds and re.search(r"(?:[:(,]\s*|=\s*[\"'{]?)-?\d+(?:\.\d+)?%", line) \
                and not re.search(r"[A-Za-z]{4,}\s+\d+(?:[.,]\d+)?\s*%|\d+\s*%\s+[A-Za-z]{3,}", line):
            kinds.remove("percent")
        # Animation and timer durations are code, not speed claims.
        if "speed" in kinds and re.search(
                r"transition|animation|duration|delay|timeout|interval|setTimeout|debounce", line, re.I):
            kinds.remove("speed")
        if kinds:
            hits.append({"file": path, "line": lineno, "kinds": kinds, "text": line.strip()[:200]})
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--max", type=int, default=100, help="lines to print (default 100; 0 = all)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args()

    missing = [p for p in args.paths if not os.path.exists(p)]
    if missing:
        print("not found: " + ", ".join(missing), file=sys.stderr)
        return 2

    hits = []
    for f in iter_files(args.paths):
        hits.extend(scan(f))

    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0
    if not hits:
        print("No claim-like lines found.")
        return 0
    counts, files = {}, {}
    for h in hits:
        files[h["file"]] = files.get(h["file"], 0) + 1
        for k in h["kinds"]:
            counts[k] = counts.get(k, 0) + 1
    summary = ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    print(f"{len(hits)} lines to check in {len(files)} files ({summary}). Each needs a source, a [TODO], or removal.")
    if len(files) > 3:
        top = sorted(files.items(), key=lambda kv: -kv[1])[:5]
        print("Most hits: " + ", ".join(f"{f} ({n})" for f, n in top))
    shown = hits if args.max <= 0 else hits[:args.max]
    for h in shown:
        print(f"{h['file']}:{h['line']}: [{', '.join(h['kinds'])}] {h['text']}")
    rest = len(hits) - len(shown)
    if rest:
        print(f"... {rest} more not shown. Narrow the paths, or pass --max 0 for all of them (--json for machine output).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
