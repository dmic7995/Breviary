"""Audit every BRV-1942 serial ID: grammar, references, scan spans, ranks, profiles, communes and the text of the pages it cites.

Usage: python3 tools/ocr1942/audit_registry.py [--pages DIR]
  --pages: folder with the Mac extraction pars-*.json (running heads of every PDF page); optional.
Writes data/recertification/registry_audit/errors_by_id.csv and summary.json.
Severity: error = wrong as it stands; check = probably wrong, needs a look at the scan; note = incomplete.
"""
import json, glob, csv, re, os, sys, pickle, unicodedata, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(ROOT, 'corpus_1942', 'registry')
OUT = os.path.join(ROOT, 'data', 'recertification', 'registry_audit')
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')
PAGES = sys.argv[sys.argv.index('--pages') + 1] if '--pages' in sys.argv else None

def J(name): return json.load(open(os.path.join(REG, name), encoding='utf-8'))
def norm(s):
    s = unicodedata.normalize('NFKD', s); s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return s.replace('æ', 'ae').replace('œ', 'oe').replace('j', 'i').replace('v', 'u')
TOK = re.compile(r'[a-z]+')
MID = re.compile(r'\w[\u00ad-]\s+[a-zà-ÿæœ]')

hours, prof, psal, comm, temp, sanc, omap = (J('hours_skeleton.json'), J('office_profiles.json'), J('psalterium_registry.json'),
    J('commune_registry.json'), J('tempora_propers.json'), J('sancti_propers.json'), J('ordotools_id_map.json'))
index = J('index.json')

# ---- reference data ----
printed = {}
with open(os.path.join(ROOT, 'data/recertification/ocr_1942/printed_pages.csv')) as f:
    for r in csv.DictReader(f):
        printed[(r['volume'], int(r['pdf_page']))] = int(r['printed_page']) if r['printed_page'] else None
non1942 = {}
with open(os.path.join(ROOT, 'data/recertification/ocr_1942/non_1942_pages.csv')) as f:
    for r in csv.DictReader(f): non1942[(r['volume'], int(r['pdf_page']))] = r['what']
lex = tri = None
if os.path.exists(WORK + '/ref.pkl'): lex, tri = pickle.load(open(WORK + '/ref.pkl', 'rb'))
heads = {}
if PAGES:
    for fp in glob.glob(os.path.join(PAGES, 'pars-*.json')):
        for p in json.load(open(fp, encoding='utf-8')):
            heads[(p['volume'], p['page'])] = ' / '.join(c[0][1] for c in (p.get('cols') or []) if c)
# corpus page records
corpus = collections.defaultdict(list); corpus_by_date = collections.defaultdict(set)
def walk(x, where):
    if isinstance(x, dict):
        if 'pdf_page' in x and 'lines' in x:
            corpus[(x['volume'], x['pdf_page'])].append((where, x)); return
        for k, v in x.items():
            walk(v, where + (k,) if re.fullmatch(r'\d\d-\d\d', str(k)) else where)
    elif isinstance(x, list):
        for v in x: walk(v, where)
for fp in glob.glob(os.path.join(ROOT, 'corpus_1942', '**', '*.json'), recursive=True):
    if os.sep + 'registry' + os.sep in fp: continue
    rel = os.path.relpath(fp, ROOT); walk(json.load(open(fp, encoding='utf-8')), (rel,))
for k, lst in corpus.items():
    for where, _ in lst:
        if '/Sancti/' in where[0] and len(where) > 1: corpus_by_date[where[-1]].add(k)
cal = {}
for fp in sorted(glob.glob(os.path.join(ROOT, 'docs/data/calendar/*.json'))):
    d = json.load(open(fp, encoding='utf-8')); days = d.get('days', d) if isinstance(d, dict) else d
    for k, v in (days.items() if isinstance(days, dict) else ((x['date'], x) for x in days)):
        if isinstance(v, dict) and 'primary' in v: cal[k] = v
rank_of = collections.defaultdict(collections.Counter); dates_of = collections.defaultdict(list)
for date, v in cal.items():
    pid = v['primary']['id']; rank_of[pid][v['primary'].get('rank') or ''] += 1; dates_of[pid].append(date)

