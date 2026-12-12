"""Step 11, transfer check: far versions of the RailGoerl24 recordings with a SIMULATED range-only radar, as packages the harness can play.
    python simx.py measure                      the ride's radar statistics and the look of its far pictures -> out/step11/sim_model.json
    python simx.py calib PACKAGE...             blur / noise to add per scale so that downscaled RailGoerl24 looks like the ride's far crops -> sim_model.json
    python simx.py build [NAME...]              the packages of SIMS (pictures, truth, INS, radar) -> HARNESS_DATA/packages/x_*.json, HARNESS_DATA/simx/
    python simx.py seg PACKAGE...               whole-frame masks of the solution's own segmenter for these packages (GPU) -> HARNESS_DATA/masks/own
    python simx.py count                        real persons on our track per size bin in RailGoerl24's boxes (and OSDaR23's, if OSDAR is set)
Source packages are read from SRC_DATA (the harness's data folder with the RailGoerl24 packages); results go to HARNESS_DATA.

Geometry. A picture taken with focal length f of a scene (X, Y, Z) is the picture taken with focal length Q f of the scene (X, Y, Q Z): heights and
widths keep their metres, distances grow by Q. RailGoerl24 at 1280 px has f = 913 px, our lens 4655 px: every RailGoerl24 picture is, as it stands, a
picture by our lens of the same track 5.1 times as far (a person 86 m away there is 18.6 px high: our lens at 440 m). Shrinking the picture by s about
the rail's vanishing point moves everything to 5.1 / s times its distance. So one picture n of a package is: source picture j, scale s_n, and
    our-lens distance of a thing at z metres in the source = 4655 / 913 * z / s_n.
  real size   0.9 <= s <= 1.1: the source's own pixels (cubic interpolation by at most 10 %); rows marked 'real'
  simulated   s < 0.9: the whole source picture is area-resampled (cv2 INTER_AREA) to s, placed with its vanishing point on the source's, and the
              frame around it is filled with the same source picture at 2.2 x, 2.2^2 x ... that scale (straight track continues itself; a curve shows a
              kink at the seam, feathered over 6 px). Then Gaussian blur, Gaussian noise and JPEG so that edge width (25th percentile of the widths of
              the strongest edges), high-pass noise and JPEG quality in the strip around the track's end match the ride's pictures 100-450
              (`calib`; the numbers are in sim_model.json). Rows marked 'simulated'.
Time. The train of the simulated package drives 1.72 m per picture (the ride's 31 km/h). RailGoerl24 is sampled once per second and its walkers
come 1.5-1.75 m nearer per second = 8-9 m of our lens: so each source picture serves several pictures, and inside that hold the scale grows so that
the person comes nearer by exactly 1.72 m per picture. The pose changes once per second of the source (real time at real size, half of it at s = 0.5).
Standing persons: the clip's pictures in turn, 5 pictures each (real time), the approach is the scale alone.
Radar (SIMULATED; RailGoerl24 has none). Measured on the ride's radar (`measure`): a report every 785 ms; a detection's range = true range + noise
(sd 0.29 m); 5 % of the reports miss an object (the track is listed with its last range); first echo of a person at 816 m (the nearer of the two
workers' first ranges), of a switch at 805 m; RCS 3 dBsm, sd 11; no echo without an object in 160 s, so none is added. Conditions per package:
    (plain)  an echo at every labelled person / thing and at every labelled switch
    ~g       + one more lasting echo 50 m in front of the person (the ride's switch-2 echo stood 50 m in front of its workers; no switch is seen there)
    ~n       no radar at all (camera path alone)
Never reads evaluate.py."""
import json, os, sys

import cv2
import numpy as np

from common import *

SRC = os.environ.get('SRC_DATA', os.path.expanduser('~/harness/repo/eval/harness/data'))
OUTD = os.path.join(DATA, 'simx'); MODEL = os.path.join(HERE, 'out', 'step11', 'sim_model.json')
F_OURS, V_PIC, LAT_MS, M_OUT = 4655.0, 1.72, 175, 2.2
# name: (source package, kind, start scale or None, split, pictures per source picture for drives)
SIMS = {}
for n, sp in (('rg05a', 'DEV'), ('rg05b', 'DEV'), ('rg05c', 'DEV'), ('rg60', 'DEV'), ('rg02a', 'HELD'), ('rg02b', 'HELD'), ('rg15', 'HELD'), ('rg37', 'HELD')):
    SIMS[f'x_{n}_A'] = dict(src=n, kind='walk', c=1.0, split=sp); SIMS[f'x_{n}_B'] = dict(src=n, kind='walk', c=None, split=sp)      # A real size; B from 900 m of our lens
