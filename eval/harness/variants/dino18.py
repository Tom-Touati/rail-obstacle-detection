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
  bA-B   the same, only the rows BEFORE the patch (nearer to the train);  yA-B  only the rows BEYOND it;  nA-B  before only and the SAME column
         only (no sideways shift: a thing lying along a rail is not explained by the rail beside it; switch rails are then not followed).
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
  rail-like), foot=Z the region's foot row is searched downward from its lowest row while the patch below stays above Z in any term (at most
  footn rows; the region's cells stay), zt=<Z level>, minp=<patches>, favg=N the patch embeddings are averaged over the last N pictures on their place before the terms.
    Multi(g, 'max:c2-8+c8-14+m3').step_feats(F, odo)   F = (rows, 15, d) unit patch embeddings of the strip (Dino.feats), odo in metres
Nothing here knows a class, a person's size or a colour. Constants: see the measurements in RESULTS.md step 18."""
import json, math, os, time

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


_Base = D.Detector                                                                   # step 16's detector class (install() below replaces the module's name)


class Multi(_Base):
    def __init__(self, g, spec):
        super().__init__(g); self.comb, self.terms, self.opt = parse(spec); self.lev = [Level(self, float(self.opt.get('lev', 0))) for _ in self.terms]; self.masks = {}; self.mem = CellMemory() if any(t[0] == 'm' for t in self.terms) else None
        self.blat = int(self.opt.get('blat', -1)); self.footz = float(self.opt.get('foot', 0)); self.footn = int(self.opt.get('footn', 10)); self.grow = float(self.opt.get('grow', 0)); self.favg = int(self.opt.get('favg', 1)); self.fh = []
        self.rho = D.P / (g['F_FOOT'] / g['F_PX'] * D.RES)                                # ln of the distance ratio of neighbouring patch rows
        self.zt = float(self.opt.get('zt', D.ZT)); self.minp = int(self.opt.get('minp', D.MIN_PATCH)); self.rail = self.opt.get('rail', '1') == '1'; self.Zs = []

    def mask(self, kind, a, b, nr, nc):
        k = (kind, a, b, nr, nc)
        if k not in self.masks:
            dk = np.arange(nr)[None, :] - np.arange(nr)[:, None]; ad = np.abs(dk); dj = np.abs(np.arange(nc)[:, None] - np.arange(nc)[None, :])          # dk > 0: the other row is nearer to the train (row 0 = far)
            ok = (ad >= a) & (ad <= b) & ((dk > 0) if kind in 'bn' else (dk < 0) if kind == 'y' else True)
            lat = np.zeros_like(ad) if kind == 'n' else 1 + ad // 3 if kind != 'b' or self.blat < 0 else np.minimum(1 + ad // 3, self.blat)          # blat=N: the before-only term looks at most N columns sideways (two things side by side then do not explain each other)
            self.masks[k] = (ok[:, None, :, None] & (dj[None, :, None, :] <= lat[:, None, :, None])).reshape(nr * nc, nr * nc)
        return self.masks[k]

    def averaged(self, F, odo):
        """favg=N: every patch embedding becomes the mean over the last N pictures of the embedding at the same place of the line (the rows where
        that place stood then, as the place mean of the level does for Z), weighted by its size then; unit length again"""
        acc = F.copy(); nr = self.nr
        for o_, Fp in self.fh:
            zp = self.zc + (odo - o_); ok = zp <= self.zc[0]; q = np.interp(zp, self.zc[::-1], np.arange(nr)[::-1]); i0 = np.clip(np.floor(q).astype(int), 0, nr - 2); f = (q - i0)[:, None, None]
            acc += (ok * self.zc / zp)[:, None, None] * ((1 - f) * Fp[i0] + f * Fp[i0 + 1])
        self.fh.append((odo, F)); self.fh = self.fh[-(self.favg - 1):]; return acc / np.maximum(np.linalg.norm(acc, axis=-1, keepdims=True), 1e-9)

    def anomalies(self, F, odo):
        if self.favg > 1: F = self.averaged(F, odo)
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
            ii, jj = np.nonzero(lab == k); i1 = int(i0 + h)
            if self.footz > 0:                                                             # foot search: from the region's lowest row downward while the patch below (same columns) stays above the lower level in ANY term
                Zm = np.max(self.Zs, 0) if self.Zs else Z; cols = np.unique(jj[ii == ii.max()])
                while i1 < Z.shape[0] and i1 - (i0 + h) < self.footn and Zm[i1, cols].max() >= self.footz: i1 += 1
            Zm_ = np.max(self.Zs, 0) if self.Zs else Z; band = Zm_[max(0, int(i0 + h) - 2):int(i0 + h) + 1].max(0)          # the region's lowest two rows and the row below: how much of the strip's WIDTH is at least half hot there (a change of the ground across the whole band, e.g. the edge of a paved crossing, against a thing)
            out.append(dict(i0=int(i0), i1=i1, j0=int(j0), j1=int(j0 + w), n=int(area), zmax=float(Z[ii, jj].max()), zmean=float(Z[ii, jj].mean()), cells=np.stack([ii, jj], 1), wide=int((band >= 0.5 * self.zt).sum())))
            deep = 0; i_ = min(int(i0 + h), Z.shape[0] - 1)                                # ... and for how many rows upward from there the band stays wide (flat paving: one or two rows; a gate or barrier across the track: its height)
            while i_ >= 0 and (Zm_[i_] >= 0.5 * self.zt).sum() >= 10: deep += 1; i_ -= 1
            if deep == 0:
                i_ = min(int(i0 + h), Z.shape[0] - 1) - 1
                while i_ >= 0 and (Zm_[i_] >= 0.5 * self.zt).sum() >= 10: deep += 1; i_ -= 1
            out[-1]['deep'] = deep
        return out


