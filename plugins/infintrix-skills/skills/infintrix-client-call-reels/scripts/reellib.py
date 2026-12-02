"""Shared helpers for the infintrix-client-call-reels scripts (not a CLI).

A reel lives in one work folder:
    <work>/reel.json            the edit: sources, pieces, chapters, graphics (reference/reel-config.md)
    <work>/in/                  downloaded call clips (Fathom MP4s)
    <work>/build/               everything the scripts write (words, edl, audio, previews, reports)
"""
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
BRAND_SCRIPTS = os.path.join(SKILLS, "infintrix-brand", "scripts")
SR = 44100                 # editing sample rate
HOP = 441                  # 10 ms energy frames
ASR_SR = 16000


# ---------- tools ----------
def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            sys.exit("ffmpeg not found. Install it (brew install ffmpeg / apt install ffmpeg) "
                     "or `pip install imageio-ffmpeg`, or set FFMPEG=/path/to/ffmpeg.")
    return exe


def run(args, **kw):
    return subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error"] + args, check=True, **kw)


def decode_mono(path, sr=SR, start=None, dur=None):
    """Whole-file mono float32 decode (or a range). Whole-file is the default on purpose:
    decoding a partial range once cut off a reel's final words."""
    args = []
    if start is not None:
        args += ["-ss", f"{start:.3f}"]
    args += ["-i", path]
    if dur is not None:
        args += ["-t", f"{dur:.3f}"]
    raw = run(args + ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def probe(path):
    """Parse `ffmpeg -i` output (no ffprobe needed): duration, size, fps, codecs."""
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], capture_output=True, text=True)
    s = p.stderr
    info = {}
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.search(r"Video: (\w+).*?, (\d{2,5})x(\d{2,5})", s)
    if m:
        info.update(vcodec=m.group(1), width=int(m.group(2)), height=int(m.group(3)))
    m = re.search(r"([\d.]+) fps", s)
    if m:
        info["fps"] = float(m.group(1))
    m = re.search(r"Audio: (\w+)", s)
    if m:
        info["acodec"] = m.group(1)
    return info


def energy_db(x, hop=HOP, win=882):
    from scipy.ndimage import uniform_filter1d
    e = np.sqrt(uniform_filter1d(x.astype(np.float64) ** 2, win)[::hop] + 1e-12)
    return 20 * np.log10(e + 1e-9)


# ---------- work folder ----------
class Work:
    def __init__(self, path):
        self.dir = os.path.abspath(path)
        self.cfg_path = os.path.join(self.dir, "reel.json")
        if not os.path.exists(self.cfg_path):
            sys.exit(f"No reel.json in {self.dir}. Start from reference/reel.example.json.")
        self.cfg = json.load(open(self.cfg_path, encoding="utf-8"))
        self.build = os.path.join(self.dir, "build")
        os.makedirs(self.build, exist_ok=True)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def b(self, *parts):
        return os.path.join(self.build, *parts)

    def source(self, key):
        try:
            rel = self.cfg["sources"][key]
        except KeyError:
            sys.exit(f"Unknown source '{key}' (sources: {list(self.cfg.get('sources', {}))}).")
        path = rel if os.path.isabs(rel) else self.p(rel)
        if not os.path.exists(path):
            sys.exit(f"Source file missing: {path}")
        return path

    def words(self, key):
        f = self.b(f"{key}_words.json")
        if not os.path.exists(f):
            sys.exit(f"No words for source '{key}'. Run: transcribe.py {self.dir} --source {key}")
        return json.load(open(f))

    def edl(self):
        f = self.b("edl.json")
        if not os.path.exists(f):
            sys.exit("No build/edl.json. Run build_audio.py first.")
        return Edl(json.load(open(f)))

    def write_json(self, name, obj):
        with open(self.b(name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)

    @property
    def intro(self):
        return float(self.cfg.get("intro", {}).get("seconds", 3.2))

    @property
    def outro(self):
        return float(self.cfg.get("outro", {}).get("seconds", 4.4))

    def out_mp4(self):
        topic = re.sub(r"[^A-Za-z0-9]+", "_", self.cfg.get("topic", "Client_Call")).strip("_")
        return self.p(f"Infintrix_{topic}_Reel.mp4")


class Edl:
    """Resolved edit list. Reel speech time 0 = first piece start (intro not included).
    Mapping between reel and source time always goes through the piece id, because pieces
    can be re-ordered and are not chronological."""

    def __init__(self, d):
        self.d = d
        self.pieces = d["pieces"]
        self.segs = [tuple(s) for s in d["segs"]]      # (src, s0, e0, reel_offset, speaker, pid)
        self.speech = d["speech"]
        self.by_pid = {}
        for s in self.segs:
            self.by_pid.setdefault(s[5], []).append(s)

    def piece(self, pid):
        return self.pieces[pid]

    def span(self, pid):
        ss = self.by_pid[pid]
        return ss[0][3], ss[-1][3] + (ss[-1][2] - ss[-1][1])

    def src2rel(self, t, pid):
        ss = self.by_pid[pid]
        for src, s0, e0, o, spk, _ in ss:
            if t < s0:
                return o
            if t <= e0:
                return o + (t - s0)
        src, s0, e0, o, spk, _ = ss[-1]
        return o + (e0 - s0)

    def rel2src(self, r):
        """reel speech time -> (src, source time, pid), or None inside an inserted gap."""
        for src, s0, e0, o, spk, pid in self.segs:
            if o - 1e-6 <= r < o + (e0 - s0):
                return src, s0 + (r - o), pid
        return None

    def pid_at(self, r):
        cur = None
        for p in self.pieces:
            a, _ = self.span(p["id"])
            if a - 0.2 <= r:
                cur = p["id"]
        return cur if cur is not None else 0


# ---------- text ----------
def norm_words(s):
    return re.sub(r"[^a-z0-9' ]", " ", s.lower().replace("’", "'")).split()


def norm_word(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def diff_words(want, got):
    """[(op, want_words, got_words)] for every non-matching block."""
    import difflib
    a, b = norm_words(want), norm_words(got)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            out.append((op, " ".join(a[i1:i2]), " ".join(b[j1:j2])))
    return sm.ratio(), out


def explained(cfg, pid, want, got):
    """True if this diff was checked by ear and recorded as harmless in reel.json `verify_ok`."""
    for ok in cfg.get("verify_ok", []):
        if ok.get("piece") not in (None, pid):
            continue
        if norm_words(ok.get("want", "")) == norm_words(want) and norm_words(ok.get("got", "")) == norm_words(got):
            return ok.get("why", "checked")
    return None
