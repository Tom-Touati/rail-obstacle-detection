"""mdino2 (14 Dec): LOCAL-ONLY masked DINOv3 reconstruction inside the rail ROI (the user's second design; run before the attentive variant).
Uses mdino.py's strips / features / folds / clear-track rows (out/x_*.npz).
  ROI       between our two rails at the query position: the 5 middle strip columns (lateral -0.67 .. +0.67 m; rails at +-0.72 m) x 4 patch rows
            (4 x 1/3 m of local picture height: a thing's foot plus ~1.3 m above it).
  context   a fixed window around the ROI: 2 patches on every side (0.67 m: both rails, sleeper ends, the ballast shoulder) -> 8 rows x 9
            columns = 72 tokens, the same at every query; rows outside the strip are padded (masked keys).
  tokens    LayerNorm+Linear(384->192) of the unit DINOv3 patch feature + Linear(sinusoidal(log range of the row, lateral metres)); hidden
            ROI patches get a learned mask token (+ their position). 4 transformer encoder layers (d 192, 4 heads), Linear back to 384.
  masking   each sample hides one rectangle inside the ROI, shape drawn uniformly from all h x w (h <= 4, w <= 5) with 1 <= h w <= 10
            (1 patch .. 0.5 of the ROI), at a random place. Loss 1 - cosine on the hidden patches.
  training  windows whose 8 rows are all clear track (mdino.py: outside every labelled thing's footprint; switches are normal), 3
            recording-grouped folds, HELD recordings never trained on; fixed 2500 steps x 256 windows, AdamW 3e-4 (no search).
  test      sizes 1x1 (1 patch), 2x3 (0.3 of the ROI), 2x5 (0.5), each slid with stride 1 over every ROI placement (ROI rows r0..r0+3 for
            every r0): per patch and size, the mean error over the placements that hid it; normalised per (range bin, column, size) by the
            fold's clear-track errors on its training strips; combined = mean of the three sizes' normalised errors (no size is preferred:
            small blocks test fine texture, large ones a thing bigger than a patch whose own neighbours would otherwise explain it).
  echo      score = mean of the 2 largest combined errors over the ROI columns in the rows from 0.33 m below to 1.33 m above the foot.
    python mdino2.py train OUT ; python mdino2.py score OUT FARDET_JSON
Never reads evaluate.py."""
import json, math, os, sys, time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mdino as M0

NC = M0.NC; RR, RC = 4, 5; MG = 2; WR, WC = RR + 2 * MG, RC + 2 * MG; C0 = (NC - WC) // 2              # window cols C0..C0+8, ROI cols 5..9
SHAPES = [(h, w) for h in range(1, RR + 1) for w in range(1, RC + 1) if h * w <= 10]
TEST = [(1, 1), (2, 3), (2, 5)]


def build(D=384, d=192):
    import torch, torch.nn as nn

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.inp = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, d)); s.pos = nn.Linear(32, d); s.mtok = nn.Parameter(torch.randn(d) * 0.02)
            s.roi = nn.Parameter(torch.randn(2, d) * 0.02)
            s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, 4, 2 * d, 0.0, batch_first=True, norm_first=True, activation='gelu'), 4)
            s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, D))

        def forward(s, X, Z, pad, hid, xc=None):
            """X (B, WR, WC, D) features, Z (B, WR) row ranges, pad (B, WR) rows outside the strip, hid (B, WR, WC) hidden patches -> (B, WR, WC, D)"""
            B = X.shape[0]; dev = X.device
            xl = ((torch.arange(C0, C0 + WC, device=dev) - (NC - 1) / 2) / 3.0)[None, None].expand(B, WR, WC) if xc is None else ((xc.float() - (NC - 1) / 2) / 3.0)[:, None, :].expand(B, WR, WC)
            pos = s.pos(M0.pe(Z[:, :, None].expand(B, WR, WC), xl))
            T = torch.where(hid[..., None], s.mtok.expand(B, WR, WC, -1), s.inp(X.float())) + pos
            inroi = torch.zeros(WR, WC, dtype=torch.long, device=dev); inroi[MG:MG + RR, MG:MG + RC] = 1; T = T + s.roi[inroi]
            kp = (pad[:, :, None].expand(B, WR, WC) if pad.dim() == 2 else pad).reshape(B, -1)
            return s.out(s.enc(T.reshape(B, WR * WC, -1), src_key_padding_mask=kp)).reshape(B, WR, WC, -1)
    return Net()


def window(F, zr, r0):
    """ROI rows r0..r0+3 -> window rows r0-2..r0+5 (padded), cols C0..C0+8"""
    nr = F.shape[0]; rows = np.arange(r0 - MG, r0 + RR + MG); ok = (rows >= 0) & (rows < nr); rc = np.clip(rows, 0, nr - 1)
    return F[rc][:, C0:C0 + WC], zr[rc].astype(np.float32), ~ok


