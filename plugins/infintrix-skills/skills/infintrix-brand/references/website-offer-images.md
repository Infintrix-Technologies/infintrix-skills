# Website Offer featured images

Offers on infintrixtech.com/offers render `featured_image` from the ERP `Website Offer` doctype in a 16:9 slot (`aspect-[16/9] object-cover`). Target 1600x900 PNG.

## Design (Approved style)
- Take the style from the offer image that already exists (read it with vision_analyze first): soft white-to-blue ground, white rounded icon cards with soft shadow, dashed blue arrows, one large hero card in the middle, a bottom row of 4 step circles joined by dashed arrows.
- Real brand assets only: full-colour logo from `reference/logo-master.svg` top-right (as `<img>` file, never an invented "i" box), ERPNext wordmark from `reference/logos/erpnext-wordmark.png`, Geist font loaded from the brand font file via `@font-face`, Infintrix Blue #164A91. user rejected a hand-drawn logo stand-in.
- Content only from the offer's own record (what_you_get, tagline). No prices, percentages or invented claims on the image.
- Keep titles to two lines; drop labels that wrap inside side cards. Check each PNG with vision_analyze for overlap and stray shapes before showing it.

## Lead Magnet cards (square, with price)
Lead magnets (popup/side card, shown ~260 px wide) reuse the offer artwork but need a different composition, because the 16:9 art becomes unreadable at that width:
- 1000x1000 PNG: logo top-left, mono eyebrow, one big Geist title (two lines max, ~84 px), the offer's white hero card scaled to fit ~350 px high in the middle, a Blue price badge bottom-right and a short "Done for you" line bottom-left.
- The price here is shown, and it is read from the `Website Offer` record's `price_display` (single source); the lead magnet's button label must carry the same figure. Compare them before designing: mismatches are fixed in the Lead Magnet record, never on the image.
- Scale the hero by `min(860 / width, 350 / height)` so it cannot run into the badge; check every card with vision_analyze, not just one.

## Render
Headless Chrome directly (the browser daemon screenshot timed out): `chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --window-size=1600,900 --screenshot=out.png file://.../card.html`. Keep logo, wordmark and font files in the same folder as the HTML.

## Show first, then apply
Show every image to the user and wait for approval before uploading or changing any record. Do not touch offers that already have an image unless asked.
