"""mdino (14 Dec): a learned masked-patch DINOv3 anomaly detector on the straightened track strip, scored on fardet's held-out samples.
Design (the user's, patch version):
  strip     dino16.py / rect8.py geometry: our track straight up the middle, +-2.5 m, 48 px per metre, locally isotropic, rows log-spaced in
            range (one patch row = 16 / (cam 48) of the range, ~14 %); the centre line from the frame's stored rail mask (region.centre_line).
  features  DINOv3 ViT-S/16 (frozen), unit patch tokens (nr x 15 x 384), fp16.
  position  each patch: sinusoidal embedding of log(range of its row centre) and of its lateral metres from the track centre.
  model     reconstruct ONE patch's feature at a query position from (a) K=8 learned attentive-pooling queries (conditioned on the query's
            position) over all the strip's patches except the query patch and (b) the 5x5 ring of neighbours (the query patch excluded), both
            read by a 2-layer cross-attention decoder whose query is the query position's embedding. Loss 1 - cosine.
  training  clear track only: query patches whose range is outside every labelled thing's footprint (its foot - WIDE to the range its top
            projects onto + WIDE); switches are normal track. External x_ packages, recording-grouped 3 folds; the HELD recordings
            (rg02a rg37 rg15 rgs34 rg43 rg47) and the ride are never trained on. Fixed hyperparameters (no search): 1500 steps, AdamW 3e-4.
  score     per-patch error normalised by the fold's clear-track error mean / spread per (row, column) on its training strips; the echo's
            score = mean of the 2 largest normalised errors in the rows from 0.33 m below to 1.33 m above the foot x columns within +-1.5 m
            (far things are 1-2 patches: top-2 rather than a mean over the region).
    python mdino.py feats OUT ; python mdino.py train OUT ; python mdino.py score OUT FARDET_JSON
Never reads evaluate.py."""
import glob, json, math, os, sys, time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: import region as RG                                                  # variants/region.py (copied next to this file on the server)
except ImportError: from variants import region as RG

DATA = os.environ.get('HARNESS_DATA', os.path.expanduser('~/harness_dino/data'))
V3 = os.path.expanduser('~/harness_dino/dinov3_vits16')
P, RES, S_MIN, HALF_M = 16, 48.0, 6.0, 2.5
NC = int(2 * HALF_M * RES) // P                                           # 15 columns of 1/3 m
HELD = {'rg02a', 'rg37', 'rg15', 'rgs34', 'rg43', 'rg47'}
GROUP = lambda r: 'rg05' if r.startswith('rg05') else ('rg57' if r.startswith('rg57') else r)
WIDE = lambda z: max(15.0, 0.10 * z)
RING = 2                                                                  # 5x5 neighbourhood minus the centre


def rec(pn): return pn[2:].split('_')[0]


def geometry(g):
    vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; cam = FF / F; v0 = 717.0; smax = F * (v0 - vh) / FF; nr = int(cam * RES * np.log(smax / S_MIN)) // P
    i = np.arange(nr * P)[::-1]; v = vh + (v0 - vh) * np.exp(-i / (cam * RES)); return v, F * (v - vh) / FF, nr