def cmd_train(out, steps=2500, B=256):
    import torch
    dev = 'cuda'; pks, fold = M0.folds(out); log = {}
    for k in range(3):
        tr = [p for p in pks if M0.GROUP(M0.rec(p)) in fold and fold[M0.GROUP(M0.rec(p))] != k]; S = M0.load_set(out, tr)
        W = []                                                                           # (set, strip, r0) with the whole window inside the strip and clear
        for a, (pn, F, CL, Z, I) in enumerate(S):
            nr = F.shape[1]
            for b in range(len(I)):
                for r0 in range(MG, nr - RR - MG + 1):
                    if CL[b, r0 - MG:r0 + RR + MG].all(): W.append((a, b, r0))
        rng = np.random.default_rng(k); W = np.array(W); rng.shuffle(W); nv = len(W) // 20; va, trn = W[:nv], W[nv:]
        torch.manual_seed(k); net = build().to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=0.05)
        sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-4, total_steps=steps, pct_start=0.05); hist = []; t0 = time.time()

        def batch(rows, r):
            X = np.stack([window(S[a][1][b], S[a][3], r0)[0] for a, b, r0 in rows]); Z = np.stack([S[a][3][r0 - MG:r0 + RR + MG] for a, b, r0 in rows]).astype(np.float32)
            hid = np.zeros((len(rows), WR, WC), bool)
            for j in range(len(rows)):
                h, w = SHAPES[r.integers(len(SHAPES))]; y = r.integers(0, RR - h + 1); x = r.integers(0, RC - w + 1); hid[j, MG + y:MG + y + h, MG + x:MG + x + w] = True
            T = lambda q: torch.from_numpy(q).to(dev)
            return T(X), T(Z), T(np.zeros((len(rows), WR), bool)), T(hid)

        def lossf(X, Z, pad, hid):
            with torch.autocast('cuda', dtype=torch.float16): P = net(X, Z, pad, hid)
            return (1 - torch.nn.functional.cosine_similarity(P.float()[hid], X.float()[hid], dim=-1)).mean()
        for it in range(steps):
            loss = lossf(*batch(trn[rng.integers(0, len(trn), B)], rng)); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sch.step()
            if it % 500 == 0 or it == steps - 1:
                net.eval(); vr = np.random.default_rng(7)
                with torch.no_grad(): vl = float(np.mean([float(lossf(*batch(va[j:j + B], vr))) for j in range(0, min(len(va), 20 * B), B)]))
                net.train(); hist.append((it, round(float(loss), 4), round(vl, 4))); print('fold', k, hist[-1], f'{time.time() - t0:.0f}s', flush=True)
        net.eval()
        # normalisation: clear-track per-patch errors on 400 training strips, per (range bin, ROI column, size)
        bins = np.linspace(np.log(20), np.log(900), 25); acc = {}
        sel = sorted({(int(a), int(b)) for a, b, _ in trn[:4000]})[:400]
        for a, b in sel:
            E = strip_errors(net, S[a][1][b], S[a][3], torch, dev); bi = np.digitize(np.log(S[a][3]), bins); cl = S[a][2][b]
            for si in range(len(TEST)):
                for r in np.nonzero(cl & np.isfinite(E[si][:, 0]))[0]: acc.setdefault((bi[r], si), []).append(E[si][r])
        mu = np.zeros((26, len(TEST), RC)); sd = np.ones((26, len(TEST), RC))
        for (bb, si), v in acc.items():
            if len(v) > 20: v = np.array(v); mu[bb, si] = v.mean(0); sd[bb, si] = v.std(0) + 1e-3
        torch.save(dict(sd=net.state_dict(), mu=mu, sdv=sd, bins=bins, hist=hist), os.path.join(out, f'm2_model{k}.pt'))
        log[k] = dict(train_groups=sorted(g for g in fold if fold[g] != k), test_groups=sorted(g for g in fold if fold[g] == k), n_train_windows=len(trn), hist=hist)
    json.dump(log, open(os.path.join(out, 'm2_train_log.json'), 'w', encoding='utf-8'), indent=1)


