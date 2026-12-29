import json, glob, re, collections, pickle, unicodedata, os
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/grade.py').read().split('pages = []')[0])
def parts(folder, month):
    M = json.load(open(f'{folder}/{month}.json', encoding='utf-8')); S = M['strings']; out = {}
    for d, day in M['days'].items():
        head = day.get('head', {}).get('office', '')
        for h in ('Matins','Lauds','Prime','Terce','Sext','None','Vespers','Compline'):
            cur = None; ps = collections.OrderedDict()
            for b in day.get(h, []):
                if b[0] == 'h': cur = b[1]; ps.setdefault(cur, []); continue
                if b[0] in ('p','v','n'):
                    t = S[b[2]] if b[0] == 'n' else S[b[1]]
                    ps.setdefault(cur or 'Incipit', []).extend(TOK.findall(norm(re.sub(r'<[^>]+>', ' ', t))))
            out[(d, h)] = (head, ps)
    return out
months = sorted(os.path.basename(f)[:7] for f in glob.glob('/tmp/do1939/office/20*.json'))
rows = []
for m in months:
    A = parts('/tmp/do1939/office', m); B = parts('/home/claude/breviary/docs/data/office', m)
    for k in A:
        if k not in B: continue
        (ha, pa), (hb, pb) = A[k], B[k]
        diff = []
        for name in list(dict.fromkeys(list(pa) + list(pb))):
            a, b = pa.get(name, []), pb.get(name, [])
            if a != b:
                sa, sb = set(a), set(b)
                j = len(sa & sb) / max(1, len(sa | sb))
                diff.append({'part': name, 'words_1939': len(a), 'words_1954': len(b), 'overlap': round(j, 2)})
        if diff or ha != hb:
            rows.append({'date': k[0], 'hour': k[1], 'office_1939': ha, 'office_1954': hb, 'parts': diff})
pickle.dump(rows, open(WORK + '/register.pkl','wb'))
days = collections.Counter(r['date'] for r in rows)
print('months compared', len(months), ' Hours that differ', len(rows), ' days with any difference', len(days))
heads = {r['date']: (r['office_1939'], r['office_1954']) for r in rows if r['office_1939'] != r['office_1954']}
print('days whose office itself differs', len(heads))
for d, (a, b) in sorted(heads.items())[:25]: print('  ', d, '|', a, '||', b)
big = collections.Counter(p['part'] for r in rows for p in r['parts'] if p['overlap'] < .6)
print('parts most often substantially different:', big.most_common(10))
