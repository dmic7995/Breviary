#!/usr/bin/env python3
"""
liturgical_algorithm.py: the Roman temporal cycle computed from first principles,
independent of ordotools, for any Gregorian year.

Sources (pre-1955):
  - Breviarium Romanum (1942), Pars Hiemalis, "De anno et ejus partibus", pp. 15-17:
    the golden number, the epact with its solar and lunar equations, the dominical
    letter, and Easter as the Sunday after the fourteenth day of the paschal moon.
  - Ibid., "Tabula Paschalis nova reformata", pp. 20-21: Septuagesima, Ash Wednesday,
    Easter, Ascension, Pentecost, Corpus Christi, the number of Sundays after
    Pentecost, and Advent I, row by row.
  - Ibid., "Tabella temporaria Festorum mobilium", p. 22.
The epact computus below is the Lilian/Clavian rule of the Gregorian reform in its
arithmetical form (Knuth, TAOCP vol. 1, 1.3.2, Algorithm E), which reproduces the
Tabula's epact and dominical-letter columns.

Feasts added to the movable cycle after 1911 and kept until 1955:
  - Holy Name of Jesus (S.R.C., 1913): the Sunday from 2 to 5 January, else 2 January.
  - Holy Family (S.R.C., 1921): the Sunday within the octave of the Epiphany, else Saturday 12 January.
  - Christ the King (Pius XI, Quas primas, 1925): the last Sunday of October.
  - Solemnity of St Joseph (until 1955): Wednesday after the second Sunday after Easter (Easter + 17).
  - Sacred Heart: Friday after the octave of Corpus Christi.

This module never imports ordotools; tools/correlate_calendar.py compares the two.
"""

import datetime as dt
from dataclasses import dataclass, field

ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI",
         "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII"]


@dataclass
class Computus:
    year: int
    golden_number: int
    epact: int
    dominical_letters: str
    easter: dt.date


def computus(y: int) -> Computus:
    """Gregorian epact computus (Breviarium Romanum 1942, Pars Hiemalis, pp. 15-17)."""
    g = y % 19 + 1                      # golden number
    c = y // 100 + 1                    # century
    x = 3 * c // 4 - 12                 # solar equation (dropped leap years)
    z = (8 * c + 5) // 25 - 5           # lunar equation (synchronises with the moon)
    d = 5 * y // 4 - x - 10             # March ((-d) mod 7) is a Sunday
    e = (11 * g + 20 + z - x) % 30      # epact
    if (e == 25 and g > 11) or e == 24:
        e += 1
    n = 44 - e                          # paschal full moon, as a day of March
    if n < 21:
        n += 30
    n = n + 7 - ((d + n) % 7)           # the following Sunday
    easter = dt.date(y, 3, n) if n <= 31 else dt.date(y, 4, n - 31)
    # dominical letter(s): the letter of 1 January's first Sunday, two in a leap year
    jan1 = dt.date(y, 1, 1)
    first_sunday = (6 - jan1.weekday()) % 7          # days from 1 Jan to the first Sunday
    seq = "Abcdefg"
    l1 = seq[first_sunday]
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    if leap:  # after the leap day the Sunday letter steps back one
        letters = l1 + seq[(first_sunday - 1) % 7]
    else:
        letters = l1
    return Computus(y, g, e, letters, easter)


def advent1(y: int) -> dt.date:
    """Advent I: the Sunday from 27 November to 3 December (the Sunday nearest St Andrew)."""
    xmas = dt.date(y, 12, 25)
    return xmas - dt.timedelta(days=((xmas.weekday() + 1) % 7 or 7) + 21)


@dataclass
class TabulaRow:
    """One row of the Tabula Paschalis nova reformata, for a civil year."""
    year: int
    golden_number: int
    epact: int
    dominical_letters: str
    septuagesima: dt.date
    ash_wednesday: dt.date
    easter: dt.date
    ascension: dt.date
    pentecost: dt.date
    corpus_christi: dt.date
    sundays_after_pentecost: int
    advent1: dt.date


