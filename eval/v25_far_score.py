"""v25 FAR set: scores, thresholds, tables (CPU; reads the maps of eval/v25_far_gpu.py).
    python eval/v25_far_score.py far_set.pkl maps_dir out_prefix [--methods ...]
Methods: a whole | b crop | c:... med:... nlm:... d:... | e:N mean of aligned maps | f:N track-before-detect over N frames | g:<merge> merge per frame, then f
"""
import argparse, json, math, os, pickle, sys
import cv2
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v25'))
import params as P  # noqa: E402
from camera import FrameView  # noqa: E402
BINS = ['150-250', '250-350', '350-450', '450-600', '600-800']; HK = P.F_PX * P.PERSON_H_M; FPR = 0.05
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)
trap = np.trapezoid if hasattr(np, 'trapezoid') else np.trapz


def boxmean(m, hp):
    """mean over the person box (0.35 hp x 0.9 hp) standing on each pixel (foot in the box's bottom row)"""
    w, h = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp)))
    return cv2.boxFilter(m.astype(np.float32), -1, (w, h), anchor=(w // 2, h - 1), borderType=cv2.BORDER_REPLICATE)


def gate(Z):
    hp = HK / Z; tv, tu = FrameView.row_tol(Z), P.CORRIDOR_HALF_M * hp / P.PERSON_H_M
    return slice(int(max(0, round(70 - tv))), int(min(95, round(70 + tv))) + 1), slice(int(max(0, round(48 - tu))), int(min(95, round(48 + tu))) + 1)


def aligned(w, maps, ch, K):
    """maps of frames 0..K-1 (own geometry) -> box-mean maps in the geometry of frame 0"""
    M = w['M']['klt']; out = []; hp = HK / w['Z']
    for k in range(K):
        c = np.linalg.inv(M[k]) @ [48, 70, 1]; R = M[k] @ np.linalg.inv(shift(48 - c[0], 70 - c[1]))
        x = maps[k, ch].astype(np.float32); x = x if k == 0 else cv2.warpAffine(x, R[:2], (96, 96), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); out.append(boxmean(x, hp))
    return np.stack(out)


class LLR:
    """monotone ln f1/f0 of the box mean, 8 fixed bins; fitted at the object's best place (objects) and at random gate places (clear windows)"""
    def fit(self, pos, neg, e=(.003, .01, .03, .1, .2, .35, .5)):
        self.e = np.array(e); h = lambda v: np.bincount(np.searchsorted(self.e, v), minlength=len(self.e) + 1) + 0.5
        a, b = h(pos), h(neg); v = list(np.log(a / a.sum()) - np.log(b / b.sum())); wt = list((a + b).astype(float)); grp = [[x, y, 1] for x, y in zip(v, wt)]; i = 0
        while i < len(grp) - 1:                                       # pool adjacent violators
            if grp[i][0] > grp[i + 1][0]:
                y = grp.pop(i + 1); g = grp[i]; grp[i] = [(g[0] * g[1] + y[0] * y[1]) / (g[1] + y[1]), g[1] + y[1], g[2] + y[2]]; i = max(0, i - 1)
            else:
                i += 1
        self.v = np.array([g[0] for g in grp for _ in range(g[2])]); return self

    def __call__(self, x):
        return self.v[np.searchsorted(self.e, x)]


def wilson(k, n, z=1.96):
    if n == 0:
        return 0., 1.
    p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; r = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return max(0., c - r), min(1., c + r)


def r50(Z, y, q):
    """range at which a logistic fit in ln Z falls to q (ridge on the slope keeps separable samples finite); None outside 100-1200 m"""
    x = np.log(np.asarray(Z) / 400); y = np.asarray(y, float); a, b = 0.0, -1.0
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(a + b * x, -30, 30))); g = np.array([(y - p).sum(), ((y - p) * x).sum() - 0.05 * b]); s = p * (1 - p) + 1e-6; H = np.array([[s.sum(), (s * x).sum()], [(s * x).sum(), (s * x * x).sum() + 0.05]]); d = np.linalg.solve(H, g); d = np.clip(d, -2, 2); a += d[0]; b += d[1]
    if b >= -1e-3:
        return None
    return float(400 * math.exp((math.log(q / (1 - q)) - a) / b))


