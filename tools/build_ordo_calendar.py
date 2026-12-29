#!/usr/bin/env python3
"""
build_ordo_calendar.py: the day's Office, as ordotools orders it.

Writes, for the reader:
  docs/data/calendar/<YYYY>.json  one file per liturgical year (Advent I of YYYY to the eve of the next)
  docs/data/calendar/index.json   the years on hand, the span covered, and the correlation summary
  docs/data/rubrics.json          the rubric paragraphs cited
The default window rolls with the date: from the liturgical year before the current
one to four years ahead, so the reader always has four years in hand.

For every day it takes the office that ordotools' LiturgicalCalendar settles
(occurrence, concurrence, commemorations) and the ordo lines of
ordotools.tools.office_lines (Divino Afflatu rubrics, before 1955), and turns
each line into what the reader assembles: which psalter day each Hour takes,
Matins' shape, Prime's Preces and Athanasian Creed, the Suffrage, I or II
Vespers and of which office, Compline A or B, the hymn doxology and the
changed versicle at Prime. Every decision keeps the rubric paragraphs ordotools
cites (DA = Additiones et Variationes, 1911; RG = Rubricae Generales), and
rubrics.json carries their Latin and English text (Divinum Officium, MIT), with
the page of the 1942 Pars Hiemalis where the paragraph was found.

Run:  python3 tools/build_ordo_calendar.py [--from 2026 --to 2031]   (Advent years)
Needs ordotools importable (pip install -e <ordotools clone>, or set
ORDOTOOLS_ROOT to a clone) and, for the rubric texts, its docs/rubrics folder.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
import front_matter

ROOT = Path(__file__).resolve().parent.parent
DOCS_DATA = ROOT / "docs" / "data"
for cand in (os.environ.get("ORDOTOOLS_ROOT"), "/Users/danielmichael/Desktop/ordotools-master"):
    if cand and Path(cand).exists():
        sys.path.insert(0, cand)
        break

from ordotools import LiturgicalCalendar  # noqa: E402
from ordotools.tools.office_lines import office_lines  # noqa: E402
from ordotools.tools.commemorations import office_commemorations  # noqa: E402
from ordotools.tools.helpers import easter  # noqa: E402

SEASON_EN = {"Adventus": "Advent", "Nativitas": "Christmastide", "Epiphania": "the Time after Epiphany",
             "Septuagesima_Quadragesima": "Septuagesima and Lent", "Pascha": "Paschaltide",
             "Pentecoste_Post_Pentecosten": "the Time after Pentecost"}
WEEKDAY_LA = ["Feria II", "Feria III", "Feria IV", "Feria V", "Feria VI", "Sabbato", "Dominica"]  # Monday first

# Rank words of the ordotools data, written out in full
RANK_WORDS = [
    (r"\bd I cl\b", "Duplex I classis"), (r"\bd II cl\b", "Duplex II classis"),
    (r"\bdm\b", "Duplex majus"), (r"\bsd\b", "Semiduplex"), (r"\bd\b", "Duplex"),
    (r"\bs\b", "Simplex"), (r"\bVig privil I cl\b", "Vigilia privilegiata I classis"),
    (r"\bVig privil II cl\b", "Vigilia privilegiata II classis"), (r"\bVig\b", "Vigilia"),
    (r"\bI cl\b", "I classis"), (r"\bII cl\b", "II classis"), (r"\bcl\b", "classis"),
    (r"\bcum Oct privil\b", "cum Octava privilegiata"), (r"\bcum Oct\b", "cum Octava"),
    (r"\bOct\b", "Octava"), (r"\bprivil\b", "privilegiata"), (r"\bord\b", "ordinis"),
    (r"\bcomm\b", "communis"), (r"\bf\b", "Feria"), (r"\bmaj\b", "major"), (r"\bmin\b", "minor"),
]
DOX = {"Qui natus es": "nat", "Qui apparuisti": "epi", "Deo Patri": "pasch", "Qui victor": "asc", "Qui te revelas": "transf"}
MTV_BY_DOX = {"nat": "Nat", "epi": "Epi", "pasch": "Pasch", "asc": "Asc", "transf": None}
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI",
         "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX",
         "XXX", "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII"]


def tidy_name(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"\bDNJC\b", "D. N. J. C.", s)
    s = re.sub(r"\bS\s", "S. ", s)
    s = re.sub(r"\bSS\s", "SS. ", s)
    s = re.sub(r"\bB\s", "B. ", s)
    s = re.sub(r"\bBMV\b", "B. M. V.", s)
    s = re.sub(r"\bAp\b", "Apostoli", s)
    s = re.sub(r"\bEv\b", "Evangelistæ", s)
    s = re.sub(r"\bSs\b", "SS.", s)
    s = re.sub(r"\bEM\b", "Episcopi et Martyris", s)
    s = re.sub(r"\bMm\b", "Martyrum", s)
    s = re.sub(r"\bEC\b", "Episcopi et Confessoris", s)
    s = re.sub(r"\bEcD\b", "Ecclesiæ Doctoris", s)
    s = re.sub(r"\binfra Oct\.?\s", "infra Octavam ", s)
    s = re.sub(r"\bOct\.?\s", "Octava ", s)
    s = re.sub(r"\bConcept Immac\b", "Conceptionis Immaculatæ", s)
    s = re.sub(r"\bImmac\b", "Immaculatæ", s)
    if re.match(r"(S\.|SS\.|B\.)\s", s):  # a trailing C, M or V on a saint's title
        s = re.sub(r"\sC$", " Confessoris", s)
        s = re.sub(r"\sM$", " Martyris", s)
        s = re.sub(r"\sV$", " Virginis", s)
        s = re.sub(r"\sVM$", " Virginis et Martyris", s)
        s = re.sub(r"\sPC$", " Papæ et Confessoris", s)
    return re.sub(r"\s+", " ", s)


def rank_la(code: str) -> str:
    out = re.sub(r",?\s*mtv\b", "", code or "").strip()
    if out in ("feria", "f"):
        return "Feria"
    if out == "v":
        return "Vigilia"
    for pat, rep in RANK_WORDS:
        out = re.sub(pat, rep, out)
    return re.sub(r"\s+", " ", out).strip()


def colour(c: str) -> str:
    c = (c or "").lower()
    return {"purple": "violet", "rose": "rose"}.get(c, c)


def advent_sunday(y: int) -> dt.date:
    xmas = dt.date(y, 12, 25)
    return xmas - dt.timedelta(days=((xmas.weekday() + 1) % 7 or 7) + 21)


def season_of(d: dt.date) -> str:
    e = easter(d.year)
    e = e.date() if hasattr(e, "date") else e
    septuagesima = e - dt.timedelta(days=63)
    pentecost = e + dt.timedelta(days=49)
    # Advent: from the Sunday nearest St Andrew (27 Nov to 3 Dec) to 24 Dec
    xmas = dt.date(d.year, 12, 25)
    advent1 = xmas - dt.timedelta(days=((xmas.weekday() + 1) % 7 or 7) + 21)
    if advent1 <= d < xmas:
        return "Adventus"
    if d >= xmas or d < dt.date(d.year, 1, 6):
        return "Nativitas"
    if d < septuagesima:
        return "Epiphania"
    if d < e:
        return "Septuagesima_Quadragesima"
    if d <= pentecost + dt.timedelta(days=6):
        return "Pascha"
    return "Pentecoste_Post_Pentecosten"


def build_calendars(years):
    la, en, idname_la, idname_en = {}, {}, {}, {}
    for y in years:
        for lang, store, names in (("la", la, idname_la), ("en", en, idname_en)):
            for f in LiturgicalCalendar(y, "Roman", lang).build():
                d = f.date.date() if hasattr(f.date, "date") else f.date
                store[d] = f
                names.setdefault(str(f.id), f.name)
                for c in office_commemorations(f):
                    names.setdefault(str(c.id), c.name)
    return la, en, idname_la, idname_en


def ids_after(text: str, word: str):
    return re.findall(rf"\b{word} (\S+)", text)


def is_psalter_sunday(f, xid: str = "") -> bool:
    """A Sunday whose Vespers take the Psalter (I: Saturday's psalms, II: Sunday's).
    Sundays within the Lord's octaves take the feast's own (DA.1.2)."""
    name = f.name or ""
    if re.search(r"infra Oct", name, re.I):
        return False
    return xid == "Dom" or name.startswith("Dominica")


def scheme_of(line) -> str | None:
    return line.text if line.text in ("A", "B") else None


def main():
    ap = argparse.ArgumentParser()
    today = dt.date.today()
    current = today.year if today >= advent_sunday(today.year) else today.year - 1
    ap.add_argument("--from", dest="y0", type=int, default=current - 1)
    ap.add_argument("--to", dest="y1", type=int, default=current + 4)
    a = ap.parse_args()
    start, end = advent_sunday(a.y0), advent_sunday(a.y1 + 1) - dt.timedelta(days=1)
    la, en, idname_la, idname_en = build_calendars(range(start.year, end.year + 2))

    def name_for(xid: str, office=None, lang="la"):
        if xid == "Dom" and office is not None:
            return tidy_name((la if lang == "la" else en)[office.date.date() if hasattr(office.date, "date") else office.date].name)
        table = idname_la if lang == "la" else idname_en
        return tidy_name(table.get(xid, xid.replace("_", " ")))

    cited = set()
    days = {}
    d = start
    while d <= end:
        f, fe, nxt = la[d], en[d], la[d + dt.timedelta(days=1)]
        ol = office_lines(f, nxt)
        ol_next = office_lines(nxt, la[d + dt.timedelta(days=2)])
        wk = WEEKDAY_LA[d.weekday()]
        sch = scheme_of(ol.scheme)
        cite = {}

        def keep(k, line):
            cs = list(line.citations) if line else []
            cited.update(cs)
            if cs:
                cite[k] = cs

        for k in ("scheme", "matins", "lauds", "prime", "suffrages", "vespers", "compline", "doxology"):
            keep(k, getattr(ol, k))
        undecided = {k: getattr(ol, k).text.removeprefix("undecided: ")
                     for k in ("scheme", "matins", "compline") if getattr(ol, k) and getattr(ol, k).basis == "undecided"}

        m = re.match(r"(\d+) Noct, (\d+) ps, (\d+) lect", ol.matins.text)
        matins = {"nocturns": int(m[1]), "psalms": int(m[2]), "lessons": int(m[3])} if m else None
        lauds_coms = [{"la": name_for(x), "en": name_for(x, lang="en")} for x in ids_after(ol.lauds.text, "com") if name_for(x)]
        ptxt = ol.prime.text
        prime = {"preces": "dominicales" if "Preces Dom" in ptxt else "feriales" if "Preces fer" in ptxt else None,
                 "athanasian": "Symb Ath" in ptxt}
        stxt = ol.suffrages.text
        suffrage = "cruce" if "Cruce" in stxt else "omnes" if stxt.startswith("Suff") else None

        vt = ol.vespers.text
        vm = re.match(r"(2 )?Vesp de (\S+)", vt)
        second = bool(vm and vm[1])
        office = f if second else nxt
        of_id = vm[2] if vm else str(office.id)
        if is_psalter_sunday(office, of_id):
            vps = "Dominica" if second else "Sabbato"
        else:
            vsch = sch if second else scheme_of(ol_next.scheme)
            vps = "festum" if vsch == "A" else (wk if vsch == "B" else None)
        vespers = {"n": 2 if second else 1, "of": {"la": name_for(of_id, office), "en": name_for(of_id, office, "en")},
                   "coms": [{"la": name_for(x), "en": name_for(x, lang="en")} for x in ids_after(vt, "com")],
                   "psalter": vps}

        ctxt = ol.compline.text
        cpl = "A" if ctxt == "Cpl A" else "B" if ctxt == "Cpl B" else None

        dox = {"day": None, "evening": None}
        if ol.doxology:
            parts = ol.doxology.text.split("; ab Vesp ")
            first = parts[0].removeprefix("dox ").strip()
            dox["day"] = DOX.get(first)
            dox["evening"] = DOX.get(parts[1].removeprefix("dox ").strip()) if len(parts) > 1 else dox["day"]
        season = season_of(d)
        pent = easter(d.year)
        pent = (pent.date() if hasattr(pent, "date") else pent) + dt.timedelta(days=49)
        for k in ("day", "evening"):
            if dox[k] == "pasch" and pent <= d <= pent + dt.timedelta(days=6):
                dox[k] = "pent"
        # Prime's short responsory: the third versicle changes with the seasonal
        # doxology (RG.20.4-7, as the Psalter prints it), or where ordotools marks (mtv)
        mtv = MTV_BY_DOX.get(dox["day"] or "")
        if ol.mtv and not mtv:
            mtv = {"Adventus": "Adv"}.get(season)

        little = "Dominica" if sch == "A" else (wk if sch == "B" else None)
        days[d.isoformat()] = {
            "date": d.isoformat(),
            "weekday": d.strftime("%A"),
            "season": season,
            "primary": {
                "id": str(f.id),
                "title": tidy_name(f.name) if (f.name or "").strip() not in ("", "De ea") else wk,
                "title_en": "" if re.match(r"(De |Diei |Dominica |Feria |Sabbato )", fe.name or "") else tidy_name(fe.name) if (f.name or "").strip() not in ("", "De ea")
                else f"{d.strftime('%A')} in {SEASON_EN.get(season, season)}",
                "rank": rank_la(f.rank_verbose), "rank_code": f.rank_verbose, "rank_num": f.rank_numeric,
                "color": colour(f.color),
            },
            "commemorations": [{"title": tidy_name(c.name), "title_en": tidy_name(e.name)}
                               for c, e in zip(office_commemorations(f), office_commemorations(fe)) if (c.name or "").strip()],
            "office": {
                "scheme": sch, "matins": matins, "lauds_coms": lauds_coms, "prime": prime,
                "suffrage": suffrage, "vespers": vespers, "compline": cpl, "doxology": dox, "mtv": mtv,
                "psalter": {"Lauds": little, "Prime": little, "Terce": little, "Sext": little, "None": little,
                            "Vespers": vps, "Compline": "Dominica" if cpl == "A" else (wk if cpl == "B" else None)},
                "cite": cite, "undecided": undecided,
            },
        }
        d += dt.timedelta(days=1)

    out_dir = DOCS_DATA / "calendar"
    out_dir.mkdir(parents=True, exist_ok=True)
    years = []
    for y in range(a.y0, a.y1 + 1):
        lo, hi = advent_sunday(y), advent_sunday(y + 1) - dt.timedelta(days=1)
        chunk = {k: v for k, v in days.items() if lo.isoformat() <= k <= hi.isoformat()}
        (out_dir / f"{y}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        years.append({"year": y, "label": f"{y}–{str(y + 1)[2:]}", "start": lo.isoformat(), "end": hi.isoformat(), "file": f"{y}.json"})
    # keep years built earlier, so the window only ever grows
    idx_path = out_dir / "index.json"
    old = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}
    have = {e["year"]: e for e in old.get("years", []) if (out_dir / e["file"]).exists()}
    have.update({e["year"]: e for e in years})
    corr = ROOT / "data" / "recertification" / "calendar_correlation.json"
    summary = json.loads(corr.read_text(encoding="utf-8")).get("summary") if corr.exists() else None
    ys = [have[k] for k in sorted(have)]
    idx = {"generated": dt.date.today().isoformat(), "first": ys[0]["start"], "last": ys[-1]["end"], "years": ys,
           "source": "ordotools LiturgicalCalendar + office_lines (Divino Afflatu rubrics)", "correlation": summary}
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    old_single = DOCS_DATA / "calendar.json"
    if old_single.exists():
        old_single.unlink()
    rp = DOCS_DATA / "rubrics.json"
    if rp.exists():  # cited paragraphs from years built earlier stay
        cited.update(k for k in json.loads(rp.read_text(encoding="utf-8")) if not k.startswith("_"))
    rubrics = rubric_texts(sorted(cited))
    rubrics["_source"] = {"ref": "Rubric texts (Latin and English): Divinum Officium, MIT licence, as shipped in ordotools docs/rubrics. Citations and the ordo: ordotools (GPL-3.0), Divino Afflatu rubrics."}
    (DOCS_DATA / "rubrics.json").write_text(json.dumps(rubrics, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"calendar/: {len(years)} liturgical years built ({start} to {end}); index covers {idx['first']} to {idx['last']}; "
          f"rubrics.json: {len(rubrics) - 1} paragraphs")


# ——— rubric paragraphs ———

def _norm(s: str) -> list:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = s.replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")
    return re.findall(r"[a-z]+", s)


def _shingles(words, n=4):
    return {" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def rubric_texts(keys):
    import ordotools
    rub_dir = None
    for base in (Path(ordotools.__file__).resolve().parent.parent, Path(os.environ.get("ORDOTOOLS_ROOT", "."))):
        if (base / "docs" / "rubrics").exists():
            rub_dir = base / "docs" / "rubrics"
            break
    out = {}
    if not rub_dir:
        return {k: {"ref": k} for k in keys}
    paras, titles = {}, {}
    for fn in ("part_A_additiones_DA.md", "part_B_rubricae_generales_RG.md"):
        cur = None
        for ln in (rub_dir / fn).read_text(encoding="utf-8").splitlines():
            t = re.match(r"## ((?:DA|RG)\.\d+) (.*)", ln)
            if t:
                titles[t[1]] = t[2].strip()
                continue
            mk = re.match(r"\*\*((?:DA|RG)\.\d+\.\d+)\*\*", ln)
            if mk:
                cur = mk[1]
                paras[cur] = {}
                continue
            if cur and ln.startswith("- LA:"):
                paras[cur]["la"] = ln[5:].strip()
            elif cur and ln.startswith("- EN:"):
                paras[cur]["en"] = ln[5:].strip()
    pages = _breviary_pages()
    for k in keys:
        m = re.match(r"(DA|RG)\.(\d+)\.(\d+)$", k)
        if not m:
            out[k] = {"ref": k}
            continue
        book = "Additiones et Variationes in Rubricis Breviarii (1911)" if m[1] == "DA" else "Rubricae Generales Breviarii"
        p = paras.get(k, {})
        work = "Additiones et Variationes in Rubricis Breviarii" if m[1] == "DA" else "Rubricae Generales Breviarii"
        entry = {"ref": f"{book}, tit. {ROMAN[int(m[2])]}, n. {m[3]}", "work": work, "year": "1911" if m[1] == "DA" else "",
                 "pin": f"tit. {ROMAN[int(m[2])]}, n. {m[3]}", "id": k, "title": titles.get(f"{m[1]}.{m[2]}", ""),
                 "la": p.get("la", ""), "en": p.get("en", "")}
        if p.get("la") and pages:
            sh = _shingles(_norm(p["la"]))
            best = max(pages, key=lambda pg: len(sh & pg[1]) / (len(sh) or 1))
            score = len(sh & best[1]) / (len(sh) or 1)
            if score >= 0.2:
                entry["page"] = f"Breviarium Romanum 1942, Pars Hiemalis, p. {best[0]}"
                entry["page_no"] = best[0]
        out[k] = entry
    return out


def _breviary_pages():
    try:
        secs = json.loads((DOCS_DATA / "sections.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    out = []
    for s in secs:
        if s.get("id") != "instructionals":
            continue
        for e in s.get("entries", []):
            out.append((e["page"], _shingles(_norm(front_matter.plain(e["blocks"])))))
    return out


if __name__ == "__main__":
    main()
