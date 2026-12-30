---
name: infintrix-blog-writer
description: Write promotional content for Infintrix Technologies (infintrixtech.com) that sends readers to real pages on the site. Use whenever asked to write, draft, outline or rewrite a blog post, article, SEO content, LinkedIn or social post, or guest post for Infintrix or Alpine ERP, or content about ERPNext, Frappe, ERP implementation, business automation or AI agents meant to win clients for Infintrix. Each piece positions Infintrix as the partner to hire and links to existing service, offer, industry and case-study pages.
---

# Infintrix blog writer

Every piece promotes Infintrix Technologies and drives readers to an existing page on infintrixtech.com. It should be useful enough that a buyer would read it even without the pitch. The user's explicit instructions override this file.

## Theme

Infintrix content is **light**, Alpine ERP content is **dark**, every time, unless the user explicitly asks otherwise for that request. See "Theme rule" in `infintrix-brand` / `alpine-erp-brand`.

## Brands: Infintrix or Alpine ERP

Ask which brand if it is not clear. **Infintrix** gets everything below. **Alpine ERP** content is LinkedIn posts, social posts and guest posts only:
- Load `alpine-erp-brand` for voice (plain, steady, a little dry, no hype, no emoji) instead of `infintrix-brand`.
- Link only to pages on alpineerp.com that you confirmed live. Do not use `site-map.md` or `proof-points.md`; they describe Infintrix. Facts, prices and proof come from the user or the live Alpine site; gaps become `[NEEDS FACT: ...]`.
- Alpine has no blog on erp.infintrixtech.com: never run `erp_blog.py` or `render_cover.py` for it. Deliver text only.
- Do not cross-promote the two brands in one piece unless the user asks.

Infintrix-only (headless Next.js site, content in ERPNext): blog articles on erp.infintrixtech.com, covers, the site map and publishing.

Files in this skill:
- `reference/site-map.md`: every public page (services, offers, industries, solutions, case studies, existing blog posts) with its title and description.
- `reference/proof-points.md`: verified company facts, prices and case-study numbers. The only claims you may make without checking the site.
- `reference/formats.md`: structures for blog articles, LinkedIn posts and guest posts.
- `scripts/refresh_site_map.py`: rebuilds `site-map.md` from the live sitemap.
- `scripts/erp_blog.py`: publishes articles to the **Blog Post** doctype on erp.infintrixtech.com, including SEO meta fields, the `custom_meta` tag table and the cover image (see "Publishing").
- `scripts/render_cover.py`: renders the 1200x630 cover image from the `infintrix-brand` template (`infintrix-brand/templates/blog-cover.html`) with headless Chrome.

Brand voice and visuals come from the `infintrix-brand` skill. Follow its Voice section: plain, accountable, practical. Avoid "synergy", "revolutionary", "cutting-edge", "seamless", "leverage", "world-class", exclamation marks and emoji.

## Workflow

1. **Pin the brief.** Find out the format (blog, LinkedIn, guest post), topic or keyword, audience (industry, region, role) and which page or service to push. If the user gives only a topic, pick the target pages yourself and state the choice. Ask only when the format or goal is unclear.
2. **Choose the target pages.** Read `reference/site-map.md`. Pick:
   - one **primary page** the piece exists to promote (service, industry, solution or offer page),
   - one or two **supporting pages** (related service, cost calculator, methodology),
   - one **case study** that proves the point,
   - one **CTA page**: `/contact` (discovery call) for large projects, or a fixed-price `/offers/...` page for small, specific needs.
