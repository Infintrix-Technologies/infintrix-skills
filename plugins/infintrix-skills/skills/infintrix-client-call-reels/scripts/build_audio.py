#!/usr/bin/env python3
"""Build the edit list and the dialogue track from reel.json (speakers' real voices only).

For each piece in reel.json `pieces` (in reel order):
  * start/end snap to the lowest-energy point near the given word times (never inside a word):
    start in [start-0.30, start-0.02], end in [end-0.50, end-0.03], where `end` is the start of the
    first word AFTER the piece (or `end_after` = end of the piece's last word, searched forward).
  * inside a piece, pauses under 0.40 s keep the real audio; longer pauses keep 0.11 s each side.
  * `cuts` remove a speaker's own slip inside a piece (times snap to energy dips),
    `mute` replaces a stray fragment (cross-talk, echo) with room tone without moving time.
  * 20 ms crossfades at every join; `gap` seconds of room tone before the piece.
Room tone is random-phase noise shaped to the call's quiet frames (looping real audio can carry
speech). Meet's digital-silence gaps inside the dialogue are filled with the same room tone.
Chain: gentle expander (-14 dB below -46 dB, 90 ms hold) -> highpass 80 -> afftdn -> compressor
-> loudnorm I=-15.

Usage:
    build_audio.py WORK            -> build/edl.json, build/dialogue.wav, piece table
    build_audio.py WORK --list     print resolved pieces only (no audio written)
Needs numpy, scipy, ffmpeg. Run transcribe.py first (word times are used for safety checks).
"""
import argparse
import os
import sys
import wave

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reellib as R  # noqa: E402

SR, HOP = R.SR, R.HOP
DEFAULTS = {"expander_threshold_db": -46.0, "expander_depth_db": 14.0, "expander_hold_s": 0.09,
            "short_gap_s": 0.40, "pause_pad_s": 0.11, "crossfade_s": 0.020, "loudnorm_i": -15.0,
            "dropout_db": -70.0}


class Source:
    def __init__(self, path, A):
        self.raw = R.decode_mono(path, SR)
        self.len = len(self.raw) / SR
        self.db = R.energy_db(self.raw)
        hold = max(1, int(A["expander_hold_s"] * 100))
        g_db = np.clip((maximum_filter1d(self.db, hold) - A["expander_threshold_db"]) / 6.0, 0, 1) \
            * A["expander_depth_db"] - A["expander_depth_db"]
        g = 10 ** (uniform_filter1d(g_db, 3) / 20)
        self.x = self.raw * np.interp(np.arange(len(self.raw)) / HOP, np.arange(len(g)), g).astype(np.float32)

    def snap(self, lo, hi):
        lo, hi = max(0.0, lo), min(self.len, hi)
        i0, i1 = int(lo * 100), max(int(lo * 100) + 1, int(hi * 100))
        seg = uniform_filter1d(self.db[i0:i1], 3)
        # lowest-energy point; when the pause is flat, take the middle of the quietest run
        low = seg <= seg.min() + 1.5
        best, cur, best_run = int(np.argmin(seg)), None, 0
        for i, v in enumerate(np.append(low, False)):
            if v and cur is None:
                cur = i
            elif not v and cur is not None:
                if i - cur > best_run:
                    best_run, best = i - cur, (cur + i - 1) // 2
                cur = None
        return (i0 + best) / 100

    def blocks(self, a, b, short_gap):
        db = self.db
        i0, i1 = int(a * 100), int(b * 100)
        thr = np.percentile(db[db > -90], 90) - 22
        sp = db[i0:i1] > thr
        out, st = [], None
        for i, v in enumerate(sp):
            if v and st is None:
                st = i
            if (not v or i == len(sp) - 1) and st is not None:
                out.append([a + st / 100, a + i / 100])
                st = None
        m = []
        for s in out:
            if m and s[0] - m[-1][1] < short_gap:
                m[-1][1] = s[1]
            else:
                m.append(s)
        return [s for s in m if s[1] - s[0] > 0.06]


