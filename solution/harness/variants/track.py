"""Step 1: blobs tracked along the rail with a Kalman filter and an assignment, instead of v26d's averaged place.
A track is one point on the line (the object stands still): state = its place s, variance P. Each hole is a measurement s = odometer + foot distance
with the foot-row error of the calibration (4 rows, twice that while the horizon jumps) turned into metres. Holes and tracks are paired by the
smallest normalised distance first (each at most once; gate 3 sigma and 0.6 m across). A track lives on 15 pictures (3 s) without a hole, and once it
was steady it stays steady while it is seen in 2 of the last 10 pictures: a hole that fades for a moment no longer loses the object.
Nothing here was fitted; the numbers are the calibration's and v26d's own (FIX_N, NEED, WIN, MOVE_MIN, the 3 % placing rule)."""
import math

import numpy as np

import params as P
import railblob as B

ROWS, Q, GATE2, COAST, HOLD = 4.0, 0.02, 9.0, 15, 2


class KalmanTracks(B.BlobTracks):
    def update(self, blobs, odo, v_h=None, H=720):
        self.frame += 1
        self.vh = (getattr(self, 'vh', []) + ([v_h] if v_h is not None else []))[-self.JUMP_WIN:]
        calm = v_h is None or abs(v_h - float(np.median(self.vh))) <= self.JUMP_PX
        edge = 1.1 * P.F_FOOT / max(5.0, H - (v_h if v_h is not None else P.V_H))
        for t in self.tr: t['P'] += Q                                     # a still object: only a little process noise
        bl = [b for b in blobs if b['kind'] in ('blob', 'mask ends')]; cand = []
        for j, b in enumerate(bl):
            z = max(b['z_foot'], 1.0); r = (ROWS * (1.0 if calm else 2.0) * z * z / P.F_FOOT) ** 2; m = odo + b['z_foot']
            for k, t in enumerate(self.tr):
                if abs(t['h'][-1][2] - b['lat']) > 0.6: continue
                if b['foot_cut']:
                    if t['fix'] is not None and t['s'] - odo < edge: cand.append((0.0, j, k))
                    continue
                d2 = (m - t['s']) ** 2 / (t['P'] + r)
                if d2 <= GATE2: cand.append((d2, j, k))
        pair, uj, uk = {}, set(), set()
        for d2, j, k in sorted(cand):
            if j not in uj and k not in uk: pair[j] = k; uj.add(j); uk.add(k)
        for j, b in enumerate(bl):
            z = max(b['z_foot'], 1.0); r = (ROWS * (1.0 if calm else 2.0) * z * z / P.F_FOOT) ** 2; m = odo + b['z_foot']
            if j in pair: t = self.tr[pair[j]]
            else:
                if b['foot_cut'] or not calm or b['kind'] == 'mask ends': continue
                t = dict(id=self.nid, h=[], s=m, P=r, n=0, fix=None, o0=odo, steady=False, last=m); self.nid += 1; self.tr.append(t)
            if b['kind'] == 'mask ends':
                if len(t['h']) < 4: continue
                b['kind'] = 'blob'
            t['h'] = [h for h in t['h'] + [(self.frame, m, b['lat'], b['w_m'], b.get('score', 0.0), odo)] if h[0] > self.frame - self.WIN]
            if calm and not b['foot_cut'] and j in pair or j not in pair:
                if j in pair:
                    k_ = t['P'] / (t['P'] + r); t['s'] += k_ * (m - t['s']); t['P'] *= (1 - k_)
                t['n'] += 1; t['last'] = m
                if t['fix'] is None and t['n'] >= self.FIX_N and math.sqrt(t['P']) <= max(2.0, self.SPREAD * z) / 2: t['fix'] = (t['s'], z)
            if t['fix'] is not None: t['fix'] = (t['s'], z)
            n = len(t['h']); t['steady'] = t['fix'] is not None and odo - t['o0'] >= self.MOVE_MIN and (n >= self.NEED or (t['steady'] and n >= HOLD))
            b.update(tid=t['id'], hits=n, steady=t['steady'], s=t['s'], placed=t['fix'] is not None)
        self.tr = [t for t in self.tr if t['h'] and t['h'][-1][0] > self.frame - COAST]
        return [dict(id=t['id'], s=t['s'], lat=t['h'][-1][2], w=t['h'][-1][3], hits=len(t['h']), score=float(np.mean([x[4] for x in t['h']]))) for t in self.tr]


def install(p):
    """put the tracker into a running v29 (perception.Perception)"""
    p.blob.bt = KalmanTracks(); p.blob.KEEP_HITS = HOLD
