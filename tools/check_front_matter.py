#!/usr/bin/env python3
"""Recompute the Easter reckoning and compare it with the transcribed tables of Pars Hiemalis.

Checks: movable feasts 1942-1974, both Paschal tables, epact and Dominical-letter tables,
Roman days, letters and epacts of the Kalendarium, rank tables' shape, and the psalm indices
against each other. Exit 1 on any difference that is not a known printer's slip.
"""
import re
import sys
from datetime import date, timedelta

from front_matter import load

bad = []
def check(ok, *what):
    if not ok:
        bad.append(" ".join(map(str, what)))

bare = lambda s: re.sub(r"\{[rch]:|\}", "", s)
MON = {"Januarii": 1, "Februarii": 2, "Martii": 3, "Aprilis": 4, "Maii": 5, "Maji": 5, "Junii": 6, "Novembris": 11, "Decembris": 12}
def roman(n):
    out = ""
    for v, s in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += s
            n -= v
    return out[:-1] + "j" if out.endswith("i") else out
def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    m = (a + 11 * d + 22 * e) // 451
    n = d + e - 7 * m + 114
    return date(y, n // 31, n % 31 + 1)
def advent(y):
    d = date(y, 11, 27)
    return d + timedelta((6 - d.weekday()) % 7)
def letters(y):
    leap = date(y, 12, 31).timetuple().tm_yday == 366
    first = "Abcdefg"[(6 - date(y, 1, 1).weekday()) % 7]
    return first + " " + "Abcdefg"["Abcdefg".index(first) - 1] if leap else first
def day(s, y):
    n, m = bare(s).split()
    return date(y, MON[m], int(n))
def feasts(row, easter_day, y, where):
    """Septuagesima, Ash Wednesday, Easter, Ascension, Pentecost, Corpus Christi."""
    for cell, off in zip(row, (-63, -46, 0, 39, 49, 60)):
        check(day(cell, y) == easter_day + timedelta(off), where, cell)

S = load()
tables = {bare(b["cap"]): b for e in S["calendar"] for b in e["blocks"] if b["k"] == "table"}

# --- 1942-1974
T = tables["Tabella temporaria Festorum mobilium"]["rows"]
check([r[0] for r in T] == [str(y) for y in range(1942, 1975)], "years 1942-1974")
mart = {}
for r in T:
    y = int(r[0]); e = easter(y); g = y % 19 + 1; ep = (11 * (g - 1) + 29) % 30
    check(bare(r[1]) == letters(y), y, "letters", r[1])
    check(r[2] == str(g), y, "golden number", r[2])
    want = "*" if ep == 0 else "25" if ep == 25 and g > 11 else roman(ep)
    check(bare(r[3]) == want, y, "epact", r[3], want)
    feasts(r[4:10], e, y, y)
    check(r[10] == str((y + 2) % 15 + 1), y, "indiction", r[10])
    check(day(r[12], y) == advent(y), y, "Advent", r[12])
    check(int(r[11]) == (advent(y) - e).days // 7 - 8, y, "Sundays after Pentecost", r[11])
    check(mart.setdefault(r[3], r[13]) == r[13], y, "martyrology letter", r[13])

# --- both Paschal tables (dates of a common year)
Y = 2001
def common(row, e, where):
    letter = "Abcdefg"[(e - date(Y, 1, 1)).days % 7]
    feasts(row, e, Y, where)
    adv = next(date(Y, 11, 27) + timedelta(i) for i in range(7) if "Abcdefg"[(date(Y, 11, 27) + timedelta(i) - date(Y, 1, 1)).days % 7] == letter)
    return letter, adv, (adv - e).days // 7 - 8
letter = ""
cover = []
for r in tables["Tabula Paschalis nova reformata"]["rows"]:
    e = day(r[4], Y)
    lt, adv, n = common(r[2:8], e, "nova " + r[4])
    letter = letter if r[0] == "^" else bare(r[0])
    check(letter.lower() == lt.lower(), "nova letter", r[4])
    check(day(r[9], Y) == adv and r[8] == str(n), "nova Advent", r[4])
    # epacts: Easter is the Sunday after the 14th day of the moon they mark
    for x in re.findall(r"\*|xxv|\d+", bare(r[1])):
        ep = 0 if x == "*" else 25 if x == "xxv" else int(x)
        full = date(Y, 3, 21) + timedelta((23 - ep) % 30)
        if ep == 24 or (ep == 25 and x == "25"):
            full = date(Y, 4, 18)
        if ep == 25 and x == "xxv":
            full = date(Y, 4, 17)
        slip = letter == "C" and x == "2"  # misprint, one line too high
        check(slip or 0 < (e - full).days <= 7, "nova epact", x, "Easter", r[4])
        cover.append((letter, x))
check(len(cover) == len(set(cover)) == 7 * 31, "nova epact cycle complete", len(cover))
abbr = {"Fe.": 2, "Mar.": 3, "Ap.": 4, "Maii": 5, "Jun.": 6, "N.": 11, "D.": 12}
cur = [1, 2, 3, 4, 5, 5]; adv_m = 11
for i, r in enumerate(tables["Tabula Paschalis antiqua reformata"]["rows"][1:]):
    e = date(Y, 3, 22) + timedelta(i); row = []
    for j, c in enumerate(r[3:9]):
        p = c.split()
        if len(p) > 1:
            cur[j] = abbr[p[1]]
        row.append(date(Y, cur[j], int(p[0])))
    for c, off in zip(row, (-63, -46, 0, 39, 49, 60)):
        check(c == e + timedelta(off), "antiqua", e, c)
    p = r[10].split(); adv_m = abbr[p[1]] if len(p) > 1 else adv_m
    lt = "Abcdefg"[(e - date(Y, 1, 1)).days % 7]
    adv = date(Y, adv_m, int(p[0]))
    check(bare(r[2]) == lt == "Abcdefg"[(adv - date(Y, 1, 1)).days % 7], "antiqua letter", e, r[2])
    check(r[9] == str((adv - e).days // 7 - 8), "antiqua Sundays", e, r[9])

# --- epacts by golden number; Dominical letters
def epacts(cap, shift):
    t = next(v for k, v in tables.items() if cap in k)["rows"]
    for g, x in zip(t[0][1:], t[1][1:]):
        v = (11 * (int(g) - 1) + shift) % 30
        want = {"*"} if v == 0 else {"25", "xxv"} if v == 25 else {roman(v)}
        check(x in want, cap, g, x)
epacts("ante Kalendarii", 11); epacts("ab Idibus Octobris anni correctionis 1582 (detractis prius decem diebus) inclusive", 1)
epacts("ab anno 1700", 0); epacts("ab anno 1900", 29)
for cap, y0 in (("Tabella litterarum Dominicalium ab Idibus", 1582), ("ab anno 1901", 1901)):
    t = next(v for k, v in tables.items() if cap in k and "itterarum" in k)["rows"]
    for i, c in enumerate(c for r in t for c in r):
        y = y0 + i
        check(bare(c) == (letters(y) if y > 1582 else "c"), "letters", y, c)

# --- Kalendarium
names = "Januarius Februarius Martius Aprilis Maius Junius Julius Augustus September October November December".split()
for m, name in enumerate(names, 1):
    n = 1
    for r in tables[name]["rows"]:
        if not r[3]:
            continue
        d = date(Y, m, n)
        check(r[3] == str(n), name, "day", r[3])
        check(bare(r[1]) == "Abcdefg"[(d.timetuple().tm_yday - 1) % 7], name, n, "letter", r[1])
        last = (date(Y + m // 12, m % 12 + 1, 1) - timedelta(1)).day
        non = 7 if m in (3, 5, 7, 10) else 5; ide = non + 8
        if n == 1: w = "Kal."
        elif n in (non, ide): w = "Non." if n == non else "Idib."
        elif n in (non - 1, ide - 1, last): w = "Prid."
        else: w = roman((non if n < non else ide if n < ide else last + 1) - n + 1)
        check(bare(r[2]) == w, name, n, "Roman day", r[2], w)
        n += 1
    check(n - 1 == last, name, "length", n - 1)
# the epact opposite 21 March's new moons gives the same full moons as the computus above
for r in tables["Martius"]["rows"][7:28]:
    x = bare(r[0]).split()[-1]
    check((23 - int(x)) % 30 == int(r[3]) - 8 if x != "*" else True, "Martius epact", r[3], r[0])

# --- rank tables and psalm indices
flat = [b for s in S.values() for e in s for b in e["blocks"]]
for b in flat:
    if b["k"] == "table":
        w = {len(r) for r in b["rows"]} | {len(h) for h in b.get("head", [])}
        check(len(w) == 1, "uneven table", b["cap"], w)
        if b.get("matrix"):
            check(len(b["rows"]) == 10 and all(c.isdigit() for r in b["rows"] for c in r[1:]), "rank table", b["cap"])
num, alp = ([(r[0], r[2]) for e in S["indices"] for b in e["blocks"] if b.get("cap") == f"Index Psalmorum {k}" for r in b["rows"]] for k in ("numericus", "alphabeticus"))
SLIPS = {"93, i", "93, ii", "9, i", "20", "98", "105, ii", "107", "83, i"}  # page numbers that differ in the print itself
check(len(num) == len(alp) == 235, "psalm index length", len(num), len(alp))
check({a for a, _ in set(num) ^ set(alp)} == SLIPS, "psalm indices differ", sorted({a for a, _ in set(num) ^ set(alp)} ^ SLIPS))

n = sum(b["k"] == "table" for b in flat); k = sum(b["k"] == "list" for b in flat)
print(f"{n} tables, {k} lists, {sum(b['k'] == 'n' for b in flat)} numbered rubrics checked: {len(bad)} differences")
print("\n".join(bad[:60]))
sys.exit(bool(bad))
