"""Reference person-label (F1) and blob (F2) rates of REAL OSDaR23 persons per pixel-size tier (prereg section 4, secondary,
unpaired). Boxes: annotated 2D person boxes, not clipped, occlusion '0-25 %', in the ride's pixel scale.
    python eval/paste_realism_osdar.py <osdar23 prepared folder> <folder with <seq>/labels/*.png> > table.md
"""
import glob, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paste_realism_metrics as M

TIERS = [0.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 45.0]
root, segroot = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(glob.glob(os.path.join(root, '*', 'truth.json'))):
    d = json.load(open(f, encoding='utf-8')); seq = os.path.basename(os.path.dirname(f))
    for fr in d['frames']:
        lp = os.path.join(segroot, seq, 'labels', fr['frame'][:-4] + '.png')
        if not os.path.exists(lp):
            continue
        lab = np.array(Image.open(lp))
        for b in fr['boxes2d']:
            if b['type'] == 'person' and not b['clipped'] and b['occlusion'] == '0-25 %':
                h = b['box'][3] - b['box'][1]
                t = max(k for k, e in enumerate(TIERS) if h >= e)
                f1, f2 = M.f1_f2(lab, b['box'])
                rows.append((t, f1, f2))
print('| tier group | n | F1 | F2 |\n|---|---|---|---|')
for g, ts in (('tiers 0-2', (0, 1, 2)), ('tiers 3-4', (3, 4)), ('tiers 5-7', (5, 6, 7)), ('all', tuple(range(8)))):
    rr = [r for r in rows if r[0] in ts]
    n = len(rr)
    if n:
        k1, k2 = sum(r[1] for r in rr), sum(r[2] for r in rr)
        print(f'| {g} | {n} | {k1 / n:.2f} {M.wilson(k1, n)} | {k2 / n:.2f} {M.wilson(k2, n)} |')
