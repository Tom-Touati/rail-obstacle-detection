"""Step 18 (night 2): step 16's strip detector (variants/dino16.py) with SEVERAL STRIDES and a STRIP MEMORY.

Why. Step 16's anomaly is 1 - the largest cosine to the patches 2-8 patch rows before and beyond along the track. A thing that is longer than
two patch rows along the strip finds its own patches there and is 'explained'. In this strip a patch row is NOT a fixed number of metres on the
ground: the strip is locally isotropic (a patch = 1 / 3 m across and 1 / 3 m of height at the foot), so one row is a constant RATIO of the
distance (x 1.15 for our lens) and an upright thing of height H covers  cam RES ln(1 / (1 - H / cam)) / P  rows whatever its distance
(cam = camera height over the foot plane, 2.36 m on the ride): 0.5 m -> 1.7 rows, 1 m -> 3.9, 1.5 m -> 7.2, 1.8 m -> 10.2 rows.
A 'stride in metres' is therefore given here as the upright height it clears (rows_of_height), and the terms below are written in rows.

Terms of a spec (joined by '+', each with its own running level and place mean exactly as step 16):
  cA-B   continuity, both directions: 1 - largest cosine to the patches A..B rows before or beyond (either side explains), sideways shift up
         to 1 + rows / 3 columns (proportional to the stride: a diverging switch rail is followed). c2-8 = step 16.
  bA-B   the same, only the rows BEFORE the patch (nearer to the train);  yA-B  only the rows BEYOND it.
  A term may carry its own level: 'b2-8@5' is hot at Z >= 5 while the others use the common one (zt, default step 16's 3).
  mL     strip memory as the longest stride: 1 - largest cosine to what the SAME strip cell (row +-1, column +-1: the same distance and the
         same place across the track) showed in the last MEM_K stored strips that are at least L rows of travel old (the place seen then
         in this cell lies L rows of distance before the place seen now, so a standing thing never explains its own lowest L rows; rails,
         sleepers and ballast seen before explain themselves at every lag). One strip is stored per MEM_STEP metres travelled, the last
         MEM_DEPTH metres are kept. A cell with fewer than MEM_MIN old strips gives no anomaly (0).
Combination (prefix 'max:' | 'min:' | 'k2:' | 'any:'): the region is cut from max / min / second largest of the terms' Z; 'any' = every term cuts
  its own regions and a later term's region is dropped where it touches an earlier term's (so regions of different terms do not merge).
Options after ';' : lev=K the level of a row reads the last max(50 m, K x its distance) metres (see Level; 0 = step 16's 50 m), grow=Z a hot region
  takes the neighbouring patches down to this lower Z along (hysteresis), rail=0 keeps regions one patch wide and long (step 16 drops them as
  rail-like), zt=<Z level>, minp=<patches>.
    Multi(g, 'max:c2-8+c8-14+m3').step_feats(F, odo)   F = (rows, 15, d) unit patch embeddings of the strip (Dino.feats), odo in metres
Nothing here knows a class, a person's size or a colour. Constants: see the measurements in RESULTS.md step 18."""
import math, os

import numpy as np

from variants import dino16 as D

MEM_K, MEM_STEP, MEM_DEPTH, MEM_MIN = int(os.environ.get('D18_MEMK', '24')), float(os.environ.get('D18_MEMSTEP', '1.0')), float(os.environ.get('D18_MEMDEPTH', '500')), 3


def rows_of_height(h_m, cam_m):
    """patch rows an upright thing of this height covers in the strip (any distance)"""
    return D.RES * cam_m * math.log(1.0 / max(1e-3, 1.0 - h_m / cam_m)) / D.P


def parse(spec):
    opt = {}
    if ';' in spec: spec, o = spec.split(';', 1); opt = dict(x.split('=') for x in o.split(';') if x)
    comb, terms = spec.split(':') if ':' in spec else ('max', spec); T = []
    for t in terms.split('+'):
        t, zt = t.split('@') if '@' in t else (t, None)
        if t[0] == 'm': T.append(('m', float(t[1:]), None, zt and float(zt)))
        else: a, b = t[1:].split('-'); T.append((t[0], int(a), int(b), zt and float(zt)))
    return comb, T, opt


