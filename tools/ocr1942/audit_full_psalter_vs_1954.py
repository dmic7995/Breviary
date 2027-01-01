#!/usr/bin/env python3
"""
audit_full_psalter_vs_1954.py — Audits ALL 56 Weekly Psalter slots (7 weekdays x 8 Hours)
and ALL 150 Psalms in corpus_1942/Psalterium/*.json word-by-word against the 1954 Divino Afflatu
Psalmorum reference texts (sources/divinum-officium/web/www/horas/Latin/Psalterium/Psalmorum/).

Strictly comparative (zero 1954 substitution): locates every 'Psalmus N' block printed in the
1942 Weekly Psalter, compares its Latin words against PsalmN.txt via SequenceMatcher, and writes
a complete defect inventory to:
  - data/recertification/psalter_word_audit_1942_vs_1954.json
  - data/recertification/psalter_word_audit_1942_vs_1954.md
"""
from __future__ import annotations

import collections
import datetime as dt
import difflib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_PSALT = ROOT / "corpus_1942" / "Psalterium"
DO_PSALMS = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin" / "Psalterium" / "Psalmorum"
OUT_REC = ROOT / "data" / "recertification"

WEEKDAYS = ["Dominica", "Feria_II", "Feria_III", "Feria_IV", "Feria_V", "Feria_VI", "Sabbato"]
HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_word(w: str) -> str:
    w = strip_accents(w).lower().replace("æ", "ae").replace("œ", "oe")
    return re.sub(r"[^a-z]", "", w)


