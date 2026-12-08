# DESIGN.md: [product name]

Short and specific. Every visible choice has a reason. Update this file when the design changes.

## Context
- **Users**: [who, device, connection, language]
- **Main job**: [the one task the product exists for]
- **Success**: [for the user / for the business]
- **Constraints**: [brand assets, platforms, legal, languages]
- **Kind**: [place / physical product / service / software / content]
- **Assumptions**: [anything decided without the user's input, to confirm]

## Material
- **Real**: [names, prices, numbers, addresses, screenshots, photos supplied, with where each came from]
- **Pictures**: [what each image slot shows and its source; stand-ins are labelled as such]
- **Absent**: [proof nobody gave: logos, quotes, metrics. Left out or a labelled slot, never invented]

## Direction
[One sentence: the main idea of the look and why it fits these users.]

Signature: [the one thing a visitor remembers, from the product's real material, on the first screen]

Mirror test: [the neighbouring prompt you compared against, which default your first plan matched, and the decision you changed]

Supporting choices (at most three):
- [choice]: [reason]

Deliberately not used: [e.g. glass over content, 3D hero] because [reason].

## Tokens

### Color
| Token | Light | Dark | Use |
|---|---|---|---|
| `--surface` | | | page background |
| `--surface-raised` | | | cards, sheets |
| `--text` | | | body text |
| `--muted` | | | secondary text (must pass 4.5:1) |
| `--accent` | | | primary actions, links |
| `--on-accent` | | | text on accent |
| `--border` | | | input borders (3:1 vs surface) |
| `--success` / `--warning` / `--danger` | | | status |

Contrast checked with `palette.py`: [paste the pairs and ratios]

### Type
- Families: [display], [text]; loading strategy: [system / self-hosted subset]
- Scale: step-0 [body] … step-3 [hero]; line-height [ ]
- Weights used: [ ]

### Space, shape, depth
- Spacing scale: 4 / 8 / 12 / 16 / 24 / 32 / 48 / 64
- Radius: sm [ ] / md [ ] / lg [ ] / pill
- Elevation: [levels and when each is used]

### Motion
- Durations: fast [150ms] UI feedback / med [250ms] panels / slow [400ms] page
- Easing: [ ]
- Reduced motion: [what changes]

## Components
For each: variants, states (default, hover, focus-visible, active, disabled, loading, error), and notes.
- Button: [primary / secondary / ghost / destructive]
- Input, select, checkbox, radio, switch
- Card, list item, table
- Dialog, sheet, popover, toast
- Navigation: [tab bar / sidebar / top bar]

## Screens and patterns
| Screen | Main job | Pattern chosen | Why |
|---|---|---|---|
| | | | |

## Flow cost (if a flow was designed)
| Task | Clicks | Fields / chars | Screens | Decisions | Waits | Source |
|---|---|---|---|---|---|---|
| | | | | | | measured / traced / estimated |

## Open questions
- [needs the user's input]