def resolve(W, srcs, A):
    words = {k: W.words(k) for k in W.cfg["sources"] if os.path.exists(W.b(f"{k}_words.json"))}
    pieces, problems = [], []
    for i, p in enumerate(W.cfg["pieces"]):
        S = srcs[p["src"]]
        if "override" in p:
            a, b = p["override"]
        else:
            a = S.snap(p["start"] - 0.30, p["start"] - 0.02)
            if "end" in p:
                b = S.snap(p["end"] - 0.50, p["end"] - 0.03)
            elif "end_after" in p:
                b = S.snap(p["end_after"] + 0.02, p["end_after"] + 0.35)
            else:
                sys.exit(f"piece {i}: give `end` (start of the next word) or `end_after` (end of last word)")
        if not (0 <= a < b <= S.len):
            sys.exit(f"piece {i}: [{a:.2f}, {b:.2f}] is outside {p['src']} (0-{S.len:.2f}s). "
                     "Check the times against the downloaded file, not Fathom's timestamps.")
        for wt, w in words.get(p["src"], []):          # a word starting just before the end = cut inside it
            if b - 0.12 < wt < b:
                problems.append(f"piece {i}: word '{w}' starts at {wt:.2f}, just before the cut at {b:.2f}")
        pieces.append({"id": i, "src": p["src"], "a": round(a, 3), "b": round(b, 3), "speaker": p["speaker"],
                       "gap": float(p.get("gap", 0.25 if i else 0.0)), "text": p["text"],
                       "caption": p.get("caption", p["text"]),
                       "cuts": [[S.snap(c0 - 0.06, c0 + 0.06), S.snap(c1 - 0.06, c1 + 0.06)] for c0, c1 in p.get("cuts", [])],
                       "mute": p.get("mute", [])})
    return pieces, problems


def layout(pieces, srcs, A):
    segs, pos = [], 0.0
    for P in pieces:
        S = srcs[P["src"]]
        a, b, pid = P["a"], P["b"], P["id"]
        pos += P["gap"]
        bl = S.blocks(a, b, A["short_gap_s"]) or [[a, b]]
        bl[0][0], bl[-1][1] = a, b
        edges = set()
        for c0, c1 in P["cuts"]:
            nb = []
            for s0, e0 in bl:
                if e0 <= c0 or s0 >= c1:
                    nb.append([s0, e0])
                else:
                    if s0 < c0:
                        nb.append([s0, c0])
                    if e0 > c1:
                        nb.append([c1, e0])
            bl = nb
            edges |= {c0, c1}
        for k, (s0, e0) in enumerate(bl):
            s0 = (s0 if s0 in edges else max(a, s0 - A["pause_pad_s"])) if k else a
            e0 = (e0 if e0 in edges else min(b, e0 + A["pause_pad_s"])) if k < len(bl) - 1 else b
            if e0 - s0 > 0.02:
                segs.append((P["src"], round(s0, 4), round(e0, 4), round(pos, 4), P["speaker"], pid))
                pos += e0 - s0
    return segs, pos


