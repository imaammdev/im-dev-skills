---
name: honest-content
description: Keep anything made for people to read truthful. No invented numbers, testimonials, customer logos, team members, certifications, awards, press mentions, features, or links to pages that do not exist. Use when building or editing landing pages, marketing or product sites, pricing pages, README files, pitch or sales copy, app screens filled with sample data, or docs, and especially when asked to "make it look real", "fill it in", "add social proof", "add some stats" or "add testimonials". Not for internal test fixtures or seed data that never reaches a reader.
---

# honest-content

An AI model fills empty space with plausible fakes: "10,000+ happy users", a quote from "Sarah K., Product Lead", a row of customer logos, a "SOC 2 compliant" badge. The reader cannot tell them apart from real ones, and the owner ends up shipping a claim they cannot back. This skill stops that at the source: every claim on the page either comes from somewhere real or is left out or visibly marked.

## What counts as a claim

Anything a reader would take as a fact about the product, the company, or the world:

| Kind | Examples |
|---|---|
| Numbers | users, customers, downloads, uptime, speed, savings, growth, ratings, "trusted by 500+ teams" |
| People | testimonials, quotes, reviews, avatars, team bios, founder story, case studies |
| Proof | customer logos, "as seen in", awards, certifications and compliance (SOC 2, ISO 27001, HIPAA, GDPR-compliant), partner badges |
| Product facts | features, integrations, supported platforms, pricing, plan limits, availability dates |
| Links | nav items, footer links, social profiles, docs and blog links, "Read the case study" |
| History and story | founding year, "since 1998", a founder story, how the product is made, where ingredients come from, changelog entries, version numbers, release dates |
| Contact and place | addresses, phone and WhatsApp numbers, emails, opening hours, map pins |

## Where a claim may come from

A claim can stay when it has one of these sources:

1. **The user said it** in this conversation or in a file they gave you.
2. **The project shows it**: the code, data, config, existing copy, or docs in the repo. A feature is real if the code implements it; an integration is real if it is wired up.
3. **You measured it** and can say how (a Lighthouse run, a timed request, a row count).
4. **A public source** you can link to.

Anything else is a guess, however likely it sounds. "Most SaaS products have ~99.9% uptime" does not make this product's uptime 99.9%. The same goes for color added to make a page vivid: if the user said "a small coffee shop in Jogja", the roaster's name, the beans' origin, the founder's backstory and the "since 2015" are inventions unless they said so.

## What to do when there is no source

Choose by what the missing piece is for:

- **Proof sections** (stats bands, testimonials, logo walls, awards): leave the section out. A page without social proof reads as a new product; a page with fake proof reads as a scam once anyone checks. Say in the handover that you left it out and what real material would fill it.
- **Structure the page needs** (pricing amounts, a plan limit, a contact address, a feature list for a product that is still being built): put a visible placeholder that a reader and a search can both find, for example `[TODO: monthly price]` or `[TODO: real customer quote, name, role]`. Visible in the rendered page, not only in a code comment, so it cannot ship by accident.
- **Links**: link only to pages that exist in the project or URLs the user gave you. Otherwise leave the item out, or render it as plain text marked `[TODO: link]`. A `href="#"` that goes nowhere is a dead end for the reader.
- **Contact details**: only real ones from the user. Never write a phone or WhatsApp number in a real format, a street address or a map pin you made up; a reader will call it. Use `[TODO: nomor WhatsApp]`, and for example emails or URLs in docs and mockups the reserved `example.com` / `.example` domains, which can never belong to anyone.
- **Sample data in an app screen** (a dashboard, a table, a chart in a mockup): realistic sample data is fine when it is clearly sample. Mark it in the UI ("Sample data") or keep it in an obviously named fixture file (`sample-data.ts`), and use names that do not belong to real companies or people.

If the user explicitly asks you to invent content ("make up three testimonials for the mockup"), do it, since it is their call, but keep it marked as placeholder in the page and say so in the handover. For security, compliance, legal, or medical claims, also tell them plainly that shipping an unbacked claim of that kind can carry legal risk, and leave those as `[TODO]` unless they confirm the claim is true.

## Numbers you report about your own work

The same rule covers what you tell the user. Report only checks you ran: "Lighthouse performance 94 on the built page, mobile preset", not "the page loads fast". If you did not measure, say "not measured".

## Before you hand over

Run the claim finder on what you built or edited. It is a search, not a judge: it lists lines that look like claims so you can check each one against the sources above.

```bash
python3 <this skill's folder>/scripts/find_claims.py <files or folders>
```

It reads HTML, JSX/TSX, Vue, Svelte, Astro, Markdown, MDX, JSON and plain text, and knows common English and Indonesian phrasings ("trusted by", "dipercaya oleh", "10rb+ pengguna"). For each hit, keep it (it has a source), cut it, or turn it into a `[TODO]`.

Then end your reply with a short list, only if there is something on it:

- **Claims kept, with their source**: one line each, tagged with the kind of source: *user* ("price Rp49.000: user"), *project* (`"1,240 stores": data/stores.csv`), *measured* (how), or *public* (the link). For numbers derived from code rather than run, say *traced from the code*; for anything inferred, say *estimated* and why.
- **Placeholders left**: each `[TODO]`, where it is, and what would fill it.
- **Left out**: sections you skipped for lack of real material.
- **Most useful next material**: the one real thing that would improve the page most (a photo of the shop, three real customer quotes with permission, the actual uptime figure), so the user knows what to send.

Keep it to what a person needs in order to finish the page. If nothing on the page is a claim, skip the list.
