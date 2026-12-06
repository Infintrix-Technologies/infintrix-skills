---
name: alpine-erp-brand
description: Alpine ERP (alpineerp.com) brand guidelines. Use whenever asked to design, mock up or write anything for Alpine ERP, including Claude Design work, slides, landing pages, UI screens, social posts, documents and marketing copy. Gives the logo geometry, colors, typography, voice and UI rules to follow.
---

# Alpine ERP brand

## Theme rule (always)

**Alpine ERP is always dark.** Every reel, cover, post graphic, slide, mock-up and page uses Basalt as the ground with Snow text and lime accents. Use a light theme only when the user explicitly asks for it in that request, and then follow the Snow variants below.

Apply these rules to every Alpine ERP design. The user's explicit instructions override this file. Full visual reference: `reference/brand-kit.html` (read it for lockups, UI examples and applications).

## Logo
A stylised "A" built as a mountain: a lime ridge with a white triangle "base camp", shown without a tile in the main logo (the Basalt rounded-square tile is only for app icons and tiny sizes). Never redraw freehand; use this SVG for the tile version (viewBox 0 0 1024 1024):

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect width="1024" height="1024" rx="260" fill="#111317"/><polygon fill="#BCF84A" points="512,185 864,838 688,838 512,512 336,838 160,838"/><polygon fill="#F4F5F8" points="512,612 634,838 390,838"/></svg>
```
Mark only (use this in the main logo): same two polygons with no `<rect>`, viewBox `160 185 704 653`.

- Wordmark (official lockup): the mark alone with no tile, on the left, then "Alpine" in Space Grotesk Bold, Snow, tight tracking, followed by "ERP" in **Summit Lime #BCF84A**, Space Grotesk Medium, the same size as "Alpine" (not smaller, no reduced opacity), small gap, tight tracking. Always two words on one line: Alpine ERP, with ERP in lime. The tile is for app icons, favicons and sizes below 24 px only; never put the tile beside the wordmark.
- Variants: on Basalt full color; on Snow use Basalt ridge + lime triangle, "Alpine" in Basalt and "ERP" in Deep lime #4F7400 (lime text is never allowed on light); on Lime single-color Basalt, including ERP; on photos/grey single-color Snow.
- Clear space x = 1/4 of mark height on every side. Minimum 16 px (6 mm print); below 24 px use the tile alone.
- Logo hero/header background: the official lockup is shown on a dark green-tinted gradient (about #1E281A at top-left to #304021 at bottom-right). Use it for logo-led headers and covers; product UI stays on flat Basalt.
- Never stretch, rotate, recolor, add effects, or put lime directly on a light background.

## Color
| Token | Hex | Use |
|---|---|---|
| Summit Lime | #BCF84A | Primary accent, CTAs, highlights. Never text on light backgrounds |
| Basalt | #111317 | Primary ground, headlines, text on light |
| Snow | #F4F5F8 | Light ground, text on dark |
| Neutrals | #1B1F26 #2A2F38 #4A5260 #8A93A3 #C9CED8 #E6E9EE | Surfaces, borders, muted text |
| Deep lime | #4F7400 | Links/small accents on light pages (5.6:1) |
| Status | success #3DD68C, warning #FFB84D, critical #FF6B66, info #5BB0FF | System feedback only |

Proportion about 60% Basalt/Snow, 30% neutrals, max 10% lime. One lime primary action per screen. Approved text pairs: lime/Basalt, Snow/Basalt, Basalt/Lime, Basalt/Snow.

## Typography
- Display/headings: Space Grotesk 500/600/700, letter-spacing -0.02em.
- Body/UI: Inter 400/500/600.
- Data (IDs, codes, figures, labels): JetBrains Mono. Use tabular numbers.
- Scale: Display 64/68, H1 40/44, H2 28/34, H3 20/26, Body 16/26, Small 14/20, Label 12 mono uppercase.

## Voice
Plain, steady, a little dry. Clear (user's words: "invoice", not jargon), steady (no hype, no exclamation marks, no emoji, errors say what happened and what to do), specific (numbers over adjectives).
- Tagline: "Run the whole business from base camp."
- Boilerplate: "Alpine ERP is business software that brings finance, inventory, sales and people into one system, so growing companies can plan from a single, trusted view."

## Interface
Default to dark: Basalt background, Snow text. Radius 8 px controls, 12 px panels. Lime marks the primary action and the selected state. Status pills use dark tinted fill with the status color on dark, and pale fill with a dark shade on light. Tables are dense and calm, mono for numbers and IDs.

## Checks before delivering
Logo from the SVG above, clear space respected, lime never on light, fonts as listed, copy has no hype, and both light and dark variants work if the output supports themes.
