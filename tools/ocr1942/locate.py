import pickle, re, collections, csv, gzip, json, os, unicodedata
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/grade.py').read().split('pages = []')[0])
pages, rows = pickle.load(open(WORK + '/colgrade.pkl','rb'))
acc = pickle.load(open(WORK + '/accents.pkl','rb')); table = pickle.load(open(WORK + '/repairs.pkl','rb'))
WORD = re.compile(r"[A-Za-zÀ-ÿæœÆŒǽǼ0-9:\\?~\]\[]+")
# —— printed page numbers from the running heads ——
def head_number(p):
    L = body_lines(p); heads = [l['text'] for l in L if l['head']]
    for t in heads:
        m = re.match(r'^\s*\[?(\d{1,4})\]?\b(?!\s*(Jan|Feb|Mar|Apr|Ma[ij]|Jun|Jul|Aug|Sep|Oct|Nov|Dec|ad\b))', t) or re.search(r'(?<!Die )\b\[?(\d{1,4})\]?\s*$', t)
        if m: return int(m.group(1)), t
    return None, ' / '.join(heads)
pm = {}
for p in pages:
    n, h = head_number(p); pm[(p['volume'], p['page'])] = {'read': n, 'head': h}
# offsets: printed = pdf - offset; keep a read number when it agrees with its neighbours, else infer from them
OUT = {}
for vol in sorted({p['volume'] for p in pages}):
    ks = sorted(k for k in pm if k[0] == vol)
    off = {k: (k[1] - pm[k]['read']) if pm[k]['read'] is not None else None for k in ks}
    # a run of the same offset over several pages is trusted
    trusted = {}
    for i, k in enumerate(ks):
        o = off[k]
        if o is None: continue
        near = [off[ks[j]] for j in range(max(0, i-3), min(len(ks), i+4)) if j != i]
        if sum(1 for x in near if x == o) >= 2: trusted[k] = o
    last = None; res = {}
    for k in ks:
        if k in trusted: last = trusted[k]
        res[k] = (k[1] - last) if last is not None else None
    OUT[vol] = res
    got = sum(1 for k in ks if res[k] is not None and res[k] > 0)
    print(vol, 'printed page known for', got, 'of', len(ks), ' read directly:', sum(1 for k in ks if k in trusted))
pickle.dump(OUT, open(WORK + '/printed.pkl','wb'))
# —— error locations ——
def classify(w):
    k = norm(w)
    if not k or k in lex: return None, None
    if re.search(r'[0-9\\?~\]\[]', w) and re.search(r'[A-Za-z]', w): return 'sign or initial misread (digits/symbols in a word)', ''
    if k in table: c = table[k]; cls = 'learned from alignment'
    else:
        c = None; cls = None
        for a, b, name in (('re','ae','æ read as "re"'), ('ce','ae','æ read as "ce"'), ('rn','m','m read as "rn"'), ('ii','ll','ll read as "ii"')):
            if a in k and k.replace(a, b) in acc: c = k.replace(a, b); cls = name; break
        if c is None and re.search(r'I', w[1:]) and norm(re.sub(r'(?<=[a-z])I|I(?=[a-z])', 'l', w)) in acc: c = norm(re.sub(r'(?<=[a-z])I|I(?=[a-z])', 'l', w)); cls = 'l read as I'
        if c is None and '1' in w and re.search(r'[A-Za-z]', w) and norm(w.replace('1','l')) in acc: c = norm(w.replace('1','l')); cls = 'l read as 1'
        if c is None and len(k) > 2 and k[0] != 'd' and ('d' + k) in acc and w[:1].isupper(): c = 'd' + k; cls = 'initial dropped'
    if c is None: return 'unknown (needs the scan)', ''
    best = acc[c].most_common(1)[0][0] if c in acc else c
    return cls, best
os.makedirs(WORK + '/locs', exist_ok=True)
summary = collections.Counter(); per_page = collections.Counter()
for vol in sorted({p['volume'] for p in pages}):
    with gzip.open(fWORK + '/locs/{vol}.csv.gz', 'wt', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['volume', 'pdf_page', 'printed_page', 'col', 'line', 'ocr', 'class', 'suggestion'])
        for p in (x for x in pages if x['volume'] == vol):
            pp = OUT[vol].get((vol, p['page']))
            for l in body_lines(p):
                if l['head']: continue
                for m in WORD.finditer(l['text']):
                    tok = m.group(0)
                    if re.fullmatch(r'[0-9:\[\]]+', tok): continue
                    if len(norm(tok)) < 3 and not re.search(r'[0-9\\?~]', tok): continue
                    cls, sug = classify(tok)
                    if cls:
                        w.writerow([vol, p['page'], pp or '', l['col'], l['line'], tok, cls, sug]); summary[cls] += 1; per_page[(vol, p['page'])] += 1
tot = sum(summary.values()); print('located unknown words', tot)
for k, v in summary.most_common(): print(f'  {k:50s} {v:7d} {v/tot*100:5.1f}%')
pickle.dump((summary, per_page), open(WORK + '/locsum.pkl','wb'))
