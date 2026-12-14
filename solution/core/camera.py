"""Cues read from the whole-frame segmentation (labels in Mapillary Vistas class ids, rail score 0-255).

Per picture:
  * follow the ego track's rail-mask band from the bottom row up (centre and width per row);
  * the horizon is the calibrated static one, moved by the caller (INS pitch, drift tracker);
  * for a queried range Z: the ground row v = v_h + F/Z, the track centre there, the blobs whose foot row and size fit
    an object on the track at Z, the rail band missing just beyond the foot point, and extra rail width (turnout).
"""
import cv2
import numpy as np

import params as P

# Mapillary Vistas v1.2 class ids (model config id2label)
PERSONS = (19, 20, 21, 22)                 # person, bicyclist, motorcyclist, other rider
# classes that are background around a track (ground surfaces, sky, vegetation, far scenery)
BACKGROUND = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43,
              63, 64}
_bg_lut = np.zeros(256, bool); _bg_lut[list(BACKGROUND)] = True
_person_lut = np.zeros(256, bool); _person_lut[list(PERSONS)] = True

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'    # the far crop's network (crop25.CropNet)


def _runs(mask_row):
    d = np.diff(np.concatenate([[0], mask_row.astype(np.int8), [0]]))
    s = np.where(d == 1)[0]; e = np.where(d == -1)[0]
    return s, e                                    # [s, e) runs


class FrameView:
    """Everything read from one segmented frame."""

    def __init__(self, labels, rail, v_h):
        self.labels = labels
        self.rail = rail >= 128
        H = rail.shape[0]
        self.H = H
        self.centre = np.full(H, np.nan)           # track band centre per row
        self.width = np.full(H, np.nan)            # track band width per row (px)
        self.corridor_px = np.full(H, np.nan)      # rail pixels within +-2.5 band widths of the centre
        self._follow_track()
        self.v_h = v_h                             # ground horizon: calibrated, moved by the INS pitch (DECISIONS #19)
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

    def horizon_from_width(self):
        """Drift tracker input: horizon from the band width alone (calibrated slope and offset, core/band_width.json):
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

    def cues(self, Z, blobs=()):
        """What the picture shows of the track at range Z (None outside the picture): gap = share of the rail band
        missing just beyond the foot point (None where the band simply ends), width_ratio = rail pixels around the
        foot row per expected band width (a turnout widens it), reach_m, and occluded (no blob given and a nearer
        thing covers the spot)."""
        v0 = self.row_of(Z)
        hp = P.F_PX * P.PERSON_H_M / Z
        if v0 >= self.H + 0.5 * hp or v0 <= self.v_h + 1:
            return None
        g0, g1 = int(max(self.v_h + 2, v0 - 0.8 * hp)), int(min(self.H, v0))
        rows = np.arange(g0, g1)
        rows = rows[rows - self.v_h > P.F_TIMES_H / 450.0]   # only rows the mask normally reaches (rail plane)
        hole = self.top_row < g0 - 2                          # the band continues beyond the window
        gap = float(np.mean(~np.isfinite(self.centre[rows]))) if (len(rows) >= 2 and hole) else None
        dv = max(2, int(0.1 * (v0 - self.v_h)))
        wr = self.corridor_px[int(max(0, v0 - dv)):int(min(self.H, v0 + dv + 1))]
        exp_w = P.RAIL_BAND_W * (v0 - self.v_h) / P.CAM_H
        width_ratio = float(np.nanmedian(wr) / exp_w) if np.isfinite(wr).any() and exp_w > 1 else None
        return dict(gap=gap, width_ratio=width_ratio, reach_m=self.reach_m, occluded=(not blobs) and self.occluded(Z))
