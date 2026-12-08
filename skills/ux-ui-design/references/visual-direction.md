# Visual direction, 2026-2027

**Last reviewed: December 2026.** Nobody can know what 2027 will reward; this is what is established and rising at the end of 2026, based on platform releases, research and practice. Refresh this file every few months: update the statuses, add what has appeared, retire what has faded.

Statuses:
- **Established**: safe default, widely expected.
- **Rising**: current and distinctive; use with a reason.
- **Risky**: popular, but often fails users; only with the guardrails.
- **Fading**: reads as dated or as generic AI output.

## Contents
1. The big picture
2. Trend notes with status
3. The generated look: clusters to avoid by default
4. Starting directions
5. Picking and combining
6. Sources

---

## 1. The big picture

- Visual polish has become cheap: design systems and AI tools produce clean, competent screens by default, so "clean" alone no longer stands out (NN/g, State of UX 2026: "design deeper to differentiate").
- The two big platforms moved in different directions in 2025: Apple toward translucent **Liquid Glass** (iOS 26, Sept 2025), Google toward **Material 3 Expressive** (Android 16, Sept 2025) with bolder shapes, color and springy motion. Both push more personality, more motion and more depth than the flat 2015-2024 era.
- Both drew lessons worth keeping: Liquid Glass got widespread readability complaints and Apple reduced transparency during the beta; Google's own research found expressive screens rated far more engaging, but usability dropped when basic conventions were broken.
- Accessibility is a legal baseline in more markets: EU European Accessibility Act enforcement moved from notices to fines and court orders in 2026, and a WCAG 2.2 based version of EN 301 549 is on its way.
- Backlash against generic AI aesthetics (default purple gradients, sparkle icons, glossy 3D blobs, stock-like AI images) is a recurring theme in practitioner writing; specific, real, human material stands out.

## 2. Trend notes with status

### Established

- **Token-based design systems**: color, type, spacing, radius and motion as named tokens; light and dark themes from the same tokens. *Fails when* tokens exist but components hard-code values.
- **Light / dark / system theme**: default to the system setting. *Fails when* dark mode is an inverted afterthought with low-contrast greys.
- **Fluid type and spacing** with `clamp()`, and large expressive headings on marketing pages with calm body text. *Fails when* headings get so large that they push the content and CTA below the fold on phones.
- **Restrained product UI**: neutral surfaces, one accent color for actions, clear hierarchy through size and weight more than color. *Fails when* everything is grey and the primary action does not stand out.
- **Bento grids** (modular cards of mixed sizes) for feature overviews and dashboards. *Fails when* used for everything; the "three equal feature cards" and "bento of vague claims" are now generic.
- **Rounded geometry** with a consistent radius scale. *Fails when* radii are random per component.
- **Skeleton loading and micro-interactions** (press states, small confirmations). *Fails when* animations delay the user.

### Rising

- **Expressive shape and motion** (Material 3 Expressive style): shapes that morph on interaction, spring-based motion, bolder containers for primary actions. *Use for* consumer products that want warmth and energy. *Guardrail*: keep standard controls recognisable; Google's research warns usability falls when basic interaction paradigms are broken.
- **Depth and tactility**: soft layered shadows, subtle grain or texture, physical-feeling toggles and sheets, instead of pure flat. *Guardrail*: depth should express hierarchy (what is on top, what is pressable), not decorate.
- **Continuity through motion**: elements that move from list to detail, shared-element transitions, now practical on the web with view transitions. *Guardrail*: 150-500 ms, reduced-motion alternative, never block input.
- **Scroll-driven storytelling** on marketing pages (progress-linked reveals, sticky sections) using CSS scroll-driven animations. *Guardrail*: content must be readable with animations off; never hijack scroll speed.
- **Editorial layouts**: strong typographic hierarchy, asymmetric grids, generous white space, real photography or commissioned illustration. *Use for* content, brand and premium products.
- **Variable fonts and characterful type**: one variable family with expressive display weights; local typefaces and scripts used with care. *Guardrail*: limit to one or two families and subset them for performance.
- **OKLCH color** for perceptually even palettes and accessible tonal scales (`scripts/palette.py`).
- **Personal and adaptive UI**: layouts and content that adapt to the user's role, history and context, including AI-generated sections. *Guardrail*: stable navigation; see `ai-patterns.md` on generative UI.
- **Trust-forward AI UI**: visible plans, sources and controls rather than magic (see `ai-patterns.md`).

### Risky

- **Glass and translucency over content** (Liquid Glass-style). *Fails* on legibility: text over moving, busy backgrounds; widely criticised in iOS 26. *Guardrails*: only on chrome (bars, sheets), never behind body text; add a solid or high-opacity tint behind text; check contrast against the worst-case background; honour `prefers-reduced-transparency` where supported and `prefers-contrast: more`; heavy `backdrop-filter` costs battery on low-end phones.
- **Large WebGL/3D heroes and video backgrounds**. *Fail* on mid-range phones and mobile data, and often push the message below the fold. *Guardrail*: static fallback, lazy load, pause control, small file budget.
- **Spatial / immersive spectacle** in normal web products. NN/g flagged spatial design trends as prioritising spectacle over usability.
- **Low-contrast "aesthetic" palettes** (light grey on white, pastel text). *Fail* WCAG and real users in sunlight.
- **Scroll-jacking and horizontal scroll sections** on content pages.
- **AI-generated imagery as primary visuals**: readers increasingly recognise it; it signals low effort, and it can misrepresent the product. Use real screenshots, photos or commissioned work.

### Fading

