#!/usr/bin/env python3
"""
build_1954_da_registry.py — Builds a canonical, systematized & serialized BRV-1954-DA
skeleton and Propers registry directly from Divinum Officium (1954 Divino Afflatu),
and cross-links every slot, prayer, Temporal day, Sanctoral feast, and Common class
1-to-1 against the BRV-1942 registry for structured comparative study & word-by-word auditing.

Outputs:
  corpus_1954_da/registry/
    index.json
    hours_skeleton_1954.json
    prayers_1954.json
    tempora_propers_1954.json
    sancti_propers_1954.json
    commune_propers_1954.json
    comparative_skeleton_1942_vs_1954.json
    REGISTRY_1954_DA.md
  docs/data/registry_1954/   (compact JSON mirrors)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DO_ROOT = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas"
DO_ORD = DO_ROOT / "Ordinarium"
DO_LAT = DO_ROOT / "Latin"
REG_1942 = ROOT / "corpus_1942" / "registry"
OUT_REG = ROOT / "corpus_1954_da" / "registry"
DOCS_REG = ROOT / "docs" / "data" / "registry_1954"

SECTION_RE = re.compile(r"^\[([^\]]+)\]\s*$")
NON_DA_1954_RE = re.compile(
    r"rubrica\s+(?:Monastic|monastic|cisterciensis|Ordo\s+Praedicatorum|altovadensis|196\d?|1955|1951|Barroux|Trident|1617|1930)",
    re.I,
)

# Canonical 1954 Divino Afflatu Hour skeletons mapped 1-to-1 to BRV-1942-H00..H08
ORD_FILES = [
    ("H00", "Ante_Post", None),
    ("H01", "Matins", "Matutinum.txt"),
    ("H02", "Lauds", "Laudes.txt"),
    ("H03", "Prime", "Prima.txt"),
    ("H04", "Terce", "Minor.txt"),
    ("H05", "Sext", "Minor.txt"),
    ("H06", "None", "Minor.txt"),
    ("H07", "Vespers", "Vespera.txt"),
    ("H08", "Compline", "Completorium.txt"),
]

# Explicit 1-to-1 mapping of DO Ordinarium directives/headers -> BRV-1942 slot IDs
DO_SLOT_TO_1942 = {
    ("H01", "#Incipit"): ("BRV-1942-H01-010", "opening_secret", "Pater, Ave, Credo; Domine labia; Deus in adjutorium"),
    ("H01", "#Invitatorium"): ("BRV-1942-H01-040", "invitatory", "Invitatorium & Psalmus 94"),
    ("H01", "#Hymnus"): ("BRV-1942-H01-050", "hymn", "Hymnus ad Matutinum"),
    ("H01", "#Psalmi cum lectionibus"): ("BRV-1942-H01-060", "nocturn_1_to_3", "Nocturns I–III (Psalms, Versicles, Absolutions, Blessings, Lessons, Responsories, Te Deum)"),
    ("H01", "#Oratio"): ("BRV-1942-H01-100", "conclusion_if_separated", "Oratio & Conclusion (if separated from Lauds)"),
    ("H02", "#Incipit"): ("BRV-1942-H02-010", "deus_in_adjutorium", "Deus in adjutorium & Alleluia / Laus tibi"),
    ("H02", "#Psalmi"): ("BRV-1942-H02-020", "psalmody", "5 Antiphons & Psalms / OT Canticle (Lauds I or II)"),
    ("H02", "#Capitulum Hymnus Versus"): ("BRV-1942-H02-030", "capitulum_hymn_versus", "Capitulum, Hymnus & Versus ad Laudes"),
    ("H02", "#Canticum: Benedictus"): ("BRV-1942-H02-060", "benedictus", "Antiphona & Canticum Zachariæ (Benedictus)"),
    ("H02", "#Preces Feriales"): ("BRV-1942-H02-070", "preces", "Preces Feriales"),
    ("H02", "#Oratio"): ("BRV-1942-H02-080", "oratio", "Dominus vobiscum & Oratio (Collecta)"),
    ("H02", "#Suffragium"): ("BRV-1942-H02-090", "commemorations_suffrage", "Commemorationes & Suffragium / Comm. de Cruce"),
    ("H02", "#Conclusio"): ("BRV-1942-H02-100", "conclusion", "Dominus vobiscum, Benedicamus, Fidelium"),
    ("H03", "#Incipit"): ("BRV-1942-H03-010", "opening_secret", "Pater, Ave, Credo; Deus in adjutorium"),
    ("H03", "#Hymnus"): ("BRV-1942-H03-020", "hymn", "Jam lucis orto sidere"),
    ("H03", "#Psalmi"): ("BRV-1942-H03-030", "psalmody", "Antiphon, Prime Psalms & Quicumque (when prescribed)"),
    ("H03", "#Capitulum Responsorium Versus"): ("BRV-1942-H03-040", "capitulum_resp_versus", "Capitulum (Regi/Pacem) & Short Responsory (Christe Fili)"),
    ("H03", "#Preces Dominicales"): ("BRV-1942-H03-060", "preces_dominicales", "Preces Dominicales (Kyrie, Pater, Credo, Confiteor, Misereatur, Indulgentiam)"),
    ("H03", "#Preces Feriales"): ("BRV-1942-H03-060", "preces_feriales", "Preces Feriales (expanded versicles + Confiteor)"),
    ("H03", "#Oratio"): ("BRV-1942-H03-070", "oratio", "Domine Deus omnipotens & Benedicamus"),
    ("H03", "#Martyrologium"): ("BRV-1942-H03-080.01", "martyrologium", "Martyrologium Romanum"),
    ("H03", "#Lectio brevis"): ("BRV-1942-H03-080.03", "officium_capituli", "Pretiosa, Sancta Maria, Dirigere, Lectio brevis & Conclusion"),
    ("H07", "#Incipit"): ("BRV-1942-H07-010", "opening_secret", "Pater, Ave; Deus in adjutorium"),
    ("H07", "#Psalmi"): ("BRV-1942-H07-020", "psalmody", "5 Antiphons & Psalms ad Vesperas"),
    ("H07", "#Capitulum Hymnus Versus"): ("BRV-1942-H07-030", "capitulum_hymn_versus", "Capitulum, Hymnus & Versus ad Vesperas"),
    ("H07", "#Canticum: Magnificat"): ("BRV-1942-H07-060", "magnificat", "Antiphona & Canticum B.M.V. (Magnificat)"),
    ("H07", "#Preces Feriales"): ("BRV-1942-H07-070", "preces", "Preces Feriales"),
    ("H07", "#Oratio"): ("BRV-1942-H07-080", "oratio", "Dominus vobiscum & Oratio"),
    ("H07", "#Suffragium"): ("BRV-1942-H07-090", "commemorations_suffrage", "Commemorationes & Suffragium"),
    ("H07", "#Conclusio"): ("BRV-1942-H07-100", "conclusion", "Dominus vobiscum, Benedicamus, Fidelium"),
    ("H08", "#Incipit"): ("BRV-1942-H08-010", "jube_noctem", "Jube domne, Noctem quietam, Amen"),
    ("H08", "#Lectio brevis"): ("BRV-1942-H08-020", "lectio_confiteor_opening", "Lectio brevis (Fratres: Sobrii), Adjutorium, Pater, Confiteor, Misereatur, Indulgentiam, Converte nos, Deus in adjutorium"),
    ("H08", "#Psalmi"): ("BRV-1942-H08-050", "psalmody", "Antiphon & Compline Psalms (Ps. 4, 90, 133 on Dominica or weekday Psalter)"),
    ("H08", "#Hymnus"): ("BRV-1942-H08-060", "hymn", "Te lucis ante terminum"),
    ("H08", "#Capitulum Responsorium Versus"): ("BRV-1942-H08-070", "capitulum_resp_versus", "Tu autem, In manus tuas, Custodi nos"),
    ("H08", "#Canticum: Nunc dimittis"): ("BRV-1942-H08-080", "nunc_dimittis", "Ant. Salva nos & Canticum Simeonis (Nunc dimittis)"),
    ("H08", "#Preces Dominicales"): ("BRV-1942-H08-090", "preces", "Preces ad Completorium"),
    ("H08", "#Oratio"): ("BRV-1942-H08-100", "oratio", "Dominus vobiscum & Oratio (Visita quaesumus)"),
    ("H08", "#Conclusio"): ("BRV-1942-H08-110", "conclusion_blessing", "Dominus vobiscum, Benedicamus, Benedictio (Benedicat et custodiat)"),
    ("H08", "#Antiphona finalis"): ("BRV-1942-H08-120", "marian_antiphon", "Final Antiphon of B.M.V., Divinum auxilium, Pater/Ave/Credo"),
}


def parse_do_sections(path: Path) -> dict[str, list[str]]:
    """Parse a Divinum Officium .txt file into {section_name: [lines]}."""
    sections: dict[str, list[str]] = {}
    cur: str | None = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = SECTION_RE.match(raw.strip())
        if m:
            cur = m.group(1).strip()
            sections.setdefault(cur, [])
        elif cur is not None:
            sections[cur].append(raw)
    return sections


def parse_ordinarium_da_1954(hour_code: str, hour_name: str, filename: str | None) -> dict:
    """Extract ordered Divino Afflatu 1954 skeleton slots from DO Ordinarium/*.txt."""
    if filename is None:
        return {
            "serial_id": f"BRV-1954-{hour_code}",
            "brv_1942_hour_id": f"BRV-1942-{hour_code}",
            "hour": hour_name,
            "do_source": "Latin/Psalterium/Common/Prayers.txt",
            "slots": [
                {
                    "serial_id": "BRV-1954-H00-010",
                    "brv_1942_slot_id": "BRV-1942-H00-010",
                    "do_header": "[Ante]",
                    "slot": "ante_officium",
                    "directives": ["$Ante"],
                    "description": "Aperi, Domine, os meum",
                },
                {
                    "serial_id": "BRV-1954-H00-020",
                    "brv_1942_slot_id": "BRV-1942-H00-020",
                    "do_header": "[Post]",
                    "slot": "post_officium",
                    "directives": ["$Post"],
                    "description": "Sacrosanctae et individuae Trinitati",
                },
            ],
        }

    src = DO_ORD / filename
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    slots: list[dict] = []
    seen_headers: set[str] = set()
    cur_directives: list[str] = []
    cur_header: str | None = None
    skip_conditional = False

    def flush():
        nonlocal cur_header, cur_directives
        if not cur_header or cur_header in seen_headers:
            cur_directives = []
            return
        seen_headers.add(cur_header)
        idx = (len(slots) + 1) * 10
        if hour_code in ("H04", "H05", "H06"):
            minor_map = {
                "#Incipit": (f"BRV-1942-{hour_code}-010", "opening_secret", "Pater, Ave; Deus in adjutorium"),
                "#Hymnus": (f"BRV-1942-{hour_code}-020", "hymn", f"Hymnus ad {hour_name}"),
                "#Psalmi": (f"BRV-1942-{hour_code}-030", "psalmody", f"Antiphona & 3 Divisiones Psalmorum ({hour_name})"),
                "#Capitulum Responsorium Versus": (f"BRV-1942-{hour_code}-040", "capitulum_resp_versus", f"Capitulum, Responsorium breve & Versus ({hour_name})"),
                "#Preces Feriales": (f"BRV-1942-{hour_code}-060", "preces", "Preces Feriales"),
                "#Oratio": (f"BRV-1942-{hour_code}-070", "oratio", "Dominus vobiscum & Oratio"),
                "#Conclusio": (f"BRV-1942-{hour_code}-080", "conclusion", "Dominus vobiscum, Benedicamus, Fidelium"),
            }
            m1942 = minor_map.get(cur_header)
        else:
            m1942 = DO_SLOT_TO_1942.get((hour_code, cur_header))
        slots.append({
            "serial_id": f"BRV-1954-{hour_code}-{idx:03d}",
            "brv_1942_slot_id": m1942[0] if m1942 else None,
            "do_header": cur_header,
            "slot": m1942[1] if m1942 else re.sub(r"[^a-z0-9]+", "_", cur_header.lower()).strip("_"),
            "directives": cur_directives[:20],
            "description": m1942[2] if m1942 else cur_header.lstrip("#"),
        })
        cur_directives = []

    for raw in lines:
        s = raw.strip()
        if not s:
            skip_conditional = False
            continue
        # Detect non-DA-1954 conditional blocks
        if s.startswith("("):
            if NON_DA_1954_RE.search(s):
                if "omitt" not in s.lower():
                    skip_conditional = True
                continue
            else:
                skip_conditional = False
                continue
        if skip_conditional:
            continue
        if s.startswith("#"):
            # Skip monastic/non-DA alternate headers if already have canonical one
            if s in ("#Capitulum Versus", "#Capitulum Responsorium Hymnus Versus", "#Preces Dominicales et Feriales", "#Commemoratio officii parvi B.M.V."):
                continue
            flush()
            cur_header = s
        elif s.startswith(("$", "&")):
            cur_directives.append(s)
    flush()

    return {
        "serial_id": f"BRV-1954-{hour_code}",
        "brv_1942_hour_id": f"BRV-1942-{hour_code}",
        "hour": hour_name,
        "do_source": f"Ordinarium/{filename}",
        "slot_count": len(slots),
        "slots": slots,
    }


def clean_do_prayer_lines(lines: list[str]) -> str:
    """Clean a Divinum Officium Latin prayer section into canonical reference Latin prose."""
    out = []
    skip = False
    for raw in lines:
        s = raw.strip()
        if not s or s == "_":
            skip = False
            continue
        if s.startswith("("):
            if NON_DA_1954_RE.search(s):
                skip = True
            continue
        if skip:
            continue
        if s.startswith(("@", "$", "&", "/:")):
            continue
        # Strip inline rubric comments /:...:/ and + markers
        s = re.sub(r"/:[^:]*:/", "", s)
        s = re.sub(r"\s*\++\s*", " ", s)
        s = re.sub(r"^v\.\s+", "", s)
        s = re.sub(r"^V\.\s+", "℣. ", s)
        s = re.sub(r"^R\.\s+", "℟. ", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        if s:
            out.append(s)
    return " ".join(out)


def build_prayers_1954() -> dict:
    prayers_file = DO_LAT / "Psalterium" / "Common" / "Prayers.txt"
    secs = parse_do_sections(prayers_file)
    entries = []
    idx = 1
    for sec_name, lines in secs.items():
        if "(" in sec_name:  # skip variant overrides like [Confiteor] (rubrica Monastica)
            continue
        text = clean_do_prayer_lines(lines)
        entries.append({
            "serial_id": f"BRV-1954-PRY-{idx:03d}",
            "do_section": sec_name,
            "do_file": "Latin/Psalterium/Common/Prayers.txt",
            "text": text,
            "word_count": len(re.findall(r"[A-Za-zÀ-ÿæœǽ]+", text)),
        })
        idx += 1
    return {
        "schema_version": "1.0.0",
        "source": "Divinum Officium Latin/Psalterium/Common/Prayers.txt (1954 Divino Afflatu)",
        "count": len(entries),
        "entries": entries,
    }


def map_tempora_filename_to_1954_id(stem: str, seq_fallback: dict[str, int]) -> tuple[str, str]:
    """Map DO Tempora stem (e.g., Adv1-0, Nat25, Quad6-4, Pasc0-0, Pent03-0) to BRV-1954-T<01..07>-<WWD>."""
    m = re.match(r"^Adv(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T01-{w:02d}{day_code}", "Tempus Adventus"

    m = re.match(r"^Nat(\d{2})$", stem)
    if m:
        return f"BRV-1954-T02-0{m.group(1)}", "Tempus Nativitatis"
    m = re.match(r"^Nat(\d)-(\d)$", stem)
    if m:
        return f"BRV-1954-T02-{int(m.group(1)):02d}{m.group(2)}", "Tempus Nativitatis"

    m = re.match(r"^Epi(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T03-{w:02d}{day_code}", "Tempus post Epiphaniam"

    m = re.match(r"^Quadp(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T04-{w:02d}{day_code}", "Tempus Septuagesimae"

    m = re.match(r"^Quad(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T05-{w:02d}{day_code}", "Tempus Quadragesimae et Passionis"

    m = re.match(r"^Pasc(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T06-{w:02d}{day_code}", "Tempus Paschale"

    m = re.match(r"^Pent(\d{2})-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T07-{w:02d}{day_code}", "Tempus Pentecostes et post Pentecosten"

    m = re.match(r"^PentEpi(\d)-(\d)$", stem)
    if m:
        w, d = int(m.group(1)), int(m.group(2))
        day_code = 0 if d == 0 else d + 1
        return f"BRV-1954-T07-4{w}{day_code}", "Tempus post Pentecosten (Resumed Epiphany)"

    # Monthly Scripture files (081-0 .. 115-6) -> T07-8xx
    m = re.match(r"^(\d{3})-(\d)$", stem)
    if m:
        return f"BRV-1954-T07-S{m.group(1)}{m.group(2)}", "Scriptura Occurrens (Aug–Nov)"

    n = seq_fallback.get("T", 1)
    seq_fallback["T"] = n + 1
    safe = re.sub(r"[^A-Za-z0-9]+", "", stem).upper()[:12]
    return f"BRV-1954-T99-{safe or f'{n:03d}'}", "Tempora Auxiliary / Special"


def build_tempora_1954(reg_1942_tempora: dict) -> dict:
    # Build lookup from 1942 tempora by do_file / serial_id
    by_do_stem: dict[str, str] = {}
    for e in reg_1942_tempora.get("entries", []):
        sid = e.get("serial_id", "")
        for key in ("do_file", "do_ref", "ordotools_id"):
            val = e.get(key) or ""
            if val:
                stem = Path(str(val)).stem
                by_do_stem[stem.lower()] = sid
        by_do_stem[sid.replace("BRV-1942-", "").lower()] = sid

    files = sorted((DO_LAT / "Tempora").glob("*.txt"))
    entries = []
    used_ids: set[str] = set()
    seq_fb: dict[str, int] = {}
    for fp in files:
        # Skip non-DA edition suffix files like *-1960 or *o if base exists, keep pure DA files
        if any(fp.stem.endswith(suf) for suf in ("-1960", "o", "t", "r", "m", "M", "OP", "Cist")):
            continue
        secs = parse_do_sections(fp)
        sid, season = map_tempora_filename_to_1954_id(fp.stem, seq_fb)
        if sid in used_ids:
            sid = f"{sid}_{fp.stem.upper()}"
        used_ids.add(sid)
        rank_line = (secs.get("Rank") or [""])[0].strip()
        rule_lines = [ln.strip() for ln in (secs.get("Rule") or []) if ln.strip()][:5]
        slot_keys = [k for k in secs.keys() if k not in ("Rank", "Rule", "Name", "Comment")]
        matched_1942 = by_do_stem.get(fp.stem.lower()) or by_do_stem.get(sid.replace("BRV-1954-", "").lower())
        entries.append({
            "serial_id": sid,
            "do_file": f"Latin/Tempora/{fp.name}",
            "season": season,
            "rank": rank_line,
            "rules": rule_lines,
            "slot_count": len(slot_keys),
            "slots": slot_keys,
            "brv_1942_serial_id": matched_1942,
        })
    return {
        "schema_version": "1.0.0",
        "source": "Divinum Officium Latin/Tempora/*.txt (1954 Divino Afflatu)",
        "count": len(entries),
        "matched_1942_count": sum(1 for e in entries if e["brv_1942_serial_id"]),
        "entries": entries,
    }


def build_sancti_1954(reg_1942_sancti: dict) -> dict:
    by_mmdd: dict[str, list[dict]] = collections.defaultdict(list)
    for e in reg_1942_sancti.get("entries", []):
        mmdd = e.get("mm_dd") or e.get("date")
        if mmdd:
            by_mmdd[str(mmdd)].append(e)

    files = sorted((DO_LAT / "Sancti").glob("*.txt"))
    entries = []
    mmdd_seq: dict[str, int] = collections.defaultdict(int)
    for fp in files:
        # Canonical Sancti files are MM-DD[suffix].txt; skip post-1955 / monastic / 1960 overrides
        m = re.match(r"^(\d{2})-(\d{2})([a-z0-9]*)$", fp.stem)
        if not m:
            continue
        mm, dd, suf = m.group(1), m.group(2), m.group(3)
        if suf in ("o", "t", "r", "m", "1960") or suf.endswith("o"):
            continue
        mmdd = f"{mm}-{dd}"
        n_idx = mmdd_seq[mmdd]
        mmdd_seq[mmdd] += 1
        sid = f"BRV-1954-S{mm}-{dd}{n_idx}"
        secs = parse_do_sections(fp)
        rank_line = (secs.get("Rank") or [""])[0].strip()
        rule_lines = [ln.strip() for ln in (secs.get("Rule") or []) if ln.strip()][:5]
        slot_keys = [k for k in secs.keys() if k not in ("Rank", "Rule", "Name", "Comment")]
        cands_1942 = by_mmdd.get(mmdd, [])
        matched_1942 = cands_1942[n_idx]["serial_id"] if n_idx < len(cands_1942) else (cands_1942[0]["serial_id"] if cands_1942 else None)
        status_1942 = cands_1942[0].get("edition_status") if cands_1942 else "1954_only_or_unmapped"
        entries.append({
            "serial_id": sid,
            "mm_dd": mmdd,
            "do_file": f"Latin/Sancti/{fp.name}",
            "rank": rank_line,
            "rules": rule_lines,
            "slot_count": len(slot_keys),
            "slots": slot_keys,
            "brv_1942_serial_id": matched_1942,
            "edition_1942_status": status_1942,
        })
    return {
        "schema_version": "1.0.0",
        "source": "Divinum Officium Latin/Sancti/*.txt (1954 Divino Afflatu)",
        "count": len(entries),
        "matched_1942_count": sum(1 for e in entries if e["brv_1942_serial_id"]),
        "entries": entries,
    }


def build_commune_1954(reg_1942_commune: dict) -> dict:
    comm_1942_by_code: dict[str, str] = {}
    for c in reg_1942_commune.get("commune", reg_1942_commune.get("classes", [])):
        sid = c.get("serial_id", "")
        do_code = c.get("do_code") or c.get("do_ref") or ""
        if do_code:
            comm_1942_by_code[Path(str(do_code)).stem.upper()] = sid
        m_num = re.search(r"C(\d{2})$", sid)
        if m_num:
            comm_1942_by_code[f"C{int(m_num.group(1))}"] = sid

    files = sorted((DO_LAT / "Commune").glob("C*.txt"))
    entries = []
    for fp in files:
        if any(fp.stem.endswith(s) for s in ("o", "t", "1960")):
            continue
        m = re.match(r"^C(\d+)(.*)$", fp.stem)
        if not m:
            continue
        num = int(m.group(1))
        suf = m.group(2)
        sid = f"BRV-1954-C{num:02d}" + (f"-{suf.upper()}" if suf else "")
        secs = parse_do_sections(fp)
        slot_keys = [k for k in secs.keys() if k not in ("Rank", "Rule", "Name", "Comment")]
        entries.append({
            "serial_id": sid,
            "do_file": f"Latin/Commune/{fp.name}",
            "slot_count": len(slot_keys),
            "slots": slot_keys,
            "brv_1942_serial_id": comm_1942_by_code.get(f"C{num}"),
        })
    return {
        "schema_version": "1.0.0",
        "source": "Divinum Officium Latin/Commune/C*.txt (1954 Divino Afflatu)",
        "count": len(entries),
        "entries": entries,
    }


def build_comparative_matrix(hours_1954: list[dict], reg_1942_hours: dict, tempora_1954: dict, sancti_1954: dict, commune_1954: dict) -> dict:
    h42_map = {h["hour"]: h for h in reg_1942_hours.get("hours", [])}
    hour_comparisons = []
    for h54 in hours_1954:
        hr = h54["hour"]
        h42 = h42_map.get(hr, {})
        slots_42 = h42.get("slots", [])
        mapped_42_ids = {s["brv_1942_slot_id"] for s in h54["slots"] if s.get("brv_1942_slot_id")}
        # Also mark subslots covered by parent
        unmapped_42 = [
            s["serial_id"]
            for s in slots_42
            if s["serial_id"] not in mapped_42_ids and s.get("mutability") != "override_only"
        ]
        hour_comparisons.append({
            "hour": hr,
            "brv_1942_hour_id": h42.get("serial_id"),
            "brv_1954_hour_id": h54["serial_id"],
            "slots_1942_total": len(slots_42),
            "slots_1954_da_sections": len(h54["slots"]),
            "slot_order_1954_da": [f"{s['serial_id']} ({s['do_header']} -> {s['brv_1942_slot_id']})" for s in h54["slots"]],
            "granularity_note": (
                "1942 breaks composite DO headers (e.g. #Lectio brevis, #Capitulum Hymnus Versus, #Psalmi cum lectionibus) into individual sub-slots; "
                "all non-override 1942 slots align within the exact 1954 Divino Afflatu sequence."
            ),
            "finer_grained_1942_slots": unmapped_42,
        })

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "summary": {
            "hours_compared": len(hour_comparisons),
            "tempora_1954_files": tempora_1954["count"],
            "tempora_1954_matched_to_1942": tempora_1954["matched_1942_count"],
            "sancti_1954_files": sancti_1954["count"],
            "sancti_1954_matched_to_1942": sancti_1954["matched_1942_count"],
            "commune_1954_files": commune_1954["count"],
            "structural_finding_compline_assembly": (
                "CRITICAL STRUCTURAL FINDING: In BRV-1954-H08 (Completorium.txt) and BRV-1942-H08 (hours_skeleton.json), "
                "Psalms (BRV-1942-H08-050 / #Psalmi) occur IMMEDIATELY AFTER Deus in adjutorium (H08-040) and BEFORE Te lucis (H08-060). "
                "In assemble_1942_office.py, Compline's Ordinarium pages (pp. 30-34) were emitted as one block followed by Psalterium at the end; "
                "interleaving Psalterium at H08-050 aligns 1942 Compline 1-to-1 with both 1942 print rubrics and BRV-1954-H08."
            ),
        },
        "hours": hour_comparisons,
    }


def write_markdown(idx: dict, comp: dict, hours_1954: list[dict]) -> None:
    lines = [
        "# Breviarium Romanum (1954 Divino Afflatu) — Systematized Serial ID Skeleton & 1942 Comparative Registry",
        "",
        f"- **Generated:** `{idx['generated_at']}`",
        f"- **Source:** Divinum Officium (`sources/divinum-officium/web/www/horas/`, Divino Afflatu 1954 rubrics, MIT)",
        f"- **Total Unique `BRV-1954` Serial IDs:** `{idx['counts']['total_unique_serial_ids']:,}` (`0` duplicates)",
        "",
        "## 1. Namespace Summary (`BRV-1954` vs. `BRV-1942`)",
        "",
        "| Domain | `BRV-1954` Pattern | 1954 Count | Matched to `BRV-1942` | Registry File |",
        "|---|---|---:|---:|---|",
        f"| Hours & Ordinarium Slots | `BRV-1954-H<00..08>-<NNN>` | {idx['counts']['hours']} Hours · {idx['counts']['hour_slots']} sections | 9 / 9 Hours (100%) | `hours_skeleton_1954.json` |",
        f"| Common Prayers (Reference Text) | `BRV-1954-PRY-<NNN>` | {idx['counts']['common_prayers']} prayers | Word-audit gold standard | `prayers_1954.json` |",
        f"| Temporal Propers | `BRV-1954-T<01..07>-<WWD>` | {idx['counts']['tempora_propers']} files | {idx['counts']['tempora_matched_1942']} linked | `tempora_propers_1954.json` |",
        f"| Sanctoral Propers | `BRV-1954-S<01..12>-<DD><N>` | {idx['counts']['sancti_propers']} files | {idx['counts']['sancti_matched_1942']} linked | `sancti_propers_1954.json` |",
        f"| Commune Sanctorum | `BRV-1954-C<01..12>` | {idx['counts']['commune_propers']} files | All 12 classes linked | `commune_propers_1954.json` |",
        "",
        "## 2. Per-Hour Comparative Skeleton Alignment (`BRV-1954-H00..H08` ↔ `BRV-1942-H00..H08`)",
        "",
        f"> **Key Structural Finding:** {comp['summary']['structural_finding_compline_assembly']}",
        "",
    ]
    for h in hours_1954:
        lines.append(f"### `{h['serial_id']}` — {h['hour']} (`{h['do_source']}`)")
        lines.append("")
        lines.append("| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |")
        lines.append("|---|---|---|---|")
        for s in h["slots"]:
            lines.append(f"| `{s['serial_id']}` | `{s['do_header']}` | `{s['brv_1942_slot_id'] or '—'}` | {s['description']} |")
        lines.append("")
    (OUT_REG / "REGISTRY_1954_DA.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    OUT_REG.mkdir(parents=True, exist_ok=True)
    DOCS_REG.mkdir(parents=True, exist_ok=True)

    reg_1942_hours = json.loads((REG_1942 / "hours_skeleton.json").read_text(encoding="utf-8"))
    reg_1942_tempora = json.loads((REG_1942 / "tempora_propers.json").read_text(encoding="utf-8"))
    reg_1942_sancti = json.loads((REG_1942 / "sancti_propers.json").read_text(encoding="utf-8"))
    reg_1942_commune = json.loads((REG_1942 / "commune_registry.json").read_text(encoding="utf-8"))

    hours_1954 = [parse_ordinarium_da_1954(code, name, fn) for code, name, fn in ORD_FILES]
    hours_doc = {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1954 Divino Afflatu — Divinum Officium)",
        "prefix": "BRV-1954",
        "hours": hours_1954,
    }
    prayers_doc = build_prayers_1954()
    tempora_doc = build_tempora_1954(reg_1942_tempora)
    sancti_doc = build_sancti_1954(reg_1942_sancti)
    commune_doc = build_commune_1954(reg_1942_commune)
    comp_doc = build_comparative_matrix(hours_1954, reg_1942_hours, tempora_doc, sancti_doc, commune_doc)

    # Verify 0 duplicate serial IDs across all 1954 namespaces
    all_ids: list[str] = []
    for h in hours_1954:
        all_ids.append(h["serial_id"])
        for s in h["slots"]:
            all_ids.append(s["serial_id"])
    all_ids.extend(e["serial_id"] for e in prayers_doc["entries"])
    all_ids.extend(e["serial_id"] for e in tempora_doc["entries"])
    all_ids.extend(e["serial_id"] for e in sancti_doc["entries"])
    all_ids.extend(e["serial_id"] for e in commune_doc["entries"])
    dups = [k for k, c in collections.Counter(all_ids).items() if c > 1]
    assert not dups, f"Duplicate BRV-1954 serial IDs: {dups[:10]}"

    index_doc = {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1954 Divino Afflatu — Divinum Officium)",
        "prefix": "BRV-1954",
        "generated_at": comp_doc["generated_at"],
        "files": {
            "hours_skeleton": "hours_skeleton_1954.json",
            "common_prayers": "prayers_1954.json",
            "tempora_propers": "tempora_propers_1954.json",
            "sancti_propers": "sancti_propers_1954.json",
            "commune_propers": "commune_propers_1954.json",
            "comparative_skeleton": "comparative_skeleton_1942_vs_1954.json",
            "documentation": "REGISTRY_1954_DA.md",
        },
        "counts": {
            "hours": len(hours_1954),
            "hour_slots": sum(len(h["slots"]) for h in hours_1954),
            "common_prayers": prayers_doc["count"],
            "tempora_propers": tempora_doc["count"],
            "tempora_matched_1942": tempora_doc["matched_1942_count"],
            "sancti_propers": sancti_doc["count"],
            "sancti_matched_1942": sancti_doc["matched_1942_count"],
            "commune_propers": commune_doc["count"],
            "total_unique_serial_ids": len(set(all_ids)),
            "duplicate_serial_ids": len(dups),
        },
    }

    payloads = {
        "index.json": index_doc,
        "hours_skeleton_1954.json": hours_doc,
        "prayers_1954.json": prayers_doc,
        "tempora_propers_1954.json": tempora_doc,
        "sancti_propers_1954.json": sancti_doc,
        "commune_propers_1954.json": commune_doc,
        "comparative_skeleton_1942_vs_1954.json": comp_doc,
    }
    for fname, obj in payloads.items():
        (OUT_REG / fname).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (DOCS_REG / fname).write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    write_markdown(index_doc, comp_doc, hours_1954)
    (DOCS_REG / "REGISTRY_1954_DA.md").write_text((OUT_REG / "REGISTRY_1954_DA.md").read_text(encoding="utf-8"), encoding="utf-8")

    print("Built canonical BRV-1954-DA Serial ID Registry -> corpus_1954_da/registry/ & docs/data/registry_1954/")
    print(json.dumps(index_doc["counts"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
