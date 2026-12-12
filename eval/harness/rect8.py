"""Step 8.10 (the user's direction): suppress what is expected of the rail, look only at what the rail's continuity and a memory of clear
track cannot explain. Study as a detector; no evaluate.py, no HELD, the ride only as a report.
  strip      our track warped so that it runs straight up the middle with a constant gauge and the same magnification along and across at
             every distance: lateral = metres from our band's centre (region.centre_line, carried through holes and merged switch parts),
             +-2.5 m (about one track width each side, so switch rails are in), R pixels per metre; a strip row i shows the picture row
             v = v_h + (v0 - v_h) exp(-i / (cam R)): locally isotropic, so a standing thing keeps its shape and far stretches are upsampled
             (at 8 px per metre by R / 8). From the bottom edge up to S_MIN px per metre.
  features   DINOv2 ViT-S/14 (facebook/dinov2-small, Apache-2.0, no training), fp16, one pass per strip; patch = 14 strip pixels = 14 / R m across
  continuity what the neighbours ALONG the track show: patches 2-8 patch rows before and beyond, at the same lateral position or shifted by up
             to 1 + rows / 3 columns (a diverging switch rail is followed along its own direction). a_cont = 1 - largest cosine to them.
  memory     a bank of clear strip patches INCLUDING switches, indexed by lateral column (+-1) and scale band (px per metre, steps of 60 %):
             (a) the other DEV recordings (leave one recording out; patches away from every labelled thing), at most BANK_N per cell;
             (b) the same recording's earlier pictures (causal, last 300 per cell). a_mem = 1 - largest cosine to the cell's bank.
  anomaly    min(a_cont, a_mem): what neither can explain. Also reported for each alone (MODE=cont | mem | both).
  region     connected patches above the level of their row band (what LEVEL = 99.5 % of the other recordings' clear patches stay under), at
             least 2 patches, not rail-like (a run one patch wide and more than 3 long is dropped), at the same place on the line (odometer +
             distance within max(3 m, 15 %)) in 2 of the previous 3 pictures. Its box gives the ellipse.
  on a thing the region's foot lies at the thing's distance within max(1.5 m, 15 %) (the labels are by eye and assume the track's centre).
    python rect8.py OUT_DIR PACKAGE...                 (GPU) -> OUT_DIR/rect8_R<R>_<package>.npz (features per picture), ms per picture
    python rect8.py OUT_DIR --table [OUT.jpg]          (GPU if present) -> the detector table, false regions per 100 pictures, the picture grid"""
import collections, glob, json, os, sys, time

import cv2
import numpy as np
import torch

import calib8_set as S8
from common import package, load, HERE
from variants import region as RG
from variants.naming import sbin

P = 14; RES = float(os.environ.get('R', '42')); S_MIN = 6.0; HALF_M = 2.5; BANK_N = 1500
LEVEL = float(os.environ.get('LEVEL', '0.995')); MODE = os.environ.get('MODE', 'both')
RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)
EXTRA = {'ride': [dict(name='motor_cover', cls='cover', s=1031.0)]}
NC = int(2 * HALF_M * RES) // P


def geometry(g):
    vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; cam = FF / F; v0 = 717.0; smax = F * (v0 - vh) / FF; nr = int(cam * RES * np.log(smax / S_MIN)) // P
    i = np.arange(nr * P)[::-1]; v = vh + (v0 - vh) * np.exp(-i / (cam * RES)); return v, F * (v - vh) / FF, nr        # strip row 0 = far; per strip row: picture row, px per metre


def strip(im, uc, g):
    v, s, nr = geometry(g); u = np.interp(v, np.arange(len(uc)), uc); x = (np.arange(NC * P) - NC * P / 2 + 0.5) / RES
    mx = (u[:, None] + x[None, :] * s[:, None]).astype(np.float32); my = np.repeat(v[:, None], NC * P, 1).astype(np.float32)
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def centre(m, g):
    uc = RG.centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']); ok = np.isfinite(uc)
    if ok.sum() < 20: return None
    idx = np.arange(len(uc)); return np.interp(idx, idx[ok], uc[ok])                      # carried through holes and merged parts; held constant beyond the ends


