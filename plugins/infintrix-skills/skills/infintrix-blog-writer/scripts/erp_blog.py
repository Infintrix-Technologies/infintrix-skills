#!/usr/bin/env python3
"""Publish Infintrix blog articles to the Blog Post doctype on erp.infintrixtech.com (Frappe).

Credentials come from environment variables:
    INFINTRIX_ERP_API_KEY, INFINTRIX_ERP_API_SECRET   (required)
    INFINTRIX_ERP_URL                                 (optional, default https://erp.infintrixtech.com)
If they are not set, the script falls back to ~/.config/infintrix/erp.env, which `setup` writes.

Commands:
    setup                 Save API key/secret (prompts, or reads two lines from stdin) to
                          ~/.config/infintrix/erp.env (chmod 600) and source it from your shell
                          profile so they are environment variables in every new terminal.
    check                 Verify the credentials (prints the logged-in user only).
    options               List Blogger and Blog Category names to use in front matter.
    fields                Print the Blog Post doctype fields on this site.
    publish FILE.md       Create or update a Blog Post from a Markdown file with front matter.
        --live            Set published=1 (default: saved as draft, published=0).
        --blogger NAME    Override front-matter `blogger`.
        --category NAME   Override front-matter `blog_category`.
        --image FILE      Cover image to upload (overrides front-matter `cover_image`).
        --dry-run         Show the payload without sending it.

Every publish also fills the SEO fields: meta_title (<=60), meta_description (<=155),
custom_keywords (primary + secondary keywords), and the `custom_meta` child table
(Website Meta Tag rows: title, description, robots, og:*, article:section, twitter:*).
If a cover image is given (front-matter `cover_image: path/to.png`, made with
scripts/render_cover.py), it is uploaded and set as meta_image and custom_featured_image,
and og:image / twitter:image tags are added.

Standard library only. Secrets are never printed.
"""
import argparse
import datetime as dt
import getpass
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ENV_FILE = os.path.expanduser("~/.config/infintrix/erp.env")
DEFAULT_URL = "https://erp.infintrixtech.com"
SITE_URL = "https://infintrixtech.com"          # public site the post renders on (og:url)
ROBOTS = "follow, index, max-snippet:-1, max-video-preview:-1, max-image-preview:large"
NOTES_MARKER = "<!-- editor-notes -->"


# ---------- credentials ----------

def load_env_file():
    vals = {}
    if os.path.exists(ENV_FILE):
        for line in open(ENV_FILE, encoding="utf-8"):
            m = re.match(r"\s*(?:export\s+)?([A-Z_]+)=(.*)", line)
            if m:
                vals[m.group(1)] = m.group(2).strip().strip("'\"")
    return vals


def creds():
    file_vals = load_env_file()
    get = lambda k, d=None: os.environ.get(k) or file_vals.get(k) or d
    key, secret = get("INFINTRIX_ERP_API_KEY"), get("INFINTRIX_ERP_API_SECRET")
    url = get("INFINTRIX_ERP_URL", DEFAULT_URL).rstrip("/")
    if not key or not secret:
        sys.exit("MISSING_CREDENTIALS: INFINTRIX_ERP_API_KEY / INFINTRIX_ERP_API_SECRET are not set. "
                 "Run: python3 scripts/erp_blog.py setup")
    return url, key, secret


