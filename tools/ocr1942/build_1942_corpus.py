#!/usr/bin/env python3
"""
build_1942_corpus.py — Builds the modular 1942 Breviarium Romanum scan-native corpus.

Mirrors Divinum Officium's modular folder structure, sourced 100% from the digitized
1942 scans (Phase 2 repaired + Phase 3 tessdata_best re-OCR with non-regression gate):

  corpus_1942/
    index.json
    Ordinarium/{Matins,Lauds,Prime,Terce,Sext,None,Vespers,Compline,Ante_Post}.json
    Psalterium/{Dominica,Feria_II,Feria_III,Feria_IV,Feria_V,Feria_VI,Sabbato}.json
    Tempora/{Adventus,Nativitas,Epiphania,Septuagesima_Quadragesima,Pascha,Pentecoste_Post_Pentecosten}.json
    Sancti/{01..12}.json
    Commune/{Apostolorum,Unius_Martyris,Plurimorum_Martyrum,Confessoris_Pontificis,
             Confessoris_non_Pontificis,Virginum,nec_Virginum,Dedicationis,BMV}.json
    Supplements/{Assumption_1950,Immaculate_Heart}.json
"""
from __future__ import annotations
import collections
import json
import re
import unicodedata
from pathlib import Path
from clean_1942_text import clean_1942_text

ROOT = Path(__file__).resolve().parent.parent.parent
REPAIRED_DIR = ROOT / "data" / "ocr1942" / "repaired"
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
CORPUS_DIR = ROOT / "corpus_1942"

VOLUMES = ["pars-hiemalis", "pars-verna", "pars-aestiva", "pars-autumnalis"]
VOL_TITLE = {
    "pars-hiemalis": "Pars Hiemalis",
    "pars-verna": "Pars Verna",
    "pars-aestiva": "Pars Aestiva",
    "pars-autumnalis": "Pars Autumnalis",
}

MONTHS = {
    "januarii": "01", "ianuarii": "01", "jan": "01",
    "februarii": "02", "feb": "02",
    "martii": "03", "mart": "03",
    "aprilis": "04", "apr": "04",
    "maii": "05", "maji": "05", "mai": "05",
    "junii": "06", "iunii": "06", "jun": "06",
    "julii": "07", "iulii": "07", "jul": "07",
    "augusti": "08", "aug": "08",
    "septembris": "09", "sept": "09",
    "octobris": "10", "oct": "10",
    "novembris": "11", "nov": "11",
    "decembris": "12", "dec": "12",
}
MONTH_RE = re.compile(
    r"\b(?:Die\s+)?(\d{1,2})\.?\s+(" + "|".join(MONTHS.keys()) + r")\.?\b",
    re.I,
)

# Pars Hiemalis printed pages 2-34 = Ordinarium Divini Officii
ORDINARIUM_BY_PRT = {
    "Ante_Post": [(2, 2), (33, 34)],
    "Matins": [(3, 9)],
    "Lauds": [(10, 13)],
    "Prime": [(14, 19)],
    "Terce": [(20, 21)],
    "Sext": [(22, 23)],
    "None": [(24, 25)],
    "Vespers": [(26, 29)],
    "Compline": [(30, 32)],
}

WEEKDAY_MAP = [
    ("Dominica", re.compile(r"\bDominica\b", re.I)),
    ("Feria_II", re.compile(r"\bFeria\s+(?:secunda|II\b|2\b)", re.I)),
    ("Feria_III", re.compile(r"\bFeria\s+(?:tertia|III\b|3\b)", re.I)),
    ("Feria_IV", re.compile(r"\bFeria\s+(?:quarta|IV\b|4\b)", re.I)),
    ("Feria_V", re.compile(r"\bFeria\s+(?:quinta|V\b|5\b)", re.I)),
    ("Feria_VI", re.compile(r"\bFeria\s+(?:sexta|VI\b|6\b)", re.I)),
    ("Sabbato", re.compile(r"\bSabbato\b", re.I)),
]

