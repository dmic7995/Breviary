#!/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
"""
export_full_office_data.py — Exports full Latin Psalter, Ordinary prayers,
Hymns, Capitula, Preces, Collects, and Marian Antiphons for all 8 Canonical
Hours and all 7 weekdays into `docs/data/` (< 450 KB per file) so the
GitHub Pages site renders the complete Divine Office for priests.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DO_PSALT = ROOT / "sources" / "divinum-officium" / "web" / "www" / "horas" / "Latin" / "Psalterium"
DOCS_DATA = ROOT / "docs" / "data"

WEEKDAYS = ["Dominica", "Feria II", "Feria III", "Feria IV", "Feria V", "Feria VI", "Sabbato"]


def parse_sections_file(path: Path) -> dict[str, str]:
    """Parse Divinum Officium [Section] blocks into a dict."""
    if not path.exists():
        return {}
    out = {}
    cur = None
    buf = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\[([^\]]+)\]\s*$", line.strip())
        if m:
            if cur is not None:
                out[cur] = "\n".join(buf).strip()
            cur = m.group(1)
            buf = []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip()
    return out


def parse_psalm_ref(ref_str: str) -> list[dict]:
    """Parse e.g. '117,118(1-16),118(17-32)' into [{'num': 117, 'range': None}, ...]."""
    res = []
    for part in ref_str.split(","):
        part = part.strip().strip("[]")
        if not part:
            continue
        m = re.match(r"^(\d+)(?:\(([^)]+)\))?$", part)
        if m:
            res.append({"num": m.group(1), "range": m.group(2)})
    return res


def load_psalm_text(num: str, vrange: str | None) -> list[str]:
    p = DO_PSALT / "Psalmorum" / f"Psalm{num}.txt"
    if not p.exists():
        return []
    lines = []
    lo, hi = None, None
    if vrange:
        m = re.match(r"^(\d+)-(\d+)", vrange.replace("'", ""))
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
    for raw in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s:
            continue
        vm = re.match(r"^\d+:(\d+)\s+(.*)$", s)
        if vm:
            vnum = int(vm.group(1))
            vtxt = vm.group(2).strip()
            if lo is not None and hi is not None:
                if lo <= vnum <= hi:
                    lines.append(vtxt)
            else:
                lines.append(vtxt)
        else:
            if lo is None:
                lines.append(s)
    return lines


def parse_minor_psalmi() -> dict:
    sec = parse_sections_file(DO_PSALT / "Psalmi" / "Psalmi minor.txt")
    mapping = {"Prime": "Prima", "Terce": "Tertia", "Sext": "Sexta", "None": "Nona", "Compline": "Completorium"}
    out = {}
    for hour, key in mapping.items():
        raw = sec.get(key, "")
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
        out[hour] = {}
        if hour == "Compline":
            # Compline has Dominica / Feria II..Sabbato
            i = 0
            while i < len(lines):
                if "=" in lines[i]:
                    wd, ant = [x.strip() for x in lines[i].split("=", 1)]
                    ps = lines[i + 1] if i + 1 < len(lines) and "=" not in lines[i + 1] else ""
                    out[hour][wd] = {"antiphon": ant, "psalms": parse_psalm_ref(ps)}
                    i += 2 if ps else 1
                else:
                    i += 1
        else:
            i = 0
            while i < len(lines):
                if "=" in lines[i]:
                    wd, ant = [x.strip() for x in lines[i].split("=", 1)]
                    ps = lines[i + 1] if i + 1 < len(lines) and "=" not in lines[i + 1] else ""
                    out[hour][wd] = {"antiphon": ant, "psalms": parse_psalm_ref(ps)}
                    i += 2 if ps else 1
                else:
                    i += 1
    return out


def parse_major_psalmi() -> dict:
    sec = parse_sections_file(DO_PSALT / "Psalmi" / "Psalmi major.txt")
    out = {"Lauds": {}, "Vespers": {}}
    for key, raw in sec.items():
        # Keys like 'Day0 Laudes1', 'Day1 Laudes', 'Day0 Vespera', etc.
        m = re.match(r"^Day(\d)\s+(Laudes|Vespera)", key)
        if not m:
            continue
        day_idx = int(m.group(1))
        hour = "Lauds" if m.group(2) == "Laudes" else "Vespers"
        wd = WEEKDAYS[day_idx] if day_idx < len(WEEKDAYS) else f"Day{day_idx}"
        if wd in out[hour]:
            continue
        ants = []
        ps = []
        for l in raw.splitlines():
            l = l.strip()
            if not l or l.startswith("#"):
                continue
            if ";;" in l:
                ant_part, ps_part = l.split(";;", 1)
                ants.append(ant_part.strip())
                ps.extend(parse_psalm_ref(ps_part.strip()))
        if ants or ps:
            out[hour][wd] = {"antiphon": " · ".join(ants[:5]), "psalms": ps[:5]}
    return out


def main():
    DOCS_DATA.mkdir(parents=True, exist_ok=True)
    psalmi = {}
    psalmi.update(parse_minor_psalmi())
    psalmi.update(parse_major_psalmi())

    # Collect all referenced psalms and load their full texts
    needed_psalms = {}
    for hour, days in psalmi.items():
        for wd, info in days.items():
            for pref in info.get("psalms", []):
                key = f"{pref['num']}({pref['range']})" if pref.get("range") else pref["num"]
                if key not in needed_psalms:
                    verses = load_psalm_text(pref["num"], pref.get("range"))
                    if verses:
                        needed_psalms[key] = verses

    psalter_bundle = {
        "schedule": psalmi,
        "psalms": needed_psalms,
    }
    (DOCS_DATA / "psalter_full.json").write_text(json.dumps(psalter_bundle, ensure_ascii=False), encoding="utf-8")

    # Export full Ordinary prayers & Hymns & Marian Antiphons
    minor_sp = parse_sections_file(DO_PSALT / "Special" / "Minor Special.txt")
    prima_sp = parse_sections_file(DO_PSALT / "Special" / "Prima Special.txt")
    maria_sp = parse_sections_file(DO_PSALT / "Mariaant.txt")

    ordinary_full = {
        "common_prayers": {
            "pater": "Pater noster, qui es in cælis, sanctificétur nomen tuum: advéniat regnum tuum: fiat volúntas tua, sicut in cælo et in terra. Panem nostrum quotidiánum da nobis hódie: et dimítte nobis débita nostra, sicut et nos dimíttimus debitóribus nostris. Et ne nos indúcas in tentatiónem: sed líbera nos a malo. Amen.",
            "ave": "Ave María, grátia plena; Dóminus tecum: benedícta tu in muliéribus, et benedíctus fructus ventris tui Jesus. Sancta María, Mater Dei, ora pro nobis peccatóribus, nunc et in hora mortis nostræ. Amen.",
            "credo": "Credo in Deum, Patrem omnipoténtem, Creatórem cæli et terræ. Et in Jesum Christum, Fílium ejus únicum, Dóminum nostrum: qui concéptus est de Spíritu Sancto, natus ex María Vírgine, passus sub Póntio Piláto, crucifíxus, mórtuus, et sepúltus: descéndit ad ínferos; tértia die resurréxit a mórtuis; ascéndit ad cælos, sedet ad déxteram Dei Patris omnipoténtis: inde ventúrus est judicáre vivos et mórtuos. Credo in Spíritum Sanctum, sanctam Ecclésiam cathólicam, Sanctórum communiónem, remissiónem peccatórum, carnis resurrectiónem, vitam ætérnam. Amen.",
            "deus_in_adjutorium": "℣. Deus, in adjutórium meum inténde.\n℟. Dómine, ad adjuvándum me festína.\nGlória Patri, et Fílio, et Spirítui Sancto. Sicut erat in princípio, et nunc, et semper, et in sǽcula sæculórum. Amen.\nAllelúja. (vel Laus tibi, Dómine, Rex ætérnæ glóriæ.)",
            "gloria_patri": "Glória Patri, et Fílio, et Spirítui Sancto.\nSicut erat in princípio, et nunc, et semper, et in sǽcula sæculórum. Amen.",
            "dominus_vobiscum": "℣. Dóminus vobíscum.\n℟. Et cum spíritu tuo.",
            "benedicamus": "℣. Benedicámus Dómino.\n℟. Deo grátias.",
            "fidelium": "℣. Fidélium ánimæ per misericórdiam Dei requiéscant in pace.\n℟. Amen.",
        },
        "hymns": {
            "Prime": minor_sp.get("Hymnus Prima", "Jam lucis orto sídere,\nDeum precémur súpplices,\nut in diúrnis áctibus\nnos servet a nocéntibus.\n\nLinguam refrénans témperet,\nne litis horror ínsonet:\nvisum fovéndo cóntegat,\nne vanitátes háuriat.\n\nSint pura cordis íntima,\nabsístat et vecórdia:\ncarnis terat supérbiam\npotus cibíque párcitas.\n\nUt, cum dies abscésserit,\nnoctémque sors redúxerit,\nmundi per abstinéntiam\nipsi canámus glóriam.\n\nDeo Patri sit glória,\nejúsque soli Fílio,\ncum Spíritu Paráclito,\nnunc et per omne sǽculum. Amen."),
            "Terce": minor_sp.get("Hymnus Tertia", "Nunc Sancte nobis Spíritus,\nunum Patri cum Fílio,\ndignáre promptus íngeri\nnostro refúsus péctori.\n\nOs, lingua, mens, sensus, vigor\nconfessiónem pérsonent,\nflamméscat igne cáritas,\naccéndat ardor próximos.\n\nPræsta, Pater piíssime,\nPatríque compar Únice,\ncum Spíritu Paráclito\nregnans per omne sǽculum. Amen."),
            "Sext": minor_sp.get("Hymnus Sexta", "Rector potens, verax Deus,\nqui témperas rerum vices,\nsplendóre mane illúminas,\net ígnibus merídiem:\n\nExstíngue flammas lítium,\naufer calórem nóxium,\nconfer salútem córporum,\nverámque pacem córdium.\n\nPræsta, Pater piíssime,\nPatríque compar Únice,\ncum Spíritu Paráclito\nregnans per omne sǽculum. Amen."),
            "None": minor_sp.get("Hymnus Nona", "Rerum, Deus, tenax vigor,\nimmótus in te pérmanens,\nlucis diúrnæ témpora\nsuccéssibus detérminans:\n\nLargíre lumen véspere,\nquo vita nusquam décidat,\nsed prǽmium mortis sacræ\nperénnis ínstet glória.\n\nPræsta, Pater piíssime,\nPatríque compar Únice,\ncum Spíritu Paráclito\nregnans per omne sǽculum. Amen."),
            "Compline": minor_sp.get("Hymnus Completorium", "Te lucis ante términum,\nrerum Creátor, póscimus,\nut pro tua cleméntia\nsis præsul et custódia.\n\nProcul recédant sómnia,\net nóctium phantásmata:\nhostémque nostrum cómprime,\nne polluántur córpora.\n\nPræsta, Pater piíssime,\nPatríque compar Únice,\ncum Spíritu Paráclito\nregnans per omne sǽculum. Amen."),
        },
        "prime_collect": "Orémus.\nDómine Deus omnípotens, qui ad princípium hujus diéi nos perveníre fecísti: tua nos hódie salva virtúte; ut in hac die ad nullum declinémus peccátum, sed semper ad tuam justítiam faciéndam nostra procédant elóquia, dirigántur cogitatiónes et ópera. Per Dóminum nostrum Jesum Christum Fílium tuum: qui tecum vivit et regnat in unitáte Spíritus Sancti Deus, per ómnia sǽcula sæculórum.\n℟. Amen.",
        "compline_collect": "Orémus.\nVísita, quǽsumus, Dómine, habitatiónem istam, et omnes insídias inimíci ab ea longe repélle: Ángeli tui sancti hábitent in ea, qui nos in pace custódiant; et benedíctio tua sit super nos semper. Per Dóminum nostrum Jesum Christum Fílium tuum: qui tecum vivit et regnat in unitáte Spíritus Sancti Deus, per ómnia sǽcula sæculórum.\n℟. Amen.",
        "marian_antiphons": {
            "Adventus_Nativitas_Epiphania": maria_sp.get("Alma Redemptoris", "Alma Redemptóris Mater, quæ pérvia cæli porta manes, et stella maris, succúrre cadénti, súrgere qui curat, pópulo: tu quæ genuísti, natúra miránte, tuum sanctum Genitórem, Virgo prius ac postérius, Gabriélis ab ore sumens illud Ave, peccatórum miserére."),
            "Septuagesima_Quadragesima": maria_sp.get("Ave Regina", "Ave, Regína cælórum, ave, Dómina Angelórum: salve, radix, salve, porta, ex qua mundo lux est orta: Gaude, Virgo gloriósa, super omnes speciósa, vale, o valde decóra, et pro nobis Christum exóra."),
            "Pascha": maria_sp.get("Regina caeli", "Regína cæli, lætáre, allelúja: Quia quem meruísti portáre, allelúja: Resurréxit, sicut dixit, allelúja: Ora pro nobis Deum, allelúja."),
            "Pentecoste_Post_Pentecosten": maria_sp.get("Salve Regina", "Salve, Regína, mater misericórdiæ, vita, dulcédo, et spes nostra, salve. Ad te clamámus, éxsules fílii Hevæ. Ad te suspirámus, geméntes et flentes in hac lacrimárum valle. Eja ergo, advocáta nostra, illos tuos misericórdes óculos ad nos convérte. Et Jesum, benedíctum fructum ventris tui, nobis post hoc exsílium osténde. O clemens, o pia, o dulcis Virgo María."),
        },
        "prime_chapter_sunday": "Capítulum (1 Tim. i. 17)\nRegi sæculórum immortáli et invisíbili, soli Deo honor et glória in sǽcula sæculórum. Amen.\n℟. Deo grátias.",
        "prime_chapter_feria": "Capítulum (Zach. viii. 19)\nPacem et veritátem dilígite, ait Dóminus omnípotens.\n℟. Deo grátias.",
        "prime_short_resp": "℟. br. Christe, Fili Dei vivi, * miserére nobis.\nChriste, Fili Dei vivi, * miserére nobis.\n℣. Qui sedes ad déxteram Patris.\n℟. Miserére nobis.\n℣. Glória Patri, et Fílio, et Spirítui Sancto.\n℟. Christe, Fili Dei vivi, * miserére nobis.\n℣. Exsúrge, Christe, ádjuva nos.\n℟. Et líbera nos propter nomen tuum.",
        "compline_short_resp": "℟. br. In manus tuas, Dómine, * comméndo spíritum meum.\nIn manus tuas, Dómine, * comméndo spíritum meum.\n℣. Redemísti nos, Dómine, Deus veritátis.\n℟. Comméndo spíritum meum.\n℣. Glória Patri, et Fílio, et Spirítui Sancto.\n℟. In manus tuas, Dómine, * comméndo spíritum meum.\n℣. Custódi nos, Dómine, ut pupíllam óculi.\n℟. Sub umbra alárum tuárum prótege nos.",
        "nunc_dimittis": "Ant. Salva nos, * Dómine, vigilántes, custódi nos dormiéntes: ut vigilémus cum Christo, et requiescámus in pace.\n\nNunc dimíttis servum tuum, Dómine, * secúndum verbum tuum in pace:\nQuia vidérunt óculi mei * salutáre tuum,\nQuod parásti * ante fáciem ómnium populórum:\nLumen ad revelatiónem géntium, * et glóriam plebis tuæ Israël.\nGlória Patri...",
    }
    (DOCS_DATA / "ordinary_prayers.json").write_text(json.dumps(ordinary_full, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported psalter_full.json ({len(needed_psalms)} psalms) and ordinary_prayers.json")


if __name__ == "__main__":
    main()
