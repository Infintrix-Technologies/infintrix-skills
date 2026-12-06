#!/usr/bin/env python3
"""Pull the latest facts and visual assets from infintrixtech.com for a reel.

Downloads, from the home page and any extra pages you name:
  - logos (site logo.svg, client logos under /images/clients-logos/)
  - images (/images/..., og:image, Next.js /_next/image sources resolved to the original file)
  - icons and SVGs (favicon, apple-touch-icon, linked .svg files, and inline <svg> elements saved as files)
and writes:
  - assets/site/manifest.json : every asset with its page, alt text, kind and local path
  - assets/site/facts.md      : page titles, headings, prices and figures found on each page,
                                 so the script uses what the site says today

Usage:
  python3 fetch_site_assets.py reels/<slug>/assets/site
  python3 fetch_site_assets.py reels/<slug>/assets/site --pages /offers /case-studies/xyz
  python3 fetch_site_assets.py reels/<slug>/assets/site --sitemap   # list every page URL
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

BASE = "https://infintrixtech.com"
UA = "Mozilla/5.0 (infintrix-promo-reels asset fetch)"


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        return data if binary else data.decode("utf-8", "replace")


def original_src(src):
    """/_next/image?url=%2Fimages%2Fx.webp&w=3840 -> /images/x.webp"""
    p = urllib.parse.urlparse(src)
    if p.path.startswith("/_next/image"):
        q = urllib.parse.parse_qs(p.query)
        if "url" in q:
            return q["url"][0]
    return src


class Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets, self.headings, self.title = [], [], ""
        self._in, self._buf, self._svg_depth, self._svg = None, "", 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self._svg_depth:
            self._svg.append(self.get_starttag_text() or "")
            if tag == "svg":
                self._svg_depth += 1
            return
        if tag == "svg":
            self._svg_depth = 1
            self._svg = [self.get_starttag_text() or ""]
            return
        if tag == "img" and a.get("src"):
            self.assets.append({"src": a["src"], "alt": a.get("alt", ""), "kind": "image"})
        if tag == "source" and a.get("srcset"):
            self.assets.append({"src": a["srcset"].split()[0], "alt": "", "kind": "image"})
        if tag == "link" and a.get("href"):
            rel = (a.get("rel") or "").lower()
            if "icon" in rel or a["href"].endswith(".svg"):
                self.assets.append({"src": a["href"], "alt": rel, "kind": "icon"})
        if tag == "meta" and a.get("content") and (a.get("property") or a.get("name", "")) in (
                "og:image", "twitter:image"):
            self.assets.append({"src": a["content"], "alt": "og image", "kind": "image"})
        if tag in ("title", "h1", "h2", "h3"):
            self._in, self._buf = tag, ""

    def handle_startendtag(self, tag, attrs):
        if self._svg_depth:
            self._svg.append(self.get_starttag_text() or "")
            return
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self._svg_depth:
            self._svg.append(f"</{tag}>")
            if tag == "svg":
                self._svg_depth -= 1
                if self._svg_depth == 0:
                    self.assets.append({"inline_svg": "".join(self._svg), "alt": "", "kind": "svg"})
            return
        if tag == self._in:
            text = " ".join(self._buf.split())
            if tag == "title":
                self.title = text
            elif text:
                self.headings.append((tag, text))
            self._in = None

    def handle_data(self, d):
        if self._svg_depth:
            self._svg.append(html.escape(d))
        elif self._in:
            self._buf += d


def figures(text):
    """Prices and stat-like figures, e.g. $99, from $149, 30+ projects, 0% to 65%."""
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = " ".join(plain.split())
    pats = [r"(?:from\s+)?\$\s?\d[\d,]*(?:\.\d+)?", r"\b\d+\+\s+[A-Za-z]+(?:\s+[A-Za-z]+)?",
            r"\b\d+(?:\.\d+)?%(?:\s+to\s+\d+(?:\.\d+)?%)?"]
    found = []
    for p in pats:
        for m in re.finditer(p, plain):
            s = max(0, m.start() - 50)
            found.append(plain[s:m.end() + 40].strip())
    seen, out = set(), []
    for f in found:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out[:40]


def safe_name(url, kind):
    path = urllib.parse.urlparse(url).path
    name = os.path.basename(path) or "asset"
    sub = "logos" if ("logo" in path.lower()) else ("icons" if kind == "icon" else "images")
    return sub, re.sub(r"[^A-Za-z0-9._-]", "_", name)


def main():
    global BASE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--pages", nargs="*", default=[], help="extra page paths, e.g. /offers /about")
    ap.add_argument("--sitemap", action="store_true", help="print all page URLs from sitemap.xml and exit")
    ap.add_argument("--site", default=BASE, help="site root, default https://infintrixtech.com; use https://alpineerp.com for Alpine ERP")
    a = ap.parse_args()
    BASE = a.site.rstrip("/")

    if a.sitemap:
        xml = get(BASE + "/sitemap.xml")
        for loc in re.findall(r"<loc>(.*?)</loc>", xml):
            print(loc)
        return

    os.makedirs(a.out, exist_ok=True)
    manifest, facts = [], [f"# {BASE} facts (fetched live)\n"]
    seen = set()

    # Always grab the master logo.
    pages = ["/"] + [p if p.startswith("/") else "/" + p for p in a.pages]
    extra = [{"src": "/logo.svg", "alt": "master logo", "kind": "image"}]

    for page in pages:
        url = BASE + page
        try:
            text = get(url)
        except Exception as e:
            print(f"WARN could not fetch {url}: {e}", file=sys.stderr)
            continue
        sc = Scan()
        sc.feed(text)
        facts.append(f"\n## {page}\nTitle: {sc.title}\n")
        for tag, h in sc.headings[:30]:
            facts.append(f"- {tag}: {h}")
        figs = figures(text)
        if figs:
            facts.append("\nFigures and prices seen:")
            facts += [f"- ...{f}..." for f in figs]

        items = sc.assets + (extra if page == "/" else [])
        for i, it in enumerate(items):
            if "inline_svg" in it:
                svg = it["inline_svg"]
                h = hashlib.sha1(svg.encode()).hexdigest()[:10]
                if h in seen:
                    continue
                seen.add(h)
                rel = os.path.join("svg", f"inline-{h}.svg")
                os.makedirs(os.path.join(a.out, "svg"), exist_ok=True)
                if 'xmlns=' not in svg[:200]:
                    svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
                open(os.path.join(a.out, rel), "w", encoding="utf-8").write(svg)
                manifest.append({"page": page, "kind": "svg", "local": rel, "source": "inline"})
                continue
            src = urllib.parse.urljoin(url, original_src(html.unescape(it["src"])))
            if not src.startswith(BASE) or src in seen:
                continue
            seen.add(src)
            sub, name = safe_name(src, it["kind"])
            if src.lower().endswith(".svg"):
                sub = "logos" if sub == "logos" else "svg"
            os.makedirs(os.path.join(a.out, sub), exist_ok=True)
            rel = os.path.join(sub, name)
            try:
                open(os.path.join(a.out, rel), "wb").write(get(src, binary=True))
            except Exception as e:
                print(f"WARN skip {src}: {e}", file=sys.stderr)
                continue
            manifest.append({"page": page, "kind": it["kind"], "alt": it["alt"], "url": src, "local": rel})

    json.dump(manifest, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)
    open(os.path.join(a.out, "facts.md"), "w", encoding="utf-8").write("\n".join(facts) + "\n")
    kinds = {}
    for m in manifest:
        kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
    print(f"OK {len(manifest)} assets {kinds} -> {a.out} (see manifest.json, facts.md)")


if __name__ == "__main__":
    main()
