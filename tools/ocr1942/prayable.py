import pickle, re, collections, json, glob, difflib, sys, os
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/grade.py').read().split('pages = []')[0])
pages, rows = pickle.load(open(WORK + '/colgrade.pkl','rb'))
table = pickle.load(open(WORK + '/repairs.pkl','rb')); printed = pickle.load(open(WORK + '/printed.pkl','rb'))
def fix(w):
    if w in lex: return w
    if w in table: return table[w]
    for a,b in (('re','ae'),('ce','ae'),('rn','m'),('ii','ll')):
        if a in w and w.replace(a,b) in lex: return w.replace(a,b)
    return w
# —— the 1942 text as one token stream, each token with its place ——
T, LOC = [], []
for p in pages:
    for l in body_lines(p):
        if l['head']: continue
        for w in TOK.findall(norm(l['text'])):
            T.append(fix(w)); LOC.append((p['volume'], p['page'], l['col'], l['line']))
IDX = collections.defaultdict(list)
for i in range(len(T) - 3):
    k = hash((T[i], T[i+1], T[i+2], T[i+3]))
    if len(IDX[k]) < 60: IDX[k].append(i)
print('1942 tokens', len(T))
def find(toks):
    """best 1942 window for these tokens: share matched, and where it starts"""
    votes = collections.Counter()
    for i in range(len(toks) - 3):
        for pos in IDX.get(hash((toks[i], toks[i+1], toks[i+2], toks[i+3])), ()): votes[(pos - i) // 6] += 1
    if not votes: return 0.0, None
    b, v = votes.most_common(1)[0]
    st = max(0, b * 6 - 10); win = T[st:st + len(toks) + 20]
    sm = difflib.SequenceMatcher(None, toks, win, autojunk=False)
    blocks = [x for x in sm.get_matching_blocks() if x.size >= 3]   # only runs of 3+ words count: single words match by chance
    m = sum(x.size for x in blocks)
    first = blocks[0] if blocks else None
    loc = LOC[st + first.b] if first else None
    return m / len(toks), loc
def parts_of(day_blocks, S):
    parts, cur = [], None
    for b in day_blocks:
        k = b[0]
        if k == 'h': cur = {'title': b[1], 'toks': []}; parts.append(cur); continue
        if cur is None: cur = {'title': 'Incipit', 'toks': []}; parts.append(cur)
        if k in ('p', 'v', 'n'):
            t = S[b[2]] if k == 'n' else S[b[1]]
            cur['toks'] += TOK.findall(norm(re.sub(r'<i class="(rb|mk)">.*?</i>', ' ', t)))
    return parts
def run(folder, label, months):
    res = {}
    for f in sorted(glob.glob(f'{folder}/20*.json')):
        if os.path.basename(f)[:7] not in months: continue
        M = json.load(open(f, encoding='utf-8')); S = M['strings']
        for d, day in M['days'].items():
            for hour in ('Matins','Lauds','Prime','Terce','Sext','None','Vespers','Compline'):
                ps = parts_of(day.get(hour, []), S); out = []
                for pt in ps:
                    toks = pt['toks']
                    if len(toks) < 6: continue
                    # long parts (psalms, lessons) are matched in pieces of 60 words
                    shares = []; loc0 = None
                    for s in range(0, len(toks), 60):
                        piece = toks[s:s+60]
                        if len(piece) < 6: continue
                        sh, loc = find(piece); shares.append((sh, len(piece)))
                        loc0 = loc0 or loc
                    share = sum(a*b for a,b in shares) / sum(b for a,b in shares)
                    out.append({'part': pt['title'], 'words': len(toks), 'found': round(share, 3), 'at': loc0})
                res[(d, hour)] = out
        print(label, f[-12:-5], 'done')
    return res
if __name__ == '__main__':
    months = sys.argv[2].split(',')
    r = run(sys.argv[1], sys.argv[3], months)
    pickle.dump(r, open(fWORK + '/prayable_{sys.argv[3]}.pkl', 'wb'))
