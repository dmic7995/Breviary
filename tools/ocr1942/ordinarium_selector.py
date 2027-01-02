#!/usr/bin/env python3
"""
ordinarium_selector.py — 1942 Breviarium Romanum (Divino Afflatu) Seasonal & Feast Selector
for ALL 8 Canonical Hours (`BRV-1942-H01..H08`).

Ensures every assembled day in `docs/data/office_1942/` renders ONLY the liturgical texts
relevant to that specific day's season, feast, rank, weekday, and hour:
  - Compline (H08) & Lauds (H02): ONLY the single seasonal Antiphona finalis B. M. V.
    (Alma Redemptoris [Advent vs Post-Nativitatem], Ave Regina caelorum, Regina caeli,
    or Salve Regina; omitted on Sacrum Triduum), with exact 1942 transitions
    (I Vespers of Advent I, I Vespers of Christmas Dec 24, Compline of Feb 2 Purification,
    Compline of Holy Saturday, I Vespers of Trinity Sunday).
  - Hymn Doxologies (Prime, Terce, Sext, None, Compline): swaps ordinary final stanza to
    the day/evening proper doxology (nat, epi, pasch, asc, pent, transf) when prescribed.
  - Prime (H03): selects ONLY the matching Capitulum (Regi saeculorum vs Pacem et veritatem),
    exact seasonal/feast short-responsory verse (Qui natus es / Qui apparuisti / Qui venturus es /
    Qui surrexisti / Qui scandis / Qui sedes), Preces (Dominicales vs Feriales vs omitted),
    and Lectio brevis (Advent vs Per Annum vs Feast).
  - Matins (H01): selects Alleluia vs Laus tibi Domine, matching Invitatory/Hymn branch
    (Per Annum vs Advent Wk 1-2 vs Advent Wk 3-4 vs In Festis), 9-lesson vs 3-lesson Nocturns,
    matching 8th-lesson Benediction (Dominica/Lord vs BMV vs Saints), and Te Deum gating.
  - Lauds (H02) & Vespers (H07): selects matching Capitulum/Hymnus/Versus branch, Ferial Preces
    gating, and Suffragium de omnibus Sanctis gating (standard vs BMV-office variant).
  - Terce (H04), Sext (H05), None (H06): selects ONLY the matching Capitulum & R. br. branch
    (Per Annum Sunday vs Per Annum Feria vs Advent vs Feast/Seasonal Proper) and Ferial Preces gating.

Zero 1954 Divinum Officium prose is imported: all ordinary blocks come straight from
`corpus_1942/Ordinarium/*.json` (1942 scanned pages).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower().replace("æ", "ae").replace("œ", "oe")


# ---------------------------------------------------------------------------
# 1. Canonical 1942 Proper Hymn Doxologies (Short-Meter Iambic Dimeter)
#    Used in Prime (Jam lucis), Terce (Nunc Sancte), Sext (Rector potens),
#    None (Rerum Deus), and Compline (Te lucis).
# ---------------------------------------------------------------------------

PROPER_DOXOLOGIES: dict[str, list[str]] = {
    "nat": [
        "Jesu, tibi sit glória,",
        "Qui natus es de Vírgine,",
        "Cum Patre, et almo Spíritu,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "bmv": [
        "Jesu, tibi sit glória,",
        "Qui natus es de Vírgine,",
        "Cum Patre, et almo Spíritu,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "epi": [
        "Jesu, tibi sit glória,",
        "Qui apparuísti géntibus,",
        "Cum Patre, et almo Spíritu,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "transf": [
        "Jesu, tibi sit glória,",
        "Qui te revélas párvulis,",
        "Cum Patre, et almo Spíritu,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "pasch": [
        "Deo Patri sit glória,",
        "Et Fílio, qui a mórtuis",
        "Surréxit, ac Paráclito,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "asc": [
        "Jesu, tibi sit glória,",
        "Qui victor in cælum redis,",
        "Cum Patre, et almo Spíritu,",
        "In sempitérna sǽcula.",
        "Amen.",
    ],
    "pent": [
        "Deo Patri sit glória,",
        "Et Fílio, qui a mórtuis",
        "Surréxit, ac Paráclito,",
        "In sæculórum sǽcula.",
        "Amen.",
    ],
}

# Canonical 1942 Prime Short Responsory Verses (BRV-1942-H03-060)
PRIME_MTV_VERSES: dict[str, str] = {
    "Adv": "℣. Qui ventúrus es in mundum.",
    "Nat": "℣. Qui natus es de María Vírgine.",
    "Epi": "℣. Qui apparuísti hódie.",
    "Pasch": "℣. Qui surrexísti a mórtuis.",
    "Asc": "℣. Qui scandis super sídera.",
    "Pent": "℣. Qui sedes ad déxteram Patris.",
}


# ---------------------------------------------------------------------------
# 2. Liturgical Day Context Computation (1942 Divino Afflatu Rubrics)
# ---------------------------------------------------------------------------

def _is_bmv_text(txt: str) -> bool:
    t = _norm(txt)
    return any(k in t for k in (
        "b. m. v", "b.m.v", "mariae virginis", "beatae mariae", "sanctae mariae",
        "purification", "annuntiation", "visitation", "assumption", "immaculat",
        "conceptio", "rosarii", "septem dolorum", "dolorum b", "praesentation",
        "reginae", "lourdes", "carmel", "nives", "merced", "auxilium christianorum",
    ))


def _is_lord_feast_text(txt: str) -> bool:
    t = _norm(txt)
    return any(k in t for k in (
        "nativit", "circumcis", "epiphan", "nominis jesu", "sanctae familiae",
        "transfigurat", "crucis", "pretiosissimi sanguinis", "sanguinis d",
        "sacratissimi cordis", "cordis jesu", "corporis christi", "christi regis",
        "ascensio", "trinitat", "resurrectionis", "pentecost", "dominica",
    ))


def compute_liturgical_context(
    iso: str,
    day: dict[str, Any],
    prof_id: str,
    next_day: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute exact 1942 Divino Afflatu rubrical flags for all 8 Hours of `iso`."""
    mmdd = iso[5:]
    season = day.get("season") or "Pentecoste_Post_Pentecosten"
    weekday = day.get("weekday") or "Sunday"
    prim = day.get("primary") or {}
    pid = prim.get("id") or ""
    title = prim.get("title") or ""
    rank = prim.get("rank") or ""
    rank_l = rank.lower()
    off = day.get("office") or {}
    dox = off.get("doxology") or {}
    vesp = off.get("vespers") or {}
    vesp_of = (vesp.get("of") or {}).get("la") or ""
    comms = day.get("commemorations") or []
    comm_blob = " ".join((c.get("title") or "") for c in comms)

    next_season = (next_day or {}).get("season") or season
    next_pid = ((next_day or {}).get("primary") or {}).get("id") or ""

    is_triduum = (prof_id == "BRV-1942-PRF-011") or pid in ("de_Palm_f5", "de_Palm_f6", "de_Palm_fs")
    is_holy_sat = pid == "de_Palm_fs"
    is_maundy_or_good_fri = pid in ("de_Palm_f5", "de_Palm_f6")
    is_passiontide = prof_id in ("BRV-1942-PRF-009", "BRV-1942-PRF-011") or (
        season == "Septuagesima_Quadragesima" and ("pass" in pid.lower() or "palm" in pid.lower())
    )
    is_paschaltide = (season == "Pascha")
    is_sunday = (weekday == "Sunday") or title.lower().startswith("dominica")
    is_feria = (rank_l == "feria") or ("feria" in pid.lower() and not rank_l.startswith(("duplex", "semiduplex", "simplex")))
    is_vigil = ("vigilia" in rank_l) or pid.startswith("V_")
    is_priv_vigil = is_vigil and ("privilegiat" in rank_l or pid in ("V_Christmas", "V_Epiphany", "V_Pentecost"))
    is_feast = not is_sunday and not is_feria and not is_vigil
    is_bmv = _is_bmv_text(title) or _is_bmv_text(comm_blob) or (pid.lower() == "bmv_sat")
    is_lord_feast = _is_lord_feast_text(title)
    is_advent = (season == "Adventus")
    is_advent_de_tempore = is_advent and (is_sunday or is_feria or pid == "V_Christmas")
    is_christmas_vigil = (pid == "V_Christmas") or (mmdd == "12-24")

    # Advent half: Weeks I-II (Regem venturum) vs Weeks III-IV before Dec 24 (Prope est jam)
    advent_late = False
    if is_advent:
        # Advent III begins on or after Dec 11 and runs through Dec 23
        if mmdd >= "12-11" and not is_christmas_vigil:
            if any(k in pid.lower() or k in title.lower() for k in ("adv3", "adv4", "adventus iii", "adventus iv", "iii adventus", "iv adventus", "quatuor temporum", "ember_adv", "o_")):
                advent_late = True
            elif mmdd >= "12-13":
                advent_late = True

    # Alleluia vs Laus tibi Domine (omitted from Compline of Sat before Septuagesima through Holy Sat)
    omit_alleluia_day = (season == "Septuagesima_Quadragesima")
    omit_alleluia_evening = omit_alleluia_day or (next_pid == "Septuagesima")
    if is_holy_sat:
        omit_alleluia_evening = False  # Easter Vigil / Holy Saturday evening restores Alleluia

    # 1. Exact Final Marian Antiphon for Lauds (daytime) and Compline (evening)
    #    Strictly following 1942 Ordinarium pp. 34-35, Pars Verna p. 39, Pars Aestiva p. 28
    def _pick_marian(is_compline: bool) -> str | None:
        if is_maundy_or_good_fri:
            return None
        if is_holy_sat:
            return "regina_caeli" if is_compline else None
        if season == "Pascha":
            if is_compline and (pid == "Ember_Pent_s" or next_pid == "Trinity" or next_season == "Pentecoste_Post_Pentecosten"):
                return "salve_regina"
            return "regina_caeli"
        if season == "Pentecoste_Post_Pentecosten":
            if is_compline and next_season == "Adventus":
                return "alma_advent"
            return "salve_regina"
        if season == "Adventus":
            if is_compline and is_christmas_vigil:
                return "alma_christmas"
            return "alma_advent"
        if season in ("Nativitas", "Epiphania"):
            return "alma_christmas"
        # Septuagesima_Quadragesima (non-Triduum)
        if mmdd <= "02-01":
            return "alma_christmas"
        if mmdd == "02-02":
            # 1942 p. 34: "1. ...usque ad II Vesperas Purificationis inclusive.
            #              2. Post Purificationem, id est a Completorio diei 2 Februarii, etiam quando transferatur..."
            return "ave_regina" if is_compline else "alma_christmas"
        return "ave_regina"

    marian_lauds = _pick_marian(is_compline=False)
    marian_compline = _pick_marian(is_compline=True)

    # 2. Matins lessons & Te Deum (1942 p. 8 rubric)
    mat_lessons = (off.get("matins") or {}).get("lessons")
    if mat_lessons is None:
        mat_lessons = 3 if (is_feria or is_triduum) else 9
    is_innocents = ("innocent" in pid.lower() or "innocentium" in title.lower())
    has_te_deum = True
    if is_triduum:
        has_te_deum = False
    elif is_feria or (is_vigil and pid != "V_Epiphany"):
        has_te_deum = False
    elif is_sunday and season in ("Adventus", "Septuagesima_Quadragesima") and not is_feast:
        has_te_deum = False
    elif is_innocents and not is_sunday and "i classis" not in rank_l:
        has_te_deum = False

    # 3. Preces gating (from ordotools pre-1955 Divino Afflatu engine)
    prime_preces = (off.get("prime") or {}).get("preces")  # 'dominicales' | 'feriales' | None
    lauds_preces = (prime_preces == "feriales")
    # Vespers & Compline Preces: omitted if Vespers is of a Duplex/Octave or commemorates a Duplex/Octave
    vesp_is_higher = bool(
        vesp_of and (
            any(k in _norm(vesp_of) for k in ("dominica", "nativit", "epiphan", "pasch", "ascens", "pentecost", "trinit", "octav", "s. ", "ss. ", "in festo", "purific", "annunt", "assumpt", "immacul", "omnium sanctorum"))
            and not _norm(vesp_of).startswith("feria")
        )
    )
    vespers_preces = lauds_preces and not vesp_is_higher
    compline_preces = None
    if not is_triduum and not (prof_id == "BRV-1942-PRF-010"):
        if vespers_preces:
            compline_preces = "feriales"
        elif prime_preces == "dominicales" and not vesp_is_higher and not ("duplex" in rank_l or "octava" in rank_l):
            compline_preces = "dominicales"

    # 4. Suffragium de omnibus Sanctis (1942 pp. 13, 29)
    suff_raw = off.get("suffrage")  # 'omnes' | 'cruce' | None
    suffrage_mode = None
    if suff_raw == "omnes":
        suffrage_mode = "bmv" if is_bmv else "standard"
    elif suff_raw == "cruce":
        suffrage_mode = "cruce"

    # 5. Proper Hymn Doxologies (day hours vs evening hours)
    dox_day = dox.get("day")
    dox_eve = dox.get("evening")
    if dox_day is None and is_bmv and not is_advent_de_tempore:
        dox_day = "bmv"
    if dox_eve is None and is_bmv and not is_advent_de_tempore:
        dox_eve = "bmv"
    # 1942 p. 5 rubric: "Conclusio tamen Jesu, tibi sit gloria, Qui natus es de Virgine, in Officiis de Tempore Adventus numquam adhibetur."
    if is_advent_de_tempore and dox_day in ("nat", "bmv"):
        dox_day = None
    if is_advent_de_tempore and not is_christmas_vigil and dox_eve in ("nat", "bmv"):
        dox_eve = None

    # 6. Prime Short Responsory Verse (mtv)
    mtv_code = off.get("mtv")
    if mtv_code is None and is_advent and not is_feast:
        mtv_code = "Adv"
    elif mtv_code is None and is_bmv and not is_advent_de_tempore:
        mtv_code = "Nat"

    # 7. Ordinarium seasonal mode for Matins / Lauds / Little Hours / Vespers
    #    - "advent_sunday" | "advent_feria" | "per_annum_sunday" | "per_annum_feria" | "feast_or_proper"
    is_ash_to_sat = (season == "Septuagesima_Quadragesima" and pid in ("de_AshWed", "de_Ash_f5", "de_Ash_f6", "de_Ash_s"))
    is_sept_to_quinq_sun = (season == "Septuagesima_Quadragesima" and pid in ("Septuagesima", "Sexagesima", "Quinquagesima"))
    if is_advent and not is_feast:
        season_mode = "advent_sunday" if is_sunday else "advent_feria"
    elif (season in ("Pentecoste_Post_Pentecosten", "Epiphania") or is_ash_to_sat or is_sept_to_quinq_sun) and not is_feast:
        season_mode = "per_annum_sunday" if is_sunday else "per_annum_feria"
    else:
        season_mode = "feast_or_proper"

    # Prime Capitulum (1942 p. 15): Regi saeculorum on Sundays, Privileged Vigils, Feasts, Octaves, BMV on Sat;
    # Pacem et veritatem ONLY on Ferias and common Vigils.
    prime_cap_festive = not (is_feria or (is_vigil and not is_priv_vigil))
    prime_athanasian = bool((off.get("prime") or {}).get("athanasian", False))
    lauds_scheme = off.get("scheme") or "A"

    # Vespers seasonal mode (accounts for I Vespers of Advent I on Saturday before Advent I!)
    vesp_advent = (is_advent and not is_feast and not is_christmas_vigil) or (next_season == "Adventus" and season == "Pentecoste_Post_Pentecosten")

    return {
        "iso": iso,
        "mmdd": mmdd,
        "season": season,
        "weekday": weekday,
        "pid": pid,
        "title": title,
        "rank": rank,
        "prof_id": prof_id,
        "is_triduum": is_triduum,
        "is_holy_sat": is_holy_sat,
        "is_passiontide": is_passiontide,
        "is_paschaltide": is_paschaltide,
        "is_sunday": is_sunday,
        "is_feria": is_feria,
        "is_vigil": is_vigil,
        "is_feast": is_feast,
        "is_bmv": is_bmv,
        "is_lord_feast": is_lord_feast,
        "is_advent": is_advent,
        "is_advent_de_tempore": is_advent_de_tempore,
        "is_christmas_vigil": is_christmas_vigil,
        "advent_late": advent_late,
        "omit_alleluia_day": omit_alleluia_day,
        "omit_alleluia_evening": omit_alleluia_evening,
        "marian_lauds": marian_lauds,
        "marian_compline": marian_compline,
        "matins_lessons": mat_lessons,
        "has_te_deum": has_te_deum,
        "prime_preces": prime_preces,
        "prime_athanasian": prime_athanasian,
        "lauds_scheme": lauds_scheme,
        "lauds_preces": lauds_preces,
        "vespers_preces": vespers_preces,
        "compline_preces": compline_preces,
        "suffrage_mode": suffrage_mode,
        "doxology_day": dox_day,
        "doxology_evening": dox_eve,
        "mtv_code": mtv_code,
        "season_mode": season_mode,
        "prime_cap_festive": prime_cap_festive,
        "vesp_advent": vesp_advent,
    }


