#!/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
"""
check_ordotools_feasts.py — Evaluates and logs the association and markers
between the digitized 1942 Breviary corpus and `ordotools/ordotools`
for feasts enumerated across Temporal & Sanctoral calendars.

Outputs:
  - data/recertification/ordotools_eval_report.json
  - data/recertification/ordotools_check_log.md
"""

import datetime
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDOTOOLS_ROOT = Path("/Users/danielmichael/Desktop/ordotools-master")
sys.path.insert(0, str(ORDOTOOLS_ROOT))

from ordotools.tools.temporal import Temporal  # noqa: E402
from ordotools.tools.repositories.feasts_repo import FeastsRepository  # noqa: E402
from ordotools.tools.repositories.translations_repo import TranslationsRepository  # noqa: E402

RECERT_DIR = ROOT / "data" / "recertification"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("æ", "ae").replace("Æ", "Ae").replace("œ", "oe").replace("Œ", "Oe")
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def main():
    RECERT_DIR.mkdir(parents=True, exist_ok=True)

    # Load normalized Breviary volumes
    vol_texts = {}
    for vp in sorted((ROOT / "volumes").glob("*.md")):
        vol_texts[vp.stem] = norm(vp.read_text(encoding="utf-8"))
    all_text = " ".join(vol_texts.values())

    # Query ordotools SQLite + Temporal calendar for 2026
    db_path = ORDOTOOLS_ROOT / "ordotools" / "ordotools.sqlite3"
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

    # Enumerate feasts from FeastsRepository / SQLite
    feast_rows = []
    if "feasts" in tables:
        cols = [d[1] for d in cur.execute("PRAGMA table_info(feasts)").fetchall()]
        for row in cur.execute("SELECT * FROM feasts").fetchall():
            rec = dict(zip(cols, row))
            feast_rows.append(rec)

    temporal_2026 = Temporal(2026).get_temporal_calendar
    repo = FeastsRepository()

    checked = []
    status_counts = Counter()
    marker_checks = Counter()

    trans_repo = TranslationsRepository()

    def resolve_latin_name(fid: str, fdict: dict) -> str:
        t = trans_repo.get_translation(str(fid), "la")
        if t:
            return t
        return fdict.get("latin_name") or fdict.get("name") or str(fid)

    # Check every Temporal feast in 2026 + Sanctoral feasts
    seen_ids = set()
    for dt, tid in sorted(temporal_2026.items()):
        if not tid or tid in seen_ids:
            continue
        seen_ids.add(tid)
        fdata = repo.get_feast(tid) or {}
        latin_name = resolve_latin_name(tid, fdata)
        tokens = [t for t in norm(latin_name).split() if len(t) >= 4]
        matched_vols = [v for v, vt in vol_texts.items() if tokens and any(tok in vt for tok in tokens[:3])]
        # Check liturgical markers
        has_rank = bool(fdata.get("rank"))
        has_color = bool(fdata.get("color"))
        has_office_type = bool(fdata.get("office_type"))
        if has_rank:
            marker_checks["rank_present"] += 1
        if has_color:
            marker_checks["color_present"] += 1
        if has_office_type:
            marker_checks["office_type_present"] += 1

        status = "MATCHED" if matched_vols else "PARTIAL_OR_UNMATCHED"
        status_counts[status] += 1
        checked.append({
            "source": "temporal_2026",
            "date": dt.isoformat(),
            "id": tid,
            "latin_name": latin_name,
            "rank": fdata.get("rank"),
            "color": fdata.get("color"),
            "office_type": fdata.get("office_type"),
            "matched_volumes": matched_vols,
            "status": status,
        })

    # Also check Sanctoral feasts across all 12 months (1st-10th + major feasts)
    sanctoral_checked = 0
    for m in range(1, 13):
        for d in range(1, 29):
            for s in (repo.get_feasts_for_date(m, d, "Roman") or []):
                sid = s.get("id")
                if not sid or sid in seen_ids:
                    continue
                seen_ids.add(sid)
                sanctoral_checked += 1
                latin_name = resolve_latin_name(sid, s)
                tokens = [t for t in norm(latin_name).split() if len(t) >= 4]
                matched_vols = [v for v, vt in vol_texts.items() if tokens and any(tok in vt for tok in tokens[:2])]
                if s.get("rank"):
                    marker_checks["rank_present"] += 1
                if s.get("color"):
                    marker_checks["color_present"] += 1
                if s.get("office_type"):
                    marker_checks["office_type_present"] += 1
                status = "MATCHED" if matched_vols else "PARTIAL_OR_UNMATCHED"
                status_counts[status] += 1
                checked.append({
                    "source": "sanctoral",
                    "date": f"{m:02d}-{d:02d}",
                    "id": sid,
                    "latin_name": latin_name,
                    "rank": s.get("rank"),
                    "color": s.get("color"),
                    "office_type": s.get("office_type"),
                    "matched_volumes": matched_vols,
                    "status": status,
                })

    total = len(checked)
    matched_n = status_counts["MATCHED"]
    match_pct = round(matched_n / max(1, total) * 100.0, 2)

    report = {
        "generated_at": datetime.datetime.now().isoformat(),
        "ordotools_tables": tables,
        "total_feasts_evaluated": total,
        "temporal_feasts": sum(1 for c in checked if c["source"] == "temporal_2026"),
        "sanctoral_feasts": sanctoral_checked,
        "matched": matched_n,
        "partial_or_unmatched": status_counts["PARTIAL_OR_UNMATCHED"],
        "association_rate_pct": match_pct,
        "marker_checks": dict(marker_checks),
        "sample_results": checked[:120],
    }

    (RECERT_DIR / "ordotools_eval_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md = [
        "# OrdoTools ↔ 1942 Breviary Feast & Marker Evaluation Report",
        "",
        f"- **Generated:** `{report['generated_at']}`",
        f"- **Total Feasts Evaluated:** `{total}` (`{report['temporal_feasts']}` Temporal + `{report['sanctoral_feasts']}` Sanctoral)",
        f"- **Breviary Corpus Association Rate:** **`{matched_n}/{total}` ({match_pct}%)**",
        f"- **Marker Completeness:** Rank=`{marker_checks['rank_present']}`, Color=`{marker_checks['color_present']}`, Office Type=`{marker_checks['office_type_present']}`",
        "",
        "## Sample Feast & Marker Check Log",
        "",
        "| Source | Date | OrdoTools ID | Rank | Color | Office Type | Matched Volumes | Status |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in checked[:60]:
        vols = ", ".join(c["matched_volumes"]) if c["matched_volumes"] else "—"
        md.append(
            f"| {c['source']} | {c['date']} | `{c['id']}` | `{c['rank']}` | `{c['color']}` | `{c['office_type']}` | {vols} | **{c['status']}** |"
        )

    (RECERT_DIR / "ordotools_check_log.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"OrdoTools Feast Evaluation: {matched_n}/{total} matched ({match_pct}%) -> data/recertification/ordotools_check_log.md")


if __name__ == "__main__":
    main()
