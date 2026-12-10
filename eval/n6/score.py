"""N6 / N7 scores and tables (eval/out/n6n7_plan.md). CPU.
    python eval/n6/score.py n6_set.pkl maps dev7            N7 table on DEV only, picks the variant
    python eval/n6/score.py n6_set.pkl maps check7 <var>    N7 on CHECK (read once), v25's crop against the chosen variant
    python eval/n6/score.py n6_set.pkl maps dev6 <var>      N6 fit on DEV, writes far_llr_<var>.json
    python eval/n6/score.py n6_set.pkl maps check6 <var>    N6 on CHECK (read once)
Method names: x4 x4p x4c x8 x8p x8c (x8*: x8 from 450 m on, the same contrast at x4 below), suffix ':3' = mean of the 3 aligned crops, as v25 stacks them."""
import json, math, os, pickle, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from v25_far_score import boxmean, gate, wilson, HK  # noqa: E402
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)
V25 = {1: 0.002944884356111288, 3: 0.002118772827088833}; T7 = 0.05; GRID = [.05, .075, .1, .15, .2, .3]; EDGES = [.001, .003, .01, .02, .05, .1, .2, .35]; NEAR = 450


class Maps:
    def __init__(self, d):
        self.d, self.c = d, {}

    def get(self, var, k, i):
        if (var, k) not in self.c:
            p = os.path.join(self.d, f'{var}_{k}.npz'); z = np.load(p) if os.path.exists(p) else None; self.c[(var, k)] = (None, {}) if z is None else (z['maps'], {int(j): n for n, j in enumerate(z['idx'])})
        m, ix = self.c[(var, k)]; return None if i not in ix else m[ix[i]].astype(np.float32)


