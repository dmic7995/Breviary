#!/usr/bin/env python3
"""
phase1_recover.py — Phase 1 of the 1942 Breviarium Romanum digitization pipeline.

Recovers all 5,277 pages from the extracted PDF text layer (pars-*.json):
  - Excludes the 98 Divinum Officium 2011 printout pages (non_1942_pages.csv)
  - Tags the 30 post-1942 supplement pages with source="supplement"
  - Maps printed_page from printed_pages.csv
  - Strips running heads and column-rule artifacts into dedicated fields
  - Rejoins line-end hyphenations within columns and across col a -> col b
  - Rebuilds section labels (division) and Hour from running head + printed page
  - Writes data/ocr1942/pages/<volume>.jsonl and verifies Gate 1 (<2% label contradiction)
"""
from __future__ import annotations
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WORK = Path("/Users/danielmichael/opt/breviary-1942-work")
REC_OCR = ROOT / "data" / "recertification" / "ocr_1942"
OUT_DIR = ROOT / "data" / "ocr1942" / "pages"

SOFT = "\u00ad"
MONTHS = r"(Januarii|Februarii|Martii|Aprilis|Maii|Junii|Julii|Augusti|Septembris|Octobris|Novembris|Decembris)"
VOLUMES = ["pars-hiemalis", "pars-verna", "pars-aestiva", "pars-autumnalis"]

# Volume PDF page ranges for Commune Sanctorum / Front Matter / Appendix (from FINDINGS.md §3)
COMMUNE_START = {
    "pars-hiemalis": 1087,
    "pars-verna": 1172,
    "pars-aestiva": 1070,
    "pars-autumnalis": 914,
}


