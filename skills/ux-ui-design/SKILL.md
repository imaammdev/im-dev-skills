---
name: ux-ui-design
description: Design the UX and UI of web and mobile-web products with proven interaction patterns and the current (2026-2027) visual direction, without the generated look. Covers flows, navigation, forms, checkout and payments (including Indonesian QRIS, virtual accounts and WhatsApp), onboarding, search, dashboards, AI and agent features, landing pages, and a visual system written down as DESIGN.md (color, type, spacing, motion tokens). Use when asked to design, redesign, modernize, restyle, or "make it look 2027", when a page "looks generic", "looks AI-made" or "looks like a template", to plan a flow or screen before building, to choose a layout or pattern, to create a design system or DESIGN.md, or to add an AI feature to a product, even if the user only says "make it look good" or "make it modern".
---

# ux-ui-design

Visual polish has become cheap: design systems and AI tools produce clean, competent screens by default. NN/g's State of UX 2026 put it as "design deeper to differentiate". What sets a product apart is understanding the user's task, choosing the right pattern for it, and making choices specific to this product rather than the defaults every model falls into.

This skill decides what to build and how it should look. It pairs with `ui-ship-check` (verifies the result in a browser) and `honest-content` (keeps the content true) when they are installed.

## 1. Start from the job and the material

Write down a few lines (they become DESIGN.md "Context"):

- **Who** uses it, on what device and connection. In Indonesia that is usually a mid-range Android phone on mobile data, switching between this app and WhatsApp.
- **The main job**: the one task the screen exists for ("pay this invoice", "decide whether to visit this cafe"). For a site, the one action it should drive (book, buy, sign up, visit).
- **The kind of product**, because it decides most choices: a *place* (cafe, clinic, shop: photos, hours, location, booking), a *physical product* (the product shown big, in use), a *service* (the people and the work), *software* (the real UI doing its job), *content* (type and reading comfort).
- **The material**, in three lists: *real* (names, prices, numbers, addresses, screenshots, photos the user or project supplied), *pictures* (what the page will show and where each comes from), *absent* (proof nobody gave: logos, quotes, metrics). The design is shaped by what is real; absent things get a labelled slot or are left out, never invented.
- **Constraints**: existing brand assets, platform conventions, accessibility law, languages.

If the request does not say, make reasonable assumptions, state each in one line, and keep going. Ask only when the answer would change the structure (phones or desktops? sell online or bring people to the shop?). If the project has a DESIGN.md or a design system, it wins over everything below: follow and extend it.

## 2. Choose patterns by task

Read `references/ux-patterns.md` for the task: navigation, onboarding, sign-in (passkeys, WhatsApp OTP), forms, search, lists and tables, dashboards, checkout and payment (Indonesian methods), notifications, settings, empty/error/offline states, destructive actions, local conventions, and how to count a flow's cost. For anything with AI in it, read `references/ai-patterns.md`: show what the AI will do before it does it, let people choose how much it does alone, show sources, make actions approved or undoable, and keep a non-AI path.

Rules that hold across patterns:

- **Familiar beats novel** in navigation and forms (Jakob's law). Put novelty in the content and the brand.
- **One primary action per screen**, named for its outcome ("Bayar Rp149.000", "Kirim invoice"). An action keeps its name through the flow: the button says "Publish", the toast says "Published".
- **Count the happy path.** Clicks, fields, characters typed, screens, decisions and waits from start to goal. Then remove, default, defer or merge steps (`ux-patterns.md` §14). Fewer steps beats a nicer-looking step.
- **Design every state**: empty, loading, partial, error, offline, success, and the screen after success.
- **Reduce typing on phones**: pickers, defaults, `autocomplete`, passkeys, the right keyboard.

## 3. Set a direction that belongs to this product

Read `references/visual-direction.md`: what is current as of December 2026 with a status per trend (established, rising, risky, fading) and sources, the **generated-look clusters** to avoid by default, and starting directions.

1. **Find the direction in the subject.** Distinctive choices come from the product's own world: its materials, place, trade vocabulary, the photos it has, the colors already on its sign or packaging. A batik shop, a logistics dashboard and a kids' coding course should not share a look.
2. **Plan before code.** Write a compact plan: 4-6 named colors, the typefaces and their roles, a one-line layout idea per screen (an ASCII sketch helps), and the principle that makes this page this page.
3. **Run the mirror test.** Would a neighbouring prompt (another cafe, another SaaS) get this same plan? Check it against the clusters in `visual-direction.md` §3: cream background with a serif and a terracotta accent; near-black with one acid accent; hairline broadsheet; identical rounded cards with soft shadows and gradient washes; tracked-caps eyebrows, middle-dot meta lines, mono labels and arrows glued to links. If yes, change one decision and say which and why. The user's own words win: if they ask for one of these looks, build it.
4. **One signature, the rest quiet.** Pick the one thing a visitor would remember, taken from the product's strongest real material (the photo of the place, the product doing its one job, the price set huge because it is the offer, a control to try) and show it on the first screen. Spend boldness there; keep everything around it disciplined. One orchestrated motion moment beats fades on every section.
5. **Tokens**: generate an accessible color system from the brand color with `scripts/palette.py` (it prints contrast for every pair), then type scale, spacing, radius, elevation, motion. Every color and font in the code goes through a token.

## 4. Write it down: DESIGN.md

Copy `assets/DESIGN.template.md` to the project as `DESIGN.md`: context and material, the direction in one sentence, the signature, the mirror-test result, tokens, components with states, the pattern chosen per screen and why, and what was deliberately left out. Keep it short; it exists so the next person or agent builds consistently and knows why.

## 5. Build to a floor

Build with the current platform (container queries, `:has()`, `<dialog>`, `popover`, view transitions, scroll-driven animation, `clamp()`, `oklch()`, `light-dark()`); `references/modern-css.md` has snippets, support notes and the fallback for each. Every feature is progressive enhancement. Whatever the direction, these hold:

- Colors and fonts only through tokens; no literal values in components.
- Never `transition: all`; animate `transform` and `opacity`, not `width`, `height`, `top` or `left`. Motion 150-300 ms for feedback, up to ~500 ms for page transitions, with a `prefers-reduced-motion` fallback.
- Content is visible without JavaScript and before any reveal animation runs.
- No horizontal scroll at 360 px: `overflow-x: clip` (not `hidden`) on `html` and `body`, `minmax(0, 1fr)` grid tracks, `overflow-wrap: anywhere` on long words, URLs and emails.
- Every control has a visible `:focus-visible` style and all its states.
- The hero's headline, one supporting sentence and the primary action are visible without scrolling at 1280x800 and at 390x844.
- The content column is capped and centred; on wide screens the margins grow, not the line length (under ~75 characters).
- Body text 16 px or more; at most two type families.
- No emoji as icons, no invented metrics, testimonials or logo walls, no card inside a card.

## 6. Deliver

- The design as code (or the screens and flows asked for), built on the tokens.
- `DESIGN.md`.
- A short note: the direction and signature, key pattern choices and why, assumptions, the happy-path count if you designed a flow, and the material you need from the user: each placeholder slot, its size and what belongs there, and the one piece of real material that would improve the page most.
- Run `ui-ship-check` on what you built if it is available; otherwise check contrast, keyboard use and the 360 px layout yourself.

When reviewing an existing design, use the same order (job, patterns, direction) and report findings as "problem, who it hurts, fix", most important first, separating usability problems from taste.
