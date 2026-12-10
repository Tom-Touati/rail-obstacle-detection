"""v25 FAR set (eval/out/v25_amendments.md, A1). CPU only, no segmenter. Windows of 10 frames (index 0 = decision frame, then older).
Per window: 160 x 160 source-px patches, matrices patch px -> current crop px (96 x 96, predicted foot at (48, 70)) for the aligner ('klt':
corner half A, chained) and the v24 geometry ('v24'), and the whole last frame for the one-frame reference.
    python eval/v25_far_set.py --ride <dir> --seg <seg_m2f> --osdar <dir> --rg <dir> --out far_set.pkl
"""
import argparse, csv, json, math, os, pickle, sys, types
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, 'solution_v25')); sys.path.insert(0, HERE)
import params as P  # noqa: E402
import align25 as A25  # noqa: E402
import paste_real as PR  # noqa: E402
from camera import FrameView  # noqa: E402
from tracking import Ego  # noqa: E402

NF, HALF, FOOT = 10, 80, np.array([48.0, 70.0])
BINS = [(150, 250), (250, 350), (350, 450), (450, 600), (600, 800)]
NPOS = dict(osdar=5, paste=7, obj=3); NCLR = dict(ride=20, osdar=10)
PLACE_SD = (1.0, 2.0); NOISE, BLUR, JPEGQ = 1.5, 0.5, 95
DEV_POS, CHECK_POS = ['14_signals_station_14.1'], ['13_station_ohlsdorf_13.1', '1_calibration_1.1', '15_construction_vehicle_15.1']
DEV_NEG = ['14_signals_station_14.1', '16_under_bridge_16.1', '18_vegetation_switch_18.1', '7_approach_underground_station_7.1']
CHECK_NEG = ['13_station_ohlsdorf_13.1', '19_vegetation_curve_19.1', '20_vegetation_squirrel_20.1', '9_station_ruebenkamp_9.1']
BAD = ('person', 'crowd', 'train', 'wagons', 'road_vehicle', 'bicycle', 'animal')
HK = P.F_PX * P.PERSON_H_M
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)
H3 = lambda M: np.vstack([M, [0, 0, 1]])
ap_ = lambda T, p: (T @ [p[0], p[1], 1.0])[:2]
halfA = lambda p: ((p[:, 0] // 40 + p[:, 1] // 40) % 2) == 0


def patch(img, c):
    pad = cv2.copyMakeBorder(img, 200, 200, 200, 200, cv2.BORDER_REPLICATE)
    x0 = min(max(int(round(c[0])) - HALF, -200), img.shape[1] + 200 - 2 * HALF); y0 = min(max(int(round(c[1])) - HALF, -200), img.shape[0] + 200 - 2 * HALF)
    return pad[y0 + 200:y0 + 200 + 2 * HALF, x0 + 200:x0 + 200 + 2 * HALF].copy(), shift(x0, y0)


def jpg(img, q=95):
    return cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, q])[1]


def degrade(img, rng):
    x = cv2.GaussianBlur(img.astype(np.float32), (0, 0), BLUR) + rng.normal(0, NOISE, img.shape)
    return cv2.imdecode(jpg(np.clip(x, 0, 255).astype(np.uint8), JPEGQ), 1)


# ---------- ride ----------
def ride_frame(job):
    """Per frame: band centres (v24 geometry), rotation to the previous frame from half A of this frame's corners."""
    ride, seg, st, i = job; cv2.setNumThreads(1)
    rd = lambda k: np.array(Image.open(os.path.join(seg, k, st[i]['stem'] + '.png')))
    view = FrameView(rd('labels'), rd('rail'), st[i]['vh']); rot = None
    if i > 0:
        g = cv2.imread(os.path.join(ride, 'frames', st[i]['stem'] + '.jpg'), 0); gp = cv2.imread(os.path.join(ride, 'frames', st[i - 1]['stem'] + '.jpg'), 0)
        p = A25.detect(g); p, q = A25.track(g, gp, p[halfA(p)]); r = A25.rotation(p, q, A25.foe(st[i]['yaw'] - st[i - 1]['yaw'])); rot = None if r is None else r[0]
    view.labels = view.rail = None
    return view, rot