# ---------------------------------------------------------------------------
# 3. Line-Level Helpers (Doxology Swap, Marian Antiphon Extraction, Filtering)
# ---------------------------------------------------------------------------

def _flatten(pages: list[dict]) -> list[dict]:
    out = []
    for pg in pages:
        for ln in pg.get("lines") or []:
            out.append({"c": ln.get("c", "a"), "n": ln.get("n", 0), "r": bool(ln.get("r", False)), "t": ln["t"]})
    return out


def _wrap_pages(lines: list[dict], template_pages: list[dict]) -> list[dict]:
    if not template_pages:
        return [{"volume": "pars-hiemalis", "vol_title": "Pars Hiemalis", "pdf_page": 122, "printed_page": 30, "citation": "Pars Hiemalis", "lines": lines}]
    base = dict(template_pages[0])
    base["lines"] = lines
    return [base]


def _swap_hymn_doxology(lines: list[dict], dox_code: str | None) -> list[dict]:
    """Replace the ordinary concluding stanza (Præsta, Pater... / Deo Patri sit glória...) with the day's proper doxology."""
    if not dox_code or dox_code not in PROPER_DOXOLOGIES:
        return lines
    repl_stanza = [{"c": "a", "n": 0, "r": False, "t": s} for s in PROPER_DOXOLOGIES[dox_code]]
    out = []
    i = 0
    n = len(lines)
    while i < n:
        t = lines[i]["t"].strip()
        if re.match(r"^(?:Præsta,\s*Pater\s+piíssime|Deo\s+Patri\s+sit\s+glória)", t):
            # Advance through Amen.
            j = i + 1
            while j < n and j <= i + 7:
                if re.search(r"\bAmen\.?$", lines[j]["t"].strip()):
                    j += 1
                    break
                j += 1
            out.extend(repl_stanza)
            i = j
            continue
        out.append(lines[i])
        i += 1
    return out