3. **Live check.** Before using any URL, confirm it is live: fetch `https://infintrixtech.com/sitemap.xml` (or the page itself) with WebFetch or `curl -sL`. If the sitemap has relevant pages that are missing from `site-map.md`, use them and tell the user to run `python3 scripts/refresh_site_map.py`. If the site can't be reached, use the map and flag the links as "not checked live" in the editor notes.
4. **Avoid cannibalizing.** Check the "Existing blog posts" list in the map. If a post already covers the keyword, say so and either pick a different angle (narrower industry, region or problem) or propose updating that post. Link the existing post as further reading.
5. **Write** in the format from `reference/formats.md`. Save blog articles as a Markdown file (e.g. `posts/<slug>.md`).
6. **Make the cover image** (blog articles). Follow the `infintrix-brand` skill. Render it with `scripts/render_cover.py` (see "Cover image"), look at the PNG, and set `cover_image:` in the front matter.
7. **Run the checks below** and attach editor notes.
8. **Publish** blog articles to erp.infintrixtech.com as described below. LinkedIn and guest posts are delivered as text only.

## Publishing to erp.infintrixtech.com (Blog Post doctype)

Blog articles go to the Frappe **Blog Post** doctype on https://erp.infintrixtech.com through `scripts/erp_blog.py` (run it with the path to this skill's `scripts/` folder).

**Always Markdown.** Every post uses `content_type = "Markdown"`, with the body in `content_md`. Never use HTML or Rich Text, and never write to `content` or `content_html`. The script enforces this on both create and update. Don't change it.

**Credentials come from environment variables:** `INFINTRIX_ERP_API_KEY`, `INFINTRIX_ERP_API_SECRET` (and optionally `INFINTRIX_ERP_URL`). The script also reads `~/.config/infintrix/erp.env`.
1. Run `python3 scripts/erp_blog.py check`. If it prints `OK`, the variables are already set: use them and don't ask again.
2. If it prints `MISSING_CREDENTIALS` (first use only), ask the user for their ERPNext API key and API secret. These come from erp.infintrixtech.com → User → Settings → API Access → Generate Keys, on a user who can create Blog Posts. Suggest they run `python3 scripts/erp_blog.py setup` themselves in a terminal, since it prompts with the secret hidden. If they paste the values in chat instead, save them with
   `printf '%s\n%s\n' "<key>" "<secret>" | python3 scripts/erp_blog.py setup`.
   Setup writes `~/.config/infintrix/erp.env` (chmod 600) and adds a line to `~/.zshrc`/`~/.bashrc` that sources it, so the values are environment variables in every later session. Never repeat the key or secret back in chat, put them in a file inside the repo, or commit them.
3. If `check` returns HTTP 401/403, the keys are wrong or lack permission. Ask for new ones and run `setup` again.

**Front matter for publishing:** add `blogger:` and `blog_category:` (Link fields, both required). Get valid names with `python3 scripts/erp_blog.py options`. If the user hasn't chosen, use blogger `Muqeet` (Muqeet Mughal) and the closest category (e.g. `erp-implementation` for implementation, cost or rollout topics; `erpnext`, `erp-software-comparison`, `ai-agents`, an industry category otherwise), and say which you used. To check the doctype's fields on this site, run `python3 scripts/erp_blog.py fields`.

**Meta tags (filled on every publish).** The script sets, from the front matter:
- `meta_title` (front-matter `meta_title`, else `title`; 60 chars max, cut at a word) and `meta_description` (155 max).
- `custom_keywords`: `primary_keyword` + `secondary_keywords`, comma-separated.
- `custom_meta` (child table, **Website Meta Tag** rows of `key`/`value`), rebuilt on every publish in this order: `title`, `description`, `robots` (`follow, index, max-snippet:-1, max-video-preview:-1, max-image-preview:large`), `og:locale` (en_US), `og:type` (article), `og:title`, `og:description`, `og:url` (`https://infintrixtech.com/blog/<slug>`, or front-matter `canonical_url`), `og:site_name`, `article:section` (category title), `og:image`, `og:image:secure_url`, `og:image:width`, `og:image:height`, `og:image:alt`, `og:image:type`, `twitter:card` (summary_large_image), `twitter:title`, `twitter:description`, `twitter:image`, `twitter:label1/data1` (Written by / blogger full name), `twitter:label2/data2` (Time to read / N minutes).
After publishing, check the script's `Meta:` line reports the tag count, keywords set and image set. Don't hand-edit these rows in Desk; change the front matter and republish.

