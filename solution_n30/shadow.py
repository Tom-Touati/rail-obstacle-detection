"""N1 shadow check: image blobs that the body of a NEARER object already explains are not offered to a farther radar echo.

Owner: a nearer object that was itself given a blob (foot row and size fit) in at least OWN_MIN of its last OWN_N frames, or a person the
camera-only path has confirmed. Nearest owner first. Its body region is the box of a person standing at its range. The largest blob inside, and pieces in
the same columns (a body cut at the legs), are its body. A blob BESIDE it is claimed too when its foot row fits the nearer place better than
the farther one (a drum next to the person); otherwise it stays free: that is how a second person farther away looks.
Take-back: a still object that is sure now stood there before too. When an object becomes an owner, camera evidence that farther objects
collected from its body in earlier frames is taken out of their score again.
Own body first: an object that was hidden within the last OWN_N frames gets evidence from a free blob only when it has had one in OWN_MIN of them (the
same rule as for owners): a real second person shows up again and again, a torn-off piece of the nearer body only now and then.
N9, one body and two echoes (switch N9_SIZE): which of two echoes does the body fit? Misfit = foot-row error / tolerance + 2 ln(height / person height) when it is
TALLER than a person would be there. Smaller is no misfit: a child or a drum is small, so size never counts against a body. The mean difference over the last OWN_N frames
decides: up to NEAR_OK the nearer echo may own the body, above it the farther one does and the nearer one is not offered it.
Switch: N1_SHADOW (default 1; 0 = v25 exactly). N1_STEPS (study only): b = beside rule, c = camera-only owners, t = take-back, s = own body first."""
import math
import os
from collections import deque

import params as P

SHADOW = os.environ.get('N1_SHADOW', '0') == '1'
N9 = os.environ.get('N9_SIZE', '0') == '1'
STEPS = os.environ.get('N1_STEPS', 'bcts')
OWN_N, OWN_MIN = 15, 5          # 3 s of frames; a third of them (the blob of a real person at 300 m is found in about half the frames)
SIDE_M = 0.6                    # body width plus its sideways place error (m)
MIN_SIZE = 0.25                 # smallest height of a body piece / a 1.7 m person (as in camera.py candidates)
NEAR_OK = 0.1                   # misfit units; row differences of 1 px at a tolerance of 10 px
PAST = 150                      # frames kept for the take-back; older evidence has faded (0.97 per frame)
row = lambda v_h, Z: v_h + P.F_FOOT / max(Z, 1.0)
behind = lambda zf, zn: zf > zn + max(5.0, 0.03 * zn)


def row_tol(Z):
    return 2 * P.HORIZON_SD_PX + P.GRADE_TOL_PX + P.F_TIMES_H * max(5.0, 0.03 * Z) / (Z * Z)


def misfit(c, Z, v_h):
    return abs(c['v'] - row(v_h, Z)) / row_tol(Z) + 2.0 * max(0.0, math.log(c['h'] * Z / (P.F_PX * P.PERSON_H_M)))


def body(Z, comps, v_h, taken=()):
    """-> (blobs that are the body of an object standing at range Z, other blobs in its region)"""
    v, hp, tol = row(v_h, Z), P.F_PX * P.PERSON_H_M / Z, row_tol(Z)
    ins = [c for c in comps if c['k'] not in taken and c['top'] >= v - 1.15 * hp - tol and c['v'] <= v + tol and abs(c['lat']) * Z <= P.CORRIDOR_HALF_M * c['Z']]
    if not ins:
        return set(), []
    b = max(ins, key=lambda c: (c['h'], -abs(c['v'] - v)))
    if b['h'] < MIN_SIZE * hp:                     # far too small to be the body at this range: the nearer object is not seen in this frame
        return set(), []
    half = max(b['w'], SIDE_M * P.F_PX / Z) / 2
    mine = {c['k'] for c in ins if abs(c['u'] - b['u']) <= half}
    return mine, [c for c in ins if c['k'] not in mine]


def explained(zn, zf, comps, v_h, taken=()):
    """ids of the blobs that a body at range zn explains better than one at the farther range zf"""
    mine, rest = body(zn, comps, v_h, taken)
    if mine and 'b' in STEPS:
        mine = mine | {c['k'] for c in rest if abs(c['v'] - row(v_h, zn)) <= abs(c['v'] - row(v_h, zf))}
    return mine