def extract_marian_antiphon(ant_key: str | None, compline_pages: list[dict]) -> tuple[list[dict], str]:
    """Extract ONLY the single seasonal Marian Antiphon (with its single matching V/R & Oratio) from 1942 scanned pages.
    Returns (lines, citation_string)."""
    if not ant_key:
        return [], ""

    # Locate the 4 scanned pages inside Compline ordinarium
    p34 = [p for p in compline_pages if p.get("printed_page") == 34]
    p35 = [p for p in compline_pages if p.get("printed_page") == 35]
    p_verna = [p for p in compline_pages if p.get("volume") == "pars-verna"]
    p_aest = [p for p in compline_pages if p.get("volume") == "pars-aestiva"]

    if ant_key in ("alma_advent", "alma_christmas"):
        raw = _flatten(p34)
        # Slice Antiphona Alma Redemptoris (up to 'in Adventu')
        idx_start = next((i for i, l in enumerate(raw) if "Alma Redemptóris" in l["t"]), 0)
        idx_adv = next((i for i, l in enumerate(raw) if re.match(r"^in\s+Adventu$", l["t"], re.I)), len(raw))
        idx_nat = next((i for i, l in enumerate(raw) if "A I Vesperis Nativitatis" in l["t"]), len(raw))
        idx_ave = next((i for i, l in enumerate(raw) if "2. Post Purificationem" in l["t"]), len(raw))
        header = [{"c": "a", "n": 0, "r": True, "t": "Antiphona finalis Beatæ Maríæ Vírginis"}]
        ant_body = raw[max(0, idx_start - 1):idx_adv]
        if ant_key == "alma_advent":
            tail = raw[idx_adv:idx_nat]
            cit = "Pars Hiemalis, p. 34 (Témpore Adventus)"
        else:
            tail = raw[idx_nat:idx_ave]
            cit = "Pars Hiemalis, p. 34 (A I Vesperis Nativitatis usque ad Purificationem)"
        return header + ant_body + tail, cit

    if ant_key == "ave_regina":
        raw34 = _flatten(p34)
        raw35 = _flatten(p35)
        idx_ave = next((i for i, l in enumerate(raw34) if "2. Post Purificationem" in l["t"]), 0)
        # Keep from 'Antiphona' right before Ave, Regina caelorum
        idx_ant = next((i for i in range(idx_ave, len(raw34)) if "Ave, Regína" in raw34[i]["t"]), idx_ave)
        header = [{"c": "a", "n": 0, "r": True, "t": "Antiphona finalis Beatæ Maríæ Vírginis (Post Purificationem usque ad Feriam IV Maj. Hebd.)"}]
        return header + raw34[max(idx_ave, idx_ant - 1):] + raw35, "Pars Hiemalis, pp. 34–35"

    if ant_key == "regina_caeli":
        raw = _flatten(p_verna)
        idx_ant = next((i for i, l in enumerate(raw) if "Regína cæli" in l["t"]), 0)
        header = [{"c": "b", "n": 0, "r": True, "t": "Antiphona finalis Beatæ Maríæ Vírginis (Témpore Paschali)"}]
        return header + raw[max(0, idx_ant - 1):], "Pars Verna, p. 39 (PDF p. 73)"

    if ant_key == "salve_regina":
        raw = _flatten(p_aest)
        idx_ant = next((i for i, l in enumerate(raw) if "Salve, Regína" in l["t"]), 0)
        header = [{"c": "a", "n": 0, "r": True, "t": "Antiphona finalis Beatæ Maríæ Vírginis (A I Vesperis SS. Trinitatis usque ad Adventum)"}]
        return header + raw[max(0, idx_ant - 1):], "Pars Aestiva, p. 28 (PDF p. 62)"

    return [], ""


