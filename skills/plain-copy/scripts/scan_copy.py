#!/usr/bin/env python3
"""Find habits that make text read as machine-written, in English and Indonesian.

A hit means "look at this sentence", not "this is wrong". Rewrite the sentence around
its point; swapping in a synonym keeps the tell.

Usage:
    scan_copy.py PATH [PATH ...] [--lang en|id|auto] [--json]
    echo "text" | scan_copy.py -

Reads .md .mdx .txt .html .htm .jsx .tsx .vue .svelte .astro (tags, scripts, styles and
Markdown code blocks are skipped). Language is detected per file unless --lang is given.
"""
import argparse
import json
import os
import re
import sys

TEXT_EXT = {".md", ".mdx", ".txt", ".markdown", ".rst"}
MARKUP_EXT = {".html", ".htm", ".vue", ".svelte", ".astro", ".php", ".erb", ".hbs", ".njk", ".liquid"}
JSX_EXT = {".jsx", ".tsx"}
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".next", ".nuxt", "out", "coverage",
             "vendor", ".venv", "venv", "__pycache__", ".svelte-kit", ".astro", ".cache", ".worktrees", ".claude",
             "site-packages"}


def words(*items):
    return re.compile(r"\b(?:" + "|".join(items) + r")\b", re.I)


EN = [
    ("vocabulary", words(
        r"delv(?:e|es|ing)", r"tapestry", r"testament", r"realm", r"landscape", r"unlock(?:s|ing)?",
        r"unleash(?:es|ing)?", r"elevat(?:e|es|ing)", r"supercharg(?:e|es|ing)", r"revolutioni[sz](?:e|es|ing)",
        r"seamless(?:ly)?", r"robust", r"leverag(?:e|es|ing)", r"utiliz(?:e|es|ing)", r"empower(?:s|ing)?",
        r"cutting[- ]edge", r"next[- ]gen(?:eration)?", r"game[- ]chang(?:er|ing)", r"world[- ]class",
        r"best[- ]in[- ]class", r"state[- ]of[- ]the[- ]art", r"holistic", r"synerg(?:y|ies)", r"paradigm",
        r"harness(?:es|ing)?", r"streamlin(?:e|es|ing)", r"foster(?:s|ing)?", r"embark(?:s|ing)?",
        r"spearhead(?:s|ing)?", r"reimagin(?:e|es|ing)", r"pivotal", r"paramount", r"vibrant", r"bustling",
        r"nestled", r"boasts?", r"effortless(?:ly)?", r"intuitive", r"ever[- ]evolving", r"meticulous(?:ly)?",
        r"in the realm of", r"navigat(?:e|es|ing) the")),
    ("significance", re.compile(
        r"\b(?:plays? a (?:crucial|vital|key|pivotal) role|stands? as a|serves? as a (?:testament|cornerstone|reminder)|"
        r"marks? a (?:pivotal|significant|new) (?:moment|milestone|chapter)|underscores? the importance|"
        r"a testament to)\b", re.I)),
    ("opener", re.compile(
        r"\b(?:in today'?s (?:fast[- ]paced|digital|modern|ever)|in an (?:age|era) (?:where|of)|"
        r"in the ever[- ]evolving|now more than ever|imagine a world|picture this|"
        r"whether you'?re an? .{3,40}? or an?|let'?s be honest|here'?s the thing|the truth is,|"
        r"in this (?:article|post|guide),? (?:we|you)'?(?:ll| will)|let'?s dive in|let'?s break it down|"
        r"buckle up)\b", re.I)),
    ("contrast-formula", re.compile(
        r"\b(?:it'?s|this is|that'?s) not (?:just|only|merely|simply|about) .{1,60}?[,;.:—-]\s*(?:it'?s|this is|that'?s|but)\b|"
        r"\bnot just an? .{1,40}?[,;.—-]\s*(?:it'?s|but)\b|\bmore than just an?\b|"
        r"\bisn'?t (?:just )?about .{1,50}?[.;]\s*it'?s about\b", re.I)),
    ("self-answered", re.compile(
        r"\b(?:the result|the answer|the catch|the best part|the secret|the kicker|why|how)\?\s+\S", re.I)),
    ("chat-leftover", re.compile(
        r"\b(?:great question|certainly!|i hope this helps|hope this helps|feel free to (?:reach out|ask|contact)|"
        r"let me know if you|as an ai\b|as of my last|happy coding|in conclusion|in summary,|to sum up)", re.I)),
    ("vague-authority", re.compile(
        r"\b(?:experts (?:agree|say|recommend)|studies (?:show|have shown|suggest)|research shows|"
        r"many (?:users|people|customers) (?:say|report|agree)|it is widely (?:known|accepted)|"
        r"trusted by (?:industry )?leaders|backed by science)\b", re.I)),
    ("hype-cta", re.compile(
        r"\b(?:ready to (?:take|level|transform|supercharge|elevate)|take (?:your|it) .{0,20}to the next level|"
        r"say goodbye to|don'?t miss out|join the revolution|what are you waiting for|"
        r"(?:transform|supercharge|revolutionize) your .{1,30} today)\b", re.I)),
    ("tail", re.compile(
        r"\b(?:and that'?s just the beginning|and it only gets better|making it easier than ever|"
        r"ensuring an? (?:seamless|smooth|optimal)|no fluff|the bottom line|the lesson\?)", re.I)),
    ("staging", re.compile(
        r"\b(?:the (?:hard|tricky|real|interesting|important|key|best|scary|new) part (?:is|was)|the part (?:that|nobody|worth)|"
        r"here'?s what you need to know|honestly\?|real talk|let that sink in|read that again|"
        r"that'?s the real (?:win|story|lesson)|that distinction matters|the real question is|at its core,)", re.I)),
    ("arguing-with-no-one", re.compile(
        r"\b(?:to be clear,|i'?m not saying|don'?t get me wrong|this is not to say|"
        r"a tempting (?:approach|option|fix) (?:would be|is)|one might be tempted|you might think)", re.I)),
    ("about-the-document", re.compile(
        r"\b(?:this (?:section|article|post|guide|document) (?:covers|explains|describes|will)|"
        r"the (?:table|list|chart) below (?:compares|shows|lists)|as (?:mentioned|noted|discussed) (?:above|earlier)|"
        r"(?:was|were) added to replace|compiled from|flagged rather than guessed)", re.I)),
    ("knowledge-limit", re.compile(
        r"\b(?:while (?:specific )?details (?:are|remain) (?:limited|scarce)|it is (?:believed|thought) that|"
        r"based on (?:the )?available information|not (?:publicly|widely) (?:available|documented|disclosed)|"
        r"maintains a low profile|up to my (?:last )?(?:training|knowledge))", re.I)),
    ("vague-quantity", words(r"a wide (?:range|variety) of", r"countless", r"numerous", r"a plethora of",
                             r"a myriad of", r"myriad")),
]

