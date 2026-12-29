import os, glob, subprocess, csv, io, json, re, time, collections, difflib, pickle
import numpy as np
from PIL import Image
WORK = os.environ.get('OCR1942_WORK', '/tmp/ocr2')  # working folder for the pickles this pipeline passes along
SRC = '/mnt/user-data/uploads/opt/breviary-1942-work/pilot'; OUT = WORK + '/pilot'; os.makedirs(OUT, exist_ok=True)
def split(img):
    a = np.asarray(img.convert('RGB')).astype(int); g = a.mean(axis=2); dark = g < 110
    H, W = dark.shape
    # the rule under the running head: a row in the top 12% that is dark across most of the width
    rows = dark.mean(axis=1); top = 0
    for y in range(int(H * .12)):
        if rows[y] > .55: top = y + 6
    # the column rule: a column in the middle third dark down most of the body; else the emptiest column
    body = dark[top:]
    cols = body.mean(axis=0); lo, hi = int(W * .38), int(W * .62)
    x = lo + int(np.argmax(cols[lo:hi])) if cols[lo:hi].max() > .5 else lo + int(np.argmin(cols[lo:hi]))
    return top, x
def red_share(a, box):
    x, y, w, h = box; px = a[y:y+h, x:x+w].reshape(-1, 3)
    ink = px[px.mean(axis=1) < 170]
    if len(ink) < 8: return 0.0
    red = (ink[:, 0] > ink[:, 1] + 45) & (ink[:, 0] > ink[:, 2] + 35)
    return float(red.mean())
results = {}
for model, tessdata in (('lat', None), ('lat_best', '/tmp/tessbest')):
    t0 = time.time()
    for f in sorted(glob.glob(f'{SRC}/h*.jpg')):
        page = int(re.search(r'h(\d+)', f).group(1)); img = Image.open(f); top, x = split(img)
        a = np.asarray(img.convert('RGB')).astype(int)
        cols = []
        for ci, (x0, x1) in enumerate(((0, x - 4), (x + 4, img.width))):
            crop = img.crop((x0, top, x1, img.height)); crop.save(f'{OUT}/c.png')
            cmd = ['tesseract', f'{OUT}/c.png', '-', '-l', 'lat', '--psm', '6', 'tsv']
            if tessdata: cmd[3:3] = ['--tessdata-dir', tessdata]
            tsv = subprocess.run(cmd, capture_output=True, text=True).stdout
            lines = collections.OrderedDict()
            for r in csv.DictReader(io.StringIO(tsv), delimiter='\t', quoting=csv.QUOTE_NONE):
                if r['level'] != '5' or not r['text'].strip(): continue
                key = (int(r['block_num']), int(r['par_num']), int(r['line_num']))
                box = (int(r['left']) + x0, int(r['top']) + top, int(r['width']), int(r['height']))
                lines.setdefault(key, []).append({'w': r['text'], 'conf': float(r['conf']), 'red': round(red_share(a, box), 2), 'box': box})
            cols.append([ws for ws in lines.values()])
        results.setdefault(model, {})[page] = {'top': top, 'gutter': x, 'cols': cols}
    print(model, 'pages', len(results[model]), round(time.time() - t0), 's')
pickle.dump(results, open(WORK + '/pilot.pkl', 'wb'))