for n, sp in (('rgs29', 'DEV'), ('rgs32', 'DEV'), ('rgs34', 'HELD'), ('rgs31', 'HELD')):          # one '80 m' and one '40 m' clip per split (disk on the shared GPU machine)
    SIMS[f'x_{n}_B'] = dict(src=n, kind='static', c=None, split=sp)
for n, sp in (('rg54', 'DEV'), ('rg55', 'DEV'), ('rg11', 'DEV'), ('rg12', 'DEV'), ('rg13', 'DEV'), ('rg14', 'DEV'), ('rg57a', 'DEV'), ('rg46', 'DEV'), ('rg48', 'DEV'), ('rg43', 'HELD'), ('rg47', 'HELD')):
    SIMS[f'x_{n}_A'] = dict(src=n, kind='drive', c=1.0, split=sp)
    if n not in ('rg54', 'rg55', 'rg47', 'rg57a'): SIMS[f'x_{n}_B'] = dict(src=n, kind='drive', c=0.5, split=sp)          # the things on the track at half size (twice as far)
D_START, R_PERSON, R_SWITCH, P_DET, SD_R, DT_RADAR = 900.0, 816.0, 805.0, 0.95, 0.29, 785


def src_pkg(n):
    return load(os.path.join(SRC, 'packages', n + '.json'))


# ---------------------------------------------------------------- the look of a picture
def edge_sigma(g):
    """25th percentile of the Gaussian widths (px) of the strongest 1 % edges of a grey strip: width = step / (steepest slope * sqrt(2 pi))"""
    g = g.astype(np.float32); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8; m = np.hypot(gx, gy); m[:6] = 0; m[-6:] = 0; m[:, :6] = 0; m[:, -6:] = 0
    ys, xs = np.nonzero(m >= np.percentile(m, 99)); out = []
    for y, x in zip(ys, xs):
        dx, dy = gx[y, x] / m[y, x], gy[y, x] / m[y, x]; t = np.arange(-5, 6, dtype=np.float32)
        p = cv2.remap(g, (x + t * dx)[None].astype(np.float32), (y + t * dy)[None].astype(np.float32), cv2.INTER_LINEAR)[0]; A = abs(p[-3:].mean() - p[:3].mean())
        if A >= 20: out.append(A / (np.abs(np.diff(p)).max() * 2.5066))
    return float(np.percentile(out, 25)) if len(out) >= 10 else None


def noise_sd(g):
    """Immerkaer's estimate of the noise of a grey strip (texture adds to it: only compared between like strips)"""
    k = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32); r = cv2.filter2D(g.astype(np.float32), -1, k)[1:-1, 1:-1]
    return float(np.sqrt(np.pi / 2) / 6 * np.abs(r).mean())


def strip(im, u, v):
    """the strip around the track's end: 20 rows above the horizon to 60 below, 120 columns each side of the vanishing point"""
    u, v = int(round(u)), int(round(v)); return cv2.cvtColor(im[max(0, v - 20):v + 60, max(0, u - 120):u + 120], cv2.COLOR_BGR2GRAY)


def jpeg_quality(path):
    from PIL import Image
    import io
    q0 = np.array(Image.open(path).quantization[0], float); best = None
    for q in range(40, 101):
        b = io.BytesIO(); Image.new('RGB', (16, 16)).save(b, 'JPEG', quality=q); d = np.abs(np.array(Image.open(io.BytesIO(b.getvalue())).quantization[0], float) - q0).sum()
        if best is None or d < best[0]: best = (d, q)
    return best[1]


