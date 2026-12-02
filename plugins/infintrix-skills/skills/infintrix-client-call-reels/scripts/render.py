#!/usr/bin/env python3
"""Render the reel: PIL frames piped into ffmpeg (1080x1920, 30 fps, H.264 crf 18, AAC).

Brand base comes from the infintrix-brand skill (scripts/brand_assets.py): real logo geometry,
Poppins 500/600 headlines, Inter UI text, JetBrains Mono path eyebrows, brand colours only,
one 50 degree slash device per layout. Themes (--theme): navy-slash, mist-paper, bracket-frame,
blueprint, or auto (a different theme from the last row in reference/theme-log.md).

Usage:
    render.py WORK --preview 1.5 8 21.3 ...    key frames -> build/preview/ (+ sheet.jpg); look at them
    render.py WORK                              full render -> WORK/Infintrix_<Topic>_Reel.mp4
    render.py WORK --log                        full render and append the theme to theme-log.md
    render.py --list-themes
Options: --theme NAME, --no-music, --fast (preset ultrafast, for drafts).
Writes build/captions.json (word times for QA), build/texts.json (every string drawn, for QA)
and build/render.json. Needs Pillow, numpy, scipy, ffmpeg; run build_audio.py + verify.py first.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reellib as R  # noqa: E402
sys.path.insert(0, R.BRAND_SCRIPTS)
import brand_assets as B  # noqa: E402

W_, H_, FPS = 1080, 1920, 30
C = B.C
THEME_LOG = os.environ.get("INFINTRIX_REEL_THEME_LOG", os.path.join(R.SKILL, "reference", "theme-log.md"))
THEMES = {
    "navy-slash": dict(bg=C["navy"], text=C["white"], muted=C["blue_300"], hl_bg=C["mist"], hl_fg=C["ink"],
                       card=C["blue_800"], card_line=C["blue_600"], accent=C["blue_400"], pill=C["blue_700"],
                       pill_fg=C["white"], logo="reversed", device="slash", caption_bar=None, icon=C["white"]),
    "mist-paper": dict(bg=C["mist"], text=C["ink"], muted=C["n_500"], hl_bg=C["blue_700"], hl_fg=C["white"],
                       card=C["white"], card_line=C["blue_200"], accent=C["blue_700"], pill=C["blue_700"],
                       pill_fg=C["white"], logo="full", device="rule", caption_bar=None, icon=C["blue_700"]),
    "bracket-frame": dict(bg=C["white"], text=C["ink"], muted=C["n_500"], hl_bg=C["blue_500"], hl_fg=C["white"],
                          card=C["mist"], card_line=C["blue_200"], accent=C["blue_700"], pill=C["blue_700"],
                          pill_fg=C["white"], logo="full", device="brackets", caption_bar=C["navy"],
                          cap_text=C["white"], cap_muted=C["blue_300"], icon=C["blue_700"]),
    "blueprint": dict(bg=C["navy"], text=C["white"], muted=C["blue_300"], hl_bg=C["blue_500"], hl_fg=C["white"],
                      card=None, card_line=C["blue_500"], accent=C["blue_500"], pill=C["blue_800"],
                      pill_fg=C["white"], logo="reversed", device="rule", caption_bar=None, grid=C["blue_800"],
                      icon=C["blue_500"], line_art=True),
}
ORDER = list(THEMES)
CAP_Y, CAP_W, CAP_SIZE, CAP_LH = 1420, 940, 60, 82        # captions live in y 1400-1600, clear of IG UI
CONTENT_TOP, CONTENT_BOTTOM = 300, 1300
TEXTS = set()


# ---------------- helpers ----------------
def clamp(x): return max(0.0, min(1.0, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t): t = clamp(t); c = 1.70158; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def rgba(c, a=1.0): return tuple(c[:3]) + (int(255 * clamp(a)),)
def poppins(s, w=600): return B.font("poppins", s, w)
def inter(s, w=500): return B.font("inter", s, w)
def mono(s, w=500): return B.font("mono", s, w)


ARROW = re.compile(r"\s*(→|->)\s*")


def text_img(s, font, col):
    """Text as RGBA. Arrows ('→' or '->') are drawn, because Poppins has no arrow glyph."""
    TEXTS.add(s)
    parts = ARROW.split(s)
    asc, desc = font.getmetrics()
    h = asc + desc + 6
    aw = int(font.size * 0.9)
    widths = [aw if p in ("→", "->") else int(font.getlength(p)) for p in parts]
    im = Image.new("RGBA", (max(1, sum(widths) + 8 + 10 * len(parts)), h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 2
    for p, w in zip(parts, widths):
        if p in ("→", "->"):
            x += 8
            y = asc * 0.62 + 3
            t = max(3, font.size // 12)
            d.line((x, y, x + w - t * 2, y), fill=rgba(col), width=t)
            d.polygon([(x + w, y), (x + w - font.size * 0.3, y - font.size * 0.22), (x + w - font.size * 0.3, y + font.size * 0.22)], fill=rgba(col))
            x += w + 8
        elif p:
            d.text((x, asc + 3), p, font=font, fill=rgba(col), anchor="ls")
            x += w
    return im.crop((0, 0, min(im.width, x + 4), h))


def fade(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def place(fr, im, x, y, a=1.0, scale=1.0, anchor="c"):
    if a <= 0.01 or scale <= 0.01 or im is None:
        return
    if abs(scale - 1) > 0.004:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    im = fade(im, a)
    if anchor == "c":
        x, y = x - im.width / 2, y - im.height / 2
    elif anchor == "l":
        y = y - im.height / 2
    fr.alpha_composite(im, (int(x), int(y)))


class Renderer:
    def __init__(self, W, theme):
        self.W, self.cfg = W, W.cfg
        self.E = W.edl()
        self.T = THEMES[theme]
        self.theme = theme
        self.INTRO, self.OUTRO, self.SPEECH = W.intro, W.outro, self.E.speech
        self.TOTAL = self.INTRO + self.SPEECH + self.OUTRO
        self.spk_label = lambda s: "Awais" if s == "A" else "Client"
        self.PT = {p["id"]: (self.INTRO + self.E.span(p["id"])[0], self.INTRO + self.E.span(p["id"])[1], p["speaker"], p["src"])
                   for p in self.E.pieces}
        self.bg = self.make_bg()
        self.load_grid()
        self.load_words()
        self.load_chapters()
        self.load_graphics()
        self.load_level()
        self.frames = {}
        self.cache = {}
        cfg = self.cfg                                   # every string that can appear, for QA
        TEXTS.update(cfg.get("intro", {}).get("lines", []) + cfg.get("outro", {}).get("lines", []))
        TEXTS.update(filter(None, [cfg.get("intro", {}).get("question")]))
        TEXTS.update(b["title"] for b in self.BT)
        TEXTS.update(P["caption"] for P in self.E.pieces)
        for g in self.G:
            TEXTS.update(filter(None, [g.get("text"), g.get("label")] + [i["text"] for i in g.get("items", [])]))

    # ---------- static assets ----------
    def make_bg(self):
        T = self.T
        im = Image.new("RGBA", (W_, H_), rgba(T["bg"]))
        d = ImageDraw.Draw(im)
        if T.get("grid"):
            for x in range(0, W_, 54):
                d.line((x, 0, x, H_), fill=rgba(T["grid"]), width=1)
            for y in range(0, H_, 54):
                d.line((0, y, W_, y), fill=rgba(T["grid"]), width=1)
        if T["device"] == "slash":                      # one Blue + Sky band, bottom-right, below the captions
            self.slash(d, 1660, H_, 900, 150, C["blue_700"])
            self.slash(d, 1660, H_, 800, 40, C["blue_500"])
        return im

    @staticmethod
    def slash(d, y0, y1, x_bottom, width, col):
        run = (y1 - y0) / math.tan(math.radians(B.SLASH_DEG))   # 50 degrees, leaning forward like "/"
        d.polygon([(x_bottom + run, y0), (x_bottom + run + width, y0), (x_bottom + width, y1), (x_bottom, y1)], fill=rgba(col))

    def slash_rule(self, fr, x, y, w, a):
        d = ImageDraw.Draw(fr)
        d.line((x, y, x + w / 2 - 22, y), fill=rgba(C["blue_200"], a), width=2)
        d.line((x + w / 2 + 22, y, x + w, y), fill=rgba(C["blue_200"], a), width=2)
        run = 24 / math.tan(math.radians(B.SLASH_DEG))
        cx = x + w / 2
        d.polygon([(cx - 4 + run / 2, y - 12), (cx + 6 + run / 2, y - 12), (cx + 6 - run / 2, y + 12), (cx - 4 - run / 2, y + 12)],
                  fill=rgba(C["blue_700"], a))

    def brackets(self, fr, x, y, w, h, a, col=None):
        """Frame a box with the mark's own bracket polygons (Sky Blue), scaled, never redrawn."""
        col = col or C["blue_500"]
        d = ImageDraw.Draw(fr)
        bh = min(260, h * 0.36)
        k = bh / 48
        left = [(20, 0), (39, 0), (19, 24), (39, 48), (20, 48), (0, 24)]           # from logo-master.svg
        right = [(61, 0), (80, 0), (100, 24), (80, 48), (61, 48), (81, 24)]
        cy = y + h / 2 - bh / 2
        d.polygon([(x - 30 - 39 * k + px * k, cy + py * k) for px, py in left], fill=rgba(col, a))
        d.polygon([(x + w + 30 + (px - 61) * k, cy + py * k) for px, py in right], fill=rgba(col, a))

    def card(self, w, h, r=24, fill=None, line=None, width=3):
        T = self.T
        im = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        f = fill if fill is not None else T["card"]
        d.rounded_rectangle((1, 1, w + 1, h + 1), r, fill=rgba(f) if f else None, outline=rgba(line or T["card_line"]), width=width)
        return im

    def pill(self, s, bg=None, fg=None, size=34, font=None, padx=26, pady=12):
        t = text_img(s, (font or poppins)(size), fg or self.T["pill_fg"])
        w, h = t.width + padx * 2, t.height + pady * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=rgba(bg or self.T["pill"]))
        im.alpha_composite(t, (padx, pady))
        return im

    def load_grid(self):
        g = self.cfg.get("grid")
        self.grid = self.grid_anon = None
        self.client_avatars, self.awais_photo = [], None
        if not g:
            return
        if g.get("image"):
            img = Image.open(self.W.p(g["image"])).convert("RGB")
        else:
            out = self.W.b("grid.png")
            R.run(["-y", "-ss", f"{g['frame']['t']:.3f}", "-i", self.W.source(g["frame"]["src"]), "-frames:v", "1", out])
            img = Image.open(out).convert("RGB")
        self.grid = img
        anon = img.copy()
        for x0, y0, x1, y1 in g.get("blur", []) + [[cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8] for cx, cy, r in g.get("client_avatars", [])]:
            x0, y0, x1, y1 = map(int, (max(0, x0), max(0, y0), min(img.width, x1), min(img.height, y1)))
            reg = anon.crop((x0, y0, x1, y1))
            reg = reg.resize((max(1, (x1 - x0) // 10), max(1, (y1 - y0) // 10)), Image.BILINEAR).resize((x1 - x0, y1 - y0), Image.BILINEAR)
            anon.paste(reg.filter(ImageFilter.GaussianBlur(16)), (x0, y0))   # pixelate + heavy blur
        self.grid_anon = anon
        anon.save(self.W.b("grid_anon.png"))
        for cx, cy, r in g.get("client_avatars", []):
            self.client_avatars.append(self.avatar(cx, cy, r, 180, anonymise=True))
        if g.get("awais_avatar"):
            self.awais_photo = self.avatar(*g["awais_avatar"], 170, anonymise=False)

    def avatar(self, cx, cy, r, size, anonymise):
        c = self.grid.crop((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6))
        if anonymise:
            c = c.resize((12, 12), Image.BILINEAR).resize((size, size), Image.BILINEAR).filter(ImageFilter.GaussianBlur(size // 7))
        else:
            c = c.resize((size, size), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
        m = Image.new("L", (size, size), 0)
        ImageDraw.Draw(m).ellipse((0, 0, size - 1, size - 1), fill=255)
        out = Image.new("RGBA", (size + 10, size + 10), (0, 0, 0, 0))
        ImageDraw.Draw(out).ellipse((0, 0, size + 9, size + 9), fill=rgba(self.T["card_line"]))
        out.paste(c.convert("RGBA"), (5, 5), m)
        return out

    # ---------- words / captions ----------
    def load_words(self):
        import difflib
        srcw = {k: self.W.words(k) for k in {p["src"] for p in self.E.pieces}}
        self.WORDS = []
        for P in self.E.pieces:
            pid, a, b = P["id"], P["a"], P["b"]
            mine = self.merge_punct(P["caption"].split())
            sw = [x for x in srcw[P["src"]] if a - 0.08 <= x[0] < b - 0.05]
            sm = difflib.SequenceMatcher(None, [R.norm_word(w) for w in mine], [R.norm_word(w) for _, w in sw], autojunk=False)
            tt = [None] * len(mine)
            for blk in sm.get_matching_blocks():
                for k in range(blk.size):
                    tt[blk.a + k] = sw[blk.b + k][0]
            known = [i for i, v in enumerate(tt) if v is not None]
            for i in range(len(mine)):
                if tt[i] is None:
                    lo = max([k for k in known if k < i], default=None)
                    hi = min([k for k in known if k > i], default=None)
                    t0 = tt[lo] if lo is not None else a + 0.1
                    t1 = tt[hi] if hi is not None else b - 0.25
                    i0 = lo if lo is not None else -1
                    i1 = hi if hi is not None else len(mine)
                    tt[i] = t0 + (t1 - t0) * (i - i0) / (i1 - i0)
            for w, ts in zip(mine, tt):
                self.WORDS.append([self.INTRO + self.E.src2rel(max(a, min(b, ts)), pid), w, pid, P["speaker"]])
        f = poppins(CAP_SIZE)
        self.CHUNKS = []
        for P in self.E.pieces:
            ws = [w for w in self.WORDS if w[2] == P["id"]]
            cur = []
            for w in ws:
                cur.append(w)
                if len(self.layout(cur, f)) > 2:
                    cur.pop()
                    self.CHUNKS.append(cur)
                    cur = [w]
                elif re.search(r"[.?!]$", w[1]) and len(cur) >= 2:
                    self.CHUNKS.append(cur)
                    cur = []
                elif w[1].endswith(",") and len(cur) >= 5:
                    self.CHUNKS.append(cur)
                    cur = []
            if cur:
                self.CHUNKS.append(cur)
        self.CH_T = []
        for i, c in enumerate(self.CHUNKS):
            st = c[0][0] - 0.08
            en = self.PT[c[0][2]][1] + 0.25
            if i + 1 < len(self.CHUNKS):
                nxt = self.CHUNKS[i + 1]
                en = min(nxt[0][0] - 0.08, en) if nxt[0][2] == c[0][2] else min(en, nxt[0][0] - 0.08)
            self.CH_T.append((st, en))
        self.W.write_json("captions.json", [{"t": round(w[0], 3), "word": w[1], "piece": w[2], "speaker": w[3]} for w in self.WORDS])

    @staticmethod
    def merge_punct(tokens):
        """Never let punctuation start a caption line: glue stand-alone marks to the previous word."""
        out = []
        for t in tokens:
            if out and re.fullmatch(r"[^\w\"']+", t):
                out[-1] += t if t in ",.?!:;" else " " + t
            else:
                out.append(t)
        return out

    @staticmethod
    def layout(c, f):
        lines, lw = [[]], 0
        for w in c:
            ww = f.getlength(w[1] + " ")
            if lw + ww > CAP_W and lines[-1]:
                lines.append([])
                lw = 0
            lines[-1].append(w)
            lw += ww
        return lines

    def word_time(self, pid, word, n=0):
        ws = [w for w in self.WORDS if w[2] == pid and R.norm_word(w[1]).startswith(R.norm_word(word))]
        if not ws:
            raise KeyError(f"graphic word '{word}' not found in piece {pid} caption")
        return ws[min(n, len(ws) - 1)][0]

    def captions(self, fr, gt):
        T = self.T
        f = poppins(CAP_SIZE)
        for (st, en), c in zip(self.CH_T, self.CHUNKS):
            if not (st <= gt < en):
                continue
            a = ease((gt - st) / 0.15) * (1 - ease((gt - en + 0.12) / 0.12))
            lines = self.layout(c, f)
            y0 = CAP_Y + (CAP_LH // 2 if len(lines) == 1 else 0)
            d = ImageDraw.Draw(fr)
            if T.get("caption_bar"):
                d.rounded_rectangle((40, CAP_Y - 92, W_ - 40, CAP_Y + 2 * CAP_LH + 24), 28, fill=rgba(T["caption_bar"], a))
            txt_on = T.get("cap_text", T["text"])
            txt_off = T.get("cap_muted", T["muted"])
            place(fr, self.pill(self.spk_label(c[0][3]), size=26, padx=18, pady=8,
                                bg=T["pill"] if c[0][3] == "A" else C["blue_600"]), 70, CAP_Y - 66, a, anchor="tl")
            TEXTS.add(" ".join(w[1] for w in c))
            for li, ln in enumerate(lines):
                x, y = 70, y0 + li * CAP_LH
                for w in ln:
                    ww = f.getlength(w[1])
                    on = gt >= w[0] - 0.04
                    nxt = [v for v in c if v[0] > w[0]]
                    active = on and (not nxt or gt < nxt[0][0] - 0.04)
                    if active:                         # full-width box that fades in, so no letter is hidden
                        pr = ease((gt - w[0] + 0.04) / 0.08)
                        d.rounded_rectangle((x - 10, y - 4, x + 10 + ww, y + 72), 12, fill=rgba(T["hl_bg"], a * pr))
                    col = (T["hl_fg"] if active else txt_on) if on else txt_off
                    d.text((x, y + 56), w[1], font=f, fill=rgba(col, a), anchor="ls")
                    x += f.getlength(w[1] + " ")
            return

    # ---------- chapters / graphics ----------
    def load_chapters(self):
        self.BT = []
        for i, ch in enumerate(self.cfg["chapters"]):
            pids = ch["pieces"]
            missing = [p for p in pids if p not in self.PT]
            if missing:
                sys.exit(f"chapter {i}: unknown piece ids {missing}")
            self.BT.append(dict(n=i + 1, slug=ch.get("slug") or re.sub(r"[^a-z0-9]+", "-", ch["title"].lower()).strip("-"),
                                title=ch["title"], pids=pids, layout=ch.get("layout", "client"),
                                t0=self.PT[pids[0]][0] - 0.25, t1=self.PT[pids[-1]][1]))
        for i in range(len(self.BT) - 1):
            self.BT[i]["t1"] = self.BT[i + 1]["t0"]
        if self.BT:
            self.BT[-1]["t1"] = self.INTRO + self.SPEECH

    def chapter_at(self, gt):
        for b in self.BT:
            if b["t0"] <= gt < b["t1"]:
                return b
        return None

    def load_graphics(self):
        """Resolve every graphic's word to a time now, so a bad reference fails before rendering."""
        self.G = []
        for i, g in enumerate(self.cfg.get("graphics", [])):
            g = dict(g)
            try:
                if g["kind"] == "steps":
                    g["times"] = [self.word_time(s["piece"], s["word"], s.get("n", 0)) for s in g["items"]]
                    g["t"] = g["times"][0]
                else:
                    g["t"] = self.word_time(g["piece"], g["word"], g.get("n", 0))
            except KeyError as e:
                sys.exit(f"graphics[{i}]: {e}")
            piece = g["items"][0]["piece"] if g["kind"] == "steps" else g["piece"]
            g["chapter"] = next((b["n"] for b in self.BT if piece in b["pids"]), None)
            self.G.append(g)

    def icon(self, name, s):
        T = self.T
        col = T["icon"]
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        lw = max(3, s // 16)
        fill = None if T.get("line_art") else rgba(T["card"] or T["bg"])
        if name == "check":
            d.ellipse((lw, lw, s - lw, s - lw), outline=rgba(col), width=lw, fill=fill)
            d.line((s * .3, s * .52, s * .45, s * .67, s * .72, s * .36), fill=rgba(col), width=lw + 1, joint="curve")
        elif name == "cross":
            d.ellipse((lw, lw, s - lw, s - lw), outline=rgba(col), width=lw, fill=fill)
            d.line((s * .34, s * .34, s * .66, s * .66), fill=rgba(col), width=lw + 1)
            d.line((s * .66, s * .34, s * .34, s * .66), fill=rgba(col), width=lw + 1)
        elif name == "barcode":
            rng = np.random.default_rng(7)
            x = s * 0.1
            while x < s * 0.9:
                bw = float(rng.choice([2, 3, 5])) * s / 120
                if rng.random() < 0.6:
                    d.rectangle((x, s * 0.22, x + bw, s * 0.78), fill=rgba(col))
                x += bw + s / 60
        elif name == "chip":
            m = s * 0.24
            for k in range(4):
                o = m + (s - 2 * m) * (k + 0.5) / 4
                d.line((o, s * 0.08, o, s * 0.92), fill=rgba(col), width=lw)
                d.line((s * 0.08, o, s * 0.92, o), fill=rgba(col), width=lw)
            d.rectangle((m, m, s - m, s - m), outline=rgba(col), width=lw, fill=rgba(T["bg"]))
        elif name == "doc":
            d.polygon([(s * .25, s * .1), (s * .62, s * .1), (s * .78, s * .26), (s * .78, s * .9), (s * .25, s * .9)], outline=rgba(col), width=lw, fill=fill)
            for k in range(3):
                d.line((s * .34, s * (.42 + k * .14), s * .68, s * (.42 + k * .14)), fill=rgba(col), width=lw)
        elif name == "box":
            d.polygon([(s * .5, s * .1), (s * .88, s * .3), (s * .88, s * .72), (s * .5, s * .92), (s * .12, s * .72), (s * .12, s * .3)], outline=rgba(col), width=lw, fill=fill)
            d.line((s * .12, s * .3, s * .5, s * .5, s * .88, s * .3), fill=rgba(col), width=lw)
            d.line((s * .5, s * .5, s * .5, s * .92), fill=rgba(col), width=lw)
        elif name == "arrow":
            im = text_img("→", poppins(int(s * 0.9)), col)
        else:                                            # person (generic, never a real face)
            d.ellipse((s * .34, s * .12, s * .66, s * .44), outline=rgba(col), width=lw, fill=fill)
            d.arc((s * .16, s * .5, s * .84, s * 1.18), 180, 360, fill=rgba(col), width=lw)
        return im

    def graphic_img(self, g, gt):
        T = self.T
        k = g["kind"]
        if k == "pill":
            return self.pill(g["text"], size=34, bg=T["pill"])
        if k in ("check", "cross"):
            ic = self.icon(k, 58)
            t = text_img(g["text"], poppins(38, 500), T["text"])
            im = Image.new("RGBA", (ic.width + 22 + t.width, max(ic.height, t.height)), (0, 0, 0, 0))
            im.alpha_composite(ic, (0, (im.height - ic.height) // 2))
            im.alpha_composite(t, (ic.width + 22, (im.height - t.height) // 2))
            return im
        if k == "stat":
            n = text_img(g["text"], poppins(120, 600), T["text"])
            lab = text_img(g.get("label", ""), mono(30), T["muted"]) if g.get("label") else None
            im = Image.new("RGBA", (max(n.width, lab.width if lab else 0), n.height + (lab.height + 6 if lab else 0)), (0, 0, 0, 0))
            im.alpha_composite(n, (0, 0))
            if lab:
                im.alpha_composite(lab, (4, n.height + 6))
            return im
        if k == "icon":
            ic = self.icon(g["icon"], int(g.get("size", 150)))
            if not g.get("text"):
                return ic
            t = text_img(g["text"], mono(30), T["muted"])
            im = Image.new("RGBA", (max(ic.width, t.width), ic.height + t.height + 10), (0, 0, 0, 0))
            im.alpha_composite(ic, ((im.width - ic.width) // 2, 0))
            im.alpha_composite(t, ((im.width - t.width) // 2, ic.height + 10))
            return im
        if k == "quote":
            f = poppins(46, 500)
            words, lines, cur = g["text"].split(), [], ""
            for w in words:
                if f.getlength(cur + " " + w) > 820 and cur:
                    lines.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            lines.append(cur)
            imgs = [text_img(("“" if i == 0 else "") + ln + ("”" if i == len(lines) - 1 else ""), f, T["text"]) for i, ln in enumerate(lines)]
            im = Image.new("RGBA", (max(i.width for i in imgs) + 40, sum(i.height for i in imgs) + 30), (0, 0, 0, 0))
            ImageDraw.Draw(im).rectangle((0, 0, 6, im.height), fill=rgba(T["accent"]))
            y = 15
            for i in imgs:
                im.alpha_composite(i, (30, y))
                y += i.height
            return im
        raise SystemExit(f"unknown graphic kind '{k}'")

    def draw_stack(self, fr, gt, chap, x, y0, y1, a):
        gs = [g for g in self.G if g["chapter"] == chap["n"] and g["kind"] != "steps" and g["t"] - 0.05 <= gt]
        imgs = [(g, self.cached(("g", id(g)), lambda g=g: self.graphic_img(g, gt))) for g in gs]
        keep, h = [], 0
        for g, im in reversed(imgs):                     # newest first; older ones drop off when full
            if h + im.height + 26 > y1 - y0:
                break
            keep.insert(0, (g, im))
            h += im.height + 26
        y = y0
        for g, im in keep:
            q = ease((gt - g["t"]) / 0.35)
            place(fr, im, x + 30 * (1 - q), y, a * q, scale=0.9 + 0.1 * back(q), anchor="tl")
            y += im.height + 26

    def draw_steps(self, fr, gt, chap, a, x=170, y0=CONTENT_TOP + 90):
        st = next((g for g in self.G if g["chapter"] == chap["n"] and g["kind"] == "steps"), None)
        if not st:
            return False
        T = self.T
        d = ImageDraw.Draw(fr)
        n = len(st["items"])
        gap = min(200, (CONTENT_BOTTOM - y0) / max(1, n - 0.5))
        ys = [y0 + i * gap for i in range(n)]
        d.line((x, ys[0], x, ys[-1]), fill=rgba(T["muted"], a * 0.4), width=8)
        for i, it in enumerate(st["items"]):
            t = st["times"][i]
            q = ease((gt - t) / 0.35)
            if i and q > 0:
                d.line((x, ys[i - 1], x, ys[i - 1] + (ys[i] - ys[i - 1]) * q), fill=rgba(T["accent"], a), width=8)
            on = gt >= t
            cur = on and (i == n - 1 or gt < st["times"][i + 1])
            d.ellipse((x - 32, ys[i] - 32, x + 32, ys[i] + 32), fill=rgba(T["accent"] if on else T["bg"], a),
                      outline=rgba(T["accent"], a), width=5)
            place(fr, text_img(str(i + 1), poppins(32), C["white"] if on else T["text"]), x, ys[i], a)
            place(fr, text_img(it["text"], poppins(50 if cur else 44, 600 if cur else 500), T["text"] if on else T["muted"]),
                  240, ys[i], a * (0.45 + 0.55 * q), anchor="l")
        return True

    @staticmethod
    def fit(s, size, max_w, min_size=40):
        """Largest Poppins size <= size that fits max_w (headlines never run off the frame)."""
        while size > min_size and poppins(size).getlength(s) > max_w:
            size -= 2
        return size

    def cached(self, key, fn):
        if key not in self.cache:
            self.cache[key] = fn()
        return self.cache[key]

    # ---------- camera ----------
    def cam_ok(self, src, t):
        cam = self.cfg.get("camera")
        if not cam:
            return False
        return any(a <= t <= b for a, b in cam.get("available", {}).get(src, []))

    def load_frames(self):
        cam = self.cfg.get("camera")
        if not cam:
            return
        x, y, w, h = cam["tile"]
        off = float(cam.get("av_offset", 0.0))
        for P in self.E.pieces:
            a, b = P["a"], P["b"]
            if not (self.cam_ok(P["src"], a) or self.cam_ok(P["src"], b)):
                continue
            raw = R.run(["-ss", f"{max(0, a + off):.3f}", "-i", self.W.source(P["src"]), "-t", f"{b - a + 0.3:.3f}",
                         "-vf", f"crop={w}:{h}:{x}:{y},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                        capture_output=True).stdout
            arr = np.frombuffer(raw, np.uint8)
            if arr.size:
                self.frames[P["id"]] = (a, arr.reshape(-1, h, w, 3))

    def cam_frame(self, pid, ts):
        a, arr = self.frames[pid]
        k = max(0, min(len(arr) - 1, int(round((ts - a) * FPS))))
        return arr[k]

    def src_time(self, gt, pid):
        r = self.E.rel2src(gt - self.INTRO)
        if r and r[2] == pid:
            return r[1]
        ss = self.E.by_pid[pid]                          # inserted pause: hold the nearest real frame
        return ss[0][1] if gt < self.PT[pid][0] else ss[-1][2]

    def face_card(self, arr, w, h, zoom=1.0):
        im = Image.fromarray(arr)
        sw, sh = im.size
        cw = sw / zoom
        ch = cw * h / w
        if ch > sh:
            ch = sh / zoom
            cw = ch * w / h
        cx, cy = sw / 2, sh * 0.55
        x0 = max(0, min(sw - cw, cx - cw / 2))
        y0 = max(0, min(sh - ch, cy - ch / 2))
        im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 90, 2))
        key = ("mask", w, h)
        if key not in self.cache:
            m = Image.new("L", (w, h), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=255)
            self.cache[key] = m
        out = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
        ImageDraw.Draw(out).rounded_rectangle((0, 0, w + 7, h + 7), 32, fill=rgba(self.T["card_line"]))
        out.paste(im.convert("RGBA"), (4, 4), self.cache[key])
        return out

    def name_tag(self, small=False):
        def mk():
            T = self.T
            t1 = text_img("Awais", poppins(30 if small else 48), T["pill_fg"])
            t2 = None if small else text_img("Infintrix Technologies", inter(26, 500), T["pill_fg"])
            w = max(t1.width, t2.width if t2 else 0) + 48
            h = t1.height + (t2.height if t2 else 0) + 28
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=rgba(T["pill"]))
            im.alpha_composite(t1, (24, 12))
            if t2:
                im.alpha_composite(t2, (26, 10 + t1.height))
            return im
        return self.cached(("tag", small), mk)

    def awais_small(self, fr, gt, pid, a, x, y, w=250, h=340, label="Awais · listening"):
        if pid not in self.frames:
            if self.awais_photo is None:
                return
            place(fr, self.awais_photo, x + w / 2, y + 100, a)
        else:
            place(fr, self.face_card(self.cam_frame(pid, self.src_time(gt, pid)), w, h), x, y, a, anchor="tl")
        place(fr, self.cached(("pl", label), lambda: self.pill(label, size=24, padx=16, pady=8)), x + w / 2, y + h + 26, a)

    def client_card(self, fr, gt, pid, a, y=CONTENT_TOP + 20):
        T = self.T
        place(fr, self.cached("ccard", lambda: self.card(900, 250, 28)), 90, y, a, anchor="tl")
        idx = 0
        if self.client_avatars:
            spk = self.PT[pid][2]
            keys = sorted({p["speaker"] for p in self.E.pieces if p["speaker"] != "A"})
            idx = keys.index(spk) % len(self.client_avatars) if spk in keys else 0
            place(fr, self.client_avatars[idx], 150, y + 35, a, anchor="tl")
        else:
            place(fr, self.icon("person", 170), 150, y + 40, a, anchor="tl")
        place(fr, self.cached("cl", lambda: text_img("Client", poppins(60), T["text"])), 380, y + 85, a, anchor="l")
        place(fr, self.cached("cl2", lambda: text_img("/real-client-call", mono(28), T["muted"])), 382, y + 145, a, anchor="l")
        d = ImageDraw.Draw(fr)
        L = self.lev(gt)
        for k in range(9):
            hh = 8 + 56 * L * (0.45 + 0.55 * abs(math.sin(gt * 9 + k * 1.3)))
            x = 390 + k * 26
            d.rounded_rectangle((x, y + 205 - hh / 2, x + 14, y + 205 + hh / 2), 7, fill=rgba(T["accent"], a))

    def load_level(self):
        x = R.decode_mono(self.W.b("dialogue.wav"), 8000)
        spf = 8000 // FPS
        lev = np.array([np.sqrt(np.mean(x[i * spf:(i + 1) * spf] ** 2)) for i in range(len(x) // spf)])
        self.LEV = np.clip(lev / (np.percentile(lev, 95) + 1e-9), 0, 1.2)

    def lev(self, gt):
        k = int((gt - self.INTRO) * FPS)
        return float(self.LEV[k]) if 0 <= k < len(self.LEV) else 0.0

    # ---------- layouts ----------
    def header(self, fr, gt, dark=None):
        T = self.T
        variant = "reversed" if (dark if dark is not None else T["logo"] == "reversed") else "full"
        place(fr, self.cached(("logo", variant), lambda: B.logo(46, variant)), 70, 76, 1, anchor="tl")
        col = C["blue_300"] if variant == "reversed" else C["n_600"]
        place(fr, self.cached(("hdr", variant), lambda: text_img("/client-call", mono(26), col)), W_ - 70 - 220, 100, 1, anchor="l")
        d = ImageDraw.Draw(fr)
        d.rounded_rectangle((70, 156, W_ - 70, 162), 3, fill=rgba(C["blue_800"] if variant == "reversed" else C["blue_100"]))
        d.rounded_rectangle((70, 156, 70 + int((W_ - 140) * clamp(gt / self.TOTAL)), 162), 3,
                            fill=rgba(C["blue_400"] if variant == "reversed" else C["blue_700"]))

    def chapter(self, fr, gt, b):
        T = self.T
        p = ease((gt - b["t0"]) / 0.35)
        eb = self.cached(("eb", b["n"]), lambda: text_img(f"/{b['n']:02d}-{b['slug']}", mono(28), T["muted"]))
        tt = self.cached(("ct", b["n"]), lambda: text_img(b["title"][:1].upper() + b["title"][1:], poppins(44), T["text"]))
        place(fr, eb, 70 - 40 * (1 - p), 196, p, anchor="tl")
        place(fr, tt, 70 - 40 * (1 - p), 232, p, anchor="tl")
        if T["device"] == "rule":
            self.slash_rule(fr, 640, 262, 370, p)

    def stage(self, fr, gt):
        b = self.chapter_at(gt)
        if b is None:
            return
        a = ease((gt - b["t0"]) / 0.3) * (1 - ease((gt - b["t1"] + 0.2) / 0.2))
        self.chapter(fr, gt, b)
        pr = self.E.pid_at(gt - self.INTRO)
        if pr not in b["pids"]:
            pr = b["pids"][0] if gt < self.PT[b["pids"][0]][0] else b["pids"][-1]
        lay = b["layout"]
        spk = self.PT[pr][2]
        if lay == "face" and pr not in self.frames:
            lay = "board"                                # camera hidden (screen share): graphics instead
        if lay == "face":
            ts = self.src_time(gt, pr)
            k = b["pids"].index(pr)
            zoom = (1.0 if k % 2 == 0 else 1.12) * (1 + 0.025 * clamp((gt - self.PT[pr][0]) / max(1, self.PT[pr][1] - self.PT[pr][0])))
            fw, fh = 620, 840
            fx, fy = (W_ - fw) / 2, CONTENT_TOP + 40
            place(fr, self.face_card(self.cam_frame(pr, ts), fw, fh, zoom), fx, fy, a, anchor="tl")
            if self.T["device"] == "brackets":
                self.brackets(fr, fx, fy, fw, fh, a)
            place(fr, self.name_tag(), fx - 20, fy + fh - 90, a, anchor="tl")
            gs = [g for g in self.G if g["chapter"] == b["n"] and g["kind"] != "steps" and g["t"] - 0.05 <= gt]
            if gs:
                g = gs[-1]
                q = ease((gt - g["t"]) / 0.35)
                place(fr, self.cached(("g", id(g)), lambda: self.graphic_img(g, gt)), W_ / 2, fy + fh + 70, a * q, scale=0.85 + 0.15 * back(q))
        elif lay == "steps":
            self.draw_steps(fr, gt, b, a)
            if pr in self.frames or self.awais_photo is not None:
                self.awais_small(fr, gt, pr, a, 800, CONTENT_TOP + 60, 210, 290, "Awais")
        else:                                            # client / board
            top = CONTENT_TOP + 20
            if lay == "client":
                self.client_card(fr, gt, pr, a)
                top = CONTENT_TOP + 310
            awais_here = spk != "A" and self.cam_ok(self.PT[pr][3], self.E.piece(pr)["a"]) and pr in self.frames
            right = 760 if awais_here or (spk == "A" and (pr in self.frames)) else W_ - 70
            self.draw_stack(fr, gt, b, 90, top, CONTENT_BOTTOM - 20, a)
            if awais_here:
                self.awais_small(fr, gt, pr, a, 790, top, 230, 320)
            elif spk == "A" and pr in self.frames:
                self.awais_small(fr, gt, pr, a, 790, top, 230, 320, "Awais")
            del right

    # ---------- intro / outro ----------
    def intro(self, fr, gt):
        T = self.T
        ic = self.cfg.get("intro", {})
        out = 1 - ease((gt - self.INTRO + 0.3) / 0.3)
        place(fr, self.cached("rec", lambda: self.pill("Real client call", size=30, font=inter)), 70, 250, ease(gt / 0.3) * out, anchor="l")
        lines = ic.get("lines", [])
        for k, s in enumerate(lines):
            size = self.fit(s, 70, W_ - 160)
            im = self.cached(("hl", k), lambda s=s: text_img(s, poppins(size), T["text"]))
            p = ease((gt - 0.15 - k * 0.45) / 0.35)
            y = 380 + k * 100
            if k == len(lines) - 1:
                hp = ease((gt - 0.15 - k * 0.45 - 0.3) / 0.25)
                if hp > 0:
                    ImageDraw.Draw(fr).rounded_rectangle((60, y - 48, 60 + (im.width + 20) * hp, y + 50), 12, fill=rgba(T["hl_bg"], out))
                    im = self.cached(("hl2", k), lambda s=s: text_img(s, poppins(size), T["hl_fg"]))
            place(fr, im, 70 - 60 * (1 - p), y, p * out, anchor="l")
        if self.grid_anon is not None:
            p = ease((gt - 0.9) / 0.5)
            def gc():
                g = self.grid_anon.resize((900, int(900 * self.grid_anon.height / self.grid_anon.width)), Image.LANCZOS)
                c = self.card(g.width + 8, g.height + 8, 26, fill=T["card_line"])
                m = Image.new("L", g.size, 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, g.width - 1, g.height - 1), 24, fill=255)
                c.paste(g.convert("RGBA"), (5, 5), m)
                return c
            place(fr, self.cached("grid", gc), W_ / 2, 1010, p * out, scale=0.92 + 0.08 * back(p))
        if ic.get("question"):
            q = ease((gt - 1.8) / 0.4)
            place(fr, self.cached("q", lambda: self.pill(ic["question"], size=40)), W_ / 2, 1450, q * out, scale=0.85 + 0.15 * back(q))

    def outro(self, fr, gt):
        """End card: Deep Navy in every theme, reversed logo, Awais / Infintrix Technologies, DM "ERP"."""
        t = gt - self.INTRO - self.SPEECH
        oc = self.cfg.get("outro", {})
        fr.paste(Image.new("RGBA", (W_, H_), rgba(C["navy"])), (0, 0))
        d = ImageDraw.Draw(fr)
        self.slash(d, 1500, H_, 760, 150, C["blue_700"])
        self.slash(d, 1500, H_, 660, 40, C["blue_500"])
        for k, s in enumerate(oc.get("lines", [])):
            p = ease((t - k * 0.35) / 0.4)
            place(fr, self.cached(("ol", k), lambda s=s: text_img(s, poppins(self.fit(s, 68, W_ - 160)), C["white"] if k == 0 else C["blue_300"])),
                  70 - 60 * (1 - p), 420 + k * 100, p, anchor="l")
        p = ease((t - 0.8) / 0.5)
        fp = oc.get("face_piece")
        if fp is not None and fp in self.frames:
            ss = self.E.by_pid[fp]
            place(fr, self.face_card(self.cam_frame(fp, ss[0][1] + 1.0), 380, 480), 70, 640, p, anchor="tl", scale=0.92 + 0.08 * back(p))
        elif self.awais_photo is not None:
            place(fr, self.awais_photo, 160, 760, p)
        nm = self.cached("onm", lambda: text_img("Awais", poppins(56), C["white"]))
        co = self.cached("oco", lambda: text_img("Infintrix Technologies", inter(34), C["blue_300"]))
        place(fr, nm, 500, 760, p, anchor="tl")
        place(fr, co, 502, 836, p, anchor="tl")
        q = ease((t - 1.2) / 0.4)
        place(fr, self.cached("dm", lambda: self.pill('DM "ERP"', bg=C["blue_400"], fg=C["navy"], size=54)), 500, 940, q, anchor="tl",
              scale=0.9 + 0.1 * back(q))
        q = ease((t - 1.5) / 0.4)
        place(fr, self.cached("web", lambda: text_img("infintrixtech.com", inter(44, 600), C["white"])), 500, 1080, q, anchor="tl")
        place(fr, self.cached(("logo", "rev-big"), lambda: B.logo(70, "reversed")), 70, 1290, ease((t - 0.3) / 0.5), anchor="tl")

    def frame(self, gt):
        fr = self.bg.copy()
        if gt < self.INTRO:
            self.header(fr, gt)
            self.intro(fr, gt)
        elif gt < self.INTRO + self.SPEECH:
            self.header(fr, gt)
            self.stage(fr, gt)
            self.captions(fr, gt)
        else:
            self.outro(fr, gt)
            self.header(fr, gt, dark=True)
        return fr.convert("RGB")


def last_theme():
    if not os.path.exists(THEME_LOG):
        return None
    rows = [ln for ln in open(THEME_LOG, encoding="utf-8") if ln.startswith("|") and not re.match(r"\|\s*-|\|\s*Date", ln)]
    if not rows:
        return None
    cells = [c.strip() for c in rows[-1].strip("|\n").split("|")]
    return cells[2] if len(cells) > 2 else None


def pick_theme(name):
    if name and name != "auto":
        if name not in THEMES:
            sys.exit(f"Unknown theme {name}. Themes: {', '.join(ORDER)}")
        return name
    last = last_theme()
    return ORDER[(ORDER.index(last) + 1) % len(ORDER)] if last in ORDER else ORDER[0]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work", nargs="?")
    p.add_argument("--theme", help="navy-slash | mist-paper | bracket-frame | blueprint | auto (default: reel.json theme or auto)")
    p.add_argument("--preview", nargs="+", type=float, metavar="T", help="Render only these reel times (seconds)")
    p.add_argument("--no-music", action="store_true")
    p.add_argument("--fast", action="store_true", help="ultrafast x264 preset for drafts")
    p.add_argument("--log", action="store_true", help="Append this reel to reference/theme-log.md after rendering")
    p.add_argument("--list-themes", action="store_true")
    a = p.parse_args()
    if a.list_themes:
        print("\n".join(ORDER), f"\nlast used: {last_theme()}")
        return
    if not a.work:
        p.error("work folder required")
    W = R.Work(a.work)
    theme = pick_theme(a.theme or W.cfg.get("theme", "auto"))
    print(f"theme: {theme}")
    Rd = Renderer(W, theme)
    Rd.load_frames()
    print(f"speech {Rd.SPEECH:.1f}s, total {Rd.TOTAL:.1f}s; chapters:",
          ", ".join(f"/{b['n']:02d}-{b['slug']} {b['t0']:.1f}-{b['t1']:.1f}" for b in Rd.BT))
    if a.preview:
        os.makedirs(W.b("preview"), exist_ok=True)
        ims = []
        for ts in a.preview:
            im = Rd.frame(ts)
            f = W.b("preview", f"f_{ts:07.2f}.jpg")
            im.save(f, quality=88)
            ims.append((ts, im))
            print(f)
        cols = min(4, len(ims))
        th = 640
        tw = int(th * W_ / H_)
        sheet = Image.new("RGB", (cols * tw, ((len(ims) + cols - 1) // cols) * (th + 40)), (255, 255, 255))
        dd = ImageDraw.Draw(sheet)
        for i, (ts, im) in enumerate(ims):
            x, y = (i % cols) * tw, (i // cols) * (th + 40)
            sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 40))
            dd.text((x + 8, y + 8), f"{ts:.2f}s", fill=(0, 0, 0), font=inter(24))
        sheet.save(W.b("preview", "sheet.jpg"), quality=85)
        print(W.b("preview", "sheet.jpg"))
        W.write_json("texts.json", sorted(TEXTS))
        return

    n = int(round(Rd.TOTAL * FPS))
    tmp = W.b("video.tmp.mp4")
    proc = subprocess.Popen([R.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast" if a.fast else "veryfast",
                             "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for k in range(n):
        proc.stdin.write(Rd.frame(k / FPS).tobytes())
        if k % 300 == 0:
            print(f"frame {k}/{n}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("video encode failed")
    W.write_json("texts.json", sorted(TEXTS))
    s0, s1, T = Rd.INTRO, Rd.INTRO + Rd.SPEECH, Rd.TOTAL
    duck = float(W.cfg.get("audio", {}).get("music_duck", 0.1))
    out = W.out_mp4()
    if a.no_music:
        fc = (f"[1:a]volume=1.6,adelay={int(s0 * 1000)}|{int(s0 * 1000)},apad,atrim=0:{T:.3f},"
              f"alimiter=limit=0.8:level=false[aout]")
        inputs = ["-i", tmp, "-i", W.b("dialogue.wav")]
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import make_music
        mc = W.cfg.get("music", {})
        make_music.generate(W.b("music.wav"), T, s0, s1, mc.get("bpm", 120), mc.get("seed", 7))
        vol = (f"volume='if(lt(t,{s0 - 0.3}),0.5,if(lt(t,{s0}),0.5-(t-{s0 - 0.3})/0.3*{0.5 - duck},"
               f"if(lt(t,{s1}),{duck},if(lt(t,{s1 + 0.3}),{duck}+(t-{s1})/0.3*{0.55 - duck},0.55))))':eval=frame")
        fc = (f"[1:a]atrim=0:{T:.3f},{vol}[m];[2:a]volume=1.6,adelay={int(s0 * 1000)}|{int(s0 * 1000)},apad[s];"
              f"[m][s]amix=inputs=2:duration=first:normalize=0,volume=1.5,alimiter=limit=0.8:level=false,"
              f"afade=t=out:st={T - 0.6:.3f}:d=0.6[aout]")
        inputs = ["-i", tmp, "-i", W.b("music.wav"), "-i", W.b("dialogue.wav")]
    R.run(["-y"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac",
                             "-b:a", "192k", "-movflags", "+faststart", "-t", f"{T:.3f}", out])
    os.remove(tmp)
    W.write_json("render.json", {"theme": theme, "intro": s0, "speech_end": s1, "total": T, "file": out,
                                 "rendered": dt.datetime.now().isoformat(timespec="seconds")})
    print(f"-> {out}")
    if a.log:
        new = not os.path.exists(THEME_LOG)
        with open(THEME_LOG, "a", encoding="utf-8") as f:
            if new:
                f.write("# Reel theme log\n\n| Date | Topic | Theme | Duration | File |\n|---|---|---|---|---|\n")
            f.write(f"| {dt.date.today().isoformat()} | {W.cfg.get('topic', '')} | {theme} | {T:.0f}s | {os.path.basename(out)} |\n")
        print(f"logged theme in {THEME_LOG}")


if __name__ == "__main__":
    main()
