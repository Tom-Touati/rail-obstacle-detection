"""Step 7.1: calibration crops on real pictures, by size, with cached CLIP embeddings for four ways of showing the crop.
Size axis: s = pixels per metre at the object's distance (the pixel height of a 1 m thing; a person is 1.75 s). Our lens: distance = 4655 / s.
Bins of s: 4-8, 8-12, 12-20, 20-40, 40-80, 80+ (our lens: 582-1164, 388-582, 233-388, 116-233, 58-116, < 58 m).
Crop = what the system cuts (naming.Namer.box): square of side max(24, 2.8 s) around the foot point, centred 1 s above it.
  positive  real persons (RailGoerl24 walks / standing clips, OSDaR23), real RailGoerl24 objects (bench_naming.samples)
            s: RailGoerl24 person = box height / 1.75; OSDaR23 = 4655 / lidar distance; RailGoerl24 objects = box height / nominal size (below)
  clear     our track's centre (followed up the band segmenter's rail mask) on frames labelled plain or parallel (switch_labels.json),
            no person or object within max(8 m, 20 %)
  parallel  the centre of the other track, 4.5 m beside ours, on parallel frames, where the rail mask shows its rails
  switch    our track's centre on frames labelled switch (points, frogs, motor covers somewhere inside: labels are frame ranges)
  switch_side  2 m left and right of our track's centre on switch frames (diverging rail, blade, frog area)
  pole      OSDaR23 catenary and signal poles (beside the track)
  clear_u   our track's centre on the other real recordings (unlabelled, may hold switches): only for the same-recording memory
Split = real.json's split of the recording (OSDaR23: HELD). Level crossings: no labelled frames, not built.
Styles: plain (today), ell (thin red ellipse around where a thing would stand), blur (outside the ellipse blurred), both.
    python calib_set.py OUT_DIR   (GPU)  -> OUT_DIR/calib_meta.json, OUT_DIR/calib_emb.npz, OUT_DIR/calib_examples.jpg"""
import collections, os, random, sys

import cv2
import numpy as np

import bench_naming as B
from common import load, save, package, HERE, DATA
from variants import naming as N
from variants.veto import SWITCH, CROSS
from variants.naming import styled, ellipse

SIZE = {'box': 0.4, 'wheelchair': 1.0, 'ladder': 0.5, 'branch': 0.4, 'bicycle': 1.0}
BINS = [(4, 8), (8, 12), (12, 20), (20, 40), (40, 80), (80, 1e9)]
S_NEG = [5, 7, 9.5, 11, 14, 17, 24, 32, 50, 65, 100]
STYLES = ('plain', 'ell', 'blur', 'both')
MAXF = 30          # frames per recording and label


def sbin(s):
    return next((i for i, (a, b) in enumerate(BINS) if a <= s < b), None)


def cut(img, u, v, s):
    side = max(24.0, 2.8 * s); x0, y0 = u - side / 2, v - s - side / 2; k = 224 / side
    M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), k, (x0, y0)


def centre_line(rail, pk):
    """our track's centre per row, followed from the bottom up the rail mask; NaN where lost"""
    g = pk['geometry']; vh, u0, F, FF = g['V_H'], g['U_VP'], g['F_PX'], g['F_FOOT']; H, W = rail.shape; u = np.full(H, np.nan); m = rail > 127
    c = None
    for v in range(H - 3, int(vh) + 4, -1):
        sr = (v - vh) * F / FF; gauge = 1.435 * sr; w = 200 if c is None else max(6, 1.0 * gauge)
        ref = u0 if c is None else c; a, b = int(max(0, ref - w)), int(min(W, ref + w + 1)); xs = np.nonzero(m[v - 1:v + 2, a:b].any(0))[0] + a
        if len(xs) < 2:
            if c is not None and v < H - 60: u[v] = c
            continue
        L, R = xs[xs < ref], xs[xs >= ref]
        if len(L) and len(R) and 0.5 * gauge <= R.min() - L.max() <= 1.6 * gauge + 4: c = 0.5 * (L.max() + R.min())
        elif c is None: continue
        u[v] = c
    return u