# ---- page metrics ----
def page_metrics(key):
    recs = corpus.get(key)
    if not recs: return None
    p = recs[0][1]; lines = [l.get('t', '') for l in p['lines'] if not l.get('r')]
    toks = TOK.findall(norm(' '.join(lines)))
    m = {'oov': p.get('oov'), 'engine': p.get('ocr_engine'), 'words': len(toks), 'head': p.get('running_head', '')}
    # two columns read as one: a word broken by a hyphen in the middle of a line, not at its end
    m['midline'] = sum(1 for l in lines if MID.search(l.rstrip()[:-1] if l.rstrip().endswith(('-', '\u00ad')) else l))
    # repair leftovers: '::' for ae, digits inside words, 're'/'ce' for ae that the lexicon would accept
    deb = 0
    for w in re.findall(r"\S+", ' '.join(lines)):
        if '::' in w or re.search(r'[a-z]\d|\d[a-z]', w): deb += 1; continue
        n = norm(re.sub(r'[^\w]', '', w))
        if lex and n and lex[n] == 0 and (lex[n.replace('re', 'ae', 1)] > 2 or lex[n.replace('ce', 'ae', 1)] > 2): deb += 1
    m['debris'] = deb
    m['stray_numbers'] = sum(1 for l in lines if re.fullmatch(r'\s*\[?\d{1,4}\]?\s*', l))
    return m

issues = []
def add(sid, sev, code, what, evidence='', fix=''):
    issues.append({'serial_id': sid, 'severity': sev, 'code': code, 'what': what, 'evidence': evidence, 'fix': fix})

# ---- collect every ID ----
ids = collections.Counter(); kind_of = {}
slot_ids = set()
for h in hours['hours']:
    ids[h['serial_id']] += 1; kind_of[h['serial_id']] = 'hour'
    for s in h['slots']:
        ids[s['serial_id']] += 1; kind_of[s['serial_id']] = 'slot'; slot_ids.add(s['serial_id'])
        for ss in s.get('subslots', []) or []:
            ids[ss['serial_id']] += 1; kind_of[ss['serial_id']] = 'slot'; slot_ids.add(ss['serial_id'])
prof_ids = set()
for p in prof['profiles']: ids[p['serial_id']] += 1; kind_of[p['serial_id']] = 'profile'; prof_ids.add(p['serial_id'])
for w in psal['weekdays']:
    ids[w['serial_id']] += 1; kind_of[w['serial_id']] = 'psalter'
    for h in w['hours']: ids[h['serial_id']] += 1; kind_of[h['serial_id']] = 'psalter'
comm_ids = set(); sup_ids = set()
for c in comm['commune']: ids[c['serial_id']] += 1; kind_of[c['serial_id']] = 'commune'; comm_ids.add(c['serial_id'])
for c in comm['supplements']: ids[c['serial_id']] += 1; kind_of[c['serial_id']] = 'supplement'; sup_ids.add(c['serial_id'])
for e in temp['entries']: ids[e['serial_id']] += 1; kind_of[e['serial_id']] = 'tempora'
for e in sanc['entries']: ids[e['serial_id']] += 1; kind_of[e['serial_id']] = 'sancti'
for sid, n in ids.items():
    if n > 1: add(sid, 'error', 'ID-DUP', f'serial ID used {n} times')
total = len(ids)
claimed = index['verification']['total_unique_serial_ids']
if total != claimed: add('BRV-1942 (registry)', 'error', 'ID-COUNT', f'index.json claims {claimed} unique IDs; the files hold {total}')
for name, claimed_n, real in (('tempora_canonical_entries', index['counts']['tempora_canonical_entries'], len(temp['entries'])),
                              ('sancti_entries', index['counts']['sancti_entries'], len(sanc['entries']))):
    if claimed_n != real: add('BRV-1942 (registry)', 'error', 'ID-COUNT', f'index.json {name} = {claimed_n}; file holds {real}')

GRAMMAR = {'hour': r'BRV-1942-H0[0-8]', 'slot': r'BRV-1942-H0[0-8]-\d{3}(\.\d{2})?', 'profile': r'BRV-1942-PRF-0\d\d[EP]?',
           'psalter': r'BRV-1942-P0[1-7](-H0[1-8])?', 'commune': r'BRV-1942-C(0[1-9]|1[0-2])', 'supplement': r'BRV-1942-SUP-00[1-3]',
           'tempora': r'BRV-1942-T0[1-7]-\d{3}', 'sancti': r'BRV-1942-S(0[1-9]|1[0-2])-[0-3]\d\d'}