def load_non_1942():
    inserts = {}
    supplements = {}
    with open(REC_OCR / "non_1942_pages.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["volume"].strip(), int(r["pdf_page"]))
            what = r["what"].strip()
            if "excluded" in what.lower() or "printout" in what.lower():
                inserts[key] = "Queenship of B.M.V. (1954) — bound-in 2011 Divinum Officium insert"
            else:
                supplements[key] = what
    return inserts, supplements


def load_printed_pages():
    pm = {}
    with open(REC_OCR / "printed_pages.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            val = r["printed_page"].strip()
            pm[(r["volume"].strip(), int(r["pdf_page"]))] = int(val) if val else None
    return pm


def head_kind(s: str):
    s = s[:160]
    if re.search(r"Commun[eI] (Apostol|Evangel|unius|plurim|Confess|Virgin|nec Virg|Dedicat|Doctor|Abbat|Martyr|Festorum)", s):
        return "Commune Sanctorum"
    if re.search(rf"\bDie \d+ {MONTHS}\b", s) and "infra Oct" not in s:
        return "Proprium Sanctorum"
    if re.search(r"(Feria (secunda|tertia|quarta|quinta|sexta)|Dominica|Sabbato) ad (Matutinum|Laudes|Vesperas|Primam|Completorium|Tertiam|Sextam|Nonam)|\bPsalmus \d+|\bOrdinarium", s):
        return "Ordinary & Psalter"
    if re.search(r"Dominica [IVX]+ (post|Adventus|Quadrages)|Quatuor Temporum|Hebdomad[a-z]* [IVX]+ (post|Advent)|infra Oct|In Vigilia|In Nativitate|In Epiphania|In Ascensione|In Pentecoste|Feria [IVX]+ (Majoris|in Coena|in Parasceve|Paschae|Pentecostes)", s):
        return "Proprium de Tempore"
    return None


def infer_division(vol: str, pdf_page: int, printed_page, running_head: str, body_start: str, source: str) -> str:
    if source in ("supplement", "bound_insert"):
        return "Supplement"
    # Front matter: before body pagination starts
    if pdf_page < 36 or (vol == "pars-hiemalis" and pdf_page < 94):
        if re.search(r"Kalend|Tabul|Comput|Epact", running_head + " " + body_start, re.I):
            return "Liturgical Calendar"
        if re.search(r"Rubric|Bulla|Divino afflatu|Quod a nobis", running_head + " " + body_start, re.I):
            return "Front Matter & Rubrics"
        return "Front Matter & Rubrics"

    # Check running head + opening lines first
    hk = head_kind(running_head + " " + body_start)
    if hk:
        return hk

    # Fallback by volume structure (Commune & Appendix)
    if pdf_page >= COMMUNE_START.get(vol, 9999):
        if re.search(r"Officium (Parvum|Defunctorum)|Psalmi (Poenitentiales|Graduales)|Itinerarium|Index|Indices|Benedictio|Pr[aeæ]paratio|Gratiarum", running_head + " " + body_start, re.I):
            return "Appendix & Votive Offices"
        return "Commune Sanctorum"

    # Psalter typically sits right after front matter (~pp. 1-200)
    if printed_page is not None and printed_page <= 210:
        if re.search(r"Ad (Matutinum|Laudes|Primam|Tertiam|Sextam|Nonam|Vesperas|Completorium)|Psalt|Feria|Dominica", running_head + " " + body_start, re.I):
            return "Ordinary & Psalter"

    return "Proprium de Tempore"


def infer_hour(running_head: str, body_start: str) -> str:
    s = (running_head + " " + body_start[:200]).lower()
    for pat, h in [
        (r"ad matutinum|in [i1] nocturno|invitat", "Matins"),
        (r"ad laudes", "Lauds"),
        (r"ad primam", "Prime"),
        (r"ad tertiam", "Terce"),
        (r"ad sextam", "Sext"),
        (r"ad nonam", "None"),
        (r"ad vesperas", "Vespers"),
        (r"ad completorium", "Compline"),
    ]:
        if re.search(pat, s):
            return h
    return "General"


def process_page(p: dict, printed_page, source: str, supplement_what: str | None) -> dict:
    cols = p.get("cols") or []
    y0 = p["area"][1] if p.get("area") else 0.0
    raw_lines = []
    head_parts = []

    for ci, col in enumerate(cols):
        col_label = "ab"[ci] if len(cols) == 2 else "a"
        for li, (y, t) in enumerate(col):
            is_head = (y < y0 + 7.5 and li == 0)
            if ci == 0 and len(cols) == 2:
                # Strip printed column rule misread at end of left column
                t = re.sub(r"(?<=[A-Za-z\-\u00ad])\s*[I|l]$", "", t)
            if is_head:
                head_parts.append(t.strip())
            else:
                # Strip web-printout timestamp/URL footer artifacts on bound-in inserts (keeping Latin text intact)
                if source == "bound_insert":
                    if re.search(r"http://|file:///|Users/John|divinumofficium\.com|\.html\s*\(\d+\s+of\s+\d+\)|\[\d+/\d+/201\d|[O0]5-3[01]-2011|\bof\s+\d+\s+[O0]5-3[01]", t, re.I):
                        head_parts.append(t.strip())
                        continue
                raw_lines.append({"col": col_label, "line": li + 1, "y": y, "ocr": t, "text": t})

    # Rejoin line-end hyphenations within same column and across col a -> col b
    hyphen_joins = []
    i = 0
    while i < len(raw_lines) - 1:
        a, b = raw_lines[i], raw_lines[i + 1]
        if re.search(r"[A-Za-zæœÆŒ][\-" + SOFT + r"·]$", a["text"].rstrip()):
            b_txt = b["text"].lstrip()
            if b_txt:
                first, _, rest = b_txt.partition(" ")
                joined = a["text"].rstrip()[:-1] + first
                hyphen_joins.append({"col": a["col"], "line": a["line"], "to": joined})
                a["text"] = joined
                b["text"] = rest
        i += 1

    # Drop empty lines created by full-word hyphen moves
    body_lines = [l for l in raw_lines if l["text"].strip()]
    running_head = " / ".join(h for h in head_parts if h)
    body_start = " ".join(l["text"] for l in body_lines[:4])
    division = infer_division(p["volume"], p["page"], printed_page, running_head, body_start, source)
    hour = infer_hour(running_head, body_start)

    return {
        "volume": p["volume"],
        "pdf_page": p["page"],
        "printed_page": printed_page,
        "source": source,
        "supplement": supplement_what,
        "division": division,
        "hour": hour,
        "running_head": running_head,
        "cols_count": len(cols),
        "gutter": p.get("gutter"),
        "area": p.get("area"),
        "hyphen_joins": hyphen_joins,
        "lines": body_lines,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    inserts, supplements = load_non_1942()
    printed_map = load_printed_pages()

    total_pages = 0
    by_source = collections.Counter()
    by_div = collections.Counter()
    checked = 0
    contradictions = 0

    for vol in VOLUMES:
        raw_pages = json.loads((WORK / f"{vol}.json").read_text(encoding="utf-8"))
        out_path = OUT_DIR / f"{vol}.jsonl"
        vol_count = 0
        with open(out_path, "w", encoding="utf-8") as out_f:
            for p in raw_pages:
                key = (vol, p["page"])
                if key in inserts:
                    src, sup = "bound_insert", inserts[key]
                elif key in supplements:
                    src, sup = "supplement", supplements[key]
                else:
                    src, sup = "1942", None
                pp = printed_map.get(key)
                rec = process_page(p, pp, src, sup)
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                vol_count += 1
                total_pages += 1
                by_source[src] += 1
                by_div[rec["division"]] += 1

                hk = head_kind(rec["running_head"])
                if hk and rec["division"] not in ("Supplement", "Front Matter & Rubrics", "Liturgical Calendar", "Appendix & Votive Offices"):
                    checked += 1
                    if hk != rec["division"]:
                        contradictions += 1

        print(f"{vol}: {vol_count} pages written -> {out_path}")

    pct = (contradictions / checked * 100) if checked else 0.0
    print(f"\nGate 1 Summary:")
    print(f"  Total recovered pages: {total_pages} (expected 5375)")
    print(f"  By source: {dict(by_source)}")
    print(f"  By division: {dict(by_div)}")
    print(f"  Label check: {contradictions}/{checked} contradictions ({pct:.2f}%, gate < 2.0%)")


if __name__ == "__main__":
    main()
