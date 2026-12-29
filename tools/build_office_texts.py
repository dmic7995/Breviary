#!/usr/bin/env python3
"""
build_office_texts.py: the whole Office of every Hour, from Divinum Officium.

For each day and Hour this runs Divinum Officium's own engine (officium.pl, MIT
licence) under the rubrics "Divino Afflatu - 1954" (before the 1955 reform) and
turns its page into typed blocks the reader sets in red and black:

  ["h",  title, note]     a part of the Hour (Hymnus, Psalmi, Capitulum, Martyrologium ...)
  ["r",  html]            a rubric line (red, small)
  ["v",  html]            a versicle or response (℣. ℟.)
  ["n",  num, html]       a psalm or canticle verse with its number
  ["s",  html]            a psalm or canticle heading
  ["p",  html]            a line of text (prayer, lesson, hymn line, antiphon)
  ["b"]                   a break between paragraphs or stanzas

Lines that repeat within a month (psalms, Gloria Patri, the fixed prayers) are kept
once in that month's string table, so each month is a few hundred kilobytes.

Writes docs/data/office/<YYYY-MM>.json and docs/data/office/index.json, and a
check of each day's office against ordotools' calendar in
data/recertification/office_vs_ordotools.json.

Run:  python3 tools/build_office_texts.py --do <divinum-officium clone> [--from 2026-12 --to 2027-12] [--jobs 4]
"""

import argparse
import concurrent.futures as cf
import datetime as dt
import html as H
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "office"
VERSION = "Divino Afflatu - 1954"
HOURS = [("Matins", "Matutinum"), ("Lauds", "Laudes"), ("Prime", "Prima"), ("Terce", "Tertia"),
         ("Sext", "Sexta"), ("None", "Nona"), ("Vespers", "Vesperae"), ("Compline", "Completorium")]

RED = r"""<FONT(?:\s+SIZE='?[+\-\d]+'?)?\s+COLOR=["']?red["']?\s*>"""


def run_engine(do_root: Path, date: dt.date, hour_do: str) -> str:
    cgi = do_root / "web" / "cgi-bin" / "horas"
    args = ["perl", "officium.pl", f"command=pray{hour_do}", f"date1={date:%m-%d-%Y}", f"version={VERSION}",
            "lang1=Latin", "lang2=Latin", "content=1"]
    r = subprocess.run(args, cwd=cgi, capture_output=True, timeout=180)
    return r.stdout.decode("utf-8", "replace")


def inline(s: str) -> str:
    """Engine markup -> the reader's own small vocabulary of inline marks."""
    s = re.sub(r"<span style='color:red; font-size:1\.25em'>✠</span>", '<i class="x">✠</i>', s)
    s = re.sub(RED.replace("SIZE='?[+\\-\\d]+'?", "SIZE='\\+2'") + r"<B><I>(.)</I></B></FONT>", r'<b class="ini">\1</b>', s)
    s = re.sub(r"<FONT COLOR=\"red\"><I>(℣\.|℟\.(?:br\.)?|R\.br\.)</I></FONT>", r'<i class="mk">\1</i>', s)
    s = re.sub(RED + r"(.*?)</FONT>", r'<i class="rb">\1</i>', s)
    s = re.sub(r"<(?!/?(i|b)\b)[^>]+>", "", s)            # keep only our <i>/<b>
    s = re.sub(r"<(i|b)(?![^>]*class=)[^>]*>|</?(?:I|B)>", "", s)
    s = H.unescape(s).replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    # the asterisk of the psalm mediant
    s = re.sub(r"\s\*\s", ' <i class="ast">*</i> ', s)
    return s