**Cover image (required for blog articles).** Every post needs a 1200x630 PNG cover, used as `meta_image`, `custom_featured_image`, `og:image` and `twitter:image`.
1. Load the `infintrix-brand` skill and follow it: **light cover** (Infintrix is always light; dark covers are not wanted dark), one 50 degree slash-cut device, real full-colour logo, Geist headline, Geist Mono path eyebrow, no gradient background, no emoji.
2. Add a **topic photo** (see "Topic photo" below). The cover must show what the article is about; a text-only cover is not acceptable to the user.
3. **Two photos preferred, slash optional.** Prefer both a main and a second topic photo (e.g. rice-mill interior + paddy field) and the slash is optional: pass `--photo main.jpg --photo2 second.jpg` to get the collage template (`blog-cover-photos.html`: text and logo left, two rounded photos right, no slash). Use the one-photo slash version only when a second good photo does not exist.
   Render: `python3 scripts/render_cover.py posts/<slug>.png --title "<short title>" --subtitle "<one sentence>" --eyebrow /<target-page-path> --photo <photo.jpg> --credit "Photo: <artist>, <licence>, Wikimedia Commons" [--figure "<real number>" --figure-label "<what it counts>"]`. The figure must come from the article or `proof-points.md` (a count, or a case-study result such as `10 → 3`); leave it out rather than invent one.
4. Open the PNG (vision_analyze) and check it: text not clipped, nothing overlapping the slash band except the figure, logo clear, photo sharp. Keep the title under about 60 characters.
5. Add `cover_image: <slug>.png` (path relative to the Markdown file) and optionally `cover_alt:` to the front matter. `publish` uploads it as a public file attached to the post. `--image FILE` overrides it.
If Chrome isn't available, say so and ask the user for an image rather than publishing without one.

If Chrome aborts when run as root inside a container, launch it with `--no-sandbox` (wrap the binary and put the wrapper on PATH as `chromium`).

**Topic photo (Wikimedia Commons).** Pexels, Unsplash, Pixabay and Openverse sit behind Cloudflare and refuse scripted fetches; Wikimedia Commons works.
- MediaWiki API with a descriptive User-Agent: `action=query&generator=search&gsrsearch=<term> filetype:bitmap&gsrnamespace=6&gsrlimit=20&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1400`. It sometimes answers `cirrussearch-too-busy-error`: retry with ~8 s sleeps.
- Accept licences CC0, Public domain, CC BY, CC BY-SA; never NC or ND; width at least 1400. Keep artist, licence and file URL.
- Quality matters to the user: build a PIL contact sheet of 10-20 numbered candidates, look at it, and pick a sharp, well-lit, relevant colour photo. Skip B&W archive scans (HABS/NYPL results for "rice mill"), blur, close-up faces and other companies' logos. Landscape/crop-friendly subject photos (e.g. paddy fields) often beat the literal object when literal photos are poor.
- Credit goes on the cover chip and as a last line of the article body ("Cover photo: artist, licence, via Wikimedia Commons" + file URL). BY-SA needs credit; say so when presenting options.
- Show the user 2 options and let him choose when the topic is new; he prefers to give feedback while work is in progress rather than have decisions made silently.

**Route is the bare slug.** The `route` field must be exactly the front-matter `slug` (e.g. `erpnext-implementation-hidden-costs`), never `blog/<category>/<slug>` or `blog/<slug>`: the Next.js site adds `/blog/` itself. The script sets it on create and update; if `publish` prints a route with a `/` in it, fix it before going further.

