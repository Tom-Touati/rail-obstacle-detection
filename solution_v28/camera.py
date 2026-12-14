"""Camera side: semantic segmentation (Mask2Former, Mapillary Vistas) and the cues read from it.

Per frame:
  * follow the ego track's rail-mask band from the bottom row up (centre and width per row);
  * the horizon is the calibrated static one (a per-frame estimate from the band width was biased; see DECISIONS #9);
  * for a queried range Z: the ground row v = v_h + F/Z, the track centre there, and cues in a window around it
    from blobs whose foot row and size fit an object on the track at Z (person / other object), the rail band
    missing just beyond the foot point, and extra rail width (turnout).

Segmenter backends (environment variable PERCEPTION_SEG):
  m2f (default when torch + transformers import)  run the model on the frame now (the submission mode)
  cache:<dir>                                      read labels/<stem>.png and rail/<stem>.png written by
                                                   tools/rails/segment_rails.py with the same model and settings
                                                   (development only: fast local iteration)
  none                                             no camera evidence (radar only)
"""
import math
import os
import sys

import numpy as np

import params as P

# Mapillary Vistas v1.2 class ids (model config id2label)
RAIL, PERSON, BICYCLIST, MOTORCYCLIST, OTHER_RIDER = 12, 19, 20, 21, 22
BRIDGE = 16
ANIMAL = 1
VEHICLES = (52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62)
PERSONS = (PERSON, BICYCLIST, MOTORCYCLIST, OTHER_RIDER)
# classes that are background around a track (ground surfaces, sky, vegetation, far scenery)
BACKGROUND = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43,
              63, 64}
_bg_lut = np.zeros(256, bool); _bg_lut[list(BACKGROUND)] = True
_person_lut = np.zeros(256, bool); _person_lut[list(PERSONS)] = True

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'


