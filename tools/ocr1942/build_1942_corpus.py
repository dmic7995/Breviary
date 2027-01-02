#!/usr/bin/env python3
"""
build_1942_corpus.py — Builds the modular 1942 Breviarium Romanum scan-native corpus.

Mirrors Divinum Officium's modular folder structure, sourced 100% from the digitized
1942 scans (Phase 2 repaired + Phase 3 tessdata_best re-OCR with non-regression gate):

  corpus_1942/
    index.json
    Ordinarium/{Matins,Lauds,Prime,Terce,Sext,None,Vespers,Compline,Ante_Post}.json
    Psalterium/{Dominica,Feria_II,Feria_III,Feria_IV,Feria_V,Feria_VI,Sabbato}.json
    Tempora/{Adventus,Nativitas,Epiphania,Septuagesima_Quadragesima,Pascha,Pentecoste_Post_Pentecosten}.json
    Sancti/{01..12}.json
    Commune/{Apostolorum,Unius_Martyris,Plurimorum_Martyrum,Confessoris_Pontificis,
             Confessoris_non_Pontificis,Virginum,nec_Virginum,Dedicationis,BMV}.json
    Supplements/{Assumption_1950,Immaculate_Heart}.json
"""
from __future__ import annotations
import collections
import difflib
import json
import re
import unicodedata
from pathlib import Path
from clean_1942_text import clean_1942_text

ROOT = Path(__file__).resolve().parent.parent.parent
REPAIRED_DIR = ROOT / "data" / "ocr1942" / "repaired"
REOCR_DIR = ROOT / "data" / "ocr1942" / "reocr"
CORPUS_DIR = ROOT / "corpus_1942"

VOLUMES = ["pars-hiemalis", "pars-verna", "pars-aestiva", "pars-autumnalis"]
VOL_TITLE = {
    "pars-hiemalis": "Pars Hiemalis",
    "pars-verna": "Pars Verna",
    "pars-aestiva": "Pars Aestiva",
    "pars-autumnalis": "Pars Autumnalis",
}

MONTHS = {
    "januarii": "01", "ianuarii": "01", "jan": "01",
    "februarii": "02", "feb": "02",
    "martii": "03", "mart": "03",
    "aprilis": "04", "apr": "04",
    "maii": "05", "maji": "05", "mai": "05",
    "junii": "06", "iunii": "06", "jun": "06",
    "julii": "07", "iulii": "07", "jul": "07",
    "augusti": "08", "aug": "08",
    "septembris": "09", "sept": "09",
    "octobris": "10", "oct": "10",
    "novembris": "11", "nov": "11",
    "decembris": "12", "dec": "12",
}
MONTH_RE = re.compile(
    r"\b(?:Die\s+)?(\d{1,2})\.?\s+(" + "|".join(MONTHS.keys()) + r")\.?\b",
    re.I,
)

# Pars Hiemalis printed pages 2-34 = Ordinarium Divini Officii
ORDINARIUM_BY_PRT = {
    "Ante_Post": [(2, 2), (33, 34)],
    "Matins": [(3, 9)],
    "Lauds": [(10, 13)],
    "Prime": [(14, 19)],
    "Terce": [(20, 21)],
    "Sext": [(22, 23)],
    "None": [(24, 25)],
    "Vespers": [(26, 29)],
    "Compline": [(30, 32)],
}

WEEKDAY_MAP = [
    ("Dominica", re.compile(r"\bDominica\b", re.I)),
    ("Feria_II", re.compile(r"\bFeria\s+(?:secunda|II\b|2\b)", re.I)),
    ("Feria_III", re.compile(r"\bFeria\s+(?:tertia|III\b|3\b)", re.I)),
    ("Feria_IV", re.compile(r"\bFeria\s+(?:quarta|IV\b|4\b)", re.I)),
    ("Feria_V", re.compile(r"\bFeria\s+(?:quinta|V\b|5\b)", re.I)),
    ("Feria_VI", re.compile(r"\bFeria\s+(?:sexta|VI\b|6\b)", re.I)),
    ("Sabbato", re.compile(r"\bSabbato\b", re.I)),
]

HOUR_MAP = [
    ("Matins", re.compile(r"ad[\s/]+Matut|Nocturn", re.I)),
    ("Lauds", re.compile(r"ad[\s/]+Laud|ad[\s/]+Land", re.I)),
    ("Prime", re.compile(r"ad[\s/]+Prim", re.I)),
    ("Terce", re.compile(r"ad[\s/]+Tert", re.I)),
    ("Sext", re.compile(r"ad[\s/]+S(?:ext|ex\s*lam|rxtam)", re.I)),
    ("None", re.compile(r"ad[\s/]+Non|ad[\s/]+NOll", re.I)),
    ("Vespers", re.compile(r"ad[\s/]+Vesp", re.I)),
    ("Compline", re.compile(r"ad[\s/]+Compl[ec][tli]ori|ad[\s/]+Complet", re.I)),
]

COMMUNE_CLASSES = [
    ("Apostolorum", re.compile(r"Apostol|Evangelist", re.I)),
    ("Unius_Martyris", re.compile(r"unius\s+Martyr", re.I)),
    ("Plurimorum_Martyrum", re.compile(r"plurimorum\s+Martyr", re.I)),
    ("Confessoris_Pontificis", re.compile(r"Confessoris\s+Pontif|Doctor", re.I)),
    ("Confessoris_non_Pontificis", re.compile(r"Confessoris\s+non\s+Pontif|Abbat", re.I)),
    ("Virginum", re.compile(r"(?<!non\s)(?<!nec\s)Virgin", re.I)),
    ("nec_Virginum", re.compile(r"(?:non|nec)\s+Virgin", re.I)),
    ("Dedicationis", re.compile(r"Dedicat", re.I)),
    ("BMV", re.compile(r"Festorum\s+B\.\s*Mari|Sanct[aeæ]\s+Mari[aeæ]\s+in\s+Sabbato", re.I)),
]

