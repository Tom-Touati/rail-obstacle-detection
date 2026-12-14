"""Parts n9, n21 and id: which radar echo does a body in the picture belong to, and what may the other echoes of the same place report?

n9 (experiment N9, branch exp/n1-shadow-check; its rejected part N1 is left out): of two echoes the body goes to the one it fits by foot row AND size. Too small is no misfit (a
   child, a drum). In the whole frame the mean over the last OWN_N frames decides; in the far crop the size is added to the foot-row misfit (crop25.py).
n21: echoes whose foot rows lie within PLACE_PX cannot be told apart in the picture: one "place". A place shows as many alarms as bodies were seen there AT THE SAME TIME in the last
   OWN_N frames, at the echoes that were credited most often; the others stay cautions. Two bodies seen together give two alarms: a second visible body is never hidden.
id:  the word 'person' needs a person body credited to this very echo (OWN_MIN of OWN_N frames, once), and among the echoes of a place at most as many persons as person bodies seen together.
All numbers were set by reasoning or taken from the experiments before any run of v28."""
import math
from collections import deque

import params as P

OWN_N, OWN_MIN = 15, 5          # N1 / N9: 3 s of frames; a third of them
NEAR_OK = 0.1                   # N9: misfit units; row differences of 1 px at a tolerance of 10 px
PLACE_PX = 4.0                  # N21: about 40 m apart at 330 m, 150 m at 600 m
TOGETHER = 2                    # n21: frames of OWN_N in which the bodies must be seen together (one frame may be a torn blob)
CAUTION_P = 0.29                # just below the alarm level 0.3
row = lambda v_h, Z: v_h + P.F_FOOT / max(Z, 1.0)
behind = lambda zf, zn: zf > zn + max(5.0, 0.03 * zn)


def row_tol(Z):
    return 2 * P.HORIZON_SD_PX + P.GRADE_TOL_PX + P.F_TIMES_H * max(5.0, 0.03 * Z) / (Z * Z)


def misfit(c, Z, v_h):
    return abs(c['v'] - row(v_h, Z)) / row_tol(Z) + 2.0 * max(0.0, math.log(c['h'] * Z / (P.F_PX * P.PERSON_H_M)))


class Share:
    """n9, whole frame"""
    def __init__(self):
        self.seen, self.pair = {}, {}

    def far_fits(self, n, f):
        d = self.pair.get((n, f), ())
        return len(d) >= OWN_MIN and sum(d) / len(d) > NEAR_OK

    def share(self, view, objs, cands):
        """A blob that fits the farther of two echoes better is not offered to the nearer one (changes cands in place)."""
        ok = [o for o in objs if o['confirmed'] and o['z_cam'] > 5]
        for n in ok:
            for f in ok:
                if not behind(f['z_cam'], n['z_cam']):
                    continue
                both = [c for c in cands[n['tid']] if any(c['k'] == d['k'] for d in cands[f['tid']])]
                if both:
                    m = lambda c, o: misfit(c, o['z_cam'], view.v_h)
                    c = min(both, key=lambda c: m(c, n) + m(c, f)); self.pair.setdefault((n['tid'], f['tid']), deque(maxlen=OWN_N)).append(m(c, n) - m(c, f))
                    if self.far_fits(n['tid'], f['tid']) and sum(self.seen.get(f['tid'], ())) >= OWN_MIN:
                        cands[n['tid']][:] = [c for c in cands[n['tid']] if not any(c['k'] == d['k'] for d in both)]

    def learn(self, objs, assigned):
        for o in objs:
            self.seen.setdefault(o['tid'], deque(maxlen=OWN_N)).append(bool(assigned[o['tid']]))


class Places:
    """n21 and id"""
    def __init__(self):
        self.h, self.t, self.own = {}, 0, set()

    def learn(self, credit):
        """credit: {track id: (a body was credited in this frame, a person body was)}"""
        self.t += 1
        for tid, c in credit.items():
            self.h.setdefault(tid, deque(maxlen=OWN_N)).append((self.t, *c))
            if sum(x[2] for x in self.h[tid] if x[0] > self.t - OWN_N) >= OWN_MIN:
                self.own.add(tid)

    def count(self, tids, k):
        """-> (bodies seen together, {track id: frames credited}), k = 1 any body, 2 person bodies"""
        n = {i: {x[0] for x in self.h.get(i, ()) if x[k] and x[0] > self.t - OWN_N} for i in tids}; per = sorted((sum(t in s for s in n.values()) for t in set().union(*n.values())), reverse=True) if n else []
        return (per[TOGETHER - 1] if len(per) >= TOGETHER else 0), {i: len(s) for i, s in n.items()}

    @staticmethod
    def groups(objs):
        """confirmed echoes, nearest first; a place = all within PLACE_PX of its nearest echo"""
        out = []
        for o in sorted((o for o in objs if o['confirmed'] and o['z_cam'] > 5), key=lambda o: o['z_cam']):
            if out and abs(row(0, out[-1][0]['z_cam']) - row(0, o['z_cam'])) <= PLACE_PX:
                out[-1].append(o)
            else:
                out.append([o])
        return [[o['tid'] for o in g] for g in out]

    def alarms(self, objs, p):
        """n21: {track id: probability} -> the same with one alarm per body in each place"""
        p = dict(p)
        for g in self.groups(objs):
            g = [i for i in g if i in p]; n, c = self.count(g, 1)
            if n < 1 or len(g) <= n:
                continue
            best = sorted(g, key=lambda i: (-c[i], -p[i])); level = sorted((p[i] for i in g), reverse=True)[n - 1]
            for i in best[:n]:
                p[i] = max(p[i], level)
            for i in best[n:]:
                p[i] = min(p[i], CAUTION_P)
        return p

    def persons(self, objs):
        """id: track ids that may be called a person"""
        ok = set(self.own)
        for g in self.groups(objs):
            n, c = self.count(g, 2)
            if n >= 1 and len(g) > n:
                ok -= set(sorted(g, key=lambda i: -c[i])[n:])
        return ok