def score(S, maps, meth, i):
    """-> score or None where the crops were not run"""
    v, _, n = meth.partition(':'); n = int(n or 1); s = S[i]; v = 'x4' + v[2:] if v[1] == '8' and s['Z'] < NEAR else v; tot = 0
    if len(s['frames']) < n:
        return None
    for k in range(n):
        m = maps.get(v, k, i)
        if m is None:
            return None
        if k:
            M = s['M'][k]; c = np.linalg.inv(M) @ [48, 70, 1]; m = cv2.warpAffine(m, (M @ np.linalg.inv(shift(48 - c[0], 70 - c[1])))[:2], (96, 96), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        tot = tot + boxmean(m, HK / s['Z'])
    return float((tot / n)[gate(s['Z'])].max())


class Curve:
    """ln p(score | person) - ln p(score | clear): counts in fixed bins (+0.5), made monotone (pool adjacent violators), read by linear interpolation in ln(score) between bin centres, capped where the clear counts run out."""
    def __init__(self, d):
        self.x, self.v = np.array(d['ln_score']), np.array(d['llr'])

    @staticmethod
    def fit(pos, neg):
        h = lambda v: np.bincount(np.searchsorted(EDGES, v), minlength=len(EDGES) + 1) + 0.5
        a, b = h(pos), h(neg); cap = math.log(wilson(int((pos > .05).sum()), len(pos))[0] / (3 / len(neg))); g = [[math.log(x / a.sum() / (y / b.sum())), x + y, 1] for x, y in zip(a, b)]; i = 0
        while i < len(g) - 1:
            if g[i][0] > g[i + 1][0]:
                y = g.pop(i + 1); g[i] = [(g[i][0] * g[i][1] + y[0] * y[1]) / (g[i][1] + y[1]), g[i][1] + y[1], g[i][2] + y[2]]; i = max(0, i - 1)
            else:
                i += 1
        e = [EDGES[0] / 3] + EDGES + [.7]; x = [0.5 * (math.log(p) + math.log(q)) for p, q in zip(e, e[1:])]; v = [min(q[0], cap) for q in g for _ in range(q[2])]
        return dict(ln_score=[round(z, 4) for z in x], llr=[round(float(z), 3) for z in v], cap=round(cap, 2), n_person=len(pos), n_clear=len(neg), person_bins=(a - .5).astype(int).tolist(), clear_bins=(b - .5).astype(int).tolist())

    def __call__(self, s):
        return np.interp(np.log(np.maximum(s, 1e-9)), self.x, self.v)


def cllr(p, n):
    """cost of a log-likelihood ratio in bits (0 = perfect, 1 = says nothing)"""
    return 0.5 * (np.mean(np.logaddexp(0, -np.asarray(p))) + np.mean(np.logaddexp(0, np.asarray(n)))) / math.log(2)


def main():
    S = pickle.load(open(sys.argv[1], 'rb')); maps = Maps(sys.argv[2]); mode = sys.argv[3]; var = sys.argv[4] if len(sys.argv) > 4 else None; split = mode[:-1]
    f = {k: np.array([s[k] for s in S]) for k in ('group', 'split', 'kind', 'src', 'Z', 'place', 'name')}; sel = lambda **k: np.where(np.logical_and.reduce([f[a] == b for a, b in k.items()]))[0]
    sc = lambda m, ix: np.array([np.nan if (x := score(S, maps, m, i)) is None else x for i in ix], float); far = lambda ix, lo, hi=900: ix[(f['Z'][ix] >= lo) & (f['Z'][ix] < hi)]; hit = lambda s, t: f'{int((s > t).sum())}/{len(s)}'
    if mode in ('dev7', 'check7'):
        P_ = sel(group='far', split=split, kind='person'); C = sel(group='far', split=split, kind='clear'); O = sel(group='far', split=split, kind='object'); D = sel(group='dark', split=split); R = sel(group='real', split=split); rows = {}
        print(f'### N7 {split.upper()}: samples above {T7}\n\n| crop | persons 450-800 m | of these real video | 250-450 m | clear of 150 | drawn objects | dark background 450-800 m | 250-450 m | every real person 450 / 600 / 750 m |\n' + '|---' * 9 + '|')
        for m in (['x4', 'x4p', 'x4c', 'x8', 'x8p', 'x8c'] if mode == 'dev7' else ['x4', var] if var != 'x4' else ['x4']):
            p = far(P_, 450); v = sc(m, p); c = sc(m, C); rows[m] = (int((v > T7).sum()), int((c > T7).sum()))
            print(f"| {m} | {hit(v, T7)} | {hit(v[f['src'][p] == 'osdar'], T7)} | {hit(sc(m, far(P_, 250, 450)), T7)} | {rows[m][1]} (max {np.nanmax(c):.3f}) | {hit(sc(m, O), T7)} | {hit(sc(m, far(D, 450)), T7)} | {hit(sc(m, far(D, 250, 450)), T7)} | " + ' '.join(hit(sc(m, far(R, z - 1, z + 1)), T7) for z in (450, 600, 750)) + ' |')
        print('\npersons median score 450-800 m: ' + ', '.join(f'{m} {np.median(sc(m, far(P_, 450))):.3f}' for m in rows))
        if mode == 'dev7':
            ok = [m for m in rows if rows[m][1] <= 1]; order = ['x4', 'x8', 'x4p', 'x8p', 'x4c', 'x8c']; b = max(ok, key=lambda m: (rows[m][0], -order.index(m))); print('\npicked:', b, 'DEV part of the pass rule (+4, at most 1 clear):', rows[b][0] - rows['x4'][0] >= 4)
        return
    ms = [var] + ([] if var[1] == '8' else [var + ':3']); Pd = far(sel(group='far', split=split, kind='person'), 250); Dk = sel(group='dark', split=split); C = sel(group='fresh', split=split); R = sel(group='real', split=split); fp = os.path.join(os.path.dirname(sys.argv[2].rstrip('/')), f'far_llr_{var}.json')
    J = {} if mode == 'dev6' else json.load(open(fp)); print(f'### N6 {split.upper()} ({var})')
    for m in ms:
        n = int(m.partition(':')[2] or 1); s = {k: sc(m, ix) for k, ix in (('P', Pd), ('D', Dk), ('C', C), ('R', R))}; zs = {'P': f['Z'][Pd], 'D': f['Z'][Dk], 'C': f['Z'][C], 'R': f['Z'][R]}; ok = {k: ~np.isnan(v) for k, v in s.items()}; s = {k: v[ok[k]] for k, v in s.items()}; zs = {k: v[ok[k]] for k, v in zs.items()}; src = f['src'][C][ok['C']]
        if not len(s['P']):
            continue                                                   # the three-crop stack was only run for x4
        if mode == 'dev6':
            pos, zp = np.concatenate([s['P'], s['D']]), np.concatenate([zs['P'], zs['D']]); J[m] = dict(threshold=next(t for t in GRID if (s['C'] > t).sum() * 1000 <= len(s['C']) * 1 or t == GRID[-1]), near=Curve.fit(pos[zp < NEAR], s['C']), far=Curve.fit(pos[zp >= NEAR], s['C'])); print(m, json.dumps(J[m]))
        t = J[m]['threshold']; L = lambda v, z: np.where(z < NEAR, Curve(J[m]['near'])(v), Curve(J[m]['far'])(v)); old = lambda v, z: np.where(v > V25[n], np.select([z < 450, z < 600], [2.0, 1.936], 1.232 if n == 1 else 1.433), 0.0)
        print(f'\n**{m}**, {len(s["C"])} fresh clear places\n\n| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |\n' + '|---' * 7 + '|')
        os_ = f['src'][Pd][ok['P']] == 'osdar'
        for nm, q in ((f'v25 step, {V25[n]:.4f}', V25[n]), ('0.02', .02), ('0.05', .05), (f'N6 strong, {t}', t), ('0.1', .1), ('0.2', .2)):
            print(f"| {nm} | {int((s['C'] > q).sum())} | " + ' / '.join(str(int((s['C'][src == a] > q).sum())) for a in ('ride', 'osdar', 'rg')) + f" | {hit(s['P'], q)} | {hit(s['P'][os_], q)} | {hit(s['D'], q)} | {hit(s['R'], q)} |")
        print('\npersons > threshold per range (250-350, 350-450, 450-600, 600-800): ' + ', '.join(hit(s['P'][(zs['P'] >= a) & (zs['P'] < b)], t) for a, b in ((250, 350), (350, 450), (450, 600), (600, 801))))
        for nm, pk in (('far-set persons', ['P']), ('with dark background', ['P', 'D'])):
            p, z = np.concatenate([s[k] for k in pk]), np.concatenate([zs[k] for k in pk]); print(f"Cllr, {nm}: v25 step {cllr(old(p, z), old(s['C'], zs['C'])):.3f}, graded {cllr(L(p, z), L(s['C'], zs['C'])):.3f}, graded with floor 0 {cllr(np.maximum(0, L(p, z)), np.maximum(0, L(s['C'], zs['C']))):.3f}")
        a = np.maximum(0, L(s['C'], zs['C'])); o = old(s['C'], zs['C']); print(f'evidence summed over the clear places (positive part): v25 {o.sum():.1f}, graded {a.sum():.1f}')
        top = np.argsort(-s['C'])[:8]; print('highest clear places: ' + '; '.join(f"{f['name'][C][ok['C']][i]} Z {zs['C'][i]:.0f} {s['C'][i]:.3f}" for i in top))
    if mode == 'dev6':
        json.dump(J, open(fp, 'w'), indent=1)


if __name__ == '__main__':
    main()
