import os
import pickle, re, collections, difflib, random
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
exec(open(WORK + '/grade.py').read().split('pages = []')[0])
out, subs, where = pickle.load(open(WORK + '/align.pkl','rb'))
# a repair table: only OCR forms that are not Latin words, seen at least 3 times, mapping to one dominant correction
by = collections.defaultdict(collections.Counter)
for (o, r), c in subs.items(): by[o][r] += c
table = {}
for o, cs in by.items():
    if o in lex: continue
    (r, c), tot = cs.most_common(1)[0], sum(cs.values())
    if c >= 3 and c / tot >= .8: table[o] = r
# plus the systematic rules, checked against the vocabulary
def rule(w):
    for a, b in (('re','ae'),('ce','ae'),('rn','m'),('ii','ll')):
        if a in w:
            c = w.replace(a, b)
            if c in lex: return c
    return None
print('learned repairs', len(table))
pickle.dump(table, open(WORK + '/repairs.pkl','wb'))