def _drop_span(lines: list[dict], start_pat: str, end_pat: str, include_end: bool = False) -> list[dict]:
    """Drop contiguous lines from first match of start_pat up to (not including, unless include_end) end_pat."""
    s_re = re.compile(start_pat, re.I)
    e_re = re.compile(end_pat, re.I)
    out = []
    skipping = False
    for ln in lines:
        t = ln["t"].strip()
        if not skipping and s_re.search(t):
            skipping = True
            continue
        if skipping:
            if e_re.search(t):
                skipping = False
                if not include_end:
                    out.append(ln)
            continue
        out.append(ln)
    return out


# ---------------------------------------------------------------------------
# 4. Per-Hour Selective Ordinarium Builders (All 8 Canonical Hours)
# ---------------------------------------------------------------------------

def filter_matins_ordinarium(ord_pages: list[dict], ctx: dict[str, Any]) -> list[dict]:
    lines = _flatten(ord_pages)

    # A. Alleluia vs Laus tibi Domine (p. 3)
    if ctx["omit_alleluia_day"]:
        new_lines = []
        for ln in lines:
            t = ln["t"]
            if "Amen. Allelúja." in t:
                new_lines.append({**ln, "t": t.replace("Amen. Allelúja.", "Amen. Laus tibi, Dómine, Rex ætérnæ glóriæ.")})
            elif re.match(r"^(?:Sic dicitur Allelúja|Horas, præter quam|Completorio Sábbati|tunc enim dicitur|Laus tibi, Dómine|ætérnæ glóriæ\.)", t):
                continue
            else:
                new_lines.append(ln)
        lines = new_lines
    else:
        lines = _drop_span(lines, r"^Sic dicitur Allelúja", r"^Póstea dicitur conveniens")

    # B. Invitatory & Hymn seasonal branch (pp. 4-5)
    mode = ctx["season_mode"]
    if mode.startswith("advent"):
        # Drop Per Annum & In Festis; keep Advent branch + only the matching Advent half Invitatory
        lines = _drop_span(lines, r"^Per Annum$", r"^Témpore Adventus$")
        lines = _drop_span(lines, r"^In Festis$", r"^In Officio novem")
        if ctx["is_christmas_vigil"]:
            lines = _drop_span(lines, r"^A Dominica I usque", r"^In Vigilia Nativitatis")
        elif ctx["advent_late"]:
            lines = _drop_span(lines, r"^A Dominica I usque", r"^A Dominica vero III")
            lines = _drop_span(lines, r"^In Vigilia Nativitatis", r"^Hymnus$")
        else:
            lines = _drop_span(lines, r"^A Dominica vero III", r"^Hymnus$")
    elif mode.startswith("per_annum"):
        # Drop Advent & In Festis; keep only matching Dominical or Ferial Per Annum rubric
        lines = _drop_span(lines, r"^Témpore Adventus$", r"^In Officio novem")
        if mode == "per_annum_sunday":
            lines = _drop_span(lines, r"^In Officio feriali\s*:", r"^In Officio novem")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali\s*:", r"^In Officio feriali\s*:")
    else:
        # Feast / Octave / Christmas / Lent / Paschaltide: drop Per Annum & Advent Invitatory/Verbum supernum
        lines = _drop_span(lines, r"^Per Annum$", r"^In Festis$")

    # C. 9-lesson vs 3-lesson Nocturns (pp. 5-8)
    if ctx["matins_lessons"] == 3:
        lines = _drop_span(lines, r"^In Officio novem$", r"^In Officio trium$")
        # Inside 3-lesson Matins, keep only the matching weekday Absolution
        wk = ctx["weekday"]
        if wk in ("Monday", "Thursday"):
            lines = _drop_span(lines, r"^Feria III et VI$", r"^Deinde legúntur")
        elif wk in ("Tuesday", "Friday"):
            lines = _drop_span(lines, r"^Feria II et V$", r"^Feria III et VI$")
            lines = _drop_span(lines, r"^Feria IV et Sabbato$", r"^Deinde legúntur")
        else:
            lines = _drop_span(lines, r"^Feria II et V$", r"^Feria IV et Sabbato$")
        # Keep only the matching 3-lesson Benediction set
        if ctx["is_feast"] and not ctx["is_bmv"]:
            lines = _drop_span(lines, r"^In Feriis, indo legitur", r"^In Festis Sanctórum erit")
            lines = _drop_span(lines, r"^In Officio de sancta Maria", r"^Post ultimam Lectiónem")
        elif ctx["is_bmv"]:
            lines = _drop_span(lines, r"^In Feriis, indo legitur", r"^In Officio de sancta Maria")
        else:
            lines = _drop_span(lines, r"^In Festis Sanctórum erit", r"^Post ultimam Lectiónem")
    else:
        # 9-lesson Matins: drop 3-lesson block completely
        lines = _drop_span(lines, r"^In Officio trium$", r"^Post ultimam Lectiónem")
        # Pro viii Lectione: keep ONLY the 1 matching Benediction (Lord/Sunday vs BMV vs Saints)
        if ctx["is_bmv"]:
            lines = _drop_span(lines, r"^In Festis Dómini", r"^In Festis beátæ Maríæ")
            lines = _drop_span(lines, r"^In Festis Sanctórum\s*:", r"^Pro ix Lectióne")
        elif ctx["is_lord_feast"] or ctx["is_sunday"]:
            lines = _drop_span(lines, r"^In Festis beátæ Maríæ", r"^Pro ix Lectióne")
        else:
            lines = _drop_span(lines, r"^In Festis Dómini", r"^In Festis Sanctórum\s*:")

    # D. Te Deum gating (pp. 8-9)
    if not ctx["has_te_deum"]:
        lines = _drop_span(lines, r"^Post ultimam Lectiónem", r"^Dicto Te Deum")

    return _wrap_pages(lines, ord_pages)


