# Case study file format

One Markdown file per case study, e.g. `case-studies/<slug>.md`. Front matter maps to Case Study fields; the body (after the H1, which is dropped) goes to `content` (Markdown Editor). Anything after `<!-- editor-notes -->` is never saved.

```markdown
---
title: QuickBooks to ERPNext migration for HarborPoint Distributors
slug: quickbooks-to-erpnext-migration-harborpoint
client_type: B2B                       # B2B | B2C | Internal | Academic
customer:                              # optional: exact Customer name in ERPNext
related_project:                       # optional: exact Project name
publication_date: 2026-12-01           # optional; set automatically on --live
summary: HarborPoint ran sales, purchasing and stock across QuickBooks and spreadsheets. Infintrix moved them to ERPNext in one system, and month-end close dropped from 10 days to 3.
primary_metric: Month-end close cut from 10 days to 3
stakeholder_details:                   # optional: "Name, Title" (only with permission)
testimonial:                           # optional: name of an existing Testimonial record
hero_image: quickbooks-to-erpnext-migration-harborpoint.png   # local file (uploaded) or /files/... path
metrics:
  - Month-end close | 10 days | 3 days | 70
  - Inventory variance | 8% | 1.2% | 85
---

# QuickBooks to ERPNext migration for HarborPoint Distributors

## The client
...

## The challenge
...

## What we built
...

## How we delivered it
...

## Results
...

## Tech stack
ERPNext, Frappe, ...

<!-- editor-notes -->
Sources for every number, open questions, [NEEDS FACT] list.
```

Metric lines are `- name | before | after | improvement`; leave trailing parts empty when unknown (`- Orders automated | | 90% of orders`). Improvement is a plain number (percent).
