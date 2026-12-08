# Modern CSS for current UI

Support notes are as of late 2026; check MDN or caniuse.com for anything you rely on. Every feature here is used as progressive enhancement: the page must work without it.

## Contents
1. Tokens and themes (custom properties, oklch, light-dark)
2. Fluid type and spacing (clamp)
3. Components that adapt (container queries)
4. State styling (:has)
5. Dialogs, popovers, menus (dialog, popover, anchor positioning)
6. Entry and exit animations (@starting-style)
7. Page and element transitions (view transitions)
8. Scroll-driven animations
9. Text wrapping
10. Reduced motion, contrast and transparency

---

## 1. Tokens and themes

```css
:root {
  color-scheme: light dark;
  --surface: light-dark(oklch(99% 0.005 250), oklch(18% 0.01 250));
  --text: light-dark(oklch(22% 0.02 250), oklch(94% 0.01 250));
  --muted: light-dark(oklch(45% 0.02 250), oklch(72% 0.02 250));
  --accent: oklch(55% 0.17 160);
  --radius-sm: 6px; --radius-md: 12px; --radius-lg: 20px;
  --space-1: 4px; --space-2: 8px; --space-3: 12px; --space-4: 16px; --space-6: 24px; --space-8: 32px;
  --ease-out: cubic-bezier(.2, .8, .2, 1);
  --dur-fast: 150ms; --dur-med: 250ms; --dur-slow: 400ms;
}
[data-theme="light"] { color-scheme: light; }
[data-theme="dark"]  { color-scheme: dark; }
```

- `oklch()` (widely supported since 2023) gives even lightness steps; generate scales with `scripts/palette.py`.
- `light-dark()` (Baseline 2024) picks a value per `color-scheme`; set `color-scheme` on `:root` and override with a `data-theme` attribute for a manual toggle.
- Fallback for very old browsers: declare a hex value first, then the oklch one.

## 2. Fluid type and spacing

```css
:root {
  --step-0: clamp(1rem, 0.95rem + 0.25vw, 1.125rem);   /* body */
  --step-1: clamp(1.25rem, 1.1rem + 0.6vw, 1.5rem);
  --step-2: clamp(1.6rem, 1.3rem + 1.4vw, 2.25rem);
  --step-3: clamp(2rem, 1.5rem + 2.5vw, 3.5rem);        /* hero */
}
```

Keep body text at least 16px on phones; use `rem` so user font-size settings work.

## 3. Container queries

```css
.card-list { container-type: inline-size; }
@container (min-width: 32rem) {
  .card { display: grid; grid-template-columns: 8rem 1fr; }
}
```

Size container queries are widely supported (2023). Use them for components that live in sidebars and main columns alike; keep media queries for page layout.

## 4. :has()

```css
.field:has(input:user-invalid) .hint { color: var(--danger); }
.plan:has(input:checked) { outline: 2px solid var(--accent); }
```

Widely supported since late 2023. `:user-invalid` (only after interaction) is supported in current browsers; fall back to a class set by JS if you need older ones.

## 5. Dialogs, popovers, menus

```html
<button popovertarget="menu" aria-expanded="false">Menu</button>
<div id="menu" popover>…</div>

<dialog id="confirm" aria-labelledby="confirm-title">…</dialog>
<script>document.getElementById('confirm').showModal()</script>
```

- `<dialog>` with `showModal()`: focus trap, Escape, backdrop and top layer built in.
- `popover` (Baseline 2024): light-dismiss menus, tooltips and toasts in the top layer, no z-index fights.
- **Anchor positioning** (all three engines by early 2026; some sub-features still vary) places a popover next to its button:

```css
[popovertarget="menu"] { anchor-name: --menu-btn; }
#menu { position-anchor: --menu-btn; position-area: block-end span-inline-end; margin: 0; }
@supports not (anchor-name: --x) { #menu { position: fixed; inset: auto 1rem 1rem auto; } }
```

## 6. Entry and exit animations

```css
dialog[open], [popover]:popover-open {
  opacity: 1; translate: 0 0;
  transition: opacity var(--dur-med), translate var(--dur-med) var(--ease-out),
              display var(--dur-med) allow-discrete, overlay var(--dur-med) allow-discrete;
  @starting-style { opacity: 0; translate: 0 8px; }
}
dialog, [popover] { opacity: 0; translate: 0 8px; }
```

`@starting-style` and `transition-behavior: allow-discrete` (Baseline 2024) animate elements appearing from `display: none`. Browsers without it just show and hide.

## 7. View transitions

Same-document (SPA or in-page state change), supported in all major engines since late 2025:

```js
function update(fn) {
  if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return fn();
  document.startViewTransition(fn);
}
```
```css
.product-thumb { view-transition-name: var(--vt, none); }
::view-transition-old(root), ::view-transition-new(root) { animation-duration: var(--dur-med); }
```

Cross-document (multi-page sites): `@view-transition { navigation: auto; }` in both pages' CSS. Support arrived later than same-document; check before relying on it. Give each shared element a unique `view-transition-name`.

## 8. Scroll-driven animations

```css
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .reveal { animation: reveal linear both; animation-timeline: view(); animation-range: entry 10% cover 30%; }
  }
}
@keyframes reveal { from { opacity: 0; translate: 0 24px; } to { opacity: 1; translate: 0 0; } }
```

Reported cross-browser in 2026; wrap in `@supports` so content is visible where unsupported. A reading progress bar: `animation-timeline: scroll(root)` on a fixed bar scaling on X.

## 9. Text wrapping

```css
h1, h2, h3 { text-wrap: balance; }
p { text-wrap: pretty; }   /* progressive: ignored where unsupported */
.url, .email { overflow-wrap: anywhere; }
```

## 10. Reduced motion, contrast and transparency

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important; scroll-behavior: auto !important; }
}
@media (prefers-contrast: more) { :root { --muted: var(--text); } .glass { backdrop-filter: none; background: var(--surface); } }
@media (prefers-reduced-transparency: reduce) { .glass { backdrop-filter: none; background: var(--surface); } }
```

`prefers-reduced-transparency` is not supported everywhere yet; keep the contrast-safe glass fallback for `prefers-contrast` as well.
