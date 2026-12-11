"""N2 scoring (CPU): python score.py n2_set.pkl feats_dir out_prefix. Plan: PREREG.md. Trains on TRAIN, chooses and calibrates on DEV, reports CHECK.
Every physical object has equal weight within its class; classes have equal weight."""
import collections, json, os, pickle, sys, warnings
import numpy as np
from scipy.optimize import minimize_scalar, minimize
warnings.filterwarnings('ignore')
if not hasattr(np, '_core'):                                             # sets are pickled with numpy 2
    sys.modules['numpy._core'] = np.core; sys.modules['numpy._core.multiarray'] = np.core.multiarray; sys.modules['numpy._core.numeric'] = np.core.numeric
CL = ['person', 'pole', 'low', 'vehicle', 'nothing']; SIZES = [45, 30, 20, 14, 10]; SMALL = (20, 14, 10)
PERSONS = [19, 20, 21, 22]; BG = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43, 63, 64]; THING = [i for i in range(65) if i not in BG]
softmax = lambda z: (lambda e: e / e.sum(1, keepdims=True))(np.exp(z - z.max(1, keepdims=True)))


class Data:
    def __init__(self, setf, D):
        self.S = S = pickle.load(open(setf, 'rb')); self.J = J = np.load(os.path.join(D, 'index.npy')); self.D = D; self.i = J[:, 0]; g = lambda k: np.array([s[k] for s in S])[self.i]
        self.y = np.array([CL.index(s['cls']) for s in S])[self.i]; self.size, self.split, self.obj, self.place, self.tag = g('size'), g('split'), g('obj'), g('place'), g('tag'); self.age, self.flip = J[:, 1], J[:, 2]
        self.up = ~np.isin(self.tag, ['lying', 'crouching', 'sitting'])
        rec = [(s['obj'].split('/')[0] if s['cls'] == 'person' and s['src'] == 'rg' else '/'.join(s['obj'].split('/')[:3 if s['src'] == 'rg' else 1]) if s['cls'] == 'nothing' else s['obj']) for s in S]; self.cl = np.array(rec)[self.i]
        self.now = (self.age == 0) & (self.flip == 0)
        real_on = np.array([s['cls'] in ('low', 'pole') and s['obj'].split('/')[0] == 'rg_yard' and s['obj'].split('/')[-1] in ('stroller', 'bicycle', 'bicycle_lying', 'wheelchair', 'ladder', 'carton', 'signs') and '/' in s['obj'][8:] for s in S])[self.i]
        self.pasted = self.tag == 'on_track_pasted'; self.real_on = real_on; self.on = real_on | self.pasted | (self.tag == 'track')      # on the track (persons: not used)

    def load(self, n):
        return np.load(os.path.join(self.D, n + '.npy')).astype(np.float32)

    def weights(self, m):
        """within the rows m: each class weight 1, on the track / beside it half each, each object equal inside its class, size and group"""
        w = np.zeros(len(self.y)); idx = np.where(m)[0]; G = self.on & (self.y != 0); key = lambda k: (self.y[k], self.size[k], G[k]); c = collections.Counter((key(k), self.obj[k]) for k in idx); n = collections.Counter(a for a, _ in c)
        for k in idx:
            w[k] = 1 / c[(key(k), self.obj[k])] / n[key(k)]
        for y in range(5):
            q = m & (self.y == y); w[q] /= max(w[q].sum(), 1e-9)
        return w


def fit_lr(X, y, w, C):
    """L2 multinomial logistic regression (the scikit-learn objective: 0.5 |W|^2 + C sum w loss, free offsets), L-BFGS in torch, on the GPU if there is one"""
    import torch
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'; mu = np.average(X, axis=0, weights=w); sd = np.sqrt(np.average((X - mu) ** 2, axis=0, weights=w)) + 1e-3; cl = np.unique(y); t = lambda a, k=torch.float64: torch.tensor(a, dtype=k, device=dev)
    A, T, wt = t((X - mu) / sd), t(np.searchsorted(cl, y), torch.long), t(w / w.mean()); W = torch.zeros(A.shape[1], len(cl), dtype=torch.float64, device=dev, requires_grad=True); b = torch.zeros(len(cl), dtype=torch.float64, device=dev, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], max_iter=500, history_size=20, line_search_fn='strong_wolfe', tolerance_grad=1e-5, tolerance_change=1e-10)

    def step():
        opt.zero_grad(); l = (.5 * (W ** 2).sum() + C * (wt * torch.nn.functional.cross_entropy(A @ W + b, T, reduction='none')).sum()) / len(y); l.backward(); return l
    opt.step(step); W_, b_ = W.detach().cpu().numpy(), b.detach().cpu().numpy()

    def f(Z):
        out = np.full((len(Z), 5), -8.0); out[:, cl] = ((Z - mu) / sd) @ W_ + b_; return out
    f.model = (mu, sd, W_, b_, cl); return f


def temper(z, y, w):
    nll = lambda t: -np.average(np.log(softmax(z / np.exp(t))[np.arange(len(y)), y] + 1e-9), weights=w); return float(np.exp(minimize_scalar(nll, bounds=(-2.5, 2.5), method='bounded').x))


