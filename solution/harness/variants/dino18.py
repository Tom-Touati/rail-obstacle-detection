"""The class-agnostic DINOv3 strip detector: anomaly terms on the strip's patch embeddings, running levels, regions and tracks along the line.

Spec 'any:c2-8+b2-8@5' (the one in use; RESULTS.md 18.2, set on external DEV, false tracks of the ride stay at 0):
  cA-B   continuity: 1 - the largest cosine to the patches A..B rows before or beyond, sideways shift up to 1 + rows / 3 columns
  bA-B   the same, only the rows BEFORE the patch (nearer to the train);  yA-B only the rows beyond.
  @Z     a term's own hot level (its Z is scaled so that Z reads as the common level ZT).
  any    every term cuts its own regions; a later term's region is dropped where it touches an earlier one's.
Level: per patch cell (row +-1, column) the median and robust spread (1.4826 MAD, floor SIG0) of the last BUF_N strips (one per BUF_M metres);
Z is then averaged over the last AVG pictures, each read where the same place of the line stood then (the train's motion is known).
Track: regions are kept in line coordinates (odometer + foot distance, lateral metres); CONFIRMED when seen HITS of the last WIN pictures
while the train moved at least MOVE x the place tolerance (a thing fixed in the picture cannot do that), or STAND pictures in a row standing."""
import os

import numpy as np

from variants import dino16 as D


def parse(spec):
    """'any:c2-8+b2-8@5' -> [(kind, A, B, own level or None)]"""
    comb, terms = spec.split(':'); assert comb == 'any', spec
    out = []
    for t in terms.split('+'):
        t, zt = t.split('@') if '@' in t else (t, None)
        a, b = t[1:].split('-'); out.append((t[0], int(a), int(b), zt and float(zt)))
    return out


