"""mdino_final (14 Dec): the shipped masked-ROI switch scorer (for v42). Settings = mdino2 (ROI 4 x 5, 2-patch ring, 4-layer d192, blocks 1..10
patches, 2500 steps x 256 windows, AdamW 3e-4), trained ONCE on the clear track of ALL external DEV groups (rg05 rg60 rgs29 rg11 rg12 rg13 rg14
rg46 rg48 rg54 rg55 rg57); never HELD, never the ride. Decision constants fixed from the study (o_mdino_cc.md) before any test:
  5 ROI columns, ONE hidden block 2x3 slid over the ROI, error normalised per (range bin, column) by clear-track mean / spread, q99 level per
  (range bin, column) of that normalised error on clear track, in-rails component touching the echo's foot rows, summed excess error weighted
  by ground area (m^2), log1p, mean over pictures i, i-2, i-4; threshold = the equal-error point of objects-at-switch vs empty-switch samples
  of ALL LORO recordings, each scored out-of-sample by its fold model with the same 2x3 pipeline (the HELD recordings and the ride unused).
    python mdino_final.py OUT FJSON DEST.npz       Never reads evaluate.py."""
import json, os, sys, time

import numpy as np

os.environ['CC_COLS'] = '5,9'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch, mdino as M0, mdino2 as M2, mdino_cc as C

NC, RR, RC, MG, WR, WC = C.NC, C.RR, C.RC, C.MG, C.WR, C.WC; C0 = 5 - MG; BINS = np.linspace(np.log(20), np.log(900), 25); H, W = 2, 3
LORO = {'rg11', 'rg12', 'rg13', 'rg14', 'rg46', 'rg48', 'rg54', 'rg55', 'rg57a'}


def raw_err(net, F, zr, dev='cuda'):
    """(nr, 5) mean 1-cos of the ROI-column patches over every ROI placement x 2x3 block placement that hid them"""
    nr = F.shape[0]; R, Hm = [], []
    for r0 in range(0, nr - RR + 1):
        for y in range(RR - H + 1):
            for x in range(RC - W + 1):
                m = np.zeros((WR, WC), bool); m[MG + y:MG + y + H, MG + x:MG + x + W] = True; R.append(r0); Hm.append(m)
    R = np.array(R); Hm = np.stack(Hm); rows = R[:, None] + np.arange(-MG, RR + MG)[None]; pad = (rows < 0) | (rows >= nr)
    T = lambda q: torch.from_numpy(q).to(dev)
    Fg = T(F); X = Fg[T(np.clip(rows, 0, nr - 1))][:, :, C0:C0 + WC]; Z = T(zr.astype(np.float32))[T(np.clip(rows, 0, nr - 1))]; xc = torch.arange(C0, C0 + WC, device=dev)[None].expand(len(R), WC)
    with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16): P = net(X, Z, T(pad), T(Hm), xc)
    e = (1 - torch.nn.functional.cosine_similarity(P.float(), X.float(), dim=-1)).cpu().numpy()
    S = np.zeros((nr, RC)); N = np.zeros((nr, RC)); m = Hm[:, MG:MG + RR, MG:MG + RC]
    for j in range(len(R)): S[R[j]:R[j] + RR] += m[j] * e[j, MG:MG + RR, MG:MG + RC]; N[R[j]:R[j] + RR] += m[j]
    return S / np.maximum(N, 1)


def stats(net, S, sel):
    E = [(raw_err(net, S[a][1][b], S[a][3]), np.digitize(np.log(S[a][3]), BINS), S[a][2][b]) for a, b in sel]
    mu = np.zeros((26, RC)); sd = np.ones((26, RC))
    for bb in range(26):
        v = np.concatenate([e[cl & (bi == bb)] for e, bi, cl in E])
        if len(v) > 20: mu[bb] = v.mean(0); sd[bb] = v.std(0) + 1e-3
    q = np.full((26, RC), np.nan); zz = np.concatenate([((e - mu[bi]) / sd[bi])[cl] for e, bi, cl in E]); bz = np.concatenate([bi[cl] for e, bi, cl in E])
    for bb in range(26):
        v = zz[bz == bb]
        if len(v) > 20: q[bb] = np.quantile(v, 0.99, 0)
    ok = np.nonzero(np.isfinite(q[:, 0]))[0]
    for bb in range(26): q[bb] = q[ok[np.argmin(np.abs(ok - bb))]]
    return mu, sd, q


def score(net, mu, sd, q, F, zr, ze, cam):
    bi = np.digitize(np.log(zr), BINS); Z = np.full((len(zr), NC), np.nan); Z[:, 5:10] = (raw_err(net, F, zr) - mu[bi]) / sd[bi]; L = np.full((len(zr), NC), np.inf); L[:, 5:10] = q[bi]
    rows = np.nonzero((zr >= ze / (1 + 0.33 / cam)) & (zr <= ze / max(1 - 1.33 / cam, 0.05)))[0]
    if len(rows) == 0: rows = np.array([int(np.argmin(np.abs(zr - ze)))])
    return float(np.log1p(max(C.features(Z, L, zr, rows, ze)[0]['promm'], 0)))


