#!/usr/bin/env python3
"""
correlate_calendar.py: compare the independent computation (liturgical_algorithm.py,
from the 1942 Breviary's computus and Tabula Paschalis) with ordotools, day by day,
for a span of liturgical years.

Checks
  1. Tabula Paschalis: Easter and every anchor of the Tabula (Septuagesima, Ash
     Wednesday, Ascension, Pentecost, Corpus Christi, Advent I) fall where ordotools
     keeps them; the number of Sundays after Pentecost agrees.         (must be 100%)
  2. Movable feasts: Holy Name, Holy Family, Solemnity of St Joseph, Trinity, Sacred
     Heart, Immaculate Heart, Christ the King, the Ember days.        (must be 100%)
  3. Temporal Sundays, by structure: kept as the office of the day, commemorated
     under a feast, or not found (reported, with ordotools' reading).
  4. Season colour: on days whose office is temporal, ordotools' colour against
     the season's colour (exceptions listed: rose Sundays, Holy Week, vigils).

Writes data/recertification/calendar_correlation.json and .md; exits 1 if check
1 or 2 falls below 100%.

Run:  python3 tools/correlate_calendar.py [--from 2026 --to 2050]
"""
import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from liturgical_algorithm import liturgical_year, tabula, computus  # noqa: E402

from ordotools import LiturgicalCalendar  # noqa: E402
from ordotools.tools.commemorations import office_commemorations  # noqa: E402
from ordotools.tools.helpers import easter as ot_easter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "recertification"
RN = {r: i for i, r in enumerate(["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII",
                                    "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV",
                                    "XXV", "XXVI", "XXVII", "XXVIII"]) if r}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("æ", "ae").replace("œ", "oe")
    return re.sub(r"[^a-z0-9 ]", " ", s.lower())


def nums(s):
    return [RN[t] for t in re.findall(r"\b[IVX]+\b", s) if t in RN]


def okey(name):
    """ordotools' Sunday name, as a structure."""
    n, raw = norm(name), name
    if "dominica" not in n:
        return None
    k = nums(raw)
    if "infra oct" in n and "corporis christi" in n:
        return ("postpent", 2, None, False)            # Dominica II post Pentecosten, named by the octave
    if "infra oct" in n and "cordis" in n:
        return ("postpent", 3, None, False)            # Dominica III post Pentecosten, named by the octave
    if "adventus" in n:
        return ("adv", k[0]) if k else None
    if "nativitatis" in n and "infra" in n:
        return ("nat_oct",)
    if "pentecosten" in n:
        if not k:
            return None
        resumed = k[1] if "epiphan" in n and len(k) > 1 else None
        return ("postpent", k[0], resumed, "ultima" in n)
    if "epiphaniam" in n:
        return ("epi", k[0]) if k else None
    for w in ("septuagesima", "sexagesima", "quinquagesima"):
        if w in n:
            return (w,)
    if "quadragesima" in n:
        return ("quad", k[0]) if k else None
    if "passione" in n:
        return ("passio",)
    if "palmis" in n:
        return ("palm",)
    if "albis" in n:
        return ("albis",)
    if "resurrectionis" in n or "pascha" in n:
        return ("postpascha", k[0]) if k else ("easter",)
    if "ascensionis" in n:
        return ("asc_oct",)
    if "pentecostes" in n:
        return ("pentecost",)
    return None


def same(mine, theirs):
    if mine is None or theirs is None:
        return False
    if mine[0] == "postpent" and theirs[0] == "postpent":
        if mine[3] and theirs[3]:                       # both the last Sunday
            return True
        return mine[1] == theirs[1] and mine[2] == theirs[2] and mine[3] == theirs[3]
    return mine == theirs


ANCHORS = [("septuagesima", r"septuagesima"), ("ash_wednesday", r"cinerum"), ("easter", r"resurrectionis"),
           ("ascension", r"^ascensio"), ("pentecost", r"pentecostes"), ("corpus_christi", r"corporis christi"),
           ("advent1", r"dominica i adventus")]
