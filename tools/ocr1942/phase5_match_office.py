#!/usr/bin/env python3
"""
phase5_match_office.py — Phase 5 of the 1942 Breviarium Romanum digitization pipeline.

1. Rebuilds docs/data/hours/** from all 5,277 recovered/repaired/re-OCR'd pages
   (so tools/audit_1942_ocr.py grades the complete, repaired corpus).
2. Builds a 4-gram inverted index over the 1942 corpus (preferring Phase 3 re-OCR
   where available) and matches every part of every day's Office in docs/data/office/*.json.
3. Attaches exact citations (volume, printed_page, col, lines, source, match_score, status)
   and updates data/recertification/ocr_1942/located_summary.json + flagged_parts.json.
"""
from __future__ import annotations
import collections
import difflib
import glob
import json
import re
import shutil
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
REPAIRED_DIR = ROOT / "data" / "ocr1942" / "repaired"
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
DOCS_HOURS = ROOT / "docs" / "data" / "hours"
DOCS_OFFICE = ROOT / "docs" / "data" / "office"
REC_OCR = ROOT / "data" / "recertification" / "ocr_1942"

VOLUMES = ["pars-hiemalis", "pars-verna", "pars-aestiva", "pars-autumnalis"]
VOL_TITLE = {
    "pars-hiemalis": "Pars Hiemalis",
    "pars-verna": "Pars Verna",
    "pars-aestiva": "Pars Aestiva",
    "pars-autumnalis": "Pars Autumnalis",
}
HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]
TOK = re.compile(r"[a-z]+")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def load_merged_pages() -> list[dict]:
    overrides = {}
    for p in sorted(REOCR_DIR.glob("*.jsonl")):
        with open(p, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if not rec.get("words") or rec["words"] < 20:
                    continue
                cols = set(x.get("col") for x in (rec.get("lines") or []))
                pipes = sum(1 for x in (rec.get("lines") or []) if "|" in x.get("text", ""))
                if pipes >= 4 or cols == {"b"}:
                    continue
                key = (rec["volume"], rec["pdf_page"])
                prev = overrides.get(key)
                if prev is None:
                    overrides[key] = rec
                else:
                    po = prev.get("oov") if prev.get("oov") is not None else 1.0
                    no = rec.get("oov") if rec.get("oov") is not None else 1.0
                    if (no, -(rec.get("mean_conf") or 0)) < (po, -(prev.get("mean_conf") or 0)):
                        overrides[key] = rec

    pages = []
    for vol in VOLUMES:
        with open(REPAIRED_DIR / f"{vol}.jsonl", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                key = (vol, rec["pdf_page"])
                if key in overrides:
                    ov = overrides[key]
                    old_oov = rec.get("oov") if rec.get("oov") is not None else 1.0
                    new_oov = ov.get("oov") if ov.get("oov") is not None else 1.0
                    is_prio = (vol == "pars-hiemalis" and 94 <= rec["pdf_page"] <= 126) or rec.get("source") == "supplement"
                    if (new_oov <= old_oov + 0.015) or (rec.get("cols_count", 2) == 1) or (rec.get("grade") == "empty") or (is_prio and new_oov <= 0.14):
                        for k in ("lines", "grade", "words", "oov", "order_break", "mean_conf"):
                            if k in ov:
                                rec[k] = ov[k]
                        if ov.get("running_head") and len(ov["running_head"]) >= 5:
                            rec["running_head"] = ov["running_head"]
                        rec["reocr"] = True
                pages.append(rec)
    return pages


def rebuild_docs_hours(pages: list[dict]):
    """Write all 5,277 pages into docs/data/hours/<Hour>/seasons/<division>/pages-*.json."""
    # Clear old propers-*.json / pages-*.json in docs/data/hours/*/seasons/*
    for old_f in glob.glob(str(DOCS_HOURS / "*" / "seasons" / "*" / "*.json")):
        Path(old_f).unlink()

    buckets = collections.defaultdict(list)
    for rec in pages:
        h = rec.get("hour") or "General"
        target_hour = h if h in HOURS else "Matins"
        div_slug = re.sub(r"[^A-Za-z0-9]+", "_", rec.get("division") or "General").strip("_")
        items = []
        for l in rec.get("lines") or []:
            items.append({
                "k": "r" if l.get("rubric") else "p",
                "col": l.get("col", "a"),
                "line": l.get("line", 0),
                "text": l["text"],
            })
        buckets[(target_hour, div_slug)].append({
            "volume": rec["volume"],
            "page": rec["pdf_page"],
            "printed_page": rec.get("printed_page"),
            "source": rec.get("source", "1942"),
            "division": rec.get("division"),
            "hour": h,
            "running_head": rec.get("running_head", ""),
            "items": items,
        })

    for (hour, div_slug), pg_list in buckets.items():
        out_dir = DOCS_HOURS / hour / "seasons" / div_slug
        out_dir.mkdir(parents=True, exist_ok=True)
        # Shard into chunks of ~250 pages
        for si in range(0, len(pg_list), 250):
            shard = pg_list[si : si + 250]
            idx = si // 250 + 1
            (out_dir / f"pages-{idx:02d}.json").write_text(
                json.dumps(shard, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
    # Also replace the 8 stale Dec 28 ordinary-texts.json files with clean 1942 Ordinarium scans
    corpus_ord = ROOT / "corpus_1942" / "Ordinarium"
    if corpus_ord.exists():
        for h in HOURS:
            src_f = corpus_ord / f"{h}.json"
            if not src_f.exists():
                continue
            cdata = json.loads(src_f.read_text(encoding="utf-8"))
            out_pages = []
            for pg in cdata.get("pages") or []:
                out_pages.append({
                    "volume": pg["volume"],
                    "page": pg["pdf_page"],
                    "printed_page": pg.get("printed_page"),
                    "source": pg.get("source", "1942"),
                    "division": "Ordinary & Psalter",
                    "hour": h,
                    "running_head": pg.get("running_head", ""),
                    "items": [{"k": "r" if ln.get("r") else "p", "col": ln.get("c", "a"), "line": ln.get("n", 0), "text": ln["t"]} for ln in pg.get("lines") or []],
                })
            ord_dst = DOCS_HOURS / h / "ordinary" / "ordinary-texts.json"
            ord_dst.parent.mkdir(parents=True, exist_ok=True)
            ord_dst.write_text(json.dumps(out_pages, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Rebuilt docs/data/hours/ with {len(pages)} pages across {len(buckets)} hour/division buckets + 8 clean ordinary-texts.json files.")


def build_token_index(pages: list[dict]):
    T = []
    LOC = []
    for rec in pages:
        vol = rec["volume"]
        pp_pdf = rec["pdf_page"]
        pp_prt = rec.get("printed_page")
        src = rec.get("source", "1942")
        for l in rec.get("lines") or []:
            for w in TOK.findall(norm(l["text"])):
                T.append(w)
                LOC.append((vol, pp_pdf, pp_prt, l.get("col", "a"), l.get("line", 0), src))

    IDX = collections.defaultdict(list)
    for i in range(len(T) - 3):
        k = hash((T[i], T[i + 1], T[i + 2], T[i + 3]))
        if len(IDX[k]) < 60:
            IDX[k].append(i)
    return T, LOC, IDX


def find_passage(toks: list[str], T, LOC, IDX):
    if len(toks) < 4:
        return 0.0, None
    votes = collections.Counter()
    for i in range(len(toks) - 3):
        for pos in IDX.get(hash((toks[i], toks[i + 1], toks[i + 2], toks[i + 3])), ()):
            votes[(pos - i) // 6] += 1
    if not votes:
        return 0.0, None
    b, _ = votes.most_common(1)[0]
    st = max(0, b * 6 - 10)
    win = T[st : st + len(toks) + 24]
    sm = difflib.SequenceMatcher(None, toks, win, autojunk=False)
    blocks = [x for x in sm.get_matching_blocks() if x.size >= 3]
    if not blocks:
        return 0.0, None
    m = sum(x.size for x in blocks)
    first = blocks[0]
    last = blocks[-1]
    loc_start = LOC[st + first.b]
    loc_end = LOC[min(len(LOC) - 1, st + last.b + last.size - 1)]
    return m / len(toks), (loc_start, loc_end)


def parts_of(day_blocks, S):
    parts = []
    cur = None
    for idx, b in enumerate(day_blocks):
        k = b[0]
        if k == "h":
            cur = {"idx": idx, "title": b[1], "toks": []}
            parts.append(cur)
            continue
        if cur is None:
            continue
        if k in ("p", "v", "n"):
            t = S[b[2]] if k == "n" else S[b[1]]
            clean = re.sub(r'<i class="(?:rb|mk|x)">.*?</i>', " ", t)
            clean = re.sub(r"<[^>]+>", "", clean)
            cur["toks"].extend(TOK.findall(norm(clean)))
    return parts


def format_cite(loc_pair) -> tuple[str, str]:
    loc0, loc1 = loc_pair
    vol, pdf_p, prt_p, col0, l0, src = loc0
    _, _, _, _, l1, _ = loc1
    vt = VOL_TITLE.get(vol, vol)
    pg = f"p. {prt_p}" if prt_p else f"PDF p. {pdf_p}"
    if src == "supplement":
        return f"Supplement · {vt}, {pg}, col. {col0}", "supplement"
    if l1 >= l0 and loc1[1] == pdf_p and loc1[3] == col0:
        return f"{vt}, {pg}, col. {col0}, ll. {l0}–{l1}", "1942"
    return f"{vt}, {pg}, col. {col0}", "1942"


def match_offices(T, LOC, IDX):
    by_hour = collections.defaultdict(list)
    by_month = collections.defaultdict(list)
    status_counts = collections.Counter()
    flagged = []
    days_total = 0

    for f in sorted(DOCS_OFFICE.glob("20*.json")):
        ym = f.stem
        M = json.loads(f.read_text(encoding="utf-8"))
        S = M["strings"]
        for d, day in M["days"].items():
            days_total += 1
            for hour in HOURS:
                blocks = day.get(hour, [])
                ps = parts_of(blocks, S)
                for pt in ps:
                    toks = pt["toks"]
                    if len(toks) < 6:
                        continue
                    shares = []
                    first_loc = None
                    for s in range(0, len(toks), 60):
                        piece = toks[s : s + 60]
                        if len(piece) < 6:
                            continue
                        sh, loc_pair = find_passage(piece, T, LOC, IDX)
                        shares.append((sh, len(piece)))
                        if first_loc is None and loc_pair is not None:
                            first_loc = loc_pair
                    if not shares:
                        continue
                    score = sum(a * b for a, b in shares) / sum(b for a, b in shares)
                    by_hour[hour].append(score)
                    by_month[ym].append(score)

                    if score >= 0.85 and first_loc is not None:
                        cite, src = format_cite(first_loc)
                        status = "verified"
                    elif score >= 0.65 and first_loc is not None:
                        cite, src = format_cite(first_loc)
                        status = "flagged"
                        if len(flagged) < 500:
                            flagged.append({
                                "date": d,
                                "hour": hour,
                                "part": pt["title"],
                                "score": round(score, 3),
                                "cite": cite,
                                "volume": first_loc[0][0],
                                "pdf_page": first_loc[0][1],
                                "col": first_loc[0][3],
                            })
                    else:
                        cite, src = None, "do_1954"
                        status = "do_fallback"

                    status_counts[status] += 1
                    # Annotate the heading block in-place: ["h", title, note, meta_dict]
                    hb = blocks[pt["idx"]]
                    meta = {"status": status, "score": round(score, 3), "source": src}
                    if cite:
                        meta["cite"] = cite
                    if len(hb) >= 4 and isinstance(hb[3], dict):
                        hb[3] = meta
                    else:
                        while len(hb) < 3:
                            hb.append("")
                        hb.append(meta)

        f.write_text(json.dumps(M, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"  Matched & updated {f.name}")

    summary = {
        "by_hour": {
            h: {
                "median": round(sorted(v)[len(v) // 2], 3),
                "share_ge_0_6": round(sum(1 for x in v if x >= 0.6) / len(v), 3),
                "share_ge_0_85": round(sum(1 for x in v if x >= 0.85) / len(v), 3),
            }
            for h, v in by_hour.items() if v
        },
        "by_month": {
            m: round(sorted(v)[len(v) // 2], 3)
            for m, v in sorted(by_month.items()) if v
        },
        "days": days_total,
        "parts_by_status": dict(status_counts),
    }
    (REC_OCR / "located_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (DOCS_OFFICE / "flagged_parts.json").write_text(json.dumps(flagged, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nPhase 5 Summary:")
    print(f"  Parts by status: {dict(status_counts)}")
    print(f"  Located summary written -> {REC_OCR / 'located_summary.json'}")


def main():
    pages = load_merged_pages()
    print(f"Loaded {len(pages)} merged pages ({sum(1 for p in pages if p.get('reocr'))} re-OCR'd).")
    rebuild_docs_hours(pages)
    print("Building 4-gram index over 1942 corpus...")
    T, LOC, IDX = build_token_index(pages)
    print(f"  Indexed {len(T)} tokens.")
    match_offices(T, LOC, IDX)


if __name__ == "__main__":
    main()
