"""Switch spans from ALL rail lines of the RailSem19 rail class (the user's form, exp/rail-models, 13 Dec 2026). Never reads evaluate.py.
Per picture, in the metric bird's-eye strip centred on TEP-Net's ego rails (switch_bev): the rail map's ridges are linked into stiff lines (rails39.trace:
prediction along the line's slope, gaps up to 1.5 m bridged), each line fitted o(s) = a + b s + c s^2 with the curvature bounded (radius >= RMIN m, else
straight), o = metres outside our NEAR rail on its side (negative = between our rails). Our main pair = the two columns one gauge apart (the strip is
centred on them). For every other line: distance to our rail along it, angle, where the distance reaches zero (INTERSECTION with our near rail; for a
line between our rails also where it reaches the far rail = blade tips of the closure rail), where it reaches a full track clearance (END).
Parallel lines (|angle| < 1:PAR over the line) are parallel tracks and give nothing.
START = the intersection nearest the toe; END = where the frog line (the line meeting our near rail last) is D_END out, else the outer line D_END + G out.
Looks grouped as switch_bev.Spans (>= 3 pictures, medians of the 5 nearest).
python switch_pairs.py MODEL_OUT m2f OUT_DIR PKG...   |   python switch_pairs.py --dbg MODEL_OUT m2f out.jpg PKG:@odo ..."""
import json, os, sys
import cv2
import numpy as np
import switch_bev as B
R = B.R

RMIN = float(os.environ.get('P2_RMIN', '150'))     # m: the user's curvature bound for one rail line
PAR = 80.0                                          # flatter than 1:80 over the line = parallel track
SL_MAX = 1 / 4.0                                    # steeper than 1:4 = not a rail of a turnout (sleeper ends, ballast edges)
LMIN = 6.0                                          # m of line
EXT = 15.0                                          # m an intersection / end may lie beyond the line's seen part
G, HG, D_END = B.G, B.HG, B.D_END
MEET_O = float(os.environ.get('P2_MEET', '0'))   # m: the intersection is where the line comes this close to our rail (0 = touching; the mask merges two rails closer than about 0.2 m)
NOEND = float(os.environ.get('P2_NOEND', '30'))   # m: placeholder END when no line reaches a clearance (0 = such switches are dropped)


def traced(W):
    """stiff rail lines of the strip: [(rows, x m)] from the rail map's ridges (rails39.trace with a fixed level)"""
    w = cv2.GaussianBlur(W, (0, 0), sigmaX=1.5, sigmaY=1.0); lvl = np.full(len(W), B.THR / R.T_REL, np.float32)
    return [(ii, xx) for ii, xx in R.trace(w, lvl) if (ii[-1] - ii[0]) * R.DS >= LMIN]


def fit(s, o):
    """o(s) quadratic with |o''| <= 1 / RMIN, else straight; returns poly coefficients (highest first) and rms"""
    if len(s) >= 12:
        p = np.polyfit(s, o, 2)
        if abs(2 * p[0]) <= 1 / RMIN: return p, float(np.sqrt(np.mean((np.polyval(p, s) - o) ** 2)))
    p = np.r_[0.0, np.polyfit(s, o, 1)]; return p, float(np.sqrt(np.mean((np.polyval(p, s) - o) ** 2)))


def cross(p, level, lo, hi):
    """s in [lo, hi] where the fitted line reaches o = level (nearest to the seen part's middle), or None"""
    q = p.copy(); q[-1] -= level; r = np.roots(q) if abs(q[0]) > 1e-9 else np.array([-q[2] / q[1]]) if abs(q[1]) > 1e-9 else np.array([])
    r = [float(x.real) for x in np.atleast_1d(r) if abs(x.imag) < 1e-9 and lo <= x.real <= hi]
    return min(r, key=lambda x: abs(x - 0.5 * (lo + hi))) if r else None


def line_facts(ii, xx):
    """per side the facts of one line: list of dicts(side, opens, meet (o=0), tip (o=-G, lines between our rails), clear (o=D_END), clear_out (o=D_END+G), slope, kind)"""
    s = ii * R.DS; out = []
    keep = np.abs(np.abs(xx) - HG) > B.OWN                                  # points on our own rails do not shape the line
    if keep.sum() < 8: return out
    s, xx = s[keep], xx[keep]
    for side in (-1, 1):
        o = side * xx - HG
        if np.median(o) < -G + B.OWN or (side * np.median(xx) < 0 and np.median(o) > -G / 2): continue   # the line belongs to the other side
        p, rms = fit(s, o)
        if rms > 0.08: continue
        sl = np.polyval(np.polyder(p), s); m = float(np.median(sl))
        if abs(m) < 1 / PAR: out.append(dict(side=side, kind='parallel', o=float(np.median(o)))); continue
        if abs(m) > SL_MAX: continue
        opens = 1 if m > 0 else -1; lo, hi = s.min() - EXT, s.max() + EXT
        f = dict(side=side, opens=opens, slope=abs(m), kind='inside' if np.median(o) < 0 else 'outside', s0=float(s.min()), s1=float(s.max()),
                 meet=cross(p, MEET_O, lo, hi), tip=cross(p, -G + MEET_O, lo, hi) if np.median(o) < 0 else None, clear=cross(p, D_END, lo, hi + 30), clear_out=cross(p, D_END + G, lo, hi + 30), p=p)
        if f['meet'] is None and f['tip'] is None: continue
        out.append(f)
    return out


