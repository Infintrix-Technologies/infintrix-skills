#!/usr/bin/env python3
"""Word-level transcription of call clips for reel editing (offline, sherpa-onnx).

English: NVIDIA Parakeet TDT 0.6B v2 (int8) with word timestamps, decoded in 24 s windows
with a 22 s step; words in the 2 s overlaps are de-duplicated.
Urdu / Roman Urdu (--lang ur): Whisper turbo (int8), language "ur", short 8 s chunks and a
14 tokens-per-second cap (Whisper loops on long windows). Whisper gives no word timestamps,
so words are spread across each chunk's speech; treat them as approximate.

Models download from the k2-fsa/sherpa-onnx GitHub releases (Hugging Face is often blocked)
into ~/.cache/infintrix-reels/models (override with INFINTRIX_REEL_MODELS).

Usage:
    transcribe.py WORK --source c1            -> WORK/build/c1_words.json + readable transcript
    transcribe.py WORK --all                  every source in reel.json
    transcribe.py --file clip.mp4 [--out words.json]   any media file, no work folder
    transcribe.py --download-model [--lang ur]

Output: JSON list of [start_seconds, word]. Timestamps are word starts in source time.
Needs: sherpa-onnx, numpy, scipy, ffmpeg.
"""
import argparse
import json
import os
import sys
import tarfile
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reellib as R  # noqa: E402

MODEL_DIR = os.environ.get("INFINTRIX_REEL_MODELS", os.path.expanduser("~/.cache/infintrix-reels/models"))
RELEASES = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
MODELS = {
    "en": ("sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8", ["encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"]),
    "ur": ("sherpa-onnx-whisper-turbo", ["turbo-encoder.int8.onnx", "turbo-decoder.int8.onnx", "turbo-tokens.txt"]),
}
WIN, STEP = 24.0, 22.0
UR_CHUNK, UR_TPS = 8.0, 14


def download(lang):
    name, files = MODELS[lang]
    d = os.path.join(MODEL_DIR, name)
    if all(os.path.exists(os.path.join(d, f)) for f in files):
        return d
    os.makedirs(MODEL_DIR, exist_ok=True)
    tar = os.path.join(MODEL_DIR, name + ".tar.bz2")
    print(f"Downloading {name} from GitHub releases (several hundred MB)...", file=sys.stderr)
    urllib.request.urlretrieve(RELEASES + name + ".tar.bz2", tar)
    with tarfile.open(tar) as t:
        t.extractall(MODEL_DIR, filter="data")
    os.remove(tar)
    missing = [f for f in files if not os.path.exists(os.path.join(d, f))]
    if missing:
        sys.exit(f"Model unpacked but missing {missing} in {d}")
    return d


_REC = {}


def recognizer(lang="en"):
    if lang in _REC:
        return _REC[lang]
    import sherpa_onnx
    d = download(lang)
    j = lambda f: os.path.join(d, f)  # noqa: E731
    if lang == "en":
        rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=j("encoder.int8.onnx"), decoder=j("decoder.int8.onnx"), joiner=j("joiner.int8.onnx"),
            tokens=j("tokens.txt"), model_type="nemo_transducer", num_threads=max(1, (os.cpu_count() or 4) // 2))
    else:
        rec = sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=j("turbo-encoder.int8.onnx"), decoder=j("turbo-decoder.int8.onnx"), tokens=j("turbo-tokens.txt"),
            language="ur", task="transcribe", num_threads=max(1, (os.cpu_count() or 4) // 2))
    _REC[lang] = rec
    return rec


def words(X, a, b, lang="en", sr=R.ASR_SR):
    """Decode X[a:b] (seconds, 16 kHz mono float) -> [[abs_start, word], ...]."""
    rec = recognizer(lang)
    seg = X[int(a * sr):int(b * sr)]
    if len(seg) < sr * 0.2:
        return []
    s = rec.create_stream()
    s.accept_waveform(sr, seg)
    rec.decode_stream(s)
    r = s.result
    out = []
    if lang == "en":
        for tok, t in zip(r.tokens, r.timestamps):
            if tok.startswith(" ") or not out:
                out.append([round(a + t, 2), tok.strip()])
            else:
                out[-1][1] += tok
        return [w for w in out if w[1]]
    # Whisper: text only. Guard against loops, then spread words over the chunk's speech.
    toks = r.text.split()
    cap = int(UR_TPS * (b - a))
    if len(toks) > cap:
        toks = toks[:cap]
    db = R.energy_db(seg, hop=sr // 100, win=sr // 50)
    sp = np.where(db > np.percentile(db, 90) - 22)[0]
    t0, t1 = (sp[0] / 100, sp[-1] / 100) if len(sp) else (0, b - a)
    return [[round(a + t0 + (t1 - t0) * i / max(1, len(toks)), 2), w] for i, w in enumerate(toks)]


def transcribe_array(X, lang="en", sr=R.ASR_SR):
    L = len(X) / sr
    allw = []
    if lang == "en":
        a = 0.0
        while a < L:
            b = min(L, a + WIN)
            w = words(X, a, b, lang)
            keep = [x for x in w if (x[0] >= a + 1.0 or a == 0) and (x[0] < b - 1.0 or b >= L)]
            allw += [x for x in keep if not allw or x[0] > allw[-1][0] + 0.04]
            if b >= L:
                break
            a += STEP
    else:
        a = 0.0
        while a < L:
            b = min(L, a + UR_CHUNK)
            allw += words(X, a, b, lang)
            a = b
    return allw


def print_readable(allw, width=110):
    line, t0 = "", None
    for t, w in allw:
        if t0 is None:
            t0 = t
        line += w + " "
        if len(line) > width:
            print(f"[{t0:7.2f}] {line}")
            line, t0 = "", None
    if line:
        print(f"[{t0:7.2f}] {line}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work", nargs="?", help="Reel work folder (has reel.json)")
    p.add_argument("--source", action="append", help="Source key from reel.json (repeatable)")
    p.add_argument("--all", action="store_true", help="Transcribe every source in reel.json")
    p.add_argument("--file", help="Transcribe a media file directly (no work folder)")
    p.add_argument("--out", help="With --file: output JSON path")
    p.add_argument("--lang", choices=["en", "ur"], help="Language (default: reel.json `language` or en)")
    p.add_argument("--download-model", action="store_true", help="Only download the model")
    p.add_argument("--quiet", action="store_true", help="Don't print the readable transcript")
    a = p.parse_args()
    if a.download_model:
        print(download(a.lang or "en"))
        return
    if a.file:
        X = R.decode_mono(a.file, R.ASR_SR)
        allw = transcribe_array(X, a.lang or "en")
        out = a.out or os.path.splitext(a.file)[0] + "_words.json"
        json.dump(allw, open(out, "w"))
        if not a.quiet:
            print_readable(allw)
        print(f"{len(allw)} words -> {out}", file=sys.stderr)
        return
    if not a.work:
        p.error("give a work folder or --file")
    W = R.Work(a.work)
    lang = a.lang or W.cfg.get("language", "en")
    keys = list(W.cfg["sources"]) if a.all or not a.source else a.source
    for k in keys:
        X = R.decode_mono(W.source(k), R.ASR_SR)
        allw = transcribe_array(X, lang)
        W.write_json(f"{k}_words.json", allw)
        if not a.quiet:
            print(f"== {k} ({len(X) / R.ASR_SR:.1f}s)")
            print_readable(allw)
        print(f"{k}: {len(allw)} words -> {W.b(k + '_words.json')}", file=sys.stderr)


if __name__ == "__main__":
    main()
