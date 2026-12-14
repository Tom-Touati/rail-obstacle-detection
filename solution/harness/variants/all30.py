"""All objects on the track as one list of tracks in track coordinates (place on the line = odometer + range).
One track per thing, one row per confirmed track. The core pipeline's own rows are thrown away: this layer reads its radar
bookkeeping, its segmenter view (FrameView), its far crop and its rail holes.

Per picture (Layer.step):
  1 radar echoes -> tracks; an echo's log-odds term grows with re-detections, decays when the radar stops listing it
  2 camera candidates: whole-frame segmenter pieces in our corridor, far-crop person peaks (one body per column), RailSem19
    'human' pieces confirmed by the far crop's person map, rail holes
  3 association in metres: one common row offset per picture, searched together with the one-to-one assignment; every
    offset's assignment weighted by exp(-cost / 2) gives the probability that a body is a track's; ownership is kept once
    decided; an echo's share of a body is weighted by its foot match (soft: w_j / sum w)
  4 DINOv3 strip regions (dino18) -> tracks, with the k-NN store's 'a thing' share of their embedding
  5 candidates that no track took open camera-only tracks (inside the gauge on both track axes, not on a listed echo)
  6 evidence as running means (object, person, infrastructure); classes with hysteresis; dino.txt names, checked
    against dino.txt's own patch map from NM_MIN_S px/m (nmap39, 'swap')
  publish: confidence = sigmoid of the log-odds, rising at most UP and falling at most DOWN per picture; the range moves at
    most a step per picture; an echo at a switch reads 'empty switch' or 'object on switch'; the word never steps back
    except once per track (BACK_N)

Every number and what it was set on (R reasoned, X external data, C the recording's calibration, D agent D on external DEV,
U given by the user). Values are the submitted ones (v41j):
  R_AT, R_STEP, R_CAP    -1.4, +0.25, -0.4   R: echo-first, p 0.20 at confirmation, 0.40 (over the 0.30 alarm line) after 4 more reports
  R_STALE, R_GONE        0.01 per s, 0.05 per picture   R: listed but not measured; no longer listed
  LIST_MS                2500 ms             R: an echo counts as listed for this long after its last report
  CAM_PRIOR              -2.0                the core's prior (p 0.12) for a place with no echo
  CAM_MAX                4.0                 camera evidence = CAM_MAX x its running mean
  ALPHA                  0.1 per picture     R: running means, a class is earned in about 1 s of pictures
  D_FAR, D_SEG, D_HOLE, D_HOLE_T, D_NEG   0.8, 0.8, 0.7, 0.35, 0.25   R: per-picture scores (person piece 1.0; strip region LLR / 2.5)
  S_NEG, S_FLAT          15, 90 px per m     X: below S_NEG a clear look says nothing; flat things are found from S_FLAT (external crops)
  WAS                    0.25                R: a track with this much evidence of its own is never 'infrastructure'
  A_HOLD, K_HOLD, A_MIN  0.01, 2, 0.003      R: kept evidence (20 s), forgotten over K_HOLD pictures per own picture; A_MIN when no
                                             detector that gave the evidence still looks at the place
  LOOK_SHARE             0.3                 R: a detector counts as a source with 30 % of the track's own-evidence pictures
  PP_ON, PP_OFF, PP_SRC  0.6, 0.3, 0.1       R: person / owner hysteresis; camera counts in 'sources' from PP_SRC
  OWN_KEEP               0.2                 R: an owner keeps its body while the picture gives it this share
  P_MIN_PX               14 px               the core's minimum height of a person piece
  FORGET_I, I_KNN, I_STEP, I_MAX   0.995, 0.5, 0.25, 6.0   R: infrastructure evidence (k-NN switch parts; infra-map cells)
  I_ON, I_OFF, I_CAM, I_CTX, INFRA_PEN   3.0, 1.5, -0.5, 1.5, 0.7   R: explained echo (confidence - INFRA_PEN), at-switch tag
  I_CELL, I_NEAR, I_BEYOND, I_WEDGE, I_GROW, I_SPAN, I_MINPX   5 m, 15 m, 60 m, 1.35, 0.5 m, 40 m, 6 px   R / ride+RailGoerl24 DEV:
                                             infra map (a wedge in our rail band); NEAR / BEYOND = a turnout's length
  EDGE_PX                rs19_band_width.json c_px   C, label-free: the RailSem19 band's constant mask-edge width, removed first
  GATE, LOC_SEG, LOC_FAR, LOC_HOLE   2 sigmas; 1.0, 1.0, 4.0 rows   R / C (the hole tracker's foot-row figure, core/railblob.py BlobTracks)
  K_OWN, OFF_M, FOOT_M, CB, SURE   3 sigmas, 1.5 m, 0.1 m, 9, 0.8   R: assignment gate, unmeasured radar / camera offset, foot
                                             height, cost of an unassigned body, share needed to move the running offset
  OPEN_LAT, MIN_OPEN_PX, MAX_H_M   1.2 m, 8 px, 4.5 m   R: a camera-only track opens only well inside the gauge, large enough
  HITS, WIN, STAND, MOVE   6 of 8, 10 standing, 1 x tolerance   D: confirmation rule of a camera-only track
  STILL, BAD             0.35 m per m, 3 pictures   R: a thing on the ground keeps its place while the train moves
  DINO_SIG, DINO_MIN_M, WIDE_COLS   0.075 x Z, 3 m, 12 of 15 columns   D: strip region place; band-wide ground change
  dino_spec, dino_table, dino_store, NAVG   'any:c2-8+b2-8@5', step18 files, 5   D: strides, LLR fit, k-NN store, mean of the
                                             last 5 region embeddings
  FAR_T, FAR_Z           0.025 beyond 400 m   X: the far crop's person level where it was measured externally
  DUP_N                  3 pictures          R: a camera-only track at an echo's place is merged into it
  GC_VOTES               6                   R: a ground change is called 'infrastructure' after 6 name votes without a thing
  Q_N, Q_ON, TXT_MIN_S, TXT_EVERY, NAME_N   5, 0.9, 8 px/m, 3, 4 of 6   D: dino.txt 'either' rule (dino18.two_step)
  NM_MIN_S               20 px per m         nmap39: from here a thing name must agree with its patch map
  FOOT_PX, FOOT_MIN, FOOT_W   2 rows, 5 m, 0.5   R: foot sigma = max(5 m, 2 Z^2 / F); a foot match w >= 0.5 counts
  SW2_N, SW2_K, SW2_FAR  5, 3, 0.025         U: 'object on switch' on 3 of 5 foot-matched detections (far peak >= 0.025)
  HC_FAR, HC_ZMIN        0.025, 200 m        X: RailSem19 'human' only where the far crop confirms it, never under 200 m
  RAIL_HALF_M            0.7535 m            standard gauge: a camera-only hole must cut both running rails
  UP, DOWN               0.6, 0.12 log-odds per picture   R
  S_STEP_M, S_STEP_R     0.5 m, 2 % of the range per picture   R
  REPORT_MIN, END_S, CAP_CAM, NEAR_M   0.05, 3 s, 0.85, 40 m   R: rows under 0.05 are not written; a camera-only row stays
                                             under 0.85; a place under the picture with clear last looks goes silent
  BACK_N                 25 pictures         R: the word may step back once, after 5 s without its evidence
"""
import collections, json, math, os

import cv2
import numpy as np

import crop25
import params as P
import rs19_seg
from variants import dino16, dino18, dtxt30, nmap39, span38

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_BW = json.load(open(os.path.join(os.path.dirname(ROOT), 'rail_models', 'rs19_band_width.json'), encoding='utf-8'))