def cmd_setup(args):
    if sys.stdin.isatty():
        key = input("ERPNext API key: ").strip()
        secret = getpass.getpass("ERPNext API secret (hidden): ").strip()
    else:
        lines = [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]
        if len(lines) < 2:
            sys.exit("Expected two lines on stdin: API key, then API secret.")
        key, secret = lines[0], lines[1]
    if not key or not secret:
        sys.exit("Key and secret are both required.")
    os.makedirs(os.path.dirname(ENV_FILE), exist_ok=True)
    fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(f"export INFINTRIX_ERP_URL='{args.url.rstrip('/')}'\n")
        f.write(f"export INFINTRIX_ERP_API_KEY='{key}'\n")
        f.write(f"export INFINTRIX_ERP_API_SECRET='{secret}'\n")
    os.chmod(ENV_FILE, 0o600)
    print(f"Saved credentials to {ENV_FILE} (permissions 600).")

    if not args.no_profile:
        shell = os.path.basename(os.environ.get("SHELL", "zsh"))
        profile = os.path.expanduser("~/.zshrc" if shell == "zsh" else "~/.bashrc")
        line = f'[ -f "{ENV_FILE}" ] && source "{ENV_FILE}"  # infintrix-blog-writer'
        existing = open(profile, encoding="utf-8").read() if os.path.exists(profile) else ""
        if ENV_FILE not in existing:
            with open(profile, "a", encoding="utf-8") as f:
                f.write(f"\n{line}\n")
            print(f"Added a source line to {profile}; new terminals will have the variables set.")
        else:
            print(f"{profile} already sources the file.")
    os.environ.update(INFINTRIX_ERP_API_KEY=key, INFINTRIX_ERP_API_SECRET=secret, INFINTRIX_ERP_URL=args.url)
    cmd_check(args)


# ---------- HTTP ----------

def api(method, path, payload=None, params=None):
    url, key, secret = creds()
    full = url + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(full, data=data, method=method, headers={
        "Authorization": f"token {key}:{secret}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        msg = body
        try:
            j = json.loads(body)
            msg = j.get("exception") or j.get("_server_messages") or j.get("message") or body
        except ValueError:
            pass
        sys.exit(f"HTTP {e.code} on {method} {path}: {str(msg)[:600]}")


def cmd_check(_args):
    r = api("GET", "/api/method/frappe.auth.get_logged_user")
    print(f"OK: authenticated as {r.get('message')}")


def cmd_options(_args):
    for dt_name, fields in (("Blogger", ["name", "full_name"]), ("Blog Category", ["name", "title"])):
        r = api("GET", f"/api/resource/{urllib.parse.quote(dt_name)}",
                params={"fields": json.dumps(fields), "limit_page_length": 200})
        print(f"{dt_name}:")
        for row in r.get("data", []):
            print("  - " + " | ".join(str(row.get(f, "")) for f in fields))


def cmd_fields(_args):
    r = api("GET", "/api/method/frappe.desk.form.load.getdoctype", params={"doctype": "Blog Post"})
    for d in r.get("docs", []):
        if d.get("name") == "Blog Post":
            for f in d.get("fields", []):
                if f.get("fieldtype") not in ("Section Break", "Column Break", "Tab Break"):
                    req = " (required)" if f.get("reqd") else ""
                    opts = f" -> {f['options']}" if f.get("options") and f["fieldtype"] in ("Link", "Select") else ""
                    print(f"{f['fieldname']}: {f['fieldtype']}{opts}{req}")


# ---------- publish ----------

def parse_markdown(path):
    text = open(path, encoding="utf-8").read()
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r"\s*([A-Za-z_]+)\s*:\s*(.*)$", line)
            if kv:
                v = kv.group(2).strip()
                if v.startswith("[") and v.endswith("]"):
                    v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                else:
                    v = v.strip("'\"")
                meta[kv.group(1)] = v
        body = m.group(2)
    body = body.split(NOTES_MARKER)[0].strip()          # editor notes never get published
    h1 = re.match(r"^#\s+(.+)\n+", body)
    if h1:                                               # Frappe renders the title as the H1
        meta.setdefault("title", h1.group(1).strip())
        body = body[h1.end():]
    return meta, body.strip() + "\n"


def clip(text, limit):
    """Shorten to `limit` chars at a word boundary (never mid-word)."""
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit + 1].rsplit(" ", 1)[0].rstrip(" ,;:-|")
    return cut


def keywords(meta):
    kws = []
    for k in [meta.get("primary_keyword")] + list(meta.get("secondary_keywords") or []):
        if isinstance(k, str) and k.strip() and k.strip().lower() not in (x.lower() for x in kws):
            kws.append(k.strip())
    return ", ".join(kws)


