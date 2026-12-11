"""N23: steadier causal horizon. Switch N23_HORIZON=1 (default 0 = v25 exactly).

1. Camera rotation from frame to frame comes from the images (align25: distant static structure, KLT + RANSAC), summed up.
2. The sum drifts, so it is tied to a slow reference: the INS horizon of v25 minus a fixed offset, averaged over the last ref_n frames.
3. The bed ahead is not a plane. A stretch of bed seen now at Z (60-170 m) is found again in a frame taken 0.7 Z earlier; how far it
   has moved down, the odometer travel and the known camera height tell where the ground is. All such pairs of the last memory_m
   metres give one smooth height curve of the line from behind the train to 400 m ahead.
horizon_at(Z) = row g with row_of_foot = g + F_FOOT / Z for a foot on the ballast at Z.
Only frames, INS samples and odometer values received so far are used. Constants: n23.json (chosen on ride frames 0-449 without labels)."""
import json
import math
import os
from collections import deque

import cv2
import numpy as np

import align25 as A25
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
ON = os.environ.get('N23_HORIZON', '0') == '1'
CFG = json.load(open(os.path.join(HERE, 'n23.json'), encoding='utf-8'))
F, f = P.F_FOOT, P.F_PX
NR, NC, X0, X1 = 40, 60, -1.9, 3.3                                    # bed patch: rows, columns, m left / right of the track centre
ROLL = math.radians(P.ROLL_DEG)
_xx = (X0 + (np.arange(NC) + .5) / NC * (X1 - X0)).astype(np.float32)


def _grid(Z):
    lo, hi = F / (1.25 * Z), F / (.85 * Z)
    return lo + (np.arange(NR) + .5) / NR * (hi - lo), (hi - lo) / NR  # rows below the horizon, rows per sample


def _sample(g, gh, u0, rows, xx, zz):
    """grey values of bed points (xx m right of the centre, zz m ahead)"""
    u, v = u0 + f * xx / zz, gh + rows
    return cv2.remap(g, (u - ROLL * (v - P.V_H)).astype(np.float32), (v + ROLL * (u - P.U_VP)).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32)


def _norm(p):
    """remove what runs along the track (column means), even out local contrast, unit length"""
    p = cv2.GaussianBlur(p, (0, 0), .8); p = p - p.mean(0, keepdims=True); p = p / (np.sqrt(cv2.blur(p * p, (15, 15))) + 2.0)
    return p / (np.linalg.norm(p) + 1e-6)


def find_again(old, near, gh_old, u_old, gh_near, u_near, Z_old, d, dv=5.0, du=8.0):
    """The bed patch at Z_old - d in the near frame, found in the older frame at Z_old -> (row shift, ncc, margin) or None."""
    a, step = _grid(Z_old); zz = (F / a)[:, None]; T = 0
    for k in range(5):                                               # near frame averaged over the footprint of one old pixel
        for j in range(3):
            z = F / (a + ((k + .5) / 5 - .5) * max(1.0, step))[:, None] - d
            T = T + _sample(near, gh_near, u_near, np.repeat(F / z, NC, 1), np.repeat(_xx[None], NR, 0) + ((j + .5) / 3 - .5) * zz / f, z)
    T = _norm(T / 15); V, U = np.arange(-dv, dv + .01, .5), np.arange(-du, du + .01, 2.0); S = np.zeros((len(V), len(U))); rr = np.repeat(a[:, None], NC, 1)
    for i, y in enumerate(V):
        for j, x in enumerate(U):
            S[i, j] = float((_norm(_sample(old, gh_old + y, u_old + x, rr, _xx[None], zz)) * T).sum())
    i, j = np.unravel_index(int(S.argmax()), S.shape); s = S[i, j]
    if i in (0, len(V) - 1):
        return None
    o = S.copy(); o[max(0, i - 4):i + 5] = -1; p, q = S[i - 1, j], S[i + 1, j]
    return V[i] + .25 * (p - q) / (p - 2 * s + q - 1e-9), s, s - o.max()


def centre_line(centre):
    """row -> column of the track centre, from the rail band (straight on above its upper end)"""
    k = np.where(np.isfinite(centre))[0]
    if len(k) < 10:
        return lambda v: P.U_VP
    p = np.polyfit(k[:40], centre[k[:40]], 1); n = len(centre)
    return lambda v: float(centre[int(round(v))]) if 0 <= round(v) < n and np.isfinite(centre[int(round(v))]) else float(np.polyval(p, v))