class CellMemory:
    """the strips of the last MEM_DEPTH metres, one per MEM_STEP metres travelled (float16)"""
    def __init__(self): self.odo = []; self.F = []

    def push(self, F, odo):
        if self.odo and abs(odo - self.odo[-1]) < MEM_STEP: return
        self.odo.append(float(odo)); self.F.append(F.astype(np.float16))
        while len(self.odo) > MEM_K + 2 and self.odo[0] < odo - MEM_DEPTH: self.odo.pop(0); self.F.pop(0)

    def anomaly(self, F, odo, lag_m):
        """lag_m: per strip row, how many metres of travel old a stored strip must be"""
        nr, nc, _ = F.shape; A = np.zeros((nr, nc), np.float32); n = np.searchsorted(np.array(self.odo), odo - lag_m, side='right')
        dj = np.abs(np.arange(nc)[:, None] - np.arange(nc)[None, :]) <= 1
        for i in range(nr):
            if n[i] < MEM_MIN: continue
            B = np.stack([f[max(0, i - 1):i + 2] for f in self.F[max(0, n[i] - MEM_K):n[i]]]).astype(np.float32)          # (K, <= 3, nc, d)
            S = np.einsum('jd,krld->jkrl', F[i], B); A[i] = 1.0 - np.where(dj[:, None, None, :], S, -1.0).max((1, 2, 3))
        return A


class Level:
    """the running clear-track level of one anomaly term, and the place mean (step 16's Detector.zmap, with one change).
    Step 16 keeps the last BUF_N strips, one per BUF_M = 0.5 m travelled: 50 m, the same for every row. A thing at distance z stays in one
    patch row for 0.15 z metres of travel, so beyond about 170 m a standing thing fills the whole buffer of its cells before it has left them,
    the median takes its value and it is never hot (step 16: 'nothing at all is marked beyond 300 m'); the upper rows of a tall thing are lost
    the same way at every distance. horizon = K > 0: row i reads the strips of the last max(50 m, K x its distance) metres (at most BUF_N of
    them, evenly spread), so the level still shows the track as it was before the thing came into the cell. horizon = 0: step 16."""
    def __init__(self, det, horizon=0.0):
        self.d = det; self.h = horizon; self.odo = []; self.A = []; self.zh = []

    def zmap(self, A, odo):
        d = self.d; nr = d.nr
        if len(self.A) < D.BUF_MIN: Z = np.zeros_like(A)
        elif self.h <= 0:
            B = np.stack(self.A[-D.BUF_N:]); B = np.concatenate([B, B[:, np.r_[0, 0:nr - 1]], B[:, np.r_[1:nr, nr - 1]]]); med = np.median(B, 0); sp = np.maximum(1.4826 * np.median(np.abs(B - med), 0), D.SIG0); Z = (A - med) / sp
        else:
            B = np.stack(self.A); o = np.array(self.odo); Z = np.zeros_like(A); n0 = np.searchsorted(o, odo - np.maximum(D.BUF_N * D.BUF_M, self.h * d.zc))
            for i in range(nr):
                k = np.unique(np.linspace(min(n0[i], len(o) - D.BUF_MIN), len(o) - 1, D.BUF_N).astype(int)); b = B[k][:, max(0, i - 1):i + 2].reshape(-1, A.shape[1]); med = np.median(b, 0); Z[i] = (A[i] - med) / np.maximum(1.4826 * np.median(np.abs(b - med), 0), D.SIG0)
        if not self.odo or len(self.A) < D.BUF_MIN or abs(odo - self.odo[-1]) >= D.BUF_M:
            self.A.append(A); self.odo.append(float(odo)); far = max(D.BUF_N * D.BUF_M, self.h * float(d.zc[0]))
            while len(self.A) > D.BUF_N and self.odo[0] < odo - far: self.A.pop(0); self.odo.pop(0)
            if self.h <= 0: self.A = self.A[-D.BUF_N:]; self.odo = self.odo[-D.BUF_N:]
        if D.AVG <= 1: return Z
        acc = Z.copy(); n = np.ones(nr)                                                    # the mean over the last AVG pictures, each read where the same place of the line stood then
        for o_, Zp in self.zh:
            zp = d.zc + (odo - o_); ok = zp <= d.zc[0]; q = np.interp(zp, d.zc[::-1], np.arange(nr)[::-1]); i0 = np.clip(np.floor(q).astype(int), 0, nr - 2); f = (q - i0)[:, None]
            acc += ok[:, None] * ((1 - f) * Zp[i0] + f * Zp[i0 + 1]); n += ok
        self.zh.append((odo, Z)); self.zh = self.zh[-max(D.AVG - 1, 1):]; return acc / n[:, None]


