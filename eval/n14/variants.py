"""N14 step 2: replay CameraOnly on the stored blobs with another distance estimate. Candidates, hits and gates are v25's own code path.
    python eval/n14/variants.py <extract dir> scenB,scenF,scenG 10572 median p25 p10 ...
A variant is a function of one candidate's history [(v, top, h, v_h, odo)] -> position on the line (m)."""
import os, pickle, sys
import numpy as np
F, FPX, SIG = 10572., 4655., 3.7
SOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'solution_n14')


def final(H, want_sd=False):
    """the code of solution_n14 itself"""
    if SOL not in sys.path: sys.path.insert(0, SOL)
    import params as P, camera_range as CR
    P.F_FOOT = F; s = CR.estimate(H); return s if want_sd else s[0]


gate = lambda r: max(5., .03 * r)
A = lambda H, n=10**9: np.array(H[-n:], float)
pos = lambda a: F / np.maximum(.5, a[:, 0] - a[:, 3]) + a[:, 4]


def fit(a, dv=None, sig=SIG, huber=1.0, tau=.5, F_=None, spread=.45, w=None):
    """position S that explains the foot rows dv_i = F / (S - odo_i) best (Huber loss in rows, optional asymmetry tau)"""
    F_ = F if F_ is None else F_; dv = np.maximum(.5, a[:, 0] - a[:, 3]) if dv is None else dv; o = a[:, 4]; c = np.median(F_ / dv + o) - o[-1]; lo, hi = c * (1 - spread), c * (1 + spread)
    for _ in range(3):
        g = np.linspace(max(lo, 3), hi, 61); r = (dv[None] - F_ / np.maximum(g[:, None] + o[-1] - o[None], 1.)) / sig; L = np.where(abs(r) < huber, .5 * r * r, huber * (abs(r) - .5 * huber)); L = L * np.where(r < 0, 1 - tau, tau) * 2
        if w is not None: L = L * w[None]
        k = int(np.argmin(L.sum(1))); st = g[1] - g[0]; lo, hi = g[k] - 2 * st, g[k] + 2 * st
    return g[k] + o[-1]


def learnt(H, n=40, q=80, drop=.85):
    """painted-over feet: where the marked area is shorter than `drop` of the person's own learnt height, put the foot at head + learnt height"""
    a = A(H, n).copy(); S = fit(a); Z = np.maximum(S - a[:, 4], 3); hm = a[:, 2] * Z / FPX; Hm = np.percentile(hm, q); bad = hm < drop * Hm; a[bad, 0] = a[bad, 1] + Hm * FPX / Z[bad] - 1
    return a


def guarded(H, n=10**9, q=80, drop=.85, skip=False, tau=.5, head=.15):
    """as `learnt`, but only where the head is where this person's head should be (a piece of a person or two merged persons are not "painted feet")"""
    a = A(H, n).copy(); S = fit(a, tau=tau); Z = np.maximum(S - a[:, 4], 3); hm = a[:, 2] * Z / FPX; Hm = np.percentile(hm, q); hp = Hm * FPX / Z
    bad = (hm < drop * Hm) & (abs(a[:, 1] - (a[:, 3] + F / Z - hp)) < np.maximum(head * hp, 1.5 * SIG))
    if skip and (~bad).sum() >= 5: return fit(a[~bad], tau=tau)
    if not bad.any(): return S
    a[bad, 0] = a[bad, 1] + hp[bad] - 1; return fit(a, tau=tau)


def growth(H, n=10**9):
    """size change over travelled distance: 1/h is linear in the odometer and zero at the object; height unknown"""
    a = A(H, n)
    if a[-1, 4] - a[0, 4] < 10: return pos(A(H, 15))[-1]
    h = a[:, 2]; X = np.stack([a[:, 4] - a[-1, 4], np.ones(len(a))], 1); w = np.ones(len(a)); y = 1 / h
    for _ in range(5):
        W = w * h * h; b = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)[0]; r = (y - X @ b) * h; s = 1.5 * np.median(abs(r)) + 1e-6; w = np.sqrt(1 / np.maximum(1, abs(r) / s))
    Z = -b[1] / b[0] if b[0] < 0 else 1e3
    return a[-1, 4] + float(np.clip(Z, 3, 1e3))


