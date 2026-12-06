#!/usr/bin/env python3
"""Infintrix brand assets for Python renderers (PIL): colour tokens, brand fonts and the real logo.

Other skills import this instead of copying colours, fonts or logo geometry:

    sys.path.insert(0, "<skills>/infintrix-brand/scripts"); import brand_assets as B
    B.C["blue_700"]                      # colour tokens as RGB tuples
    B.font("geist", 60, 600)             # Geist 100-900, Geist Mono; Poppins 500/600 for the logo wordmark only
    B.logo(120, "reversed")              # RGBA logo built from reference/logo-master.svg
    B.logo(48, "full", mark_only=True)

The logo is read from reference/logo-master.svg (the mark's polygons and the wordmark's
position, size and length), never redrawn by hand. Variants follow SKILL.md: full colour,
reversed (Deep Navy / dark), white (on Blue) and ink (one colour).

Fonts download once from the google/fonts GitHub repo into ~/.cache/infintrix-brand/fonts
(override with INFINTRIX_FONT_DIR).

CLI:
    brand_assets.py fonts                         Download and check the brand fonts.
    brand_assets.py logo OUT.png [--height 120] [--variant full|reversed|white|ink] [--mark-only] [--bg HEX]
    brand_assets.py palette                       Print the colour tokens.
Needs Pillow (and network the first time, for fonts).
"""
import argparse
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO_SVG = os.path.join(HERE, "..", "reference", "logo-master.svg")


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------- colour tokens (SKILL.md "Color") ----------
_HEX = {
    "blue_50": "#EEF4FB", "blue_100": "#D9E7F6", "blue_200": "#B5CFEC", "blue_300": "#8FBDEB",
    "blue_400": "#5C9AD6", "blue_500": "#3C80C2", "blue_600": "#2A66AC", "blue_700": "#164A91",
    "blue_800": "#102F63", "blue_900": "#0B1F3F",
    "n_0": "#FFFFFF", "n_50": "#F6F8FB", "n_100": "#EDF1F6", "n_200": "#DDE3EC", "n_300": "#C3CCD9",
    "n_500": "#7A869A", "n_600": "#586174", "n_900": "#0B0F14",
    "grad_a": "#1544A8", "grad_b": "#3D82C6",
}
C = {k: hexrgb(v) for k, v in _HEX.items()}
C.update(blue=C["blue_700"], sky=C["blue_500"], ink=C["n_900"], navy=C["blue_900"], mist=C["blue_50"],
         white=C["n_0"])
SLASH_DEG = 50                     # every decorative diagonal

# ---------- fonts ----------
_GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONT_FILES = {
    ("poppins", 500): ("Poppins-Medium.ttf", _GF + "poppins/Poppins-Medium.ttf"),
    ("poppins", 600): ("Poppins-SemiBold.ttf", _GF + "poppins/Poppins-SemiBold.ttf"),
    ("geist", None): ("Geist[wght].ttf", _GF + "geist/Geist%5Bwght%5D.ttf"),
    ("mono", None): ("GeistMono[wght].ttf", _GF + "geistmono/GeistMono%5Bwght%5D.ttf"),
}
FONT_DIR = os.environ.get("INFINTRIX_FONT_DIR", os.path.expanduser("~/.cache/infintrix-brand/fonts"))
_font_cache = {}


def font_path(family, weight=None):
    if family == "inter":
        family = "geist"                             # old name: the brand body face is Geist now (matches the website)
    key = (family, weight if family == "poppins" else None)
    if key not in FONT_FILES:
        raise ValueError(f"No brand font {family} {weight}. Poppins is 500 or 600 only (never 700).")
    name, url = FONT_FILES[key]
    path = os.path.join(FONT_DIR, name)
    if not os.path.exists(path):
        os.makedirs(FONT_DIR, exist_ok=True)
        tmp = path + ".part"
        with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
            f.write(r.read())
        os.replace(tmp, path)
    return path


def font(family, size, weight=500):
    """family: 'geist' (headlines and text, up to 600), 'mono' (Geist Mono) or 'poppins' (500/600, logo wordmark only).
    'inter' is accepted as an old alias for 'geist'."""
    from PIL import ImageFont
    if family == "inter":
        family = "geist"
    size = int(round(size))
    key = (family, size, weight)
    if key in _font_cache:
        return _font_cache[key]
    f = ImageFont.truetype(font_path(family, weight), size)
    if family in ("geist", "mono"):
        try:
            axes = f.get_variation_axes()
            vals = []
            for ax in axes:
                nm = ax.get("name", b"")
                nm = nm.decode() if isinstance(nm, bytes) else str(nm)
                if nm.lower().startswith("weight"):
                    vals.append(weight)
                elif nm.lower().startswith("optical"):
                    vals.append(max(ax["minimum"], min(ax["maximum"], size * 0.75)))
                else:
                    vals.append(ax.get("default", ax["minimum"]))
            f.set_variation_by_axes(vals)
        except Exception:
            pass                                     # FreeType without variation support: default instance
    _font_cache[key] = f
    return f


