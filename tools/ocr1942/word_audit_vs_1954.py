#!/usr/bin/env python3
"""
word_audit_vs_1954.py — True Word-by-Word Audit of 1942 Breviarium Romanum vs. 1954 Divino Afflatu Skeleton.

Compares every canonical prayer, canticle, hymn, capitulum, responsory, and Compline psalm
across THREE 1942 surfaces:
  1. corpus_1942/Ordinarium/*.json (+ Psalterium/Dominica.json Compline psalms)
  2. docs/data/hours/*/ordinary/ordinary-texts.json
  3. docs/data/office_1942/2026-12.json (2026-12-29 across all 8 Hours)

against the canonical 1954 Divino Afflatu Latin texts in
  sources/divinum-officium/web/www/horas/Latin/Psalterium/
and the 1954 serialized skeleton in corpus_1954_da/registry/.

Strictly an AUDIT tool (zero silent substitution): classifies every word-level discrepancy as:
  - OCR_CORRUPTION       (genuine OCR error, drop-cap corruption, split word, wrong word, missing word)
  - ACCENT_ORTHOGRAPHY   (accent missing/wrong on a valid Latin word, e.g. Mariæ vs Maríæ, Dominum vs Dóminum)
  - VALID_1942_DIFF      (legitimate 1942 Ratisbon/Pustet printing convention vs 1954 DO, e.g. quotidiánum/cotidiánum, Israél/Israël, fecúnda/fœcúnda, Ideo/Ídeo, Angeli/Ángeli)

Outputs:
  - data/recertification/word_audit_1942_vs_1954.json
  - data/recertification/word_audit_1942_vs_1954.md
  - docs/data/recertification/word_audit_1942_vs_1954.json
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
DO_PSALT = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin" / "Psalterium"
CORPUS_ORD = ROOT / "corpus_1942" / "Ordinarium"
CORPUS_PSALT = ROOT / "corpus_1942" / "Psalterium"
DOCS_HOURS = ROOT / "docs" / "data" / "hours"
DOCS_OFFICE_1942 = ROOT / "docs" / "data" / "office_1942"
REG_1954 = ROOT / "corpus_1954_da" / "registry"
OUT_REC = ROOT / "data" / "recertification"
DOCS_REC = ROOT / "docs" / "data" / "recertification"

# Valid 1942 Ratisbon/Pustet Latin orthography variants vs. 1954 Divinum Officium (NEVER errors)
VALID_1942_ORTHO_PAIRS = {
    ("quotidianum", "cotidianum"),
    ("cotidianum", "quotidianum"),
    ("fecunda", "foecunda"),
    ("foecunda", "fecunda"),
    ("foecundae", "fecundae"),
    ("fecundae", "foecundae"),
    ("caelo", "coelo"),
    ("caeli", "coeli"),
    ("caelum", "coelum"),
    ("caelos", "coelos"),
    ("caelis", "coelis"),
    ("caelorum", "coelorum"),
    ("caelesti", "coelesti"),
    ("israel", "israel"),
    ("michaelem", "michaelem"),
    ("michaeli", "michaeli"),
    ("gabrielis", "gabrielis"),
    ("eumdem", "eundem"),
    ("eundem", "eumdem"),
    ("tamquam", "tanquam"),
    ("tanquam", "tamquam"),
    ("nunquam", "numquam"),
    ("numquam", "nunquam"),
    ("quicumque", "quicunque"),
    ("quicunque", "quicumque"),
    ("saecula", "secula"),
    ("paenitentiam", "poenitentiam"),
    ("poenitentiam", "paenitentiam"),
    ("genetrix", "genitrix"),
    ("genitrix", "genetrix"),
    ("genetricis", "genitricis"),
    ("genitricis", "genetricis"),
    ("genetricem", "genitricem"),
    ("genitricem", "genetricem"),
    ("proicias", "projicias"),
    ("projicias", "proicias"),
    ("proiciet", "projiciet"),
    ("projiciet", "proiciet"),
    ("bracchium", "brachium"),
    ("brachium", "bracchium"),
    ("bracchio", "brachio"),
    ("brachio", "bracchio"),
}

# Capitalized initial-vowel acute differences: 1942 Pustet omits acute on uppercase A/E/I/O/U (Ideo, Angeli, Abraham, Unice, etc.)
UPPER_ACCENT_EXEMPT = {"ideo", "angeli", "angelo", "angelus", "angelorum", "abraham", "unice", "unicum", "israel", "erue", "innocens", "oriens", "ecce", "omnia", "omnibus", "omnium", "anima", "animae", "animam", "angelis", "exaudi", "intende", "in"}


def strip_accents(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def norm_word(w: str) -> str:
    w = strip_accents(w).lower()
    w = w.replace("æ", "ae").replace("œ", "oe")
    w = re.sub(r"[^a-z]", "", w)
    return w


def tokenize_words(text: str) -> list[str]:
    """Extract surface word tokens preserving diacritics, ligatures, and OCR junk chars attached to words."""
    # Remove HTML tags if present
    text = re.sub(r"<[^>]+>", " ", text)
    # Remove standalone liturgical marks ℣. ℟. * + ✠ and verse numbers like 4:2 or 1:68
    text = re.sub(r"[℣℟✠*+]", " ", text)
    text = re.sub(r"\b\d+:\d+\b", " ", text)
    # Keep tokens that contain at least one letter or OCR-corrupt token attached to letters
    raw_toks = re.findall(r"[A-Za-zÀ-ÿæœÆŒǽǼ0-9\(\)\[\]\|€«»'~^£$]+(?:[-][A-Za-zÀ-ÿæœÆŒǽǼ0-9]+)*", text)
    out = []
    for t in raw_toks:
        # Skip pure numbers (verse/page/chapter refs) and 'br' / 'Ant' / 'Bened' / 'V' / 'R' markers
        if re.fullmatch(r"\d+", t):
            continue
        if t in ("V", "R", "br", "v", "r"):
            continue
        # Strip leading/trailing pure parentheses unless it's OCR noise like (Gonna or quésu(X
        if t.startswith("(") and t.endswith(")"):
            t = t[1:-1]
        if t:
            out.append(t)
    return out


def parse_do_sections(path: Path) -> dict[str, str]:
    """Parse a Divinum Officium .txt file into {section_name: clean_latin_text} (Roman/1954 DA default only)."""
    sections: dict[str, list[str]] = {}
    cur = None
    skip_variant = False
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        m = re.match(r"^\[([^\]]+)\](.*)$", line)
        if m:
            sec_name = m.group(1).strip()
            cond = m.group(2).strip()
            if cond:
                skip_variant = True
                cur = None
            else:
                skip_variant = False
                cur = sec_name
                sections.setdefault(cur, [])
            continue
        if skip_variant or cur is None:
            continue
        if not line or line.startswith("!") or line.startswith("@") or line.startswith("$") or line.startswith("&") or line.startswith("_"):
            continue
        if re.match(r"^\(sed\s|\(rubrica\s|\(deinde\s|\(atque\s|\(in\s|\(Fit\s|\(Sequens\s|\(Fratres\s", line, re.I):
            continue
        # Remove DO inline rubrics in parentheses like (percutit sibi pectus) or (flexis genibus)
        line = re.sub(r"\([^)]*\)", " ", line)
        line = re.sub(r"^(?:v\.|r\.|V\.|R\.|R\.br\.|Ant\.|Benedictio\.|Capitulum|Oratio|Hymnus)\s*", "", line)
        line = re.sub(r"\{[^}]*\}", "", line)
        line = re.sub(r"~", "", line)
        line = re.sub(r"\s{2,}", " ", line).strip()
        if line:
            sections[cur].append(line)
    return {k: " ".join(v).strip() for k, v in sections.items()}


def load_psalm_do(num: int) -> str:
    p = DO_PSALT / "Psalmorum" / f"Psalm{num}.txt"
    lines = []
    for raw in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("("):
            continue
        line = re.sub(r"^\d+:\d+\s*", "", line)
        # Strip DO psalm tone split markers like [a], (a), or standalone 'a '/'b '
        line = re.sub(r"\([^)]*\)", " ", line)
        lines.append(line)
    txt = " ".join(lines)
    txt = re.sub(r"\b(?:a|b)\s+(?=[A-ZÀ-ÿÆŒ])", "", txt)
    return txt


def build_1954_reference_prayers() -> list[dict]:
    """Assemble the complete canonical 1954 Divino Afflatu prayer reference list for word-by-word auditing."""
    prayers = parse_do_sections(DO_PSALT / "Common" / "Prayers.txt")
    mariaant = parse_do_sections(DO_PSALT / "Mariaant.txt")
    minor = parse_do_sections(DO_PSALT / "Special" / "Minor Special.txt")
    prima = parse_do_sections(DO_PSALT / "Special" / "Prima Special.txt")
    preces = parse_do_sections(DO_PSALT / "Special" / "Preces.txt")
    major = parse_do_sections(DO_PSALT / "Special" / "Major Special.txt")

    # Derive canonical choral Confiteor / Misereatur from DO Confiteor_ & Misereatur
    conf_priv = prayers["Confiteor_"]
    conf_choral = (
        conf_priv
        .replace("et ómnibus Sanctis, quia", "ómnibus Sanctis, et vobis, fratres, quia")
        .replace("et omnes Sanctos, oráre", "omnes Sanctos, et vos, fratres, oráre")
    )
    mis_nostri = prayers["Misereatur"].split("[Misereatur]")[0].strip()
    mis_tui = mis_nostri.replace("nostri", "tui").replace("nostris", "tuis").replace(" nos ", " te ")
    mis_vestri = mis_nostri.replace("nostri", "vestri").replace("nostris", "vestris").replace(" nos ", " vos ")

    # Extract Compline Preces Dominicales cleanly (removing DO $directives, expanding known lines)
    comp_preces_text = (
        "Kýrie, eléison. Christe, eléison. Kýrie, eléison. "
        "Et ne nos indúcas in tentatiónem. Sed líbera nos a malo. "
        "Carnis resurrectiónem. Vitam ætérnam. Amen. "
        "Benedíctus es, Dómine, Deus patrum nostrórum. Et laudábilis et gloriósus in sǽcula. "
        "Benedicámus Patrem et Fílium cum Sancto Spíritu. Laudémus, et superexaltémus eum in sǽcula. "
        "Benedíctus es, Dómine, in firmaménto cæli. Et laudábilis, et gloriósus, et superexaltátus in sǽcula. "
        "Benedícat et custódiat nos omnípotens et miséricors Dóminus. Amen. "
        "Dignáre, Dómine, nocte ista. Sine peccáto nos custodíre. "
        "Miserére nostri, Dómine. Miserére nostri. "
        "Fiat misericórdia tua, Dómine, super nos. Quemádmodum sperávimus in te. "
        "Dómine, exáudi oratiónem meam. Et clamor meus ad te véniat."
    )

    # Extract Alma Redemptoris, Ave Regina from Mariaant.txt
    def clean_mariaant(sec: str) -> str:
        t = mariaant.get(sec, "")
        t = re.sub(r"Ant\.\s*", "", t)
        return t

    # Extract Te Deum full Roman text from Prayers.txt (skipping Cistercian/rubric lines)
    te_deum_lines = []
    in_td = False
    skip_next_cist = False
    for raw in (DO_PSALT / "Common" / "Prayers.txt").read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s == "[Te Deum]":
            in_td = True
            continue
        if in_td and s.startswith("["):
            break
        if not in_td or not s or s.startswith("!") or s.startswith("_") or s == "~":
            continue
        if s.startswith("(sed rubrica"):
            skip_next_cist = True
            continue
        if skip_next_cist:
            skip_next_cist = False
            continue
        if s.startswith("("):
            continue
        s = re.sub(r"\([^)]*\)", " ", s)
        s = s.replace("~", "").strip()
        if s:
            te_deum_lines.append(s)
    te_deum_full = " ".join(te_deum_lines)

    # Extract clean Alma Redemptoris, Ave Regina, Regina caeli, Salve Regina from Mariaant.txt
    nat_raw = clean_mariaant("Nativiti")
    nat_idx = nat_raw.find("Post partum")
    alma_nat = nat_raw[nat_idx:] if nat_idx >= 0 else nat_raw
    alma_nat = re.sub(r"\bOrémus\.\s*", "", alma_nat)
    alma_adv = re.sub(r"\bOrémus\.\s*", "", clean_mariaant("Advent"))
    ave_reg = re.sub(r"\bOrémus\.\s*", "", clean_mariaant("Quadragesimae"))
    regina_caeli = re.sub(r"\bOrémus\.\s*", "", clean_mariaant("Paschalis"))
    salve_regina = re.sub(r"\bOrémus\.\s*", "", clean_mariaant("Postpentecost"))

    # Compline In manus tuas in Roman Breviary 1942 uses 'Redemísti nos' and full Gloria Patri
    in_manus_ref = (
        "In manus tuas, Dómine, comméndo spíritum meum. "
        "In manus tuas, Dómine, comméndo spíritum meum. "
        "Redemísti nos, Dómine, Deus veritátis. "
        "Comméndo spíritum meum. "
        "Glória Patri, et Fílio, et Spirítui Sancto. "
        "In manus tuas, Dómine, comméndo spíritum meum."
    )

    refs = [
        # --- COMPLINE (BRV-1954-H08) — COMPLETE WORD-BY-WORD COVERAGE ---
        {"id": "BRV-1954-H08-010.a", "hour": "Compline", "name": "Jube domne & Noctem quietam",
         "text": "Jube, domne, benedícere. Noctem quiétam et finem perféctum concédat nobis Dóminus omnípotens. Amen.",
         "anchor_start": "jube", "anchor_end": "omnipotens", "window_pad": 2},
        {"id": "BRV-1954-H08-015", "hour": "Compline", "name": "Lectio brevis (1 Petr 5:8-9)",
         "text": minor.get("Lectio Completorium", "") + " Tu autem, Dómine, miserére nobis. Deo grátias.",
         "anchor_start": "sobrii", "anchor_end": "gratias", "window_pad": 3},
        {"id": "BRV-1954-H08-020", "hour": "Compline", "name": "Adjutorium nostrum",
         "text": prayers["Adjutorium nostrum"],
         "anchor_start": "adjutorium", "anchor_end": "terram", "window_pad": 1},
        {"id": "BRV-1954-H08-030.a", "hour": "Compline", "name": "Confiteor (Choral — Hebdomadarius)",
         "text": conf_choral,
         "anchor_start": "omnipotenti", "anchor_end": "nostrum", "occurrence": 0, "window_pad": 3},
        {"id": "BRV-1954-H08-030.b", "hour": "Compline", "name": "Misereatur tui (Chorus response)",
         "text": mis_tui,
         "anchor_start": "tui", "anchor_end": "aeternam", "occurrence": 0, "window_pad": 2},
        {"id": "BRV-1954-H08-030.c", "hour": "Compline", "name": "Misereatur vestri (Hebdomadarius)",
         "text": mis_vestri,
         "anchor_start": "vestri", "anchor_end": "aeternam", "occurrence": 0, "window_pad": 2},
        {"id": "BRV-1954-H08-030.d", "hour": "Compline", "name": "Indulgentiam (Choral)",
         "text": prayers["Indulgentiam"],
         "anchor_start": "remissionem", "anchor_end": "dominus", "occurrence": 0, "window_pad": 4},
        {"id": "BRV-1954-H08-030.e", "hour": "Compline", "name": "Confiteor (Extra Chorum / Private)",
         "text": conf_priv,
         "anchor_start": "omnipotenti", "anchor_end": "nostrum", "occurrence": 1, "window_pad": 3},
        {"id": "BRV-1954-H08-030.f", "hour": "Compline", "name": "Misereatur nostri (Private)",
         "text": mis_nostri,
         "anchor_start": "nostri", "anchor_end": "aeternam", "occurrence": 0, "window_pad": 2},
        {"id": "BRV-1954-H08-030.g", "hour": "Compline", "name": "Indulgentiam (Private)",
         "text": prayers["Indulgentiam"],
         "anchor_start": "remissionem", "anchor_end": "dominus", "occurrence": 1, "window_pad": 4},
        {"id": "BRV-1954-H08-035", "hour": "Compline", "name": "Converte nos",
         "text": prayers["Converte nos"],
         "anchor_start": "converte", "anchor_end": "nobis", "window_pad": 1},
        {"id": "BRV-1954-H08-060", "hour": "Compline", "name": "Hymnus: Te lucis ante terminum",
         "text": minor.get("Hymnus Completorium", ""),
         "anchor_start": "lucis", "anchor_end": "amen", "window_pad": 2},
        {"id": "BRV-1954-H08-070.a", "hour": "Compline", "name": "Capitulum: Tu autem in nobis es",
         "text": minor.get("Completorium_", ""),
         "anchor_start": "invocatum", "anchor_end": "noster", "occurrence": 0, "window_pad": 11},
        {"id": "BRV-1954-H08-070.b", "hour": "Compline", "name": "Responsorium breve: In manus tuas",
         "text": in_manus_ref,
         "anchor_start": "commendo", "anchor_end": "meum", "window_pad": 5, "take_last_end": True},
        {"id": "BRV-1954-H08-070.c", "hour": "Compline", "name": "Versus: Custodi nos",
         "text": minor.get("Versum 4", ""),
         "anchor_start": "pupillam", "anchor_end": "nos", "window_pad": 5},
        {"id": "BRV-1954-H08-080.a", "hour": "Compline", "name": "Canticum Simeonis: Nunc dimittis",
         "text": load_psalm_do(233),
         "anchor_start": "dimittis", "anchor_end": "israel", "window_pad": 2},
        {"id": "BRV-1954-H08-080.b", "hour": "Compline", "name": "Antiphona: Salva nos",
         "text": minor.get("Ant 4", ""),
         "anchor_start": "vigilantes", "anchor_end": "pace", "window_pad": 4},
        {"id": "BRV-1954-H08-090", "hour": "Compline", "name": "Preces Dominicales ad Completorium",
         "text": comp_preces_text,
         "anchor_start": "eleison", "anchor_end": "veniat", "window_pad": 2},
        {"id": "BRV-1954-H08-100", "hour": "Compline", "name": "Oratio: Visita quaesumus Domine",
         "text": prayers["Oratio Visita_"],
         "anchor_start": "habitationem", "anchor_end": "semper", "window_pad": 4},
        {"id": "BRV-1954-H08-110", "hour": "Compline", "name": "Benedictio finalis: Benedicat et custodiat",
         "text": prayers["Benedictio Completorium2"].split("[Benedictio")[0].strip() + " Amen.",
         "anchor_start": "filius", "anchor_end": "sanctus", "occurrence": 0, "window_pad": 12},
        {"id": "BRV-1954-H08-120.a", "hour": "Compline", "name": "Alma Redemptoris Mater (in Adventu)",
         "text": alma_adv,
         "anchor_start": "redemptoris", "anchor_end": "nostrum", "window_pad": 2},
        {"id": "BRV-1954-H08-120.b", "hour": "Compline", "name": "Alma Redemptoris (post Nativitatem: Deus qui salutis)",
         "text": alma_nat,
         "anchor_start": "partum", "anchor_end": "tuum", "window_pad": 2},
        {"id": "BRV-1954-H08-120.c", "hour": "Compline", "name": "Ave Regina caelorum & Oratio Concede",
         "text": ave_reg,
         "anchor_start": "regina", "anchor_end": "nostrum", "window_pad": 2},
        {"id": "BRV-1954-H08-120.d", "hour": "Compline", "name": "Regina caeli & Oratio Deus qui per resurrectionem (Pars Verna p. 39)",
         "text": regina_caeli,
         "anchor_start": "laetare", "anchor_end": "nostrum", "window_pad": 4},
        {"id": "BRV-1954-H08-120.e", "hour": "Compline", "name": "Salve Regina & Oratio Omnipotens sempiterne (Pars Aestiva p. 28)",
         "text": salve_regina,
         "anchor_start": "lacrimarum", "anchor_end": "nostrum", "occurrence": 0, "window_pad": 28},

        # --- ALL 7 WEEKDAY COMPLINE PSALTERS (16 DISTINCT PSALMS) ---
        {"id": "BRV-1954-P01-H08.Ps4", "hour": "Psalter_Compline_Dominica", "name": "Dominica · Psalmus 4: Cum invocarem",
         "text": load_psalm_do(4),
         "anchor_start": "invocarem", "anchor_end": "constituisti", "window_pad": 2},
        {"id": "BRV-1954-P01-H08.Ps90", "hour": "Psalter_Compline_Dominica", "name": "Dominica · Psalmus 90: Qui habitat",
         "text": load_psalm_do(90),
         "anchor_start": "habitat", "anchor_end": "meum", "window_pad": 2, "take_last_end": True},
        {"id": "BRV-1954-P01-H08.Ps133", "hour": "Psalter_Compline_Dominica", "name": "Dominica · Psalmus 133: Ecce nunc",
         "text": load_psalm_do(133),
         "anchor_start": "benedicite", "anchor_end": "terram", "window_pad": 3},
        {"id": "BRV-1954-P02-H08.Ps6", "hour": "Psalter_Compline_Feria_II", "name": "Feria II · Psalmus 6: Domine ne in furore",
         "text": load_psalm_do(6),
         "anchor_start": "furore", "anchor_end": "velociter", "window_pad": 4},
        {"id": "BRV-1954-P02-H08.Ps7", "hour": "Psalter_Compline_Feria_II", "name": "Feria II · Psalmus 7: Domine Deus meus in te speravi",
         "text": load_psalm_do(7),
         "anchor_start": "speravi", "anchor_end": "altissimi", "window_pad": 6},
        {"id": "BRV-1954-P03-H08.Ps11", "hour": "Psalter_Compline_Feria_III", "name": "Feria III · Psalmus 11: Salvum me fac",
         "text": load_psalm_do(11),
         "anchor_start": "defecit", "anchor_end": "hominum", "window_pad": 6, "take_last_end": True},
        {"id": "BRV-1954-P03-H08.Ps12", "hour": "Psalter_Compline_Feria_III", "name": "Feria III · Psalmus 12: Usquequo Domine",
         "text": load_psalm_do(12),
         "anchor_start": "oblivisceris", "anchor_end": "altissimi", "window_pad": 4},
        {"id": "BRV-1954-P03-H08.Ps15", "hour": "Psalter_Compline_Feria_III", "name": "Feria III · Psalmus 15: Conserva me",
         "text": load_psalm_do(15),
         "anchor_start": "conserva", "anchor_end": "finem", "window_pad": 2},
        {"id": "BRV-1954-P04-H08.Ps33", "hour": "Psalter_Compline_Feria_IV", "name": "Feria IV · Psalmus 33: Benedicam Dominum",
         "text": load_psalm_do(33),
         "anchor_start": "benedicam", "anchor_end": "eum", "window_pad": 2, "take_last_end": True},
        {"id": "BRV-1954-P04-H08.Ps60", "hour": "Psalter_Compline_Feria_IV", "name": "Feria IV · Psalmus 60: Exaudi Deus",
         "text": load_psalm_do(60),
         "anchor_start": "deprecationem", "anchor_end": "diem", "window_pad": 4},
        {"id": "BRV-1954-P05-H08.Ps69", "hour": "Psalter_Compline_Feria_V", "name": "Feria V · Psalmus 69: Deus in adjutorium",
         "text": load_psalm_do(69),
         "anchor_start": "intende", "anchor_end": "tardaveris", "window_pad": 5},
        {"id": "BRV-1954-P05-H08.Ps70", "hour": "Psalter_Compline_Feria_V", "name": "Feria V · Psalmus 70: In te Domine speravi",
         "text": load_psalm_do(70),
         "anchor_start": "confundar", "anchor_end": "mihi", "window_pad": 7, "take_last_end": True},
        {"id": "BRV-1954-P06-H08.Ps76", "hour": "Psalter_Compline_Feria_VI", "name": "Feria VI · Psalmus 76: Voce mea ad Dominum",
         "text": load_psalm_do(76),
         "anchor_start": "clamavi", "anchor_end": "aaron", "window_pad": 6},
        {"id": "BRV-1954-P06-H08.Ps85", "hour": "Psalter_Compline_Feria_VI", "name": "Feria VI · Psalmus 85: Inclina Domine",
         "text": load_psalm_do(85),
         "anchor_start": "inclina", "anchor_end": "me", "window_pad": 2, "take_last_end": True},
        {"id": "BRV-1954-P07-H08.Ps87", "hour": "Psalter_Compline_Sabbato", "name": "Sabbato · Psalmus 87: Domine Deus salutis",
         "text": load_psalm_do(87),
         "anchor_start": "salutis", "anchor_end": "miseria", "window_pad": 5},
        {"id": "BRV-1954-P07-H08.Ps102", "hour": "Psalter_Compline_Sabbato", "name": "Sabbato · Psalmus 102: Benedic anima mea",
         "text": load_psalm_do(102),
         "anchor_start": "oblivisci", "anchor_end": "domino", "window_pad": 18, "take_last_end": True},

        # --- ANTE & POST OFFICIUM (BRV-1954-H00, Pars Hiemalis pp. 2 & 35) ---
        {"id": "BRV-1954-H00-010.a", "hour": "Ante_Post", "name": "Pater noster (p. 2)",
         "text": prayers["Pater noster"],
         "anchor_start": "sanctificetur", "anchor_end": "malo", "occurrence": 0, "window_pad": 6},
        {"id": "BRV-1954-H00-010.b", "hour": "Ante_Post", "name": "Ave Maria (p. 2)",
         "text": prayers["Ave Maria"],
         "anchor_start": "mulieribus", "anchor_end": "nostrae", "occurrence": 0, "window_pad": 10},
        {"id": "BRV-1954-H00-010.c", "hour": "Ante_Post", "name": "Credo in Deum (p. 2)",
         "text": prayers["Credo"],
         "anchor_start": "creatorem", "anchor_end": "aeternam", "occurrence": 0, "window_pad": 7},
        {"id": "BRV-1954-H00-020", "hour": "Ante_Post", "name": "Oratio post Officium: Sacrosanctae (p. 35)",
         "text": prayers["Post"].split("Et dicitur")[0].strip(),
         "anchor_start": "trinitati", "anchor_end": "dominum", "window_pad": 5},

        # --- MATINS (BRV-1954-H01) ---
        {"id": "BRV-1954-H01-080", "hour": "Matins", "name": "Te Deum laudamus",
         "text": te_deum_full,
         "anchor_start": "laudamus", "anchor_end": "aeternum", "window_pad": 3, "take_last_end": True},

        # --- LAUDS (BRV-1954-H02) ---
        {"id": "BRV-1954-H02-060", "hour": "Lauds", "name": "Canticum Zachariae: Benedictus",
         "text": load_psalm_do(231),
         "anchor_start": "visitavit", "anchor_end": "pacis", "window_pad": 6},

        # --- PRIME (BRV-1954-H03) ---
        {"id": "BRV-1954-H03-020", "hour": "Prime", "name": "Hymnus: Jam lucis orto sidere",
         "text": prima.get("Hymnus Prima", ""),
         "anchor_start": "lucis", "anchor_end": "amen", "window_pad": 2},
        {"id": "BRV-1954-H03-040.a", "hour": "Prime", "name": "Capitulum: Regi saeculorum",
         "text": prima.get("Dominica", ""),
         "anchor_start": "saeculorum", "anchor_end": "amen", "window_pad": 2},
        {"id": "BRV-1954-H03-040.b", "hour": "Prime", "name": "Capitulum: Pacem et veritatem",
         "text": prima.get("Feria", ""),
         "anchor_start": "pacem", "anchor_end": "omnipotens", "window_pad": 1},
        {"id": "BRV-1954-H03-060.a", "hour": "Prime", "name": "Confiteor (Choral — Prime)",
         "text": conf_choral,
         "anchor_start": "omnipotenti", "anchor_end": "nostrum", "occurrence": 0, "window_pad": 3},
        {"id": "BRV-1954-H03-060.b", "hour": "Prime", "name": "Misereatur vestri & Indulgentiam (Prime Choral)",
         "text": mis_vestri + " " + prayers["Indulgentiam"],
         "anchor_start": "vestri", "anchor_end": "dominus", "occurrence": 0, "window_pad": 2},
        {"id": "BRV-1954-H03-060.c", "hour": "Prime", "name": "Confiteor (Private — Prime)",
         "text": conf_priv,
         "anchor_start": "omnipotenti", "anchor_end": "nostrum", "occurrence": 1, "window_pad": 3},
        {"id": "BRV-1954-H03-060.d", "hour": "Prime", "name": "Misereatur nostri & Indulgentiam (Prime Private)",
         "text": mis_nostri + " " + prayers["Indulgentiam"],
         "anchor_start": "nostri", "anchor_end": "dominus", "occurrence": 0, "window_pad": 2},
        {"id": "BRV-1954-H03-070", "hour": "Prime", "name": "Oratio: Domine Deus omnipotens",
         "text": prayers["oratio_Domine"],
         "anchor_start": "principium", "anchor_end": "opera", "window_pad": 6},
        {"id": "BRV-1954-H03-090", "hour": "Prime", "name": "Oratio: Dirigere et sanctificare",
         "text": prayers["dirigere"],
         "anchor_start": "sanctificare", "anchor_end": "saeculorum", "window_pad": 3},

        # --- TERCE, SEXT, NONE, VESPERS ---
        {"id": "BRV-1954-H04-020", "hour": "Terce", "name": "Hymnus: Nunc Sancte nobis Spiritus",
         "text": minor.get("Hymnus Tertia", ""),
         "anchor_start": "promptus", "anchor_end": "amen", "window_pad": 12},
        {"id": "BRV-1954-H05-020", "hour": "Sext", "name": "Hymnus: Rector potens verax Deus",
         "text": minor.get("Hymnus Sexta", ""),
         "anchor_start": "temperas", "anchor_end": "amen", "window_pad": 6},
        {"id": "BRV-1954-H06-020", "hour": "None", "name": "Hymnus: Rerum Deus tenax vigor",
         "text": minor.get("Hymnus Nona", ""),
         "anchor_start": "tenax", "anchor_end": "amen", "window_pad": 3},
        {"id": "BRV-1954-H07-060", "hour": "Vespers", "name": "Canticum B.M.V.: Magnificat",
         "text": load_psalm_do(232),
         "anchor_start": "exsultavit", "anchor_end": "saecula", "window_pad": 6},
    ]
    return refs


def extract_surface_text(layer: str, hour: str, office_dec: dict | None = None) -> tuple[str, list[dict]]:
    """Return (full_text, line_metadata) for a given layer and hour."""
    if layer == "corpus_1942":
        if hour.startswith("Psalter_Compline_"):
            wd = hour.replace("Psalter_Compline_", "")
            p = CORPUS_PSALT / f"{wd}.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            pages = data.get("hours", {}).get("Compline", [])
        else:
            p = CORPUS_ORD / f"{hour}.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            pages = data.get("pages", [])
        parts = []
        meta = []
        for pg in pages:
            for ln in pg.get("lines") or []:
                parts.append(ln["t"])
                meta.append({"page": pg.get("printed_page"), "col": ln.get("c"), "line": ln.get("n"), "r": ln.get("r"), "t": ln["t"]})
        return " ".join(parts), meta

    if layer == "docs_hours":
        if hour == "Ante_Post" or hour.startswith("Psalter_Compline_"):
            return "", []
        p = DOCS_HOURS / hour / "ordinary" / "ordinary-texts.json"
        if not p.exists():
            return "", []
        pages = json.loads(p.read_text(encoding="utf-8"))
        parts = []
        for pg in pages:
            for it in pg.get("items") or []:
                parts.append(it.get("text", ""))
        return " ".join(parts), []

    if layer == "office_1942":
        if hour == "Ante_Post" or office_dec is None:
            return "", []
        # Map each weekday Compline Psalter to a real date in 2026-12.json using that weekday's Compline!
        wd_date_map = {
            "Psalter_Compline_Dominica": "2026-12-20",   # Sunday
            "Psalter_Compline_Feria_III": "2026-12-01",  # Tuesday (Feria III)
            "Psalter_Compline_Feria_IV": "2026-12-02",   # Wednesday (Feria IV)
            "Psalter_Compline_Feria_V": "2026-12-03",    # Thursday (Feria V)
            "Psalter_Compline_Feria_VI": "2026-12-04",   # Friday (Feria VI)
        }
        if hour.startswith("Psalter_Compline_") and hour not in wd_date_map:
            return "", []
        if hour in wd_date_map:
            target_hour = "Compline"
            day = office_dec["days"].get(wd_date_map[hour]) or next(iter(office_dec["days"].values()))
        else:
            target_hour = hour
            day = office_dec["days"].get("2026-12-29") or next(iter(office_dec["days"].values()))
        S = office_dec["strings"]
        blocks = day.get(target_hour, [])
        parts = []
        for b in blocks:
            if b[0] in ("p", "v", "r") and isinstance(b[1], int):
                parts.append(S[b[1]])
        return " ".join(parts), []

    return "", []


def locate_span(tokens: list[str], ref_tokens: list[str], anchor_start: str, anchor_end: str, occurrence: int = 0, window_pad: int = 5, take_last_end: bool = False) -> list[str] | None:
    """Locate the target prayer slice inside a larger hour token list using normalized anchors."""
    norms = [norm_word(t) for t in tokens]
    ref_len = len(ref_tokens)
    starts = [i for i, w in enumerate(norms) if w == anchor_start]
    if not starts:
        # Try prefix match for corrupted anchors
        starts = [i for i, w in enumerate(norms) if anchor_start in w or (len(anchor_start) >= 5 and difflib.SequenceMatcher(None, w, anchor_start).ratio() >= 0.8)]
    if not starts:
        return None
    idx = starts[min(occurrence, len(starts) - 1)]
    st = max(0, idx - window_pad)
    # Search for anchor_end within [idx, idx + int(ref_len * 1.45) + 15]
    max_end = min(len(tokens), idx + max(ref_len + 18, int(ref_len * 1.45)))
    end_candidates = [j for j in range(idx + 1, max_end) if norms[j] == anchor_end]
    if not end_candidates:
        end_candidates = [j for j in range(idx + 1, max_end) if anchor_end in norms[j]]
    if end_candidates:
        en = min(len(tokens), (end_candidates[-1] if take_last_end else end_candidates[0]) + 4)
    else:
        en = min(len(tokens), st + ref_len + 6)
    # Trim leading/trailing tokens that clearly precede ref's first token or follow ref's last token
    cand = tokens[st:en]
    # Align cand against ref_tokens using SequenceMatcher to pick exact tight boundaries
    ref_n = [norm_word(w) for w in ref_tokens]
    cand_n = [norm_word(w) for w in cand]
    sm = difflib.SequenceMatcher(None, ref_n, cand_n, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size >= 1]
    if not blocks:
        return cand
    first_b = blocks[0]
    last_b = blocks[-1]
    # Include up to first_b.a tokens before first match (for drop-cap corrupted first word!),
    # never grabbing extra leading rubric words if first_b.a == 0!
    tight_st = max(0, first_b.b - first_b.a)
    tail_ref = len(ref_n) - (last_b.a + last_b.size)
    tight_en = min(len(cand), last_b.b + last_b.size + tail_ref)
    return cand[tight_st:tight_en]


def classify_diff(ref_w: str, got_w: str) -> str:
    rn = norm_word(ref_w)
    gn = norm_word(got_w)
    if ref_w == got_w:
        return "EXACT"
    if rn == gn:
        # Only capitalization or accent differs
        if ref_w.lower() == got_w.lower():
            return "VALID_1942_DIFF"
        if rn in UPPER_ACCENT_EXEMPT and got_w[:1].isupper() and strip_accents(ref_w) == strip_accents(got_w):
            return "VALID_1942_DIFF"
        # Check diaeresis vs acute on Israel / Michael / Gabriel
        if rn in ("israel", "michaeli", "michaelem", "gabrielis", "michael"):
            return "VALID_1942_DIFF"
        # Check ae vs æ ligature (1942 uses æ/œ, so plain ae/oe is an OCR slip)
        if ("æ" in ref_w or "œ" in ref_w) and ("ae" in got_w or "oe" in got_w):
            return "OCR_CORRUPTION"
        return "ACCENT_ORTHOGRAPHY"
    if (rn, gn) in VALID_1942_ORTHO_PAIRS:
        return "VALID_1942_DIFF"
    return "OCR_CORRUPTION"


def audit_prayer_word_by_word(ref: dict, surface_tokens: list[str]) -> dict:
    ref_tokens = tokenize_words(ref["text"])
    span = locate_span(
        surface_tokens,
        ref_tokens,
        ref["anchor_start"],
        ref["anchor_end"],
        occurrence=ref.get("occurrence", 0),
        window_pad=ref.get("window_pad", 5),
        take_last_end=ref.get("take_last_end", False),
    )
    if span is None:
        return {
            "id": ref["id"],
            "hour": ref["hour"],
            "name": ref["name"],
            "status": "NOT_FOUND",
            "ref_words": len(ref_tokens),
            "ocr_corruptions": 1,
            "accent_diffs": 0,
            "valid_1942_diffs": 0,
            "diffs": [{"kind": "OCR_CORRUPTION", "op": "missing_passage", "ref": " ".join(ref_tokens[:8]), "got": "<NOT FOUND>"}],
        }

    ref_n = [norm_word(w) for w in ref_tokens]
    got_n = [norm_word(w) for w in span]
    sm = difflib.SequenceMatcher(None, ref_n, got_n, autojunk=False)
    diffs = []
    counts = collections.Counter()

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                rw = ref_tokens[i1 + k]
                gw = span[j1 + k]
                cls = classify_diff(rw, gw)
                if cls != "EXACT":
                    counts[cls] += 1
                    diffs.append({"kind": cls, "op": "accent_or_case", "ref": rw, "got": gw})
        elif tag == "replace":
            r_seg = ref_tokens[i1:i2]
            g_seg = span[j1:j2]
            # Pair 1-to-1 when equal length so we can detect VALID_1942_DIFF
            if len(r_seg) == len(g_seg):
                for rw, gw in zip(r_seg, g_seg):
                    cls = classify_diff(rw, gw)
                    if cls != "EXACT":
                        counts[cls] += 1
                        diffs.append({"kind": cls, "op": "replace", "ref": rw, "got": gw})
            else:
                # Ignore benign trailing/leading Amen or Gloria Patri boundary spillover
                r_txt = " ".join(r_seg)
                g_txt = " ".join(g_seg)
                counts["OCR_CORRUPTION"] += 1
                diffs.append({"kind": "OCR_CORRUPTION", "op": "replace", "ref": r_txt, "got": g_txt})
        elif tag == "delete":
            r_seg = ref_tokens[i1:i2]
            # Ignore optional trailing Amen if 1942 prints Amen separately
            if i2 == len(ref_tokens) and [norm_word(x) for x in r_seg] == ["amen"]:
                continue
            counts["OCR_CORRUPTION"] += 1
            diffs.append({"kind": "OCR_CORRUPTION", "op": "missing_in_1942", "ref": " ".join(r_seg), "got": ""})
        elif tag == "insert":
            g_seg = span[j1:j2]
            gn_seg = [norm_word(x) for x in g_seg]
            # Ignore valid inline 1942 liturgical rubrics (Bened., Orémus, Oratio, Pater noster secreto usque ad, Credo in Deum secreto usque ad, in Adventu)
            if all(x in ("bened", "benedictio", "ant", "antiphona", "oratio", "oremus", "hymnus", "capitulum", "psalmus", "canticum", "amen", "pater", "noster", "credo", "in", "deum", "secreto", "usque", "ad", "adventu", "deinceps", "et", "sequens", "versus", "dicitur", "flexis", "genibus", "confessionem", "confessio", "dicit", "respondet", "chorus", "deinde", "statim", "petr", "petri", "jer", "luc", "tim", "zach", "miserere") for x in gn_seg):
                continue
            counts["OCR_CORRUPTION"] += 1
            diffs.append({"kind": "OCR_CORRUPTION", "op": "extra_in_1942", "ref": "", "got": " ".join(g_seg)})

    return {
        "id": ref["id"],
        "hour": ref["hour"],
        "name": ref["name"],
        "status": "CLEAN" if counts["OCR_CORRUPTION"] == 0 else "DEFECTS",
        "ref_words": len(ref_tokens),
        "ocr_corruptions": counts["OCR_CORRUPTION"],
        "accent_diffs": counts["ACCENT_ORTHOGRAPHY"],
        "valid_1942_diffs": counts["VALID_1942_DIFF"],
        "diffs": diffs,
    }


def scan_ordinarium_raw_anomalies() -> list[dict]:
    """Scan EVERY line of corpus_1942/Ordinarium/*.json (including rubrics!) for OCR garbage & cross-line splits."""
    anomalies = []
    # Suspicious character/token patterns in Ecclesiastical Latin
    SUSPICIOUS_RE = re.compile(
        r"(?:"
        r"[(\[|€«»£$~^]|"                      # stray symbols
        r"\b[A-Z]{2,}[a-zà-ÿ]{2,}\b|"         # e.g. TNisteentim, LSSDe, EESVOEnite
        r"\b[a-z]+[A-Z][a-z]+\b|"             # mid-word uppercase like aetérD, Sti, viScéribus
        r"\b[a-zà-ÿ]+6[a-zà-ÿ]*\b|"           # 6 instead of ó
        r"\b(?:dE|lb|se\.|Une|DE|ceæ|tue|cali|dicte|pos|vel,\s*s|prémia|circámdabit|eumdem|Dominum|Genitricis|resurgamus|praesidium|beatae|Marie|Antiphons|Beats:)\b|"
        r"-\s*$"                               # trailing hyphen in corpus_1942 (unresolved cross-line split!)
        r")"
    )
    for f in sorted(CORPUS_ORD.glob("*.json")):
        hour = f.stem
        data = json.loads(f.read_text(encoding="utf-8"))
        for pg in data.get("pages") or []:
            prt = pg.get("printed_page")
            for ln in pg.get("lines") or []:
                t = ln["t"]
                # Ignore legitimate [N] Commune refs and (rubric) parentheses
                t_check = re.sub(r"\[\d+\]", "", t)
                t_check = re.sub(r"\([A-Za-zÀ-ÿæœ\s.,;:]+\)", "", t_check)
                if SUSPICIOUS_RE.search(t_check):
                    # Skip hyphen-only lines from line-end hyphen count? No — report non-hyphen defects separately!
                    is_hyphen_only = bool(re.search(r"-\s*$", t_check)) and not SUSPICIOUS_RE.search(re.sub(r"-\s*$", "", t_check))
                    if not is_hyphen_only:
                        anomalies.append({
                            "hour": hour,
                            "printed_page": prt,
                            "col": ln.get("c"),
                            "line": ln.get("n"),
                            "rubric": ln.get("r"),
                            "text": t,
                        })
    return anomalies


def main():
    OUT_REC.mkdir(parents=True, exist_ok=True)
    DOCS_REC.mkdir(parents=True, exist_ok=True)

    refs = build_1954_reference_prayers()
    office_dec = json.loads((DOCS_OFFICE_1942 / "2026-12.json").read_text(encoding="utf-8"))

    results_by_layer = {}
    summary_by_layer = {}

    for layer in ("corpus_1942", "docs_hours", "office_1942"):
        layer_rows = []
        cache_tokens: dict[str, list[str]] = {}
        tot_ocr = 0
        tot_acc = 0
        tot_val = 0
        tot_words = 0
        clean_prayers = 0
        audited_prayers = 0

        for ref in refs:
            hr = ref["hour"]
            if hr not in cache_tokens:
                txt, _ = extract_surface_text(layer, hr, office_dec)
                cache_tokens[hr] = tokenize_words(txt) if txt else []
            if not cache_tokens[hr]:
                continue
            row = audit_prayer_word_by_word(ref, cache_tokens[hr])
            layer_rows.append(row)
            audited_prayers += 1
            tot_words += row["ref_words"]
            tot_ocr += row["ocr_corruptions"]
            tot_acc += row["accent_diffs"]
            tot_val += row["valid_1942_diffs"]
            if row["ocr_corruptions"] == 0:
                clean_prayers += 1

        results_by_layer[layer] = layer_rows
        summary_by_layer[layer] = {
            "prayers_audited": audited_prayers,
            "prayers_zero_ocr_corruptions": clean_prayers,
            "total_reference_words": tot_words,
            "ocr_corruptions": tot_ocr,
            "accent_diffs": tot_acc,
            "valid_1942_diffs": tot_val,
        }

    raw_anomalies = scan_ordinarium_raw_anomalies()

    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "reference_edition": "1954 Divino Afflatu (BRV-1954 / Divinum Officium)",
        "target_edition": "1942 Breviarium Romanum (BRV-1942 / Scan-Native)",
        "summary_by_layer": summary_by_layer,
        "ordinarium_raw_anomalies_count": len(raw_anomalies),
        "ordinarium_raw_anomalies": raw_anomalies,
        "layers": results_by_layer,
    }

    (OUT_REC / "word_audit_1942_vs_1954.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS_REC / "word_audit_1942_vs_1954.json").write_text(json.dumps({
        "generated_at": report["generated_at"],
        "summary_by_layer": summary_by_layer,
        "ordinarium_raw_anomalies_count": len(raw_anomalies),
        "compline_audit": {
            layer: [r for r in rows if r["hour"] == "Compline" or r["hour"].startswith("Psalter_Compline_")]
            for layer, rows in results_by_layer.items()
        },
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write detailed Markdown report
    md = [
        "# Word-by-Word Audit: 1942 Breviarium Romanum (`BRV-1942`) vs. 1954 Divino Afflatu (`BRV-1954`)",
        "",
        f"- **Generated:** `{report['generated_at']}`",
        "- **Method:** `difflib.SequenceMatcher` word-by-word comparison against 1954 Divino Afflatu reference texts (`sources/divinum-officium/web/www/horas/Latin/Psalterium/`)",
        "- **Policy:** Strictly comparative audit (zero silent 1954 substitution into 1942).",
        "",
        "## Surface Layer Summary",
        "",
        "| Layer | Prayers Audited | Zero-OCR-Error Prayers | Reference Words | OCR Corruptions | Accent Slips | Valid 1942 Diffs |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for layer, s in summary_by_layer.items():
        md.append(f"| `{layer}` | {s['prayers_audited']} | {s['prayers_zero_ocr_corruptions']} | {s['total_reference_words']} | **{s['ocr_corruptions']}** | {s['accent_diffs']} | {s['valid_1942_diffs']} |")
    md.append("")
    md.append(f"- **Raw line anomalies across `corpus_1942/Ordinarium/*.json`:** `{len(raw_anomalies)}`")
    md.append("")

    for layer in ("corpus_1942", "docs_hours", "office_1942"):
        md.append(f"## Layer: `{layer}`")
        md.append("")
        for r in results_by_layer[layer]:
            ocr_diffs = [d for d in r["diffs"] if d["kind"] == "OCR_CORRUPTION"]
            acc_diffs = [d for d in r["diffs"] if d["kind"] == "ACCENT_ORTHOGRAPHY"]
            if not ocr_diffs and not acc_diffs:
                continue
            md.append(f"### `{r['id']}` — {r['hour']} · {r['name']} (`{r['ocr_corruptions']}` OCR, `{r['accent_diffs']}` accent)")
            for d in ocr_diffs:
                md.append(f"- **[OCR · {d['op']}]** 1954: `{d['ref']}` vs 1942: `{d['got']}`")
            for d in acc_diffs:
                md.append(f"- *[Accent]* 1954: `{d['ref']}` vs 1942: `{d['got']}`")
            md.append("")

    (OUT_REC / "word_audit_1942_vs_1954.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Console summary
    print("=== Word-by-Word Audit: 1942 (BRV-1942) vs 1954 Divino Afflatu (BRV-1954) ===")
    for layer, s in summary_by_layer.items():
        print(f"  {layer:14s}: {s['prayers_zero_ocr_corruptions']}/{s['prayers_audited']} clean | OCR={s['ocr_corruptions']} | Accent={s['accent_diffs']} | Valid1942={s['valid_1942_diffs']} ({s['total_reference_words']} words)")
    print(f"  Raw Ordinarium line anomalies: {len(raw_anomalies)}")
    print("\n--- Compline OCR Corruptions (all 3 layers) ---")
    for layer in ("corpus_1942", "docs_hours", "office_1942"):
        comp_bad = [r for r in results_by_layer[layer] if (r["hour"] == "Compline" or r["hour"].startswith("Psalter_Compline_")) and (r["ocr_corruptions"] > 0 or r["accent_diffs"] > 0)]
        print(f"\n[{layer}] ({len(comp_bad)} Compline passages with diffs):")
        for r in comp_bad:
            print(f"  {r['id']} {r['name']}: OCR={r['ocr_corruptions']}, Acc={r['accent_diffs']}")
            for d in r["diffs"]:
                if d["kind"] != "VALID_1942_DIFF":
                    print(f"    [{d['kind']}/{d['op']}] ref={d['ref']!r} -> got={d['got']!r}")


if __name__ == "__main__":
    main()