def upload_file(path, docname, fieldname="meta_image", doctype="Blog Post"):
    """Upload a public file attached to a document (Blog Post by default); returns its /files/... URL."""
    url, key, secret = creds()
    boundary = "----infintrix" + os.urandom(8).hex()
    fields = {"is_private": "0", "doctype": doctype, "docname": docname, "fieldname": fieldname}
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    name = os.path.basename(path)
    ctype = "image/png" if name.lower().endswith(".png") else (
        "image/webp" if name.lower().endswith(".webp") else "image/jpeg")
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                 f"Content-Type: {ctype}\r\n\r\n".encode() + open(path, "rb").read() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(url + "/api/method/upload_file", data=b"".join(parts), method="POST", headers={
        "Authorization": f"token {key}:{secret}", "Accept": "application/json",
        "Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())["message"]["file_url"]
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} uploading {name}: {e.read().decode(errors='ignore')[:400]}")


def image_size(path):
    """(width, height) for PNG files, else None. Standard library only."""
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    return None


def meta_tags(meta, title, desc, slug, author, read_time, category_title, image=None):
    """Rows for the `custom_meta` child table (Website Meta Tag: key/value)."""
    page = meta.get("canonical_url") or f"{SITE_URL}/blog/{slug}"
    rows = [("title", title), ("description", desc), ("robots", ROBOTS),
            ("og:locale", "en_US"), ("og:type", "article"), ("og:title", title),
            ("og:description", desc), ("og:url", page), ("og:site_name", "Infintrix Technologies")]
    if category_title:
        rows.append(("article:section", category_title))
    if image:
        rows += [("og:image", image["url"]), ("og:image:secure_url", image["url"])]
        if image.get("size"):
            rows += [("og:image:width", str(image["size"][0])), ("og:image:height", str(image["size"][1]))]
        rows += [("og:image:alt", image.get("alt") or title), ("og:image:type", image.get("type", "image/png"))]
    rows += [("twitter:card", "summary_large_image"), ("twitter:title", title), ("twitter:description", desc)]
    if image:
        rows.append(("twitter:image", image["url"]))
    if author:
        rows += [("twitter:label1", "Written by"), ("twitter:data1", author)]
    if read_time:
        rows += [("twitter:label2", "Time to read"), ("twitter:data2", f"{read_time} minutes")]
    return [{"key": k, "value": v} for k, v in rows if v]


def first_paragraph(md):
    for block in re.split(r"\n\s*\n", md):
        b = block.strip()
        if b and not b.startswith(("#", "-", "*", "|", ">", "```")):
            return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", b)[:300]
    return ""


def cmd_publish(args):
    meta, body = parse_markdown(args.file)
    title = meta.get("title")
    if not title:
        sys.exit("No title: add `title:` to the front matter or an H1 at the top.")
    slug = meta.get("slug") or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    blogger = args.blogger or meta.get("blogger") or os.environ.get("INFINTRIX_ERP_BLOGGER")
    category = args.category or meta.get("blog_category") or os.environ.get("INFINTRIX_ERP_BLOG_CATEGORY")
    if not blogger or not category:
        sys.exit("MISSING_FIELDS: Blog Post needs `blogger` and `blog_category`. "
                 "Run `python3 scripts/erp_blog.py options` and add them to the front matter.")

    seo_title = clip(meta.get("meta_title") or title, 60)
    seo_desc = clip(meta.get("meta_description") or first_paragraph(body), 155)
    image_path = args.image or meta.get("cover_image")
    if image_path and not os.path.isabs(image_path):
        image_path = os.path.join(os.path.dirname(os.path.abspath(args.file)), image_path)
    if image_path and not os.path.exists(image_path):
        sys.exit(f"Cover image not found: {image_path}. Render one with scripts/render_cover.py.")

    doc = {
        "title": title,
        "blogger": blogger,
        "blog_category": category,
        "blog_intro": meta.get("meta_description") or first_paragraph(body),
        "content_type": "Markdown",
        "content_md": body,
        "meta_title": seo_title,
        "meta_description": seo_desc,
        "custom_keywords": keywords(meta),
        "published": 1 if args.live else 0,
        # Route is the bare slug: the Next.js site serves /blog/<route>, so never prefix
        # "blog/" or the category ("blog/erp-implementation/<slug>" is wrong).
        "route": slug,
    }
    if meta.get("meta_image"):
        doc["meta_image"] = meta["meta_image"]
    if args.live:
        doc["published_on"] = meta.get("published_on") or dt.date.today().isoformat()

    if args.dry_run:
        preview = dict(doc, content_md=doc["content_md"][:300] + "...")
        preview["custom_meta"] = meta_tags(meta, seo_title, seo_desc, slug, blogger, None, category,
                                           {"url": "<uploaded image>", "size": image_size(image_path)}
                                           if image_path else None)
        print(json.dumps({"slug": slug, "cover_image": image_path, "doc": preview}, indent=2))
        return

    # Update if a post with this route (or title) exists, else create.
    existing = None
    for flt in ([["route", "like", f"%{slug}"]], [["title", "=", title]]):
        r = api("GET", "/api/resource/Blog%20Post",
                params={"filters": json.dumps(flt), "fields": json.dumps(["name", "route", "published"])})
        if r.get("data"):
            existing = r["data"][0]
            break

    if existing:                                         # PUT also corrects an old prefixed route
        res = api("PUT", f"/api/resource/Blog%20Post/{urllib.parse.quote(existing['name'])}", doc)
        action = "Updated"
    else:
        res = api("POST", "/api/resource/Blog%20Post", doc)
        action = "Created"
    d = res.get("data", {})
    name = d.get("name")

    # Second pass: cover image + custom_meta child table (needs the saved doc for read_time and to attach files).
    url, _, _ = creds()
    image, extra = None, {}
    if image_path:
        file_url = upload_file(image_path, name)
        extra.update(meta_image=file_url, custom_featured_image=file_url)
        image = {"url": url + file_url, "size": image_size(image_path),
                 "alt": meta.get("cover_alt") or title,
                 "type": "image/png" if image_path.lower().endswith(".png") else "image/jpeg"}
    elif d.get("meta_image"):
        mi = d["meta_image"]
        image = {"url": mi if mi.startswith("http") else url + mi, "alt": meta.get("cover_alt") or title}
    author = blogger
    try:
        author = api("GET", f"/api/resource/Blogger/{urllib.parse.quote(blogger)}")["data"].get("full_name") or blogger
    except SystemExit:
        pass
    cat_title = category
    try:
        cat_title = api("GET", f"/api/resource/Blog%20Category/{urllib.parse.quote(category)}")["data"].get("title") or category
    except SystemExit:
        pass
    extra["custom_meta"] = meta_tags(meta, seo_title, seo_desc, slug, author, d.get("read_time"), cat_title, image)
    d = api("PUT", f"/api/resource/Blog%20Post/{urllib.parse.quote(name)}", extra).get("data", d)
    print(f"Meta: {len(d.get('custom_meta') or [])} meta tags, keywords {'set' if d.get('custom_keywords') else 'empty'}, "
          f"image {'set' if d.get('meta_image') else 'MISSING'}.")
    state = "published" if d.get("published") else "draft"
    print(f"{action} Blog Post '{d.get('name')}' ({state}).")
    print(f"Desk: {url}/app/blog-post/{urllib.parse.quote(str(d.get('name')))}")
    if d.get("route"):
        print(f"Route: {d['route']}  ->  {SITE_URL}/blog/{d['route']}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup")
    s.add_argument("--url", default=os.environ.get("INFINTRIX_ERP_URL", DEFAULT_URL))
    s.add_argument("--no-profile", action="store_true", help="Don't add a source line to ~/.zshrc or ~/.bashrc")
    sub.add_parser("check")
    sub.add_parser("options")
    sub.add_parser("fields")
    pub = sub.add_parser("publish")
    pub.add_argument("file")
    pub.add_argument("--live", action="store_true")
    pub.add_argument("--blogger")
    pub.add_argument("--category")
    pub.add_argument("--image")
    pub.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    {"setup": cmd_setup, "check": cmd_check, "options": cmd_options,
     "fields": cmd_fields, "publish": cmd_publish}[a.cmd](a)


if __name__ == "__main__":
    main()
