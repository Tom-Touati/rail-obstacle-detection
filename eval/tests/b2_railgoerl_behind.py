"""B2 (#98): RailGoerl24 segmenter recall for persons hidden behind a nearer person vs isolated persons, by box
height. Pre-registered in eval/out/tests/B2_prereg.md. Report only, no pass/fail.

Recall definition and box handling are those of eval/external/railgoerl_eval.py (person pixels on >= 50 % of the box
rows; lying persons: rows or columns; truncated boxes excluded). Groups, per untruncated person box:
  behind    IoU > 0 with another person box in the frame whose bottom edge is strictly lower (nearer)
  front     overlaps only person boxes whose bottom edge is not lower (it hides others, or ties)
  isolated  IoU = 0 with every other person box
'covered' = share of the box area inside the union of the nearer overlapping boxes.

    python eval/tests/b2_railgoerl_behind.py <railgoerl24 dir> <out dir>
"""
import json, os, sys
import cv2, numpy as np

PERSONS = (19, 20, 21, 22)
BINS = [(0, 14), (14, 30), (30, 60), (60, 120), (120, 2000)]


def clip(b):
    x0, y0, x1, y1 = [int(round(v)) for v in b]
    return max(0, x0), max(0, y0), min(1280, x1), min(720, y1)


def main(src, out):
    os.makedirs(out, exist_ok=True)
    truth = json.load(open(os.path.join(src, 'truth.json'), encoding='utf-8'))
    lut = np.zeros(256, bool); lut[list(PERSONS)] = True
    recs = []
    for t in truth:
        boxes = [dict(b, cb=clip(b['box'])) for b in t['boxes'] if b['cls'] == 'person']
        boxes = [b for b in boxes if b['cb'][2] - b['cb'][0] >= 1 and b['cb'][3] - b['cb'][1] >= 2]
        if not boxes:
            continue
        lab = cv2.imread(os.path.join(src, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
        if lab is None:
            continue
        pm = lut[lab]
        for i, b in enumerate(boxes):
            x0, y0, x1, y1 = b['cb']
            sub = pm[y0:y1, x0:x1]
            nearer = farther = 0
            mask = np.zeros((y1 - y0, x1 - x0), bool)
            for j, o in enumerate(boxes):
                if j == i:
                    continue
                a0, b0, a1, b1 = o['cb']
                ix0, iy0, ix1, iy1 = max(x0, a0), max(y0, b0), min(x1, a1), min(y1, b1)
                if ix1 <= ix0 or iy1 <= iy0:
                    continue                                   # IoU = 0
                if b1 > y1:                                    # bottom edge strictly lower = nearer
                    nearer += 1
                    mask[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0] = True
                else:
                    farther += 1
            grp = 'behind' if nearer else 'front' if farther else 'isolated'
            recs.append(dict(stem=t['stem'], scenario=t['scenario'], tags=t['tags'], h=y1 - y0, truncated=b['truncated'],
                             group=grp, covered=float(mask.mean()), cover=float(sub.any(1).mean()),
                             cover_w=float(sub.any(0).mean())))
    json.dump(recs, open(os.path.join(out, 'b2_records.json'), 'w', encoding='utf-8'))
    det = lambda r: max(r['cover'], r['cover_w'] if 'lying' in r['tags'] else 0) >= 0.5
    R = [r for r in recs if not r['truncated']]
    cell = lambda s: '-' if not s else f'{np.mean([det(r) for r in s]):.2f} ({len(s)})'
    L = [f'RailGoerl24: {len(R)} untruncated person boxes; behind {sum(r["group"] == "behind" for r in R)}, '
         f'front {sum(r["group"] == "front" for r in R)}, isolated {sum(r["group"] == "isolated" for r in R)}', '',
         '| group | ' + ' | '.join(f'{lo}-{hi} px' for lo, hi in BINS) + ' | all >= 14 px |', '|---|' + '---|' * (len(BINS) + 1)]
    for g in ('behind', 'front', 'isolated', 'all'):
        s = [r for r in R if g == 'all' or r['group'] == g]
        L.append(f'| {g} | ' + ' | '.join(cell([r for r in s if lo <= r['h'] < hi]) for lo, hi in BINS)
                 + f' | {cell([r for r in s if r["h"] >= 14])} |')
    L += ['', 'Cells: recall (n). "all" must reproduce eval/out/railgoerl24_summary.md (consistency check).', '',
          '| behind: share of box covered by nearer boxes | 14-30 px | 30-60 px | >= 60 px | all >= 14 px |', '|---|---|---|---|---|']
    for lo, hi in ((0, .25), (.25, .5), (.5, .75), (.75, 1.01)):
        s = [r for r in R if r['group'] == 'behind' and lo <= r['covered'] < hi]
        L.append(f'| {lo:.2f}-{min(hi, 1):.2f} | {cell([r for r in s if 14 <= r["h"] < 30])} | {cell([r for r in s if 30 <= r["h"] < 60])} '
                 f'| {cell([r for r in s if r["h"] >= 60])} | {cell([r for r in s if r["h"] >= 14])} |')
    L += ['', '| scenario tag | behind (>= 14 px) | isolated (>= 14 px) |', '|---|---|---|']
    for tg in sorted({x for r in R for x in r['tags']}):
        s = [r for r in R if tg in r['tags'] and r['h'] >= 14]
        L.append(f'| {tg} | {cell([r for r in s if r["group"] == "behind"])} | {cell([r for r in s if r["group"] == "isolated"])} |')
    txt = '\n'.join(L) + '\n'
    open(os.path.join(out, 'b2_table.md'), 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