def negatives():
    SL = load(os.path.join(HERE, 'switch_labels.json')); out = []; rnd = random.Random(7)
    for rec, lab in SL.items():
        if rec in ('note', 'ride'): continue
        try: pk = package(rec)
        except FileNotFoundError: continue
        g = pk['geometry']; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']
        for a, b, kind in lab['frames']:
            fr = [f for f in pk['frames'] if a <= f['i'] <= b]; rnd.shuffle(fr)
            for f in fr[:MAXF]:
                rp = os.path.join(DATA, 'masks', 'band', 'rail', f['stem'] + '.png')
                if not os.path.exists(rp) or not os.path.exists(f['img']): continue
                rail = cv2.imread(rp, 0); uc = centre_line(rail, pk); busy = list(f.get('people') or []) + [o['s'] - f['odo'] for o in pk['objects'] if o['frames'][0] <= f['i'] <= o['frames'][1]]
                for s in S_NEG:
                    z = F / s; v = vh + FF / z
                    if v > rail.shape[0] - 4 or v < vh + 3 or np.isnan(uc[int(v)]): continue
                    if any(abs(z - q) < max(8.0, 0.2 * z) for q in busy): continue
                    u = float(uc[int(v)]); base = dict(src='rg', rec=rec, split=lab['split'], img=f['img'], frame=f['i'], s=s, eq=4655 / s, v=v)
                    if kind in ('plain', 'parallel'): out.append(dict(base, cat='clear', u=u))
                    if kind == 'parallel':
                        m = rail > 127; best = None
                        for sg in (-1, 1):
                            up = u + sg * 4.5 * s; a_, b_ = int(max(0, up - 1.0 * s)), int(min(rail.shape[1], up + 1.0 * s + 1))
                            n = int(m[max(0, int(v) - 2):int(v) + 3, a_:b_].sum()) if b_ > a_ else 0
                            if n >= 3 and (best is None or n > best[0]): best = (n, up)
                        if best: out.append(dict(base, cat='parallel', u=best[1]))
                    if kind == 'switch':
                        out.append(dict(base, cat='switch', u=u))
                        for sg in (-1, 1): out.append(dict(base, cat='switch_side', u=u + sg * 2.0 * s))
    REAL = load(os.path.join(HERE, 'real.json')); done = set(SL)
    for q in REAL['sequences'] + REAL['static']:                     # other real recordings: clear crops for the same-recording memory only (unlabelled)
        rec = q['package']
        if rec in done or rec == 'ride': continue
        done.add(rec); pk = package(rec); g = pk['geometry']; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; fr = list(pk['frames']); rnd.shuffle(fr)
        for f in fr[:MAXF]:
            rp = os.path.join(DATA, 'masks', 'band', 'rail', f['stem'] + '.png')
            if not os.path.exists(rp) or not os.path.exists(f['img']): continue
            rail = cv2.imread(rp, 0); uc = centre_line(rail, pk); busy = list(f.get('people') or []) + [o['s'] - f['odo'] for o in pk['objects'] if o.get('frames') and o['frames'][0] <= f['i'] <= o['frames'][1]]
            for s in S_NEG:
                z = F / s; v = vh + FF / z
                if v > rail.shape[0] - 4 or v < vh + 3 or np.isnan(uc[int(v)]) or any(abs(z - q_) < max(8.0, 0.2 * z) for q_ in busy): continue
                out.append(dict(src='rg', rec=rec, split=q['split'], img=f['img'], frame=f['i'], s=s, eq=4655 / s, v=v, cat='clear_u', u=float(uc[int(v)])))
    return out


def positives():
    out = []
    for x in B.samples():
        x0, y0, x1, y1 = x['box']; h = y1 - y0
        if x['src'] == 'osdar': s = 4655.0 / x['eq']
        elif x['cls'] == 'person': s = h / 1.75
        else: s = max(h, ((x1 - x0) * h) ** 0.5 if (x1 - x0) > 2 * h else h) / SIZE[x['cls']]
        out.append(dict(src=x['src'], rec=x['rec'], split=x['split'], img=x['img'], cat='pole' if x['cls'] == 'pole' else 'positive', cls=x['cls'], s=float(s), eq=4655 / s, u=(x0 + x1) / 2, v=float(y1), box=x['box']))
    return out


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    S = [x for x in positives() + negatives() if sbin(x['s']) is not None]
    for x in S: x['bin'] = sbin(x['s'])
    print(len(S), 'crops'); print(collections.Counter((x['split'], x['cat'], x['bin']) for x in S))
    nm = N.Namer(res=1.0, fast=True, extra_bg=SWITCH + CROSS); E = {st: [] for st in STYLES}; ex = collections.defaultdict(list); imc = {}
    for i in range(0, len(S), 64):
        batch = {st: [] for st in STYLES}
        for x in S[i:i + 64]:
            im = imc.get(x['img'])
            if im is None:
                im = cv2.imread(x['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
                imc = {x['img']: im}
            c, k, _ = cut(im, x['u'], x['v'], x['s'])
            for st in STYLES:
                y = styled(c, k, x['s'], st); batch[st].append(y)
                if len(ex[(x['cat'], st)]) < 6 and x['bin'] in (2, 3, 4) and (len(ex[(x['cat'], st)]) == 0 or random.random() < 0.05): ex[(x['cat'], st)].append(y)
        for st in STYLES: E[st].append(nm.encode(batch[st]).astype(np.float16))
        if i % 1280 == 0: print(i, flush=True)
    np.savez_compressed(os.path.join(od, 'calib_emb.npz'), names=np.array(nm.names), T=nm.T, **{st: np.concatenate(E[st]) for st in STYLES})
    save(os.path.join(od, 'calib_meta.json'), S)
    rows = []
    for cat in ('positive', 'clear', 'parallel', 'switch', 'switch_side', 'pole'):
        for st in STYLES:
            t = ex.get((cat, st), [])[:4]; t = t + [np.zeros((224, 224, 3), np.uint8)] * (4 - len(t)); r = np.concatenate([cv2.resize(a, (112, 112)) for a in t], 1)
            cv2.putText(r, f'{cat} {st}', (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); rows.append(r)
    cv2.imwrite(os.path.join(od, 'calib_examples.jpg'), np.concatenate([np.concatenate(rows[i:i + 4], 1) for i in range(0, len(rows), 4)], 0))
    print('done')
