#!/usr/bin/env python3
"""Manage Case Study records on erp.infintrixtech.com (Frappe doctype `Case Study`, module Website).

The Next.js site (infintrixtech.com) reads published case studies from this doctype over the
Frappe REST API, so field values here are what visitors see. See reference/nextjs-api.md.

Credentials: the same INFINTRIX_ERP_API_KEY / INFINTRIX_ERP_API_SECRET (or ~/.config/infintrix/erp.env)
as infintrix-blog-writer. Run that skill's `erp_blog.py setup` once if they are missing.
The API user needs read/write/create on Case Study (e.g. the Website Manager role).

Commands:
    check                 Verify credentials and Case Study permission.
    fields                Print the Case Study and Case Study Metric fields on this site.
    list                  List case studies (name, slug, title, published).
    get NAME|SLUG [-o F]  Export one case study as Markdown with front matter (edit, then `save`).
    save FILE.md          Create or update (matched by slug) from Markdown + front matter.
        --live            Set is_published=1. Without it a new record is saved unpublished and an
                          existing one keeps its current state (editing a live one stays live).
        --image FILE      Hero image to upload (overrides front-matter `hero_image`).
        --dry-run         Show the payload without sending it.
    unpublish NAME|SLUG   Set is_published=0.

Standard library only. Secrets are never printed.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "infintrix-blog-writer", "scripts"))
import erp_blog as erp  # noqa: E402  (shared credentials, HTTP and upload helpers)

DT = "Case%20Study"
NOTES_MARKER = "<!-- editor-notes -->"
SCALARS = ["title", "slug", "client_type", "customer", "related_project", "publication_date",
           "summary", "primary_metric", "testimonial", "stakeholder_details", "is_gated", "gated_web_form"]
CLIENT_TYPES = {"B2B", "B2C", "Internal", "Academic"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse(path):
    """Front matter: `key: value` lines plus a `metrics:` block of `- name | before | after | improvement%` items."""
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        sys.exit("No front matter: start the file with a --- block (see reference/format.md).")
    meta, metrics, in_metrics = {}, [], False
    for line in m.group(1).splitlines():
        if in_metrics and re.match(r"\s+-\s+", line):
            parts = [p.strip() for p in re.sub(r"^\s+-\s+", "", line).split("|")]
            parts += [""] * (4 - len(parts))
            row = {"metric_name": parts[0], "before_value": parts[1], "after_value": parts[2]}
            imp = parts[3].rstrip("%").strip()
            if imp:
                try:
                    row["improvement_"] = float(imp)
                except ValueError:
                    sys.exit(f"Metric '{parts[0]}': improvement must be a number, got '{parts[3]}'.")
            metrics.append(row)
            continue
        in_metrics = False
        kv = re.match(r"\s*([A-Za-z_]+)\s*:\s*(.*)$", line)
        if kv:
            if kv.group(1) == "metrics":
                in_metrics = True
                continue
            meta[kv.group(1)] = re.sub(r"(^|\s+)#.*$", "", kv.group(2)).strip().strip("'\"")
    body = m.group(2).split(NOTES_MARKER)[0].strip()
    h1 = re.match(r"^#\s+(.+)\n+", body)
    if h1:                                   # the site renders the title itself
        meta.setdefault("title", h1.group(1).strip())
        body = body[h1.end():]
    return meta, metrics, body.strip() + "\n"


def find(ref):
    for flt in ([["slug", "=", ref]], [["name", "=", ref]], [["title", "=", ref]]):
        r = erp.api("GET", f"/api/resource/{DT}", params={"filters": json.dumps(flt), "fields": '["name"]'})
        if r.get("data"):
            return r["data"][0]["name"]
    return None


def cmd_check(_a):
    erp.cmd_check(_a)
    erp.api("GET", f"/api/resource/{DT}", params={"limit_page_length": 1})
    print("OK: Case Study is readable.")


def cmd_fields(_a):
    r = erp.api("GET", "/api/method/frappe.desk.form.load.getdoctype", params={"doctype": "Case Study"})
    for d in r.get("docs", []):
        print(f"== {d['name']}")
        for f in d.get("fields", []):
            if "Break" not in f["fieldtype"]:
                opts = f" -> {f['options']}".replace("\n", ", ") if f.get("options") else ""
                print(f"  {f['fieldname']}: {f['fieldtype']}{opts}{' (required)' if f.get('reqd') else ''}")


def cmd_list(_a):
    r = erp.api("GET", f"/api/resource/{DT}", params={
        "fields": json.dumps(["name", "slug", "title", "is_published", "publication_date"]),
        "order_by": "publication_date desc", "limit_page_length": 500})
    for d in r.get("data", []):
        state = "live" if d.get("is_published") else "draft"
        print(f"{d['name']} | {state} | {d.get('publication_date') or '-'} | {d.get('slug') or '-'} | {d['title']}")


def cmd_get(a):
    name = find(a.ref) or sys.exit(f"No Case Study matching '{a.ref}'.")
    d = erp.api("GET", f"/api/resource/{DT}/{urllib.parse.quote(name)}")["data"]
    lines = ["---"] + [f"{k}: {d[k]}" for k in SCALARS if d.get(k) not in (None, "", 0)]
    if d.get("hero_image"):
        lines.append(f"hero_image: {d['hero_image']}")
    if d.get("measurable_metrics"):
        lines.append("metrics:")
        for m in d["measurable_metrics"]:
            imp = m.get("improvement_")
            lines.append(f"  - {m['metric_name']} | {m.get('before_value') or ''} | {m.get('after_value') or ''}"
                         f" | {'' if imp in (None, 0) else imp}".rstrip(" |"))
    lines += ["---", "", f"# {d['title']}", "", (d.get("content") or "").strip(), ""]
    out = "\n".join(lines)
    if a.output:
        open(a.output, "w", encoding="utf-8").write(out)
        print(f"Wrote {a.output} ({name}, {'live' if d.get('is_published') else 'draft'})")
    else:
        print(out)


def cmd_save(a):
    meta, metrics, body = parse(a.file)
    if not meta.get("title"):
        sys.exit("No title.")
    if meta.get("client_type") and meta["client_type"] not in CLIENT_TYPES:
        sys.exit(f"client_type must be one of {sorted(CLIENT_TYPES)}.")
    if "[NEEDS FACT" in body or any("[NEEDS FACT" in str(v) for v in meta.values()):
        if a.live:
            sys.exit("Refusing --live: the file still has [NEEDS FACT] placeholders.")
        print("Warning: [NEEDS FACT] placeholders present; saving unpublished.")
    slug = meta.get("slug") or slugify(meta["title"])
    doc = {k: meta[k] for k in SCALARS if meta.get(k)}
    doc.update(slug=slug, content=body, measurable_metrics=metrics)
    if a.live:
        doc["is_published"] = 1      # otherwise an update keeps the current state; a new record starts unpublished
    if "is_gated" in doc:
        doc["is_gated"] = 1 if str(doc["is_gated"]).lower() in ("1", "true", "yes") else 0
    if a.live and not doc.get("publication_date"):
        doc["publication_date"] = dt.date.today().isoformat()

    image = a.image or meta.get("hero_image")
    local_image = None
    if image and image.startswith(("/files/", "http")):
        doc["hero_image"] = image                       # already on the server
    elif image:
        local_image = image if os.path.isabs(image) else os.path.join(os.path.dirname(os.path.abspath(a.file)), image)
        if not os.path.exists(local_image):
            sys.exit(f"Hero image not found: {local_image}. Render one with infintrix-blog-writer/scripts/render_cover.py.")

    if a.dry_run:
        print(json.dumps({"hero_image_upload": local_image, "doc": dict(doc, content=body[:300] + "...")}, indent=2))
        return

    name = find(slug)
    if name:
        d = erp.api("PUT", f"/api/resource/{DT}/{urllib.parse.quote(name)}", doc)["data"]
        action = "Updated"
    else:
        d = erp.api("POST", f"/api/resource/{DT}", dict(doc, is_published=doc.get("is_published", 0)))["data"]
        action = "Created"
    if local_image:
        url = erp.upload_file(local_image, d["name"], "hero_image", "Case Study")
        d = erp.api("PUT", f"/api/resource/{DT}/{urllib.parse.quote(d['name'])}", {"hero_image": url})["data"]
    base, _, _ = erp.creds()
    print(f"{action} Case Study {d['name']} '{d['title']}' ({'live' if d.get('is_published') else 'unpublished'}).")
    print(f"Metrics: {len(d.get('measurable_metrics') or [])} rows, hero image {'set' if d.get('hero_image') else 'MISSING'}.")
    print(f"Desk: {base}/app/case-study/{urllib.parse.quote(d['name'])}")
    print(f"Site path once live: https://infintrixtech.com/case-studies/{d.get('slug') or slug}")


def cmd_unpublish(a):
    name = find(a.ref) or sys.exit(f"No Case Study matching '{a.ref}'.")
    erp.api("PUT", f"/api/resource/{DT}/{urllib.parse.quote(name)}", {"is_published": 0})
    print(f"Unpublished {name}.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("check", "fields", "list"):
        sub.add_parser(c)
    g = sub.add_parser("get"); g.add_argument("ref"); g.add_argument("-o", "--output")
    s = sub.add_parser("save"); s.add_argument("file"); s.add_argument("--live", action="store_true")
    s.add_argument("--image"); s.add_argument("--dry-run", action="store_true")
    u = sub.add_parser("unpublish"); u.add_argument("ref")
    a = p.parse_args()
    {"check": cmd_check, "fields": cmd_fields, "list": cmd_list, "get": cmd_get,
     "save": cmd_save, "unpublish": cmd_unpublish}[a.cmd](a)


if __name__ == "__main__":
    main()
