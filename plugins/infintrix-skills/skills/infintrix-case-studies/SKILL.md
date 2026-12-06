---
name: infintrix-case-studies
description: Create, update, export, publish and unpublish Infintrix Technologies case studies stored in the Case Study doctype on erp.infintrixtech.com, which the Next.js site (infintrixtech.com/case-studies) reads over the API. Use whenever asked to write, add, edit, rewrite, publish, list or unpublish a case study, client success story or portfolio project for Infintrix, or to make a case study hero image.
---

# Infintrix case studies

**Infintrix only.** The Case Study doctype feeds the infintrixtech.com headless Next.js site. Alpine ERP has no case studies here; if asked for one, write it as a Markdown document for the user and do not touch erp.infintrixtech.com.

Case studies live in the **Case Study** doctype (module Website) on https://erp.infintrixtech.com. The Next.js website renders them from the Frappe REST API, so what you save there is what visitors see at `https://infintrixtech.com/case-studies/<slug>`. The user's explicit instructions override this file.

Files:
- `scripts/erp_case_study.py`: check, fields, list, get (export to Markdown), save (create/update), unpublish.
- `reference/format.md`: the Markdown + front-matter file this skill writes, mapped to doctype fields.
- `reference/nextjs-api.md`: how the Next.js site should fetch case studies (fields, filters, images).

Related skills: `infintrix-brand` (voice and the hero image), `infintrix-blog-writer` (shares credentials, `erp_blog.py` helpers and `render_cover.py`; its `reference/proof-points.md` lists published case-study numbers).

## Doctype (checked 2026-12-01; re-run `fields` if anything fails)
- Overview: `title` (required), `client_type` (B2B / B2C / Internal / Academic), `slug` (auto from title if empty), `customer` (Link Customer), `related_project` (Link Project), `publication_date`.
- The Narrative: `summary` (Small Text, executive summary), `content` (Markdown Editor).
- Metrics & Proof: `primary_metric` (Data, headline result), `measurable_metrics` (child table **Case Study Metric**: `metric_name` required, `before_value`, `after_value`, `improvement_` Percent), `testimonial` (Link **Testimonial**: client_name, feedback, designation, rating, picture, is_published), `stakeholder_details` (name and title).
- Media & Publishing: `hero_image`, `attachment` (PDF), `is_published`, `is_gated`, `gated_web_form`.
- Naming: `CS-.#####`. There are no SEO meta fields on this doctype; the site derives meta from title, summary and hero image.

## Credentials
Same environment variables as the blog writer: `INFINTRIX_ERP_API_KEY`, `INFINTRIX_ERP_API_SECRET` (or `~/.config/infintrix/erp.env`). Run `python3 scripts/erp_case_study.py check`.
- `MISSING_CREDENTIALS` → run the blog writer's `erp_blog.py setup` (it prompts with the secret hidden). If the user pastes the key and secret in chat, pipe them into `setup` and never echo them back.
- `HTTP 403 ... Case Study` → the API user lacks permission. Ask an admin to give that user read/write/create on Case Study (e.g. the Website Manager role) and stop; don't try other users.

## Workflow
1. **Collect real facts first.** A case study is a factual record about a real client. Ask the user (or read the project notes / Project doc they point to) for: client name or an approved anonymous description, industry and region, the problem, what Infintrix built (modules, integrations, custom apps), timeline, and measured results with before and after values. Never invent clients, numbers, quotes or testimonials. Unknowns become `[NEEDS FACT: ...]`; the script refuses `--live` while any remain.
2. **Check for an existing one.** `list`, and if the client or project is already there, `get <slug> -o case-studies/<slug>.md` and edit that file rather than creating a duplicate.
3. **Write** `case-studies/<slug>.md` in the format in `reference/format.md`. Voice from `infintrix-brand`: plain, specific, outcome first; no "seamless", "cutting-edge", "revolutionary", "leverage", "world-class", exclamation marks or emoji. Sentence-case headings. Body sections: The client, The challenge, What we built, How we delivered it, Results, Tech stack (and an optional quote only if a real Testimonial exists).
4. **Metrics.** One row per measured result in `metrics:`. `primary_metric` is the single strongest result in a short phrase (e.g. "Month-end close cut from 10 days to 3"). `improvement_` is a number only when it can be computed from before/after or the client stated it.
5. **Hero image.** Load `infintrix-brand` and render a 1200x630 image with the shared template:
   `python3 ../infintrix-blog-writer/scripts/render_cover.py case-studies/<slug>.png --title "<client>: <outcome>" --subtitle "<one sentence>" --eyebrow /case-studies/<slug> --figure "<primary number, e.g. 10 → 3>" --figure-label "<what it measures>"`
   Look at the PNG before using it. Set `hero_image: <slug>.png` in the front matter.
6. **Save unpublished.** `python3 scripts/erp_case_study.py save case-studies/<slug>.md --dry-run`, then without `--dry-run`. Give the user the Desk link. Check the output reports the metric rows and hero image.
   Editing an existing case study keeps its published state: a live one stays live after `save`, so treat edits to live records as public changes and confirm them with the user first.
7. **Publish only on an explicit yes** for this case study: `save ... --live` (sets `is_published=1` and `publication_date` if empty). Unpublish with `unpublish <slug>`.
8. **After publishing**, add the new result to `infintrix-blog-writer/reference/proof-points.md` (client, measured result, `/case-studies/<slug>`) so blog posts can cite it, once the page is live on the site.

## Checks before saving
- [ ] Every claim, number, client name and quote came from the user or a source they named; gaps marked `[NEEDS FACT]`.
- [ ] Client is named only if the user confirmed the client agreed; otherwise describe them ("a UK meat processor").
- [ ] `title`, `slug`, `client_type`, `summary` (2-3 sentences), `primary_metric`, at least one `metrics` row, `hero_image` set.
- [ ] Brand voice, sentence-case headings, no banned words, no emoji.
- [ ] Saved unpublished unless the user said to publish this one.
