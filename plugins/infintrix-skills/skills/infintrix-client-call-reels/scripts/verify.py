#!/usr/bin/env python3
"""Re-transcribe the edited dialogue and diff it against the script. Must pass before rendering.

Every piece is decoded with 3 s of context on each side (short isolated windows confuse the
recogniser), and every join between pieces is decoded across the join (~7 s window). Each
missing or extra word is listed so you can listen and decide: a clipped word, a stutter left
in, or a fragment of the next speaker. Differences you checked by ear and judged harmless (a
recogniser mis-hearing) go into reel.json `verify_ok`:
    {"piece": 3, "want": "is", "got": "his", "why": "accent; audio says 'is'"}
They are then reported as explained, not as failures.

Usage:
    verify.py WORK            -> build/verify_report.md; exit 1 if any unexplained difference
Needs the same model as transcribe.py.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reellib as R  # noqa: E402
import transcribe as T  # noqa: E402

CTX = 3.0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work")
    a = p.parse_args()
    W = R.Work(a.work)
    E = W.edl()
    lang = W.cfg.get("language", "en")
    X = R.decode_mono(W.b("dialogue.wav"), R.ASR_SR)
    L = len(X) / R.ASR_SR
    rep, bad = ["# Verify report", ""], 0

    def check(label, pid, want, w0, w1, keep0, keep1, trim=False):
        nonlocal bad
        got_w = [w for w in T.words(X, max(0, w0), min(L, w1), lang) if keep0 - 0.05 <= w[0] < keep1 + 0.05]
        got = " ".join(w for _, w in got_w)
        if trim:                                     # join windows: compare only the span the window covers
            import difflib
            wa, wb = R.norm_words(want), R.norm_words(got)
            blocks = [b for b in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks() if b.size]
            if blocks:
                want = " ".join(wa[blocks[0].a: blocks[-1].a + blocks[-1].size])
                got = " ".join(wb[blocks[0].b: blocks[-1].b + blocks[-1].size])
        ratio, diffs = R.diff_words(want, got)
        rep.append(f"## {label}  ratio {ratio:.2f}")
        rep.append(f"- want: {want}\n- got:  {got}")
        for op, ww, gg in diffs:
            why = R.explained(W.cfg, pid, ww, gg)
            if why:
                rep.append(f"  - ok ({why}): want '{ww}' got '{gg}'")
            else:
                bad += 1
                rep.append(f"  - **CHECK** {op}: want '{ww}' got '{gg}'  (clipped word? stutter? other speaker?)")
        rep.append("")

    for P in E.pieces:
        r0, r1 = E.span(P["id"])
        check(f"piece {P['id']} [{r0:.2f}-{r1:.2f}] {P['speaker']}", P["id"], P["text"], r0 - CTX, r1 + CTX, r0, r1)
    for P, Q in zip(E.pieces, E.pieces[1:]):         # every join, decoded across it with context
        _, j0 = E.span(P["id"])
        j1, _ = E.span(Q["id"])
        check(f"join {P['id']}->{Q['id']} at {j0:.2f}", Q["id"], f"{P['text']} {Q['text']}",
              j0 - 4.0, j1 + 4.0, j0 - 2.5, j1 + 2.5, trim=True)

    rep.insert(1, f"**{'PASS' if bad == 0 else f'{bad} difference(s) to check'}** "
                  f"({len(E.pieces)} pieces, {len(E.pieces) - 1} joins)\n")
    open(W.b("verify_report.md"), "w").write("\n".join(rep))
    print("\n".join(rep))
    print(f"-> {W.b('verify_report.md')}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