ID = [
    ("vocabulary", words(
        r"memberdayakan", r"mengoptimalkan", r"merevolusi\w*", r"mentransformasi\w*", r"mengakselerasi\w*",
        r"inovatif", r"revolusioner", r"terdepan", r"mutakhir", r"komprehensif", r"holistik",
        r"sinergi\w*", r"ekosistem", r"lanskap", r"ranah", r"solusi (?:terbaik|inovatif|terpadu|all[- ]in[- ]one|tepat)",
        r"memaksimalkan potensi", r"secara optimal", r"pengalaman yang (?:seamless|mulus|tak terlupakan)",
        r"seamless", r"next level", r"game ?changer", r"all[- ]in[- ]one", r"tak tertandingi",
        r"luar biasa", r"menghadirkan")),
    ("filler-phrase", re.compile(
        r"\b(?:perlu dicatat bahwa|penting untuk (?:diingat|dicatat|diketahui) bahwa|tidak dapat dipungkiri|"
        r"sudah bukan rahasia lagi|tak bisa dipungkiri|dengan demikian|oleh karena itu,? dapat|"
        r"hal ini (?:menunjukkan|membuktikan))\b", re.I)),
    ("opener", re.compile(
        r"\b(?:di era (?:digital|modern|serba|yang)|di zaman (?:modern|sekarang|serba)|"
        r"seiring (?:dengan )?(?:berkembangnya|perkembangan) (?:zaman|teknologi)|"
        r"di tengah (?:perkembangan|pesatnya|derasnya)|bayangkan jika|pernahkah (?:anda|kamu|kalian)|"
        r"dalam artikel ini,? (?:kita|kami|anda|kamu) akan|mari kita (?:bahas|simak|kupas)|"
        r"yuk,? simak|halo,? sobat|selamat datang di)\b", re.I)),
    ("contrast-formula", re.compile(
        r"\b(?:bukan (?:sekadar|hanya|cuma) .{1,60}?,?\s*(?:melainkan|tetapi|tapi|namun)|"
        r"tidak hanya .{1,60}?,?\s*(?:tetapi|tapi|namun|melainkan) juga|lebih dari sekadar|"
        r"ini bukan (?:tentang|soal) .{1,50}?[.;]\s*ini (?:tentang|soal))\b", re.I)),
    ("self-answered", re.compile(
        r"\b(?:hasilnya|jawabannya|caranya|rahasianya|kenapa|mengapa|kuncinya|intinya)\?\s+\S", re.I)),
    ("chat-leftover", re.compile(
        r"\b(?:tentu saja!|pertanyaan yang bagus|semoga bermanfaat|semoga (?:artikel|tulisan) ini|"
        r"jangan ragu untuk (?:menghubungi|bertanya)|sebagai ai\b|salam sukses|kesimpulannya|"
        r"dapat disimpulkan bahwa|singkatnya,)", re.I)),
    ("vague-authority", re.compile(
        r"\b(?:menurut (?:para )?ahli|berdasarkan (?:penelitian|riset)(?! (?:dari|oleh) [A-Z])|"
        r"banyak orang (?:mengatakan|bilang|percaya)|sudah terbukti|telah terbukti)\b", re.I)),
    ("hype-cta", re.compile(
        r"\b(?:siap naik level|tunggu apa lagi|jangan sampai ketinggalan|jangan lewatkan|buruan|"
        r"wujudkan impian\w* sekarang|ucapkan selamat tinggal|tingkatkan .{1,30} (?:anda|kamu) sekarang)\b", re.I)),
    ("tail", re.compile(
        r"\b(?:dan ini baru permulaan|dan masih banyak lagi|sehingga memudahkan (?:anda|kamu)|"
        r"guna memastikan pengalaman)\b", re.I)),
    ("staging", re.compile(
        r"\b(?:bagian (?:tersulit|terpenting|paling (?:seru|penting|sulit))nya|ini (?:dia )?bagian yang|"
        r"jujur\?|yang perlu (?:anda|kamu) tahu:|pertanyaannya adalah|pada hakikatnya|kuncinya adalah|"
        r"inilah (?:kemenangan|pelajaran) (?:yang )?sebenarnya)", re.I)),
    ("arguing-with-no-one", re.compile(
        r"\b(?:perlu diluruskan|jangan salah paham|bukan berarti|mungkin (?:anda|kamu) (?:berpikir|mengira)|"
        r"banyak yang mengira)", re.I)),
    ("about-the-document", re.compile(
        r"\b(?:pada (?:bagian|artikel|tulisan) ini (?:akan|kita|kami)|tabel di bawah ini|"
        r"seperti yang (?:telah )?(?:disebutkan|dijelaskan) (?:di atas|sebelumnya)|ditambahkan untuk menggantikan)", re.I)),
    ("knowledge-limit", re.compile(
        r"\b(?:informasi (?:mengenai|tentang) .{1,40}? (?:masih )?terbatas|diyakini bahwa|"
        r"berdasarkan informasi yang tersedia|tidak (?:banyak )?diketahui (?:secara )?publik)", re.I)),
    ("vague-quantity", words(r"berbagai macam", r"beragam", r"sejumlah besar", r"banyak sekali")),
]

