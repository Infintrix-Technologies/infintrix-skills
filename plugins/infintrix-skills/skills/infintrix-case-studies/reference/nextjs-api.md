# Reading case studies from the Next.js site

The website should read only published records, server-side, with an API key that has read-only access to Case Study (never ship the key to the browser).

List page:
```
GET https://erp.infintrixtech.com/api/resource/Case Study
  ?filters=[["is_published","=",1]]
  &fields=["name","slug","title","summary","primary_metric","hero_image","client_type","publication_date"]
  &order_by=publication_date desc
  &limit_page_length=100
Authorization: token <key>:<secret>
```

Detail page (`/case-studies/[slug]`):
```
GET /api/resource/Case Study?filters=[["slug","=","<slug>"],["is_published","=",1]]&fields=["name"]
GET /api/resource/Case Study/<name>        -> full doc incl. measurable_metrics[] and content (Markdown)
GET /api/resource/Testimonial/<testimonial> -> only if `testimonial` is set and that Testimonial is_published
```

Rendering notes:
- `content` is Markdown; render it with a Markdown renderer (headings start at H2; the page renders `title` as H1).
- `hero_image` is a `/files/...` path; prefix `https://erp.infintrixtech.com`. Images are 1200x630 and double as `og:image`.
- Meta: `<title>` = title, description = summary (trim to 155 chars), og:image = hero_image, canonical = `https://infintrixtech.com/case-studies/<slug>`.
- `measurable_metrics[]`: `metric_name`, `before_value`, `after_value`, `improvement_` (percent, may be 0/null = not stated).
- `is_gated` + `gated_web_form`: show the summary and a form instead of the full content/PDF `attachment`.
- Revalidate on a timer (ISR) or a webhook on Case Study save, since editors publish from the ERP.
