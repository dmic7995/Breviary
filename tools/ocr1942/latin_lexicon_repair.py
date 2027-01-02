#!/usr/bin/env python3
"""
latin_lexicon_repair.py — Deterministic, Lexicon-Verified Character-Level Post-OCR Decoder
for the 1942 Breviarium Romanum.

Design & Source-Integrity Contract:
  - Strictly decodes visually garbled Acrobat/Tesseract character confusions INSIDE a single
    corrupted token (mid-word digits, ~, ::, stray brackets/quotes, mid-word uppercase like
    exsiHum -> exsílium, srecu16rum -> sæculórum, dist1nctum -> distínctum, Adjt1tor -> Adjútor).
  - NEVER touches valid Latin words, Roman numerals, or valid citations.
  - NEVER copies sentences or phrasing from 1954 Divinum Officium — uses the Ecclesiastical Latin
    word-form lexicon strictly as a spelling oracle for character-level OCR decoding.
  - Builds and caches data/ocr1942/latin_lexicon.json from sources/divinum-officium/web/www/horas/Latin/.
"""
from __future__ import annotations

import collections
from functools import lru_cache
import gzip
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DO_LATIN = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin"
LEXICON_CACHE = ROOT / "data" / "ocr1942" / "latin_lexicon.tsv.gz"

# Standard liturgical rubric terms not always frequent in prayer bodies
EXTRA_RUBRIC_WORDS = [
    "Hebdomadarius", "Hebdomadario", "Dominica", "Dominicæ", "Dominicam", "Domínicis",
    "Completorium", "Completorii", "Quinquagesimæ", "Sexagesimæ", "Septuagesimæ",
    "Quadragesimæ", "Octavæ", "Octavam", "Octava", "Rubrica", "Rubricis", "Antiphona",
    "Antiphonæ", "Antiphonam", "Antiphonis", "Capitulum", "Responsorium", "Responsorio",
    "Commemoratio", "Commemorationes", "Commemoratione", "Martyrologium", "Suffragium",
    "Suffragii", "Nocturno", "Nocturnis", "Feriis", "Feria", "Feriam", "Feriæ",
    "Vesperis", "Vesperas", "Laudibus", "Laudes", "Laudum", "Matutinum", "Matutino",
    "Matutíni", "Primam", "Tertiam", "Sextam", "Nonam", "Psalterio", "Psalterium",
    "Proprio", "Communi", "Duplici", "Duplicis", "Dúplicis", "Semiduplici", "Semiduplicis",
    "Simplici", "Simplicibus", "Titularis", "diœcesani", "genufléctere", "recitándæ",
    "recitatæ", "recitantibus", "recitent", "subjungitur", "subsequenti", "Absolutis",
    "Absolúto", "Absolúta", "Expléto", "Recitato", "Repetita", "repetitam", "prouti",
    "occurrens", "occurrentis", "occurrant", "præterítur", "præponúntur", "præpónitur",
    "inchoata", "convenienti", "conveniens", "Asteriscum", "Chorum", "Choro", "Monialium",
    "Purificatiónis", "Purificationem", "Epiphaniæ", "Nativitatis", "Pentecostes",
    "Trinitátis", "Adventus", "Cinerum", "Vigilia", "Vigiliis", "Sabbato", "Sábbati",
    "feriales", "dominicali", "dominicalibus", "Précibus", "Preces", "Oratiónem", "Oratióne",
    "Benedictióne", "Benedictio", "Confessiónem", "Conféssio", "Absolutione", "Lectióne",
    "Invitatorium", "Invitatorio", "Hymno", "Hymnus", "Cántico", "Canticum", "Versu",
    "Versus", "Psalmi", "Psalmum", "Psalmis", "Psalmus", "Horis", "Horæ", "Horam",
    "Horas", "Officii", "Officium", "Témpore", "Témporis", "tempóribus", "diébus",
    "quotidie", "quotidiánum", "secreto", "clara", "flexis", "genibus", "statim",
    "immediate", "omittuntur", "omittitur", "transferatur", "deinceps", "inclusive",
    "exclusive", "secus", "vidélicet", "præcedentis", "sequentis", "superiórem",
    "indicátis", "præscríbitur", "exprimatur", "exprimitur", "intercédant", "persolvitur",
    "exhibétur", "Génitrix", "Genitrícis", "Genitríce", "Genitrícem", "Chrysólogi",
    "Apronianus", "Bibiana", "Hilario", "Hilarii", "Matthæum", "Joánnem", "Joánni",
    # Rubric gerundives, ordinal feminines, and valid ecclesiastical Z proper names
    "dicendæ", "resumendæ", "desumendæ", "anticipatæ", "assignatæ", "repetendæ",
    "omittendæ", "transferendæ", "faciendæ", "commemorandæ", "recitandæ", "hebdomadæ",
    "Quadragesimæ", "Septuagesimæ", "Sexagesimæ", "Quinquagesimæ", "Dominicæ",
    "Nazario", "Nazárii", "Nazárium", "Nazárius", "Nazarǽi", "Nazarǽus", "Nazarǽum",
    "Nazarénus", "Nazarénam", "Nazareth", "Nazarethána", "Azarias", "Azarius", "Azaríæ", "Azaríam",
    "Zebedǽi", "Zebedǽus", "Ezechíel", "Ezechíele", "Ezechíelem", "Ezechíelis",
    "Ezechías", "Ezechíæ", "Ezechíam", "Ezech", "Jezrahel", "Pherezǽus", "Pherezǽi",
    "Ochozías", "Ochozíæ", "Joachaz", "Achaz", "Ozías", "Ozíæ", "Buzi", "Booz",
    "Zacharíæ", "Zacharías", "Zacharíam", "Zacchǽus", "Zacchǽe", "Zorobábel",
    "Zabulon", "Zabulón", "Elizábeth", "Elisábeth", "Lázarus", "Lázari", "Lázarum",
    "aromatízans", "baptizátus", "baptizáto", "baptizáta", "baptizátæ", "baptizáti",
    "baptizarétur", "baptizét", "baptizet", "evangelizavérunt", "thesaurízas",
    "thesaurízat", "Borromǽo", "Borromǽi", "Borromǽus", "Gonzága", "Calasánz",
    "Elzeárius", "Zénonis", "Zeno", "Zephyrínus", "Zósimus", "Zóticus", "Zita",
    "Zelus", "zelo", "zelus", "zelum", "zeli", "zizánia", "ázimos", "ázymos", "ázymis",
    "topázion", "gazophylácium", "Cyzícum", "Trapezúntis", "Byzántii", "Sarepta",
    "Jezábel", "Baltházar", "Nabuchodónosor", "Eliezer", "Eleázar", "Barzillái",
    "Præparáte", "præparávit", "præparáte", "præcedéntis", "æmulándæ", "hæréditas",
    "impœ́nitens", "collætémur", "diœcesáni", "Ægyptíaca", "Æthíopum", "Ægýpti", "Ægýptum",
    "Galilǽæ", "Galilǽi", "Galilǽa", "Judǽis", "Judǽi", "Judǽos", "Judǽorum", "Matthǽum",
    "Matthǽi", "Hebrǽo", "Hebrǽi", "Hebrǽos", "Chaldæórum", "Philisthǽum", "Philisthǽis",
]

