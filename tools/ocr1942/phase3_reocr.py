#!/usr/bin/env python3
"""
phase3_reocr.py — Phase 3 of the 1942 Breviarium Romanum digitization pipeline.

Re-reads bad/priority regions from ~/Desktop/1942 scan/*.pdf using:
  - Native image extraction (pdfimages -j, no resampling)
  - Otsu page crop + 20 px pad
  - Head-rule / baseline deskew (> 0.15 deg)
  - Head-rule & column-rule / minimum-ink gutter split (6 px inside rule)
  - HSV red-ink rubric & sign detection (℣, ℟, ✠)
  - Tesseract 5.5.5 Latin best model (--psm 6 --oem 1 tsv)
  - Deterministic Phase 2 dictionary repair + [OCR_CHECK] flagging

Runs in parallel across CPU cores.
Usage:
  python3 tools/ocr1942/phase3_reocr.py --mode priority   # top 20 regions + all bad body pages
  python3 tools/ocr1942/phase3_reocr.py --mode pilot      # 20 Advent pages (Pars Hiemalis 264-283)
"""
from __future__ import annotations
import argparse
import collections
import concurrent.futures as cf
import csv
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import numpy.typing as _npt
if not hasattr(_npt, "NDArray"):
    from typing import Any as _Any
    class _NDArrayShim:
        def __class_getitem__(cls, item):
            return _Any
    _npt.NDArray = _NDArrayShim
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase2_repair as p2  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
SCAN_DIR = Path("/Users/danielmichael/Desktop/1942 scan")
REPAIRED_DIR = ROOT / "data" / "ocr1942" / "repaired"
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
PROOF_IMG_DIR = ROOT / "docs" / "data" / "proofing_crops"

PDFIMAGES = "/Users/danielmichael/opt/anaconda3/envs/ocr/bin/pdfimages"
PDFTOPPM = "/Users/danielmichael/opt/anaconda3/envs/ocr/bin/pdftoppm"
TESSERACT = "/Users/danielmichael/opt/anaconda3/envs/ocr/bin/tesseract"
TESSDATA = "/Users/danielmichael/opt/breviary-1942-work/tessdata_best"

VR_V = re.compile(r"^['\"?*]*[YUV][l1]?[.,*]*$")
VR_R = re.compile(r"^['\"?*]*(?:€|R;|~|X&|9|X|B)[.,*9]*$")

# Global worker state (initialized once per worker process)
_LEX = _TRI = _DOM_ACC = _AMB_ACC = _LEARNED = None


def _init_worker(ref_pkl: str):
    global _LEX, _TRI, _DOM_ACC, _AMB_ACC, _LEARNED
    import pickle
    with open(ref_pkl, "rb") as f:
        _LEX, _TRI, _DOM_ACC, _AMB_ACC, _LEARNED = pickle.load(f)


def otsu_threshold(gray: np.ndarray) -> float:
    hist, _ = np.histogram(gray.ravel(), bins=256, range=(0, 256))
    total = gray.size
    sum_total = np.dot(np.arange(256), hist)
    sum_b = 0.0
    w_b = 0.0
    max_var = 0.0
    thresh = 128.0
    for i in range(256):
        w_b += hist[i]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += i * hist[i]
        m_b = sum_b / w_b
        m_f = (sum_total - sum_b) / w_f
        var_between = w_b * w_f * (m_b - m_f) ** 2
        if var_between > max_var:
            max_var = var_between
            thresh = float(i)
    return thresh


def crop_book_page(img: Image.Image) -> tuple[Image.Image, tuple[int, int, int, int]]:
    arr = np.asarray(img.convert("L"))
    H, W = arr.shape
    # All 4 volumes sit on the right half of the letter-size scan (~890x1800 px).
    # Restrict search to x >= 45% so smudges on the blank left scanner bed NEVER skew the crop.
    x_min = int(W * 0.45) if W > 1800 else 0
    sub = arr[:, x_min:]
    ink = sub < 155
    ys = np.where(ink.mean(axis=1) > 0.015)[0]
    if len(ys) == 0:
        return img.crop((x_min, 0, W, H)), (x_min, 0, W, H)
    xs = np.where(ink[ys[0] : ys[-1] + 1].mean(axis=0) > 0.015)[0]
    if len(xs) == 0:
        return img.crop((x_min, int(ys[0]), W, int(ys[-1]))), (x_min, int(ys[0]), W, int(ys[-1]))
    x0 = max(x_min, x_min + int(xs[0]) - 22)
    x1 = min(W, x_min + int(xs[-1]) + 22)
    y0 = max(0, int(ys[0]) - 22)
    y1 = min(H, int(ys[-1]) + 22)
    return img.crop((x0, y0, x1, y1)), (x0, y0, x1, y1)


