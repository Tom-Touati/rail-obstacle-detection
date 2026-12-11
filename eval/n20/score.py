"""N20 tables (eval/out/n20_plan.md). CPU.
    python score.py dev  DIR name=scores.npz ...          DEV table (choice of the iteration)
    python score.py check DIR name=scores.npz --calib calib.json    CHECK, read once
DIR holds <split>.pkl-derived <split>_meta.pkl and maps_<split>/x4_0.npz (v25's segmenter on v25's crop)."""
import argparse, json, math, os, pickle
import numpy as np
from common import HK, HERE
import sys
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'n6'))


def v25_scores(D, sp, S, k=0):
    """v25's score: person probability averaged over the person box, best place in the gate"""
    from v25_far_score import boxmean, gate
    z = np.load(os.path.join(D, f'maps_{sp}', f'x4_{k}.npz')); o = np.full(len(S), np.nan); o[z['idx']] = [boxmean(m.astype(np.float32), HK / S[i]['Z'])[gate(S[i]['Z'])].max() for i, m in zip(z['idx'], z['maps'])]; return o


def platt(p, n):
    """log-odds -> ln p(z | person) / p(z | clear), logistic fit with equal class weights and a monotone slope"""
    z = np.r_[p, n]; y = np.r_[np.ones(len(p)), np.zeros(len(n))]; w = np.r_[np.full(len(p), .5 / len(p)), np.full(len(n), .5 / len(n))]; a, b = 1.0, 0.0
    for _ in range(100):
        q = 1 / (1 + np.exp(-np.clip(a * z + b, -40, 40))); g = np.array([(w * (q - y) * z).sum() + 1e-4 * a, (w * (q - y)).sum()]); h = w * q * (1 - q); H = np.array([[(h * z * z).sum() + 1e-4, (h * z).sum()], [(h * z).sum(), h.sum() + 1e-9]]); d = np.linalg.solve(H, g); a, b = a - d[0], b - d[1]
    return float(a), float(b)


def level(c, f=.001):
    """the (floor(n f) + 1)-th highest clear score; firing = above it"""
    return np.sort(c)[::-1][int(len(c) * f)]


def n6curve(Z, s):
    c = json.load(open(os.path.join(os.path.dirname(HERE), 'n6', 'far_llr.json'), encoding='utf-8'))['curves']['1']; f = lambda k: np.interp(np.log(np.maximum(s, 1e-9)), c[k]['ln_score'], c[k]['llr']); return np.where(Z < 450, f('near'), f('far'))


