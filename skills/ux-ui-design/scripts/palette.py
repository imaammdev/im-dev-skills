#!/usr/bin/env python3
"""Build an accessible color system from one brand color.

Generates an OKLCH tonal scale (50-950) for the brand color and a neutral scale tinted
with its hue, picks light and dark theme tokens that pass WCAG AA, and prints the
contrast of every key pair. Colors outside sRGB are brought in by lowering chroma.

Usage:
    palette.py "#0E9F6E"                 # table + CSS
    palette.py "#0E9F6E" --css-only      # just the CSS custom properties
    palette.py "#0E9F6E" --neutral-chroma 0.01 --json
"""
import argparse
import json
import math
import re
import sys

STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950]
LIGHTNESS = {50: .975, 100: .945, 200: .89, 300: .81, 400: .71, 500: .62,
             600: .54, 700: .46, 800: .38, 900: .30, 950: .22}


# --- color math (sRGB <-> OKLab, Björn Ottosson) ---------------------------------
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def rgb_to_oklch(r, g, b):
    r, g, b = (srgb_to_linear(v / 255) for v in (r, g, b))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    A = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    B = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360


def oklch_to_linear(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def in_gamut(rgb):
    return all(-1e-4 <= v <= 1 + 1e-4 for v in rgb)


def oklch_to_hex(L, C, H):
    """Map into sRGB by reducing chroma, then return (hex, chroma used)."""
    if not in_gamut(oklch_to_linear(L, C, H)):
        lo, hi = 0.0, C
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if in_gamut(oklch_to_linear(L, mid, H)) else (lo, mid)
        C = lo
    rgb = [min(1, max(0, linear_to_srgb(min(1, max(0, v))))) for v in oklch_to_linear(L, C, H)]
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb), C


def luminance(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def parse_hex(s):
    s = s.strip().lower()
    m = re.fullmatch(r"#?([0-9a-f]{3}|[0-9a-f]{6})", s)
    if not m:
        sys.exit(f"Give a hex color like #0E9F6E (got {s!r})")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# --- scales and tokens -----------------------------------------------------------
def scale(C, H, chroma_curve=True):
    out = {}
    for step in STEPS:
        L = LIGHTNESS[step]
        # Chroma peaks in the middle of the scale and falls off toward white and black.
        factor = 1 - abs(L - 0.58) / 0.6 if chroma_curve else 1
        hexc, c_used = oklch_to_hex(L, C * max(0.15, factor), H)
        out[step] = {"hex": hexc, "oklch": f"oklch({L * 100:.1f}% {c_used:.3f} {H:.1f})"}
    return out


def pick(scale_, test, order):
    for step in order:
        if test(scale_[step]["hex"]):
            return step
    return order[-1]


def build(brand_hex, neutral_chroma):
    L, C, H = rgb_to_oklch(*parse_hex(brand_hex))
    brand = scale(C, H)
    neutral = scale(neutral_chroma, H, chroma_curve=False)
    white = "#ffffff"
    light_surface = neutral[50]["hex"]
    dark_surface = neutral[950]["hex"]

    lt = {
        "surface": light_surface,
        "surface-raised": "#ffffff",
        "text": neutral[950]["hex"],
        "muted": neutral[pick(neutral, lambda h: contrast(h, light_surface) >= 4.5, [500, 600, 700, 800])]["hex"],
        "border": neutral[pick(neutral, lambda h: contrast(h, light_surface) >= 3.0, [300, 400, 500, 600])]["hex"],
        # Lightest brand step that still carries white text at 4.5:1.
        "accent": brand[pick(brand, lambda h: min(contrast(h, white), contrast(h, light_surface)) >= 4.5,
                             [500, 600, 700, 800, 900])]["hex"],
        "on-accent": white,
        "accent-soft": brand[100]["hex"],
    }
    dk = {
        "surface": dark_surface,
        "surface-raised": neutral[900]["hex"],
        "text": neutral[50]["hex"],
        "muted": neutral[pick(neutral, lambda h: contrast(h, dark_surface) >= 4.5, [400, 300, 200, 100])]["hex"],
        "border": neutral[pick(neutral, lambda h: contrast(h, dark_surface) >= 3.0, [700, 600, 500, 400])]["hex"],
        "accent": brand[pick(brand, lambda h: contrast(h, dark_surface) >= 4.5, [400, 300, 200, 100])]["hex"],
        "accent-soft": brand[900]["hex"],
    }
    dk["on-accent"] = neutral[950]["hex"] if contrast(neutral[950]["hex"], dk["accent"]) >= 4.5 else white

    pairs = []
    for theme, t in (("light", lt), ("dark", dk)):
        for fg, bg, need in (("text", "surface", 4.5), ("muted", "surface", 4.5), ("text", "surface-raised", 4.5),
                             ("muted", "surface-raised", 4.5), ("accent", "surface", 4.5),
                             ("on-accent", "accent", 4.5), ("border", "surface", 3.0)):
            r = contrast(t[fg], t[bg])
            pairs.append({"theme": theme, "pair": f"{fg} on {bg}", "ratio": round(r, 2), "needs": need, "ok": r >= need})
    return {"input": brand_hex, "oklch": f"oklch({L * 100:.1f}% {C:.3f} {H:.1f})", "brand": brand,
            "neutral": neutral, "light": lt, "dark": dk, "contrast": pairs}


def css(res):
    lines = [":root {", "  color-scheme: light dark;"]
    for name in ("brand", "neutral"):
        for step, v in res[name].items():
            lines.append(f"  --{name}-{step}: {v['hex']}; /* {v['oklch']} */")
    for token in res["light"]:
        lines.append(f"  --{token}: light-dark({res['light'][token]}, {res['dark'][token]});")
    lines.append("}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("color", help="brand color as hex, e.g. #0E9F6E")
    ap.add_argument("--neutral-chroma", type=float, default=0.012, help="tint of the neutral scale (0 = pure grey)")
    ap.add_argument("--css-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    res = build(a.color, a.neutral_chroma)
    if a.json:
        print(json.dumps(res, indent=2))
        return 0
    if a.css_only:
        print(css(res))
        return 0
    print(f"Brand {res['input']} = {res['oklch']}\n")
    print(f"{'step':>5}  {'brand':8} {'vs white':>8} {'vs black':>8}   {'neutral':8}")
    for s in STEPS:
        b, n = res["brand"][s]["hex"], res["neutral"][s]["hex"]
        print(f"{s:>5}  {b:8} {contrast(b, '#ffffff'):8.2f} {contrast(b, '#000000'):8.2f}   {n:8}")
    print("\nTheme tokens:")
    for token in res["light"]:
        print(f"  --{token:15} light {res['light'][token]}   dark {res['dark'][token]}")
    print("\nContrast (WCAG 2.x):")
    for p in res["contrast"]:
        mark = "ok " if p["ok"] else "FAIL"
        print(f"  [{mark}] {p['theme']:5} {p['pair']:28} {p['ratio']:5.2f}:1 (needs {p['needs']})")
    print("\n" + css(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