ACRONYMS = {"HTML", "JSON", "HTTP", "HTTPS", "REST", "CRUD", "SAAS", "UMKM", "NASA", "WCAG",
            "README", "TODO", "FIXME", "NOTE", "OJK", "BPJS", "API", "URL", "CSS", "SQL", "YAML",
            "LICENSE", "CHANGELOG", "PDF", "CSV", "AWS", "GCP", "NPM", "SDK", "CLI", "GPU", "CPU"}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅]")

CODE_ATTRS = {"className", "class", "href", "src", "id", "key", "style", "type", "to", "role",
              "d", "viewBox", "xmlns", "rel", "target", "name", "htmlFor", "for", "method", "action"}

EN_STOP = {"the", "and", "to", "of", "is", "you", "your", "for", "with", "that", "this", "are", "it"}
ID_STOP = {"yang", "dan", "di", "untuk", "dengan", "ini", "itu", "anda", "kamu", "dari", "ke", "tidak", "akan", "bisa"}


def detect(text):
    toks = re.findall(r"[a-zA-Z]+", text.lower())
    en = sum(t in EN_STOP for t in toks)
    idn = sum(t in ID_STOP for t in toks)
    return "id" if idn > en else "en"


def extract_lines(path, raw):
    """Return the file's lines with non-prose replaced by spaces, so line numbers hold."""
    ext = os.path.splitext(path)[1].lower()
    lines = raw.split("\n")
    if ext in TEXT_EXT or path == "-":
        out, fence = [], False
        for line in lines:
            if re.match(r"^\s*(```|~~~)", line):
                fence = not fence
                out.append("")
                continue
            out.append("" if fence else re.sub(r"`[^`]*`", " ", line))
        return out
    if ext in MARKUP_EXT or ext in JSX_EXT:
        text = re.sub(r"<(script|style)\b.*?</\1>", lambda m: "\n" * m.group(0).count("\n"),
                      raw, flags=re.S | re.I)
        text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
        out = []
        for line in text.split("\n"):
            if ext in JSX_EXT:
                # Keep only text between tags and string literals with several words.
                parts = re.findall(r">([^<>{}]+)<", line)
                for m in re.finditer(r"(?:([\w-]+)\s*=\s*\{?\s*)?[\"'`]([^\"'`]{12,})[\"'`]", line):
                    attr, val = m.group(1), m.group(2)
                    if attr in CODE_ATTRS or " " not in val or re.search(r"[{}();=]", val):
                        continue
                    parts.append(val)
                if not parts and not re.search(r"[{}();=<>]", line):
                    parts = [line]
                out.append("  ".join(parts))
            else:
                out.append(re.sub(r"<[^>]*>", " ", line))
        return out
    return lines