def strip(im, uc, g, geo):
    v, s, nr = geo; u = np.interp(v, np.arange(len(uc)), uc); x = (np.arange(NC * P) - NC * P / 2 + 0.5) / RES
    mx = (u[:, None] + x[None, :] * s[:, None]).astype(np.float32); my = np.repeat(v[:, None], NC * P, 1).astype(np.float32)
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def row_z(g, geo):
    v, s, nr = geo; return g['F_FOOT'] / np.maximum(v[np.arange(nr) * P + P // 2] - g['V_H'], 1e-3)


def busy(p, f):
    """[(z_lo, z_hi)] footprints of labelled things in this frame (foot - WIDE .. range the top projects to + WIDE)"""
    g = p['geometry']; cam = g['F_FOOT'] / g['F_PX']; out = []; i = str(f['i'])
    for o in p.get('objects', []):
        z = o['z'].get(i) if 'z' in o else o['s'] - f['odo']
        if z is None or z <= 0: continue
        h = float(o.get('h', 2.0)) + 0.3; out.append((z - WIDE(z), z / max(1 - h / cam, 0.05) + WIDE(z)))
    for z in f.get('people', []):
        z = float(z) if not isinstance(z, dict) else float(z.get('z', 0))
        if z > 0: out.append((z - WIDE(z), z / max(1 - 2.1 / cam, 0.05) + WIDE(z)))
    return out


def load_dino(dev):
    import torch
    from transformers import AutoModel
    m = AutoModel.from_pretrained(V3).to(dev).eval().half()
    mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)
    def feats(sts):
        x = torch.from_numpy(np.ascontiguousarray(np.stack(sts)[..., ::-1])).to(dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - mean) / std
        with torch.no_grad(): h = m(pixel_values=x.half()).last_hidden_state[:, 5:].float()
        return torch.nn.functional.normalize(h, dim=-1).half()
    return feats


def frame_strip(p, f, geo):
    img = cv2.imread(f['img']); rail = cv2.imread(f['rail'], cv2.IMREAD_GRAYSCALE)
    if img is None or rail is None: return None
    if rail.shape != img.shape[:2]: rail = cv2.resize(rail, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
    g = p['geometry']; uc = RG.centre_line(rail >= 128, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']); ok = np.isfinite(uc)
    if ok.sum() < 20: return None
    idx = np.arange(len(uc)); uc = np.interp(idx, idx[ok], uc[ok]).astype(np.float32); return strip(img, uc, g, geo)


def cmd_feats(out):
    """strips + features of every frame of every x_ package (plain, not ~g / ~n), clear-track query mask per patch row"""
    import torch
    dev = 'cuda'; feats = load_dino(dev); os.makedirs(out, exist_ok=True)
    pks = sorted(os.path.basename(q)[:-5] for q in glob.glob(os.path.join(DATA, 'packages', 'x_*.json')) if not any(t in q for t in ('_ins', '_radar', '~')))
    for pn in pks:
        fp = os.path.join(out, pn + '.npz')
        if os.path.exists(fp): continue
        p = json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8')); g = p['geometry']; geo = geometry(g); zr = row_z(g, geo)
        F, I, CL, ST = [], [], [], []; t0 = time.time()
        for f in p['frames']:
            st = frame_strip(p, f, geo)
            if st is None: continue
            B = busy(p, f); clear = np.array([not any(a <= z <= b for a, b in B) for z in zr]); I.append(f['i']); CL.append(clear); ST.append(st)
        for j in range(0, len(ST), 16): F.append(feats(ST[j:j + 16]).cpu().numpy())
        if not ST: continue
        F = np.concatenate(F).reshape(len(ST), geo[2], NC, -1)
        np.savez(fp, F=F, i=np.array(I), clear=np.stack(CL), zr=zr, thumbs=np.stack([cv2.resize(s, (NC * 8, geo[2] * 8)) for s in ST]))
        print(pn, len(I), 'strips', F.shape, f'{time.time() - t0:.0f}s', flush=True)


# ---------------------------------------------------------------- model
def pe(z, x, dim=16):
    """sinusoidal embedding of log-range (z m) and lateral metres x -> (..., 2 dim)"""
    import torch
    fr = torch.exp(torch.linspace(0, math.log(64), dim // 2, device=z.device))
    a = torch.log(z.clamp(min=1.0))[..., None] * fr * 0.5; b = x[..., None] * fr * 0.6
    return torch.cat([a.sin(), a.cos(), b.sin(), b.cos()], -1)


def build(D=384, d=192, K=8):
    import torch, torch.nn as nn

    class Rec(nn.Module):
        def __init__(s):
            super().__init__()
            s.inp = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, d)); s.pos = nn.Linear(32, d); s.qpos = nn.Sequential(nn.Linear(32, d), nn.GELU(), nn.Linear(d, d))
            s.pq = nn.Parameter(torch.randn(K, d) * 0.02); s.pool = nn.MultiheadAttention(d, 4, batch_first=True)
            s.rel = nn.Parameter(torch.randn((2 * RING + 1) ** 2, d) * 0.02); s.kind = nn.Parameter(torch.randn(2, d) * 0.02)
            s.dec = nn.ModuleList([nn.ModuleDict(dict(ca=nn.MultiheadAttention(d, 4, batch_first=True), n1=nn.LayerNorm(d), n2=nn.LayerNorm(d),
                                                      mlp=nn.Sequential(nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d)))) for _ in range(2)])
            s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, D))

        def forward(s, Fs, valid, zr, qr, qc):
            """Fs (B, nr, NC, D) unit features; valid (B, nr) rows that exist; zr (B, nr) row ranges; qr, qc (B, M) query rows / cols -> (B, M, D)"""
            B, nr, nc, _ = Fs.shape; M = qr.shape[1]; dev = Fs.device
            xl = ((torch.arange(nc, device=dev) - (nc - 1) / 2) / 3.0)
            T = s.inp(Fs.float()) + s.pos(pe(zr[:, :, None].expand(B, nr, nc), xl[None, None].expand(B, nr, nc)))     # (B, nr, nc, d)
            Tf = T.reshape(B, nr * nc, -1)
            qz = torch.gather(zr, 1, qr); qx = xl[qc]; Q = s.qpos(pe(qz, qx))                                   # (B, M, d)
            # (a) attentive pooling over all patches except the query patch, K learned queries conditioned on the query position
            pq = (s.pq[None, None] + Q[:, :, None]).reshape(B * M, -1, Q.shape[-1])
            kv = Tf[:, None].expand(B, M, nr * nc, -1).reshape(B * M, nr * nc, -1)
            mask = (~valid[:, :, None].expand(B, nr, nc)).reshape(B, 1, nr * nc).expand(B, M, nr * nc).clone()
            mask.scatter_(2, (qr * nc + qc)[..., None], True); mask = mask.reshape(B * M, nr * nc)
            G, _ = s.pool(pq, kv, kv, key_padding_mask=mask)                                                    # (B M, K, d)
            # (b) the 5x5 ring around the query patch, centre excluded
            dr, dc = torch.meshgrid(torch.arange(-RING, RING + 1, device=dev), torch.arange(-RING, RING + 1, device=dev), indexing='ij'); dr, dc = dr.flatten(), dc.flatten()
            rr, cc = qr[..., None] + dr, qc[..., None] + dc; ok = (rr >= 0) & (rr < nr) & (cc >= 0) & (cc < nc) & ~((dr == 0) & (dc == 0))
            ok = ok & torch.gather(valid, 1, rr.clamp(0, nr - 1).reshape(B, -1)).reshape(B, M, -1)
            L = torch.gather(Tf, 1, (rr.clamp(0, nr - 1) * nc + cc.clamp(0, nc - 1)).reshape(B, -1)[..., None].expand(-1, -1, Tf.shape[-1])).reshape(B, M, -1, Tf.shape[-1]) + s.rel
            ctx = torch.cat([G + s.kind[0], L.reshape(B * M, -1, Tf.shape[-1]) + s.kind[1]], 1)
            cm = torch.cat([torch.zeros(B * M, G.shape[1], dtype=torch.bool, device=dev), (~ok).reshape(B * M, -1)], 1)
            h = Q.reshape(B * M, 1, -1)
            for blk in s.dec:
                a, _ = blk['ca'](blk['n1'](h), ctx, ctx, key_padding_mask=cm); h = h + a; h = h + blk['mlp'](blk['n2'](h))
            return s.out(h).reshape(B, M, -1)
    return Rec()


