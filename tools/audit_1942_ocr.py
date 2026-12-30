#!/usr/bin/env python3
"""
audit_1942_ocr.py: grade every digitized page of the 1942 Breviarium Romanum and find the regions to re-OCR.

Reads the pages in docs/data/hours/**, compares their Latin with Divinum Officium's clean Latin (a
reference vocabulary and its three-word sequences), and writes:

  data/recertification/ocr_1942_pages.csv     one row per page: volume, page, label, grade, scores
  data/recertification/ocr_1942_regions.csv   runs of bad pages (re-OCR targets), worst first
  data/recertification/ocr_1942_audit.json    totals, error classes with examples, missing pages, labels

Scores (per page)
  oov          share of words (over two letters) not in the reference vocabulary: misread letters
  order_break  share of three-word sequences, all of whose words are known, never found in the reference:
               words in the wrong order, as when the OCR reads across both columns
  grades       clean · minor (dictionary repair) · columns mixed · heavy misreads · empty or near-empty ·
               rubrics (no reference text)

Run after every re-OCR batch:  python3 tools/audit_1942_ocr.py --do <divinum-officium clone>
"""
import argparse, collections, csv, glob, json, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC = ROOT / "data" / "recertification"
TOK = re.compile(r"[a-z]+")
MONTHS = r"(Januarii|Februarii|Martii|Aprilis|Maii|Junii|Julii|Augusti|Septembris|Octobris|Novembris|Decembris)"


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def load_pages():
    rows = {}
    for f in glob.glob(str(ROOT / "docs/data/hours/**/*.json"), recursive=True):
        parts = f.split("docs/data/hours/")[1].split("/")
        hour, group = parts[0], (parts[2] if parts[1] == "seasons" and len(parts) > 3 else parts[1])
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, list):
            continue
        for pg in d:
            if not isinstance(pg, dict) or "page" not in pg:
                continue
            key = (pg.get("volume"), pg["page"])
            items = [it for it in pg.get("items", []) if isinstance(it, dict)]
            text = " ".join(it.get("text", "") for it in items)
            prayed_text = " ".join(it.get("text", "") for it in items if it.get("k") != "r")
            has_col_split = any(it.get("col") in ("a", "b") for it in items)
            r = rows.setdefault(key, {"volume": key[0], "page": key[1], "division": pg.get("division"), "hours": set(), "groups": set(), "text": text, "prayed_text": prayed_text, "has_col_split": has_col_split})
            r["hours"].add(hour); r["groups"].add(group)
            if len(text) > len(r["text"]):
                r["text"] = text
                r["prayed_text"] = prayed_text
                r["has_col_split"] = has_col_split
    return rows


def reference(do):
    lex, tri = collections.Counter(), set()
    for f in glob.glob(f"{do}/web/www/horas/Latin/**/*.txt", recursive=True):
        t = TOK.findall(norm(open(f, encoding="utf-8", errors="replace").read()))
        lex.update(t)
        tri.update(zip(t, t[1:], t[2:]))
    return lex, tri


