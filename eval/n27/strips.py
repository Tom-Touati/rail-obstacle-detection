"""N27: zoomed body tracks over time.   python eval/n27/strips.py <run pkl> <package dir> <out.png> <body id,...|top N> [frames per track]"""
import pickle, sys, os
import cv2
import numpy as np
R = pickle.load(open(sys.argv[1], 'rb')); pk, out, what = sys.argv[2:5]; K = int(sys.argv[5]) if len(sys.argv) > 5 else 8; seen = {}
for f in R:
    for b in f['bodies']['list']:
        if b['now']: seen.setdefault(b['id'], []).append((f, b))
ids = [int(x) for x in what.split(',')] if not what.startswith('top') else sorted(sorted(seen, key=lambda i: -len(seen[i]))[:int(what[3:])])
rows = []
for i in ids:
    S = seen[i]; S = [S[j] for j in np.linspace(0, len(S) - 1, K).astype(int)]; r = []
    for f, b in S:
        im = cv2.imread(os.path.join(pk, f['file'])); x = b['box']; half = max(22, 1.3 * x['h']); T = 200; k = T / (2 * half); cy = x['v'] - .4 * x['h']
        t = cv2.warpAffine(im, np.array([[k, 0, T / 2 - k * x['u']], [0, k, T / 2 - k * cy]]), (T, T), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); X = lambda u: int(k * (u - x['u']) + T / 2); Y = lambda v: int(k * (v - cy) + T / 2)
        cv2.rectangle(t, (X(x['u'] - x['w'] / 2), Y(x['v'] - x['h'])), (X(x['u'] + x['w'] / 2), Y(x['v'])), (255, 200, 0), 1); bx = sorted(b['fit'].items(), key=lambda a: -a[1])[:2]; pos = {o['id'][1:]: o['s_obj'] for o in f['objects']}
        for (tid, _), c in zip(bx, ((0, 220, 0), (0, 140, 255))): y = Y(f['bodies']['hor'] + 10600 / max(pos.get(str(tid), 1e5) - f['odo_exp'], 5)); cv2.line(t, (0, y), (30, y), c, 2); cv2.line(t, (T - 30, y), (T, y), c, 2)
        for j, s in enumerate((f"#{i} f{f['index']} Z{b['s'] - f['odo_exp']:.0f}+-{b['sd']:.0f}", ' '.join(f'r{a}@{pos.get(str(a), 0) - f["odo_exp"]:.0f}:{v:.1f}' for a, v in bx))): cv2.putText(t, s, (2, 12 + j * 180), 0, .38, (0, 0, 0), 3); cv2.putText(t, s, (2, 12 + j * 180), 0, .38, (255, 255, 255), 1)
        r.append(t)
    rows.append(np.hstack(r))
cv2.imwrite(out, np.vstack(rows)); print(out, ids)
