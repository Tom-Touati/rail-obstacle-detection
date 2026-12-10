"""Mask-level synthetic turnouts (prereg section 4 HS and 5 SY1-SY4). A diverging branch (1:9, same band width) is drawn into the
cached rail mask of ride frames 60-340 (turnout-free by the by-eye check), persons are pasted into the label map:
 (a) on the own track inside the zone, (b) on the branch, (c) beside the turnout 3 m off the own centre line (opposite side).
v16 = the same code with the overlap switched off (OT_ENABLE False). 150 constructions, seed 23. Never reads evaluate.py.

    python eval/turnout_synth.py [--sol solution_v23] [--out eval/out/turnout_synth.json]
"""
import argparse, csv, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnout_study as T

N, SEED = 150, 23


def own_line(view16):
    """Own-track centre and width per row from the v16 follower of the unmodified frame (independent of the overlap model)."""
    v = np.arange(view16.H); ok = np.isfinite(view16.centre)
    f = np.polyfit(v[ok], view16.centre[ok], 2) if ok.sum() > 40 else None
    return view16.centre, view16.width, f


def build(lab, rail, view16, Z0, side, P):
    cen, wid, f = own_line(view16)
    rail2, lab2 = rail.copy(), lab.copy()
    new = np.zeros(rail.shape, bool)
    H, W = rail.shape
    for v in range(int(P.V_H) + 3, H):
        Z = view16.range_of_row(v)
        if not (Z0 <= Z <= Z0 + 60.0) or not np.isfinite(cen[v]) or not np.isfinite(wid[v]):
            continue
        y = (Z - Z0) / 9.0
        ub = cen[v] + side * P.F_PX * y / Z
        a, b = int(max(0, ub - wid[v] / 2)), int(min(W, ub + wid[v] / 2))
        if b > a:
            seg = rail2[v, a:b] < 128
            rail2[v, a:b] = 255
            new[v, a:b] |= seg
            lab2[v, a:b] = np.where(seg, 12, lab2[v, a:b])
    return lab2, rail2, new, (cen, wid, f)


def paste(lab, rail, P, v16, Zp, u):
    lab, rail = lab.copy(), rail.copy()
    hp = P.F_PX * P.PERSON_H_M / Zp
    vf = int(round(P.V_H + P.F_FOOT / Zp))
    if vf >= lab.shape[0] - 1:
        return None
    v0 = int(max(0, vf - hp)); x0, x1 = int(u - 0.2 * hp), int(u + 0.2 * hp) + 1
    lab[v0:vf + 1, max(0, x0):x1] = 19
    rail[v0:vf + 1, max(0, x0):x1] = 0
    return lab, rail


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sol', default='solution_v23'); ap.add_argument('--out', default=os.path.join(T.PKG, 'eval', 'out', 'turnout_synth.json'))
    ap.add_argument("--seed", type=int, default=SEED); ap.add_argument("--n", type=int, default=N); ap.add_argument("--flags", default="{}")
    a = ap.parse_args()
    T.setup(a.sol); P, C = T.P, T.C
    for k_, v_ in json.loads(a.flags).items():
        assert hasattr(P, k_), k_
        setattr(P, k_, v_)
    T.set_geom()
    fr = list(csv.DictReader(open(os.path.join(T.MAIN, 'frames.csv'))))
    pool = list(range(60, 341, 7))
    rng = np.random.default_rng(a.seed)
    rows = []
    for k in range(a.n):
        i = int(rng.choice(pool)); Z0 = float(math.exp(rng.uniform(math.log(60), math.log(400)))); side = int(rng.choice([-1, 1]))
        stem = f"{int(fr[i]['index']):04d}_{fr[i]['time_ms']}"
        lab = T.read_png(T.MAIN + '/tools/rails/seg_m2f/labels/' + stem + '.png'); rail = T.read_png(T.MAIN + '/tools/rails/seg_m2f/rail/' + stem + '.png')
        P.OT_ENABLE = False
        v16 = C.FrameView(lab, rail, P.V_H)
        lab2, rail2, new, (cen, wid, f) = build(lab, rail, v16, Z0, side, P)
        r = dict(k=k, frame=i, Z0=Z0, side=side)
        # SY4: zones on the modified frame and on the unmodified one (v23, no memory)
        P.OT_ENABLE = True
        base = C.FrameView(lab, rail, P.V_H, None)
        r['false_zones_unmodified'] = len(base.turnout_zones)
        vm = C.FrameView(lab2, rail2, P.V_H, None)
        r['zone_hit'] = any(zf >= Z0 and zn <= Z0 + 40 for zn, zf in vm.turnout_zones)
        r['zones'] = [(round(x, 1), round(y, 1)) for x, y in vm.turnout_zones]
        # SY1
        if vm._uhat is not None and new.sum() > 0:
            d = np.arange(vm.H) - vm.v_h; wexp = P.RAIL_BAND_W * np.maximum(d, 0) / P.CAM_H
            half = 0.5 * (1 + P.OT_MARGIN) * wexp + P.OT_EDGE_PX
            xs = np.arange(new.shape[1])[None, :]
            band = np.abs(xs - vm._uhat[:, None]) <= half[:, None]
            rr = np.nonzero(new.any(1))[0]
            r['branch_px'] = int(new[rr].sum()); r['branch_outside_own'] = float((new[rr] & ~band[rr]).sum() / max(1, new[rr].sum()))
            own = (rail[rr] >= 128) & (np.abs(xs - np.where(np.isfinite(cen[rr]), cen[rr], 0)[:, None]) <= (np.where(np.isfinite(wid[rr]), wid[rr], 0)[:, None] / 2))
            r['own_retained'] = float((own & band[rr]).sum() / max(1, own.sum()))
        # persons (a), (b), (c): v16 and v23 on the same constructed frame with one pasted person
        def ucen(Zp):
            v = P.V_H + P.F_FOOT / Zp
            return float(np.polyval(f, v)) if f is not None else P.U_VP
        for kind, Zp, lat_m in (('a', Z0 + 8.0, 0.0), ('b', Z0 + 30.0, 'branch'), ('c', Z0 + 14.0, -side * 3.0)):
            hp = P.F_PX * P.PERSON_H_M / Zp
            if hp < 16 or hp > 160:
                continue
            v = P.V_H + P.F_FOOT / Zp
            u = ucen(Zp) + (side * P.F_PX * ((Zp - Z0) / 9.0) / Zp if lat_m == 'branch' else P.F_PX * lat_m / Zp)
            res = paste(lab2, rail2, P, v16, Zp, u)
            if res is None:
                continue
            for name, en in (('v16', False), ('v23', True)):
                P.OT_ENABLE = en
                vw = C.FrameView(res[0], res[1], P.V_H, None)
                c = vw.cues(Zp)
                found = c is not None and c['person'] > 0 and c['lateral'] is not None and abs(c['lateral']) <= 1.6
                r[f'{kind}_{name}'] = bool(found)
            r[f'{kind}_hp'] = round(hp, 1)
        rows.append(r)
    json.dump(rows, open(a.out, 'w'))
    summarize(rows)


