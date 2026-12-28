#!/usr/bin/env python3
"""
assemble_office.py — Connects the 1942 Breviary hour skeletons & propers
with `/Users/danielmichael/Desktop/ordotools-master` (`LiturgicalCalendar`)
to assemble a day's Divine Office skeleton + propers pointers.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDOTOOLS_ROOT = Path("/Users/danielmichael/Desktop/ordotools-master")
sys.path.insert(0, str(ORDOTOOLS_ROOT))

from ordotools.tools.main import LiturgicalCalendar  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Assemble a Pre-1955 Divine Office preset via ordotools")
    parser.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD")
    parser.add_argument("--hour", default="Prime", help="Canonical Hour (Matins..Compline)")
    args = parser.parse_args()

    target = datetime.date.fromisoformat(args.date)
    cal = LiturgicalCalendar(target.year, diocese="Roman", language="la").build()
    feast = next((f for f in cal if f.date == target), None)

    skel_path = ROOT / "hours" / args.hour / "ordinary" / "00-skeleton.json"
    if not skel_path.exists():
        raise SystemExit(f"Missing skeleton: {skel_path}")
    skeleton = json.loads(skel_path.read_text(encoding="utf-8"))

    result = {
        "date": target.isoformat(),
        "weekday": target.strftime("%A"),
        "hour": args.hour,
        "feast": {
            "id": getattr(feast, "id", None),
            "rank": getattr(feast, "rank_verbose", None),
            "color": getattr(feast, "color", None),
            "office_type": getattr(feast, "office_type", None),
        } if feast else None,
        "skeleton": skeleton,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
