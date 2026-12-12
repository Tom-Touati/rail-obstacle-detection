"""Step 8.1: clean negatives. A clear / parallel / switch / switch_side crop of the step-7 calibration set (calib_meta.json) is kept only if
the rail mask shows our track at its foot row and a few rows around (variants/region.gauge_ok): one run of mask, one track wide and centred on
the crop's point (clear, parallel, clear_u); at a switch at least 0.35 band widths of mask on each side of the point (switch); for the old
switch_side crops (a fixed 2 m beside our centre) the point itself must lie on rail mask. Positives and poles are not touched.
    python calib8_clean.py DIR  -> DIR/calib_keep.json (indices kept), prints how many are dropped per split and category;
                                   DIR/calib8_dropped.jpg = a sample of the dropped crops (what the old negatives showed)
Then:  python calib_llr.py DIR plain out/llr_clean.json DIR/calib_keep.json out/llr_plain_v2.json   (refit + what changes)"""
import collections, json, os, random, sys

import cv2
import numpy as np

from common import DATA
from variants import region as R

if __name__ == '__main__':
    D = sys.argv[1]; M = json.load(open(os.path.join(D, 'calib_meta.json'), encoding='utf-8')); keep, n, drop, why = [], collections.Counter(), collections.Counter(), collections.Counter(); bad = []; mc = {}
    for i, x in enumerate(M):
        if x['cat'] in ('positive', 'pole'): keep.append(i); continue
        st = os.path.splitext(os.path.basename(x['img']))[0]
        if st not in mc:
            p = os.path.join(DATA, 'masks', 'band', 'rail', st + '.png'); mc = {st: (cv2.imread(p, 0) > 127) if os.path.exists(p) else None}
        m = mc[st]; k = (x['split'], x['cat']); n[k] += 1
        if m is None: ok = False; why['no mask'] += 1
        elif x['cat'] == 'switch_side': ok = bool(m[int(np.clip(x['v'], 0, m.shape[0] - 1)), max(0, int(x['u']) - 1):int(x['u']) + 2].any()) if 0 <= x['u'] < m.shape[1] else False
        else: ok = R.gauge_ok(m, x['u'], x['v'], x['s'], switch=x['cat'] == 'switch')
        if ok: keep.append(i)
        else: drop[k] += 1; bad.append(i)
    json.dump(keep, open(os.path.join(D, 'calib_keep.json'), 'w', encoding='utf-8'))
    print('category            split   all  dropped')
    for k in sorted(n): print(f'{k[1]:18s} {k[0]:5s} {n[k]:5d} {drop[k]:5d}  ({100 * drop[k] / n[k]:.0f} %)')
    print('by size bin (clear + parallel + switch, DEV): ', {b: f"{sum(1 for i in bad if M[i]['bin'] == b and M[i]['split'] == 'DEV' and M[i]['cat'] in ('clear', 'parallel', 'switch'))}/{sum(1 for x in M if x['bin'] == b and x['split'] == 'DEV' and x['cat'] in ('clear', 'parallel', 'switch'))}" for b in range(6)}, why)
    random.Random(3).shuffle(bad); tiles = []
    for i in [j for j in bad if M[j]['cat'] in ('clear', 'parallel', 'switch') and M[j]['bin'] >= 1][:32]:
        x = M[i]; im = cv2.imread(x['img'])
        if im is None: continue
        im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; sd = max(24.0, 2.8 * x['s']) * 2; k = 224 / sd; A = np.float32([[k, 0, -(x['u'] - sd / 2) * k], [0, k, -(x['v'] - x['s'] - sd / 2) * k]])
        st = os.path.splitext(os.path.basename(x['img']))[0]; m = cv2.imread(os.path.join(DATA, 'masks', 'band', 'rail', st + '.png'), 0)
        c = cv2.warpAffine(im, A, (224, 224), flags=cv2.INTER_CUBIC); mm = cv2.warpAffine(m, A, (224, 224)) > 127; c[mm] = (0.6 * c[mm] + np.array([0, 100, 0])).astype(np.uint8)
        cv2.rectangle(c, (56, 56), (168, 168), (255, 255, 255), 1); cv2.putText(c, f"{x['cat']} {x['rec']} b{x['bin']}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(c)
    if tiles:
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 8); cv2.imwrite(os.path.join(D, 'calib8_dropped.jpg'), np.concatenate([np.concatenate(tiles[i:i + 8], 1) for i in range(0, len(tiles), 8)], 0))
