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
    _npt.NDArray = _Any
from PIL import Image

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
TESSDATA = "/Users/danielmichael/opt/anaconda3/envs/ocr/share/tessdata"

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
    # The left half of the letter-size scan is blank white (255); find the printed book page by ink density.
    ink = arr < 175
    col_frac = ink.mean(axis=0)
    row_frac = ink.mean(axis=1)
    xs = np.where(col_frac > 0.005)[0]
    ys = np.where(row_frac > 0.005)[0]
    if len(xs) == 0 or len(ys) == 0:
        return img, (0, 0, img.width, img.height)
    x0 = max(0, int(xs[0]) - 35)
    x1 = min(img.width, int(xs[-1]) + 35)
    y0 = max(0, int(ys[0]) - 35)
    y1 = min(img.height, int(ys[-1]) + 35)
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
    dark = arr.mean(axis=2) < 115
    H, W = dark.shape
    rows = dark.mean(axis=1)
    top = 0
    for y in range(int(H * 0.13)):
        if rows[y] > 0.50:
            top = y + 6
    body = dark[top:]
    cols = body.mean(axis=0)
    lo, hi = int(W * 0.35), int(W * 0.65)
    seg = cols[lo:hi]
    if len(seg) == 0:
        return top, None
    if seg.max() > 0.45:
        x = lo + int(np.argmax(seg))
    else:
        # Check if there is a clear white gutter (single-column pages have ink across middle)
        min_ink = float(seg.min())
        if min_ink < 0.02:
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


def ocr_column(crop: Image.Image, tmp_png: str) -> list[dict]:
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
        "6",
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
            col_specs = [("a", 0, gutter_x - 6), ("b", gutter_x + 6, W)]
        else:
            col_specs = [("a", 0, W)]

        raw_lines = []
        confs = []
        for col_label, x0, x1 in col_specs:
            if x1 - x0 < 50:
                continue
            col_crop = cropped.crop((x0, top, x1, H))
            if save_crop:
                PROOF_IMG_DIR.mkdir(parents=True, exist_ok=True)
                col_crop.save(PROOF_IMG_DIR / f"{vol}_p{pdf_page}_{col_label}.jpg", quality=82)
            t_lines = ocr_column(col_crop, os.path.join(tmpdir, f"col_{col_label}.png"))
            for li, ws in enumerate(t_lines):
                words_out = []
                red_words = 0
                line_confs = []
                min_x = min(w["box"][0] for w in ws)
                min_y = min(w["box"][1] for w in ws)
                max_x = max(w["box"][0] + w["box"][2] for w in ws)
                max_y = max(w["box"][1] + w["box"][3] for w in ws)
                for wi, w in enumerate(ws):
                    gx = w["box"][0] + x0
                    gy = w["box"][1] + top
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
    ap.add_argument("--mode", choices=["pilot", "priority", "all_bad"], default="priority")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap on number of pages")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    REOCR_DIR.mkdir(parents=True, exist_ok=True)
    targets = []
    if args.mode == "pilot":
        targets = [("pars-hiemalis", p, True) for p in range(264, 284)]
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
    out_path = REOCR_DIR / f"reocr_{args.mode}.jsonl"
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