def scaled(im, s, u0, v0):
    """the picture shrunk (area resampling) or grown (cubic) by s about (u0, v0); the frame around a shrunk picture filled with the same picture at larger scales"""
    H, W = im.shape[:2]

    def layer(sc):
        if sc < 1:
            w, h = max(8, int(round(W * sc))), max(8, int(round(H * sc))); sm = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); sx, sy = w / W, h / H
            M = np.float32([[1, 0, u0 - u0 * sx], [0, 1, v0 - v0 * sy]]); a = cv2.warpAffine(sm, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
            mk = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); return a, mk
        M = np.float32([[sc, 0, u0 * (1 - sc)], [0, sc, v0 * (1 - sc)]]); a = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        mk = cv2.warpAffine(np.full((H, W), 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); return a, mk
    out, mk = layer(s); sc = s
    if s >= 1: return out
    feather = lambda m: cv2.blur(cv2.erode(m, np.ones((13, 13), np.uint8)), (13, 13)).astype(np.float32) / 255          # 6 px soft edge
    cover = feather(mk); acc = out.astype(np.float32) * cover[..., None]
    while cover.min() < 0.999 and sc < 40:
        sc *= M_OUT; a, m2 = layer(sc); w = (1 - cover) * (feather(m2) if sc < 1 else 1.0); acc += a.astype(np.float32) * w[..., None]; cover = cover + w
    return np.clip(acc / np.maximum(cover, 1e-6)[..., None], 0, 255).astype(np.uint8)


def degrade(im, s, model, rng):
    """blur and noise for this scale from the calibration table, then JPEG at the ride's quality"""
    T = model.get('look'); q = model.get('jpeg_quality', 90)
    if T and s < 0.9:
        sb = float(np.interp(s, T['s'], T['blur'])); sn = float(np.interp(s, T['s'], T['noise']))
        if sb > 0.05: im = cv2.GaussianBlur(im, (0, 0), sb)
        if sn > 0.05: im = np.clip(im.astype(np.float32) + rng.normal(0, sn, im.shape[:2])[..., None], 0, 255).astype(np.uint8)       # luminance noise
    return cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR), q


# ---------------------------------------------------------------- measure
def measure():
    """radar statistics of the ride against its hand labels, and the look of its far strip"""
    import csv
    sys.path.insert(0, os.path.join(REPO, 'solution_v16'))
    from tracking import Ego
    pk = src_pkg('ride'); ego = Ego()
    with open(pk['ins'], newline='') as f:
        for r in csv.DictReader(f): ego.add(r)
    R = load(pk['radar']); O = {o['track']: o for o in load(os.path.join(REPO, 'eval/labels/objects.json'))['objects'] if 'track' in o}; t = [r['time_ms'] for r in R]; tr = {}
    for r in R:
        for d in r['detections']: tr.setdefault(d['track_id'], []).append((r['time_ms'], d['range_m'], d['last_update_time_ms'], d['rcs_dbsm']))
    res, fresh, first, rcs = [], [], {}, []
    for k, v in tr.items():
        v = np.array(v, float); fr = v[:, 2] == v[:, 0]; z = O[k]['s_label_m'] - np.array([ego.odo_at(int(x)) for x in v[:, 0]]); e = v[:, 1] - z; first[O[k]['name']] = round(float(v[0, 1]), 1)
        far = z > 400; res += list(e[fr] - np.median(e[fr])); fresh += list(fr[far]); rcs += list(v[fr, 3]) if O[k]['class'] != 'obstacle' else []
    out = dict(radar=dict(report_ms=float(np.median(np.diff(t))), report_ms_p5_p95=[float(x) for x in np.percentile(np.diff(t), [5, 95])], range_sd_m=round(float(np.std(res)), 3), detected_share_beyond_400m=round(float(np.mean(fresh)), 3),
                          first_range_m=first, rcs_median_sd=[round(float(np.median(rcs)), 1), round(float(np.std(rcs)), 1)], tracks_without_object=sorted(set(tr) - set(O)), seconds=round((t[-1] - t[0]) / 1e3, 1)))
    es, ns = [], []
    for i in range(100, 451, 10):
        g = strip(cv2.imread(pk['frames'][i]['img']), 670.3, 355.3); e = edge_sigma(g)
        if e: es.append(e)
        ns.append(noise_sd(g))
    out['ride_look'] = dict(edge_sigma_px=round(float(np.median(es)), 3), noise_sd=round(float(np.median(ns)), 3), pictures=len(ns)); out['jpeg_quality'] = jpeg_quality(pk['frames'][200]['img'])
    old = load(MODEL) if os.path.exists(MODEL) else {}; old.update(out); save(MODEL, old, indent=1); print(json.dumps(out, indent=1))


