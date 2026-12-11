"""N20 numbers beside the table: exact intervals, three frames, v25's FAR CHECK, calibration, clear ride places, time. python extra.py DIR"""
import json, pickle, sys, time
import numpy as np
import torch
import common as C
import infer as I
import net as NN
from score import cluster, level
D = sys.argv[1]; S = pickle.load(open(D + '/check_meta.pkl', 'rb')); s = dict(np.load(D + '/scores_check.npz')); g = np.array([q['group'] for q in S]); Z = np.array([q['Z'] for q in S]); src = np.array([q['src'] for q in S]); P = (g == 'real') & (Z >= 450); C_ = (g == 'clear') & (Z >= 450); cl = np.array([cluster(q) for q in S]); B = 10000
gp = [np.where(P & (cl == c))[0] for c in np.unique(cl[P])]; gc = [np.where(C_ & (cl == c))[0] for c in np.unique(cl[C_])]
for seed in (0, 1):
    rng = np.random.RandomState(seed); d = {k: [] for k in ('n2', 'new', 'avg_n2', 'avg_new')}
    for _ in range(B):
        p = np.concatenate([gp[i] for i in rng.randint(len(gp), size=len(gp))]); c = np.concatenate([gc[i] for i in rng.randint(len(gc), size=len(gc))]); b = (s['v25'][p] > level(s['v25'][c])).mean()
        for k in d:
            d[k].append((s[k][p] > level(s[k][c])).mean() - b)
    print('seed', seed, B, 'draws, difference to v25 in points, 2.5 / 97.5 %, share of draws at or below 0:', {k: (round(100 * np.percentile(v, 2.5), 2), round(100 * np.percentile(v, 97.5), 1), round(float((np.array(v) <= 0).mean()), 4)) for k, v in d.items()})
print('clusters of persons', {c: int((cl[P] == c).sum()) for c in np.unique(cl[P])})
lv = {k: float(level(s[k][C_])) for k in s}; print('levels', lv); json.dump(lv, open(D + '/levels.json', 'w'))
print('found per person / clip (v25, new, avg_new):', {c: [f'{int((s[k][P & (cl == c)] > lv[k]).sum())}' for k in ('v25', 'new', 'avg_new')] + [int((P & (cl == c)).sum())] for c in np.unique(cl[P])})
for lo, hi in ((450, 550), (550, 650), (650, 800)):
    q = P & (Z >= lo) & (Z < hi); print(lo, hi, int(q.sum()), {k: round(100 * (s[k][q] > lv[k]).mean()) for k in s})
ride = C_ & (src == 'ride'); print('clear ride places', int(ride.sum()), 'firing at the common level', {k: int((s[k][ride] > lv[k]).sum()) for k in s}, 'at the level of 1 in 1000 of the other places', {k: int((s[k][ride] > level(s[k][C_ & (src != 'ride')])).sum()) for k in s}, 'at 1 in 100 of the other places', {k: int((s[k][ride] > level(s[k][C_ & (src != 'ride')], .01)).sum()) for k in s})
cal = json.load(open(D + '/calib.json'))['i4_r18dist']; L = {'new': cal[0] * s['new'] + cal[1], 'avg_new': s['avg_new']}
for k, v in L.items():
    q = 1 / (1 + np.exp(-v)); w = np.where(P, .5 / P.sum(), np.where(C_, .5 / C_.sum(), 0)); print('calibration', k, 'Cllr', round(float(.5 * np.logaddexp(0, -v[P]).mean() / np.log(2) + .5 * np.logaddexp(0, v[C_]).mean() / np.log(2)), 3), [(round(float((q * w)[m].sum() / w[m].sum()), 2), round(float((w * P)[m].sum() / w[m].sum()), 2), int((m & (P | C_)).sum())) for a, b in ((0, .1), (.1, .3), (.3, .7), (.7, .9), (.9, 1.01)) for m in [(q >= a) & (q < b) & (w > 0)] if m.any()])