def load_set(out, names):
    S = []
    for pn in names:
        fp = os.path.join(out, pn + '.npz')
        if os.path.exists(fp): z = np.load(fp); S.append((pn, z['F'], z['clear'], z['zr'], z['i']))
    return S


def folds(out):
    pks = sorted(os.path.basename(q)[:-4] for q in glob.glob(os.path.join(out, 'x_*.npz')))
    groups = sorted({GROUP(rec(p)) for p in pks if rec(p) not in HELD and GROUP(rec(p)) not in {GROUP(h) for h in HELD}})
    fold = {gname: k % 3 for k, gname in enumerate(groups)}; return pks, fold


def batchify(S, idx, rng, M, clear_only, torch, dev):
    nrm = max(S[a][1].shape[1] for a, b in idx); B = len(idx); D = S[0][1].shape[-1]
    Fs = np.zeros((B, nrm, NC, D), np.float16); valid = np.zeros((B, nrm), bool); zr = np.ones((B, nrm), np.float32); qr = np.zeros((B, M), np.int64); qc = np.zeros((B, M), np.int64)
    for j, (a, b) in enumerate(idx):
        F, CL, Z = S[a][1], S[a][2], S[a][3]; nr = F.shape[1]; Fs[j, :nr] = F[b]; valid[j, :nr] = True; zr[j, :nr] = Z
        rows = np.nonzero(CL[b])[0] if clear_only else np.arange(nr)
        if len(rows) == 0: rows = np.arange(nr)
        qr[j] = rng.choice(rows, M); qc[j] = rng.integers(0, NC, M)
    T = lambda x: torch.from_numpy(x).to(dev)
    return T(Fs), T(valid), T(zr), T(qr), T(qc)


