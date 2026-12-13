"""Rail-level switch cue (exp/switch-span, 13 Dec 2026): a bird's-eye mosaic of our track in LINE coordinates (odometer + range along, metres from our
band's centre across), near looks replacing far looks; rail lines = ridges across the track, traced along it; a line that leaves one of our two rails
at a shallow angle is a switch rail: START = where it meets our rail (blade tips), END = where it is D_END from our rail (the tracks are clear).
Reads per picture: the grey picture, the horizon row, and our band's centre per row (the span log's profile). Never reads evaluate.py."""
import json, os, sys
import cv2
import numpy as np

DS = 0.25; DX = 0.03; HALF = 4.5; NX = int(2 * HALF / DX); GAUGE = 1.435
ZMAX = float(os.environ.get('R_ZMAX', '120'))       # m of range a picture's strip reaches (R: a rail head, 0.07 m, is 3 px wide at 110 m with this lens)
RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_TIMES_H=10572.0)
XS = (np.arange(NX) + 0.5) * DX - HALF


class Mosaic:
    def __init__(self, g, n_s):
        self.F = g['F_PX']; self.FTH = g['F_TIMES_H']; self.M = np.zeros((n_s, NX), np.float32); self.Z = np.full(n_s, np.inf, np.float32)

    def add(self, im, vh, prof, odo):
        """im grey float32; prof rows [z, w, ..., c] far to near"""
        p = [(r[0], r[-1]) for r in prof if len(r) >= 7]
        if len(p) < 10: return None
        z = np.array([a for a, _ in p]); c = np.array([b for _, b in p]); H = im.shape[0]
        zmin = self.FTH / (H - 2 - vh); z1 = min(ZMAX, z.max()); i0 = int(np.ceil((odo + max(zmin, z.min())) / DS)); i1 = min(int((odo + z1) / DS), len(self.Z) - 1)
        if i1 <= i0: return None
        zz = np.arange(i0, i1 + 1) * DS - odo; v = vh + self.FTH / zz; cc = np.interp(zz, z[::-1], c[::-1]); s = self.F / zz        # px per metre
        mx = (cc[:, None] + XS[None, :] * s[:, None]).astype(np.float32); my = np.repeat(v[:, None], NX, 1).astype(np.float32)
        b1 = cv2.GaussianBlur(im, (0, 0), 1.6); b2 = cv2.GaussianBlur(im, (0, 0), 3.5); out = np.empty((len(zz), NX), np.float32)
        for lo, hi, src in ((0, 55, b2), (55, 110, b1), (110, 1e9, im)):
            k = (zz >= lo) & (zz < hi)
            if k.any(): out[k] = cv2.remap(src, mx[k], my[k], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        self.M[i0:i1 + 1] = out; self.Z[i0:i1 + 1] = zz; return i0, out


def ridge(W):
    """rail-likeness per cell: second derivative across the track at the rail's scale, both polarities; our own two rails give polarity and level"""
    g = cv2.GaussianBlur(W, (0, 0), sigmaX=0.05 / DX, sigmaY=1.0 / DS); r = -cv2.Sobel(g, cv2.CV_32F, 2, 0, ksize=3)
    return r


def packs(pkn):
    pk = json.load(open(os.path.join(os.environ['HARNESS_DATA'], 'packages', pkn + '.json'))); g = dict(RIDE_G, **(pk.get('geometry') or {}))
    L = [json.loads(l) for l in open(os.path.join(os.environ['SPAN_LOGS'], 'span_d0_%s.jsonl' % pkn), encoding='utf-8')]; return pk, g, L


def build(pkn, kmax=None, every=None, cb=None):
    pk, g, L = packs(pkn); n = int((max(e['odo'] for e in L) + ZMAX) / DS) + 8; M = Mosaic(g, n)
    for j, e in enumerate(L):
        if kmax is not None and e['k'] > kmax: break
        im = cv2.imread(pk['frames'][e['k']]['img'], cv2.IMREAD_GRAYSCALE)
        if im is None: continue
        M.add(im.astype(np.float32), e['vh'], e['prof'], e['odo'])
        if cb is not None and every and j % every == 0: cb(M, e)
    return M


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    for pkn in sys.argv[2:]:
        M = build(pkn); np.savez_compressed(os.path.join(od, 'mos_%s.npz' % pkn), M=M.M.astype(np.uint8), Z=M.Z); print(pkn, M.M.shape, flush=True)


# ---------------------------------------------------------------- rail lines and switch rails
T_REL = float(os.environ.get('R_TREL', '0.5'))    # a ridge counts from this share of our own rails' ridge level (running median over +-10 m of line)
LINK = 2.5                                         # cells across a line may move per row of DS (R: 1 in 6 is 1.4 cells per row; + 1 cell of noise)
GAPR = int(1.5 / DS)                               # rows a line may be lost (R: the frog's gap and a sleeper's shadow are under 1.5 m)
LMIN = 6.0                                         # m a traced line needs (R: the short pieces are sleepers' ends and ballast)
OFF = 0.12                                         # m from our rail from which a line is a separate line (R: two rail heads, 2 x 0.07 m)
SLOPE = (1 / 80.0, 1 / 5.0)                        # a switch rail leaves at 1 in 80 (blade) to 1 in 5 (sharp yard frog); flatter = parallel, steeper = not a rail
TOUCH = 0.45                                       # m: the line's near end comes this close to our rail (R: one third of the gauge)
D_END = 2.07                                       # m between the near rails where two tracks are clear (R: fouling point, 3.5 m between track centres - gauge)
RMS = float(os.environ.get('R_RMS', '0.06'))            # m a switch rail's near part may deviate from a straight line (R: two cells of the strip)
NG = int(os.environ.get('R_NG', '2'))                   # switch rails a switch needs in one picture (R: the rail leaving one of ours and the one crossing to the frog)
DMIN = 0.4                                         # m a switch rail gets away from our rail at least (R: over a quarter of the gauge; a rail's flank and a check rail stay under 0.2 m)
JOIN = 60.0                                        # m: switch rails whose tips are closer than this are one switch (R: a turnout is 25-60 m)


def lines(W):
    """traced rail lines of a window of the mosaic: list of (rows, xs in metres); also our two rails per row (NaN where not seen)"""
    r = ridge(W); n = len(W); c0 = int((HALF - GAUGE / 2) / DX); c1 = int((HALF + GAUGE / 2) / DX); h = int(0.3 / DX)
    best = None
    for pol in (1.0, -1.0):
        a = (pol * r[:, c0 - h:c0 + h]).max(1); b = (pol * r[:, c1 - h:c1 + h]).max(1); m = float(np.median(np.minimum(a, b)))
        if best is None or m > best[0]: best = (m, pol, 0.5 * (a + b))
    _, pol, own = best; R = pol * r; k = int(10 / DS)
    lvl = np.array([np.median(own[max(0, i - k):i + k + 1]) for i in range(0, n, 8)]); lvl = np.maximum(np.interp(np.arange(n), np.arange(0, n, 8), lvl), 1e-3)
    out = []
    for sg in (1.0, -1.0):
        out += [(ii, xx, sg) for ii, xx in trace(sg * R, lvl)]
    return out, pol


def trace(R, lvl):
    n = len(R); pk = (R >= np.roll(R, 1, 1)) & (R > np.roll(R, -1, 1)) & (R >= np.roll(R, 2, 1)) & (R >= np.roll(R, -2, 1)) & (R > T_REL * lvl[:, None]); pk[:, :3] = False; pk[:, -3:] = False
    act = []; done = []
    for i in range(n):
        xs = np.nonzero(pk[i])[0]; used = set()
        if len(xs):
            sub = []                                                                         # sub-cell position: parabola through the peak
            for x in xs: y0, y1, y2 = R[i, x - 1], R[i, x], R[i, x + 1]; d = y0 - 2 * y1 + y2; sub.append(x + (0.5 * (y0 - y2) / d if d < 0 else 0.0))
            for t in sorted(act, key=lambda t: -len(t['i'])):
                g = i - t['i'][-1]; p = t['x'][-1] + t['m'] * g; j = None; bd = LINK + 0.3 * (g - 1)
                for q, x in enumerate(sub):
                    if q not in used and abs(x - p) <= bd: bd = abs(x - p); j = q
                if j is not None:
                    used.add(j); t['m'] = 0.8 * t['m'] + 0.2 * (sub[j] - t['x'][-1]) / g if len(t['i']) > 3 else 0.5 * t['m'] + 0.5 * (sub[j] - t['x'][-1]) / g; t['i'].append(i); t['x'].append(sub[j])
            for q, x in enumerate(sub):
                if q not in used: act.append(dict(i=[i], x=[x], m=0.0))
        keep = []
        for t in act: (keep if i - t['i'][-1] <= GAPR else done).append(t)
        act = keep
    done += act; out = []
    for t in done:
        if (t['i'][-1] - t['i'][0]) * DS >= LMIN and len(t['i']) >= 0.5 * (t['i'][-1] - t['i'][0]): out.append((np.array(t['i']), (np.array(t['x']) + 0.5) * DX - HALF))
    return out


def own_rails(L, n):
    """our two rails per row: the pair of traced lines one gauge apart whose middle is nearest to the last middle (starts at the strip's middle)"""
    X = [[] for _ in range(n)]
    for ii, xx, sg in L:
        if sg > 0:
            for i, x in zip(ii, xx): X[i].append(x)
    xl = np.full(n, np.nan); xr = np.full(n, np.nan); mid = 0.0
    for i in range(n):
        xs = sorted(X[i]); best = None
        for a in xs:
            for b in xs:
                if abs(b - a - GAUGE) <= 0.15:
                    c = abs(0.5 * (a + b) - mid)
                    if c <= 0.5 and (best is None or c < best[0]): best = (c, a, b)
        if best: xl[i], xr[i] = best[1], best[2]; mid = 0.9 * mid + 0.1 * 0.5 * (best[1] + best[2])
    ok = np.isfinite(xl)
    if ok.sum() < 8: return xl, xr
    idx = np.arange(n); f = lambda a: np.interp(idx, idx[ok], a[ok]); xl, xr = f(xl), f(xr); k = int(3 / DS)
    med = lambda a: np.array([np.median(a[max(0, i - k):i + k + 1]) for i in range(n)]); return med(xl), med(xr)


def switch_rails(L, xl, xr):
    """lines that leave one of our rails at a shallow angle: dicts (row of meeting our rail, opening direction +1 = opens ahead, side, row where the tracks are clear or None)"""
    ev = []
    for ii, xx, sg in L:
        dl = xx - xl[ii]; dr = xx - xr[ii]; d = np.where(np.abs(dl) < np.abs(dr), dl, dr); which = np.where(np.abs(dl) < np.abs(dr), 0, 1); off = np.abs(d) >= OFF
        if off.sum() * DS < LMIN / 2 or (ii[off][-1] - ii[off][0]) * DS < LMIN + 2: continue
        io = ii[off].astype(float); do = d[off]; wo = which[off]
        j = int(np.argmin(np.abs(do))); near_rail = int(wo[j]); ref = xl if near_rail == 0 else xr; dd = xx[off] - ref[ii[off]]          # offset to the rail it comes nearest to
        if abs(dd[j]) > TOUCH: continue
        k = np.abs(dd) < 1.2                                                                 # the part near our rail gives the angle
        if k.sum() < 8: continue
        m, c = np.polyfit(io[k], dd[k], 1); m_s = m / DS
        if not SLOPE[0] <= abs(m_s) <= SLOPE[1]: continue
        res = dd[k] - (m * io[k] + c)
        if np.sqrt(np.mean(res ** 2)) > RMS: continue
        i_meet = -c / m; side = 1 if np.median(dd) > 0 else -1; opens = 1 if m * side > 0 else -1
        if abs(i_meet - io[j]) * DS > 25: continue                                           # the meeting point is extrapolated at most 25 m from the line's near end
        if np.abs(dd).max() < DMIN: continue                                                 # it must really leave our rail
        far = np.argsort(io * opens)[-int(10 / DS):]                                         # its last 10 m on the open side: the angle there carries it to the clear point
        mf = abs(np.polyfit(io[far], dd[far], 1)[0]) / DS if len(far) >= 8 else abs(m_s); mf = float(np.clip(mf, abs(m_s), SLOPE[1])); jf = int(np.argmax(io * opens)); xf = xx[off][jf]; i_f = int(io[jf])
        outd = float(max(xl[i_f] - xf, xf - xr[i_f]))                                        # metres outside our track at its far end (negative: between our rails)
        ev.append(dict(meet=i_meet, opens=opens, side=side, rail=near_rail, m=m_s, mf=mf, outd=outd, i_far=float(io[jf]), i0=float(io[0]), i1=float(io[-1]), dmax=float(np.abs(dd).max()), line=(ii, xx)))
    return ev


def spans(W, s_first):
    """switch spans of a window: [dict(s0, s1, points, n)] on the line, + what a picture needs"""
    L, pol = lines(W); n = len(W); xl, xr = own_rails(L, n); out = []
    if not np.isfinite(xl).all(): return [], L, xl, xr, []
    ev = sorted(switch_rails(L, xl, xr), key=lambda e: e['meet']); groups = []
    for e in ev:
        if groups and groups[-1][0]['opens'] == e['opens'] and (e['meet'] - groups[-1][-1]['meet']) * DS <= JOIN: groups[-1].append(e)
        else: groups.append([e])
    for g in groups:
        if len(g) < NG: continue                                       # one line alone must get 1 m away (R: beyond a check rail and a rail lying beside the track)
        o = g[0]['opens']; meets = [e['meet'] for e in g]; tips = min(meets) if o > 0 else max(meets)
        e = max(g, key=lambda e: e['outd'])                                                  # the outermost switch rail = the far rail of the other track: clear where it is D_END + one gauge outside our track
        clear = e['i_far'] + o * max(0.0, D_END + GAUGE - max(e['outd'], 0.0)) / e['mf'] / DS
        if (clear - tips) * o * DS < 10 or tips < -2 / DS: continue                          # the tips lie in the picture's strip (not behind its near edge)
        a, b = sorted((tips, clear)); out.append(dict(s0=round(s_first + a * DS, 1), s1=round(s_first + b * DS, 1), points='s0' if o > 0 else 's1', n=len(g)))
    return out, L, xl, xr, ev


class RailSpans:
    """what the track layer calls: update(grey picture, horizon row, profile of span38.profile, odometer) per picture; spans() = switch spans on the line so far.
      a span of one picture is kept as a look (its range = the nearer end's distance); looks whose tips lie within MATCH 20 m and open the same way are one switch;
      a switch needs N_LOOKS 4 looks (R: under a second of pictures); each end = the median of its NEAR 5 nearest looks (near looks replace far looks)."""
    MATCH = 20.0; N_LOOKS = int(os.environ.get('R_NL', '4')); NEAR = 5

    def __init__(self, g):
        self.M = Mosaic(g, 8); self.g = g; self.looks = []; self._sp = None

    def update(self, im, vh, prof, odo):
        self.M.M = np.zeros((int((odo + ZMAX) / DS) + 8, NX), np.float32); self.M.Z = np.zeros(len(self.M.M), np.float32); r = self.M.add(im, vh, prof, odo); self._sp = None
        if r is None: return []
        i0, W = r; sp, L, xl, xr, ev = spans(W, i0 * DS); self.last = (i0 * DS, W, L, xl, xr, ev, sp)
        for q in sp:
            tips = q[q['points']]; self.looks.append(dict(q, tips=tips, clear=q['s1' if q['points'] == 's0' else 's0'], z=tips - odo, zc=q['s1' if q['points'] == 's0' else 's0'] - odo, s_far=i0 * DS + len(W) * DS, s_near=i0 * DS))
        return sp

    def spans(self):
        if self._sp is not None: return self._sp
        G = []
        for q in sorted(self.looks, key=lambda q: q['z']):                                   # nearest looks first: they seed the switches
            for g in G:
                if g[0]['points'] == q['points'] and abs(g[0]['tips'] - q['tips']) <= self.MATCH: g.append(q); break
            else: G.append([q])
        out = []
        for g in G:
            if len(g) < self.N_LOOKS: continue
            tips = float(np.median([q['tips'] for q in g[:self.NEAR]])); c = sorted((q for q in g if q['s_near'] <= q['clear'] <= q['s_far']), key=lambda q: abs(q['zc'])) or g   # the clear end from looks that had it in view
            clear = float(np.median([q['clear'] for q in c[:self.NEAR]])); a, b = sorted((tips, clear)); out.append(dict(s0=round(a, 1), s1=round(b, 1), points=g[0]['points'], looks=len(g), near=round(min(q['z'] for q in g), 1)))
        keep = []                                                                            # of two spans opening the same way that share over half of the shorter, the one with more looks stays
        for q in sorted(out, key=lambda q: -q['looks']):
            if not any(k['points'] == q['points'] and min(k['s1'], q['s1']) - max(k['s0'], q['s0']) > 0.5 * min(k['s1'] - k['s0'], q['s1'] - q['s0']) for k in keep): keep.append(q)
        self._sp = sorted(keep, key=lambda s: s['s0']); return self._sp