def strip_errors(net, F, zr, torch, dev):
    """per size: (nr, RC) mean error of the strip's ROI-column patches over every (ROI placement r0, block placement) that hid them (NaN = never)"""
    nr = F.shape[0]; Xs, Zs, Ps, Hs, meta = [], [], [], [], []
    for r0 in range(0, nr - RR + 1):
        X, Z, pad = window(F, zr, r0)
        for si, (h, w) in enumerate(TEST):
            for y in range(RR - h + 1):
                for x in range(RC - w + 1):
                    hid = np.zeros((WR, WC), bool); hid[MG + y:MG + y + h, MG + x:MG + x + w] = True; Xs.append(X); Zs.append(Z); Ps.append(pad); Hs.append(hid); meta.append((r0, si))
    T = lambda q: torch.from_numpy(np.stack(q)).to(dev)
    with torch.no_grad():
        X = T(Xs); H = T(Hs)
        with torch.autocast('cuda', dtype=torch.float16): P = net(X, T(Zs), T(Ps), H)
        e = (1 - torch.nn.functional.cosine_similarity(P.float(), X.float(), dim=-1)).cpu().numpy()
    Hn = np.stack(Hs); S = np.zeros((len(TEST), nr, RC)); N = np.zeros((len(TEST), nr, RC))
    for j, (r0, si) in enumerate(meta):
        m = Hn[j, MG:MG + RR, MG:MG + RC]; S[si, r0:r0 + RR] += m * e[j, MG:MG + RR, MG:MG + RC]; N[si, r0:r0 + RR] += m
    with np.errstate(invalid='ignore'): return S / N


def cmd_score(out, fj):
    import torch
    dev = 'cuda'; pks, fold = M0.folds(out); J = json.load(open(fj, encoding='utf-8')); S = J['samples']; nets = []
    for k in range(3):
        ck = torch.load(os.path.join(out, f'm2_model{k}.pt'), map_location=dev, weights_only=False); n = build().to(dev); n.load_state_dict(ck['sd']); n.eval(); nets.append((n, ck))
    cache, geo, maps = {}, {}, {}
    for j, d in enumerate(S):
        pn = d['pk'].split('~')[0]
        if pn not in cache:
            fp = os.path.join(out, pn + '.npz'); cache[pn] = np.load(fp) if os.path.exists(fp) else None
            geo[pn] = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8'))['geometry']
        z = cache[pn]
        if z is None or d['i'] not in set(z['i'].tolist()): d['mdino2'] = None; continue
        b = int(np.nonzero(z['i'] == d['i'])[0][0]); gk = M0.GROUP(M0.rec(pn)); use = [fold[gk]] if gk in fold else [0, 1, 2]; zr = z['zr']
        Zs = []
        for k in use:
            n, ck = nets[k]; E = strip_errors(n, z['F'][b], zr, torch, dev); bi = np.digitize(np.log(zr), ck['bins'])
            Zs.append(np.stack([(E[si] - ck['mu'][bi, si]) / ck['sdv'][bi, si] for si in range(len(TEST))]))
        Zm = np.mean(Zs, 0); comb = np.nanmean(Zm, 0); cam = geo[pn]['F_FOOT'] / geo[pn]['F_PX']
        zl, zh = d['z'] / (1 + 0.33 / cam), d['z'] / max(1 - 1.33 / cam, 0.05); rows = np.nonzero((zr >= zl) & (zr <= zh))[0]
        if len(rows) == 0: rows = np.array([int(np.argmin(np.abs(zr - d['z'])))])
        top2 = lambda A: float(np.sort(A[np.isfinite(A)])[-2:].mean())
        d['mdino2'] = top2(comb[rows].ravel()); d['mdino2_rows'] = [int(rows.min()), int(rows.max())]
        for si, (h, w) in enumerate(TEST): d[f'mdino2_{h}x{w}'] = top2(Zm[si][rows].ravel())
        maps[str(j)] = comb.astype(np.float16)
        if j % 100 == 0: print(j, flush=True)
    # latency per picture (batch 1 picture, T4): strip + rail centre line + DINOv3 features + all ROI placements x 3 sizes, one fold model
    feats = M0.load_dino(dev); pn = 'x_rg11_A'; p = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8')); gg = M0.geometry(p['geometry']); zr = M0.row_z(p['geometry'], gg)
    def one(f, part):
        st = M0.frame_strip(p, f, gg); Fq = feats([st]).cpu().numpy().reshape(gg[2], NC, -1)
        if part: strip_errors(nets[0][0], Fq, zr, torch, dev)
    lat = {}
    for part in (0, 1):
        for f in p['frames'][:3]: one(f, part)
        torch.cuda.synchronize(); t0 = time.perf_counter()
        for f in p['frames'][10:40]: one(f, part)
        torch.cuda.synchronize(); lat['total' if part else 'strip+features'] = round(1e3 * (time.perf_counter() - t0) / 30, 1)
    J['latency_ms']['mdino2'] = lat; J['latency_ms']['gpu'] = torch.cuda.get_device_name(0)
    json.dump(J, open(os.path.join(out, 'mdino2.json'), 'w', encoding='utf-8')); np.savez_compressed(os.path.join(out, 'maps2.npz'), **maps); print('latency', lat); print('done')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'train': cmd_train(sys.argv[2])
    elif c == 'score': cmd_score(sys.argv[2], sys.argv[3])
