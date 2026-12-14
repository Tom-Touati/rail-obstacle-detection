"""mdino_norm (14 Dec): inputs for three normalisations of the in-rails summed error (mdino_cc, q99 level, components in the 5 ROI columns).
  B  'clear-track expectation vs range': per fold, 150 of its TRAINING strips; at every clear-track row taken as an echo range, the summed
     error (m^2-weighted) of the in-rails component -> (fold, range, score) for a smooth fit of mean / spread vs log-range (no test data).
  C  'rolling, causal, label-free': for every test package, every 2nd picture: the same score at every patch row of the strip (each row
     taken as an echo range) -> (picture i, t, row ranges, scores); the fit step keeps running median / MAD per range bin over the pictures of
     the last W s BEFORE the current one.
Maps: the ROI tile only (columns 5-9: the same values as mdino_cc's map there), 3 block sizes, built on the GPU with index tensors.
    python mdino_norm.py OUT FJSON        Never reads evaluate.py."""
import json, os, sys, time

import numpy as np

os.environ['CC_COLS'] = '5,9'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch, mdino as M0, mdino_cc as C

NC, RR, RC, MG, WR, WC = C.NC, C.RR, C.RC, C.MG, C.WR, C.WC; C0 = 5 - MG
_idx = {}


def roi_map(nets, use, F, zr, bins, dev='cuda'):
    """combined normalised error map (nr, 15) with NaN outside columns 5-9, and the q99 level map"""
    nr = F.shape[0]
    if nr not in _idx:
        R, H = [], []
        for r0 in range(0, nr - RR + 1):
            for (h, w) in C.TEST:
                for y in range(RR - h + 1):
                    for x in range(RC - w + 1):
                        m = np.zeros((WR, WC), bool); m[MG + y:MG + y + h, MG + x:MG + x + w] = True; R.append(r0); H.append(m)
        R = np.array(R); rows = R[:, None] + np.arange(-MG, RR + MG)[None]; pad = (rows < 0) | (rows >= nr)
        si = np.array([k for r0 in range(0, nr - RR + 1) for k, (h, w) in enumerate(C.TEST) for y in range(RR - h + 1) for x in range(RC - w + 1)])
        _idx[nr] = (torch.from_numpy(np.clip(rows, 0, nr - 1)).to(dev), torch.from_numpy(pad).to(dev), torch.from_numpy(np.stack(H)).to(dev), R, si, np.stack(H))
    rows, pad, hid, R, si, Hn = _idx[nr]
    Fg = torch.from_numpy(F).to(dev); X = Fg[rows][:, :, C0:C0 + WC]; Z = torch.from_numpy(zr.astype(np.float32)).to(dev)[rows]
    xc = torch.arange(C0, C0 + WC, device=dev)[None].expand(len(R), WC); bi = np.digitize(np.log(zr), bins); out = []; L = []
    for k in use:
        n, mu, sd, q95, q99 = nets[k]
        with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16): P = n(X, Z, pad, hid, xc)
        e = (1 - torch.nn.functional.cosine_similarity(P.float(), X.float(), dim=-1)).cpu().numpy()
        S = np.zeros((3, nr, RC)); N = np.zeros((3, nr, RC)); m = Hn[:, MG:MG + RR, MG:MG + RC]; ee = e[:, MG:MG + RR, MG:MG + RC] * m
        for j in range(len(R)): S[si[j], R[j]:R[j] + RR] += ee[j]; N[si[j], R[j]:R[j] + RR] += m[j]
        E = S / np.maximum(N, 1); Zc = np.full((nr, NC), np.nan)
        Zc[:, 5:10] = np.mean([(E[s] - mu[bi, s, 5:10]) / sd[bi, s, 5:10] for s in range(3)], 0); out.append(Zc); L.append(q99[bi])
    return np.mean(out, 0), np.mean(L, 0)


def rows_for(zr, ze, cam):
    r = np.nonzero((zr >= ze / (1 + 0.33 / cam)) & (zr <= ze / max(1 - 1.33 / cam, 0.05)))[0]
    return r if len(r) else np.array([int(np.argmin(np.abs(zr - ze)))])


def row_scores(Z, Lv, zr, cam, ok=None):
    """the in-rails summed error (m^2) with every patch row's range taken as an echo range"""
    out = np.full(len(zr), np.nan)
    for r in range(len(zr)):
        if ok is not None and not ok[r]: continue
        out[r] = C.features(Z, Lv, zr, rows_for(zr, zr[r], cam), float(zr[r]))[0]['promm']
    return out


if __name__ == '__main__':
    out, fj = sys.argv[1], sys.argv[2]; nets, fold, bins = C.load_nets(out); pks, _ = M0.folds(out); geo = {}
    def cam(pn):
        if pn not in geo: g = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8'))['geometry']; geo[pn] = g['F_FOOT'] / g['F_PX']
        return geo[pn]
    t0 = time.time(); B = []
    for k in range(3):                                                   # B: clear track of each fold's TRAINING strips
        tr = [p for p in pks if M0.GROUP(M0.rec(p)) in fold and fold[M0.GROUP(M0.rec(p))] != k]; S = M0.load_set(out, tr); rng = np.random.default_rng(100 + k)
        cand = [(a, b) for a in range(len(S)) for b in range(len(S[a][4])) if S[a][2][b].sum() >= 8]
        for a, b in [cand[j] for j in rng.choice(len(cand), min(150, len(cand)), replace=False)]:
            Z, Lv = roi_map(nets, [k], S[a][1][b], S[a][3], bins); sc = row_scores(Z, Lv, S[a][3], cam(S[a][0]), S[a][2][b])
            for z, s in zip(S[a][3], sc):
                if np.isfinite(s): B.append((k, float(z), float(s)))
        print('B fold', k, len(B), f'{time.time() - t0:.0f}s', flush=True)
    np.save(os.path.join(out, 'norm_B.npy'), np.array(B))
    J = json.load(open(fj, encoding='utf-8')); need = {}
    for d in J['samples']:
        if d.get('mdino2') is None: continue
        pn = d['pk'].split('~')[0]; need[pn] = max(need.get(pn, -1), d['i'])
    for pn, imax in sorted(need.items()):                               # C: every 2nd picture up to the last sample of the package
        z = np.load(os.path.join(out, pn + '.npz')); p = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8')); tt = {f['i']: f['t'] for f in p['frames']}
        gk = M0.GROUP(M0.rec(pn)); use = [fold[gk]] if gk in fold else [0, 1, 2]; I, T, SC = [], [], []
        for b, i in enumerate(z['i']):
            if i > imax or i % 2: continue
            Zm, Lv = roi_map(nets, use, z['F'][b], z['zr'], bins); I.append(int(i)); T.append(tt[int(i)]); SC.append(row_scores(Zm, Lv, z['zr'], cam(pn)))
        np.savez(os.path.join(out, f'norm_C_{pn}.npz'), i=np.array(I), t=np.array(T), zr=z['zr'], sc=np.array(SC)); print('C', pn, len(I), f'{time.time() - t0:.0f}s', flush=True)
    print('done')