V = {'final': final, 'median': lambda H: np.median(pos(A(H, 15))), **{f'p{q}': (lambda q: lambda H: np.percentile(pos(A(H, 15)), q))(q) for q in (5, 10, 25, 40)},
     **{f'p{q}_40': (lambda q: lambda H: np.percentile(pos(A(H, 40)), q))(q) for q in (25, 50)},
     **{f'fit{n}': (lambda n: lambda H: fit(A(H, n)))(n) for n in (15, 25, 40, 60, 999)},
     **{f'fit{n}_t{t}': (lambda n, t: lambda H: fit(A(H, n), tau=t / 100))(n, t) for n in (15, 40, 999) for t in (60, 70, 80)},
     'height1.7': lambda H: np.median(1.7 * FPX / A(H, 15)[:, 2] + A(H, 15)[:, 4]), 'height1.7fit40': lambda H: fit(A(H, 40), dv=A(H, 40)[:, 2], F_=1.7 * FPX, sig=2.),
     'head1.7fit40': lambda H: fit(A(H, 40), dv=np.maximum(.5, A(H, 40)[:, 1] - A(H, 40)[:, 3]), F_=F - 1.7 * FPX), 'growth40': lambda H: growth(H, 40), 'growth': growth,
     'learnt40': lambda H: fit(learnt(H)), 'learnt999': lambda H: fit(learnt(H, 999)), 'learnt15med': lambda H: np.median(pos(learnt(H, 15))), 'learnt40_t60': lambda H: fit(learnt(H), tau=.6),
     **{f'learnt{n}_t{t}': (lambda n, t: lambda H: fit(learnt(H, n), tau=t / 100))(n, t) for n in (80, 999) for t in (60, 70, 80)},
     **{f'guard{n}_t{t}': (lambda n, t: lambda H: guarded(H, n, tau=t / 100))(n, t) for n in (40, 80, 999) for t in (50, 60, 70)},
     **{f'skip{n}_t{t}': (lambda n, t: lambda H: guarded(H, n, tau=t / 100, skip=True))(n, t) for n in (40, 999) for t in (50, 60, 70)},
     **{f'learnt999_q{q}': (lambda q: lambda H: fit(learnt(H, 999, q=q, drop=.9)))(q) for q in (70, 90)}}


def replay(rec, est, noise=None, sol=None):
    """rows: (frame, candidate id, person or None, true distance, reported distance). Same rules as CameraOnly.update of v25."""
    C, nid, out = {}, 0, []
    for k, r in enumerate(rec):
        n = 0. if noise is None else noise[k]; seen = set()
        for b in r['blobs']:
            Z = F / max(.5, b['v'] - r['v_h'] - n)
            if b['h'] < 20 or abs(b['lat']) > 1.5: continue
            s = Z + r['odo_exp']; g = max(10., .05 * Z, 2 * 3.7 * Z ** 2 / 10572.)
            if any(abs(s - q) < g for q in r['radar_s']): continue
            key = next((i for i, c in C.items() if abs(c['s'] - s) < max(6., g)), None)
            if key is None: key = nid; nid += 1; C[key] = dict(s=s, hits=[], H=[], t=[])
            c = C[key]; c['H'].append((b['v'], b['top'], b['h'], r['v_h'] + n, r['odo_exp'])); c['s'] = float(est(c['H'])); c['t'].append(b['target']); seen.add(key)
        for i in list(C):
            c = C[i]; c['hits'] = (c['hits'] + [i in seen])[-12:]
            if not any(c['hits'][-6:]): del C[i]; continue
            if sum(c['hits']) >= 10 and c['s'] > r['odo_now']:
                t = c['t'][-1]; t = t if t in r['true'] else None; out.append((r['index'], i, t, r['true'][t]['range'] if t else np.nan, c['s'] - r['odo_now']))
    return out


def noises(n, seeds=10, sd=2.5, rho=.75):
    out = []
    for s in range(seeds):
        g = np.random.default_rng(1400 + s); e = g.normal(size=n); x = np.zeros(n); x[0] = e[0]
        for i in range(1, n): x[i] = rho * x[i - 1] + np.sqrt(1 - rho ** 2) * e[i]
        out.append(sd * x)
    return out


def stats(rows):
    a = [(t, (d, e)) for _, _, t, d, e in rows if t]; d, e = np.array([x[1] for x in a]).T; bad = abs(e - d) > np.maximum(5, .03 * d); return d, e - d, bad, np.array([x[0] for x in a]), sum(1 for r in rows if not r[2])


def table(D, names, seeds=10, bands=((0, 100), (100, 200), (200, 400)), persons=True):
    for nm in names:
        f = V[nm]; cl = {s: replay(D[s], f) for s in D}; d, e, b, t, un = stats([(i, c, t and s + ' ' + t, x, y) for s in D for i, c, t, x, y in cl[s]])
        nz = [stats([q for s in D for q in replay(D[s], f, noises(len(D[s]))[k])]) for k in range(seeds)]; nb = np.mean([x[2].mean() for x in nz]) if nz else np.nan; sw = 0
        for s in D:
            last = {}
            for i, c, tt, *_ in cl[s]:
                if tt: sw += last.get(tt, c) != c; last[tt] = c
        print(f"{nm:14s} out {100*b.mean():4.0f}% noisy {100*nb:4.0f}% SCORE {50*(b.mean()+nb):5.1f} | in {int((~b).sum())}/{len(b)} noisy {np.mean([(~x[2]).sum() for x in nz]) if nz else 0:.0f} none {un} sw {sw} | bias {np.median(e):+.1f} noisy {np.mean([np.median(x[1]) for x in nz]) if nz else 0:+.1f} |", ' '.join(f"{lo}-{hi}: {100*b[m].mean():.0f}% {np.median(e[m]):+.1f} [{np.percentile(e[m],10):+.0f},{np.percentile(e[m],90):+.0f}] n{m.sum()}" for lo, hi in bands for m in [(d >= lo) & (d < hi)] if m.any()), flush=True)
        if persons: print('     ', ' '.join(f"{p}:{100*b[t==p].mean():.0f}%/{(t==p).sum()}" for p in sorted(set(t))))


if __name__ == '__main__':
    S = sys.argv[1]; F = float(sys.argv[3]); D = {s: pickle.load(open(f'{S}/{s}.pkl', 'rb')) for s in sys.argv[2].split(',')}; table(D, sys.argv[4:], int(os.environ.get('SEEDS', 10)))