def room_tone(src, n, rng_seed=3):
    """Random-phase noise with the call's quiet-frame spectrum. It cannot contain words."""
    m, db, fr = src.raw, src.db, 1024
    q = [i for i in range(len(db)) if -62 < db[i] < -50][:800]
    if len(q) < 20:
        q = list(np.argsort(db)[len(db) // 20: len(db) // 20 + 400])
    spec = np.zeros(fr // 2 + 1)
    for i in q:
        sg = m[i * HOP:i * HOP + fr]
        if len(sg) == fr:
            spec += np.abs(np.fft.rfft(sg * np.hanning(fr)))
    spec /= max(1, len(q))
    rng = np.random.default_rng(rng_seed)
    tl = np.zeros(n + fr, np.float32)
    win = np.hanning(fr)
    for k in range(0, n, fr // 2):
        tl[k:k + fr] += (np.fft.irfft(spec * np.exp(1j * rng.uniform(0, 2 * np.pi, fr // 2 + 1))) * win).astype(np.float32)
    tl = tl[:n]
    level = 10 ** ((float(np.median(db[q])) - 4) / 20)
    return tl * level / (np.sqrt(np.mean(tl ** 2)) + 1e-9)


def build(W, pieces, segs, speech, srcs, A):
    n = int(np.ceil(speech * SR)) + int(0.05 * SR)
    out = np.zeros(n + SR, np.float32)
    fl = int(A["crossfade_s"] * SR)
    for src, s, e, o, spk, pid in segs:
        x = srcs[src].x[int(s * SR):int(e * SR)].copy()
        k = min(fl, len(x) // 2)
        if k:
            x[:k] *= np.linspace(0, 1, k)
            x[len(x) - k:] *= np.linspace(1, 0, k)
        oi = int(o * SR)
        out[oi:oi + len(x)] += x
    out = out[:n]
    tone_src = srcs[W.cfg.get("roomtone_source", pieces[0]["src"])]
    tl = room_tone(tone_src, n)
    mask = np.ones(n, np.float32)
    for src, s0, e0, o, spk, pid in segs:
        mask[int(o * SR):int((o + e0 - s0) * SR)] = 0
    E = R.Edl({"pieces": pieces, "segs": segs, "speech": speech})
    for P in pieces:                                   # muted fragments: room tone, same timing
        for m0, m1 in P["mute"]:
            r0, r1 = E.src2rel(m0, P["id"]), E.src2rel(m1, P["id"])
            out[int(r0 * SR):int(r1 * SR)] = 0
            mask[int(r0 * SR):int(r1 * SR)] = 1
    ramp = int(0.03 * SR)
    mask = np.convolve(mask, np.ones(ramp) / ramp, "same").astype(np.float32)
    out += tl * mask
    oe = R.energy_db(out, 441, 441)                     # Meet's digital-silence dropouts
    dm = np.interp(np.arange(n) / 441, np.arange(len(oe)), (oe < A["dropout_db"]).astype(np.float32)).astype(np.float32)
    out += tl * (uniform_filter1d(dm, ramp) * (1 - mask))
    raw = W.b("dialogue_raw.wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(np.stack([out, out], 1), -1, 1) * 32767).astype(np.int16).tobytes())
    R.run(["-y", "-i", raw, "-af",
           f"highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=10:release=200,"
           f"loudnorm=I={A['loudnorm_i']}:TP=-2", "-ar", str(SR), W.b("dialogue.wav")])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work")
    p.add_argument("--list", action="store_true", help="Only resolve and print the pieces")
    a = p.parse_args()
    W = R.Work(a.work)
    A = dict(DEFAULTS, **W.cfg.get("audio", {}))
    srcs = {k: Source(W.source(k), A) for k in {pc["src"] for pc in W.cfg["pieces"]} | {W.cfg.get("roomtone_source", W.cfg["pieces"][0]["src"])}}
    pieces, problems = resolve(W, srcs, A)
    segs, speech = layout(pieces, srcs, A)
    E = R.Edl({"pieces": pieces, "segs": segs, "speech": speech})
    print(f"{'id':>2} {'src':4} {'start':>8} {'end':>8} spk  reel    dur  text")
    for P in pieces:
        r0, r1 = E.span(P["id"])
        print(f"{P['id']:2d} {P['src']:4} {P['a']:8.2f} {P['b']:8.2f} {P['speaker']:3}  {r0:6.2f} {r1 - r0:5.2f}  {P['text'][:60]}")
    for pr in problems:
        print("ERROR", pr)
    if problems and not W.cfg.get("allow_cut_in_word"):
        sys.exit("A cut lands inside a word (clipped word). Move `end` to the start of the NEXT word, "
                 "or add `cuts`. Only if you listened and it is fine, set \"allow_cut_in_word\": true.")
    print(f"speech {speech:.1f}s; reel {W.intro + speech + W.outro:.1f}s with intro/outro")
    if a.list:
        return
    build(W, pieces, segs, speech, srcs, A)
    W.write_json("edl.json", {"pieces": pieces, "segs": segs, "speech": speech, "sr": SR})
    print(f"-> {W.b('edl.json')}, {W.b('dialogue.wav')}")
    if W.intro + speech + W.outro < 60:
        print("WARN: reel will be under 60 s; add a piece or extend intro/outro.")


if __name__ == "__main__":
    main()