def cmd_train(out, steps=1500, M=32, B=48):
    import torch
    dev = 'cuda'; pks, fold = folds(out); log = {}
    for k in range(3):
        tr = [p for p in pks if GROUP(rec(p)) in fold and fold[GROUP(rec(p))] != k]; S = load_set(out, tr)
        idx = [(a, b) for a in range(len(S)) for b in range(len(S[a][4])) if S[a][2][b].any()]
        rng = np.random.default_rng(k); rng.shuffle(idx); nv = max(len(idx) // 10, 8); va, trn = idx[:nv], idx[nv:]
        torch.manual_seed(k); net = build().to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=0.05)
        sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-4, total_steps=steps, pct_start=0.05); t0 = time.time(); hist = []
        for it in range(steps):
            sel = [trn[j] for j in rng.integers(0, len(trn), B)]; Fs, valid, zr, qr, qc = batchify(S, sel, rng, M, True, torch, dev)
            with torch.autocast('cuda', dtype=torch.float16):
                pr = net(Fs, valid, zr, qr, qc)
            tgt = Fs[torch.arange(len(sel), device=dev)[:, None], qr, qc].float(); loss = (1 - torch.nn.functional.cosine_similarity(pr.float(), tgt, dim=-1)).mean()
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sch.step()
            if it % 250 == 0 or it == steps - 1:
                net.eval(); vr = np.random.default_rng(99); vl = []
                with torch.no_grad():
                    for j in range(0, len(va), B):
                        Fs, valid, zr, qr, qc = batchify(S, va[j:j + B], vr, M, True, torch, dev)
                        with torch.autocast('cuda', dtype=torch.float16): pr = net(Fs, valid, zr, qr, qc)
                        tgt = Fs[torch.arange(Fs.shape[0], device=dev)[:, None], qr, qc].float(); vl.append(float((1 - torch.nn.functional.cosine_similarity(pr.float(), tgt, dim=-1)).mean()))
                net.train(); hist.append((it, round(float(loss), 4), round(float(np.mean(vl)), 4))); print('fold', k, hist[-1], f'{time.time() - t0:.0f}s', flush=True)
        net.eval()
        # clear-track error statistics per (row-range bin, column) on the training strips (for normalisation)
        E, Zs = full_errors(net, S, [i for i in trn[:600]], torch, dev)
        bins = np.linspace(np.log(20), np.log(900), 25); mu = np.zeros((26, NC)); sd = np.ones((26, NC))
        allE = np.concatenate([e[cl] for e, cl, z in E]); allB = np.concatenate([np.digitize(np.log(z[cl]), bins) for e, cl, z in E])
        for bb in range(26):
            m_ = allB == bb
            if m_.sum() > 20: mu[bb] = allE[m_].mean(0); sd[bb] = allE[m_].std(0) + 1e-3
        torch.save(dict(sd=net.state_dict(), mu=mu, sdv=sd, bins=bins, groups=sorted(g for g in fold if fold[g] != k), hist=hist), os.path.join(out, f'model{k}.pt'))
        log[k] = dict(train_groups=sorted(g for g in fold if fold[g] != k), test_groups=sorted(g for g in fold if fold[g] == k), n_train_strips=len(trn), hist=hist)
    json.dump(log, open(os.path.join(out, 'train_log.json'), 'w', encoding='utf-8'), indent=1)


def full_errors(net, S, idx, torch, dev):
    """1 - cosine at every patch of each strip (all patches queried) -> [(err (nr, NC), clear rows (nr,), zr)]"""
    out = []
    with torch.no_grad():
        for a, b in idx:
            F = S[a][1][b]; nr = F.shape[0]; Fs = torch.from_numpy(F[None]).to(dev); valid = torch.ones(1, nr, dtype=torch.bool, device=dev); zr = torch.from_numpy(S[a][3][None].astype(np.float32)).to(dev)
            rr, cc = np.meshgrid(np.arange(nr), np.arange(NC), indexing='ij'); qr = torch.from_numpy(rr.reshape(1, -1)).to(dev); qc = torch.from_numpy(cc.reshape(1, -1)).to(dev)
            with torch.autocast('cuda', dtype=torch.float16): pr = net(Fs, valid, zr, qr, qc)
            e = 1 - torch.nn.functional.cosine_similarity(pr.float(), Fs[0].reshape(1, -1, F.shape[-1]).float(), dim=-1)
            out.append((e.reshape(nr, NC).cpu().numpy(), S[a][2][b], S[a][3]))
    return out, None