def calib(names):
    """per scale: the blur (sigma, px) and noise (sd, grey levels) to add to area-resampled RailGoerl24 pictures so that the strip matches the ride's"""
    model = load(MODEL); L = model['ride_look']; S = [0.25, 0.35, 0.5, 0.7, 0.9]; B, N, chk = [], [], []; rng = np.random.default_rng(0)
    ims = []
    for n in names:
        p = src_pkg(n); g = p['geometry']
        for fr in p['frames'][::max(1, len(p['frames']) // 4)][:4]: ims.append((cv2.imread(fr['img']), g['U_VP'], g['V_H']))
    for s in S:
        X = [(scaled(im, s, u, v), u, v) for im, u, v in ims]; best = None
        for sb in np.arange(0, 2.01, 0.1):
            e = [edge_sigma(strip(cv2.GaussianBlur(x, (0, 0), sb) if sb > 0 else x, u, v)) for x, u, v in X]; e = [a for a in e if a]
            d = abs(np.median(e) - L['edge_sigma_px']) if e else 9
            if best is None or d < best[0]: best = (d, float(sb), float(np.median(e)) if e else None)
        sb = best[1]; Y = [(cv2.GaussianBlur(x, (0, 0), sb) if sb > 0 else x, u, v) for x, u, v in X]; n0 = float(np.median([noise_sd(strip(y, u, v)) for y, u, v in Y])); bn = None
        for sn in np.arange(0, 6.01, 0.25):
            q = model['jpeg_quality']; Z = [cv2.imdecode(cv2.imencode('.jpg', np.clip(y.astype(np.float32) + rng.normal(0, sn, y.shape[:2])[..., None], 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1) for y, u, v in Y]
            m = float(np.median([noise_sd(strip(z, u, v)) for z, (y, u, v) in zip(Z, Y)])); d = abs(m - L['noise_sd'])
            if bn is None or d < bn[0]: bn = (d, float(sn), m)
        B.append(round(sb, 2)); N.append(round(bn[1], 2)); chk.append(dict(s=s, edge_before=round(float(np.median([a for a in (edge_sigma(strip(x, u, v)) for x, u, v in X) if a])), 3), edge_after=round(best[2], 3), noise_before=round(n0, 3), noise_after=round(bn[2], 3)))
        print(chk[-1], 'blur', sb, 'noise', bn[1], flush=True)
    model['look'] = dict(s=S, blur=B, noise=N, check=chk, sources=names); save(MODEL, model, indent=1)


# ---------------------------------------------------------------- build
def schedule(cfg, p, SX):
    """-> [(source picture, scale, our-lens odometer at exposure)], and the things with their distance in the source (m) per source picture"""
    K = F_OURS / p['f']; fr = p['frames']; out = []; obs = p['objects']
    if cfg['kind'] == 'static':
        o = obs[0]; ok = [i for i in range(len(fr)) if o['z'].get(str(i))]; z = float(np.median([o['z'][str(i)] for i in ok])); D = min(D_START, K * z / 0.2); n = 0
        while K * z / D <= 1.1:
            out.append((ok[(n // 5) % len(ok)], K * z / D, V_PIC * n)); D -= V_PIC; n += 1
        return out, [dict(o, kind='person', zs=lambda j, z=z: z)]
    od = np.array([f['odo'] for f in fr]); od_exp = od - 0.875 * np.diff(od, append=2 * od[-1] - od[-2])          # odometer at exposure (the package's is at receipt)
    T = [dict(o, kind='person' if o['cls'] == 'person' and o['h'] > 1.0 else 'object', zs=lambda j, o=o: o['s'] - od_exp[j]) for o in obs]
    if cfg['kind'] == 'drive': T += [dict(name=f'x_sw{i}', cls='switch', kind='switch', zs=lambda j, q=od_exp[j0] + z0: q - od_exp[j]) for i, (j0, z0) in enumerate(SX.get(cfg['src'], []))]
    a, b = (obs[0]['frames'] if cfg['kind'] == 'walk' else (0, len(fr) - 1)); zmax = max((t['zs'](a) for t in T), default=0.0)
    c = cfg['c'] or min(1.0, K * zmax / D_START); E = K * od_exp / c; e = E[a]; j = a
    while e <= E[b]:
        while j < b and E[j + 1] <= e: j += 1
        zr = min((t['zs'](j) for t in T if 3 < t['zs'](j) < 150), default=50.0); Dr = K * zr / c; s = c * Dr / max(Dr - (e - E[j]), 1.0)          # inside a hold the nearest thing ahead comes nearer by 1.72 m per picture
        out.append((j, s, e - E[a])); e += V_PIC
    return out, T


def build(names):
    from prepare import Ego
    model = load(MODEL); SW = load(os.path.join(HERE, 'switch_labels.json')); SX = {k: v for k, v in load(os.path.join(HERE, 'switch_x.json')).items() if k != 'note'}
    for name in names or SIMS:
        cfg = SIMS[name]; p = src_pkg(cfg['src']); g = p['geometry']; K = F_OURS / p['f']; S, T = schedule(cfg, p, SX); rng = np.random.default_rng(sum(map(ord, name)))
        if len(S) < 10: print(name, 'empty'); continue
        os.makedirs(os.path.join(OUTD, name), exist_ok=True); N = len(S); T0 = 1_000_000; tx = T0 + 200 * np.arange(N) - LAT_MS; D = np.array([q[2] for q in S])                      # odometer at exposure
        t = np.arange(tx[0] - 400, tx[-1] + 400, 20); k = np.clip(np.searchsorted(tx, t + 10, 'right') - 1, 0, N - 2); v = np.diff(D)[k] / .2
        ins = [dict(time_ms=int(a), lat_deg=0., lon_deg=0., alt_m=0., heading_deg=0., pitch_deg=0., roll_deg=0., speed_mps=round(float(b), 4)) for a, b in zip(t, v)]
        ego = Ego(); [ego.add(r) for r in ins]; shift = ego.odo_at(int(tx[0])) - D[0]; odo = lambda tt: ego.odo_at(int(tt)) - shift; zone = {}
        lab = SW.get({'rg05b': 'rg05a', 'rg05c': 'rg05a', 'rg02b': 'rg02a'}.get(cfg['src'], cfg['src']), {}).get('frames', [])      # 05b / 05c and 02b are the same standing camera as 05a / 02a (plain)
        for a, b, kind in ([(0, 10 ** 4, lab[0][2])] if cfg['src'] in ('rg05b', 'rg05c', 'rg02b') else lab):
            for i in range(a, min(b, len(p['frames']) - 1) + 1): zone[i] = kind
        frames = []; cache = {}
        for n, (j, s, _) in enumerate(S):
            st = f'{name}_{n:04d}'; path = os.path.join(OUTD, name, st + '.jpg')
            if not os.path.exists(path):
                if j not in cache: cache.clear(); cache[j] = cv2.imread(p['frames'][j]['img'])
                im, q = degrade(scaled(cache[j], s, g['U_VP'], g['V_H']), s, model, rng); cv2.imwrite(path, im, [cv2.IMWRITE_JPEG_QUALITY, q])
            lag = odo(T0 + 200 * n) - D[n]                   # metres driven between exposure and receipt
            frames.append(dict(i=n, t=int(T0 + 200 * n), odo=round(odo(T0 + 200 * n), 3), img=path, lab=f'{DATA}/masks/own/labels/{st}.png', rail=f'{DATA}/masks/own/rail/{st}.png', stem=st, src=j, scale=round(s, 4), kind='real' if s >= 0.9 else 'simulated',
                               zone=zone.get(j) or 'unlabelled', people=[round(K * x / s - lag, 1) for x in p['frames'][j].get('people', [])]))
        O = []
        for th in T:
            z = {str(n): round(float(K * th['zs'](j) / s - (frames[n]['odo'] - D[n])), 2) for n, (j, s, _) in enumerate(S)}
            O.append(dict(name=f"{name}_{th['name'].split('_', 1)[-1]}", cls=th['cls'], kind=th['kind'], s=0., lat=0., h=th.get('h', 0.), w=th.get('w', 0.), base=0., k_cam=1., hazard=True, z=z))
        geo = dict(F_PX=F_OURS, F_TIMES_H=F_OURS * g['CAM_H'], F_FOOT=F_OURS * (g['CAM_H'] + .09), CAM_H=g['CAM_H'], V_H=g['V_H'], U_VP=g['U_VP'], BW_SLOPE=g['BW_SLOPE'], DRIFT_MIN_N=10 ** 9, USE_PITCH_ROW=False)
        an = [p['anchor'][0], p['anchor'][1] / K]; pi = os.path.join(DATA, 'packages', name + '_ins.json'); save(pi, ins); ft = [f['t'] for f in frames]
        base = dict(name=name, f=F_OURS, frames=frames, geometry=geo, anchor=an, objects=[o for o in O if o['kind'] != 'switch'], echoes=[o for o in O if o['kind'] == 'switch'], switches=[], switch_yard=False, odo_shift=round(float(shift), 3), sim=dict(cfg, K=K, radar='simulated'))

        def rad(things):
            """reports in the ride's format: every thing = one track; detected with P_DET per report once inside its first range, else listed with its last range"""
            r0 = np.random.default_rng(sum(map(ord, name)) + 7); out = []; st = {}; tt = frames[0]['t'] - 1500 + int(r0.integers(0, DT_RADAR))
            while tt <= frames[-1]['t']:
                det = []
                for nid, (zf_, rmax) in enumerate(things):
                    z = zf_(tt); seen = 1.0 < z <= rmax and r0.random() < P_DET; rc = round(float(r0.normal(3.0, 11.0)), 1)
                    if nid not in st:
                        if not seen: continue
                        st[nid] = dict(born=tt, n=0)
                    q = st[nid]
                    if seen: q.update(r=round(z + r0.normal(0, SD_R), 2), upd=tt, n=q['n'] + 1)
                    det.append(dict(track_id=nid, range_m=q['r'], rcs_dbsm=rc, detected_count=q['n'], track_age_s=round((tt - q['born']) / 1e3, 2), last_update_time_ms=q['upd']))
                out.append(dict(time_ms=int(tt), detections=det)); tt += DT_RADAR + int(r0.integers(-10, 16))
            return out
        zf = lambda o: (lambda tt: float(np.interp(tt, ft, [o['z'][str(f['i'])] for f in frames])) + max(0.0, (ft[0] - tt)) * V_PIC / 200.0)
        things = [(zf(o), R_SWITCH if o['kind'] == 'switch' else R_PERSON) for o in O]; per = next((o for o in O if o['kind'] == 'person'), None)
        for tag, th in (('', things), ('~g', things + [((lambda tt, f=zf(per): f(tt) - 50.0), R_SWITCH)] if per else None), ('~n', 0)):
            if th is None: continue
            pr = None
            if th != 0: pr = os.path.join(DATA, 'packages', name + tag + '_radar.json'); save(pr, rad(th))
            x = dict(base, name=name + tag, ins=pi, radar=pr)
            if tag == '~g': x['echoes'] = x['echoes'] + [dict(name=name + '_ghost', cls='ghost', kind='ghost', z={k_: round(v_ - 50.0, 2) for k_, v_ in per['z'].items()})]
            save(os.path.join(DATA, 'packages', name + tag + '.json'), x)
        print(name, N, 'pictures; scale', round(S[0][1], 3), '->', round(S[-1][1], 3), '; things', [(o['name'], o['kind'], round(o['z']['0']), round(o['z'][str(N - 1)])) for o in O], flush=True)


def seg(names):
    sys.path.insert(0, os.path.join(REPO, 'solution_v26'))
    import camera
    S = camera.M2FSegmenter(); n = 0
    for pn in names:
        for fr in package(pn)['frames']:
            if os.path.exists(fr['rail']): continue
            lab, rail = S(dict(image=cv2.imread(fr['img'])))
            for pth, x in ((fr['lab'], lab), (fr['rail'], rail)): os.makedirs(os.path.dirname(pth), exist_ok=True); cv2.imwrite(pth, x)
            n += 1
        print(pn, 'masks done', n, flush=True)


def count():
    """real persons ON OUR TRACK per height bin at 1280 px, RailGoerl24 (truth boxes, the harness's own-track test), per recording family"""
    T = load(os.path.expanduser(os.environ.get('RGTRUTH', '~/harness/ext/railgoerl24/truth.json'))); G = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json'))['scenarios']; B = [(8, 12), (12, 16), (16, 22)]; C = {}
    for e in T:
        g = G.get(e['scenario'])
        if not g: continue
        for b in e['boxes']:
            x = b['box']; h = x[3] - x[1]
            if b['cls'] != 'person' or x[3] >= 716 or abs((x[0] + x[2]) / 2 - g['u_vp']) >= 1.0 * max(4, x[3] - g['v_h'] - 15) / g['h'] * 1.0: continue
            for lo, hi in B:
                if lo <= h < hi: C.setdefault(e['stem'][:2], {}).setdefault(f'{lo}-{hi}', 0); C[e['stem'][:2]][f'{lo}-{hi}'] += 1
    tot = {f'{lo}-{hi}': sum(c.get(f'{lo}-{hi}', 0) for c in C.values()) for lo, hi in B}; print(json.dumps(dict(railgoerl24_on_track_boxes=tot, by_recording=C)))
    return tot, C


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'measure': measure()
    elif cmd == 'calib': calib(sys.argv[2:])
    elif cmd == 'build': build(sys.argv[2:])
    elif cmd == 'seg': seg(sys.argv[2:])
    elif cmd == 'count': count()