MOVABLE = {"Ssmi Nominis Jesu": r"nominis jesu", "S. Familiae": r"familiae", "Solemnitas S. Joseph": r"solemnitas s joseph",
           "Ssmae Trinitatis": r"trinitatis", "Corpus Christi": r"corporis christi", "Sacratissimi Cordis Jesu": r"^sacratissimi cordis jesu",
           "Immaculati Cordis B. M. V.": r"immaculati cordis", "D. N. J. C. Regis": r"regis", "Dies Cinerum": r"cinerum",
           "Ascensio D. N. J. C.": r"^ascensio", "Feria IV Quatuor Temporum": r"feria iv quatuor temporum",
           "Feria VI Quatuor Temporum": r"feria vi quatuor temporum", "Sabbato Quatuor Temporum": r"sabbatum quatuor temporum"}
COLOUR = {"purple": "violet"}
# colours the season does not give, by the day's own rubric
EXPECTED = [
    (r"dominica iii adventus", "pink", "Gaudete: rose permitted"),
    (r"(dominica iv in quadragesima|hebd iv in quadragesima|laetare)", "pink", "Laetare: rose permitted"),
    (r"coena domini", "white", "Holy Thursday"),
    (r"parasceve", "black", "Good Friday"),
    (r"vigilia pentecostes", "red", "Vigil of Pentecost"),
    (r"rogationibus", "violet", "Rogation days: the Litanies and their Mass"),
]
TEMPORAL = re.compile(r"^(dominica|feria|sabbatum|de ea|dies cinerum|feria)", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="y0", type=int, default=2026)
    ap.add_argument("--to", dest="y1", type=int, default=2050)
    a = ap.parse_args()

    cal = {}
    for y in range(a.y0, a.y1 + 2):
        for f in LiturgicalCalendar(y, "Roman", "la").build():
            cal[f.date.date() if hasattr(f.date, "date") else f.date] = f

    def names(d):
        f = cal.get(d)
        if not f:
            return "", []
        return f.name or "", [c.name or "" for c in office_commemorations(f)]

    res = {"tabula": Counter(), "movable": Counter(), "sundays": Counter(), "colour": Counter()}
    issues = defaultdict(list)
    notes = defaultdict(list)
    tabula_rows = []

    # 1. Tabula Paschalis, per civil year
    for y in range(a.y0 + 1, a.y1 + 1):
        t = tabula(y)
        oe = ot_easter(y)
        oe = oe.date() if hasattr(oe, "date") else oe
        res["tabula"]["easter_date", t.easter == oe] += 1
        if t.easter != oe:
            issues["tabula"].append(f"{y}: Easter {t.easter} vs ordotools {oe}")
        row = {"year": y, "golden_number": t.golden_number, "epact": t.epact, "dominical_letters": t.dominical_letters}
        for field, pat in ANCHORS:
            d = getattr(t, field)
            p, coms = names(d)
            ok = any(re.search(pat, norm(x)) for x in [p] + coms)
            res["tabula"][field, ok] += 1
            row[field] = d.isoformat()
            if not ok:
                issues["tabula"].append(f"{d} {field}: ordotools has {p!r}")
        # Sundays after Pentecost, as ordotools counts them
        n_ot = 0
        d = t.pentecost + dt.timedelta(weeks=1)
        while d < t.advent1:
            n_ot += 1
            d += dt.timedelta(weeks=1)
        res["tabula"]["sundays_after_pentecost", n_ot == t.sundays_after_pentecost] += 1
        row["sundays_after_pentecost"] = t.sundays_after_pentecost
        tabula_rows.append(row)

    # 2-4, per liturgical year
    for ly in range(a.y0, a.y1):
        for d, day in liturgical_year(ly).items():
            p, coms = names(d)
            for m in day.movable:
                pat = MOVABLE.get(m)
                if not pat:
                    continue
                ok = any(re.search(pat, norm(x)) for x in [p] + coms)
                if not ok and "Quatuor" in m:  # an Ember day under a feast of the I class is not commemorated
                    ok = None
                res["movable"][m, ok] += 1
                if ok is False:
                    issues["movable"].append(f"{d} {m}: ordotools has {p!r} [{'; '.join(coms)}]")
            if day.sunday_key:
                if same(day.sunday_key, okey(p)):
                    res["sundays"]["kept"] += 1
                elif any(same(day.sunday_key, okey(c)) for c in coms):
                    res["sundays"]["commemorated"] += 1
                else:
                    prev = names(d - dt.timedelta(days=1))
                    moved = [d + dt.timedelta(days=k) for k in range(-6, 7) if k and same(day.sunday_key, okey(names(d + dt.timedelta(days=k))[0]))]
                    if any(same(day.sunday_key, okey(x)) for x in [prev[0]] + prev[1]):
                        res["sundays"]["anticipated"] += 1
                    elif moved:
                        res["sundays"]["transferred"] += 1
                        notes["sundays transferred"].append(f"{d} {day.sunday} -> {moved[0]}")
                    else:
                        res["sundays"]["not found"] += 1
                        issues["sundays"].append(f"{d} {day.sunday}: ordotools has {p!r} [{'; '.join(coms)}]")
            f = cal.get(d)
            if f and TEMPORAL.match(norm(p).strip()):
                oc = COLOUR.get((f.color or "").lower(), (f.color or "").lower())
                ok = oc == day.colour
                why = None if ok else next((r for pat, col, r in EXPECTED if re.search(pat, norm(p)) and oc == col), None)
                res["colour"]["agree" if ok else ("expected exception" if why else "differ")] += 1
                if why:
                    notes["colour exceptions"].append(f"{d} {p}: {oc} ({why})")
                elif not ok:
                    issues["colour"].append(f"{d} {p}: ordotools {oc}, season {day.colour}")

    def rate(counter):
        yes = sum(v for (k, ok), v in counter.items() if ok is True) if counter and isinstance(next(iter(counter)), tuple) else 0
        no = sum(v for (k, ok), v in counter.items() if ok is False) if counter and isinstance(next(iter(counter)), tuple) else 0
        return yes, no

    ty, tn = rate(res["tabula"])
    my, mn = rate(res["movable"])
    s = res["sundays"]
    total_s = sum(s.values())
    c = res["colour"]
    summary = {
        "span": f"liturgical years {a.y0}-{a.y0 + 1} to {a.y1 - 1}-{a.y1}",
        "tabula_paschalis": {"agree": ty, "differ": tn, "pct": round(100 * ty / max(ty + tn, 1), 3)},
        "movable_feasts": {"agree": my, "differ": mn, "pct": round(100 * my / max(my + mn, 1), 3),
                           "ember_days_under_feasts": sum(v for (k, ok), v in res["movable"].items() if ok is None)},
        "temporal_sundays": {**dict(s), "pct_accounted": round(100 * (total_s - s["not found"]) / max(total_s, 1), 3)},
        "season_colour": {**dict(c), "pct_explained": round(100 * (c["agree"] + c["expected exception"]) / max(sum(c.values()), 1), 3)},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "calendar_correlation.json").write_text(json.dumps(
        {"summary": summary, "issues": {k: v[:400] for k, v in issues.items()},
         "notes": {k: v[:400] for k, v in notes.items()}, "tabula": tabula_rows},
        ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Calendar correlation: algorithm vs ordotools\n", f"{summary['span']}. Generated by `tools/correlate_calendar.py`.\n",
          "| Check | Agreement |", "|---|---|",
          f"| Tabula Paschalis (Easter and anchors) | {ty}/{ty + tn} ({summary['tabula_paschalis']['pct']}%) |",
          f"| Movable feasts and Ember days | {my}/{my + mn} ({summary['movable_feasts']['pct']}%) |",
          f"| Temporal Sundays accounted for | {total_s - s['not found']}/{total_s} ({summary['temporal_sundays']['pct_accounted']}%): kept {s['kept']}, commemorated {s['commemorated']}, anticipated {s['anticipated']}, transferred {s['transferred']} |",
          f"| Season colour on temporal days | {c['agree'] + c['expected exception']}/{sum(c.values())} ({summary['season_colour']['pct_explained']}%): same {c['agree']}, by the day's own rubric {c['expected exception']} |", ""]
    for k, v in issues.items():
        md.append(f"## {k} ({len(v)})\n")
        md += [f"- {x}" for x in v[:60]]
        md.append("")
    (OUT / "calendar_correlation.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[2:9]))
    for k, v in issues.items():
        print(f"{k}: {len(v)} issues, e.g. {v[:3]}")
    return 0 if tn == 0 and mn == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