class M2FSegmenter:
    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        self.torch = torch
        if P.REALTIME_SEG:
            torch.backends.cudnn.benchmark = True    # v17c: fixed input size, let cuDNN pick the fastest kernels
        self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.proc = AutoImageProcessor.from_pretrained(MODEL)
        m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(self.dev).eval()
        self.model = m.half() if self.dev == 'cuda' else m
        self.mean = torch.tensor(self.proc.image_mean, device=self.dev).view(1, 3, 1, 1) * 255
        self.std = torch.tensor(self.proc.image_std, device=self.dev).view(1, 3, 1, 1) * 255
        print(f'[perception] segmenter: {MODEL} on {self.dev}', file=sys.stderr)

    def __call__(self, frame):
        torch = self.torch
        img = frame['image'][:, :, ::-1]                       # BGR -> RGB
        H, W = img.shape[:2]
        if not P.REALTIME_SEG:
            return self.full_frame(img, H, W)
        # v17b: resize + normalise on the GPU (antialiased bilinear, as the image processor's PIL resize) instead of on the CPU
        x = torch.from_numpy(np.ascontiguousarray(img)).to(self.dev).permute(2, 0, 1)[None].float()
        x = torch.nn.functional.interpolate(x, size=(704, 1280), mode='bilinear', align_corners=False, antialias=True)
        pv = (x - self.mean) / self.std
        # v17 (real-time candidate, DECISIONS #42): segment only the band below resized row SEG_TOP_PX (original row
        # ~196): every cue is read below the horizon (~320-360). Same scale as before; the rows above are 0 (unused)
        top = P.SEG_TOP_PX
        o0 = int(round(top * H / 704))
        pv = pv[:, :, top:]
        with torch.no_grad():
            out = self.model(pixel_values=pv.half() if self.dev == 'cuda' else pv)
            # v17c: mask upsampling and combination in fp16 on the GPU (half the memory traffic of float32)
            dt = torch.float16 if self.dev == 'cuda' else torch.float32
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1].to(dt)
            masks = torch.nn.functional.interpolate(out.masks_queries_logits.to(dt), size=(H - o0, W), mode='bilinear',
                                                    align_corners=False).sigmoid()
            seg = torch.einsum('bqc,bqhw->bchw', cls, masks)[0].float()
            labels = np.zeros((H, W), np.uint8); rail = np.zeros((H, W), np.uint8)
            labels[o0:] = seg.argmax(0).to(torch.uint8).cpu().numpy()
            rail[o0:] = (seg[RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
        return labels, rail

    def full_frame(self, img, H, W):
        """v16's segmentation, unchanged (part v20 off)."""
        torch = self.torch
        inp = self.proc(images=np.ascontiguousarray(img), size={'height': 704, 'width': 1280}, return_tensors='pt')
        pv = inp['pixel_values'].to(self.dev)
        with torch.no_grad():
            out = self.model(pixel_values=pv.half() if self.dev == 'cuda' else pv)
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
            masks = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(H, W), mode='bilinear',
                                                    align_corners=False).sigmoid()
            seg = torch.einsum('bqc,bqhw->bchw', cls, masks)[0]
            labels = seg.argmax(0).to(torch.uint8).cpu().numpy()
            rail = (seg[RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
        return labels, rail


class CachedSegmenter:
    def __init__(self, d):
        from PIL import Image
        self.Image, self.d = Image, d
        print(f'[perception] segmenter: CACHE {d} (development mode, not for the submission)', file=sys.stderr)

    def __call__(self, frame):
        stem = f"{frame['index']:04d}_{frame['time_ms']}"
        lab = np.array(self.Image.open(os.path.join(self.d, 'labels', stem + '.png')))
        rail = np.array(self.Image.open(os.path.join(self.d, 'rail', stem + '.png')))
        return lab, rail


def make_segmenter():
    mode = os.environ.get('PERCEPTION_SEG', 'm2f')
    if mode == 'none':
        print('[perception] segmenter: none (radar only)', file=sys.stderr)
        return None
    if mode.startswith('cache:'):
        if os.environ.get('PERCEPTION_DEV') != '1':
            raise SystemExit('PERCEPTION_SEG=cache:... reads precomputed per-frame segmentation and is for development '
                             'only; set PERCEPTION_DEV=1 as well to confirm (never for the submission run)')
        return CachedSegmenter(mode[6:])
    try:
        return M2FSegmenter()
    except ImportError as e:
        print(f'[perception] segmenter unavailable ({e}); running radar only', file=sys.stderr)
        return None


def _runs(mask_row):
    d = np.diff(np.concatenate([[0], mask_row.astype(np.int8), [0]]))
    s = np.where(d == 1)[0]; e = np.where(d == -1)[0]
    return s, e                                    # [s, e) runs


class FrameView:
    """Everything read from one segmented frame."""

    def __init__(self, labels, rail, v_h=None):
        self.labels = labels
        self.rail = rail >= 128
        H = rail.shape[0]
        self.H = H
        self.centre = np.full(H, np.nan)           # track band centre per row
        self.width = np.full(H, np.nan)            # track band width per row (px)
        self.corridor_px = np.full(H, np.nan)      # rail pixels within +-2.5 band widths of the centre
        self._follow_track()
        # per-frame horizon from the band width was tried and rejected: the mask edge adds a constant width,
        # biasing it 10-20 px high (DECISIONS.md #9). The calibrated static horizon is used.
        # horizon of the ground ahead: calibrated static value, shifted with the INS pitch when given (the train on a
        # grade sees the flatter ground ahead lower in the image; solution/pitch_row_model.json, DECISIONS #19)
        self.v_h = P.V_H if v_h is None else v_h
        found = np.where(np.isfinite(self.centre))[0]
        self.top_row = int(found.min()) if len(found) else H
        dv = self.top_row - self.v_h
        self.reach_m = P.F_TIMES_H / dv if dv > 0.5 else 5000.0

    def _follow_track(self):
        v_stop = int(P.V_H) + 2
        prev_c, prev_w, miss = None, None, 0
        # v17d: run starts / ends of every row from one vectorised pass (same runs as _runs per row)
        d = np.diff(np.pad(self.rail.astype(np.int8), ((0, 0), (1, 1))), axis=1)
        rs, cs = np.nonzero(d == 1); re_, ce_ = np.nonzero(d == -1)
        b_s = np.searchsorted(rs, np.arange(self.H + 1)); b_e = np.searchsorted(re_, np.arange(self.H + 1))
        cs_l, ce_l, bs_l, be_l = cs.tolist(), ce_.tolist(), b_s.tolist(), b_e.tolist()   # plain Python: rows hold few runs
        rail = self.rail
        for v in range(self.H - 1, v_stop, -1):
            s, e = cs_l[bs_l[v]:bs_l[v + 1]], ce_l[be_l[v]:be_l[v + 1]]
            if not s:
                miss += 1
                if miss > 25 and prev_c is not None and v < self.H - 200:
                    break
                continue
            c = [(a + b - 1) / 2.0 for a, b in zip(s, e)]
            w = [float(b - a) for a, b in zip(s, e)]
            exp_w = P.RAIL_BAND_W * (v - P.V_H) / P.CAM_H
            if prev_c is None:
                # bottom rows: the run closest to the rail vanishing point column with a plausible width
                score = [abs(ci - P.U_VP) + 2 * abs(wi - exp_w) for ci, wi in zip(c, w)]
                k = min(range(len(score)), key=score.__getitem__)
                if w[k] < 0.3 * exp_w:
                    continue
            else:
                tol = max(4.0, 0.5 * prev_w)
                k = min(range(len(c)), key=lambda j: abs(c[j] - prev_c))
                if abs(c[k] - prev_c) > tol + 2 * miss:
                    miss += 1
                    if miss > 25:
                        break
                    continue
            self.centre[v], self.width[v] = c[k], w[k]
            lo, hi = int(c[k] - 2.5 * max(w[k], 2)), int(c[k] + 2.5 * max(w[k], 2)) + 1
            self.corridor_px[v] = rail[v, max(0, lo):hi].sum()
            prev_c, prev_w, miss = c[k], w[k], 0

    def _horizon(self):
        """Row where the band width extrapolates to zero, fitted on rows ~30-150 m ahead."""
        v = np.arange(self.H)
        a, b = int(P.V_H + P.F_TIMES_H / 150), min(self.H - 1, int(P.V_H + P.F_TIMES_H / 30))
        sel = (v >= a) & (v <= b) & np.isfinite(self.width)
        if sel.sum() < 40:
            return P.V_H
        x, y = v[sel].astype(float), self.width[sel]
        for _ in range(3):                         # least squares with outlier rejection (turnouts widen the band)
            A = np.stack([x, np.ones_like(x)], 1)
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            r = y - A @ coef
            keep = np.abs(r) <= max(2.0, 2.5 * np.median(np.abs(r)))
            if keep.all():
                break
            x, y = x[keep], y[keep]
        if coef[0] <= 0:
            return P.V_H
        vh = -coef[1] / coef[0]
        return float(vh) if abs(vh - P.V_H) < 15 else P.V_H

    def horizon_from_width(self):
        """v16 drift tracker input: horizon from the band width alone (calibrated slope and offset, solution/band_width.json):
        each band row 30-150 m ahead gives v - (w - c) / k; median over rows. Biased by a constant (mask edges); only its
        change is used (DECISIONS #41)."""
        v = np.arange(self.H)
        a, b = int(P.V_H + P.F_TIMES_H / 150), min(self.H - 1, int(P.V_H + P.F_TIMES_H / 30))
        sel = (v >= a) & (v <= b) & np.isfinite(self.width)
        if sel.sum() < 40:
            return None
        return float(np.median(v[sel] - (self.width[sel] - P.BW_C_PX) / P.BW_SLOPE))

    def set_horizon(self, v_h):
        self.v_h = v_h
        dv = self.top_row - self.v_h
        self.reach_m = P.F_TIMES_H / dv if dv > 0.5 else 5000.0

    def row_of(self, Z):
        """Image row of the FOOT of an object standing on the ballast at range Z (F for the ballast plane)."""
        return self.v_h + P.F_FOOT / max(Z, 1.0)

    def range_of_row(self, v):
        """Range of a foot point on the ballast seen at row v."""
        dv = v - self.v_h
        return P.F_FOOT / dv if dv > 0.5 else float('inf')

    def centre_at(self, v):
        vi = int(round(v))
        if 0 <= vi < self.H and np.isfinite(self.centre[vi]):
            return float(self.centre[vi]), True
        found = np.where(np.isfinite(self.centre))[0]
        if len(found) < 10:
            return P.U_VP, False
        top = found[:40]                             # 40 farthest rows where the band was followed
        A = np.stack([top.astype(float), np.ones(len(top))], 1)
        coef, *_ = np.linalg.lstsq(A, self.centre[top], rcond=None)
        return float(coef[0] * v + coef[1]), False

    def _components(self):
        """Blobs near the followed track, computed once per frame: connected non-background segments ("thing") and,
        separately, connected person-labelled segments (a person is often merged with a pole or tripod behind it in
        the first set). Each person blob carries the id of the thing blob that contains it, so the exclusive
        assignment treats them as one object."""
        if hasattr(self, '_comps'):
            return self._comps
        import cv2
        # v17d: label only the rows that can hold a blob (the sky rows above V_H - 40 were already cleared before);
        # stats are shifted back to full-image rows, so the blobs are the same
        r0 = int(P.V_H) - 40
        lab = self.labels[r0:]
        thing = ~_bg_lut[lab]
        n, cc, st, ce = cv2.connectedComponentsWithStats(thing.astype(np.uint8), 8)
        pm = _person_lut[lab].astype(np.uint8)
        pn, pcc, pst, pce = cv2.connectedComponentsWithStats(pm, 8)
        st = st.copy(); st[:, 1] += r0; ce = ce.copy(); ce[:, 1] += r0
        pst = pst.copy(); pst[:, 1] += r0; pce = pce.copy(); pce[:, 1] += r0
        cc_full = cc; pcc_full = pcc
        comps = []

        def add(kind, key, x, y, w, h, a, ucen, person_frac):
            vb = y + h - 1
            if vb <= self.v_h + 1 or h < 3:
                return
            Z = self.range_of_row(vb)
            uc, on = self.centre_at(vb)
            lat = (ucen - uc) * Z / P.F_PX
            if abs(lat) > P.CORRIDOR_HALF_M or (w * Z / P.F_PX) > 6.0:   # off the corridor, or wider than 6 m (structure)
                return
            if callable(person_frac):                       # v17d: computed only for blobs that pass the filters
                person_frac = person_frac()
            comps.append(dict(k=key, kind=kind, v=vb, top=y, h=h, w=w, u=float(ucen), Z=Z, lat=lat, area=int(a),
                              person_frac=person_frac))

        vb_min = self.v_h + 1
        keep = np.nonzero((st[1:, 3] >= 3) & (st[1:, 1] + st[1:, 3] - 1 > vb_min))[0] + 1   # same tests as add(), vectorised
        for k in keep:
            x, y, w, h, a = st[k]; yl = y - r0
            pf = (lambda x=x, yl=yl, w=w, h=h, a=a, k=k:
                  float((pm[yl:yl + h, x:x + w].astype(bool) & (cc_full[yl:yl + h, x:x + w] == k)).sum()) / max(1, a))
            add('thing', int(k), x, y, w, h, a, ce[k][0], pf)
        pkeep = np.nonzero((pst[1:, 3] >= 3) & (pst[1:, 1] + pst[1:, 3] - 1 > vb_min))[0] + 1
        for k in pkeep:
            x, y, w, h, a = pst[k]; yl = y - r0
            ys, xs = np.nonzero(pcc_full[yl:yl + h, x:x + w] == k)
            parent = int(cc_full[yl + ys[-1], x + xs[-1]])          # thing blob containing this person blob
            add('person', parent, x, y, w, h, a, pce[k][0], 1.0)
        self._comps = comps
        return comps

    @staticmethod
    def row_tol(Z):
        """Foot-row tolerance (px): 2 sd of horizon jitter, the grade allowance, and the rows spanned by the range gate."""
        return 2 * P.HORIZON_SD_PX + P.GRADE_TOL_PX + P.F_TIMES_H * max(5.0, 0.03 * Z) / (Z * Z)

    def candidates(self, Z):
        """Blobs whose foot row and height fit an object standing on the track at range Z."""
        v0 = self.row_of(Z)
        hp = P.F_PX * P.PERSON_H_M / Z
        tol = self.row_tol(Z)
        out = []
        for c in self._components():
            dv = c['v'] - v0
            ratio = c['h'] / hp
            if ratio < 0.25 or ratio > 2.0:
                continue
            if abs(dv) <= tol or (c['v'] >= self.H - 2 and v0 >= self.H - 2):
                out.append(dict(c, dv=dv, ratio=ratio, score=abs(dv) / tol))
            # A "lower part hidden" match (top row fits a person at Z) was tried and removed: a farther person's top
            # row fits it too (audit M16). Hidden objects rely on the radar floor and the blocked-view rule instead.
        return out

    def occluded(self, Z):
        """True if a nearer object on the corridor covers the spot where something at range Z would stand."""
        v0 = self.row_of(Z)
        hp = P.F_PX * P.PERSON_H_M / Z
        tol = self.row_tol(Z)
        u0, _ = self.centre_at(v0)
        for c in self._components():
            if c['kind'] == 'thing' and c['v'] > v0 + tol and c['top'] < v0 - 0.3 * hp and abs(c['u'] - u0) < c['w'] / 2.0 + 0.5 * P.F_PX / Z:
                return True
        return False

    def cues(self, Z, assigned=None):
        """Cue values for something standing on the track at range Z (m from the camera).
        assigned: blobs given to this object by the exclusive assignment (perception.py); None = all candidates."""
        v0 = self.row_of(Z)
        hp = P.F_PX * P.PERSON_H_M / Z
        if v0 >= self.H + 0.5 * hp or v0 <= self.v_h + 1:
            return None
        u0, on_mask = self.centre_at(v0)
        blobs = self.candidates(Z) if assigned is None else assigned
        person = max([min(1.0, b['ratio']) for b in blobs if b['person_frac'] >= 0.5] or [0.0])
        thing = max([min(1.0, b['ratio']) for b in blobs] or [0.0])
        # rail band missing in the rows just beyond the foot point (what a body on the track hides)
        g0, g1 = int(max(self.v_h + 2, v0 - 0.8 * hp)), int(min(self.H, v0))
        rows = np.arange(g0, g1)
        rows = rows[rows - self.v_h > P.F_TIMES_H / 450.0]   # only rows the mask normally reaches (rail plane)
        # only a HOLE counts (the band continues beyond the window); where the band simply ends (reach, turnout)
        # the gap is unknown
        hole = self.top_row < g0 - 2
        gap = float(np.mean(~np.isfinite(self.centre[rows]))) if (len(rows) >= 2 and hole) else None
        # extra rail width around the foot point (turnout / crossing / parallel track)
        dv = max(2, int(0.1 * (v0 - self.v_h)))
        wr = self.corridor_px[int(max(0, v0 - dv)):int(min(self.H, v0 + dv + 1))]
        exp_w = P.RAIL_BAND_W * (v0 - self.v_h) / P.CAM_H
        width_ratio = float(np.nanmedian(wr) / exp_w) if np.isfinite(wr).any() and exp_w > 1 else None
        best = max(blobs, key=lambda b: (b['person_frac'] >= 0.5, b['ratio']), default=None)
        return dict(v0=v0, u0=u0, on_mask=on_mask, hp=hp, person=person, thing=thing, gap=gap,
                    width_ratio=width_ratio, reach_m=self.reach_m, v_h=self.v_h,
                    lateral=best['lat'] if best is not None else None, n_blobs=len(blobs),
                    occluded=(not blobs) and self.occluded(Z))

    def person_blobs(self):
        """Connected person-labelled blobs whose foot point lies on the followed track band (camera-only cue)."""
        import cv2
        m = _person_lut[self.labels].astype(np.uint8)
        n, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
        out = []
        for i in range(1, n):
            x, y, w, h, a = stats[i]
            vb = y + h - 1
            if h < 6 or vb <= self.v_h + 1:
                continue
            Z = self.range_of_row(vb)
            uc, on = self.centre_at(vb)
            lat = ((x + w / 2.0) - uc) * Z / P.F_PX
            out.append(dict(Z=Z, lat=lat, h=h, on_mask=on, v=vb, u=x + w / 2.0))
        return out