class Ride:
    def __init__(self, ride, seg):
        self.d = ride
        ins = list(csv.DictReader(open(os.path.join(ride, 'ins.csv')))); fr = list(csv.DictReader(open(os.path.join(ride, 'frames.csv'))))
        ego = Ego(); ii = 0; yt, yw = [], []; self.st = []
        for fi, f in enumerate(fr):
            t = int(f['time_ms'])
            while ii < len(ins) and int(ins[ii]['time_ms']) <= t:
                ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in ins[ii].items()}); yt.append(int(ins[ii]['time_ms'])); yw.append(float(ins[ii]['heading_deg'])); ii += 1
            te = t - P.FRAME_LATENCY_MS
            self.st.append(dict(odo=ego.odo_at(te), v=ego.speed(), vh=P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * ego.pitch_at(te), yaw=float(np.interp(te, yt, np.unwrap(np.radians(yw)))),
                                stem=f"{int(f.get('index', fi)):04d}_{t}"))
        with Pool(6) as p:
            out = p.map(ride_frame, [(ride, seg, self.st, i) for i in range(len(self.st))], chunksize=8)
        self.view = [o[0] for o in out]; self.rot = [o[1] for o in out]; self.cache = {}

    def path(self, i):
        return os.path.join(self.d, 'frames', self.st[i]['stem'] + '.jpg')

    def img(self, i):
        if i not in self.cache:
            if len(self.cache) > 60:
                self.cache.pop(next(iter(self.cache)))
            self.cache[i] = cv2.imread(self.path(i))
        return self.cache[i]

    def foot(self, i, Z):
        v = self.view[i].row_of(Z); return np.array([self.view[i].centre_at(v)[0], v])

    def window(self, i, Z, cut=None, h_m=1.7, rng=None, settings=None, chk=None, off=0.0):
        """off: sideways shift of the tested place (px at the decision frame; A5)"""
        S = self.st; p0 = self.foot(i, Z) + [off, 0]; place = np.zeros(2); chain = np.zeros(3); w = dict(frames=[], M={'klt': [], 'v24': []})
        if cut is not None:
            place = np.array([rng.normal(0, PLACE_SD[0]), rng.normal(0, PLACE_SD[1])]); gi = cv2.cvtColor(self.img(i), cv2.COLOR_BGR2GRAY); pB = A25.detect(gi); pB = pB[~halfA(pB)]
        w['true'] = FOOT + place; true = p0 + place; T0 = shift(*(FOOT - p0))
        for age in range(NF):
            j = i - age; d = S[i]['odo'] - S[j]['odo']; s = (Z + d) / Z; e = A25.foe(S[i]['yaw'] - S[j]['yaw'])
            if age:
                if self.rot[j + 1] is None:
                    return None
                chain = A25.compose(chain, self.rot[j + 1]) if age > 1 else self.rot[j + 1]
            K = H3(A25.plane_matrix(chain, s, e)); f_ins = self.foot(j, Z + d) + [off / s, 0] if age else p0; V = shift(*p0) @ np.diag([s, s, 1]) @ shift(*(-f_ins)); img = self.img(j)
            if cut is not None:
                q = true
                if age:
                    a, b = A25.track(gi, cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), pB); r = A25.rotation(a, b, e)
                    if r is None:
                        return None
                    q = ap_(np.linalg.inv(H3(A25.plane_matrix(r[0], s, e))), true)
                    chk.append((age, float(np.linalg.norm(q - ap_(np.linalg.inv(K), true))), float(np.linalg.norm(q - ap_(np.linalg.inv(V), true)))))
                img = img.copy(); PR.paste_real(img, cut, q[0], q[1], P.F_PX * h_m / (Z + d), settings, rng)
                img = cv2.imdecode(np.frombuffer(PR.jpeg_bytes_like(img, self.path(j)), np.uint8), 1)
            pt, B = patch(img, ap_(np.linalg.inv(K), p0)); w['frames'].append(pt); w['M']['klt'].append(T0 @ K @ B); w['M']['v24'].append(T0 @ V @ B)
            if age == 0:
                w['whole'] = (jpg(img, 98), p0)
        return w


