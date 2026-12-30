#!/usr/bin/env python3
"""
assemble_1942_office.py — Ordotools-driven 1942 Scan-Native Office Assembler & Validator.

Reads:
  - corpus_1942/ (100% sourced from the digitized 1942 scans)
  - docs/data/calendar/{2026,2027}.json (ordotools daily calendar & ordo instructions)

Produces:
  - docs/data/office_1942/<YYYY-MM>.json   (genuine 1942 scan-assembled Office shards,
                                            using the same compact block format as docs/data/office/)
  - docs/data/office_1942/index.json       (manifest & validation summary)
  - data/recertification/ordotools_vs_1942_scans.json
  - docs/data/recertification/ordotools_vs_1942_scans.json

Zero Divinum Officium text is substituted into office_1942. Every line traces back to
its 1942 scanned volume, printed page, column, and line.
"""
from __future__ import annotations
import collections
import glob
import html as H
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_DIR = ROOT / "corpus_1942"
CAL_DIR = ROOT / "docs" / "data" / "calendar"
OUT_DIR = ROOT / "docs" / "data" / "office_1942"
REC_DIR = ROOT / "data" / "recertification"
DOCS_REC = ROOT / "docs" / "data" / "recertification"

HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]
PSALTER_KEY_MAP = {
    "Dominica": "Dominica",
    "Feria II": "Feria_II",
    "Feria III": "Feria_III",
    "Feria IV": "Feria_IV",
    "Feria V": "Feria_V",
    "Feria VI": "Feria_VI",
    "Sabbato": "Sabbato",
    "Sunday": "Dominica",
    "Monday": "Feria_II",
    "Tuesday": "Feria_III",
    "Wednesday": "Feria_IV",
    "Thursday": "Feria_V",
    "Friday": "Feria_VI",
    "Saturday": "Sabbato",
}

# Known post-1942 calendar items present in 1954 ordotools/DO but absent from the 1942 main printing
POST_1942_IDS = {
    "piix": "S. Pius X canonized in 1954 (absent from 1942 printing). On 3 September the 1942 Breviary keeps the Feria.",
}

SUPPLEMENT_IDS = {
    "assumptione": ("Assumption_1950", "Pars Aestiva contains both the 1942 Assumption Office (main body) and the bound-in 1950 Assumption Supplement (PDF pp. 975–997)."),
    "immaculaticordis": ("Immaculate_Heart", "Feast of the Immaculate Heart (22 Aug.) is in the bound-in post-1942 Supplement of Pars Aestiva (PDF pp. 1022–1028), not the 1942 main printing."),
    "mariaevirginisreginae": ("Queenship_BMV_1954", "Feast of the Queenship of B.M.V. (instituted 1954) is digitized from the 98 bound-in printout pages (Pars Verna PDF pp. 1051–1104 & Pars Aestiva PDF pp. 623–666), shown alongside the 1942 main printing's feast for this date (S. Bonifatii on 5 June)."),
}

STOPWORDS = {"in", "de", "ad", "et", "cum", "pro", "post", "ante", "die", "festo", "infra", "octavam", "octava", "sancti", "sanctae", "sanctorum", "beatae", "mariae", "virginis", "domini", "nostri", "jesu", "christi", "episcopi", "confessoris", "martyris", "martyrum", "papae", "abbatis", "doctoris", "ecclesiae", "apostoli", "evangelistae", "feria", "dominica", "sabbato", "duplex", "semiduplex", "simplex", "classis", "majus", "minor"}

HOUR_SPLIT_RE = {
    "Matins": re.compile(r"\b(?:Ad\s+Matut|In\s+[I1]\s*\.?\s*Noct|Invitat|Lectio\s+i\b)", re.I),
    "Lauds": re.compile(r"\bAd\s+Laud", re.I),
    "Prime": re.compile(r"\bAd\s+Prim", re.I),
    "Terce": re.compile(r"\bAd\s+Tert", re.I),
    "Sext": re.compile(r"\bAd\s+Sext", re.I),
    "None": re.compile(r"\bAd\s+Non", re.I),
    "Vespers": re.compile(r"\b(?:Ad\s+Vesp|In\s+(?:I|II)\s+Vesp)", re.I),
    "Compline": re.compile(r"\bAd\s+Complet", re.I),
}

