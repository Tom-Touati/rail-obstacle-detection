"""N27: the body list alone, replayed on stored blobs and crop maps (DEV scenes). How often does the right echo fit a body, how often a wrong one?
    python eval/n27/tune.py <run dir> <truth_boxes.json> <names> KEY=value,... (module constants of bodies.py) ..."""
import json, os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'n1')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'solution_n27')); import bodies as B; from credits import owner, SC
class V: H = 720
T = json.load(open(sys.argv[2])); D = {n: pickle.load(open(f'{sys.argv[1]}/{n}.pkl', 'rb')) for n in sys.argv[3].split(',')}; base = {k: getattr(B, k) for k in dir(B) if k.isupper()}
for cfg in sys.argv[4:]:
    for k, v in base.items(): setattr(B, k, v)
    for kv in cfg.split(','):
        if '=' in kv: k, v = kv.split('='); setattr(B, k, float(v))
    res, CON = {}, []
    for n, R in D.items():
        tb = T[SC.get(n, n)]; bl = B.Bodies(); bl.frame = -1
        for f in R:
            hor, odo = f['bodies']['hor'], f['odo_exp']; dy = hor - bl.hor if bl.hor is not None else 0; bl.frame += 1
            for b in bl.L:
                o = b.box; Z = max(b.m - odo, 8.0); k = min(1.1, (Z + odo - b.odo) / Z); b.box = dict(o, u=B.P.U_VP + (o['u'] - B.P.U_VP) * k, v=hor + (o['v'] + dy - hor) * k, h=o['h'] * k, w=o['w'] * k); b.odo = odo; b.age += 1; b.now = False; b.extent(hor, odo)
            bl.hor, bl.odo = hor, odo; bl.L = [b for b in bl.L if b.age <= B.MEM and b.m - odo > 10]
            v = V(); v._components = lambda: f['comps']; bl.whole(v); bl.crops(f['maps']); ob = [dict(tid=o['id'], s_obj=o['s_obj'], z_cam=o['s_obj'] - odo, confirmed=True) for o in f['objects'] if o['confirmed']]
            for b in bl.L:
                x = b.box
                if not b.now or x['src'] == 'whole' and not x['person']: continue
                w = owner(dict(u=x['u'], w=x['w'], top=x['v'] - x['h'], v=x['v']), tb[f['index']])
                if w is None: continue
                Z = w['s'] - odo; t = res.setdefault(n + ' ' + w['name'], []); r = [b.fit(o['s_obj'], o['z_cam']) for o in ob if abs(o['s_obj'] - w['s']) <= max(5, .03 * Z)]; wr = [b.fit(o['s_obj'], o['z_cam']) for o in ob if abs(o['s_obj'] - w['s']) > max(40, .1 * Z)]
                if r and wr: CON.append((Z, r[0], max(wr)))
                t.append((Z, (b.m - w['s']) / Z, b.sd / Z, r[0] if r else np.nan, max(wr) if wr else np.nan))
    print('##', cfg); CT = {}
    for q, r, w in CON: [CT.setdefault(p, []).append((r >= -3 and r >= w - p, w >= -3 and w >= r - p)) for p in (0., .3, 1.)]
    for p, c in CT.items(): c = np.array(c); print(f'   pair rule {p}: own echo may {100 * c[:, 0].mean():.0f} %, a wrong echo may {100 * c[:, 1].mean():.0f} %')
    A = np.array([x for t in res.values() for x in t]); ok = ~np.isnan(A[:, 3])
    for th in (2., 3., 4.5): print(f'   T {th}: right echo refused {100 * np.mean(A[ok, 3] < -th):.1f} % (inside 200 m {100 * np.mean(A[ok & (A[:, 0] < 200), 3] < -th):.1f}); bodies without echo: some wrong echo fits {100 * np.mean(A[~ok & ~np.isnan(A[:, 4]), 4] >= -th):.1f} %; bodies with echo: a wrong one fits {100 * np.mean(A[ok & ~np.isnan(A[:, 4]), 4] >= -th):.1f} %')
    for nm, t in sorted(res.items()):
        a = np.array(t)
        for lo, hi in ((0, 200), (200, 400), (400, 800)):
            q = a[(a[:, 0] >= lo) & (a[:, 0] < hi)]
            if len(q) > 15: print(f'     {nm[:18]:18} {lo:3} m n {len(q):4} place error % {100 * np.median(q[:, 1]):6.1f} sd {100 * np.median(q[:, 2]):5.1f} | right echo fit med {np.nanmedian(q[:, 3]) if not np.isnan(q[:, 3]).all() else np.nan:6.1f}, refused {100 * np.mean(q[:, 3] < -3):3.0f} % | best wrong echo med {np.nanmedian(q[:, 4]) if not np.isnan(q[:, 4]).all() else np.nan:6.1f}')
