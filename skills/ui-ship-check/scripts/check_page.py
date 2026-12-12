#!/usr/bin/env python3
"""Load a page in a real browser and report what a person would trip over.

Checks, at phone / tablet / desktop widths:
  - horizontal overflow (and which elements stick out)
  - console errors, uncaught exceptions, failed requests
  - links that go nowhere (href="#", empty, javascript:) and in-page anchors with no target
  - controls and fields without an accessible name, images without alt
  - tap targets smaller than 24px (WCAG 2.2 minimum) on the phone width
  - text whose contrast is under WCAG AA (4.5:1, or 3:1 for large text)
  - missing <html lang>, <title>, <main>, or a zoom-blocking viewport tag
  - headings that skip a level (h2 -> h4)
With --click it also clicks each button-like control (radios and checkboxes too) on a fresh page
load and reports the ones that change nothing (no navigation, no DOM change, no request, no dialog).
With --no-js it renders the page with JavaScript off and reports text that only exists, or only
becomes visible, with scripting on (reveal animations that start at opacity 0, client-only render).
With --look it lists signs of the generic generated look (gradient text, purple-blue gradients,
transition: all, tracked-caps labels, middle-dot meta lines, arrows glued to links, emoji icons,
cards inside cards, blurred decorative blobs, glass behind text). These are prompts to question a
choice, not failures.

Usage:
    check_page.py URL_OR_FILE [--widths 320,375,768,1280] [--click] [--max-clicks 30] [--no-js] [--look]
                  [--shots DIR] [--json] [--theme light|dark|both]
                  [--serve "npm run dev" --port 5173]

Needs: pip install playwright && python -m playwright install chromium
Pass a URL of a running app, a path to an .html file, or --serve with the command that starts the
dev server (it is started, waited for, and stopped afterwards).
"""
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

try:
    from playwright.sync_api import sync_playwright
except ImportError:      # reported in main(), after the arguments are parsed, so --help works without it
    sync_playwright = None