def tabula(y: int) -> TabulaRow:
    cp = computus(y)
    e = cp.easter
    pent = e + dt.timedelta(days=49)
    adv = advent1(y)
    return TabulaRow(
        y, cp.golden_number, cp.epact, cp.dominical_letters,
        septuagesima=e - dt.timedelta(days=63), ash_wednesday=e - dt.timedelta(days=46), easter=e,
        ascension=e + dt.timedelta(days=39), pentecost=pent, corpus_christi=e + dt.timedelta(days=60),
        sundays_after_pentecost=(adv - pent).days // 7 - 1, advent1=adv,
    )


@dataclass
class Day:
    date: dt.date
    season: str
    colour: str                              # the season's colour, before any feast
    sunday: str | None = None                # the Sunday of the temporal cycle, as the Breviary names it
    sunday_key: tuple | None = None          # its structure, for comparison with other calendars
    movable: list = field(default_factory=list)  # movable feasts falling here (temporal)


SEASON_COLOUR = {
    "Adventus": "violet", "Nativitas": "white", "Epiphania": "green", "Septuagesima": "violet",
    "Quadragesima": "violet", "Passio": "violet", "Pascha": "white", "Pentecoste": "red", "Post_Pentecosten": "green",
}


def season(d: dt.date) -> str:
    y = d.year
    e = computus(y).easter
    if advent1(y) <= d < dt.date(y, 12, 25):
        return "Adventus"
    if d >= dt.date(y, 12, 25) or d < dt.date(y, 1, 14):
        return "Nativitas"   # Christmas to the octave day of the Epiphany
    if d < e - dt.timedelta(days=63):
        return "Epiphania"
    if d < e - dt.timedelta(days=46):
        return "Septuagesima"
    if d < e - dt.timedelta(days=14):
        return "Quadragesima"
    if d < e:
        return "Passio"
    if d < e + dt.timedelta(days=49):
        return "Pascha"
    if d <= e + dt.timedelta(days=55):
        return "Pentecoste"
    return "Post_Pentecosten"


