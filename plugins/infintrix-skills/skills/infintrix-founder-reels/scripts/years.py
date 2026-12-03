#!/usr/bin/env python3
"""Print completed years of experience from reference/facts.json (optional date: YYYY-MM-DD)."""
import datetime
import json
import pathlib
import sys


def years(since, today):
    parts = [int(x) for x in since.split("-")]
    year, month = parts[0], parts[1] if len(parts) > 1 else 1
    return today.year - year - (today.month < month)


facts = json.loads((pathlib.Path(__file__).resolve().parent.parent / "reference" / "facts.json").read_text())
today = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today()
print(f"date: {today}")
print(f"Muqeet in software: {years(facts['founder']['software_since'], today)}+ years")
print(f"Infintrix: {years(facts['company']['founded'], today)}+ years")