DEF = dict(
    R_AT=-1.4, R_STEP=0.25, R_CAP=-0.4, R_STALE=0.01, R_GONE=0.05, LIST_MS=2500, CAM_PRIOR=-2.0, CAM_MAX=4.0,
    ALPHA=0.1, D_FAR=0.8, D_SEG=0.8, D_HOLE=0.7, D_HOLE_T=0.35, D_NEG=0.25, S_NEG=15.0, S_FLAT=90.0, WAS=0.25,
    A_HOLD=0.01, K_HOLD=2.0, A_MIN=0.003, LOOK_SHARE=0.3, PP_ON=0.6, PP_OFF=0.3, PP_SRC=0.1, OWN_KEEP=0.2, P_MIN_PX=14.0,
    FORGET_I=0.995, I_KNN=0.5, I_STEP=0.25, I_MAX=6.0, I_ON=3.0, I_OFF=1.5, I_CAM=-0.5, I_CTX=1.5, INFRA_PEN=0.7,
    I_CELL=5.0, I_NEAR=15.0, I_BEYOND=60.0, I_WEDGE=1.35, I_GROW=0.5, I_SPAN=40.0, I_MINPX=6.0, EDGE_PX=_BW['c_px'],
    GATE=2.0, LOC_SEG=1.0, LOC_FAR=1.0, LOC_HOLE=4.0, K_OWN=3.0, OFF_M=1.5, FOOT_M=0.1, CB=9.0, SURE=0.8,
    OPEN_LAT=1.2, MIN_OPEN_PX=8.0, MAX_H_M=4.5, HITS=6, WIN=8, STAND=10, MOVE=1.0, STILL=0.35, BAD=3,
    DINO_SIG=0.075, DINO_MIN_M=3.0, WIDE_COLS=12, dino_spec='any:c2-8+b2-8@5', dino_table='out/step18/llr18_v3.json',
    dino_store='out/step18/store18_v3.npz', NAVG=5, FAR_T=0.025, FAR_Z=400.0, DUP_N=3, GC_VOTES=6,
    Q_N=5, Q_ON=0.9, TXT_MIN_S=8.0, TXT_EVERY=3, NAME_N=4, NM_MIN_S=20.0, FOOT_PX=2.0, FOOT_MIN=5.0, FOOT_W=0.5,
    SW2_N=5, SW2_K=3, SW2_FAR=0.025, HC_FAR=0.025, HC_ZMIN=200.0, RAIL_HALF_M=0.7535,
    mdsw=False, mdsw_lag=False, par_strip=False, UP=0.6, DOWN=0.12, S_STEP_M=0.5, S_STEP_R=0.02, REPORT_MIN=0.05, END_S=3.0, CAP_CAM=0.85, NEAR_M=40.0, BACK_N=25)
sg = lambda x: 1.0 / (1.0 + math.exp(-x))
lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4))


class Tr:
    def __init__(self, i, s, var, k, odo):
        self.id, self.s, self.var, self.k0, self.odo0 = i, s, var, k, odo
        self.tid = self.rad = self.R = None             # radar echo bound to this track, its last report, its log-odds term
        self.cam = self.pos = self.pl = self.il = 0.0   # object evidence, its positive part, person evidence, infrastructure
        self.cls = 'object'; self.person = self.infra = self.expl = False
        self.hits = collections.deque(maxlen=64); self.conf = False; self.last = k; self.lat = None; self.did = None
        self.Lp = self.sp = None; self.ms = []; self.bad = 0; self.cl = 0.0; self.was = False; self.own = 0.0
        self.dup = 0; self.pim = 0.0; self.owner = False; self.mute = False; self.dead = False
        self.nsrc = {}; self.wd = 0.0; self.gc = False; self.nown = 0; self.ik = 0.0; self.q = None; self.qn = 0
        self.atsw = False; self.onw = False; self.fq = collections.deque(maxlen=16)
        self.rk = 0; self.pcls = 'object'; self.lown = 0; self.nback = 0; self.mine = -1
        self.name = None; self.nh = collections.deque(maxlen=6); self.tx = collections.deque(maxlen=6)


def seg_bodies(view, P, c_):
    """the whole-frame segmenter's pieces in our corridor that are not background; a piece that holds person pieces is given by those"""
    comps = view._components(); par = {c['k'] for c in comps if c['kind'] == 'person'}; out = []
    for c in comps:
        if c['kind'] == 'thing' and (c['k'] in par or c['person_frac'] >= 0.5): continue
        if c['h'] * c['Z'] / P.F_PX > c_['MAX_H_M']: continue
        out.append(dict(u=float(c['u']), v=float(c['v']), top=float(c['top']), h=float(c['h']), w=float(c['w']),
                        Z=float(c['Z']), lat=float(c['lat']), person=c['kind'] == 'person', src='seg',
                        cut=bool(c['v'] >= view.H - 2), sig=c_['LOC_SEG'], on=bool(view.centre_at(c['v'])[1])))
    out.sort(key=lambda b: -b['v']); keep = []
    for b in out:                                       # pieces of one body above each other (legs / vest) are one body
        m = next((k for k in keep
                  if min(k['u'] + k['w'] / 2, b['u'] + b['w'] / 2) - max(k['u'] - k['w'] / 2, b['u'] - b['w'] / 2) >= 0.5 * min(k['w'], b['w'])
                  and b['v'] >= k['top'] - 0.3 * k['h'] - 2), None)
        if m is None: keep.append(b)
        else: m['top'] = min(m['top'], b['top']); m['h'] = m['v'] - m['top'] + 1; m['person'] = m['person'] or b['person']
    return keep


def far_bodies(far, view, objs, P, c_, sh):
    """every person peak of every far crop of this picture, one body per column"""
    if not far.past: return []
    T = far.T['single']; rec = far.past[-1]; ob = {o['tid']: o for o in objs}; peaks = []; hps = []
    for tid, (f, m) in rec['maps'].items():
        if m is None or tid not in ob: continue
        Z = ob[tid]['z_cam']; hp = crop25.HK / Z; hps.append(hp); b = crop25.boxmean(m, hp).copy()
        tu = P.CORRIDOR_HALF_M * P.F_PX / Z; x = np.arange(crop25.N)
        b[:, np.abs(x - crop25.FX) > tu + 1] = 0
        b[np.abs(np.arange(crop25.N) - crop25.FY) > c_['GATE'] * (sh ** 2 + c_['LOC_FAR'] ** 2) ** 0.5 + 2] = 0; top = None
        thr = c_['FAR_T'] if Z >= c_['FAR_Z'] else T['threshold']      # the external level where it was measured; nearer the core's
        for _ in range(3):
            y_, x_ = np.unravel_index(int(np.argmax(b)), b.shape); s = float(b[y_, x_])
            if s <= thr or (top is not None and s < 0.3 * top): break
            top = s if top is None else top; peaks.append((f[0] + x_ - crop25.FX, f[1] + y_ - crop25.FY, s, hp))
            b[:, max(0, int(x_ - 0.5 * hp) - 1):int(x_ + 0.5 * hp) + 2] = 0
    out = []
    if peaks:
        w = 0.35 * float(np.mean(hps))
        for u, v, s, hp in sorted(peaks, key=lambda p: -p[2]):
            c = next((c for c in out if abs(c['u'] - u) < max(w, 2.0)), None)
            if c is None: out.append(dict(u=float(u), vs=[v], s=s, hp=hp))
            else: c['vs'].append(v)
    res = []
    for c in out:
        v = float(np.median(c['vs'])); Z = view.range_of_row(v)
        if not np.isfinite(Z): continue
        uc, _ = view.centre_at(v)
        res.append(dict(u=c['u'], v=v, top=v - c['hp'], h=c['hp'], w=0.35 * c['hp'], Z=float(Z), lat=float((c['u'] - uc) * Z / P.F_PX),
                        person=True, src='far', cut=False, sig=c_['LOC_FAR'], score=c['s']))
    return res