def train(S, steps=2500, B=256, seed=7, dev='cuda'):
    Wn = []
    for a, (pn, F, CL, Z, I) in enumerate(S):
        for b in range(len(I)):
            for r0 in range(MG, F.shape[1] - RR - MG + 1):
                if CL[b, r0 - MG:r0 + RR + MG].all(): Wn.append((a, b, r0))
    rng = np.random.default_rng(seed); Wn = np.array(Wn); torch.manual_seed(seed); net = M2.build().to(dev)
    opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=0.05); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-4, total_steps=steps, pct_start=0.05); t0 = time.time()
    for it in range(steps):
        rows = Wn[rng.integers(0, len(Wn), B)]; X = np.stack([M2.window(S[a][1][b], S[a][3], r0)[0] for a, b, r0 in rows]); Z = np.stack([S[a][3][r0 - MG:r0 + RR + MG] for a, b, r0 in rows]).astype(np.float32)
        hid = np.zeros((B, WR, WC), bool)
        for j in range(B):
            h, w = M2.SHAPES[rng.integers(len(M2.SHAPES))]; y = rng.integers(0, RR - h + 1); x = rng.integers(0, RC - w + 1); hid[j, MG + y:MG + y + h, MG + x:MG + x + w] = True
        T = lambda q: torch.from_numpy(q).to(dev); X, Z, hid = T(X), T(Z), T(hid)
        with torch.autocast('cuda', dtype=torch.float16): P = net(X, Z, torch.zeros(B, WR, dtype=torch.bool, device=dev), hid)
        loss = (1 - torch.nn.functional.cosine_similarity(P.float()[hid], X.float()[hid], dim=-1)).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sch.step()
        if it % 500 == 0 or it == steps - 1: print('final', it, round(float(loss), 4), f'{time.time() - t0:.0f}s', flush=True)
    return net.eval(), len(Wn)


if __name__ == '__main__':
    out, fj, dest = sys.argv[1:4]; pks, fold = M0.folds(out); dev = 'cuda'
    dv = [p for p in pks if M0.GROUP(M0.rec(p)) in fold]; S = M0.load_set(out, dv); net, nwin = train(S)
    rng = np.random.default_rng(11); cand = [(a, b) for a in range(len(S)) for b in range(len(S[a][4])) if S[a][2][b].sum() >= 8]
    sel = [cand[j] for j in rng.choice(len(cand), 400, replace=False)]; mu, sd, q = stats(net, S, sel); print('final stats', flush=True)
    # out-of-sample LORO scores with the same pipeline (fold models, 2x3 only) -> EER threshold on ALL LORO recordings
    J = json.load(open(fj, encoding='utf-8')); X, Y = [], []; geo = {}; pk = {}
    for k in range(3):
        ck = torch.load(os.path.join(out, f'm2_model{k}.pt'), map_location=dev, weights_only=False); n = M2.build().to(dev); n.load_state_dict(ck['sd']); n.eval()
        tr = [p for p in pks if M0.GROUP(M0.rec(p)) in fold and fold[M0.GROUP(M0.rec(p))] != k]; Sk = M0.load_set(out, tr); r2 = np.random.default_rng(20 + k)
        ck_ = [(a, b) for a in range(len(Sk)) for b in range(len(Sk[a][4])) if Sk[a][2][b].sum() >= 8]; muk, sdk, qk = stats(n, Sk, [ck_[j] for j in r2.choice(len(ck_), 200, replace=False)])
        for d in J['samples']:
            pn = d['pk'].split('~')[0]; r = M0.rec(pn)
            if d.get('mdino2') is None or r not in LORO or fold.get(M0.GROUP(r)) != k or not (d.get('atsw') or d['kind'] == 'empty switch'): continue
            if pn not in pk:
                pk[pn] = np.load(os.path.join(out, pn + '.npz')); p = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8')); geo[pn] = (p['geometry']['F_FOOT'] / p['geometry']['F_PX'], {f['i']: f['odo'] for f in p['frames']})
            z = pk[pn]; cam, odo = geo[pn]; v = []
            for kk in (0, 2, 4):
                ip = d['i'] - kk
                if ip in odo and ip in set(z['i'].tolist()): b = int(np.nonzero(z['i'] == ip)[0][0]); v.append(score(n, muk, sdk, qk, z['F'][b], z['zr'], d['z'] + odo[d['i']] - odo[ip], cam))
            X.append(float(np.mean(v))); Y.append(1 if d.get('atsw') else 0)
        print('fold', k, len(X), flush=True)
    X, Y = np.array(X), np.array(Y); th = np.unique(X); err = [abs(np.mean(X[Y == 1] < t) - np.mean(X[Y == 0] >= t)) for t in th]; thr = float(th[int(np.argmin(err))])
    print('threshold', thr, 'TPR', np.mean(X[Y == 1] >= thr), 'TNR', np.mean(X[Y == 0] < thr), 'n', int(Y.sum()), int((1 - Y).sum()), flush=True)
    sdict = {k: v.detach().cpu().half().numpy() for k, v in net.state_dict().items()}
    np.savez_compressed(dest, **{'w__' + k: v for k, v in sdict.items()}, bins=BINS.astype(np.float32), mu=mu.astype(np.float32), sd=sd.astype(np.float32), q99=q.astype(np.float32),
                        threshold=np.float32(thr), consts=np.array(json.dumps(dict(cols=[5, 9], roi=[RR, RC], ring=MG, block=[H, W], level='q99', score='log1p summed excess m^2, mean over pictures i, i-2, i-4',
                        rows='0.33 m below .. 1.33 m above the foot', d=192, layers=4, heads=4, train_groups=sorted(fold), n_train_windows=nwin, eer_on='all LORO recordings, out-of-sample fold models',
                        eer_n_obj=int(Y.sum()), eer_n_empty=int((1 - Y).sum())))))
    print('saved', dest, os.path.getsize(dest))