for sid, k in kind_of.items():
    if not re.fullmatch(GRAMMAR[k], sid): add(sid, 'error', 'ID-GRAMMAR', f'does not match the {k} grammar {GRAMMAR[k]}')

# ---- scan spans ----
VOL_NAME = {'pars-hiemalis': 'Pars Hiemalis', 'pars-verna': 'Pars Verna', 'pars-aestiva': 'Pars Aestiva', 'pars-autumnalis': 'Pars Autumnalis'}
def check_scan(sid, scan, expect_source='1942', wide=40, need=True, date=None):
    if not scan:
        if need: add(sid, 'error', 'SC-NONE', 'no 1942 scan cited', fix='find the pages in the volume and cite them')
        return []
    keys = []; total = 0
    for sp in scan.get('spans', []):
        v = sp['volume']; pp = sp.get('printed_pages') or [None, None]; pdf = sp.get('pdf_pages') or [None, None]
        total += sp.get('page_count') or 0
        if None in pdf:
            add(sid, 'error', 'SC-PDF', 'span has no PDF pages', json.dumps(sp)); continue
        a, b = pdf
        if b < a: add(sid, 'error', 'SC-ORDER', f'PDF range reversed {a}–{b}')
        n_pdf = b - a + 1
        if sp.get('page_count') is not None and sp['page_count'] < n_pdf:
            add(sid, 'check', 'SC-GAPS', f'cites PDF {a}–{b} ({n_pdf} pages) but counts only {sp["page_count"]}: the range takes in pages that are not this Office',
                f'{VOL_NAME.get(v, v)}, PDF {a}–{b}', 'cite the pages used, as separate spans')
        elif sp.get('page_count') not in (None, n_pdf):
            add(sid, 'error', 'SC-COUNT', f'page_count {sp.get("page_count")} but PDF pages {a}–{b} are {n_pdf} pages',
                f'{VOL_NAME.get(v, v)}, PDF {a}–{b}', 'recount the span or narrow it to the pages actually used')
        if None not in pp and pp[1] - pp[0] != b - a and all(printed.get((v, x)) is not None for x in (a, b)):
            add(sid, 'check', 'SC-PRINTED-LEN', f'printed range {pp[0]}–{pp[1]} ({pp[1]-pp[0]+1} p.) and PDF range {a}–{b} ({n_pdf} p.) differ in length')
        for end, pdfp in ((pp[0], a), (pp[1], b)):
            real = printed.get((v, pdfp))
            if end is not None and real is not None and real != end:
                add(sid, 'error', 'SC-MAP', f'PDF {pdfp} is printed p. {real}, not {end}', f'{VOL_NAME.get(v, v)}, PDF {pdfp}', f'cite p. {real}')
        if n_pdf > wide:
            add(sid, 'check', 'SC-WIDE', f'span covers {n_pdf} pages, more than one Office needs', f'{VOL_NAME.get(v, v)}, PDF {a}–{b}', 'narrow the span to the Office itself')
        for x in range(a, b + 1):
            keys.append((v, x))
            w = non1942.get((v, x))
            if w and expect_source == '1942' and sp.get('source') == '1942':
                add(sid, 'error', 'SC-NON1942', f'span includes a page that is not from the 1942 printing ({w[:60]})', f'{VOL_NAME.get(v, v)}, PDF {x}'); break
    if scan.get('total_pages') not in (None, total):
        add(sid, 'error', 'SC-TOTAL', f'total_pages {scan.get("total_pages")} but spans add up to {total}')
    cit = scan.get('citation', '')
    m = re.search(r'pp?\. (\d+)(?:–(\d+))?', cit)
    if m and scan.get('spans'):
        sp = scan['spans'][0]; pp = sp.get('printed_pages') or [None, None]
        c0, c1 = int(m.group(1)), int(m.group(2) or m.group(1))
        if pp[0] is not None and (c0, c1) != tuple(pp):
            add(sid, 'error', 'SC-CITE', f'citation says pp. {c0}–{c1}, span says {pp[0]}–{pp[1]}')
        if c1 < c0: add(sid, 'error', 'SC-CITE', f'citation range runs backwards: "{cit}"')
    return keys

