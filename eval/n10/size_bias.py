"""N10: measured body height / expected height of the DEV persons in the outside windows (newest crop, score > 0.01), per size tier.  python eval/n10/size_bias.py <dir>"""
import json, math, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, ROOT + '/solution_n10')
import crop25  # noqa: E402
from camera import FrameView  # noqa: E402
D = sys.argv[1]; W = json.load(open(D + '/far_meta.json')); C = np.load(D + '/maps/crop.npy', mmap_mode='r')
for lo, hi in ((0, 13), (13, 18), (18, 24), (24, 60)):
    q, m10 = [], []
    for i, w in enumerate(W):
        hp = crop25.HK / w['Z']
        if w['split'] != 'dev' or w['kind'] != 'person' or not lo <= hp < hi: continue
        L = []
        for k in range(10):
            m = np.asarray(C[i, k, 0], np.float32); g = crop25.gate(w['Z'], FrameView.row_tol); b = crop25.boxmean(m, hp)[g]
            if b.max() > .01:
                y, x = np.unravel_index(int(np.argmax(b)), b.shape); L.append(math.log(crop25.body_height(m, x + g[1].start, y + g[0].start, hp) / hp))
        q += L; m10 += [np.mean(L)] if L else []
    print(f'{lo}-{hi} px: frames {len(q)} median ln ratio {np.median(q):+.2f} sd {np.std(q):.2f}; mean over a window: median {np.median(m10):+.2f} sd {np.std(m10):.2f} n {len(m10)}')
