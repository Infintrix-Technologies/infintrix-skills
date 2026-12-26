---
name: infintrix-brand
description: Infintrix Technologies brand guidelines. Use whenever asked to design, mock up or write anything for Infintrix Technologies (infintrixtech.com), including Claude Design work, slides, landing pages, UI screens, social posts, proposals and marketing copy. Gives the logo geometry, colors, typography, graphic device, voice and UI rules to follow.
---

# Infintrix Technologies brand (v1.2)

## Theme rule (always)

**Infintrix is always light.** Every reel, cover, post graphic, slide, mock-up and page uses a light ground (white or Mist) with Ink text and Infintrix Blue accents. Use the dark theme only when the user explicitly asks for it in that request. This overrides any line below or in other skills that puts Deep Navy as the ground of a cover, reel or end card; Deep Navy is then only text, a band or an accent on light.

Apply these rules to every Infintrix design. The user's explicit instructions override this file. **The live website (infintrixtech.com, repo `infintrix-website-v2`) is the source of truth:** where this file and the site disagree, follow the site and update this file. Visual reference: `reference/brand-kit.html`. Master logo with embedded wordmark: `reference/logo-master.svg` (also http://infintrixtech.com/logo.svg).

## Brand idea
"Open, build, close." The mark is an opening bracket, a slash and a closing bracket: a closing tag (finished code), a connection (the slash joins two parts) and an infinity ribbon (we keep supporting what we ship). Pillars: Engineered (exact angles, strict grid), Connected (slash, gradient), Dependable (white space, two steady blues).