# ---------------------------------------------------------------- in a running variant
DEFAULT = 'any:c2-8+b2-8@5'            # step 16's term first, then the before-only term at its own level 5: on DEV the false tracks of the ride stay at 0 (RESULTS.md 18.2)
SENSITIVE = 'any:c2-8+b2-8'            # both at Z 3: more of everything (tripod from 103 m, 2.7 false tracks per minute on the ride): only behind a second stage


class Dino18(D.Dino):
    """strip -> its unit patch embeddings (rows, 15, d) as numpy; .F keeps the tensor for the store"""
    def __call__(self, st): self.F = self.feats(st); return self.F.cpu().numpy()


class Store18:
    """the k-NN store of dino18.py store (fields X, y, classes, n_things, src, pn, pix, kind) or step 16's file (X, y, src): k nearest by cosine,
    similarity-weighted votes -> (class, its share, share of the votes for ANY thing class); .last = dict(votes per class, best not-a-thing class).
    leave = the recording being played: its entries are left out, and with the new file every entry of its PLACE."""
    def __init__(self, path, leave=None, k=10):
        z = np.load(path, allow_pickle=True); keep = np.array([q != leave for q in z['src']])
        if 'place' in z and leave is not None and not keep.all(): keep = z['place'] != z['place'][~keep][0]          # the played recording's whole PLACE leaves the store (recordings of the same stretch of track: 18.3), as in the study
        self.X = z['X'].astype(np.float32)[keep]; self.y = z['y'][keep]; self.k = k
        self.classes = [str(c) for c in z['classes']] if 'classes' in z else list(D.KCLS); self.nt = int(z['n_things']) if 'n_things' in z else len(D.KCLS) - 2; self.last = None

    def __call__(self, v):
        v = v / max(float(np.linalg.norm(v)), 1e-9); c = self.X @ v; o = np.argsort(-c)[:self.k]; w = np.zeros(len(self.classes)); np.add.at(w, self.y[o], np.maximum(c[o], 0)); k = int(w.argmax()); t = max(float(w.sum()), 1e-9)
        self.last = dict(votes=w / t, infra=self.classes[self.nt + int(w[self.nt:].argmax())]); return self.classes[k], float(w[k] / t), float(w[:self.nt].sum() / t)


