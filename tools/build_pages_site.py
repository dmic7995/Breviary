#!/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
"""
build_pages_site.py — Generates `docs/data/` for the GitHub Pages Divine Office
reader (`dmic7995/Breviary`), combining:
  - the calendar and each day's Office from `ordotools` (tools/build_ordo_calendar.py)
  - 8 Canonical Hour skeletons (`ordinary/00-skeleton.json`)
  - Hydrated Ordinary texts & Divinum Officium reference snippets
  - Season-organized Propers index per hour
  - Recertification & verification telemetry
"""

import datetime
import json
import shutil
import sys
from pathlib import Path
import front_matter

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCS_DATA = DOCS / "data"
ORDOTOOLS_ROOT = Path("/Users/danielmichael/Desktop/ordotools-master")
sys.path.insert(0, str(ORDOTOOLS_ROOT))

from ordotools.tools.temporal import Temporal  # noqa: E402
from ordotools.tools.repositories.feasts_repo import FeastsRepository  # noqa: E402
from ordotools.tools.repositories.translations_repo import TranslationsRepository  # noqa: E402

HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]


def infer_season_for_date(d: datetime.date, temporal_id: str | None) -> str:
    tid = (temporal_id or "").lower()
    if "adv" in tid:
        return "Adventus"
    if "nat" in tid or (d.month == 12 and d.day >= 25) or (d.month == 1 and d.day <= 5):
        return "Nativitas"
    if "epi" in tid or (d.month == 1 and 6 <= d.day <= 13):
        return "Epiphania"
    if any(k in tid for k in ("sept", "sex", "quin", "quad", "ash", "palm", "pass")):
        return "Septuagesima_Quadragesima"
    if any(k in tid for k in ("pasc", "easter", "asc")):
        return "Pascha"
    if "pent" in tid or "trin" in tid or "corp" in tid:
        return "Pentecoste_Post_Pentecosten"
    return "Proprium_De_Tempore_Generale"


