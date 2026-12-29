"""One pass over a volume's text layer: per page, words split into columns and lines with their y positions.
Usage: python3 extract.py pars-hiemalis "pars-hiemalis.pdf" pars-hiemalis.json"""
import re, os, html, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cols import gutter, lines
vol, pdf, out = sys.argv[1], sys.argv[2], sys.argv[3]
proc = subprocess.Popen(['pdftotext', '-bbox-layout', pdf, '-'], stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')
pages, cur, n = [], None, 0
def flush(ws, n):
    rec = {'volume': vol, 'page': n, 'words': len(ws)}
    if not ws: rec['cols'] = []; return rec
    g, x0, x1, gw = gutter(ws)
    y0 = min(w[1] for w in ws); y1 = max(w[3] for w in ws)
    if g is None:
        rec['gutter'] = None; rec['cols'] = [[[y, t] for y, t in lines(ws)]]
    else:
        rec['gutter'] = round(g, 1); rec['gap'] = round(gw, 1)
        L = [w for w in ws if (w[0] + w[2]) / 2 < g]; R = [w for w in ws if (w[0] + w[2]) / 2 >= g]
        rec['cols'] = [[[y, t] for y, t in lines(L)], [[y, t] for y, t in lines(R)]]
    rec['area'] = [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)]
    return rec
for line in proc.stdout:
    if '<page ' in line:
        if cur is not None: pages.append(flush(cur, n))
        n += 1; cur = []
    for a, b, c, d, w in WORD.findall(line):
        cur.append((float(a), float(b), float(c), float(d), html.unescape(w)))
if cur is not None: pages.append(flush(cur, n))
json.dump(pages, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(vol, len(pages), 'pages', sum(1 for p in pages if p.get('gutter')), 'with two columns')