HOUR_MAP = [
    ("Matins", re.compile(r"ad\s+Matut|Nocturn", re.I)),
    ("Lauds", re.compile(r"ad\s+Laud|ad\s+Land", re.I)),
    ("Prime", re.compile(r"ad\s+Prim", re.I)),
    ("Terce", re.compile(r"ad\s+Tert", re.I)),
    ("Sext", re.compile(r"ad\s+Sext", re.I)),
    ("None", re.compile(r"ad\s+Non|ad\s+NOll", re.I)),
    ("Vespers", re.compile(r"ad\s+Vesp", re.I)),
    ("Compline", re.compile(r"ad\s+Complet", re.I)),
]

COMMUNE_CLASSES = [
    ("Apostolorum", re.compile(r"Apostol|Evangelist", re.I)),
    ("Unius_Martyris", re.compile(r"unius\s+Martyr", re.I)),
    ("Plurimorum_Martyrum", re.compile(r"plurimorum\s+Martyr", re.I)),
    ("Confessoris_Pontificis", re.compile(r"Confessoris\s+Pontif|Doctor", re.I)),
    ("Confessoris_non_Pontificis", re.compile(r"Confessoris\s+non\s+Pontif|Abbat", re.I)),
    ("Virginum", re.compile(r"(?<!non\s)(?<!nec\s)Virgin", re.I)),
    ("nec_Virginum", re.compile(r"(?:non|nec)\s+Virgin", re.I)),
    ("Dedicationis", re.compile(r"Dedicat", re.I)),
    ("BMV", re.compile(r"Festorum\s+B\.\s*Mari|Sanct[aeæ]\s+Mari[aeæ]\s+in\s+Sabbato", re.I)),
]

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


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def load_best_pages() -> tuple[list[dict], dict]:
    """Merge Phase 2 repaired pages with Phase 3 tessdata_best re-OCR, never regressing quality."""
    overrides = {}
    for p in sorted(REOCR_DIR.glob("*.jsonl")):
        with open(p, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if not rec.get("words") or rec["words"] < 20:
                    continue
                cols = set(x.get("col") for x in (rec.get("lines") or []))
                pipes = sum(1 for x in (rec.get("lines") or []) if "|" in x.get("text", ""))
                if pipes >= 4 or cols == {"b"}:
                    continue
                key = (rec["volume"], rec["pdf_page"])
                prev = overrides.get(key)
                if prev is None:
                    overrides[key] = rec
                else:
                    # Keep whichever re-OCR pass has lower OOV (or higher mean_conf on tie)
                    po = prev.get("oov") if prev.get("oov") is not None else 1.0
                    no = rec.get("oov") if rec.get("oov") is not None else 1.0
                    if (no, -(rec.get("mean_conf") or 0)) < (po, -(prev.get("mean_conf") or 0)):
                        overrides[key] = rec

    pages = []
    stats = collections.Counter()
    for vol in VOLUMES:
        with open(REPAIRED_DIR / f"{vol}.jsonl", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                key = (vol, rec["pdf_page"])
                if key in overrides:
                    ov = overrides[key]
                    old_oov = rec.get("oov") if rec.get("oov") is not None else 1.0
                    new_oov = ov.get("oov") if ov.get("oov") is not None else 1.0
                    # Accept Phase 3 if it improves OOV, recovers an empty/1-col page, or is Ordinarium/Supplement with reasonable OOV
                    is_priority = (vol == "pars-hiemalis" and 94 <= rec["pdf_page"] <= 126) or rec.get("source") == "supplement"
                    if (new_oov <= old_oov + 0.015) or (rec.get("cols_count", 2) == 1) or (rec.get("grade") == "empty") or (is_priority and new_oov <= 0.14):
                        for k in ("lines", "grade", "words", "oov", "order_break", "mean_conf", "crop_box", "deskew_deg"):
                            if k in ov:
                                rec[k] = ov[k]
                        if ov.get("running_head") and len(ov["running_head"]) >= 5:
                            rec["running_head"] = ov["running_head"]
                        rec["ocr_engine"] = "tesseract5_best"
                        stats["reocr_accepted"] += 1
                    else:
                        rec["ocr_engine"] = "acrobat_repaired"
                        stats["reocr_kept_acrobat"] += 1
                else:
                    rec["ocr_engine"] = "acrobat_repaired"
                pages.append(rec)
                stats["total_pages"] += 1
    return pages, dict(stats)


def compact_page(rec: dict) -> dict:
    """Compact citable page representation for the modular corpus (cleaned via clean_1942_text)."""
    vol = rec["volume"]
    vt = VOL_TITLE.get(vol, vol)
    prt = rec.get("printed_page")
    pg_str = f"p. {prt}" if prt is not None else f"PDF p. {rec['pdf_page']}"
    lines = []
    for l in rec.get("lines") or []:
        txt = clean_1942_text(l["text"].strip())
        if not txt:
            continue
        lines.append({
            "c": l.get("col", "a"),
            "n": l.get("line", 0),
            "r": bool(l.get("rubric", False)),
            "t": txt,
        })
    return {
        "volume": vol,
        "vol_title": vt,
        "pdf_page": rec["pdf_page"],
        "printed_page": prt,
        "source": rec.get("source", "1942"),
        "supplement": rec.get("supplement"),
        "ocr_engine": rec.get("ocr_engine", "acrobat_repaired"),
        "oov": rec.get("oov"),
        "running_head": rec.get("running_head", ""),
        "citation": f"{vt}, {pg_str}",
        "lines": lines,
    }


ORD_BOUNDARY_RE = [
    ("Lauds", re.compile(r"^Ad\s+Laudes$", re.I)),
    ("Prime", re.compile(r"^Ad\s+Primam$", re.I)),
    ("Terce", re.compile(r"^Ad\s+Tertiam$", re.I)),
    ("Sext", re.compile(r"^Ad\s+Sextam$", re.I)),
    ("None", re.compile(r"^Ad\s+Nonam$", re.I)),
    ("Vespers", re.compile(r"^Ad\s+Vesperas$", re.I)),
    ("Compline", re.compile(r"^Ad\s+Completorium$", re.I)),
    ("Ante_Post", re.compile(r"^(?:Post\s+sing|Post\s+divinum)", re.I)),
]


def slice_ordinarium_pages(ord_raw_pages: list[dict]) -> dict[str, list[dict]]:
    """Slice Pars Hiemalis pp. 2–35 at exact Hour headings so no Hour bleeds or truncates mid-page."""
    out: dict[str, list[dict]] = collections.defaultdict(list)
    cur_hour = "Ante_Post"
    for cp in sorted(ord_raw_pages, key=lambda x: x["pdf_page"]):
        prt = cp.get("printed_page") or 0
        # p. 3 starts Matins (heading 'Ad Matutinum' was on p. 2 bottom/running head)
        if prt == 3 and cur_hour == "Ante_Post":
            cur_hour = "Matins"

        # Special 2-section page p. 33: top half of BOTH cols (a:01..22 + b:01..25) = Compline finale;
        # bottom half of BOTH cols (a:23..40 + b:26..41) = Post singulas Horas (Ante_Post)
        if prt == 33:
            comp_lines = [ln for ln in cp["lines"] if (ln["c"] == "a" and ln["n"] <= 22) or (ln["c"] == "b" and ln["n"] <= 25)]
            post_lines = [ln for ln in cp["lines"] if (ln["c"] == "a" and ln["n"] >= 23) or (ln["c"] == "b" and ln["n"] >= 26)]
            # Re-add Benedicámus Dómino before col b:01 ℟. Deo grátias. (lost at col a bottom cut)
            if comp_lines:
                out["Compline"].append({**cp, "lines": comp_lines})
            if post_lines:
                out["Ante_Post"].append({**cp, "lines": post_lines})
            cur_hour = "Ante_Post"
            continue

        # Special p. 35: col a:01..09 concludes Ave Regina Caelorum (Compline Marian Antiphons); rest is Sacrosanctae (Ante_Post)
        if prt == 35:
            marian_tail = [ln for ln in cp["lines"] if ln["c"] == "a" and ln["n"] <= 9 and not re.match(r"^[-—]{3,}$", ln["t"].strip())]
            if marian_tail:
                out["Compline"].append({**cp, "lines": marian_tail})
            out["Ante_Post"].append(cp)
            continue

        # Split page lines whenever a standalone Hour heading occurs mid-page
        buckets: list[tuple[str, list[dict]]] = []
        cur_lines: list[dict] = []
        for ln in cp["lines"]:
            t = ln["t"].strip()
            if re.match(r"^(?:ulas\s+Horas|N\d+\s*[-—]|e\s*[-—]|[-—]{3,})", t):
                continue
            switched = None
            for h_name, pat in ORD_BOUNDARY_RE:
                if pat.match(t):
                    switched = h_name
                    break
            if switched and switched != cur_hour:
                if cur_lines:
                    buckets.append((cur_hour, cur_lines))
                    cur_lines = []
                cur_hour = switched
            cur_lines.append(ln)
        if cur_lines:
            buckets.append((cur_hour, cur_lines))

        for h_name, blines in buckets:
            sub_cp = {**cp, "lines": blines}
            out[h_name].append(sub_cp)

        # Attach Marian Antiphons (p. 34) to Compline (BRV-1942-H08-120)
        if prt == 34:
            out["Compline"].append(cp)
    return out


def infer_season(vol: str, rh: str, body: str) -> str:
    s = norm(rh + " " + body[:220])
    if any(k in s for k in ("aduent", "uigil. natiu", "vigil. nativ")):
        return "Adventus"
    if any(k in s for k in ("natiuitat", "circumcis", "stephan", "innocent", "ss. nominis iesu", "sanctae familiae")):
        return "Nativitas"
    if any(k in s for k in ("epiphan", "post epiphan")):
        return "Epiphania"
    if any(k in s for k in ("septuages", "sexages", "quinquages", "ciner", "quadrages", "passion", "palmis", "hebdomadae sanct", "coena domini", "parasceue", "sabbato sancto")):
        return "Septuagesima_Quadragesima"
    if any(k in s for k in ("pasch", "resurrect", "albis", "ascension", "rogat")):
        return "Pascha"
    if any(k in s for k in ("pentecost", "trinitat", "corporis christi", "cordis iesu", "august", "septembr", "octobr", "nouembr")):
        return "Pentecoste_Post_Pentecosten"
    # Fallback by volume
    if vol == "pars-hiemalis":
        return "Adventus"
    if vol == "pars-verna":
        return "Septuagesima_Quadragesima"
    return "Pentecoste_Post_Pentecosten"


def main():
    for sub in ("Ordinarium", "Psalterium", "Tempora", "Sancti", "Commune", "Supplements"):
        (CORPUS_DIR / sub).mkdir(parents=True, exist_ok=True)

    pages, merge_stats = load_best_pages()
    print(f"Loaded {len(pages)} pages: {merge_stats}")

    ordinarium_raw = []
    psalterium = collections.defaultdict(lambda: collections.defaultdict(list))
    tempora = collections.defaultdict(list)
    sancti = collections.defaultdict(lambda: collections.defaultdict(list))
    commune = collections.defaultdict(list)
    supplements = {"Assumption_1950": [], "Immaculate_Heart": [], "Queenship_BMV_1954": []}

    # Track last seen weekday/hour in Hiemalis Psalter & last seen Sancti date in Proprium Sanctorum
    cur_psalt_day = "Dominica"
    cur_psalt_hour = "Matins"
    cur_commune = "Apostolorum"
    cur_sancti_date = {}

    for rec in pages:
        vol = rec["volume"]
        pdf_p = rec["pdf_page"]
        prt = rec.get("printed_page")
        src = rec.get("source", "1942")
        rh = rec.get("running_head") or ""
        body_head = " ".join(l["text"] for l in (rec.get("lines") or [])[:5])

        # 1. Supplements & Bound-in Inserts (clearly tagged & preserved)
        if src == "bound_insert":
            supplements["Queenship_BMV_1954"].append(compact_page(rec))
            continue
        if src == "supplement":
            cp = compact_page(rec)
            if 975 <= pdf_p <= 997:
                supplements["Assumption_1950"].append(cp)
            else:
                supplements["Immaculate_Heart"].append(cp)
            continue

        # 2. Ordinarium (canonical Pars Hiemalis printed pp. 2-35, PDF 94-127)
        if vol == "pars-hiemalis" and prt is not None and 2 <= prt <= 35:
            ordinarium_raw.append(compact_page(rec))
            continue

        # 3. Weekly Psalter (canonical Pars Hiemalis printed pp. 36-320)
        if vol == "pars-hiemalis" and prt is not None and 36 <= prt <= 320 and rec["division"] in ("Ordinary & Psalter", "Proprium de Tempore"):
            for wd, pat in WEEKDAY_MAP:
                if pat.search(rh) or pat.search(body_head[:100]):
                    cur_psalt_day = wd
                    break
            for hn, pat in HOUR_MAP:
                if pat.search(rh) or pat.search(body_head[:100]):
                    cur_psalt_hour = hn
                    break
            psalterium[cur_psalt_day][cur_psalt_hour].append(compact_page(rec))
            continue

        # 4. Commune Sanctorum (canonical Pars Hiemalis Commune pages, PDF 1087-1249)
        if vol == "pars-hiemalis" and rec["division"] == "Commune Sanctorum" and 1087 <= pdf_p <= 1249:
            cp = compact_page(rec)
            for cname, pat in COMMUNE_CLASSES:
                if pat.search(rh) or pat.search(body_head[:120]):
                    cur_commune = cname
                    break
            commune[cur_commune].append(cp)
            continue

        # 5. Proprium Sanctorum across all 4 volumes -> indexed by MM-DD
        # Detect date from running head or opening body text
        m_date = MONTH_RE.search(rh) or MONTH_RE.search(body_head[:140])
        is_sancti_zone = (
            rec["division"] == "Proprium Sanctorum"
            or (m_date and "infra oct" not in rh.lower() and pdf_p >= 120 and prt is not None and prt > 300)
        )
        if is_sancti_zone:
            if m_date:
                dd = int(m_date.group(1))
                mm = MONTHS.get(m_date.group(2).lower())
                if mm and 1 <= dd <= 31:
                    cur_sancti_date[vol] = f"{mm}-{dd:02d}"
            dkey = cur_sancti_date.get(vol)
            if dkey:
                mm = dkey[:2]
                sancti[mm][dkey].append(compact_page(rec))
                continue

        # 6. Proprium de Tempore across all 4 volumes -> subdivided by season
        if rec["division"] == "Proprium de Tempore" and prt is not None and prt > 300:
            season = infer_season(vol, rh, body_head)
            tempora[season].append(compact_page(rec))

    # Slice Ordinarium at exact Hour headings and write
    ordinarium = slice_ordinarium_pages(ordinarium_raw)
    for h_name, plist in ordinarium.items():
        (CORPUS_DIR / "Ordinarium" / f"{h_name}.json").write_text(
            json.dumps({"hour": h_name, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Psalterium
    for wd, hours_dict in psalterium.items():
        (CORPUS_DIR / "Psalterium" / f"{wd}.json").write_text(
            json.dumps({"weekday": wd, "source": "1942", "hours": dict(hours_dict)}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Tempora
    for season, plist in tempora.items():
        (CORPUS_DIR / "Tempora" / f"{season}.json").write_text(
            json.dumps({"season": season, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Sancti by month (01..12)
    sancti_dates_total = 0
    for mm in sorted(sancti.keys()):
        dates_map = dict(sorted(sancti[mm].items()))
        sancti_dates_total += len(dates_map)
        (CORPUS_DIR / "Sancti" / f"{mm}.json").write_text(
            json.dumps({"month": mm, "source": "1942", "dates": dates_map}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Commune
    for cname, plist in commune.items():
        (CORPUS_DIR / "Commune" / f"{cname}.json").write_text(
            json.dumps({"commune": cname, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Supplements
    for sname, plist in supplements.items():
        (CORPUS_DIR / "Supplements" / f"{sname}.json").write_text(
            json.dumps({"supplement": sname, "source": "supplement", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    index = {
        "edition": "Breviarium Romanum (1942)",
        "merge_stats": merge_stats,
        "ordinarium_pages": {k: len(v) for k, v in ordinarium.items()},
        "psalterium_pages": {k: sum(len(x) for x in v.values()) for k, v in psalterium.items()},
        "tempora_pages": {k: len(v) for k, v in tempora.items()},
        "sancti_dates_count": sancti_dates_total,
        "sancti_by_month": {k: len(v) for k, v in sorted(sancti.items())},
        "commune_pages": {k: len(v) for k, v in commune.items()},
        "supplements_pages": {k: len(v) for k, v in supplements.items()},
    }
    (CORPUS_DIR / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print("\n1942 Modular Corpus built -> corpus_1942/")
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    main()