def parse(page: str):
    """The engine's page -> (headline, sections of typed blocks)."""
    head = {}
    m = re.search(r"<P[^>]*ALIGN=CENTER[^>]*>(.*?)</P>", page, re.S | re.I)
    if m:
        t = re.sub(r"<br\s*/?>", "\n", m.group(1))
        lines = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in t.split("\n")]
        lines = [x for x in lines if x]
        if lines:
            head["office"] = re.sub(r"\s+", " ", lines[0])
            head["more"] = lines[1:]
    blocks = []
    for td in re.findall(r"<TD[^>]*ID='[A-Za-z]+\d+'[^>]*>(.*?)</TD>", page, re.S):
        td = re.sub(r"<DIV ALIGN='right'>.*?</DIV>", "", td, flags=re.S)
        # the part's title and the engine's note in braces
        hm = re.match(r"\s*" + RED.replace("SIZE='?[+\\-\\d]+'?", "SIZE='\\+1'") + r"<B><I>(.*?)</I></B></FONT>\s*(?:<FONT SIZE='-1'\s*>(.*?)</FONT>)?", td, re.S)
        if hm:
            title = H.unescape(re.sub(r"<[^>]+>", "", hm.group(1))).strip()
            note = H.unescape(re.sub(r"<[^>]+>", "", hm.group(2) or "")).strip().strip("{}")
            blocks.append(["h", title, note])
            td = td[hm.end():]
        for raw in re.split(r"<br\s*/?>", td):
            if not raw.strip():
                continue
            if re.fullmatch(r"\s*(&nbsp;|\s)*\s*", raw) or raw.strip() in ("", " "):
                blocks.append(["b"]); continue
            small = re.fullmatch(r"\s*<FONT SIZE='1' COLOR=\"red\">(.*?)</FONT>\s*", raw, re.S)
            text = inline(raw)
            if not text:
                if blocks and blocks[-1] != ["b"]:
                    blocks.append(["b"])
                continue
            # red stanza initials, red verse numbers, psalm and canticle headings
            text = re.sub(r'^<i class="rb">([A-ZÁÉÍÓÚÆŒÝ])</i>(?=[a-záéíóúæœýë])', r'<b class="ini">\1</b>', text)
            if small:
                blocks.append(["r", inline(small.group(1))])
            elif (vm := re.match(r'<i class="rb">(\d+:\d+[a-z]?)</i>\s*(.*)', text)):
                blocks.append(["n", vm.group(1), vm.group(2)])
            elif re.match(r'<i class="rb">(Psalmus|Canticum|Hymnus|Symbolum)\b', text):
                blocks.append(["s", re.sub(r"\s*\[\d+\]\s*$", "", text)])
            elif text.startswith('<i class="mk">'):
                blocks.append(["v", text])
            elif (vm := re.match(r"(\d+:\d+[a-z]?)\s+(.*)", text)):
                blocks.append(["n", vm.group(1), vm.group(2)])
            elif re.fullmatch(r'<i class="rb">.*</i>', text):
                blocks.append(["r", text])
            else:
                blocks.append(["p", text])
        if blocks and blocks[-1] == ["b"]:
            blocks.pop()
    # tidy runs of breaks
    out = []
    for b in blocks:
        if b == ["b"] and (not out or out[-1] == ["b"] or out[-1][0] == "h"):
            continue
        out.append(b)
    return head, out


def build_day(do_root, date):
    day = {}
    for key, do_name in HOURS:
        head, blocks = parse(run_engine(do_root, date, do_name))
        day[key] = {"blocks": blocks}
        if key == "Lauds":
            day["_head"] = head
    return date, day


def pack_month(days: dict):
    """Keep each repeated line once: blocks refer to the month's string table by index."""
    table, idx = [], {}

    def ref(s):
        if s not in idx:
            idx[s] = len(table); table.append(s)
        return idx[s]
    packed = {}
    for d, day in sorted(days.items()):
        pd = {"head": day.get("_head", {})}
        for key, _ in HOURS:
            bl = []
            for b in day[key]["blocks"]:
                k = b[0]
                if k == "b":
                    bl.append(["b"])
                elif k == "h":
                    bl.append(["h", b[1], b[2]])
                elif k == "n":
                    bl.append(["n", b[1], ref(b[2])])
                elif k == "s":
                    bl.append(["s", ref(b[1])])
                else:
                    bl.append([k, ref(b[1])])
            pd[key] = bl
        packed[d] = pd
    return {"strings": table, "days": packed}


