"""DEV look: how far does the network's rail probability drop where the object stands, against the rows around it? (scenes C, D, H only)"""
import sys
from v26b_common import *
if __name__ == '__main__':
    for sc in ('scenC', 'scenD', 'scenH'):
        pk = Package(f'{PK}/synth/{sc}'); ob = json.load(open(pk.path + '/truth.json'))['objects']
        odo = np.array([pk.odo(i) for i in range(len(pk.fr))])
        rows = {o['name']: [] for o in ob}
        for r in pk.run(60, len(pk.fr) - 1, warm=40):
            q = B.rectify(r['rail'], r['ax'])
            for o in ob:
                z = o['s'] - r['odo']
                if not 15 < z < 200 or abs(o['lat']) > 1:
                    continue
                v = int(round(r['v_h'] + P.F_FOOT / z)); h = {'beam': .15, 'branch': .5, 'block': .6, 'drum': .9, 'barrier': 1., 'tripod': 1.6, 'pole': 2.}[o['kind']]
                t = int(v - h * P.F_PX / z)
                if v >= r['ax'].H or v < 360: continue
                c = np.abs(B.LAT - o['lat']) <= 0.3
                on = q[t:v + 1][:, c]; hh = max(4, v - t)
                ref = np.concatenate([q[v + 4:v + 4 + hh][:, c].ravel(), q[max(0, t - 4 - hh):t - 4][:, c].ravel()])
                if np.isfinite(on).sum() < 3 or np.isfinite(ref).sum() < 3: continue
                rows[o['name']].append((z, np.nanmean(on), np.nanmin(np.nanmean(on, 1)) if np.isfinite(on).any() else np.nan, np.nanmean(ref)))
        for n, x in rows.items():
            x = np.array(x)
            print(sc, n)
            for a, b in ((15, 25), (25, 35), (35, 50), (50, 70), (70, 100), (100, 140), (140, 200)):
                if len(x):
                    s = x[(x[:, 0] >= a) & (x[:, 0] < b)]
                    if len(s): print(f'   {a}-{b} m n {len(s)}: rail prob on object mean {s[:,1].mean():.2f}, lowest row {s[:,2].mean():.2f}, around {s[:,3].mean():.2f}')
