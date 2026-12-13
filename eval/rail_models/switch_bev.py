"""Switch spans from a pretrained rail segmenter (exp/rail-models, 13 Dec 2026). Never reads evaluate.py.
Per picture: bird's-eye strip (rails39.Mosaic, line coordinates) of the model's rail map, centred on TEP-Net's two ego rails (our main rails: straight
columns at +-G/2 in the strip, so curves and slant cancel); foreign rail points = rail-map ridges outside our two rails' bands.
Diverging line = straight line in (s, o) (o = metres outside our NEAR rail on that side) that meets our rail (o = 0) and opens at 1:17 to 1:5
(Hough on meet point x slope, refined by least squares). START (blade tips) = the meet nearest the toe; END = where the second track is clear:
its inner rail (the line meeting our rail last = through the frog) D_END out, or the outer line D_END + G out if only one line is seen.
Looks (one per picture with a switch) are grouped along the line: a switch needs N_LOOKS pictures; ends = medians of the NEAR nearest looks.
python switch_bev.py MODEL_OUT MODEL OUT_DIR PACKAGE...  -> OUT_DIR/h_<pkg>.json (score39.py format). Env HARNESS_DATA, SPAN_LOGS as rails39."""
import json, os, sys, time
import cv2
import numpy as np
import rails39 as R
import run_model39 as RM

R.HALF = float(os.environ.get('P2_HALF', '6.0')); R.NX = int(2 * R.HALF / R.DX); R.XS = (np.arange(R.NX) + 0.5) * R.DX - R.HALF
G = 1.435; HG = G / 2
OWN = 0.15                      # m around our rail centre lines that belong to our rails
KMIN = float(os.environ.get('P2_KMIN', '40'))
KS = np.geomspace(1 / KMIN, 1 / 5.0, 25)   # slopes searched: brief 1:5 to 1:17 at the frog; near the blade tips the curve leaves at 1:30-1:40 (seen in the yard strips)
TOL = 0.10                      # m: inlier distance to a line
MINLEN = float(os.environ.get('P2_MINLEN', '8'))   # m of line (along s) with inliers
TOUCH = 0.6                     # m: the line's inliers come this close to our rail
D_END = 2.07                    # m between the near rails where the tracks are clear (3.5 m between centres - gauge)
INSIDE = float(os.environ.get('P2_INSIDE', '6'))   # m a closure-rail line between our rails needs (0 = off)
N_LOOKS = int(os.environ.get('P2_NL', '3')); NEAR = 5; MATCH = 20.0; THR = 127


def points(W):
    """foreign rail points (row, x m): local maxima across of the rail map above THR, outside our rails' bands"""
    w = cv2.GaussianBlur(W, (0, 0), sigmaX=1.5, sigmaY=1.0)
    pk = (w >= np.roll(w, 1, 1)) & (w > np.roll(w, -1, 1)) & (w > THR); pk[:, :2] = False; pk[:, -2:] = False
    ii, jj = np.nonzero(pk); x = R.XS[jj]
    k = (np.abs(np.abs(x) - HG) > OWN); return ii[k], x[k]


def lines_side(ii, o, n, opens, lo=0.1, hi=D_END + G + 0.6, minlen=None):
    """lines o = |k| * opens * (i - m) * DS meeting o = 0 at row m, from points with lo < o < hi; returns [dict(m, k, r0, r1, omax, rms)]"""
    minlen = MINLEN if minlen is None else minlen
    out = []; use = (o > lo) & (o < hi); ii = ii[use].astype(float); o = o[use]
    for _ in range(4):
        if len(ii) < minlen / R.DS: break
        best = None
        for k in KS:
            m = ii - opens * o / k / R.DS                                   # meet row of a line of slope k through each point
            h = np.bincount(np.clip(np.round(m / 2).astype(int) + 200, 0, 4 * n + 400), minlength=4 * n + 401)
            j = int(h.argmax())
            if best is None or h[j] > best[0]: best = (h[j], k, (j - 200) * 2)
        _, k, m0 = best
        d = np.abs(o - k * opens * (ii - m0) * R.DS); inl = d < 2 * TOL
        if inl.sum() < 8: break
        A = np.c_[ii[inl] * R.DS, np.ones(inl.sum())]; a, b = np.linalg.lstsq(A, o[inl], rcond=None)[0]        # o = a s + b, free fit
        if abs(a) < 1e-4: break
        m = -b / a / R.DS; ka = abs(a); res = o - (a * ii * R.DS + b); inl = np.abs(res) < TOL
        rows = np.unique(ii[inl]); span = (rows.max() - rows.min()) * R.DS if len(rows) else 0
        ok = KS[0] * 0.8 <= ka <= KS[-1] * 1.2 and np.sign(a) == opens and span >= minlen and len(rows) >= 0.4 * span / R.DS and o[inl].min() <= TOUCH
        if ok: out.append(dict(m=float(m), k=float(ka), r0=float(rows.min()), r1=float(rows.max()), omax=float(o[inl].max()), rms=float(np.sqrt(np.mean(res[inl] ** 2)))))
        ii, o = ii[~inl], o[~inl]
    return out


