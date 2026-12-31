#!/usr/bin/env python3
"""
build_proper_registry.py — Canonical Serial ID Architecture for the 1942 Breviarium Romanum.

Constructs and validates the complete serialized skeleton and proper registries:
  1. 8 Canonical Hours + Ante/Post Officium Skeletons (BRV-1942-H00 .. BRV-1942-H08)
     with granular slot & sub-slot serial IDs anchored to the 1942 Ordinarium scans
     (Pars Hiemalis, pp. 2–34) and ordotools Divino Afflatu rubrics.
  2. Weekly Psalter Registry (BRV-1942-P01 .. BRV-1942-P07 x H01..H08).
  3. Common of Saints & Bound-In Supplements Registry (BRV-1942-C01 .. C12, SUP-001 .. SUP-003).
  4. Temporal Daily Propers Registry (BRV-1942-T01 .. T07) covering every Sunday, feria,
     vigil, octave, Ember Day, major movable feast, and resumed Sunday across ordotools
     and the 1942 Proprium de Tempore scans.
  5. Sanctoral Daily Propers Registry (BRV-1942-S01 .. S12) covering every fixed-date feast,
     octave, vigil, and supplement across ordotools (2025–2030 + roman.yaml) and all 252
     scanned 1942 Proprium Sanctorum dates.
  6. Direct O(1) ordotools_id -> BRV-1942 serial_id resolver map & updates to
     hours/<Hour>/ordinary/00-skeleton.{json,md}.

Primary text authority: 1942 scanned corpus (corpus_1942/).
Calendar authority:     ordotools (Divino Afflatu pre-1955 rubrics).
Side reference only:    Divinum Officium (1954) section keys & filenames (never substituted).
"""
from __future__ import annotations

import collections
import json
import re
import unicodedata
from pathlib import Path
from office_profiles import (
    SPECIAL_OVERRIDE_SLOTS,
    build_office_profiles,
    resolve_profile_for_calendar_day,
    resolve_profile_for_sanctoral,
    resolve_profile_for_temporal,
)

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_DIR = ROOT / "corpus_1942"
CAL_DIR = ROOT / "docs" / "data" / "calendar"
HOURS_DIR = ROOT / "hours"
DO_LATIN = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin"
REG_DIR = CORPUS_DIR / "registry"
DOCS_REG_DIR = ROOT / "docs" / "data" / "registry"
ORDOTOOLS_DIR = Path("/Users/danielmichael/ordotools")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STOPWORDS = {
    "in", "de", "ad", "et", "cum", "pro", "post", "ante", "die", "diei", "festo",
    "infra", "octavam", "octava", "sancti", "sanctae", "sanctorum", "beatae",
    "mariae", "virginis", "domini", "nostri", "jesu", "christi", "episcopi",
    "confessoris", "martyris", "martyrum", "papae", "abbatis", "doctoris",
    "ecclesiae", "apostoli", "evangelistae", "feria", "dominica", "sabbato",
    "duplex", "semiduplex", "simplex", "classis", "majus", "minor", "ec", "em",
    "ecd", "pm", "mm", "ap", "ev", "abb", "vm", "dnjc", "bmv", "ea", "oct",
}

MONTH_NAMES_LA = {
    "01": "Januarius", "02": "Februarius", "03": "Martius", "04": "Aprilis",
    "05": "Majus", "06": "Junius", "07": "Julius", "08": "Augustus",
    "09": "September", "10": "October", "11": "November", "12": "December",
}

SEASON_META = {
    "T01": {"season": "Adventus", "latin": "Tempus Adventus", "english": "Advent", "corpus_key": "Adventus"},
    "T02": {"season": "Nativitas", "latin": "Tempus Nativitatis", "english": "Christmastide", "corpus_key": "Nativitas"},
    "T03": {"season": "Epiphania", "latin": "Tempus post Epiphaniam", "english": "Time after Epiphany", "corpus_key": "Epiphania"},
    "T04": {"season": "Septuagesima", "latin": "Tempus Septuagesimæ", "english": "Septuagesima", "corpus_key": "Septuagesima_Quadragesima"},
    "T05": {"season": "Quadragesima", "latin": "Tempus Quadragesimæ et Passionis", "english": "Lent and Passiontide", "corpus_key": "Septuagesima_Quadragesima"},
    "T06": {"season": "Pascha", "latin": "Tempus Paschale", "english": "Paschaltide", "corpus_key": "Pascha"},
    "T07": {"season": "Pentecoste_Post_Pentecosten", "latin": "Tempus Pentecostes et post Pentecosten", "english": "Pentecost and Time after Pentecost", "corpus_key": "Pentecoste_Post_Pentecosten"},
}

POST_1942_IDS = {
    "piix": "S. Pius X canonized in 1954 (absent from 1942 main printing; 1942 Breviary keeps the Feria on 3 September).",
}