AUDIT_JS = r"""
() => {
  const out = {overflow: [], unnamed: [], noAlt: [], unlabeled: [], smallTargets: [], deadLinks: [],
               missingAnchors: [], contrast: [], doc: {}};
  const vw = document.documentElement.clientWidth;
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity !== 0;
  };
  const desc = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    const cls = (el.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) d += '.' + cls.join('.');
    const t = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ');
    if (t) d += ' "' + t.slice(0, 40) + '"';
    return d;
  };
  const name = (el) => {
    const label = el.getAttribute('aria-label') || '';
    const by = (el.getAttribute('aria-labelledby') || '').split(/\s+/).map(id => document.getElementById(id))
      .filter(Boolean).map(n => n.innerText).join(' ');
    const title = el.getAttribute('title') || '';
    const text = el.innerText || '';
    const imgAlt = [...el.querySelectorAll('img[alt], svg title')].map(n => n.getAttribute('alt') || n.textContent).join(' ');
    const val = (el.tagName === 'INPUT' && ['submit','button','reset'].includes(el.type)) ? el.value : '';
    return (label + by + title + text + imgAlt + val).trim();
  };

  // Document basics
  const html = document.documentElement;
  const vp = document.querySelector('meta[name=viewport]');
  out.doc = {
    lang: html.getAttribute('lang') || '',
    title: document.title || '',
    hasMain: !!document.querySelector('main, [role=main]'),
    h1Count: [...document.querySelectorAll('h1')].filter(visible).length,
    viewport: vp ? vp.getAttribute('content') : '',
    scrollWidth: html.scrollWidth, clientWidth: vw,
  };

  // Overflow: elements whose right edge passes the viewport.
  if (html.scrollWidth > vw + 1) {
    for (const el of document.body.querySelectorAll('*')) {
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right > vw + 1 && r.width <= html.scrollWidth) {
        // report the outermost offender only
        let p = el.parentElement, parentAlso = false;
        while (p && p !== document.body) {
          const pr = p.getBoundingClientRect();
          if (pr.right > vw + 1) { parentAlso = true; break; }
          p = p.parentElement;
        }
        if (!parentAlso) out.overflow.push(desc(el) + ` (right edge ${Math.round(r.right)}px > ${vw}px)`);
      }
      if (out.overflow.length >= 10) break;
    }
    if (!out.overflow.length) {
      // Nothing visible sticks out: look at invisible boxes too (sr-only text, opacity 0, clipped).
      for (const el of document.body.querySelectorAll('*')) {
        const r = el.getBoundingClientRect();
        if (r.right > vw + 1 && r.width > 0) {
          out.overflow.push(desc(el) + ` (not visible, but its box ends at ${Math.round(r.right)}px; often an ` +
                            `sr-only or hidden element positioned off-screen to the right)`);
          if (out.overflow.length >= 5) break;
        }
      }
      if (!out.overflow.length) out.overflow.push(`page is ${html.scrollWidth}px wide in a ${vw}px viewport (offender not found)`);
    }
  }

  // Headings that skip a level.
  out.headingSkips = [];
  let last = 0;
  for (const h of document.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
    if (!visible(h)) continue;
    const lvl = +h.tagName[1];
    if (last && lvl > last + 1) out.headingSkips.push(`${desc(h)} (h${last} -> h${lvl})`);
    last = lvl;
  }

  const controls = [...document.querySelectorAll(
    'a[href], button, input:not([type=hidden]), select, textarea, [role=button], [role=link], [role=tab], [role=menuitem], [role=checkbox], [role=switch], [tabindex]:not([tabindex="-1"])'
  )].filter(visible);

  for (const el of controls) {
    const tag = el.tagName;
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag) && !['submit', 'button', 'reset', 'image'].includes(el.type)) {
      const id = el.id;
      const labelled = (id && document.querySelector(`label[for="${CSS.escape(id)}"]`)) || el.closest('label') ||
                       el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title');
      if (!labelled) out.unlabeled.push(desc(el) + (el.placeholder ? ` (placeholder only: "${el.placeholder}")` : ''));
    } else if (!name(el)) {
      out.unnamed.push(desc(el));
    }
    const r = el.getBoundingClientRect();
    const inline = tag === 'A' && getComputedStyle(el).display === 'inline' && el.closest('p, li, td');
    let hit = r;
    if (tag === 'INPUT' && ['radio', 'checkbox'].includes(el.type)) {
      const lab = el.closest('label') || (el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`));
      if (lab) hit = lab.getBoundingClientRect();  // the label is part of the tap target
    }
    if (!inline && (hit.width < 24 || hit.height < 24)) out.smallTargets.push(desc(el) + ` (${Math.round(r.width)}x${Math.round(r.height)}px)`);
    if (tag === 'A') {
      const raw = (el.getAttribute('href') || '').trim();
      if (raw === '' || raw === '#' || raw.toLowerCase().startsWith('javascript:')) out.deadLinks.push(desc(el) + ` href="${raw}"`);
      else if (raw.startsWith('#') && raw.length > 1) {
        const target = decodeURIComponent(raw.slice(1));
        if (!document.getElementById(target) && !document.getElementsByName(target).length)
          out.missingAnchors.push(desc(el) + ` -> ${raw}`);
      }
    }
  }

  for (const img of document.querySelectorAll('img')) {
    if (visible(img) && !img.hasAttribute('alt')) out.noAlt.push(desc(img) + ' src=' + (img.getAttribute('src') || '').slice(0, 60));
  }

  // Contrast for elements that hold their own text.
  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1};
  };
  const lum = ({r, g, b}) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const blend = (top, bottom) => ({
    r: top.r * top.a + bottom.r * (1 - top.a), g: top.g * top.a + bottom.g * (1 - top.a),
    b: top.b * top.a + bottom.b * (1 - top.a), a: 1,
  });
  const bgOf = (el) => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.backgroundImage && s.backgroundImage !== 'none') return {unknown: true};
      const c = parse(s.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    let base = {r: 255, g: 255, b: 255, a: 1};
    for (let i = layers.length - 1; i >= 0; i--) base = blend(layers[i], base);
    return base;
  };
  const seen = new Set();
  for (const el of document.body.querySelectorAll('*')) {
    if (!visible(el) || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'SVG'].includes(el.tagName)) continue;
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    if (!own) continue;
    const s = getComputedStyle(el);
    const fg = parse(s.color);
    const bg = bgOf(el);
    if (!fg || bg.unknown) continue;
    const f = fg.a < 1 ? blend(fg, bg) : fg;
    const L1 = lum(f), L2 = lum(bg);
    const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const size = parseFloat(s.fontSize), weight = parseInt(s.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const need = large ? 3 : 4.5;
    if (ratio < need) {
      const key = s.color + '|' + JSON.stringify(bg) + '|' + large;
      if (seen.has(key)) continue;
      seen.add(key);
      out.contrast.push(`${desc(el)}: ${ratio.toFixed(2)}:1, needs ${need}:1 (${s.color} on rgb(${Math.round(bg.r)}, ${Math.round(bg.g)}, ${Math.round(bg.b)}), ${size}px/${weight})`);
    }
  }
  return out;
}
"""

