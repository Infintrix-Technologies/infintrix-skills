# Output formats

## 1. Long-form blog article (Blog Post doctype on erp.infintrixtech.com)

Length 1,200-2,000 words unless asked otherwise. Write it as Markdown only (the post is stored with content type Markdown): no raw HTML blocks. Use this front block:

```
---
title: <55-65 chars, primary keyword near the start>
slug: <short-kebab-case, no year unless the post is time-bound; also used as-is for the `route` field>
meta_title: <50-60 chars for search results and og:title; defaults to title>
meta_description: <140-155 chars, includes keyword and a reason to click>
blogger: <Blogger name from `erp_blog.py options`>
blog_category: <Blog Category name from `erp_blog.py options`>
cover_image: <slug>.png   # 1200x630, made with scripts/render_cover.py (required)
cover_alt: <optional alt text; defaults to title>
canonical_url: <optional; defaults to https://infintrixtech.com/blog/<slug>>
primary_keyword: <one>
secondary_keywords: [<3-6>]
target_pages: [<the 1-3 infintrixtech.com pages this post exists to push>]
cta_page: <the one page the final CTA sends readers to>
---
```

Structure:
1. **H1** (same idea as title).
2. **Intro (80-120 words)**: name the reader's problem in their words, say what the post will give them. First internal link to the main target page within the first 150 words.
3. **Body: 4-7 H2 sections**, H3s where useful. Each section teaches something real (steps, numbers, checklists, trade-offs). At least one section shows how Infintrix handles this, with a case-study number from `proof-points.md` and a link to that case study.
4. **"How Infintrix helps"** section (100-200 words): the specific service or offer, what is included, who it is for, linked.
5. **FAQ**: 3-5 questions real buyers search for, 40-80 words each.
6. **Closing CTA**: one sentence plus one link (usually /contact for a discovery call, or an /offers/ page for a small fixed-price job).

Links: 4-8 internal links to infintrixtech.com, each with descriptive anchor text (never "click here"), each page linked once. External links only to authoritative sources (official Frappe/ERPNext docs, government sites such as FBR) and never to competitors' sales pages.

After the article, add a line containing only `<!-- editor-notes -->`, then the **Editor notes** block. Everything after the marker is stripped before publishing. The notes list: target pages, every URL used (and whether it was checked live), facts used with their source, any `[NEEDS FACT]` placeholders, and 2-3 suggested existing blog posts that should link to this new one.

## 2. LinkedIn / social post

- 120-250 words for LinkedIn (X/Twitter: under 280 characters).
- Line 1 is the hook: a specific problem, number or contrarian point. No "Excited to announce".
- Short paragraphs of 1-2 lines. One idea per post.
- One proof point (case-study number or concrete detail).
- End with a single CTA and exactly one infintrixtech.com link (company pages often get more reach with the link in the first comment; offer that as an option).
- 3-5 hashtags at the end, e.g. #ERPNext #Frappe #ERP plus one industry or region tag.
- No emoji, no exclamation marks (brand voice). If the user wants visuals, defer to the `infintrix-brand` skill (and `muqeet-content-branding` for Muqeet's personal posts).
- When repurposing a blog article, offer 2-3 post variants with different hooks.

## 3. Guest post (published on another site, links back to infintrixtech.com)

- 1,000-1,500 words. Educational first: host sites reject ads. Promotion is limited to the author bio plus 1-2 contextual links inside the body.
- Contextual links point to deep, useful pages (a guide, cost calculator, case study, or service page) with natural, varied anchor text. No exact-match anchor stuffing, no links in the first sentence.
- Do not copy or lightly reword an existing infintrixtech.com post: guest posts must be original to avoid duplicate content.
- Mention Infintrix by name at most 2-3 times in the body.
- End with an author bio (40-60 words), e.g.: "<Name> is <role> at Infintrix Technologies, an ERPNext implementation partner with offices in Lahore and Wyoming. Infintrix has delivered 30+ projects across 7+ countries. See how they <topic link>."
- Include a short pitch email (under 120 words) to the host editor if the user asks for one; do not send it.
