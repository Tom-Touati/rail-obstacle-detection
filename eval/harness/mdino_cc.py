"""mdino_cc (14 Dec): mdino2's normalised reconstruction-error map over the WHOLE strip width -> connected components near the echo -> features
-> a likelihood (single-feature threshold, logistic regression), fitted leave-one-recording-out. Nothing is set on the HELD recordings.
  maps    mdino2's trained fold models, ROI (4 rows x 5 cols) slid over the strip at lateral tiles c0 = 0, 5, 10 (columns 0-4, 5-9, 10-14: the
          whole +-2.5 m), window = ROI + 2-patch ring (columns outside the strip padded); 3 block sizes as mdino2; normalised per (range bin,
          column, size) by the fold's clear-track errors on 200 of its training strips; combined = mean of the 3 sizes. The model saw only
          the middle tile in training: the side tiles are out of its training positions; the per-column normalisation absorbs the offset.
  levels  per (range bin, column): the 95th and 99th percentile of the combined error on the same clear-track training strips (two fixed
          levels; nothing from test samples).
  comps   8-connected hot patches (combined > level); a component counts for the echo if it has a patch in the foot rows (0.33 m below to
          1.33 m above the foot, mdino2's rows) at any column; it may extend upward / sideways. The most prominent = largest summed excess.
  feats   area m^2, height m, width m (a patch at row r = 1/3 m x z_echo / z_r for an upright thing standing at the echo), peak, prominence
          (summed excess over the level), mean error, fraction of patches between the rails (columns 5-9), number of components; zeros if none.
  fit     positives = things (human + non-human), negatives = empty track, empty switch, ghost. LORO recordings (rg11 rg12 rg13 rg14 rg46 rg48
          rg54 rg55 rg57a): each scored by a fit on the other LORO recordings; HELD (rg02a rg37 rg15 rgs34 rg43 rg47): by a fit on all LORO.
          single = the feature with the best AUC on the fitting recordings (its value is the score); logreg = L2 logistic regression
          (lambda 1.0, standardised log1p features, gradient descent).
    python mdino_cc.py maps OUT FJSON (GPU) ; python mdino_cc.py fit OUT MD PNG
Never reads evaluate.py."""
import json, os, sys, time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
NC, RR, RC, MG = 15, 4, 5, 2; WR, WC = RR + 2 * MG, RC + 2 * MG; TILES = [0, 5, 10]; TEST = [(1, 1), (2, 3), (2, 5)]
LORO = {'rg11', 'rg12', 'rg13', 'rg14', 'rg46', 'rg48', 'rg54', 'rg55', 'rg57a'}; HELD = {'rg02a', 'rg37', 'rg15', 'rgs34', 'rg43', 'rg47'}
FEATS = ['area', 'height', 'width', 'peak', 'prom', 'promm', 'mean', 'inrail', 'ncomp']
TWO = ['area', 'promm']                                                      # the 2-feature model: size (m^2) + summed excess error weighted by ground area


def full_errors(net, F, zr, torch, dev):
    """(3 sizes, nr, NC) mean error per patch over every placement that hid it (all lateral tiles)"""
    nr = F.shape[0]; Xs, Zs, Ps, Hs, Cs, meta = [], [], [], [], [], []
    for c0 in TILES:
        cols = np.arange(c0 - MG, c0 + RC + MG); cok = (cols >= 0) & (cols < NC); cc = np.clip(cols, 0, NC - 1)
        for r0 in range(0, nr - RR + 1):
            rows = np.arange(r0 - MG, r0 + RR + MG); rok = (rows >= 0) & (rows < nr); rc = np.clip(rows, 0, nr - 1)
            X = F[rc][:, cc]; Z = zr[rc].astype(np.float32); pad = ~(rok[:, None] & cok[None, :])
            for si, (h, w) in enumerate(TEST):
                for y in range(RR - h + 1):
                    for x in range(RC - w + 1):
                        hid = np.zeros((WR, WC), bool); hid[MG + y:MG + y + h, MG + x:MG + x + w] = True
                        Xs.append(X); Zs.append(Z); Ps.append(pad); Hs.append(hid); Cs.append(cc); meta.append((r0, c0, si))
    T = lambda q: torch.from_numpy(np.stack(q)).to(dev); e = []
    with torch.no_grad():
        for j in range(0, len(Xs), 4096):
            X = T(Xs[j:j + 4096])
            with torch.autocast('cuda', dtype=torch.float16): P = net(X, T(Zs[j:j + 4096]), T(Ps[j:j + 4096]), T(Hs[j:j + 4096]), T(Cs[j:j + 4096]))
            e.append((1 - torch.nn.functional.cosine_similarity(P.float(), X.float(), dim=-1)).cpu().numpy())
    e = np.concatenate(e); Hn = np.stack(Hs); S = np.zeros((3, nr, NC)); N = np.zeros((3, nr, NC))
    for j, (r0, c0, si) in enumerate(meta):
        m = Hn[j, MG:MG + RR, MG:MG + RC]; S[si, r0:r0 + RR, c0:c0 + RC] += m * e[j, MG:MG + RR, MG:MG + RC]; N[si, r0:r0 + RR, c0:c0 + RC] += m
    with np.errstate(invalid='ignore'): return S / N