# ---------- OSDaR23 ----------
class Osdar:
    def __init__(self, d, seq):
        self.t = json.load(open(os.path.join(d, seq, 'truth.json'), encoding='utf-8')); fr = self.t['frames']; self.rot = {}
        self.im = [cv2.imread(os.path.join(d, seq, 'frames', f['frame'])) for f in fr]; self.step = []
        for a, b in zip(fr, fr[1:]):
            if a['ins_speed'] is not None:
                self.step.append(a['ins_speed'] * (b['t'] - a['t']))
            else:                                                    # no speed: lidar positions of poles and signals
                A = {o['id']: o['X'] for o in a['objects'] if 'pole' in o['type'] or 'signal' in o['type']}; D = [A[o['id']] - o['X'] for o in b['objects'] if o['id'] in A]
                self.step.append(float(np.median(D)) if D else 0.0)

    def pair(self, j, i, d):
        g = [cv2.cvtColor(self.im[k], cv2.COLOR_BGR2GRAY) for k in (i, j)]; e = A25.foe((self.t['frames'][i]['ins_curv'] or 0.0) * d)
        p, q = A25.track(g[0], g[1], A25.detect(g[0])); r = A25.rotation(p, q, e); return None if r is None else r[0]

    def R(self, j, i, d):
        """rotation j -> i: direct fit, else the chain of consecutive frames (the scene of sequence 13 changes too much over 9 frames)"""
        if (j, i) not in self.rot:
            r = self.pair(j, i, d)
            if r is None:
                r = np.zeros(3)
                for k in range(i, j, -1):
                    x = self.pair(k - 1, k, self.step[k - 1]); r = None if (x is None or r is None) else A25.compose(r, x)
                print('chained', j, i, r is not None)
            self.rot[(j, i)] = (None if r is None else (r,), A25.foe((self.t['frames'][i]['ins_curv'] or 0.0) * d))
        return self.rot[(j, i)]

    def window(self, i, foot, hp_full, hp, rng, err):
        r = hp_full / hp; W, H = int(round(1280 / r)), int(round(720 / r)); rx, ry = 1280 / W, 720 / H; Z = HK / hp_full
        e_win = err[rng.randint(len(err))]; place = np.array([rng.normal(0, PLACE_SD[0]), rng.normal(0, PLACE_SD[1])]); w = dict(frames=[], M={'klt': [], 'v24': []})
        for age in range(NF):
            j = i - age; jit = rng.uniform(-0.5, 0.5, 2); full = np.eye(3); row = e_win[min(age, 8)] if age else None
            if age:
                d = max(0.0, float(sum(self.step[j:i]))); rot, e = self.R(j, i, d)
                if rot is None:
                    return None
                full = H3(A25.plane_matrix(rot[0], (Z + d) / Z, e)); jit = jit + np.array(row['rot'][:2])
            low = cv2.resize(cv2.warpAffine(self.im[j], np.float64([[1, 0, jit[0] * rx], [0, 1, jit[1] * ry]]), (1280, 720), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), (W, H), interpolation=cv2.INTER_AREA)
            low = degrade(low, rng); A = np.array([[1 / rx, 0, .5 / rx - .5 + jit[0]], [0, 1 / ry, .5 / ry - .5 + jit[1]], [0, 0, 1]])
            if age == 0:
                A0 = A; f0 = ap_(A, foot) - place                                # predicted foot = true foot - placement error
                nx, ny = 1280 // W + 1, 704 // H + 1; big = np.tile(low, (ny, nx, 1))[:704, :1280]; tx = max(0, (1280 // W - 1) // 2); ty = max(0, (704 // H - 1) // 2)
                w['whole'] = (jpg(big, 98), f0 + [tx * W, ty * H])
            T = shift(*(FOOT - f0)) @ A0 @ full @ np.linalg.inv(A); pt, B = patch(low, ap_(np.linalg.inv(T), FOOT)); w['frames'].append(pt)
            for m, k in (('klt', 'e_chain'), ('v24', 'e_old')):
                w['M'][m].append(T @ (shift(*(-np.array(row[k]))) if age else np.eye(3)) @ B)
        w['shrink'] = round(r, 2); w['true'] = FOOT + place; return w


