import json, re, unicodedata, glob, collections, pickle, csv, os
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
def norm(s):
    s = unicodedata.normalize('NFKD', s); s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace('æ','ae').replace('œ','oe').replace('j','i').replace('v','u')
TOK = re.compile(r"[a-z]+")
if os.path.exists(WORK + '/ref.pkl'): lex, tri = pickle.load(open(WORK + '/ref.pkl','rb'))
else:
    lex = collections.Counter(); tri = set()
    for f in glob.glob('/tmp/do/repo/web/www/horas/Latin/**/*.txt', recursive=True):
        t = TOK.findall(norm(open(f, encoding='utf-8', errors='replace').read())); lex.update(t); tri.update(zip(t, t[1:], t[2:]))
    pickle.dump((lex, tri), open(WORK + '/ref.pkl','wb'))
SOFT = '\u00ad'
def body_lines(p):
    """column lines without the running head; hyphenated line ends rejoined; each line keeps (col, line no)"""
    out = []
    if not p.get('cols'): return out
    y0 = p['area'][1]
    for ci, col in enumerate(p['cols']):
        for li, (y, t) in enumerate(col):
            head = y < y0 + 7 and li == 0
            if ci == 0 and len(p['cols']) == 2: t = re.sub(r'(?<=[A-Za-z\-\u00ad])\s*[I|l]$', '', t)   # the printed column rule read as a letter
            out.append({'col': 'ab'[ci] if len(p['cols']) == 2 else 'a', 'line': li + 1, 'text': t, 'head': head})
    # rejoin hyphenation across consecutive lines of the same column
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        if a['col'] == b['col'] and re.search(r'[A-Za-zæœ][\-' + SOFT + r']$', a['text']):
            first, _, rest = b['text'].partition(' ')
            a['text'] = a['text'][:-1] + first; b['text'] = rest
    return out
pages = []
for f in sorted(glob.glob('/mnt/user-data/uploads/opt/breviary-1942-work/pars-*.json')):
    pages += json.load(open(f, encoding='utf-8'))
# pages that are not the 1942 printing: Divinum Officium website printouts stamped 30-31 May 2011, bound in
INSERTS = set()
for p in pages:
    if re.search(r'[O0]5-3[01]-2011', ' '.join(t for col in (p.get('cols') or []) for (y, t) in col)): INSERTS.add((p['volume'], p['page']))
pages = [p for p in pages if (p['volume'], p['page']) not in INSERTS]
pickle.dump(sorted(INSERTS), open(WORK + '/inserts.pkl', 'wb'))
print('excluded website printouts:', len(INSERTS))
rows = []
for p in pages:
    L = body_lines(p)
    text = ' '.join(l['text'] for l in L if not l['head'])
    t = TOK.findall(norm(text)); n = len(t)
    o = {'volume': p['volume'], 'page': p['page'], 'cols': len(p.get('cols') or []), 'words': n,
         'head': ' / '.join(l['text'] for l in L if l['head'])[:80]}
    if n >= 50:
        o['oov'] = round(sum(1 for w in t if w not in lex and len(w) > 2) / n, 4)
        valid = [x for x in zip(t, t[1:], t[2:]) if all(w in lex for w in x)]
        o['order_break'] = round(1 - sum(1 for x in valid if x in tri) / len(valid), 4) if len(valid) >= 20 else None
    rows.append(o)
pickle.dump((pages, rows), open(WORK + '/colgrade.pkl', 'wb'))
# compare with the site data on the same pages
old = {(r['volume'], int(r['page'])): r for r in csv.DictReader(open('/home/claude/breviary/data/recertification/ocr_1942_pages.csv'))}
pairs = [(old[(r['volume'], r['page'])], r) for r in rows if (r['volume'], r['page']) in old and r.get('oov') is not None and old[(r['volume'], r['page'])]['oov'] not in ('',)]
def med(v): v = sorted(v); return v[len(v)//2]
ob_old = [float(a['order_break']) for a, b in pairs if a['order_break'] not in ('', None) and b.get('order_break') is not None]
ob_new = [b['order_break'] for a, b in pairs if a['order_break'] not in ('', None) and b.get('order_break') is not None]
print('pages compared', len(pairs))
print('order_break median  site data %.3f  ->  column-aware %.3f' % (med(ob_old), med(ob_new)))
print('oov median          site data %.3f  ->  column-aware %.3f' % (med([float(a['oov']) for a,b in pairs]), med([b['oov'] for a,b in pairs])))
mixed_old = sum(1 for a, b in pairs if a['grade'] == 'columns mixed'); mixed_new = sum(1 for a, b in pairs if (b.get('order_break') or 0) >= .35 and b['oov'] < .16)
print('columns-mixed pages', mixed_old, '->', mixed_new)
allg = [r for r in rows if r.get('oov') is not None]
print('all 5,375 pages: graded', len(allg), ' oov median', med([r['oov'] for r in allg]), ' order_break median', med([r['order_break'] for r in allg if r.get('order_break') is not None]))