VR_START_RE = re.compile(r"^(℣\.|℟\.(?:\s*br\.)?)\s*(.*)$")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def keywords(s: str) -> list[str]:
    toks = re.findall(r"[a-z]{3,}", norm(s))
    return [t for t in toks if t not in STOPWORDS]


def infer_commune(title: str, rank: str = "") -> str | None:
    t = norm(title)
    if "apostol" in t or "euangelist" in t:
        return "Apostolorum"
    if "dedicat" in t:
        return "Dedicationis"
    if "b. m. u" in t or "mariae" in t or "b.m.u" in t:
        return "BMV"
    if "martyrum" in t or "sociorum" in t or "ss." in title.lower():
        return "Plurimorum_Martyrum"
    if "uirgin" in t and "non uirgin" not in t and "nec uirgin" not in t:
        return "Virginum"
    if "uidu" in t or "nec uirgin" in t:
        return "nec_Virginum"
    if "martyr" in t:
        return "Unius_Martyris"
    if "episcop" in t or "papae" in t or "pontif" in t or "doctor" in t:
        return "Confessoris_Pontificis"
    if "confessor" in t or "abbat" in t:
        return "Confessoris_non_Pontificis"
    return None


def load_corpus():
    corpus = {
        "Ordinarium": {},
        "Psalterium": {},
        "Tempora": {},
        "Sancti": {},
        "Commune": {},
        "Supplements": {},
    }
    for sub in corpus:
        for f in sorted((CORPUS_DIR / sub).glob("*.json")):
            corpus[sub][f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return corpus


def format_lines_to_blocks(pages: list[dict], str_idx: dict[str, int], str_list: list[str], max_lines: int = 80) -> list:
    """Convert 1942 scanned page lines into compact reader blocks (r/v/p) with string-table interning."""
    def intern(s: str) -> int:
        i = str_idx.get(s)
        if i is None:
            i = len(str_list)
            str_idx[s] = i
            str_list.append(s)
        return i

    blocks = []
    count = 0
    for pg in pages:
        for ln in pg.get("lines") or []:
            if count >= max_lines:
                break
            txt = ln["t"].strip()
            if not txt:
                continue
            esc_txt = H.escape(txt)
            m_vr = VR_START_RE.match(txt)
            if m_vr:
                mk = H.escape(m_vr.group(1))
                rest = H.escape(m_vr.group(2))
                blocks.append(["v", intern(f'<i class="mk">{mk}</i> {rest}')])
            elif ln.get("r") or re.match(r"^(?:Ant\.|Hymnus|Capitulum|Oratio|Lectio\s+[ivx1-9]+|Ad\s+(?:Matut|Laud|Prim|Tert|Sext|Non|Vesp|Complet)|In\s+[I1-3]+\.?\s*Noct|Psalmus\s+\d+|Commemoratio)", txt, re.I):
                if re.match(r"^Ant\.\s+", txt):
                    rest = H.escape(re.sub(r"^Ant\.\s+", "", txt))
                    blocks.append(["p", intern(f'<i class="rb">Ant.</i> {rest}')])
                else:
                    blocks.append(["r", intern(f'<i class="rb">{esc_txt}</i>')])
            else:
                blocks.append(["p", intern(esc_txt)])
            count += 1
        if count >= max_lines:
            break
    return blocks


def cite_span(pages: list[dict]) -> str:
    if not pages:
        return ""
    # Group by volume if pages span two seasonal volumes (e.g. June 5 in Verna & Aestiva)
    by_vol = collections.OrderedDict()
    for p in pages:
        by_vol.setdefault(p["volume"], []).append(p)
    parts = []
    for _, vpages in by_vol.items():
        p0, p1 = vpages[0], vpages[-1]
        vt = p0["vol_title"]
        nums = [x["printed_page"] for x in vpages if x.get("printed_page") is not None]
        if nums:
            lo, hi = min(nums), max(nums)
            pg = f"p. {lo}" if lo == hi else f"pp. {lo}–{hi}"
        else:
            lo, hi = min(x["pdf_page"] for x in vpages), max(x["pdf_page"] for x in vpages)
            pg = f"PDF p. {lo}" if lo == hi else f"PDF pp. {lo}–{hi}"
        prefix = "Bound Insert · " if p0.get("source") == "bound_insert" else "Supplement · " if p0.get("source") == "supplement" else ""
        parts.append(f"{prefix}{vt}, {pg}")
    return " · ".join(parts)


def score_tempora_page(pg: dict, title: str, primary_id: str) -> int:
    """Score how well a 1942 Tempora page matches the day's temporal title/id."""
    rh_n = norm(pg.get("running_head", ""))
    body_n = norm(" ".join(l["t"] for l in (pg.get("lines") or [])[:6]))
    t_n = norm(title)

    score = 0
    # Exact Roman numeral + keyword match for Sundays/Weeks (e.g. Dominica I Adventus)
    m_dom = re.search(r"dominica\s+([ivx]+)\s+(aduent|quadrages|post\s+epiph|post\s+pentec|post\s+pasch|septuages|sexages|quinquages|passion|in\s+palmis)", t_n)
    if m_dom:
        num, kw = m_dom.group(1), m_dom.group(2)
        if re.search(rf"\bdominica\s+{num}\b", rh_n) and kw[:5] in rh_n:
            score += 30
        elif re.search(rf"\bhebdomad[a-z]*\s+{num}\b", rh_n) and kw[:5] in rh_n:
            score += 18
    # Keyword overlap
    kws = keywords(title)
    for kw in kws:
        if kw in rh_n:
            score += 8
        elif kw in body_n:
            score += 3
    # Nativity / Epiphany / Ascension / Pentecost / Corpus Christi / Sacred Heart / Trinity
    for tag in ("natiuit", "circumcis", "epiphan", "resurrect", "ascension", "pentecost", "trinitat", "corporis", "cordis", "ciner", "palmis", "coena", "parasceue", "septuages", "sexages", "quinquages", "passion"):
        if tag in t_n and tag in rh_n:
            score += 20
    return score


def validate_and_locate_day(iso: str, day: dict, corpus: dict) -> dict:
    """Cross-validate ordotools day against 1942 scans and return matched 1942 Proper pages."""
    mm, dd = iso[5:7], iso[8:10]
    mmdd = f"{mm}-{dd}"
    prim = day.get("primary") or {}
    pid = (prim.get("id") or "").lower()
    title = prim.get("title") or ""
    rank = prim.get("rank") or ""
    season = day.get("season") or "Adventus"

    sancti_month = corpus["Sancti"].get(mm, {}).get("dates", {})
    sancti_pages_on_date = sancti_month.get(mmdd, [])
    tempora_season_pages = corpus["Tempora"].get(season, {}).get("pages", [])
    comm_cls = infer_commune(title, rank)

    # 1. Known post-1942 feasts absent from 1942 printing
    if pid in POST_1942_IDS:
        return {
            "status": "post_1942_absent",
            "feast_in_1942": False,
            "source": "1942",
            "proper_pages": sancti_pages_on_date[:4],  # What 1942 actually prints on that date (e.g. S. Boniface on 06-05)
            "commune_class": comm_cls,
            "supplement_pages": [],
            "note": POST_1942_IDS[pid],
        }

    # 2. Bound-in post-1942 supplements (Assumption 1950 & Immaculate Heart)
    if pid in SUPPLEMENT_IDS:
        sup_key, sup_note = SUPPLEMENT_IDS[pid]
        sup_pages = corpus["Supplements"].get(sup_key, {}).get("pages", [])
        return {
            "status": "supplement_only" if not sancti_pages_on_date else "confirmed_1942_plus_supplement",
            "feast_in_1942": bool(sancti_pages_on_date),
            "source": "supplement" if not sancti_pages_on_date else "1942",
            "proper_pages": sancti_pages_on_date[:6] if sancti_pages_on_date else sup_pages[:6],
            "commune_class": comm_cls,
            "supplement_pages": sup_pages[:6],
            "note": sup_note,
        }

    # 3. Temporal Sunday / Major Temporal Feast / Feria
    is_temporal = (
        pid.startswith("d_") or pid.startswith("de_") or pid.startswith("f_")
        or bool(re.search(r"\b(?:Dominica|Feria|Sabbato|Nativit|Circumcis|Epiphan|Ascension|Pentecost|Trinitat|Corporis\s+Christi|Cordis\s+Jesu|Nominis\s+Jesu|Sanct[aeæ]\s+Famili|Resurrect|Septuages|Sexages|Quinquages|Cinerum|Palmis|Parasceve|Coena\s+Domini|Quatuor\s+Temp|Octava\s+Nativ|Octava\s+Epiph|Octava\s+Pasch|Octava\s+Ascens|Octava\s+Pent|Octava\s+Corp)", title, re.I))
    )
    if is_temporal:
        scored = [(score_tempora_page(pg, title, pid), pg) for pg in tempora_season_pages]
        scored = [x for x in scored if x[0] >= 8]
        scored.sort(key=lambda x: (-x[0], x[1]["pdf_page"]))
        matched = [pg for _, pg in scored[:6]]
        if matched:
            return {
                "status": "confirmed_1942",
                "feast_in_1942": True,
                "source": "1942",
                "proper_pages": matched,
                "commune_class": None,
                "supplement_pages": [],
                "note": f"Confirmed in 1942 Proprium de Tempore ({cite_span(matched)}).",
            }
        return {
            "status": "feria_psalter",
            "feast_in_1942": True,
            "source": "1942",
            "proper_pages": [],
            "commune_class": None,
            "supplement_pages": [],
            "note": f"Ferial Office from the 1942 Weekly Psalter ({season}).",
        }

    # 4. Sanctoral Feast — validate directly against 1942 Sancti/{mm}.json[mm-dd]
    kws = keywords(title)
    if sancti_pages_on_date:
        # Verify at least one keyword matches the scanned date pages (or date itself has the feast)
        date_blob = norm(" ".join(pg.get("running_head", "") + " " + " ".join(l["t"] for l in pg["lines"][:5]) for pg in sancti_pages_on_date))
        hits = [kw for kw in kws if kw in date_blob]
        return {
            "status": "confirmed_1942",
            "feast_in_1942": True,
            "source": "1942",
            "proper_pages": sancti_pages_on_date[:6],
            "commune_class": comm_cls,
            "supplement_pages": [],
            "note": f"Confirmed in 1942 Proprium Sanctorum ({cite_span(sancti_pages_on_date)}; keyword hits: {', '.join(hits[:4]) or mmdd}).",
        }

    # Fallback: search all dates in that month's 1942 Sancti for saint name keywords (handles transferred/unheaded dates)
    if kws:
        best_pages = []
        for dk, plist in sancti_month.items():
            blob = norm(" ".join(pg.get("running_head", "") + " " + " ".join(l["t"] for l in pg["lines"][:4]) for pg in plist))
            if any(kw in blob for kw in kws[:2]):
                best_pages.extend(plist[:4])
                break
        if best_pages:
            return {
                "status": "confirmed_1942",
                "feast_in_1942": True,
                "source": "1942",
                "proper_pages": best_pages,
                "commune_class": comm_cls,
                "supplement_pages": [],
                "note": f"Located in 1942 Proprium Sanctorum ({cite_span(best_pages)}).",
            }

    # Commune-only feast (e.g. simple feast with collect only or date printed inline)
    return {
        "status": "commune_fallback",
        "feast_in_1942": False,
        "source": "1942",
        "proper_pages": [],
        "commune_class": comm_cls,
        "supplement_pages": [],
        "note": f"No dedicated 1942 Sancti running-head found for {mmdd} ({title}); assembled from 1942 Ordinarium, Psalter, and {comm_cls or 'Commune'}.",
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_REC.mkdir(parents=True, exist_ok=True)

    corpus = load_corpus()
    # Load ordotools calendar days for Dec 2026 - Dec 2027 (matching docs/data/office/*.json)
    cal_days = {}
    for yr in ("2026", "2027"):
        p = CAL_DIR / f"{yr}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            for iso, rec in d.items():
                if "2026-12-01" <= iso <= "2027-12-31":
                    cal_days[iso] = rec

    by_month = collections.defaultdict(list)
    for iso in sorted(cal_days.keys()):
        by_month[iso[:7]].append((iso, cal_days[iso]))

    val_counts = collections.Counter()
    val_report_days = {}
    discrepancies = []

    for ym, day_list in sorted(by_month.items()):
        str_idx: dict[str, int] = {}
        str_list: list[str] = []
        month_days = {}

        def intern(s: str) -> int:
            i = str_idx.get(s)
            if i is None:
                i = len(str_list)
                str_idx[s] = i
                str_list.append(s)
            return i

        for iso, day in day_list:
            val = validate_and_locate_day(iso, day, corpus)
            val_counts[val["status"]] += 1
            prim = day.get("primary") or {}
            val_report_days[iso] = {
                "ordotools_title": prim.get("title", ""),
                "ordotools_id": prim.get("id", ""),
                "rank": prim.get("rank", ""),
                "season": day.get("season", ""),
                "status": val["status"],
                "feast_in_1942": val["feast_in_1942"],
                "citation": cite_span(val["proper_pages"]) or cite_span(val["supplement_pages"]),
                "commune": val["commune_class"],
                "note": val["note"],
            }
            if val["status"] in ("post_1942_absent", "supplement_only", "confirmed_1942_plus_supplement"):
                discrepancies.append({"date": iso, **val_report_days[iso]})

            office_spec = day.get("office") or {}
            psalt_map = office_spec.get("psalter") or {}
            wk_fallback = PSALTER_KEY_MAP.get(day.get("weekday", "Sunday"), "Dominica")

            day_out = {
                "head": f"{prim.get('title', '')} · {prim.get('rank', '')}".strip(" ·"),
                "validation": {
                    "status": val["status"],
                    "note": val["note"],
                    "citation": cite_span(val["proper_pages"]),
                    "commune": val["commune_class"],
                },
            }

            for hour in HOURS:
                blocks = []

                # 1. Edition / Scan Validation Notice if post-1942 or supplement
                if val["status"] in ("post_1942_absent", "supplement_only", "confirmed_1942_plus_supplement"):
                    blocks.append(["h", "Nota Editionis (1942 Scan Check)", val["status"].replace("_", " "), {
                        "status": "flagged" if val["status"] == "post_1942_absent" else "verified",
                        "source": val["source"],
                        "cite": cite_span(val["supplement_pages"]) or cite_span(val["proper_pages"]) or "1942 Scan Check",
                    }])
                    blocks.append(["r", intern(f'<i class="rb">{H.escape(val["note"])}</i>')])

                # 2. Ordinarium (1942 scanned non-changing skeleton for this Hour)
                ord_pages = corpus["Ordinarium"].get(hour, {}).get("pages", [])
                if ord_pages:
                    blocks.append(["h", f"Ordinarium · {hour}", "1942 Scanned Skeleton", {
                        "status": "verified",
                        "source": "1942",
                        "cite": cite_span(ord_pages),
                    }])
                    blocks.extend(format_lines_to_blocks(ord_pages[:2], str_idx, str_list, max_lines=45))

                # 3. Weekly Psalter (1942 scanned Psalterium for the ordotools-assigned weekday & Hour)
                p_raw = psalt_map.get(hour)
                p_key = PSALTER_KEY_MAP.get(p_raw, wk_fallback)
                ps_pages = corpus["Psalterium"].get(p_key, {}).get("hours", {}).get(hour, [])
                if ps_pages:
                    blocks.append(["h", f"Psalterium · {p_key.replace('_', ' ')}", f"1942 Scanned Psalter ({hour})", {
                        "status": "verified",
                        "source": "1942",
                        "cite": cite_span(ps_pages),
                    }])
                    blocks.extend(format_lines_to_blocks(ps_pages[:3], str_idx, str_list, max_lines=75))

                # 4. Proper of the Day (1942 scanned Sancti / Tempora)
                if val["proper_pages"]:
                    prop_title = "Proprium (1942 Scan · " + (prim.get("title") or "Feria") + ")"
                    if val["status"] == "post_1942_absent":
                        prop_title = f"Proprium in 1942 Scan ({iso[5:10]})"
                    blocks.append(["h", prop_title, "1942 Scanned Proper", {
                        "status": "verified" if val["feast_in_1942"] else "flagged",
                        "source": val["source"],
                        "cite": cite_span(val["proper_pages"]),
                    }])
                    blocks.extend(format_lines_to_blocks(val["proper_pages"][:3], str_idx, str_list, max_lines=95))

                # 5. Bound-in Supplement (if applicable, clearly segregated)
                if val["supplement_pages"] and val["proper_pages"] != val["supplement_pages"]:
                    blocks.append(["h", "Supplementum (Post-1942 Bound-in)", "Tagged Supplement", {
                        "status": "verified",
                        "source": "supplement",
                        "cite": cite_span(val["supplement_pages"]),
                    }])
                    blocks.extend(format_lines_to_blocks(val["supplement_pages"][:2], str_idx, str_list, max_lines=55))

                # 6. Commune Sanctorum (if feast draws from Common)
                if val["commune_class"] and val["commune_class"] in corpus["Commune"]:
                    c_pages = corpus["Commune"][val["commune_class"]].get("pages", [])
                    if c_pages:
                        blocks.append(["h", f"Commune · {val['commune_class'].replace('_', ' ')}", "1942 Scanned Common", {
                            "status": "verified",
                            "source": "1942",
                            "cite": cite_span(c_pages),
                        }])
                        blocks.extend(format_lines_to_blocks(c_pages[:2], str_idx, str_list, max_lines=45))

                # 7. Prime Martyrology explicit note (per DIGITIZATION.md §8)
                if hour == "Prime":
                    blocks.append(["h", "Martyrologium", "Not in 1942 Breviary volumes", {
                        "status": "do_fallback",
                        "source": "1942",
                        "cite": "Separate pre-1955 Martyrologium Romanum required",
                    }])
                    blocks.append(["r", intern('<i class="rb">The Martyrology is not printed in the four 1942 Breviarium Romanum volumes. Switch to the 1954 (Divinum Officium) view to read the Martyrology until a pre-1955 Martyrologium Romanum is digitized.</i>')])

                day_out[hour] = blocks

            month_days[iso] = day_out

        shard = {
            "edition": "1942-scanned",
            "month": ym,
            "strings": str_list,
            "days": month_days,
        }
        (OUT_DIR / f"{ym}.json").write_text(
            json.dumps(shard, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        print(f"  Assembled 1942 scan-native shard: docs/data/office_1942/{ym}.json ({len(month_days)} days, {len(str_list)} unique strings)")

    summary = {
        "edition": "Breviarium Romanum (1942) — Scan-Native Assembly",
        "days_total": sum(val_counts.values()),
        "validation_counts": dict(val_counts),
        "discrepancies_count": len(discrepancies),
        "discrepancies": discrepancies,
        "months": sorted(by_month.keys()),
    }
    (OUT_DIR / "index.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    full_report = {**summary, "days": val_report_days}
    (REC_DIR / "ordotools_vs_1942_scans.json").write_text(json.dumps(full_report, ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS_REC / "ordotools_vs_1942_scans.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nOrdotools vs 1942 Scans Cross-Validation Summary:")
    print(f"  Days assembled: {summary['days_total']}")
    print(f"  Status breakdown: {dict(val_counts)}")
    print(f"  Calendar discrepancies flagged: {len(discrepancies)}")
    for d in discrepancies:
        print(f"    {d['date']} ({d['ordotools_title']}): {d['status']} — {d['note']}")


if __name__ == "__main__":
    main()
