"""Debug picture: bird's-eye strips (line coordinates) of a model's rail map for chosen pictures, with rails39's traced lines, own rails, switch rails.
python bev_debug.py MODEL_OUT MODEL out.jpg PKG:K [PKG:K ...]"""
import json, os, sys
import cv2
import numpy as np
import rails39 as R
import run_model39 as RM

mo, model, outp = sys.argv[1:4]; cols = []
for a in sys.argv[4:]:
    pkn, k = a.split(':'); pk, g, L = R.packs(pkn); e = min(L, key=lambda e: abs(e['odo'] - float(k[1:]))) if k[0] == '@' else min(L, key=lambda e: abs(e['k'] - int(k))); f = pk['frames'][e['k']]
    stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]
    im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), 0).astype(np.float32)
    prof = e['prof']
    if RM.CENTRE == 'tep':
        rec = [json.loads(l) for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8')]; rec = {q['k']: q for q in rec}
        prof = RM.tep_prof(rec.get(e['k'], {}), e['vh'], g, im.shape[0])
    M = R.Mosaic(g, int((e['odo'] + R.ZMAX) / R.DS) + 8); r = M.add(im, e['vh'], prof, e['odo']) if prof else None
    if r is None: print('no strip', a); continue
    i0, W = r
    sp, Ls, xl, xr, ev = R.spans(W, i0 * R.DS)
    V = cv2.cvtColor(np.clip(W, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); V = (V * 0.5).astype(np.uint8)
    X = lambda x: int((x + R.HALF) / R.DX)
    for ii, xx, sg in Ls:
        for i, x in zip(ii, xx): V[i, np.clip(X(x), 0, R.NX - 1)] = (0, 255, 0) if sg > 0 else (80, 80, 80)
    for i in range(len(W)):
        if np.isfinite(xl[i]): V[i, np.clip(X(xl[i]), 0, R.NX - 1)] = (255, 0, 0); V[i, np.clip(X(xr[i]), 0, R.NX - 1)] = (255, 0, 0)
    for q in ev:
        ii, xx = q['line']
        for i, x in zip(ii, xx): cv2.circle(V, (X(x), int(i)), 1, (0, 0, 255), -1)
        cv2.line(V, (0, int(q['meet'])), (25, int(q['meet'])), (0, 255, 255), 2)
    V = cv2.flip(V, 0); V = cv2.resize(V, (V.shape[1] * 2, V.shape[0]), interpolation=cv2.INTER_NEAREST)                      # far at the top
    for s in range(int(i0 * R.DS) // 10 * 10, int((i0 + len(W)) * R.DS), 10):
        y = len(W) - 1 - int(s / R.DS - i0)
        if 0 <= y < len(W): cv2.putText(V, '%d' % s, (2, y), cv2.FONT_HERSHEY_PLAIN, 0.8, (255, 255, 0), 1)
    for q in sp:
        for key, col in (('s0', (255, 0, 255)), ('s1', (255, 0, 255))):
            y = len(W) - 1 - int(q[key] / R.DS - i0)
            if 0 <= y < len(W): cv2.line(V, (R.NX - 40, y), (R.NX - 1, y), col, 2)
    cv2.putText(V, '%s k%d odo %.0f' % (pkn, e['k'], e['odo']), (2, 12), cv2.FONT_HERSHEY_PLAIN, 0.9, (255, 255, 255), 1)
    cols.append(V)
h = max(c.shape[0] for c in cols); cols = [np.vstack([c, np.zeros((h - c.shape[0], c.shape[1], 3), np.uint8)]) for c in cols]
cv2.imwrite(outp, np.hstack(cols)); print(outp)