class Dino18:
    """strip -> its unit patch embeddings (rows, 15, d) as numpy; .F keeps the tensor for the k-NN store. On the GPU if there is one, fp16."""
    def __init__(self):
        import torch
        from transformers import AutoModel
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.m = AutoModel.from_pretrained(os.path.expanduser(os.environ.get('D16_V3', 'facebook/dinov3-vits16-pretrain-lvd1689m'))).to(self.dev).eval()
        if self.dev == 'cuda': self.m = self.m.half()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)

    def __call__(self, st):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(st[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): h = self.m(pixel_values=x.half() if self.dev == 'cuda' else x).last_hidden_state[0].float()
        self.F = t.nn.functional.normalize(h[5:], dim=-1).view(st.shape[0] // D.P, st.shape[1] // D.P, -1)      # skip the class token and 4 registers
        return self.F.cpu().numpy()


class Level:
    """the running clear-track level of one anomaly term and the place mean"""
    def __init__(self, det):
        self.d = det; self.odo = []; self.A = []; self.zh = []

    def zmap(self, A, odo):
        d = self.d; nr = d.nr
        if len(self.A) < D.BUF_MIN: Z = np.zeros_like(A)
        else:
            B = np.stack(self.A); B = np.concatenate([B, B[:, np.r_[0, 0:nr - 1]], B[:, np.r_[1:nr, nr - 1]]]); med = np.median(B, 0); sp = np.maximum(1.4826 * np.median(np.abs(B - med), 0), D.SIG0); Z = (A - med) / sp
        if not self.odo or len(self.A) < D.BUF_MIN or abs(odo - self.odo[-1]) >= D.BUF_M:
            self.A = (self.A + [A])[-D.BUF_N:]; self.odo = (self.odo + [float(odo)])[-D.BUF_N:]
        acc = Z.copy(); n = np.ones(nr)                                                    # mean over the last AVG pictures, each read where the same place of the line stood then
        for o_, Zp in self.zh:
            zp = d.zc + (odo - o_); ok = zp <= d.zc[0]; q = np.interp(zp, d.zc[::-1], np.arange(nr)[::-1]); i0 = np.clip(np.floor(q).astype(int), 0, nr - 2); f = (q - i0)[:, None]
            acc += ok[:, None] * ((1 - f) * Zp[i0] + f * Zp[i0 + 1]); n += ok
        self.zh.append((odo, Z)); self.zh = self.zh[-(D.AVG - 1):]; return acc / n[:, None]


class Multi:
    def __init__(self, g, spec):
        self.g = g; self.v, self.s, self.nr = D.geometry(g); self.tracks = []; self.nid = 0; self.k = -1
        self.zc = g['F_FOOT'] / np.maximum(self.v[np.arange(self.nr) * D.P + D.P // 2] - g['V_H'], 1e-3)      # distance of the middle of every patch row
        self.terms = parse(spec); self.lev = [Level(self) for _ in self.terms]; self.masks = {}

    def tol(self, z): return max(D.TOL_M, D.TOL_R * z)

    def mask(self, kind, a, b, nr, nc):
        k = (kind, a, b, nr, nc)
        if k not in self.masks:
            dk = np.arange(nr)[None, :] - np.arange(nr)[:, None]; ad = np.abs(dk); dj = np.abs(np.arange(nc)[:, None] - np.arange(nc)[None, :])          # dk > 0: the other row is nearer to the train (row 0 = far)
            ok = (ad >= a) & (ad <= b) & ((dk > 0) if kind == 'b' else (dk < 0) if kind == 'y' else True)
            self.masks[k] = (ok[:, None, :, None] & (dj[None, :, None, :] <= (1 + ad // 3)[:, None, :, None])).reshape(nr * nc, nr * nc)
        return self.masks[k]

    def zmaps(self, F, odo):
        """per term: its anomaly map -> Z against its running level, scaled to the common level"""
        nr, nc, d = F.shape; X = F.reshape(-1, d); S = X @ X.T; out = []
        for (kind, a, b, zt), lev in zip(self.terms, self.lev):
            m = self.mask(kind, a, b, nr, nc); A = 1.0 - np.where(m, S, -1.0).max(1); A[~m.any(1)] = 0.0
            Z = lev.zmap(A.reshape(nr, nc).astype(np.float32), odo); out.append(Z * (D.ZT / zt) if zt else Z)
        return out

    def regions(self, Zs):
        """connected hot patches (8-neighbours) of every term; not rail-like (one patch wide, more than 3 long), centre within CLEAR_M of our axis"""
        import cv2
        out = []; taken = np.zeros(Zs[0].shape, bool)
        for Z in Zs:
            n, lab, st, _ = cv2.connectedComponentsWithStats((Z >= D.ZT).astype(np.uint8), connectivity=8)
            for k in range(1, n):
                j0, i0, w, h, area = st[k]
                if area < D.MIN_PATCH or (w == 1 and h > 3): continue
                if abs((j0 + w / 2 - D.NC / 2) * D.PM) > D.CLEAR_M: continue
                ii, jj = np.nonzero(lab == k); c = np.stack([ii, jj], 1)
                if taken[c[:, 0], c[:, 1]].any(): continue
                out.append(dict(i0=int(i0), i1=int(i0 + h), j0=int(j0), j1=int(j0 + w), zmax=float(Z[ii, jj].max()), cells=c))
                taken[max(0, int(i0) - 1):int(i0 + h) + 1, max(0, int(j0) - 1):int(j0 + w) + 1] = True
        return out

    def foot(self, r):
        """picture row and distance of a region's foot, FOOT patch heights below the top of its lowest patch row"""
        v = float(self.v[int(np.clip((r['i1'] - 1 + D.FOOT) * D.P, 0, len(self.v) - 1))]); return v, self.g['F_FOOT'] / max(1e-3, v - self.g['V_H'])

    def step(self, F, odo):
        """one picture: the strip's unit patch embeddings (rows, 15, d) + odometer -> the confirmed tracks:
        dict(id, z, lat, zs (mean Z of the last WIN regions), s (px per metre), n (pictures seen), w_m, h_m, reg (this picture's region or None))"""
        self.k += 1; R = self.regions(self.zmaps(F, odo)); used = set()
        for r in R: r['z'] = self.foot(r)[1]; r['x'] = ((r['j0'] + r['j1']) / 2 - D.NC / 2) * D.PM; r['pl'] = odo + r['z']
        for tr in self.tracks:
            zt = tr['pl'] - odo; best = None
            for n, r in enumerate(R):
                if n in used or abs(r['pl'] - tr['pl']) > self.tol(zt) or abs(r['x'] - tr['x']) > D.LAT_M: continue
                if best is None or abs(r['pl'] - tr['pl']) < abs(R[best]['pl'] - tr['pl']): best = n
            if best is not None:
                r = R[best]; used.add(best); tr['hist'].append((self.k, odo, r['pl'], r['zmax'])); tr['hist'] = tr['hist'][-3 * D.WIN:]
                tr['pl'] = float(np.median([h[2] for h in tr['hist']])); tr['x'] += 0.3 * (r['x'] - tr['x']); tr['reg'] = r; tr['seen'] = self.k; tr['n'] += 1
            else: tr['reg'] = None
        for n, r in enumerate(R):
            if n not in used: self.nid += 1; self.tracks.append(dict(id=self.nid, pl=r['pl'], x=r['x'], hist=[(self.k, odo, r['pl'], r['zmax'])], reg=r, seen=self.k, n=1, conf=False, odo0=odo))
        self.tracks = [t for t in self.tracks if self.k - t['seen'] <= (D.MISS if t['conf'] else 1) and t['pl'] - odo > self.g['F_FOOT'] / (717.0 - self.g['V_H'])]
        out = []
        for tr in self.tracks:
            z = tr['pl'] - odo; rec = [h for h in tr['hist'] if self.k - h[0] < D.WIN]
            if not tr['conf']:
                moved = odo - tr['odo0']; standing = len(tr['hist']) >= D.STAND and tr['hist'][-1][0] - tr['hist'][-D.STAND][0] == D.STAND - 1 and abs(tr['hist'][-1][1] - tr['hist'][-D.STAND][1]) < 0.3
                if (len(rec) >= D.HITS and moved >= D.MOVE * self.tol(z)) or standing: tr['conf'] = True
            if tr['conf'] and rec:
                r = tr['reg']; tr['w_m'], tr['h_m'] = ((r['j1'] - r['j0']) * D.PM, (r['i1'] - r['i0']) * D.PM) if r is not None else (tr.get('w_m', 0), tr.get('h_m', 0))
                out.append(dict(id=tr['id'], z=float(z), lat=float(tr['x']), zs=float(np.mean([h[3] for h in rec])), s=self.g['F_PX'] / max(z, 1.0), n=tr['n'], w_m=tr['w_m'], h_m=tr['h_m'], reg=r))
        return out