class Store30:
    """k-NN store of DINOv3 region embeddings from external DEV recordings (agent D's file: X, y, classes, n_things).
    k nearest by cosine, similarity-weighted votes -> (class, its share, share of any thing class, is the class a thing, best not-a-thing class)."""
    NOT_INFRA = ('clear track', 'ballast or vegetation')

    def __init__(self, path, k=10):
        z = np.load(path, allow_pickle=True)
        self.X = z['X'].astype(np.float32); self.y = z['y']; self.k = k
        self.classes = [str(q) for q in z['classes']]; self.nt = int(z['n_things'])

    def __call__(self, v):
        v = v / max(float(np.linalg.norm(v)), 1e-9); c = self.X @ v; o = np.argsort(-c)[:self.k]
        w = np.zeros(len(self.classes)); np.add.at(w, self.y[o], np.maximum(c[o], 0)); kk = int(w.argmax()); t = max(float(w.sum()), 1e-9)
        return self.classes[kk], float(w[kk] / t), float(w[:self.nt].sum() / t), kk < self.nt, self.classes[self.nt + int(w[self.nt:].argmax())]


class Layer:
    """The track layer. step(p, f, st) reads the core front end p after its on_frame and returns this picture's rows."""
    def __init__(self, c_=DEF):
        self.c, self.D = c_, dino16
        self.dn = dino18.Dino18()                                   # DINOv3 strip network
        self.dT = json.load(open(os.path.join(ROOT, c_['dino_table']), encoding='utf-8'))
        store = os.path.join(ROOT, c_['dino_store'])
        assert os.path.exists(store), 'k-NN store missing: ' + store
        assert self.dT.get('model', dino16.MODEL) == dino16.MODEL, f"strip model {dino16.MODEL}, evidence fit for {self.dT.get('model')}"
        self.txt = dtxt30.Txt()                                     # dino.txt namer
        self.T = []; self.by = {}; self.nid = 0; self.rn = {}; self.k = -1; self.uc = None; self.b0 = 0.0; self.IW = {}
        self.near_echo = set(); self.echo_j = set(); self.nmap = None; self.span = None; self.dmem = {}
        self.det = dino18.Multi(dict(V_H=P.V_H, U_VP=P.U_VP, F_PX=P.F_PX, F_FOOT=P.F_FOOT), c_['dino_spec'])
        self.store = Store30(store)
        if c_.get('mdsw'):                                          # v42: the switch scorer is loaded and warmed up here, not in a picture
            from variants import mdsw
            self.mds = mdsw.Scorer(); self.mds.warm(self.det.zc, P.F_FOOT / P.F_PX)

    def prefetch(self, f):
        """par_strip: start this picture's strip + DINOv3 features (axis = the previous picture's) in a worker thread and CUDA stream"""
        import torch
        img = f.get('image'); uc = self.uc
        if not self.c.get('par_strip') or uc is None or img is None or img.shape[0] < 100: return
        if getattr(self, '_pool', None) is None:
            import concurrent.futures as cf
            self._pool = cf.ThreadPoolExecutor(1); self._sst = torch.cuda.Stream() if torch.cuda.is_available() else None
        D, g, geo, dn, st_ = self.D, self.det.g, (self.det.v, self.det.s, self.det.nr), self.dn, self._sst
        if st_ is not None: st_.wait_stream(torch.cuda.current_stream())

        def run():
            x = D.strip(img, uc, g, geo)
            if st_ is None: return uc, x, dn(x), dn.F
            with torch.cuda.stream(st_): A = dn(x)
            st_.synchronize(); return uc, x, A, dn.F
        self._pre = self._pool.submit(run)

    def mdsw_on(self, T, odo):
        """v42: 'object on switch' when the mean of the in-rails masked-DINOv3 scores of pictures j, j-2, j-4 reaches the threshold; scored
        only for an echo at a switch until its word is fixed. mdsw_lag: picture i's score is started now and read at the first later picture where it has finished (never waited for)"""
        k = self.k; d = T.__dict__.setdefault('mds', {}); cam = P.F_FOOT / P.F_PX; here = getattr(self, '_stk', None) == k
        if self.c.get('mdsw_lag'):
            q = T.__dict__.setdefault('mdq', {})
            for kk in sorted(q):
                if kk < k and q[kk].done():          # non-blocking: a score not finished yet is read on a later picture
                    s_ = q.pop(kk).result()
                    if s_ is not None: d[kk] = s_
            if here and k not in d and k not in q: q[k] = self.mds.submit(self.dn.F, self.det.zc, T.s - odo, cam)
        elif here and k not in d:
            s_ = self.mds.score(self.dn.F, self.det.zc, T.s - odo, cam)
            if s_ is not None: d[k] = s_
        j = max(d) if d else None; v = [d[x] for x in (j, j - 2, j - 4) if x in d] if j is not None else []
        return len(v) == 3 and float(np.mean(v)) >= self.mds.thr

    def foot_sig(self, z):
        """range sigma of a foot row: FOOT_PX rows of error at Z = F / (v - v_h) give dZ = Z^2 / F * FOOT_PX, floored at the 5 m scoring gate"""
        return max(self.c['FOOT_MIN'], z * z / P.F_TIMES_H * self.c['FOOT_PX'])

    def foot_w(self, zf, z):
        s_ = self.foot_sig(max(z, 1.0)); return math.exp(-0.5 * ((zf - z) / s_) ** 2)

    def new(self, s, var, odo, tid=None):
        """a track's id says what first saw it: r<echo id> (a re-used echo id gets a letter) or c<number>; it never changes"""
        if tid is None: self.nid += 1; i = f'c{self.nid}'
        else: n = self.rn.get(tid, 0); self.rn[tid] = n + 1; i = f'r{tid}' + ('' if n == 0 else chr(ord('a') + n))
        t = Tr(i, s, var, self.k, odo); self.T.append(t); return t

    def dino(self, f, view, odo_exp):
        """the strip detector's regions of this picture, each with the k-NN store's answer for its track's embeddings"""
        D, c, dn = self.D, self.c, self.dn; uc = self.uc; m = f.get('rail'); img = f.get('image')
        if m is not None:
            x = D.centre(m >= 128, self.det.g); self.uc = x if x is not None else uc      # this picture's axis is for the NEXT picture
        if uc is None or img is None or img.shape[0] < 100: return []
        pre = self.__dict__.pop('_pre', None); pre = pre.result() if pre is not None else None
        if pre is not None and pre[0] is uc: A = pre[2]; dn.F = pre[3]                # par_strip: computed while the core front end ran
        else: A = dn(D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)))
        self._stk = self.k; out = []
        for t in self.det.step(A, odo_exp):
            mem = self.dmem.setdefault(t['id'], dict(q=[], k=None, ev=[]))
            if t['reg'] is not None and dn.F is not None:
                cl = t['reg']['cells']
                mem['ev'] = (mem['ev'] + [(dn.F[cl[:, 0], cl[:, 1]].mean(0).cpu().numpy(), t['s'])])[-c['NAVG']:]
                kc, sh, q, thing, _ = self.store(sum(e_ * s_ for e_, s_ in mem['ev'])); mem['q'].append(q); mem['k'] = (kc, sh, thing)
            q = float(np.mean(mem['q'])) if mem['q'] else 0.5
            wide = t['reg'] is not None and len({int(j_) for i_, j_ in t['reg']['cells'] if i_ >= t['reg']['i1'] - 2}) >= c['WIDE_COLS']
            out.append(dict(id=t['id'], z=t['z'], lat=t['lat'], hit=t['reg'] is not None, llr=D.llr(self.dT, t['zs'], t['n'], q),
                            q=q, knn=mem['k'], n=t['n'], wide=wide))     # wide: hot across the band at its foot rows (a ground change)
        return out

    # ------------------------------------------------------------------ one picture
    def step(self, p, f, state):
        """state: the core's result for this picture ({'odo', 'objects', 'view'}), None before the INS is ready"""
        c = self.c; self.k += 1; k = self.k
        if state is None: return []
        view = state['view']; t = int(f['time_ms']); odo = state['odo']; odo_exp = p.ego.odo_at(t - P.FRAME_LATENCY_MS); sh = float(P.HORIZON_SD_PX); FF = P.F_FOOT
        far, blob = p.far, p.blob

        # 1 radar echoes -> tracks
        objs = []
        for o in state['objects']:
            tid = int(o['id'][1:]); rt = p.radar.tracks.get(tid)
            listed = rt is not None and rt.last_report_ms is not None and t - rt.last_report_ms <= c['LIST_MS']
            objs.append(dict(tid=tid, z_cam=o['s_obj'] - odo_exp)); T = self.by.get(tid)
            if T is not None and abs(T.rad['s'] - o['s_obj']) > 30.0 and not listed: continue
            if T is None:
                if not (o['confirmed'] and listed) or o['s_obj'] - odo <= 0: continue
                # a camera-only track at this place takes the echo and keeps its id
                near = [x for x in self.T if x.tid is None and abs(x.s - o['s_obj']) <= c['GATE'] * max(3.0, x.var ** 0.5)]
                T = min(near, key=lambda x: abs(x.s - o['s_obj'])) if near else self.new(o['s_obj'], 0.1, odo, tid)
                T.tid = tid; self.by[tid] = T; T.conf = True
            ok = o['confirmed']; s_ = o['s_obj']
            if not ok and listed and o['n'] >= P.CONFIRM_N and rt.meas:
                # once a track, an echo the radar still lists stays one although its ranges no longer fit a still thing:
                # its place follows a line through its last four measurements, read at this picture's time
                ok = True; mm = rt.meas[-4:]; s_ = float(np.median([m_[3] for m_ in mm[-3:]]))
                if len(mm) >= 3 and mm[-1][0] > mm[0][0]:
                    a1, a0 = np.polyfit([(m_[0] - mm[-1][0]) / 1000.0 for m_ in mm], [m_[3] for m_ in mm], 1)
                    s_ = float(a0 + a1 * min(2.0, max(0.0, (t - mm[-1][0]) / 1000.0)))
            T.rad = dict(s=s_, n=o['n'], stale=o['stale_s'], listed=listed, ok=ok)
        for T in self.T:
            if T.tid is None: continue
            r = T.rad
            if r['listed'] and r['ok']:
                T.R = min(c['R_CAP'], c['R_AT'] + c['R_STEP'] * (r['n'] - P.CONFIRM_N)) - c['R_STALE'] * r['stale']; T.s = r['s']; T.var = 0.1
            else: T.R = max(c['CAM_PRIOR'], (T.R if T.R is not None else c['R_AT']) - c['R_GONE'])
        if view is None: return self.publish(odo, None)

        # 2 camera candidates
        bod = seg_bodies(view, P, c)
        fb_ = far_bodies(far, view, objs, P, c, sh)
        bod += self.human_bodies(view, P, fb_, far)
        for b in fb_:
            m = next((x for x in bod if x['person'] and abs(x['u'] - b['u']) < 0.35 * max(x['h'], b['h'])
                      and min(x['v'], b['v']) - max(x['top'], b['top']) > 0.5 * min(x['h'], b['h'])), None)
            if m is None: bod.append(b)
            else: m['far'] = True
        holes = list(blob.blobs)
        for h in holes:
            h['_v'] = view.v_h + FF / max(h['z_foot'], 1.0); h['_on'] = next((b for b in bod if blob.on_body(h, b)), None)
            if h['_on'] is not None: h['_on']['hole'] = h
        cand = ([dict(kind='body', v=b['v'], sig=b['sig'], lat=b['lat'], cut=b['cut'], x=b) for b in bod]
                + [dict(kind='hole', v=h['_v'], sig=c['LOC_HOLE'], lat=h['lat'], cut=bool(h.get('foot_cut')), x=h) for h in holes if h['_on'] is None])

        # 3 association in metres (written in rows: sigma_z = sigma_rows Z^2 / (f h))
        vis = []
        for T in self.T:
            z = T.s - odo_exp
            if z <= 1.0: continue
            vis.append((T, view.row_of(z), (T.var ** 0.5) * FF / (z * z), z))

        def isp(x):                                     # a person body: a far-crop body (no measured height) or a high enough piece
            return x['person'] and (x['src'] == 'far' or x.get('far') or x['h'] >= c['P_MIN_PX'])
        got, ui, beta, PI = self.associate(cand, vis, view, sh)
        frame = {}                                      # track id -> what the camera has on it in this picture
        for (j, kind), a in got.items():
            T = vis[j][0]; d = frame.setdefault(T.id, {}); d[kind] = a['x']
            if kind == 'body' and a['x'].get('hole') is not None: d['hole'] = a['x']['hole']
        # ownership, once decided, is kept: a track whose share of the bodies has a running mean >= PP_ON (until < PP_OFF) is an
        # owner; it claims its most probable body while the picture gives it at least OWN_KEEP, and the others' share goes to it
        for j, (T, r, sr, z) in enumerate(vis):
            tot = min(1.0, sum(pp for (i, jj), pp in PI.items() if jj == j))
            if any(jj == j for (i, jj) in PI): T.pim += c['ALPHA'] * (tot - T.pim)
            T.owner = T.pim >= c['PP_ON'] or (T.owner and T.pim >= c['PP_OFF'])
        claim = {}
        for j, (T, r, sr, z) in enumerate(vis):
            if not T.owner: continue
            q = max(((pp, i) for (i, jj), pp in PI.items() if jj == j), default=None)
            if q is not None and q[0] >= c['OWN_KEEP']: claim.setdefault(q[1], set()).add(j)
        for i, js in claim.items():
            mine_ = sum(pp for (ii, jj), pp in PI.items() if ii == i and jj in js)
            rest = sum(pp for (ii, jj), pp in PI.items() if ii == i and jj not in js)
            if mine_ > 0 and rest > 0:
                for key in [key for key in PI if key[0] == i]: PI[key] = PI[key] * (mine_ + rest) / mine_ if key[1] in js else 0.0
        # foot match: body i's share for echo track j is w_j / sum w, w = exp(-0.5 ((Z_foot - z) / foot_sig(z))^2); FW = (share, raw w)
        FW = {}
        for i, a in enumerate(cand):
            if a['kind'] != 'body' or a['cut']: continue
            zf = FF / max(a['v'] - beta - view.v_h, 0.5)
            ws = [(self.foot_w(zf, z), j) for j, (T, r, sr, z) in enumerate(vis) if T.tid is not None]
            sw_ = sum(w_ for w_, j in ws)
            for w_, j in ws: FW[(i, j)] = (w_ / sw_ if sw_ > 1e-12 else 1.0 / len(ws), w_)
        # every track gets its most probable body with that probability; a body probably nobody's may open a track
        for j, (T, r, sr, z) in enumerate(vis):
            q = max(((pp, i) for (i, jj), pp in PI.items() if jj == j), default=None); d = frame.setdefault(T.id, {})
            if q is not None and q[0] >= 0.05:
                fw_ = (lambda i: FW[(i, j)][0] if (i, j) in FW else 1.0) if T.tid is not None else (lambda i: 1.0)
                d['body'] = cand[q[1]]['x']; d['pi'] = q[0] * fw_(q[1])
                own = [(pp * fw_(i), cand[i]['x']) for (i, jj), pp in PI.items() if jj == j]
                d['dp'] = min(1.0, sum(pp * (1.0 if x['person'] and x['src'] == 'seg' else c['D_FAR'] if x['src'] == 'far' else c['D_SEG']) for pp, x in own))
                own_pp = [(pp, cand[i]['x']) for (i, jj), pp in PI.items() if jj == j]      # the person evidence stays unweighted
                d['pp'] = min(1.0, sum(pp for pp, x in own_pp if isp(x))) - 0.5 * min(1.0, sum(pp for pp, x in own_pp if not x['person']))
                if T.tid is not None:                   # raw foot weight of a body above its detector's external level
                    d['fq'] = max((FW[(i, j)][1] for (i, jj), pp in PI.items()
                                   if jj == j and pp >= 0.05 and (i, j) in FW and (cand[i]['x']['src'] != 'far' or cand[i]['x'].get('score', 0.0) >= c['SW2_FAR'])), default=0.0)
                if d['body'].get('hole') is not None: d['hole'] = d['body']['hole']
            elif not (d.get('body') is not None and d['body']['cut']): d.pop('body', None)
        for i, a in enumerate(cand):
            # a body may open a camera-only track when it is probably nobody's, and, inside an echo's range interval, only when
            # every such echo already has a body of its own (more bodies than echoes)
            if a['kind'] == 'body' and not a['cut']:
                free = 1.0 - sum(pp for (ii, jj), pp in PI.items() if ii == i) >= 0.5
                if free and i in self.near_echo:
                    free = all(any(pp >= 0.5 and ii != i for (ii, jj), pp in PI.items() if jj == j) for j in self.echo_j
                               if abs(a['v'] - vis[j][1]) <= 3 * (sh * sh + a['sig'] ** 2) ** 0.5 + 3 * vis[j][2])
                if free: ui.discard(i)
                else: ui.add(i)
        self.infra_map(view, odo_exp)
        if self.span is None: self.span = span38.SpanMap(W0=P.RAIL_BAND_W, CELL=c['I_CELL'])
        self.span.update(span38.profile(view, P, edge_px=c['EDGE_PX']), odo_exp)

        # 4 the strip detector's regions, in metres
        dets = self.dino(f, view, odo_exp)
        live = {d['id'] for d in dets}
        for T in self.T:                                # a track bound to a strip track that is no longer reported is free again
            if T.did is not None and T.did not in live: T.did = None
        for d in dets:
            s = odo_exp + d['z']; sd = max(c['DINO_MIN_M'], c['DINO_SIG'] * d['z']); T = next((x for x in self.T if x.did == d['id']), None)
            if T is not None and abs(T.s - s) > 2 * c['GATE'] * (sd * sd + T.var) ** 0.5: T.did = None; T = None
            if T is None:                               # the region lies where a body of this picture stands (same range, same side)
                for T_, r_, sr_, z_ in vis:
                    b_ = frame.get(T_.id, {}).get('body')
                    if (b_ is not None and not b_['cut'] and frame[T_.id].get('pi', 1.0) >= 0.5 and T_.did is None
                            and abs(FF / max(b_['v'] - beta - view.v_h, 0.5) - d['z']) <= max(3.0, 0.15 * d['z']) and abs(b_['lat'] - d['lat']) <= 1.0):
                        T = T_; T.did = d['id']; break
            if T is None:                               # else the nearest free track: 3 sigmas for an echo, GATE for a camera-only track
                near = [x for x in self.T if x.did is None and abs(x.s - s) <= (3.0 if x.tid is not None else c['GATE']) * (sd * sd + x.var) ** 0.5
                        and (x.lat is None or x.tid is not None or abs(x.lat - d['lat']) <= 1.0)]
                T = min(near, key=lambda x: abs(x.s - s)) if near else None
                if T is None: T = self.new(s, sd * sd, odo); T.conf = True; T.lat = d['lat']
                T.did = d['id']
            frame.setdefault(T.id, {})['dino'] = d; d['_s'] = s; d['_sd'] = sd

        # 5 candidates no track took open camera-only tracks
        ax = blob.ax
        for i, a in enumerate(cand):
            if i in ui or a['cut']: continue
            x = a['x']; z = FF / max(a['v'] - beta - view.v_h, 0.5)
            if a['kind'] == 'body' and (x['h'] < c['MIN_OPEN_PX'] or abs(a['lat']) > c['OPEN_LAT'] or not x.get('on', False)): continue
            if a['kind'] == 'hole' and not x.get('steady'): continue
            if a['kind'] == 'hole' and not self.cuts_rails(x, blob): continue
            # a candidate whose foot is within sigma of a listed echo is that echo's evidence, never a new track
            if any(T_.tid is not None and T_.rad is not None and T_.rad['listed'] and abs(z - z_) <= self.foot_sig(z_) for T_, r_, sr_, z_ in vis): continue
            if a['kind'] == 'hole':                     # a hole within 3 sigmas of an echo's range is that echo's
                e_ = [(abs(a['v'] - r - beta) / (sh * sh + a['sig'] ** 2 + sr_ * sr_ + (c['OFF_M'] * FF / (z_ * z_)) ** 2) ** 0.5, T_)
                      for T_, r, sr_, z_ in vis if T_.tid is not None and 'hole' not in frame.get(T_.id, {})]
                e_ = [q for q in e_ if q[0] <= 3.0]
                if e_: frame.setdefault(min(e_, key=lambda q: q[0])[1].id, {})['hole'] = x; continue
            if a['kind'] == 'body' and ax is not None:  # the second track axis (the rail-hole layer's fit) must also put it inside the gauge
                u2 = float(ax.u[int(min(max(x['v'], 0), ax.H - 1))])
                if np.isfinite(u2) and abs((x['u'] - u2) * x['Z'] / P.F_PX) > c['OPEN_LAT']: continue
            sr = (sh * sh + a['sig'] ** 2) ** 0.5; T = self.new(odo_exp + z, (sr * z * z / FF) ** 2, odo); T.lat = a['lat']; frame[T.id] = {a['kind']: x}
            if a['kind'] == 'body' and x.get('hole') is not None: frame[T.id]['hole'] = x['hole']
        for C in [T for T in self.T if T.tid is None]:  # a camera-only track at an echo's place is the echo's thing, unless both own different bodies
            zc = C.s - odo_exp
            if zc <= 1.0: continue
            R = min((T for T in self.T if T.tid is not None and T.s - odo_exp > 1.0), key=lambda T: abs(T.s - C.s), default=None)
            if R is None: continue
            sm = (C.var + (sh * zc * zc / FF) ** 2 + c['OFF_M'] ** 2) ** 0.5; fc, fr = frame.get(C.id, {}), frame.get(R.id, {})
            two = (fc.get('body') is not None and fr.get('body') is not None and fc['body'] is not fr['body']
                   and fc.get('pi', 1.0) >= 0.5 and fr.get('pi', 1.0) >= 0.5)
            C.dup = C.dup + 1 if abs(C.s - R.s) <= 2.0 * sm and not two else 0
            if C.dup >= c['DUP_N']:
                R.cam = max(R.cam, C.cam); R.pl = max(R.pl, C.pl); R.own = max(R.own, C.own); R.was = R.was or C.was
                R.pos = max(R.pos, C.pos); R.lat = C.lat if R.lat is None else R.lat
                if R.did is None: R.did = C.did
                if R.q is None: R.q, R.qn = C.q, C.qn
                if not R.nh: R.nh, R.tx, R.name = C.nh, C.tx, C.name
                for kk, vv in fc.items(): fr.setdefault(kk, vv)
                frame[R.id] = fr; frame.pop(C.id, None); self.T.remove(C)

        # 6 evidence: running means (ALPHA) of per-picture scores; a body counts with the probability that it is this track's
        todo = []; far_lo, far_hi = crop25.Z_MIN, crop25.Z_MAX
        for T in self.T:
            z = T.s - odo_exp; d = frame.get(T.id, {}); b = d.get('body'); h = d.get('hole'); dn = d.get('dino'); s_px = P.F_PX / max(z, 1.0)
            cues = view.cues(z, []) if z > 5 else None; inview = cues is not None
            dhit = dn is not None and dn['hit']
            if T.tid is not None:                       # a detection above its external level, foot-matched to the echo (raw w >= FOOT_W)
                q_ = d.get('fq', 0.0) if b is not None else 0.0
                if h is not None and h.get('steady'): q_ = max(q_, self.foot_w(h.get('z_foot') or FF / max(h['_v'] - beta - view.v_h, 0.5), z))
                if dhit: q_ = max(q_, self.foot_w(dn['z'], z))
                T.fq.append(q_ >= c['FOOT_W'])
            hit = b is not None or h is not None or dhit
            # a clear look: in view, nothing seen, resolved (an echo's place only at flat-thing size S_FLAT), within the mask's reach
            clear = (inview and not hit and s_px >= (c['S_FLAT'] if T.tid is not None else c['S_NEG']) and z <= cues['reach_m']
                     and not cues['occluded'] and cues['gap'] is not None and cues['gap'] < 0.3)
            if clear and T.tid is not None and T.rad['listed'] and T.rad['ok']: clear = False      # an echo the radar still reports is not lowered by clear looks
            flat = clear and s_px >= c['S_FLAT']
            if hit or clear or (inview and not cues['occluded']):
                pi = d.get('pi', 1.0); dp = 0.0; dm = 0.0; a_ = c['ALPHA']
                if b is not None: dp = d['dp'] if 'dp' in d else pi * (1.0 if b['person'] and b['src'] == 'seg' else c['D_FAR'] if b['src'] == 'far' else c['D_SEG'])
                dpb = dp
                if h is not None: dp = max(dp, c['D_HOLE'] if h.get('steady') else c['D_HOLE_T'])
                if dhit: T.wd += a_ * ((1.0 if dn['wide'] else 0.0) - T.wd)
                T.gc = T.wd >= 0.5 and not T.person and T.name is None      # a ground change across the band with no thing name: not an object
                if dhit and not T.gc: x_ = max(-1.0, min(1.0, dn['llr'] / 2.5)); dp = max(dp, x_); dm = min(dm, max(x_, -c['D_NEG']))
                if clear: dm = -c['D_NEG']
                if T.gc: dp = dpb                       # (the hole under a ground change is the same ground change)
                dd = dp if dp > 0 else dm
                if T.was and (dp <= 0 or c['CAM_MAX'] * dd < T.cam) and not flat:
                    # a still thing that had evidence of its own does not leave: its evidence is forgotten slowly, and only
                    # against a detector that gave it a real share and is still looking at the place
                    tot_ = max(1, sum(T.nsrc.values())); big = {q for q, n_ in T.nsrc.items() if n_ >= c['LOOK_SHARE'] * tot_}
                    looking = bool(big & {'seg', 'hole', 'dino'}) or ('far' in big and far_lo <= z <= far_hi)
                    if inview:
                        rate = max(c['A_HOLD'], 1.0 / (1.0 / a_ + c['K_HOLD'] * T.nown)) if looking else c['A_MIN']
                        T.cam += rate * (max(0.0, c['CAM_MAX'] * dd) - T.cam)
                elif inview or c['CAM_MAX'] * dd > T.cam: T.cam += a_ * (c['CAM_MAX'] * dd - T.cam)
                T.pos += a_ * (max(dd, 0.0) - T.pos); T.cl += a_ * ((1.0 if flat else 0.0) - T.cl)
                # evidence that is this track's own (not a share of a body that several echoes could own)
                mine = h is not None or (dhit and dp > 0) or (b is not None and pi >= 0.5)
                if mine and dd > 0:
                    T.mine = k; T.nown += 1
                    for q in ({b['src']} if b is not None and pi >= 0.5 else set()) | ({'hole'} if h is not None else set()) | ({'dino'} if dhit and dp > 0 else set()):
                        T.nsrc[q] = T.nsrc.get(q, 0) + 1
                T.own += a_ * ((dd if mine and dd > 0 else 0.0) - T.own); T.was = T.was or T.own >= c['WAS']
                ps = 0.0
                if b is not None: ps = d['pp'] if 'pp' in d else pi if isp(b) else -0.5 * pi if not b['person'] else 0.0
                if inview or ps > T.pl: T.pl += (c['A_HOLD'] if T.was and b is None else a_) * (ps - T.pl)      # below the picture the class is held
                if dhit and dn['q'] is not None: T.q = dn['q']; T.qn = dn['n']
                kf = dhit and dn['knn'] is not None and not dn['knn'][2] and dn['knn'][0] not in Store30.NOT_INFRA and dn['knn'][1] >= 0.5
                T.ik = c['FORGET_I'] * T.ik + (c['I_KNN'] if kf else 0.0)
                cells = range(int((T.s - c['I_NEAR']) // c['I_CELL']), int((T.s + c['I_BEYOND']) // c['I_CELL']) + 1)
                T.il = min(c['I_MAX'], c['I_STEP'] * max((self.IW.get(q, 0) for q in cells), default=0) + T.ik)
            if hit and (b is None or d.get('pi', 1.0) >= 0.3 or h is not None or dn is not None): T.last = k
            T.hits.append(hit)
            if b is not None: T.lat = b['lat'] if T.lat is None else T.lat + 0.3 * (b['lat'] - T.lat)
            elif h is not None and T.lat is None: T.lat = h['lat']
            if b is not None and d.get('pi', 1.0) < 0.5: b = None      # a body that is probably another track's does not move this one
            if T.tid is None and (b is not None or h is not None or dn is not None):      # a camera-only place: Kalman on the foot-row ranges
                # a person piece standing on a strip region takes the region's foot range (a piece's lower edge reads 4-7 % long)
                if (b is not None or h is not None) and not (dhit and b is not None and b['person']):
                    a = b if b is not None else h; v = a['v'] if b is not None else a['_v']; zz = FF / max(v - beta - view.v_h, 0.5)
                    r = (((sh * sh + (b['sig'] if b is not None else c['LOC_HOLE']) ** 2) ** 0.5) * zz * zz / FF) ** 2; m = odo_exp + zz
                    if b is not None and b['cut']: m = None
                else: m = dn['_s']; r = dn['_sd'] ** 2
                if m is not None:
                    g = T.var / (T.var + r); T.s += g * (m - T.s); T.var = (1 - g) * T.var + 0.02
                    if dn is None or b is not None or h is not None: T.ms.append((odo_exp, m, r ** 0.5))
                T.bad = 0 if self.still(T) else T.bad + 1
            if not T.conf:
                rec = list(T.hits)[-c['WIN']:]; tol = max(3.0, 0.15 * max(z, 1.0)); st = list(T.hits)[-c['STAND']:]
                if T.bad == 0 and ((sum(rec) >= c['HITS'] and odo - T.odo0 >= c['MOVE'] * tol) or (len(st) >= c['STAND'] and all(st) and odo - T.odo0 < 0.3)): T.conf = True
            # classes, with hysteresis
            T.person = T.pl >= c['PP_ON'] or (T.person and T.pl >= c['PP_OFF'])
            if not T.person and T.mine == k and inview and s_px >= c['TXT_MIN_S'] and (k + T.k0) % c['TXT_EVERY'] == 0:
                v_ = b['v'] if b is not None else view.row_of(z); u_ = b['u'] if b is not None else view.centre_at(v_)[0] + (T.lat or 0.0) * s_px
                todo.append((T, v_, u_, s_px))
            # explained by infrastructure seen at its place (the confidence falls); never an echo the radar still reports
            T.expl = not T.person and not T.was and ((T.il >= c['I_ON'] and T.cl >= 0.5 and T.cam <= c['I_CAM']) or (T.expl and T.il >= c['I_OFF'] and T.cam <= 0.0))
            if T.tid is not None and T.rad['listed'] and T.rad['ok']: T.expl = False
            # the CLASS says 'infrastructure' only when the k-NN named an infrastructure part there, or for a ground change with no name
            T.infra = (T.expl and T.ik >= c['I_ON']) or (T.gc and not T.was and len(T.nh) >= c['GC_VOTES'])
            T.cls = 'person' if T.person else 'infrastructure' if T.infra else 'object'
        if todo:
            # dino.txt on the plain crops, one batched call (agent D's 'either' rule): a thing name if the softmax over things and
            # backgrounds names a thing, or the best thing prompt if the k-NN 'a thing' share is persistent and >= Q_ON; else no vote
            crops = [dtxt30.cut(f['image'], u_, v_, s_) for _, v_, u_, s_ in todo]; S = self.txt(crops); NAMES, nc = self.txt.NAMES, self.txt.nc
            for j, ((T, _, _, s_), sc) in enumerate(zip(todo, S)):
                T.tx.append(sc); m_ = np.mean(T.tx, 0); lo, kb = self.txt.read(m_); one = NAMES[kb] if lo > 0 and kb < nc else None
                vote = one or (NAMES[int(np.argmax(m_[:nc]))] if T.q is not None and T.qn >= c['Q_N'] and T.q >= c['Q_ON'] else None)
                if vote and vote != 'person' and s_ >= c['NM_MIN_S']:
                    # the name must agree with dino.txt's own patch map of it in this crop; else a name whose map agrees, else kept
                    if self.nmap is None:
                        self.nmap = nmap39.NameMap(NAMES, None)
                    P_ = self.txt.patches([crops[j]])[0]; ok, _ = self.nmap.check(P_, vote, s_)
                    if ok is False: vote = self.nmap.other(P_, vote, s_) or vote
                T.nh.append(vote)
        for T in self.T:                                # a name needs NAME_N of the last 6 votes; dropped when a full window has none
            if T.person: continue
            top = collections.Counter(x for x in T.nh if x).most_common(1)
            if top and top[0][1] >= c['NAME_N']: T.name = top[0][0]
            elif T.name is not None and T.name not in T.nh and len(T.nh) == T.nh.maxlen: T.name = None
            if T.name == 'person': T.cls = 'person'     # (a lying person is named by dino.txt, not by the standing-person pieces)
            elif T.name and not T.infra: T.cls = T.name
        return self.publish(odo, view)

    def associate(self, cand, vis, view, sh):
        """bodies and holes of this picture -> tracks. Returns ({(track index, kind): candidate}, taken candidate indices,
        the picture's common row offset beta, {(body, track): probability}).
        The horizon error of a picture is common to all its bodies: one offset beta (prior: the running offset b0) is searched
        together with the one-to-one assignment that minimises the squared residuals in sigmas + the prior on beta + CB per body
        left without a track (a body is allowed on a track within K_OWN sigmas); b0 follows beta when two or more bodies were
        assigned with SURE of the probability. Holes and cut pieces then go to the nearest track within GATE sigmas."""
        c = self.c; FF = P.F_FOOT; got = {}; ui = set()
        lat_ok = lambda T, a: not (T.lat is not None and T.tid is None and abs(a['lat'] - T.lat) > 1.0)
        self.near_echo = set(); self.echo_j = set()
        bodies = [(i, a) for i, a in enumerate(cand) if a['kind'] == 'body' and not a['cut']]; info = []; so = {}
        for j, (T, r, sr, z) in enumerate(vis):
            # a pair's sigma: localisation, the track's own place uncertainty, OFF_M of radar / camera offset, FOOT_M of foot height
            so[j] = (sr * sr + (c['OFF_M'] * FF / (z * z)) ** 2 + (c['FOOT_M'] * P.F_PX / z) ** 2) ** 0.5
            ok = [(abs(a['v'] - r), a) for i, a in bodies if lat_ok(T, a)]
            if not ok: continue
            d, nb = min(ok, key=lambda x: x[0])
            wide = 3 * (sh * sh + nb['sig'] ** 2 + so[j] ** 2) ** 0.5
            if T.tid is not None: self.near_echo.update(i for i, a in bodies if abs(a['v'] - r) <= wide); self.echo_j.add(j)
            if d > wide: continue
            sig = nb['sig']; info.append((j, nb['v'] - r, (sig * sig + so[j] ** 2) ** 0.5, nb['v']))
        # the shake is common to the picture's bodies: it widens the prior of the offset, not each pair's interval
        best = (c['CB'] * len(bodies), self.b0, []); alls = [best]; sb2 = sh ** 2 + (sh ** 2 if info else 0.0)
        for beta in sorted(np.arange(-8.0, 8.01, 0.5) + self.b0, key=lambda x: abs(x - self.b0)):
            P_ = []
            for j, m, sig, vnb in info:
                for i, a in bodies:
                    if not lat_ok(vis[j][0], a): continue
                    d = m + (a['v'] - vnb) - beta
                    if abs(d) <= c['K_OWN'] * sig: P_.append((abs(d) / sig, i, j))
            a_ = set(); b_ = set(); cost = (beta - self.b0) ** 2 / sb2; g = []
            for e, i, j in sorted(P_):
                if i in a_ or j in b_: continue
                a_.add(i); b_.add(j); cost += e * e; g.append((i, j))
            cost += c['CB'] * (len(bodies) - len(a_))
            alls.append((cost, float(beta), g))
            if cost < best[0] - 1e-9: best = (cost, float(beta), g)
        _, beta, g = best; PI = {}; W = sum(math.exp(-0.5 * (x[0] - best[0])) for x in alls)
        for cost, _, gg in alls:                        # P(body i is track j's): the assignments of all offsets, weighted by likelihood
            for ij in gg: PI[ij] = PI.get(ij, 0.0) + math.exp(-0.5 * (cost - best[0])) / W
        for i, j in g:
            got[(j, 'body')] = cand[i]; ui.add(i)
        sure = sum(math.exp(-0.5 * (x[0] - best[0])) for x in alls if sorted(x[2]) == sorted(g)) / W
        if len(g) >= 2 and sure >= c['SURE']: self.b0 += 0.2 * (beta - self.b0)
        else: beta = self.b0 if not g else beta
        pairs = []
        for i, a in enumerate(cand):
            if a['kind'] == 'body' and not a['cut']: continue
            for j, (T, r, sr, z) in enumerate(vis):
                if not lat_ok(T, a): continue
                if a['cut']:                            # a piece cut by the lower edge: only for a track below the edge, in that column
                    if r >= view.H - 2 and T.lat is not None and abs(a['lat'] - T.lat) <= 1.0: pairs.append((0.0, i, j))
                    continue
                e = abs(a['v'] - r - beta) / (sh * sh + a['sig'] ** 2 + so[j] ** 2) ** 0.5
                if e <= c['GATE']: pairs.append((e, i, j))
        for e, i, j in sorted(pairs, key=lambda x: x[0]):
            key = (j, cand[i]['kind'])
            if i in ui or key in got: continue
            ui.add(i); got[key] = cand[i]
        return got, ui, beta, PI

    def human_bodies(self, view, P, fb, far):
        """RailSem19 'human' pieces of the whole frame as person bodies, only where the far crop's person map confirms them: the
        piece's foot range within max(5 m, 2 Z^2 / F) of a far-crop peak above HC_FAR (this or the previous picture) whose column is
        within 0.35 x the larger height, or a far-crop map value above HC_FAR inside the piece's box. Never nearer than HC_ZMIN."""
        hm = rs19_seg.LAST.get('human')
        prev = getattr(self, '_fb_prev', []); self._fb_prev = [(b['Z'], b['u'], b['h']) for b in fb if b.get('score', 0.0) >= self.c['HC_FAR']]
        if hm is None or not hm.any(): return []
        n, lab, st, _ = cv2.connectedComponentsWithStats(hm.astype(np.uint8), connectivity=8); out = []
        rec = far.past[-1] if far.past else None
        for k in range(1, n):
            x0, y0, w, h, area = [int(q) for q in st[k]]
            if area < 4: continue
            v = float(y0 + h - 1); Z = view.range_of_row(v)
            if not np.isfinite(Z) or Z < self.c['HC_ZMIN']: continue
            u = x0 + 0.5 * w; uc, on = view.centre_at(v); lat = (u - uc) * Z / P.F_PX
            if abs(lat) > P.CORRIDOR_HALF_M or h * Z / P.F_PX > self.c['MAX_H_M']: continue
            sig = max(5.0, 2.0 * Z * Z / P.F_PX)
            ok = any(abs(Z - Zf) <= sig and abs(u - uf) < 0.35 * max(h, hf) for Zf, uf, hf in self._fb_prev + prev)
            if not ok and rec is not None:
                for f, m in rec['maps'].values():
                    if m is None: continue
                    xa, xb = int(x0 - f[0] + crop25.FX), int(x0 + w - f[0] + crop25.FX); ya, yb = int(y0 - f[1] + crop25.FY), int(y0 + h - f[1] + crop25.FY)
                    xa, ya = max(xa, 0), max(ya, 0); xb, yb = min(xb, m.shape[1]), min(yb, m.shape[0])
                    if xb > xa and yb > ya and float(m[ya:yb, xa:xb].max()) > self.c['HC_FAR']: ok = True; break
            if not ok: continue
            out.append(dict(u=float(u), v=v, top=float(y0), h=float(h), w=float(w), Z=float(Z), lat=float(lat), person=True, src='seg',
                            cut=False, sig=self.c['LOC_SEG'], on=bool(on)))
        return out

    def cuts_rails(self, h, blob):
        """a hole cuts BOTH running rails when, on at least half of its foot rows (the lower quarter, at least 2 rows), the RailSem19
        rail-head class is below 0.5 at both rail lines (+-RAIL_HALF_M from the followed centre, in a +-max(2 px, 5 cm) window)"""
        rc = rs19_seg.LAST.get('railc')
        if rc is None or blob.ax is None or not h.get('reg'): return True
        ax = blob.ax; rr = sorted(h['reg']); b = rr[-1]; foot = [r for r in rr if r >= b - max(2, len(rr) // 4)]; W = rc.shape[1]; cut = 0
        for r in foot:
            k = P.F_PX / ax.Z[r]; d = max(2, int(round(0.05 * k))); both = True
            for sgn in (-1, 1):
                x = int(round(ax.u[r] + sgn * self.c['RAIL_HALF_M'] * k))
                if not (0 <= x < W): both = False; break
                if rc[r, max(0, x - d):min(W, x + d + 1)].max() >= 128: both = False; break
            cut += both
        return cut >= 0.5 * len(foot)

    def infra_map(self, view, odo):
        """infrastructure seen in the rail mask, kept on the LINE (cells of I_CELL m): our band (after EDGE_PX) is at least I_WEDGE
        x one track wide in the cell and at least I_GROW m narrower somewhere within I_SPAN m (a wedge: rails joining or leaving).
        A cell counts the pictures in which it was seen so."""
        c = self.c; w = view.width; ok = np.isfinite(w) & (w >= c['I_MINPX']); rows = np.nonzero(ok)[0]; rows = rows[rows > view.v_h + 2]
        if len(rows) < 10: return
        dv = rows - view.v_h; z = P.F_TIMES_H / dv; wm = np.maximum(w[rows] - c['EDGE_PX'], 0.0) * z / P.F_PX
        cell = ((odo + z) // c['I_CELL']).astype(int); W = {}
        for q, x in zip(cell, wm): W.setdefault(int(q), []).append(float(x))
        W = {q: float(np.median(x)) for q, x in W.items()}; qs = sorted(W)
        for a, b in zip(qs, qs[1:]):                    # a far row covers several cells: the cells between two rows take the nearer row's width
            for q in range(a + 1, b): W[q] = W[a]
        n = int(c['I_SPAN'] // c['I_CELL']); lim = c['I_WEDGE'] * P.RAIL_BAND_W
        for q, x in W.items():
            if x >= lim and min(W.get(q + k, x) for k in range(-n, n + 1)) <= x - c['I_GROW']: self.IW[q] = self.IW.get(q, 0) + 1

    def still(self, T):
        """a thing on the ground keeps its place on the line while the train moves (first third of a camera-only track's range
        measurements against the last third); a piece above the ground or fixed in the picture drifts with the train"""
        ms = T.ms[-45:]; n = len(ms)
        if n < 6 or ms[-1][0] - ms[0][0] < 3.0: return True
        q = n // 3; a = float(np.median([x[1] for x in ms[:q]])); b = float(np.median([x[1] for x in ms[-q:]]))
        span = float(np.mean([x[0] for x in ms[-q:]]) - np.mean([x[0] for x in ms[:q]]))
        return abs(b - a) <= self.c['STILL'] * span + 2.0 * float(np.median([x[2] for x in ms[-q:]])) / q ** 0.5

    def publish(self, odo, view):
        c = self.c; k = self.k; rows = []; keep = []
        for T in self.T:
            rng = T.s - odo; base = T.R if T.tid is not None else c['CAM_PRIOR']; L = base + T.cam - (c['INFRA_PEN'] if (T.infra or T.expl) else 0.0)
            if T.tid is None: L = min(L, lg(c['CAP_CAM']))
            T.Lp = L if T.Lp is None else T.Lp + min(c['UP'], max(-c['DOWN'], L - T.Lp)); pr = sg(T.Lp)
            step = max(c['S_STEP_M'], c['S_STEP_R'] * max(rng, 0.0)); T.sp = T.s if T.sp is None else T.sp + min(step, max(-step, T.s - T.sp))
            gone = (T.tid is None or not T.rad['listed']) and (k - T.last) * 0.2 >= c['END_S']
            if rng <= 0 or (gone and pr < c['REPORT_MIN']) or (not T.conf and k - T.last > 5) or (T.tid is None and T.bad >= c['BAD']):
                if not (T.tid is not None and self.by.get(T.tid) is T and rng > 0):      # an echo the radar still knows keeps its track
                    if T.tid is not None and rng <= 0: self.by[T.tid] = T; T.dead = True
                    continue
            keep.append(T)
            if T.dead or not T.conf or pr < c['REPORT_MIN'] or T.sp - odo <= 0: continue
            # under the picture's lower edge, and the camera's last looks were clear: nothing more can be said (silent for good)
            if view is not None and T.sp - odo < c['NEAR_M'] and view.row_of(max(T.s - odo, 1.0)) >= view.H and T.cam <= c['I_CAM']: T.mute = True
            if T.mute: continue
            cam_on = T.pos >= c['PP_SRC'] or T.infra or T.expl
            src = ('radar+camera' if cam_on else 'radar') if (T.tid is not None and T.R > c['CAM_PRIOR'] + 1e-6) else 'camera'
            cls_ = T.cls
            if T.tid is not None:
                # an echo at a switch (a span of span38 or the infra map's tag, kept once set) reads 'empty switch' until a foot-matched
                # detection holds on SW2_K of the last SW2_N pictures, then 'object on switch' (kept). The confidence is not touched
                sp_ = self.span.inside(T.s, before=c['I_BEYOND'], beyond=c['I_NEAR']) if self.span is not None else None
                T.atsw = T.atsw or sp_ is not None or T.il >= c['I_CTX']
                if T.cls in ('object', 'infrastructure') and T.atsw:
                    T.onw = T.onw or (self.mdsw_on(T, odo) if c['mdsw'] else sum(list(T.fq)[-c['SW2_N']:]) >= c['SW2_K'])
                    cls_ = 'object on switch' if T.onw else 'empty switch'
            # the word never steps back (object -> empty switch -> object on switch -> a final word), except ONCE per track after BACK_N
            # pictures in a row without the word's evidence at a range where the camera resolves a thing
            rk_ = {'object': 0, 'empty switch': 1, 'object on switch': 1.5}.get(cls_, 2)
            if rk_ < T.rk:
                T.lown += 1
                if T.nback == 0 and T.lown >= c['BACK_N'] and P.F_PX / max(T.s - odo, 1.0) >= c['S_NEG']: T.nback = 1; T.rk, T.pcls = rk_, cls_
                else: cls_ = T.pcls
            else: T.lown = 0; T.rk, T.pcls = rk_, cls_
            row = {'id': T.id, 'class': cls_, 'range_m': round(T.sp - odo, 2), 'confidence': round(pr, 3), 'sources': src}
            if T.lat is not None and cam_on and not T.infra: row['lateral_m'] = round(T.lat, 2)
            rows.append(row)
        self.T = keep + [T for T in self.T if T.dead and T not in keep]
        rows.sort(key=lambda r: -r['confidence']); return rows[:10]