class Horizon:
    """z(s): height of the bed along the line (knots every KN m), in a frame that turns with the summed image rotation th (any constant
    tilt between that frame and gravity only adds a straight slope to z, which has no effect on the horizon)."""
    KN, BEHIND, AHEAD = 25.0, 325.0, 425.0

    def __init__(self, cfg=None):
        self.c = dict(CFG, **(cfg or {})); self.th = 0.0; self.prev = None; self.past = deque(maxlen=int(self.c['keep_frames'])); self.prev_ref = None
        self.ref = deque(maxlen=int(self.c['ref_n'])); self.pairs = deque(); self.s0 = 0.0; self.k0 = 0.0; self.z = None; self.n_meas = 0; self.tries = 0

    # ---- state -> horizon -----------------------------------------------------------------------------------------
    def height(self, s):
        return np.interp(s, self.k0 + self.KN * np.arange(len(self.z)), self.z)

    def horizon_at(self, Z):
        """row g in the current image: a foot on the ballast at Z stands on row g + F_FOOT / Z"""
        Z = max(float(Z), 5.0)
        if not self.c['slope']:
            return self.th + self.level
        Zc = min(Z, self.c['z_trust']); g = self.th + self.level + f * float(self.height(self.s0) - self.height(self.s0 + Zc)) / Zc
        return g

    def horizon_row(self, Z=150.0):
        """The one function other modules need (v28): horizon row of the frame last given to update_frame, for things Z metres ahead.
        Foot row of something standing on the ballast there = horizon_row(Z) + params.F_FOOT / Z."""
        return self.horizon_at(Z)

    def solve(self):
        """least squares for the knots: pairs (robust), little curvature, weak link to the slow reference"""
        c = self.c; n = int((self.BEHIND + self.AHEAD) / self.KN) + 1; k0 = self.s0 - self.BEHIND; kn = k0 + self.KN * np.arange(n)
        z = np.zeros(n) if self.z is None else np.interp(kn, self.k0 + self.KN * np.arange(len(self.z)), self.z)
        if self.z is not None:                                       # straight on at the far end
            e = kn > self.k0 + self.KN * (len(self.z) - 1); z[e] = self.z[-1] + (kn[e] - (self.k0 + self.KN * (len(self.z) - 1))) * (self.z[-1] - self.z[-2]) / self.KN
        z -= np.interp(self.s0, kn, z); self.k0, self.z = k0, z
        while self.pairs and self.pairs[0][3] < self.s0 - self.c['memory_m']:
            self.pairs.popleft()
        p = np.array([q for q in self.pairs if q[2] > k0 + self.KN]).reshape(-1, 4)

        def hat(s):
            x = np.clip((s - k0) / self.KN, 0, n - 1.001); i = x.astype(int); t = x - i; M = np.zeros((len(s), n)); r = np.arange(len(s)); M[r, i] = 1 - t; M[r, i + 1] = t
            return M
        D = np.zeros((n - 2, n)); r = np.arange(n - 2); D[r, r], D[r, r + 1], D[r, r + 2] = 1, -2, 1; D = D * (f / self.KN * c['w_curve'])
        m0 = hat(np.array([self.s0])); zr = np.array(c['ref_at'], float); R = f / zr[:, None] * (m0 - hat(self.s0 + zr)) / c['ref_sd']; rb = np.zeros(len(zr)); G = m0 * 1e3
        hs = F / f
        for _ in range(3):
            A, b = [D, R, G], [np.zeros(n - 2), rb, np.zeros(1)]
            if len(p):
                a, ao, s_old, s_now = p.T; a, ao = a - self.level, ao - self.level; d = s_now - s_old
                Mn, Mo = hat(s_now), hat(s_old); H = hs + (Mn @ z); Zt = np.full(len(p), 100.0)
                for _k in range(4):                                  # place of the stretch, given the heights
                    Zt = np.clip(f * (H - np.interp(s_now + Zt, kn, z)) / a, 20, 400)
                Ms = hat(s_now + Zt); zs = Ms @ z; Ho = hs + Mo @ z - zs; Zo = Zt + d; pred = f * Ho / Zo; q = f * Ho / Zo ** 2 * f / a
                J = (f / Zo)[:, None] * (Mo - Ms) - q[:, None] * (Mn - Ms); res = ao - pred
                w = 1.0 / c['row_sd'] / math.sqrt(c['corr']) * np.sqrt(np.minimum(1.0, c['huber'] / np.maximum(np.abs(res), 1e-6)))
                A.append(J * w[:, None]); b.append((res + J @ z) * w)
            z = np.linalg.lstsq(np.concatenate(A), np.concatenate(b), rcond=None)[0]
        self.z = z

    # ---- one frame ------------------------------------------------------------------------------------------------
    def update_frame(self, image, odo, ref, centre):
        self.update(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), odo, ref, centre_line(centre))

    def update(self, gray, odo, ref, centre_at):
        """ref: slow absolute reference (row, from the INS pitch), centre_at(row) -> track centre column"""
        pts = A25.detect(gray)
        if self.prev is not None:
            p, q = A25.track(gray, self.prev, pts); r = A25.rotation(p, q, A25.foe(0.0), iters=120)
            self.th += float(r[0][1]) if r is not None else ref - self.prev_ref          # images give no answer: take the INS step
        self.prev, self.prev_ref, self.s0 = gray, ref, odo
        self.ref.append(ref - self.th); lv = float(np.mean(self.ref)) + self.c['ref_offset']
        if self.c['slope'] and self.z is not None:                   # a change of level is a straight slope in z: keep the horizon continuous
            kn = self.k0 + self.KN * np.arange(len(self.z)); self.z = self.z + (lv - self.level) / f * (kn - odo)
        self.level = lv
        if not self.c['slope']:
            return
        self.solve(); rec = dict(gray=gray, odo=odo, th=self.th, u=centre_at)
        for Z in self.c['z_near']:
            self.measure(rec, Z)
        self.solve(); self.past.append(rec)

    def measure(self, now, Z):
        d = Z * (self.c['ratio'] - 1); old = next((r for r in reversed(self.past) if now['odo'] - r['odo'] >= d), None)
        if old is None or now['odo'] - old['odo'] > d + 12:
            return
        d = now['odo'] - old['odo']; Zo = Z + d; g = self.horizon_at(Z); self.tries += 1
        go = old['th'] + self.level + f * float(self.height(old['odo']) - self.height(now['odo'] + Z)) / Zo           # same height curve seen from the old place
        m = find_again(old['gray'], now['gray'], go, old['u'](go + F / Zo), g, now['u'](g + F / Z), Zo, d)
        if m is None or m[1] < self.c['ncc'] or m[2] < self.c['margin']:
            return
        self.pairs.append((g + F / Z - now['th'], go + m[0] + F / Zo - old['th'], old['odo'], now['odo'])); self.n_meas += 1
