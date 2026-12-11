"""N12 silhouettes, step 2 (CPU): mean of the aligned soft object maps over 1, 3 or 5 frames -> shape numbers in metres -> logistic classifier person / pole-like / box-like / nothing.
    python eval/n12/sil_score.py n2_set.pkl sil_n2.npz far_set.pkl sil_far.npz --rg RailGoerl24 dir --out prefix"""
import argparse, collections, json, os, pickle, sys, warnings
import cv2
import numpy as np
from sklearn.linear_model import LogisticRegression
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import v25_far_score as S  # noqa: E402
warnings.filterwarnings('ignore'); CL = ['person', 'pole', 'box', 'nothing']; CMAP = dict(person=0, pole=1, low=2, vehicle=2, nothing=3); SMALL = (20, 14, 10); FX, FY = 48, 70


def shape(M, hp):
    """M (4, 96, 96): averaged soft maps; hp: pixels of a 1.7 m person at this distance. First 15 numbers: shape only; last 5: the segmenter's class shares and strength."""
    f = M.sum(0); m_px = 1.7 / hp; y0, y1 = max(0, int(FY - 1.9 * hp)), min(96, int(FY + .45 * hp) + 2); hw = int(1.6 * hp) + 2; x0, x1 = max(0, FX - hw), min(96, FX + hw + 1); g = np.zeros((96, 96), np.float32)
    near = f[max(0, int(FY - 1.0 * hp)):min(96, FY + 4), max(0, FX - 3 - int(.2 * hp)):FX + 4 + int(.2 * hp)]; pk = float(near.max()); g[y0:y1, x0:x1] = f[y0:y1, x0:x1]; out = np.zeros(20, np.float32); out[19] = np.log(pk + 1e-3)
    if pk < .01:
        out[:15] = 0; out[15:19] = np.log(1e-3); return out
    n, L, st, _ = cv2.connectedComponentsWithStats((g >= .5 * pk).astype(np.uint8), connectivity=8); sub = L[max(0, int(FY - 1.0 * hp)):min(96, FY + 4), max(0, FX - 3 - int(.2 * hp)):FX + 4 + int(.2 * hp)]; c = np.bincount(sub[sub > 0].ravel(), minlength=n); b = int(c.argmax())
    x, y, w, h, a = st[b]; B = (L == b); soft = np.where(B, g / pk, 0); rows = soft.sum(1)[y:y + h] * m_px; prof = [rows[int(q * h):max(int(q * h) + 1, int((q + .2) * h))].mean() for q in (0, .2, .4, .6, .8)]
    bot = B[y + int(.6 * h):y + h, x:x + w].astype(int); two = float(np.mean([(np.diff(np.r_[0, r, 0]) == 1).sum() >= 2 for r in bot])); cx = (soft.sum(0) * np.arange(96)).sum() / soft.sum()
    out[:15] = [1, np.log(h * m_px + .05), np.log(w * m_px + .05), np.log(h / w), a / (w * h), soft.sum() * m_px ** 2, *prof, two, (y + h - 1 - FY) * m_px, abs(cx - FX) * m_px, float(y <= y0 or x <= x0 or x + w >= x1)]
    out[15:19] = np.log(np.array([M[k][B].mean() for k in range(4)]) + 1e-3); return out


def feats(npz, hps, ks):
    D = np.load(npz); J, X = D['J'], D['maps']; by = collections.defaultdict(list)
    for q, (i, k) in enumerate(J):
        by[int(i)].append(q)
    return {i: {k: shape(X[v[:k]].astype(np.float32).mean(0), hps[i]) for k in ks} for i, v in by.items()}


def weights(y, size, obj):
    """equal weight for every class at every size, and for every physical object inside it"""
    c = collections.Counter(zip(y, size, obj)); n = collections.Counter((a, b) for a, b, _ in c); w = np.array([1 / c[(a, b, o)] / n[(a, b)] for a, b, o in zip(y, size, obj)]); return w / w.mean()


def bal(p, y, w):
    h = p.argmax(1); return float(np.mean([np.average(h[y == c] == c, weights=w[y == c]) for c in range(4)]))


def at5(s, y, w):
    n = y != 0; wn = w[n] / np.array([w[n][y[n] == c].sum() for c in y[n]]); o = np.argsort(-s[n], kind='stable'); c = np.cumsum(wn[o]) / wn.sum(); t = s[n][o][min(np.searchsorted(c, .05, side='right'), len(o) - 1)]; return float(np.average(s[y == 0] > t, weights=w[y == 0]))