def bias_fit(z, y, w):
    """scale and class offsets (5 numbers) on DEV, for the zero-shot models"""
    f = lambda p: -np.average(np.log(softmax(z * np.exp(p[0]) + np.r_[p[1:], 0])[np.arange(len(y)), y] + 1e-9), weights=w) + 1e-3 * (p[1:] ** 2).sum(); p = minimize(f, np.zeros(5), method='L-BFGS-B').x
    return lambda q: q * np.exp(p[0]) + np.r_[p[1:], 0]


def three(p):
    """person / thing (pole, low) / nothing with equal priors; vehicle left out"""
    q = np.stack([p[:, 0], (p[:, 1] + p[:, 2]) / 2, p[:, 4]], 1); return q / q.sum(1, keepdims=True)


Y3 = np.array([0, 1, 1, -1, 2])


def bacc3(p, y, w):
    h = three(p).argmax(1); t = Y3[y]; return np.mean([np.average(h[t == k] == k, weights=w[t == k]) for k in range(3)])


def found_at(s, y, w, fpr=.05):
    """share of persons above the threshold that fpr of the non-person crops (pole, low, nothing in equal parts) pass; ties broken against the method"""
    n = np.isin(y, (1, 2, 4)); o = np.argsort(-s[n], kind='stable'); c = np.cumsum(w[n][o]) / w[n].sum(); k = np.searchsorted(c, fpr, side='right'); t = s[n][o][min(k, len(o) - 1)]; return float(np.average(s[y == 0] > t, weights=w[y == 0])), float(t)


def boot(D, m, fn, B=600, seed=0):
    """cluster bootstrap: physical objects (things), recordings (RailGoerl24 persons, clear places), persons (OSDaR23), drawn within class; fn(rows, weights)"""
    r = np.random.default_rng(seed); w = D.weights(m); idx = np.where(m)[0]; cl = [(D.y[k], D.cl[k]) for k in idx]; by = collections.defaultdict(list)
    for k, c in zip(idx, cl):
        by[c].append(k)
    G = [[np.array(v) for c, v in by.items() if c[0] == y] for y in range(5)]; out = []
    for _ in range(B):
        K = np.concatenate([g[j] for g in G if g for j in r.integers(0, len(g), len(g))]); out.append(fn(K, w[K]))
    return np.array(out, float)


ci = lambda a, axis=0: np.nanpercentile(a, [2.5, 97.5], axis=axis)
pc = lambda v: f'{100 * v:.0f}'


def shape(maps, size):
    """numbers from the mask: blob of the non-background groups nearest to the foot point; heights in metres at the known scale"""
    import cv2
    out = np.zeros((len(maps), 16), np.float32)
    for k, (m, hp) in enumerate(zip(maps, size)):
        m = m.astype(np.float32); f = m.sum(0); n, L, st, _ = cv2.connectedComponentsWithStats((f > .35).astype(np.uint8), connectivity=8); best, cost = 0, 1e9
        for c in range(1, n):
            x, y, w, h, a = st[c]; d = abs(np.clip(48, x, x + w - 1) - 48) + .5 * abs(y + h - 1 - 70)
            if a >= 3 and d < cost and d < 8 + .3 * hp:
                best, cost = c, d
        if not best:
            continue
        x, y, w, h, a = st[best]; B = L[y:y + h, x:x + w] == best; foot = min(y + h - 1, 71 + int(.2 * hp)); rows = B.sum(1) / hp * 1.7; col = B.sum(0) / hp * 1.7; prof = [rows[int(q * h):max(int(q * h) + 1, int((q + .2) * h))].mean() for q in (0, .2, .4, .6, .8)]
        out[k] = [1, np.log(h / hp * 1.7 + .05), np.log(w / hp * 1.7 + .05), np.log(w / h), a / (w * h), np.median(rows), np.median(col), float(y <= 1), *prof, *[m[g][L == best].mean() for g in (0, 1, 2)]]
    return out


def seg_feats(D, parts=('near_mean', 'best', 'ring')):
    M = D.load('m2f'); o = {k: 1 + 65 * i for i, k in enumerate(('near_mean', 'near_max', 'best', 'ring', 'gate_max'))}; return np.concatenate([np.log(M[:, o[k]:o[k] + 65] + 3e-3) for k in parts] + [np.log(M[:, :1] + 1e-3)], 1)


def v25_scores(D):
    M = D.load('m2f'); g = M[:, 1 + 65 * 4:1 + 65 * 5]; return M[:, 0], g[:, THING].max(1)


def size_feat(D):
    return np.log(D.size / 20.)[:, None].astype(np.float32)


def cells(D, p, y, w, size):
    h = p.argmax(1); return np.array([[np.average(h[(y == a) & (size == s)] == b, weights=w[(y == a) & (size == s)]) if ((y == a) & (size == s)).any() else np.nan for b in range(5)] for s in SIZES for a in range(5)]).reshape(len(SIZES), 5, 5)


def ece(p, y, w, bins=(0, .3, .4, .5, .6, .7, .8, .9, 1.001)):
    c, h = p.max(1), p.argmax(1) == y; R = []
    for a, b in zip(bins, bins[1:]):
        m = (c >= a) & (c < b)
        if m.any():
            R.append((a, min(b, 1), int(m.sum()), float(np.average(c[m], weights=w[m])), float(np.average(h[m], weights=w[m])), float(w[m].sum() / w.sum())))
    return sum(r[5] * abs(r[3] - r[4]) for r in R), R