def months(a: str, b: str):
    y, m = map(int, a.split("-"))
    y1, m1 = map(int, b.split("-"))
    while (y, m) <= (y1, m1):
        yield y, m
        m += 1
        if m > 12:
            y, m = y + 1, 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--do", required=True, help="Divinum Officium clone (web/cgi-bin, web/www/horas/Latin, Ordinarium, Tabulae)")
    t = dt.date.today()
    ap.add_argument("--from", dest="m0", default=f"{t.year}-{t.month:02d}")
    later = (t.replace(day=1) + dt.timedelta(days=400))
    ap.add_argument("--to", dest="m1", default=f"{later.year}-{later.month:02d}")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--force", action="store_true", help="rebuild months that already exist")
    a = ap.parse_args()
    do_root = Path(a.do)
    OUT.mkdir(parents=True, exist_ok=True)
    idx_path = OUT / "index.json"
    index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"months": {}}
    heads = {}
    for y, m in months(a.m0, a.m1):
        name = f"{y}-{m:02d}"
        path = OUT / f"{name}.json"
        if path.exists() and not a.force:
            print(f"{name}: kept"); continue
        first = dt.date(y, m, 1)
        last = (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        dates = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
        days = {}
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            for date, day in ex.map(lambda d: build_day(do_root, d), dates):
                days[date.isoformat()] = day
                heads[date.isoformat()] = day.get("_head", {})
        packed = pack_month(days)
        path.write_text(json.dumps(packed, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        index["months"][name] = {"file": f"{name}.json", "days": len(dates), "bytes": path.stat().st_size}
        print(f"{name}: {len(dates)} days, {len(packed['strings'])} distinct lines, {path.stat().st_size // 1024} KB")
    index.update({"source": f"Divinum Officium (MIT), officium.pl, version '{VERSION}'", "generated": dt.date.today().isoformat()})
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    if heads:
        compare_with_ordotools(heads)


def compare_with_ordotools(heads):
    """Does Divinum Officium keep the same office as ordotools on each day?"""
    import unicodedata
    cal_dir = ROOT / "docs" / "data" / "calendar"
    cal = {}
    for e in json.loads((cal_dir / "index.json").read_text(encoding="utf-8"))["years"]:
        cal.update(json.loads((cal_dir / e["file"]).read_text(encoding="utf-8")))

    def toks(s):
        s = unicodedata.normalize("NFKD", s or "")
        s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")
        stop = {"infra", "octau", "domin", "nostr", "iesu", "chris", "duple", "class", "semid", "simpl"}
        return {w[:5] for w in re.findall(r"[a-z]{4,}", s)} - stop
    rep_path = ROOT / "data" / "recertification" / "office_vs_ordotools.json"
    old = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {"days": {}}
    for d, h in heads.items():
        o = cal.get(d, {}).get("primary", {}).get("title", "")
        do = h.get("office", "")
        a, b = toks(o), toks(do)
        agree = bool(a & b) or (not a and not b)
        old["days"][d] = {"ordotools": o, "divinum_officium": do, "agree": agree}
    vals = list(old["days"].values())
    old["summary"] = {"days": len(vals), "agree": sum(v["agree"] for v in vals),
                      "differ": [d for d, v in sorted(old["days"].items()) if not v["agree"]]}
    rep_path.parent.mkdir(parents=True, exist_ok=True)
    rep_path.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"office vs ordotools: {old['summary']['agree']}/{len(vals)} days agree")


if __name__ == "__main__":
    sys.exit(main())