def scan_text(lines, lang, name):
    pats = EN if lang == "en" else ID
    hits = []

    def add(lineno, kind, match, line):
        hits.append({"file": name, "line": lineno, "kind": kind, "match": match.strip(),
                     "text": line.strip()[:180]})

    label_run = 0
    for i, line in enumerate(lines, 1):
        if not line.strip():
            label_run = 0
            continue
        for kind, rx in pats:
            for m in rx.finditer(line):
                add(i, kind, m.group(0), line)
        if "—" in line:
            add(i, "em-dash", "—" * line.count("—"), line)
        if re.search(r"!{2,}", line) or line.count("!") >= 2:
            add(i, "exclamations", "!" * line.count("!"), line)
        if re.match(r"^\s*(?:[-*]\s*)?" + EMOJI.pattern, line) or re.match(r"^\s*#+\s*" + EMOJI.pattern, line):
            add(i, "emoji-bullet", EMOJI.search(line).group(0), line)
        caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", line) if w not in ACRONYMS]
        if caps and not re.match(r"^\s*[A-Z0-9_]+\s*=", line):
            add(i, "all-caps", " ".join(caps[:3]), line)
        if line.count("**") >= 6:
            add(i, "bold-density", f"{line.count('**') // 2} bold spans", line)
        if re.match(r"^\s*[-*\d.]+\s*\*\*[^*]{2,30}:\*\*", line):
            label_run += 1
            if label_run == 3:
                add(i, "label-list", "3+ bullets in a row start with **Label:**", line)
        else:
            label_run = 0
        m = re.match(r"^\s*#{1,4}\s+(.*)$", line)
        if m and lang == "en":
            ws = [w for w in re.findall(r"[A-Za-z][\w'-]*", m.group(1))]
            small = {"a", "an", "and", "or", "the", "of", "to", "in", "on", "for", "with", "at", "by", "vs"}
            big = [w for w in ws if w.lower() not in small]
            if len(big) >= 4 and all(w[0].isupper() for w in big):
                add(i, "title-case", m.group(1), line)
        # Staccato: three or more very short sentences in one line.
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", line.strip()) if s]
        short = [s for s in sentences if len(s.split()) <= 3 and s[-1:] in ".!"]
        if len(short) >= 3:
            add(i, "staccato", " ".join(short[:4]), line)
    return hits


def iter_files(paths):
    for p in paths:
        if p == "-" or os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for f in sorted(files):
                if os.path.splitext(f)[1].lower() in TEXT_EXT | MARKUP_EXT | JSX_EXT:
                    yield os.path.join(root, f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--lang", choices=["en", "id", "auto"], default="auto")
    ap.add_argument("--max", type=int, default=100, help="hits to print (default 100; 0 = all)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    all_hits, langs = [], {}
    for path in iter_files(args.paths):
        if path != "-" and not os.path.exists(path):
            print(f"not found: {path}", file=sys.stderr)
            return 2
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8", errors="replace").read()
        lines = extract_lines(path, raw)
        lang = detect("\n".join(lines)) if args.lang == "auto" else args.lang
        name = "stdin" if path == "-" else path
        langs[name] = lang
        all_hits += scan_text(lines, lang, name)

    if args.json:
        print(json.dumps({"languages": langs, "hits": all_hits}, ensure_ascii=False, indent=2))
        return 0
    with_hits = {h["file"] for h in all_hits}
    for name, lang in langs.items():
        if len(langs) <= 10 or name in with_hits:
            print(f"# {name}: scanned as {'Indonesian' if lang == 'id' else 'English'}")
    if not all_hits:
        print(f"No common tells found in {len(langs)} files. Still read it once as the reader.")
        return 0
    counts = {}
    for h in all_hits:
        counts[h["kind"]] = counts.get(h["kind"], 0) + 1
    print(f"{len(all_hits)} hits in {len(with_hits)} of {len(langs)} files: "
          + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])))
    shown = all_hits if args.max <= 0 else all_hits[:args.max]
    for h in shown:
        print(f"{h['file']}:{h['line']}: [{h['kind']}] \"{h['match']}\"  | {h['text']}")
    rest = len(all_hits) - len(shown)
    if rest:
        print(f"... {rest} more not shown. Narrow the paths, or pass --max 0 for all of them (--json for machine output).")
    print("Rewrite each real one around its point (a synonym keeps the tell); ignore hits that are fine in context.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