def head_kind(s):
    s = s[:120]
    if re.search(r"Commun[eI] (Apostol|Evangel|unius|plurim|Confess|Virgin|nec Virg|Dedicat|Doctor|Abbat|Martyr|Festorum)", s): return "Commune Sanctorum"
    if re.search(rf"\bDie \d+ {MONTHS}\b", s) and "infra Oct" not in s: return "Proprium Sanctorum"
    if re.search(r"(Feria (secunda|tertia|quarta|quinta|sexta)|Dominica|Sabbato) ad (Matutinum|Laudes|Vesperas|Primam|Completorium)|\bPsalmus \d+", s): return "Ordinary & Psalter"
    if re.search(r"Dominica [IVX]+ (post|Adventus|Quadrages)|Quatuor Temporum|Hebdomad[a-z]* [IVX]+ (post|Advent)|infra Oct", s): return "Proprium de Tempore"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--do", required=True, help="Divinum Officium clone (web/www/horas/Latin)")
    a = ap.parse_args()
    rows = load_pages()
    lex, tri = reference(a.do)
    meta = json.load(open(ROOT / "docs/data/breviary_meta.json", encoding="utf-8"))

    # —— per page ——
    NON_DO_DIVS = {"Front Matter & Rubrics", "Liturgical Calendar", "Appendix & Votive Offices"}
    pages = []
    for (vol, page), r in sorted(rows.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        raw = r["text"]; t = TOK.findall(norm(raw)); n = len(t)
        pt = TOK.findall(norm(r.get("prayed_text") or raw))
        o = {"volume": vol or "", "page": page, "division": r["division"] or "", "hours": "/".join(sorted(r["hours"])),
             "groups": "/".join(sorted(r["groups"])), "words": n, "oov": "", "order_break": "", "head_says": head_kind(raw) or "", "start": re.sub(r"\s+", " ", raw[:90])}
        if n >= 12:
            o["oov"] = round(sum(1 for w in t if w not in lex and len(w) > 2) / n, 4)
            valid = [x for x in zip(pt, pt[1:], pt[2:]) if all(w in lex for w in x)]
            o["order_break"] = round(1 - sum(1 for x in valid if x in tri) / len(valid), 4) if len(valid) >= 20 else ""
        ob = o["order_break"] or 0
        div = r.get("division") or ""
        # Pages without DO reference text (front matter, title/imprimatur, calendar tables, index/appendix, approbatio decrees)
        is_non_do_div = (
            div in NON_DO_DIVS
            or (div == "Supplement" and re.search(r"URBIS ET ORBIS|Approbatio novi Officii|Concordat cum originali", raw, re.I))
        )
        is_rubric_or_non_do = (
            is_non_do_div
            or raw.startswith("Rubric") or "Rubricæ" in raw[:40] or ob > 0.9
            or (r.get("has_col_split") and o["oov"] != "" and o["oov"] < 0.16 and ob >= 0.35)
        )
        o["grade"] = ("rubrics (no reference text)" if is_non_do_div else
                      "empty or near-empty" if n < 12 or (n < 50 and (o["oov"] == "" or o["oov"] >= 0.08)) else
                      "heavy misreads" if o["oov"] >= 0.16 else
                      "rubrics (no reference text)" if is_rubric_or_non_do and o["oov"] < 0.16 else
                      "columns mixed" if ob >= 0.35 else
                      "clean" if o["oov"] < 0.08 and ob < 0.15 else "minor (dictionary repair)")
        o["label_wrong"] = bool(o["head_says"] and o["division"] and o["head_says"] != o["division"])
        pages.append(o)

    # —— systematic error classes, each checked against the reference vocabulary ——
    cls, ex = collections.Counter(), collections.defaultdict(collections.Counter)
    for r in rows.values():
        prev = ""
        for w in re.findall(r"[A-Za-zæœÆŒ:1'’-]+", r["text"]):
            n = norm(w.strip(":'’-"))
            if not n or n in lex:
                prev = w; continue
            tests = [
                ("initial letter dropped (drop cap)", None),
                ("æ read as 're'", n.replace("re", "ae") if "re" in n else None),
                ("æ/œ read as 'a:'/'o:'", norm(w[:-1]) + "e" if w.endswith(":") else None),
                ("Æ read as 'lE'", "ae" + n[2:] if w.startswith("lE") else None),
                ("l read as I or 1", norm(re.sub(r"(?<=[a-z])I|I(?=[a-z])", "l", w).replace("1", "l"))),
                ("m read as 'rn'", n.replace("rn", "m") if "rn" in n else None),
                ("u read as n", n.replace("n", "u", 1) if "n" in n else None),
                ("e read as c", n.replace("c", "e", 1) if "c" in n else None),
            ]
            hit = None
            for name, cand in tests[1:]:
                if cand and cand in lex:
                    hit = name; break
            if not hit and len(n) > 2 and any((c + n) in lex for c in "dfksp") and w[:1].isupper():
                hit = "initial letter dropped (drop cap)"
            if not hit and prev and norm(prev.rstrip("-")) + n in lex:
                hit = "word split at a line end"
            hit = hit or "other unknown word (mostly fragments of mixed columns)"
            cls[hit] += 1; ex[hit][w] += 1
            prev = w

    # —— missing pages ——
    missing = {}
    for v in meta["volumes"]:
        have = {p for (vv, p) in rows if vv == v["slug"]}
        lost = sorted(set(range(1, v["pages"] + 1)) - have)
        runs = []
        for p in lost:
            if runs and p == runs[-1][1] + 1: runs[-1][1] = p
            else: runs.append([p, p])
        missing[v["slug"]] = {"present": len(have), "total": v["pages"], "missing": len(lost), "gaps": runs}

    # —— regions: runs of bad pages (gaps of up to 3 pages bridged), at least 4 bad pages ——
    bad = {"columns mixed", "heavy misreads", "empty or near-empty"}
    regions = []
    for vol in sorted({p["volume"] for p in pages if p["volume"]}):
        cur = None
        for p in (x for x in pages if x["volume"] == vol):
            if p["grade"] not in bad: continue
            if cur and p["page"] - cur["end"] <= 3:
                cur["end"] = p["page"]; cur["pp"].append(p)
            else:
                cur = {"volume": vol, "start": p["page"], "end": p["page"], "pp": [p]}; regions.append(cur)
    out_regions = []
    for r in regions:
        pp = r["pp"]
        if len(pp) < 4: continue
        oov = sum(p["oov"] or 0 for p in pp) / len(pp); ob = sum(p["order_break"] or 0 for p in pp) / len(pp)
        out_regions.append({"volume": r["volume"], "pages": f"{r['start']}-{r['end']}", "bad_pages": len(pp),
                            "main_problem": collections.Counter(p["grade"] for p in pp).most_common(1)[0][0],
                            "oov": round(oov, 3), "order_break": round(ob, 3),
                            "label": collections.Counter(p["division"] for p in pp).most_common(1)[0][0],
                            "hours": "/".join(sorted({h for p in pp for h in p["hours"].split("/") if h})),
                            "begins": next((p["start"] for p in pp if p["start"]), "")[:80],
                            "priority": round(len(pp) * (oov * 3 + ob), 2)})
    out_regions.sort(key=lambda r: -r["priority"])

    # —— write ——
    REC.mkdir(parents=True, exist_ok=True)
    with open(REC / "ocr_1942_pages.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(pages[0])); w.writeheader(); w.writerows(pages)
    REGION_FIELDS = ["volume", "pages", "bad_pages", "main_problem", "oov", "order_break", "label", "hours", "begins", "priority"]
    with open(REC / "ocr_1942_regions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REGION_FIELDS); w.writeheader()
        if out_regions:
            w.writerows(out_regions)
    grades = collections.Counter(p["grade"] for p in pages)
    labelled = [p for p in pages if p["head_says"] and p["division"]]
    audit = {
        "reference": "Divinum Officium Latin (web/www/horas/Latin), MIT",
        "pages_in_site_data": len(pages), "pages_scanned": sum(v["pages"] for v in meta["volumes"]),
        "grades": dict(grades), "labels": {"checked": len(labelled), "wrong": sum(p["label_wrong"] for p in labelled)},
        "error_classes": {k: {"count": v, "examples": [w for w, _ in ex[k].most_common(8)]} for k, v in cls.most_common()},
        "missing": missing, "regions": len(out_regions),
    }
    json.dump(audit, open(REC / "ocr_1942_audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: audit[k] for k in ("pages_in_site_data", "pages_scanned", "grades", "labels", "regions")}, ensure_ascii=False))
    for k, v in cls.most_common():
        print(f"  {k:52s} {v:7d}")


if __name__ == "__main__":
    main()
