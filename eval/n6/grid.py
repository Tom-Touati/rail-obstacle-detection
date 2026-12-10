"""Picture for the report. python eval/n6/grid.py set.pkl maps out.png <variant for column 3> <curve variant for the ride plot>
Rule for the examples (CHECK half, persons of far + dark + real within 10 % of the row's distance): left = the middle score of v25's crop, right = its lowest score. Clear place and pole: left = middle, right = highest score of v25's crop."""
import os, pickle, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from farcrop import crop
from score import Maps, score, HK
S = pickle.load(open(sys.argv[1], 'rb')); maps = Maps(sys.argv[2]); v3, win = sys.argv[4], sys.argv[5]; cols = ['x4', 'x8', v3]; NM = dict(x4='v25 crop (x4)', x8='larger (x8)', x8p='x8 + stretch', x8c='x8 + CLAHE', x4p='x4 + stretch', x4c='x4 + CLAHE'); TW = 262; F = cv2.FONT_HERSHEY_SIMPLEX

def tile(i, v):
    s = S[i]; x = crop(s['frames'][0], s['M'][0], v); k = int(v[1]); fx, fy = {4: (48, 70), 8: (24, 35)}[k]; hp = HK / s['Z']
    if k == 4:                                                         # show the same 48 px field in every column
        x = cv2.resize(x[35 * 4:83 * 4, 24 * 4:72 * 4], (384, 384), interpolation=cv2.INTER_LINEAR)
    x = cv2.resize(x, (TW - 6, TW - 6), interpolation=cv2.INTER_AREA); q = (TW - 6) / 48; tx, ty = np.array(s.get('true', (48, 70))) - [24, 35]
    if s['kind'] == 'person':
        for sg in (-1, 1):                                             # two short marks beside the person, not over it
            cx = int((tx + sg * .62 * hp + .5) * q); cv2.line(x, (cx, int((ty - hp) * q)), (cx, int(ty * q)), (0, 220, 255), 1)
    sc = score(S, maps, v, i); raw = sc; ok = sc > .05; good = ok == (s['kind'] == 'person'); lab = ('found' if ok else 'missed') if s['kind'] == 'person' else ('FALSE' if ok else 'quiet')
    out = np.full((TW + 24, TW, 3), 255, np.uint8); out[3:TW - 3, 3:TW - 3] = x; c = (40, 130, 30) if good else (30, 30, 210); cv2.rectangle(out, (1, 1), (TW - 2, TW - 2), c, 3); cv2.putText(out, f'{raw:.3f} {lab}', (6, TW + 17), F, .62, c, 2, cv2.LINE_AA); return out

