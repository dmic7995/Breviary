#!/usr/bin/env python3
from __future__ import annotations
"""
repair_and_categorize.py — Deterministic post-OCR repair, 2-column reflow,
rubric/body separation, and Pre-1955 liturgical hour categorization for
the 1942 Roman Breviary (4 volumes).
"""

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "sources" / "raw"
VOL_DIR = ROOT / "volumes"
DATA_DIR = ROOT / "data"
CONTENT_DIR = DATA_DIR / "content"

VOLUMES = [
    ("pars-hiemalis", "Pars Hiemalis (Winter)"),
    ("pars-verna", "Pars Verna (Spring)"),
    ("pars-aestiva", "Pars Aestiva (Summer)"),
    ("pars-autumnalis", "Pars Autumnalis (Autumn)"),
]

HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]

# Deterministic Latin post-OCR replacements (0 LLM tokens)
OCR_FIXES = [
    (r"\b1[tT]\.\s*", "℟. "),
    (r"\b1&\.\s*", "℟. "),
    (r'["\'`]?li[\'’][.:]\s*', "℣. "),
    (r"['‘]?lI[\'’]\.\s*", "℣. "),
    (r"\b1V\.\s*", "℣. "),
    (r"\bEevelation", "Revelation"),
    (r"\bEeligion", "Religion"),
    (r"\bIndictio\b|\bIndietio\b", "Indictio"),
    (r"\bConeilii\b", "Concilii"),
    (r"\bel6quia\b", "eloquia"),
    (r"\bPapre\b", "Papæ"),
    (r"\bPH\s+Papæ\b", "Pii Papæ"),
    (r"srecul", "sæcul"),
    (r"sc\.ecul", "sæcul"),
    (r"crel", "cæl"),
    (r"lret", "læt"),
    (r"prre", "præ"),
    (r"qure", "quæ"),
    (r"\bhrec\b", "hæc"),
    (r"\bpren", "pœn"),
    (r"\bredific", "ædific"),
    (r"\bSanctre\b", "Sanctæ"),
    (r"\bFamilire\b", "Familiæ"),
    (r"\bMarire\b", "Mariæ"),
    (r"\bEcdesire\b", "Ecclesiæ"),
    (r"\bgentis\s+sure\b", "gentis suæ"),
    (r"\bca:li\b", "cæli"),
    (r"\buniverse\s+mundo\b", "universo mundo"),
    (r"misericordiæe", "misericordiæ"),
    (r"\bPrim3m\b", "Primam"),
    (r"\bSex1am\b", "Sextam"),
    (r"\bNoetupno\b", "Nocturno"),
    (r"\bOralio\b", "Oratio"),
    (r"\bHomiha\b", "Homilia"),
    (r"Quadragesimre", "Quadragesimæ"),
    (r"Ecclesire", "Ecclesiæ"),
    (r"dicendre", "dicendæ"),
    (r"MartH", "Martii"),
    (r"<[.\-]*e", "æ"),
    (r"^[lr]\d+[)\]]+\s*", ""),
    (r"\b1&\.", "℟."),
    (r"1&\.", "℟."),
    (r"[-_]{4,}", " "),
    (r"\bJEquinoctii\b", "Æquinoctii"),
    (r"([a-zA-Z])<:", r"\1æ"),
    (r"([a-zA-Z])<e", r"\1æ"),
    (r"æe\b", "æ"),
    (r"\bl2S<\)\s*", ""),
    (r"\bfi2\s+", ""),
    (r"\b([qQ])U<e", r"\1uæ"),
    (r"\b([qQ])u<e", r"\1uæ"),
    (r"\bD6min", "Dómin"),
    (r"\bSanct6rum\b", "Sanctórum"),
    (r"\bMol's\b", "Mors"),
    (r"\bsalvan\b", "salvari"),
    (r"\bintercectant\b", "intercedant"),
    (r"\bvivlt\b", "vivit"),
    (r"\bLedionum\b", "Lectionum"),
    (r"\bHebdomadre\b", "Hebdomadæ"),
    (r"\bFestl\b", "Festi"),
    (r"\btrlum\b", "trium"),
    (r"\bRubricre\b", "Rubricæ"),
    (r"\bte[oO]\.", "te."),
]