CLICKABLES_JS = r"""
() => {
  const shown = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && +s.opacity > 0; };
  const els = [...document.querySelectorAll('button, [role=button], input[type=button], input[type=submit], [role=tab], [role=switch], [role=radio], [role=checkbox], [aria-expanded], summary, a[href="#"], a:not([href]), input[type=radio], input[type=checkbox]')]
    .filter(el => !el.disabled && !el.closest('label'));
  // Radios and checkboxes inside labels (or styled as hidden inputs) are clicked through the label.
  for (const lab of document.querySelectorAll('label')) {
    const inp = lab.control;
    if (inp && ['radio', 'checkbox'].includes(inp.type) && !inp.disabled) els.push(lab);
  }
  return els.filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (el.tagName === 'LABEL' || shown(el)); })
  .map((el, i) => { el.setAttribute('data-shipcheck', String(i));
    const inp = el.tagName === 'LABEL' ? el.control : el;
    const toggle = !!inp && (['radio', 'checkbox'].includes(inp.type) || ['radio', 'checkbox', 'switch'].includes(inp.getAttribute && inp.getAttribute('role')));
    return {i, toggle, text: (el.innerText || el.getAttribute('aria-label') || el.value || el.tagName).trim().replace(/\s+/g,' ').slice(0, 50)}; });
}
"""


VISIBLE_TEXT_JS = r"""
() => {
  // Text a reader can actually see: skips elements that are hidden, transparent or clipped away.
  const hidden = (el) => { for (let n = el; n && n !== document.documentElement; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return true; }
    return false; };
  let all = 0, seen = 0; const hiddenTexts = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const p = t.parentElement; const txt = t.textContent.trim();
    if (!txt || !p || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(p.tagName)) continue;
    all += txt.length;
    if (hidden(p)) { if (hiddenTexts.length < 200 && txt.length > 15) hiddenTexts.push(txt.slice(0, 60)); }
    else seen += txt.length;
  }
  return {all, seen, hiddenTexts};
}
"""

