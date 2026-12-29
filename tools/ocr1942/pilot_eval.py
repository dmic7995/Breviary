import os
import pickle, collections, difflib, re
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/align.py').read().split("pages, rows = pickle.load")[0])   # REF, IDX, norm, TOK, lex
pages, rows = pickle.load(open(WORK + '/colgrade.pkl','rb'))
P = {p['page']: p for p in pages if p['volume'] == 'pars-hiemalis'}
R = pickle.load(open(WORK + '/pilot.pkl','rb'))
table = pickle.load(open(WORK + '/repairs.pkl','rb'))
def fix(w):
    if w in lex: return w
    if w in table: return table[w]
    for a,b in (('re','ae'),('ce','ae'),('rn','m'),('ii','ll')):
        if a in w and w.replace(a,b) in lex: return w.replace(a,b)
    return w
def score(seqs):
    M = A = 0; oov = n = 0
    for toks in seqs:
        n += len(toks); oov += sum(1 for w in toks if w not in lex and len(w) > 2)
        for s in range(0, len(toks), 40):
            seg = toks[s:s+40]; votes = collections.Counter()
            for i in range(len(seg) - 3):
                for fi, pos in IDX.get(hash((seg[i], seg[i+1], seg[i+2], seg[i+3])), ()): votes[(fi, (pos - i) // 8)] += 1
            if not votes: continue
            (fi, b8), v = votes.most_common(1)[0]
            if v < 3: continue
            st = max(0, b8 * 8 - 15); ref = REF[fi][1][st:st + len(seg) + 30]
            sm = difflib.SequenceMatcher(None, seg, ref, autojunk=False); M += sum(b.size for b in sm.get_matching_blocks()); A += len(seg)
    return M / A, A, oov / n, n
pg = sorted(R['lat'])
# body text only: Acrobat column lines without the head; Tesseract columns below the head rule
acro = [[w for l in body_lines(P[p]) if not l['head'] for w in TOK.findall(norm(l['text']))] for p in pg]
VR = re.compile(r"^[^A-Za-z]*[YXRV\u20ac%&?]{1,2}[&.:]*$")
def fix_e(w):
    # æ read as a plain e (alienígene → alienigenae): only where the result is Latin and the word is not
    if w in lex: return w
    for i in range(len(w) - 1, -1, -1):
        if w[i] == 'e':
            c = w[:i] + 'ae' + w[i+1:]
            if c in lex: return c
    return fix(w)
def tess(model, rep=False):
    out = []
    for p in pg:
        words = []
        for col in R[model][p]['cols']:
            for line in col:
                for w in line:
                    if w['red'] >= .35 and VR.match(w['w']): continue            # a red ℣ / ℟ sign
                    words.append(w['w'])
                words.append('\n')
        # rejoin words hyphenated at the end of a line
        text = ' '.join(words); text = re.sub(r'(\w)[-\u00ad] \n (\w)', r'\1\2', text); text = text.replace(' \n ', ' ')
        toks = TOK.findall(norm(text))
        out.append([fix_e(t) for t in toks] if rep else toks)
    return out
print('20 pages, Pars Hiemalis pp. 264-283 (Advent ferias)')
for name, seqs in (('Acrobat 8 (2020), columns split', acro), ('Acrobat + learned repairs', [[fix(w) for w in s] for s in acro]),
                   ('Tesseract 5 lat (fast)', tess('lat')), ('Tesseract 5 lat (best)', tess('lat_best')), ('Tesseract best + repairs', tess('lat_best', True))):
    acc, A, oov, n = score(seqs)
    print(f'  {name:34s} word accuracy {acc*100:5.1f}%   unknown words {oov*100:4.1f}%   ({A} of {n} words aligned)')
# red detection: share of words flagged red, and what they say
red = [w['w'] for p in pg for col in R['lat_best'][p]['cols'] for line in col for w in line if w['red'] >= .35]
print('words read as red (rubrics):', len(red), 'e.g.', ' '.join(red[:40]))
conf = [w['conf'] for p in pg for col in R['lat_best'][p]['cols'] for line in col for w in line]
print('Tesseract best: words', len(conf), ' mean confidence', round(sum(conf)/len(conf),1), ' below 60:', sum(1 for c in conf if c < 60))
