"""B2 exploratory (post hoc, see eval/out/tests/B2_results.md Deviations): recall of 'behind' boxes when person
pixels inside the nearer overlapping boxes are not counted (they may belong to the occluder). Rows whose whole width
is inside nearer boxes are dropped from the denominator; a box with < 2 such rows counts as not found.
    python eval/tests/b2_exploratory_exclude_nearer.py <railgoerl24 dir> <out dir>"""
import json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b2_railgoerl_behind import PERSONS, clip

src, out = sys.argv[1], sys.argv[2]
truth = json.load(open(os.path.join(src, 'truth.json'), encoding='utf-8'))
lut = np.zeros(256, bool); lut[list(PERSONS)] = True
res = []
for t in truth:
    boxes = [dict(b, cb=clip(b['box'])) for b in t['boxes'] if b['cls'] == 'person']
    boxes = [b for b in boxes if b['cb'][2] - b['cb'][0] >= 1 and b['cb'][3] - b['cb'][1] >= 2]
    if len(boxes) < 2:
        continue
    lab = None
    for i, b in enumerate(boxes):
        if b['truncated']:
            continue
        x0, y0, x1, y1 = b['cb']
        mask = np.zeros((y1 - y0, x1 - x0), bool)
        for j, o in enumerate(boxes):
            a0, b0, a1, b1 = o['cb']
            ix0, iy0, ix1, iy1 = max(x0, a0), max(y0, b0), min(x1, a1), min(y1, b1)
            if j != i and ix1 > ix0 and iy1 > iy0 and b1 > y1:
                mask[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0] = True
        if not mask.any():
            continue
        if lab is None:
            lab = cv2.imread(os.path.join(src, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
        sub = lut[lab[y0:y1, x0:x1]] & ~mask
        free = ~mask.all(1)
        cov = float(sub.any(1)[free].mean()) if free.sum() >= 2 else 0.0
        res.append(dict(h=y1 - y0, covered=float(mask.mean()), cover_excl=cov))
json.dump(res, open(os.path.join(out, 'b2_exploratory.json'), 'w', encoding='utf-8'))
cell = lambda s: '-' if not s else f'{np.mean([r["cover_excl"] >= 0.5 for r in s]):.2f} ({len(s)})'
print('| behind, occluder pixels excluded | 14-30 px | 30-60 px | >= 60 px | all >= 14 px |\n|---|---|---|---|---|')
for lo, hi in ((0, .25), (.25, .5), (.5, .75), (.75, 1.01), (0, 1.01)):
    s = [r for r in res if lo <= r['covered'] < hi]
    print(f'| covered {lo:.2f}-{min(hi, 1):.2f} | {cell([r for r in s if 14 <= r["h"] < 30])} | {cell([r for r in s if 30 <= r["h"] < 60])} | {cell([r for r in s if r["h"] >= 60])} | {cell([r for r in s if r["h"] >= 14])} |')