LOOK_JS = r"""
() => {
  const out = [];
  const add = (kind, what) => out.push(`${kind}: ${what}`);
  const ownText = el => [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  const shown = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const els = [...document.body.querySelectorAll('*')].filter(shown);
  const hue = (r, g, b) => { r /= 255; g /= 255; b /= 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
    if (!d) return {h: 0, s: 0}; let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return {h: (h * 60 + 360) % 360, s: d / (1 - Math.abs(mx + mn - 1) || 1)}; };
  const colors = str => [...str.matchAll(/rgba?\(([^)]+)\)/g)].map(m => m[1].split(/[ ,/]+/).map(Number));
  let tracked = 0, trackedEx = '', dots = 0, dotsEx = '', arrows = 0, arrowsEx = '', emoji = 0, emojiEx = '';
  let allTrans = 0, cardInCard = 0;
  const emojiRe = /^[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B50}\u{2705}]/u;
  for (const el of els) {
    const s = getComputedStyle(el), t = ownText(el);
    const clip = s.webkitBackgroundClip || s.backgroundClip;
    if (clip === 'text' && s.backgroundImage.includes('gradient')) add('gradient text', (el.innerText || '').trim().slice(0, 50));
    if (s.backgroundImage.includes('gradient')) {
      const hs = colors(s.backgroundImage).map(c => hue(c[0], c[1], c[2])).filter(x => x.s > 0.35);
      if (hs.length >= 2 && hs.filter(x => x.h >= 215 && x.h <= 300).length >= 2)
        add('purple-blue gradient', el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : ''));
    }
    if (s.transitionProperty.split(',').map(x => x.trim()).includes('all') && parseFloat(s.transitionDuration) > 0) allTrans++;
    if (t && t.length >= 3 && parseFloat(s.letterSpacing) > 0.04 * parseFloat(s.fontSize) && parseFloat(s.fontSize) <= 15 &&
        (s.textTransform === 'uppercase' || t === t.toUpperCase()) && /[A-Za-z]/.test(t)) { tracked++; trackedEx = trackedEx || t.slice(0, 30); }
    if (t && / [·•] /.test(t)) { dots++; dotsEx = dotsEx || t.slice(0, 50); }
    if ((el.tagName === 'A' || el.tagName === 'BUTTON') && /(→|↗|->|›)\s*$/.test((el.innerText || '').trim())) { arrows++; arrowsEx = arrowsEx || el.innerText.trim().slice(0, 30); }
    if (t && /^(H[1-6]|BUTTON|A|LI|SPAN|DIV|P)$/.test(el.tagName) && emojiRe.test(t)) { emoji++; emojiEx = emojiEx || t.slice(0, 30); }
    if (s.boxShadow !== 'none' && parseFloat(s.borderTopLeftRadius) > 0) {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const ps = getComputedStyle(p);
        if (ps.boxShadow !== 'none' && parseFloat(ps.borderTopLeftRadius) > 0) { cardInCard++; break; }
      }
    }
    const blur = (s.filter.match(/blur\(([\d.]+)px\)/) || [])[1];
    if (blur && +blur >= 30 && !(el.innerText || '').trim()) add('blurred decorative blob', `${el.tagName.toLowerCase()} blur(${blur}px)`);
    if (s.backdropFilter && s.backdropFilter !== 'none' && (el.innerText || '').trim().length > 40)
      add('glass behind text', `${el.tagName.toLowerCase()} (${s.backdropFilter}); check contrast over the busiest background`);
  }
  if (allTrans) add('transition: all', `${allTrans} elements (animate transform and opacity instead)`);
  if (tracked >= 3) add('tracked small caps labels', `${tracked} (e.g. "${trackedEx}")`);
  if (dots >= 2) add('middle-dot meta lines', `${dots} (e.g. "${dotsEx}")`);
  if (arrows >= 3) add('arrows glued to link text', `${arrows} (e.g. "${arrowsEx}")`);
  if (emoji) add('emoji as icons or bullets', `${emoji} (e.g. "${emojiEx}")`);
  if (cardInCard) add('card inside a card', `${cardInCard} nested shadowed, rounded boxes`);
  // Palette clusters: cream + serif display, or near-black + one acid accent.
  const bg = colors(getComputedStyle(document.body).backgroundColor)[0] || [255, 255, 255];
  const bh = hue(bg[0], bg[1], bg[2]);
  const h1 = document.querySelector('h1');
  const fam = h1 ? getComputedStyle(h1).fontFamily.toLowerCase() : '';
  const serif = /(^|,)\s*serif\s*$/.test(fam) || /georgia|times|garamond|playfair|fraunces|lora|merriweather|dm serif|instrument serif|newsreader|cormorant/.test(fam);
  if (bg[0] > 230 && bg[1] > 222 && bg[2] > 205 && (bh.h <= 60 || bh.h >= 340) && bh.s > 0.15 && serif)
    add('cream and serif', `warm off-white background rgb(${bg.slice(0, 3).join(', ')}) with a serif display face (${fam.split(',')[0]}): the most common generated look (often with a terracotta accent); keep it only if the brand gave it to you`);
  if (bg[0] < 30 && bg[1] < 30 && bg[2] < 30) {
    const acc = [...document.querySelectorAll('a, button')].map(e => colors(getComputedStyle(e).backgroundColor + getComputedStyle(e).color)).flat()
      .map(c => hue(c[0], c[1], c[2])).find(x => x.s > 0.6 && ((x.h >= 65 && x.h <= 150) || x.h <= 15));
    if (acc) add('black and acid', 'near-black background with one acid green or vermilion accent');
  }
  return [...new Set(out)].slice(0, 25);
}
"""


