"""Step 16: a class-agnostic detector on the straightened track (the strip of rect8.py) and its region as the ring CLIP gets.
Needs the picture, the calibration and the PREVIOUS picture's track axis only (no radar echo, no hole, no segmenter label of this picture).
  strip       rect8.py's: our track straight up the middle, +-2.5 m, RES px per metre, locally isotropic (a thing keeps its shape); a strip
              row shows the picture row v = v_h + (v0 - v_h) exp(-i / (cam RES)). The axis is the centre line of the previous picture's rail mask.
  features    DINOv2 ViT-S/14 (facebook/dinov2-small, Apache-2.0, pretrained, no training), fp16, one pass per strip; a patch = 14 / RES m.
              D16_MODEL=v3: DINOv3 ViT-S/16 instead (RES 48, the same third of a metre per patch).
  anomaly     continuity along the rail (rect8.py 'cont'): 1 - largest cosine to the patches 2-8 patch rows before and beyond, same lateral
              position or shifted by up to 1 + rows / 3 columns.
  place mean  Z of a patch = mean over the last AVG pictures, each read where the same place of the line stood in it (the train's own motion
              is known): what stays on its place adds up, what flickers does not.
  level       per recording, running and causal: per patch cell (row +-1, column) the median and the robust spread (1.4826 MAD, floor SIG0) of
              the last BUF_N strips, one strip per BUF_M metres travelled. Z = (anomaly - median) / spread; a patch is hot at Z >= ZT.
  region      connected hot patches (8-neighbours), at least MIN_PATCH patches, not rail-like (one patch wide, more than 3 long), centre
              within CLEAR_M of our axis (the clearance profile; the strip's outer columns show the neighbour track and the platform edge).
  track       regions are kept in TRACK coordinates: place on the line = odometer + distance of the region's foot, lateral metres. A region
              joins a track within max(TOL_M, TOL_R x distance) along and LAT_M across. A track is CONFIRMED when it has HITS of its last
              WIN pictures and the train has moved at least max(TOL_M, TOL_R x distance) while it stayed on its place (a thing fixed in the
              picture, not on the line, cannot do that), or, with a standing train, STAND pictures in a row. It coasts MISS pictures.
  evidence    the mean Z of the track's last WIN regions and the number of pictures it has been seen in -> an LLR from a two-number logistic
              fit on DEV (dino16.py llr): things against false tracks.
  ellipse     the region's patches mapped back into the picture; centre, axes and orientation from their second moments (the ellipse with
              the same moments, x 1.22 so that it circumscribes a rectangle of that shape). The ring CLIP gets is 15 % + 2 crop pixels wider,
              2 px thin, so it does not lie on the thing.
Nothing here knows a class, a size of a person or a colour."""
import collections, hashlib, math, os

import cv2
import numpy as np

MODEL = os.environ.get('D16_MODEL', 'v2')                              # v2 = facebook/dinov2-small (patch 14); v3 = facebook/dinov3-vits16-pretrain-lvd1689m (patch 16, 4 register tokens; Meta's DINOv3 licence, loaded from a local folder D16_V3)
P, RES, S_MIN, HALF_M = (14, 42.0, 6.0, 2.5) if MODEL == 'v2' else (16, 48.0, 6.0, 2.5)          # both: a patch is 1 / 3 m, the strip 15 patches wide
NC = int(2 * HALF_M * RES) // P; PM = P / RES
BUF_N, BUF_M, BUF_MIN, SIG0 = int(os.environ.get('D16_BUF', '100')), 0.5, 8, float(os.environ.get('D16_SIG0', '0.02'))
ZT = float(os.environ.get('D16_ZT', '3.0')); MIN_PATCH = int(os.environ.get('D16_MINP', '2')); CLEAR_M = float(os.environ.get('D16_CLEAR', '1.7'))
TOL_M, TOL_R, LAT_M = 3.0, 0.15, 1.0
HITS, WIN, STAND, MISS = int(os.environ.get('D16_HITS', '6')), int(os.environ.get('D16_WIN', '8')), 10, 2
AVG = int(os.environ.get('D16_AVG', '5'))                              # pictures averaged on their place of the line before the level is applied
MOVE = float(os.environ.get('D16_MOVE', '1.0'))                      # the train must have moved MOVE x the place tolerance
RING, RED, MIN_AX = 1.15, (0, 0, 255), 9
FOOT = float(os.environ.get('D16_FOOT', '0.75' if MODEL == 'v2' else '1.2'))


