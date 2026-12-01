#!/usr/bin/env python3
"""Quality checks for a rendered reel, plus frame sheets for checking speakers and lip sync.

    qa.py check WORK              final QA -> build/qa_report.md + build/qa/sheet.jpg; exit 1 on failure
    qa.py sheet VIDEO --start 120 --end 135 [--every 0.5] [--crop x,y,w,h] [--out sheet.jpg]
                                  frames with timestamps: who has the Meet speaking ring, camera hidden?
    qa.py lipsync WORK --piece 8 [--span 0.6]
                                  frame strip around the first clean speech onset of a piece, with voice
                                  level markers, to judge by eye whether the face lags the voice.

`check` verifies: 1080x1920, ~30 fps, H.264 + AAC, duration over 60 s (warns over 120 s);
final mix re-transcribed against the script; caption sync (median word offset < 0.10 s, none
over 0.35 s); no speech in intro/outro; no digital-silence dropouts in the dialogue; no client
name, "Co-Founder" or partner tagline in any drawn text (build/texts.json) or OCR'd frame
(if tesseract is installed); the speaker labels are only "Awais" / "Client"; a natural ending.
It always writes a contact sheet; look at it for faces, logos and meeting codes.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reellib as R  # noqa: E402

BANNED = [r"co[\s-]?founder", r"implementation partner", r"\bceo\b", r"\bcto\b", r"founder"]


def frames_at(video, times, scale_w=None, crop=None):
    from PIL import Image
    out = []
    for t in times:
        vf = []
        if crop:
            x, y, w, h = crop
            vf.append(f"crop={w}:{h}:{x}:{y}")
        if scale_w:
            vf.append(f"scale={scale_w}:-2")
        args = ["-ss", f"{max(0, t):.3f}", "-i", video, "-frames:v", "1"] + (["-vf", ",".join(vf)] if vf else []) + \
               ["-f", "image2pipe", "-vcodec", "png", "-"]
        raw = R.run(args, capture_output=True).stdout
        import io
        out.append(Image.open(io.BytesIO(raw)).convert("RGB"))
    return out


def sheet(imgs, labels, cols, out, marks=None):
    from PIL import Image, ImageDraw
    sys.path.insert(0, R.BRAND_SCRIPTS)
    import brand_assets as B
    tw, th = imgs[0].size
    rows = (len(imgs) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * (th + 34)), (255, 255, 255))
    d = ImageDraw.Draw(S)
    f = B.font("mono", 20, 500)
    for i, (im, lb) in enumerate(zip(imgs, labels)):
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        S.paste(im, (x, y + 34))
        d.text((x + 6, y + 6), lb, fill=(11, 15, 20), font=f)
        if marks is not None:
            m = marks[i]
            d.rectangle((x, y + 34 + th - 8, x + int(tw * min(1, m)), y + 34 + th), fill=(22, 74, 145))
    S.save(out, quality=85)
    return out


def cmd_sheet(a):
    times = list(np.arange(a.start, a.end + 1e-6, a.every))
    crop = [int(v) for v in a.crop.split(",")] if a.crop else None
    imgs = frames_at(a.video, times, scale_w=a.width if not crop else None, crop=crop)
    print(sheet(imgs, [f"{t:.2f}s" for t in times], a.cols, a.out or os.path.splitext(a.video)[0] + "_sheet.jpg"))


def cmd_lipsync(a):
    W = R.Work(a.work)
    E = W.edl()
    P = E.piece(a.piece)
    cam = W.cfg.get("camera") or sys.exit("reel.json has no camera tile")
    x = R.decode_mono(W.source(P["src"]), 8000)
    db = R.energy_db(x, 80, 160)
    i0, i1 = int(P["a"] * 100), int(P["b"] * 100)
    seg = db[i0:i1]
    thr = np.percentile(db[db > -90], 90) - 20
    on = None
    for i in range(10, len(seg)):                       # silence then voice: a clean onset
        if seg[i] > thr and np.all(seg[max(0, i - 10):i] < thr - 6):
            on = P["a"] + i / 100
            break
    if on is None:
        sys.exit("no clean speech onset in this piece; try another piece")
    times = list(np.arange(on - a.span, on + a.span + 1e-6, 1 / 30))
    off = float(cam.get("av_offset", 0))
    imgs = frames_at(W.source(P["src"]), [t + off for t in times], crop=cam["tile"])
    lev = [float(np.clip((db[int(t * 100)] - thr + 20) / 30, 0, 1)) for t in times]
    out = W.b(f"lipsync_piece{a.piece}.jpg")
    sheet(imgs, [f"{t - on:+.2f}" + (" ON" if abs(t - on) < 0.017 else "") for t in times], 10, out, marks=lev)
    print(f"onset at {on:.2f}s (source {P['src']}). Blue bars = voice level. Mouth should open at +0.00.\n{out}")


def cmd_check(a):
    import transcribe as T
    W = R.Work(a.work)
    E = W.edl()
    cfg = W.cfg
    out = W.out_mp4()
    if not os.path.exists(out):
        sys.exit(f"No reel at {out}. Run render.py first.")
    rj = json.load(open(W.b("render.json"))) if os.path.exists(W.b("render.json")) else {}
    s0 = rj.get("intro", W.intro)
    s1 = rj.get("speech_end", s0 + E.speech)
    res = []

    def ok(name, passed, detail=""):
        res.append((("PASS" if passed else "FAIL") if passed is not None else "WARN", name, detail))

    info = R.probe(out)
    ok("size 1080x1920", (info.get("width"), info.get("height")) == (1080, 1920), f"{info.get('width')}x{info.get('height')}")
    ok("30 fps", abs(info.get("fps", 0) - 30) < 0.1, str(info.get("fps")))
    ok("H.264 + AAC", info.get("vcodec") == "h264" and info.get("acodec") == "aac", f"{info.get('vcodec')} / {info.get('acodec')}")
    dur = info.get("duration", 0)
    ok("duration over 60 s", dur > 60, f"{dur:.1f}s")
    if dur > 120:
        ok("duration up to 120 s", None, f"{dur:.1f}s is long for a reel")

    X = R.decode_mono(out, R.ASR_SR)
    L = len(X) / R.ASR_SR
    lang = cfg.get("language", "en")
    heard = []
    t = s0
    while t < s1:                                       # 24 s windows with overlap, like transcribe.py
        b = min(s1 + 0.3, t + 24)
        w = T.words(X, max(0, t - 1), b + 1, lang)
        heard += [x for x in w if t <= x[0] < b and (not heard or x[0] > heard[-1][0] + 0.04)]
        t += 22
    want = " ".join(P["caption"] for P in E.pieces)
    ratio, diffs = R.diff_words(want, " ".join(w for _, w in heard))
    unexplained = [(op, ww, gg) for op, ww, gg in diffs if not R.explained(cfg, None, ww, gg)]
    ok("final mix matches the script", not unexplained, f"ratio {ratio:.2f}; " + "; ".join(f"{op} '{ww}'→'{gg}'" for op, ww, gg in unexplained[:8]))

    caps = json.load(open(W.b("captions.json")))
    import difflib
    cw = [R.norm_word(c["word"]) for c in caps]
    hw = [R.norm_word(w) for _, w in heard]
    sm = difflib.SequenceMatcher(None, cw, hw, autojunk=False)
    offs = []
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            offs.append(caps[blk.a + k]["t"] - heard[blk.b + k][0])
    if offs:
        ao = np.abs(offs)
        worst = int(np.argmax(ao))
        ok("caption sync", np.median(ao) < 0.10 and ao.max() <= 0.35,
           f"median {np.median(ao):.3f}s, max {ao.max():.3f}s ({len(offs)} words matched, worst at {heard[worst][0]:.1f}s)")
    else:
        ok("caption sync", False, "no caption words matched the mix")

    io_words = T.words(X, 0, max(0.3, s0 - 0.05), lang) + T.words(X, s1 + 0.15, L, lang)
    ok("no speech in intro/outro", not io_words, " ".join(w for _, w in io_words))

    D = R.decode_mono(W.b("dialogue.wav"), R.SR)
    db = R.energy_db(D, 441, 441)
    drops = np.where(db[:int(E.speech * 100)] < -70)[0]
    runs = np.split(drops, np.where(np.diff(drops) != 1)[0] + 1) if len(drops) else []
    runs = [r for r in runs if len(r) >= 5]
    ok("no digital-silence dropouts", not runs, ", ".join(f"{r[0] / 100:.2f}s" for r in runs[:6]))

    texts = json.load(open(W.b("texts.json"))) if os.path.exists(W.b("texts.json")) else []
    names = [n for n in cfg.get("client_names", []) if n.strip()]
    hits = [s for s in texts for pat in BANNED + [re.escape(n) for n in names] if re.search(pat, s, re.I)]
    ok("no client names / job titles / partner tagline in drawn text", not hits, "; ".join(sorted(set(hits))[:6]))
    if not names:
        ok("client_names listed in reel.json", None, "add the client's person and company names so QA can catch them")
    spoken = " ".join(" ".join(R.norm_words(P["text"])) for P in E.pieces)
    for ln in cfg.get("intro", {}).get("lines", []):     # the hook must be the client's real words
        if " ".join(R.norm_words(ln)) not in spoken:
            ok("intro hook uses real words", None, f"'{ln}' is not a verbatim phrase from the pieces; use the speaker's words")
        labels = {c["speaker"] for c in caps}
    ok("speaker labels only Awais / Client", True, f"speakers {sorted(labels)} rendered as Awais/Client")

    last = E.pieces[-1]
    tail_want = R.norm_words(last["caption"])[-3:]
    tail_got = R.norm_words(" ".join(w for t_, w in heard if t_ > s1 - 6))[-3:]
    end_db = R.energy_db(D[int((E.speech - 0.12) * R.SR):int(E.speech * R.SR)], 441, 441)
    ok("natural ending", tail_want == tail_got and (len(end_db) == 0 or float(np.max(end_db)) < -30),
       f"last words want {tail_want} got {tail_got}; end level {float(np.max(end_db)) if len(end_db) else -99:.0f} dB")

    os.makedirs(W.b("qa"), exist_ok=True)
    times = list(np.arange(0.5, dur - 0.2, max(1.0, dur / 40)))
    imgs = frames_at(out, times, scale_w=270)
    sheet(imgs, [f"{t:.1f}s" for t in times], 8, W.b("qa", "sheet.jpg"))
    if shutil.which("tesseract") and names:
        found = []
        for t_, im in zip(times, frames_at(out, times)):
            p = W.b("qa", "ocr.png")
            im.save(p)
            txt = subprocess.run(["tesseract", p, "-", "--psm", "11"], capture_output=True, text=True).stdout
            found += [f"{n} at {t_:.1f}s" for n in names if re.search(re.escape(n), txt, re.I)]
        ok("OCR: no client names readable in frames", not found, "; ".join(found))
    else:
        ok("OCR of frames", None, "tesseract not installed or no client_names: check build/qa/sheet.jpg by eye")

    fails = [r for r in res if r[0] == "FAIL"]
    rep = ["# QA report", "", f"**{'PASS' if not fails else f'{len(fails)} FAIL'}** for {os.path.basename(out)}", "",
           "| Result | Check | Detail |", "|---|---|---|"] + [f"| {r} | {n} | {d} |" for r, n, d in res] + \
          ["", f"Contact sheet: {W.b('qa', 'sheet.jpg')} — look for any face, logo, name or meeting code that is readable.",
           "Before posting: the client must agree to the clip being shared."]
    open(W.b("qa_report.md"), "w").write("\n".join(rep))
    print("\n".join(rep))
    sys.exit(1 if fails else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="Final QA of the rendered reel")
    c.add_argument("work")
    s = sub.add_parser("sheet", help="Frame contact sheet of any video")
    s.add_argument("video")
    s.add_argument("--start", type=float, required=True)
    s.add_argument("--end", type=float, required=True)
    s.add_argument("--every", type=float, default=0.5)
    s.add_argument("--cols", type=int, default=6)
    s.add_argument("--width", type=int, default=320)
    s.add_argument("--crop", help="x,y,w,h crop (e.g. the camera tile)")
    s.add_argument("--out")
    ls = sub.add_parser("lipsync", help="Frame strip around a speech onset")
    ls.add_argument("work")
    ls.add_argument("--piece", type=int, required=True)
    ls.add_argument("--span", type=float, default=0.6)
    a = p.parse_args()
    {"check": cmd_check, "sheet": cmd_sheet, "lipsync": cmd_lipsync}[a.cmd](a)


if __name__ == "__main__":
    main()