def liturgical_year(start_year: int) -> dict:
    """Every day from Advent I of start_year to the eve of the next Advent I,
    with its temporal Sunday and movable feasts."""
    a0, a1 = advent1(start_year), advent1(start_year + 1)
    y = start_year + 1
    t = tabula(y)
    e = t.easter
    days = {}
    d = a0
    while d < a1:
        s = season(d)
        days[d] = Day(d, s, SEASON_COLOUR[s])
        d += dt.timedelta(days=1)

    def mark(date, name):
        if date in days:
            days[date].movable.append(name)

    def sunday(date, name, key):
        if date in days:
            days[date].sunday, days[date].sunday_key = name, key

    # Advent
    for i in range(4):
        sunday(a0 + dt.timedelta(weeks=i), f"Dominica {ROMAN[i + 1]} Adventus", ("adv", i + 1))
    # Christmastide: the Sunday within the octave of Christmas (26-31 Dec), Holy Name, Holy Family
    for k in range(26, 32):
        dd = dt.date(start_year, 12, k)
        if dd.weekday() == 6:
            sunday(dd, "Dominica infra Octavam Nativitatis", ("nat_oct",))
    hn = next((dt.date(y, 1, k) for k in range(2, 6) if dt.date(y, 1, k).weekday() == 6), dt.date(y, 1, 2))
    mark(hn, "Ssmi Nominis Jesu")
    # Holy Family: the Sunday within the octave (7-12 Jan); when the Epiphany is a Sunday
    # there is none, and the feast is kept on Saturday 12 January
    sun1 = next(dt.date(y, 1, k) for k in range(7, 14) if dt.date(y, 1, k).weekday() == 6)
    hf = sun1 if sun1.day <= 12 else dt.date(y, 1, 12)
    mark(hf, "S. Familiae")
    if sun1.day <= 12:  # on 13 January the octave day takes the Sunday
        sunday(sun1, "Dominica I post Epiphaniam", ("epi", 1))
    # Sundays after the Epiphany, up to Septuagesima
    n, dd = 1, sun1
    epi_sundays = []
    while True:
        dd += dt.timedelta(weeks=1)
        if dd >= t.septuagesima:
            break
        n += 1
        sunday(dd, f"Dominica {ROMAN[n]} post Epiphaniam", ("epi", n))
        epi_sundays.append(n)
    sunday(t.septuagesima, "Dominica in Septuagesima", ("septuagesima",))
    sunday(t.septuagesima + dt.timedelta(weeks=1), "Dominica in Sexagesima", ("sexagesima",))
    sunday(t.septuagesima + dt.timedelta(weeks=2), "Dominica in Quinquagesima", ("quinquagesima",))
    mark(t.ash_wednesday, "Dies Cinerum")
    for i, nm in enumerate(["I", "II", "III", "IV"]):
        sunday(e - dt.timedelta(weeks=6 - i), f"Dominica {nm} in Quadragesima", ("quad", i + 1))
    sunday(e - dt.timedelta(weeks=2), "Dominica de Passione", ("passio",))
    sunday(e - dt.timedelta(weeks=1), "Dominica in Palmis", ("palm",))
    sunday(e, "Dominica Resurrectionis", ("easter",))
    sunday(e + dt.timedelta(weeks=1), "Dominica in Albis", ("albis",))
    for i in range(2, 6):
        sunday(e + dt.timedelta(weeks=i), f"Dominica {ROMAN[i]} post Pascha", ("postpascha", i))
    mark(e + dt.timedelta(days=17), "Solemnitas S. Joseph")  # Wednesday after Dominica II post Pascha
    mark(t.ascension, "Ascensio D. N. J. C.")
    sunday(t.ascension + dt.timedelta(days=3), "Dominica infra Octavam Ascensionis", ("asc_oct",))
    sunday(t.pentecost, "Dominica Pentecostes", ("pentecost",))
    sunday(t.pentecost + dt.timedelta(weeks=1), "Dominica I post Pentecosten", ("postpent", 1, None, False))
    mark(t.pentecost + dt.timedelta(weeks=1), "Ssmae Trinitatis")
    mark(t.corpus_christi, "Corpus Christi")
    mark(t.corpus_christi + dt.timedelta(days=8), "Sacratissimi Cordis Jesu")
    # Sundays after Pentecost: the last is always XXIV; extra weeks take the
    # Sundays after the Epiphany that were left over (resumed), before XXIV
    total = t.sundays_after_pentecost
    resumed = [k for k in range(3, 7) if k not in epi_sundays] if total > 24 else []
    resumed = resumed[len(resumed) - (total - 24):] if total > 24 else []
    for i in range(2, total + 1):
        dd = t.pentecost + dt.timedelta(weeks=i)
        if i == total:
            sunday(dd, "Dominica XXIV et ultima post Pentecosten", ("postpent", i, None, True))
        elif i <= 23:
            sunday(dd, f"Dominica {ROMAN[i]} post Pentecosten", ("postpent", i, None, False))
        else:
            k = resumed[i - 24] if i - 24 < len(resumed) else None
            sunday(dd, f"Dominica {ROMAN[k]} quæ superfuit post Epiphaniam" if k else f"Dominica {ROMAN[i]} post Pentecosten",
                   ("postpent", i, k, False))
    # Immaculate Heart of Mary (Pius XII, 1944): 22 August
    mark(dt.date(y, 8, 22), "Immaculati Cordis B. M. V.")
    # Christ the King
    oct31 = dt.date(y, 10, 31)
    mark(oct31 - dt.timedelta(days=(oct31.weekday() + 1) % 7), "D. N. J. C. Regis")
    # Ember days: the weeks of Advent III, Lent I and Pentecost; after the Exaltation (14 Sep)
    for base in (a0 + dt.timedelta(weeks=2), e - dt.timedelta(weeks=6), t.pentecost, dt.date(y, 9, 14)):
        wed = base + dt.timedelta(days=(2 - base.weekday()) % 7 or 7)
        for off, nm in ((0, "Feria IV Quatuor Temporum"), (2, "Feria VI Quatuor Temporum"), (3, "Sabbato Quatuor Temporum")):
            mark(wed + dt.timedelta(days=off), nm)
    return days


if __name__ == "__main__":
    for yy in (2027, 2028, 2038, 2049):
        print(tabula(yy))
