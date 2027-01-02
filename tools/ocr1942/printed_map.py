"""Printed page for every PDF page, from the running heads.
Reads the Mac extraction pars-*.json; writes data/recertification/ocr_1942/printed_pages.csv.
A number in brackets is the Commune Sanctorum's own pagination; the two supplements in Pars Aestiva have their own too.
Pages between two direct reads take the offset of the nearer read of the same kind."""
import json, glob, re, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGES = sys.argv[1]
non = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'data/recertification/ocr_1942/non_1942_pages.csv'))): non[(r['volume'], int(r['pdf_page']))] = r['what']
FIX = str.maketrans({'O': '0', 'o': '0', 'l': '1', 'I': '1', 'i': '1', 'S': '5', 'B': '8', '!': '1', 'J': ']', ')': ']', '(': '['})
def read(head, pdf):
    """(number, bracketed) from the start or end of either column's first line, or None."""
    for part in head.split(' / '):
        for m in (re.match(r'^\s*([\[\(lr]?)\s*([0-9OIlSB!]{1,4})\s*([\]\)J1]?)(?=\s|$)', part), re.search(r'(?<=\s)([\[\(lr]?)\s*([0-9OIlSB!]{1,4})\s*([\]\)J]?)\s*$', part)):
            if not m: continue
            raw = m.group(2).translate(FIX)
            if not raw.isdigit(): continue
            n = int(raw); br = bool(m.group(1) in '[(r' and m.group(1)) or bool(m.group(3) in '])J' and m.group(3))
            if 0 < n <= pdf: return n, br
    return None
rows = []; commune_start = {}
for fp in sorted(glob.glob(os.path.join(PAGES, 'pars-*.json'))):
    pages = json.load(open(fp, encoding='utf-8')); vol = pages[0]['volume']
    direct = {}
    for p in pages:
        k = (vol, p['page'])
        if k in non and 'printout' in non[k]: continue
        h = ' / '.join(c[0][1] for c in (p.get('cols') or []) if c)
        if re.search(r'[O0]5-3[01]-2011', h): continue
        r = read(h, p['page'])
        if r: direct[p['page']] = r
    # keep a direct read only if a neighbour within 3 pages agrees on the offset (rejects dates and misreads)
    good = {}
    for x, (n, br) in direct.items():
        off = x - n
        if any((x + d) in direct and (x + d) - direct[x + d][0] == off for d in (-3, -2, -1, 1, 2, 3)): good[x] = (off, br)
    # drop pairs of misread heads ("007" for 907): an offset far from the pages around it, with no change of numbering
    import statistics
    keep = {}
    for x, (off, br) in good.items():
        around = [good[y][0] for y in range(x - 15, x + 16) if y in good and y != x and good[y][1] == br]
        if len(around) >= 6 and abs(off - statistics.median(around)) > 40 and sum(abs(a - off) <= 2 for a in around) < 3: continue
        keep[x] = (off, br)
    good = keep
    xs = sorted(good)
    cs =[c for c in xs if good[c][1] and c > len(pages) * 0.6]
    if cs: commune_start[vol] = cs[0] - 2
    import bisect
    for p in pages:
        x = p['page']; k = (vol, x)
        if k in non and 'printout' in non[k]: rows.append((vol, x, '', 'printout', '')); continue
        if x in good: off, br = good[x]; how = 'read'
        else:
            zone = k in non
            zx = [c for c in xs if ((vol, c) in non) == zone]
            i = bisect.bisect(zx, x); cand = []
            if i > 0: cand.append(zx[i - 1])
            if i < len(zx): cand.append(zx[i])
            if not cand: rows.append((vol, x, '', '', '')); continue
            if len(cand) == 2 and good[cand[0]] == good[cand[1]]: off, br = good[cand[0]]; how = 'between'
            else:
                near = min(cand, key=lambda c: (abs(c - x), -c))  # a tie goes to the page after: title pages open a run
                off, br = good[near]; how = 'nearest' if abs(near - x) <= 3 else ''
                if not how: rows.append((vol, x, '', '', '')); continue
        kind = 'supplement' if k in non else ('commune' if br else 'main')
        n = x - off
        if n > 1000 and vol in commune_start and x >= commune_start[vol]:
            n -= 1000; kind = 'commune'  # a bracket read as the digit 1
        rows.append((vol, x, n if n > 0 else '', kind, how))
with open(os.path.join(ROOT, 'data/recertification/ocr_1942/printed_pages.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['volume', 'pdf_page', 'printed_page', 'numbering', 'how']); w.writerows(rows)
print(len(rows), 'pages;', sum(1 for r in rows if r[2] != ''), 'with a printed page;', sum(1 for r in rows if r[4] == 'read'), 'read directly')