def load_nets(out):
    import torch, mdino as M0, mdino2 as M2
    dev = 'cuda'; pks, fold = M0.folds(out); bins = np.linspace(np.log(20), np.log(900), 25); nets = []
    for k in range(3):
        ck = torch.load(os.path.join(out, f'm2_model{k}.pt'), map_location=dev, weights_only=False); n = M2.build().to(dev); n.load_state_dict(ck['sd']); n.eval()
        tr = [p for p in pks if M0.GROUP(M0.rec(p)) in fold and fold[M0.GROUP(M0.rec(p))] != k]; S = M0.load_set(out, tr); rng = np.random.default_rng(k)
        cand = [(a, b) for a in range(len(S)) for b in range(len(S[a][4])) if S[a][2][b].sum() >= 8]; sel = [cand[j] for j in rng.choice(len(cand), min(200, len(cand)), replace=False)]
        E = [(full_errors(n, S[a][1][b], S[a][3], torch, dev), np.digitize(np.log(S[a][3]), bins), S[a][2][b]) for a, b in sel]
        mu = np.zeros((26, 3, NC)); sd = np.ones((26, 3, NC))
        for bb in range(26):
            for si in range(3):
                v = np.concatenate([e[si][cl & (bi == bb)] for e, bi, cl in E])
                if len(v) > 20: mu[bb, si] = np.nanmean(v, 0); sd[bb, si] = np.nanstd(v, 0) + 1e-3
        q95 = np.full((26, NC), np.nan); q99 = np.full((26, NC), np.nan); C = []
        for e, bi, cl in E:
            Zc = np.nanmean([(e[si] - mu[bi, si]) / sd[bi, si] for si in range(3)], 0); C.append((Zc[cl], bi[cl]))
        cz = np.concatenate([c for c, b in C]); cb = np.concatenate([b for c, b in C])
        for bb in range(26):
            v = cz[cb == bb]
            if len(v) > 20: q95[bb] = np.nanquantile(v, 0.95, 0); q99[bb] = np.nanquantile(v, 0.99, 0)
        for q in (q95, q99):                                                        # bins without enough clear track: the nearest filled bin
            ok = np.nonzero(np.isfinite(q[:, 0]))[0]
            for bb in range(26): q[bb] = q[ok[np.argmin(np.abs(ok - bb))]]
        nets.append((n, mu, sd, q95, q99)); print('fold', k, 'stats', flush=True)
    return nets, fold, bins


def sample_map(nets, use, F, zr, bins):
    import torch
    bi = np.digitize(np.log(zr), bins); Zc, L95, L99 = [], [], []
    for k in use:
        n, mu, sd, q95, q99 = nets[k]; e = full_errors(n, F, zr, torch, 'cuda')
        Zc.append(np.nanmean([(e[si] - mu[bi, si]) / sd[bi, si] for si in range(3)], 0)); L95.append(q95[bi]); L99.append(q99[bi])
    return np.mean(Zc, 0).astype(np.float32), np.mean(L95, 0).astype(np.float32), np.mean(L99, 0).astype(np.float32)