def install(V, table, spec=DEFAULT, navg=5, kappa=0.5, every=3, fuse=False, store=None, clip_conf=True, fuse_person=False, thing_range=False):
    """step 16's parallel branch (variants/dino16.install: same arguments, same rows, same evidence fit) with three changes:
      detector   Multi(spec) on the strip's patch embeddings (default: step 16's term + the before-only term at its own level);
      store      Store18 (the file of dino18.py store, or step 16's); the embedding it is asked with is the mean of the track's last `navg`
                 region embeddings weighted by size (18.3: thing-or-not AUC 0.920 -> 0.932 with the place left out); navg=1 = step 16;
      rows       every new row also carries '_d18' = dict(thing = mean k-NN 'a thing' share over the track so far, knn = the k-NN's class,
                 infra = the store's best not-a-thing class, n = pictures seen, wide = how many of the strip's 15 columns are at least half hot at
                 the region's foot rows: 12 or more = a change across the whole band, 18.8): what the two-step name of 18.5 reads (two_step below).
    fuse_person: the evidence term is also added to a camera-only PERSON row of the core at the candidate's place (18.11); 'range': the row
    also takes the candidate's range."""

    import json, time
    from variants import highlight as HL, conf7
    from variants.naming import sbin
    if os.environ.get('D16_MODEL', 'v2') != D.MODEL: raise RuntimeError(f"variants.dino16 was imported with D16_MODEL={D.MODEL} before the variant's environment was set ({os.environ.get('D16_MODEL')}): import it after os.environ.update(self.env)")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = json.load(open(os.path.join(root, table), encoding='utf-8'))
    if T.get('model') and T['model'] != D.MODEL: raise RuntimeError(f"the evidence fit {table} is for DINO{T['model']}, the detector runs DINO{D.MODEL}")
    TC = json.load(open(os.path.join(root, V.conf7['table']), encoding='utf-8')) if getattr(V, 'conf7', None) else None
    dn = Dino18(); f0 = V.frame; S = {}; lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4)); sg = lambda x: 1 / (1 + math.exp(-x))

    def frame(f):
        rows, ms = f0(f); t0 = time.perf_counter(); P_ = V.P; N = V.namer
        if S.get('p') is not V.p:                                                          # a new recording
            S.clear(); S.update(p=V.p, det=Multi(dict(V_H=P_.V_H, U_VP=P_.U_VP, F_PX=P_.F_PX, F_FOOT=P_.F_FOOT), spec), uc=None, mem={})
            if store: S['st'] = Store18(os.path.join(root, store), leave=getattr(V, '_pksrc', None))
        det = S['det']; uc = S['uc']; m = f.get('rail'); img = f.get('image')
        if m is not None: c = D.centre(m >= 128, det.g); S['uc'] = c if c is not None else uc   # this picture's axis is for the NEXT picture
        if uc is None or img is None or img.shape[0] < 100: return rows, ms
        odo = V.p.ego.odo_at(f['time_ms']) if V.p.ego.ready() else 0.0; spd = V.p.ego.speed() if V.p.ego.ready() else 0.0; TR = []
        A = dn(D.strip(img, uc, det.g, (det.v, det.s, det.nr))); TR = det.step(A, odo)
        if os.environ.get('D18_DEBUG'):                                                    # what the detector was fed, per picture (to compare a live run with the stored embeddings)
            S['n'] = S.get('n', 0) + 1; np.savez(os.path.join(os.environ['D18_DEBUG'], f"{getattr(V, '_pkname', 'pk')}_{S['n']:04d}.npz"), odo=odo, uc=uc, F=A.astype(np.float16), t=f.get('time_ms', 0), shape=np.array(img.shape), nz=int((det.Z >= det.zt).sum()), ntr=len(TR), ntent=len(det.tracks))
        for t in TR:
            t['el'] = det.ellipse(t['reg'], uc) if t['reg'] is not None else None; t['key'] = t['id']; t['src'] = 'dino'
            if store and t['reg'] is not None and dn.F is not None:                    # the region's own embedding against the store: costs nothing more (the features are there)
                c = t['reg']['cells']; m = S['mem'].setdefault(t['key'], dict(e=None, e2=None, p2=None, o=None, u=None, seen=0)); m['ev'] = (m.get('ev', []) + [(dn.F[c[:, 0], c[:, 1]].mean(0).cpu().numpy(), t['s'])])[-navg:]      # the region's embedding, mean of the track's last navg regions weighted by size (18.3)
                k, sh, q = S['st'](sum(e_ * s_ for e_, s_ in m['ev'])); m['q'] = m.get('q', []) + [q]; m['k'] = (k, sh); m['infra'] = S['st'].last['infra']
        t1 = time.perf_counter(); new = []; todo = []
        for t in TR:
            rng = t['z'] - spd * P_.FRAME_LATENCY_MS / 1000.0; near = [r for r in rows if abs(r['range_m'] - rng) <= max(5.0, D.TOL_R * rng)]; r0 = min(near, key=lambda r: abs(r['range_m'] - rng)) if near else None
            if r0 is not None and r0['class'] == 'person':
                if fuse_person and 'radar' not in r0['sources']:                              # 18.11: a camera-only person row of the core at a strip candidate's place gets the candidate's evidence too (step 16 left person rows alone)
                    q_ = S['mem'].get(t['key'], {}).get('q'); e_ = D.llr(T, t['zs'], t['n'], float(np.mean(q_)) if q_ else 0.5 if store else None)
                    if e_ > 0:
                        r0['confidence'] = round(sg(lg(float(r0['confidence'])) + e_), 3); r0['_d18p'] = round(e_, 2)
                        if fuse_person == 'range': r0['_rng0'] = r0['range_m']; r0['range_m'] = round(float(rng), 2)      # ... and the candidate's range (the foot of the strip region) in place of the person blob's lower edge
                continue
            st = S['mem'].setdefault(t['key'], dict(e=None, e2=None, p2=None, o=None, u=None, seen=0)); st['seen'] += 1
            if t['el'] is not None and (st['e'] is None or (st['seen'] + hash(t['key'])) % every == 0):
                bx = D.crop_box(t['el'], t['s']); c = HL.cut(img, bx); todo.append((t, st, c, D.ring(c, bx, t['el'])))
            new.append((t, st, rng, r0))
        if todo:
            E = N.encode([x[2] for x in todo] + [x[3] for x in todo]); n = len(todo); isbg = np.arange(len(N.names)) >= N.ncls
            for k, (t, st, _, _) in enumerate(todo):
                w = max(t['s'], 1.0)
                for key, e in (('e', E[k]), ('e2', E[n + k])): st[key] = e * w if st[key] is None else st[key] + e * w
                a = st['e'] / np.linalg.norm(st['e']); p = np.exp(100 * N.T @ a); p /= p.sum(); st['o'] = float(np.log(p[~isbg].sum() + 1e-9) - np.log(p[isbg].sum() + 1e-9))
                mm = N.memory(sbin(t['s']))[0] if N.cmem else None; st['u'] = None if mm is None else 1.0 - float(a @ mm)
                a2 = st['e2'] / np.linalg.norm(st['e2']); p2 = np.exp(100 * N.T @ a2); st['p2'] = p2 / p2.sum()
        for t, st, rng, r0 in new:
            e = t['llr'] if 'llr' in t else D.llr(T, t['zs'], t['n'], float(np.mean(st['q'])) if st.get('q') else 0.5 if store else None); ec = 0.0; name = None
            if clip_conf and TC is not None and st['o'] is not None: b = sbin(t['s']); ec = kappa * (conf7.llr(TC, 'o', b, st['o']) + conf7.llr(TC, 'u', b, st['u']))
            if st['p2'] is not None: k = int(np.argmax(st['p2'])); name = N.names[k] if k < N.ncls and st['p2'][k] >= N.tau else None
            if r0 is not None:
                if name and r0['class'] in ('obstacle', 'unknown obstacle'): r0['class'] = name; r0['_d16n'] = t['src']
                if fuse and e > 0: r0['confidence'] = round(sg(lg(float(r0['confidence'])) + e), 3)
                if thing_range and e > 0 and 'radar' not in r0['sources']: r0['_rng0'] = r0['range_m']; r0['range_m'] = round(float(rng), 2)      # 18.11 (tried): the candidate's range for a camera-only thing row of the core as well
                continue
            rows.append({'id': f"{'d' if t['src'] == 'dino' else 'z'}{t['id']}", 'class': name or 'unknown obstacle', 'range_m': round(float(rng), 2), 'confidence': round(sg(P_.PRIOR_LOGODDS + e + ec), 3), 'sources': 'camera', 'lateral_m': round(float(t['lat']), 2),
                         '_d16': [t['src'], round(float(t.get('zs', 0.0)), 2), round(e, 2), round(ec, 2), st.get('k')], '_d18': dict(thing=round(float(np.mean(st['q'])), 3) if st.get('q') else None, knn=st.get('k') and st['k'][0], infra=st.get('infra'), n=t['n'], wide=(t['reg'] or {}).get('wide')), **({'_el': t['el']} if t['el'] is not None and getattr(V, 'keep_el', False) else {}), **({'_cp': True} if name == 'person' else {})})
        while len(rows) > 10:                                                               # the assignment's limit: the least confident new row goes first
            d = [r for r in rows if '_d16' in r]
            if not d: break
            rows.remove(min(d, key=lambda r: r['confidence']))
        t2 = time.perf_counter(); ms['dino'] = round(1e3 * (t1 - t0), 2); ms['dino_name'] = round(1e3 * (t2 - t1), 2); ms['total'] = round(ms['total'] + 1e3 * (t2 - t0), 2); return rows, ms
    V.frame = frame