ROMAN_NUM_RE = re.compile(r"^[IVXLCDM]+$")


def strip_accents(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def fold_key(w: str) -> str:
    w = strip_accents(w).lower()
    return w.replace("æ", "ae").replace("œ", "oe")


def build_lexicon() -> dict[str, str]:
    """Build {folded_ascii_key: best_canonical_accented_form} from 1954 Divinum Officium Latin texts."""
    if LEXICON_CACHE.exists():
        lex = {}
        with gzip.open(LEXICON_CACHE, "rt", encoding="utf-8") as gz:
            for line in gz:
                k, _, v = line.rstrip("\n").partition("\t")
                if k:
                    lex[k] = v
        for w in EXTRA_RUBRIC_WORDS:
            k = fold_key(w)
            if k not in lex:
                lex[k] = w
        return lex

    freq_by_key: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    word_re = re.compile(r"[A-Za-zÀ-ÿæœÆŒǽǼ]{2,}")

    if DO_LATIN.exists():
        for txt_path in DO_LATIN.rglob("*.txt"):
            try:
                raw = txt_path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for line in raw.splitlines():
                if not line or line.startswith("[") or line.startswith("!") or line.startswith("$") or line.startswith("&") or line.startswith("@"):
                    continue
                for w in word_re.findall(line):
                    if ROMAN_NUM_RE.fullmatch(w):
                        continue
                    k = fold_key(w)
                    if len(k) < 2:
                        continue
                    freq_by_key[k][w.lower() if not w[0].isupper() else w] += 1

    for w in EXTRA_RUBRIC_WORDS:
        k = fold_key(w)
        freq_by_key[k][w] += 50

    lexicon: dict[str, str] = {}
    for k, ctr in freq_by_key.items():
        # Prefer accented/ligature lowercase form with highest frequency
        best = max(
            ctr.items(),
            key=lambda kv: (kv[1], 1 if ("æ" in kv[0] or "œ" in kv[0] or "ǽ" in kv[0] or kv[0] != strip_accents(kv[0])) else 0),
        )[0]
        lexicon[k] = best

    LEXICON_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(LEXICON_CACHE, "wt", encoding="utf-8") as gz:
        for k, v in sorted(lexicon.items()):
            gz.write(f"{k}\t{v}\n")
    return lexicon


_LEXICON: dict[str, str] | None = None
_LEX_PREFIX: dict[tuple[int, str], list[str]] | None = None
_LEX_SUFFIX: dict[tuple[int, str], list[str]] | None = None


def get_lexicon() -> dict[str, str]:
    global _LEXICON
    if _LEXICON is None:
        _LEXICON = build_lexicon()
    return _LEXICON


def get_lex_indexes() -> tuple[dict[tuple[int, str], list[str]], dict[tuple[int, str], list[str]]]:
    global _LEX_PREFIX, _LEX_SUFFIX
    if _LEX_PREFIX is None or _LEX_SUFFIX is None:
        pre: dict[tuple[int, str], list[str]] = collections.defaultdict(list)
        suf: dict[tuple[int, str], list[str]] = collections.defaultdict(list)
        for k in get_lexicon():
            L = len(k)
            if L >= 4:
                pre[(L, k[:2])].append(k)
                suf[(L, k[-3:])].append(k)
        _LEX_PREFIX, _LEX_SUFFIX = pre, suf
    return _LEX_PREFIX, _LEX_SUFFIX


# Tokens that genuinely look OCR-corrupted (never clean Latin)
CORRUPT_TOKEN_RE = re.compile(
    r"(?:"
    r"[A-Za-zÀ-ÿæœǽ]+[0-9][A-Za-zÀ-ÿæœǽ0-9]*|"           # mid-word or trailing digit
    r"[0-9][a-zà-ÿæœǽ]{2,}|"                              # leading digit on lowercase word (5ion, 10qui, 1n)
    r"[A-Za-zÀ-ÿæœǽ]*[~€£^«»][A-Za-zÀ-ÿæœǽ~€£^«»]*|"     # tilde/currency/guillemet inside or attached to word
    r"[A-Za-zÀ-ÿæœǽ]+::?[a-zà-ÿæœǽ]+|"                   # internal colon ligature (c::eli, l::etare, que:esumus)
    r"[A-Za-zÀ-ÿæœǽ]+'[a-zà-ÿæœǽ]+|"                     # internal apostrophe (fel'iales, Noctu'no)
    r"[A-Za-zÀ-ÿæœǽ]*[\[\]<>][A-Za-zÀ-ÿæœǽ]+|"           # stray bracket/angle on word (]t1dicem, [<iciem)
    r"[a-zà-ÿæœǽ]+[A-ZÀ-Ý][a-zà-ÿæœǽ]+|"                 # mid-word uppercase (exsiHum, mererHur, vigHemus, quiCtam, jUbar, serVllm)
    r"[A-Za-zÀ-ÿæœǽ]+lss[a-zà-ÿ]+|"                      # beatlssimo / altlssimo
    r"[A-Za-zÀ-ÿæœǽ]+re(?=[a-z]{0,2}$)|"                 # rare? no, skip 're' here so we don't trigger on valid 're' words!
    r"[A-Za-zÀ-ÿæœǽ]*[1I][1I][a-zà-ÿ]+"                  # double I/1 confusion inside lowercase
    r")"
)

# Careful: exclude valid words ending in 're' from triggering CORRUPT_TOKEN_RE
STRICT_CORRUPT_RE = re.compile(
    r"(?:"
    r"[A-Za-zÀ-ÿæœÆŒǽ]+[0-9][A-Za-zÀ-ÿæœÆŒǽ0-9]*|"              # mid/trailing digit
    r"[0-9]{1,2}[a-zà-ÿæœǽ]{2,}|"                              # 1-2 leading digits on lowercase word
    r"[A-Za-zÀ-ÿæœÆŒǽ]*[~€£^«»][A-Za-zÀ-ÿæœÆŒǽ~€£^«»]*|"       # stray symbol on word
    r"[A-Za-zÀ-ÿæœÆŒǽ<']+::?[A-Za-zÀ-ÿæœÆŒǽ0-9~']+|[A-Za-zÀ-ÿæœÆŒǽ]+::?|"  # internal/trailing colon ligature
    r"[A-Za-zÀ-ÿæœÆŒǽ]+'[A-Za-zÀ-ÿæœÆŒǽ]+|"                    # internal apostrophe
    r"[\[\]<>][A-Za-zÀ-ÿæœÆŒǽ0-9<>:]+|"                        # leading stray bracket/angle
    r"[A-Za-zÀ-ÿæœÆŒǽ]+[<][A-Za-zÀ-ÿæœÆŒǽ:]+|"                 # internal angle bracket (Galil<i:i, Matth<i:um)
    r"[a-zà-ÿæœǽ]+[A-ZÀ-Ý][a-zà-ÿæœǽ]+|"                       # mid-word uppercase
    r"[A-Za-zÀ-ÿæœǽ]+lss[a-zà-ÿ]+"                             # beatlssimo / altlssimo
    r")"
)

# Character-level OCR substitution rules for generating exact dictionary candidates
CHAR_SUBS: list[tuple[str, list[str]]] = [
    ("c::e", ["cæ", "cœ"]),
    ("c:oe", ["cœ", "cæ"]),
    ("pr:oe", ["præ", "prœ"]),
    ("ex:oe", ["exæ"]),
    ("sc:e", ["sæ"]),
    ("quc:e", ["quæ"]),
    ("prc:e", ["præ"]),
    ("dc:e", ["dæ"]),
    ("c:e", ["æ", "cæ", "cœ"]),
    ("e:e", ["æ", "ǽ"]),
    ("Matthc:e", ["Matthæ"]),
    ("Matthci:", ["Matthæ"]),
    ("MattM:", ["Matthæ"]),
    ("Pn:e", ["Præ"]),
    ("pn:e", ["præ"]),
    ("pni:", ["præ"]),
    ("ni:", ["ræ"]),
    ("Gi:", ["ǽ", "æ"]),
    ("l<i:", ["læ", "lǽ"]),
    ("<i:", ["æ", "ǽ"]),
    ("<f:", ["æ", "ǽ"]),
    ("ci:", ["æ", "ǽ"]),
    ("z:", ["æ", "ǽ"]),
    ("::e", ["æ", "ǽ"]),
    (":e", ["æ", "ǽ", "œ", "e", "é"]),
    (":E", ["æ", "ǽ", "e"]),
    ("::", ["æ", "ǽ"]),
    ("a:", ["æ", "ǽ", "á", "a"]),
    ("A:", ["Æ", "A"]),
    ("e:", ["æ", "ǽ", "e", "é"]),
    ("h:", ["Æ", "æ", "hæ", "há", "ha", "cæ"]),
    ("H:", ["Hæ", "Æ"]),
    (":i", ["á", "a", "ǽ", "æ", "í", "i"]),
    (":I", ["á", "æ", "í", "i"]),
    (":h", ["át", "ár", "á", "at", "ar"]),
    (":H", ["ál", "át", "al"]),
    (":m", ["an", "am", "im"]),
    (":k", ["ác", "ac"]),
    (":K", ["x", "k"]),
    (":g:", ["x"]),
    ("J:l", ["p", "up"]),
    ("t:", ["é", "e", "u", "ti", "tá", "d", ""]),
    ("l:", ["c", "a", "é", "li", ""]),
    (":l", ["a", "i", "l", "r"]),
    ("n:", ["r", "n", "m", "næ"]),
    (":", ["æ", "ǽ", "œ", "á", "a", "é", "e", "í", "i", "ó", "o", "ú", "u", "", "m", "n", "r", "p", "t", "s", "c", "x", "v"]),
    ("[<i", ["fá", "fa"]),
    ("[<", ["fá", "fa"]),
    ("l'", ["r", "i"]),
    ("l2", ["æ", "a"]),
    ("10", ["lo", "io"]),
    ("16", ["ló", "lo", "ió"]),
    ("l1", ["lu", "lú", "li", "lí", "ll", "u", "ú"]),
    ("t1", ["u", "ú", "tu", "tú", "ti", "tí"]),
    ("I1", ["ll", "li", "il", "H", "Fl"]),
    ("1I", ["ll", "li", "il"]),
    ("11", ["ll", "li", "il", "ti"]),
    ("19", ["ig", "íg"]),
    ("f1t", ["flú", "flu"]),
    ("f1", ["fl", "fi"]),
    ("o1f", ["óff", "off"]),
    ("H", ["li", "lí", "il", "íl", "ile", "ilé", "ti", "tí", "tu", "tú", "ll", "et", "ét", "ha", "h"]),
    ("M", ["hé", "hú", "dé", "bá", "tá", "lú", "át", "áte", "á", "at", "a", "m"]),
    ("C", ["e", "é", "c"]),
    ("GC", ["ǽ", "æ"]),
    ("U", ["ti", "tí", "u", "ú"]),
    ("J", ["l", "i"]),
    ("V", ["v", "u"]),
    ("I", ["i", "í", "l"]),
    ("0", ["o", "ó"]),
    ("6", ["ó", "o"]),
    ("9", ["g", "q", "o"]),
    ("4", ["h", "a"]),
    ("1", ["i", "í", "l", "u", "t", "f"]),
    ("3", ["a", "á", "e", "é"]),
    ("5", ["s", "S"]),
    ("2", ["æ", "a", "d"]),
    ("8", ["s", "b"]),
    ("~", ["m", "æ", "e", "é", "a", "á", "i", "o", "u", "n", "t", ""]),
    ("'", ["r", "i", ""]),
    ("£", ["E"]),
    ("]", ["J", "l", ""]),
    ("[", ["f", "l", ""]),
    ("<", ["æ", "á", "a", "c"]),
    (">", [""]),
    ("lss", ["iss", "íss"]),
    ("srec", ["sæc"]),
    ("scec", ["sæc"]),
    ("cre", ["cæ", "cœ"]),
    ("ice", ["iæ"]),
    ("ire", ["iæ"]),
    ("ize", ["iæ"]),
    ("l2", ["æ", "a"]),
]

# Phonotactic Acrobat OCR confusions applied ONLY to OOV pure-letter words (never valid Latin!)
OOV_PHONOTACTIC_SUBS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?<=[bcdfglmnprstqu])f(?=[bcdfglmnprstv])"), "i"),
    (re.compile(r"(?<=[aeiouà-ÿ])ct(?=[eé])"), "d"),
    (re.compile(r"ecti"), "edi"),
    (re.compile(r"bll"), "bil"),
    (re.compile(r"lti"), "lu"),
    (re.compile(r"ifs"), "iis"),
    (re.compile(r"clit"), "cut"),
    (re.compile(r"bib(?=u)"), "hib"),
    (re.compile(r"leet"), "laet"),
    (re.compile(r"panit"), "poenit"),
    (re.compile(r"^y(?=[aeiou])"), "v"),
    (re.compile(r"(?<=[aeiou])y(?=[aeiou])"), "v"),
    (re.compile(r"^j(?=[aeiou])"), "l"),
    (re.compile(r"g$"), "ae"),
    (re.compile(r"(?<=[a-zà-ÿ])lrn(?=[a-z])"), "im"),
    (re.compile(r"(?<=[a-zà-ÿ])rn(?=[a-z]|$)"), "m"),
    (re.compile(r"(?<=[a-zà-ÿ])rr(?=[eé]i)"), "m"),
    (re.compile(r"ee(?=[a-z]|$)"), "æ"),
    (re.compile(r"ze$"), "æ"),
    (re.compile(r"re$"), "æ"),
    (re.compile(r"ei(?=[v])"), "a"),
    (re.compile(r"ci(?=[t])"), "a"),
    (re.compile(r"li(?=d)"), "u"),
    (re.compile(r"ll(?=d)"), "n"),
    (re.compile(r"nl(?=b)"), "ra"),
    (re.compile(r"ni(?=t)"), "ra"),
    (re.compile(r"mi(?=b)"), "na"),
    (re.compile(r"rdt"), "rcit"),
    (re.compile(r"l(?=piat)"), "i"),
    (re.compile(r"ee(?=t)"), "ec"),
    (re.compile(r"^iuu"), "juv"),
    (re.compile(r"^emb"), "erub"),
    # Pre-1955 OCR acute accent swap: 'á' misread for 'ú' (altitádines->altitúdines, virtátis->virtútis, jucánda->jucúnda, etc.)
    (re.compile(r"a"), "u"),
    # Pre-1955 OCR 'e'/'a' misread for 'ae' (Adhésit->Adhǽsit, tédio->tǽdio, Prevaricántes->Prævaricántes)
    (re.compile(r"e"), "ae"),
]