SUPPLEMENT_MAP = {
    "assumptione": ("BRV-1942-SUP-001", "Assumption_1950", "confirmed_1942_plus_supplement"),
    "immaculaticordis": ("BRV-1942-SUP-002", "Immaculate_Heart", "supplement_only"),
    "mariaevirginisreginae": ("BRV-1942-SUP-003", "Queenship_BMV_1954", "bound_insert"),
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def keywords(s: str) -> list[str]:
    toks = re.findall(r"[a-z]{3,}", norm(s))
    return [t for t in toks if t not in STOPWORDS]


def cite_span(pages: list[dict]) -> dict | None:
    if not pages:
        return None
    by_vol = collections.OrderedDict()
    for p in pages:
        by_vol.setdefault(p["volume"], []).append(p)
    spans = []
    cite_parts = []
    for vol, vpages in by_vol.items():
        vt = vpages[0].get("vol_title", vol)
        prts = [x["printed_page"] for x in vpages if x.get("printed_page") is not None]
        pdfs = [x["pdf_page"] for x in vpages if x.get("pdf_page") is not None]
        src = vpages[0].get("source", "1942")
        if prts:
            lo, hi = min(prts), max(prts)
            pg = f"p. {lo}" if lo == hi else f"pp. {lo}–{hi}"
        else:
            lo, hi = min(pdfs), max(pdfs)
            pg = f"PDF p. {lo}" if lo == hi else f"PDF pp. {lo}–{hi}"
        prefix = "Bound Insert · " if src == "bound_insert" else "Supplement · " if src == "supplement" else ""
        cite_parts.append(f"{prefix}{vt}, {pg}")
        spans.append({
            "volume": vol,
            "source": src,
            "page_count": len(vpages),
            "printed_pages": [min(prts), max(prts)] if prts else None,
            "pdf_pages": [min(pdfs), max(pdfs)] if pdfs else None,
        })
    return {
        "citation": " · ".join(cite_parts),
        "total_pages": len(pages),
        "spans": spans,
    }


def tidy_la(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"\bDNJC\b", "D. N. J. C.", s)
    s = re.sub(r"\bBMV\b", "B. M. V.", s)
    s = re.sub(r"\bS\s", "S. ", s)
    s = re.sub(r"\bSS\s", "SS. ", s)
    s = re.sub(r"\bSs\s", "SS. ", s)
    s = re.sub(r"\bB\s", "B. ", s)
    s = re.sub(r"\bAp\b", "Apostoli", s)
    s = re.sub(r"\bEv\b", "Evangelistæ", s)
    s = re.sub(r"\bEM\b", "Episcopi et Martyris", s)
    s = re.sub(r"\bMm\b", "Martyrum", s)
    s = re.sub(r"\bEC\b", "Episcopi et Confessoris", s)
    s = re.sub(r"\bECD\b", "Episcopi, Confessoris et Ecclesiæ Doctoris", s)
    s = re.sub(r"\bEcD\b", "Ecclesiæ Doctoris", s)
    s = re.sub(r"\bPM\b", "Papæ et Martyris", s)
    s = re.sub(r"\bPC\b", "Papæ et Confessoris", s)
    s = re.sub(r"\bVM\b", "Virginis et Martyris", s)
    s = re.sub(r"\bAbb\b", "Abbatis", s)
    if re.match(r"(S\.|SS\.|B\.)\s", s):
        s = re.sub(r"\sC$", " Confessoris", s)
        s = re.sub(r"\sM$", " Martyris", s)
        s = re.sub(r"\sV$", " Virginis", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# 1. Canonical 8-Hour + Ante/Post Office Skeletons (BRV-1942-H00 .. H08)
# ---------------------------------------------------------------------------

def build_hours_skeleton(corpus: dict) -> dict:
    """Canonical Pre-1955 Roman Breviary skeleton for all 8 Hours + Ante/Post with serial IDs."""

    def ord_cite(hkey: str) -> dict | None:
        return cite_span(corpus["Ordinarium"].get(hkey, {}).get("pages", []))

    hours_spec = [
        {
            "serial_id": "BRV-1942-H00",
            "hour_code": "H00",
            "hour": "Ante_Post",
            "order": 0,
            "latin_name": "Orationes ante et post Divinum Officium",
            "english_name": "Prayers Before and After the Divine Office",
            "ordinarium_1942": ord_cite("Ante_Post"),
            "slots": [
                {
                    "serial_id": "BRV-1942-H00-010",
                    "slot": "ante_officium",
                    "title_la": "Aperi, Dómine, os meum (Oratio ante Divinum Officium)",
                    "title_en": "Opening Prayer before the Divine Office",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Ante_Post",
                    "ordotools_rule": "always",
                    "do_section_ref": "Psalterium/Common/Prayers:Ante",
                },
                {
                    "serial_id": "BRV-1942-H00-020",
                    "slot": "post_officium",
                    "title_la": "Sacrosánctæ et indivíduæ Trinitáti (Oratio post Divinum Officium)",
                    "title_en": "Closing Prayer after the Divine Office",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Ante_Post",
                    "ordotools_rule": "always",
                    "do_section_ref": "Psalterium/Common/Prayers:Post",
                },
            ],
        },
        {
            "serial_id": "BRV-1942-H01",
            "hour_code": "H01",
            "hour": "Matins",
            "order": 1,
            "latin_name": "Ad Matutinum",
            "english_name": "Matins",
            "ordinarium_1942": ord_cite("Matins"),
            "slots": [
                {
                    "serial_id": "BRV-1942-H01-010",
                    "slot": "opening_secret",
                    "title_la": "Pater noster, Ave María, Credo (secreto)",
                    "title_en": "Silent Opening Prayers",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Matins",
                    "ordotools_rule": "omitted_triduum",
                    "do_section_ref": "Psalterium/Common/Prayers:Pater Ave Credo",
                },
                {
                    "serial_id": "BRV-1942-H01-020",
                    "slot": "domine_labia",
                    "title_la": "℣. Dómine, lábia mea apéries. ℟. Et os meum annuntiábit laudem tuam.",
                    "title_en": "Opening Versicle of Matins",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Matins",
                    "ordotools_rule": "omitted_triduum",
                    "do_section_ref": "Psalterium/Common/Prayers:Domine labia",
                },
                {
                    "serial_id": "BRV-1942-H01-030",
                    "slot": "deus_in_adjutorium",
                    "title_la": "℣. Deus, in adjutórium · Glória Patri · Allelúja / Laus tibi, Dómine",
                    "title_en": "Deus in adjutorium & Seasonal Acclamation",
                    "mutability": "seasonal_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Matins",
                    "ordotools_rule": "season:Septuagesima_to_Easter->Laus_tibi;else->Alleluia",
                    "do_section_ref": "Psalterium/Common/Prayers:Deus in adjutorium",
                },
                {
                    "serial_id": "BRV-1942-H01-040",
                    "slot": "invitatory",
                    "title_la": "Invitatorium & Psalmus 94 (Veníte, exsultémus Dómino)",
                    "title_en": "Invitatory Antiphon & Psalm 94",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "proper_if_given_else_commune_else_psalter",
                    "do_section_ref": "[Invit]",
                },
                {
                    "serial_id": "BRV-1942-H01-050",
                    "slot": "hymn",
                    "title_la": "Hymnus ad Matutinum",
                    "title_en": "Matins Hymn (with seasonal Doxology when prescribed)",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.doxology.day",
                    "do_section_ref": "[Hymnus Matutinum]",
                },
                {
                    "serial_id": "BRV-1942-H01-060",
                    "slot": "nocturn_1",
                    "title_la": "In I. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones, Lectiones I–III & Responsoria I–III)",
                    "title_en": "First Nocturn",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.matins.nocturns>=1 (3 ps on feasts/Sundays noct I; 9 or 12 ps in 1-nocturn ferial/simple offices)",
                    "do_section_ref": "[Ant Matutinum], [Nocturn 1 Versum], [Lectio1..3], [Responsory1..3]",
                    "subslots": [
                        {"serial_id": "BRV-1942-H01-060.01", "slot": "n1_psalmody", "title_la": "Antiphonæ & Psalmi I. Nocturni", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Matutinum]"},
                        {"serial_id": "BRV-1942-H01-060.02", "slot": "n1_versus", "title_la": "Versus I. Nocturni (℣. et ℟.)", "mutability": "proper_or_psalter", "do_section_ref": "[Nocturn 1 Versum]"},
                        {"serial_id": "BRV-1942-H01-060.03", "slot": "n1_pater_absolutio", "title_la": "Pater noster · Absolutio I (Exáudi, Dómine)", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-060.04", "slot": "n1_benedictiones", "title_la": "Jube, domne · Benedictiones I–III", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-060.05", "slot": "lectio_1", "title_la": "Lectio I (Scriptura occurrens / Propria) & Responsorium I", "mutability": "proper_daily", "do_section_ref": "[Lectio1], [Responsory1]"},
                        {"serial_id": "BRV-1942-H01-060.06", "slot": "lectio_2", "title_la": "Lectio II & Responsorium II", "mutability": "proper_daily", "do_section_ref": "[Lectio2], [Responsory2]"},
                        {"serial_id": "BRV-1942-H01-060.07", "slot": "lectio_3", "title_la": "Lectio III & Responsorium III", "mutability": "proper_daily", "do_section_ref": "[Lectio3], [Responsory3]"},
                    ],
                },
                {
                    "serial_id": "BRV-1942-H01-070",
                    "slot": "nocturn_2",
                    "title_la": "In II. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones, Lectiones IV–VI & Responsoria IV–VI)",
                    "title_en": "Second Nocturn (9-lesson offices)",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.matins.nocturns==3",
                    "do_section_ref": "[Nocturn 2 Versum], [Lectio4..6], [Responsory4..6]",
                    "subslots": [
                        {"serial_id": "BRV-1942-H01-070.01", "slot": "n2_psalmody", "title_la": "Antiphonæ & Psalmi II. Nocturni", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Matutinum]"},
                        {"serial_id": "BRV-1942-H01-070.02", "slot": "n2_versus", "title_la": "Versus II. Nocturni (℣. et ℟.)", "mutability": "proper_or_psalter", "do_section_ref": "[Nocturn 2 Versum]"},
                        {"serial_id": "BRV-1942-H01-070.03", "slot": "n2_pater_absolutio", "title_la": "Pater noster · Absolutio II (Ipsíus píetas)", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-070.04", "slot": "n2_benedictiones", "title_la": "Jube, domne · Benedictiones IV–VI", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-070.05", "slot": "lectio_4", "title_la": "Lectio IV (Sermo Patrum / Historia Sancti) & Responsorium IV", "mutability": "proper_daily", "do_section_ref": "[Lectio4], [Responsory4]"},
                        {"serial_id": "BRV-1942-H01-070.06", "slot": "lectio_5", "title_la": "Lectio V & Responsorium V", "mutability": "proper_daily", "do_section_ref": "[Lectio5], [Responsory5]"},
                        {"serial_id": "BRV-1942-H01-070.07", "slot": "lectio_6", "title_la": "Lectio VI & Responsorium VI", "mutability": "proper_daily", "do_section_ref": "[Lectio6], [Responsory6]"},
                    ],
                },
                {
                    "serial_id": "BRV-1942-H01-080",
                    "slot": "nocturn_3",
                    "title_la": "In III. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones Evangelicæ, Lectiones VII–IX & Responsoria VII–IX)",
                    "title_en": "Third Nocturn (9-lesson offices)",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.matins.nocturns==3",
                    "do_section_ref": "[Nocturn 3 Versum], [Lectio7..9], [Lectio93], [Lectio94], [Responsory7..9]",
                    "subslots": [
                        {"serial_id": "BRV-1942-H01-080.01", "slot": "n3_psalmody", "title_la": "Antiphonæ & Psalmi III. Nocturni", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Matutinum]"},
                        {"serial_id": "BRV-1942-H01-080.02", "slot": "n3_versus", "title_la": "Versus III. Nocturni (℣. et ℟.)", "mutability": "proper_or_psalter", "do_section_ref": "[Nocturn 3 Versum]"},
                        {"serial_id": "BRV-1942-H01-080.03", "slot": "n3_pater_absolutio", "title_la": "Pater noster · Absolutio III (A vínculis)", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-080.04", "slot": "n3_benedictiones", "title_la": "Jube, domne · Benedictiones VII–IX (Evangélica léctio...)", "mutability": "weekly_ordinary", "do_section_ref": "Psalterium/Benedictions"},
                        {"serial_id": "BRV-1942-H01-080.05", "slot": "lectio_7", "title_la": "Lectio VII (Evangélium & Homilía) & Responsorium VII", "mutability": "proper_daily", "do_section_ref": "[Lectio7], [Responsory7]"},
                        {"serial_id": "BRV-1942-H01-080.06", "slot": "lectio_8", "title_la": "Lectio VIII & Responsorium VIII", "mutability": "proper_daily", "do_section_ref": "[Lectio8], [Responsory8]"},
                        {"serial_id": "BRV-1942-H01-080.07", "slot": "lectio_9", "title_la": "Lectio IX (vel Lectio IX commemorata / contracta) & Responsorium IX (si non dicitur Te Deum)", "mutability": "proper_daily", "do_section_ref": "[Lectio9], [Lectio93], [Lectio94], [Responsory9]"},
                    ],
                },
                {
                    "serial_id": "BRV-1942-H01-090",
                    "slot": "te_deum",
                    "title_la": "Hymnus Te Deum laudámus (quando præscribitur)",
                    "title_en": "Te Deum (omitted on penitential Sundays/Ferias/Vigils)",
                    "mutability": "conditional_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Matins",
                    "ordotools_rule": "te_deum_rubric",
                    "do_section_ref": "Psalterium/Common/Prayers:Te Deum",
                },
                {
                    "serial_id": "BRV-1942-H01-100",
                    "slot": "conclusion_if_separated",
                    "title_la": "Conclusio Matutini (si separetur a Laudibus: Dóminus vobíscum · Oratio · Benedicámus)",
                    "title_en": "Conclusion of Matins (only when separated from Lauds)",
                    "mutability": "conditional_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Matins",
                    "ordotools_rule": "if_separated_from_lauds",
                    "do_section_ref": "Ordinarium/Matutinum",
                },
            ],
        },
        {
            "serial_id": "BRV-1942-H02",
            "hour_code": "H02",
            "hour": "Lauds",
            "order": 2,
            "latin_name": "Ad Laudes",
            "english_name": "Lauds",
            "ordinarium_1942": ord_cite("Lauds"),
            "slots": [
                {
                    "serial_id": "BRV-1942-H02-010",
                    "slot": "deus_in_adjutorium",
                    "title_la": "(Pater, Ave si separatur) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi",
                    "title_en": "Opening & Deus in adjutorium",
                    "mutability": "seasonal_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Lauds",
                    "ordotools_rule": "season_acclamation",
                    "do_section_ref": "Psalterium/Common/Prayers:Deus in adjutorium",
                },
                {
                    "serial_id": "BRV-1942-H02-020",
                    "slot": "psalmody",
                    "title_la": "5 Antiphonæ et 5 Psalmi / Canticum Veteris Testamenti (Laudes I vel Laudes II)",
                    "title_en": "Lauds Psalmody (5 Antiphons, 4 Psalms & 1 OT Canticle)",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.psalter.Lauds (Scheme A=Dominica, Scheme B=weekday; penitential=Lauds II)",
                    "do_section_ref": "[Ant Laudes]",
                    "subslots": [
                        {"serial_id": "BRV-1942-H02-020.01", "slot": "lauds_ps1", "title_la": "Antiphona I & Psalmus I", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:1"},
                        {"serial_id": "BRV-1942-H02-020.02", "slot": "lauds_ps2", "title_la": "Antiphona II & Psalmus II", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:2"},
                        {"serial_id": "BRV-1942-H02-020.03", "slot": "lauds_ps3", "title_la": "Antiphona III & Psalmus III", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:3"},
                        {"serial_id": "BRV-1942-H02-020.04", "slot": "lauds_cant", "title_la": "Antiphona IV & Canticum Veteris Testamenti", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:4"},
                        {"serial_id": "BRV-1942-H02-020.05", "slot": "lauds_ps5", "title_la": "Antiphona V & Psalmus Laudate", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:5"},
                    ],
                },
                {
                    "serial_id": "BRV-1942-H02-030",
                    "slot": "capitulum",
                    "title_la": "Capítulum ad Laudes",
                    "title_en": "Little Chapter",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "proper_else_commune_else_psalter",
                    "do_section_ref": "[Capitulum Laudes]",
                },
                {
                    "serial_id": "BRV-1942-H02-040",
                    "slot": "hymn",
                    "title_la": "Hymnus ad Laudes",
                    "title_en": "Lauds Hymn (with seasonal Doxology)",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.doxology.day",
                    "do_section_ref": "[Hymnus Laudes]",
                },
                {
                    "serial_id": "BRV-1942-H02-050",
                    "slot": "versus",
                    "title_la": "Versus ad Laudes (℣. et ℟.)",
                    "title_en": "Versicle and Response",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "proper_else_commune_else_psalter",
                    "do_section_ref": "[Versum 2]",
                },
                {
                    "serial_id": "BRV-1942-H02-060",
                    "slot": "benedictus",
                    "title_la": "Antiphona ad Benedíctus & Canticum Zachariæ (Luc. 1:68–79)",
                    "title_en": "Benedictus Antiphon & Canticle of Zachary",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "proper_daily",
                    "do_section_ref": "[Ant 2]",
                },
                {
                    "serial_id": "BRV-1942-H02-070",
                    "slot": "preces",
                    "title_la": "Preces Feriales (quando præscribuntur)",
                    "title_en": "Ferial Preces",
                    "mutability": "conditional_ordinary",
                    "fixed": False,
                    "source_layer": "Ordinarium/Lauds|Psalterium",
                    "ordotools_rule": "office.prime.preces=='feriales'",
                    "do_section_ref": "Psalterium/Common/Prayers:Preces feriales",
                },
                {
                    "serial_id": "BRV-1942-H02-080",
                    "slot": "oratio",
                    "title_la": "Dóminus vobíscum · Oratio (Collecta diei)",
                    "title_en": "Collect of the Day",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Commune",
                    "ordotools_rule": "primary.id",
                    "do_section_ref": "[Oratio], [Oratio 2]",
                },
                {
                    "serial_id": "BRV-1942-H02-090",
                    "slot": "commemorations_suffrage",
                    "title_la": "Commemorationes & Suffragium de omnibus Sanctis / Commemoratio de Cruce",
                    "title_en": "Commemorations & Suffrage",
                    "mutability": "proper_daily",
                    "fixed": False,
                    "source_layer": "Proprium|Ordinarium/Lauds",
                    "ordotools_rule": "office.lauds_coms + office.suffrage",
                    "do_section_ref": "commemorations + Suffragium",
                },
                {
                    "serial_id": "BRV-1942-H02-100",
                    "slot": "conclusion",
                    "title_la": "Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ · (Antiphona B.M.V. si terminatur Chorus)",
                    "title_en": "Conclusion of Lauds",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Lauds",
                    "ordotools_rule": "always",
                    "do_section_ref": "Ordinarium/Laudes",
                },
            ],
        },
        {
            "serial_id": "BRV-1942-H03",
            "hour_code": "H03",
            "hour": "Prime",
            "order": 3,
            "latin_name": "Ad Primam",
            "english_name": "Prime",
            "ordinarium_1942": ord_cite("Prime"),
            "slots": [
                {
                    "serial_id": "BRV-1942-H03-010",
                    "slot": "opening_secret",
                    "title_la": "Pater, Ave, Credo (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi",
                    "title_en": "Opening Prayers & Deus in adjutorium",
                    "mutability": "seasonal_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "season_acclamation",
                    "do_section_ref": "Ordinarium/Prima",
                },
                {
                    "serial_id": "BRV-1942-H03-020",
                    "slot": "hymn",
                    "title_la": "Hymnus: Jam lucis orto sídere (cum Doxologia temporis)",
                    "title_en": "Prime Hymn Jam lucis orto sidere",
                    "mutability": "fixed_with_doxology",
                    "fixed": True,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "office.doxology.day",
                    "do_section_ref": "Psalterium/Common/Prayers:Hymnus Prima",
                },
                {
                    "serial_id": "BRV-1942-H03-030",
                    "slot": "psalmody",
                    "title_la": "Antiphona, Psalmi ad Primam & Symbolum Athanasianum (quando præscribitur)",
                    "title_en": "Prime Psalmody & Athanasian Creed",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Psalterium|Ordinarium/Prime",
                    "ordotools_rule": "office.psalter.Prime + office.prime.athanasian",
                    "do_section_ref": "[Ant Laudes]:1 + Psalterium/Psalmi Prima",
                    "subslots": [
                        {"serial_id": "BRV-1942-H03-030.01", "slot": "prime_antiphon", "title_la": "Antiphona ad Primam (1a Laudum in Festis, alias de Psalterio)", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Laudes]:1"},
                        {"serial_id": "BRV-1942-H03-030.02", "slot": "prime_psalms", "title_la": "Psalmi ad Primam (3 Psalmi/Divisiones juxta Schema A vel B)", "mutability": "weekly_psalter", "do_section_ref": "Psalterium/Psalmi"},
                        {"serial_id": "BRV-1942-H03-030.03", "slot": "athanasian_creed", "title_la": "Symbolum S. Athanasii: Quicúmque vult (Dominicis post Epiph./Pent. et Trinitatis)", "mutability": "conditional_ordinary", "do_section_ref": "Psalterium/Common/Prayers:Quicumque"},
                    ],
                },
                {
                    "serial_id": "BRV-1942-H03-040",
                    "slot": "capitulum",
                    "title_la": "Capítulum: Regi sæculórum (Dominica/Festa) vel Pacem et veritátem (Feria)",
                    "title_en": "Prime Little Chapter",
                    "mutability": "scheme_ordinary",
                    "fixed": False,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "feast_or_sunday->Regi_saeculorum;feria->Pacem_et_veritatem",
                    "do_section_ref": "Ordinarium/Prima:Capitulum",
                },
                {
                    "serial_id": "BRV-1942-H03-050",
                    "slot": "responsorium_breve",
                    "title_la": "Responsorium breve: Christe, Fili Dei vivi (cum Versu mutabili mtv) & ℣. Exsúrge, Christe",
                    "title_en": "Prime Short Responsory (with seasonal versicle)",
                    "mutability": "seasonal_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "office.mtv",
                    "do_section_ref": "Ordinarium/Prima:Responsory",
                },
                {
                    "serial_id": "BRV-1942-H03-060",
                    "slot": "preces",
                    "title_la": "Preces Dominicales vel Feriales (Kyrie, Pater, Credo, Confíteor, Misereátur, Indulgéntiam)",
                    "title_en": "Dominical or Ferial Preces at Prime",
                    "mutability": "conditional_ordinary",
                    "fixed": False,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "office.prime.preces",
                    "do_section_ref": "Ordinarium/Prima:Preces",
                },
                {
                    "serial_id": "BRV-1942-H03-070",
                    "slot": "oratio",
                    "title_la": "Dóminus vobíscum · Oratio: Dómine Deus omnípotens · Benedicámus Dómino",
                    "title_en": "Prime Collect",
                    "mutability": "fixed_ordinary",
                    "fixed": True,
                    "source_layer": "Ordinarium/Prime",
                    "ordotools_rule": "always",
                    "do_section_ref": "Ordinarium/Prima:Oratio",
                },
                {
                    "serial_id": "BRV-1942-H03-080",
                    "slot": "officium_capituli",
                    "title_la": "Officium Capituli (Martyrologium, Pretiósa, Sancta María, Dirígere, Lectio brevis, Conclusio)",
                    "title_en": "Office of the Chapter",
                    "mutability": "seasonal_or_proper",
                    "fixed": False,
                    "source_layer": "Ordinarium/Prime|Proprium|External_Martyrologium",
                    "ordotools_rule": "office.scheme + season",
                    "do_section_ref": "[Lectio Prima] + Martyrologium",
                    "subslots": [
                        {"serial_id": "BRV-1942-H03-080.01", "slot": "martyrologium", "title_la": "Martyrologium (ex libro separato Martyrologii Romani)", "mutability": "external_martyrology", "do_section_ref": "Martyrologium/MM-DD"},
                        {"serial_id": "BRV-1942-H03-080.02", "slot": "pretiosa_dirigere", "title_la": "Pretiósa · Sancta María · Deus in adjutórium (ter) · Réspice · Dirígere et sanctificáre", "mutability": "fixed_ordinary", "do_section_ref": "Ordinarium/Prima:Pretiosa"},
                        {"serial_id": "BRV-1942-H03-080.03", "slot": "lectio_brevis", "title_la": "Jube, domne · Benedictio (Dies et actus) · Lectio Brevis (de Tempore vel de Festo)", "mutability": "seasonal_or_proper", "do_section_ref": "[Lectio Prima]"},
                        {"serial_id": "BRV-1942-H03-080.04", "slot": "prime_conclusion", "title_la": "Adjutórium nostrum · Benedícite · Dóminus nos benedícat", "mutability": "fixed_ordinary", "do_section_ref": "Ordinarium/Prima:Conclusio"},
                    ],
                },
            ],
        },
        {
            "serial_id": "BRV-1942-H04",
            "hour_code": "H04",
            "hour": "Terce",
            "order": 4,
            "latin_name": "Ad Tertiam",
            "english_name": "Terce",
            "ordinarium_1942": ord_cite("Terce"),
            "slots": [
                {"serial_id": "BRV-1942-H04-010", "slot": "opening_secret", "title_la": "Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi", "title_en": "Opening & Deus in adjutorium", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/Terce", "ordotools_rule": "season_acclamation", "do_section_ref": "Ordinarium/Tertia"},
                {"serial_id": "BRV-1942-H04-020", "slot": "hymn", "title_la": "Hymnus: Nunc Sancte nobis Spíritus (vel Veni Creator in Pentecoste; cum Doxologia)", "title_en": "Terce Hymn", "mutability": "fixed_with_doxology", "fixed": True, "source_layer": "Ordinarium/Terce|Proprium", "ordotools_rule": "office.doxology.day (Pentecost->Veni_Creator)", "do_section_ref": "Psalterium/Common/Prayers:Hymnus Tertia"},
                {"serial_id": "BRV-1942-H04-030", "slot": "psalmody", "title_la": "Antiphona (2a Laudum in Festis) & 3 Divisiones Psalmorum", "title_en": "Terce Antiphon & 3 Psalm Divisions", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Psalterium", "ordotools_rule": "office.psalter.Terce", "do_section_ref": "[Ant Laudes]:2 + Psalterium/Psalmi"},
                {"serial_id": "BRV-1942-H04-040", "slot": "capitulum", "title_la": "Capítulum ad Tertiam (ut ad Laudes)", "title_en": "Terce Little Chapter", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Capitulum Laudes], [Capitulum Tertia]"},
                {"serial_id": "BRV-1942-H04-050", "slot": "responsorium_breve", "title_la": "Responsorium breve & Versus ad Tertiam", "title_en": "Terce Short Responsory & Versicle", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Responsory Breve Tertia]"},
                {"serial_id": "BRV-1942-H04-060", "slot": "preces", "title_la": "Preces Feriales (quando præscribuntur)", "title_en": "Ferial Preces", "mutability": "conditional_ordinary", "fixed": False, "source_layer": "Ordinarium/Terce", "ordotools_rule": "office.prime.preces=='feriales'", "do_section_ref": "Psalterium/Common/Prayers:Preces feriales"},
                {"serial_id": "BRV-1942-H04-070", "slot": "oratio", "title_la": "Dóminus vobíscum · Oratio (Collecta diei)", "title_en": "Collect of the Day", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Commune", "ordotools_rule": "primary.id", "do_section_ref": "[Oratio]"},
                {"serial_id": "BRV-1942-H04-080", "slot": "conclusion", "title_la": "Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ", "title_en": "Conclusion of Terce", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Terce", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Tertia"},
            ],
        },
        {
            "serial_id": "BRV-1942-H05",
            "hour_code": "H05",
            "hour": "Sext",
            "order": 5,
            "latin_name": "Ad Sextam",
            "english_name": "Sext",
            "ordinarium_1942": ord_cite("Sext"),
            "slots": [
                {"serial_id": "BRV-1942-H05-010", "slot": "opening_secret", "title_la": "Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi", "title_en": "Opening & Deus in adjutorium", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/Sext", "ordotools_rule": "season_acclamation", "do_section_ref": "Ordinarium/Sexta"},
                {"serial_id": "BRV-1942-H05-020", "slot": "hymn", "title_la": "Hymnus: Rector potens, verax Deus (cum Doxologia)", "title_en": "Sext Hymn", "mutability": "fixed_with_doxology", "fixed": True, "source_layer": "Ordinarium/Sext", "ordotools_rule": "office.doxology.day", "do_section_ref": "Psalterium/Common/Prayers:Hymnus Sexta"},
                {"serial_id": "BRV-1942-H05-030", "slot": "psalmody", "title_la": "Antiphona (3a Laudum in Festis) & 3 Divisiones Psalmorum", "title_en": "Sext Antiphon & 3 Psalm Divisions", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Psalterium", "ordotools_rule": "office.psalter.Sext", "do_section_ref": "[Ant Laudes]:3 + Psalterium/Psalmi"},
                {"serial_id": "BRV-1942-H05-040", "slot": "capitulum", "title_la": "Capítulum ad Sextam", "title_en": "Sext Little Chapter", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Capitulum Sexta]"},
                {"serial_id": "BRV-1942-H05-050", "slot": "responsorium_breve", "title_la": "Responsorium breve & Versus ad Sextam", "title_en": "Sext Short Responsory & Versicle", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Responsory Breve Sexta]"},
                {"serial_id": "BRV-1942-H05-060", "slot": "preces", "title_la": "Preces Feriales (quando præscribuntur)", "title_en": "Ferial Preces", "mutability": "conditional_ordinary", "fixed": False, "source_layer": "Ordinarium/Sext", "ordotools_rule": "office.prime.preces=='feriales'", "do_section_ref": "Psalterium/Common/Prayers:Preces feriales"},
                {"serial_id": "BRV-1942-H05-070", "slot": "oratio", "title_la": "Dóminus vobíscum · Oratio (Collecta diei)", "title_en": "Collect of the Day", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Commune", "ordotools_rule": "primary.id", "do_section_ref": "[Oratio]"},
                {"serial_id": "BRV-1942-H05-080", "slot": "conclusion", "title_la": "Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ", "title_en": "Conclusion of Sext", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Sext", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Sexta"},
            ],
        },
        {
            "serial_id": "BRV-1942-H06",
            "hour_code": "H06",
            "hour": "None",
            "order": 6,
            "latin_name": "Ad Nonam",
            "english_name": "None",
            "ordinarium_1942": ord_cite("None"),
            "slots": [
                {"serial_id": "BRV-1942-H06-010", "slot": "opening_secret", "title_la": "Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi", "title_en": "Opening & Deus in adjutorium", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/None", "ordotools_rule": "season_acclamation", "do_section_ref": "Ordinarium/Nona"},
                {"serial_id": "BRV-1942-H06-020", "slot": "hymn", "title_la": "Hymnus: Rerum Deus tenax vigor (cum Doxologia)", "title_en": "None Hymn", "mutability": "fixed_with_doxology", "fixed": True, "source_layer": "Ordinarium/None", "ordotools_rule": "office.doxology.day", "do_section_ref": "Psalterium/Common/Prayers:Hymnus Nona"},
                {"serial_id": "BRV-1942-H06-030", "slot": "psalmody", "title_la": "Antiphona (5a Laudum in Festis) & 3 Divisiones Psalmorum", "title_en": "None Antiphon & 3 Psalm Divisions", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Psalterium", "ordotools_rule": "office.psalter.None", "do_section_ref": "[Ant Laudes]:5 + Psalterium/Psalmi"},
                {"serial_id": "BRV-1942-H06-040", "slot": "capitulum", "title_la": "Capítulum ad Nonam", "title_en": "None Little Chapter", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Capitulum Nona]"},
                {"serial_id": "BRV-1942-H06-050", "slot": "responsorium_breve", "title_la": "Responsorium breve & Versus ad Nonam", "title_en": "None Short Responsory & Versicle", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "proper_else_commune_else_psalter", "do_section_ref": "[Responsory Breve Nona]"},
                {"serial_id": "BRV-1942-H06-060", "slot": "preces", "title_la": "Preces Feriales (quando præscribuntur)", "title_en": "Ferial Preces", "mutability": "conditional_ordinary", "fixed": False, "source_layer": "Ordinarium/None", "ordotools_rule": "office.prime.preces=='feriales'", "do_section_ref": "Psalterium/Common/Prayers:Preces feriales"},
                {"serial_id": "BRV-1942-H06-070", "slot": "oratio", "title_la": "Dóminus vobíscum · Oratio (Collecta diei)", "title_en": "Collect of the Day", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Commune", "ordotools_rule": "primary.id", "do_section_ref": "[Oratio]"},
                {"serial_id": "BRV-1942-H06-080", "slot": "conclusion", "title_la": "Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ", "title_en": "Conclusion of None", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/None", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Nona"},
            ],
        },
        {
            "serial_id": "BRV-1942-H07",
            "hour_code": "H07",
            "hour": "Vespers",
            "order": 7,
            "latin_name": "Ad Vesperas",
            "english_name": "Vespers (I & II)",
            "ordinarium_1942": ord_cite("Vespers"),
            "slots": [
                {"serial_id": "BRV-1942-H07-010", "slot": "opening_secret", "title_la": "Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi", "title_en": "Opening & Deus in adjutorium", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/Vespers", "ordotools_rule": "season_acclamation", "do_section_ref": "Ordinarium/Vespera"},
                {
                    "serial_id": "BRV-1942-H07-020",
                    "slot": "psalmody",
                    "title_la": "5 Antiphonæ et 5 Psalmi ad Vesperas (I vel II Vesperæ)",
                    "title_en": "Vespers Psalmody (5 Antiphons & 5 Psalms)",
                    "mutability": "proper_or_psalter",
                    "fixed": False,
                    "source_layer": "Proprium|Commune|Psalterium",
                    "ordotools_rule": "office.vespers.n + office.vespers.psalter",
                    "do_section_ref": "[Ant Vespera]",
                    "subslots": [
                        {"serial_id": "BRV-1942-H07-020.01", "slot": "vesp_ps1", "title_la": "Antiphona I & Psalmus I", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Vespera]:1"},
                        {"serial_id": "BRV-1942-H07-020.02", "slot": "vesp_ps2", "title_la": "Antiphona II & Psalmus II", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Vespera]:2"},
                        {"serial_id": "BRV-1942-H07-020.03", "slot": "vesp_ps3", "title_la": "Antiphona III & Psalmus III", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Vespera]:3"},
                        {"serial_id": "BRV-1942-H07-020.04", "slot": "vesp_ps4", "title_la": "Antiphona IV & Psalmus IV", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Vespera]:4"},
                        {"serial_id": "BRV-1942-H07-020.05", "slot": "vesp_ps5", "title_la": "Antiphona V & Psalmus V (e.g. Ps. 116 / 138 / 147 in Festis)", "mutability": "proper_or_psalter", "do_section_ref": "[Ant Vespera]:5"},
                    ],
                },
                {"serial_id": "BRV-1942-H07-030", "slot": "capitulum", "title_la": "Capítulum ad Vesperas (vel a Capítulo de sequenti in concurrentia)", "title_en": "Vespers Little Chapter", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "office.vespers.of", "do_section_ref": "[Capitulum Vespera], [Capitulum Laudes]"},
                {"serial_id": "BRV-1942-H07-040", "slot": "hymn", "title_la": "Hymnus ad Vesperas (cum Doxologia vespertina)", "title_en": "Vespers Hymn", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "office.vespers.of + office.doxology.evening", "do_section_ref": "[Hymnus Vespera]"},
                {"serial_id": "BRV-1942-H07-050", "slot": "versus", "title_la": "Versus ad Vesperas (I Vesp: [Versum 1] / II Vesp: [Versum 3])", "title_en": "Vespers Versicle", "mutability": "proper_or_psalter", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "office.vespers.n", "do_section_ref": "[Versum 1], [Versum 3]"},
                {"serial_id": "BRV-1942-H07-060", "slot": "magnificat", "title_la": "Antiphona ad Magníficat & Canticum B. Mariæ Virg. (Luc. 1:46–55)", "title_en": "Magnificat Antiphon & Canticle", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Commune|Psalterium", "ordotools_rule": "office.vespers.n (I Vesp=[Ant 1], II Vesp=[Ant 3])", "do_section_ref": "[Ant 1], [Ant 3]"},
                {"serial_id": "BRV-1942-H07-070", "slot": "preces", "title_la": "Preces Feriales (quando præscribuntur)", "title_en": "Ferial Preces", "mutability": "conditional_ordinary", "fixed": False, "source_layer": "Ordinarium/Vespers", "ordotools_rule": "office.prime.preces=='feriales'", "do_section_ref": "Psalterium/Common/Prayers:Preces feriales"},
                {"serial_id": "BRV-1942-H07-080", "slot": "oratio", "title_la": "Dóminus vobíscum · Oratio (Collecta)", "title_en": "Vespers Collect", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Commune", "ordotools_rule": "office.vespers.of", "do_section_ref": "[Oratio], [Oratio 3]"},
                {"serial_id": "BRV-1942-H07-090", "slot": "commemorations_suffrage", "title_la": "Commemorationes (concurrentia) & Suffragium", "title_en": "Vespers Commemorations & Suffrage", "mutability": "proper_daily", "fixed": False, "source_layer": "Proprium|Ordinarium/Vespers", "ordotools_rule": "office.vespers.coms + office.suffrage", "do_section_ref": "commemorations + Suffragium"},
                {"serial_id": "BRV-1942-H07-100", "slot": "conclusion", "title_la": "Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ", "title_en": "Conclusion of Vespers", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Vespers", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Vespera"},
            ],
        },
        {
            "serial_id": "BRV-1942-H08",
            "hour_code": "H08",
            "hour": "Compline",
            "order": 8,
            "latin_name": "Ad Completorium",
            "english_name": "Compline",
            "ordinarium_1942": ord_cite("Compline"),
            "slots": [
                {"serial_id": "BRV-1942-H08-010", "slot": "benedictio", "title_la": "℣. Jube, domne, benedícere · Benedictio: Noctem quiétam et finem perféctum", "title_en": "Opening Blessing", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Benedictio"},
                {"serial_id": "BRV-1942-H08-020", "slot": "lectio_brevis", "title_la": "Lectio brevis: Fratres: Sóbrii estóte, et vigiláte (1 Petr. 5:8–9)", "title_en": "Short Lesson", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Lectio brevis"},
                {"serial_id": "BRV-1942-H08-030", "slot": "confiteor", "title_la": "Adjutórium nostrum · Pater (secreto) · Confíteor · Misereátur · Indulgéntiam · Convérte nos", "title_en": "Confiteor & Absolution", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Confiteor"},
                {"serial_id": "BRV-1942-H08-040", "slot": "deus_in_adjutorium", "title_la": "℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi", "title_en": "Deus in adjutorium", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "season_acclamation", "do_section_ref": "Psalterium/Common/Prayers:Deus in adjutorium"},
                {"serial_id": "BRV-1942-H08-050", "slot": "psalmody", "title_la": "Antiphona (Miserére / Allelúja T.P.) & 3 Psalmi ad Completorium (Completorium A vel B)", "title_en": "Compline Antiphon & 3 Psalms", "mutability": "weekly_psalter", "fixed": False, "source_layer": "Psalterium|Ordinarium/Compline", "ordotools_rule": "office.compline (A=Dominica, B=weekday)", "do_section_ref": "Psalterium/Psalmi Completorium"},
                {"serial_id": "BRV-1942-H08-060", "slot": "hymn", "title_la": "Hymnus: Te lucis ante términum (cum Doxologia vespertina)", "title_en": "Compline Hymn Te lucis ante terminum", "mutability": "fixed_with_doxology", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "office.doxology.evening", "do_section_ref": "Psalterium/Common/Prayers:Hymnus Completorium"},
                {"serial_id": "BRV-1942-H08-070", "slot": "capitulum", "title_la": "Capítulum: Tu autem in nobis es, Dómine (Jerem. 14:9)", "title_en": "Compline Little Chapter", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Capitulum"},
                {"serial_id": "BRV-1942-H08-080", "slot": "responsorium_breve", "title_la": "Responsorium breve: In manus tuas, Dómine · ℣. Custódi nos, Dómine", "title_en": "Short Responsory & Versicle", "mutability": "seasonal_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "season_paschaltide_alleluia", "do_section_ref": "Ordinarium/Completorium:Responsory"},
                {"serial_id": "BRV-1942-H08-090", "slot": "nunc_dimittis", "title_la": "Antiphona Salva nos & Canticum Simeónis (Nunc dimíttis, Luc. 2:29–32)", "title_en": "Nunc dimittis Antiphon & Canticle", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Nunc dimittis"},
                {"serial_id": "BRV-1942-H08-100", "slot": "preces_and_oratio", "title_la": "Preces Dominicales (quando præscribuntur) · Dóminus vobíscum · Oratio: Vísita, quǽsumus, Dómine", "title_en": "Preces & Compline Collect", "mutability": "conditional_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "office.prime.preces", "do_section_ref": "Ordinarium/Completorium:Oratio"},
                {"serial_id": "BRV-1942-H08-110", "slot": "conclusion", "title_la": "Dóminus vobíscum · Benedicámus Dómino · Benedícat et custódiat nos omnípotens et miséricors Dóminus", "title_en": "Compline Blessing & Dismissal", "mutability": "fixed_ordinary", "fixed": True, "source_layer": "Ordinarium/Compline", "ordotools_rule": "always", "do_section_ref": "Ordinarium/Completorium:Conclusio"},
                {"serial_id": "BRV-1942-H08-120", "slot": "marian_antiphon", "title_la": "Antiphona Finalis B.M.V. pro Tempore (Alma Redemptóris / Ave Regína / Regína cæli / Salve Regína) & Divínum auxílium", "title_en": "Seasonal Marian Antiphon", "mutability": "seasonal_proper", "fixed": False, "source_layer": "Ordinarium/Compline", "ordotools_rule": "season_marian_antiphon (Adv..Feb2=Alma; Feb2..WedHW=Ave; Easter..Trin=Regina; Trin..Adv=Salve)", "do_section_ref": "Psalterium/Mariaant"},
            ],
        },
    ]

    total_slots = 0
    total_subslots = 0
    for h in hours_spec:
        # Inject first-class special override slots (Tenebrae, Easter Octave Haec dies, Defunctorum)
        extras = SPECIAL_OVERRIDE_SLOTS.get(h["hour"], [])
        if extras:
            h["slots"] = sorted(h["slots"] + extras, key=lambda sl: sl["serial_id"])
        total_slots += len(h["slots"])
        for sl in h["slots"]:
            total_subslots += len(sl.get("subslots", []))

    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942, Divino Afflatu)",
        "id_grammar": "BRV-1942-H<00..08>-<NNN>[.<NN>]",
        "counts": {
            "hours_including_ante_post": len(hours_spec),
            "canonical_hours": 8,
            "top_level_slots": total_slots,
            "subslots": total_subslots,
            "total_serial_nodes": total_slots + total_subslots,
        },
        "hours": hours_spec,
    }


# ---------------------------------------------------------------------------
# 2. Weekly Psalter (BRV-1942-P01..P07) & Commune / Supplements (C01..C12, SUP)
# ---------------------------------------------------------------------------

def build_psalter_registry(corpus: dict) -> dict:
    days = [
        ("P01", "Dominica", "Sunday"),
        ("P02", "Feria_II", "Monday"),
        ("P03", "Feria_III", "Tuesday"),
        ("P04", "Feria_IV", "Wednesday"),
        ("P05", "Feria_V", "Thursday"),
        ("P06", "Feria_VI", "Friday"),
        ("P07", "Sabbato", "Saturday"),
    ]
    hour_codes = [
        ("H01", "Matins"), ("H02", "Lauds"), ("H03", "Prime"), ("H04", "Terce"),
        ("H05", "Sext"), ("H06", "None"), ("H07", "Vespers"), ("H08", "Compline"),
    ]
    out = []
    for pcode, wkey, en in days:
        pdata = corpus["Psalterium"].get(wkey, {}).get("hours", {})
        h_entries = []
        for hcode, hname in hour_codes:
            pages = pdata.get(hname, [])
            h_entries.append({
                "serial_id": f"BRV-1942-{pcode}-{hcode}",
                "hour_serial_id": f"BRV-1942-{hcode}",
                "hour": hname,
                "scan_1942": cite_span(pages),
            })
        out.append({
            "serial_id": f"BRV-1942-{pcode}",
            "weekday_code": pcode,
            "weekday_la": wkey.replace("_", " "),
            "weekday_en": en,
            "corpus_file": f"corpus_1942/Psalterium/{wkey}.json",
            "hours": h_entries,
        })
    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942)",
        "id_grammar": "BRV-1942-P<01..07>-H<01..08>",
        "weekdays": out,
    }


def build_commune_and_supplements(corpus: dict) -> dict:
    comm_specs = [
        ("C01", "Apostolorum", "Commune Apostolorum et Evangelistarum (extra T.P.)", "Common of Apostles & Evangelists", "C1"),
        ("C02", "Unius_Martyris", "Commune Unius Martyris (extra T.P.)", "Common of One Martyr", "C2"),
        ("C03", "Plurimorum_Martyrum", "Commune Plurimorum Martyrum (extra T.P.)", "Common of Several Martyrs", "C3"),
        ("C04", "Confessoris_Pontificis", "Commune Confessoris Pontificis (et Doctorum)", "Common of a Confessor Bishop / Doctor", "C4"),
        ("C05", "Confessoris_non_Pontificis", "Commune Confessoris non Pontificis (et Abbatum)", "Common of a Confessor not a Bishop", "C5"),
        ("C06", "Virginum", "Commune Virginum", "Common of Virgins", "C6"),
        ("C07", "nec_Virginum", "Commune non Virginum (Viduarum / Nec Virginum)", "Common of Holy Women (Non-Virgins)", "C7"),
        ("C08", "Dedicationis", "Commune Dedicationis Ecclesiæ", "Common of the Dedication of a Church", "C8"),
        ("C09", "BMV", "Commune Festorum B. Mariæ Virginis", "Common of Feasts of the B.V.M.", "C11"),
        ("C10", "BMV_Sabbato", "Officium Sanctæ Mariæ in Sabbato", "Office of Our Lady on Saturday", "C10"),
        ("C11", "Apostolorum_TP", "Commune Apostolorum et Martyrum Tempore Paschali", "Common of Apostles & Martyrs in Paschaltide", "C1p/C2p/C3p"),
        ("C12", "Other", "Commune Summorum Pontificum & Alia Communia", "Common of Sovereign Pontiffs & Miscellaneous", "C4b/C9"),
    ]
    communes = []
    for ccode, ckey, la, en, do_code in comm_specs:
        # Map corpus_1942/Commune key (fallback cleanly for Paschal/Sabbato sub-commons)
        lookup_key = ckey
        if ckey == "BMV_Sabbato":
            lookup_key = "BMV"
        elif ckey == "Apostolorum_TP":
            lookup_key = "Plurimorum_Martyrum"
        pages = corpus["Commune"].get(lookup_key, {}).get("pages", [])
        communes.append({
            "serial_id": f"BRV-1942-{ccode}",
            "commune_code": ccode,
            "corpus_key": lookup_key if pages else None,
            "title_la": la,
            "title_en": en,
            "do_ref": f"Commune/{do_code}",
            "scan_1942": cite_span(pages),
        })

    sup_specs = [
        ("SUP-001", "Assumption_1950", "08-15", "In Assumptione B. M. V. (Supplementum 1950)", "Assumption of the B.V.M. (1950 Supplement)", "supplement"),
        ("SUP-002", "Immaculate_Heart", "08-22", "Immaculati Cordis B. M. V. (Supplementum post-1942)", "Immaculate Heart of Mary (Post-1942 Supplement)", "supplement"),
        ("SUP-003", "Queenship_BMV_1954", "05-31", "B. Mariæ Virginis Reginæ (Insertum 1954)", "Queenship of the B.V.M. (1954 Bound-In Insert)", "bound_insert"),
    ]
    supplements = []
    for scode, skey, mmdd, la, en, src in sup_specs:
        pages = corpus["Supplements"].get(skey, {}).get("pages", [])
        supplements.append({
            "serial_id": f"BRV-1942-{scode}",
            "supplement_code": scode,
            "corpus_key": skey,
            "calendar_mm_dd": mmdd,
            "title_la": la,
            "title_en": en,
            "source_kind": src,
            "scan_1942": cite_span(pages),
        })

    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942)",
        "commune": communes,
        "supplements": supplements,
    }


def infer_commune_serial(title: str) -> str | None:
    t = norm(title)
    if "apostol" in t or "euangelist" in t:
        return "BRV-1942-C01"
    if "dedicat" in t:
        return "BRV-1942-C08"
    if "b. m. u" in t or "mariae" in t or "b.m.u" in t or "conception" in t or "assumption" in t or "annuntiat" in t or "purificat" in t or "uisitat" in t or "rosarii" in t or "carmeli" in t or "niues" in t or "merced" in t or "praesentat" in t or "reginae" in t or "dolor" in t:
        return "BRV-1942-C09"
    if "martyrum" in t or "sociorum" in t or "ss." in title.lower():
        return "BRV-1942-C03"
    if "uirgin" in t and "non uirgin" not in t and "nec uirgin" not in t:
        return "BRV-1942-C06"
    if "uidu" in t or "nec uirgin" in t or "non uirgin" in t:
        return "BRV-1942-C07"
    if "martyr" in t or " m." in t or t.endswith(" m"):
        return "BRV-1942-C02"
    if "episcop" in t or "papae" in t or "pontif" in t or "doctor" in t or "ecd" in t or " ec" in t:
        return "BRV-1942-C04"
    if "confessor" in t or "abbat" in t or "eremit" in t:
        return "BRV-1942-C05"
    return None


def proper_slots_for_office(day_kind: str, rank_code: str, has_proper_pages: bool) -> list[str]:
    """Return canonical Hour slot serial IDs supplied by this proper entry."""
    rc = (rank_code or "").lower()
    is_major = any(x in rc for x in ("d i cl", "d ii cl", "dm", "d,", "d ")) or rc == "d" or day_kind in ("sunday", "major_feast", "triduum", "vigil")
    is_feria = day_kind in ("feria", "ember_day")
    if is_feria:
        # Ferias supply Matins Nocturn I lessons (Scriptura/Homilia) + Benedictus/Magnificat antiphons (in Advent/Lent/Ember) + Collect
        slots = [
            "BRV-1942-H01-060.05", "BRV-1942-H01-060.06", "BRV-1942-H01-060.07",
            "BRV-1942-H02-060", "BRV-1942-H02-080",
            "BRV-1942-H07-060", "BRV-1942-H07-080",
        ]
        return slots
    if is_major or "sd" in rc:
        slots = [
            "BRV-1942-H01-040", "BRV-1942-H01-050",
            "BRV-1942-H01-060.05", "BRV-1942-H01-060.06", "BRV-1942-H01-060.07",
            "BRV-1942-H01-070.05", "BRV-1942-H01-070.06", "BRV-1942-H01-070.07",
            "BRV-1942-H01-080.05", "BRV-1942-H01-080.06", "BRV-1942-H01-080.07",
            "BRV-1942-H02-020", "BRV-1942-H02-030", "BRV-1942-H02-040", "BRV-1942-H02-050",
            "BRV-1942-H02-060", "BRV-1942-H02-080",
            "BRV-1942-H03-030.01", "BRV-1942-H03-080.03",
            "BRV-1942-H04-030", "BRV-1942-H04-040", "BRV-1942-H04-070",
            "BRV-1942-H05-030", "BRV-1942-H05-040", "BRV-1942-H05-070",
            "BRV-1942-H06-030", "BRV-1942-H06-040", "BRV-1942-H06-070",
            "BRV-1942-H07-020", "BRV-1942-H07-030", "BRV-1942-H07-040", "BRV-1942-H07-050",
            "BRV-1942-H07-060", "BRV-1942-H07-080",
        ]
        return slots
    # Simple feast / minor commemoration: 3 lessons (Nocturn I) + Benedictus/Magnificat + Collect
    return [
        "BRV-1942-H01-060.05", "BRV-1942-H01-060.06", "BRV-1942-H01-060.07",
        "BRV-1942-H02-060", "BRV-1942-H02-080",
        "BRV-1942-H07-060", "BRV-1942-H07-080",
    ]


# ---------------------------------------------------------------------------
# 3. Temporal Daily Propers Registry (BRV-1942-T01..T07)
# ---------------------------------------------------------------------------

def score_tempora_page(pg: dict, title: str, oid: str) -> int:
    rh_n = norm(pg.get("running_head", ""))
    body_n = norm(" ".join(l["t"] for l in (pg.get("lines") or [])[:6]))
    t_n = norm(title)
    score = 0
    m_dom = re.search(
        r"dominica\s+([ivx]+)\s+(aduent|quadrages|post\s+epiph|post\s+pentec|post\s+pasch|septuages|sexages|quinquages|passion|in\s+palmis)",
        t_n,
    )
    if m_dom:
        num, kw = m_dom.group(1), m_dom.group(2)
        if re.search(rf"\bdominica\s+{num}\b", rh_n) and kw[:5] in rh_n:
            score += 30
        elif re.search(rf"\bhebdomad[a-z]*\s+{num}\b", rh_n) and kw[:5] in rh_n:
            score += 18
    for kw in keywords(title):
        if kw in rh_n:
            score += 8
        elif kw in body_n:
            score += 3
    for tag in (
        "natiuit", "circumcis", "epiphan", "resurrect", "ascension", "pentecost",
        "trinitat", "corporis", "cordis", "ciner", "palmis", "coena", "cena",
        "parasceue", "septuages", "sexages", "quinquages", "passion", "albis",
        "rogat", "quatuor", "nominis", "familiae", "joseph", "ioseph", "regis",
    ):
        if tag in t_n and tag in rh_n:
            score += 20
        elif tag in t_n and tag in body_n:
            score += 8
    return score


def canonicalize_temporal_id(oid: str) -> tuple[str, str | None]:
    """Collapse year-specific resumed-Sunday/combo variant IDs to canonical Temporal key.
    Returns (canonical_key, variant_note_or_None).
    """
    # Resumed Epiphany weeks: D_Epiph_3_25 -> D_Epiph_3_resumed; de_Epiph_3_25_f2 -> de_Epiph_3_resumed_f2
    m = re.match(r"^D_Epiph_(\d)_(\d{2})$", oid)
    if m:
        return f"D_Epiph_{m.group(1)}_resumed", f"Resumed Epiphany Sunday {m.group(1)} in {m.group(2)}-week Post-Pentecost year"
    m = re.match(r"^de_Epiph_(\d)_(\d{2})_(f[2-6s])$", oid)
    if m:
        return f"de_Epiph_{m.group(1)}_resumed_{m.group(3)}", f"Feria of Resumed Epiphany Week {m.group(1)} in {m.group(2)}-week year"
    # Last Sunday after Pentecost year-count variants: UltPent_24..28 -> UltPent
    m = re.match(r"^D_UltPent_(\d{2})$", oid)
    if m:
        return "D_UltPent", f"Last Sunday after Pentecost ({m.group(1)}th week)"
    m = re.match(r"^de_UltPent_(\d{2})_(f[2-6s])$", oid)
    if m:
        return f"de_UltPent_{m.group(2)}", f"Feria of Last Week after Pentecost ({m.group(1)}th week)"
    # Canonical aliases & Sunday-occurrence / duplicate-naming folds in ordotools
    aliases = {
        "SNameJesu_8_Ste": ("SNameJesus", "Holy Name of Jesus occurring on Jan 2 (Octave of St. Stephen)"),
        "8_Innocents_Vig_Epiph": ("8_Innocents", "Octave of Holy Innocents with concurrence of Vigil of Epiphany"),
        "8_Chritmas_f6": ("8_Christmas_f6", "Spelling alias in ordotools temporal_cycle.yaml"),
        "DV_Christmas": ("V_Christmas", "Vigil of the Nativity occurring on Sunday"),
        "D_StSylvester": ("StSylvester", "S. Silvestri I occurring on Sunday"),
        "D_StThomas": ("StThomas", "S. Thomæ Cantuariensis occurring on Sunday"),
        "D_HolyFamily": ("HolyFamily", "Feast of the Holy Family (Sunday within Epiphany Octave)"),
        "de_Quin_f4": ("de_AshWed", "Feria IV post Quinquagesimam (Ash Wednesday)"),
        "de_Quin_f5": ("AshWed_f5", "Feria V post Cineres"),
        "de_Quin_f6": ("AshWed_f6", "Feria VI post Cineres"),
        "de_Quin_fs": ("AshWed_fs", "Sabbatum post Cineres"),
        "WhitSaturday": ("8Easter_fs", "Sabbatum in Albis (ordotools ID WhitSaturday = White Saturday)"),
        "WhitSunday": ("D_Easter_1", "Dominica in Albis (ordotools ID WhitSunday = White/Low Sunday)"),
        "8_in_8_CorpusChristi": ("8_CorpusChristi", "Octave day of Corpus Christi"),
        "8_in_8_SacredHeart": ("8_SacredHeart", "Octave day of the Sacred Heart"),
        "in_8_Ascension_7": ("8_Ascension", "Octave day of the Ascension"),
    }
    if oid in aliases:
        return aliases[oid]
    return oid, None


def classify_temporal(cid: str, title_la: str) -> tuple[str, int, str, str | None]:
    """Assign (season_code T01..T07, numeric_sort_code 000..999, day_kind, do_ref_guess)."""
    fday = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "s": 7, "f2": 2, "f3": 3, "f4": 4, "f5": 5, "f6": 6, "fs": 7, "f7": 7}

    # --- T01: ADVENTUS ---
    m = re.match(r"^D_Advent_(\d)$", cid)
    if m:
        w = int(m.group(1))
        return "T01", w * 10, "sunday", f"Tempora/Adv{w}-0.txt"
    m = re.match(r"^de_Advent_(\d)_(f[2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T01", w * 10 + d, "feria", f"Tempora/Adv{w}-{d - 1}.txt"
    m = re.match(r"^Ember_Advent_([46s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T01", 30 + d, "ember_day", f"Tempora/Adv3-{d - 1}.txt"
    if cid == "V_Christmas":
        return "T01", 48, "vigil", "Tempora/Nat24.txt"

    # --- T02: NATIVITAS ---
    nat_fixed = {
        "Christmas": (10, "major_feast", "Tempora/Nat25.txt"),
        "StStephan": (11, "major_feast", "Sancti/12-26.txt"),
        "StJohn": (12, "major_feast", "Sancti/12-27.txt"),
        "StsInnocents": (13, "major_feast", "Sancti/12-28.txt"),
        "StThomas": (14, "major_feast", "Sancti/12-29.txt"),
        "D_Christmas": (20, "sunday", "Tempora/Nat1-0.txt"),
        "D_Christmas_r": (21, "sunday", "Tempora/Nat1-0.txt"),
        "8_Christmas_f6": (26, "infra_octavam", "Tempora/Nat30.txt"),
        "StSylvester": (27, "major_feast", "Sancti/12-31.txt"),
        "Circumcision": (30, "major_feast", "Tempora/Nat01.txt"),
        "8_Stephen": (32, "octave_day", "Sancti/01-02.txt"),
        "8_John": (33, "octave_day", "Sancti/01-03.txt"),
        "8_Innocents": (34, "octave_day", "Sancti/01-04.txt"),
        "SNameJesus": (40, "major_feast", "Tempora/Nat2-0.txt"),
        "V_Epiphany": (50, "vigil", "Sancti/01-05.txt"),
    }
    if cid in nat_fixed:
        num, kind, do_f = nat_fixed[cid]
        return "T02", num, kind, do_f
    m = re.match(r"^8_Christmas_(\d)$", cid)
    if m:
        return "T02", 20 + int(m.group(1)), "infra_octavam", f"Tempora/Nat2{m.group(1)}.txt"

    # --- T03: EPIPHANIA ---
    epi_fixed = {
        "Epiphany": (1, "major_feast", "Tempora/Epi1-0a.txt"),
        "8_Epiphany": (8, "octave_day", "Tempora/Epi1-0.txt"),
        "D_Epiphany": (10, "sunday", "Tempora/Epi1-0.txt"),
        "HolyFamily": (11, "major_feast", "Tempora/Epi1-0a.txt"),
    }
    if cid in epi_fixed:
        num, kind, do_f = epi_fixed[cid]
        return "T03", num, kind, do_f
    m = re.match(r"^8_Epiph_(f[2-7s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T03", d, "infra_octavam", f"Sancti/01-0{5 + d}.txt"
    m = re.match(r"^D_Epiph_(\d)$", cid)
    if m:
        w = int(m.group(1))
        return "T03", w * 10, "sunday", f"Tempora/Epi{w}-0.txt"
    m = re.match(r"^de_Epiph_(\d)_([2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T03", w * 10 + d, "feria", f"Tempora/Epi{w}-{d - 1}.txt"
    # Resumed Epiphany weeks placed cleanly in dedicated T07-420..467 block
    m = re.match(r"^D_Epiph_(\d)_resumed$", cid)
    if m:
        w = int(m.group(1))
        return "T07", 400 + w * 10, "resumed_sunday", f"Tempora/Epi{w}-0.txt"
    m = re.match(r"^de_Epiph_(\d)_resumed_(f[2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T07", 400 + w * 10 + d, "feria", f"Tempora/Epi{w}-{d - 1}.txt"

    # --- T04: SEPTUAGESIMA ---
    sept_fixed = {
        "Septuagesima": (10, "sunday", "Tempora/Quadp1-0.txt"),
        "D_Septuagesima": (10, "sunday", "Tempora/Quadp1-0.txt"),
        "Sexagesima": (20, "sunday", "Tempora/Quadp2-0.txt"),
        "D_Sexagesima": (20, "sunday", "Tempora/Quadp2-0.txt"),
        "Quinquagesima": (30, "sunday", "Tempora/Quadp3-0.txt"),
        "D_Quinquagesima": (30, "sunday", "Tempora/Quadp3-0.txt"),
        "de_AshWed": (34, "feria", "Tempora/Quadp3-3.txt"),
        "AshWednesday": (34, "feria", "Tempora/Quadp3-3.txt"),
        "AshWed_f5": (35, "feria", "Tempora/Quadp3-4.txt"),
        "AshThursday": (35, "feria", "Tempora/Quadp3-4.txt"),
        "AshWed_f6": (36, "feria", "Tempora/Quadp3-5.txt"),
        "AshFriday": (36, "feria", "Tempora/Quadp3-5.txt"),
        "AshWed_fs": (37, "feria", "Tempora/Quadp3-6.txt"),
        "AshSaturday": (37, "feria", "Tempora/Quadp3-6.txt"),
    }
    if cid in sept_fixed:
        num, kind, do_f = sept_fixed[cid]
        return "T04", num, kind, do_f
    m = re.match(r"^de_(Sept|Sexa|Quin)_(f[2-6s])$", cid)
    if m:
        wk = {"Sept": 1, "Sexa": 2, "Quin": 3}[m.group(1)]
        d = fday[m.group(2)]
        return "T04", wk * 10 + d, "feria", f"Tempora/Quadp{wk}-{d - 1}.txt"

    # --- T05: QUADRAGESIMA & PASSIONTIDE ---
    m = re.match(r"^de_Lent_(f[2-6s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T05", d, "feria", f"Tempora/Quad1-{d - 1}.txt"
    m = re.match(r"^D_Lent_(\d)$", cid)
    if m:
        w = int(m.group(1))
        return "T05", w * 10, "sunday", f"Tempora/Quad{w}-0.txt"
    m = re.match(r"^de_Lent_(\d)_(f[2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T05", w * 10 + d, "feria", f"Tempora/Quad{w}-{d - 1}.txt"
    m = re.match(r"^Ember_Lent_([46s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T05", 10 + d, "ember_day", f"Tempora/Quad1-{d - 1}.txt"
    lent_fixed = {
        "D_Passion": (50, "sunday", "Tempora/Quad5-0.txt"),
        "D_Passion_5": (50, "sunday", "Tempora/Quad5-0.txt"),
        "PassionSunday": (50, "sunday", "Tempora/Quad5-0.txt"),
        "SevenSorrows": (56, "major_feast", "Tempora/Quad5-5.txt"),
        "PalmSunday": (60, "sunday", "Tempora/Quad6-0.txt"),
        "D_Palm": (60, "sunday", "Tempora/Quad6-0.txt"),
        "D_Palm_6": (60, "sunday", "Tempora/Quad6-0.txt"),
        "HolyMonday": (62, "feria", "Tempora/Quad6-1.txt"),
        "HolyTuesday": (63, "feria", "Tempora/Quad6-2.txt"),
        "HolyWednesday": (64, "feria", "Tempora/Quad6-3.txt"),
        "MaundyThursday": (65, "triduum", "Tempora/Quad6-4.txt"),
        "HolyThursday": (65, "triduum", "Tempora/Quad6-4.txt"),
        "GoodFriday": (66, "triduum", "Tempora/Quad6-5.txt"),
        "HolySaturday": (67, "triduum", "Tempora/Quad6-6.txt"),
    }
    if cid in lent_fixed:
        num, kind, do_f = lent_fixed[cid]
        return "T05", num, kind, do_f
    m = re.match(r"^de_Passion_(f[2-6s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T05", 50 + d, "feria", f"Tempora/Quad5-{d - 1}.txt"
    m = re.match(r"^de_Palm_(f[2-6s])$", cid)
    if m:
        d = fday[m.group(1)]
        dkind = "triduum" if m.group(1) in ("f5", "f6", "fs") else "feria"
        return "T05", 60 + d, dkind, f"Tempora/Quad6-{d - 1}.txt"

    # --- T06: PASCHA & ASCENSIO ---
    pasc_fixed = {
        "Easter": (1, "major_feast", "Tempora/Pasc0-0.txt"),
        "EasterSunday": (1, "major_feast", "Tempora/Pasc0-0.txt"),
        "8Easter_f2": (2, "octave_day", "Tempora/Pasc0-1.txt"),
        "8Easter_f3": (3, "octave_day", "Tempora/Pasc0-2.txt"),
        "8Easter_f4": (4, "octave_day", "Tempora/Pasc0-3.txt"),
        "8Easter_f5": (5, "octave_day", "Tempora/Pasc0-4.txt"),
        "8Easter_f6": (6, "octave_day", "Tempora/Pasc0-5.txt"),
        "8Easter_fs": (7, "octave_day", "Tempora/Pasc0-6.txt"),
        "EasterMonday": (2, "octave_day", "Tempora/Pasc0-1.txt"),
        "EasterTuesday": (3, "octave_day", "Tempora/Pasc0-2.txt"),
        "EasterWednesday": (4, "octave_day", "Tempora/Pasc0-3.txt"),
        "EasterThursday": (5, "octave_day", "Tempora/Pasc0-4.txt"),
        "EasterFriday": (6, "octave_day", "Tempora/Pasc0-5.txt"),
        "EasterSaturday": (7, "octave_day", "Tempora/Pasc0-6.txt"),
        "LowSunday": (10, "sunday", "Tempora/Pasc1-0.txt"),
        "D_Easter_1": (10, "sunday", "Tempora/Pasc1-0.txt"),
        "StJoseph": (24, "major_feast", "Tempora/Pasc2-3.txt"),
        "2_in_8_StJoseph": (25, "infra_octavam", "Tempora/Pasc2-4.txt"),
        "3_in_8_StJoseph": (26, "infra_octavam", "Tempora/Pasc2-5.txt"),
        "4_in_8_StJoseph": (27, "infra_octavam", "Tempora/Pasc2-6.txt"),
        "5_in_8_StJoseph": (31, "infra_octavam", "Tempora/Pasc3-0.txt"),
        "6_in_8_StJoseph": (32, "infra_octavam", "Tempora/Pasc3-1.txt"),
        "7_in_8_StJoseph": (33, "infra_octavam", "Tempora/Pasc3-2.txt"),
        "8_StJoseph": (34, "octave_day", "Tempora/Pasc3-3.txt"),
        "Rogation_1": (52, "feria", "Tempora/Pasc5-1.txt"),
        "Rogation_2": (53, "feria", "Tempora/Pasc5-2.txt"),
        "Rogation_3": (54, "vigil", "Tempora/Pasc5-3.txt"),
        "RogationMonday": (52, "feria", "Tempora/Pasc5-1.txt"),
        "RogationTuesday": (53, "feria", "Tempora/Pasc5-2.txt"),
        "V_Ascension": (54, "vigil", "Tempora/Pasc5-3.txt"),
        "Ascension": (55, "major_feast", "Tempora/Pasc5-4.txt"),
        "in_8_Ascension_1": (56, "infra_octavam", "Tempora/Pasc5-5.txt"),
        "in_8_Ascension_2": (57, "infra_octavam", "Tempora/Pasc5-6.txt"),
        "D_Ascension": (60, "sunday", "Tempora/Pasc6-0.txt"),
        "S_8_Ascension": (61, "sunday", "Tempora/Pasc6-0.txt"),
        "in_8_Ascension_3": (62, "infra_octavam", "Tempora/Pasc6-1.txt"),
        "in_8_Ascension_4": (63, "infra_octavam", "Tempora/Pasc6-2.txt"),
        "in_8_Ascension_5": (64, "infra_octavam", "Tempora/Pasc6-3.txt"),
        "in_8_Ascension_6": (64, "infra_octavam", "Tempora/Pasc6-3.txt"),
        "8_Ascension": (65, "octave_day", "Tempora/Pasc6-4.txt"),
        "p_Ascension_f6": (66, "feria", "Tempora/Pasc6-5.txt"),
        "V_Pentecost": (67, "vigil", "Tempora/Pasc6-6.txt"),
    }
    if cid in pasc_fixed:
        num, kind, do_f = pasc_fixed[cid]
        return "T06", num, kind, do_f
    m = re.match(r"^D_Easter_(\d)$", cid)
    if m:
        w = int(m.group(1))
        return "T06", w * 10, "sunday", f"Tempora/Pasc{w}-0.txt"
    m = re.match(r"^de_Easter_(\d)_(f[2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T06", w * 10 + d, "feria", f"Tempora/Pasc{w}-{d - 1}.txt"
    m = re.match(r"^8_Easter_(f[2-6s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T06", d, "infra_octavam", f"Tempora/Pasc0-{d - 1}.txt"

    # --- T07: PENTECOSTE & POST PENTECOSTEN ---
    pent_fixed = {
        "Pentecost": (1, "major_feast", "Tempora/Pasc7-0.txt"),
        "8Pent_f2": (2, "octave_day", "Tempora/Pasc7-1.txt"),
        "8Pent_f3": (3, "octave_day", "Tempora/Pasc7-2.txt"),
        "Ember_Pent_4": (4, "ember_day", "Tempora/Pasc7-3.txt"),
        "8Pent_f5": (5, "octave_day", "Tempora/Pasc7-4.txt"),
        "Ember_Pent_6": (6, "ember_day", "Tempora/Pasc7-5.txt"),
        "Ember_Pent_s": (7, "ember_day", "Tempora/Pasc7-6.txt"),
        "Trinity": (10, "major_feast", "Tempora/Pent01-0.txt"),
        "TrinitySunday": (10, "major_feast", "Tempora/Pent01-0.txt"),
        "D_Pent_1": (11, "sunday", "Tempora/Pent01-0a.txt"),
        "CorpusChristi": (15, "major_feast", "Tempora/Pent01-4.txt"),
        "8_CorpusChristi": (25, "octave_day", "Tempora/Pent02-4.txt"),
        "SacredHeart": (26, "major_feast", "Tempora/Pent02-5.txt"),
        "8_SacredHeart": (36, "octave_day", "Tempora/Pent03-5.txt"),
        "D_UltPent": (290, "sunday", "Tempora/Pent24-0.txt"),
        "Ember_Sept_4": (901, "ember_day", "Tempora/093-3.txt"),
        "Ember_Sept_6": (902, "ember_day", "Tempora/093-5.txt"),
        "Ember_Sept_s": (903, "ember_day", "Tempora/093-6.txt"),
        "ChristTheKing": (910, "major_feast", "Sancti/10-DU.txt"),
        "ChristKing": (910, "major_feast", "Sancti/10-DU.txt"),
        "lady_saturday": (920, "votiva", "Commune/C10.txt"),
    }
    if cid in pent_fixed:
        num, kind, do_f = pent_fixed[cid]
        return "T07", num, kind, do_f
    m = re.match(r"^de_UltPent_(f[2-6s])$", cid)
    if m:
        d = fday[m.group(1)]
        return "T07", 290 + d, "feria", f"Tempora/Pent24-{d - 1}.txt"
    m = re.match(r"^D_Pent_(\d+)$", cid)
    if m:
        w = int(m.group(1))
        return "T07", w * 10, "sunday", f"Tempora/Pent{w:02d}-0.txt"
    m = re.match(r"^de_Pent_(\d+)_(f[2-6s])$", cid)
    if m:
        w, d = int(m.group(1)), fday[m.group(2)]
        return "T07", w * 10 + d, "feria", f"Tempora/Pent{w:02d}-{d - 1}.txt"
    m = re.match(r"^(\d)_in_8_Corpus", cid)
    if m:
        k = int(m.group(1))
        return "T07", 15 + k, "infra_octavam", "Tempora/Pent01-5.txt"
    m = re.match(r"^(\d)_in_8_Sacred", cid)
    if m:
        k = int(m.group(1))
        return "T07", 26 + k, "infra_octavam", "Tempora/Pent02-6.txt"

    # Fallback by title keywords
    tl = norm(title_la)
    if "aduent" in tl:
        return "T01", 90, "feria", None
    if "natiuit" in tl or "circumcis" in tl:
        return "T02", 90, "infra_octavam", None
    if "epiphan" in tl:
        return "T03", 90, "infra_octavam", None
    if "septuag" in tl or "sexag" in tl or "quinquag" in tl or "ciner" in tl:
        return "T04", 90, "feria", None
    if "quadrag" in tl or "passion" in tl or "palm" in tl:
        return "T05", 90, "feria", None
    if "pasch" in tl or "ascens" in tl or "rogat" in tl or "ioseph" in tl:
        return "T06", 90, "feria", None
    return "T07", 950, "feria", None


def build_tempora_registry(corpus: dict, cal_days: dict, temp_yaml: list[dict]) -> tuple[dict, dict]:
    """Build complete Temporal daily propers registry with deterministic serial IDs."""
    canonical_map: dict[str, dict] = {}
    oid_to_canon: dict[str, str] = {}

    # 1. Seed from ordotools temporal_cycle.yaml (authoritative full Temporal universe)
    for item in temp_yaml:
        oid = str(item["id"])
        cid, vnote = canonicalize_temporal_id(oid)
        oid_to_canon[oid] = cid
        nt = item.get("name_translations") or {}
        la = tidy_la(str(nt.get("la") or oid.replace("_", " ")))
        en = str(nt.get("en") or "")
        ent = canonical_map.setdefault(cid, {
            "canonical_key": cid,
            "ordotools_ids": [],
            "title_la": la,
            "title_en": en,
            "rank_code": str(item.get("rank_verbose") or ""),
            "rank": str(item.get("rank_verbose") or ""),
            "color": str(item.get("color") or ""),
            "variant_notes": [],
            "observed_dates_2025_2030": [],
        })
        if oid not in ent["ordotools_ids"]:
            ent["ordotools_ids"].append(oid)
        if vnote and vnote not in ent["variant_notes"]:
            ent["variant_notes"].append(vnote)

    # 2. Merge every Temporal primary ID observed across 2025–2030 calendars
    temp_oid_set = set(oid_to_canon.keys())
    for iso, rec in sorted(cal_days.items()):
        pr = rec["primary"]
        oid = pr["id"]
        is_t = oid in temp_oid_set or oid.startswith((
            "D_", "de_", "f_", "V_", "8_", "Ember_", "Ascension", "Christmas",
            "Circumcision", "Epiphany", "Pentecost", "Trinity", "Corpus",
            "SacredHeart", "HolyFamily", "SName", "Ash", "Palm", "Good", "Holy",
            "Easter", "Christ", "StStephan", "StJohn", "StsInnocents",
            "StThomas", "StSylvester", "lady_", "SevenSorrows", "Whit",
            "Rogation", "LowSunday", "Maundy",
        ))
        if not is_t:
            continue
        cid, vnote = canonicalize_temporal_id(oid)
        oid_to_canon[oid] = cid
        ent = canonical_map.setdefault(cid, {
            "canonical_key": cid,
            "ordotools_ids": [],
            "title_la": pr.get("title") or cid,
            "title_en": pr.get("title_en") or "",
            "rank_code": pr.get("rank_code") or "",
            "rank": pr.get("rank") or "",
            "color": pr.get("color") or "",
            "variant_notes": [],
            "observed_dates_2025_2030": [],
        })
        if oid not in ent["ordotools_ids"]:
            ent["ordotools_ids"].append(oid)
        # Prefer full expanded Latin rank/title from calendar JSON
        if pr.get("rank") and len(pr["rank"]) > len(ent["rank"]):
            ent["rank"] = pr["rank"]
        if pr.get("title") and len(pr["title"]) >= len(ent["title_la"]):
            ent["title_la"] = pr["title"]
        if pr.get("title_en") and not ent["title_en"]:
            ent["title_en"] = pr["title_en"]
        if iso not in ent["observed_dates_2025_2030"]:
            ent["observed_dates_2025_2030"].append(iso)

    # 3. Assign deterministic unique serial IDs per season (BRV-1942-T{SS}-{NNN})
    by_season = collections.defaultdict(list)
    for cid, ent in canonical_map.items():
        scode, sort_num, dkind, do_ref = classify_temporal(cid, ent["title_la"])
        ent["season_code"] = scode
        ent["sort_num"] = sort_num
        ent["day_kind"] = dkind
        ent["do_ref"] = do_ref if (do_ref and (DO_LATIN / do_ref).exists()) else None
        by_season[scode].append(ent)

    entries = []
    oid_map = {}
    used_serials = set()

    for scode in sorted(SEASON_META.keys()):
        smeta = SEASON_META[scode]
        season_pages = corpus["Tempora"].get(smeta["corpus_key"], {}).get("pages", [])
        group = sorted(by_season.get(scode, []), key=lambda x: (x["sort_num"], x["canonical_key"]))

        for ent in group:
            num = ent["sort_num"]
            candidate = f"BRV-1942-{scode}-{num:03d}"
            # Guarantee 100% uniqueness without collisions
            while candidate in used_serials:
                num += 1
                candidate = f"BRV-1942-{scode}-{num:03d}"
            used_serials.add(candidate)

            # Match against 1942 scanned Proprium de Tempore pages
            scored = [(score_tempora_page(pg, ent["title_la"], ent["canonical_key"]), pg) for pg in season_pages]
            scored = [x for x in scored if x[0] >= 8]
            scored.sort(key=lambda x: (-x[0], x[1]["pdf_page"]))
            matched_pages = [pg for _, pg in scored[:6]]

            record = {
                "serial_id": candidate,
                "season_code": scode,
                "season": smeta["season"],
                "canonical_key": ent["canonical_key"],
                "ordotools_ids": sorted(ent["ordotools_ids"]),
                "day_kind": ent["day_kind"],
                "title_la": ent["title_la"],
                "title_en": ent["title_en"],
                "rank": ent["rank"],
                "rank_code": ent["rank_code"],
                "color": ent["color"],
                "proper_hour_slots": proper_slots_for_office(ent["day_kind"], ent["rank_code"], bool(matched_pages)),
                "scan_1942": cite_span(matched_pages),
                "scan_status": "confirmed_1942" if matched_pages else ("feria_psalter" if ent["day_kind"] == "feria" else "season_index_ref"),
                "do_ref": ent["do_ref"],
                "observed_count_2025_2030": len(ent["observed_dates_2025_2030"]),
                "sample_dates": ent["observed_dates_2025_2030"][:3],
            }
            record["office_profile_id"] = resolve_profile_for_temporal(record)
            if ent["variant_notes"]:
                record["variant_notes"] = ent["variant_notes"][:4]
            entries.append(record)
            for oid in ent["ordotools_ids"]:
                oid_map[oid] = candidate

    by_season_counts = collections.Counter(e["season_code"] for e in entries)
    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942)",
        "id_grammar": "BRV-1942-T<01..07>-<NNN> (season code + week/day coordinate)",
        "seasons": {k: {**v, "count": by_season_counts.get(k, 0)} for k, v in SEASON_META.items()},
        "total_canonical_entries": len(entries),
        "total_ordotools_ids_mapped": len(oid_map),
        "entries": entries,
    }, oid_map


# ---------------------------------------------------------------------------
# 4. Sanctoral Daily Propers Registry (BRV-1942-S01..S12)
# ---------------------------------------------------------------------------

def build_sancti_registry(corpus: dict, cal_days: dict, roman_yaml: list[dict], temp_oid_map: dict) -> tuple[dict, dict]:
    """Build complete Sanctoral daily propers registry with calendar-encoded serial IDs BRV-1942-S{MM}-{DD}{N}."""
    # Gather all Sanctoral feasts keyed by (mm_dd, canonical_slug)
    feasts_by_date: dict[str, list[dict]] = collections.defaultdict(list)
    seen_slug_date: dict[tuple[str, str], dict] = {}
    slug_to_primary_date: dict[str, str] = {}

    # 1. Collect all non-Temporal primary IDs from 2025–2030 calendars (dominant date = most frequent MM-DD, handles transferred feasts!)
    cal_sancti_occ = collections.defaultdict(collections.Counter)
    cal_sancti_meta = {}
    for iso, rec in sorted(cal_days.items()):
        pr = rec["primary"]
        oid = pr["id"]
        if oid in temp_oid_map:
            continue
        mmdd = iso[5:]
        cal_sancti_occ[oid][mmdd] += 1
        cal_sancti_meta[oid] = pr

    for oid, counter in sorted(cal_sancti_occ.items()):
        # Choose canonical calendar date (most frequent; ties broken by earliest MM-DD, e.g., 11-30 before transferred 12-01)
        mmdd = sorted(counter.items(), key=lambda x: (-x[1], x[0]))[0][0]
        # Manual liturgical anchors where 2025-2030 calendar happened to transfer a feast more often
        if oid == "andreae":
            mmdd = "11-30"
        elif oid == "josephi":
            mmdd = "03-19"
        elif oid == "annuntiatione":
            mmdd = "03-25"
        elif oid == "mariaevirginisreginae":
            mmdd = "05-31"
        pr = cal_sancti_meta[oid]
        slug_to_primary_date[oid] = mmdd
        ent = {
            "mm_dd": mmdd,
            "ordotools_ids": [oid],
            "roman_yaml_ids": [],
            "title_la": pr.get("title") or oid,
            "title_en": pr.get("title_en") or "",
            "rank": pr.get("rank") or "",
            "rank_code": pr.get("rank_code") or "",
            "rank_num": pr.get("rank_num", 99),
            "color": pr.get("color") or "",
            "observed_dates": sorted(counter.keys()),
        }
        seen_slug_date[(mmdd, oid)] = ent
        feasts_by_date[mmdd].append(ent)

    # 2. Merge ordotools roman.yaml entries (captures fixed feasts shadowed by Sundays/major feasts in 2025–2030)
    for item in roman_yaml:
        mmdd = str(item.get("date") or "")
        if not re.match(r"^\d{2}-\d{2}$", mmdd):
            continue
        rid = str(item["id"])
        nt = item.get("name_translations") or {}
        la = tidy_la(str(nt.get("la") or "")).replace("Merdece", "Mercede")
        en = str(nt.get("en") or "")
        kws = set(keywords(la))

        # Check if this roman.yaml feast already matches an existing calendar feast on the same date
        matched = None
        for existing in feasts_by_date.get(mmdd, []):
            ekws = set(keywords(existing["title_la"]))
            if (kws and ekws and (kws & ekws)) or norm(la) == norm(existing["title_la"]):
                matched = existing
                break
        if matched is not None:
            if rid not in matched["roman_yaml_ids"]:
                matched["roman_yaml_ids"].append(rid)
            if en and not matched["title_en"]:
                matched["title_en"] = en
        else:
            ent = {
                "mm_dd": mmdd,
                "ordotools_ids": [],
                "roman_yaml_ids": [rid],
                "title_la": la or f"Festum {mmdd}",
                "title_en": en,
                "rank": str(item.get("rank_verbose") or ""),
                "rank_code": str(item.get("rank_verbose") or ""),
                "rank_num": int(item.get("rank_numeric") or 99),
                "color": str(item.get("color") or ""),
                "observed_dates": [],
            }
            feasts_by_date[mmdd].append(ent)

    # 3. Also ensure EVERY date present in 1942 scanned corpus_1942/Sancti/{01..12}.json is accounted for
    corpus_sancti_dates = {}
    for mm, mdata in corpus["Sancti"].items():
        for mmdd, pages in (mdata.get("dates") or {}).items():
            corpus_sancti_dates[mmdd] = pages
            if mmdd not in feasts_by_date:
                # Extract heading from the 1942 scanned page
                rh = pages[0].get("running_head", "") if pages else ""
                body_hint = " ".join(l["t"] for l in (pages[0].get("lines") or [])[:3]) if pages else ""
                feasts_by_date[mmdd].append({
                    "mm_dd": mmdd,
                    "ordotools_ids": [],
                    "roman_yaml_ids": [],
                    "title_la": rh or f"Proprium Sanctorum ({mmdd})",
                    "title_en": "",
                    "rank": "",
                    "rank_code": "",
                    "rank_num": 50,
                    "color": "",
                    "observed_dates": [],
                    "scan_only_hint": body_hint[:140],
                })

    # 4. Assign deterministic, chronologically self-sorting serial IDs: BRV-1942-S{MM}-{DD}{N}
    entries = []
    oid_map = {}
    month_counts = collections.Counter()
    status_counts = collections.Counter()

    for mmdd in sorted(feasts_by_date.keys()):
        mm, dd = mmdd.split("-")
        mcode = f"S{mm}"
        day_feasts = sorted(
            feasts_by_date[mmdd],
            key=lambda x: (
                1 if any("_oct_" in o for o in x["ordotools_ids"]) else 0,
                x.get("rank_num", 99),
                x["title_la"],
            ),
        )
        scan_pages = corpus_sancti_dates.get(mmdd, [])
        do_cand = f"Sancti/{mmdd}.txt"
        do_ref = do_cand if (DO_LATIN / do_cand).exists() else None

        for idx, ent in enumerate(day_feasts):
            serial_id = f"BRV-1942-{mcode}-{dd}{idx}"
            month_counts[mcode] += 1

            # Determine 1942 edition status & supplement links
            oids = ent["ordotools_ids"]
            primary_oid = oids[0] if oids else None
            comm_serial = infer_commune_serial(ent["title_la"])

            sup_serial = None
            sup_pages = []
            ed_note = None
            if primary_oid in POST_1942_IDS:
                ed_status = "post_1942_absent"
                ed_note = POST_1942_IDS[primary_oid]
            elif primary_oid in SUPPLEMENT_MAP:
                sup_serial, sup_key, ed_status = SUPPLEMENT_MAP[primary_oid]
                sup_pages = corpus["Supplements"].get(sup_key, {}).get("pages", [])
            elif scan_pages:
                ed_status = "confirmed_1942"
            else:
                # Search same month in 1942 Sancti by saint keywords
                kws = keywords(ent["title_la"])
                alt_pages = []
                if kws:
                    for dk, plist in (corpus["Sancti"].get(mm, {}).get("dates") or {}).items():
                        blob = norm(" ".join(pg.get("running_head", "") + " " + " ".join(l["t"] for l in pg["lines"][:4]) for pg in plist))
                        if any(kw in blob for kw in kws[:2]):
                            alt_pages = plist[:4]
                            break
                if alt_pages:
                    scan_pages_use = alt_pages
                    ed_status = "confirmed_1942"
                else:
                    scan_pages_use = []
                    ed_status = "commune_or_inline"
            if primary_oid in POST_1942_IDS:
                scan_pages_use = []
            elif primary_oid in SUPPLEMENT_MAP:
                scan_pages_use = scan_pages if ed_status == "confirmed_1942_plus_supplement" else sup_pages
            elif scan_pages:
                scan_pages_use = scan_pages

            status_counts[ed_status] += 1
            day_kind = "octave_day" if any("_oct_7" in o for o in oids) else ("infra_octavam" if any("_oct_" in o for o in oids) else "feast")

            rec = {
                "serial_id": serial_id,
                "month_code": mcode,
                "month_la": MONTH_NAMES_LA[mm],
                "mm_dd": mmdd,
                "ordotools_ids": oids,
                "roman_yaml_ids": ent["roman_yaml_ids"],
                "day_kind": day_kind,
                "title_la": ent["title_la"],
                "title_en": ent["title_en"],
                "rank": ent["rank"],
                "rank_code": ent["rank_code"],
                "color": ent["color"],
                "commune_serial_id": comm_serial,
                "supplement_serial_id": sup_serial,
                "edition_1942_status": ed_status,
                "proper_hour_slots": proper_slots_for_office(day_kind, ent["rank_code"], bool(scan_pages_use)),
                "scan_1942": cite_span(scan_pages_use[:6]) if scan_pages_use else None,
                "supplement_1942": cite_span(sup_pages[:6]) if sup_pages and scan_pages_use != sup_pages else None,
                "do_ref": do_ref,
            }
            rec["office_profile_id"] = resolve_profile_for_sanctoral(rec)
            if ed_note:
                rec["edition_note"] = ed_note
            entries.append(rec)
            for oid in oids:
                oid_map[oid] = serial_id
            for rid in ent["roman_yaml_ids"]:
                oid_map[f"roman:{rid}"] = serial_id

    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942)",
        "id_grammar": "BRV-1942-S<01..12>-<DD><N> (month + day + slot index 0..9)",
        "months": {f"S{m}": {"month_la": MONTH_NAMES_LA[m], "count": month_counts.get(f"S{m}", 0)} for m in sorted(MONTH_NAMES_LA)},
        "edition_status_counts": dict(status_counts),
        "total_sanctoral_entries": len(entries),
        "total_ordotools_ids_mapped": len(oid_map),
        "entries": entries,
    }, oid_map


# ---------------------------------------------------------------------------
# 5. Update hours/<Hour>/ordinary/00-skeleton.{json,md} & Generate REGISTRY.md
# ---------------------------------------------------------------------------

def update_hour_skeleton_files(hours_reg: dict, profiles_reg: dict):
    """Enrich existing hours/<Hour>/ordinary/00-skeleton.{json,md} with canonical serial IDs and modular profile combinations."""
    by_hour_combos = profiles_reg.get("by_hour_combinations", {})
    for h in hours_reg["hours"]:
        if h["hour"] == "Ante_Post":
            continue
        ord_dir = HOURS_DIR / h["hour"] / "ordinary"
        ord_dir.mkdir(parents=True, exist_ok=True)
        hcombo = by_hour_combos.get(h["hour"], {})
        out = {
            "serial_id": h["serial_id"],
            "hour_code": h["hour_code"],
            "order": h["order"],
            "latin_name": h["latin_name"],
            "english_name": h["english_name"],
            "ordinarium_1942": h["ordinarium_1942"],
            "baseline_profile": hcombo.get("baseline_profile", "BRV-1942-PRF-000"),
            "baseline_slot_sequence": hcombo.get("baseline_slot_sequence", []),
            "profile_combinations": hcombo.get("combinations", []),
            "ordinary": [
                {
                    "serial_id": sl["serial_id"],
                    "slot": sl["slot"],
                    "title": sl["title_la"],
                    "title_en": sl["title_en"],
                    "fixed": sl["fixed"],
                    "mutability": sl["mutability"],
                    "source_layer": sl["source_layer"],
                    "ordotools_rule": sl["ordotools_rule"],
                    "do_section_ref": sl["do_section_ref"],
                    **({"subslots": sl["subslots"]} if "subslots" in sl else {}),
                }
                for sl in h["slots"]
            ],
        }
        (ord_dir / "00-skeleton.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        md = [
            f"# {h['hour']} — Canonical Serialized Skeleton (`{h['serial_id']}`)",
            "",
            f"- **Latin:** {h['latin_name']}",
            f"- **1942 Ordinarium Source:** {h['ordinarium_1942']['citation'] if h['ordinarium_1942'] else 'N/A'}",
            f"- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)",
            f"- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `{' → '.join(x.split('-')[-1] for x in hcombo.get('baseline_slot_sequence', []))}`",
            "",
            "## All Serialized Slots",
            "",
            "| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |",
            "|---|---|---|---|---|",
        ]
        for sl in h["slots"]:
            md.append(f"| `{sl['serial_id']}` | `{sl['slot']}` | {sl['title_la']} | `{sl['mutability']}` | `{sl['source_layer']}` |")
            for sub in sl.get("subslots", []):
                md.append(f"| `{sub['serial_id']}` | `↳ {sub['slot']}` | {sub['title_la']} | `{sub['mutability']}` | `{sl['source_layer']}` |")
        md.extend([
            "",
            "## Modular Slot-ID Combinations by Office Profile",
            "",
            "| Kind | Slot Sequence (`BRV-1942-" + h["hour_code"] + "-...`) | Active Profiles |",
            "|---|---|---|",
        ])
        for comb in hcombo.get("combinations", []):
            kind = "**Baseline**" if comb["is_baseline"] else ("**Macroscopic Override**" if comb["macroscopic_override"] else "Modular Variant")
            seq = " → ".join(s.replace(f"BRV-1942-{h['hour_code']}-", "") for s in comb["slot_sequence"])
            profs = ", ".join(f"`{p.replace('BRV-1942-', '')}`" for p in comb["used_by_profiles"])
            md.append(f"| {kind} | `{seq}` | {profs} |")
        (ord_dir / "00-skeleton.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def write_registry_markdown(hours_reg: dict, profiles_reg: dict, psalt_reg: dict, comm_reg: dict, temp_reg: dict, sanc_reg: dict, master_idx: dict):
    lines = [
        "# Breviarium Romanum (1942) — Canonical Serial ID Registry",
        "",
        "Authoritative serialized taxonomy for the Pre-1955 Roman Breviary (*Divino Afflatu* rubrics),",
        "anchored to the 1942 scanned corpus (`corpus_1942/`, 5,375 pages) and driven by `ordotools`.",
        "Divinum Officium (1954) section keys and filenames are recorded strictly as side references.",
        "",
        "## 1. Serial Number Grammar (`BRV-1942`)",
        "",
        "| Domain | Pattern | Count | Description |",
        "|---|---|---:|---|",
        f"| Ante / Post & 8 Canonical Hours | `BRV-1942-H<00..08>-<NNN>[.<NN>]` | {hours_reg['counts']['total_serial_nodes']} slots/subslots | Fixed Ordinary, variable Proper, and special override slots per Hour |",
        f"| Modular Office Profiles | `BRV-1942-PRF-<000..014>[E|P]` | {profiles_reg['counts']['total_profiles']} profiles | Baseline + seasonal/feast/Triduum/All Souls slot-ID combinations per Hour |",
        f"| Weekly Psalter | `BRV-1942-P<01..07>-H<01..08>` | 56 blocks | Dominica–Sabbato × 8 Hours (`corpus_1942/Psalterium/`) |",
        f"| Proprium de Tempore | `BRV-1942-T<01..07>-<NNN>` | {temp_reg['total_canonical_entries']} canonical days | All liturgical seasons, Sundays, ferias, vigils, octaves, Ember Days, resumed weeks |",
        f"| Proprium Sanctorum | `BRV-1942-S<01..12>-<DD><N>` | {sanc_reg['total_sanctoral_entries']} entries | Complete fixed-date Sanctoral cycle (`01-01`–`12-31`), self-sorting by calendar date |",
        f"| Commune Sanctorum | `BRV-1942-C<01..12>` | {len(comm_reg['commune'])} classes | Common of Apostles, Martyrs, Confessors, Virgins, Dedication, B.M.V. |",
        f"| Supplements & Bound Inserts | `BRV-1942-SUP-<001..003>` | {len(comm_reg['supplements'])} offices | Assumption 1950, Immaculate Heart, Queenship of B.M.V. 1954 |",
        "",
        "## 2. Modular Office Profiles (`PRF-000` Baseline → Macroscopic Overrides)",
        "",
        "Every Hour uses a **baseline slot-ID combination** (`BRV-1942-PRF-000`, e.g., a regular Double feast on a Wednesday in September).",
        "Standard days cycle cleanly by swapping only Psalter/Proper/Preces/Nocturn bindings; only extraordinary days (`macroscopic_change: true`,",
        "such as **Sacrum Triduum / Tenebræ**, **Easter Octave *Hæc dies***, **Pentecost Octave**, **Epiphany Matins**, and **All Souls' Day**)",
        "alter the macroscopic Hour skeleton.",
        "",
        "| Profile ID | Liturgical Day / Feast Type | Macroscopic Override? | Hours Modified vs Baseline |",
        "|---|---|---|---|",
    ]
    for pr in profiles_reg["profiles"]:
        mod_hrs = ", ".join(pr["delta_vs_baseline"].keys()) if pr["delta_vs_baseline"] else "— (Baseline)"
        mflag = "**YES**" if pr["macroscopic_change"] else "No (modular cycling)"
        lines.append(f"| `{pr['serial_id']}` | {pr['name_en']} | {mflag} | {mod_hrs} |")
    lines.extend([
        "",
        "## 3. Canonical Hour Skeletons (`H00`–`H08`)",
        "",
    ])
    for h in hours_reg["hours"]:
        cite = h["ordinarium_1942"]["citation"] if h.get("ordinarium_1942") else "—"
        lines.append(f"### `{h['serial_id']}` — {h['hour']} (*{h['latin_name']}*) · {cite}")
        lines.append("")
        lines.append("| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |")
        lines.append("|---|---|---|---|---|---|")
        for sl in h["slots"]:
            lines.append(f"| `{sl['serial_id']}` | `{sl['slot']}` | {sl['title_la']} | `{sl['mutability']}` | `{sl['ordotools_rule']}` | `{sl['do_section_ref']}` |")
            for sub in sl.get("subslots", []):
                lines.append(f"| `{sub['serial_id']}` | `↳ {sub['slot']}` | {sub['title_la']} | `{sub['mutability']}` | — | `{sub['do_section_ref']}` |")
        lines.append("")

    lines.extend([
        "## 3. Temporal Daily Propers Summary (`T01`–`T07`)",
        "",
        "| Season Code | Season (Latin) | Canonical Entries | Example Serial IDs |",
        "|---|---|---:|---|",
    ])
    for sc, sm in temp_reg["seasons"].items():
        ex = [e["serial_id"] + " " + e["title_la"] for e in temp_reg["entries"] if e["season_code"] == sc][:2]
        lines.append(f"| `{sc}` | {sm['latin']} | {sm['count']} | {' · '.join(ex)} |")

    lines.extend([
        "",
        "## 4. Sanctoral Daily Propers Summary (`S01`–`S12`)",
        "",
        "| Month Code | Month (Latin) | Entries | Example Serial IDs |",
        "|---|---|---:|---|",
    ])
    for mc, mm in sanc_reg["months"].items():
        ex = [e["serial_id"] + " " + e["title_la"] for e in sanc_reg["entries"] if e["month_code"] == mc][:2]
        lines.append(f"| `{mc}` | {mm['month_la']} | {mm['count']} | {' · '.join(ex)} |")

    lines.extend([
        "",
        "## 5. Commune & Supplements (`C01`–`C12`, `SUP-001`–`SUP-003`)",
        "",
        "| Serial ID | Title | 1942 Scan Citation | DO Side Ref |",
        "|---|---|---|---|",
    ])
    for c in comm_reg["commune"]:
        cite = c["scan_1942"]["citation"] if c.get("scan_1942") else "—"
        lines.append(f"| `{c['serial_id']}` | {c['title_la']} | {cite} | `{c['do_ref']}` |")
    for s in comm_reg["supplements"]:
        cite = s["scan_1942"]["citation"] if s.get("scan_1942") else "—"
        lines.append(f"| `{s['serial_id']}` | {s['title_la']} | {cite} | `{s['source_kind']}` |")

    lines.extend([
        "",
        "## 6. Verification Integrity",
        "",
        f"- **Unique Serial IDs validated:** `{master_idx['verification']['total_unique_serial_ids']}` (0 collisions)",
        f"- **Calendar 2025–2030 coverage:** `{master_idx['verification']['calendar_days_resolved']} / {master_idx['verification']['calendar_days_total']}` days (`100.0%`)",
        f"- **Machine-readable registries:** `corpus_1942/registry/` & `docs/data/registry/`",
        "",
    ])
    text = "\n".join(lines)
    (REG_DIR / "REGISTRY.md").write_text(text, encoding="utf-8")
    (DOCS_REG_DIR / "REGISTRY.md").write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def load_corpus() -> dict:
    corpus = {k: {} for k in ("Ordinarium", "Psalterium", "Tempora", "Sancti", "Commune", "Supplements")}
    for sub in corpus:
        for f in sorted((CORPUS_DIR / sub).glob("*.json")):
            corpus[sub][f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return corpus


def main():
    REG_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_REG_DIR.mkdir(parents=True, exist_ok=True)

    corpus = load_corpus()

    # Load all 6 years of ordotools calendar output (2025..2030)
    cal_days = {}
    for p in sorted(CAL_DIR.glob("20*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        cal_days.update(d)

    # Load ordotools YAML catalogs if available
    temp_yaml = []
    roman_yaml = []
    if yaml is not None and ORDOTOOLS_DIR.exists():
        tp = ORDOTOOLS_DIR / "data" / "temporal" / "temporal_cycle.yaml"
        rp = ORDOTOOLS_DIR / "data" / "dioceses" / "roman.yaml"
        if tp.exists():
            temp_yaml = yaml.safe_load(tp.read_text(encoding="utf-8")).get("feasts", [])
        if rp.exists():
            roman_yaml = yaml.safe_load(rp.read_text(encoding="utf-8")).get("feasts", [])

    hours_reg = build_hours_skeleton(corpus)
    profiles_reg = build_office_profiles()
    psalt_reg = build_psalter_registry(corpus)
    comm_reg = build_commune_and_supplements(corpus)
    temp_reg, temp_oid_map = build_tempora_registry(corpus, cal_days, temp_yaml)
    sanc_reg, sanc_oid_map = build_sancti_registry(corpus, cal_days, roman_yaml, temp_oid_map)

    # Merge ordotools ID resolver map
    ordotools_map = {**temp_oid_map, **sanc_oid_map}

    # --- Strict Verification Checks ---
    all_serials: list[str] = []
    valid_hour_slots: set[str] = set()
    for h in hours_reg["hours"]:
        all_serials.append(h["serial_id"])
        for sl in h["slots"]:
            all_serials.append(sl["serial_id"])
            valid_hour_slots.add(sl["serial_id"])
            for sub in sl.get("subslots", []):
                all_serials.append(sub["serial_id"])
                valid_hour_slots.add(sub["serial_id"])

    valid_profiles: set[str] = set()
    for pr in profiles_reg["profiles"]:
        all_serials.append(pr["serial_id"])
        valid_profiles.add(pr["serial_id"])
        for hname, hcfg in pr["hours"].items():
            for sid in hcfg["slots"]:
                assert sid in valid_hour_slots, f"UNKNOWN SLOT ID {sid} IN PROFILE {pr['serial_id']} ({hname})"

    for wd in psalt_reg["weekdays"]:
        all_serials.append(wd["serial_id"])
        for hr in wd["hours"]:
            all_serials.append(hr["serial_id"])
    for c in comm_reg["commune"]:
        all_serials.append(c["serial_id"])
    for s in comm_reg["supplements"]:
        all_serials.append(s["serial_id"])
    for e in temp_reg["entries"]:
        all_serials.append(e["serial_id"])
        assert e["office_profile_id"] in valid_profiles, f"INVALID PROFILE {e['office_profile_id']} ON {e['serial_id']}"
    for e in sanc_reg["entries"]:
        all_serials.append(e["serial_id"])
        assert e["office_profile_id"] in valid_profiles, f"INVALID PROFILE {e['office_profile_id']} ON {e['serial_id']}"

    dups = [k for k, v in collections.Counter(all_serials).items() if v > 1]
    assert not dups, f"DUPLICATE SERIAL IDs DETECTED: {dups}"

    # Verify 100% of 2025..2030 calendar days resolve to BOTH a valid serial ID and a valid Office Profile
    unresolved_days = []
    profile_dist = collections.Counter()
    for iso, rec in sorted(cal_days.items()):
        pid = rec["primary"]["id"]
        if pid not in ordotools_map:
            unresolved_days.append((iso, pid, rec["primary"]["title"]))
        prof_id = resolve_profile_for_calendar_day(rec)
        assert prof_id in valid_profiles, f"INVALID CALENDAR PROFILE {prof_id} ON {iso}"
        profile_dist[prof_id] += 1
    assert not unresolved_days, f"UNRESOLVED CALENDAR DAYS: {unresolved_days[:10]}"

    master_index = {
        "schema_version": "1.1.0",
        "edition": "Breviarium Romanum (1942, Divino Afflatu)",
        "prefix": "BRV-1942",
        "files": {
            "hours_skeleton": "hours_skeleton.json",
            "office_profiles": "office_profiles.json",
            "psalterium": "psalterium_registry.json",
            "commune_and_supplements": "commune_registry.json",
            "tempora_propers": "tempora_propers.json",
            "sancti_propers": "sancti_propers.json",
            "ordotools_id_map": "ordotools_id_map.json",
            "documentation": "REGISTRY.md",
        },
        "counts": {
            "hours_including_ante_post": hours_reg["counts"]["hours_including_ante_post"],
            "hour_slots_and_subslots": hours_reg["counts"]["total_serial_nodes"],
            "office_profiles": profiles_reg["counts"]["total_profiles"],
            "macroscopic_override_profiles": profiles_reg["counts"]["macroscopic_override_profiles"],
            "psalter_blocks": sum(len(w["hours"]) for w in psalt_reg["weekdays"]),
            "commune_classes": len(comm_reg["commune"]),
            "supplements": len(comm_reg["supplements"]),
            "tempora_canonical_entries": temp_reg["total_canonical_entries"],
            "sancti_entries": sanc_reg["total_sanctoral_entries"],
            "ordotools_ids_mapped": len(ordotools_map),
        },
        "verification": {
            "total_unique_serial_ids": len(all_serials),
            "duplicate_serial_ids": 0,
            "calendar_days_total": len(cal_days),
            "calendar_days_resolved": len(cal_days) - len(unresolved_days),
            "calendar_coverage_pct": 100.0,
            "calendar_profile_distribution_2025_2030": dict(sorted(profile_dist.items())),
        },
    }

    artifacts = {
        "index.json": master_index,
        "hours_skeleton.json": hours_reg,
        "office_profiles.json": profiles_reg,
        "psalterium_registry.json": psalt_reg,
        "commune_registry.json": comm_reg,
        "tempora_propers.json": temp_reg,
        "sancti_propers.json": sanc_reg,
        "ordotools_id_map.json": ordotools_map,
    }
    for fname, payload in artifacts.items():
        pretty = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        compact = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        (REG_DIR / fname).write_text(pretty, encoding="utf-8")
        (DOCS_REG_DIR / fname).write_text(pretty if fname == "index.json" else compact, encoding="utf-8")

    update_hour_skeleton_files(hours_reg, profiles_reg)
    write_registry_markdown(hours_reg, profiles_reg, psalt_reg, comm_reg, temp_reg, sanc_reg, master_index)

    print("Built canonical BRV-1942 Serial ID Registries -> corpus_1942/registry/ & docs/data/registry/")
    print(json.dumps(master_index["counts"], indent=2))
    print(json.dumps(master_index["verification"], indent=2))


if __name__ == "__main__":
    main()