def colour(w):
    """Mahalanobis distance (square root) of the person box's mean Lab colour from the ring around it, per foot pixel, on the aligned mean of 5 (A4)"""
    import v25_far_gpu as GP
    im = cv2.resize(np.clip(GP.merged(w, 'c:klt:5', 0), 0, 255).astype(np.float32) / 255, (96, 96), interpolation=cv2.INTER_AREA); L = cv2.cvtColor(im, cv2.COLOR_BGR2Lab); hp = HK / w['Z']
    bw, bh = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp))); ow, oh = int(round(2.5 * bw)) | 1, int(round(1.3 * bh)); up = oh - (oh - bh) // 2 - 1
    f = lambda x, a, b, y: cv2.boxFilter(x, cv2.CV_64F, (a, b), anchor=(a // 2, y), normalize=False, borderType=cv2.BORDER_REPLICATE)
    Q = np.stack([L[..., i] * L[..., j] for i in range(3) for j in range(3)], -1).astype(np.float64); ch = lambda X, *a: np.stack([f(X[..., i].astype(np.float64), *a) for i in range(X.shape[-1])], -1)
    ib, ob = (bw, bh, bh - 1), (ow, oh, up); mi = ch(L, *ib) / (bw * bh); n = ow * oh - bw * bh; mo = (ch(L, *ob) - ch(L, *ib)) / n; co = ((ch(Q, *ob) - ch(Q, *ib)) / n).reshape(96, 96, 3, 3) - mo[..., :, None] * mo[..., None, :] + np.eye(3)
    d = mi - mo; return np.sqrt(np.maximum(0, np.einsum('...i,...ij,...j', d, np.linalg.inv(co), d)))


def build(W, D, meth, ch):
    """score per window; f and g fit their LLR on DEV only. Returns (scores, per-frame discount or None)"""
    k, *arg = meth.split(':'); load = lambda n: np.load(os.path.join(D, n.replace(':', '_') + '.npy'), mmap_mode='r'); G = [gate(w['Z']) for w in W]
    if k == 'colour':
        return np.array([colour(w)[g].max() for w, g in zip(W, G)]), None
    if k == 'fcol':                                                  # f plus the colour LLR, once
        a, i1 = build(W, D, 'f:10', ch); c = np.array([colour(w)[g].max() for w, g in zip(W, G)]); dev = np.array([w['split'] == 'dev' for w in W]); kd = np.array([w['kind'] for w in W]); L = LLR().fit(c[dev & (kd == ('person', 'object')[ch])], c[dev & (kd == 'clear')], [2, 3, 4, 6, 8, 12])
        return a / i1['kappa'] + L(c), dict(kappa=i1['kappa'], llr=L.v.round(3).tolist())
    if k in ('f', 'g'):
        src = 'crop' if k == 'f' else ':'.join(arg[:3]); X = load(src); K = int(arg[0]) if k == 'f' else X.shape[1]; B = [aligned(w, X[i], ch, K) for i, w in enumerate(W)]; pos, neg, lag = [], [], []; rng = np.random.RandomState(1)
        want = ('person',) if ch == 0 else ('object',)
        for w, b, g in zip(W, B, G):
            if w['split'] != 'dev':
                continue
            s = b[(slice(None),) + g]; m = s.mean(0)
            if w['kind'] in want:
                y, x = np.unravel_index(m.argmax(), m.shape); pos += list(s[:, y, x])
            elif w['kind'] == 'clear':
                for _ in range(8):
                    y, x = rng.randint(s.shape[1]), rng.randint(s.shape[2]); neg += list(s[:, y, x])
        L = LLR().fit(np.array(pos), np.array(neg)); S = [L(b[(slice(None),) + g]) for b, g in zip(B, G)]
        C = [s for s, w in zip(S, W) if w['split'] == 'dev' and w['kind'] == 'clear']; mu = np.mean([c.mean() for c in C]); v = np.mean([((c - mu) ** 2).mean() for c in C]); rho = np.mean([((c[1:] - mu) * (c[:-1] - mu)).mean() for c in C]) / max(v, 1e-9)
        kap = (1 - rho) / (1 + rho); return np.array([s.sum(0).max() * kap for s in S]), dict(kappa=round(float(kap), 3), edges=L.e.round(4).tolist(), llr=L.v.round(3).tolist())
    if k == 'e':
        X = load('crop'); n = int(arg[0]); return np.array([aligned(w, X[i], ch, n).mean(0)[g].max() for i, (w, g) in enumerate(zip(W, G))]), None
    X = load('whole' if k == 'a' else 'crop' if k == 'b' else meth); return np.array([boxmean(X[i, 0, ch], HK / w['Z'])[g].max() for i, (w, g) in enumerate(zip(W, G))]), None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('maps'); ap.add_argument('out'); ap.add_argument('--methods', nargs='+', required=True); a = ap.parse_args(); W = pickle.load(open(a.set, 'rb'))
    sp, kd, bn, Z = [np.array([w[x] for w in W]) for x in ('split', 'kind', 'bin', 'Z')]; L = []; J = {}; rng = np.random.RandomState(3)
    for ch, obj, title in ((0, 'person', 'persons'), (1, 'object', 'non-person objects (score = 1 - background)')):
        for split in ('dev', 'check'):
            L += ['', f'### {split.upper()}, {title}: detection at 5 % false alarms on clear windows', '', '| method | ' + ' | '.join(BINS) + ' | mean > 250 m | range 50 % [95 %] | range 90 % | detection with the DEV threshold (clear rate) |', '|' + '---|' * 10]
            for m in a.methods:
                s, info = J.get((m, ch)) or build(W, a.maps, m, ch); J[(m, ch)] = (s, info); cl = (sp == split) & (kd == 'clear'); ps = (sp == split) & (kd == obj); thr = lambda q: np.quantile(s[q], 1 - FPR, method='higher'); t = thr(cl); hit = s > t; td = thr((sp == 'dev') & (kd == 'clear')); cells = []; rt = []
                for b in range(5):
                    q = ps & (bn == b); k, n = int(hit[q].sum()), int(q.sum()); lo, hi = wilson(k, n); rt.append(k / max(n, 1)); cells.append(f'{100 * k / max(n, 1):.0f} [{100 * lo:.0f}-{100 * hi:.0f}]')
                ix = np.where(ps)[0]; q5 = [r50(Z[j], hit[j], .5) for j in (rng.choice(ix, len(ix)) for _ in range(200))]; q5 = np.array([x if x else np.nan for x in q5]); ci = np.nanpercentile(q5, [2.5, 97.5]) if np.isfinite(q5).any() else (np.nan, np.nan); f = lambda v: '-' if v is None else '<100' if v < 100 else '>1200' if v > 1200 else f'{v:.0f}'
                L.append(f'| {m} | ' + ' | '.join(cells) + f' | **{100 * np.mean(rt[1:]):.0f}** | {f(r50(Z[ix], hit[ix], .5))} [{f(ci[0])}-{f(ci[1])}] | {f(r50(Z[ix], hit[ix], .9))} | {100 * (s[ps] > td).mean():.0f} ({100 * (s[cl] > td).mean():.1f}) |')
    src = np.array([w['src'] for w in W])
    for nm, pk, ck in (('real persons in video only (OSDaR23), threshold on the video clear windows', 'osdar', ('osdar',)), ('pasted persons only, threshold on all clear windows', 'paste', ('osdar', 'ride'))):
        for split in ('dev', 'check'):
            L += ['', f'### {split.upper()}, {nm}', '', '| method | ' + ' | '.join(BINS) + ' | all beyond 250 m |', '|' + '---|' * 7]
            for m in a.methods:
                s = J[(m, 0)][0]; t = np.quantile(s[(sp == split) & (kd == 'clear') & np.isin(src, ck)], 1 - FPR, method='higher'); q = (sp == split) & (kd == 'person') & (src == pk); c = [(int((s[q & (bn == b)] > t).sum()), int((q & (bn == b)).sum())) for b in range(5)]
                L.append(f'| {m} | ' + ' | '.join(f'{x}/{y}' for x, y in c) + f' | {sum(x for x, _ in c[1:])}/{sum(y for _, y in c[1:])} |')
    L += ['', '### Report only (never used to choose): the ride\'s own objects, hits / windows at the DEV threshold', '', '| method | ' + ' | '.join(f'{n} {b}' for n in ('near', 'far') for b in BINS) + ' |', '|' + '---|' * 11]
    for m in a.methods:
        s, _ = J[(m, 0)]; td = np.quantile(s[(sp == 'dev') & (kd == 'clear')], 1 - FPR, method='higher'); L.append(f'| {m} | ' + ' | '.join(f"{int((s[(kd == n) & (bn == b)] > td).sum())}/{int(((kd == n) & (bn == b)).sum())}" for n in ('person_near', 'person_far') for b in range(5)) + ' |')
    L += ['', 'Persons by source at the split\'s own threshold (all bins):', '']
    src = np.array([w['src'] for w in W])
    for split in ('dev', 'check'):
        L.append(f'- {split}: ' + '; '.join(f"{m} video {100 * (J[(m, 0)][0][(sp == split) & (kd == 'person') & (src == 'osdar')] > np.quantile(J[(m, 0)][0][(sp == split) & (kd == 'clear')], 1 - FPR, method='higher')).mean():.0f} paste {100 * (J[(m, 0)][0][(sp == split) & (kd == 'person') & (src == 'paste')] > np.quantile(J[(m, 0)][0][(sp == split) & (kd == 'clear')], 1 - FPR, method='higher')).mean():.0f}" for m in a.methods))
    L += ['', 'Non-person objects scored as person at the split\'s own threshold: ' + '; '.join(f"{m} " + ' / '.join(f"{int((J[(m, 0)][0][(sp == x) & (kd == 'object')] > np.quantile(J[(m, 0)][0][(sp == x) & (kd == 'clear')], 1 - FPR, method='higher')).sum())} of {int(((sp == x) & (kd == 'object')).sum())}" for x in ('dev', 'check')) for m in a.methods)]
    L += ['', 'LLR fits (DEV): ' + json.dumps({m: J[(m, 0)][1] for m in a.methods if J[(m, 0)][1]})]
    open(a.out + '.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump({f'{m}|{c}': [round(float(x), 5) for x in v[0]] for (m, c), v in J.items()}, open(a.out + '_scores.json', 'w')); print('\n'.join(L))


if __name__ == '__main__':
    main()