def check_text(sid, keys, limit=None):
    bad = []
    missing = [k for k in keys if k not in corpus and k not in non1942]
    if missing and len(missing) == len(keys) and keys:
        add(sid, 'error', 'TX-MISSING', f'none of the {len(keys)} cited pages is in the corpus text',
            f'{VOL_NAME.get(missing[0][0])}, PDF {missing[0][1]}…', 'add the pages to the corpus')
    elif missing:
        add(sid, 'note', 'TX-MISSING', f'{len(missing)} of {len(keys)} cited pages are not in the corpus text',
            ', '.join(f'PDF {k[1]}' for k in missing[:6]) + (' …' if len(missing) > 6 else ''))
    for k in keys:
        m = page_metrics(k)
        if not m: continue
        loc = f'{VOL_NAME.get(k[0])}, PDF {k[1]}, p. {printed.get(k) or "?"}'
        if m['oov'] is not None and m['oov'] >= 0.10: bad.append(('TX-OOV', f'{m["oov"]*100:.0f}% unknown words', loc))
        if m.get('midline', 0) >= 1: bad.append(('TX-COLUMNS', f'{m["midline"]} line(s) where the two columns run together (a word broken mid-line)', loc))
        if m.get('debris', 0) >= 3: bad.append(('TX-DEBRIS', f'{m["debris"]} unrepaired OCR forms (e.g. "::" or "re" for æ, digits in words)', loc))
        if m['stray_numbers']: bad.append(('TX-STRAY', f'{m["stray_numbers"]} stray number line(s) in the text', loc))
    for code, n in collections.Counter(c for c, _, _ in bad).items():
        ex = [b for b in bad if b[0] == code]
        sev = 'error' if code in ('TX-COLUMNS', 'TX-DEBRIS') else 'check'
        add(sid, sev, code, f'{n} cited page(s): ' + ex[0][1], '; '.join(e[2] for e in ex[:4]) + (' …' if len(ex) > 4 else ''),
            're-read these pages column by column (DIGITIZATION.md §2–4)')

def title_checks(sid, t, lat=True):
    if not t: add(sid, 'note', 'TI-EMPTY', 'no Latin title'); return
    if re.match(r'^\s*\[?\d{1,4}\]?\s', t) or re.search(r'\s\[?\d{1,4}\]?\s*$', t):
        add(sid, 'error', 'TI-PAGENO', 'page number left in the title', f'"{t}"', 'strip the number')
    if lex:
        raw = re.findall(r"[A-Za-zÀ-ÿæœÆŒ]+", t)
        raw_np = [m.group(0) for m in re.finditer(r"[A-Za-zÀ-ÿæœÆŒ]+(?!\.)", t)]
        abbr = [w for w in raw_np if (len(w) >= 4 and len(w) % 2 == 0 and all(w[i].isupper() and w[i + 1] == w[i].lower() for i in range(0, len(w), 2)))
                or w in ('ApEv', 'AbbD', 'EpD', 'EpC', 'PpMm')]
        if abbr: add(sid, 'note', 'TI-ABBREV', f'plural abbreviation written without points: {", ".join(abbr)}', f'"{t}"', 'write e.g. "PP. MM." / "EE. CC."')
        unk = [norm(w) for w in raw if w not in abbr and w[:1].islower() and len(w) > 2 and lex[norm(w)] == 0]
        unk += [norm(w) for w in raw if w not in abbr and w[:1].isupper() and len(w) > 3 and lex[norm(w)] == 0 and re.search(r'(re|rre|ce)$|[A-Z]{2,}[a-z]|[a-z][A-Z]', w)]
        if unk: add(sid, 'check', 'TI-OCR', f'title has word(s) not in the Latin lexicon: {", ".join(unk[:5])}', f'"{t}"', 'correct from the scan')
    if re.search(r'[~|\\_{}<>]|\b[A-Za-z]\d|\d[A-Za-z]{2,}', t): add(sid, 'error', 'TI-JUNK', 'OCR debris in the title', f'"{t}"')

# ---- per-namespace checks ----
for h in hours['hours']:
    check_scan(h['serial_id'], h.get('ordinarium_1942'), wide=40, need=h['hour_code'] != 'H00')
    for s in h['slots']:
        for k in ('title_la',):
            if not s.get(k): add(s['serial_id'], 'note', 'TI-EMPTY', 'slot has no Latin title')
for w in psal['weekdays']:
    for h in w['hours']:
        if h['hour_serial_id'] not in ids: add(h['serial_id'], 'error', 'RF-HOUR', f'hour {h["hour_serial_id"]} does not exist')
        keys = check_scan(h['serial_id'], h.get('scan_1942'), wide=25)
        check_text(h['serial_id'], keys)
