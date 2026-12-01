#!/usr/bin/env python3
"""Rebuild reference/site-map.md from the live infintrixtech.com sitemap.

Usage:
    python3 scripts/refresh_site_map.py            # writes ../reference/site-map.md
    python3 scripts/refresh_site_map.py --stdout   # prints instead of writing

Standard library only. Fetches every URL in sitemap.xml (except /jobs/ and
legal pages), reads <title>, meta description and <h1>, and groups pages by
section so the blog writer can pick real link targets.
"""
import concurrent.futures as cf
import datetime as dt
import html
import os
import re
import sys
import urllib.request

SITE = "https://infintrixtech.com"
UA = "Mozilla/5.0 (infintrix-blog-writer site-map refresh)"
SKIP = ("/jobs/", "/privacy-policy", "/terms-of-service")

GROUPS = [
    ("Core pages", lambda p: p in ("/", "/about", "/contact", "/methodology", "/industries",
                                    "/case-studies", "/blog", "/careers", "/services", "/offers")),
    ("Fixed-price offers (strongest CTA for small, specific needs)", lambda p: p.startswith("/offers/")),
    ("ERPNext services", lambda p: p.startswith("/services/erpnext") or p.startswith("/services/hire-erpnext")
        or p in ("/erpnext-support", "/erpnext-cost", "/erpnext-pricing", "/erpnext-fbr-digital-invoicing")),
    ("Other services", lambda p: p.startswith("/services/")),
    ("Case studies (proof; link when making a claim)", lambda p: p.startswith("/case-studies/")),
    ("Ready-made solutions (Pakistan-focused, ERPNext based)", lambda p: p.startswith("/solutions/")),
    ("Regional landing pages", lambda p: p in ("/best-erp-software-in-uae", "/erp-implementation-services-usa")),
    ("Industry pages", lambda p: not p.startswith("/blog/")),
    ("Existing blog posts (link as further reading; do not duplicate their topic)", lambda p: p.startswith("/blog/")),
]


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")


def grab(pattern, text):
    m = re.search(pattern, text, re.S | re.I)
    if not m:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()


def page_info(url):
    path = url.replace(SITE, "") or "/"
    try:
        t = fetch(url)
    except Exception as e:  # keep going; report the failure in the map
        return path, {"title": "", "desc": f"(fetch failed: {e.__class__.__name__})", "h1": ""}
    return path, {
        "title": grab(r"<title[^>]*>(.*?)</title>", t),
        "desc": grab(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', t),
        "h1": grab(r"<h1[^>]*>(.*?)</h1>", t),
    }


def clean_title(info):
    title = info["title"].split(" · ")[0].split(" | ")[0].strip()
    return title or info["h1"] or "(untitled)"


def main():
    xml = fetch(f"{SITE}/sitemap.xml")
    urls = [u.strip() for u in re.findall(r"<loc>([^<]+)</loc>", xml)]
    urls = [u for u in urls if not any(s in u for s in SKIP)]
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        pages = dict(ex.map(page_info, urls))

    out = [
        "# infintrixtech.com page map",
        "",
        f"Generated {dt.date.today().isoformat()} from {SITE}/sitemap.xml by `scripts/refresh_site_map.py` "
        f"({len(pages)} pages). Only link to URLs listed here or confirmed live on the site.",
        "",
    ]
    placed = set()
    for name, test in GROUPS:
        rows = [p for p in pages if p not in placed and test(p)]
        if not rows:
            continue
        out += [f"## {name}", ""]
        for p in sorted(rows):
            placed.add(p)
            info = pages[p]
            line = f"- `{SITE}{p if p != '/' else ''}` — {clean_title(info)}"
            if info["desc"] and not p.startswith("/blog/"):
                line += f". {info['desc'][:170].rstrip()}"
            out.append(line)
        out.append("")
    text = "\n".join(out)

    if "--stdout" in sys.argv:
        print(text)
        return
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reference", "site-map.md")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Wrote {os.path.normpath(dest)} ({len(pages)} pages)")


if __name__ == "__main__":
    main()
