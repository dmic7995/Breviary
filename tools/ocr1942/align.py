import pickle, re, glob, collections, json, difflib, sys, os, time
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/grade.py').read().split('pages = []')[0])   # norm, TOK, lex, tri, body_lines
t0=time.time()
# —— reference: Divinum Officium Latin, tokenised per file, with a 4-gram index ——
REF = []; IDX = collections.defaultdict(list)
for f in sorted(glob.glob('/tmp/do/repo/web/www/horas/Latin/**/*.txt', recursive=True)):
    toks = TOK.findall(norm(open(f, encoding='utf-8', errors='replace').read()))
    if len(toks) < 8: continue
    fi = len(REF); REF.append((f.split('/Latin/')[1], toks))
    for i in range(len(toks) - 3):
        k = hash((toks[i], toks[i+1], toks[i+2], toks[i+3]))
        if len(IDX[k]) < 40: IDX[k].append((fi, i))
print('reference files', len(REF), 'index', len(IDX), round(time.time()-t0), 's')
pages, rows = pickle.load(open(WORK + '/colgrade.pkl', 'rb'))
out = []; subs = collections.Counter(); where = collections.defaultdict(list)
for p in pages:
    L = [l for l in body_lines(p) if not l['head']]
    # tokens with their (col, line) for locating errors
    toks, loc = [], []
    for l in L:
        for w in TOK.findall(norm(l['text'])):
            toks.append(w); loc.append((l['col'], l['line']))
    n = len(toks)
    rec = {'volume': p['volume'], 'page': p['page'], 'tokens': n}
    if n < 30: out.append(rec); continue
    # segments: split the page into runs of 40 tokens, find each run's best reference window by 4-gram votes
    matched = 0; aligned = 0; files = collections.Counter()
    for s in range(0, n, 40):
        seg = toks[s:s+40]
        votes = collections.Counter()
        for i in range(len(seg) - 3):
            for fi, pos in IDX.get(hash((seg[i], seg[i+1], seg[i+2], seg[i+3])), ()):
                votes[(fi, (pos - i) // 8)] += 1
        if not votes: continue
        (fi, b8), v = votes.most_common(1)[0]
        if v < 3: continue
        start = max(0, b8 * 8 - 15); ref = REF[fi][1][start:start + len(seg) + 30]
        sm = difflib.SequenceMatcher(None, seg, ref, autojunk=False)
        m = sum(bl.size for bl in sm.get_matching_blocks())
        matched += m; aligned += len(seg); files[REF[fi][0].split('/')[0]] += 1
        # substitutions of one word for one word of similar length: the real confusions
        for op, a0, a1, b0, b1 in sm.get_opcodes():
            if op == 'replace' and a1 - a0 == 1 and b1 - b0 == 1:
                o, r = seg[a0], ref[b0]
                if o != r and abs(len(o) - len(r)) <= 2 and len(r) >= 3:
                    subs[(o, r)] += 1
                    if len(where[(o, r)]) < 3: where[(o, r)].append((p['volume'], p['page']) + loc[s + a0])
    if aligned:
        rec['aligned_share'] = round(aligned / n, 3); rec['word_accuracy'] = round(matched / aligned, 4)
        rec['ref_part'] = files.most_common(1)[0][0]
    out.append(rec)
pickle.dump((out, subs, dict(where)), open(WORK + '/align.pkl', 'wb'))
A = [r for r in out if r.get('aligned_share', 0) >= .5]
acc = sorted(r['word_accuracy'] for r in A)
print('pages aligned (≥50% of words anchored):', len(A), 'of', len(out))
print('word accuracy  p10 %.3f  median %.3f  p90 %.3f' % (acc[len(acc)//10], acc[len(acc)//2], acc[9*len(acc)//10]))
print('distinct OCR→true substitutions', len(subs), 'occurrences', sum(subs.values()))
for (o, r), c in subs.most_common(30): print(f'  {o:>14s} → {r:14s} {c}')
print(round(time.time()-t0), 's')