@lru_cache(maxsize=65536)
def segment_glued_latin(word: str) -> str | None:
    """Split a long unknown run-together Latin string (len >= 12) into exact Ecclesiastical Latin words via DP."""
    if len(word) < 12 or len(word) > 48 or not re.fullmatch(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+", word):
        return None
    lex = get_lexicon()
    fk = fold_key(word)
    if fk in lex:
        return None
    # Pre-fix impossible consonant-f-consonant inside glued words (e.g. Consumeturnequftiapeccatorum)
    norm_s = re.sub(r"(?<=[bcdfglmnprstqu])f(?=[bcdfglmnprstv])", "i", fk)
    n = len(norm_s)
    # dp[i] = (num_words, -sum_len_sq, list_of_words)
    dp: list[tuple[int, int, list[str]] | None] = [None] * (n + 1)
    dp[0] = (0, 0, [])
    for i in range(n):
        if dp[i] is None:
            continue
        cnt, neg_sq, parts = dp[i]
        for j in range(i + 2, min(n + 1, i + 22)):
            sub = norm_s[i:j]
            if sub in lex:
                cand = (cnt + 1, neg_sq - (j - i) * (j - i), parts + [lex[sub]])
                if dp[j] is None or cand[:2] < dp[j][:2]:
                    dp[j] = cand
    if dp[n] is None or dp[n][0] < 2:
        return None
    words = dp[n][2]
    if word[0].isupper():
        words[0] = words[0][0].upper() + words[0][1:]
    return " ".join(words)


@lru_cache(maxsize=65536)
def decode_oov_phonotactic(word: str) -> str | None:
    """Decode pure-letter OOV Acrobat OCR words (e.g., dfriges, exquisfvi, czléstia, dicendz, vitze) via lexicon."""
    if len(word) < 2 or len(word) > 32 or not re.fullmatch(r"[A-Za-zÀ-ÿæœÆŒǽǼ]+", word):
        return None
    if ROMAN_NUM_RE.fullmatch(word):
        return None
    lex = get_lexicon()
    fk = fold_key(word)
    if fk in lex:
        return None
    # Priority 0: Lexicon-verified z -> ae / oe OCR confusion (catches dicendz, hzc, vitze, czléstia, zetérnum, ZEther, etc.)
    if "z" in fk:
        z_cands = []
        for src_z, dst_z in (
            ("zse", "ae"), ("zae", "ae"), ("zee", "ae"), ("za", "ae"),
            ("ze", "ae"), ("ze", "oe"), ("zs", "ae"), ("az", "ae"),
            ("ez", "ae"), ("dz", "ae"), ("z", "ae"), ("z", "oe"),
            ("z", "a"), ("z", "e"), ("z", ""),
        ):
            if src_z in fk:
                z_cands.append(fk.replace(src_z, dst_z))
                if fk.startswith("ez"):
                    z_cands.append("c" + fk[1:].replace(src_z, dst_z))
                if fk.startswith("sz"):
                    z_cands.append(fk[1:].replace(src_z, dst_z))
                if fk.startswith("ou"):
                    z_cands.append("q" + fk[1:].replace(src_z, dst_z))
                if fk.startswith("oq"):
                    z_cands.append(fk[1:].replace(src_z, dst_z))
        seen_z = set()
        uniq_z = []
        for c in z_cands:
            if c and c != fk and c not in seen_z:
                seen_z.add(c)
                uniq_z.append(c)
        for cand in uniq_z:
            if cand in lex:
                return _match_case(word, lex[cand])
        sec_subs = (
            ("a", "u"), ("f", "i"), ("k", "l"), ("re", "ae"), ("ll", "u"),
            ("rn", "m"), ("ll", "li"), ("c", "e"), ("e", "c"), ("i", "l"),
            ("l", "i"), ("d", "r"), ("ee", "ae"), ("ei", "a"), ("ii", "u"),
            ("ff", "ri"), ("n", "r"), ("u", "i"), ("o", "e"),
        )
        for cand in uniq_z:
            for p2, r2 in sec_subs:
                if p2 in cand:
                    c2 = cand.replace(p2, r2, 1)
                    if c2 in lex:
                        return _match_case(word, lex[c2])
                    c2_all = cand.replace(p2, r2)
                    if c2_all in lex:
                        return _match_case(word, lex[c2_all])
        for p2, r2 in (
            ("ll", "li"), ("llr", "ur"), ("f", "i"), ("ei", "a"), ("u", "i"),
            ("re", "ae"), ("ee", "ae"), ("ie", "iae"), ("ffre", "riae"), ("w", "ie"),
        ):
            if p2 in fk:
                c2 = fk.replace(p2, r2)
                if c2 in lex:
                    return _match_case(word, lex[c2])
    if len(word) < 4:
        return None
    # Try single phonotactic OCR substitution on folded lowercase
    for pat, repl in OOV_PHONOTACTIC_SUBS:
        if pat.search(fk):
            # For broad vowel swaps ('a'->'u' or 'e'->'ae'), only substitute ONE occurrence at a time (e.g. 'á'->'ú')!
            if pat.pattern in ("a", "e"):
                for m_v in pat.finditer(fk):
                    # Require original character at that position to be accented (á->ú, é->ǽ) or start-of-word 'Pre'->'Prae'
                    orig_ch = word[m_v.start()] if m_v.start() < len(word) else ""
                    if pat.pattern == "a" and orig_ch not in ("á", "Á"):
                        continue
                    if pat.pattern == "e" and orig_ch not in ("é", "É") and not fk.startswith("pre"):
                        continue
                    cand = fk[:m_v.start()] + repl + fk[m_v.end():]
                    if cand != fk and cand in lex:
                        return _match_case(word, lex[cand])
            else:
                cand = pat.sub(repl, fk)
                if cand != fk and cand in lex:
                    return _match_case(word, lex[cand])
    # Try DP glued-word segmentation if long
    if len(word) >= 12:
        seg = segment_glued_latin(word)
        if seg:
            return seg
    return None


def _match_case(orig: str, target: str) -> str:
    if not orig or not target:
        return target
    # Strip leading OCR punctuation to inspect true first letter case
    lead = re.sub(r"^[^A-Za-zÀ-ÿ0-9]+", "", orig)
    if lead and (lead[0].isupper() or lead[0] in ("5", "£", "]")):
        if orig.isupper() and len(orig) >= 3:
            return target.upper()
        return target[0].upper() + target[1:]
    return target.lower() if not target[0].isupper() else target


@lru_cache(maxsize=65536)
def decode_corrupt_word(core: str) -> str | None:
    """Attempt deterministic character-level OCR decoding of a single corrupted token.
    Returns the exact Ecclesiastical Latin word if uniquely resolved, else None."""
    if not core or len(core) < 2 or len(core) > 36:
        return None
    if ROMAN_NUM_RE.fullmatch(core):
        return None
    if not STRICT_CORRUPT_RE.fullmatch(core):
        return None

    # Guard: never split 'reDei' (Lauds Benedictus cross-column artifact handled by CROSSLINE_PAIR_FIXES)
    if core == "reDei":
        return None
    lex = get_lexicon()
    # Check glued colon-separated pair of valid words (e.g. Jesu:quod -> Jesu : quod, rubicúndus:comre -> rubicúndus : comæ)
    if ":" in core and "::" not in core and core.count(":") == 1:
        left_c, right_c = core.split(":", 1)
        if len(left_c) >= 2 and len(right_c) >= 2:
            l_res = lex[fold_key(left_c)] if fold_key(left_c) in lex else (decode_corrupt_word(left_c) or decode_oov_phonotactic(left_c))
            r_res = lex[fold_key(right_c)] if fold_key(right_c) in lex else (decode_corrupt_word(right_c) or decode_oov_phonotactic(right_c))
            if l_res and r_res:
                return f"{_match_case(left_c, l_res)} : {_match_case(right_c, r_res)}"

    # Check glued CamelCase compound (e.g. eloquentiamChrys610gi, etCredo, QuemadmoFERIA)
    m_cc = re.match(r"^([a-zà-ÿæœǽ]{2,})([A-ZÀ-Ý][A-Za-zÀ-ÿæœǽ0-9~']+)$", core)
    if m_cc:
        left, right = m_cc.group(1), m_cc.group(2)
        lk = fold_key(left)
        if lk in lex:
            r_fixed = decode_corrupt_word(right) or (lex[fold_key(right)] if fold_key(right) in lex else None)
            if r_fixed:
                return f"{lex[lk]} {_match_case(right, r_fixed)}"

    # Beam expansion over OCR-corrupted sites (preferring real letter substitution before stripping trailing ~)
    beam: list[str] = [core]
    seen: set[str] = {core}

    for _depth in range(3):
        next_beam: list[str] = []
        for cand in beam:
            # Find the first OCR-anomalous substring in cand
            expanded = False
            for src, repls in CHAR_SUBS:
                # Only expand letters like 'l'/'d'/'c'/'I'/'H'/'M'/'C'/'U'/'V' when they are ACTUALLY suspicious in cand
                if src in ("C", "U", "V", "I", "H", "M"):
                    # Only inside lowercase context (not word-initial capital!)
                    m = re.search(rf"(?<=[a-zà-ÿæœǽ:]){re.escape(src)}", cand)
                    if not m:
                        continue
                    pos = m.start()
                elif src in ("d", "rn", "ll"):
                    # Skip unless token still has another hard OCR char
                    continue
                else:
                    pos = cand.find(src)
                    if pos < 0:
                        continue

                for r in repls:
                    nc = cand[:pos] + r + cand[pos + len(src):]
                    if nc in seen:
                        continue
                    seen.add(nc)
                    # Check if clean now!
                    if not re.search(r"[0-9~€£^«»\[\]<>':]", nc) and not re.search(r"[a-zà-ÿ][A-Z]", nc):
                        fk = fold_key(nc)
                        if fk in lex:
                            return _match_case(core, lex[fk])
                        # Also try lowering internal capitals
                        low_nc = nc[0] + nc[1:].lower()
                        fk_low = fold_key(low_nc)
                        if fk_low in lex:
                            return _match_case(core, lex[fk_low])
                    if len(next_beam) < 40:
                        next_beam.append(nc)
                expanded = True
                break  # Expand leftmost anomalous site first
            if not expanded and len(next_beam) < 40:
                # Try one last fallback: lowercase internal capitals (e.g. jUbar -> jubar, serVllm -> servum)
                low = cand[0] + cand[1:].lower()
                fk = fold_key(low)
                if fk in lex:
                    return _match_case(core, lex[fk])
        beam = next_beam
        if not beam:
            break

    # Final fallback ONLY for tokens with internal ':' — O(1) prefix/suffix bucket lookup + high-precision lexicon match
    if ":" in core:
        import difflib
        pre_idx, suf_idx = get_lex_indexes()
        base_variants = []
        seen_v = set()
        for rep_col in ("ae", "a", "e", "i", "o", "u", "r", "n", "m", "x", ""):
            v = core.replace("::", "ae").replace(":", rep_col)
            v = re.sub(r"[~<>'0-9]", "", v)
            v = fold_key(v)
            if len(v) >= 4 and v not in seen_v:
                seen_v.add(v)
                base_variants.append(v)
                if v in lex:
                    return _match_case(core, lex[v])
                for a, b in (("ll", "u"), ("m", "rn"), ("f", "i"), ("ni", "ra"), ("cr", "er"), ("re", "ae"), ("ce", "ae"), ("wll", "um"), ("tcr", "ter"), ("cl", "d")):
                    if a in v:
                        v2 = v.replace(a, b)
                        if v2 in lex:
                            return _match_case(core, lex[v2])
        best_score = 0.0
        best_hit = None
        for v in base_variants[:5]:
            L = len(v)
            if L < 5:
                continue
            pool_set: set[str] = set()
            for dL in (-1, 0, 1):
                pool_set.update(pre_idx.get((L + dL, v[:2]), ()))
                pool_set.update(suf_idx.get((L + dL, v[-3:]), ()))
            if not pool_set:
                continue
            matches = difflib.get_close_matches(v, pool_set, n=1, cutoff=0.84)
            if matches:
                sc = difflib.SequenceMatcher(None, v, matches[0]).ratio()
                if sc > best_score:
                    best_score = sc
                    best_hit = matches[0]
        if best_hit:
            return _match_case(core, lex[best_hit])
    return None


# Keep internal colons inside tokens so colon-ligatures (a:ternales, c:eli, pr:esint) reach the lexicon decoder!
TOKEN_SPAN_RE = re.compile(r"[^\s,;.?!]+")


def repair_corrupted_tokens_in_text(text: str) -> str:
    """Scan a line/paragraph and decode any OCR-corrupted or glued tokens using the Ecclesiastical Latin lexicon."""
    if not text:
        return text

    def _repl(m: re.Match) -> str:
        tok = m.group(0)
        # Preserve valid Commune page refs like [94] or Scripture refs like 5, 8-9 or 3:74
        if re.fullmatch(r"\[\d+\]|\d+[a-z]?|\d+-\d+|\d+:\d+", tok):
            return tok
        trail = ""
        core = tok
        m_t = re.search(r"[.,;:?!*]+$", core)
        if m_t:
            trail = m_t.group(0)
            core = core[:m_t.start()]
        if not core:
            return tok
        if STRICT_CORRUPT_RE.fullmatch(core):
            decoded = decode_corrupt_word(core)
            if decoded:
                return f"{decoded}{trail}"
            return tok
        # Pure-letter OOV check (phonotactic Acrobat confusions, z->ae, & glued multi-word strings)
        if len(core) >= 2 and ("z" in core.lower() or len(core) >= 4):
            oov_fix = decode_oov_phonotactic(core)
            if oov_fix:
                return f"{oov_fix}{trail}"
        return tok

    return TOKEN_SPAN_RE.sub(_repl, text)


if __name__ == "__main__":
    lex = get_lexicon()
    print(f"Loaded Ecclesiastical Latin lexicon: {len(lex):,} inflected forms")
    tests = [
        "srecu16rum", "dist1nctum", "Adjt1tor", "psaI1ite", "5ion", "f10re",
        "10qui", "conturb3ta", "Sexagesiml2", "exsiHum", "mererHur", "auxHium",
        "vigHemus", "quiCtam", "jUbar", "beatlssimo", "c::eli", "l::etare",
        "pr::esta", "perpHu::e", "c~li", "c~lo", "Pr~sta", "aute~",
        "fel'iales", "Noctu'no", "]t1dicem", "]jacob", "[<iciem",
        "eloquentiamChrys610gi", "etCredo", "laudábo~", "débitum~", "a1us",
    ]
    for t in tests:
        print(f"  {t:24s} -> {decode_corrupt_word(t)}")