UNIT_HEAD_RE = re.compile(
    r"^(?:"
    r"Ad (?:Matutinum|Laudes|Primam|Tertiam|Sextam|Nonam|Vesperas|Completorium)\b|"
    r"In (?:I|II|III|1|2|3)\.?\s*Nocturno\b|"
    r"Invitatorium\b|Invitat\.\b|"
    r"Hymnus\b|"
    r"(?:Ant|Antiphona)\.\s|"
    r"Psalmus\s+\d+|"
    r"Capitulum\b|Cap\.\b|"
    r"Lectio\s+[ivxIVX1-9]+\b|"
    r"Oratio\b|"
    r"℟\.\s*br\.|"
    r"Commemoratio\b|"
    r"Absolutio\b|Benedictio\b"
    r")",
    re.I,
)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")


def recover_swallowed_running_head_lines(acr_rec: dict, ov: dict) -> tuple[list[dict], str]:
    """When Tesseract 5's header crop swallowed top-of-column body lines into running_head,
    recover those exact top lines from the same 1942 scan page's Acrobat layer (zero external text)."""
    ov_rh = ov.get("running_head") or ""
    acr_rh = acr_rec.get("running_head") or ""
    ov_lines = list(ov.get("lines") or [])
    if len(ov_rh) <= 48:
        chosen_rh = ov_rh if len(ov_rh) >= 5 else acr_rh
        return ov_lines, chosen_rh

    rh_norm = norm(ov_rh)
    rh_words = set(re.findall(r"[a-z]{3,}", rh_norm))
    acr_lines = acr_rec.get("lines") or []

    # Separate ov_lines by column preserving exact order
    ov_by_col = {"a": [l for l in ov_lines if l.get("col") == "a"], "b": [l for l in ov_lines if l.get("col") == "b"]}
    acr_by_col = {"a": [l for l in acr_lines if l.get("col") == "a"], "b": [l for l in acr_lines if l.get("col") == "b"]}

    rebuilt = []
    for col in ("a", "b"):
        tess_col = ov_by_col[col]
        acr_col = acr_by_col[col]
        tess_first_n = norm(tess_col[0]["text"]) if tess_col else ""
        recovered = []
        for al in acr_col[:5]:
            al_t = al.get("text", "").strip()
            al_n = norm(al_t)
            if not al_n:
                continue
            # Stop as soon as we reach the line already present at the top of Tesseract's column
            if tess_first_n and (
                al_n == tess_first_n
                or difflib.SequenceMatcher(None, al_n, tess_first_n).ratio() >= 0.62
                or (len(al_n) >= 6 and (al_n in tess_first_n or tess_first_n in al_n))
            ):
                break
            al_words = re.findall(r"[a-z]{3,}", al_n)
            overlap = sum(1 for w in al_words if w in rh_words or any(w[:4] in rw for rw in rh_words if len(w) >= 4))
            if al_words and overlap >= 1:
                recovered.append({
                    "col": col,
                    "line": 0,
                    "rubric": bool(al.get("rubric", False)),
                    "text": al_t,
                })
            else:
                break
        col_merged = recovered + tess_col
        # Re-number lines sequentially 1..N per column so downstream slicers (p. 33, p. 35) remain consistent
        for idx, item in enumerate(col_merged, 1):
            rebuilt.append({**item, "line": idx})

    # Clean running_head: keep Acrobat's clean running head if sensible, else truncate ov_rh
    clean_rh = acr_rh.replace(" / ", " ").strip() if 5 <= len(acr_rh) <= 55 else ov_rh[:48].strip()
    return rebuilt, clean_rh


