#!/usr/bin/env python3
"""Render an on-brand 1200x630 cover image for an Infintrix blog post.

Uses the infintrix-brand template (../../infintrix-brand/templates/blog-cover.html)
and headless Google Chrome / Chromium. Fonts load from Google Fonts, so it needs
network access.

    python3 scripts/render_cover.py posts/<slug>.png \
        --title "Hidden costs of ERPNext implementation" \
        --subtitle "Eight cost lines most quotes leave out, and how to price each one." \
        --eyebrow /erpnext-cost --figure 8 --figure-label "lines to price"

Copy rules (from infintrix-brand): sentence case, no exclamation marks or emoji,
title under about 60 characters, subtitle one sentence. --figure is optional: use one
real number from the article (a count or a case-study result), never an invented one.
"""
import argparse
import html
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "..", "infintrix-brand", "templates", "blog-cover.html")
CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]


def find_chrome():
    for c in CHROMES:
        p = c if os.path.isabs(c) else shutil.which(c)
        if p and os.path.exists(p):
            return p
    sys.exit("Google Chrome or Chromium not found. Install one, or render the template by hand.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out", help="Output PNG path, e.g. posts/<slug>.png")
    a.add_argument("--title", required=True)
    a.add_argument("--subtitle", default="")
    a.add_argument("--eyebrow", default="/blog", help="Mono path eyebrow, e.g. /erpnext-cost")
    a.add_argument("--figure", default="", help="Optional key figure shown on the slash band, e.g. 8 or 10 → 3")
    a.add_argument("--figure-label", default="")
    a.add_argument("--photo", default="", help="Optional topic photo (local file). Uses the photo template; pass --credit for attribution")
    a.add_argument("--credit", default="", help="Photo credit line, e.g. 'Photo: Name, CC BY 4.0, Wikimedia Commons'")
    a.add_argument("--photo2", default="", help="Second topic photo: uses the two-photo collage template (no slash)")
    args = a.parse_args()

    n = len(args.title)
    size, lh = (60, 68) if n <= 42 else (52, 60) if n <= 60 else (44, 52)
    vals = {
        "title": args.title, "subtitle": args.subtitle, "eyebrow": args.eyebrow,
        "figure": args.figure, "figure_label": args.figure_label,
    }
    tpl = TEMPLATE.replace("blog-cover.html", "blog-cover-photos.html" if args.photo2 else "blog-cover-photo.html") if args.photo else TEMPLATE
    page = open(tpl, encoding="utf-8").read()
    if args.photo:
        import base64, io
        from PIL import Image
        im = Image.open(args.photo).convert("RGB"); im.thumbnail((1400, 1400))
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
        page = page.replace("{{photo}}", "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode())
        if args.photo2:
            im2 = Image.open(args.photo2).convert("RGB"); im2.thumbnail((1400, 1400))
            b2 = io.BytesIO(); im2.save(b2, "JPEG", quality=88)
            page = page.replace("{{photo2}}", "data:image/jpeg;base64," + base64.b64encode(b2.getvalue()).decode())
        page = page.replace("{{credit}}", html.escape(args.credit)).replace("{{credit_display}}", "block" if args.credit else "none")
    for k, v in vals.items():
        page = page.replace("{{" + k + "}}", html.escape(v))
    page = (page.replace("{{title_size}}", str(size)).replace("{{title_lh}}", str(lh))
                .replace("{{fig_display}}", "block" if args.figure else "none"))

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "cover.html")
        open(src, "w", encoding="utf-8").write(page)
        subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1200,630",
                        "--virtual-time-budget=8000", f"--screenshot={out}", "file://" + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(out):
        sys.exit("Render failed: no image written.")
    print(out)


if __name__ == "__main__":
    main()