z = np.load(D + '/i4_r18dist_check.npz'); h = z['has3']; a, b = z['s1'][:, 0], z['s3'][:, 0]; p, c = P & h, C_ & h; print('3 frames, OSDaR23 + ride only:', {n: (f'{int((m[p] > level(m[c], f)).sum())}/{int(p.sum())}') for n, m, f in (('1 frame', a, .001), ('3 frames', b, .001), ('1 frame 1 %', a, .01), ('3 frames 1 %', b, .01))}, 'clear', int(c.sum()))
F = dict(np.load(D + '/scores_far.npz')); M = pickle.load(open(D + '/far_meta.pkl', 'rb')); fz = np.array([q['Z'] for q in M]); fk = np.array([q['group'] for q in M]); fs = np.array([q['src'] for q in M])
for nm, q in (('FAR persons 450-800', (fk == 'real') & (fz >= 450)), ('250-450', (fk == 'real') & (fz >= 250) & (fz < 450)), ('pasted 450-800', (fk == 'real') & (fz >= 450) & (fs == 'paste')), ('clear', (fk == 'clear') & (fz >= 250)), ('drawn objects', (fk == 'object') & (fz >= 250))):
    print(nm, int(q.sum()), {k: int((F[k][q] > lv[k]).sum()) for k in F})
R = dict(np.load(D + '/scores_ridep.npz')); M = pickle.load(open(D + '/ridep_meta.pkl', 'rb'))
for who in ('person_near', 'person_far'):
    q = np.array([m['name'].startswith(who) for m in M]); rz = np.array([m['Z'] for m in M])
    for lo, hi in ((300, 400), (400, 500), (500, 600), (600, 700), (700, 800), (800, 910)):
        w = q & (rz >= lo) & (rz < hi); print(who, lo, hi, int(w.sum()), {k: int((R[k][w] > lv[k]).sum()) for k in R})
    for k in R:                                                              # steady from: the farthest distance from which, coming nearer, at least 8 of every 10 consecutive looks (80 m) stay above the level
        o = np.where(q)[0][np.argsort(-rz[q])]; f = R[k][o] > lv[k]; ok = [all(f[j:j + 10].sum() >= 8 for j in range(i, len(f) - 9)) for i in range(len(f) - 9)]; print(who, k, 'steady from', round(float(rz[o][ok.index(True)])) if True in ok else None, 'first single', round(float(rz[o][f.argmax()])) if f.any() else None)
T = dict(np.load(D + '/scores_ride.npz')); M = pickle.load(open(D + '/ride_meta.pkl', 'rb')); rz = np.array([m['Z'] for m in M]); ok = ~np.isnan(T['new'])
for lo, hi in ((300, 450), (450, 810)):
    q = ok & (rz >= lo) & (rz < hi); print('ride own track, figures blanked', lo, hi, int(q.sum()), {k: int((T[k][q] > lv[k]).sum()) for k in ('v25', 'new', 'avg_new')})
n = I.load('runs/i4_r18dist'); x = torch.zeros(1, 3, 160, 160).cuda(); A = torch.eye(3)[None, :2].cuda()
for bs in (1, 4):
    t = []
    for _ in range(60):
        torch.cuda.synchronize(); t0 = time.time()
        with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16):
            n(NN.norm(NN.sample(x.repeat(bs, 1, 1, 1), A.repeat(bs, 1, 1))))
        torch.cuda.synchronize(); t.append(time.time() - t0)
    print('GPU ms per call, batch', bs, round(1000 * float(np.median(t[10:])), 2))
n = n.float().cpu(); torch.set_num_threads(1); t = []
for _ in range(12):
    t0 = time.time()
    with torch.no_grad():
        n(torch.zeros(1, 3, 112, 112))
    t.append(time.time() - t0)
print('CPU, one core, ms', round(1000 * float(np.median(t[2:]))))