def cuts_rg(rg, par, rng, n=24):
    T = json.load(open(os.path.join(rg, 'truth.json'), encoding='utf-8')); sc = sorted({f['scenario'] for f in T}); out = []
    c = [(f, b) for f in T if sc.index(f['scenario']) % 2 == par and not any(k in f['tags'] for k in ('lying', 'crouching', 'costume')) for b in f['boxes']
         if b['cls'] == 'person' and not b['truncated'] and 70 <= b['box'][3] - b['box'][1] <= 220 and 2 < (b['box'][3] - b['box'][1]) / (b['box'][2] - b['box'][0]) < 4]
    for k in rng.permutation(len(c)):
        f, b = c[k]; im = cv2.imread(os.path.join(rg, 'frames', f['stem'] + '.jpg')); lab = np.array(Image.open(os.path.join(rg, 'seg', 'labels', f['stem'] + '.png')))
        cut = PR.make_cut(im, lab, b['box'])
        if cut is not None and cut[1].shape[0] > 0.85 * (b['box'][3] - b['box'][1]) and cut[1].mean() > 0.35:
            out.append((f['scenario'], cut))
        if len(out) >= n:
            return out
    return out


def objects(frame740):
    """Drawn obstacles of eval/synth_objects.py (its ride-dependent imports are not needed for the drawings)."""
    for m in ('inject_synth', 'label_crops'):
        sys.modules.setdefault(m, types.ModuleType(m)); sys.modules[m].__dict__.setdefault('PKG', PKG)
    sys.modules['label_crops'].frames = {740: (0, 0, frame740)}                 # texture source of the drawn block
    import synth_objects as SO
    f = lambda im: (im[:, :, :3].copy(), (im[:, :, 3] > 127).astype(np.uint8))
    return {0: [('pole', f(SO.pole()), 2.0), ('drum', f(SO.drum()), 0.9)], 1: [('tripod_drawn', f(SO.tripod()), 1.6), ('block', f(SO.block()), 0.6)]}