def things(pk, pn, f, g, T):
    """[(name, distance m)] of the labelled things of this picture; persons of the truth boxes as ('person', z)"""
    out = []; vh, FF = g['V_H'], g['F_FOOT']
    for o in list(pk['objects']) + EXTRA.get(pn, []):
        if o.get('frames') and not o['frames'][0] <= f['i'] <= o['frames'][1]: continue
        z = o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo']
        if z is not None and z > 3: out.append((o['name'], float(z)))
    for q in T.get(f.get('stem', ''), []):
        if q[3] - vh > 3: out.append(('person', float(FF / (q[3] - vh))))
    return out


def run(pn, od, T, D):
    pk = package(pn); g = pk.get('geometry') or RIDE_G; out = []; ms = []
    for f in pk['frames']:
        stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; m = S8.mask_of(stem)
        if m is None or not os.path.exists(f['img']): continue
        uc = centre(m, g)
        if uc is None: continue
        im = S8.read(f['img']); t0 = time.perf_counter(); st = strip(im, uc, g); Fq = D(st); D.t.cuda.synchronize(); ms.append(1e3 * (time.perf_counter() - t0))
        out.append(dict(i=f['i'], odo=f.get('odo', 0.0), F=Fq.cpu().numpy().astype(np.float16), things=things(pk, pn, dict(f, stem=stem), g, T)))
    np.savez_compressed(os.path.join(od, f'rect8_R{RES:.0f}_{pn}.npz'), frames=np.array(out, dtype=object), g=json.dumps(g)); print(pn, len(out), 'pictures; warp + model', f'{np.median(ms):.1f} ms median, {np.percentile(ms, 95):.1f} p95; strip {st.shape[1]} x {st.shape[0]}', flush=True)


def tol(z): return max(1.5, 0.15 * z)


def a_cont(Fq):
    nr, nc, _ = Fq.shape; A = np.ones((nr, nc), np.float32); S = np.einsum('ijd,kld->ijkl', Fq, Fq)          # all patch pairs of the strip
    for i in range(nr):
        for k in range(max(0, i - 8), min(nr, i + 9)):
            if abs(k - i) < 2: continue
            w = 1 + abs(k - i) // 3
            for j in range(nc): A[i, j] = min(A[i, j], 1 - S[i, j, k, max(0, j - w):j + w + 1].max())
    return A