def geometry(g):
    vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; cam = FF / F; v0 = 717.0; smax = F * (v0 - vh) / FF; nr = int(cam * RES * np.log(smax / S_MIN)) // P
    i = np.arange(nr * P)[::-1]; v = vh + (v0 - vh) * np.exp(-i / (cam * RES)); return v, F * (v - vh) / FF, nr        # strip row 0 = far; per strip row: picture row, px per metre


def centre(m, g):
    """our track's centre per picture row from a rail mask (bool), carried through holes and merged switch parts; None if there is no track"""
    from variants import region as RG
    uc = RG.centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']); ok = np.isfinite(uc)
    if ok.sum() < 20: return None
    idx = np.arange(len(uc)); return np.interp(idx, idx[ok], uc[ok]).astype(np.float32)


def strip(im, uc, g, geo=None):
    v, s, nr = geo or geometry(g); u = np.interp(v, np.arange(len(uc)), uc); x = (np.arange(NC * P) - NC * P / 2 + 0.5) / RES
    mx = (u[:, None] + x[None, :] * s[:, None]).astype(np.float32); my = np.repeat(v[:, None], NC * P, 1).astype(np.float32)
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class Dino:
    """strip -> continuity anomaly (nr, NC) float32. On the GPU if there is one. D16_CACHE=dir keeps the maps per strip (pure memo)."""
    def __init__(self):
        import torch
        from transformers import AutoModel
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; self.m = AutoModel.from_pretrained('facebook/dinov2-small' if MODEL == 'v2' else os.path.expanduser(os.environ.get('D16_V3', 'facebook/dinov3-vits16-pretrain-lvd1689m'))).to(self.dev).eval(); self.skip = 1 if MODEL == 'v2' else 5      # class token (+ 4 register tokens) before the patches
        if self.dev == 'cuda': self.m = self.m.half()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1); self.mask = {}
        self.cache = os.environ.get('D16_CACHE')

    def feats(self, st):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(st[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): h = self.m(pixel_values=x.half() if self.dev == 'cuda' else x).last_hidden_state[0].float()
        self.cls = h[0]; return t.nn.functional.normalize(h[self.skip:], dim=-1).view(st.shape[0] // P, st.shape[1] // P, -1)

    def cont(self, Fq):
        t = self.t; nr, nc, _ = Fq.shape
        if (nr, nc) not in self.mask:
            dk = (t.arange(nr)[:, None] - t.arange(nr)[None, :]).abs(); dj = (t.arange(nc)[:, None] - t.arange(nc)[None, :]).abs()
            self.mask[(nr, nc)] = (((dk >= 2) & (dk <= 8))[:, None, :, None] & (dj[None, :, None, :] <= (1 + dk // 3)[:, None, :, None])).to(self.dev)
        S = t.einsum('ijd,kld->ijkl', Fq, Fq); return (1 - S.masked_fill(~self.mask[(nr, nc)], -1.0).amax((2, 3))).cpu().numpy().astype(np.float32)

    def __call__(self, st):
        if self.cache:                                                                     # (a cached map has no features: only for runs without the k-NN store)
            h = hashlib.sha1(np.ascontiguousarray(st).tobytes()).hexdigest(); p = os.path.join(self.cache, MODEL, h[:2], h + '.npy')
            if os.path.exists(p): self.F = None; return np.load(p).astype(np.float32)
        self.F = self.feats(st); A = self.cont(self.F)
        if self.cache: os.makedirs(os.path.dirname(p), exist_ok=True); q = f'{p}.{os.getpid()}.tmp.npy'; np.save(q, A.astype(np.float16)); os.replace(q, p)
        return A


def blobs(hot, Z):
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot.astype(np.uint8), connectivity=8); out = []
    for k in range(1, n):
        j0, i0, w, h, area = st[k]
        if area < MIN_PATCH or (w == 1 and h > 3): continue
        if abs((j0 + w / 2 - NC / 2) * PM) > CLEAR_M: continue
        ii, jj = np.nonzero(lab == k); out.append(dict(i0=int(i0), i1=int(i0 + h), j0=int(j0), j1=int(j0 + w), n=int(area), zmax=float(Z[ii, jj].max()), zmean=float(Z[ii, jj].mean()), cells=np.stack([ii, jj], 1)))
    return out


class Detector:
    def __init__(self, g):
        self.g = g; self.v, self.s, self.nr = geometry(g); self.buf = collections.deque(maxlen=BUF_N); self.odo_b = None; self.tracks = []; self.nid = 0; self.k = -1; self.zh = collections.deque(maxlen=max(AVG - 1, 1))
        self.zc = g['F_FOOT'] / np.maximum(self.v[np.arange(self.nr) * P + P // 2] - g['V_H'], 1e-3)          # distance of the middle of every patch row
        self.tol = lambda z: max(TOL_M, TOL_R * z)

    def zmap(self, A, odo):
        """Z of every patch against this recording's running clear-track level; the strip then joins the level (one per BUF_M metres)"""
        if len(self.buf) < BUF_MIN: Z = np.zeros_like(A)
        else:
            B = np.stack(self.buf); B = np.concatenate([B, B[:, np.r_[0, 0:self.nr - 1]], B[:, np.r_[1:self.nr, self.nr - 1]]]); med = np.median(B, 0); sp = np.maximum(1.4826 * np.median(np.abs(B - med), 0), SIG0)
            Z = (A - med) / sp
        if self.odo_b is None or len(self.buf) < BUF_MIN or abs(odo - self.odo_b) >= BUF_M: self.buf.append(A); self.odo_b = odo
        if AVG <= 1: return Z
        acc = Z.copy(); n = np.ones(self.nr)                                               # the mean over the last AVG pictures, each read at the rows where the SAME PLACE of the line stood then (the train has moved)
        for o, Zp in self.zh:
            zp = self.zc + (odo - o); ok = zp <= self.zc[0]; q = np.interp(zp, self.zc[::-1], np.arange(self.nr)[::-1]); i0 = np.clip(np.floor(q).astype(int), 0, self.nr - 2); f = (q - i0)[:, None]
            acc += ok[:, None] * ((1 - f) * Zp[i0] + f * Zp[i0 + 1]); n += ok
        self.zh.append((odo, Z)); return acc / n[:, None]

    def foot(self, r):
        """picture row and distance of a region's foot: FOOT patch heights below the top of its lowest patch row. DINOv2: 0.75. A patch turns hot only
        when the thing fills a good part of it, so the foot lies in its lower half, and the middle of that half is taken (with the patch's middle the
        ranges came out 3.8 % long on DEV, with 0.75: +0.2 %). DINOv3 marks the body of a thing and leaves its foot row cold: with 0.75 its ranges
        were 6.3 % long on DEV (one patch row is 14.5 % of the range), so 1.2 is taken: a constant set on the DEV labels, which are by eye."""
        v = float(self.v[int(np.clip((r['i1'] - 1 + FOOT) * P, 0, len(self.v) - 1))]); return v, self.g['F_FOOT'] / max(1e-3, v - self.g['V_H'])

    def step(self, A, odo):
        """one picture: anomaly map + odometer -> the tracks to report: dict(id, z, lat, zs (evidence), s (px per metre), n (pictures seen), w_m, h_m, reg (this picture's region or None), new)"""
        self.k += 1; Z = self.zmap(A, odo); R = blobs(Z >= ZT, Z); self.Z = Z; used = set()
        for r in R: r['v'], r['z'] = self.foot(r); r['x'] = ((r['j0'] + r['j1']) / 2 - NC / 2) * PM; r['pl'] = odo + r['z']
        for tr in self.tracks:
            zt = tr['pl'] - odo; best = None
            for n, r in enumerate(R):
                if n in used or abs(r['pl'] - tr['pl']) > self.tol(zt) or abs(r['x'] - tr['x']) > LAT_M: continue
                if best is None or abs(r['pl'] - tr['pl']) < abs(R[best]['pl'] - tr['pl']): best = n
            if best is not None:
                r = R[best]; used.add(best); tr['hist'].append((self.k, odo, r['pl'], r['zmax'])); tr['hist'] = tr['hist'][-3 * WIN:]
                tr['pl'] = float(np.median([h[2] for h in tr['hist']])); tr['x'] += 0.3 * (r['x'] - tr['x']); tr['reg'] = r; tr['seen'] = self.k; tr['n'] += 1
            else: tr['reg'] = None
        for n, r in enumerate(R):
            if n not in used: self.nid += 1; self.tracks.append(dict(id=self.nid, pl=r['pl'], x=r['x'], hist=[(self.k, odo, r['pl'], r['zmax'])], reg=r, seen=self.k, n=1, conf=False, odo0=odo, k0=self.k))
        self.tracks = [t for t in self.tracks if self.k - t['seen'] <= (MISS if t['conf'] else 1) and t['pl'] - odo > self.g['F_FOOT'] / (717.0 - self.g['V_H'])]
        out = []
        for tr in self.tracks:
            z = tr['pl'] - odo; rec = [h for h in tr['hist'] if self.k - h[0] < WIN]
            if not tr['conf']:
                moved = odo - tr['odo0']; standing = len(tr['hist']) >= STAND and tr['hist'][-1][0] - tr['hist'][-STAND][0] == STAND - 1 and abs(tr['hist'][-1][1] - tr['hist'][-STAND][1]) < 0.3
                if (len(rec) >= HITS and moved >= MOVE * self.tol(z)) or standing: tr['conf'] = True; tr['kc'] = self.k
            if tr['conf'] and rec:
                r = tr['reg']; tr['w_m'], tr['h_m'] = ((r['j1'] - r['j0']) * PM, (r['i1'] - r['i0']) * PM) if r is not None else (tr.get('w_m', 0), tr.get('h_m', 0))
                out.append(dict(id=tr['id'], z=float(z), lat=float(tr['x']), zs=float(np.mean([h[3] for h in rec])), s=self.g['F_PX'] / max(z, 1.0), n=tr['n'], w_m=tr['w_m'], h_m=tr['h_m'], reg=r, new=tr['kc'] == self.k))
        return out

    def ellipse(self, r, uc):
        """the region in the PICTURE: ((cu, cv), (a, b) semi-axes px, angle deg, foot row, box x0 y0 x1 y1)"""
        o = (np.arange(4) + 0.5) / 4 * P; ii = (r['cells'][:, 0, None, None] * P + o[None, :, None]).repeat(4, 2).ravel(); jj = (r['cells'][:, 1, None, None] * P + o[None, None, :]).repeat(4, 1).ravel()
        v = np.interp(ii, np.arange(len(self.v)), self.v); s = np.interp(ii, np.arange(len(self.s)), self.s); u = np.interp(v, np.arange(len(uc)), uc) + (jj - NC * P / 2) / RES * s
        X = np.stack([u, v], 1); c = X.mean(0); C = np.cov((X - c).T) + 1e-6 * np.eye(2); w, V = np.linalg.eigh(C); a, b = 2 * 1.2247 * np.sqrt(w[1]), 2 * 1.2247 * np.sqrt(w[0])
        return (float(c[0]), float(c[1])), (float(a), float(b)), float(np.degrees(np.arctan2(V[1, 1], V[0, 1]))), float(v.max()), (float(u.min()), float(v.min()), float(u.max()), float(v.max()))


def crop_box(el, s):
    """today's crop (naming.Namer.box): a square 2.8 m wide whose centre lies 1 m above the foot; here the foot is the ellipse's lowest row and the column its centre"""
    (cu, cv), _, _, vf, _ = el; side = max(24.0, 2.8 * s); return (cu - side / 2, vf - s - side / 2, side)


def ring(crop, box, el):
    """the thin ring on a 224 px crop of `box`"""
    (cu, cv), (a, b), ang, _, _ = el; k = 224.0 / box[2]; out = crop.copy()
    cv2.ellipse(out, (int(round((cu - box[0]) * k)), int(round((cv - box[1]) * k))), (int(max(MIN_AX, RING * a * k + 2)), int(max(MIN_AX, RING * b * k + 2))), ang, 0, 360, RED, 2, cv2.LINE_AA); return out


def ring_box(crop, box, bx):
    """the same ring fitted to a label box (upper bound): highlight.ellipse_of's rule"""
    from variants import highlight as HL
    out = crop.copy(); ce, ax = HL.ellipse_of(box, bx); cv2.ellipse(out, ce, ax, 0, 0, 360, RED, 2, cv2.LINE_AA); return out


def el_iou(el, b):
    """(centre inside the label box, IoU of the ellipse's own bounding box with the label box)"""
    (cu, cv), (a, bb), ang, _, _ = el; t = math.radians(ang); hw = math.hypot(a * math.cos(t), bb * math.sin(t)); hh = math.hypot(a * math.sin(t), bb * math.cos(t)); e = (cu - hw, cv - hh, cu + hw, cv + hh)
    w = min(e[2], b[2]) - max(e[0], b[0]); h = min(e[3], b[3]) - max(e[1], b[1]); i = max(0.0, w) * max(0.0, h)
    return b[0] <= cu <= b[2] and b[1] <= cv <= b[3], i / max(1e-6, (e[2] - e[0]) * (e[3] - e[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


KCLS = ['person', 'bicycle', 'wheelchair', 'box', 'ladder', 'branch', 'gate', 'track furniture', 'clear track']; K_NN = 10


class Store:
    """labelled examples of frozen DINO region embeddings (dino16.py store; external DEV recordings only): k nearest neighbours by cosine,
    similarity-weighted votes -> (class, its share of the votes, share of the votes for ANY thing class = 'something is there')"""
    def __init__(self, path, leave=None):
        z = np.load(path, allow_pickle=True); keep = np.array([q != leave for q in z['src']]); self.X = z['X'].astype(np.float32)[keep]; self.y = z['y'][keep]

    def __call__(self, v):
        v = v / max(float(np.linalg.norm(v)), 1e-9); c = self.X @ v; o = np.argsort(-c)[:K_NN]; w = np.zeros(len(KCLS)); np.add.at(w, self.y[o], np.maximum(c[o], 0)); k = int(w.argmax()); t = max(float(w.sum()), 1e-9)
        return KCLS[k], float(w[k] / t), float(w[:-2].sum() / t)


def feats(zs, n, q=None):
    """the numbers of a confirmed track that carry evidence: its mean Z (capped at 15), how many pictures it has been seen in (log, capped at 100)
    and, with a store, the k-NN share for 'a thing' of its region's embedding"""
    return (min(float(zs), 15.0), math.log(min(max(float(n), 1.0), 100.0))) + (() if q is None else (float(q),))


def llr(T, zs, n, q=None):
    """evidence term of a confirmed track: a logistic fit on DEV (dino16.py llr; balanced classes, so its output is a log-likelihood ratio), capped at +-2.5"""
    f = feats(zs, n, q if len(T['w']) == 3 else None); return float(np.clip(sum(w * x for w, x in zip(T['w'], f)) + T['b'], -2.5, 2.5))


def install(V, table, kappa=0.5, every=3, fuse=False, store=None, clip_conf=True):
    """the detector as a parallel branch of a running v29-family variant (it reads the picture, the calibration and the PREVIOUS picture's rail
    mask, nothing else of the core): every confirmed track with no core row at its place becomes a row 'unknown obstacle', sources 'camera';
      confidence  prior (the solution's) + the track's evidence term (llr) + KAPPA x CLIP's size-binned LLR of the PLAIN crop (conf7's table);
      name        CLIP on the crop with the ring fitted to the region (size-weighted mean per track, the core's prompts and tau); unsure -> stays unknown;
      core row at the place (within max(5 m, 15 %)): a person row is left alone; another row keeps its confidence (fuse=True: + the evidence
      term if positive) and takes the ring's name if the core had none.
    store = file of dino16.py store: the k-NN 'thing' share of the region's embedding (mean over the track) joins the evidence term; the entries of the
            recording being played are left out. clip_conf=False: CLIP's plain-crop LLR is not added.
    The rows carry '_d16' = [source, mean Z, evidence term, CLIP term, (k-NN class, share)]."""
    import json, time
    from variants import highlight as HL, conf7
    from variants.naming import sbin
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = json.load(open(os.path.join(root, table), encoding='utf-8'))
    TC = json.load(open(os.path.join(root, V.conf7['table']), encoding='utf-8')) if getattr(V, 'conf7', None) else None
    dn = Dino(); f0 = V.frame; S = {}; lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4)); sg = lambda x: 1 / (1 + math.exp(-x))

    def frame(f):
        rows, ms = f0(f); t0 = time.perf_counter(); P_ = V.P; N = V.namer
        if S.get('p') is not V.p:                                                          # a new recording
            S.clear(); S.update(p=V.p, det=Detector(dict(V_H=P_.V_H, U_VP=P_.U_VP, F_PX=P_.F_PX, F_FOOT=P_.F_FOOT)), uc=None, mem={})
            if store: S['st'] = Store(os.path.join(root, store), leave=getattr(V, '_pksrc', None))
        det = S['det']; uc = S['uc']; m = f.get('rail'); img = f.get('image')
        if m is not None: c = centre(m >= 128, det.g); S['uc'] = c if c is not None else uc   # this picture's axis is for the NEXT picture
        if uc is None or img is None or img.shape[0] < 100: return rows, ms
        odo = V.p.ego.odo_at(f['time_ms']) if V.p.ego.ready() else 0.0; spd = V.p.ego.speed() if V.p.ego.ready() else 0.0; TR = []
        A = dn(strip(img, uc, det.g, (det.v, det.s, det.nr))); TR = det.step(A, odo)
        for t in TR:
            t['el'] = det.ellipse(t['reg'], uc) if t['reg'] is not None else None; t['key'] = t['id']; t['src'] = 'dino'
            if store and t['reg'] is not None and dn.F is not None:                    # the region's own embedding against the store: costs nothing more (the features are there)
                c = t['reg']['cells']; k, sh, q = S['st'](dn.F[c[:, 0], c[:, 1]].mean(0).cpu().numpy()); m = S['mem'].setdefault(t['key'], dict(e=None, e2=None, p2=None, o=None, u=None, seen=0)); m['q'] = m.get('q', []) + [q]; m['k'] = (k, sh)
        t1 = time.perf_counter(); new = []; todo = []
        for t in TR:
            rng = t['z'] - spd * P_.FRAME_LATENCY_MS / 1000.0; near = [r for r in rows if abs(r['range_m'] - rng) <= max(5.0, TOL_R * rng)]; r0 = min(near, key=lambda r: abs(r['range_m'] - rng)) if near else None
            if r0 is not None and r0['class'] == 'person': continue
            st = S['mem'].setdefault(t['key'], dict(e=None, e2=None, p2=None, o=None, u=None, seen=0)); st['seen'] += 1
            if t['el'] is not None and (st['e'] is None or (st['seen'] + hash(t['key'])) % every == 0):
                bx = crop_box(t['el'], t['s']); c = HL.cut(img, bx); todo.append((t, st, c, ring(c, bx, t['el'])))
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
            e = t['llr'] if 'llr' in t else llr(T, t['zs'], t['n'], float(np.mean(st['q'])) if st.get('q') else 0.5 if store else None); ec = 0.0; name = None
            if clip_conf and TC is not None and st['o'] is not None: b = sbin(t['s']); ec = kappa * (conf7.llr(TC, 'o', b, st['o']) + conf7.llr(TC, 'u', b, st['u']))
            if st['p2'] is not None: k = int(np.argmax(st['p2'])); name = N.names[k] if k < N.ncls and st['p2'][k] >= N.tau else None
            if r0 is not None:
                if name and r0['class'] in ('obstacle', 'unknown obstacle'): r0['class'] = name; r0['_d16n'] = t['src']
                if fuse and e > 0: r0['confidence'] = round(sg(lg(float(r0['confidence'])) + e), 3)
                continue
            rows.append({'id': f"{'d' if t['src'] == 'dino' else 'z'}{t['id']}", 'class': name or 'unknown obstacle', 'range_m': round(float(rng), 2), 'confidence': round(sg(P_.PRIOR_LOGODDS + e + ec), 3), 'sources': 'camera', 'lateral_m': round(float(t['lat']), 2),
                         '_d16': [t['src'], round(float(t.get('zs', 0.0)), 2), round(e, 2), round(ec, 2), st.get('k')], **({'_el': t['el']} if t['el'] is not None and getattr(V, 'keep_el', False) else {}), **({'_cp': True} if name == 'person' else {})})
        while len(rows) > 10:                                                               # the assignment's limit: the least confident new row goes first
            d = [r for r in rows if '_d16' in r]
            if not d: break
            rows.remove(min(d, key=lambda r: r['confidence']))
        t2 = time.perf_counter(); ms['dino'] = round(1e3 * (t1 - t0), 2); ms['dino_name'] = round(1e3 * (t2 - t1), 2); ms['total'] = round(ms['total'] + 1e3 * (t2 - t0), 2); return rows, ms
    V.frame = frame