def cmd_prev(out, fj, offsets=(2, 4, 1, 3)):
    """the same maps in the pictures BEFORE each sample's (causal): picture i-k, the echo's place carried by the odometer (z + odo_i - odo_i-k)"""
    import torch, mdino as M0
    nets, fold, bins = load_nets(out); J = json.load(open(fj, encoding='utf-8')); S = J['samples']; cache = {}; t0 = time.time()
    for k in offsets:
        maps = {}
        for j, d in enumerate(S):
            if d.get('mdino2') is None: continue
            pn = d['pk'].split('~')[0]
            if pn not in cache:
                p = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8')); cache[pn] = (np.load(os.path.join(out, pn + '.npz')), {f['i']: f['odo'] for f in p['frames']})
            z, odo = cache[pn]; ip = d['i'] - k
            if ip not in odo or ip not in set(z['i'].tolist()): continue
            b = int(np.nonzero(z['i'] == ip)[0][0]); gk = M0.GROUP(M0.rec(pn)); use = [fold[gk]] if gk in fold else [0, 1, 2]
            Zm, l95, l99 = sample_map(nets, use, z['F'][b], z['zr'], bins); maps[f'{j}_z'] = Zm; maps[f'{j}_l95'] = l95; maps[f'{j}_l99'] = l99; maps[f'{j}_zr'] = z['zr'].astype(np.float32)
            maps[f'{j}_zecho'] = np.float32(d['z'] + odo[d['i']] - odo[ip])
        np.savez_compressed(os.path.join(out, f'cc_prev{k}.npz'), **maps); print('offset', k, len(maps) // 5, f'{time.time() - t0:.0f}s', flush=True)


def cmd_maps(out, fj):
    import torch, mdino as M0
    nets, fold, bins = load_nets(out); dev = 'cuda'
    J = json.load(open(fj, encoding='utf-8')); S = J['samples']; maps = {}; cache = {}; t0 = time.time()
    for j, d in enumerate(S):
        if d.get('mdino2') is None: continue
        pn = d['pk'].split('~')[0]
        if pn not in cache: cache[pn] = np.load(os.path.join(out, pn + '.npz'))
        z = cache[pn]; b = int(np.nonzero(z['i'] == d['i'])[0][0]); gk = M0.GROUP(M0.rec(pn)); use = [fold[gk]] if gk in fold else [0, 1, 2]; zr = z['zr']; bi = np.digitize(np.log(zr), bins)
        Zc, L95, L99 = [], [], []
        for k in use:
            n, mu, sd, q95, q99 = nets[k]; e = full_errors(n, z['F'][b], zr, torch, dev)
            Zc.append(np.nanmean([(e[si] - mu[bi, si]) / sd[bi, si] for si in range(3)], 0)); L95.append(q95[bi]); L99.append(q99[bi])
        maps[f'{j}_z'] = np.mean(Zc, 0).astype(np.float32); maps[f'{j}_l95'] = np.mean(L95, 0).astype(np.float32); maps[f'{j}_l99'] = np.mean(L99, 0).astype(np.float32); maps[f'{j}_zr'] = zr.astype(np.float32)
        if j % 100 == 0: print(j, f'{time.time() - t0:.0f}s', flush=True)
    np.savez_compressed(os.path.join(out, 'cc_maps.npz'), **maps); print('done')


# ------------------------------------------------------------------------- CPU part
def comps(hot):
    """8-connected components of a bool map -> list of index arrays"""
    lab = np.zeros(hot.shape, int); out = []; H, W = hot.shape
    for r in range(H):
        for c in range(W):
            if hot[r, c] and not lab[r, c]:
                k = len(out) + 1; st = [(r, c)]; lab[r, c] = k; cells = []
                while st:
                    y, x = st.pop(); cells.append((y, x))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = y + dy, x + dx
                            if 0 <= yy < H and 0 <= xx < W and hot[yy, xx] and not lab[yy, xx]: lab[yy, xx] = k; st.append((yy, xx))
                out.append(np.array(cells))
    return out


CC_COLS = tuple(int(c) for c in os.environ.get('CC_COLS', '0,14').split(','))      # columns kept for the components (default: the whole strip)
TAG = os.environ.get('CC_TAG', '')


def features(Z, L, zr, rows, zecho):
    keep = np.zeros(Z.shape[1], bool); keep[CC_COLS[0]:CC_COLS[1] + 1] = True
    hot = (np.nan_to_num(Z, nan=-9) > L) & keep[None, :]; C = [c for c in comps(hot) if np.isin(c[:, 0], rows).any()]
    if not C: return dict(area=0, height=0, width=0, peak=0, prom=0, promm=0, mean=0, inrail=0, ncomp=0), None
    ex = lambda c: float(np.sum(Z[c[:, 0], c[:, 1]] - L[c[:, 0], c[:, 1]]))
    c = max(C, key=ex); sc = (1 / 3.0) * zecho / zr[c[:, 0]]; v = Z[c[:, 0], c[:, 1]]
    rs = np.unique(c[:, 0]); h = float(sum((1 / 3.0) * zecho / zr[r] for r in rs))
    w = float(max(len(np.unique(c[c[:, 0] == r, 1])) * (1 / 3.0) * zecho / zr[r] for r in rs))
    return dict(area=float(np.sum(sc ** 2)), height=h, width=w, peak=float(v.max()), prom=ex(c), promm=float(np.sum((v - L[c[:, 0], c[:, 1]]) * sc ** 2)), mean=float(v.mean()), inrail=float(np.mean((c[:, 1] >= 5) & (c[:, 1] <= 9))), ncomp=len(C)), c


def logreg(X, y, lam=1.0, it=3000, lr=0.1):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Xs = (X - mu) / sd; w = np.zeros(X.shape[1]); b = 0.0; wpos = 0.5 / max(y.mean(), 1e-3); wneg = 0.5 / max(1 - y.mean(), 1e-3); sw = np.where(y == 1, wpos, wneg)
    for _ in range(it):
        p = 1 / (1 + np.exp(-(Xs @ w + b))); g = sw * (p - y); w -= lr * (Xs.T @ g / len(y) + lam * w / len(y)); b -= lr * g.mean()
    return lambda Q: 1 / (1 + np.exp(-(((Q - mu) / sd) @ w + b))), w


def cmd_fit(out, md, png):
    from fardet_report import auc, tpr5, f
    J = json.load(open(os.path.join(out, 'mdino2.json'), encoding='utf-8')); S0 = J['samples']; maps = np.load(os.path.join(out, 'cc_maps.npz'))
    S = []; tb = []
    for j, d in enumerate(S0):
        if f'{j}_z' not in maps.files: continue
        d['_j'] = j; Z = maps[f'{j}_z']; zr = maps[f'{j}_zr']; r0, r1 = d['mdino2_rows']; rows = np.arange(r0, r1 + 1)
        for lv in ('l95', 'l99'):
            t0 = time.perf_counter(); ft, c = features(Z, maps[f'{j}_{lv}'], zr, rows, d['z']); tb.append(time.perf_counter() - t0); d[lv] = ft; d[lv + '_cells'] = None if c is None else c.tolist()
        d['rec'] = d['pk'][2:].split('_')[0] if d['pk'] != 'ride' else 'ride'; S.append(d)
    isth = lambda d: d['kind'] in ('human', 'nonhuman'); isneg = lambda d: d['kind'] in ('empty', 'empty switch', 'ghost')
    T = [d for d in S if isth(d) or isneg(d)]; wts = {}
    for lv in ('l95', 'l99'):
        X = np.array([[np.log1p(max(d[lv][k], 0)) for k in FEATS] for d in T]); y = np.array([1.0 if isth(d) else 0.0 for d in T]); R = np.array([d['rec'] for d in T])
        Xa = np.array([[np.log1p(max(d[lv][k], 0)) for k in FEATS] for d in S])
        i2 = [FEATS.index(k) for k in TWO]
        for d, xa in zip(S, Xa): d[f'{lv}_lr'] = None; d[f'{lv}_single'] = None; d[f'{lv}_two'] = None; d[f'{lv}_prom'] = float(xa[FEATS.index('prom')]); d[f'{lv}_promm'] = float(xa[FEATS.index('promm')])
        for r in sorted(set(R)):
            if r in LORO: fitm = np.isin(R, sorted(LORO - {r}))
            elif r in HELD: fitm = np.isin(R, sorted(LORO))
            else: continue
            pr2, w2 = logreg(X[fitm][:, i2], y[fitm])
            pr, w = logreg(X[fitm], y[fitm]); best = max(range(len(FEATS)), key=lambda k: auc(X[fitm & (y == 1), k], X[fitm & (y == 0), k]) or 0)
            for i, d in enumerate(S):
                if d['rec'] == r: d[f'{lv}_two'] = float(pr2(Xa[i:i + 1][:, i2])[0]); d[f'{lv}_lr'] = float(pr(Xa[i:i + 1])[0]); d[f'{lv}_single'] = float(Xa[i, best]); d[f'{lv}_single_feat'] = FEATS[best]
            if r == 'rg02a':                                                          # the all-LORO fit (used for every HELD recording) = the model for the solution
                wts[lv] = dict(zip(FEATS, np.round(w, 2).tolist())); wts[lv + '_single'] = FEATS[best]
                mu2, sd2 = X[fitm][:, i2].mean(0), X[fitm][:, i2].std(0) + 1e-9; emp_fit = fitm & np.array([d['kind'] == 'empty' for d in T])
                sfit = pr2(X[emp_fit][:, i2]); pm_fit = X[emp_fit][:, FEATS.index('promm')]
                wts[lv + '_two'] = dict(features='log1p(area m^2), log1p(summed excess m^2-weighted)', mean=np.round(mu2, 4).tolist(), std=np.round(sd2, 4).tolist(),
                                        coef_standardised=np.round(w2, 3).tolist(), thr_p_at_5pct_fpr_empty=round(float(np.quantile(sfit, 0.95)), 4),
                                        thr_summed_error_at_5pct_fpr_empty=round(float(np.expm1(np.quantile(pm_fit, 0.95))), 4), n_fit=int(fitm.sum()), n_pos=int(y[fitm].sum()))
                wts[lv + '_two']['intercept'] = round(float(np.log(pr2(mu2[None])[0] / (1 - pr2(mu2[None])[0]))), 3)
    S = [d for d in S if d['l95_lr'] is not None]
    # ---- 3-feature model (size m^2, summed excess m^2-weighted, log-range) = main; + interaction variant; per-picture fit, LORO / HELD as above
    DATA = os.environ.get('HARNESS_DATA', os.path.expanduser('~/harness_dino/data')); camc = {}
    def cam(pk):
        pn = pk.split('~')[0]
        if pn not in camc: g = json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8'))['geometry']; camc[pn] = g['F_FOOT'] / g['F_PX']
        return camc[pn]
    f3 = lambda ft, z: [np.log1p(ft['area']), np.log1p(max(ft['promm'], 0)), np.log(z)]
    f4 = lambda ft, z: f3(ft, z) + [np.log1p(max(ft['promm'], 0)) * np.log(z)]
    PREV = {}
    for k in (1, 2, 3, 4):
        fp = os.path.join(out, f'cc_prev{k}.npz')
        if os.path.exists(fp): PREV[k] = np.load(fp)
    for d in S:                                                                    # per-picture features in the earlier pictures (odometer-carried echo place)
        d['_prev'] = {}
        for k, P in PREV.items():
            j = d['_j']
            if f'{j}_z' not in P.files: continue
            ze = float(P[f'{j}_zecho']); zr = P[f'{j}_zr']; c = cam(d['pk']); rows = np.nonzero((zr >= ze / (1 + 0.33 / c)) & (zr <= ze / max(1 - 1.33 / c, 0.05)))[0]
            if len(rows) == 0: rows = np.array([int(np.argmin(np.abs(zr - ze)))])
            d['_prev'][k] = {lv: (features(P[f'{j}_z'], P[f'{j}_{lv}'], zr, rows, ze)[0], ze) for lv in ('l95', 'l99')}
    for d in S:                                                                    # summed error (m^2) averaged (log1p) over pictures i, i-2, i-4 (those available)
        v = [np.log1p(max(d['l99']['promm'], 0))] + [np.log1p(max(d['_prev'][k]['l99'][0]['promm'], 0)) for k in (2, 4) if k in d['_prev']]
        d['l99_promm_acc3'] = float(np.mean(v)); d['n_acc3'] = len(v)
    have = sorted(PREV); SETS = {1: [0]}
    if all(k in have for k in (1, 2)): SETS[3] = [0, 1, 2]
    elif all(k in have for k in (2, 4)): SETS[3] = [0, 2, 4]
    if all(k in have for k in (1, 2, 3, 4)): SETS[5] = [0, 1, 2, 3, 4]
    acc_note = f"accumulation sets (picture offsets): {SETS}; offsets available: {have}"
    lg = lambda p: float(np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))))
    T2 = [d for d in S if isth(d) or isneg(d)]
    for lv in ('l95', 'l99'):
        y = np.array([1.0 if isth(d) else 0.0 for d in T2]); R = np.array([d['rec'] for d in T2])
        for name, fx in (('three', f3), ('four', f4)):
            X = np.array([fx(d[lv], d['z']) for d in T2])
            for r in sorted(set(R)):
                fitm = np.isin(R, sorted(LORO - {r})) if r in LORO else np.isin(R, sorted(LORO))
                pr, w = logreg(X[fitm], y[fitm])
                for d in S:
                    if d['rec'] != r: continue
                    d[f'{lv}_{name}'] = lg(pr(np.array([fx(d[lv], d['z'])]))[0])
                    if name == 'three':
                        lo = {0: d[f'{lv}_{name}']}
                        for k, v in d['_prev'].items(): lo[k] = lg(pr(np.array([fx(v[lv][0], v[lv][1])]))[0])
                        for N, ks in SETS.items(): d[f'{lv}_acc{N}'] = float(np.mean([lo[k] for k in ks if k in lo]))
                if r == 'rg02a':
                    mu_, sd_ = X[fitm].mean(0), X[fitm].std(0) + 1e-9; e_ = fitm & np.array([d['kind'] == 'empty' for d in T2]); p0 = pr(mu_[None])[0]
                    wts[f'{lv}_{name}'] = dict(features=['log1p(area m^2)', 'log1p(summed excess, m^2-weighted)', 'log(range m)'] + (['log1p(summed) x log(range)'] if name == 'four' else []),
                                               mean=np.round(mu_, 4).tolist(), std=np.round(sd_, 4).tolist(), coef_standardised=np.round(w, 3).tolist(), intercept=round(lg(p0), 3),
                                               thr_logit_at_5pct_fpr_empty=round(float(np.quantile([lg(q) for q in pr(X[e_])], 0.95)), 3), n_fit=int(fitm.sum()), n_pos=int(y[fitm].sum()))
    M0_ = None
    M = ['l95_three', 'l95_acc3', 'l95_acc5', 'l95_four', 'l95_two', 'l95_promm', 'l95_prom', 'l95_lr', 'l99_three', 'l99_acc5', 'l99_two', 'l99_promm', 'mdino2', 'dtxt', 'knn', 'm2f', 'owl', 'hole']
    NAME = dict(l95_three='q95: logistic area + summed error + log-range, 1 picture (main)', l95_acc3='q95: same, mean logit over 3 pictures', l95_acc5='q95: same, mean logit over 5 pictures', l95_four='q95: 3 features + summed x log-range', l99_three='q99: logistic 3 features, 1 picture', l99_acc5='q99: 3 features, mean logit 5 pictures', l99_acc3='q99: 3 features, mean logit over pictures i, i-2, i-4', l95_two='q95: logistic on area + summed error', l95_promm='q95: summed excess error, m^2-weighted', l95_prom='q95: summed excess error, patches', l99_two='q99: logistic on area + summed error', l99_promm='q99: summed excess, m^2-weighted', l99_prom='q99: summed excess, patches', l95_lr='q95: logistic on all 9 features', l95_single='CC level q95, single feature', l99_lr='CC level q99, logistic (new)', l99_single='CC level q99, single feature',
                mdino2='mdino2 top-2 score (before)', dtxt='dino.txt prompts', knn='DINOv3 k-NN (LORO store)', m2f='Mapillary thing px', owl='OWLv2 detector', hole='rail hole (Mapillary rail)')
    if TAG: M = ['l99_promm', 'l99_two', 'l99_three', 'l99_acc3', 'mdino2', 'dtxt', 'knn', 'm2f', 'owl', 'hole']
    M = [m for m in M if all(d.get(m) is not None for d in S)]
    BANDS = ['0-150', '150-300', '300-500', '500-700']; G = {'humans': lambda d: d['kind'] == 'human', 'non-humans': lambda d: d['kind'] == 'nonhuman', 'switch': lambda d: d.get('atsw')}
    emp = lambda d: d['kind'] == 'empty'; esw = lambda d: d['kind'] == 'empty switch'; res = {}
    blob_ms = round(1e3 * float(np.median(tb)), 2)
    L = [f'Columns {CC_COLS}; blob step (threshold + components + features, pure Python, one echo) median {blob_ms} ms on the CPU server. Samples: {len(S)} (mdino2 set minus recordings that are neither LORO nor HELD).', '', '| group | method | ' + ' | '.join(BANDS) + ' |', '|---|---|' + '---|' * 4]
    for g, sel in G.items():
        for m in M:
            cells = []
            for b in range(4):
                P = [d[m] for d in S if sel(d) and d['band'] == b]
                if g == 'switch': N = [d[m] for d in S if esw(d) and d['band'] == b]; E = N
                else: N = [d[m] for d in S if isneg(d) and d['band'] == b]; E = [d[m] for d in S if emp(d) and d['band'] == b]
                a, t = auc(P, N), tpr5(P, E); res[(g, m, b)] = a; cells.append(f'{f(a)} / {f(t)}')
            bold = m in ('l95_three', 'l95_acc5', 'l95_acc3'); L.append(f"| {g} | {'**' if bold else ''}{NAME[m]}{'**' if bold else ''} | " + ' | '.join(cells) + ' |')
        cnt = []
        for b in range(4):
            P = [d for d in S if sel(d) and d['band'] == b]; cnt.append(f"{len(set(d['thing'] for d in P))} th / {len(P)}")
        L.append(f'| {g} | *positives* | ' + ' | '.join(cnt) + ' |')
    L += ['', 'Logistic weights (standardised log1p features; the fit on all LORO recordings, used for HELD):', '']
    for lv in ('l95', 'l99'): L.append(f"* {lv} all 9: " + ', '.join(f'{k} {v:+.2f}' for k, v in wts[lv].items()) + f"; best single feature: {wts[lv + '_single']}")
    L += ['', acc_note, '', 'Final 3-feature models (fit on all LORO recordings, single pictures; the one for the solution):', '']
    for lv in ('l95', 'l99'):
        for nm in ('three', 'four'): L.append(f"* {lv} {nm}: `{json.dumps(wts[lv + '_' + nm])}`")
    L += ['', 'Final 2-feature model (fit on all LORO recordings; the one for the solution):', '']
    for lv in ('l95', 'l99'): L.append(f"* {lv}: `{json.dumps(wts[lv + '_two'])}`")
    L += ['', 'Single-feature choice per left-out recording (q95): ' + ', '.join(sorted({f"{d['rec']}:{d.get('l95_single_feat')}" for d in S}))]
    L += ['', 'Feature means (q95) by kind:', '', '| kind | n | ' + ' | '.join(FEATS) + ' |', '|---|---|' + '---|' * len(FEATS)]
    for k in ('human', 'nonhuman', 'empty', 'empty switch', 'ghost'):
        D = [d for d in S if d['kind'] == k]; L.append(f'| {k} | {len(D)} | ' + ' | '.join(f"{np.mean([d['l95'][q] for d in D]):.2f}" for q in FEATS) + ' |')
    open(md, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump(dict(res={f'{a}|{b}|{c}': v for (a, b, c), v in res.items()}, weights=wts), open(os.path.join(out, f'cc_auc{TAG}.json'), 'w', encoding='utf-8'))
    json.dump([{k: v for k, v in d.items() if not k.endswith('_cells') and k != '_prev'} for d in S], open(os.path.join(out, f'cc_samples{TAG}.json'), 'w', encoding='utf-8'))
    if TAG: return
    # figure
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(18, 11)); x = np.arange(4)
    col = dict(l95_three='#d62728', l95_acc3='#ff7f50', l95_acc5='#800000', l95_four='#e9967a', l99_three='#c71585', l99_acc5='#4b0082', l95_two='#f4a460', l95_promm='#e377c2', l95_prom='#f7b6d2', l99_two='#8b0000', l99_promm='#c49c94', l99_prom='#dbdb8d', l95_lr='#bcbd22', l95_single='#f08080', mdino2='#ff9896', dtxt='#1f77b4', knn='#9467bd', m2f='#2ca02c', owl='#ff7f0e', hole='#7f7f7f')
    for k, g in enumerate(G):
        ax = fig.add_subplot(2, 3, k + 1)
        for m in M:
            ax.plot(x, [res[(g, m, b)] if res[(g, m, b)] is not None else np.nan for b in range(4)], marker='o', color=col[m], lw=3 if m in ('l95_three', 'l95_acc5') else (2 if m == 'l95_promm' else 1.0), ls='--' if m.startswith('l99') or m in ('mdino2', 'l95_lr', 'l95_four', 'l95_two', 'l95_prom') else '-', label=NAME[m])
        ax.axhline(0.5, color='k', ls=':', lw=0.8); ax.set_xticks(x); ax.set_xticklabels(BANDS); ax.set_ylim(0, 1.02); ax.set_title(g); ax.set_ylabel('AUC')
        if k == 0: ax.legend(fontsize=7, loc='lower left')
    picks = []
    for lab, sel in [('person', lambda d: d['kind'] == 'human'), ('non-human', lambda d: d['kind'] == 'nonhuman'), ('object at switch', lambda d: d.get('atsw')), ('empty switch', esw), ('plain track', emp)]:
        C = sorted([d for d in S if sel(d) and d['band'] == 1] or [d for d in S if sel(d)], key=lambda d: d['z'])
        if C: picks.append((lab, C[len(C) // 2]))
    th = {}
    for i, (lab, d) in enumerate(picks):
        pn = d['pk'].split('~')[0]
        if pn not in th: th[pn] = np.load(os.path.join(out, pn + '.npz'))
        z = th[pn]; b = int(np.nonzero(z['i'] == d['i'])[0][0]); Tm = z['thumbs'][b][..., ::-1]; Z = maps[f"{d['_j']}_z"]; r0, r1 = d['mdino2_rows']
        ax = fig.add_subplot(2, 10, 11 + 2 * i); ax.imshow(Tm, extent=(-0.5, NC - 0.5, Z.shape[0] - 0.5, -0.5), aspect='auto'); ax.axhspan(r0 - 0.5, r1 + 0.5, color='yellow', alpha=0.2); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f"{lab}\n{d['thing']} {d['z']:.0f} m", fontsize=8)
        ax = fig.add_subplot(2, 10, 12 + 2 * i); ax.imshow(Z, cmap='magma', vmin=-1, vmax=6, aspect='auto'); ax.set_xticks([]); ax.set_yticks([])
        ax.axhline(r0 - 0.5, color='cyan', lw=0.8); ax.axhline(r1 + 0.5, color='cyan', lw=0.8); ax.axvline(4.5, color='w', lw=0.4); ax.axvline(9.5, color='w', lw=0.4)
        c = d['l95_cells']
        if c is not None: c = np.array(c); ax.scatter(c[:, 1], c[:, 0], s=14, facecolors='none', edgecolors='lime', lw=0.9)
        ft = d['l95']; ax.set_title(f"A {ft['area']:.1f} m2 h {ft['height']:.1f} w {ft['width']:.1f}\nsum {ft['promm']:.1f} pk {ft['peak']:.1f} in {ft['inrail']:.2f} logit {d['l95_three']:+.1f}", fontsize=7)
    fig.suptitle('components of the normalised reconstruction-error map (q95 level; green = most prominent component touching the echo rows, cyan) -> logistic, LORO / HELD', fontsize=11)
    fig.savefig(png, dpi=90, bbox_inches='tight'); print('ok')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'maps': cmd_maps(sys.argv[2], sys.argv[3])
    elif c == 'fit': cmd_fit(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == 'prev': cmd_prev(sys.argv[2], sys.argv[3])