def main():
    ap = argparse.ArgumentParser()
    for k in ('ride', 'seg', 'osdar', 'rg', 'out'):
        ap.add_argument('--' + k, required=True)
    a = ap.parse_args(); rng = np.random.RandomState(25); nrng = np.random.default_rng(25); settings = json.load(open(os.path.join(HERE, 'v25_paste_settings.json')))
    err = {}
    for r in json.load(open(os.path.join(HERE, 'out', 'v25_align_error.json')))['rows']:
        if not r['fail'] and r.get('e_chain') is not None:
            err.setdefault(r['win'], {})[r['age']] = r
    err = [w for w in err.values() if all(k in w for k in range(1, 9))]
    R = Ride(a.ride, a.seg); print('ride ready, failed registrations', sum(r is None for r in R.rot[1:]), flush=True)
    labs = {o['name']: o for o in json.load(open(os.path.join(HERE, 'labels', 'objects.json'), encoding='utf-8'))['objects']}; haz = [o['s_label_m'] for o in labs.values() if o.get('hazard')]
    half = 0.5 * (min(haz) - 800); W = []; chk = []; OBJ = objects(os.path.abspath(R.path(740))); seqs = {s: Osdar(a.osdar, s) for s in sorted(set(DEV_POS + CHECK_POS + DEV_NEG + CHECK_NEG))}

    def ride_place(split, lo, hi):
        while True:
            i = rng.randint(NF - 1, len(R.st)); Z = math.exp(rng.uniform(math.log(lo), math.log(hi))); o = R.st[i]['odo']
            if o > min(haz) - 800 or (o < half) != (split == 'dev') or R.st[i]['v'] < 1:         # A3: every hazard >= 800 m ahead
                continue
            return i, Z, (1 if rng.randint(2) else -1) * (45 + 1.14 * HK / Z)
    for split, par, pos, neg in (('dev', 0, DEV_POS, DEV_NEG), ('check', 1, CHECK_POS, CHECK_NEG)):
        cuts = cuts_rg(a.rg, par, rng); pc = []; nc = []
        for s in pos:
            for b in seqs[s].t['frames'][9]['boxes2d']:
                x0, y0, x1, y1 = b['box']
                if b['type'] == 'person' and b['pose'] == 'upright' and b['occlusion'] == '0-25 %' and not b['clipped'] and y1 - y0 <= 110:
                    pc.append((s, b['id'], ((x0 + x1) / 2, y1), y1 - y0))
        for s in neg:
            S = seqs[s]; ec = S.t['frames'][9]['ego_centre']
            if not ec:
                continue
            ec = np.array(ec); k = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1)
            for X in np.arange(70.0, 165.0, 10.0):
                Y = float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(k, X)); F = S.t['f_px']; foot = (P.U_VP - F * Y / X, P.V_H + F * S.t['cam_h_m'] / X); h = HK / X
                if 20 < foot[0] < 1260 and not any(b['type'] in BAD and b['box'][0] < foot[0] + 1.5 * h and b['box'][2] > foot[0] - 1.5 * h and b['box'][1] < foot[1] + .6 * h and b['box'][3] > foot[1] - 1.5 * h for b in S.t['frames'][9]['boxes2d']):
                    nc.append((s, f'X{X:.0f}', foot, h))
        print(split, 'person cut-outs', len(cuts), 'OSDaR persons', len(pc), 'clear places', len(nc), flush=True)
        for bi, (lo, hi) in enumerate(BINS):
            add = lambda w, **k: W.append(dict(w, split=split, bin=bi, **k)) if w is not None else print('window dropped', k['name'])
            for pool, n, kind in ((pc, NPOS['osdar'], 'person'), (nc, NCLR['osdar'], 'clear')):
                z = lambda: math.exp(rng.uniform(math.log(lo), math.log(hi))); done = 0; order = list(rng.permutation(len(pool))) * 20
                for k in order:
                    if done >= n:
                        break
                    s, name, foot, h = pool[k]; Z = z(); hp = HK / Z
                    if h < hp * 1.05:
                        continue
                    w = seqs[s].window(9, foot, h, hp, rng, err); add(w, kind=kind, src='osdar', name=f'{s}/{name}', Z=Z); done += 1
            for k in range(NPOS['paste']):
                i, Z, off = ride_place(split, lo, hi); sc, cut = cuts[(bi * NPOS['paste'] + k) % len(cuts)]; add(R.window(i, Z, cut, 1.7, nrng, settings, chk, off), kind='person', src='paste', name=f'{sc}/{(bi * 7 + k) % len(cuts)}@{i}', Z=Z)
            for k in range(NPOS['obj']):
                i, Z, off = ride_place(split, lo, hi); nm, cut, hm = OBJ[par][k % 2]; add(R.window(i, Z, cut, hm, nrng, settings, chk, off), kind='object', src='paste', name=f'{nm}@{i}', Z=Z)
            for k in range(NCLR['ride']):
                i, Z, off = ride_place(split, lo, hi); add(R.window(i, Z, off=off), kind='clear', src='ride', name=f'ride@{i}', Z=Z)
    for nm in ('person_near', 'person_far', 'tripod', 'turnout_2'):            # report-only, one window per bin
        for bi, (lo, hi) in enumerate(BINS):
            c = [i for i in range(NF - 1, len(R.st)) if lo <= labs[nm]['s_label_m'] - R.st[i]['odo'] < hi and R.st[i]['v'] >= 1]
            if c:
                for i in c[::max(1, len(c) // 5)][:5]:
                    w = R.window(i, labs[nm]['s_label_m'] - R.st[i]['odo'])
                    if w:
                        W.append(dict(w, split='report', bin=bi, kind=nm, src='ride', name=f'{nm}@{i}', Z=labs[nm]['s_label_m'] - R.st[i]['odo']))
    pickle.dump(W, open(a.out, 'wb')); import collections
    print(len(W), collections.Counter((w['split'], w['kind'], w['src']) for w in W))
    c = np.array(chk)
    for lo, hi in ((1, 4), (5, 9)):
        x = c[(c[:, 0] >= lo) & (c[:, 0] <= hi)]; print(f'paste anchor check, ages {lo}-{hi} (n={len(x)}): to the aligner median {np.median(x[:, 1]):.2f} p90 {np.percentile(x[:, 1], 90):.2f} px; to the INS geometry median {np.median(x[:, 2]):.2f} p90 {np.percentile(x[:, 2], 90):.2f} px')


if __name__ == '__main__':
    main()
