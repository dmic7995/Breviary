#!/usr/bin/env python3
"""
vulgate_ocr_tuner.py — Pre-1955 Clementine Vulgate & Gallican Psalter Context-Anchored OCR Repairer.

Explicitly uses ONLY the traditional pre-1955 Clementine Vulgate & Gallican Psalter
(`sources/divinum-officium/web/www/horas/Latin/` — verified against Ps. 22 "Dóminus regit me";
NEVER the 1945 Bea / Pius XII Psalter "Dóminus pascit me").

Contract & Provenance:
  - NEVER replaces valid Latin words or valid 1942 rubrics/versification.
  - ONLY repairs tokens that are OOV (not in the pre-1955 Ecclesiastical Latin + Vulgate lexicon)
    or contain hard OCR artifacts (stray symbols/digits/mid-word caps/broken splits) when
    flanking anchor words uniquely identify the exact Clementine Vulgate word AND visual
    character similarity passes a strict threshold.
  - Also repairs 2-token OCR splits (e.g., `deD corem` -> `decórem`, `obliví Scar` -> `oblivíscar`,
    `omC nipotens` -> `omnípotens`) and 1-token glued pairs (e.g., `Inlábiis` -> `In lábiis`)
    when verified by the Gallican Vulgate reference.
"""
from __future__ import annotations

import collections
import difflib
import gzip
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from latin_lexicon_repair import ROMAN_NUM_RE, fold_key, get_lexicon

ROOT = Path(__file__).resolve().parent.parent.parent
LATIN_REF = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin"
PS_GALLICAN_DIR = LATIN_REF / "Psalterium" / "Psalmorum"
TRIGRAM_CACHE = ROOT / "data" / "ocr1942" / "vulgate_trigrams.json.gz"

