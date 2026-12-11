"""Amendment 3 geometry tests (eval/out/v26_prereg_amendment3.md): slow damage D, slow curve C, natural single frames N, straight mark.
    python eval/v26_geom3.py --group DEV|CHECK --model A2|A1 [--rate 40000 --gain 10] [--out json] [--tests DCN]"""
import argparse, csv, json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v26_geom_test as G
import railaxis as A
import railblob as B
import params as P

ANC = json.load(open(os.path.join(G.PKG, 'solution_v26/anchor.json'))); ANC = (ANC['x0_m'], ANC['theta_rad'])
ZS = (20.0, 40.0, 80.0)
_fr = list(csv.DictReader(open(G.V + '/frames.csv')))
_ego = G.Ego()
for _r in csv.DictReader(open(G.V + '/ins.csv')):
    _ego.add(_r)
_cache = {}


def rail_of(i):
    if i not in _cache:
        s = f"{int(_fr[i]['index']):04d}_{_fr[i]['time_ms']}"
        _cache[i] = cv2.imread(f'{G.V}/seg/rail/{s}.png', cv2.IMREAD_GRAYSCALE) >= 128
    return _cache[i]


odo_of = lambda i: _ego.odo_at(int(_fr[i]['time_ms']) - P.FRAME_LATENCY_MS)


class Runner:
    """one model with its own state"""

    def __init__(self, model, anchor, k_prior=0.0):
        self.model, self.anchor = model, anchor
        self.st = A.AxisState() if model == 'A1' else B.TrackMap(anchor, k_prior)

    def step(self, rail, odo, k_ins=None):
        if self.model == 'A1':
            self.ax = A.fit_anchor(rail, self.st, self.anchor, odo=odo, k_ins=k_ins)
        else:
            self.ax = B.fit(rail, self.st, odo, k_ins=k_ins)
        return self

    def lat(self, z):
        if self.model == 'A1':
            k0, k1 = self.ax.theta
            return float(A.anchor_x(np.array([z]), self.anchor[0], self.anchor[1], k0, k1)[0])
        return B.lat_of(self.ax, z)