# ---------- logo ----------
def _parse_logo():
    s = open(LOGO_SVG, encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    polys = []
    for pts, fill in re.findall(r'<polygon points="([^"]+)" fill="([^"]+)"', s):
        xy = [tuple(float(v) for v in p.split(",")) for p in pts.split()]
        polys.append((xy, fill.upper()))
    texts = []
    for attrs, body in re.findall(r"<text ([^>]+)>([^<]+)</text>", s):
        a = dict(re.findall(r'([\w-]+)="([^"]+)"', attrs))
        texts.append({"text": body, "x": float(a["x"]), "y": float(a["y"]), "size": float(a["font-size"]),
                      "length": float(a.get("textLength", 0)) or None, "fill": a.get("fill", "")})
    return vb, polys, texts


_LOGO = None


def logo(height, variant="full", mark_only=False):
    """RGBA logo image `height` px tall. variant: full | reversed | white | ink."""
    from PIL import Image, ImageDraw
    global _LOGO
    if _LOGO is None:
        _LOGO = _parse_logo()
    (vx, vy, vw, vh), polys, texts = _LOGO
    ss = 4                                            # supersample for clean edges
    scale = height / vh * ss
    width_units = 100 if mark_only else vw
    im = Image.new("RGBA", (int(width_units * scale) + ss, int(vh * scale) + ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    slash_fill = "#164A91"                            # the slash is the darker polygon in the master
    mark_cols = {"full": None, "reversed": ("#5C9AD6", "#FFFFFF"), "white": ("#FFFFFF", "#FFFFFF"),
                 "ink": ("#0B0F14", "#0B0F14")}[variant]
    for xy, fill in polys:
        col = fill
        if mark_cols:
            col = mark_cols[1] if fill == slash_fill else mark_cols[0]
        d.polygon([(x * scale, y * scale) for x, y in xy], fill=hexrgb(col) + (255,))
    if not mark_only:
        word = {"full": ("#1544A8", "#3D82C6", "#0B0F14"), "reversed": ("#FFFFFF", "#8FBDEB", "#FFFFFF"),
                "white": ("#FFFFFF", "#FFFFFF", "#FFFFFF"), "ink": ("#0B0F14", "#0B0F14", "#0B0F14")}[variant]
        for i, t in enumerate(texts):
            f = font("poppins", t["size"] * scale, 500)
            asc, desc = f.getmetrics()
            tw = int(f.getlength(t["text"])) + 4
            mask = Image.new("L", (tw, asc + desc + 4), 0)
            ImageDraw.Draw(mask).text((2, asc + 2), t["text"], font=f, fill=255, anchor="ls")
            if t["length"]:                           # SVG textLength + spacingAndGlyphs: stretch to exact length
                mask = mask.resize((int(t["length"] * scale), mask.height), Image.LANCZOS)
            if i == 0:                                # wordmark: 90 degree gradient
                a, b = hexrgb(word[0]), hexrgb(word[1])
                grad = Image.new("RGBA", mask.size)
                gp = grad.load()
                for x in range(mask.width):
                    u = x / max(1, mask.width - 1)
                    c = tuple(int(a[k] + (b[k] - a[k]) * u) for k in range(3)) + (255,)
                    for y in range(mask.height):
                        gp[x, y] = c
            else:
                grad = Image.new("RGBA", mask.size, hexrgb(word[2]) + (255,))
            baseline_top = t["y"] * scale - asc - 2       # text baseline sits exactly at the SVG y
            im.paste(grad, (int(t["x"] * scale), int(baseline_top)), mask)
    out = im.resize((max(1, im.width // ss), max(1, im.height // ss)), Image.LANCZOS)
    return out


def clear_space(height):
    """Minimum clear space around the logo in px (one stroke width = 19/48 of the mark height)."""
    return height * 19 / 48


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fonts")
    sub.add_parser("palette")
    lg = sub.add_parser("logo")
    lg.add_argument("out")
    lg.add_argument("--height", type=int, default=120)
    lg.add_argument("--variant", default="full", choices=["full", "reversed", "white", "ink"])
    lg.add_argument("--mark-only", action="store_true")
    lg.add_argument("--bg", help="Background hex, e.g. 0B1F3F (default transparent)")
    a = p.parse_args()
    if a.cmd == "fonts":
        for fam, w in (("geist", 400), ("mono", 500), ("poppins", 500), ("poppins", 600)):
            print(fam, w, font_path(fam, w))
            font(fam, 40, w)
        print("OK")
    elif a.cmd == "palette":
        for k, v in _HEX.items():
            print(f"{k:10s} {v}")
    else:
        from PIL import Image
        im = logo(a.height, a.variant, a.mark_only)
        if a.bg:
            pad = int(clear_space(a.height))
            bg = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), hexrgb(a.bg) + (255,))
            bg.alpha_composite(im, (pad, pad))
            im = bg
        im.save(a.out)
        print(a.out, im.size)


if __name__ == "__main__":
    sys.exit(main())