def summarize(rows):
    def share(key, sel=lambda r: True):
        v = [r[key] for r in rows if key in r and sel(r)]
        return (sum(v) / len(v), len(v)) if v else (None, 0)
    L = ['# Synthetic turnouts (mask level), eval/turnout_synth.py', '', f'{len(rows)} constructions, ride frames 60-340, branch 1:9, seed 23.', '']
    s1 = [r['branch_outside_own'] for r in rows if 'branch_outside_own' in r]; s2 = [r['own_retained'] for r in rows if 'own_retained' in r]
    L += [f'* SY1 branch pixels outside the own overlap: mean {np.mean(s1):.3f}, share of constructions >= 0.9: {np.mean(np.array(s1) >= 0.9):.2f} (n {len(s1)}); own band retained: mean {np.mean(s2):.3f}, share >= 0.9: {np.mean(np.array(s2) >= 0.9):.2f}']
    for lo, hi in ((60, 100), (100, 150), (150, 250), (250, 400)):
        sel = lambda r, lo=lo, hi=hi: lo <= r['Z0'] < hi
        L.append(f"* SY4 zone recall, switch point {lo}-{hi} m: {share('zone_hit', sel)[0]:.2f} (n {share('zone_hit', sel)[1]})" if share('zone_hit', sel)[1] else f'* SY4 {lo}-{hi}: n 0')
    L.append(f"* SY4 zone recall overall: {share('zone_hit')[0]:.2f} (n {share('zone_hit')[1]}); false zones on the unmodified frames: {np.mean([r['false_zones_unmodified'] > 0 for r in rows]):.3f} per frame")
    for kind, txt in (('a', 'SY2 person on own track inside the zone found (person cue > 0, |lat| <= 1.6 m)'), ('b', 'SY3 person on the branch counted as on-track (false)'), ('c', 'SY3 person 3 m beside counted as on-track (false)')):
        for nm in ('v16', 'v23'):
            s, n = share(f'{kind}_{nm}')
            L.append(f'* {txt}: {nm} {s:.3f} (n {n})' if n else f'* {txt}: {nm} n 0')
    open(os.path.join(T.PKG, 'eval', 'out', 'turnout_synth.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