**Draft first, then live only on a yes.**
- `python3 scripts/erp_blog.py publish posts/<slug>.md --dry-run` previews the payload.
- `python3 scripts/erp_blog.py publish posts/<slug>.md` creates (or updates, matched by slug or title) the post as a **draft** (`published = 0`). Give the user the Desk link it prints.
- Add `--live` (sets `published = 1` and `published_on`) only after the user explicitly says to publish this post. Publishing makes it public.
- **Standing auto-publish.** If the user has given a standing directive to publish without review (e.g. a daily job), publish live directly, but hold the higher bar that replaces the review: no `[NEEDS FACT]` left in the body (rewrite the sentence instead), every link live-checked, unsourced claims removed, a CTA that says what the reader gets. Then verify the live URL (not just the save response) and tell the user what went live.
- **Refreshes: clear the old HTML.** When rewriting a Markdown post, also set the legacy `content` field to an empty string. The site still ships it in the page data, so stale or unsourced claims in it stay in the page source even after `content_md` changes.
- Everything after the `<!-- editor-notes -->` marker is stripped and never published. The leading H1 is dropped because Frappe renders the title itself.

## Publishing old drafts

- Before publishing an old unpublished draft, `list_documents` Blog Post with `route like %<keyword>%`: drafts are often rewrites of an already-published post (same keyword, og:url pointing at the other route). Publishing both cannibalizes; skip it and propose updating the live post instead.
- The site answers 200 for unpublished drafts too (it can render a draft's route), so a 200 alone does not prove a post is live: check the og:title changed to the new title.
- Competitor prices (e.g. odoo.com/pricing) can be read with `curl -A 'Mozilla/5.0'` + tag stripping; they are geo/currency dependent and may show a 12-month intro discount. Quote them as "listed when checked <month year>, <currency>" with the link, never as a fixed price.

## Year stamps in titles and slugs

- Stamp content with the year it will be READ in: from 1 December the target year is next year. Never write a past year.
- Keep the year out of the `route`/slug and put it only in title, meta and body, so each annual refresh edits text and needs no redirect. Posts whose slug already has a year need a one-time move to a year-free slug with a permanent 301 in the website repo's `next.config` redirects (dev branch, user approves merge and deploy).

## Refreshing existing posts

Many published posts carry stale years in the title/slug ("... in 2025") and have large impressions with almost no clicks, so refreshing beats writing new where data supports it.
1. Pull Search Console page data (last 90 days) and rank `/blog/` pages by impressions with weak CTR or position 8-60; pull each candidate's queries.
2. Rewrite for the current year around the real queries; verify any new facts or mark `[NEEDS FACT]`. Keep the existing route/slug so URLs and rankings do not break.
3. Do not touch the live post. Save the rewrite as a file, show the user old vs new title, keywords with GSC numbers, key changes and the new cover, and apply with `update_document` only after he says ok.
4. **GSC triage before rewriting.** A cluster of "best X platform/service/tool" queries at position ~3 with zero clicks is likely automated impressions: do not judge the refresh by them; target the real queries at position 20-50. Strip invented stats, case studies and per-vendor claims from the old text; keep vendor descriptions generic ("confirm with the vendor") and quote prices only from `pricing.ts`.
5. **Apply via the ERP MCP** (no API key needed): upload the cover with `scp` to the ERP `public/files/` dir and `curl` it for 200, then `update_document` on the Blog Post (doc name usually still has the old year; the route stays year-free) with `content_md`, `title`, `meta_title`, `meta_description`, `custom_keywords`, `custom_featured_image`, `meta_image`, `blogger` and a full replacement `custom_meta` list (title, description, robots, og:*, twitter:*, article:modified_time; ~25 rows). The `meta_description` field cuts at 140 chars: keep the full text in the `custom_meta` description row. The `blog_intro` field cuts at 200 chars mid-word: write a purpose-made intro of 200 chars or less instead of truncating the first paragraph. Leave a valid existing `blogger` (e.g. Moazam) as is; only set `Muqeet` when empty or invalid. Old HTML in `content` can stay; the site renders `content_md` when `content_type` is Markdown.
6. **Verify on the live page, not the save response.** Poll the bare URL with no query string: `?nc=...` cache-busters hit a separate stale cache entry and kept showing the old/fallback page (og:title "ERPNext Partner") long after the bare URL was updated. Unpublished routes also return 200 with that generic fallback, so a 200 alone proves nothing; check og:title. The site caches for up to ~10 minutes and `curl` returns the old page until then: poll `og:title`, `og:image`, `twitter:card`, the stale-claim strings gone and the new price/table present, with a 40-60 s sleep between tries. An old `&amp;amp;` in a title means the old record is still being served.
7. Log the apply in `marketing/blog/log.md` and `refresh-tracking.md` (baseline numbers are the pre-change ones).
8. **Comparison posts:** one short side-by-side table (best suited to, licensing model, customization), no prices; do NOT write a section per competitor. Each competitor gets its own article, kept in `marketing/blog/article-backlog.md`.

## How to promote without sounding like an ad

- Lead with the reader's problem (spreadsheets, slow month-end, approvals stuck in inboxes, stock nobody trusts) and teach something real. Promotion earns its place by being the obvious next step.
- Position Infintrix through specifics: named offers with prices, the methodology, "customization that survives upgrades", consultants and developers on one team, support after go-live, and case-study numbers. Specific claims sell; adjectives do not.
- Comparison posts (ERPNext vs X): be fair and accurate about the other product, give honest criteria, then show where ERPNext fits and why Infintrix is a good partner to implement it. Never make false or unverifiable claims about competitors.
- Mention Infintrix naturally 3-6 times in a blog article. The "How Infintrix helps" section and the CTA carry the hard sell.
- Match region to page: Pakistan topics → `/solutions/...` pages and `/erpnext-fbr-digital-invoicing`; UAE → `/best-erp-software-in-uae`; US → `/erp-implementation-services-usa`; industry topics → the matching industry page.

## Linking rules

- Only link to URLs in `site-map.md` or confirmed live. Never guess a slug.
- Use full absolute URLs (`https://infintrixtech.com/...`) so links still work when the text is pasted into a CMS, LinkedIn or a guest site.
- Anchor text describes the destination ("ERPNext migration services", "QuickBooks to ERPNext case study"). Vary it; never "click here".
- Link each page once per piece. Put the primary page in the first 150 words.

## Truth rules (non-negotiable)

- Use only facts from `proof-points.md` or the live site. Never invent clients, testimonials, reviews, statistics, awards, certifications or partner status. Where a fact would help but you don't have it, write `[NEEDS FACT: ...]`.
- Attribute case-study numbers to that case study and link it.
- Industry statistics need a real, named source; otherwise state the point without a number.
- Don't promise outcomes ("guaranteed 50% savings"). Describe what was achieved for a named project.

## Checks before delivering

- [ ] One clear primary page, linked in the first 150 words; CTA points to /contact or a fitting /offers/ page.
- [ ] Every link is an absolute infintrixtech.com URL that appears in the map or was confirmed live; none duplicated.
- [ ] At least one case-study proof point, linked.
- [ ] No invented facts; any gaps marked `[NEEDS FACT]`.
- [ ] Brand voice: no banned words, no emoji, no exclamation marks, sentence-case headings.
- [ ] Doesn't duplicate an existing blog post's main keyword (or this is flagged).
- [ ] Format rules from `formats.md` followed (front block and FAQ for blogs; single link and hashtags for LinkedIn; limited promotion and bio for guest posts).
- [ ] Editor notes attached below the `<!-- editor-notes -->` marker: target pages, URLs used (checked live or not), facts and sources, placeholders, suggested internal links from existing posts.
- [ ] Cover image rendered from the brand template, checked by eye, set as `cover_image`.
- [ ] Front matter has `meta_title` (<=60), `meta_description` (<=155), `primary_keyword`, `secondary_keywords`; the publish output shows meta tags, keywords and image all set.
- [ ] `route` is the bare slug (no `blog/` or category prefix).
- [ ] Publishing: Markdown content type, saved as draft unless the user said to publish live, credentials taken from environment variables and never echoed.