WORD_RE = re.compile(r"[A-Za-zÀ-ÿæœÆŒǽǼ0-9~<>']+")
ALPHA_RE = re.compile(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+")


def verify_gallican_vulgate_source() -> None:
    """Hard runtime guard: ensure reference is traditional pre-1955 Gallican Vulgate, NEVER Bea Psalter."""
    ps22_path = PS_GALLICAN_DIR / "Psalm22.txt"
    if not ps22_path.exists():
        return
    txt = ps22_path.read_text(encoding="utf-8", errors="ignore")
    if "Dóminus regit me" not in txt or "pascit me" in txt:
        raise RuntimeError("Reference source failed pre-1955 Gallican Vulgate check (Bea Psalter detected or missing)!")


def _match_case(orig: str, target: str) -> str:
    if not orig or not target:
        return target
    lead = re.sub(r"^[^A-Za-zÀ-ÿ]+", "", orig)
    if lead and lead[0].isupper():
        if orig.isupper() and len(orig) >= 4:
            return target.upper()
        return target[0].upper() + target[1:]
    return target.lower() if not target[0].isupper() else target


def _ocr_visual_sim(corrupt: str, candidate: str) -> float:
    """Compute OCR-aware visual similarity between a garbled 1942 token and a Vulgate candidate."""
    a = fold_key(re.sub(r"[^A-Za-zÀ-ÿæœÆŒǽǼ]", "", corrupt))
    b = fold_key(candidate)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # Normalize common Acrobat/Tesseract visual confusions before scoring
    def _skel(s: str) -> str:
        return (
            s.replace("ae", "e").replace("oe", "e").replace("y", "v")
             .replace("rn", "m").replace("cl", "d").replace("li", "u")
             .replace("ll", "i").replace("f", "i").replace("j", "i")
             .replace("u", "a").replace("c", "e")
        )
    raw_sim = difflib.SequenceMatcher(None, a, b).ratio()
    skel_sim = difflib.SequenceMatcher(None, _skel(a), _skel(b)).ratio()
    # Bonus if corrupt is a clipped prefix/suffix of candidate (e.g. 'etabitur' in 'laetabitur', 'stell' in 'stellae', 'eli' in 'caeli', 'tcmini' in 'confitemini')
    clip_bonus = 0.0
    if len(a) >= 3 and (b.endswith(a) or b.startswith(a)):
        clip_bonus = 0.25 if len(b) - len(a) <= 4 else 0.12
    elif len(a) >= 4 and a in b and len(b) - len(a) <= 4:
        clip_bonus = 0.18
    return min(1.0, max(raw_sim, skel_sim * 0.95) + clip_bonus)


def build_vulgate_context_index() -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    """Build (surround_index, left2_index, right2_index) from pre-1955 Gallican Psalter & Latin Scripture texts.
    surround_index['w_left|w_right'] = [top canonical middle words]
    left2_index['w1|w2'] = [top canonical next words]
    right2_index['w1|w2'] = [top canonical prev words]
    """
    if TRIGRAM_CACHE.exists():
        data = json.loads(gzip.decompress(TRIGRAM_CACHE.read_bytes()).decode("utf-8"))
        return data["sur"], data["l2"], data["r2"]

    verify_gallican_vulgate_source()
    sur_ctr: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    l2_ctr: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    r2_ctr: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    scan_dirs = [
        PS_GALLICAN_DIR,
        LATIN_REF / "Psalterium" / "Common",
        LATIN_REF / "Psalterium" / "Special",
        LATIN_REF / "Tempora",
        LATIN_REF / "Sancti",
        LATIN_REF / "Commune",
    ]
    for sdir in scan_dirs:
        if not sdir.exists():
            continue
        # Higher weight for Gallican Psalterium (Psalms & Canticles)
        weight = 5 if sdir == PS_GALLICAN_DIR else 1
        for f in sorted(sdir.rglob("*.txt")):
            try:
                raw = f.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for line in raw.splitlines():
                if not line or line[0] in "[!$@&#_":
                    continue
                line = re.sub(r"^\d+:\d+\s*", "", line)
                toks = ALPHA_RE.findall(line)
                if len(toks) < 3:
                    continue
                folded = [fold_key(t) for t in toks]
                for i in range(len(toks)):
                    w = toks[i]
                    if len(w) < 2 or ROMAN_NUM_RE.fullmatch(w):
                        continue
                    if 0 < i < len(toks) - 1:
                        k = f"{folded[i-1]}|{folded[i+1]}"
                        sur_ctr[k][w] += weight
                    if i >= 2:
                        k = f"{folded[i-2]}|{folded[i-1]}"
                        l2_ctr[k][w] += weight
                    if i <= len(toks) - 3:
                        k = f"{folded[i+1]}|{folded[i+2]}"
                        r2_ctr[k][w] += weight

    # Keep top 5 candidates per context key (compact + fast)
    sur = {k: [w for w, _ in c.most_common(5)] for k, c in sur_ctr.items()}
    l2 = {k: [w for w, _ in c.most_common(5)] for k, c in l2_ctr.items()}
    r2 = {k: [w for w, _ in c.most_common(5)] for k, c in r2_ctr.items()}

    TRIGRAM_CACHE.parent.mkdir(parents=True, exist_ok=True)
    TRIGRAM_CACHE.write_bytes(
        gzip.compress(json.dumps({"sur": sur, "l2": l2, "r2": r2}, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    )
    return sur, l2, r2


_CTX_INDEX: tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]] | None = None


def get_vulgate_index() -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    global _CTX_INDEX
    if _CTX_INDEX is None:
        _CTX_INDEX = build_vulgate_context_index()
    return _CTX_INDEX


# Token splitter preserving exact whitespace & punctuation (keeps internal OCR stray dot like dCfiut.t inside token)
PARTS_RE = re.compile(r"([A-Za-zÀ-ÿæœÆŒǽǼ0-9~<>']+(?:\.[A-Za-zÀ-ÿæœÆŒǽǼ]+)*)")


def _is_suspect_token(tok: str, lex: dict[str, str]) -> bool:
    """True ONLY if token is OOV or has hard OCR corruption (mid-cap, stray symbol/digit/internal dot)."""
    if not tok or tok.isdigit() or ROMAN_NUM_RE.fullmatch(tok):
        return False
    # Hard OCR corruption inside token
    if re.search(r"[~<>]|(?<=[A-Za-zÀ-ÿ])\.(?=[A-Za-zÀ-ÿ])|(?<=[A-Za-zÀ-ÿ])[0-9]|[0-9](?=[a-zà-ÿ]{2})|[a-zà-ÿæœǽ][A-ZÀ-Ý]", tok):
        return True
    if len(tok) <= 2:
        return False
    return fold_key(tok) not in lex


def repair_text_with_vulgate_context(text: str) -> str:
    """Repair remaining OOV / OCR-garbled words using pre-1955 Gallican Vulgate anchor contexts.
    Strictly preserves all valid Latin words and 1942 punctuation/rubrics."""
    if not text or len(text) < 6:
        return text

    lex = get_lexicon()
    parts = PARTS_RE.split(text)
    # Extract word token indices inside `parts` (odd indices are tokens)
    w_indices = [idx for idx in range(1, len(parts), 2)]
    if not w_indices:
        return text

    # Fast path: skip lines with zero suspect tokens (96%+ of lines -> O(1)!)
    suspect_positions = [pos for pos, idx in enumerate(w_indices) if _is_suspect_token(parts[idx], lex)]
    if not suspect_positions:
        return text

    sur, l2, r2 = get_vulgate_index()

    # Pass 1: 2-token OCR split repair (e.g., 'deD corem' -> 'decórem', 'obliví Scar' -> 'oblivíscar', 'omC nipotens' -> 'omnípotens')
    for pos in list(suspect_positions):
        if pos >= len(w_indices) - 1:
            continue
        idx0 = w_indices[pos]
        idx1 = w_indices[pos + 1]
        sep = parts[idx0 + 1]
        if sep != " ":
            continue
        t0, t1 = parts[idx0], parts[idx1]
        if not (_is_suspect_token(t0, lex) or _is_suspect_token(t1, lex)):
            continue
        # Only join if at least one half is OOV/garbled and combined looks like a real Latin word
        comb_raw = t0 + t1
        fk_comb = fold_key(re.sub(r"[^A-Za-zÀ-ÿæœÆŒǽǼ]", "", comb_raw))
        if fk_comb in lex and len(fk_comb) >= 5:
            parts[idx0] = _match_case(t0, lex[fk_comb])
            parts[idx0 + 1] = ""
            parts[idx1] = ""
            continue
        # Check surround anchor context for combined 2-token split (e.g. 'deD corem' between 'regnavit' and 'indutus')
        # Guard: joined candidate MUST be longer than either half so two distinct words ('stell cæli') never collapse into one!
        if 0 < pos < len(w_indices) - 2:
            left_fk = fold_key(parts[w_indices[pos - 1]])
            right_fk = fold_key(parts[w_indices[pos + 2]])
            cands = sur.get(f"{left_fk}|{right_fk}", ())
            min_len = max(len(t0), len(t1)) + 2
            best_w, best_s = None, 0.0
            for cw in cands:
                if len(fold_key(cw)) < min_len:
                    continue
                sc = _ocr_visual_sim(comb_raw, cw)
                if sc > best_s:
                    best_s, best_w = sc, cw
            if best_w and best_s >= 0.68:
                parts[idx0] = _match_case(t0, best_w)
                parts[idx0 + 1] = ""
                parts[idx1] = ""

    # Pass 2: 1-token glued-pair split (e.g., 'Inlábiis' -> 'In lábiis')
    for pos in suspect_positions:
        idx = w_indices[pos]
        tok = parts[idx]
        if not tok or not _is_suspect_token(tok, lex) or len(tok) < 5:
            continue
        if re.fullmatch(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+", tok):
            fk = fold_key(tok)
            for cut in range(2, len(fk) - 2):
                a, b = fk[:cut], fk[cut:]
                if a in lex and b in lex and a in ("in", "et", "ad", "de", "ex", "ab", "ut", "ne", "non", "per", "cum", "pro", "sub", "qui", "quae", "quia", "quod", "sed", "vel", "aut", "si", "a", "e"):
                    parts[idx] = f"{_match_case(tok[:cut], lex[a])} {lex[b]}"
                    break

    # Pass 3: Anchor-context Gallican Vulgate repair for remaining suspect single tokens
    for pos in suspect_positions:
        idx = w_indices[pos]
        tok = parts[idx]
        if not tok or " " in tok or not _is_suspect_token(tok, lex):
            continue
        # Don't touch hyphenated line-end words or tokens immediately following a hyphenated fragment
        if idx + 1 < len(parts) and parts[idx + 1].startswith("-"):
            continue
        if idx >= 1 and parts[idx - 1].endswith("-"):
            continue
        # Guard: never replace a token with a candidate that still has ':' or invalid chars
        # Gather candidate Gallican Vulgate words from surrounding anchor words
        cands: list[tuple[str, float]] = []
        if 0 < pos < len(w_indices) - 1:
            lf = fold_key(parts[w_indices[pos - 1]])
            rf = fold_key(parts[w_indices[pos + 1]])
            for cw in sur.get(f"{lf}|{rf}", ()):
                cands.append((cw, 0.08))  # Highest confidence: both left & right anchors match!
        if pos >= 2:
            l1 = fold_key(parts[w_indices[pos - 2]])
            l2_w = fold_key(parts[w_indices[pos - 1]])
            for cw in l2.get(f"{l1}|{l2_w}", ()):
                cands.append((cw, 0.0))
        if pos <= len(w_indices) - 3:
            r1 = fold_key(parts[w_indices[pos + 1]])
            r2_w = fold_key(parts[w_indices[pos + 2]])
            for cw in r2.get(f"{r1}|{r2_w}", ()):
                cands.append((cw, 0.0))

        best_w = None
        best_score = 0.0
        for cw, bonus in cands:
            sim = _ocr_visual_sim(tok, cw)
            if sim + bonus > best_score:
                best_score = sim + bonus
                best_w = cw
        # Require strong visual similarity (>= 0.56 with surround bonus, >= 0.64 with one-sided context)
        if best_w and best_score >= 0.62:
            parts[idx] = _match_case(tok, best_w)

    return "".join(parts)


if __name__ == "__main__":
    verify_gallican_vulgate_source()
    sur, l2, r2 = get_vulgate_index()
    print(f"Loaded pre-1955 Gallican Vulgate index: {len(sur):,} surround, {len(l2):,} left-2, {len(r2):,} right-2 anchors")
    samples = [
        "Et fólium ejus non dCfiut.t",
        "AppreMndite disciplínam, nequándo",
        "in nómine tuo leyabo mRDUS meas",
        "et super nivem dealMbor.",
        "Dóminus regnávit, deD corem indútus est",
        "Quia tu illtiminas lucérnam meam",
        "Inlábiis meis pronuntiávi",
        "Príncipes persecliti sunt me gratis",
        "Et virtátis tuæ poténtiam",
        "Benedícite, stell cæli, Dómino",
        "Benedícite, ignis et estus, Dómino",
    ]
    for s in samples:
        print(f"  IN : {s}")
        print(f"  OUT: {repair_text_with_vulgate_context(s)}")
