"""Shared helpers of the v26 part B studies: packages (ride, synthetic scenes), RailGoerl24 and OSDaR23 single frames. Never reads evaluate.py."""
import csv, json, os, sys
import numpy as np, cv2

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v26'))
import params as P
import camera as C
import railblob as B
from tracking import Ego

ROOT = os.environ.get('V26_DATA', os.path.expanduser('~/v23'))
PK, MAIN = ROOT + '/pk', ROOT + '/main'
OSD = os.environ.get('OSDAR_DIR', ROOT + '/osdar')
RGS = MAIN + '/eval/external/railgoerl24/seg'
THING = ~C._bg_lut
GEO0 = dict(F_PX=P.F_PX, F_TIMES_H=P.F_TIMES_H, F_FOOT=P.F_FOOT, CAM_H=P.CAM_H, V_H=P.V_H, U_VP=P.U_VP, BW_SLOPE=P.BW_SLOPE)
_a = json.load(open(os.path.join(PKG, 'solution_v26/anchor.json'))); ANCHOR = (_a['x0_m'], _a['theta_rad'])
gray = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE)


def set_geom(**kw):
    for k, v in GEO0.items():
        setattr(P, k, kw.get(k, v))


class Package:
    def __init__(self, path):
        self.path = path; self.fr = list(csv.DictReader(open(path + '/frames.csv')))
        self.ego = Ego(); self.ins = []
        un = None
        for r in csv.DictReader(open(path + '/ins.csv')):
            self.ego.add(r); h = np.radians(float(r['heading_deg']))
            un = h if un is None else un + (h - un + np.pi) % (2 * np.pi) - np.pi
            self.ins.append((int(r['time_ms']), float(un), float(r['speed_mps'])))
        self._t = np.array([r[0] for r in self.ins])

    stem = lambda s, i: f"{int(s.fr[i]['index']):04d}_{s.fr[i]['time_ms']}"
    t_exp = lambda s, i: int(s.fr[i]['time_ms']) - P.FRAME_LATENCY_MS
    odo = lambda s, i: s.ego.odo_at(s.t_exp(i))
    rail = lambda s, i: gray(f'{s.path}/seg/rail/{s.stem(i)}.png')
    labels = lambda s, i: gray(f'{s.path}/seg/labels/{s.stem(i)}.png')
    image = lambda s, i: cv2.imread(f'{s.path}/frames/{s.stem(i)}.jpg')

    def k_ins(self, i):
        t = self.t_exp(i); j = int(np.searchsorted(self._t, t, 'right'))
        return B._ins_curvature(self.ins[max(0, j - 400):j], t)

    def v_h(self, i):
        p = self.ego.pitch_at(self.t_exp(i))
        return P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * p if (p is not None and P.USE_PITCH_ROW) else P.V_H

    def run(self, i0, i1, warm=40, strip=None):
        """frames i0..i1 after a warm-up; yields dicts with everything the figures and the scores need"""
        tm, tr = B.TrackMap(ANCHOR), (B.BlobTracks() if hasattr(B, 'BlobTracks') else None)
        dm, st = (B.DoubtMap() if strip else None), None
        for i in range(max(0, i0 - warm), i1 + 1):
            rail, lab, vh, odo = self.rail(i), self.labels(i), self.v_h(i), self.odo(i)
            ax = B.fit(rail >= 128, tm, odo, v_h=vh, k_ins=self.k_ins(i))
            bl, info = B.missing_blobs(rail, ax, tm, lab, THING)
            trs = tr.update(bl, odo, vh, rail.shape[0]) if tr is not None else []
            if strip is not None:
                st = strip(dm, rail, ax, odo)
            if i >= i0:
                yield dict(i=i, rail=rail, labels=lab, v_h=vh, odo=odo, ax=ax, blobs=bl, info=info, tracks=trs, strip=st)


def rg_geom(scn, geo=json.load(open(os.path.join(PKG, 'eval/out/cue_refit_geometry.json')))):
    g, f = geo['scenarios'][scn], geo['f_px']
    set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'], BW_SLOPE=P.RAIL_BAND_W / g['h'])


def osdar_geom():
    set_geom(F_PX=4655.0, F_TIMES_H=4655.0 * 2.054, F_FOOT=4655.0 * 2.144, CAM_H=2.054, V_H=355.3, U_VP=670.3, BW_SLOPE=P.RAIL_BAND_W / 2.054)