def load_best_pages() -> tuple[list[dict], dict]:
    """Merge Phase 2 repaired pages with Phase 3 tessdata_best re-OCR, never regressing quality."""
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
                    # Keep whichever re-OCR pass has lower OOV (or higher mean_conf on tie)
                    po = prev.get("oov") if prev.get("oov") is not None else 1.0
                    no = rec.get("oov") if rec.get("oov") is not None else 1.0
                    if (no, -(rec.get("mean_conf") or 0)) < (po, -(prev.get("mean_conf") or 0)):
                        overrides[key] = rec

    pages = []
    stats = collections.Counter()
    for vol in VOLUMES:
        with open(REPAIRED_DIR / f"{vol}.jsonl", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                key = (vol, rec["pdf_page"])
                # Keep clean Acrobat layer for the 2 Marian Antiphon pages (Verna p. 73 & Aestiva p. 62)
                if key in overrides and key not in (("pars-verna", 73), ("pars-aestiva", 62)):
                    ov = overrides[key]
                    old_oov = rec.get("oov") if rec.get("oov") is not None else 1.0
                    new_oov = ov.get("oov") if ov.get("oov") is not None else 1.0
                    # Accept Phase 3 if it improves OOV, reduces OCR symbol/digit garbage, recovers an empty/1-col page,
                    # or is Ordinarium / Weekly Psalter / Supplement / Marian Antiphons with clean OOV
                    is_priority = (
                        (vol == "pars-hiemalis" and 94 <= rec["pdf_page"] <= 411)
                        or (vol, rec["pdf_page"]) in (("pars-verna", 73), ("pars-aestiva", 62))
                        or rec.get("source") == "supplement"
                    )
                    acr_junk = sum(len(re.findall(r"[~€£\\|^]|(?<=[A-Za-z])[0-9]", l.get("text", ""))) for l in (rec.get("lines") or []))
                    tess_junk = sum(len(re.findall(r"[~€£\\|^]|(?<=[A-Za-z])[0-9]", l.get("text", ""))) for l in (ov.get("lines") or []))
                    if (
                        (new_oov <= old_oov + 0.015)
                        or (tess_junk < acr_junk and new_oov <= old_oov + 0.045)
                        or (rec.get("cols_count", 2) == 1)
                        or (rec.get("grade") == "empty")
                        or (is_priority and new_oov <= 0.14)
                    ):
                        recovered_lines, clean_rh = recover_swallowed_running_head_lines(rec, ov)
                        if len(recovered_lines) > len(ov.get("lines") or []):
                            stats["swallowed_headers_recovered"] += 1
                        for k in ("grade", "words", "oov", "order_break", "mean_conf", "crop_box", "deskew_deg"):
                            if k in ov:
                                rec[k] = ov[k]
                        rec["lines"] = recovered_lines
                        rec["running_head"] = clean_rh
                        rec["ocr_engine"] = "tesseract5_best"
                        stats["reocr_accepted"] += 1
                    else:
                        rec["ocr_engine"] = "acrobat_repaired"
                        stats["reocr_kept_acrobat"] += 1
                else:
                    rec["ocr_engine"] = "acrobat_repaired"
                pages.append(rec)
                stats["total_pages"] += 1
    return pages, dict(stats)


# Cross-line OCR repair rules applied across adjacent lines (t0 + " " + t1) inside compact_page()
CROSSLINE_PAIR_FIXES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:dE)\s+tui\s+omní-?\s*potens\b"), "Misereátur tui omnípotens"),
    (re.compile(r"\b(?:4\s+LSSDe|\(itr)\s+vestri\s+omní-?\s*potens\b"), "Misereátur vestri omnípotens"),
    (re.compile(r"\b(?:lb|\(peser)\s+nostri\s+omní-?\s*potens\b"), "Misereátur nostri omnípotens"),
    (re.compile(r"\bMisereatur\s+tui\s+omnípo(?:Qq|m)\s*tens\b"), "Misereátur tui omnípotens"),
    (re.compile(r"(?:TNisteentim|TNeeisentism|INdulgéntiam|\[Ne\s+decem),\s*(?:\.J\s*)?absolutió-?\s*(?:\.J\s*)?\.?nem\b"), "Indulgéntiam, absolutiónem"),
    (re.compile(r"\bUne\s+dimíttis\s+servum\s+DE\s+Dómine\b"), "Nunc dimíttis servum tuum, Dómine"),
    (re.compile(r"\bse\.\s*quǽsumus,\s*Dó-?\s*mine\b"), "Vísita, quǽsumus, Dómine"),
    (re.compile(r"\bGrátiam\s+tuam,\s*quésu\(X\s+aus\.?\s*Dómine\b"), "Grátiam tuam, quǽsumus, Dómine"),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+(?:aetérD|ætér-?)\s+n[aæ],\s*(?:beatae|beátæ)\b"), "Deus, qui salútis ætérnæ, beátæ"),
    (re.compile(r"\bpræestití-?\s*Sti\b"), "præstitísti"),
    (re.compile(r"\bConcéde,\s*miséricors\s+G\s+Deus\b"), "Concéde, miséricors Deus"),
    (re.compile(r"\bAntiphon[aeæs]+\s+final[ie]s\s+Beats:\s*Mariæ\b"), "Antiphonæ finales Beatæ Maríæ"),
    (re.compile(r"\bnuntiávit\s+María\."), "nuntiávit Maríæ."),
    (re.compile(r"\bconcl-?\s*pit\b"), "concépit"),
    (re.compile(r"\bspí-?\s*rium\s+meum\b"), "spíritum meum"),
    (re.compile(r"\brequiéscam-?\s*mus\b"), "requiescámus"),
    (re.compile(r"\bindú-?\s*eas\b|\bjuda-?\s*eas\b"), "indúcas"),
    (re.compile(r"\bSed\s+Líbera\s+nos\b"), "Sed líbera nos"),
    (re.compile(r"\bin\s+æ-?\s*cula\b"), "in sǽcula"),
    (re.compile(r"\bBénedic-?\s*eat\b"), "Benedícat"),
    (re.compile(r"\bfirmaménto\s+cali\b"), "firmaménto cæli"),
    (re.compile(r"\bplebis\s+tue\b"), "plebis tuæ"),
    (re.compile(r"\bvel,\s*s\s+(Preces|post)\b"), r"vel, si \1"),
    (re.compile(r"\bAntiphona\s+pos\s+Nunc\b"), "Antiphona post Nunc"),
    (re.compile(r"\bstatim\s+dici\s+tur\b"), "statim dicitur"),
    (re.compile(r"\bdicte\s+sint\s+Preces\b"), "dictæ sint Preces"),
    (re.compile(r"\bvel-?\s*niat\b"), "véniat"),
    (re.compile(r"\bCongregatió-?\s*vis\b"), "Congregatiónis"),
    (re.compile(r"\bpá-?\s*scuz\b"), "páscuæ"),
    (re.compile(r"\bquó-?\s*viam\b"), "quóniam"),
    (re.compile(r"\bvánitas-?\s*tem\b"), "vanitátem"),
    (re.compile(r"\bRequié-?\s*Scant\b"), "Requiéscant"),
    (re.compile(r"\brequié-?\s*Scant\b"), "requiéscant"),
    (re.compile(r"\bPotestá-?\s*ies\b"), "Potestátes"),
    (re.compile(r"\bde\s+Tuda,\s*et\s+dux\s+de\s+se-?\s*more\b"), "de Juda, et dux de fémore"),
    (re.compile(r"\bVEL,\s*María,\s*grátia\s+pleH\s*na\b"), "Ave, María, grátia plena"),
    (re.compile(r"\bPatrem\s+C\s+omnipoténtem\b"), "Patrem omnipoténtem"),
    (re.compile(r"\bUne,\s*Sancte,\s*nobis,\s*D\s+Spíritus\b"), "Nunc, Sancte, nobis, Spíritus"),
    (re.compile(r"\bDr\s+potens,\s*verax\s+Deus\b"), "Rector potens, verax Deus"),
    (re.compile(r"\bEgi\s+sæculórum\s+immorR\s*tali\b"), "Regi sæculórum immortáli"),
    (re.compile(r"\bPacem\s+et\s+veritátem\s+diP\s*ligite\b"), "Pacem et veritátem dilígite"),
    (re.compile(r"\ber\s+Acrosanctre\s+et\s+indivi\.?lJ\s+dure\b"), "Sacrosánctæ et indivíduæ"),
    (re.compile(r"\bPer\s+eúmdem\s+Christum\s+Dominum\b"), "Per eúmdem Christum Dóminum"),
    (re.compile(r"\bPer\s+eumdem\s+Christum\s+Dominum\b"), "Per eúmdem Christum Dóminum"),
    (re.compile(r"\bbeátæ\s+Marie\b|\bbeatæ\s+Marie\b|\bbeáte\s+Marie\b"), "beátæ Maríæ"),
    (re.compile(r"\bKm\s+invocárem\s+exub\s+audívit\b"), "Cum invocárem exaudívit"),
    (re.compile(r"\bexub\s+audívit\b"), "exaudívit"),
    (re.compile(r"\bqua&?-?\s*ritis\b"), "quǽritis"),
    (re.compile(r"\bvel-?\s*ritas\b"), "véritas"),
    (re.compile(r"\bvini,\s*et\s+lei\s+sui\b"), "vini, et ólei sui"),
    (re.compile(r"\bin\s+re\s*Dei\s+peccatórum\b"), "in remissiónem peccatórum"),
    (re.compile(r"\bdeprecaU-?\s*tiónem\b"), "deprecatiónem"),
    (re.compile(r"\bOmine,\s*D\s+Deus\s+meus\b"), "Dómine, Deus meus"),
    (re.compile(r"\bN\s+I\s+te,\s*Dómine,\s*sperávi\b"), "In te, Dómine, sperávi"),
    (re.compile(r"\bSalvum\s+me\s+fac,\s*Dó\s+M\)\s+mine\b"), "Salvum me fac, Dómine"),
    (re.compile(r"\bin\s+reDei\s+nostri\b"), "in remissiónem peccatórum eórum : * Per víscera misericórdiæ Dei nostri"),
    (re.compile(r"\bPer\s+víscera\s+misericórdiæ\s+nostri\b"), "Per víscera misericórdiæ Dei nostri"),
    (re.compile(r"\bpsit\s+T\s+Dóminus\b"), "Benedíctus Dóminus"),
    (re.compile(r"\bflammárum\s+ni«\^\s*gros\b"), "flammárum nigros"),
    (re.compile(r"\bRegina\s+cæli,\s*læt[aá]re,\s*al-?\s*leluja\b"), "Regína cæli, lætáre, allelúja"),
    (re.compile(r"\bDeus,\s*qui\s+per\s+resurre-?\s*cti[óo6]nem\b"), "Deus, qui per resurrectiónem"),
    (re.compile(r"\bSalve,\s*Regína,\s*mater\s+mi-?\s*sericórdiæ\b"), "Salve, Regína, mater misericórdiæ"),
    (re.compile(r"\bOmnípotens\s+sempitérne\s+O?\s*Deus\b"), "Omnípotens sempitérne Deus"),
    (re.compile(r"\bDómini\.\s*℣\.\s*Mors\b"), "Dómini. ℟. Mors"),
    (re.compile(r"\bcaptívis\.\s*℣\.\s*Líbera\b"), "captívis. ℟. Líbera"),
    (re.compile(r"\btentatiónem\.\s*℣\.\s*Sed\b"), "tentatiónem. ℟. Sed"),
    (re.compile(r"\bmeam\.\s*℣\.\s*Et\s+clamor\b"), "meam. ℟. Et clamor"),
    (re.compile(r"\bnostro\s+N\.\s*℣\.\s*Dóminus\b"), "nostro N. ℟. Dóminus"),
    (re.compile(r"\btuam\.\s*℟\.\s*Qui\s+coró"), "tuam. ℣. Qui coró"),
]


