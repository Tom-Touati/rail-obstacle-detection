"""v26 part A geometry test (eval/out/v26_prereg.md): how far does the fitted centre move when the mask is damaged on clear track?
    python eval/v26_geom_test.py --cfg I0|F1|F2|F3 --group DEV|CHECK [--out json]
cfg is cumulative: F2 = F1 + F2, F3 = F1 + F2 + F3."""
import argparse, csv, json, os, sys
import numpy as np, cv2

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v26'))
import params as P
import railaxis as R
from tracking import Ego

V = os.path.expanduser('~/v23/pk/ride')
MAIN = os.path.expanduser('~/v23/main')
ZS = (20.0, 40.0, 80.0)
CFGS = {'I0': [], 'F1': ['prior_shift'], 'F2': ['prior_shift', 'gauge_pairs'], 'F3': ['prior_shift', 'gauge_pairs', 'curv_limit'], 'F1F3': ['prior_shift', 'curv_limit']}
GEO0 = dict(F_PX=P.F_PX, F_TIMES_H=P.F_TIMES_H, F_FOOT=P.F_FOOT, CAM_H=P.CAM_H, V_H=P.V_H, U_VP=P.U_VP)


def set_geom(**kw):
    for k, v in GEO0.items():
        setattr(P, k, kw.get(k, v))


def band_w(d):
    return P.RAIL_BAND_W * np.maximum(d, 0.0) / P.CAM_H


def lat(theta, z):
    return R.lat_at(theta, z)