## Logo
Never redraw freehand. For Python/PIL renderers (reels, generated images) use `scripts/brand_assets.py`: `logo(height, variant)` builds the logo from `reference/logo-master.svg` (full, reversed, white, ink), `font()` gives Geist (100-900), Geist Mono and Poppins 500/600 (logo wordmark only), and `C` holds the colour tokens. Mark SVG on a 100 x 48 grid:

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 48"><polygon points="61,0 80,0 100,24 80,48 61,48 81,24" fill="#3C80C2"/><polygon points="61,0 80,0 39,48 20,48" fill="#164A91"/><polygon points="20,0 39,0 19,24 39,48 20,48 0,24" fill="#3C80C2"/></svg>
```

- Construction: all parts have stroke width 19 units; every diagonal is 50 degrees; the slash leans forward.
- Full logo: mark + lowercase "infintrix" in Poppins Medium with a 90 degree gradient #1544A8 to #3D82C6, "Technologies" below in Poppins Medium #0B0F14 at about 42% of the size. Prefer embedding `reference/logo-master.svg`.
- Reversed (Deep Navy, dark UI, photos): brackets #5C9AD6, slash white, "infintrix" white to #8FBDEB gradient, "Technologies" white.
- On Blue: single-color white. One-color print: Ink #0B0F14.
- Clear space: x = one stroke width (19 of 48 units, about 40% of mark height) on every side.
- Minimum size: full logo 120 px / 35 mm wide; mark 24 px / 8 mm. Below 120 px use the mark alone.
- Never stretch, recolor, mirror (the slash must lean forward), add effects, or use full color on Blue.

## Partner and product logos
Official logos for products Infintrix works with live in `reference/logos/`. Use these files in any design, reel, slide or post that names the product.

| Product | File | Use |
|---|---|---|
| ERPNext, app icon | `reference/logos/erpnext-icon.svg` | Blue rounded square with the white E. Small spaces, nodes, lists, next to the wordmark |
| ERPNext, wordmark | `reference/logos/erpnext-wordmark.png` | "ERPNext" in blue on a transparent background. Light surfaces; on dark, place it on a white panel |

Rules:
- Use the files as they are: never redraw, recolor, stretch or crop into the artwork.
- Their colors belong to the product. Do not add them to the Infintrix palette.
- Keep them secondary to the Infintrix logo, with clear space around each.

**We keep updating this library.** Before designing, list `reference/logos/` and use what is there now. When the user supplies a new or updated logo, save it in that folder with a `<product>-<variant>` file name and add a row to this table.

## Contact details
| Channel | Show as |
|---|---|
| Website | www.infintrixtech.com (link: https://www.infintrixtech.com) |
| Phone, English pieces | +1 (307) 400-9475 (link: tel:+13074009475) |
| Phone, Urdu, Roman Urdu and all other pieces | +92 332 6699016 (link: tel:+923326699016) |

Exception: Muqeet's founder reels use +92 309 6699016 (see `infintrix-founder-reels`).

Put the website and one phone number, chosen by the language of the piece, on every closing piece: reel end card, last slide, poster, proposal back page. Set them in Geist Mono. A deeper page path such as `/contact` can be added, but does not replace the website or the phone number.

## Icons
Use SVG icons in designs, reels, slides and posts wherever an item, step, feature or contact line benefits from one.

- SVG only: no emoji, icon fonts or raster (PNG, JPG) icons.
- Take icons from the website first (infintrixtech.com inline and linked SVGs), and product logos from `reference/logos/`.
- When the site has nothing that fits, draw one: 24 px grid, 2 px stroke, square caps, mitred corners, diagonals at 50 degrees where possible.
- Color: Infintrix Blue on light, blue-300 on dark. Product logos keep their own colors.
- One icon style per piece, at one consistent size within a group.

## Color
| Token | Hex | Use |
|---|---|---|
| Infintrix Blue (blue-700) | #164A91 | Headlines, primary buttons, links |
| Sky Blue (blue-500) | #3C80C2 | Brackets, charts, icons, type 24 px+. Not small text (4.2:1 on white) |
| Ink (neutral-900) | #0B0F14 | Body text, one-color print |
| Deep Navy (blue-900) | #0B1F3F | Dark sections, dark mode |
| Mist (blue-50) | #EEF4FB | Cards, table headers, light surfaces |
| Signature gradient | #1544A8 to #3D82C6, 90 degrees | Wordmark, one hero headline, thin rules, one chart series. Never a full background or behind body text |

Blue ramp: 50 #EEF4FB, 100 #D9E7F6, 200 #B5CFEC, 300 #8FBDEB, 400 #5C9AD6, 500 #3C80C2, 600 #2A66AC, 700 #164A91, 800 #102F63, 900 #0B1F3F. Text on 50-300 uses Ink or 700; on 600-900 uses white.
Neutrals: 0 #FFFFFF, 50 #F6F8FB, 100 #EDF1F6, 200 #DDE3EC, 300 #C3CCD9, 500 #7A869A, 600 #586174, 900 #0B0F14.
Balance: about 56% white/Mist, 20% Navy, 12% Blue, 7% Sky, 5% Ink.
Status (system feedback only, never marketing, always with icon or label): success #34C77B, warning #FFB84D, critical #FF6B66, info #6FA6DB.
Approved text pairs: Blue on white 8.8:1, Ink on white 19.3:1, white on Blue 8.8:1, blue-300 on Navy 8.3:1.

## Typography
The website's typefaces are the brand's typefaces (client, 2026-12-06): **Geist** and **Geist Mono**, both free on Google Fonts (`next/font/google` on the site).
- Headlines: Geist 500/600, never 700. Sentence case, never all caps. Tracking: Display 72/76 -3.5%, H1 44/50 -2.5%, H2 30/36 -2%, H3 20/28.
- Body/UI: Geist 400/500/600, Body 16/26, Small 14/20.
- Code, IDs, figures and eyebrows: Geist Mono. Eyebrows are written as paths, e.g. `/case-studies/manufacturing`.
- Poppins Medium survives only inside the logo's wordmark (it is part of the logo artwork). Never set headlines or text in Poppins, Inter or JetBrains Mono.

## Graphic device: the 50 degree slash
Everything decorative comes from the mark. Use one device per layout, always at 50 degrees, always leaning forward like "/".
- Slash cut: a Blue band (optionally a thinner Sky band beside it) cutting across a Navy cover, hero or slide title.
- Bracket frame: the two bracket shapes in Sky Blue framing one key figure per page.
- Slash rule: a short Blue slash between two thin blue-200 lines as a section divider.
Icons: 24 px grid, 2 px stroke, square caps, mitred corners, diagonals at 50 degrees where possible; Infintrix Blue on light, blue-300 on dark.

## Voice
Talk like the senior engineer in the room: Plain, Accountable (dates, owners, numbers), Practical (client outcome first).
- Use: build, connect, ship, support, on time, one system, named team.
- Avoid: synergy, revolutionary, cutting-edge, seamless, leverage, world-class, "Oops", exclamation marks, emoji.
- Tagline options (team to pick one): "Software with no loose ends." / "Code that connects everything." / "Built to keep running."
- Boilerplate: "Infintrix Technologies designs, builds and supports business software, from custom applications to integrations, so growing teams can run on one connected system and talk to the engineers who built it."

## Interface
Light by default: white, Ink text, one Infintrix Blue primary action per screen. Dark variant on Deep Navy with a #5C9AD6 primary button and dark text. Radius 8 px controls, 12 px panels. Focus ring Sky Blue. Mono for IDs and numbers, tabular figures in tables.

## Blog covers and social images
Size 1200 x 630 (og:image). Use `templates/blog-cover.html`; the blog writer fills it with `scripts/render_cover.py`.
- **Light ground, always** (white to Mist). Dark covers are wrong unless dark is asked for in that request. `templates/blog-cover.html` is now light.
- One slash cut at 50 degrees: Blue #164A91 band plus thin Sky #3C80C2 band on the right.
- Full-colour logo from `reference/logo-master.svg` (embedded as a data URI) bottom-left. Never a hand-drawn "i" box or text stand-in for the logo; these are always wrong.
- Eyebrow in Geist Mono blue-600 as a path (`/erpnext-cost`), headline Geist 600 Deep Navy in sentence case, one-sentence subtitle in slate.
- Optional key figure on the Blue band with a mono label. Only a real number from the article.
- **Topic photo:** the cover should to show the subject (rice field, rice mill, warehouse...). Use `templates/blog-cover-photo.html` (render_cover.py `--photo FILE --credit TEXT`): the photo fills the area right of the slash, bands sit on its edge, credit chip bottom-right. Text stays on the light side. No gradient backgrounds, no emoji.
- **Two-photo collage (no slash):** `templates/blog-cover-photos.html` (`--photo` + `--photo2`): light ground, text and logo left, two rounded photos right (large top, short wide bottom). The slash device is optional here.
- Photos must be licensed (see infintrix-blog-writer, "Topic photo") and credited.

## Website Offer images (16:9 featured images)
Recipe in `references/website-offer-images.md`: follow the reference image style (soft blue ground, white rounded icon cards, dashed arrows, hero visual, bottom step flow), real logo and official partner wordmarks only, Geist, Infintrix Blue.

## Checks before delivering
Logo from the SVG above and never mirrored, clear space of one stroke width, reversed version on dark, Sky Blue never for small text, gradient used at most once per view, one slash device per layout at 50 degrees, Geist for headlines and text at weights up to 600, Geist Mono for eyebrows and figures, copy plain and specific.
