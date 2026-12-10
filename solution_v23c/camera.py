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
        self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.proc = AutoImageProcessor.from_pretrained(MODEL)
        m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(self.dev).eval()
        self.model = m.half() if self.dev == 'cuda' else m
        print(f'[perception] segmenter: {MODEL} on {self.dev}', file=sys.stderr)

    def __call__(self, frame):
        torch = self.torch
        img = frame['image'][:, :, ::-1]                       # BGR -> RGB
        H, W = img.shape[:2]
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


class OwnTrack:
    """Causal state of the own-track model (v23): the centre-line coefficients of the previous frames. Kept by the
    Perception object and passed to every FrameView; None = no memory (external single-frame tests)."""

    def __init__(self):
        self.theta = None            # (A, B, C) of u(v) = U_VP + A d / 300 + B + 30 C / d, in px
        self.frames = 0
        self.fallback = 0            # frames that used the v16 follower unchanged (no model available)


class FrameView:
    """Everything read from one segmented frame."""

    def __init__(self, labels, rail, v_h=None, track=None):
        self.labels = labels
        self.rail = rail >= 128
        H = rail.shape[0]
        self.H = H
        self.centre = np.full(H, np.nan)           # own-track centre per row (v23: centroid of the own-track overlap)
        self.width = np.full(H, np.nan)            # own-track width per row (px)
        self.corridor_px = np.full(H, np.nan)      # v16: rail pixels within +-2.5 widths; v23: own overlap + contiguous excess
        self.excess_px = np.zeros(H)               # v23: mask pixels of a branch merged into the own track (contiguous excess)
        self.own_ok = False                        # v23: the own-track model was available for this frame
        self.turnout_zones = []                    # v23: [(Z_near, Z_far)] from the contiguous excess
        self._uhat = None
        # per-frame horizon from the band width was tried and rejected: the mask edge adds a constant width,
        # biasing it 10-20 px high (DECISIONS.md #9). The calibrated static horizon is used.
        # horizon of the ground ahead: calibrated static value, shifted with the INS pitch when given (the train on a
        # grade sees the flatter ground ahead lower in the image; solution/pitch_row_model.json, DECISIONS #19)
        self.v_h = P.V_H if v_h is None else v_h
        self._vh_fit = self.v_h
        self._follow_track()
        if P.OT_ENABLE:
            self._own_track(track)
            if track is not None:
                track.frames += 1
                track.fallback += 0 if self.own_ok else 1
        found = np.where(np.isfinite(self.centre))[0]
        self.top_row = int(found.min()) if len(found) else H
        dv = self.top_row - self.v_h
        self.reach_m = P.F_TIMES_H / dv if dv > 0.5 else 5000.0

    def _follow_track(self):
        v_stop = int(P.V_H) + 2
        prev_c, prev_w, miss = None, None, 0
        for v in range(self.H - 1, v_stop, -1):
            s, e = _runs(self.rail[v])
            if len(s) == 0:
                miss += 1
                if miss > 25 and prev_c is not None and v < self.H - 200:
                    break
                continue
            c, w = (s + e - 1) / 2.0, (e - s).astype(float)
            exp_w = P.RAIL_BAND_W * (v - P.V_H) / P.CAM_H
            if prev_c is None:
                # bottom rows: the run closest to the rail vanishing point column with a plausible width
                score = np.abs(c - P.U_VP) + 2 * np.abs(w - exp_w)
                k = int(np.argmin(score))
                if w[k] < 0.3 * exp_w:
                    continue
            else:
                tol = max(4.0, 0.5 * prev_w)
                k = int(np.argmin(np.abs(c - prev_c)))
                if abs(c[k] - prev_c) > tol + 2 * miss:
                    miss += 1
                    if miss > 25:
                        break
                    continue
            self.centre[v], self.width[v] = c[k], w[k]
            lo, hi = int(c[k] - 2.5 * max(w[k], 2)), int(c[k] + 2.5 * max(w[k], 2)) + 1
            self.corridor_px[v] = self.rail[v, max(0, lo):hi].sum()
            prev_c, prev_w, miss = c[k], w[k], 0

    def _own_track(self, track):
        """v23 (eval/out/turnout_prereg.md section 1): fit the own track from the well-seen rows of the follower and the
        previous frames, extrapolate it over the whole image, and keep only the mask inside it (the own-track overlap).
        What the mask has beyond the own band and touches it is the contiguous excess = a branch merging in (turnout)."""
        H, W = self.H, self.rail.shape[1]
        d = np.arange(H, dtype=float) - self.v_h
        wexp = P.RAIL_BAND_W * np.maximum(d, 0.0) / P.CAM_H
        with np.errstate(invalid='ignore'):
            fin = np.isfinite(self.centre) & (d >= 8)
            single = fin & (self.width >= P.OT_W_MIN_RATIO * wexp) & (self.width <= P.OT_W_MAX_RATIO * wexp)
        have = track is not None and track.theta is not None
        theta_p = track.theta if have else np.zeros(3)
        npw = P.OT_N_PRIOR if have else P.OT_N_PRIOR_FIRST
        theta = None
        idx = np.nonzero(single)[0]
        if len(idx) >= P.OT_MIN_INLIERS:
            dd = d[idx]
            X = np.stack([dd / 300.0, np.ones_like(dd), 30.0 / dd], 1)
            y = self.centre[idx] - P.U_VP
            m = np.ones(len(idx), bool)
            th = theta_p
            for _ in range(3):
                th = np.linalg.solve(X[m].T @ X[m] + npw * np.eye(3), X[m].T @ y[m] + npw * theta_p)
                r = y - X @ th
                mad = np.median(np.abs(r[m] - np.median(r[m])))
                m2 = np.abs(r) <= max(P.OT_REJECT_MIN_PX, P.OT_REJECT_K * 1.4826 * mad)
                if m2.sum() < P.OT_MIN_INLIERS:
                    break
                m = m2
            if int(m.sum()) >= P.OT_MIN_INLIERS:
                theta = th
                if track is not None:
                    track.theta = th
        if theta is None:
            if not have:
                return                                  # no model: the v16 follower output stays as it is
            theta = track.theta                         # not enough well-seen rows this frame: the previous frame's model
        d2 = np.maximum(d, 2.0)
        uhat = P.U_VP + theta[0] * d2 / 300.0 + theta[1] + theta[2] * 30.0 / d2
        self._uhat, self._vh_fit, self.own_ok = uhat, self.v_h, True
        half = 0.5 * (1.0 + P.OT_MARGIN) * wexp + P.OT_EDGE_PX
        gap = P.OT_CONTIG_GAP * wexp
        ring = P.OT_RING_W * wexp
        centre, width, corr = self.centre.copy(), self.width.copy(), self.corridor_px.copy()
        exc = np.zeros(H)
        side = np.zeros(H, int)
        with np.errstate(invalid='ignore'):
            finite = np.isfinite(centre) & (d >= 2)
            keep = (finite & (width >= P.OT_W_MIN_RATIO * wexp) & (width <= P.OT_W_MAX_RATIO * wexp)
                    & (np.abs(centre - uhat) <= half))
        corr[keep] = width[keep]                        # a single-track run on the model: as v16 had it, no excess
        found = np.nonzero(np.isfinite(self.centre))[0]
        top = int(found.min()) if len(found) else H
        todo = np.nonzero((finite & ~keep) | (~np.isfinite(centre) & (np.arange(H) >= top) & (d >= 2)))[0]
        if len(todo):
            # all rows at once: run starts / ends of the rail mask in the rows to process (vectorised; same arithmetic as a per-row loop)
            sub = np.zeros((len(todo), W + 2), np.int8)
            sub[:, 1:-1] = self.rail[todo]
            dd = np.diff(sub, axis=1)
            rs, cs = np.nonzero(dd == 1)                # run starts (row index into todo, column)
            re_, ce = np.nonzero(dd == -1)              # run ends (exclusive), same order
            vv = todo[rs]
            lo_b, hi_b = (uhat - half)[vv], (uhat + half)[vv]
            gap_r, rlo, rhi = gap[vv], (uhat - ring)[vv], (uhat + ring)[vv]
            sf, ef = cs.astype(float), ce.astype(float)
            ovl = np.clip(np.minimum(ef, hi_b) - np.maximum(sf, lo_b), 0.0, None)
            cen_w = (np.maximum(sf, lo_b) + np.minimum(ef, hi_b)) / 2.0 * ovl
            touch = (ef > lo_b - gap_r) & (sf < hi_b + gap_r)
            contig_r = np.where(touch, np.clip(ef, rlo, rhi) - np.clip(sf, rlo, rhi), 0.0)
            n = len(todo)
            ov = np.bincount(rs, ovl, n); cw = np.bincount(rs, cen_w, n); ct = np.bincount(rs, contig_r, n)
            left_r = np.where(touch & (sf < lo_b), np.clip(np.minimum(ef, lo_b), rlo, rhi) - np.clip(sf, rlo, rhi), 0.0)
            right_r = np.where(touch & (ef > hi_b), np.clip(ef, rlo, rhi) - np.clip(np.maximum(sf, hi_b), rlo, rhi), 0.0)
            exl = np.bincount(rs, np.maximum(left_r, 0.0), n); exr = np.bincount(rs, np.maximum(right_r, 0.0), n)
            good = (ov >= P.OT_F_MIN * wexp[todo]) & (ov > 0)
            gv = todo[good]
            centre[gv], width[gv] = cw[good] / ov[good], ov[good]
            exc[gv] = np.maximum(0.0, ct[good] - ov[good])
            side[gv] = np.where(exr[good] > exl[good], 1, -1)
            corr[gv] = ov[good] + exc[gv]
            bv = todo[~good]
            centre[bv] = width[bv] = corr[bv] = np.nan
        # walk on above the follower's last row while the own band is still in the mask (v16's stop rule: 25 missed rows)
        r, miss = top - 1, 0
        v_stop = int(self.v_h) + 2
        while r > v_stop and miss <= 25:
            if wexp[r] >= 4.0:
                lo_i, hi_i = int(max(0, uhat[r] - half[r])), int(min(W, uhat[r] + half[r])) + 1
                seg = self.rail[r, lo_i:hi_i]
                ov = float(seg.sum())
                if ov >= P.OT_F_MIN * wexp[r]:
                    xs = np.nonzero(seg)[0] + lo_i
                    centre[r], width[r], corr[r] = float(xs.mean()), ov, ov
                    miss = 0
                    r -= 1
                    continue
            miss += 1
            r -= 1
        if P.NARROW_KEEP:                               # I2: v16's narrow single run inside the own band stays as v16 had it
            with np.errstate(invalid='ignore'):
                nar = (np.isfinite(self.centre) & (d >= 2) & (self.width < P.OT_W_MIN_RATIO * wexp) & (np.abs(self.centre - uhat) <= half))
            centre[nar], width[nar], corr[nar], exc[nar] = self.centre[nar], self.width[nar], self.width[nar], 0.0
        self.centre, self.width, self.corridor_px, self.excess_px = centre, width, corr, exc
        self._side = side
        with np.errstate(invalid='ignore'):
            trow = np.isfinite(centre) & (exc >= P.TURNOUT_EXCESS * wexp) & (wexp > 1.0)
        self.turnout_row = trow
        self.turnout_zones = self._zones(trow)

    def _zones(self, trow):
        """Runs of at least TURNOUT_MIN_ROWS turnout rows (gaps of up to 2 rows closed) -> [(Z_near, Z_far)] in metres."""
        rows = np.nonzero(trow)[0]
        if len(rows) < P.TURNOUT_MIN_ROWS:
            return []
        groups, start, prev = [], rows[0], rows[0]
        for v in rows[1:]:
            if v - prev > 3:
                groups.append((start, prev)); start = v
            prev = v
        groups.append((start, prev))
        out = []
        for a, b in groups:
            if int(trow[a:b + 1].sum()) >= P.TURNOUT_MIN_ROWS:
                z_far = self.range_of_row(a)
                z_near = 0.0 if b >= self.H - 2 else self.range_of_row(b)
                if P.ZONE_SIDE_FRAC > 0 or P.WEDGE_SLOPE_MIN > -1e8:
                    rr = a + np.nonzero(trow[a:b + 1])[0]
                    if P.ZONE_SIDE_FRAC > 0:
                        sd = self._side[rr]
                        if max((sd > 0).sum(), (sd < 0).sum()) < P.ZONE_SIDE_FRAC * len(rr):
                            continue
                    if P.WEDGE_SLOPE_MIN > -1e8:
                        dd = rr - self.v_h
                        zz = P.F_TIMES_H / np.maximum(dd, 1.0)
                        yy = self.excess_px[rr] / np.maximum(1.0, P.RAIL_BAND_W * dd / P.CAM_H)
                        if np.ptp(zz) < 1e-6 or np.polyfit(zz, yy, 1)[0] < P.WEDGE_SLOPE_MIN:
                            continue
                if z_far - z_near < P.ZONE_MIN_M:
                    continue
                out.append((float(z_near), float(z_far)))
        return out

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
        if P.OT_FAR_MODEL and self._uhat is not None and 0 <= vi < self.H:
            return float(self._uhat[vi]), False         # v23: the own-track model (v16: a line through the 40 farthest rows)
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
        thing = ~_bg_lut[self.labels]
        thing[:int(P.V_H) - 40] = False                         # sky region: nothing standing on the track ends there
        n, cc, st, ce = cv2.connectedComponentsWithStats(thing.astype(np.uint8), 8)
        pm = _person_lut[self.labels].astype(np.uint8)
        pn, pcc, pst, pce = cv2.connectedComponentsWithStats(pm, 8)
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
            comps.append(dict(k=key, kind=kind, v=vb, top=y, h=h, w=w, u=float(ucen), Z=Z, lat=lat, area=int(a),
                              person_frac=person_frac))

        for k in range(1, n):
            x, y, w, h, a = st[k]
            sub = cc[y:y + h, x:x + w] == k
            pf = float((pm[y:y + h, x:x + w].astype(bool) & sub).sum()) / max(1, a)
            add('thing', int(k), x, y, w, h, a, ce[k][0], pf)
        for k in range(1, pn):
            x, y, w, h, a = pst[k]
            ys, xs = np.nonzero(pcc[y:y + h, x:x + w] == k)
            parent = int(cc[y + ys[-1], x + xs[-1]])                # thing blob containing this person blob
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
        tw = self.turnout_row[int(max(0, v0 - dv)):int(min(self.H, v0 + dv + 1))] if getattr(self, 'turnout_row', None) is not None else []
        turnout = float(np.mean(tw)) if len(tw) else 0.0
        return dict(v0=v0, u0=u0, on_mask=on_mask, hp=hp, person=person, thing=thing, gap=gap, turnout=turnout,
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