spans_seen = collections.defaultdict(list)
for c in comm['commune'] + comm['supplements']:
    sid = c['serial_id']; sc = c.get('scan_1942')
    keys = check_scan(sid, sc, expect_source='1942' if sid in comm_ids else 'supplement', wide=60)
    if sc: spans_seen[json.dumps(sc['spans'], sort_keys=True)].append(sid)
    check_text(sid, keys)
for k, v in spans_seen.items():
    if len(v) > 1:
        for sid in v: add(sid, 'check', 'SC-SHARED', f'cites exactly the same pages as {", ".join(x for x in v if x != sid)}', fix='give each Common its own pages')
# Commune nesting: spans of different Commons in one volume that overlap
cspans = []
for c in comm['commune']:
    for sp in (c.get('scan_1942') or {}).get('spans', []): cspans.append((c['serial_id'], sp['volume'], *sp['pdf_pages']))
for i, a in enumerate(cspans):
    for b in cspans[i + 1:]:
        if a[1] == b[1] and a[2] <= b[3] and b[2] <= a[3] and (a[2], a[3]) != (b[2], b[3]):
            add(a[0], 'error', 'SC-OVERLAP', f'pages overlap {b[0]} (PDF {a[2]}–{a[3]} vs {b[2]}–{b[3]})', fix='each Common occupies its own run of pages')

# Sanctoral and temporal
WEEKDAY_DIGIT = {6: '0', 0: '2', 1: '3', 2: '4', 3: '5', 4: '6', 5: '7'}
for e in temp['entries']:
    sid = e['serial_id']; title_checks(sid, e.get('title_la'))
    ck = e.get('canonical_key') or ''; last = sid[-1]; expd = None
    if re.match(r'D_', ck): expd = '0'
    elif re.search(r'_f([2-6])$', ck): expd = re.search(r'_f([2-6])$', ck).group(1)
    elif re.search(r'_fs$|^S_', ck): expd = '7'
    elif re.match(r'Ember_.*_([2-7])$', ck): expd = {'4': '4', '6': '6', '7': '7'}.get(ck[-1])
    if expd and expd != last and e['day_kind'] not in ('major_feast', 'octave_day', 'vigil', 'resumed_sunday') and not re.fullmatch(r'T07-(4\d\d|9\d\d)', sid[9:]):
        add(sid, 'error', 'ID-COORD', f'day digit {last} but {ck} is day {expd} (0 Sun, 2 Mon … 7 Sat)', f'"{e.get("title_la")}"', 'renumber to the grammar')
    if ck.startswith('S_') and e['day_kind'] == 'sunday': add(sid, 'error', 'ID-KIND', f'{ck} is a Saturday but day_kind is "sunday"', f'"{e.get("title_la")}"')
    wds = collections.Counter(datetime.date.fromisoformat(d).weekday() for d in e.get('sample_dates', []))
    if e['day_kind'] == 'sunday' and wds and 6 not in wds: add(sid, 'error', 'ID-KIND', 'day_kind "sunday" but no sample date is a Sunday', ', '.join(e['sample_dates'][:3]))
    if re.fullmatch(r'(De ea|Feria [IVX]+|Sabbato|Feria)', (e.get('title_la') or '').strip()):
        add(sid, 'note', 'TI-GENERIC', f'title "{e["title_la"]}" does not say which week or season', fix='give the full title, e.g. "Feria IV infra Hebdomadam I Adventus"')
    for oid in e.get('ordotools_ids', []):
        if omap.get(oid) != sid: add(sid, 'error', 'RF-MAP', f'ordotools id {oid} maps to {omap.get(oid)} in ordotools_id_map.json')
        rk = rank_of.get(oid)
        if rk and e.get('rank') and e['rank'].lower() not in {x.lower() for x in rk}: add(sid, 'error', 'RK-DIFF', f'rank "{e["rank"]}" but ordotools gives "{rk.most_common(1)[0][0]}" for {oid}')
        if rk and not e.get('rank'): add(sid, 'note', 'RK-EMPTY', f'no rank; ordotools gives "{rk.most_common(1)[0][0]}"')
    keys = check_scan(sid, e.get('scan_1942'), wide=30, need=e.get('scan_status', 'confirmed_1942') == 'confirmed_1942' and e['day_kind'] not in ('feria',))
    check_text(sid, keys)
    if e.get('office_profile_id') not in prof_ids: add(sid, 'error', 'RF-PROFILE', f'profile {e.get("office_profile_id")} does not exist')
    for s in e.get('proper_hour_slots', []):
        if s not in slot_ids: add(sid, 'error', 'RF-SLOT', f'proper slot {s} does not exist in hours_skeleton.json')

