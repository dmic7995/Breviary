#!/usr/bin/env python3
"""Checks docs/data/calendar.json against days whose office is beyond doubt
under the pre-1955 (Divino Afflatu) rubrics, as ordotools settles them.
Exit code 1 on any failure. Run after tools/build_ordo_calendar.py."""
import json
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "docs/data/calendar"
cal = {}
for e in json.loads((DIR / "index.json").read_text(encoding="utf-8"))["years"]:
    cal.update(json.loads((DIR / e["file"]).read_text(encoding="utf-8")))
# coverage: every day from first to last is present
import datetime as _dt
_idx = json.loads((DIR / "index.json").read_text(encoding="utf-8"))
_d, _end, _gaps = _dt.date.fromisoformat(_idx["first"]), _dt.date.fromisoformat(_idx["last"]), []
while _d <= _end:
    if _d.isoformat() not in cal:
        _gaps.append(_d.isoformat())
    _d += _dt.timedelta(days=1)

CHECKS = [
    ("2026-12-20", "title", "Dominica IV Adventus"),
    ("2026-12-20", "color", "violet"),
    ("2026-12-24", "title", "Vigilia Nativitas D. N. J. C."),
    ("2026-12-25", "title", "Nativitas D. N. J. C."),
    ("2026-12-25", "color", "white"),
    ("2026-12-25", "rank", "Duplex I classis cum Octava privilegiata 3 ordinis"),
    ("2026-12-26", "title", "S. Stephani Protomartyris"),
    ("2026-12-26", "color", "red"),
    ("2026-12-28", "color", "red"),
    ("2027-01-06", "title", "Epiphania D. N. J. C."),
    ("2027-02-02", "title", "In Purificatione B. M. V."),
    ("2027-03-28", "title", "Dominica Resurrectionis"),
    ("2027-11-28", "title", "Dominica I Adventus"),          # past the first build's end
    ("2030-01-12", "title", "S. Familiæ Jesu, Mariæ, Joseph"),  # Epiphany on a Sunday: Holy Family on Saturday
    ("2031-04-13", "title", "Dominica Resurrectionis"),
]
OFFICE = [
    ("2026-12-25", ("psalter", "Prime"), "Dominica"),     # DA.1.2: festive scheme
    ("2026-12-25", ("doxology", "day"), "nat"),           # RG.20.4
    ("2026-12-25", ("mtv",), "Nat"),
    ("2026-12-29", ("psalter", "Lauds"), "Feria III"),    # DA.1.3: a Double of a martyr bishop, weekday psalms
    ("2026-12-20", ("vespers", "n"), 1),                  # I Vespers of St Thomas the Apostle
    ("2027-01-23", ("prime", "athanasian"), True),        # anticipated Sunday after Epiphany
    ("2026-12-01", ("prime", "preces"), "feriales"),      # Advent feria, RG.34.3
]

fails = len(_gaps)
if _gaps:
    print(f"FAIL coverage: {len(_gaps)} days missing, e.g. {_gaps[:5]}")
for d, field, want in CHECKS:
    got = cal[d]["primary"].get(field)
    if got != want:
        fails += 1
        print(f"FAIL {d} {field}: {got!r} != {want!r}")
for d, path, want in OFFICE:
    got = cal[d]["office"]
    for p in path:
        got = got.get(p) if isinstance(got, dict) else None
    if got != want:
        fails += 1
        print(f"FAIL {d} office.{'.'.join(path)}: {got!r} != {want!r}")
print(f"{len(CHECKS) + len(OFFICE) - fails}/{len(CHECKS) + len(OFFICE)} checks pass")
sys.exit(1 if fails else 0)