def estimate_skew(img: Image.Image) -> float:
    arr = np.asarray(img.convert("L"))
    H, W = arr.shape
    top_band = arr[: int(H * 0.14), :] < 120
    # Find row with strongest horizontal rule
    row_sums = top_band.mean(axis=1)
    if row_sums.max() > 0.45:
        ry = int(np.argmax(row_sums))
        band = top_band[max(0, ry - 12) : min(top_band.shape[0], ry + 13), :]
        ys, xs = np.where(band)
        if len(xs) > 100:
            slope, _ = np.polyfit(xs, ys, 1)
            angle = float(np.degrees(np.arctan(slope)))
            if abs(angle) <= 3.0:
                return angle
    return 0.0


def split_layout(img: Image.Image) -> tuple[int, int | None]:
    arr = np.asarray(img.convert("RGB")).astype(np.int16)
    dark = arr.mean(axis=2) < 120
    H, W = dark.shape
    rows = dark.mean(axis=1)
    top = 0
    for y in range(int(H * 0.13)):
        if rows[y] > 0.42:
            top = y + 5
    body = dark[top:]
    cols = body.mean(axis=0)
    lo, hi = int(W * 0.38), int(W * 0.62)
    seg = cols[lo:hi]
    if len(seg) == 0:
        return top, None
    if seg.max() > 0.35:
        x = lo + int(np.argmax(seg))
    else:
        min_ink = float(seg.min())
        if min_ink < 0.025:
            x = lo + int(np.argmin(seg))
        else:
            return top, None
    return top, x


def red_share_hsv(rgb: np.ndarray, box: tuple[int, int, int, int]) -> float:
    x, y, w, h = box
    patch = rgb[max(0, y) : y + h, max(0, x) : x + w].reshape(-1, 3)
    if len(patch) == 0:
        return 0.0
    ink_mask = patch.mean(axis=1) < 175
    ink = patch[ink_mask].astype(np.float32) / 255.0
    if len(ink) < 6:
        return 0.0
    mx = ink.max(axis=1)
    mn = ink.min(axis=1)
    diff = mx - mn
    sat = np.where(mx > 0, diff / (mx + 1e-6), 0.0)
    val = mx
    # Hue in degrees (only need red: <= 15 or >= 340)
    r, g, b = ink[:, 0], ink[:, 1], ink[:, 2]
    hue = np.zeros(len(ink), dtype=np.float32)
    m_r = (diff > 1e-4) & (mx == r)
    hue[m_r] = (60.0 * ((g[m_r] - b[m_r]) / diff[m_r])) % 360.0
    m_g = (diff > 1e-4) & (mx == g)
    hue[m_g] = (60.0 * ((b[m_g] - r[m_g]) / diff[m_g]) + 120.0) % 360.0
    m_b = (diff > 1e-4) & (mx == b)
    hue[m_b] = (60.0 * ((r[m_b] - g[m_b]) / diff[m_b]) + 240.0) % 360.0

    is_red = ((hue <= 15.0) | (hue >= 340.0)) & (sat >= 0.35) & (val >= 0.20) & (val <= 0.95)
    return float(is_red.mean())


def restore_red_sign(tok: str) -> str:
    if VR_V.match(tok):
        return "℣."
    if VR_R.match(tok):
        return "℟."
    return tok


def extract_page_image(pdf_path: Path, pdf_page: int, tmpdir: str) -> Image.Image:
    prefix = os.path.join(tmpdir, f"p{pdf_page}")
    subprocess.run(
        [PDFIMAGES, "-j", "-f", str(pdf_page), "-l", str(pdf_page), str(pdf_path), prefix],
        check=False,
        capture_output=True,
    )
    imgs = sorted(glob.glob(prefix + "*"))
    if imgs:
        # Pick largest image on the page
        best = max(imgs, key=os.path.getsize)
        return Image.open(best).convert("RGB")
    # Fallback to pdftoppm at 300 dpi
    subprocess.run(
        [PDFTOPPM, "-jpeg", "-r", "300", "-f", str(pdf_page), "-l", str(pdf_page), str(pdf_path), prefix],
        check=True,
        capture_output=True,
    )
    imgs = sorted(glob.glob(prefix + "*.jpg"))
    return Image.open(imgs[0]).convert("RGB")


