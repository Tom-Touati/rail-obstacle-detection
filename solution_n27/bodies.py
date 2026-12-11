"""N27: the camera's own list of bodies. Each body in the picture is followed over the frames; its place on the line is estimated from all frames together:
foot row below a steadied horizon, body height, and the growth of both against the distance travelled. A radar echo may take credit only from a body whose
remembered place fits the echo; a body that fits no echo stays the camera's own object. This changes who gets the credit, never what counts as a body.

Place: a grid of places s (4 m) x hidden lower part q. Given (s, q) the foot row and ln(height) are known up to one constant error per body (horizon / ballast offset
B_SD, person size A_SD) and frame noise; both constants are integrated out, so ll[q, s] is a log-likelihood and 'fit' = ll at the echo minus the best ll.
Horizon: INS horizon smoothed with the frame-to-frame camera rotation measured in the image (align25, also used for the far crop).
Switch: N27_BODY (1 = on, 0 = v25 + N9 exactly). Causal: only frames received so far."""
import math
import os

import cv2
import numpy as np

import align25 as A25
import params as P

ON = os.environ.get('N27_BODY', '1') == '1'
ENV = lambda k, v: float(os.environ.get('N27_' + k, v))
T_FIT = ENV('T_FIT', 3.0)        # an echo fits a body while its log-likelihood is at most this far below the best place (3.0 = 2.4 sd)
T_PAIR = ENV('T_PAIR', 1.0)      # two echoes fit: the body goes to the better one when it is better by this much
B_SD, E_SD = ENV('B_SD', 4.0), 2.0     # px: constant row error of a body (horizon, ballast height), frame noise of a foot row
A_SD, H_SD = ENV('A_SD', .22), .20     # ln height: person size (1.7 m, child to tall man), frame noise
THING_SD = .7                    # the same for a blob that is not person-labelled: its size is unknown
KAPPA = ENV('KAPPA', .3)         # independent share of successive frames
Q, QP = (0.0, .25, .5), np.log([.9, .05, .05])     # hidden lower part of the body (share of 1.7 m) and its prior
STEP, REACH = 4.0, 1100.0
HOR_GAIN = .02                   # pull of the steadied horizon towards the INS horizon per frame (50 frames)
MEM = 25                         # frames a body is remembered without being seen
PK = ENV('PK', .05)              # smallest person probability of a crop body
FH = P.F_PX * P.PERSON_H_M


def overlap(a, b):
    """shared area / smaller area of two boxes (u, foot v, h, w)"""
    x = min(a['u'] + a['w'] / 2, b['u'] + b['w'] / 2) - max(a['u'] - a['w'] / 2, b['u'] - b['w'] / 2); y = min(a['v'], b['v']) - max(a['v'] - a['h'], b['v'] - b['h'])
    return max(x, 0) * max(y, 0) / max(1e-6, min(a['w'] * a['h'], b['w'] * b['h']))


