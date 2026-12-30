#!/usr/bin/env python3
"""
phase3c_polish_32.py — Targeted computer-vision + tessdata_best polish for the final
32 tough pages (faint scans, left-margin smudges, woodcut engravings, single-column rubrics).

Algorithms applied:
  1. Right-side book isolation (restricts ink search to x >= W*0.45 so left-bed smudges never skew crop)
  2. Faint-scan adaptive contrast boost (if median ink density is low, stretch 2-98% + gamma 1.8)
  3. Woodcut / engraving masking (detects dense ink blocks > 140x140 px with fill > 32% and paints paper-white
     so Tesseract never hallucinates tokens from papal arms, episcopal crests, or woodcut banners)
  4. Dual-layout OCR: tries both single-column (--psm 3) and two-column split (--psm 6), keeping lowest OOV.
"""
from __future__ import annotations
import csv
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase2_repair as p2  # noqa: E402
import phase3_reocr as p3  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
SCAN_DIR = Path("/Users/danielmichael/Desktop/1942 scan")
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
AUDIT_CSV = ROOT / "data" / "recertification" / "ocr_1942_pages.csv"


def mask_woodcuts(img: Image.Image) -> Image.Image:
    """Detect dense rectangular engraving / coat-of-arms regions and mask them to paper color."""
    arr = np.asarray(img.convert("RGB")).copy()
    gray = arr.mean(axis=2)
    dark = gray < 145
    H, W = dark.shape
    # Compute blockwise ink density on 24x24 cells
    ch, cw = 24, 24
    gh, gw = H // ch, W // cw
    if gh < 6 or gw < 6:
        return img
    grid = dark[: gh * ch, : gw * cw].reshape(gh, ch, gw, cw).mean(axis=(1, 3))
    # Woodcuts have sustained ink density > 0.28 across >= 4x4 contiguous cells (text lines stay ~0.08-0.20)
    dense = grid > 0.27
    # Connected components via simple flood fill on the small grid
    vis = np.zeros_like(dense, dtype=bool)
    paper = np.array([242, 236, 224], dtype=np.uint8)
    for r in range(gh):
        for c in range(gw):
            if dense[r, c] and not vis[r, c]:
                q = [(r, c)]
                vis[r, c] = True
                comp = []
                while q:
                    cr, cc = q.pop()
                    comp.append((cr, cc))
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < gh and 0 <= nc < gw and dense[nr, nc] and not vis[nr, nc]:
                            vis[nr, nc] = True
                            q.append((nr, nc))
                if len(comp) >= 10:
                    rs = [x[0] for x in comp]
                    cs = [x[1] for x in comp]
                    y0, y1 = max(0, min(rs) * ch - 6), min(H, (max(rs) + 1) * ch + 6)
                    x0, x1 = max(0, min(cs) * cw - 6), min(W, (max(cs) + 1) * cw + 6)
                    arr[y0:y1, x0:x1] = paper
    return Image.fromarray(arr)


def smart_crop_and_enhance(raw_img: Image.Image) -> tuple[Image.Image, tuple[int, int, int, int]]:
    g = np.asarray(raw_img.convert("L"))
    H, W = g.shape
    # Restrict search to right side of scanner bed (book always sits in x >= 45% of letter scan)
    x_min_search = int(W * 0.45) if W > 1800 else 0
    sub_g = g[:, x_min_search:]
    ink = sub_g < 165
    if ink.mean() < 0.01:
        # Faint / overexposed scan (e.g. pars-hiemalis p12, p13): detect paper region (< 248) or lighter ink (< 228)
        ink = sub_g < 228
    ys = np.where(ink.mean(axis=1) > 0.012)[0]
    if len(ys) == 0:
        crop = raw_img.crop((x_min_search, 0, W, H))
        box = (x_min_search, 0, W, H)
    else:
        xs = np.where(ink[ys[0] : ys[-1] + 1].mean(axis=0) > 0.012)[0]
        if len(xs) == 0:
            crop = raw_img.crop((x_min_search, int(ys[0]), W, int(ys[-1])))
            box = (x_min_search, int(ys[0]), W, int(ys[-1]))
        else:
            x0 = max(x_min_search, x_min_search + int(xs[0]) - 22)
            x1 = min(W, x_min_search + int(xs[-1]) + 22)
            y0 = max(0, int(ys[0]) - 22)
            y1 = min(H, int(ys[-1]) + 22)
            crop = raw_img.crop((x0, y0, x1, y1))
            box = (x0, y0, x1, y1)

    # Contrast boost for faint scans
    arr = np.asarray(crop).astype(np.float32)
    p5, p95 = np.percentile(arr, (5, 95))
    if p95 - p5 < 95 and p95 > p5 + 5:
        normed = np.clip((arr - p5) / (p95 - p5), 0.0, 1.0)
        boosted = np.clip((normed ** 2.0) * 255.0, 0, 255).astype(np.uint8)
        crop = Image.fromarray(boosted)

    crop = mask_woodcuts(crop)
    return crop, box