- Default purple-to-blue gradients, gradient text everywhere, sparkle and rocket icons meaning "AI".
- Glassmorphism cards on gradient blobs (the 2021 version).
- Neumorphism (soft extruded buttons with poor contrast).
- Generic 3D blob and isometric illustrations from stock packs.
- "New / Beta / v2.0" pills above every hero headline; fake terminal windows as decoration.
- Dark-only neon developer-tool aesthetic for products that are not developer tools.

## 3. The generated look: clusters to avoid by default

AI-generated pages cluster around a few looks that appear whatever the subject (Anthropic's frontend-design guidance lists them for calibration; Hallmark and taste-skill catch the same tells). Each is legitimate for some briefs, and the user's own words always win, but none should be the result of not choosing:

1. **Cream and clay**: a warm cream background (near `#F4F1EA`), a high-contrast serif display face and a terracotta or clay accent (near `#D97757`). This is also what "warm editorial" collapses into when nothing specific drives it.
2. **Black and acid**: a near-black background (`#0B0B0B`, `#111`) with one bright acid-green, lime or vermilion accent.
3. **Broadsheet**: hairline rules, zero radius, dense newspaper columns, for a subject that is not a publication.
4. **The SaaS card kit**: content chopped into identical rounded cards, one radius on everything, the same soft grey shadow, gradient washes and blurred blobs as decoration, three equal feature cards, a big number with a small label and a gradient accent as the hero.
5. **Template chrome**: a tracked ALL-CAPS eyebrow above every heading, meta lines joined with middle dots ("A · B · C"), "WORD — fragment" labels, monospace for small labels, an arrow glued to every link and button, numbered markers (01 / 02 / 03) on content that is not a sequence, one italic or colored word inside a heading, decorative status dots, emoji as icons.

**Mirror test**: before building, imagine a neighbouring prompt in the same category (another cafe, another invoicing tool). If your plan would serve it unchanged, it is a default: change one decision (the palette from the product's own materials, a layout from what the category really shows, a typeface with a reason) and record what you changed in DESIGN.md.

## 4. Starting directions

Each is a starting point to adapt from the product's own world, not a theme to apply. For each: what it suits, what drives it, and the default it slides into when nothing specific drives it.

1. **Calm utility**: tools people use all day (invoicing, admin, B2B). Neutral surfaces, one saturated accent for actions, 14-16 px UI text, radius 8-12 px, minimal motion, strong tables and forms. *Driven by* the data and the task. *Slides into* the SaaS card kit: use tables, lists and real content density instead of cards for everything.
2. **Material and place**: hospitality, food, crafts, local shops (a coffee roastery, a batik maker). Colors and textures taken from the real thing (the shopfront, the product, the packaging, the photos), photography leading, type with a reason (a local signage style, the maker's own lettering). *Driven by* the real photos and materials. *Slides into* cream and clay: if your palette is cream plus terracotta and the brand did not give it to you, start again from the photos.
3. **Expressive playful**: consumer apps for younger users, kids' products, communities. Bold color pairs from the brand, large radius and pill shapes, springy motion, expressive display type, illustration or characters. *Driven by* the brand's personality and audience. *Slides into* purple-blue gradients and blobs.
4. **Premium quiet**: high-end products and finance. Deep or light neutral surfaces, restrained type, precise alignment, minimal color, subtle depth. *Driven by* the product's own photography and materials. *Slides into* black and acid, or tracked-caps labels everywhere.
5. **Product-led launch**: marketing pages for one product. The real product (screenshots, photos, a live demo) set big, very large type, one striking color, short sections, at most one scroll-driven moment. *Driven by* the product doing its job on screen. *Slides into* the card kit with a fake dashboard: show the real UI instead.
6. **Reading first**: docs, articles, courses, reports. A comfortable measure (60-75 characters), a strong type scale, clear navigation within the page, quiet color. *Driven by* the content's structure. *Slides into* broadsheet chrome on content that is not news.

## 5. Picking and combining

- Start from the audience and the job, then the brand's existing assets (logo colors, photography, the place).
- One direction, one signature, and at most two "rising" elements that support it. Mixing glass, bento, 3D, expressive shapes and editorial type on one page is what makes a page look generated.
- Write the reason for each visible choice in DESIGN.md ("Large rounded containers: the app is used one-handed at a market stall").
- Check legibility and contrast before committing to anything translucent, pastel or textured.

## 6. Sources

- NN/g, *State of UX 2026* (Jan 2026), via summaries: ehabfayez.com/en/blog/state-of-ux-2026-nielsen-norman-report and thehuman2ai.com/design/best-practices/nngroup-state-of-ux-2026. Primary: nngroup.com/reports/state-ux
- Google, Material 3 Expressive research: design.google/library/expressive-material-design-google-research; launch: blog.google/products/android/material-3-expressive-android-wearos-launch
- Liquid Glass readability: macrumors.com/2025/09/17/ios-26-liquid-glass-critiques; infinum.com/blog/apples-ios-26-liquid-glass-sleek-shiny-and-questionably-accessible; developer.apple.com/forums/thread/811219; rte.ie (Jan 2026)
- EAA enforcement: levelaccess.com/blog/eaa-compliance-in-2026-how-enforcement-has-evolved-and-what-to-expect-next; taylorwessing.com (June 2026 recap)
- Web platform: web.dev Baseline monthly digests (2026)
- "2027 trends" round-ups (opinion, agency blogs; used only to see what practitioners talk about): lollypop.design/blog/2026/december/design-trends-2027, wavespace.agency/blog/ui-design-trends
- Anthropic, frontend-design skill (generated-look calibration list): github.com/anthropics/skills/tree/main/skills/frontend-design
- Hallmark (Nutlope) and tasteskill (Leonxlnx), anti-generic design skills: github.com/Nutlope/hallmark, github.com/Leonxlnx/taste-skill