def cmd_score(out, fj):
    import torch
    dev = 'cuda'; pks, fold = folds(out); J = json.load(open(fj, encoding='utf-8')); S = J['samples']
    nets = []
    for k in range(3):
        ck = torch.load(os.path.join(out, f'model{k}.pt'), map_location=dev, weights_only=False); n = build().to(dev); n.load_state_dict(ck['sd']); n.eval(); nets.append((n, ck))
    cache = {}; maps = {}
    for j, d in enumerate(S):
        pn = d['pk'].split('~')[0]
        if pn not in cache:
            fp = os.path.join(out, pn + '.npz'); cache[pn] = np.load(fp) if os.path.exists(fp) else None
        z = cache[pn]
        if z is None or d['i'] not in set(z['i'].tolist()): d['mdino'] = None; continue
        b = int(np.nonzero(z['i'] == d['i'])[0][0]); r = rec(pn); gk = GROUP(r)
        use = [fold[gk]] if gk in fold else [0, 1, 2]                    # LORO-style: the fold that did not train on it; HELD: all 3 (none trained on it)
        Zn = []
        for k in use:
            n, ck = nets[k]; E, _ = full_errors(n, [(pn, z['F'], z['clear'], z['zr'], z['i'])], [(0, b)], torch, dev); e = E[0][0]
            bi = np.digitize(np.log(z['zr']), ck['bins']); Zn.append((e - ck['mu'][bi]) / ck['sdv'][bi])
        Zm = np.mean(Zn, 0); zr = z['zr']; cam = 1.0 / 0.4246                                       # cam only for the head-room rows (approx. F_FOOT / F_PX of the ride geometry)
        p = json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8')); g = p['geometry']; cam = g['F_FOOT'] / g['F_PX']
        zl, zh = d['z'] / (1 + 0.33 / cam), d['z'] / max(1 - 1.33 / cam, 0.05)
        rows = np.nonzero((zr >= zl) & (zr <= zh))[0]
        if len(rows) == 0: rows = np.array([int(np.argmin(np.abs(zr - d['z'])))])
        reg = Zm[rows][:, 3:12].ravel(); d['mdino'] = float(np.sort(reg)[-2:].mean()); d['mdino_rows'] = [int(rows.min()), int(rows.max())]; maps[str(j)] = Zm.astype(np.float16)
        if j % 100 == 0: print(j, flush=True)
    # latency per picture: strip + features + all-patch reconstruction (one fold model), batch 1, T4
    feats = load_dino(dev); pn = 'x_rg11_A'; p = json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8')); g = p['geometry']; geo = geometry(g); zz = np.load(os.path.join(out, pn + '.npz'))
    def one(f):
        st = frame_strip(p, f, geo); Fq = feats([st]).cpu().numpy().reshape(1, geo[2], NC, -1)
        full_errors(nets[0][0], [(pn, Fq, None, zz['zr'], None)], [(0, 0)], torch, dev)
    for f in p['frames'][:3]: one(f)
    torch.cuda.synchronize(); t0 = time.perf_counter()
    for f in p['frames'][10:40]: one(f)
    torch.cuda.synchronize(); lat = round(1e3 * (time.perf_counter() - t0) / 30, 1)
    st = frame_strip(p, p['frames'][10], geo); torch.cuda.synchronize(); t0 = time.perf_counter()
    for _ in range(30): Fq = feats([st]); torch.cuda.synchronize()
    lat_f = round(1e3 * (time.perf_counter() - t0) / 30, 1)
    J['latency_ms']['mdino'] = dict(per_picture_total=lat, dino_features_only=lat_f, note='strip remap + rail-centre line + DINOv3 strip features + all patches reconstructed, batch 1')
    json.dump(J, open(os.path.join(out, 'mdino.json'), 'w', encoding='utf-8')); np.savez_compressed(os.path.join(out, 'maps.npz'), **maps); print('latency', J['latency_ms']['mdino']); print('done')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'feats': cmd_feats(sys.argv[2])
    elif c == 'train': cmd_train(sys.argv[2])
    elif c == 'score': cmd_score(sys.argv[2], sys.argv[3])