def load_do_psalm(num: int) -> list[str]:
    p = DO_PSALMS / f"Psalm{num}.txt"
    if not p.exists():
        return []
    toks = []
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("("):
            continue
        s = re.sub(r"^\d+:\d+\s*", "", s)
        s = re.sub(r"\([^)]*\)", " ", s)
        s = re.sub(r"\b(?:a|b)\s+(?=[A-ZÀ-ÿÆŒ])", "", s)
        for w in re.findall(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+", s):
            toks.append(w)
    return toks


def main():
    OUT_REC.mkdir(parents=True, exist_ok=True)
    slot_matrix = {}
    empty_slots = []
    # Gather all text per weekday+hour and index every Psalm N occurrence
    psalm_blocks: dict[int, list[tuple[str, str, list[str]]]] = collections.defaultdict(list)
    total_psalter_words = 0

    for wd in WEEKDAYS:
        d = json.loads((CORPUS_PSALT / f"{wd}.json").read_text(encoding="utf-8"))
        slot_matrix[wd] = {}
        for hr in HOURS:
            pages = d.get("hours", {}).get(hr, [])
            slot_matrix[wd][hr] = len(pages)
            if not pages:
                empty_slots.append(f"{wd}:{hr}")
            lines = [ln["t"] for pg in pages for ln in pg.get("lines", [])]
            full_txt = " ".join(lines)
            total_psalter_words += len(re.findall(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+", full_txt))

            # Split on 'Psalmus <N>' headings
            matches = list(re.finditer(r"\bPsalmus\s+(\d{1,3})\b", full_txt))
            for idx, m in enumerate(matches):
                pnum = int(m.group(1))
                if not (1 <= pnum <= 150):
                    continue
                st = m.end()
                en = matches[idx + 1].start() if idx + 1 < len(matches) else len(full_txt)
                chunk = full_txt[st:en]
                # Stop at Ant. / Capitulum / Hymnus / Canticum / Lectio / In II Nocturno
                m_stop = re.search(r"\b(?:Ant\.|Capitulum|Hymnus|Canticum|Lectio\s+[ivx1-9]|In\s+(?:II|III)\s+Nocturno)\b", chunk)
                if m_stop:
                    chunk = chunk[:m_stop.start()]
                toks = re.findall(r"[A-Za-zÀ-ÿæœÆŒǽǼ0-9~€£^«»\[\]<>']+", chunk)
                toks = [t for t in toks if not re.fullmatch(r"\d+|[ivx]+|a|b", t.lower())]
                if len(toks) >= 15:
                    psalm_blocks[pnum].append((wd, hr, toks))

    # Compare every detected Psalm (merging multi-division psalms like Ps. 7 i+ii, Ps. 102 i+ii, Ps. 118!)
    psalm_results = []
    tot_ref_words = 0
    tot_matched_words = 0
    tot_ocr_diffs = 0
    ocr_word_freq = collections.Counter()

    for pnum in range(1, 151):
        ref_toks = load_do_psalm(pnum)
        if not ref_toks:
            continue
        blocks = psalm_blocks.get(pnum, [])
        if not blocks:
            psalm_results.append({
                "psalm": pnum,
                "status": "NOT_LOCATED",
                "ref_words": len(ref_toks),
                "match_ratio": 0.0,
                "ocr_diffs": [],
            })
            continue
        # Merge all divisions belonging to the same (wd, hr) that has the most tokens
        by_slot = collections.defaultdict(list)
        for wd, hr, toks in blocks:
            by_slot[(wd, hr)].extend(toks)
        best_slot, got_toks = max(by_slot.items(), key=lambda kv: len(kv[1]))
        ref_n = [norm_word(w) for w in ref_toks]
        got_n = [norm_word(w) for w in got_toks]
        sm = difflib.SequenceMatcher(None, ref_n, got_n, autojunk=False)
        matched = sum(b.size for b in sm.get_matching_blocks())
        ratio = matched / max(1, len(ref_n))
        diffs = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "replace" and (i2 - i1) <= 3 and (j2 - j1) <= 3:
                r_s = " ".join(ref_toks[i1:i2])
                g_s = " ".join(got_toks[j1:j2])
                # Ignore valid 1942 orthography pairs
                rn, gn = norm_word(r_s), norm_word(g_s)
                if rn == gn or {rn, gn} in ({"tanquam", "tamquam"}, {"nunquam", "numquam"}, {"quicumque", "quicunque"}, {"eumdem", "eundem"}, {"caelo", "coelo"}, {"caeli", "coeli"}, {"caelum", "coelum"}, {"caelos", "coelos"}, {"caelis", "coelis"}, {"caelorum", "coelorum"}):
                    continue
                diffs.append({"ref": r_s, "got": g_s})
                ocr_word_freq[(g_s, r_s)] += 1
        tot_ref_words += len(ref_toks)
        tot_matched_words += matched
        tot_ocr_diffs += len(diffs)
        psalm_results.append({
            "psalm": pnum,
            "slot": f"{best_slot[0]}:{best_slot[1]}",
            "status": "OK" if ratio >= 0.92 and len(diffs) <= 3 else "NEEDS_REVIEW",
            "ref_words": len(ref_toks),
            "got_words": len(got_toks),
            "match_ratio": round(ratio, 4),
            "ocr_diff_count": len(diffs),
            "ocr_diffs": diffs[:25],
        })

    located = [r for r in psalm_results if r["status"] != "NOT_LOCATED"]
    high_fidelity = [r for r in located if r["match_ratio"] >= 0.95]
    summary = {
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "slots_populated": 56 - len(empty_slots),
        "slots_total": 56,
        "empty_slots": empty_slots,
        "slot_matrix": slot_matrix,
        "psalms_located": len(located),
        "psalms_total": 150,
        "psalms_ge_95pct_word_match": len(high_fidelity),
        "total_ref_words": tot_ref_words,
        "total_matched_words": tot_matched_words,
        "overall_word_accuracy_pct": round(100.0 * tot_matched_words / max(1, tot_ref_words), 2),
        "total_word_replacements": tot_ocr_diffs,
        "top_ocr_word_confusions": [
            {"got": g, "ref": r, "count": c}
            for (g, r), c in ocr_word_freq.most_common(60)
        ],
    }

    (OUT_REC / "psalter_word_audit_1942_vs_1954.json").write_text(
        json.dumps({"summary": summary, "psalms": psalm_results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("=== FULL 150-PSALM & 56-SLOT WEEKLY PSALTER AUDIT (1942 vs 1954 DA) ===")
    print(f"  Slots populated: {summary['slots_populated']}/56 (empty: {empty_slots})")
    print(f"  Psalms located:  {summary['psalms_located']}/150 | >=95% word match: {summary['psalms_ge_95pct_word_match']}")
    print(f"  Overall word accuracy across located Psalms: {summary['overall_word_accuracy_pct']}% ({tot_matched_words:,}/{tot_ref_words:,} words)")
    print(f"  Short-span OCR word replacements: {tot_ocr_diffs}")
    print("\n  Top 35 recurring Psalter OCR word confusions (got -> ref):")
    for row in summary["top_ocr_word_confusions"][:35]:
        print(f"    {row['count']:3d}x  {row['got']!r} -> {row['ref']!r}")


if __name__ == "__main__":
    main()