def filter_lauds_ordinarium(ord_pages: list[dict], compline_pages: list[dict], ctx: dict[str, Any]) -> list[dict]:
    lines = _flatten(ord_pages)

    # A. Capitulum / Hymnus / Versus seasonal branch (pp. 10-11)
    mode = ctx["season_mode"]
    if mode.startswith("advent"):
        lines = _drop_span(lines, r"^Per Annum$", r"^Témpore Adventus$")
        if mode == "advent_sunday" or ctx["is_christmas_vigil"]:
            # Sundays & Christmas Vigil take Capitulum from Proprium de Tempore (drop ferial Venite et ascendamus)
            lines = _drop_span(lines, r"^In Officio autem feriali", r"^In Officio tamen dominicali")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali, atque", r"^In Officio autem feriali")
    elif mode.startswith("per_annum"):
        lines = _drop_span(lines, r"^Témpore Adventus$", r"^Recitato Versu")
        if mode == "per_annum_sunday":
            lines = _drop_span(lines, r"^In Officio feriali\s*:", r"^Recitato Versu")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali\s*:", r"^In Officio feriali\s*:")
    else:
        # Feast / Octave / Christmas / Lent / Paschaltide: drop Per Annum & Advent ferial En clara vox
        lines = _drop_span(lines, r"^Per Annum$", r"^Recitato Versu")

    # B. Preces Feriales gating (pp. 11-12)
    if not ctx["lauds_preces"]:
        lines = _drop_span(lines, r"^In Feriis vero Adventus", r"^℣\.\s*Dóminus vobíscum\.")
    else:
        lines = _drop_span(lines, r"^Expléto Cántico ac repetita", r"^In Feriis vero Adventus")

    # C. Suffragium de omnibus Sanctis gating (pp. 13-14)
    sm = ctx["suffrage_mode"]
    if sm is None or sm == "cruce":
        lines = _drop_span(lines, r"^Deinde in Officio semiduplici", r"^Post ultimam Oratiónem")
    elif sm == "bmv":
        # Keep ONLY BMV-office variant (Ant. Sancti omnes...)
        lines = _drop_span(lines, r"^Suffragium$", r"^Si vero Officium vel Commemoratio")
    else:
        # Keep ONLY standard variant (Ant. Beata Dei Genitrix...)
        lines = _drop_span(lines, r"^Si vero Officium vel Commemoratio", r"^Post ultimam Oratiónem")

    # D. Post-Lauds Final Marian Antiphon (p. 14): attach ONLY the single day-appropriate Marian Antiphon!
    ant_lines, _ = extract_marian_antiphon(ctx["marian_lauds"], compline_pages)
    if ant_lines:
        idx_div = next((i for i, l in enumerate(lines) if "Divínum auxílium" in l["t"]), len(lines))
        # Replace generic rubric "Et immediate dicitur... una ex finalibus..." with the actual single seasonal Marian Antiphon
        idx_imm = next((i for i, l in enumerate(lines) if "Et immediate dicitur" in l["t"]), idx_div)
        lines = lines[:idx_imm] + ant_lines + lines[idx_div:]
    elif ctx["is_triduum"]:
        lines = _drop_span(lines, r"^Deinde, in pública Offici", r"^$")

    return _wrap_pages(lines, ord_pages)


def filter_prime_ordinarium(ord_pages: list[dict], ctx: dict[str, Any]) -> list[dict]:
    lines = _flatten(ord_pages)

    # A. Swap Jam lucis doxology stanza when proper doxology applies
    lines = _swap_hymn_doxology(lines, ctx["doxology_day"])

    # B. Antiphon rubric branch (pp. 14-15): NEVER show Advent 'Qui venturus es' outside Advent!
    mode = ctx["season_mode"]
    if mode.startswith("advent"):
        lines = _drop_span(lines, r"^Per Annum$", r"^Témpore Adventus$")
        if mode == "advent_sunday":
            lines = _drop_span(lines, r"^In Officio feriali,", r"^Atque in Officiis")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali,", r"^In Officio feriali,")
    elif mode.startswith("per_annum"):
        lines = _drop_span(lines, r"^Témpore Adventus$", r"^Post enuntiatam Antiphonam")
        if mode == "per_annum_sunday":
            lines = _drop_span(lines, r"^In Officio feriali\s*:", r"^Post enuntiatam Antiphonam")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali\s*:", r"^In Officio feriali\s*:")
    else:
        lines = _drop_span(lines, r"^Per Annum$", r"^Post enuntiatam Antiphonam")

    # C. Capitulum: keep ONLY Regi saeculorum (festive/Sunday) OR ONLY Pacem et veritatem (ferial)
    if ctx["prime_cap_festive"]:
        lines = _drop_span(lines, r"^In ómnibus autem Feriis", r"^Dicto Capitulo, subjungitur")
    else:
        lines = _drop_span(lines, r"^In ómnibus Domínicis", r"^In ómnibus autem Feriis")

    # D. Short Responsory Christe, Fili Dei vivi — substitute exact seasonal/feast verse (`mtv`)
    mtv = ctx["mtv_code"]
    if mtv and mtv in PRIME_MTV_VERSES:
        # Drop the generic rubric "Versus tamen Qui sedes... proprius." since we already insert the exact seasonal/feast verse!
        lines = _drop_span(lines, r"^Versus\s+tamen\s+Qui$", r"^℟\.\s*br\.\s*Christe")
        target_v = PRIME_MTV_VERSES[mtv]
        new_lines = []
        skip_next_patris = False
        for ln in lines:
            t = ln["t"]
            if skip_next_patris:
                skip_next_patris = False
                if "Patris." in t:
                    rest = t.split("Patris.", 1)[1].strip()
                    if rest:
                        new_lines.append({**ln, "t": rest})
                    continue
            if "℣. Qui sedes ad déxteram" in t:
                new_lines.append({**ln, "t": target_v})
                if "Patris." not in t:
                    skip_next_patris = True
                continue
            new_lines.append(ln)
        lines = new_lines

    # E. Preces Dominicales vs Preces Feriales vs Omitted (pp. 16-18)
    pp = ctx["prime_preces"]
    if pp is None:
        # Omit BOTH Preces Dominicales AND Preces Feriales + Prime Confiteor -> go straight to Dominus vobiscum + Domine Deus omnipotens
        lines = _drop_span(lines, r"^In quólibet Officio semiduplici", r"^Absolutis Précibus")
    elif pp == "dominicales":
        # Keep Dominicales (p. 16) + jump over Feriales (p. 16b-17b) straight to Confiteor (p. 17b)
        lines = _drop_span(lines, r"^In Feriis vero Adventus", r"^Deinde Hebdomadarius facit$")
    elif pp == "feriales":
        # Drop Dominicales (p. 16), keep Feriales + Confiteor
        lines = _drop_span(lines, r"^In quólibet Officio semiduplici", r"^In Feriis vero Adventus")

    # F. Lectio brevis (pp. 19-20): keep ONLY the 1 matching branch
    if mode.startswith("advent") and not ctx["is_christmas_vigil"]:
        lines = _drop_span(lines, r"^A die 14 Januarii", r"^A Dominica I Adventus")
        lines = _drop_span(lines, r"^In Officio autem cujuslibet", r"^Post Lectiónem brevem")
    elif mode.startswith("per_annum"):
        lines = _drop_span(lines, r"^A Dominica I Adventus", r"^Post Lectiónem brevem")
    else:
        lines = _drop_span(lines, r"^In Officio$", r"^In Officio autem cujuslibet")

    return _wrap_pages(lines, ord_pages)