def to_url(target):
    if urlparse(target).scheme in ("http", "https", "file"):
        return target
    p = Path(target).resolve()
    if not p.exists():
        sys.exit(f"not found: {target}")
    return p.as_uri()


def audit(page, url, width, shots, label, errors):
    page.set_viewport_size({"width": width, "height": 900 if width >= 768 else 800})
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(300)
    res = page.evaluate(AUDIT_JS)
    if shots:
        os.makedirs(shots, exist_ok=True)
        page.screenshot(path=os.path.join(shots, f"{label}-{width}.png"), full_page=True)
    return res


def click_through(browser, url, width, max_clicks, scheme):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
    page = ctx.new_page()
    page.goto(url, wait_until="networkidle", timeout=30000)
    items = page.evaluate(CLICKABLES_JS)[:max_clicks]
    results = []
    for item in items:
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.evaluate(CLICKABLES_JS)
        requests, dialogs = [], []

        def on_request(r):
            requests.append(r.url)

        def on_dialog(d):
            dialogs.append(d.message)
            d.dismiss()

        page.on("request", on_request)
        page.on("dialog", on_dialog)
        snap_js = "() => document.body.innerText"
        before_text = page.evaluate(snap_js)
        page.evaluate("""() => { window.__muts = 0; new MutationObserver(m => window.__muts += m.length)
            .observe(document.documentElement, {subtree: true, childList: true, attributes: true, characterData: true}); }""")
        before_url = page.url
        el = page.locator(f'[data-shipcheck="{item["i"]}"]')
        outcome = ""
        invalid = page.evaluate("""(i) => { const el = document.querySelector(`[data-shipcheck="${i}"]`);
            const f = el && el.form; const submit = el && (el.type === 'submit' || (el.tagName === 'BUTTON' && !el.getAttribute('type')));
            return !!(f && submit && !f.noValidate && !f.checkValidity()); }""", item["i"])
        try:
            el.click(timeout=3000)
            page.wait_for_timeout(500)
            if page.url != before_url and page.url.split("#")[0] == before_url.split("#")[0] \
                    and page.url.endswith("#"):
                outcome = ""  # href="#" only jumps to the top
            elif page.url != before_url:
                outcome = f"navigates to {page.url}"
            elif invalid and not requests:
                outcome = "blocked by the browser's own form validation (required or invalid fields); fine if intended"
            elif dialogs:
                outcome = f"opens a browser dialog: {dialogs[0][:60]}"
            else:
                muts = page.evaluate("() => window.__muts || 0")
                if muts > 0:
                    outcome = f"changes the page ({muts} DOM changes)"
                elif requests:
                    outcome = f"sends a request: {requests[0][:80]}"
                elif page.evaluate(snap_js) != before_text:
                    outcome = "changes the visible text (through CSS, without DOM changes)"
                elif item.get("toggle"):
                    outcome = "toggles itself only (nothing else on the page changes; fine unless it should update something)"
        except Exception as exc:  # covered, detached, navigated away mid-click
            outcome = f"could not click: {str(exc).splitlines()[0][:80]}"
        page.remove_listener("request", on_request)
        page.remove_listener("dialog", on_dialog)
        results.append({"control": item["text"] or "(no text)", "result": outcome or "NO VISIBLE EFFECT"})
    ctx.close()
    return results


LINKS_JS = r"""
() => { const seen = new Set(), out = [];
  for (const a of document.querySelectorAll('a[href]')) {
    const h = a.href.split('#')[0], raw = a.getAttribute('href');
    if (!/^(https?|file):/.test(h) || seen.has(h)) continue;
    seen.add(h); out.push([h, raw]);
  }
  return out; }
"""