def build_lines_from_tsv(t_lines, rgb, x0, top, crop_box, pad, lex, dom_acc, amb_acc, learned):
    raw_lines = []
    confs = []
    for li, ws in enumerate(t_lines):
        words_out = []
        red_words = 0
        line_confs = []
        for wi, w in enumerate(ws):
            gx = max(0, w["box"][0] - pad) + x0
            gy = max(0, w["box"][1] - pad) + top
            rs = p3.red_share_hsv(rgb, (gx, gy, w["box"][2], w["box"][3]))
            tok = w["w"]
            if rs >= 0.35:
                red_words += 1
                if wi == 0:
                    tok = p3.restore_red_sign(tok)
            words_out.append(tok)
            line_confs.append(w["conf"])
            confs.append(w["conf"])
        raw_txt = " ".join(words_out)
        raw_lines.append({
            "col": "a",
            "line": li + 1,
            "rubric": (red_words / max(1, len(ws))) >= 0.5,
            "conf": round(sum(line_confs) / max(1, len(line_confs)), 1),
            "ocr": raw_txt,
            "text": raw_txt,
        })
    # Rejoin line-end hyphens
    i = 0
    while i < len(raw_lines) - 1:
        a, b = raw_lines[i], raw_lines[i + 1]
        if re.search(r"[A-Za-zæœÆŒ][\-\u00ad·]$", a["text"].rstrip()):
            bt = b["text"].lstrip()
            if bt:
                first, _, rest = bt.partition(" ")
                a["text"] = a["text"].rstrip()[:-1] + first
                b["text"] = rest
        i += 1
    raw_lines = [l for l in raw_lines if l["text"].strip()]
    for l in raw_lines:
        nt, reps, flgs = p2.repair_line_text(l["text"], lex, dom_acc, amb_acc, learned)
        l["text"] = nt
        l["repairs"] = reps
        l["flags"] = flgs
    return raw_lines, confs


def main():
    lex, tri, dom_acc, amb_acc = p2.build_reference()
    learned = p2.load_learned_repairs(lex)

    rows = list(csv.DictReader(open(AUDIT_CSV, encoding="utf-8")))
    targets = [(r["volume"], int(r["page"])) for r in rows if r["volume"] and r["grade"] in ("heavy misreads", "empty or near-empty")]
    print(f"Polishing {len(targets)} remaining pages with woodcut masking, right-page crop, and dual-PSM tessdata_best...")

    out_path = REOCR_DIR / "reocr_z_polish32.jsonl"
    PAD = 20
    with open(out_path, "w", encoding="utf-8") as outf:
        for vol, pg in targets:
            pdf_path = SCAN_DIR / f"{vol}.pdf"
            with tempfile.TemporaryDirectory() as td:
                raw_img = p3.extract_page_image(pdf_path, pg, td)
                cropped, crop_box = smart_crop_and_enhance(raw_img)
                rgb = np.asarray(cropped)
                W, H = cropped.size
                top, gx = p3.split_layout(cropped)

                candidates = []
                # Candidate A: full-width single-column --psm 3 (ideal for title pages, bulls, imprimaturs, indexes)
                full_pad = ImageOps.expand(cropped.crop((0, top, W, H)), border=PAD, fill=(242, 236, 224))
                tl_full = p3.ocr_column(full_pad, os.path.join(td, "full.png"), psm=3)
                lines_a, confs_a = build_lines_from_tsv(tl_full, rgb, 0, top, crop_box, PAD, lex, dom_acc, amb_acc, learned)
                ga, na, oova, oba = p2.grade_page(" ".join(l["text"] for l in lines_a), lex, tri)
                candidates.append((oova if oova is not None else 1.0, -na, lines_a, confs_a, ga, na, oova, oba))

                # Candidate B: 2-column split --psm 6 (ideal for Commune Virginum p1153 & 2-col pages)
                if gx is not None and 80 < gx < W - 80:
                    lines_b, confs_b = [], []
                    for cl, xa, xb in (("a", 0, gx - 4), ("b", gx + 4, W)):
                        cp = ImageOps.expand(cropped.crop((xa, top, xb, H)), border=PAD, fill=(242, 236, 224))
                        tl = p3.ocr_column(cp, os.path.join(td, f"c_{cl}.png"), psm=6)
                        ls, cs = build_lines_from_tsv(tl, rgb, xa, top, crop_box, PAD, lex, dom_acc, amb_acc, learned)
                        for l in ls:
                            l["col"] = cl
                        lines_b.extend(ls)
                        confs_b.extend(cs)
                    gb, nb, oovb, obb = p2.grade_page(" ".join(l["text"] for l in lines_b), lex, tri)
                    candidates.append((oovb if oovb is not None else 1.0, -nb, lines_b, confs_b, gb, nb, oovb, obb))

                candidates.sort(key=lambda x: (x[0], x[1]))
                _, _, best_lines, best_confs, bg, bn, boov, bob = candidates[0]
                rec = {
                    "volume": vol,
                    "pdf_page": pg,
                    "crop_box": list(crop_box),
                    "deskew_deg": 0.0,
                    "running_head": "",
                    "mean_conf": round(sum(best_confs) / max(1, len(best_confs)), 1),
                    "grade": bg,
                    "words": bn,
                    "oov": boov,
                    "order_break": bob,
                    "lines": best_lines,
                }
                outf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"  {vol:16s} p{pg:4d} -> words={bn:3d} oov={boov} grade={bg} conf={rec['mean_conf']}", flush=True)
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