def filter_little_hour_ordinarium(hour: str, ord_pages: list[dict], ctx: dict[str, Any]) -> list[dict]:
    """Filter Terce, Sext, or None Ordinarium pages for exact doxology, Capitulum/R.br. branch, and Preces."""
    lines = _flatten(ord_pages)

    # A. Swap Hymn doxology stanza when proper doxology applies
    lines = _swap_hymn_doxology(lines, ctx["doxology_day"])

    # B. Capitulum & R. br. seasonal branch
    mode = ctx["season_mode"]
    if mode.startswith("advent"):
        lines = _drop_span(lines, r"^Per Annum$", r"^Témpore Adventus$")
        if mode == "advent_sunday":
            lines = _drop_span(lines, r"^In Officio feriali", r"^In Officio tamen dominic")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali,", r"^In Officio feriali")
    elif mode.startswith("per_annum"):
        lines = _drop_span(lines, r"^Témpore Adventus$", r"^Expléto Responsorio brevi")
        if mode == "per_annum_sunday":
            lines = _drop_span(lines, r"^In Officio feriali\s*:", r"^Expléto Responsorio brevi")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali\s*:", r"^In Officio feriali\s*:")
    else:
        # Feast / Octave / Christmas / Lent / Paschaltide: Capitulum & R.br. come from Proprium/Commune
        lines = _drop_span(lines, r"^Per Annum$", r"^Expléto Responsorio brevi")

    # C. Preces Feriales gating
    if not ctx["lauds_preces"]:
        lines = _drop_span(lines, r"^Quando vero ad Laudes", r"^Absolutis Précibus")

    return _wrap_pages(lines, ord_pages)


def filter_vespers_ordinarium(ord_pages: list[dict], ctx: dict[str, Any]) -> list[dict]:
    lines = _flatten(ord_pages)

    # A. Capitulum / Hymnus / Versus seasonal branch (pp. 26-27)
    if ctx["vesp_advent"]:
        lines = _drop_span(lines, r"^Per Annum$", r"^Témpore Adventus$")
        if ctx["is_sunday"] or ctx["weekday"] == "Saturday":
            lines = _drop_span(lines, r"^In Officio feriali, usque", r"^In Officio tamen dominicali")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali, étiam", r"^In Officio feriali, usque")
    elif ctx["season_mode"].startswith("per_annum"):
        lines = _drop_span(lines, r"^Témpore Adventus$", r"^Recitato Versu")
        if ctx["season_mode"] == "per_annum_sunday":
            lines = _drop_span(lines, r"^In Officio feriali\s*:", r"^Recitato Versu")
        else:
            lines = _drop_span(lines, r"^In Officio dominicali\s*:", r"^In Officio feriali\s*:")
    else:
        lines = _drop_span(lines, r"^Per Annum$", r"^Recitato Versu")

    # B. Preces Feriales gating (pp. 27-28)
    if not ctx["vespers_preces"]:
        lines = _drop_span(lines, r"^In Feriis vero Adventus", r"^Absolutis Précibus")
    else:
        lines = _drop_span(lines, r"^Expléto Cántico ac repetita", r"^In Feriis vero Adventus")

    # C. Suffragium de omnibus Sanctis gating (pp. 28-29)
    sm = ctx["suffrage_mode"]
    if sm is None or sm == "cruce":
        lines = _drop_span(lines, r"^Deinde, in Officio semiduplici", r"^Post ultimam Oratiónem")
    elif sm == "bmv":
        lines = _drop_span(lines, r"^Suffragium$", r"^Si vero Officium vel Commemoratio")
    else:
        lines = _drop_span(lines, r"^Si vero Officium vel Commemoratio", r"^Post ultimam Oratiónem")

    return _wrap_pages(lines, ord_pages)


def filter_compline_ordinarium(ord_pages: list[dict], ctx: dict[str, Any]) -> tuple[list[dict], list[dict], list[dict], str]:
    """Return (pars1_pages, pars2_pages, marian_pages, marian_citation) for Compline (BRV-1942-H08).
    ONLY includes the single seasonal Marian Antiphon, proper evening Te lucis doxology,
    Paschaltide/Passiontide In manus tuas adjustment, and Preces gating!"""
    # Pars I & Pars II live on Pars Hiemalis pp. 30-33; pp. 34-35 + Verna + Aestiva are the 4 Marian Antiphons
    core_pages = [p for p in ord_pages if p.get("volume") == "pars-hiemalis" and (p.get("printed_page") or 0) <= 33]
    raw = _flatten(core_pages)

    # Split into Pars I (up to 'Repetita integre post ultimum') and Pars II (Hymnus Te lucis .. Conclusio)
    idx_hymn = next((i for i, l in enumerate(raw) if re.match(r"^(?:Repetita\s+integre\s+post\s+últimum|Hymnus\b)", l["t"], re.I)), len(raw))
    pars1 = raw[:idx_hymn]
    pars2 = raw[idx_hymn:]

    # 1. Swap Te lucis doxology to evening proper doxology (e.g. Jesu, tibi sit gloria on Christmas/BMV/Epiphany/etc.)
    pars2 = _swap_hymn_doxology(pars2, ctx["doxology_evening"])

    # 2. Passiontide omits Gloria Patri in In manus tuas; Paschaltide adds alleluja, alleluja
    if ctx["is_passiontide"]:
        pars2 = _drop_span(pars2, r"^spíritum meum\.\s*Glória Patri|^Glória Patri,", r"^℣\.\s*Custódi nos")
        # Ensure we didn't drop 'spíritum meum.' cleanly
        new_p2 = []
        for ln in pars2:
            t = ln["t"]
            if "Glória Patri," in t and "spíritum meum." in t:
                new_p2.append({**ln, "t": t.split("Glória Patri")[0].strip()})
            else:
                new_p2.append(ln)
        pars2 = new_p2
    elif ctx["is_paschaltide"]:
        new_p2 = []
        for ln in pars2:
            t = ln["t"]
            if "Comméndo spíritum" in t and "allelúja" not in t.lower():
                new_p2.append({**ln, "t": t})
            elif t == "meum. In manus":
                new_p2.append({**ln, "t": "meum, allelúja, allelúja. In manus"})
            elif t == "prótege nos.":
                new_p2.append({**ln, "t": "prótege nos, allelúja."})
            elif t == "in pace.":
                new_p2.append({**ln, "t": "in pace, allelúja."})
            else:
                new_p2.append(ln)
        pars2 = new_p2

    # 3. Preces Dominicales / Feriales gating (pp. 32-33): OMIT on Doubles, Octaves (e.g. Dec 29!), Vigil of Epiphany, etc.
    if ctx["compline_preces"] is None:
        pars2 = _drop_span(pars2, r"^In quólibet Officio semiduplici", r"^Absolutis Précibus")
    else:
        pars2 = _drop_span(pars2, r"^Deinde, si Preces non fúerint", r"^In quólibet Officio semiduplici")

    # 4. Trim the generic rubric "quae infra pro diversitate Temporis assignantur" + Post-Antiphon conclusion
    #    so the single selected Marian Antiphon sits in its EXACT liturgical slot between Benedicat et custodiat
    #    and Divinum auxilium!
    idx_non_fid = next((i for i, l in enumerate(pars2) if "Et non dicitur Versus Fidélium" in l["t"]), len(pars2))
    idx_postea = next((i for i, l in enumerate(pars2) if "Póstea subjungitur" in l["t"]), len(pars2))
    pars2_before_marian = pars2[:idx_non_fid]
    pars2_after_marian = pars2[idx_postea:]

    # 5. Extract ONLY the single seasonal Marian Antiphon
    marian_lines, marian_cit = extract_marian_antiphon(ctx["marian_compline"], ord_pages)
    if marian_lines:
        marian_block_lines = marian_lines + pars2_after_marian
    else:
        # Sacrum Triduum (Maundy Thu / Good Fri): no Marian Antiphon
        marian_block_lines = []

    return (
        _wrap_pages(pars1, core_pages[:2]),
        _wrap_pages(pars2_before_marian, core_pages[1:]),
        _wrap_pages(marian_block_lines, ord_pages[-1:]) if marian_block_lines else [],
        marian_cit,
    )