COMMUNE_HINT = [(r'dedicat', {'BRV-1942-C08'}), (r'\bvirgin', {'BRV-1942-C06'}), (r'(vidu|nec virgin|non virgin)', {'BRV-1942-C07'}), (r'\bapostol', {'BRV-1942-C01', 'BRV-1942-C11'}),
                (r'\bmartyr(um|ibus)\b|\bmartyrum\b|\bss\.', {'BRV-1942-C03', 'BRV-1942-C11'}), (r'\b(episcop|pontific)', {'BRV-1942-C04', 'BRV-1942-C12', 'BRV-1942-C02', 'BRV-1942-C03'}),
                (r'\b(abbat|confessor)', {'BRV-1942-C05', 'BRV-1942-C04', 'BRV-1942-C12'}), (r'dedicat', {'BRV-1942-C08'})]
MON3 = ['ian', 'feb', 'mar', 'apr', 'mai', 'iun', 'iul', 'aug', 'sep', 'oct', 'nou', 'dec']
date_pages = collections.defaultdict(list)
for k, h in heads.items():
    for m in re.finditer(r'die\s+(\d{1,2})\s+([a-z]{3})', norm(h)):
        if m.group(2) in MON3 and k not in non1942: date_pages['%02d-%02d' % (MON3.index(m.group(2)) + 1, int(m.group(1)))].append(k)
def where_is(mmdd):
    ks = sorted(date_pages.get(mmdd, []))
    if not ks: return ''
    runs = []
    for k in ks:
        if runs and runs[-1][0] == k[0] and k[1] - runs[-1][2] <= 2: runs[-1][2] = k[1]
        else: runs.append([k[0], k[1], k[1]])
    return '; '.join(f'{VOL_NAME[v]}, PDF {a}–{b} (p. {printed.get((v, a))}–{printed.get((v, b))})' for v, a, b in runs[:3])
vol_by_month = collections.defaultdict(collections.Counter)
for e in sanc['entries']:
    for sp in (e.get('scan_1942') or {}).get('spans', []): vol_by_month[e['mm_dd'][:2]][sp['volume']] += 1