RUNNING_HEADER_RE = re.compile(
    r"^(?:"
    r"[ivxlcdm]+\s+(?:Kalendarium|Bulla|De anno|Rubric[æa]|Psalterium|Proprium|Commune)\b.*|"
    r"Rubric[æa] generales Breviarii.*|"
    r"Dominica ad (?:Matutinum|Laudes|Primam|Tertiam|Sextam|Nonam|Vesperas|Completorium)\s*\d*|"
    r"Feria (?:secunda|tertia|quarta|quinta|sexta|Sabbato) ad .*|"
    r"(?:Proprium de Tempore|Proprium Sanctorum|Commune Sanctorum|Psalterium)\s*\d*|"
    r"\d+\s+Infra Hebdomadam\b.*|"
    r"\d+\s+Ordinarium divini Officii\b.*|"
    r"\d{1,4}\s*[!^.\"'`*,]*\s*|"
    r"[ivxlcdm]{1,8}\s*[!^.\"'`*,]*\s*"
    r")$",
    re.IGNORECASE,
)

HEADER_PREFIX_RE = re.compile(
    r"^(?:[ivxlcdm]{1,8}\s+)?(?:Kalendarium|Bulla\s+Pii\s+Papæ\s+X|De\s+anno\s+et\s+ejus\s+partibus|Rubric[æa]\s+generales\s+Breviarii)\b[\s\-—]*",
    re.IGNORECASE,
)

ROMAN_PREFIX_RE = re.compile(r"^[ivxlcdm]{1,7}\s+(?=[A-Z\d\[\(\"])")

HOUR_PATTERNS = [
    ("Matins", re.compile(r"\b(Ad Matutinum|In I\. Nocturno|In II\. Nocturno|In III\. Nocturno|Matutinum|Invitatorium|Te Deum)\b", re.I)),
    ("Lauds", re.compile(r"\b(Ad Laudes|In Laudibus|Benedictus|Canticum Zachariæ)\b", re.I)),
    ("Prime", re.compile(r"\b(Ad Primam|Jam lucis orto sidere|Regi sæculorum|Pacem et veritatem|Pretiosa in conspectu|Martyrologium)\b", re.I)),
    ("Terce", re.compile(r"\b(Ad Tertiam|Nunc Sancte nobis Spiritus)\b", re.I)),
    ("Sext", re.compile(r"\b(Ad Sextam|Rector potens, verax Deus)\b", re.I)),
    ("None", re.compile(r"\b(Ad Nonam|Rerum Deus tenax vigor)\b", re.I)),
    ("Vespers", re.compile(r"\b(Ad Vesperas|In I\. Vesperis|In II\. Vesperis|Magnificat|Canticum B\. Mariæ)\b", re.I)),
    ("Compline", re.compile(r"\b(Ad Completorium|Te lucis ante terminum|Nunc dimittis|Jube, domne|Converte nos)\b", re.I)),
]

DIVISION_PATTERNS = [
    ("Front Matter & Rubrics", re.compile(r"\b(Rubricæ generales|De anno|Kalendarium|Tabella|Bulla|Index)\b", re.I)),
    ("Ordinary & Psalter", re.compile(r"\b(Psalterium|Ordinarium|Dominica ad|Feria secunda ad|Sabbato ad)\b", re.I)),
    ("Proprium de Tempore", re.compile(r"\b(Dominica I\. Adventus|Adventus|Nativitate|Epiphania|Quadragesim|Pasch|Pentecost|Hebdomada)\b", re.I)),
    ("Proprium Sanctorum", re.compile(r"\b(Proprium Sanctorum|In Festo S\.|SS\.|Martyr|Confessor|Virginis)\b", re.I)),
    ("Commune Sanctorum", re.compile(r"\b(Commune Sanctorum|Commune Apostolorum|Commune Martyrum|Commune Confessor|Commune Virginum)\b", re.I)),
]

RUBRIC_LINE_RE = re.compile(
    r"^(?:Deinde|Postea|Quo dicto|Et absolute|Sine Oremus|In Choro|Extra Chorum|Ant\.|Cap[ií]tulum|Hymnus|Oratio|Psalmus|Lectio|℣\.|℟\.|Si fiat|Quando)\b"
)