def repair_crossline_splits(lines: list[dict]) -> list[dict]:
    """Repair line-end hyphens and cross-line OCR drop-cap splits while keeping line metadata clean."""
    if len(lines) < 2:
        return lines
    out = [dict(x) for x in lines]
    i = 0
    while i < len(out) - 1:
        t0 = out[i]["t"]
        t1 = out[i + 1]["t"]
        # 1. Rejoin standard line-end hyphenated word across consecutive lines (e.g. 'omní-' + 'potens Deus')
        if re.search(r"[A-Za-zÀ-ÿæœÆŒǽǼ]\-$", t0) and re.match(r"^(?:\.J\s+|\.)?[A-Za-zÀ-ÿæœÆŒǽǼ]", t1):
            t1_clean = re.sub(r"^(?:\.J\s+|\.)", "", t1)
            first, sep, rest = t1_clean.partition(" ")
            # Only rejoin when continuation starts lowercase OR is a known OCR mid-word uppercase slip (Sti, Scant, tali, etc.)
            if first and (first[0].islower() or first in ("Sti", "Sti,", "Sti:", "Scant", "tali")):
                merged_t0 = clean_1942_text(t0[:-1] + first)
                out[i]["t"] = merged_t0
                if rest.strip():
                    out[i + 1]["t"] = clean_1942_text(rest.strip())
                else:
                    out.pop(i + 1)
                    continue

        # 2. Apply cross-line OCR pair fixes spanning end of line i and start of line i+1
        t0 = out[i]["t"]
        t1 = out[i + 1]["t"]
        comb = f"{t0} {t1}"
        fixed = comb
        for pat, repl in CROSSLINE_PAIR_FIXES:
            fixed = pat.sub(repl, fixed)
        if fixed != comb:
            # Re-clean and keep the repaired phrase cleanly on line i, shifting overflow back to line i+1
            fixed = clean_1942_text(fixed)
            # Split near original word boundary length
            words = fixed.split(" ")
            n0 = max(1, min(len(words), len(t0.split(" "))))
            if n0 >= len(words):
                out[i]["t"] = fixed
                out.pop(i + 1)
                continue
            out[i]["t"] = " ".join(words[:n0])
            out[i + 1]["t"] = " ".join(words[n0:])
        i += 1
    # Final per-line polish pass (attach stray punctuation-only lines like ':' or ';' to previous line)
    cleaned = []
    for ln in out:
        t = clean_1942_text(ln["t"])
        if not t:
            continue
        if t in (":", ";", ".", ",") and cleaned:
            cleaned[-1]["t"] = (cleaned[-1]["t"].rstrip() + (" " + t if t in (":", ";") else t)).strip()
            continue
        ln["t"] = t
        cleaned.append(ln)
    return cleaned