def ocr_column(crop: Image.Image, tmp_png: str, psm: int = 6) -> list[dict]:
    # Gentle local contrast stretch (2nd-98th pct) if scan is faded
    arr = np.asarray(crop).astype(np.float32)
    p2v, p98v = np.percentile(arr, (2, 98))
    if p98v - p2v < 170 and p98v > p2v + 15:
        arr = np.clip((arr - p2v) * (245.0 / (p98v - p2v)), 0, 255).astype(np.uint8)
        Image.fromarray(arr).save(tmp_png)
    else:
        crop.save(tmp_png)
    cmd = [
        TESSERACT,
        tmp_png,
        "stdout",
        "--tessdata-dir",
        TESSDATA,
        "-l",
        "lat",
        "--psm",
        str(psm),
        "--oem",
        "1",
        "-c",
        "preserve_interword_spaces=1",
        "tsv",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    lines = collections.OrderedDict()
    for r in csv.DictReader(io.StringIO(res.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r.get("level") != "5" or not (r.get("text") or "").strip():
            continue
        key = (int(r["block_num"]), int(r["par_num"]), int(r["line_num"]))
        box = (int(r["left"]), int(r["top"]), int(r["width"]), int(r["height"]))
        lines.setdefault(key, []).append(
            {"w": r["text"], "conf": float(r["conf"]), "box": box}
        )
    return list(lines.values())


def process_one(task: tuple[str, int, bool]) -> dict:
    vol, pdf_page, save_crop = task
    pdf_path = SCAN_DIR / f"{vol}.pdf"
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_img = extract_page_image(pdf_path, pdf_page, tmpdir)
        cropped, crop_box = crop_book_page(raw_img)
        angle = estimate_skew(cropped)
        if abs(angle) > 0.15:
            cropped = cropped.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(242, 236, 224))
        top, gutter_x = split_layout(cropped)
        rgb = np.asarray(cropped)
        W, H = cropped.size

        # Running head (above top rule)
        running_head = ""
        if top > 12:
            head_crop = cropped.crop((0, 0, W, top))
            head_lines = ocr_column(head_crop, os.path.join(tmpdir, "head.png"))
            running_head = " ".join(w["w"] for ln in head_lines for w in ln).strip()

        if gutter_x is not None:
            col_specs = [("a", 0, gutter_x - 2), ("b", gutter_x + 2, W)]
        else:
            col_specs = [("a", 0, W)]

        raw_lines = []
        confs = []
        PAD = 16
        for col_label, x0, x1 in col_specs:
            if x1 - x0 < 50:
                continue
            col_crop = cropped.crop((x0, top, x1, H))
            if save_crop:
                PROOF_IMG_DIR.mkdir(parents=True, exist_ok=True)
                col_crop.save(PROOF_IMG_DIR / f"{vol}_p{pdf_page}_{col_label}.jpg", quality=82)
            padded = ImageOps.expand(col_crop, border=PAD, fill=(242, 236, 224))
            t_lines = ocr_column(padded, os.path.join(tmpdir, f"col_{col_label}.png"), psm=6)
            if sum(len(ws) for ws in t_lines) < 20:
                t_lines_alt = ocr_column(padded, os.path.join(tmpdir, f"col_{col_label}_3.png"), psm=3)
                if sum(len(ws) for ws in t_lines_alt) > sum(len(ws) for ws in t_lines):
                    t_lines = t_lines_alt
            for li, ws in enumerate(t_lines):
                words_out = []
                red_words = 0
                line_confs = []
                min_x = min(max(0, w["box"][0] - PAD) for w in ws)
                min_y = min(max(0, w["box"][1] - PAD) for w in ws)
                max_x = max(max(0, w["box"][0] - PAD) + w["box"][2] for w in ws)
                max_y = max(max(0, w["box"][1] - PAD) + w["box"][3] for w in ws)
                for wi, w in enumerate(ws):
                    gx = max(0, w["box"][0] - PAD) + x0
                    gy = max(0, w["box"][1] - PAD) + top
                    rs = red_share_hsv(rgb, (gx, gy, w["box"][2], w["box"][3]))
                    tok = w["w"]
                    if rs >= 0.35:
                        red_words += 1
                        if wi == 0:
                            tok = restore_red_sign(tok)
                    words_out.append(tok)
                    line_confs.append(w["conf"])
                    confs.append(w["conf"])
                raw_txt = " ".join(words_out)
                raw_lines.append({
                    "col": col_label,
                    "line": li + 1,
                    "bbox": [
                        crop_box[0] + x0 + min_x,
                        crop_box[1] + top + min_y,
                        crop_box[0] + x0 + max_x,
                        crop_box[1] + top + max_y,
                    ],
                    "rubric": (red_words / max(1, len(ws))) >= 0.5,
                    "conf": round(sum(line_confs) / max(1, len(line_confs)), 1),
                    "ocr": raw_txt,
                    "text": raw_txt,
                })

        # Rejoin hyphenations within column & across col a -> col b
        i = 0
        while i < len(raw_lines) - 1:
            a, b = raw_lines[i], raw_lines[i + 1]
            if re.search(r"[A-Za-zæœÆŒ][\-\u00ad·]$", a["text"].rstrip()):
                b_txt = b["text"].lstrip()
                if b_txt:
                    first, _, rest = b_txt.partition(" ")
                    a["text"] = a["text"].rstrip()[:-1] + first
                    b["text"] = rest
            i += 1
        raw_lines = [l for l in raw_lines if l["text"].strip()]

        # Deterministic Phase 2 repair
        page_texts = []
        for l in raw_lines:
            new_txt, reps, flgs = p2.repair_line_text(l["text"], _LEX, _DOM_ACC, _AMB_ACC, _LEARNED)
            l["text"] = new_txt
            l["repairs"] = reps
            l["flags"] = flgs
            page_texts.append(new_txt)

        g, n, oov, ob = p2.grade_page(" ".join(page_texts), _LEX, _TRI)
        return {
            "volume": vol,
            "pdf_page": pdf_page,
            "crop_box": list(crop_box),
            "deskew_deg": round(angle, 3),
            "running_head": running_head,
            "mean_conf": round(sum(confs) / max(1, len(confs)), 1),
            "grade": g,
            "words": n,
            "oov": oov,
            "order_break": ob,
            "lines": raw_lines,
        }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pilot", "priority", "genuine", "zero_out", "fix_pipes", "custom"], default="genuine")
    ap.add_argument("--targets-file", type=str, default="", help="JSON list of [volume, pdf_page] pairs for --mode custom")
    ap.add_argument("--out-name", type=str, default="", help="Optional output filename under data/ocr1942/reocr/")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap on number of pages")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    REOCR_DIR.mkdir(parents=True, exist_ok=True)
    targets = []
    if args.mode == "custom":
        raw_t = json.loads(Path(args.targets_file).read_text(encoding="utf-8"))
        if args.limit > 0:
            raw_t = raw_t[: args.limit]
        targets = [(v, int(p), False) for (v, p) in raw_t]
    elif args.mode == "pilot":
        targets = [("pars-hiemalis", p, True) for p in range(264, 284)]
    elif args.mode == "fix_pipes":
        seen = set()
        ordered = []
        # Always include all 33 Ordinarium pages of Pars Hiemalis (pp. 94-126) + every pipe-smudged reocr page
        for p in range(94, 127):
            seen.add(("pars-hiemalis", p))
            ordered.append(("pars-hiemalis", p))
        for f in sorted(REOCR_DIR.glob("*.jsonl")):
            for line in open(f, encoding="utf-8"):
                r = json.loads(line)
                cols = set(x["col"] for x in (r.get("lines") or []))
                pipes = sum(1 for x in (r.get("lines") or []) if "|" in x["text"])
                key = (r["volume"], r["pdf_page"])
                if (pipes >= 4 or cols == {"b"}) and key not in seen:
                    seen.add(key)
                    ordered.append(key)
        if args.limit > 0:
            ordered = ordered[: args.limit]
        targets = [(v, p, False) for (v, p) in ordered]
    elif args.mode == "zero_out":
        # Target EVERY remaining heavy_misreads, empty, or unsplit-column page from ocr_1942_pages.csv
        seen = set()
        ordered = []
        audit_csv = ROOT / "data" / "recertification" / "ocr_1942_pages.csv"
        rep_cols = {}
        for vol_f in sorted(REPAIRED_DIR.glob("pars-*.jsonl")):
            for line in open(vol_f, encoding="utf-8"):
                r = json.loads(line)
                rep_cols[(r["volume"], r["pdf_page"])] = r.get("cols_count", 2)
        with open(audit_csv, encoding="utf-8") as cf_in:
            for r in csv.DictReader(cf_in):
                vol = r["volume"].strip()
                if not vol:
                    continue
                pp = int(r["page"])
                key = (vol, pp)
                if key in seen:
                    continue
                g = r["grade"]
                if g in ("heavy misreads", "empty or near-empty") or (g == "columns mixed" and rep_cols.get(key, 2) == 1):
                    seen.add(key)
                    ordered.append(key)
        if args.limit > 0:
            ordered = ordered[: args.limit]
        targets = [(v, p, False) for (v, p) in ordered]
    elif args.mode == "genuine":
        seen = set()
        ordered = []
        # 1. Hand-truth anchors + Ordinarium of Pars Hiemalis (pp. 94-125)
        for v, p in [("pars-hiemalis", 280), ("pars-aestiva", 895)] + [("pars-hiemalis", p) for p in range(94, 126)]:
            if (v, p) not in seen:
                seen.add((v, p))
                ordered.append((v, p))
        # 2. All genuine bad pages across all 4 volumes (oov>=0.12 OR unsplit 1-col mixed OR empty) + supplements
        for vol_f in sorted(REPAIRED_DIR.glob("pars-*.jsonl")):
            for line in open(vol_f, encoding="utf-8"):
                r = json.loads(line)
                key = (r["volume"], r["pdf_page"])
                if key in seen:
                    continue
                if r.get("division") in ("Front Matter & Rubrics", "Liturgical Calendar"):
                    continue
                oov = r.get("oov") or 0.0
                ob = r.get("order_break") or 0.0
                is_bad = (oov >= 0.12) or (r.get("cols_count", 2) == 1 and r.get("words", 0) >= 120 and ob >= 0.40) or (r.get("grade") == "empty") or (r.get("source") == "supplement")
                if is_bad:
                    seen.add(key)
                    ordered.append(key)
        if args.limit > 0:
            ordered = ordered[: args.limit]
        targets = [(v, p, i < 60) for i, (v, p) in enumerate(ordered)]
    else:
        bad = json.loads((REPAIRED_DIR / "phase3_targets.json").read_text(encoding="utf-8"))
        # Priority order: Psalter/Ordinary -> Commune -> Advent (Hiemalis 264-295) -> rest
        def prio(row):
            vol, pp, _, g, oov, ob, div = row
            if div == "Ordinary & Psalter":
                return (0, vol, pp)
            if div == "Commune Sanctorum":
                return (1, vol, pp)
            if vol == "pars-hiemalis" and 264 <= pp <= 295:
                return (2, vol, pp)
            if g == "columns_mixed":
                return (3, vol, pp)
            return (4, vol, pp)

        bad.sort(key=prio)
        if args.limit > 0:
            bad = bad[: args.limit]
        targets = [(r[0], r[1], i < 40) for i, r in enumerate(bad)]

    import pickle
    ref_pkl = str(REOCR_DIR / "_ref_cache.pkl")
    lex, tri, dom_acc, amb_acc = p2.build_reference()
    learned = p2.load_learned_repairs(lex)
    with open(ref_pkl, "wb") as rf:
        pickle.dump((lex, tri, dom_acc, amb_acc, learned), rf)

    print(f"Phase 3 Re-OCR: {len(targets)} pages on {args.workers} workers (mode={args.mode})")
    t0 = time.time()
    out_path = REOCR_DIR / (args.out_name if args.out_name else f"reocr_{args.mode}.jsonl")
    grades = collections.Counter()
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker, initargs=(ref_pkl,)) as ex, open(out_path, "w", encoding="utf-8") as outf:
        for i, res in enumerate(ex.map(process_one, targets, chunksize=2), 1):
            outf.write(json.dumps(res, ensure_ascii=False) + "\n")
            grades[res["grade"]] += 1
            if i % 25 == 0 or i == len(targets):
                elapsed = time.time() - t0
                rate = i / elapsed
                eta = (len(targets) - i) / rate if rate > 0 else 0
                print(f"  [{i}/{len(targets)}] {elapsed:.1f}s ({rate:.2f} pg/s, ETA {eta:.0f}s) grades={dict(grades)}", flush=True)

    print(f"Done in {time.time() - t0:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()
