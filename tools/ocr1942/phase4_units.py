#!/usr/bin/env python3
"""
phase4_units.py — Phase 4 of the 1942 Breviarium Romanum digitization pipeline.

Merges Phase 2 repaired pages with Phase 3 Tesseract-5 re-OCR'd pages,
segments each page at its rubric headings into citable Office units
(volume, pdf_page, printed_page, col, line_start..line_end, source),
and writes data/ocr1942/units/<volume>.jsonl.
"""
from __future__ import annotations
import collections
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
REPAIRED_DIR = ROOT / "data" / "ocr1942" / "repaired"
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
UNITS_DIR = ROOT / "data" / "ocr1942" / "units"

VOLUMES = ["pars-hiemalis", "pars-verna", "pars-aestiva", "pars-autumnalis"]
VOL_TITLE = {
    "pars-hiemalis": "Pars Hiemalis",
    "pars-verna": "Pars Verna",
    "pars-aestiva": "Pars Aestiva",
    "pars-autumnalis": "Pars Autumnalis",
}

UNIT_HEAD_RE = re.compile(
    r"^(?:"
    r"Ad (?:Matutinum|Laudes|Primam|Tertiam|Sextam|Nonam|Vesperas|Completorium)\b|"
    r"In (?:I|II|III|1|2|3)\.?\s*Nocturno\b|"
    r"Invitatorium\b|Invitat\.\b|"
    r"Hymnus\b|"
    r"(?:Ant|Antiphona)\.\s|"
    r"Psalmus\s+\d+|"
    r"Capitulum\b|Cap\.\b|"
    r"Lectio\s+[ivxIVX1-9]+\b|"
    r"Oratio\b|"
    r"℟\.\s*br\.|"
    r"Commemoratio\b|"
    r"Absolutio\b|Benedictio\b"
    r")",
    re.I,
)


def load_reocr_overrides() -> dict[tuple[str, int], dict]:
    overrides = {}
    for p in sorted(REOCR_DIR.glob("*.jsonl")):
        with open(p, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                overrides[(rec["volume"], rec["pdf_page"])] = rec
    return overrides


def format_citation(vol: str, printed_page, pdf_page: int, col: str, l0: int, l1: int, source: str, sup: str | None) -> str:
    vt = VOL_TITLE.get(vol, vol)
    pg = f"p. {printed_page}" if printed_page else f"PDF p. {pdf_page}"
    base = f"{vt}, {pg}, col. {col}, ll. {l0}–{l1}"
    if source == "supplement":
        return f"Supplement ({vt}, {pg}, col. {col})"
    return base


def segment_page(rec: dict) -> list[dict]:
    lines = rec.get("lines") or []
    if not lines:
        return []
    units = []
    cur_lines = []
    cur_head = rec.get("running_head") or rec.get("division") or "Text"

    def flush():
        if not cur_lines:
            return
        col0 = cur_lines[0]["col"]
        l0 = cur_lines[0]["line"]
        l1 = cur_lines[-1]["line"]
        txt = " ".join(l["text"] for l in cur_lines).strip()
        if not txt:
            return
        ocr_checks = sum(len(l.get("flags") or []) for l in cur_lines)
        units.append({
            "id": f"{rec['volume']}:{rec['pdf_page']}:{col0}:{l0}-{l1}",
            "volume": rec["volume"],
            "pdf_page": rec["pdf_page"],
            "printed_page": rec.get("printed_page"),
            "source": rec.get("source", "1942"),
            "supplement": rec.get("supplement"),
            "division": rec.get("division"),
            "hour": rec.get("hour"),
            "col": col0,
            "line_start": l0,
            "line_end": l1,
            "rubric_head": cur_head,
            "ocr_checks": ocr_checks,
            "citation": format_citation(
                rec["volume"], rec.get("printed_page"), rec["pdf_page"],
                col0, l0, l1, rec.get("source", "1942"), rec.get("supplement")
            ),
            "text": txt,
        })

    for l in lines:
        t = l["text"].strip()
        if not t:
            continue
        is_split = bool(UNIT_HEAD_RE.match(t)) or (l.get("rubric") and len(t) < 80 and len(cur_lines) >= 3)
        if is_split and cur_lines:
            flush()
            cur_lines = []
            cur_head = t[:80]
        elif cur_lines and l["col"] != cur_lines[-1]["col"] and len(cur_lines) >= 12:
            flush()
            cur_lines = []
        cur_lines.append(l)

    flush()
    return units


def main():
    UNITS_DIR.mkdir(parents=True, exist_ok=True)
    overrides = load_reocr_overrides()
    print(f"Loaded {len(overrides)} Phase 3 re-OCR page overrides.")

    total_units = 0
    kinds = collections.Counter()
    merged_grades = collections.Counter()

    for vol in VOLUMES:
        in_path = REPAIRED_DIR / f"{vol}.jsonl"
        out_path = UNITS_DIR / f"{vol}.jsonl"
        vol_units = 0
        with open(in_path, encoding="utf-8") as inf, open(out_path, "w", encoding="utf-8") as outf:
            for line in inf:
                rec = json.loads(line)
                key = (vol, rec["pdf_page"])
                if key in overrides:
                    ov = overrides[key]
                    # Keep Phase 1 metadata (printed_page, source, division, hour) and upgrade lines/grade
                    for k in ("lines", "grade", "words", "oov", "order_break", "mean_conf", "crop_box", "deskew_deg"):
                        if k in ov:
                            rec[k] = ov[k]
                    if ov.get("running_head"):
                        rec["running_head"] = ov["running_head"]
                    rec["reocr"] = True
                merged_grades[rec.get("grade", "unknown")] += 1

                for u in segment_page(rec):
                    outf.write(json.dumps(u, ensure_ascii=False) + "\n")
                    vol_units += 1
                    total_units += 1
                    m = UNIT_HEAD_RE.match(u["rubric_head"])
                    if m:
                        kinds[m.group(0).split()[0].rstrip(".").lower()] += 1

        print(f"  {vol}: {vol_units} units -> {out_path}")

    print(f"\nGate 4 Summary:")
    print(f"  Merged page grades: {dict(merged_grades)}")
    print(f"  Total Office units: {total_units}")
    print(f"  Key rubric types: {dict(kinds.most_common(12))}")


if __name__ == "__main__":
    main()
