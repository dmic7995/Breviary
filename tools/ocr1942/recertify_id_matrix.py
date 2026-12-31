#!/usr/bin/env python3
"""
recertify_id_matrix.py — Full BRV-1942 Serial ID Classification Matrix Recertification Suite.

Audits every namespace of the 1,018-ID BRV-1942 taxonomy, verifies mirror/skeleton/profile/calendar
integrity, and measures residual post-OCR & liturgical-marker defects across:
  - corpus_1942/registry/ & docs/data/registry/ (6 namespaces, 1,018 IDs, 17 profiles)
  - hours/<Hour>/ordinary/00-skeleton.json (all 8 Canonical Hours)
  - docs/data/office_1942/2026-12.json .. 2027-12.json (all assembled 1942 scan-native shards)

Writes structured reports to:
  - data/recertification/id_matrix_recertification.json
  - data/recertification/id_matrix_recertification.md
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG_DIR = ROOT / "corpus_1942" / "registry"
DOCS_REG_DIR = ROOT / "docs" / "data" / "registry"
OFFICE_1942_DIR = ROOT / "docs" / "data" / "office_1942"
CAL_DIR = ROOT / "docs" / "data" / "calendar"
OUT_JSON = ROOT / "data" / "recertification" / "id_matrix_recertification.json"
OUT_MD = ROOT / "data" / "recertification" / "id_matrix_recertification.md"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean_1942_text as C  # noqa: E402

TAG_RE = re.compile(r"<[^>]+>")


def strip_html(s: str) -> str:
    return html.unescape(TAG_RE.sub("", s or "")).strip()


# Residual OCR / liturgical marker defect detectors (post-ocr-repair + ocr-proofread-cite)
DEFECT_PATTERNS: list[tuple[str, re.Pattern]] = [
    (
        "corrupted_vr_marker",
        re.compile(
            r"(?:"
            r"(?:^|(?<=[\s.;:?!]))(?:7\?9|7\"|7»|7\.|7&|\?4|\?\*\?|\^v|\*»|1&\.\.|1'R-|Tx\.\.|ll\.|ll'|'&\.|&\.|\\\.{2}|/\\\)|':\\\)|':\\>|'\)\\\)|ii\?|lk\.|t,\s+Et\s+cum|:\s*:\.\.|XX\.)"
            r"(?=\s*[A-ZÀ-ÿÆŒb])"
            r"|\?\s+℣\.|\?\s+℟\."
            r")"
        ),
    ),
    (
        "umlaut_in_latin",
        re.compile(
            r"\b(?!(?:aër|áër|introë|coëg|Israël|Michaël|Raphaël|Gabriël|Ismaël|Daniël|Noë|coërc|Moÿs|Abigaïl|Caïn|Ephraïm|Bethleëm|poët|Joël|Emmanuël|Emanuël|Gabaël|Nathanaël|Oziël|Samaël|Balaäm|Chanaän|Israëlit|Raphaëlis|Michaëlis|Gabriëlis|Ismaëlit)\w*)"
            r"[A-Za-zÀ-ÿæœǽ]*[äëïöüÄËÏÖÜ][A-Za-zÀ-ÿæœǽ]*\b",
            re.I,
        ),
    ),
    (
        "broken_drop_cap",
        re.compile(
            r"(?:"
            r"\bdE\s+tui\b|\bTNisteentim\b|\bTNeeisentism\b|\blb\s+nostri\b|\[Ne\s+decem\b|"
            r"\bUne\s+dimíttis\b|\bse\.\s*qu[eéǽ]sumus\b|\bErbum\s+supérnum\b|\bon~ors\b|"
            r"\bDN\s+clara\s+vox\b|\bUdica,\s*Dómine\b|\bcrUrgentes\b|\bOli\s+æmulári\b|"
            r"\bOS\s+justi\b|\bfY\)A\.gnus\b|'TU~ica\b|\bRa~res\b|\bvrem\s+tuam\b|"
            r"\bTN\s+illo\s+témpore\b|\bQ'Tudeamus\b|\bmmune\s+qui\b|\bquésu\(X\b|"
            r"\baetérD\s*na\b|\bConcéde,\s*miséricors\s+G\s+Deus\b|\bAntiphons\s+finalis\b"
            r")"
        ),
    ),
    (
        "stray_ocr_symbol",
        re.compile(r"[~€£\\|^]|\[(?!\d+\])|(?<!\[\d)(?<!\[\d\d)(?<!\[\d\d\d)\]|&lt;|&gt;|(?:^|(?<=\s))«(?=\s)|(?:^|(?<=\s))»"),
    ),
    (
        "hyphen_split_word",
        re.compile(r"[A-Za-zÀ-ÿæœǽ]{2,}-\s+\.?[a-zà-ÿæœǽ]{2,}"),
    ),
    (
        "midword_digit_ocr",
        re.compile(r"\b(?=[A-Za-zÀ-ÿ]*[0-9])(?=[A-Za-zÀ-ÿ0-9]*[a-zà-ÿ]{2,})[A-Za-zÀ-ÿ0-9]+\b"),
    ),
    (
        "browser_print_footer",
        re.compile(r"https?://|file:///|\d+/\d+/\d+,\s*\d+:\d+\s*[AP]M", re.I),
    ),
]


def classify_namespace(serial_id: str | None) -> str:
    if not serial_id or not isinstance(serial_id, str):
        return "UNCLASSIFIED"
    if serial_id.startswith("BRV-1942-H"):
        return "H (Hours & Slots)"
    if serial_id.startswith("BRV-1942-PRF-"):
        return "PRF (Office Profiles)"
    if serial_id.startswith("BRV-1942-P"):
        return "P (Weekly Psalter)"
    if serial_id.startswith("BRV-1942-T"):
        return "T (Tempora Propers)"
    if serial_id.startswith("BRV-1942-S"):
        return "S (Sancti Propers)"
    if serial_id.startswith("BRV-1942-C"):
        return "C (Commune Sanctorum)"
    if serial_id.startswith("BRV-1942-SUP-"):
        return "SUP (Supplements)"
    return "OTHER"


def check_registries() -> dict:
    idx = json.loads((REG_DIR / "index.json").read_text(encoding="utf-8"))
    hours_skel = json.loads((REG_DIR / "hours_skeleton.json").read_text(encoding="utf-8"))
    profiles = json.loads((REG_DIR / "office_profiles.json").read_text(encoding="utf-8"))
    psalter = json.loads((REG_DIR / "psalterium_registry.json").read_text(encoding="utf-8"))
    tempora = json.loads((REG_DIR / "tempora_propers.json").read_text(encoding="utf-8"))
    sancti = json.loads((REG_DIR / "sancti_propers.json").read_text(encoding="utf-8"))
    commune = json.loads((REG_DIR / "commune_registry.json").read_text(encoding="utf-8"))
    id_map = json.loads((REG_DIR / "ordotools_id_map.json").read_text(encoding="utf-8"))

    # 1. Collect all declared H slot/subslot IDs
    valid_slot_ids: set[str] = set()
    hour_ids: set[str] = set()
    for h_entry in hours_skel.get("hours", []):
        if h_entry.get("serial_id"):
            hour_ids.add(h_entry["serial_id"])
        for slot in h_entry.get("slots", []):
            if slot.get("serial_id"):
                valid_slot_ids.add(slot["serial_id"])
            for sub in slot.get("subslots", []) or []:
                if sub.get("serial_id"):
                    valid_slot_ids.add(sub["serial_id"])

    # 2. Verify all profile slot references exist in hours_skeleton
    broken_profile_refs: list[str] = []
    profile_ids: set[str] = set()
    for prof in profiles.get("profiles", []):
        pid = prof.get("profile_id", "?")
        profile_ids.add(pid)
        for hr, hcfg in (prof.get("hours") or {}).items():
            for sid in hcfg.get("active_slots", []) or []:
                if sid not in valid_slot_ids:
                    broken_profile_refs.append(f"{pid}:{hr}:active:{sid}")
            for sid in hcfg.get("omitted_slots", []) or []:
                if sid not in valid_slot_ids:
                    broken_profile_refs.append(f"{pid}:{hr}:omitted:{sid}")

    # 3. Verify corpus_1942/registry <-> docs/data/registry mirror parity
    mirror_mismatches: list[str] = []
    for fname in idx.get("files", {}).values():
        src = REG_DIR / fname
        dst = DOCS_REG_DIR / fname
        if not src.exists():
            mirror_mismatches.append(f"missing source: {fname}")
        elif not dst.exists():
            mirror_mismatches.append(f"missing docs mirror: {fname}")
        elif src.suffix == ".json":
            if json.loads(src.read_text(encoding="utf-8")) != json.loads(dst.read_text(encoding="utf-8")):
                mirror_mismatches.append(f"json semantic mismatch: {fname}")
        elif src.read_bytes() != dst.read_bytes():
            mirror_mismatches.append(f"content mismatch: {fname}")

    # 4. Verify hours/<Hour>/ordinary/00-skeleton.json presence & alignment
    skeleton_issues: list[str] = []
    for hr in ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]:
        sk = ROOT / "hours" / hr / "ordinary" / "00-skeleton.json"
        if not sk.exists():
            skeleton_issues.append(f"missing {sk.relative_to(ROOT)}")
            continue
        sk_data = json.loads(sk.read_text(encoding="utf-8"))
        for slot in sk_data.get("slots", []):
            sid = slot.get("serial_id")
            if sid and sid not in valid_slot_ids:
                skeleton_issues.append(f"{hr} unknown slot {sid}")

    # 5. Verify 2025-2030 calendar resolution against ordotools_id_map & profiles
    cal_days = 0
    unresolved_days: list[str] = []
    id_map_entries = id_map.get("map", id_map) if isinstance(id_map, dict) else {}
    for year_file in sorted(CAL_DIR.glob("20*.json")):
        yd = json.loads(year_file.read_text(encoding="utf-8"))
        days_obj = yd.get("days", yd) if isinstance(yd, dict) else {}
        if isinstance(days_obj, dict):
            for date_str, info in days_obj.items():
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
                    continue
                cal_days += 1
                prim = (info.get("primary") or {}).get("id") if isinstance(info, dict) else None
                if prim and prim not in id_map_entries:
                    unresolved_days.append(f"{date_str}:{prim}")

    return {
        "counts": idx.get("counts", {}),
        "verification": idx.get("verification", {}),
        "valid_hour_ids": len(hour_ids),
        "valid_slot_ids": len(valid_slot_ids),
        "profile_count": len(profile_ids),
        "psalter_blocks": len(psalter.get("blocks", psalter.get("entries", []))),
        "tempora_entries": len(tempora.get("entries", [])),
        "sancti_entries": len(sancti.get("entries", [])),
        "commune_entries": len(commune.get("commune", commune.get("classes", []))),
        "supplement_entries": len(commune.get("supplements", [])),
        "broken_profile_refs": broken_profile_refs,
        "mirror_mismatches": mirror_mismatches,
        "skeleton_issues": skeleton_issues,
        "calendar_days_checked": cal_days,
        "unresolved_calendar_days": unresolved_days[:25],
        "unresolved_calendar_days_total": len(unresolved_days),
    }


def audit_office_1942() -> dict:
    shards = sorted(OFFICE_1942_DIR.glob("20*.json"))
    total_strings = 0
    unique_strings_scanned = 0
    total_sections = 0
    missing_serial_sections = 0
    seen_texts: set[str] = set()

    by_defect = collections.Counter()
    by_namespace = collections.defaultdict(lambda: collections.Counter())
    by_serial_id = collections.defaultdict(lambda: collections.Counter())
    examples_by_defect: dict[str, list[dict]] = collections.defaultdict(list)
    examples_by_ns: dict[str, list[dict]] = collections.defaultdict(list)
    shard_stats: dict[str, dict] = {}

    for shard_path in shards:
        data = json.loads(shard_path.read_text(encoding="utf-8"))
        strings = data.get("strings", [])
        days = data.get("days", {})
        shard_defects = collections.Counter()

        # Map each string index to its owning (serial_id, hour, label) from ['h', label, sub, meta] blocks
        HOUR_KEYS = ("Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline")
        idx_owner: dict[int, tuple[str, str, str]] = {}
        for day_key, day_obj in days.items():
            if not isinstance(day_obj, dict):
                continue
            day_sid = day_obj.get("serial_id") or "UNCLASSIFIED"
            for hour_name in HOUR_KEYS:
                items = day_obj.get(hour_name)
                if not isinstance(items, list):
                    continue
                cur_sid = str(day_sid)
                cur_lbl = hour_name
                for item in items:
                    if not isinstance(item, list) or len(item) < 2:
                        continue
                    kind = item[0]
                    if kind == "h":
                        total_sections += 1
                        meta = item[3] if len(item) >= 4 and isinstance(item[3], dict) else {}
                        sid = meta.get("serial_id")
                        if not sid or not str(sid).startswith("BRV-1942-"):
                            # Extract from subtitle if present
                            sub = str(item[2]) if len(item) >= 3 else ""
                            m_sid = re.search(r"BRV-1942-[A-Z0-9-]+", sub)
                            sid = m_sid.group(0) if m_sid else None
                        if not sid:
                            missing_serial_sections += 1
                            cur_sid = str(day_sid)
                        else:
                            cur_sid = str(sid)
                        cur_lbl = str(item[1])
                    elif isinstance(item[1], int):
                        idx_owner.setdefault(item[1], (cur_sid, hour_name, cur_lbl))

        for i, raw_html in enumerate(strings):
            total_strings += 1
            plain = strip_html(raw_html)
            if not plain:
                continue
            owner_sid, owner_hr, owner_lbl = idx_owner.get(i, ("UNCLASSIFIED", "?", "?"))
            ns = classify_namespace(owner_sid)

            is_new = plain not in seen_texts
            if is_new:
                seen_texts.add(plain)
                unique_strings_scanned += 1

            for dname, pat in DEFECT_PATTERNS:
                m = pat.search(plain)
                if m:
                    shard_defects[dname] += 1
                    if is_new:
                        by_defect[dname] += 1
                        by_namespace[ns][dname] += 1
                        by_serial_id[owner_sid][dname] += 1
                        if len(examples_by_defect[dname]) < 15:
                            start = max(0, m.start() - 25)
                            end = min(len(plain), m.end() + 35)
                            examples_by_defect[dname].append({
                                "shard": shard_path.name,
                                "serial_id": owner_sid,
                                "namespace": ns,
                                "hour": owner_hr,
                                "match": m.group(0),
                                "snippet": plain[start:end],
                            })
                        if len(examples_by_ns[ns]) < 10:
                            start = max(0, m.start() - 20)
                            end = min(len(plain), m.end() + 35)
                            examples_by_ns[ns].append({
                                "defect": dname,
                                "serial_id": owner_sid,
                                "match": m.group(0),
                                "snippet": plain[start:end],
                            })

            # Check swapped ℣. / ℟.
            if is_new:
                for vm in re.finditer(r"(℣\.|℟\.)\s+([^\n]{3,45})", plain):
                    sign, rest = vm.group(1), vm.group(2).strip()
                    swapped = (
                        (sign == "℟." and C.V_TEXT_START.match(rest) and not C.R_TEXT_START.match(rest))
                        or (sign == "℣." and C.R_TEXT_START.match(rest) and not C.V_TEXT_START.match(rest))
                    )
                    if swapped:
                        by_defect["swapped_vr_sign"] += 1
                        by_namespace[ns]["swapped_vr_sign"] += 1
                        by_serial_id[owner_sid]["swapped_vr_sign"] += 1
                        if len(examples_by_defect["swapped_vr_sign"]) < 15:
                            examples_by_defect["swapped_vr_sign"].append({
                                "shard": shard_path.name,
                                "serial_id": owner_sid,
                                "namespace": ns,
                                "hour": owner_hr,
                                "match": vm.group(0),
                                "snippet": plain[max(0, vm.start() - 10):vm.end() + 20],
                            })

        shard_stats[shard_path.name] = {
            "strings": len(strings),
            "days": len(days),
            "defect_hits": sum(shard_defects.values()),
            "breakdown": dict(shard_defects),
        }

    top_serial_ids = sorted(
        ((sid, sum(cnt.values()), dict(cnt)) for sid, cnt in by_serial_id.items()),
        key=lambda x: -x[1],
    )[:30]

    return {
        "shards_audited": len(shards),
        "total_strings_in_shards": total_strings,
        "unique_strings_audited": unique_strings_scanned,
        "total_assembled_sections": total_sections,
        "missing_serial_id_sections": missing_serial_sections,
        "unique_defect_totals": dict(by_defect),
        "total_unique_defect_hits": sum(by_defect.values()),
        "by_namespace": {ns: dict(cnt) for ns, cnt in sorted(by_namespace.items())},
        "top_flagged_serial_ids": [
            {"serial_id": sid, "total_hits": tot, "defects": d}
            for sid, tot, d in top_serial_ids
        ],
        "examples_by_defect": dict(examples_by_defect),
        "examples_by_namespace": dict(examples_by_ns),
        "shards": shard_stats,
    }


def write_markdown(report: dict) -> None:
    reg = report["registry_integrity"]
    off = report["office_1942_audit"]
    lines = [
        "# BRV-1942 ID Classification Matrix Recertification Report",
        "",
        f"- **Generated:** `{report['generated_at']}`",
        f"- **Registry Integrity:** `{reg['verification'].get('total_unique_serial_ids', 0)}` unique IDs · `{reg['verification'].get('duplicate_serial_ids', 0)}` duplicates · `{reg['profile_count']}` Office Profiles · `{reg['calendar_days_checked']}` calendar days checked (`{reg['unresolved_calendar_days_total']}` unresolved)",
        f"- **Mirror & Skeleton Parity:** `{len(reg['mirror_mismatches'])}` registry mirror mismatches · `{len(reg['broken_profile_refs'])}` broken profile slot refs · `{len(reg['skeleton_issues'])}` hour skeleton issues",
        f"- **Assembled 1942 Office Audit:** `{off['shards_audited']}` monthly shards · `{off['unique_strings_audited']:,}` unique strings · `{off['total_assembled_sections']:,}` sections (`{off['missing_serial_id_sections']}` missing `BRV-1942-*` IDs)",
        "",
        "## Defect Totals Across Unique Assembled Strings",
        "",
        "| Defect Class | Unique String Hits |",
        "|---|---:|",
    ]
    for dname, _ in DEFECT_PATTERNS:
        lines.append(f"| `{dname}` | {off['unique_defect_totals'].get(dname, 0):,} |")
    lines.append(f"| `swapped_vr_sign` | {off['unique_defect_totals'].get('swapped_vr_sign', 0):,} |")
    lines.append(f"| **Total** | **{off['total_unique_defect_hits']:,}** |")
    lines.append("")
    lines.append("## Defects by `BRV-1942` Namespace")
    lines.append("")
    lines.append("| Namespace | Corrupted ℣/℟ | Umlauts | Drop-Caps | Stray Symbols | Hyphen Splits | Midword Digits | Swapped ℣/℟ | Total |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for ns, cnt in off["by_namespace"].items():
        tot = sum(cnt.values())
        lines.append(
            f"| {ns} | {cnt.get('corrupted_vr_marker', 0)} | {cnt.get('umlaut_in_latin', 0)} | "
            f"{cnt.get('broken_drop_cap', 0)} | {cnt.get('stray_ocr_symbol', 0)} | "
            f"{cnt.get('hyphen_split_word', 0)} | {cnt.get('midword_digit_ocr', 0)} | "
            f"{cnt.get('swapped_vr_sign', 0)} | **{tot}** |"
        )
    lines.append("")
    lines.append("## Top Flagged `BRV-1942` Serial IDs")
    lines.append("")
    lines.append("| Serial ID | Total Hits | Breakdown |")
    lines.append("|---|---:|---|")
    for item in off["top_flagged_serial_ids"][:20]:
        bd = ", ".join(f"{k}={v}" for k, v in item["defects"].items())
        lines.append(f"| `{item['serial_id']}` | {item['total_hits']} | {bd} |")
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    reg = check_registries()
    off = audit_office_1942()
    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "registry_integrity": reg,
        "office_1942_audit": off,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_markdown(report)

    print("=== REGISTRY INTEGRITY ===")
    print(f"IDs: {reg['verification'].get('total_unique_serial_ids')} | dup: {reg['verification'].get('duplicate_serial_ids')} | broken_profile_refs: {len(reg['broken_profile_refs'])} | mirror_mismatches: {len(reg['mirror_mismatches'])} | skeleton_issues: {len(reg['skeleton_issues'])} | unresolved_cal_days: {reg['unresolved_calendar_days_total']}")
    print("=== OFFICE 1942 AUDIT (UNIQUE STRINGS) ===")
    print(f"Shards: {off['shards_audited']} | Unique strings: {off['unique_strings_audited']} | Sections: {off['total_assembled_sections']} (missing IDs: {off['missing_serial_id_sections']})")
    print("Defect totals:", json.dumps(off["unique_defect_totals"], indent=2))
    print("By namespace:", json.dumps(off["by_namespace"], indent=2))
    print("Top 10 serial IDs:")
    for item in off["top_flagged_serial_ids"][:10]:
        print(f"  {item['serial_id']}: {item['total_hits']} -> {item['defects']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