def cluster(s):
    return s['name'] if s['group'] == 'real' and s['src'] == 'osdar' else s['place'] if s['src'] != 'ride' else 'ride%d' % (int(s['name'].split('@')[1].split('+')[0].split('-')[0]) // 60)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('split'); ap.add_argument('dir'); ap.add_argument('runs', nargs='*'); ap.add_argument('--calib'); ap.add_argument('--fit'); ap.add_argument('--boot', type=int, default=1000); a = ap.parse_args(); S = pickle.load(open(os.path.join(a.dir, a.split + '_meta.pkl'), 'rb')); drop = set(json.load(open(os.path.join(a.dir, 'drop.json')))[a.split]) if os.path.exists(os.path.join(a.dir, 'drop.json')) else set()
    keep = np.array([i not in drop for i in range(len(S))]); f = {k: np.array([s.get(k, '') for s in S]) for k in ('group', 'kind', 'src', 'place', 'where')}; Z = np.array([s['Z'] for s in S]); far = Z >= 450; v = v25_scores(a.dir, a.split, S); M = {'v25 crop': v}; cal = json.load(open(a.calib)) if a.calib else {}
    P = keep & (f['group'] == 'real') & far; C = keep & (f['group'] == 'clear') & far; Pn, Cn = keep & (f['group'] == 'real') & ~far, keep & (f['group'] == 'clear') & ~far; lv = n6curve(Z, v)
    for r in a.runs:
        nm, p = r.split('='); z = np.load(p); s = z['s1'][:, 0]; M[nm] = s; cal.setdefault(nm, platt(s[P], s[C])); M[nm + ' + v25'] = .5 * (cal[nm][0] * s + cal[nm][1]) + .5 * lv
        if 'near' not in cal and False:
            pass
    if a.fit:
        json.dump(cal, open(a.fit, 'w'))
    pc = lambda m, t, q: f'{int((m[q] > t).sum())}/{int(q.sum())}'; L = [f'{a.split.upper()}: persons 450-800 m {int(P.sum())} (OSDaR23 {int((P & (f["src"] == "osdar")).sum())}, RailGoerl24 {int((P & (f["src"] == "rg")).sum())}); clear places {int(C.sum())} (RailGoerl24 {int((C & (f["src"] == "rg")).sum())}, OSDaR23 {int((C & (f["src"] == "osdar")).sum())}, ride {int((C & (f["src"] == "ride")).sum())})', '', '| method | level | persons found at 1 in 1000 | OSDaR23 | RailGoerl24 | at 5 in 1000 | at 10 in 1000 | clear places firing: RailGoerl24 / OSDaR23 / ride | real objects | pasted objects on the track | empty pastes on the track | 250-450 m persons | clear |', '|---' * 13 + '|']
    for nm, m in M.items():
        t = level(m[C]); sh = lambda q, t=t: f'{(m[q] > t).mean() * 100:.0f} % ({pc(m, t, q)})' if q.any() else '-'
        L.append(f'| {nm} | {t:.3g} | **{sh(P)}** | {sh(P & (f["src"] == "osdar"))} | {sh(P & (f["src"] == "rg"))} | {(m[P] > level(m[C], .005)).mean() * 100:.0f} % | {(m[P] > level(m[C], .01)).mean() * 100:.0f} % | ' + ' / '.join(str(int((m[C & (f["src"] == q)] > t).sum())) for q in ('rg', 'osdar', 'ride')) + f' | {pc(m, t, keep & (f["group"] == "object") & far)} | {pc(m, t, keep & (f["group"] == "ontrack") & (f["kind"] == "object"))} | {pc(m, t, keep & (f["group"] == "ontrack") & (f["kind"] == "empty"))} | {pc(m, t, Pn)} | {pc(m, t, Cn)} |')
    # ride alone: at the level that 1 in 100 of the other clear places exceeds
    L += ['', 'False alarms on the ride background at the level that 1 in 100 RailGoerl24 + OSDaR23 places exceed, and persons found there: ' + '; '.join(f'{nm} {(m[C & (f["src"] == "ride")] > level(m[C & (f["src"] != "ride")], .01)).mean() * 100:.1f} % of ride places, {(m[P] > level(m[C & (f["src"] != "ride")], .01)).mean() * 100:.0f} % of persons' for nm, m in M.items())]
    cl = np.array([cluster(s) for s in S]); rng = np.random.RandomState(0); gp = [np.where(P & (cl == c))[0] for c in np.unique(cl[P])]; gc = [np.where(C & (cl == c))[0] for c in np.unique(cl[C])]; L += ['', f'Difference to v25 at 1 in 1000, 95 % interval ({a.boot} draws over {len(gp)} persons / clips and {len(gc)} scenes):']; names = [n for n in M if n != 'v25 crop']; B = {n: {q: [] for q in (.001, .01)} for n in names}
    for _ in range(a.boot):
        p = np.concatenate([gp[i] for i in rng.randint(len(gp), size=len(gp))]); c = np.concatenate([gc[i] for i in rng.randint(len(gc), size=len(gc))])
        for q in (.001, .01):
            b = (v[p] > level(v[c], q)).mean()
            for n in names:
                B[n][q].append((M[n][p] > level(M[n][c], q)).mean() - b)
    for n in names:
        L.append(f'- {n}: ' + '; '.join(f'{int(1000 * q)} in 1000: {100 * ((M[n][P] > level(M[n][C], q)).mean() - (v[P] > level(v[C], q)).mean()):+.0f} points [{100 * np.percentile(B[n][q], 2.5):+.0f}, {100 * np.percentile(B[n][q], 97.5):+.0f}]' for q in (.001, .01)))
    for nm, m in M.items():
        top = np.where(C)[0][np.argsort(-m[C])[:8]]; L.append(f'- highest clear places, {nm}: ' + '; '.join(f"{i}:{S[i]['name']} {S[i]['Z']:.0f} m {m[i]:.2f}" for i in top))
    print('\n'.join(L))


if __name__ == '__main__':
    main()