def blobs(hot, A):
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot.astype(np.uint8), connectivity=8); out = []
    for k in range(1, n):
        j0, i0, w, h, area = st[k]
        if area < 2 or (w == 1 and h > 3): continue                                       # one patch wide and long along the track: rail-like
        out.append((i0, j0, i0 + h, j0 + w, float(A[lab == k].max())))
    return out


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    if sys.argv[2] != '--table':
        import bench_naming as B
        import dino8
        T = {e['stem']: [b['box'] for b in e['boxes']] for e in load(B.RGT)}; D = dino8.Dino()
        for pn in sys.argv[2:]: run(pn, od, T, D)
        sys.exit()
    SL = load(os.path.join(HERE, 'switch_labels.json')); Z = {os.path.basename(p).split('_', 2)[2][:-4]: np.load(p, allow_pickle=True) for p in sorted(glob.glob(os.path.join(od, f'rect8_R{RES:.0f}_*.npz')))}
    G = {pn: json.loads(str(z['g'])) for pn, z in Z.items()}; GEO = {pn: geometry(g) for pn, g in G.items()}; rnd = np.random.default_rng(0)
    zrow = lambda pn, i: G[pn]['F_PX'] / GEO[pn][1][min(len(GEO[pn][1]) - 1, i * P + P - 1)]          # distance of the foot of patch row i
    NB = 8; bandrow = {pn: np.array([int(np.clip(np.log(GEO[pn][1][min(len(GEO[pn][1]) - 1, i * P + P - 1)] / S_MIN) / np.log(1.6), 0, NB - 1)) for i in range(GEO[pn][2])]) for pn in Z}   # row band = scale (px per metre, steps of 60 %): the same in every recording
    # pass 1: continuity anomaly of every picture; clear patches (rows away from every thing) for the levels and the cross-recording bank
    AC, CL, BK = {}, {}, {}
    for pn, z in Z.items():
        nr = GEO[pn][2]; ac = []; cl = []; bk = collections.defaultdict(list)
        for fr in z['frames']:
            Fq = fr['F'].astype(np.float32); A = a_cont(Fq); ac.append(A); free = np.array([not any(abs(zrow(pn, i) - zt) <= 2 * tol(zt) for _, zt in fr['things']) for i in range(nr)]); cl.append(free)
            if rnd.random() < 0.25:
                for i in np.nonzero(free)[0]:
                    for j in range(NC): bk[int(bandrow[pn][i]), j].append(Fq[i, j])
        AC[pn], CL[pn], BK[pn] = ac, cl, bk
    found = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); false = collections.Counter(); tiles = []; kind_of = lambda pn, i: next((k for a, b, k in SL.get(pn, {}).get('frames', []) if a <= i <= b), 'switch' if pn == 'ride' else 'unlabelled')
    for pn, z in Z.items():
        nr = GEO[pn][2]; g = G[pn]; br = bandrow[pn]; dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        BT = torch.zeros((NB, NC, BANK_N, 384), device=dev); OW = torch.zeros((NB, NC, 300, 384), device=dev); op = np.zeros((NB, NC), int)       # zero rows never win (cosine 0)
        for c in set(k for n, b in BK.items() if n != pn for k in b):
            x = np.concatenate([np.stack(b[c]) for n, b in BK.items() if n != pn and c in b]); x = x[rnd.choice(len(x), min(len(x), BANK_N), replace=False)]; BT[c[0], c[1], :len(x)] = torch.from_numpy(x).to(dev)
        AM = []
        for fr in z['frames']:                                                             # memory anomaly, causal for the own recording
            Fq = torch.from_numpy(fr['F'].astype(np.float32)).to(dev); A = np.ones((nr, NC), np.float32)
            for b_ in np.unique(br):
                rows = np.nonzero(br == b_)[0]; q = Fq[rows]                                # (r, NC, d) against (NC, N, d): best match per lateral column, then the column itself and its two neighbours
                best = torch.maximum(torch.einsum('rjd,knd->rjkn', q, BT[b_]).amax(-1), torch.einsum('rjd,knd->rjkn', q, OW[b_]).amax(-1)).cpu().numpy()
                for j in range(NC): A[rows, j] = 1 - best[:, j, max(0, j - 1):j + 2].max(1)
            AM.append(A)
            Fn = fr['F'].astype(np.float32)
            for i in range(nr):
                for j in np.nonzero(A[i] < 0.3)[0]: OW[br[i], j, op[br[i], j] % 300] = torch.from_numpy(Fn[i, j]).to(dev); op[br[i], j] += 1
        comb = lambda a, b: a if MODE == 'cont' else b if MODE == 'mem' else np.minimum(a, b)
        # level per row band from the OTHER recordings' clear patches (their own continuity score, and memory score against a bank without themselves is not available here: the continuity score sets the level for 'cont', the pooled own-pass scores otherwise)
        Z[pn] = dict(frames=z['frames'], A=[comb(a, b) for a, b in zip(AC[pn], AM)])
    lv = {}
    for pn in Z:
        d = collections.defaultdict(list)
        for A, free in zip(Z[pn]['A'], CL[pn]):
            nr = GEO[pn][2]
            for i in np.nonzero(free)[0]: d[int(bandrow[pn][i])] += A[i].tolist()
        lv[pn] = d
    for pn, z in Z.items():
        nr = GEO[pn][2]; g = G[pn]; thr = {}
        for c in range(NB):
            x = [np.array(d[c]) for n, d in lv.items() if n != pn and len(d[c])]
            if x: thr[c] = float(np.quantile(np.concatenate(x), LEVEL))
        hist = collections.deque(maxlen=3); pk = package(pn); idx = {q['i']: q for q in pk['frames']}
        for fr, A in zip(z['frames'], z['A']):
            T_ = np.array([thr.get(int(bandrow[pn][i]), 9.0) for i in range(nr)])[:, None]; R0 = blobs(A > T_, A); zs = [zrow(pn, r[2] - 1) for r in R0]
            steady = [(r, zz) for r, zz in zip(R0, zs) if sum(any(abs((fr['odo'] + zz) - p) <= max(3.0, 0.15 * zz) for p in h) for h in hist) >= 2]; hist.append([fr['odo'] + zz for zz in zs])
            for name, zt in fr['things']:
                if name == 'person': continue
                s = g['F_PX'] / zt
                if s < S_MIN or zt < g['F_PX'] / GEO[pn][1][-1]: continue
                c = found[f'{pn} {name}'][sbin(s)]; hit = [r for r, zz in steady if abs(zz - zt) <= tol(zt)]; c[0] += 1; c[1] += bool(hit)
                if len(sys.argv) > 3 and fr['i'] % 4 == 0 and sum(t[1] == pn + name for t in tiles) < 3 and s >= 10:
                    st = strip(S8.read(idx[fr['i']]['img']), centre(S8.mask_of(idx[fr['i']].get('stem') or os.path.splitext(os.path.basename(idx[fr['i']]['img']))[0]), g), g); hm = cv2.applyColorMap(np.clip(np.kron(A / (2 * T_), np.ones((P, P))) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO); st2 = st.copy()
                    for r, zz in steady: cv2.ellipse(st2, (int(P * (r[1] + r[3]) / 2), int(P * (r[0] + r[2]) / 2)), (int(P * (r[3] - r[1]) * 0.75) + 3, int(P * (r[2] - r[0]) * 0.75) + 3), 0, 0, 360, (0, 0, 255), 2, cv2.LINE_AA)
                    it = int(np.argmin(np.abs(g['F_PX'] / GEO[pn][1] - zt))); cv2.line(st, (0, it), (12, it), (0, 255, 0), 2); cv2.putText(st, f'{pn} {name[-10:]} {fr["i"]} s{s:.0f}', (2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1)
                    t = np.concatenate([st, hm, st2], 1); tiles.append((t, pn + name))
            kd = kind_of(pn, fr['i']); false[(kd, 'pictures')] += 1
            for r, zz in steady:
                if not any(abs(zz - zt) <= 2 * tol(zt) for _, zt in fr['things']): false[(kd, sbin(g['F_PX'] / zz))] += 1
    print(f'== rectified strip, R = {RES:.0f} px per metre, anomaly = {MODE}, level {LEVEL}: pictures with a steady region at the thing / pictures in view, by px per metre in the picture')
    print(f"{'thing':28s}" + ''.join(x.rjust(10) for x in ('4-8', '8-12', '12-20', '20-40', '40-80', '80+')))
    for t, d in sorted(found.items()): print(f'{t:28s}' + ''.join((f'{d[b][1]}/{d[b][0]}' if d[b][0] else '-').rjust(10) for b in range(6)))
    print('false steady regions per 100 pictures, by kind of track (pictures) and size bin 4-8 / 8-12 / 12-20 / 20-40 / 40-80 / 80+:')
    for kd in sorted(set(k[0] for k in false)): n = false[(kd, 'pictures')]; print(f'   {kd:11s} ({n:4d})  ' + ' / '.join(f'{100 * false[(kd, b)] / max(1, n):.1f}' for b in range(6)))
    if len(sys.argv) > 3 and tiles:
        h = max(t[0].shape[0] for t in tiles); tl = [np.pad(t[0], ((0, h - t[0].shape[0]), (0, 0), (0, 0))) for t in tiles]; n = 4; tl += [np.zeros_like(tl[0])] * (-len(tl) % n)
        cv2.imwrite(sys.argv[3], np.concatenate([np.concatenate(tl[k:k + n], 1) for k in range(0, len(tl), n)], 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
