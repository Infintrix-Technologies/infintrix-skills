#!/usr/bin/env python3
"""Generate the reel's music bed (original, synthesised: no samples, no copyrighted loops).

A calm 4-chord progression (Am-F-C-G) with pad, bass and light drums. Drums sit out during the
intro until a small build, a whoosh + soft hit marks the intro->speech and speech->outro changes,
and the bed fades out at the end. The renderer ducks it to 0.1 under speech.

Usage:
    make_music.py OUT.wav --duration 92.4 --intro 3.2 --outro-start 88.0 [--bpm 120] [--seed 7]
Library: make_music.generate(out, duration, intro, outro_start, bpm=120, seed=7)
Needs numpy, scipy.
"""
import argparse
import wave

import numpy as np
from scipy.signal import lfilter

SR = 44100


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    return lfilter([1 - a], [1, -a], x)


def generate(out, duration, intro, outro_start, bpm=120, seed=7):
    beat = 60 / bpm
    N = int(SR * duration)
    t_all = np.arange(N) / SR
    mix = np.zeros((N, 2))
    rng = np.random.default_rng(seed)
    note = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731

    def add(sig, start, gain=1.0, pan=0.0):
        s = int(start * SR)
        if s >= N or s < 0:
            return
        e = min(N, s + len(sig))
        sig = sig[:e - s] * gain
        mix[s:e, 0] += sig * ((1 - pan) ** 0.5 if pan > 0 else 1)
        mix[s:e, 1] += sig * ((1 + pan) ** 0.5 if pan < 0 else 1)

    def kick():
        t = np.arange(int(0.35 * SR)) / SR
        return np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-t * 30)) / SR) * np.exp(-t * 9)

    def clap():
        t = np.arange(int(0.25 * SR)) / SR
        n = rng.standard_normal(len(t))
        return (n - lowpass(n, 1200)) * np.exp(-t * 22) * 0.6

    def hat():
        t = np.arange(int(0.06 * SR)) / SR
        n = rng.standard_normal(len(t))
        return (n - lowpass(n, 7000)) * np.exp(-t * 70) * 0.35

    K, CL, HT = kick(), clap(), hat()
    prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 55, 64]), (55, [55, 59, 62])]
    bar = 4 * beat
    nbars = int(duration / bar) + 1

    def pad(notes, length):
        t = np.arange(int(length * SR)) / SR
        s = np.zeros(len(t))
        for m in notes:
            for d in (-0.08, 0.08):
                ph = 2 * np.pi * note(m + 12) * (1 + d / 100 * 12) * t
                s += np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
        return s * np.minimum(1, t / 0.25) * np.minimum(1, (length - t) / 0.3) / (len(notes) * 2)

    def bass(m, length):
        t = np.arange(int(length * SR)) / SR
        f = note(m - 12)
        return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3) * np.minimum(1, t / 0.005)

    def pluck(m, length=0.3):
        t = np.arange(int(length * SR)) / SR
        f = note(m + 24)
        return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 12)

    pad_track = np.zeros(N)
    for b in range(nbars):
        s = int(b * bar * SR)
        pp = pad(prog[b % 4][1], bar + 0.3)
        e = min(N, s + len(pp))
        if s < N:
            pad_track[s:e] += pp[:e - s]
    add(lowpass(pad_track, 1800), 0, 0.30)
    for b in range(nbars):
        root, ch = prog[b % 4]
        for k in range(8):
            tt = b * bar + k * beat / 2
            if tt >= duration:
                break
            is_intro, is_outro = tt < intro - 0.7, tt >= outro_start
            if k % 2 == 0:
                add(bass(root, beat / 2), tt, 0.2 if is_intro else 0.35)
            if not is_intro and not is_outro:
                if k in (0, 4):
                    add(K, tt, 0.9)
                if k in (2, 6):
                    add(CL, tt, 0.45)
                add(HT, tt + (0.01 if k % 2 else 0), 0.5 if k % 2 else 0.3, pan=0.3)
            if k in (1, 3, 6) and not is_outro:
                add(pluck(ch[(k + b) % 3]), tt, 0.10, pan=-0.3)
    for dt in (1.0, 0.5, 0.25):                         # small build into the first words
        add(K, intro - dt, 0.6)
    L = int(0.5 * SR)
    tw = np.arange(L) / SR
    x = rng.standard_normal(L)
    cut = 300 + 5000 * (tw / 0.5) ** 2                   # rising filtered-noise whoosh
    a = np.exp(-2 * np.pi * cut / SR)
    wh = np.empty(L)
    acc = 0.0
    for i in range(L):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        wh[i] = acc
    wh *= (tw / 0.5) ** 2 * np.minimum(1, (0.5 - tw) / 0.03) * 2.5
    for c in (intro, outro_start):
        add(wh, c - 0.5, 0.35)
        add(K, c, 0.7)
    mix *= np.minimum(1, (duration - t_all) / 1.8)[:, None]
    mix = np.tanh(mix * 1.2)
    mix /= np.max(np.abs(mix)) / 0.89
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out")
    p.add_argument("--duration", type=float, required=True)
    p.add_argument("--intro", type=float, default=3.2, help="Seconds of intro (no speech)")
    p.add_argument("--outro-start", type=float, required=True, help="Time the outro starts (speech ends)")
    p.add_argument("--bpm", type=float, default=120)
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()
    print(generate(a.out, a.duration, a.intro, a.outro_start, a.bpm, a.seed))


if __name__ == "__main__":
    main()