def main():
    DOCS_DATA.mkdir(parents=True, exist_ok=True)
    (DOCS_DATA / "hours").mkdir(parents=True, exist_ok=True)

    # 1. Copy summary JSONs
    for rel in [
        "breviary_meta.json",
        "hours_index.json",
        "recertification/manifest.json",
        "recertification/divinum_officium_audit.json",
        "recertification/ordotools_eval_report.json",
    ]:
        src = ROOT / "data" / rel
        if src.exists():
            dst = DOCS_DATA / Path(rel).name
            shutil.copy2(src, dst)

    # 2. The calendar and each day's Office come from ordotools' settled calendar and
    #    ordo lines; see tools/build_ordo_calendar.py (run at the end, after sections.json,
    #    so rubric paragraphs can be located in the 1942 volume).


    # 3. Export Breviary Sections (Bulls, Calendar & Computus, Instructionals, Psalter, Tempora, Sancti, Commune, Appendix)
    hiemalis_pages = []
    for shard in sorted((ROOT / "data" / "content").glob("pars-hiemalis-*.json")):
        hiemalis_pages.extend(json.loads(shard.read_text(encoding="utf-8")))

    def slice_pages(lo: int, hi: int, limit: int = 30) -> list:
        out = []
        for p in hiemalis_pages:
            if lo <= p["page"] <= hi and p.get("items"):
                out.append({
                    "page": p["page"],
                    "text": "\n\n".join(it["text"] for it in p["items"]),
                })
                if len(out) >= limit:
                    break
        return out

    def slice_division(div_name: str, limit: int = 20) -> list:
        out = []
        for shard in sorted((ROOT / "data" / "content").glob("*.json")):
            for p in json.loads(shard.read_text(encoding="utf-8")):
                if p.get("division") == div_name and p.get("items"):
                    out.append({
                        "volume": p["volume"],
                        "page": p["page"],
                        "hour": p["hour"],
                        "text": "\n\n".join(it["text"] for it in p["items"][:6]),
                    })
                    if len(out) >= limit:
                        return out
        return out

    front = front_matter.load()
    sections = [
        {
            "id": "bulls",
            "title": "Bulls & Apostolic Constitutions",
            "latin_title": "Bullæ Apostolicæ (S. Pius V · S. Pius X)",
            "pages_range": "pp. 3–10 (Pars Hiemalis)",
            "description": "Papal Bulls and Apostolic Constitutions promulgating and reforming the Roman Breviary (Quod a nobis, Divino afflatu).",
            "entries": front["bulls"],
        },
        {
            "id": "calendar",
            "title": "Liturgical Calendar & Computus",
            "latin_title": "De Anno, Tabulæ Paschales & Kalendarium",
            "pages_range": "pp. 10–35 (Pars Hiemalis)",
            "description": "Epacts, Dominical Letters, Paschal Tables, Movable Feasts, and the Twelve-Month Roman Kalendarium.",
            "entries": front["calendar"],
        },
        {
            "id": "instructionals",
            "title": "General Rubrics & Instructionals",
            "latin_title": "Rubricæ Generales Breviarii & Rubricæ «Divino Afflatu»",
            "pages_range": "pp. 36–92 (Pars Hiemalis)",
            "description": "Canonical rules for Office rank, occurrence, concurrence, commemorations, lessons, absolutions, and blessings, with the feasts by rank and the two tables of precedence.",
            "entries": front["instructionals"],
        },
        {
            "id": "psalter",
            "title": "Ordinary & Weekly Psalter",
            "latin_title": "Ordinarium Divini Officii & Psalterium per Hebdomadam",
            "pages_range": "Ordinary & Psalter",
            "description": "Fixed Ordinary prayers and the weekly distribution of the 150 Psalms across the 8 Canonical Hours.",
            "entries": slice_division("Ordinary & Psalter", limit=24),
        },
        {
            "id": "tempora",
            "title": "Proper of the Season",
            "latin_title": "Proprium de Tempore",
            "pages_range": "All 4 Volumes",
            "description": "Advent, Christmastide, Epiphany, Septuagesima, Lent, Passiontide, Eastertide, and Sundays after Pentecost.",
            "entries": slice_division("Proprium de Tempore", limit=24),
        },
        {
            "id": "sancti",
            "title": "Proper of Saints",
            "latin_title": "Proprium Sanctorum",
            "pages_range": "All 4 Volumes",
            "description": "Fixed-date feasts of the Saints across the liturgical year.",
            "entries": slice_division("Proprium Sanctorum", limit=24),
        },
        {
            "id": "commune",
            "title": "Common of Saints",
            "latin_title": "Commune Sanctorum",
            "pages_range": "All 4 Volumes",
            "description": "Common Offices for Apostles, Martyrs, Confessors, Virgins, Holy Women, and Dedication of a Church.",
            "entries": slice_division("Commune Sanctorum", limit=24),
        },
        {
            "id": "appendix",
            "title": "Appendix & Votive Offices",
            "latin_title": "Officium Parvum B.M.V. · Defunctorum · Itinerarium",
            "pages_range": "pp. 1220–1347 (Pars Hiemalis)",
            "description": "Little Office of the Blessed Virgin Mary, Office of the Dead, Penitential Psalms, Gradual Psalms, and Itinerary.",
            "entries": slice_pages(1220, 1347, limit=24),
        },
        {
            "id": "indices",
            "title": "Indices",
            "latin_title": "Indices Psalmorum, Canticorum, Hymnorum & Festorum",
            "pages_range": "pp. 1336–1347 (Pars Hiemalis)",
            "description": "Psalms by number and by first words, canticles, hymns, feasts, the Common and the Appendix, with the page numbers of the print.",
            "entries": front["indices"],
        },
    ]
    (DOCS_DATA / "sections.json").write_text(json.dumps(sections, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 4. Copy per-hour skeletons, ordinary-texts, divinum_officium_ref, and seasonal propers (first shard per season for fast web load)
    for h in HOURS:
        h_src = ROOT / "hours" / h
        h_dst = DOCS_DATA / "hours" / h
        (h_dst / "ordinary").mkdir(parents=True, exist_ok=True)
        (h_dst / "seasons").mkdir(parents=True, exist_ok=True)

        for fname in ["00-skeleton.json", "ordinary-texts.json", "divinum_officium_ref.txt"]:
            fsrc = h_src / "ordinary" / fname
            if fsrc.exists():
                shutil.copy2(fsrc, h_dst / "ordinary" / fname)

        for s_dir in sorted((h_src / "seasons").glob("*")):
            if not s_dir.is_dir():
                continue
            dst_s = h_dst / "seasons" / s_dir.name
            dst_s.mkdir(parents=True, exist_ok=True)
            p1 = s_dir / "propers-01.json"
            if p1.exists():
                shutil.copy2(p1, dst_s / "propers-01.json")

    import build_ordo_calendar  # noqa: E402  (same folder)
    sys.argv = [sys.argv[0]]
    build_ordo_calendar.main()
    print(f"Built docs/data/ with {len(HOURS)} hours.")


if __name__ == "__main__":
    main()