for e in sanc['entries']:
    sid = e['serial_id']; mm, dd = e['mm_dd'].split('-')
    if sid[10:12] != mm or sid[13:15] != dd: add(sid, 'error', 'ID-COORD', f'ID encodes {sid[10:12]}-{sid[13:15]} but mm_dd is {e["mm_dd"]}')
    title_checks(sid, e.get('title_la'))
    t = norm(e.get('title_la') or '')
    m = re.search(r'die (\d{1,2}) (ianuarii|februarii|martii|aprilis|maii|iunii|iulii|augusti|septembris|octobris|nouembris|decembris)', t)
    MONTHS = ['ianuarii', 'februarii', 'martii', 'aprilis', 'maii', 'iunii', 'iulii', 'augusti', 'septembris', 'octobris', 'nouembris', 'decembris']
    if m and (int(m.group(1)) != int(dd) or MONTHS.index(m.group(2)) + 1 != int(mm)):
        add(sid, 'error', 'TI-DATE', f'title is for {m.group(1)} {m.group(2)}, ID is for {e["mm_dd"]}', f'"{e["title_la"]}"', 'the title or the date is wrong: check the running head')
    if re.search(r'dominica|feria [iuvx]+ infra|post (epiphaniam|pentecosten)', t) and e['day_kind'] == 'feast':
        add(sid, 'error', 'TI-TEMPORAL', 'a movable (Temporal) day filed as a fixed-date feast', f'"{e["title_la"]}"', 'replace with the feast fixed on this date')
    if not e.get('rank'): add(sid, 'note', 'RK-EMPTY', 'no rank' + (' (ordotools has one)' if e.get('ordotools_ids') else ''))
    if not e.get('ordotools_ids') and e['edition_1942_status'] != 'post_1942_absent':
        add(sid, 'note', 'RF-NOORDO', 'not linked to any ordotools id, so the calendar never reaches it')
    for oid in e.get('ordotools_ids', []):
        if omap.get(oid) != sid: add(sid, 'error', 'RF-MAP', f'ordotools id {oid} maps to {omap.get(oid)}')
        md = collections.Counter(d[5:] for d in dates_of.get(oid, []))
        if md and e['mm_dd'] not in md: add(sid, 'error', 'RF-DATE', f'ordotools never puts {oid} on {e["mm_dd"]} (2025–2030: {", ".join(sorted(md))})')
        rk = rank_of.get(oid)
        if rk and e.get('rank') and e['rank'].lower() not in {x.lower() for x in rk}: add(sid, 'error', 'RK-DIFF', f'rank "{e["rank"]}" but ordotools gives "{rk.most_common(1)[0][0]}"')
    c = e.get('commune_serial_id')
    if c and c not in comm_ids: add(sid, 'error', 'RF-COMMUNE', f'commune {c} does not exist')
    if c:
        for pat, ok in COMMUNE_HINT:
            if re.search(pat, t) and c not in ok:
                add(sid, 'check', 'CM-KIND', f'title suggests {"/".join(sorted(ok))} but linked to {c}', f'"{e["title_la"]}"'); break
    s = e.get('supplement_serial_id')
    if s and s not in sup_ids: add(sid, 'error', 'RF-SUP', f'supplement {s} does not exist')
    if e.get('office_profile_id') not in prof_ids: add(sid, 'error', 'RF-PROFILE', f'profile {e.get("office_profile_id")} does not exist')
    for sl in e.get('proper_hour_slots', []):
        if sl not in slot_ids: add(sid, 'error', 'RF-SLOT', f'proper slot {sl} does not exist')
    need = e['edition_1942_status'] in ('confirmed_1942', 'confirmed_1942_plus_supplement')
    keys = check_scan(sid, e.get('scan_1942'), wide=25, need=need)
    usual = vol_by_month[mm].most_common(1)[0][0] if vol_by_month[mm] else None
    for sp in (e.get('scan_1942') or {}).get('spans', []):
        if False:
            add(sid, 'check', 'SC-VOLUME', f'cites {VOL_NAME[sp["volume"]]}; feasts of this month are in {VOL_NAME[usual]}', f'PDF {sp["pdf_pages"][0]}')
    if keys and corpus_by_date.get(e['mm_dd']) and not set(keys) & corpus_by_date[e['mm_dd']]:
        k = sorted(corpus_by_date[e['mm_dd']])[0]
        add(sid, 'error', 'SC-WRONGPAGE', 'cited pages are not the pages the corpus holds for this date',
            f'corpus has {VOL_NAME[k[0]]}, PDF {k[1]} (p. {printed.get(k)})', 'cite the corpus pages')
    if heads and keys:
        h = norm(heads.get(keys[0], '')).replace(' ii ', ' 11 ').replace('die ii', 'die 11')
        if re.search(r'\bdie\b', h) and not re.search(r'\b%d\b' % int(dd), h) and not re.search(r'\b%d\b' % int(dd), norm(heads.get(keys[-1], ''))):
            hint = where_is(e['mm_dd'])
            add(sid, 'error' if hint else 'check', 'SC-HEAD', f'the cited page\'s running head is for another day: "{heads[keys[0]][:55]}"',
                f'running heads for {e["mm_dd"]}: {hint}' if hint else 'no running head for this date found', 'cite the pages under this date\'s running head' if hint else 'find the page by eye')
    # does the feast's own name appear in the running heads of the pages cited?
    if heads and keys and e['edition_1942_status'] in ('confirmed_1942', 'commune_or_inline', 'confirmed_1942_plus_supplement'):
        STOP = {'sancti', 'sanctae', 'sanctorum', 'beatae', 'mariae', 'uirginis', 'ioannis', 'confessoris', 'martyris', 'martyrum', 'episcopi', 'abbatis',
                'ecclesiae', 'doctoris', 'apostoli', 'papae', 'uiduae', 'octauam', 'octaua', 'infra', 'uigilia', 'domini', 'festo', 'sanctissimi', 'iesu', 'christi',
                'pontificis', 'regis', 'fratrum', 'sociorum', 'fundatoris', 'ordinis', 'uirginum', 'patris', 'apostolorum', 'euangelistae', 'pauli', 'petri'}
        words = [w for w in TOK.findall(norm(e.get('title_la') or '')) if len(w) >= 6 and w not in STOP]
        hits = {}
        for w in words:
            stem = w[:6]
            hits[w] = [k for k, h in heads.items() if stem in norm(h) and k not in non1942]
        if words and all(hits[w] for w in words):
            w = min(words, key=lambda x: len(hits[x]))
            if len(hits[w]) <= 40 and not set(hits[w]) & set(keys) and not any(abs(k[1] - c[1]) <= 1 and k[0] == c[0] for k in hits[w] for c in keys):
                ks = sorted(hits[w]); runs = []
                for k in ks:
                    if runs and runs[-1][0] == k[0] and k[1] - runs[-1][2] <= 2: runs[-1][2] = k[1]
                    else: runs.append([k[0], k[1], k[1]])
                where = '; '.join(f'{VOL_NAME[v]}, PDF {a}–{b} (p. {printed.get((v, a))}–{printed.get((v, b))})' for v, a, b in runs[:3])
                add(sid, 'error' if len(hits[w]) <= 12 else 'check', 'SC-WRONGFEAST', f'the feast\'s name ("{w}") is in no running head of the cited pages', f'heads naming it: {where}', 'cite those pages')
    check_text(sid, keys)
    # profile rules
    r = (e.get('rank') or '').lower(); p = e.get('office_profile_id')
    exp = None
    if 'octav' in t and e['day_kind'] != 'feast': exp = {'BRV-1942-PRF-013'}
    elif 'i classis' in r or 'ii classis' in r: exp = {'BRV-1942-PRF-001', 'BRV-1942-PRF-012'}
    elif r.startswith('semiduplex'): exp = {'BRV-1942-PRF-002', 'BRV-1942-PRF-013'}
    elif r.startswith('simplex'): exp = {'BRV-1942-PRF-003'}
    elif r.startswith('duplex'): exp = {'BRV-1942-PRF-000', 'BRV-1942-PRF-013'}
    if exp and p not in exp and p not in ('BRV-1942-PRF-014', 'BRV-1942-PRF-010', 'BRV-1942-PRF-010P', 'BRV-1942-PRF-011', 'BRV-1942-PRF-012E'): add(sid, 'check', 'PR-RANK', f'rank "{e.get("rank")}" usually takes {"/".join(sorted(exp))}, linked to {p}')
    if 'in octaua' in t and p == 'BRV-1942-PRF-000': add(sid, 'check', 'PR-OCTAVE', 'an octave day linked to the baseline profile, not PRF-013', f'"{e["title_la"]}"')

