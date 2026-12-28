#!/usr/bin/env python3
"""
verify_breviary.py — Verification, language-continuity, layout, and recertification
auditor for the 1942 Roman Breviary (`Breviary` repo).

Produces:
  - data/recertification/manifest.json
  - data/recertification/scan_report.json
  - Verifies all JSON shards are valid and < 500 KB
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONTENT_DIR = DATA_DIR / "content"
RECERT_DIR = DATA_DIR / "recertification"
MAX_BYTES = 500 * 1024

TERMINAL_RE = re.compile(r'[.!?»"\'\)\]:;”’*]\s*$')
HYPHEN_SPLIT_RE = re.compile(r'[a-zA-Z]-$')
RESIDUAL_OCR_RE = re.compile(r'(Eeligion|Eevelation|srecul|crel|lret|prre|qure|"li\'|1&\.|el6quia)')


def main():
    RECERT_DIR.mkdir(parents=True, exist_ok=True)
    meta = json.loads((DATA_DIR / "breviary_meta.json").read_text(encoding="utf-8"))

    errors = []
    for jp in sorted(DATA_DIR.rglob("*.json")):
        sz = jp.stat().st_size
        if sz > MAX_BYTES:
            errors.append(f"JSON exceeds 500 KB ({sz} bytes): {jp.relative_to(ROOT)}")
        try:
            json.loads(jp.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"Invalid JSON in {jp.relative_to(ROOT)}: {e}")

    vol_stats = {}
    hour_stats = {}
    flag_counts = Counter()

    for shard in sorted(CONTENT_DIR.glob("*.json")):
        pages = json.loads(shard.read_text(encoding="utf-8"))
        for p in pages:
            vol = p["volume"]
            hour = p["hour"]
            vs = vol_stats.setdefault(vol, {"pages": 0, "clean": 0, "minor": 0, "restructure": 0, "flags": 0, "issues": []})
            hs = hour_stats.setdefault(hour, {"pages": 0, "clean": 0, "minor": 0, "restructure": 0, "flags": 0})
            vs["pages"] += 1
            hs["pages"] += 1

            items = p.get("items", [])
            is_front_table = (p.get("division") == "Front Matter & Rubrics" and p["page"] <= 35)
            page_issues = []
            for idx, it in enumerate(items):
                txt = (it.get("text") or "").strip()
                if not txt:
                    continue
                if len(txt) < 12 and it.get("k") == "p" and not is_front_table:
                    page_issues.append({"page": p["page"], "index": idx, "kind": "SHORT_JUNK", "detail": txt})
                if idx == 0 and it.get("k") == "p" and txt[0].islower() and not is_front_table:
                    page_issues.append({"page": p["page"], "index": idx, "kind": "ABRUPT_OPEN", "detail": txt[:60]})
                if RESIDUAL_OCR_RE.search(txt):
                    page_issues.append({"page": p["page"], "index": idx, "kind": "OCR_ARTIFACT", "detail": txt[:60]})
                if idx + 1 < len(items):
                    nxt = (items[idx + 1].get("text") or "").strip()
                    if HYPHEN_SPLIT_RE.search(txt) and nxt and nxt[0].islower():
                        page_issues.append({"page": p["page"], "index": idx, "kind": "WORD_SPLIT", "detail": f"{txt[-15:]} + {nxt[:15]}"})

            n_flags = len(page_issues)
            grade = "clean" if n_flags == 0 else ("minor" if n_flags <= 2 else "restructure")
            vs[grade] += 1
            hs[grade] += 1
            vs["flags"] += n_flags
            hs["flags"] += n_flags
            for iss in page_issues:
                flag_counts[iss["kind"]] += 1
            if len(vs["issues"]) < 200 and page_issues:
                vs["issues"].extend(page_issues[:10])

    total_pages = sum(v["pages"] for v in vol_stats.values())
    total_clean = sum(v["clean"] for v in vol_stats.values())
    total_minor = sum(v["minor"] for v in vol_stats.values())
    total_restructure = sum(v["restructure"] for v in vol_stats.values())
    continuity_pct = round((total_clean + total_minor * 0.5) / max(1, total_pages) * 100.0, 2)

    manifest = {
        "work": meta["work"],
        "total_volumes": len(vol_stats),
        "total_pages": total_pages,
        "total_words": meta["totals"]["words"],
        "clean": total_clean,
        "minor": total_minor,
        "restructure": total_restructure,
        "total_flags": sum(flag_counts.values()),
        "language_continuity_pct": continuity_pct,
        "flag_breakdown": dict(flag_counts),
        "by_volume": {k: {kk: vv for kk, vv in v.items() if kk != "issues"} for k, v in vol_stats.items()},
        "by_hour": hour_stats,
    }

    (RECERT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (RECERT_DIR / "scan_report.json").write_text(json.dumps(vol_stats, ensure_ascii=False, indent=2), encoding="utf-8")

    if errors:
        for e in errors:
            print("ERROR:", e)
        sys.exit(1)

    print(
        f"OK: {total_pages} pages, {meta['totals']['words']} words | "
        f"clean={total_clean}, minor={total_minor}, restructure={total_restructure} | "
        f"continuity={continuity_pct}%"
    )


if __name__ == "__main__":
    main()
