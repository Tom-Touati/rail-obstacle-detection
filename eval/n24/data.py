"""Sequences as (get(k) grey image, view(k), odo[k], init(k, j) homography newer -> older). Run from the main repo folder (read only)."""
import sys, os, json, glob, numpy as np, cv2
SC = os.environ.get('N24_SCRATCH', 'n24_scratch')          # large intermediate files; run everything from the main repo folder (reads ride files, RailGoerl24 frames)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core as C


class Ride:
    def __init__(s, name, imgdir=None, frames=None):
        sys.path.insert(0, 'runs/night'); a, sys.argv = sys.argv, [sys.argv[0]]; from kymo import vhs, TI, OD, P, X0, TH; sys.argv = a
        D = json.load(open(f"runs/error_explorer/data/v16__{'ride' if imgdir or name == 'rideall' else name}.json")); s.stems = D['stems']; s.dir = imgdir or D['img']; T = np.array([int(q.split('_')[1]) for q in s.stems])
        s.name = name; s.odo = np.interp(T - P.FRAME_LATENCY_MS, TI, OD); s.vh = vhs(T); s.n = len(T); s.P = P; s.X0, s.TH = X0, TH
        s.tr = {}
        for x in D['frames']:
            for t in x['T']: s.tr.setdefault(t['n'], [float(t['r'] + s.odo[x['i']]) if x['i'] < s.n else 0, int(t.get('s', 0)), int(t['h'])])
        s.bands = ((32, 60), (60, 105), (105, 170)); s.lo, s.hi, s.ds = 32, 170, 1.; s.search = (12, 6); s.lim = (430, 800) if not imgdir and name != 'rideall' else (195, 910); s.skip = (440, 825) if imgdir else (0, 0)
        if name == 'rideall': s.lim = (195, 1240); s.skip = (430, 800)
    def path(s, k): return s.dir + s.stems[k] + '.jpg'
    def get(s, k): return cv2.imread(s.path(k), 0)
    def view(s, k):
        P = s.P; f, F = P.F_PX, P.F_FOOT; return dict(f=f, F=F, vh=s.vh[k], U=P.U_VP, line=lambda z: P.U_VP + (s.X0 + s.TH * z) * f / z)
    def init(s, k, j): return C.plane_H(s.view(k), s.view(j), s.odo[k] - s.odo[j])


# camera set-ups of RailGoerl24: horizon row and width of one track per row, from the rail mask on single-track frames
RG = {**{q: dict(vh=213, slope=.62) for q in ('11', '12', '13', '14')}, **{q: dict(vh=134, slope=.71) for q in ('43', '46', '47', '48', '57', '44', '59')}, **{q: dict(vh=116, slope=.53) for q in ('54', '55')}}
NAMES = {'11': 'Gegenstaende-auf-Gleis', '12': 'Gegenstaende-auf-Gleis2', '13': 'Gegenstaende-auf-Gleis3', '14': 'Gegenstaende-auf-Gleis4', '43': 'Person-Liegend2-laengs', '46': 'Person-Liegend-laengs', '47': 'Person-Liegend-nebenGleis', '48': 'Person-Liegend-quer', '44': 'Person-Liegend-gestuerzt', '54': 'Random-Fahrt-mit-Zug-Umpositionierung', '55': 'Random-Fahrt', '57': 'Vorbeifahren-bei-Gruppen', '59': 'Weichenstellung'}


class Goerl:
    def __init__(s, rid):
        D = json.load(open(f'runs/error_explorer/data/v16__rg-{NAMES[rid]}.json', encoding='utf-8')); s.D = D; s.stems = D['stems']; s.dir = D['img']; s.n = len(s.stems); s.name = 'rg' + rid; s.rid = rid
        g = RG[rid]; s.h = 1.435 / g['slope']; s.f = 880.; s.F = s.f * s.h; s.vh = g['vh']; s.bands = ((5, 9), (9, 16), (16, 28)); s.lo, s.hi, s.ds = 5, 28, .25; s.search = (12, 12); s.tr = {}; s.lim = (-1e9, 1e9); s.skip = (0, 0)
        s.lines = []
        for x in D['frames']:
            b = np.array(x['band'], float).reshape(-1, 2); s.lines.append(None)
            if rid in ('11', '12', '13', '14'): s.lines[-1] = np.array([640., 0.008, 0.]); continue
            if len(b) < 8: continue
            d = b[:, 0] - s.vh; q = d > 40; X = np.c_[np.ones(q.sum()), d[q], 1e3 / d[q]]; y = b[q, 1]; w = np.ones(len(y))
            for _ in range(8): t = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]; w = 1 / np.sqrt(1 + ((y - X @ t) / 4) ** 2)
            s.lines[-1] = t
        ok = [t for t in s.lines if t is not None]
        if ok: s.lines = [np.median([q for q in s.lines[max(0, i - 2):i + 3] if q is not None] or ok, 0) for i in range(s.n)]
        q = f'{SC}/line_{rid}.npz'                      # anchored line (line.py)
        if os.path.exists(q) and rid not in ('11', '12', '13', '14'):
            q = np.load(q); s.anch = (float(q['x0']), float(q['th']), q['k'])
        p = f'{SC}/chain_{rid}.npz'
        if not os.path.exists(p): return
        q = np.load(p); s.H = q['H']; s.q = q['q']; d = np.array([s.step(i) for i in range(s.n - 1)])
        med = np.array([np.median(d[max(0, i - 3):i + 4]) for i in range(len(d))])
        s.bad = (s.q < 8) | (abs(d - med) > np.maximum(.8, .5 * abs(med))) | (abs(d) > 4.5)      # this step could not be lined up: start a new stretch, 1000 m away in place numbers
        s.bad &= ~((abs(d) < .05) & (s.q >= 8)); s.odo = np.r_[0, np.cumsum(np.where(s.bad, 1000., d))]
    def step(s, k):
        """travel from frame k to k+1: where do points of the track 6-13 m ahead land?"""
        v = s.view(k); z = np.array([6., 8., 10., 13.]); u, w = C.ap(s.H[k], v['line'](z), s.vh + s.F / z); return float(np.median(z - s.F / np.maximum(w - s.vh, 1)))
    def path(s, k): return s.dir + s.stems[k] + '.jpg'
    def get(s, k): return cv2.imread(s.path(k), 0)
    def view(s, k):
        if hasattr(s, 'anch'):
            x0, th, c = s.anch[0], s.anch[1], float(s.anch[2][k]); return dict(f=s.f, F=s.F, vh=s.vh, U=640., line=lambda z: 640 + (x0 + th * z + c * z ** 2 / 2) * s.f / z)
        t = s.lines[k]; return dict(f=s.f, F=s.F, vh=s.vh, U=640., line=lambda z: t[0] + t[1] * s.F / z + t[2] * 1e3 * z / s.F)
    def init(s, k, j):
        """chain k -> j through neighbours (H[i]: i -> i+1)"""
        M = np.eye(3)
        if j > k:
            for i in range(k, j): M = s.H[i] @ M
        else:
            for i in range(k - 1, j - 1, -1): M = np.linalg.inv(s.H[i]) @ M
        return M / M[2, 2]
