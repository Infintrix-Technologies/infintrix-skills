#!/usr/bin/env python3
"""Check a founder reel script (markdown with one "**Beat** text" paragraph per beat)."""
import pathlib
import re
import sys

BEATS = [("Hook", 12, 22), ("Trust", 34, 46), ("Big idea", 30, 48), ("Proof 1", 40, 62),
         ("Proof 2", 22, 42), ("Rule", 30, 46), ("Close", 10, 18), ("CTA", 12, 22)]
TOTAL = (210, 260)
TUM = ["jao", "suno", "pucho", "poocho", "likho", "dekho", "karo", "rahe ho", "owner ho"]
HYPE = ["revolutionary", "seamless", "cutting-edge", "world-class", "leverage", "synergy", "follow"]

text = pathlib.Path(sys.argv[1]).read_text()
found = re.findall(r"^\*\*(.+?)\*\*\s+(.+)$", text, re.M)
errors, total = [], 0
if [n for n, _ in found] != [b[0] for b in BEATS]:
    errors.append("beats must be, in order: " + ", ".join(b[0] for b in BEATS))
for name, body in found:
    n = len(body.split())
    total += n
    for beat, lo, hi in BEATS:
        if beat == name and not lo <= n <= hi:
            errors.append(f"{name}: {n} words, expected {lo}-{hi}")
    if re.search(r"[\[\]{}]", body):
        errors.append(f"{name}: unfilled placeholder")
    if "!" in body:
        errors.append(f"{name}: exclamation mark")
    errors += [f"{name}: tum form '{w}', use aap form" for w in TUM if re.search(rf"\b{w}\b", body, re.I)]
    errors += [f"{name}: avoid '{w}'" for w in HYPE if re.search(rf"\b{w}", body, re.I)]
if not TOTAL[0] <= total <= TOTAL[1]:
    errors.append(f"total {total} words, expected {TOTAL[0]}-{TOTAL[1]}")
print(f"{total} words, about {round(total / 155 * 60)} s")
print("\n".join(errors) if errors else "OK")
sys.exit(1 if errors else 0)