def refine_foot(st, reg, frac=0.5, up=1.5, down=1.0, ref=1.5):
    """the foot row of a region at PIXEL precision. A region's foot is known to one patch row = 14.5 % of the distance; a strip pixel is 0.9 %.
    In the region's columns the mean colour (Lab) of every strip pixel row is compared with the ground just before the region (the `ref` patch
    rows below it); from the bottom of a window (`up` patch rows above the region's lower edge to `down` below it) upward, the first row whose
    difference exceeds `frac` of the window's largest difference is the foot. -> strip pixel row (float) or None (flat window: no edge)."""
    import cv2
    P = D.P; H = st.shape[0]; x0, x1 = reg['j0'] * P, reg['j1'] * P; y0 = int(max(0, (reg['i1'] - up) * P)); y1 = int(min(H, (reg['i1'] + down) * P)); r0, r1 = int(min(H - 1, (reg['i1'] + down) * P)), int(min(H, (reg['i1'] + down + ref) * P))
    if y1 - y0 < 4 or r1 - r0 < 4: return None
    lab = cv2.cvtColor(st[:, x0:x1], cv2.COLOR_BGR2LAB).astype(np.float32).mean(1); g = np.median(lab[r0:r1], 0); d = np.linalg.norm(lab[y0:y1] - g, axis=1); d = np.convolve(d, np.ones(3) / 3, mode='same')
    if d.max() < 6.0: return None                                                          # nothing in the window differs from the ground before it (Lab units)
    k = np.nonzero(d >= frac * d.max())[0]; return float(y0 + k.max() + 1)


def two_step(thing, one_step, best_thing, level=0.9, infra=None, low=0.1):
    """the class word of a strip candidate in two steps (18.5). one_step = the namer's own answer over things + backgrounds (a class or None),
    best_thing = its best THING prompt, thing = the k-NN 'a thing' share (mean over the track so far), infra = the store's not-a-thing class.
    A thing name if the one softmax gives one OR the k-NN says a thing at `level`; 'infrastructure' (+ its sub-class) only if the store is sure
    it is none (share at most `low`: on DEV, place left out, 0-2 % of the track-pictures at real things and 22 % / 54 % of the false ones in
    switch zones / elsewhere); in between the word stays 'unknown obstacle' (a thing the store does not know must not be called infrastructure)."""
    if one_step: return one_step
    if thing is not None and thing >= level: return best_thing
    if thing is not None and thing <= low: return 'infrastructure' + (f': {infra}' if infra else '')
    return 'unknown obstacle'