rows = []
def row(title, ix, worst):
    ix = [i for i in ix if score(S, maps, 'x4', i) is not None and all(maps.get(v if v[1] == '4' or S[i]['Z'] >= 450 else 'x4' + v[2:], 0, i) is not None for v in cols)]; ix.sort(key=lambda i: score(S, maps, 'x4', i)); a, b = ix[len(ix) // 2], ix[worst]; blk = np.hstack([tile(a, v) for v in cols] + [np.full((TW + 24, 14, 3), 255, np.uint8)] + [tile(b, v) for v in cols])
    h = np.full((30, blk.shape[1], 3), 255, np.uint8); d = lambda i: f"{S[i]['Z']:.0f} m, {dict(osdar='real video', rg='real photo, shrunk', paste='pasted', ride='ride background')[S[i]['src']]}{', dark trees' if S[i]['group'] == 'dark' else ''}"; cv2.putText(h, f'{title}: middle case ({d(a)})', (4, 22), F, .55, (0, 0, 0), 1, cv2.LINE_AA); cv2.putText(h, f"{'lowest' if worst == 0 else 'highest'} score ({d(b)})", (3 * TW + 18, 22), F, .55, (0, 0, 0), 1, cv2.LINE_AA); rows.extend([h, blk])

pe = lambda z: [i for i, s in enumerate(S) if s['split'] == 'check' and s['kind'] == 'person' and abs(s['Z'] / z - 1) < .1 and s['group'] in ('far', 'dark', 'real')]
for z in (300, 450, 600, 750):
    row(f'Person about {z} m', [i for i in pe(z) if z != 450 or S[i]['Z'] >= 450], 0)
row('Clear place', [i for i, s in enumerate(S) if s['split'] == 'check' and s['group'] == 'far' and s['kind'] == 'clear' and s['Z'] >= 450], -1)
row('Pole (drawn, 2 m)', [i for i, s in enumerate(S) if s['kind'] == 'object' and s['place'] == 'pole' and s['Z'] >= 450], -1)
W = rows[0].shape[1]; hd = np.full((66, W, 3), 255, np.uint8); cv2.putText(hd, 'N6 + N7: one far crop per place. Score above 0.05 = found. Same 48 px field shown everywhere; at 300 m the x8 columns are scored with x4.', (4, 24), F, .6, (0, 0, 0), 2, cv2.LINE_AA)
for j, v in enumerate(cols * 2):
    cv2.putText(hd, NM[v], (8 + j * TW + (14 if j > 2 else 0), 56), F, .62, (120, 60, 0), 2, cv2.LINE_AA)
PH = 470; pl = np.full((PH, W, 3), 255, np.uint8); C = {'x4': (214, 120, 42), win: (40, 60, 200)} if win != 'x4' else {'x4': (214, 120, 42)}
for k, (nm, t) in enumerate((('person_near', 'Ride person 1'), ('person_far', 'Ride person 2'))):                   # score (log axis) against distance, 900 to 300 m
    w2 = W // 2; L, R_, T_, B = k * w2 + 74, (k + 1) * w2 - 20, 70, PH - 62; X = lambda z: int(L + (900 - z) / 600 * (R_ - L)); Y = lambda v: int(B - (np.log10(np.clip(v, 1e-4, 1)) + 4) / 4 * (B - T_))
    cv2.putText(pl, t + ': person score by distance (a look, not a test)', (L, 30), F, .6, (0, 0, 0), 1, cv2.LINE_AA)
    for v in (1, .1, .01, .001, .0001):
        cv2.line(pl, (L, Y(v)), (R_, Y(v)), (225, 225, 225), 1); cv2.putText(pl, f'{v:g}', (L - 68, Y(v) + 5), F, .48, (60, 60, 60), 1, cv2.LINE_AA)
    for z in range(300, 901, 100):
        cv2.putText(pl, f'{z} m', (X(z) - 20, B + 24), F, .5, (60, 60, 60), 1, cv2.LINE_AA)
    for x in range(L, R_, 14):
        cv2.line(pl, (x, Y(.05)), (x + 7, Y(.05)), (90, 90, 90), 1)
    cv2.putText(pl, 'found above 0.05', (L + 6, Y(.05) - 6), F, .48, (90, 90, 90), 1, cv2.LINE_AA); ix = sorted((i for i, s in enumerate(S) if s['group'] == 'ride' and s['place'] == nm), key=lambda i: -S[i]['Z'])
    for n, (v, c) in enumerate(C.items()):
        q = [(X(S[i]['Z']), Y(score(S, maps, v, i))) for i in ix]; cv2.polylines(pl, [np.array(q)], False, c, 2, cv2.LINE_AA); [cv2.circle(pl, p, 4, c, -1, cv2.LINE_AA) for p in q]
        cv2.circle(pl, (L + 10 + 260 * n, B + 46), 6, c, -1, cv2.LINE_AA); cv2.putText(pl, NM[v], (L + 24 + 260 * n, B + 52), F, .55, (0, 0, 0), 1, cv2.LINE_AA)
    for v in C:
        a = [(S[i]['Z'], score(S, maps, v, i)) for i in ix]; print(nm, v, 'share above 0.05 per 100 m:', ' '.join(f'{lo}-{lo + 100}: {sum(b > .05 for z, b in a if lo <= z < lo + 100)}/{sum(lo <= z < lo + 100 for z, _ in a)}' for lo in range(800, 200, -100)))
im = np.vstack([hd] + rows + [pl]); im = cv2.resize(im, (1600, int(im.shape[0] * 1600 / W)), interpolation=cv2.INTER_AREA)
from PIL import Image; Image.fromarray(im[:, :, ::-1]).quantize(256, method=Image.Quantize.FASTOCTREE, kmeans=3, dither=Image.Dither.FLOYDSTEINBERG).save(sys.argv[3], optimize=True); print(im.shape, os.path.getsize(sys.argv[3]))