def clean_column_text(raw: str) -> tuple[list[str], int, int]:
    """Clean one column's raw OCR text, stripping running headers and fixing hyphenation/Latin."""
    headers_stripped = 0
    repairs_applied = 0
    lines = []
    for raw_line in raw.splitlines():
        s = re.sub(r"\s+", " ", raw_line).strip()
        if not s:
            lines.append("")
            continue
        if RUNNING_HEADER_RE.match(s) and len(s) < 75:
            headers_stripped += 1
            continue
        if HEADER_PREFIX_RE.match(s):
            s = HEADER_PREFIX_RE.sub("", s).strip()
            headers_stripped += 1
            if not s:
                continue
        if ROMAN_PREFIX_RE.match(s):
            s = ROMAN_PREFIX_RE.sub("", s).strip()
            headers_stripped += 1
            if not s:
                continue
        for pat, rep in OCR_FIXES:
            new_s, n = re.subn(pat, rep, s)
            if n:
                repairs_applied += n
                s = new_s
        lines.append(s)

    # Reflow paragraphs & de-hyphenate
    paras = []
    buf = []
    for s in lines:
        if not s:
            if buf:
                paras.append(" ".join(buf))
                buf = []
            continue
        if buf and buf[-1].endswith("-") and len(buf[-1]) > 2:
            buf[-1] = buf[-1][:-1] + s
        else:
            buf.append(s)
    if buf:
        paras.append(" ".join(buf))
    cleaned = [re.sub(r"\s+", " ", p).strip() for p in paras if len(p.strip()) >= 12]
    return cleaned, headers_stripped, repairs_applied


def detect_hour(text: str, current_hour: str) -> str:
    for hour, pat in HOUR_PATTERNS:
        if pat.search(text):
            return hour
    return current_hour


def detect_division(text: str, page_num: int, current_div: str) -> str:
    if page_num <= 65:
        return "Front Matter & Rubrics"
    for div, pat in DIVISION_PATTERNS:
        if pat.search(text):
            return div
    return current_div


