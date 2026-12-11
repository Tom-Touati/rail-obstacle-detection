"""N27: the camera's own list of bodies. Each body in the picture is followed over the frames; its place on the line is estimated from all frames together:
foot row below a steadied horizon, body height, and the growth of both against the distance travelled. A radar echo may take credit only from a body whose
remembered place fits the echo; a body that fits no echo stays the camera's own object. This changes who gets the credit, never what counts as a body.

Place: a grid over place s (4 m), one constant row error b (horizon, ballast height) and the person's height H. The segmentation often shows only a piece of a body (the vest without the
legs), so each frame says: the lowest row is the foot OR somewhere higher on the body; the top row is the head OR somewhere lower. Frames are added up; growth with the travelled distance comes
in by itself, because every frame is compared at its own distance. 'fit' = log-probability at the echo's place minus that of the best place.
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
T_PAIR = ENV('T_PAIR', .3)      # two echoes fit: the body goes to the better one when it is better by this much
KEEP = ENV('KEEP', .98)          # per frame seen: older looks fade (the mask covers a growing share of a body as it comes nearer, so old sizes mislead)
FR = ENV('FR', .10)
B_SD, E_SD = ENV('B_SD', 4.5), ENV('E_SD', 1.5)     # px: constant row error of a body, frame noise of a foot or head row (plus FR of the body height)
KAPPA = ENV('KAPPA', .25)        # independent share of successive frames
FOOT_P, HEAD_P = .6, .75         # share of frames in which the piece seen reaches the foot / the head
MIN_PIECE = .25                  # smallest piece of a body (as in camera.py candidates)
OUT = .02 / 60                   # a row that has nothing to do with the body (per px)
F4 = np.float32; BG = np.linspace(-10, 10, 7, dtype=F4)[None, :, None]
CUT = .45                        # a body may be hidden below this share of its height all the time (a wall, a ditch); prior 10 %
HG = np.array([1.1, 1.3, 1.5, 1.7, 1.85] * 2, F4)[None, None, :] / F4(1.7); CG = np.array([0] * 5 + [CUT] * 5, F4)[None, None, :]; HP = np.log(np.array([.09, .09, .225, .36, .135, .01, .01, .025, .04, .015], F4))[None, None, :]
SYS = ENV('SYS', .06)            # an echo within this share of the distance from the remembered place is the same place (calibration, ballast height, size)
HOLD = os.environ.get('N27_HOLD', '1') == '1'      # an echo keeps the credit of its own remembered body while the body is missed for a moment
HOLD_N = 10                      # frames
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


def gauss(x, sd):
    return np.exp(np.maximum(-.5 * (x / sd) ** 2, -30)) / (2.5066 * sd)


class Body:
    """one body: where it was seen last (box), the rows its whole figure should cover now (ext) and the log-probability over place x row error x height"""
    def __init__(self, i, s0):
        self.id, self.s = i, s0 + np.arange(10.0, REACH, STEP); self.term = {}; self.ll = -.5 * (BG / B_SD) ** 2 + HP + np.zeros((len(self.s), 1, 1), F4); self.pri = (-.5 * (BG / B_SD) ** 2 + HP).astype(F4); self.n, self.age, self.now, self.src, self.person, self.hits = 0, 0, False, set(), 0, []

    def figure(self, hor, odo):
        Z = np.maximum(self.s - odo, 5.0).astype(F4)[:, None, None]; hp = F4(FH) * HG / Z; return F4(hor) + BG + F4(P.F_FOOT) / Z - CG * hp, hp

    def add(self, d, hor, odo):
        foot, hp = self.figure(hor, odo); hp = hp * (1 - CG); top = foot - hp; v, t = d['v'], d['v'] - d['h']; sd = E_SD + FR * hp
        on = lambda x: ((x > top - 1) & (x < foot + 1)) / hp              # a piece can end anywhere on the body
        p = FOOT_P * gauss(v - foot, sd) + (1 - FOOT_P) * on(v) + OUT
        if d['person']: p = p * (HEAD_P * gauss(t - top, sd) + (1 - HEAD_P) * on(t) + OUT)
        self.ll = self.pri + KEEP * (self.ll - self.pri) + KAPPA * np.log(p); self.ll -= self.ll.max(); self.box = d; self.n += 1; self.person += d['person']; self.src.add(d['src']); self.place(hor, odo)

    def place(self, hor, odo):
        self.ll[self.s - odo < 8] = -1e3; w = np.exp(self.ll); self.ps = w.sum((1, 2)); self.lp = np.log(self.ps / self.ps.max() + 1e-30); q = self.ps / self.ps.sum(); self.m = float((q * self.s).sum()); self.sd = float(np.sqrt((q * (self.s - self.m) ** 2).sum()))
        self.best = np.unravel_index(int(np.argmax(self.ll)), self.ll.shape); self.extent(hor, odo)

    def extent(self, hor, odo):
        i, j, k = self.best; Z = max(self.s[i] - odo, 5.0); self.hp = FH * HG[0, 0, k] / Z; self.foot = hor + BG[0, j, 0] + P.F_FOOT / Z - CG[0, 0, k] * self.hp; self.hp *= 1 - CG[0, 0, k]

    def full(self):
        return dict(u=self.box['u'], v=self.foot, h=self.hp, w=.4 * self.hp)

    def fit(self, s, Z):
        g = np.abs(self.s - s) <= max(5.0, SYS * Z); return float(self.lp[g].max()) if g.any() else -99.0


class Bodies:
    def __init__(self):
        self.L, self.next, self.hor, self.prev, self.off, self.log = [], 0, None, None, 0.0, {}

    def begin(self, image, view, odo, yaw):
        """horizon of this frame; -> alignment data for the far crop pass (so it is computed once)"""
        g = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY); pts = A25.detect(g); rot = None
        if self.prev is not None:
            p, q = A25.track(g, self.prev['gray'], pts); r = A25.rotation(p, q, A25.foe(yaw - self.prev['yaw'])); rot = None if r is None else r[0]
        self.frame = getattr(self, 'frame', -1) + 1; self.rot = rot; pre = dict(gray=g, pts=pts, rot=rot); self.prev = dict(gray=g, yaw=yaw)
        self.hor = view.v_h if self.hor is None or rot is None else self.hor + rot[1] + HOR_GAIN * (view.v_h - self.hor - rot[1])
        for b in self.L:                           # where each body should be now
            o = b.box; Z = max(b.m - odo, 8.0); k = min(1.1, (Z + odo - b.odo) / Z); dx, dy = (rot[0], rot[1]) if rot is not None else (0.0, 0.0)
            b.box = dict(o, u=P.U_VP + (o['u'] + dx - P.U_VP) * k, v=self.hor + (o['v'] + dy - self.hor) * k, h=o['h'] * k, w=o['w'] * k); b.odo = odo; b.age += 1; b.now = False; b.extent(self.hor, odo)
        self.L = [b for b in self.L if b.age <= MEM and b.m - odo > 10]; self.odo = odo; self.log = dict(hor=self.hor, v_h=view.v_h)
        return pre

    def update(self, dets):
        """every piece seen goes to the body whose figure covers it best; the pieces of one body are joined; a piece on no figure starts a new body"""
        got = {}
        for d in sorted(dets, key=lambda d: -d['h']):
            best = (.0, None)
            for b in self.L:
                du, tol = abs(d['u'] - b.box['u']), 2.0 + .3 * max(b.hp, b.box['h']) + .3 * b.age; m = 2.0 + .15 * b.hp
                lo, hi = min(b.foot - b.hp, b.box['v'] - b.box['h']) - m, max(b.foot, b.box['v']) + m; c = (min(d['v'], hi) - max(d['v'] - d['h'], lo)) / d['h']
                if d['h'] < MIN_PIECE * b.hp: continue            # far too small for a piece of this body: somebody behind it
                if du < tol and c > .6 and d['h'] < 1.8 * max(b.hp, b.box['h']): q = c - du / tol + .5 * min(1, d['h'] / b.hp); best = max(best, (q + 2, b), key=lambda x: x[0])
            b = best[1]
            if b is None:
                b = Body(self.next, self.odo); self.next += 1; b.odo = self.odo; b.box, b.foot, b.hp = d, d['v'], d['h']; self.L.append(b)
            got.setdefault(b.id, (b, []))[1].append(d); d['body'] = b
        for b, D in got.values():
            if not b.now:                          # one look per frame: whole frame first, then the crop
                D = [d for d in D if d['person']] or D; top, foot, big = min(d['v'] - d['h'] for d in D), max(d['v'] for d in D), max(D, key=lambda d: d['h'])
                b.add(dict(u=big['u'], w=big['w'], v=foot, h=foot - top, person=big['person'], src=big['src']), self.hor, self.odo)
            b.age, b.now = 0, True
            b.hits = (b.hits + [self.frame])[-12:]
        for a in list(self.L):                     # two lists for one figure: the one seen more often stays
            for b in self.L:
                if a is not b and a.n <= b.n and a in self.L and abs(a.box['u'] - b.box['u']) < 2 + .25 * b.hp and overlap(a.full(), b.full()) > .7 and abs(math.log(a.hp / b.hp)) < .35:
                    self.L.remove(a); [d.update(body=b) for d in self.__dict__.get('D', []) + dets if d.get('body') is a]; b.now |= a.now; break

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
        """the body that a crop person place (u, foot v, height hp) belongs to: one seen now, else a remembered one"""
        x = dict(u=e['u'], v=e['v'], h=e['hp'], w=.35 * e['hp']); c = [(overlap(x, d), d['body']) for d in self.D]; c = [x for x in c if x[0] >= .3] or [x for x in ((overlap(x, b.full()), b) for b in self.L if b.n >= 3) if x[0] >= .5]
        return max(c, key=lambda x: x[0])[1] if c else None

    def may(self, b, ob, objs):
        """may this echo take credit from this body?"""
        if b is None: return True
        f = b.fit(ob['s_obj'], ob['z_cam'])
        if f < -T_FIT: return False
        return all(b.fit(o['s_obj'], o['z_cam']) <= f + T_PAIR for o in objs if o['tid'] != ob['tid'] and o['confirmed'] and abs(o['s_obj'] - ob['s_obj']) > max(5.0, .03 * ob['z_cam']))

    def own(self, ob, objs):
        """the remembered body of this echo: seen at least 3 times, at most HOLD_N frames ago, and no other echo fits it better"""
        c = [b for b in self.L if b.n >= 3 and b.age <= HOLD_N and b.person > .5 * b.n and b.fit(ob['s_obj'], ob['z_cam']) >= -T_FIT]
        c = [b for b in c if all(b.fit(o['s_obj'], o['z_cam']) <= b.fit(ob['s_obj'], ob['z_cam']) for o in objs if o['tid'] != ob['tid'] and o['confirmed'])]
        return min(c, key=lambda b: b.age) if HOLD and c else None

    def rows(self, objs, odo_now, cam_rows):
        """caution rows: a person body seen in 6 of the last 12 frames that fits no confirmed echo and is not reported by the camera-only rule"""
        out = []
        for b in self.L:
            r = b.m - odo_now
            if b.age > 2 or b.person <= .5 * b.n or sum(self.frame - h < 12 for h in b.hits) < 6 or r <= 5 or b.sd > .3 * r or abs(b.box['u'] - P.U_VP) > 250: continue
            if any(o['confirmed'] and b.fit(o['s_obj'], o['z_cam']) >= -T_FIT for o in objs) or any(abs(c['range_m'] - r) < .15 * r for c in cam_rows): continue
            out.append(dict(object_id=f'b{b.id}', **{'class': 'obstacle'}, range_m=round(r, 2), confidence=.25, sources='camera'))
        return out

    def debug(self, objs):
        out = []
        for b in self.L:
            out.append(dict(id=b.id, s=b.m, sd=b.sd, foot=b.foot, hp=b.hp, box=dict(b.box, body=None), now=b.now, n=b.n, src=sorted(b.src), fit={o['tid']: round(b.fit(o['s_obj'], o['z_cam']), 2) for o in objs if o['confirmed']}))
        return dict(self.log, list=out)