def main():
    ap = argparse.ArgumentParser(); [ap.add_argument(k) for k in ('n2', 'mn2', 'far', 'mfar')]; ap.add_argument('--rg', required=True); ap.add_argument('--out', required=True); a = ap.parse_args(); KS = (1, 3, 5)
    N = pickle.load(open(a.n2, 'rb')); W = pickle.load(open(a.far, 'rb')); F = feats(a.mn2, [s['size'] for s in N], KS); G = feats(a.mfar, [S.HK / w['Z'] for w in W], KS); I = sorted(F); g = lambda k: np.array([N[i][k] for i in I])
    y = np.array([CMAP[c] for c in g('cls')]); size, split, obj, src = g('size'), g('split'), g('obj'), g('src'); T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); sc = sorted({f['scenario'] for f in T}); odd = {f['stem'][:2] for f in T if sc.index(f['scenario']) % 2 == 1}
    leak = np.array([s == 'rg' and c == 0 and o[2:4] in odd for s, c, o in zip(src, y, obj)]); ny = np.array([len(N[i]['patches']) for i in I]); print('N2 samples', len(I), collections.Counter(zip(split, y)), 'persons left out for the FAR model', int((leak & (split == 'train')).sum()), 'median frames', np.median(ny))
    D = np.load(a.mn2); d0 = {int(i): q for q, (i, k) in enumerate(D['J']) if k == 0}; DM = D['maps']; seg = np.array([float(S.boxmean(DM[d0[i]][0], N[i]['size'])[S.gate(S.HK / N[i]['size'])].max()) for i in I]); L = []; res = {}; far = {}; k0 = {}
    for q, (i, k) in enumerate(D['J']):
        k0.setdefault(int(i), []).append(q)
    seg5 = np.array([float(S.boxmean(DM[k0[i]].astype(np.float32).mean(0)[0], N[i]['size'])[S.gate(S.HK / N[i]['size'])].max()) for i in I])
    rng = np.random.RandomState(0); B = []
    for part, cols in (('shape only', list(range(15))), ('shape + class shares', list(range(20))), ('control, added after the first table: class shares without shape', [0] + list(range(15, 20)))):
        for k in KS:
            X = np.stack([F[i][k] for i in I])[:, cols]; X = np.c_[X, np.log(size / 20.)]; tr, dv, ck = [split == s for s in ('train', 'dev', 'check')]; best = None

            def fit(m, C):
                w = weights(y[m], size[m], obj[m]); mu, sd = X[m].mean(0), X[m].std(0) + 1e-3; c = LogisticRegression(C=C, max_iter=600).fit((X[m] - mu) / sd, y[m], sample_weight=w); return lambda z: c.predict_proba((z - mu) / sd)
            for C in (.01, .1, 1.):
                f = fit(tr, C); q = dv & np.isin(size, SMALL); b = bal(f(X[q]), y[q], weights(y[q], size[q], obj[q])); best = max(best, (b, C)) if best else (b, C)
            f = fit(tr, best[1]); r = [part, k, 100 * best[0]]
            for sz in (SMALL, (30,), (20,), (14,), (10,)):
                q = ck & np.isin(size, sz); r.append(100 * bal(f(X[q]), y[q], weights(y[q], size[q], obj[q])))
            q = ck & np.isin(size, SMALL); w = weights(y[q], size[q], obj[q]); p = f(X[q]); r += [100 * at5(p[:, 0], y[q], w), 100 * at5(seg[q], y[q], w)]; res[(part, k)] = (p, y[q], w, obj[q]); h = p.argmax(1); r.append(' / '.join(f'{100 * np.average(h[y[q] == c] == c, weights=w[y[q] == c]):.0f}' for c in range(4))); L.append(r)
            ff = fit(tr & ~leak, best[1]); Z = np.stack([np.r_[G[i][k][cols], np.log(S.HK / W[i]['Z'] / 20.)] for i in range(len(W))]); far[f"sil{k}{'s' if part == 'shape only' else 'c' if part[0] == 's' else 'n'}"] = ff(Z)[:, 0].tolist()
    o = ['| version | frames averaged | DEV bal. acc. 10-20 px | CHECK bal. acc. 10-20 px | 30 px | 20 px | 14 px | 10 px | persons found at 5 % wrong (CHECK, 10-20 px) | the segmenter\'s person score, same test | right per class: person / pole / box / nothing |', '|' + '---|' * 11]
    o += [f'| {r[0]} | {r[1]} | {r[2]:.0f} | **{r[3]:.0f}** | ' + ' | '.join(f'{v:.0f}' for v in r[4:8]) + f' | {r[8]:.0f} | {r[9]:.0f} | {r[10]} |' for r in L]
    for part in sorted({p for p, _ in res}, key=len):
        for k in (3, 5):
            (p, t, w, ob), (p0, *_x) = res[(part, k)], res[(part, 1)]; U = sorted(set(zip(t, ob))); by = {u: np.where((t == u[0]) & (ob == u[1]))[0] for u in U}; G_ = [[u for u in U if u[0] == c] for c in range(4)]; d = []
            for _ in range(1000):
                q = np.concatenate([by[gr[j]] for gr in G_ for j in rng.randint(0, len(gr), len(gr))]); d.append(bal(p[q], t[q], w[q]) - bal(p0[q], t[q], w[q]))
            o.append(f'\n{part}, {k} frames against 1: {100 * np.mean(d):+.1f} points of balanced accuracy on CHECK, 95 % interval {100 * np.percentile(d, 2.5):+.1f} to {100 * np.percentile(d, 97.5):+.1f} (drawn by object)')
    q = (split == 'check') & np.isin(size, SMALL); w = weights(y[q], size[q], obj[q]); o.append(f"\nThe segmenter's person score alone, persons found at 5 % wrong: {100 * at5(seg[q], y[q], w):.0f} % from one frame, {100 * at5(seg5[q], y[q], w):.0f} % from the mean of up to 5 maps")
    open(a.out + '.md', 'w', encoding='utf-8').write('\n'.join(o) + '\n'); json.dump(far, open(a.out + '_far.json', 'w')); print('\n'.join(o))


if __name__ == '__main__':
    main()