def damage(kind, rail, theta, rng):
    """returns damaged copy of rail (bool). theta = undamaged fit (places the damage)."""
    H, W = rail.shape
    out = rail.copy()
    d = np.arange(H) - P.V_H
    u = R.u_of(theta, d)
    w = band_w(d)
    Zrow = np.where(d > 1, P.F_TIMES_H / np.maximum(d, 1), 1e9)

    def person(Zlo, Zhi, latm):
        Z = float(np.exp(rng.uniform(np.log(Zlo), np.log(Zhi))))
        lt = rng.uniform(-0.7, 0.7) if latm is None else latm
        vf = int(P.V_H + P.F_FOOT / Z); hp = int(P.F_PX * 1.7 / Z); wp = max(2, int(P.F_PX * 0.5 / Z))
        cx = int(u[min(vf, H - 1)] + P.F_PX * lt / Z)
        out[max(0, vf - hp):min(H, vf + 1), max(0, cx - wp // 2):min(W, cx + wp // 2 + 1)] = False

    def blade(Z0, side):
        for v in range(int(P.V_H) + 4, H):
            Z = Zrow[v]
            if Z0 <= Z <= Z0 + 80:
                ub = u[v] + side * P.F_PX * ((Z - Z0) / 9.0) / Z
                a, b = int(max(0, ub - w[v] / 2)), int(min(W, ub + w[v] / 2))
                if b > a:
                    out[v, a:b] = True

    if kind == 'P1':
        person(20, 80, None)
    elif kind == 'P2':
        Z0 = rng.uniform(15, 60); side = rng.choice([-1, 1])
        for v in range(int(P.V_H) + 4, H):
            if Z0 <= Zrow[v] <= Z0 + 30:
                lo = u[v] - w[v] / 2; hi = u[v] + w[v] / 2
                if side < 0:
                    out[v, int(max(0, lo)):int(min(W, lo + 0.45 * w[v]))] = False
                else:
                    out[v, int(max(0, hi - 0.45 * w[v])):int(min(W, hi))] = False
    elif kind == 'P3':
        blade(rng.uniform(20, 100), int(rng.choice([-1, 1])))
    elif kind == 'P4':
        person(20, 60, 0.4)
        blade(rng.uniform(10, 40), -1)
    return out


def damage_anchor(kind, rail, ax, rng):
    class _T:                      # adapter: damage() wants a theta for R.u_of; give it the anchored centre via a monkeypatch
        pass
    saved = R.u_of
    R.u_of = lambda theta, d: ax.uhat[np.clip(np.round(d + P.V_H).astype(int), 0, ax.H - 1)] if np.ndim(d) else ax.uhat[int(round(d + P.V_H))]
    try:
        return damage(kind, rail, None, rng)
    finally:
        R.u_of = saved


def frames(group):
    """list of dicts: kind 'ride' (index, package) or 'rg' (scenario, stem)."""
    items = []
    base = 101 if group == 'DEV' else 107
    items += [dict(src='ride', i=base + 12 * k) for k in range(20)]
    sets = json.load(open(os.path.join(PKG, 'eval/labels/turnout_iter_sets.json')))['sets'][group]['RG']
    items += [dict(src='rg', scenario=e['scenario'], stem=e['stem']) for e in sets if e['label'] == 'S']
    return items


def run(cfg, group):
    for k in R.CFG:
        R.CFG[k] = k in CFGS[cfg]
    fr = list(csv.DictReader(open(V + '/frames.csv')))
    ego = Ego()
    for r in csv.DictReader(open(V + '/ins.csv')):
        ego.add(r)
    geo = json.load(open(os.path.join(PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    rng = np.random.default_rng(301 if group == 'DEV' else 302)
    err = {'single': {k: [] for k in ('P1', 'P2', 'P3', 'P4')}, 'carried': {k: [] for k in ('P1', 'P2', 'P3', 'P4')}}
    noise = []

    def rail_of(i):
        r_ = fr[i]; stem = f"{int(r_['index']):04d}_{r_['time_ms']}"
        return cv2.imread(f'{V}/seg/rail/{stem}.png', cv2.IMREAD_GRAYSCALE) >= 128, ego.odo_at(int(r_['time_ms']) - P.FRAME_LATENCY_MS)

    for it in frames(group):
        params = {k: int(rng.integers(0, 2 ** 31)) for k in ('P1', 'P2', 'P3', 'P4')}
        if it['src'] == 'ride':
            set_geom()
            i = it['i']
            st = R.AxisState()
            for j in range(i - 4, i):
                rl, od = rail_of(j); R.fit_axis(rl, st, odo=od)
            rail, odo = rail_of(i)
            ax0 = R.fit_axis(rail, st.copy(), odo=odo)                 # carried baseline
            ax0s = R.fit_axis(rail, None)                              # single baseline
            st2 = R.AxisState()
            for j in range(i - 4, i - 1):
                rl, od = rail_of(j); R.fit_axis(rl, st2, odo=od)
            rl, od = rail_of(i - 1)
            axn = R.fit_axis(rail, st2.copy(), odo=odo)
            noise += [abs(lat(ax0.theta, z) - lat(axn.theta, z)) * 100 for z in ZS]
            modes = [('single', ax0s, None), ('carried', ax0, st)]
        else:
            g = geo['scenarios'][it['scenario']]
            set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
            rail = cv2.imread(f"{MAIN}/eval/external/railgoerl24/seg/rail/{it['stem']}.png", cv2.IMREAD_GRAYSCALE) >= 128
            ax0s = R.fit_axis(rail, None)
            modes = [('single', ax0s, None)]
        for kind in ('P1', 'P2', 'P3', 'P4'):
            rr = np.random.default_rng(params[kind])
            dm = damage(kind, rail, ax0s.theta, rr)
            for mode, base, stt in modes:
                a = R.fit_axis(dm, None if stt is None else stt.copy(), odo=odo if stt is not None else None)
                err[mode][kind] += [abs(lat(a.theta, z) - lat(base.theta, z)) * 100 for z in ZS]
    out = dict(cfg=cfg, group=group, noise_median_cm=float(np.median(noise)) if noise else None, noise_p90_cm=float(np.percentile(noise, 90)) if noise else None)
    for mode in err:
        out[mode] = {k: dict(median=float(np.median(v)), p90=float(np.percentile(v, 90)), n=len(v),
                             p90_by_z={str(int(z)): float(np.percentile(v[zi::3], 90)) for zi, z in enumerate(ZS)}) for k, v in err[mode].items()}
        out[mode]['S'] = float(np.mean([out[mode][k]['p90'] for k in err[mode]]))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); ap.add_argument('--group', required=True); ap.add_argument('--out')
    a = ap.parse_args()
    r = run(a.cfg, a.group)
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True); json.dump(r, open(a.out, 'w'), indent=1)
    for mode in ('single', 'carried'):
        print(a.cfg, a.group, mode, 'S=%.1f cm' % r[mode]['S'], {k: (round(r[mode][k]['median'], 1), round(r[mode][k]['p90'], 1)) for k in ('P1', 'P2', 'P3', 'P4')})
    print('noise median/p90 cm', r['noise_median_cm'], r['noise_p90_cm'])