def crop_bodies(m, f, n_max=4):
    """bodies in one crop map (person probability per source px, foot point f at column 48, row 70): connected parts above half of their own peak"""
    out, m = [], cv2.blur(m.astype(np.float32), (3, 3))
    for _ in range(n_max):
        y, x = np.unravel_index(int(np.argmax(m)), m.shape); pk = float(m[y, x])
        if pk < PK:
            break
        lab = cv2.connectedComponents((m > .4 * pk).astype(np.uint8), connectivity=8)[1]; c = lab == lab[y, x]; ys, xs = np.nonzero(c)
        h, w, cut = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1, ys.max() >= m.shape[0] - 2 or ys.min() <= 1
        if h >= 4 and w <= 1.5 * h and not cut:
            out.append(dict(u=float(f[0] + xs.mean() - 48), v=float(f[1] + ys.max() - 70), h=float(h), w=float(w), person=True, pk=pk, src='crop'))
        m = np.where(cv2.dilate(c.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, 0, m)
    return out


class Body:
    def __init__(self, i, d, s0):
        self.id, self.s = i, s0 + np.arange(10.0, REACH, STEP); G = (len(Q), len(self.s)); self.n = self.p = 0.0
        self.r1, self.r2, self.a1, self.a2 = np.zeros(G), np.zeros(G), np.zeros(G), np.zeros(G); self.hits, self.box, self.age, self.ll = [], d, 0, None; self.src = set()

    def add(self, d, hor, odo, foot_ok=True):
        Z = np.maximum(self.s - odo, 5.0); k = KAPPA; q = np.array(Q)[:, None]
        r = np.clip(d['v'] - hor - (P.F_FOOT - FH * q) / Z, -60, 60); a = np.clip(np.log(d['h'] * Z / (FH * (1 - q))), -3, 3)
        self.n += k; self.p += k * d['person']; self.r1 += k * r; self.r2 += k * r * r; self.a1 += k * a; self.a2 += k * a * a; self.box = d; self.src.add(d['src'])
        A = A_SD if self.p > .5 * self.n else THING_SD; es = np.hypot(E_SD, .08 * d['h'])
        self.ll = QP[:, None] + self._marg(self.r1, self.r2, B_SD, es) + self._marg(self.a1, self.a2, A, H_SD); self.ll[:, self.s - odo < 8] = -1e3

    def _marg(self, s1, s2, sc, se):
        """log-likelihood of residuals with one unknown constant ~ N(0, sc) and frame noise se"""
        v = se * se; n = self.n; return -.5 * (s2 / v - s1 * s1 / v * sc * sc / (v + n * sc * sc)) - .5 * math.log(1 + n * sc * sc / v)

    def post(self):
        w = np.exp(self.ll - self.ll.max()).sum(0); w /= w.sum(); m = float((w * self.s).sum()); return m, float(np.sqrt((w * (self.s - m) ** 2).sum()))

    def fit(self, s, Z):
        g = np.abs(self.s - s) <= max(5.0, .03 * Z); return float(self.ll[:, g].max() - self.ll.max()) if g.any() else -99.0


class Bodies:
    def __init__(self):
        self.L, self.next, self.hor, self.prev, self.off, self.log = [], 0, None, None, 0.0, {}

    def begin(self, image, view, odo, yaw):
        """horizon of this frame; -> alignment data for the far crop pass (so it is computed once)"""
        g = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY); pts = A25.detect(g); rot = None
        if self.prev is not None:
            p, q = A25.track(g, self.prev['gray'], pts); r = A25.rotation(p, q, A25.foe(yaw - self.prev['yaw'])); rot = None if r is None else r[0]
        self.rot = rot; pre = dict(gray=g, pts=pts, rot=rot); self.prev = dict(gray=g, yaw=yaw)
        self.hor = view.v_h if self.hor is None or rot is None else self.hor + rot[1] + HOR_GAIN * (view.v_h - self.hor - rot[1])
        for b in self.L:                           # where each body should be now
            o = b.box; Z = max(b.post()[0] - odo, 8.0); s = min(1.1, (Z + odo - b.odo) / Z); dx, dy = (rot[0], rot[1]) if rot is not None else (0.0, 0.0)
            b.box = dict(o, u=P.U_VP + (o['u'] + dx - P.U_VP) * s, v=self.hor + (o['v'] + dy - self.hor) * s, h=o['h'] * s, w=o['w'] * s); b.odo = odo; b.age += 1; b.now = False
        self.L = [b for b in self.L if b.age <= MEM and b.post()[0] - odo > 10]; self.odo = odo; self.log = dict(hor=self.hor, v_h=view.v_h)
        return pre

    def update(self, dets):
        """match the bodies seen now to the list (nearest place in the picture, similar height); new ones start a track"""
        pairs = []
        for j, d in enumerate(dets):
            for b in self.L:
                o, r = b.box, abs(math.log(d['h'] / b.box['h'])); g = max(4.0, .5 * max(o['h'], d['h'])) + .5 * b.age; du, dv = abs(d['u'] - o['u']), abs((d['v'] - d['h'] / 2) - (o['v'] - o['h'] / 2))
                if du < .7 * g and dv < g and r < .8: pairs.append(((du + dv) / g + r, j, b))
        used, got = set(), {}
        for c, j, b in sorted(pairs, key=lambda x: x[0]):
            if j not in got and b.id not in used: got[j] = b; used.add(b.id)
        for j, d in enumerate(dets):
            b = got.get(j)
            if b is None:
                b = Body(self.next, d, self.odo); self.next += 1; b.odo = self.odo; self.L.append(b)
            if not (b.age == 0 and b.now): b.add(d, self.hor, self.odo)      # one look per frame: whole frame first, then the crop
            b.age, b.now = 0, True; d['body'] = b

    def whole(self, view):
        best = {}
        for c in view._components():
            if c['k'] not in best or c['person_frac'] >= .5 and c['kind'] == 'person': best[c['k']] = c
        D = [dict(u=c['u'], v=float(c['v']), h=float(c['h']), w=float(c['w']), person=c['person_frac'] >= .5, pk=1.0, src='whole', k=c['k']) for c in best.values() if c['v'] < view.H - 2]
        self.update(D); self.byk = {d['k']: d['body'] for d in D}; self.D = D

    def crops(self, maps):
        D = []
        for f, m in maps.values():
            for d in crop_bodies(m, f):
                if all(overlap(d, e) < .4 for e in self.D + D): D.append(d)
        self.update(D); self.D = self.D + D

    def body_at(self, e):
        """the body that a crop person place (u, foot v, height hp) belongs to"""
        x = dict(u=e['u'], v=e['v'], h=e['hp'], w=.35 * e['hp']); c = [(overlap(x, d), d['body']) for d in self.D]; c = [x for x in c if x[0] >= .3]
        return max(c, key=lambda x: x[0])[1] if c else None

    def may(self, b, ob, objs):
        """may this echo take credit from this body?"""
        if b is None or b.ll is None: return True
        f = b.fit(ob['s_obj'], ob['z_cam'])
        if f < -T_FIT: return False
        return all(b.fit(o['s_obj'], o['z_cam']) <= f + T_PAIR for o in objs if o['tid'] != ob['tid'] and o['confirmed'] and abs(o['s_obj'] - ob['s_obj']) > max(5.0, .03 * ob['z_cam']))

    def debug(self, objs):
        out = []
        for b in self.L:
            m, sd = b.post(); out.append(dict(id=b.id, s=m, sd=sd, box=dict(b.box, body=None), now=b.now, n=b.n / KAPPA, src=sorted(b.src), fit={o['tid']: round(b.fit(o['s_obj'], o['z_cam']), 2) for o in objs if o['confirmed']}))
        return dict(self.log, list=out)