_COMPACT_CACHE: dict[tuple[str, int], dict] = {}


def compact_page(rec: dict) -> dict:
    """Compact citable page representation for the modular corpus (cleaned via clean_1942_text + cross-line repair)."""
    ckey = (rec["volume"], rec["pdf_page"])
    cached = _COMPACT_CACHE.get(ckey)
    if cached is not None:
        return cached
    vol = rec["volume"]
    vt = VOL_TITLE.get(vol, vol)
    prt = rec.get("printed_page")
    pg_str = f"p. {prt}" if prt is not None else f"PDF p. {rec['pdf_page']}"
    lines = []
    for l in rec.get("lines") or []:
        txt = clean_1942_text(l["text"].strip())
        if not txt:
            continue
        lines.append({
            "c": l.get("col", "a"),
            "n": l.get("line", 0),
            "r": bool(l.get("rubric", False)),
            "t": txt,
        })
    lines = repair_crossline_splits(lines)
    res = {
        "volume": vol,
        "vol_title": vt,
        "pdf_page": rec["pdf_page"],
        "printed_page": prt,
        "source": rec.get("source", "1942"),
        "supplement": rec.get("supplement"),
        "ocr_engine": rec.get("ocr_engine", "acrobat_repaired"),
        "oov": rec.get("oov"),
        "running_head": rec.get("running_head", ""),
        "citation": f"{vt}, {pg_str}",
        "lines": lines,
    }
    _COMPACT_CACHE[ckey] = res
    return res


ORD_BOUNDARY_RE = [
    ("Lauds", re.compile(r"^Ad\s+Laudes$", re.I)),
    ("Prime", re.compile(r"^Ad\s+Primam$", re.I)),
    ("Terce", re.compile(r"^Ad\s+Tertiam$", re.I)),
    ("Sext", re.compile(r"^Ad\s+Sextam$", re.I)),
    ("None", re.compile(r"^Ad\s+Nonam$", re.I)),
    ("Vespers", re.compile(r"^Ad\s+Vesperas$", re.I)),
    ("Compline", re.compile(r"^Ad\s+Completorium$", re.I)),
    ("Ante_Post", re.compile(r"^(?:Post\s+sing|Post\s+divinum)", re.I)),
]


def slice_ordinarium_pages(ord_raw_pages: list[dict]) -> dict[str, list[dict]]:
    """Slice Pars Hiemalis pp. 2–35 at exact Hour headings so no Hour bleeds or truncates mid-page."""
    out: dict[str, list[dict]] = collections.defaultdict(list)
    cur_hour = "Ante_Post"
    for cp in sorted(ord_raw_pages, key=lambda x: x["pdf_page"]):
        prt = cp.get("printed_page") or 0
        # p. 3 starts Matins (heading 'Ad Matutinum' was on p. 2 bottom/running head)
        if prt == 3 and cur_hour == "Ante_Post":
            cur_hour = "Matins"

        # Special 2-section page p. 33: top half of BOTH cols = Compline finale (up to 'Post sing' / 'ulas Horas');
        # bottom half of BOTH cols = Post singulas Horas (Ante_Post)
        if prt == 33:
            comp_lines, post_lines = [], []
            in_post = {"a": False, "b": False}
            for ln in cp["lines"]:
                col = ln["c"]
                t = ln["t"].strip()
                if re.match(r"^(?:Post\s+sing|ulas\s+Horas)", t, re.I):
                    in_post[col] = True
                if in_post[col]:
                    post_lines.append(ln)
                else:
                    comp_lines.append(ln)
            if comp_lines:
                out["Compline"].append({**cp, "lines": comp_lines})
            if post_lines:
                out["Ante_Post"].append({**cp, "lines": post_lines})
            cur_hour = "Ante_Post"
            continue

        # Special p. 34: mark seasonal Marian Antiphon subheadings as rubrics so they never fuse into prayer text
        if prt == 34:
            fixed_p34 = []
            for ln in cp["lines"]:
                t = ln["t"].strip()
                if re.match(r"^(?:in\s+Adventu|A\s+I\s+Vesperis\s+Nativitatis|Dómini\s+et\s+deinceps|Antiphonæ\s+finales|Beatæ\s+Maríæ\s+Vírginis)$", t, re.I):
                    fixed_p34.append({**ln, "r": True})
                else:
                    fixed_p34.append(ln)
            cp = {**cp, "lines": fixed_p34}

        # Special p. 35: col a up to 'Post divinum' concludes Ave Regina Caelorum (Compline Marian Antiphons);
        # col b top ('Absolúta vero Antiphona... Amen.') precedes 'Post divinum' so Sacrosánctæ reads uninterrupted!
        if prt == 35:
            marian_tail, post_div_a, col_b_pre, col_b_sac = [], [], [], []
            in_post_div = False
            in_sac_b = False
            for ln in cp["lines"]:
                t = ln["t"].strip()
                if re.match(r"^[-—]{3,}$", t):
                    continue
                if ln["c"] == "a":
                    if re.match(r"^Post\s+divinum", t, re.I):
                        in_post_div = True
                    if in_post_div:
                        post_div_a.append(ln)
                    else:
                        marian_tail.append(ln)
                else:
                    if re.match(r"^Officium$", t, re.I):
                        in_sac_b = True
                        continue
                    if in_sac_b:
                        col_b_sac.append(ln)
                    else:
                        col_b_pre.append(ln)
            if marian_tail:
                out["Compline"].append({**cp, "lines": marian_tail})
            out["Ante_Post"].append({**cp, "lines": marian_tail + col_b_pre + post_div_a + col_b_sac})
            continue

        # Split page lines whenever a standalone Hour heading occurs mid-page
        buckets: list[tuple[str, list[dict]]] = []
        cur_lines: list[dict] = []
        for ln in cp["lines"]:
            t = ln["t"].strip()
            if re.match(r"^(?:ulas\s+Horas|N\d+\s*[-—]|e\s*[-—]|[-—]{3,})", t):
                continue
            switched = None
            for h_name, pat in ORD_BOUNDARY_RE:
                if pat.match(t):
                    switched = h_name
                    break
            if switched and switched != cur_hour:
                if cur_lines:
                    buckets.append((cur_hour, cur_lines))
                    cur_lines = []
                cur_hour = switched
            cur_lines.append(ln)
        if cur_lines:
            buckets.append((cur_hour, cur_lines))

        for h_name, blines in buckets:
            sub_cp = {**cp, "lines": blines}
            out[h_name].append(sub_cp)

        # Attach Marian Antiphons (p. 34) to Compline (BRV-1942-H08-120)
        if prt == 34:
            out["Compline"].append(cp)
    return out


