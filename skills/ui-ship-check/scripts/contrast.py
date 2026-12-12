#!/usr/bin/env python3
"""WCAG contrast ratio for color pairs, to pick colors before or while building.

Usage:
    contrast.py FOREGROUND BACKGROUND [FOREGROUND BACKGROUND ...]
    contrast.py "#6b7280" "#ffffff" "rgb(255,255,255)" "#2563eb"

Accepts #rgb, #rrggbb, #rrggbbaa, rgb()/rgba(). A translucent foreground is blended onto
the background. Prints the ratio and which WCAG levels it passes.
"""
import re
import sys


def parse(c):
    c = c.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", c)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        if len(h) not in (6, 8):
            raise ValueError(c)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return r, g, b, a
    m = re.fullmatch(r"rgba?\(([^)]*)\)", c)
    if m:
        parts = [p for p in re.split(r"[\s,/]+", m.group(1)) if p]
        r, g, b = (float(p) for p in parts[:3])
        a = float(parts[3].rstrip("%")) / (100 if parts[3].endswith("%") else 1) if len(parts) > 3 else 1.0
        return r, g, b, a
    raise ValueError(f"unsupported color: {c}")


def lum(r, g, b):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(fg, bg):
    br, bgc, bb, _ = bg
    fr, fgc, fb, fa = fg
    fr, fgc, fb = (fa * f + (1 - fa) * b for f, b in ((fr, br), (fgc, bgc), (fb, bb)))
    l1, l2 = lum(fr, fgc, fb), lum(br, bgc, bb)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if len(argv) < 2 or len(argv) % 2:
        print(__doc__)
        return 2
    for fg, bg in zip(argv[::2], argv[1::2]):
        r = ratio(parse(fg), parse(bg))
        passes = []
        if r >= 4.5:
            passes.append("AA text")
        if r >= 3:
            passes.append("AA large text / UI parts")
        if r >= 7:
            passes.append("AAA text")
        verdict = ", ".join(passes) if passes else "fails all"
        print(f"{fg} on {bg}: {r:.2f}:1  ({verdict})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