_install = D.install; _Base = D.Detector                                                                   # step 16's detector class (install() below replaces the module's name)


class Multi(_Base):
    def __init__(self, g, spec):
        super().__init__(g); self.comb, self.terms, self.opt = parse(spec); self.lev = [Level(self, float(self.opt.get('lev', 0))) for _ in self.terms]; self.masks = {}; self.mem = CellMemory() if any(t[0] == 'm' for t in self.terms) else None
        self.grow = float(self.opt.get('grow', 0))
        self.rho = D.P / (g['F_FOOT'] / g['F_PX'] * D.RES)                                # ln of the distance ratio of neighbouring patch rows
        self.zt = float(self.opt.get('zt', D.ZT)); self.minp = int(self.opt.get('minp', D.MIN_PATCH)); self.rail = self.opt.get('rail', '1') == '1'; self.Zs = []

    def mask(self, kind, a, b, nr, nc):
        k = (kind, a, b, nr, nc)
        if k not in self.masks:
            dk = np.arange(nr)[None, :] - np.arange(nr)[:, None]; ad = np.abs(dk); dj = np.abs(np.arange(nc)[:, None] - np.arange(nc)[None, :])          # dk > 0: the other row is nearer to the train (row 0 = far)
            ok = (ad >= a) & (ad <= b) & ((dk > 0) if kind == 'b' else (dk < 0) if kind == 'y' else True)
            self.masks[k] = (ok[:, None, :, None] & (dj[None, :, None, :] <= (1 + ad // 3)[:, None, :, None])).reshape(nr * nc, nr * nc)
        return self.masks[k]

    def anomalies(self, F, odo):
        nr, nc, d = F.shape; X = F.reshape(-1, d); S = X @ X.T; out = []
        for kind, a, b, _ in self.terms:
            if kind == 'm': out.append(self.mem.anomaly(F, odo, self.zc * (math.exp(self.rho * a) - 1.0)))
            else: m = self.mask(kind, a, b, nr, nc); A = 1.0 - np.where(m, S, -1.0).max(1); A[~m.any(1)] = 0.0; out.append(A.reshape(nr, nc).astype(np.float32))
        if self.mem is not None: self.mem.push(F, odo)
        return out

    def zmap(self, As, odo):
        self.Zs = [l.zmap(A, odo) * (self.zt / t[3] if t[3] else 1.0) for l, A, t in zip(self.lev, As, self.terms)]; Z = np.stack(self.Zs)      # a term's own level 'c2-8@5': its Z is scaled so that 5 reads as the common level
        return Z.max(0) if self.comb in ('max', 'any') else Z.min(0) if self.comb == 'min' else np.sort(Z, 0)[-2]

    def step_feats(self, F, odo):
        """one picture: the strip's unit patch embeddings (rows, 15, d) float32 + odometer -> step 16's track records"""
        keep = D.blobs, D.ZT; D.blobs = self.blobs; D.ZT = self.zt
        try: return _Base.step(self, self.anomalies(F, odo), odo)
        finally: D.blobs, D.ZT = keep

    def step(self, A, odo):
        """as step 16's Detector.step, but fed with the strip's patch embeddings (rows, 15, d) instead of one anomaly map"""
        return self.step_feats(A, odo) if isinstance(A, np.ndarray) and A.ndim == 3 else _Base.step(self, A, odo)

    def blobs(self, hot, Z):
        if self.comb != 'any': return self.blobs1(hot, Z)
        out = []; taken = np.zeros(Z.shape, bool)                                          # 'any': every term cuts its own regions; a later term's region is dropped if it touches an earlier term's (the spec's order is the priority)
        for nt, Zs in enumerate(self.Zs):
            for b in self.blobs1(Zs >= self.zt, Zs):
                c = b['cells']; b['term'] = nt
                if taken[c[:, 0], c[:, 1]].any(): continue
                out.append(b); taken[max(0, b['i0'] - 1):b['i1'] + 1, max(0, b['j0'] - 1):b['j1'] + 1] = True
        return out

    def blobs1(self, hot, Z):
        import cv2
        if self.grow > 0:                                                                  # hysteresis: a hot region takes its neighbours down to the lower level along (so that the foot of a tall thing is in it)
            n, lab, st, _ = cv2.connectedComponentsWithStats((Z >= self.grow).astype(np.uint8), connectivity=8); hot = np.isin(lab, np.unique(lab[hot & (lab > 0)])) & (lab > 0)
        n, lab, st, _ = cv2.connectedComponentsWithStats(hot.astype(np.uint8), connectivity=8); out = []
        for k in range(1, n):
            j0, i0, w, h, area = st[k]
            if area < self.minp or (self.rail and w == 1 and h > 3): continue
            if abs((j0 + w / 2 - D.NC / 2) * D.PM) > D.CLEAR_M: continue
            ii, jj = np.nonzero(lab == k); out.append(dict(i0=int(i0), i1=int(i0 + h), j0=int(j0), j1=int(j0 + w), n=int(area), zmax=float(Z[ii, jj].max()), zmean=float(Z[ii, jj].mean()), cells=np.stack([ii, jj], 1)))
        return out


# ---------------------------------------------------------------- in a running variant
DEFAULT = 'any:c2-8+b2-8@5'            # step 16's term first, then the before-only term at its own level 5: on DEV the false tracks of the ride stay at 0 (RESULTS.md 18.2)
SENSITIVE = 'any:c2-8+b2-8'            # both at Z 3: more of everything (tripod from 103 m, 2.7 false tracks per minute on the ride): only behind a second stage


class Dino18(D.Dino):
    """strip -> its unit patch embeddings (rows, 15, d) as numpy; .F keeps the tensor for the store"""
    def __call__(self, st): self.F = self.feats(st); return self.F.cpu().numpy()


class Store18:
    """the k-NN store of dino18.py store (fields X, y, classes, n_things, src, pn, pix, kind) or step 16's file (X, y, src): k nearest by cosine,
    similarity-weighted votes -> (class, its share, share of the votes for ANY thing class); .last = dict(votes per class, best not-a-thing class)"""
    def __init__(self, path, leave=None, k=10):
        z = np.load(path, allow_pickle=True); keep = np.array([q != leave for q in z['src']]); self.X = z['X'].astype(np.float32)[keep]; self.y = z['y'][keep]; self.k = k
        self.classes = [str(c) for c in z['classes']] if 'classes' in z else list(D.KCLS); self.nt = int(z['n_things']) if 'n_things' in z else len(D.KCLS) - 2; self.last = None

    def __call__(self, v):
        v = v / max(float(np.linalg.norm(v)), 1e-9); c = self.X @ v; o = np.argsort(-c)[:self.k]; w = np.zeros(len(self.classes)); np.add.at(w, self.y[o], np.maximum(c[o], 0)); k = int(w.argmax()); t = max(float(w.sum()), 1e-9)
        self.last = dict(votes=w / t, infra=self.classes[self.nt + int(w[self.nt:].argmax())]); return self.classes[k], float(w[k] / t), float(w[:self.nt].sum() / t)


def install(V, table, spec=DEFAULT, **kw):
    """step 16's parallel branch (variants/dino16.install, same arguments and the same rows) with the detector of `spec` and Store18.
    It replaces dino16's Dino / Detector / Store names for this process (a process plays one variant)."""
    import functools
    D.Dino = Dino18; D.Detector = functools.partial(Multi, spec=spec); D.Store = Store18; _install(V, table, **kw)
