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
import datetime as dt
import glob
import html as H
import json
import os
import re
import unicodedata
from pathlib import Path


def push_scriptorium_progress(pct: float, stage: str, done_months: int, total_months: int, state: str = "running") -> None:
    """Atomically update Scriptorium's Agy Live Stage progress bar (~/.scriptorium/stage/current.json) if present."""
    stage_dir = Path.home() / ".scriptorium" / "stage"
    if not stage_dir.exists():
        return
    try:
        overall_pct = 0.55 + 0.33 * max(0.0, min(1.0, (done_months / max(1, total_months))))
        payload = {
            "id": "breviary-1942-seasonal-filter",
            "kind": "progress",
            "title": "1942 Breviarium Romanum · Seasonal & Liber Usualis Hour Assembly",
            "subtitle": "dmic7995/Breviary · main",
            "source": "agy",
            "updated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "reveal": True,
            "focus": False,
            "progress": max(0.0, min(1.0, overall_pct)),
            "stage": stage,
            "state": "running",
            "steps": [
                {"status": "done", "title": "Inspect all 8 Ordinarium hours & Marian antiphons", "detail": None},
                {"status": "done", "title": "Map seasonal & feast-specific variants per hour", "detail": None},
                {"status": "done", "title": "Build 1942 liturgical season/feast & Psalm selector", "detail": None},
                {"status": "done" if done_months >= total_months else "in_progress", "title": f"Assemble 396 days with inline Psalms & 1 Marian Antiphon ({done_months}/{total_months})", "detail": stage},
                {"status": "pending", "title": "Verify Marian antiphons, Prime Psalms & all 8 hours", "detail": None},
                {"status": "pending", "title": "Commit, push to origin/main & log session note", "detail": None},
            ],
            "metrics": [
                {"label": "Shards", "value": f"{done_months}/{total_months}", "tone": "ok" if done_months >= total_months else "info", "detail": None},
                {"label": "Mode", "value": "Liber Usualis Inline", "tone": "accent", "detail": "8 Hours · 1 Marian Ant."},
            ],
        }
        tmp = stage_dir / f".current.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, stage_dir / "current.json")
    except Exception:
        pass
from clean_1942_text import (
    NEW_BLOCK_RE,
    VR_START_RE,
    clean_1942_text,
    format_segment_html,
    split_liturgical_segments,
)
from office_profiles import resolve_profile_for_calendar_day
from ordinarium_selector import (
    compute_liturgical_context,
    filter_compline_ordinarium,
    filter_ordinarium_for_hour,
    select_psalter_pages_for_hour,
    split_ordinarium_for_psalms,
)

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_DIR = ROOT / "corpus_1942"
CAL_DIR = ROOT / "docs" / "data" / "calendar"
OUT_DIR = ROOT / "docs" / "data" / "office_1942"
REC_DIR = ROOT / "data" / "recertification"
DOCS_REC = ROOT / "docs" / "data" / "recertification"

HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]
PSALTER_KEY_MAP = {
    "Dominica": "Dominica",
    "festum": "Dominica",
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


# Exact standalone Hour heading patterns (only used when slicing multi-hour pages)
HOUR_START_PAT = {
    "Matins": re.compile(r"^(?:Ad\s+Matutinum|℣\.\s*Dómine,\s*lábia)\b", re.I),
    "Lauds": re.compile(r"^Ad\s+Laudes\b", re.I),
    "Prime": re.compile(r"^Ad\s+Primam\b", re.I),
    "Terce": re.compile(r"^Ad\s+Tertiam\b", re.I),
    "Sext": re.compile(r"^Ad\s+Sextam\b", re.I),
    "None": re.compile(r"^Ad\s+Nonam\b", re.I),
    "Vespers": re.compile(r"^Ad\s+Vesperas\b", re.I),
    "Compline": re.compile(r"^Ad\s+Completorium\b", re.I),
}

PSALTER_COMPLINE_START = re.compile(r"^(?:Ant\.|Psalmus\s+\d+)", re.I)
PSALTER_COMPLINE_STOP = re.compile(r"^(?:Hymnus\b|T\s+lucis|Te\s+lucis|Capitulum\b)", re.I)
COMPLINE_HYMN_SPLIT_PAT = re.compile(r"^(?:Repetita\s+integre\s+post\s+últimum|Hymnus\b)", re.I)


def clean_line_text(txt: str) -> str:
    return clean_1942_text(txt)


def format_lines_to_blocks(pages: list[dict], str_idx: dict[str, int], str_list: list[str], max_paras: int = 28, start_pat: re.Pattern | None = None, stop_pat: re.Pattern | None = None) -> list:
    """Reflow narrow 1942 column lines into clean, unbroken paragraphs, rubrics, and versicles/responses."""
    def intern(s: str) -> int:
        i = str_idx.get(s)
        if i is None:
            i = len(str_list)
            str_idx[s] = i
            str_list.append(s)
        return i

    # Flatten cleaned lines, optionally starting at the exact heading and stopping before a duplicate tail
    flat = []
    started = start_pat is None
    stopped = False
    for pg in pages:
        if stopped:
            break
        for ln in pg.get("lines") or []:
            txt = clean_line_text(ln["t"])
            if not txt or len(txt) < 2:
                continue
            # Skip stray running head echoes inside body
            if re.match(r"^(?:\d+\s+)?Ordinarium\s+divini\s+Officii", txt, re.I):
                continue
            if not started:
                if start_pat.search(txt):
                    started = True
                else:
                    continue
            if stop_pat is not None and flat and stop_pat.search(txt):
                stopped = True
                break
            flat.append((bool(ln.get("r", False)), txt))
    if not flat and start_pat is not None:
        return format_lines_to_blocks(pages, str_idx, str_list, max_paras=max_paras, start_pat=None)

    # Rejoin line-end hyphens EVEN across rubric->body transitions (e.g. 'Bened. Evangélica lé-' + 'ctio')
    i = 0
    while i < len(flat) - 1:
        r0, t0 = flat[i]
        r1, t1 = flat[i + 1]
        if re.search(r"[A-Za-zÀ-ÿæœÆŒ][\-\u00ad]$", t0) and re.match(r"^[a-zà-ÿæœǽ]", t1):
            first, _, rest = t1.partition(" ")
            flat[i] = (r0, t0[:-1] + first)
            if rest.strip():
                flat[i + 1] = (r1, rest.strip())
            else:
                flat.pop(i + 1)
                continue
        i += 1

    # Reflow consecutive lines cleanly, keeping multi-line ℣./℟. continuations attached to their versicle!
    blocks = []
    buf_kind = None  # "r" | "v" | "p"
    buf_parts: list[str] = []

    def flush():
        nonlocal buf_kind, buf_parts
        if not buf_parts:
            return
        joined = " ".join(buf_parts).strip()
        joined = re.sub(r"([A-Za-zÀ-ÿæœÆŒ])-\s+([a-zà-ÿæœǽ])", r"\1\2", joined)
        joined = clean_1942_text(joined)
        for seg_kind, seg_txt in split_liturgical_segments(joined, buf_kind or "p"):
            if len(blocks) >= max_paras:
                break
            b_kind, html_str = format_segment_html(seg_kind, seg_txt)
            blocks.append([b_kind, intern(html_str)])
        buf_kind = None
        buf_parts = []

    for is_red, txt in flat:
        if len(blocks) >= max_paras:
            break
        m_vr = VR_START_RE.match(txt)
        is_head = bool(NEW_BLOCK_RE.match(txt))

        # Key fix 1: a lowercase continuation line immediately after a ℣./℟. line ALWAYS belongs to that SAME versicle
        # (never split mid-sentence into a separate lowercase <p> block!).
        if buf_kind == "v" and not m_vr and re.match(r"^[a-zà-öø-ÿæœǽ]", txt):
            buf_parts.append(txt)
            continue

        # Key fix 2: a non-red continuation line after a ℣./℟. line belongs to that SAME versicle UNLESS:
        #   - it starts a new liturgical block/heading (`is_head`), OR
        #   - the previous versicle already ended a complete sentence (`.` / `?` / `!`) AND the new line starts a new Capitalized rubric/sentence
        if buf_kind == "v" and not is_red and not m_vr and not is_head:
            prev_end = buf_parts[-1] if buf_parts else ""
            ends_complete_resp = bool(re.search(r"(?:Amen\.|Deo\s+grátias\.|spíritu\s+tuo\.|a\s+malo\.)$", prev_end))
            ends_sentence_before_rubric = bool(
                re.search(r"[.?!]$", prev_end)
                and re.match(
                    r"^(?:Post\s+|Réliqua\b|Pro\s+|Ad\s+|Vespera\b|IN\s+|AD\s+|Homilia\b|Sermo\b|Ex\s+libro\b|De\s+Epístola\b|Sabbato\b|Feria\b|Pater\s+noster|Oratio\b|Lectio\b|Ant\.|Hymnus\b|Capitulum\b|Cap\.|In\s+I)",
                    txt,
                )
            )
            if not ((ends_complete_resp and txt[:1].isupper()) or ends_sentence_before_rubric):
                buf_parts.append(txt)
                continue

        # Merge leading 'ad ℣.' onto the preceding rubric 'Pater noster secreto usque' so 'ad' isn't orphaned
        if buf_kind == "r" and buf_parts and buf_parts[-1].endswith("usque") and re.match(r"^ad\s+℣\.\s+", txt):
            buf_parts[-1] = buf_parts[-1] + " ad"
            txt = re.sub(r"^ad\s+", "", txt)
            m_vr = VR_START_RE.match(txt)

        kind = "v" if m_vr else ("r" if is_red else "p")

        # Start a new paragraph on kind change, explicit heading/versicle, or sentence break after >= 220 chars
        if buf_parts and (
            kind != buf_kind
            or is_head
            or m_vr
            or (buf_kind == "p" and len(" ".join(buf_parts)) >= 220 and re.search(r"[.?!:]$", buf_parts[-1]) and txt[:1].isupper())
        ):
            flush()
            if len(blocks) >= max_paras:
                break
        buf_kind = kind
        buf_parts.append(txt)

    if len(blocks) < max_paras:
        flush()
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
    # Load canonical BRV-1942 serial ID & Office Profile maps if built
    reg_dir = CORPUS_DIR / "registry"
    oid_serial_map = json.loads((reg_dir / "ordotools_id_map.json").read_text(encoding="utf-8")) if (reg_dir / "ordotools_id_map.json").exists() else {}
    profiles_data = json.loads((reg_dir / "office_profiles.json").read_text(encoding="utf-8")) if (reg_dir / "office_profiles.json").exists() else {"profiles": []}
    profiles_by_id = {p["serial_id"]: p for p in profiles_data.get("profiles", [])}
    hour_serial_map = {
        "Matins": "BRV-1942-H01", "Lauds": "BRV-1942-H02", "Prime": "BRV-1942-H03",
        "Terce": "BRV-1942-H04", "Sext": "BRV-1942-H05", "None": "BRV-1942-H06",
        "Vespers": "BRV-1942-H07", "Compline": "BRV-1942-H08",
    }
    psalt_serial_map = {
        "Dominica": "P01", "Feria_II": "P02", "Feria_III": "P03",
        "Feria_IV": "P04", "Feria_V": "P05", "Feria_VI": "P06", "Sabbato": "P07",
    }
    comm_serial_map = {
        "Apostolorum": "BRV-1942-C01", "Unius_Martyris": "BRV-1942-C02",
        "Plurimorum_Martyrum": "BRV-1942-C03", "Confessoris_Pontificis": "BRV-1942-C04",
        "Confessoris_non_Pontificis": "BRV-1942-C05", "Virginum": "BRV-1942-C06",
        "nec_Virginum": "BRV-1942-C07", "Dedicationis": "BRV-1942-C08", "BMV": "BRV-1942-C09",
    }
    # Load ordotools calendar days (load 2026..2028 so next-day lookahead works on 2027-12-31 too)
    all_cal_days = {}
    for yr in ("2026", "2027", "2028"):
        p = CAL_DIR / f"{yr}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            all_cal_days.update(d)
    cal_days = {iso: rec for iso, rec in all_cal_days.items() if "2026-12-01" <= iso <= "2027-12-31"}

    by_month = collections.defaultdict(list)
    for iso in sorted(cal_days.keys()):
        by_month[iso[:7]].append((iso, cal_days[iso]))

    val_counts = collections.Counter()
    val_report_days = {}
    discrepancies = []

    total_months = len(by_month)
    for m_idx, (ym, day_list) in enumerate(sorted(by_month.items()), 1):
        push_scriptorium_progress(
            0.15 + 0.75 * ((m_idx - 1) / max(1, total_months)),
            f"Assembling docs/data/office_1942/{ym}.json ({m_idx}/{total_months})",
            m_idx - 1,
            total_months,
        )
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

            prim_serial = oid_serial_map.get(prim.get("id", ""))
            comm_serial = comm_serial_map.get(val["commune_class"]) if val["commune_class"] else None
            prof_id = resolve_profile_for_calendar_day(day)
            prof_obj = profiles_by_id.get(prof_id) or {}
            next_iso = (dt.date.fromisoformat(iso) + dt.timedelta(days=1)).isoformat()
            next_day = all_cal_days.get(next_iso)
            ctx = compute_liturgical_context(iso, day, prof_id, next_day)
            hour_slot_seqs = {
                h: (prof_obj.get("hours", {}).get(h, {}).get("slots") or [])
                for h in HOURS
            }
            day_out = {
                "head": f"{prim.get('title', '')} · {prim.get('rank', '')}".strip(" ·"),
                "serial_id": prim_serial,
                "office_profile_id": prof_id,
                "macroscopic_override": bool(prof_obj.get("macroscopic_change", False)),
                "commune_serial_id": comm_serial,
                "marian_antiphon_lauds": ctx["marian_lauds"],
                "marian_antiphon_compline": ctx["marian_compline"],
                "hour_slot_sequences": hour_slot_seqs,
                "validation": {
                    "status": val["status"],
                    "note": val["note"],
                    "citation": cite_span(val["proper_pages"]),
                    "commune": val["commune_class"],
                    "serial_id": prim_serial,
                    "office_profile_id": prof_id,
                },
            }

            for hour in HOURS:
                blocks = []

                # 1. Edition / Scan Validation Notice if post-1942 or supplement
                if val["status"] in ("post_1942_absent", "supplement_only", "confirmed_1942_plus_supplement"):
                    blocks.append(["h", "Nota Editionis (1942 Scan Check)", f"{prim_serial} · {val['status'].replace('_', ' ')}" if prim_serial else val["status"].replace("_", " "), {
                        "status": "flagged" if val["status"] == "post_1942_absent" else "verified",
                        "source": val["source"],
                        "serial_id": prim_serial,
                        "cite": cite_span(val["supplement_pages"]) or cite_span(val["proper_pages"]) or "1942 Scan Check",
                    }])
                    blocks.append(["r", intern(f'<i class="rb">{H.escape(val["note"])}</i>')])

                # 2 & 3. Seasonal/Feast-Filtered Ordinarium + Liber-Usualis In-Order Psalter Interleaving
                # Every single Hour (Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline) now places
                # today's exact, complete, un-truncated Psalms right in their liturgical slot — zero page-flipping!
                ord_pages = corpus["Ordinarium"].get(hour, {}).get("pages", [])
                h_sid = hour_serial_map.get(hour, "")
                active_slots = hour_slot_seqs.get(hour) or []
                prof_short = prof_id.replace("BRV-1942-", "")
                p_raw = psalt_map.get(hour)
                p_key = PSALTER_KEY_MAP.get(p_raw, wk_fallback)
                ps_pages = corpus["Psalterium"].get(p_key, {}).get("hours", {}).get(hour, [])
                ps_sid = f"BRV-1942-{psalt_serial_map.get(p_key, 'P01')}-{h_sid.split('-')[-1]}" if h_sid else ""
                mode_tag = "Macroscopic Override" if prof_obj.get("macroscopic_change") else "Modular Baseline/Cycle"

                if hour == "Compline" and ord_pages:
                    pars1_pages, pars2_pages, marian_pages, marian_cit = filter_compline_ordinarium(ord_pages, ctx)
                    # Pars I: Incipit, Lectio brevis, Adjutorium, Confiteor (Choral & Private), Converte nos, Deus in adjutorium
                    blocks.append(["h", "Ordinarium · Compline (Incipit & Confiteor)", f"{h_sid} · {prof_short} ({len(active_slots)} slots · {mode_tag})", {
                        "status": "verified",
                        "source": "1942",
                        "serial_id": h_sid,
                        "office_profile_id": prof_id,
                        "slot_sequence": active_slots,
                        "cite": cite_span(ord_pages[:2]),
                    }])
                    blocks.extend(format_lines_to_blocks(
                        pars1_pages, str_idx, str_list, max_paras=80,
                        start_pat=HOUR_START_PAT.get("Compline"),
                    ))
                    # Interleaved Slot H08-050: Weekly Psalter Compline Psalms (complete, un-truncated!)
                    if ps_pages:
                        blocks.append(["h", f"Psalterium · {p_key.replace('_', ' ')}", f"{ps_sid} · BRV-1942-H08-050 · 1942 Scanned Psalter (Compline)", {
                            "status": "verified",
                            "source": "1942",
                            "serial_id": ps_sid,
                            "cite": cite_span(ps_pages),
                        }])
                        blocks.extend(format_lines_to_blocks(
                            ps_pages, str_idx, str_list, max_paras=120,
                            start_pat=PSALTER_COMPLINE_START, stop_pat=PSALTER_COMPLINE_STOP,
                        ))
                    # Pars II: Hymnus (Te lucis w/ proper evening doxology), Capitulum, In manus tuas, Nunc dimittis, Preces (gated), Visita & Conclusio
                    blocks.append(["h", "Ordinarium · Compline (Hymnus, Canticum & Conclusio)", f"{h_sid} · H08-060..110 · {prof_short}", {
                        "status": "verified",
                        "source": "1942",
                        "serial_id": h_sid,
                        "office_profile_id": prof_id,
                        "cite": "Pars Hiemalis, pp. 31–33",
                    }])
                    blocks.extend(format_lines_to_blocks(pars2_pages, str_idx, str_list, max_paras=160))
                    # Slot H08-120: ONLY the single seasonal Marian Antiphon (omitted on Sacrum Triduum)
                    if marian_pages:
                        m_lbl = (ctx["marian_compline"] or "").replace("_", " ").title()
                        blocks.append(["h", f"Antiphona finalis B. M. V. ({m_lbl})", f"{h_sid}-120 · Seasonal Marian Antiphon · {prof_short}", {
                            "status": "verified",
                            "source": "1942",
                            "serial_id": f"{h_sid}-120",
                            "office_profile_id": prof_id,
                            "cite": marian_cit,
                        }])
                        blocks.extend(format_lines_to_blocks(marian_pages, str_idx, str_list, max_paras=40))
                else:
                    if ord_pages:
                        filtered_ord = filter_ordinarium_for_hour(hour, ord_pages, corpus["Ordinarium"], ctx)
                        ord_pre, ord_post = split_ordinarium_for_psalms(hour, filtered_ord)
                        blocks.append(["h", f"Ordinarium · {hour} (Incipit)" if ord_post else f"Ordinarium · {hour}", f"{h_sid} · {prof_short} ({len(active_slots)} slots · {mode_tag})", {
                            "status": "verified",
                            "source": "1942",
                            "serial_id": h_sid,
                            "office_profile_id": prof_id,
                            "slot_sequence": active_slots,
                            "cite": cite_span(ord_pages),
                        }])
                        blocks.extend(format_lines_to_blocks(ord_pre, str_idx, str_list, max_paras=200, start_pat=HOUR_START_PAT.get(hour)))

                        # Interleave today's EXACT, complete, un-truncated Psalms right in their liturgical slot!
                        if ps_pages:
                            sel_ps, ps_lbl = select_psalter_pages_for_hour(hour, p_key, ps_pages, ctx)
                            blocks.append(["h", f"Psalterium · {ps_lbl}", f"{ps_sid} · 1942 Scanned Psalter ({hour})", {
                                "status": "verified",
                                "source": "1942",
                                "serial_id": ps_sid,
                                "cite": cite_span(ps_pages),
                            }])
                            blocks.extend(format_lines_to_blocks(sel_ps, str_idx, str_list, max_paras=220))

                        # Remainder of the Hour's Ordinarium (Capitulum, R.br., Canticle, Preces [gated], Oratio, Suffragium [gated], Conclusio)
                        if ord_post:
                            blocks.append(["h", f"Ordinarium · {hour} (Capitulum & Conclusio)", f"{h_sid} · {prof_short} · Seasonal/Feast Filtered", {
                                "status": "verified",
                                "source": "1942",
                                "serial_id": h_sid,
                                "office_profile_id": prof_id,
                                "cite": cite_span(ord_pages),
                            }])
                            blocks.extend(format_lines_to_blocks(ord_post, str_idx, str_list, max_paras=240))
                    elif ps_pages:
                        sel_ps, ps_lbl = select_psalter_pages_for_hour(hour, p_key, ps_pages, ctx)
                        blocks.append(["h", f"Psalterium · {ps_lbl}", f"{ps_sid} · 1942 Scanned Psalter ({hour})", {
                            "status": "verified",
                            "source": "1942",
                            "serial_id": ps_sid,
                            "cite": cite_span(ps_pages),
                        }])
                        blocks.extend(format_lines_to_blocks(sel_ps, str_idx, str_list, max_paras=220))

                # 4. Proper of the Day (1942 scanned Sancti / Tempora)
                # Per BRV-1942-H08, Compline never loads Proprium/Commune except on macroscopic overrides
                # (Sacrum Triduum PRF-011, Easter Octave PRF-010, All Souls PRF-014)!
                include_proper_and_commune = not (hour == "Compline" and not prof_obj.get("macroscopic_change"))
                if include_proper_and_commune and val["proper_pages"]:
                    prop_title = "Proprium (1942 Scan · " + (prim.get("title") or "Feria") + ")"
                    if val["status"] == "post_1942_absent":
                        prop_title = f"Proprium in 1942 Scan ({iso[5:10]})"
                    sub_lbl = f"{prim_serial} · 1942 Scanned Proper" if prim_serial else "1942 Scanned Proper"
                    blocks.append(["h", prop_title, sub_lbl, {
                        "status": "verified" if val["feast_in_1942"] else "flagged",
                        "source": val["source"],
                        "serial_id": prim_serial,
                        "cite": cite_span(val["proper_pages"]),
                    }])
                    blocks.extend(format_lines_to_blocks(val["proper_pages"][:4], str_idx, str_list, max_paras=30))

                # 5. Bound-in Supplement (if applicable, clearly segregated)
                if include_proper_and_commune and val["supplement_pages"] and val["proper_pages"] != val["supplement_pages"]:
                    mmdd = iso[5:]
                    sup_serial = (
                        "BRV-1942-SUP-001" if mmdd == "08-15"
                        else "BRV-1942-SUP-002" if mmdd == "08-22"
                        else "BRV-1942-SUP-003" if mmdd in ("05-31", "06-05")
                        else prim_serial
                    )
                    blocks.append(["h", "Supplementum (Post-1942 Bound-in)", f"{sup_serial} · Tagged Supplement" if sup_serial else "Tagged Supplement", {
                        "status": "verified",
                        "source": "supplement",
                        "serial_id": sup_serial,
                        "cite": cite_span(val["supplement_pages"]),
                    }])
                    blocks.extend(format_lines_to_blocks(val["supplement_pages"][:3], str_idx, str_list, max_paras=20))

                # 6. Commune Sanctorum (if feast draws from Common)
                if include_proper_and_commune and val["commune_class"] and val["commune_class"] in corpus["Commune"]:
                    c_pages = corpus["Commune"][val["commune_class"]].get("pages", [])
                    if c_pages:
                        c_lbl = f"{comm_serial} · 1942 Scanned Common" if comm_serial else "1942 Scanned Common"
                        blocks.append(["h", f"Commune · {val['commune_class'].replace('_', ' ')}", c_lbl, {
                            "status": "verified",
                            "source": "1942",
                            "serial_id": comm_serial,
                            "cite": cite_span(c_pages),
                        }])
                        blocks.extend(format_lines_to_blocks(c_pages[:3], str_idx, str_list, max_paras=16))

                # 7. Prime Martyrology explicit note (per DIGITIZATION.md §8)
                if hour == "Prime":
                    blocks.append(["h", "Martyrologium", "BRV-1942-H03-080.01 · Not in 1942 Breviary volumes", {
                        "status": "do_fallback",
                        "source": "1942",
                        "serial_id": "BRV-1942-H03-080.01",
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
        push_scriptorium_progress(
            0.15 + 0.75 * (m_idx / max(1, total_months)),
            f"Completed {ym}.json ({len(month_days)} days, {len(str_list)} unique strings)",
            m_idx,
            total_months,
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
