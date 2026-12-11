"""Amendment 2 geometry tests of the anchored model: damage P1-P4 (part A frames / seeds) and the synthetic bend test.
    python eval/v26_geom_anchor.py --group DEV|CHECK [--wcov 1 --wdk 2] [--out json] [--grid]"""
import argparse, csv, json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v26_geom_test as G
import railaxis as R
import params as P

KS = (1 / 800, -1 / 800, 1 / 400, -1 / 400, 1 / 250, -1 / 250)
RIDE_A = json.load(open(os.path.join(G.PKG, 'solution_v26/anchor.json')))
_rg_cache = {}


def rg_anchor(scn, geo, f):
    if scn in _rg_cache:
        return _rg_cache[scn]
    g = geo['scenarios'][scn]
    G.set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
    lab = json.load(open(os.path.join(G.PKG, 'eval/labels/turnout_HR.json')))['labels']
    rails = [cv2.imread(f"{G.MAIN}/eval/external/railgoerl24/seg/rail/{e['stem']}.png", cv2.IMREAD_GRAYSCALE) >= 128 for e in lab if e['scenario'] == scn and e['label'] == 'S']
    _rg_cache[scn] = R.calibrate_anchor(rails, v_h=g['v_h'])[:2] if len(rails) >= 3 else None
    return _rg_cache[scn]


def bend(rail, ax, ks):
    out = np.zeros_like(rail)
    H, W = rail.shape
    d = np.arange(H) - P.V_H
    for v in range(int(P.V_H) + 4, H):
        Z = P.F_TIMES_H / d[v]
        dx = int(round(P.F_PX * ks * Z / 2.0))
        if abs(dx) >= W or Z > 250:
            continue
        row = rail[v]
        if dx >= 0:
            out[v, dx:] = row[:W - dx] if dx else row
        else:
            out[v, :W + dx] = row[-dx:]
    return out


def run(group, wcov, wdk, maxdk=1 / 60000.0):
    R.W_COV, R.W_DK, R.MAX_DK = wcov, wdk, maxdk
    fr = list(csv.DictReader(open(G.V + '/frames.csv')))
    ego = G.Ego()
    for r in csv.DictReader(open(G.V + '/ins.csv')):
        ego.add(r)
    geo = json.load(open(os.path.join(G.PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    rng = np.random.default_rng(301 if group == 'DEV' else 302)
    err = {m: {k: [] for k in ('P1', 'P2', 'P3', 'P4')} for m in ('single', 'carried')}
    curve = {m: {str(round(1 / k)): [] for k in KS} for m in ('single', 'carried')}

    def rail_of(i):
        r_ = fr[i]; stem = f"{int(r_['index']):04d}_{r_['time_ms']}"
        return cv2.imread(f"{G.V}/seg/rail/{stem}.png", cv2.IMREAD_GRAYSCALE) >= 128

    for it in G.frames(group):
        params = {k: int(rng.integers(0, 2 ** 31)) for k in ('P1', 'P2', 'P3', 'P4')}
        if it['src'] == 'ride':
            G.set_geom(); anc = (RIDE_A['x0_m'], RIDE_A['theta_rad']); i = it['i']
            st = R.AxisState()
            for j in range(i - 4, i):
                R.fit_anchor(rail_of(j), st, anc)
            rail = rail_of(i)
            modes = [('single', None), ('carried', st)]
        else:
            anc = rg_anchor(it['scenario'], geo, f)
            if anc is None:
                continue
            g = geo['scenarios'][it['scenario']]
            G.set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
            rail = cv2.imread(f"{G.MAIN}/eval/external/railgoerl24/seg/rail/{it['stem']}.png", cv2.IMREAD_GRAYSCALE) >= 128
            modes = [('single', None)]
        base = {m: R.fit_anchor(rail, None if s is None else s.copy(), anc) for m, s in modes}
        theta_base = base['single']
        for kind in ('P1', 'P2', 'P3', 'P4'):
            rr = np.random.default_rng(params[kind])
            # damage() places things with R.u_of(theta, d): give it a theta-free centre via the anchored uhat
            dm = G.damage_anchor(kind, rail, base['single'], rr)
            for m, s in modes:
                a = R.fit_anchor(dm, None if s is None else s.copy(), anc)
                err[m][kind] += [abs(R.lat_of(a, z) - R.lat_of(base[m], z)) * 100 for z in G.ZS]
        for ks in KS:
            for m, s_ in modes:
                if m == 'single':
                    bt = bend(rail, base['single'], ks); st_ = None
                else:
                    st_ = R.AxisState()
                    for j in range(i - 4, i):
                        R.fit_anchor(bend(rail_of(j), base['single'], ks * (j - i + 5) / 5.0), st_, anc)
                    bt = bend(rail, base['single'], ks)
                a = R.fit_anchor(bt, st_, anc)
                curve[m][str(round(1 / ks))] += [abs(R.lat_of(a, z) - (R.lat_of(base[m], z) + ks * z * z / 2.0)) * 100 for z in G.ZS]
    out = dict(group=group, wcov=wcov, wdk=wdk, maxdk=maxdk)
    for m in err:
        out[m] = {k: dict(median=float(np.median(v)), p90=float(np.percentile(v, 90)), n=len(v), p90_by_z={str(int(z)): float(np.percentile(v[zi::3], 90)) for zi, z in enumerate(G.ZS)}) for k, v in err[m].items() if v}
        out[m]['S'] = float(np.mean([out[m][k]['p90'] for k in out[m]]))
        out[m + '_curve'] = {k: dict(p90_by_z={str(int(z)): float(np.percentile(v[zi::3], 90)) for zi, z in enumerate(G.ZS)}, p90=float(np.percentile(v, 90))) for k, v in curve[m].items() if v}
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--group', required=True); ap.add_argument('--wcov', type=float, default=1.0); ap.add_argument('--wdk', type=float, default=2.0)
    ap.add_argument('--wdk1', type=float, default=2.0); ap.add_argument('--maxdk', type=float, default=1 / 60000.0); ap.add_argument('--out'); a = ap.parse_args()
    R.W_DK1 = a.wdk1
    r = run(a.group, a.wcov, a.wdk, a.maxdk)
    if a.out:
        json.dump(r, open(a.out, 'w'), indent=1)
    for m in ('single', 'carried'):
        print(a.group, 'wcov', a.wcov, 'wdk', a.wdk, 'maxdk 1/%d' % round(1 / a.maxdk), m, 'S=%.1f' % r[m]['S'], {k: round(r[m][k]['p90'], 1) for k in ('P1', 'P2', 'P3', 'P4') if k in r[m]},
              'curve p90', {k: round(v['p90'], 1) for k, v in r[m + '_curve'].items()})