# ordotools map targets
for oid, sid in omap.items():
    if sid not in ids: add(sid or '(none)', 'error', 'RF-MAP', f'ordotools id {oid} maps to an ID that does not exist')
unreached = [oid for oid in rank_of if oid not in omap]
for oid in unreached[:400]:
    add('(unmapped) ' + oid, 'error', 'RF-UNMAPPED', f'ordotools day {oid} has no BRV-1942 ID', f'e.g. {dates_of[oid][0]}', 'add it to ordotools_id_map.json')

os.makedirs(OUT, exist_ok=True)
SEV = {'error': 0, 'check': 1, 'note': 2}
issues.sort(key=lambda x: (x['serial_id'], SEV[x['severity']], x['code']))
with open(os.path.join(OUT, 'errors_by_id.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['serial_id', 'severity', 'code', 'what', 'evidence', 'fix']); w.writeheader(); w.writerows(issues)
summary = {'ids_checked': total, 'ids_with_issues': len({i['serial_id'] for i in issues if i['serial_id'] in ids}),
           'by_severity': collections.Counter(i['severity'] for i in issues), 'by_code': collections.Counter(i['code'] for i in issues),
           'ids_with_errors': len({i['serial_id'] for i in issues if i['severity'] == 'error' and i['serial_id'] in ids}),
           'by_namespace': {k: {'ids': sum(1 for s in kind_of if kind_of[s] == k),
                                'with_errors': len({i['serial_id'] for i in issues if i['severity'] == 'error' and kind_of.get(i['serial_id']) == k}),
                                'with_any': len({i['serial_id'] for i in issues if kind_of.get(i['serial_id']) == k})} for k in sorted(set(kind_of.values()))},
           'corpus_pages': len(corpus), 'corpus_page_records': sum(len(v) for v in corpus.values()),
           'ocr_engines': collections.Counter(v[0][1].get('ocr_engine') for v in corpus.values())}
json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1, default=dict)
print(json.dumps(summary, indent=1, default=dict))