class Shadow:
    def __init__(self):
        self.seen, self.claimed, self.past, self.known, self.shade, self.bodies, self.pair = {}, set(), deque(maxlen=PAST), set(), {}, [], {}

    def owners(self, objs, cam_only, odo):
        near = [(o['z_cam'], o['tid']) for o in objs if o['confirmed'] and o['z_cam'] > 5 and sum(self.seen.get(o['tid'], ())) >= OWN_MIN]
        if 'c' in STEPS:
            near += [(c['s'] - odo, f'c{k}') for k, c in cam_only.cands.items() if sum(c['hits']) >= cam_only.NEED_HITS and c['s'] - odo > 5]
        return sorted(near, key=lambda x: x[0])

    def limit(self, view, objs, cands, cam_only, odo, beliefs):
        """Removes claimed blobs from the candidates of farther objects (in place). -> ids of the objects that lost one (hidden)."""
        self.claimed, hidden, used = set(), set(), set()
        if N9:
            self.share(view, objs, cands)
        if not SHADOW:
            return hidden
        comps = view._components(); own = self.owners(objs, cam_only, odo)
        self.bodies = []                                   # (range of the owner, its blobs, owner) for the far crop pass
        for zn, who in own:
            mine, _ = body(zn, comps, view.v_h, used); self.bodies.append((zn, [c for c in comps if c['k'] in mine], who))
            for o in objs:
                if not behind(o['z_cam'], zn) or (N9 and self.far_fits(who, o['tid'])):
                    continue
                gone = explained(zn, o['z_cam'], comps, view.v_h, used); keep = [c for c in cands[o['tid']] if c['k'] not in gone]
                if len(keep) < len(cands[o['tid']]):
                    cands[o['tid']][:] = keep; hidden.add(o['tid'])
            used |= mine
            if not str(who).startswith('c'):
                self.claimed |= mine                       # a body part of a radar object must not start a camera-only person
            if 't' in STEPS and who not in self.known:
                self.known.add(who); self.take_back(zn + odo, [o for o in objs if not (N9 and self.far_fits(who, o['tid']))], beliefs)
        if 's' in STEPS:
            self.known &= {who for _, who in own}          # an object that was no owner for a while takes back again when it returns
        for o in objs:
            self.shade.setdefault(o['tid'], deque(maxlen=OWN_N)).append(o['tid'] in hidden)
        return hidden

    def muted(self, tid):
        return 's' in STEPS and any(self.shade.get(tid, ())) and sum(self.seen.get(tid, ())) < OWN_MIN

    def far_fits(self, n, f):
        d = self.pair.get((n, f), ())
        return len(d) >= OWN_MIN and sum(d) / len(d) > NEAR_OK

    def share(self, view, objs, cands):
        """N9: blobs that fit two echoes. The mean misfit difference decides; a blob that fits the farther echo better is not offered to the nearer one."""
        hz = view.hz or (lambda Z: view.v_h)            # N30: horizon per distance
        ok = [o for o in objs if o['confirmed'] and o['z_cam'] > 5]
        for n in ok:
            for f in ok:
                if not behind(f['z_cam'], n['z_cam']):
                    continue
                both = [c for c in cands[n['tid']] if any(c['k'] == d['k'] for d in cands[f['tid']])]
                if both:
                    c = min(both, key=lambda c: misfit(c, n['z_cam'], hz(n['z_cam'])) + misfit(c, f['z_cam'], hz(f['z_cam']))); d = self.pair.setdefault((n['tid'], f['tid']), deque(maxlen=OWN_N))
                    d.append(misfit(c, n['z_cam'], hz(n['z_cam'])) - misfit(c, f['z_cam'], hz(f['z_cam'])))
                    if self.far_fits(n['tid'], f['tid']) and sum(self.seen.get(f['tid'], ())) >= OWN_MIN:
                        cands[n['tid']][:] = [c for c in cands[n['tid']] if not any(c['k'] == d['k'] for d in both)]

    def take_back(self, s, objs, beliefs):
        for o in objs:
            b = beliefs.get(o['tid'])
            if b is None or not behind(o['s_obj'], s):
                continue
            lo = per = 0.0
            for age, f in enumerate(reversed(self.past)):
                if o['tid'] in f['credit'] and s - f['odo'] > 5:
                    k, llr, step = f['credit'][o['tid']]
                    if llr > 0 and k & explained(s - f['odo'], o['s_obj'] - f['odo'], f['comps'], f['v_h']):
                        del f['credit'][o['tid']]           # returned once
                        lo += llr * P.CAM_FORGET ** age; per += step * P.CAM_FORGET ** age
            if lo > 0:
                self.seen.get(o['tid'], deque()).clear()                    # what it 'owned' was not its own body
                b.cam_lo -= min(lo, max(b.cam_lo, 0.0)); b.person_lo -= min(max(per, 0.0), max(b.person_lo, 0.0))

    def crop(self, out, objs, same_place):
        """Far crop pass: a person found in the crop of a farther object at the place of a nearer owner's body gives no evidence."""
        z = {o['tid']: o['z_cam'] for o in objs}
        for tid, e in out.items():
            for zn, blobs, who in self.bodies:
                if e['term'] > 0 and behind(z[tid], zn) and (any(same_place(e, dict(u=c['u'], v=c['v'], hp=c['h'])) for c in blobs) or (who in out and who != tid and out[who]['term'] > 0 and same_place(e, out[who]))):
                    e['term'] = 0.0; e['shadowed_by'] = who

    def learn(self, objs, assigned, view, odo):
        for o in objs:
            self.seen.setdefault(o['tid'], deque(maxlen=OWN_N)).append(bool(assigned[o['tid']]))
        self.past.append(dict(odo=odo, v_h=view.v_h, comps=view._components(), credit={}))

    def credit(self, tid, blobs, llr, step):
        if blobs and self.past:
            self.past[-1]['credit'][tid] = ({c['k'] for c in blobs}, llr, step)