def check_links(browser, url, limit=60):
    """Same-site links whose target does not exist (404 or missing file)."""
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(url, wait_until="networkidle", timeout=30000)
    origin = urlparse(url)
    broken, notes = [], []
    page_dir = Path(urlparse(url).path).parent if origin.scheme == "file" else None
    for href, raw in page.evaluate(LINKS_JS)[:limit]:
        u = urlparse(href)
        if href == url.split("#")[0]:
            continue
        if u.scheme == "file":
            path = Path(unquote(u.path))
            if raw.startswith("/") and not raw.startswith("//"):
                # Root-relative: on a server it resolves against the site root, which a file:// URL
                # cannot know. Try the page's own folder, then say it needs a server to check.
                local = page_dir / unquote(raw.split("#")[0].split("?")[0]).lstrip("/")
                if not (local.exists() or (local / "index.html").exists() or local.with_suffix(".html").exists()):
                    notes.append(f"{raw} (root-relative; not found next to the page. Serve the folder, "
                                 f"e.g. --serve 'python3 -m http.server 8000' --port 8000, to check it)")
                continue
            if not path.exists() and not (path.is_dir() and (path / "index.html").exists()):
                broken.append(f"{href} (file not found)")
        elif (u.scheme, u.netloc) == (origin.scheme, origin.netloc):
            try:
                r = ctx.request.get(href, timeout=10000, max_redirects=5)
                if r.status >= 400:
                    broken.append(f"{href} (HTTP {r.status})")
            except Exception as exc:
                broken.append(f"{href} ({str(exc).splitlines()[0][:60]})")
    ctx.close()
    return broken, notes