def damage_at(kind, pr, rail, odo_rel):
    """part A's damage, fixed on the ground: pr holds ranges at the last frame, odo_rel = metres still to drive until the last frame"""
    out = rail.copy(); H, W = out.shape
    d = np.arange(H) - P.V_H
    Z = np.where(d > 1, P.F_TIMES_H / np.maximum(d, 1), 1e9)
    u = P.U_VP + (ANC[0] + ANC[1] * Z) * P.F_PX / Z
    w = P.RAIL_BAND_W * np.maximum(d, 0) / P.CAM_H

    def person(zp, lt):
        zp = zp + odo_rel
        vf = int(P.V_H + P.F_FOOT / zp); hp = int(P.F_PX * 1.7 / zp); wp = max(2, int(P.F_PX * 0.5 / zp))
        cx = int(u[min(vf, H - 1)] + P.F_PX * lt / zp)
        out[max(0, vf - hp):min(H, vf + 1), max(0, cx - wp // 2):min(W, cx + wp // 2 + 1)] = False

    def blade(z0, side):
        z0 = z0 + odo_rel
        for v in range(int(P.V_H) + 4, H):
            if z0 <= Z[v] <= z0 + 80:
                ub = u[v] + side * P.F_PX * ((Z[v] - z0) / 9.0) / Z[v]
                a, b = int(max(0, ub - w[v] / 2)), int(min(W, ub + w[v] / 2))
                if b > a:
                    out[v, a:b] = True
    if kind == 'P1':
        person(pr['z'], pr['lt'])
    elif kind == 'P2':
        z0 = pr['z2'] + odo_rel
        for v in range(int(P.V_H) + 4, H):
            if z0 <= Z[v] <= z0 + 30:
                lo, hi = u[v] - w[v] / 2, u[v] + w[v] / 2
                a, b = (lo, lo + 0.45 * w[v]) if pr['side'] < 0 else (hi - 0.45 * w[v], hi)
                out[v, int(max(0, a)):int(min(W, b))] = False
    elif kind == 'P3':
        blade(pr['z3'], pr['side'])
    else:
        person(pr['z4'], 0.4); blade(pr['z5'], -1)
    return out


def test_D(model, group):
    base = 101 if group == 'DEV' else 104
    rng = np.random.default_rng(301 if group == 'DEV' else 303)
    err = {k: [] for k in ('P1', 'P2', 'P3', 'P4')}; straight = {100: [], 150: []}
    for k in range(20):
        i = base + 12 * k
        pr = dict(z=float(np.exp(rng.uniform(np.log(20), np.log(80)))), lt=float(rng.uniform(-.7, .7)), z2=float(rng.uniform(15, 60)), z3=float(rng.uniform(20, 100)),
                  z4=float(np.exp(rng.uniform(np.log(20), np.log(60)))), z5=float(rng.uniform(10, 40)), side=int(rng.choice([-1, 1])))
        hist = range(i - 34, i + 1)                        # 10 clear frames, then 25 damaged ones
        ref = Runner(model, ANC)
        for j in hist:
            ref.step(rail_of(j), odo_of(j))
        for z in straight:
            straight[z].append(abs(ref.lat(z) - (ANC[0] + ANC[1] * z)))
        for kind in err:
            r = Runner(model, ANC)
            for j in hist:
                m = rail_of(j)
                r.step(damage_at(kind, pr, m, odo_of(i) - odo_of(j)) if j > i - 25 else m, odo_of(j))
            err[kind].append([100 * abs(r.lat(z) - ref.lat(z)) for z in ZS])
    out = {k: np.percentile(np.array(v), 90, axis=0).round(1).tolist() for k, v in err.items()}
    allv = np.concatenate([np.array(v) for v in err.values()])
    out['all_p90'] = np.percentile(allv, 90, axis=0).round(1).tolist()
    out['straight_p95_m'] = {str(z): round(float(np.percentile(v, 95)), 3) for z, v in straight.items()}
    return out


S_FINE = np.arange(-400.0, 1200.0, 1.0)


def curve_truth(sR, R, odo0, sc):
    """ground path of the curve: heading and lateral position on S_FINE (m from the curve start)"""
    k = np.clip(S_FINE / 60.0, 0, 1) * sR / R
    th = np.cumsum(k); y = np.cumsum(th)
    return k, th, y


def test_C(model, group):
    starts, radii, seed = ((60, 110), (300, 500, 800, 1500), 311) if group == 'DEV' else ((85, 135), (400, 600, 1000, 2000), 313)
    rng = np.random.default_rng(seed)
    out = {}; big = []
    for R in radii:
        e = []
        for i0 in starts:
            for sgn in (-1, 1):
                odo0 = odo_of(i0); s_c = odo0 + 110.0
                k, th, y = curve_truth(sgn, R, odo0, s_c)
                at = lambda a, s: np.interp(s - s_c, S_FINE, a)
                r = Runner(model, ANC); i = i0
                while odo_of(i) < odo0 + 150.0:
                    o = odo_of(i); m = rail_of(i); H, W = m.shape
                    d = np.arange(H) - P.V_H; bent = np.zeros_like(m)
                    rel = lambda z: at(y, o + z) - at(y, o) - at(th, o) * z
                    for v in range(int(P.V_H) + 4, H):
                        z = P.F_TIMES_H / d[v]
                        if z > 300:
                            continue
                        dx = int(round(P.F_PX * float(rel(z)) / z))
                        if abs(dx) < W:
                            if dx >= 0:
                                bent[v, dx:] = m[v, :W - dx]
                            else:
                                bent[v, :W + dx] = m[v, -dx:]
                    v_ = 8.4; ki = float((at(th, o) - at(th, o - 2 * v_)) / (2 * v_) + rng.normal(0, 1 / 20000))
                    r.step(bent, o, ki)
                    e.append([100 * abs(r.lat(z) - (ANC[0] + ANC[1] * z + float(rel(z)))) if abs(P.U_VP + P.F_PX * float(rel(z)) / z - 640) < 600 else np.nan for z in ZS])
                    i += 1
        out[f'R{R}'] = np.nanpercentile(np.array(e), 90, axis=0).round(1).tolist()
        big.append((R, np.array(e)))
    out['all_p90'] = np.nanpercentile(np.concatenate([b for _, b in big]), 90, axis=0).round(1).tolist()
    out['R500up_p90'] = np.nanpercentile(np.concatenate([b for r_, b in big if r_ >= 500]), 90, axis=0).round(1).tolist()
    return out


def rg_setup(scn, geo, f, lab):
    g = geo['scenarios'][scn]
    G.set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
    rails = [cv2.imread(f"{G.MAIN}/eval/external/railgoerl24/seg/rail/{e['stem']}.png", cv2.IMREAD_GRAYSCALE) >= 128 for e in lab if e['scenario'] == scn and e['label'] == 'S']
    return A.calibrate_anchor(rails, v_h=g['v_h'])[:2] if len(rails) >= 3 else None


def clean_rows(rail, zlo, zhi):
    out = []
    H, W = rail.shape
    for v in range(int(P.V_H) + 12, H, 2):
        z = P.F_TIMES_H / (v - P.V_H)
        if not zlo <= z < zhi:
            continue
        s, e = A._runs_row(rail[v])
        if len(s) == 0:
            continue
        w = P.RAIL_BAND_W * (v - P.V_H) / P.CAM_H; c = 0.5 * (s + e); k = int(np.argmin(np.abs(c - P.U_VP)))
        if 0.85 * w <= e[k] - s[k] <= 1.15 * w and s[k] > 1 and e[k] < W - 1:
            out.append((z, (c[k] - P.U_VP) * z / P.F_PX))
    return out


def test_N(model, group):
    sets = json.load(open(os.path.join(G.PKG, 'eval/labels/turnout_iter_sets.json')))
    lab = json.load(open(os.path.join(G.PKG, 'eval/labels/turnout_HR.json')))['labels']
    geo = json.load(open(os.path.join(G.PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    items = [(e['scenario'], e['stem']) for e in sets['sets']['DEV']['RG'] if e['label'] == 'S'] if group == 'DEV' else [(e['scenario'], e['stem']) for e in lab if e['scenario'] in sets['untouched'] and e['label'] == 'S']
    bands = ((15, 30), (30, 50), (50, 80)); err = {'rg': {b: [] for b in bands}, 'osdar': {b: [] for b in bands}}; n = 0
    anc_c = {}
    for scn, stem in items:
        a = anc_c.setdefault(scn, rg_setup(scn, geo, f, lab))
        g = geo['scenarios'][scn]
        G.set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
        if a is None:
            continue
        rail = cv2.imread(f"{G.MAIN}/eval/external/railgoerl24/seg/rail/{stem}.png", cv2.IMREAD_GRAYSCALE) >= 128
        r = Runner(model, a).step(rail, 0.0); n += 1
        for b in bands:
            v = [abs(r.lat(z) - x) * 100 for z, x in clean_rows(rail, *b)]
            if len(v) >= 3:
                err['rg'][b].append(float(np.median(v)))
    if group == 'CHECK':
        d = os.path.join(os.environ.get('OSDAR_DIR', os.path.expanduser('~/v23/osdar')), '19_vegetation_curve_19.1/seg/rail')
        G.set_geom(F_PX=4655.0, F_TIMES_H=4655.0 * 2.054, F_FOOT=4655.0 * 2.144, CAM_H=2.054, V_H=355.3, U_VP=670.3)
        fs = sorted(os.listdir(d)); rails = [cv2.imread(os.path.join(d, x), cv2.IMREAD_GRAYSCALE) >= 128 for x in fs]
        a = A.calibrate_anchor(rails[::2], v_h=355.3)[:2]
        for rail in rails[1::2]:
            r = Runner(model, a).step(rail, 0.0)
            for b in bands:
                v = [abs(r.lat(z) - x) * 100 for z, x in clean_rows(rail, *b)]
                if len(v) >= 3:
                    err['osdar'][b].append(float(np.median(v)))
    G.set_geom()
    return dict(n=n, **{src: {f'{b[0]}-{b[1]}': (dict(n=len(v), median=round(float(np.median(v)), 1), p90=round(float(np.percentile(v, 90)), 1)) if v else None) for b, v in e.items()} for src, e in err.items()})


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--group', required=True); ap.add_argument('--model', required=True); ap.add_argument('--rate', type=float, default=40000); ap.add_argument('--gain', type=float, default=10)
    ap.add_argument('--tests', default='DCN'); ap.add_argument('--out'); a = ap.parse_args()
    G.set_geom()
    A.W_COV, A.W_DK, A.W_DK1, A.MAX_DK = 1.0, 30.0, 30.0, 1 / 60000.0
    B.RATE, B.GAIN = 1.0 / a.rate, a.gain
    r = dict(group=a.group, model=a.model, rate=a.rate, gain=a.gain)
    for t in a.tests:
        r[t] = dict(D=test_D, C=test_C, N=test_N)[t](a.model, a.group)
    if 'D' in r and 'C' in r:
        r['J'] = round(float(np.mean(r['D']['all_p90']) + np.mean(r['C']['all_p90'])), 1)
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True); json.dump(r, open(a.out, 'w'), indent=1)
    print(json.dumps(r))
