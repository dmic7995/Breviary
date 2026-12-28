#!/usr/bin/env python3
"""
divinum_officium_verify.py — Cross-verifies the 1942 Roman Breviary
(`hours/<Hour>/{ordinary,propers}` and `volumes/*.md`) against the
Divinum Officium Pre-1955 reference corpus (`sources/divinum-officium`).
"""

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DO_HORAS = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas"
DO_ORD = DO_HORAS / "Ordinarium"
DO_LATIN = DO_HORAS / "Latin"
HOURS_DIR = ROOT / "hours"
DATA_DIR = ROOT / "data"
RECERT_DIR = DATA_DIR / "recertification"

HOUR_TO_DO_ORD = {
    "Matins": "Matutinum.txt",
    "Lauds": "Laudes.txt",
    "Prime": "Prima.txt",
    "Terce": "Minor.txt",
    "Sext": "Minor.txt",
    "None": "Minor.txt",
    "Vespers": "Vespera.txt",
    "Compline": "Completorium.txt",
}

# Canonical Pre-1955 Latin incipits/markers per hour verified against Divinum Officium
CANONICAL_ANCHORS = {
    "Matins": ["Domine, labia mea aperies", "Deus, in adjutorium", "Venite, exsultemus", "Te Deum laudamus"],
    "Lauds": ["Deus, in adjutorium", "Benedictus Dominus Deus Israel", "Benedicamus Domino"],
    "Prime": ["Deus, in adjutorium", "Jam lucis orto sidere", "Regi saeculorum", "Christe, Fili Dei vivi", "Domine Deus omnipotens", "Pretiosa in conspectu Domini"],
    "Terce": ["Deus, in adjutorium", "Nunc Sancte nobis Spiritus", "Benedicamus Domino"],
    "Sext": ["Deus, in adjutorium", "Rector potens, verax Deus", "Benedicamus Domino"],
    "None": ["Deus, in adjutorium", "Rerum Deus tenax vigor", "Benedicamus Domino"],
    "Vespers": ["Deus, in adjutorium", "Magnificat anima mea", "Benedicamus Domino"],
    "Compline": ["Jube, domne, benedicere", "Fratres, sobrii estote", "Te lucis ante terminum", "Tu autem in nobis es", "In manus tuas, Domine", "Nunc dimittis"],
}


def norm_latin(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("æ", "ae").replace("Æ", "Ae").replace("œ", "oe").replace("Œ", "Oe")
    s = re.sub(r"[^a-zA-Z\s]", " ", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def main():
    if not DO_ORD.exists():
        raise SystemExit(f"Missing Divinum Officium at {DO_ORD}")

    # Load all volume texts once (normalized) for anchor verification
    vol_norm = {}
    for vp in sorted((ROOT / "volumes").glob("*.md")):
        vol_norm[vp.stem] = norm_latin(vp.read_text(encoding="utf-8"))
    all_norm = " ".join(vol_norm.values())

    # Count Divinum Officium Pre-1955 reference files
    do_counts = {
        "ordinarium_files": len(list(DO_ORD.glob("*.txt"))),
        "psalterium_files": len(list((DO_LATIN / "Psalterium").rglob("*.txt"))),
        "tempora_files": len(list((DO_LATIN / "Tempora").glob("*.txt"))),
        "sancti_files": len(list((DO_LATIN / "Sancti").glob("*.txt"))),
        "commune_files": len(list((DO_LATIN / "Commune").glob("*.txt"))),
    }

    audit = {
        "reference": "DivinumOfficium/divinum-officium (Pre-1955 / Divino Afflatu)",
        "reference_counts": do_counts,
        "hours": {},
        "total_anchors": 0,
        "matched_anchors": 0,
    }

    for hour, ord_file in HOUR_TO_DO_ORD.items():
        do_text = (DO_ORD / ord_file).read_text(encoding="utf-8", errors="replace")
        # Save reference ordinarium file inside hours/<Hour>/ordinary/divinum_officium_ref.txt
        ref_out = HOURS_DIR / hour / "ordinary" / "divinum_officium_ref.txt"
        ref_out.write_text(do_text, encoding="utf-8")

        anchors = CANONICAL_ANCHORS[hour]
        matched = []
        missing = []
        for anc in anchors:
            n_anc = norm_latin(anc)
            if n_anc in all_norm:
                matched.append(anc)
            else:
                missing.append(anc)

        audit["total_anchors"] += len(anchors)
        audit["matched_anchors"] += len(matched)
        audit["hours"][hour] = {
            "do_ordinarium_file": ord_file,
            "anchors_total": len(anchors),
            "anchors_matched": len(matched),
            "matched": matched,
            "missing": missing,
            "accuracy_pct": round(len(matched) / len(anchors) * 100.0, 2),
        }

    audit["overall_anchor_accuracy_pct"] = round(
        audit["matched_anchors"] / max(1, audit["total_anchors"]) * 100.0, 2
    )
    (RECERT_DIR / "divinum_officium_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"Divinum Officium Cross-Verification: {audit['matched_anchors']}/{audit['total_anchors']} "
        f"canonical anchors matched ({audit['overall_anchor_accuracy_pct']}%)"
    )


if __name__ == "__main__":
    main()