def picture(W, s_first):
    ii, x = points(W); n = len(W); res = []
    for side in (-1, 1):
        o = side * x - HG
        for opens in (1, -1):
            L = [l for l in lines_side(ii, o, n, opens) if -10 / R.DS <= l['m'] <= n + 10 / R.DS]
            if not L: continue
            L.sort(key=lambda l: opens * l['m'])                              # toe first
            tips = L[0]['m']; frog = L[-1]
            if INSIDE:                                                        # the closure rail between our rails: from the FAR rail's blade tip to the frog on the near rail
                for l in lines_side(ii, o + G, n, opens, OWN, G - OWN, INSIDE):
                    frog_i = l['m'] + opens * G / l['k'] / R.DS              # where it reaches our near rail
                    if any(abs(frog_i - q['m']) * R.DS <= 8 for q in L) and opens * (l['m'] - tips) < 0: tips = l['m']
            if len(L) >= 2 and opens * (frog['m'] - tips) * R.DS >= 3: end = frog['m'] + opens * D_END / frog['k'] / R.DS
            else: end = L[0]['m'] + opens * (D_END + G) / L[0]['k'] / R.DS
            a, b = sorted((tips, end)); res.append(dict(s0=round(s_first + a * R.DS, 1), s1=round(s_first + b * R.DS, 1), points='s0' if opens > 0 else 's1', n=len(L), side=side))
    return res


class Spans:
    def __init__(self, g):
        self.g = g; self.looks = []

    def update(self, im, vh, prof, odo):
        M = R.Mosaic(self.g, int((odo + R.ZMAX) / R.DS) + 8); r = M.add(im, vh, prof, odo)
        if r is None: return []
        i0, W = r; sp = picture(W, i0 * R.DS); s_near = i0 * R.DS; s_far = s_near + len(W) * R.DS
        for q in sp:
            tips = q[q['points']]; clear = q['s1' if q['points'] == 's0' else 's0']
            self.looks.append(dict(q, tips=tips, clear=clear, z=tips - odo, zc=clear - odo, s_near=s_near, s_far=s_far))
        return sp

    def spans(self):
        Gs = []
        for q in sorted(self.looks, key=lambda q: abs(q['z'])):
            for g in Gs:
                if g[0]['points'] == q['points'] and abs(g[0]['tips'] - q['tips']) <= MATCH: g.append(q); break
            else: Gs.append([q])
        out = []
        for g in Gs:
            if len(g) < N_LOOKS: continue
            tips = float(np.median([q['tips'] for q in g[:NEAR]]))
            c = sorted((q for q in g if q['s_near'] <= q['clear'] <= q['s_far']), key=lambda q: abs(q['zc'])) or g
            clear = float(np.median([q['clear'] for q in c[:NEAR]])); a, b = sorted((tips, clear))
            out.append(dict(s0=round(a, 1), s1=round(b, 1), points=g[0]['points'], looks=len(g), near=round(min(abs(q['z']) for q in g), 1)))
        keep = []
        for q in sorted(out, key=lambda q: -q['looks']):
            if not any(k['points'] == q['points'] and min(k['s1'], q['s1']) - max(k['s0'], q['s0']) > 0.5 * min(k['s1'] - k['s0'], q['s1'] - q['s0']) for k in keep): keep.append(q)
        return sorted(keep, key=lambda s: s['s0'])