def picture(W, s_first):
    F = [f for ii, xx in traced(W) for f in line_facts(ii, xx)]; res = []
    for side in (-1, 1):
        for opens in (1, -1):
            L = [f for f in F if f.get('side') == side and f.get('opens') == opens]
            if not L: continue
            ints = [f['tip'] for f in L if f['tip'] is not None] + [f['meet'] for f in L if f['kind'] == 'outside' and f['meet'] is not None]
            if not ints: continue
            start = min(ints, key=lambda v: opens * v)
            meets = [f for f in L if f['meet'] is not None]; frog = max(meets, key=lambda f: opens * f['meet']) if meets else None
            end = None
            if frog is not None and opens * (frog['meet'] - start) >= 3 and frog['clear'] is not None: end = frog['clear']
            if end is None:
                c = [f['clear_out'] for f in L if f['clear_out'] is not None and opens * (f['clear_out'] - start) > 0]
                end = min(c, key=lambda v: opens * v) if c else None
            if end is None and NOEND: end = start + opens * NOEND                # a turnout whose second track is not laid (ride A, C): START only, END a placeholder
            if end is None or opens * (end - start) < 8: continue
            a, b = sorted((start, end)); res.append(dict(s0=round(s_first + a, 1), s1=round(s_first + b, 1), points='s0' if opens > 0 else 's1', n=len(L), side=side))
    return res, F


B.picture = lambda W, s_first: picture(W, s_first)[0]                     # switch_bev's Spans / run use this picture()


def debug(mo, model, outp, items):
    cols = []
    for a in items:
        pkn, sv = a.split(':@'); pk, g, L = R.packs(pkn); e = min(L, key=lambda e: abs(e['odo'] - float(sv))); f = pk['frames'][e['k']]
        stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), 0).astype(np.float32)
        TL = {json.loads(l)['k']: json.loads(l) for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8')}
        prof = B.RM.tep_prof(TL.get(e['k'], {}), e['vh'], g, im.shape[0]); M = R.Mosaic(g, int((e['odo'] + R.ZMAX) / R.DS) + 8); r = M.add(im, e['vh'], prof, e['odo']) if prof else None
        if r is None: continue
        i0, W = r; n = len(W); s_first = i0 * R.DS; V = cv2.cvtColor((np.clip(W, 0, 255) * 0.35).astype(np.uint8), cv2.COLOR_GRAY2BGR); SC = 3
        V = cv2.resize(V, (R.NX, n * 1)); X = lambda xm: int(np.clip((xm + R.HALF) / R.DX, 0, R.NX - 1))
        for ii, xx in traced(W):
            for i, x in zip(ii, xx): V[int(i), X(x)] = (0, 200, 0)
        for xm in (-HG, HG): V[:, X(xm)] = (255, 80, 80)
        sp, F = picture(W, s_first)
        for fct in F:
            if fct['kind'] == 'parallel': continue
            for i in range(int(fct['s0'] / R.DS), int(fct['s1'] / R.DS) + 1):
                if 0 <= i < n: V[i, X(fct['side'] * (np.polyval(fct['p'], i * R.DS) + HG))] = (0, 0, 255)
            for key, col in (('meet', (0, 255, 255)), ('tip', (0, 165, 255))):
                if fct.get(key) is not None and 0 <= fct[key] / R.DS < n: cv2.circle(V, (X(fct['side'] * (HG if key == 'meet' else -HG)), int(fct[key] / R.DS)), 4, col, 1)
        for q in sp:
            for key in ('s0', 's1'):
                y = int((q[key] - s_first) / R.DS); col = (0, 255, 255) if q['points'] == key else (255, 0, 255)
                if 0 <= y < n: V[max(0, y - 1):y + 2, :] = (V[max(0, y - 1):y + 2, :] * 0.3 + np.array(col) * 0.7).astype(np.uint8)
        V = cv2.flip(V, 0); V = cv2.resize(V, (R.NX * 2, n), interpolation=cv2.INTER_NEAREST)
        for s0 in range(int(s_first) // 10 * 10, int(s_first + n * R.DS), 10):
            y = n - 1 - int((s0 - s_first) / R.DS)
            if 0 <= y < n: cv2.putText(V, '%d' % s0, (2, y), cv2.FONT_HERSHEY_PLAIN, 0.8, (255, 255, 0), 1)
        cv2.putText(V, '%s %.0f' % (pkn.replace('x_rg', 'rg'), e['odo']), (2, 12), cv2.FONT_HERSHEY_PLAIN, 0.9, (255, 255, 255), 1)
        cv2.putText(V, '%d lines, %d par' % (len(traced(W)), sum(f['kind'] == 'parallel' for f in F)), (2, 26), cv2.FONT_HERSHEY_PLAIN, 0.8, (255, 255, 255), 1); cols.append(V)
    h = max(c.shape[0] for c in cols); cols = [np.vstack([c, np.zeros((h - c.shape[0], c.shape[1], 3), np.uint8)]) for c in cols]
    cv2.imwrite(outp, np.hstack(cols)); print(outp)


if __name__ == '__main__':
    if sys.argv[1] == '--dbg': debug(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]); sys.exit()
    mo, model, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    for p in sys.argv[4:]: B.run(mo, model, p, od)