def infer_season(vol: str, rh: str, body: str) -> str:
    s = norm(rh + " " + body[:220])
    if any(k in s for k in ("aduent", "uigil. natiu", "vigil. nativ")):
        return "Adventus"
    if any(k in s for k in ("natiuitat", "circumcis", "stephan", "innocent", "ss. nominis iesu", "sanctae familiae")):
        return "Nativitas"
    if any(k in s for k in ("epiphan", "post epiphan")):
        return "Epiphania"
    if any(k in s for k in ("septuages", "sexages", "quinquages", "ciner", "quadrages", "passion", "palmis", "hebdomadae sanct", "coena domini", "parasceue", "sabbato sancto")):
        return "Septuagesima_Quadragesima"
    if any(k in s for k in ("pasch", "resurrect", "albis", "ascension", "rogat")):
        return "Pascha"
    if any(k in s for k in ("pentecost", "trinitat", "corporis christi", "cordis iesu", "august", "septembr", "octobr", "nouembr")):
        return "Pentecoste_Post_Pentecosten"
    # Fallback by volume
    if vol == "pars-hiemalis":
        return "Adventus"
    if vol == "pars-verna":
        return "Septuagesima_Quadragesima"
    return "Pentecoste_Post_Pentecosten"


def main():
    for sub in ("Ordinarium", "Psalterium", "Tempora", "Sancti", "Commune", "Supplements"):
        (CORPUS_DIR / sub).mkdir(parents=True, exist_ok=True)

    pages, merge_stats = load_best_pages()
    print(f"Loaded {len(pages)} pages: {merge_stats}")

    ordinarium_raw = []
    marian_verna_p73 = None
    marian_aestiva_p62 = None
    psalterium = collections.defaultdict(lambda: collections.defaultdict(list))
    tempora = collections.defaultdict(list)
    sancti = collections.defaultdict(lambda: collections.defaultdict(list))
    commune = collections.defaultdict(list)
    supplements = {"Assumption_1950": [], "Immaculate_Heart": [], "Queenship_BMV_1954": []}

    # Track last seen weekday/hour in Hiemalis Psalter & last seen Sancti date in Proprium Sanctorum
    cur_psalt_day = "Dominica"
    cur_psalt_hour = "Matins"
    cur_commune = "Apostolorum"
    cur_sancti_date = {}

    for rec in pages:
        vol = rec["volume"]
        pdf_p = rec["pdf_page"]
        prt = rec.get("printed_page")
        src = rec.get("source", "1942")
        rh = rec.get("running_head") or ""
        body_head = " ".join(l["text"] for l in (rec.get("lines") or [])[:5])

        # 1. Supplements & Bound-in Inserts (clearly tagged & preserved)
        if src == "bound_insert":
            supplements["Queenship_BMV_1954"].append(compact_page(rec))
            continue
        if src == "supplement":
            cp = compact_page(rec)
            if 975 <= pdf_p <= 997:
                supplements["Assumption_1950"].append(cp)
            else:
                supplements["Immaculate_Heart"].append(cp)
            continue

        # 2. Ordinarium (canonical Pars Hiemalis printed pp. 2-35, PDF 94-127)
        if vol == "pars-hiemalis" and prt is not None and 2 <= prt <= 35:
            ordinarium_raw.append(compact_page(rec))
            continue

        # 2b. Seasonal Marian Antiphons #3 (Regina caeli — Pars Verna p. 39, PDF p. 73)
        #     and #4 (Salve Regina — Pars Aestiva p. 28, PDF p. 62) for Compline BRV-1942-H08-120
        if vol == "pars-verna" and pdf_p == 73:
            marian_verna_p73 = compact_page(rec)
        if vol == "pars-aestiva" and pdf_p == 62:
            marian_aestiva_p62 = compact_page(rec)

        # 3. Weekly Psalter (canonical Pars Hiemalis printed pp. 36-319, PDF pp. 128-411; p. 320 begins Advent Tempora)
        if vol == "pars-hiemalis" and prt is not None and 36 <= prt <= 319 and pdf_p <= 411 and rec["division"] in ("Ordinary & Psalter", "Proprium de Tempore"):
            for wd, pat in WEEKDAY_MAP:
                if pat.search(rh) or pat.search(body_head[:100]):
                    cur_psalt_day = wd
                    break
            for hn, pat in HOUR_MAP:
                if pat.search(rh) or pat.search(body_head[:100]):
                    cur_psalt_hour = hn
                    break
            psalterium[cur_psalt_day][cur_psalt_hour].append(compact_page(rec))
            continue

        # 4. Commune Sanctorum (canonical Pars Hiemalis Commune pages, PDF 1087-1249)
        if vol == "pars-hiemalis" and rec["division"] == "Commune Sanctorum" and 1087 <= pdf_p <= 1249:
            cp = compact_page(rec)
            for cname, pat in COMMUNE_CLASSES:
                if pat.search(rh) or pat.search(body_head[:120]):
                    cur_commune = cname
                    break
            commune[cur_commune].append(cp)
            continue

        # 5. Proprium Sanctorum across all 4 volumes -> indexed by MM-DD
        # Detect date from running head or opening body text
        m_date = MONTH_RE.search(rh) or MONTH_RE.search(body_head[:140])
        is_sancti_zone = (
            rec["division"] == "Proprium Sanctorum"
            or (m_date and "infra oct" not in rh.lower() and pdf_p >= 120 and prt is not None and prt > 300)
        )
        if is_sancti_zone:
            if m_date:
                dd = int(m_date.group(1))
                mm = MONTHS.get(m_date.group(2).lower())
                if mm and 1 <= dd <= 31:
                    cur_sancti_date[vol] = f"{mm}-{dd:02d}"
            dkey = cur_sancti_date.get(vol)
            if dkey:
                mm = dkey[:2]
                sancti[mm][dkey].append(compact_page(rec))
                continue

        # 6. Proprium de Tempore across all 4 volumes -> subdivided by season
        if rec["division"] == "Proprium de Tempore" and prt is not None and prt > 300:
            season = infer_season(vol, rh, body_head)
            tempora[season].append(compact_page(rec))

    # Slice Ordinarium at exact Hour headings and append Seasonal Marian Antiphons #3 & #4 to Compline
    ordinarium = slice_ordinarium_pages(ordinarium_raw)

    # Fix cross-page hyphen 'et in Choro Monia-' (p. 30) + 'lium, semel' (p. 31) in Compline
    if len(ordinarium.get("Compline", [])) >= 2:
        p30_lines = ordinarium["Compline"][0]["lines"]
        p31_lines = ordinarium["Compline"][1]["lines"]
        if p30_lines and p31_lines and p30_lines[-1]["t"].endswith("Monia-") and p31_lines[0]["t"].startswith("lium,"):
            p30_lines[-1]["t"] = p30_lines[-1]["t"][:-6] + "Monialium,"
            p31_lines[0]["t"] = p31_lines[0]["t"][len("lium,"):].strip()

    # Append #3 Regina caeli (Pars Verna, p. 39, col b:04..34) & #4 Salve Regina (Pars Aestiva, p. 28, col a:09..26 + b:02..20)
    if marian_verna_p73:
        regina_lines = []
        in_regina = False
        for ln in marian_verna_p73["lines"]:
            if ln["c"] != "b":
                continue
            t = ln["t"].strip()
            if re.match(r"^2\.?\s*A\s+Completorio\s+Sábbati", t, re.I):
                in_regina = True
                t = re.sub(r"^2\.?\s*", "3. ", t)
            if in_regina:
                if re.match(r"^Absolúta\s+vero", t, re.I):
                    break
                is_rub = bool(re.match(r"^(?:3\.|sancti\s+usque|infra\s+Octavam|inclusive|Antiphona$|Orémus\.\s*Oratio$)", t, re.I))
                regina_lines.append({**ln, "r": is_rub, "t": t})
        if regina_lines:
            ordinarium["Compline"].append({
                **marian_verna_p73,
                "citation": "Pars Verna, p. 39 (Regina caeli)",
                "lines": regina_lines,
            })

    if marian_aestiva_p62:
        salve_lines = []
        in_salve_a = False
        in_salve_b = False
        for ln in marian_aestiva_p62["lines"]:
            t = ln["t"].strip()
            if ln["c"] == "a":
                if re.match(r"^A\s+I\s+Vesperis\s+Festi\s+sanctíssim", t, re.I):
                    in_salve_a = True
                    t = "4. " + t
                if in_salve_a:
                    if re.match(r"^Post\s+divinum", t, re.I):
                        in_salve_a = False
                        continue
                    is_rub = bool(re.match(r"^(?:4\.|Trinitátis\s+et\s+deinceps|Antiphona$)", t, re.I))
                    salve_lines.append({**ln, "r": is_rub, "t": t})
            elif ln["c"] == "b":
                if re.match(r"^(?:℣\.\s*)?Ora\s+pro\s+nobis,\s*sancta", t, re.I):
                    in_salve_b = True
                    if not t.startswith("℣."):
                        t = "℣. " + t
                if in_salve_b:
                    if re.match(r"^Absolúta\s+vero", t, re.I):
                        break
                    is_rub = bool(re.match(r"^Orémus\.\s*Oratio$", t, re.I))
                    salve_lines.append({**ln, "r": is_rub, "t": t})
        if salve_lines:
            ordinarium["Compline"].append({
                **marian_aestiva_p62,
                "citation": "Pars Aestiva, p. 28 (Salve Regina)",
                "lines": salve_lines,
            })

    for h_name, plist in ordinarium.items():
        (CORPUS_DIR / "Ordinarium" / f"{h_name}.json").write_text(
            json.dumps({"hour": h_name, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        # Synchronize clean Ordinarium into BOTH docs/data/hours/<Hour>/ordinary/ordinary-texts.json
        # AND hours/<Hour>/ordinary/ordinary-texts.{json,md} so zero stale pre-repair OCR remains anywhere
        if h_name != "Ante_Post":
            ord_pages_out = []
            md_lines = [f"# {h_name} — 1942 Breviarium Romanum Ordinarium (Cleaned Scan Extraction)", ""]
            for pg in plist:
                ord_pages_out.append({
                    "volume": pg["volume"],
                    "page": pg["pdf_page"],
                    "printed_page": pg.get("printed_page"),
                    "source": pg.get("source", "1942"),
                    "division": "Ordinary & Psalter",
                    "hour": h_name,
                    "running_head": pg.get("running_head", ""),
                    "items": [
                        {"k": "r" if ln.get("r") else "p", "col": ln.get("c", "a"), "line": ln.get("n", 0), "text": ln["t"]}
                        for ln in (pg.get("lines") or [])
                    ],
                })
                md_lines.append(f"## {pg.get('citation', 'Page ' + str(pg['pdf_page']))} (PDF p. {pg['pdf_page']})")
                md_lines.append("")
                for ln in pg.get("lines") or []:
                    md_lines.append(f"*{ln['t']}*" if ln.get("r") else ln["t"])
                md_lines.append("")
            for dst_root in (ROOT / "docs" / "data" / "hours", ROOT / "hours"):
                ord_dst = dst_root / h_name / "ordinary" / "ordinary-texts.json"
                ord_dst.parent.mkdir(parents=True, exist_ok=True)
                ord_dst.write_text(
                    json.dumps(ord_pages_out, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
            md_dst = ROOT / "hours" / h_name / "ordinary" / "ordinary-texts.md"
            md_dst.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Write Psalterium
    for wd, hours_dict in psalterium.items():
        (CORPUS_DIR / "Psalterium" / f"{wd}.json").write_text(
            json.dumps({"weekday": wd, "source": "1942", "hours": dict(hours_dict)}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Tempora
    for season, plist in tempora.items():
        (CORPUS_DIR / "Tempora" / f"{season}.json").write_text(
            json.dumps({"season": season, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Sancti by month (01..12)
    sancti_dates_total = 0
    for mm in sorted(sancti.keys()):
        dates_map = dict(sorted(sancti[mm].items()))
        sancti_dates_total += len(dates_map)
        (CORPUS_DIR / "Sancti" / f"{mm}.json").write_text(
            json.dumps({"month": mm, "source": "1942", "dates": dates_map}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Write Commune (and prune stale unreferenced files such as legacy Other.json)
    commune_dir = CORPUS_DIR / "Commune"
    written_commune = set()
    for cname, plist in commune.items():
        fname = f"{cname}.json"
        written_commune.add(fname)
        (commune_dir / fname).write_text(
            json.dumps({"commune": cname, "source": "1942", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
    for existing in commune_dir.glob("*.json"):
        if existing.name not in written_commune:
            existing.unlink()

    # Write Supplements
    for sname, plist in supplements.items():
        (CORPUS_DIR / "Supplements" / f"{sname}.json").write_text(
            json.dumps({"supplement": sname, "source": "supplement", "pages": plist}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    # Also rebuild ALL docs/data/hours/<Hour>/seasons/<division>/pages-*.json from the SAME cleaned compact_page() pipeline
    # so zero raw pre-repair OCR remains anywhere under docs/data/hours/!
    docs_hours_root = ROOT / "docs" / "data" / "hours"
    valid_hours = {"Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"}
    for old_f in docs_hours_root.glob("*/seasons/*/*.json"):
        old_f.unlink()
    season_buckets = collections.defaultdict(list)
    for rec in pages:
        cp = compact_page(rec)
        h = rec.get("hour") or "General"
        target_hour = h if h in valid_hours else "Matins"
        div_slug = re.sub(r"[^A-Za-z0-9]+", "_", rec.get("division") or "General").strip("_")
        season_buckets[(target_hour, div_slug)].append({
            "volume": cp["volume"],
            "page": cp["pdf_page"],
            "printed_page": cp.get("printed_page"),
            "source": cp.get("source", "1942"),
            "division": rec.get("division"),
            "hour": h,
            "running_head": cp.get("running_head", ""),
            "items": [
                {"k": "r" if ln.get("r") else "p", "col": ln.get("c", "a"), "line": ln.get("n", 0), "text": ln["t"]}
                for ln in (cp.get("lines") or [])
            ],
        })
    for (hour, div_slug), pg_list in season_buckets.items():
        out_dir = docs_hours_root / hour / "seasons" / div_slug
        out_dir.mkdir(parents=True, exist_ok=True)
        for si in range(0, len(pg_list), 250):
            shard = pg_list[si : si + 250]
            idx = si // 250 + 1
            (out_dir / f"pages-{idx:02d}.json").write_text(
                json.dumps(shard, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )

    index = {
        "edition": "Breviarium Romanum (1942)",
        "merge_stats": merge_stats,
        "ordinarium_pages": {k: len(v) for k, v in ordinarium.items()},
        "psalterium_pages": {k: sum(len(x) for x in v.values()) for k, v in psalterium.items()},
        "tempora_pages": {k: len(v) for k, v in tempora.items()},
        "sancti_dates_count": sancti_dates_total,
        "sancti_by_month": {k: len(v) for k, v in sorted(sancti.items())},
        "commune_pages": {k: len(v) for k, v in commune.items()},
        "supplements_pages": {k: len(v) for k, v in supplements.items()},
    }
    (CORPUS_DIR / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print("\n1942 Modular Corpus built -> corpus_1942/")
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    main()