def run(mo, model, pkn, od):
    pk, g, L = R.packs(pkn); S = Spans(g); H = []; T = []; TL = {}
    for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8'): r = json.loads(l); TL[r['k']] = r
    for e in L:
        f = pk['frames'][e['k']]; stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]
        im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), cv2.IMREAD_GRAYSCALE)
        if im is None: continue
        t0 = time.perf_counter(); prof = RM.tep_prof(TL.get(e['k'], {}), e['vh'], g, im.shape[0])
        if prof is None: continue
        S.update(im.astype(np.float32), e['vh'], prof, e['odo']); sp = S.spans(); T.append(1e3 * (time.perf_counter() - t0)); H.append(dict(k=e['k'], odo=e['odo'], spans=sp))
    json.dump(dict(H=H, looks=S.looks, ms=float(np.median(T)), ms_p95=float(np.percentile(T, 95)), line_m=L[-1]['odo'] - L[0]['odo']), open(os.path.join(od, 'h_%s.json' % pkn), 'w', encoding='utf-8'))
    print(pkn, len(H), 'final', [(s['s0'], s['s1'], s['points'], s['looks'], s['near']) for s in S.spans()], flush=True)


def debug(mo, model, outp, items):
    """bird's-eye strips with foreign rail points (green), our rails (blue), accepted lines (red), START / END ticks (yellow / magenta)"""
    cols = []
    for a in items:
        pkn, s = a.split(':@'); pk, g, L = R.packs(pkn); e = min(L, key=lambda e: abs(e['odo'] - float(s))); f = pk['frames'][e['k']]
        stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), 0).astype(np.float32)
        TL = {json.loads(l)['k']: json.loads(l) for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8')}
        prof = RM.tep_prof(TL.get(e['k'], {}), e['vh'], g, im.shape[0]); M = R.Mosaic(g, int((e['odo'] + R.ZMAX) / R.DS) + 8); r = M.add(im, e['vh'], prof, e['odo']) if prof else None
        if r is None: continue
        i0, W = r; n = len(W); V = cv2.cvtColor((np.clip(W, 0, 255) * 0.4).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        ii, x = points(W); X = lambda xm: int(np.clip((xm + R.HALF) / R.DX, 0, R.NX - 1))
        for i, xm in zip(ii, x): V[i, X(xm)] = (0, 255, 0)
        for xm in (-HG, HG): V[:, X(xm)] = (255, 0, 0)
        for side in (-1, 1):
            o = side * x - HG
            for opens in (1, -1):
                for l in lines_side(ii, o, n, opens):
                    for i in range(int(l['r0']), int(l['r1']) + 1):
                        oo = l['k'] * opens * (i - l['m']) * R.DS; V[i, X(side * (oo + HG))] = (0, 0, 255)
        for q in picture(W, i0 * R.DS):
            for key, col in (('s0', (0, 255, 255) if q['points'] == 's0' else (255, 0, 255)), ('s1', (0, 255, 255) if q['points'] == 's1' else (255, 0, 255))):
                y = int(q[key] / R.DS - i0)
                if 0 <= y < n: V[max(0, y - 1):y + 2, :30 if q['side'] < 0 else R.NX - 30:R.NX if q['side'] > 0 else 30] = col
        V = cv2.flip(V, 0)
        for s0 in range(int(i0 * R.DS) // 10 * 10, int((i0 + n) * R.DS), 10):
            y = n - 1 - int(s0 / R.DS - i0)
            if 0 <= y < n: cv2.putText(V, '%d' % s0, (32, y), cv2.FONT_HERSHEY_PLAIN, 0.8, (255, 255, 0), 1)
        cv2.putText(V, '%s %.0f' % (pkn[-6:], e['odo']), (2, 12), cv2.FONT_HERSHEY_PLAIN, 0.9, (255, 255, 255), 1); cols.append(V)
    h = max(c.shape[0] for c in cols); cols = [np.vstack([c, np.zeros((h - c.shape[0], c.shape[1], 3), np.uint8)]) for c in cols]
    cv2.imwrite(outp, np.hstack(cols))


if __name__ == '__main__':
    if sys.argv[1] == '--dbg': debug(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]); sys.exit()
    mo, model, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    for p in sys.argv[4:]: run(mo, model, p, od)