def start_server(cmd, port, timeout=90):
    """Start a dev server in its own process group and wait until the port accepts connections."""
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            sys.exit(f"server command exited early (code {proc.returncode}): {cmd}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return proc
        except OSError:
            time.sleep(0.5)
    stop_server(proc)
    sys.exit(f"nothing listened on port {port} within {timeout}s: {cmd}")


def stop_server(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    except Exception:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass


def no_js_check(browser, url, width):
    """Compare the text a reader sees with scripting on and off."""
    seen = {}
    for js in (True, False):
        ctx = browser.new_context(viewport={"width": width, "height": 900}, java_script_enabled=js)
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle" if js else "load", timeout=30000)
        page.wait_for_timeout(600 if js else 100)
        seen[js] = page.evaluate(VISIBLE_TEXT_JS)
        ctx.close()
    on, off = seen[True], seen[False]
    out = []
    if on["seen"] and off["seen"] < 0.5 * on["seen"]:
        out.append(f"with JavaScript off a reader sees {off['seen']} characters of text, with it on {on['seen']}: "
                   f"the content depends on scripts")
    missing = [t for t in off["hiddenTexts"] if t not in set(on["hiddenTexts"])]
    if missing:
        out.append("text present but invisible without JavaScript (opacity 0 or hidden until a script reveals it): "
                   + "; ".join(f'"{m}"' for m in missing[:4]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--widths", default="320,375,768,1280")
    ap.add_argument("--theme", choices=["light", "dark", "both"], default="light")
    ap.add_argument("--click", action="store_true", help="click each button-like control and report dead ones")
    ap.add_argument("--max-clicks", type=int, default=30)
    ap.add_argument("--shots", help="folder for full-page screenshots")
    ap.add_argument("--no-js", action="store_true", help="also check the page with JavaScript turned off")
    ap.add_argument("--look", action="store_true", help="list signs of the generic generated look")
    ap.add_argument("--serve", help="command that starts the dev server, e.g. 'npm run dev'")
    ap.add_argument("--port", type=int, help="port the --serve command listens on")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    server = None
    if args.serve:
        if not args.port:
            sys.exit("--serve needs --port")
        server = start_server(args.serve, args.port)
    try:
        return run(args)
    finally:
        if server:
            stop_server(server)


def run(args):
    url = to_url(args.target)
    widths = [int(w) for w in args.widths.split(",")]
    schemes = ["light", "dark"] if args.theme == "both" else [args.theme]
    report = {"url": url, "runs": [], "clicks": None, "brokenLinks": [], "linkNotes": [], "noJs": None, "look": None}

    if sync_playwright is None:
        print("Playwright is not installed. Run: pip install playwright && python -m playwright install chromium",
              file=sys.stderr)
        sys.exit(3)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for scheme in schemes:
            ctx = browser.new_context(color_scheme=scheme)
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text[:200]}") if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(f"uncaught: {str(e)[:200]}"))
            page.on("requestfailed", lambda r: errors.append(f"request failed: {r.url[:120]} ({r.failure})"))
            page.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url[:120]}") if r.status >= 400 else None)
            for w in widths:
                errors.clear()
                res = audit(page, url, w, args.shots, scheme, errors)
                res["errors"] = list(dict.fromkeys(errors))
                report["runs"].append({"theme": scheme, "width": w, **res})
            ctx.close()
        report["brokenLinks"], report["linkNotes"] = check_links(browser, url)
        if args.no_js:
            report["noJs"] = no_js_check(browser, url, widths[-1])
        if args.look:
            ctx = browser.new_context(viewport={"width": widths[-1], "height": 900}, color_scheme=schemes[0])
            page = ctx.new_page()
            page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(300)
            report["look"] = page.evaluate(LOOK_JS)
            ctx.close()
        if args.click:
            report["clicks"] = click_through(browser, url, widths[-1], args.max_clicks, schemes[0])
        browser.close()

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print_report(report)
    return 0


def print_report(report):
    print(f"Checked {report['url']}")
    problems = 0
    first = report["runs"][0]
    d = first["doc"]
    basics = []
    if not d["lang"]:
        basics.append("<html> has no lang attribute")
    if not d["title"]:
        basics.append("page has no <title>")
    if not d["hasMain"]:
        basics.append("no <main> landmark")
    if d["h1Count"] != 1:
        basics.append(f"{d['h1Count']} <h1> elements (expected 1)")
    vp = d["viewport"].replace(" ", "")
    if not vp:
        basics.append("no viewport meta tag (phones will render it zoomed out)")
    elif "user-scalable=no" in vp or "maximum-scale=1" in vp:
        basics.append(f"viewport blocks zoom: {d['viewport']}")
    if basics:
        problems += len(basics)
        print("\nDocument:")
        for b in basics:
            print(f"  - {b}")

    sections = [
        ("errors", "Console / network errors"),
        ("overflow", "Horizontal overflow (page scrolls sideways)"),
        ("deadLinks", "Links that go nowhere"),
        ("missingAnchors", "In-page links with no target"),
        ("unnamed", "Controls with no accessible name"),
        ("unlabeled", "Form fields with no label"),
        ("noAlt", "Images with no alt attribute"),
        ("contrast", "Text under WCAG AA contrast"),
        ("smallTargets", "Tap targets under 24px"),
        ("headingSkips", "Headings that skip a level"),
    ]
    if report.get("brokenLinks"):
        problems += len(report["brokenLinks"])
        print("\nSame-site links to pages that do not exist:")
        for b in report["brokenLinks"]:
            print(f"  - {b}")
    if report.get("linkNotes"):
        print("\nLinks that need a server to check:")
        for b in report["linkNotes"]:
            print(f"  - {b}")
    shown = set()
    for run in report["runs"]:
        lines = []
        for key, title in sections:
            items = run.get(key) or []
            if key == "smallTargets" and run["width"] > 480:
                continue  # only matters for touch widths
            items = [x for x in items if (key, x) not in shown]
            shown.update((key, x) for x in items)
            if items:
                lines.append(f"  {title} ({len(items)}):")
                lines += [f"    - {x}" for x in items[:12]]
                if len(items) > 12:
                    lines.append(f"    ... {len(items) - 12} more")
                problems += len(items)
        head = f"\n[{run['theme']} @ {run['width']}px]"
        print(head + (" nothing new" if not lines else ""))
        for line in lines:
            print(line)

    if report.get("noJs") is not None:
        print("\nWith JavaScript off:" + ("" if report["noJs"] else " content is readable"))
        for x in report["noJs"]:
            print(f"  - {x}")
        problems += len(report["noJs"])
    if report.get("look") is not None:
        print("\nGenerated-look signs (question each; keep it only if you can say what it is for):"
              + ("" if report["look"] else " none found"))
        for x in report["look"]:
            print(f"  - {x}")
    if report["clicks"] is not None:
        dead = [c for c in report["clicks"] if c["result"] == "NO VISIBLE EFFECT"]
        print(f"\nClick-through ({len(report['clicks'])} controls, {len(dead)} with no visible effect):")
        for c in report["clicks"]:
            print(f"  - {c['control']} -> {c['result']}")
        problems += len(dead)
    print(f"\n{problems} items to look at." if problems else "\nNothing found by the automatic checks. "
          "Still use the page by keyboard and look at the screenshots.")


if __name__ == "__main__":
    sys.exit(main())