def main():
    VOL_DIR.mkdir(parents=True, exist_ok=True)
    CONTENT_DIR.mkdir(parents=True, exist_ok=True)
    for old_shard in CONTENT_DIR.glob("*.json"):
        old_shard.unlink()

    meta = {
        "work": "Breviarium Romanum (1942 — Pre-1955)",
        "source_dir": "/Users/danielmichael/Desktop/1942 scan",
        "volumes": [],
        "totals": {
            "volumes": 4,
            "pages": 0,
            "words": 0,
            "paragraphs": 0,
            "rubric_blocks": 0,
            "headers_stripped": 0,
            "ocr_repairs": 0,
        },
        "hour_counts": {h: 0 for h in HOURS},
        "division_counts": Counter(),
    }

    MAX_SHARD_BYTES = 380 * 1024

    for slug, title in VOLUMES:
        jsonl_path = RAW_DIR / f"{slug}.jsonl"
        if not jsonl_path.exists():
            print(f"Skipping missing {jsonl_path}")
            continue

        vol_pages = 0
        vol_words = 0
        vol_paras = 0
        vol_rubrics = 0
        vol_headers = 0
        vol_repairs = 0
        vol_hours = Counter()
        vol_divs = Counter()

        current_hour = "Matins"
        current_div = "Front Matter & Rubrics"

        shard_idx = 1
        shard_items = []
        shard_bytes = 2
        prev_page_obj = None

        md_lines = [
            f"# {title}",
            "",
            f"- **Volume:** `{slug}`",
            f"- **Edition:** Breviarium Romanum (1942, Pre-1955)",
            "",
            "---",
            "",
        ]

        def flush_shard():
            nonlocal shard_idx, shard_items, shard_bytes
            if not shard_items:
                return
            out_path = CONTENT_DIR / f"{slug}-{shard_idx:02d}.json"
            out_path.write_text(json.dumps(shard_items, ensure_ascii=False), encoding="utf-8")
            shard_idx += 1
            shard_items = []
            shard_bytes = 2

        with jsonl_path.open(encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                page_num = rec["page"]
                vol_pages += 1

                left_paras, lh, lr = clean_column_text(rec.get("left_col", ""))
                right_paras, rh, rr = clean_column_text(rec.get("right_col", ""))
                vol_headers += lh + rh
                vol_repairs += lr + rr

                # Stitch right column opening onto left column ending if lowercase continuation
                if (
                    left_paras
                    and right_paras
                    and right_paras[0]
                    and right_paras[0][0].islower()
                ):
                    cont_r = right_paras.pop(0)
                    if left_paras[-1].endswith("-"):
                        left_paras[-1] = left_paras[-1][:-1] + cont_r
                    else:
                        left_paras[-1] = left_paras[-1] + " " + cont_r

                combined_paras = left_paras + right_paras
                page_text = " ".join(combined_paras)
                current_hour = detect_hour(page_text, current_hour)
                current_div = detect_division(page_text, page_num, current_div)

                vol_hours[current_hour] += 1
                vol_divs[current_div] += 1
                meta["hour_counts"][current_hour] += 1
                meta["division_counts"][current_div] += 1

                md_lines.append(f"<!-- page: {page_num} | hour: {current_hour} | division: {current_div} -->")
                page_entries = []
                for p in combined_paras:
                    is_rubric = bool(RUBRIC_LINE_RE.match(p))
                    if is_rubric:
                        vol_rubrics += 1
                    vol_paras += 1
                    vol_words += len(p.split())
                    page_entries.append({"k": "rubric" if is_rubric else "p", "text": p})
                    md_lines.append(f"*{p}*" if is_rubric else p)
                    md_lines.append("")

                page_obj = {
                    "volume": slug,
                    "page": page_num,
                    "hour": current_hour,
                    "division": current_div,
                    "items": page_entries,
                }
                # Cross-page continuity: stitch across pages even across shard boundaries
                while (
                    prev_page_obj is not None
                    and prev_page_obj["items"]
                    and page_obj["items"]
                    and page_obj["items"][0]["k"] == "p"
                    and page_obj["items"][0]["text"]
                    and page_obj["items"][0]["text"][0].islower()
                ):
                    cont = page_obj["items"].pop(0)["text"]
                    prev_last = prev_page_obj["items"][-1]["text"]
                    if prev_last.endswith("-"):
                        prev_page_obj["items"][-1]["text"] = prev_last[:-1] + cont
                    else:
                        prev_page_obj["items"][-1]["text"] = prev_last + " " + cont
                if page_obj["items"]:
                    prev_page_obj = page_obj

                encoded_len = len(json.dumps(page_obj, ensure_ascii=False).encode("utf-8")) + 2
                if shard_bytes + encoded_len > MAX_SHARD_BYTES and shard_items:
                    flush_shard()
                shard_items.append(page_obj)
                shard_bytes += encoded_len

        flush_shard()
        (VOL_DIR / f"{slug}.md").write_text("\n".join(md_lines), encoding="utf-8")

        vol_summary = {
            "slug": slug,
            "title": title,
            "pages": vol_pages,
            "words": vol_words,
            "paragraphs": vol_paras,
            "rubric_blocks": vol_rubrics,
            "headers_stripped": vol_headers,
            "ocr_repairs": vol_repairs,
            "shards": shard_idx - 1,
            "hours": dict(vol_hours),
            "divisions": dict(vol_divs),
        }
        meta["volumes"].append(vol_summary)
        meta["totals"]["pages"] += vol_pages
        meta["totals"]["words"] += vol_words
        meta["totals"]["paragraphs"] += vol_paras
        meta["totals"]["rubric_blocks"] += vol_rubrics
        meta["totals"]["headers_stripped"] += vol_headers
        meta["totals"]["ocr_repairs"] += vol_repairs
        print(f"Processed {slug}: {vol_pages} pages, {vol_words} words, {shard_idx - 1} shards")

    meta["division_counts"] = dict(meta["division_counts"])
    (DATA_DIR / "breviary_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved data/breviary_meta.json")


if __name__ == "__main__":
    main()