def filter_ordinarium_for_hour(
    hour: str,
    ord_pages: list[dict],
    all_ord_corpus: dict[str, dict],
    ctx: dict[str, Any],
) -> list[dict]:
    """Dispatch non-Compline Ordinarium hours through their exact 1942 seasonal & feast selector."""
    if hour == "Matins":
        return filter_matins_ordinarium(ord_pages, ctx)
    if hour == "Lauds":
        comp_pages = (all_ord_corpus.get("Compline") or {}).get("pages") or []
        return filter_lauds_ordinarium(ord_pages, comp_pages, ctx)
    if hour == "Prime":
        return filter_prime_ordinarium(ord_pages, ctx)
    if hour in ("Terce", "Sext", "None"):
        return filter_little_hour_ordinarium(hour, ord_pages, ctx)
    if hour == "Vespers":
        return filter_vespers_ordinarium(ord_pages, ctx)
    return ord_pages


# ---------------------------------------------------------------------------
# 5. Liber-Usualis In-Order Interleaving: Split Ordinarium at the EXACT Psalm
#    insertion point & extract ONLY today's complete, un-truncated Psalms!
# ---------------------------------------------------------------------------

def split_ordinarium_for_psalms(hour: str, filtered_ord_pages: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split a filtered Ordinarium hour into (before_psalms_pages, after_psalms_pages)
    so the day's Psalms appear inline in exact liturgical praying order (zero page-flipping!)."""
    raw = _flatten(filtered_ord_pages)
    if not raw:
        return filtered_ord_pages, []

    split_idx = None
    if hour == "Matins":
        # Insert Matins Psalms right before Nocturns ('In Officio novem' / 'In Officio trium' / 'IN I NOCTURNO' / 'IN NOCTURNO')
        split_idx = next(
            (i for i, l in enumerate(raw) if re.match(r"^(?:In\s+Officio\s+(?:novem|trium)|IN\s+(?:I\s+)?NOCTURNO)\b", l["t"].strip())),
            None,
        )
    elif hour == "Lauds":
        # Insert Lauds Psalms & Canticle right after '℣. Deus in adjutórium.' / Psalm-rubric and BEFORE Capitulum/Hymnus/Benedictus
        split_idx = next(
            (i for i, l in enumerate(raw) if re.match(r"^(?:Repetita\s+vero|Per\s+Annum|Témpore\s+Adventus|Capitulum\b|Hymnus\b|Recitato\s+Versu|Canticum\s+Zachar)", l["t"].strip())),
            None,
        )
    elif hour == "Prime":
        # Insert Prime Psalms RIGHT AFTER Hymnus Jam lucis & Antiphon rubric and BEFORE 'Repetita post ultimum Psalmum' / Capitulum!
        split_idx = next(
            (i for i, l in enumerate(raw) if re.match(r"^(?:Repetita\s+post\s+últimum|In\s+ómnibus\s+(?:Domínicis|autem\s+Feriis)|Capitulum\b)", l["t"].strip())),
            None,
        )
    elif hour in ("Terce", "Sext", "None"):
        # Insert Little Hour Psalms RIGHT AFTER Hymn & Antiphon rubric and BEFORE 'Per Annum' / 'Témpore Adventus' / 'Capitulum' / 'Expléto Responsorio'
        split_idx = next(
            (i for i, l in enumerate(raw) if re.match(r"^(?:Per\s+Annum|Témpore\s+Adventus|Capitulum\b|Expléto\s+Responsorio)", l["t"].strip())),
            None,
        )
    elif hour == "Vespers":
        # Insert Vespers 5 Psalms RIGHT AFTER '℣. Deus, in adjutórium.' / Psalm-rubric and BEFORE Capitulum/Hymnus/Magnificat
        split_idx = next(
            (i for i, l in enumerate(raw) if re.match(r"^(?:Repetita\s+vero|Per\s+Annum|Témpore\s+Adventus|Capitulum\b|Hymnus\b|Recitato\s+Versu|Canticum\b)", l["t"].strip())),
            None,
        )

    if split_idx is None or split_idx <= 0 or split_idx >= len(raw):
        return filtered_ord_pages, []

    return _wrap_pages(raw[:split_idx], filtered_ord_pages), _wrap_pages(raw[split_idx:], filtered_ord_pages)


def _slice_psalm_blocks(raw: list[dict]) -> list[dict]:
    """Slice raw Psalter lines cleanly from the first Psalmus/Ant. before it, stopping before any trailing Capitulum/Hymnus/Preces."""
    # Skip any leftover tail from the previous Hour (e.g., Capitulum Gal. 6, 2 at top of None or Capitulum Jer. 17, 14 at top of Sext)
    first_ps = next((i for i, l in enumerate(raw) if re.search(r"\bPsalmus\s+\d+", l["t"])), None)
    if first_ps is None:
        return raw
    # Include up to 3 lines before first Psalmus if an Antiphon heading sits right there
    start = first_ps
    for back in range(1, min(5, first_ps + 1)):
        t_prev = raw[first_ps - back]["t"].strip()
        if re.match(r"^(?:Ant\.|Per\s+Annum\s+Ant\.|Témpore\s+Paschali\s+Ant\.)", t_prev, re.I):
            start = first_ps - back
            break
        if re.match(r"^(?:Capitulum\b|℟\.\s*br\.|Hymnus\b)", t_prev, re.I):
            break
    # Stop cleanly at the FIRST trailing Capitulum / Hymnus / Canticum Zachariae / Magnificat / Preces AFTER the first Psalmus
    end = len(raw)
    for j in range(first_ps + 1, len(raw)):
        t = raw[j]["t"].strip()
        if re.match(r"^(?:Capitulum\b|Cap\.\s+\d|Hymnus\b|Canticum\s+(?:Zachar|beátæ\s+Maríæ)|Repetita\s+integre|Per\s+Annum\s+Ant\.\s+Allelúja,\s*$)", t, re.I):
            end = j
            break
    return raw[start:end]


def select_psalter_pages_for_hour(
    hour: str,
    p_key: str,
    ps_pages: list[dict],
    ctx: dict[str, Any],
) -> tuple[list[dict], str]:
    """Select ONLY the exact Psalms prescribed for `hour` on today's date/season/feast (Liber Usualis style).
    Returns (filtered_pages, psalm_summary_label)."""
    if not ps_pages:
        return [], ""

    raw = _flatten(ps_pages)

    # 1. PRIME (BRV-1942-H03): Select ONLY today's exact 3 (or 4) Psalms!
    if hour == "Prime":
        if p_key == "Dominica":
            # Dominica Prime contains: Ps. 117 (Sunday), Ps. 92 & 99 (Septuagesima-Lent Sun),
            # Ps. 53 (Feasts/Octaves), Ps. 118, i & 118, ii (all), and Symbolum Athanasianum (selected Sundays).
            idx_117 = next((i for i, l in enumerate(raw) if re.match(r"^Psalmus\s+117\b", l["t"])), None)
            idx_92 = next((i for i, l in enumerate(raw) if re.match(r"^Psalmus\s+92\b", l["t"])), None)
            idx_53 = next((i for i, l in enumerate(raw) if re.match(r"^Psalmus\s+53\b", l["t"])), None)
            idx_118_i = next((i for i, l in enumerate(raw) if re.match(r"^Psalmus\s+118,\s*i\b", l["t"])), None)
            idx_sym = next((i for i, l in enumerate(raw) if "Si Athanási" in l["t"] or "Sequens Symbolum" in l["t"] or "Symbolum Athanási" in l["t"]), None)
            idx_cap = next((i for i, l in enumerate(raw) if i > (idx_118_i or 0) and re.match(r"^(?:Per\s+Annum\s+Ant\.|Capitulum\b)", l["t"])), len(raw))

            chosen: list[dict] = []
            # Festive Prime (any Feast/Octave/non-Sunday using Dominica Prime, e.g. 2027-01-01 Circumcision!): Ps. 53 + 118(i) + 118(ii)
            if ctx["is_feast"] or not ctx["is_sunday"]:
                if idx_53 is not None and idx_118_i is not None:
                    chosen.extend(raw[idx_53:idx_118_i])
                lbl = "Ps. 53, 118 (i–ii) · Festive Prime"
            # Septuagesima–Palm Sunday: Ps. 92 + Ps. 99 + Ps. 118(i) + Ps. 118(ii)
            elif ctx["season"] == "Septuagesima_Quadragesima":
                if idx_92 is not None and idx_53 is not None:
                    chosen.extend(raw[idx_92:idx_53])
                lbl = "Ps. 92, 99, 118 (i–ii) · Penitential Sunday Prime"
            # Sunday outside Septuagesima–Lent: Ps. 117 + Ps. 118(i) + Ps. 118(ii)
            else:
                if idx_117 is not None and idx_92 is not None:
                    chosen.extend(raw[idx_117:idx_92])
                lbl = "Ps. 117, 118 (i–ii) · Sunday Prime"

            # Append Ps. 118(i) & Ps. 118(ii) completely (up to Symbolum Athanasianum or Capitulum)
            if idx_118_i is not None:
                stop_118 = idx_sym if idx_sym is not None else idx_cap
                chosen.extend(raw[idx_118_i:stop_118])

            # Append Symbolum Athanasianum ONLY when ordotools sets office.prime.athanasian == True!
            if ctx["prime_athanasian"] and idx_sym is not None:
                chosen.extend(raw[idx_sym:idx_cap])
                lbl += " + Symbolum Athanasianum"

            if chosen:
                return _wrap_pages(chosen, ps_pages), lbl
        else:
            # Weekday Prime (Feria II..Sabbato): 3 weekday Psalms (+ optional 4th Psalm ONLY on penitential Schema II Ferias!)
            sliced = _slice_psalm_blocks(raw)
            # Detect the 4th penitential Schema-II extra Psalm (Ps. 46 Mon, 95 Tue/Wed, 97 Thu, 98 Fri, 149 Sat)
            extra_ps_map = {
                "Feria_II": r"^Psalmus\s+46\b",
                "Feria_III": r"^Psalmus\s+95\b",
                "Feria_IV": r"^Psalmus\s+95\b",
                "Feria_V": r"^Psalmus\s+97\b",
                "Feria_VI": r"^Psalmus\s+98\b",
                "Sabbato": r"^Psalmus\s+149\b",
            }
            use_4th = (ctx["is_feria"] and ctx["lauds_scheme"] == "B" and ctx["season"] in ("Adventus", "Septuagesima_Quadragesima"))
            pat_4th = extra_ps_map.get(p_key)
            if not use_4th and pat_4th:
                idx_4 = next((i for i, l in enumerate(sliced) if re.match(pat_4th, l["t"])), None)
                if idx_4 is not None:
                    # Also strip the short rubric right before the 4th Psalm ("Quando adhibetur posterius Laudum schema...")
                    cut = idx_4
                    for back in range(1, min(6, idx_4 + 1)):
                        if re.search(r"(?:Quando|postérius|schema|Laudum)", sliced[idx_4 - back]["t"], re.I):
                            cut = idx_4 - back
                    sliced = sliced[:cut]
            ps_names = [l["t"].strip() for l in sliced if re.match(r"^Psalmus\s+\d+", l["t"].strip())]
            lbl = ", ".join(ps_names[:4]) or f"{p_key.replace('_', ' ')} Prime Psalms"
            return _wrap_pages(sliced, ps_pages), lbl

    # 2. LAUDS (BRV-1942-H02): Select Schema I vs Schema II cleanly!
    if hour == "Lauds":
        if p_key == "Dominica":
            idx_sch2 = next((i for i, l in enumerate(raw) if re.match(r"^Psalmus\s+50\b", l["t"])), None)
            use_sch2 = (ctx["season"] == "Septuagesima_Quadragesima" and ctx["is_sunday"] and not ctx["is_feast"])
            if use_sch2 and idx_sch2 is not None:
                sliced = _slice_psalm_blocks(raw[idx_sch2:])
                return _wrap_pages(sliced, ps_pages), "Lauds Schema II · Ps. 50, 117, 62, Benedícite, 148"
            else:
                part1 = raw[:idx_sch2] if idx_sch2 is not None else raw
                sliced = _slice_psalm_blocks(part1)
                return _wrap_pages(sliced, ps_pages), "Lauds Schema I · Ps. 92, 99, 62, Benedícite, 148"
        else:
            # Weekday Lauds: check if Schema II (Ps. 50) appears in the second half
            idx_50 = next((i for i, l in enumerate(raw) if i > 40 and re.match(r"^Psalmus\s+50\b", l["t"])), None)
            use_sch2 = (ctx["is_feria"] and ctx["lauds_scheme"] == "B" and ctx["season"] in ("Adventus", "Septuagesima_Quadragesima"))
            if use_sch2 and idx_50 is not None:
                sliced = _slice_psalm_blocks(raw[idx_50:])
                return _wrap_pages(sliced, ps_pages), f"{p_key.replace('_', ' ')} Lauds Schema II (Penitential)"
            else:
                part1 = raw[:idx_50] if idx_50 is not None else raw
                sliced = _slice_psalm_blocks(part1)
                return _wrap_pages(sliced, ps_pages), f"{p_key.replace('_', ' ')} Lauds Psalms & Canticle"

    # 3. TERCE, SEXT, NONE, VESPERS: Strip any previous-hour tail & trailing duplicate Capitulum!
    if hour in ("Terce", "Sext", "None", "Vespers"):
        sliced = _slice_psalm_blocks(raw)
        ps_names = [l["t"].strip() for l in sliced if re.match(r"^Psalmus\s+\d+", l["t"].strip())]
        lbl = ", ".join(ps_names[:5]) if ps_names else f"{p_key.replace('_', ' ')} {hour} Psalms"
        return _wrap_pages(sliced, ps_pages), lbl

    # 4. MATINS: Return complete weekday Matins Psalms
    return ps_pages, f"{p_key.replace('_', ' ')} Matins Psalms"

