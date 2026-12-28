#!/usr/bin/env python3
"""
build_hour_skeletons.py — Creates the Pre-1955 skeletonized Divine Office
structure under `hours/<Hour>/ordinary/` and `hours/<Hour>/propers/`,
linking fixed Ordinary parts with variable daily/seasonal slots for ordotools.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOURS_DIR = ROOT / "hours"
DATA_DIR = ROOT / "data"
CONTENT_DIR = DATA_DIR / "content"

SEASON_PATTERNS = [
    ("Adventus", re.compile(r"\b(Adventus|Dominica [I1V]+ Adventus|Rorate)\b", re.I)),
    ("Nativitas", re.compile(r"\b(Nativitate|Natale Domini|Circumcisione|SS\. Nominis Jesu|Sanctæ Familiæ)\b", re.I)),
    ("Epiphania", re.compile(r"\b(Epiphania|post Epiphaniam)\b", re.I)),
    ("Septuagesima_Quadragesima", re.compile(r"\b(Septuagesim|Sexagesim|Quinquagesim|Quadragesim|Cinerum|Passionis|Hebdomada Sancta|Palmarum)\b", re.I)),
    ("Pascha", re.compile(r"\b(Pasch|Resurrectione|Ascensione|post Pascha|In Albis)\b", re.I)),
    ("Pentecoste_Post_Pentecosten", re.compile(r"\b(Pentecost|Trinitatis|Corporis Christi|Sacratissimi Cordis)\b", re.I)),
]


def detect_season(division: str, items: list) -> str:
    if division == "Ordinary & Psalter":
        return "Psalterium_Per_Hebdomadam"
    if division == "Proprium Sanctorum":
        return "Proprium_Sanctorum"
    if division == "Commune Sanctorum":
        return "Commune_Sanctorum"
    text = " ".join(it.get("text", "") for it in items[:6])
    for season, pat in SEASON_PATTERNS:
        if pat.search(text):
            return season
    return "Proprium_De_Tempore_Generale"

# Canonical Pre-1955 Roman Breviary skeleton per hour
HOUR_SKELETONS = {
    "Matins": {
        "order": 1,
        "latin_name": "Ad Matutinum",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave, Credo (secreto)", "fixed": True},
            {"slot": "domine_labia", "title": "℣. Dómine, lábia mea apéries. ℟. Et os meum annuntiábit laudem tuam.", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde. ℟. Dómine, ad adjuvándum me festína. Glória Patri...", "fixed": True},
            {"slot": "invitatory", "title": "Invitatorium & Psalmus 94 (Venite, exsultemus)", "fixed": False, "source": "propers/invitatory"},
            {"slot": "hymn", "title": "Hymnus", "fixed": False, "source": "propers/hymns"},
            {"slot": "nocturn_1", "title": "In I. Nocturno: Antiphonæ, Psalmi, Versus, Pater, Absolutio, Benedictiones & Lectiones I–III", "fixed": False, "source": "propers/nocturns"},
            {"slot": "nocturn_2", "title": "In II. Nocturno: Antiphonæ, Psalmi, Versus, Pater, Absolutio, Benedictiones & Lectiones IV–VI", "fixed": False, "source": "propers/nocturns"},
            {"slot": "nocturn_3", "title": "In III. Nocturno: Antiphonæ, Psalmi, Versus, Pater, Absolutio, Benedictiones & Lectiones VII–IX", "fixed": False, "source": "propers/nocturns"},
            {"slot": "te_deum", "title": "Te Deum laudámus (when prescribed)", "fixed": True},
        ],
    },
    "Lauds": {
        "order": 2,
        "latin_name": "Ad Laudes",
        "ordinary": [
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde. ℟. Dómine, ad adjuvándum me festína.", "fixed": True},
            {"slot": "psalmody", "title": "5 Antiphonæ et 5 Psalmi / Canticum V.T.", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum", "title": "Capítulum", "fixed": False, "source": "propers/capitula"},
            {"slot": "hymn", "title": "Hymnus", "fixed": False, "source": "propers/hymns"},
            {"slot": "versus", "title": "℣. et ℟.", "fixed": False, "source": "propers/verses"},
            {"slot": "benedictus", "title": "Antiphona ad Benedíctus & Cánticum Zachariæ (Luc. i. 68–79)", "fixed": False, "source": "propers/benedictus_antiphon"},
            {"slot": "preces", "title": "Preces Feriales (when prescribed)", "fixed": False, "source": "propers/preces"},
            {"slot": "oratio", "title": "Dóminus vobíscum · Oratio (Collecta) & Commemorationes", "fixed": False, "source": "propers/collects"},
            {"slot": "conclusion", "title": "Benedicámus Dómino · Fidélium ánimæ", "fixed": True},
        ],
    },
    "Prime": {
        "order": 3,
        "latin_name": "Ad Primam",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave, Credo (secreto)", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde. ℟. Dómine, ad adjuvándum me festína.", "fixed": True},
            {"slot": "hymn", "title": "Hymnus: Jam lucis orto sídere", "fixed": True, "text": "Jam lucis orto sídere, Deum precémur súpplices, ut in diúrnis áctibus nos servet a nocéntibus..."},
            {"slot": "psalmody", "title": "Antiphona & Psalmi ad Primam (e.g. Deus in nomine tuo, Confitemini / Beati immaculati, Retribue)", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum", "title": "Capítulum: 'Regi sæculórum' (Dominica/Festa) vel 'Pacem et veritátem' (Feria)", "fixed": False, "source": "propers/capitula"},
            {"slot": "responsorium_breve", "title": "Responsorium breve: Christe, Fili Dei vivi, miserére nobis", "fixed": True},
            {"slot": "preces", "title": "Preces Dominicales / Feriales (Kyrie, Pater, Credo, Confiteor, Misereatur)", "fixed": False, "source": "propers/preces"},
            {"slot": "oratio", "title": "Oratio: Dómine Deus omnípotens, qui ad princípium hujus diéi nos perveníre fecísti...", "fixed": True},
            {"slot": "martyrologium", "title": "Martyrologium (in Choro / extra Chorum)", "fixed": False, "source": "propers/martyrology"},
            {"slot": "pretiosa_and_office_of_chapter", "title": "Pretiósa in conspéctu Dómini · Sancta María · Deus in adjutórium (ter) · Respice in servos · Dirígere et sanctificáre · Lectio brevis · Adjutórium nostrum · Benedicite", "fixed": True},
        ],
    },
    "Terce": {
        "order": 4,
        "latin_name": "Ad Tertiam",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave (secreto)", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde.", "fixed": True},
            {"slot": "hymn", "title": "Hymnus: Nunc Sancte nobis Spíritus", "fixed": True},
            {"slot": "psalmody", "title": "Antiphona & 3 Divisiones Psalmorum", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum_resp", "title": "Capítulum, Responsorium breve & ℣.", "fixed": False, "source": "propers/capitula"},
            {"slot": "oratio", "title": "Oratio (Collecta diei)", "fixed": False, "source": "propers/collects"},
            {"slot": "conclusion", "title": "Benedicámus Dómino · Fidélium ánimæ", "fixed": True},
        ],
    },
    "Sext": {
        "order": 5,
        "latin_name": "Ad Sextam",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave (secreto)", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde.", "fixed": True},
            {"slot": "hymn", "title": "Hymnus: Rector potens, verax Deus", "fixed": True},
            {"slot": "psalmody", "title": "Antiphona & 3 Divisiones Psalmorum", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum_resp", "title": "Capítulum, Responsorium breve & ℣.", "fixed": False, "source": "propers/capitula"},
            {"slot": "oratio", "title": "Oratio (Collecta diei)", "fixed": False, "source": "propers/collects"},
            {"slot": "conclusion", "title": "Benedicámus Dómino · Fidélium ánimæ", "fixed": True},
        ],
    },
    "None": {
        "order": 6,
        "latin_name": "Ad Nonam",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave (secreto)", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde.", "fixed": True},
            {"slot": "hymn", "title": "Hymnus: Rerum Deus tenax vigor", "fixed": True},
            {"slot": "psalmody", "title": "Antiphona & 3 Divisiones Psalmorum", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum_resp", "title": "Capítulum, Responsorium breve & ℣.", "fixed": False, "source": "propers/capitula"},
            {"slot": "oratio", "title": "Oratio (Collecta diei)", "fixed": False, "source": "propers/collects"},
            {"slot": "conclusion", "title": "Benedicámus Dómino · Fidélium ánimæ", "fixed": True},
        ],
    },
    "Vespers": {
        "order": 7,
        "latin_name": "Ad Vesperas",
        "ordinary": [
            {"slot": "opening_secret", "title": "Pater, Ave (secreto)", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde.", "fixed": True},
            {"slot": "psalmody", "title": "5 Antiphonæ et 5 Psalmi", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "capitulum", "title": "Capítulum", "fixed": False, "source": "propers/capitula"},
            {"slot": "hymn", "title": "Hymnus", "fixed": False, "source": "propers/hymns"},
            {"slot": "versus", "title": "℣. et ℟.", "fixed": False, "source": "propers/verses"},
            {"slot": "magnificat", "title": "Antiphona ad Magníficat & Cánticum B. Mariæ Virg. (Luc. i. 46–55)", "fixed": False, "source": "propers/magnificat_antiphon"},
            {"slot": "preces", "title": "Preces Feriales (when prescribed)", "fixed": False, "source": "propers/preces"},
            {"slot": "oratio", "title": "Dóminus vobíscum · Oratio (Collecta) & Commemorationes", "fixed": False, "source": "propers/collects"},
            {"slot": "conclusion", "title": "Benedicámus Dómino · Fidélium ánimæ", "fixed": True},
        ],
    },
    "Compline": {
        "order": 8,
        "latin_name": "Ad Completorium",
        "ordinary": [
            {"slot": "benedictio", "title": "℣. Jube, domne, benedícere. Benedictio: Noctem quiétam...", "fixed": True},
            {"slot": "lectio_brevis", "title": "Léctio brevis: Fratres, sóbrii estóte, et vigiláte (1 Petr. v. 8–9)", "fixed": True},
            {"slot": "confiteor", "title": "Adjutórium nostrum · Pater (secreto) · Confíteor · Misereátur · Indulgéntiam · Convérte nos", "fixed": True},
            {"slot": "deus_in_adjutorium", "title": "℣. Deus, in adjutórium meum inténde.", "fixed": True},
            {"slot": "psalmody", "title": "Antiphona & Psalmi ad Completorium (Dominical/Ferial)", "fixed": False, "source": "propers/psalms_and_antiphons"},
            {"slot": "hymn", "title": "Hymnus: Te lucis ante términum", "fixed": True},
            {"slot": "capitulum", "title": "Capítulum: Tu autem in nobis es, Dómine (Jerem. xiv. 9)", "fixed": True},
            {"slot": "responsorium_breve", "title": "Responsorium breve: In manus tuas, Dómine · Custódi nos", "fixed": True},
            {"slot": "nunc_dimittis", "title": "Antiphona Salva nos & Cánticum Simeónis (Nunc dimíttis)", "fixed": True},
            {"slot": "preces_and_oratio", "title": "Preces Dominicales (when prescribed) · Oratio: Vísita, quǽsumus, Dómine", "fixed": True},
            {"slot": "marian_antiphon", "title": "Antiphona B.M.V. pro Tempore (Alma Redemptoris / Ave Regina / Regina cæli / Salve Regina)", "fixed": False, "source": "propers/marian_antiphon"},
        ],
    },
}


def main():
    propers_by_hour = {h: [] for h in HOUR_SKELETONS}
    ordinary_by_hour = {h: [] for h in HOUR_SKELETONS}
    for shard in sorted(CONTENT_DIR.glob("*.json")):
        pages = json.loads(shard.read_text(encoding="utf-8"))
        for p in pages:
            h = p.get("hour", "Matins")
            if h not in propers_by_hour:
                continue
            div = p.get("division", "")
            full_items = p.get("items", [])
            if div == "Ordinary & Psalter" and p["volume"] == "pars-hiemalis":
                ordinary_by_hour[h].append({
                    "page": p["page"],
                    "items": full_items,
                })
            elif div != "Front Matter & Rubrics":
                propers_by_hour[h].append({
                    "volume": p["volume"],
                    "page": p["page"],
                    "division": div,
                    "items": full_items,
                })

    hours_index = []
    MAX_SHARD = 360 * 1024
    for hour, spec in HOUR_SKELETONS.items():
        h_dir = HOURS_DIR / hour
        ord_dir = h_dir / "ordinary"
        prop_dir = h_dir / "propers"
        ord_dir.mkdir(parents=True, exist_ok=True)
        prop_dir.mkdir(parents=True, exist_ok=True)

        # Write ordinary skeleton JSON + Markdown
        (ord_dir / "00-skeleton.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        md = [
            f"# {hour} — Ordinary Skeleton ({spec['latin_name']})",
            "",
            "Pre-1955 Roman Breviary structural template. Variable slots (`[[...]]`) are populated from `../propers/` via `ordotools`.",
            "",
        ]
        for idx, slot in enumerate(spec["ordinary"], 1):
            badge = "FIXED" if slot["fixed"] else f"SLOT -> `{slot.get('source', 'propers')}`"
            md.append(f"{idx}. **{slot['title']}** *({badge})*")
            if "text" in slot:
                md.append(f"   > {slot['text']}")
        (ord_dir / "00-skeleton.md").write_text("\n".join(md) + "\n", encoding="utf-8")

        # Write extracted Ordinary & Psalter texts for this hour
        ord_pages = ordinary_by_hour[hour]
        (ord_dir / "ordinary-texts.json").write_text(json.dumps(ord_pages, ensure_ascii=False, indent=2), encoding="utf-8")
        ord_md = [f"# {hour} — Extracted Ordinary & Psalter Texts ({spec['latin_name']})", ""]
        for op in ord_pages:
            ord_md.append(f"## Page {op['page']}")
            for it in op["items"]:
                ord_md.append(f"*{it['text']}*" if it["k"] == "rubric" else it["text"])
                ord_md.append("")
        (ord_dir / "ordinary-texts.md").write_text("\n".join(ord_md), encoding="utf-8")

        # Write sharded full propers JSON (< 360 KB per shard) + index
        entries = propers_by_hour[hour]
        for old in prop_dir.glob("propers-*.json"):
            old.unlink()
        shard_idx = 1
        cur_shard = []
        cur_bytes = 2
        for ent in entries:
            b = len(json.dumps(ent, ensure_ascii=False).encode("utf-8")) + 2
            if cur_bytes + b > MAX_SHARD and cur_shard:
                (prop_dir / f"propers-{shard_idx:02d}.json").write_text(json.dumps(cur_shard, ensure_ascii=False), encoding="utf-8")
                shard_idx += 1
                cur_shard = []
                cur_bytes = 2
            cur_shard.append(ent)
            cur_bytes += b
        if cur_shard:
            (prop_dir / f"propers-{shard_idx:02d}.json").write_text(json.dumps(cur_shard, ensure_ascii=False), encoding="utf-8")

        # Organize propers by liturgical season under hours/<Hour>/seasons/<Season>/
        seasons_dir = h_dir / "seasons"
        seasons_dir.mkdir(parents=True, exist_ok=True)
        by_season = defaultdict(list)
        for ent in entries:
            s_name = detect_season(ent.get("division", ""), ent.get("items", []))
            by_season[s_name].append(ent)

        season_counts = {}
        for s_name, s_entries in sorted(by_season.items()):
            s_dir = seasons_dir / s_name
            s_dir.mkdir(parents=True, exist_ok=True)
            for old in s_dir.glob("propers-*.json"):
                old.unlink()
            s_idx = 1
            s_cur = []
            s_bytes = 2
            for ent in s_entries:
                b = len(json.dumps(ent, ensure_ascii=False).encode("utf-8")) + 2
                if s_bytes + b > MAX_SHARD and s_cur:
                    (s_dir / f"propers-{s_idx:02d}.json").write_text(json.dumps(s_cur, ensure_ascii=False), encoding="utf-8")
                    s_idx += 1
                    s_cur = []
                    s_bytes = 2
                s_cur.append(ent)
                s_bytes += b
            if s_cur:
                (s_dir / f"propers-{s_idx:02d}.json").write_text(json.dumps(s_cur, ensure_ascii=False), encoding="utf-8")
            (s_dir / "README.md").write_text(
                f"# {hour} — {s_name}\n\n`{len(s_entries)}` liturgical pages in `{s_idx}` shard(s).\n",
                encoding="utf-8",
            )
            season_counts[s_name] = len(s_entries)

        (prop_dir / "README.md").write_text(
            f"# {hour} — Variable Propers\n\nIndexed `{len(entries)}` liturgical pages across all 4 volumes in `{shard_idx}` shard(s) for `ordotools` daily assembly.\n",
            encoding="utf-8",
        )

        hours_index.append({
            "hour": hour,
            "order": spec["order"],
            "latin_name": spec["latin_name"],
            "ordinary_slots": len(spec["ordinary"]),
            "fixed_slots": sum(1 for s in spec["ordinary"] if s["fixed"]),
            "variable_slots": sum(1 for s in spec["ordinary"] if not s["fixed"]),
            "ordinary_pages": len(ord_pages),
            "propers_pages": len(entries),
            "seasons": season_counts,
        })

    (DATA_DIR / "hours_index.json").write_text(json.dumps(hours_index, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Built 8 Pre-1955 Hour skeletons, ordinary-texts, sharded propers, and data/hours_index.json")


if __name__ == "__main__":
    main()
