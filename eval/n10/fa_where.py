"""N10: where the false-alarm seconds of a configuration lie (range band, per echo).  python eval/n10/fa_where.py <base> SPLIT '<json cfg or null>' ..."""
import glob, json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay as Q  # noqa: E402
base, split = sys.argv[1:3]
for c in sys.argv[3:]:
    cfg = json.loads(c); H = {}
    for f in sorted(glob.glob(base + '/scen*.pkl')):
        n = os.path.basename(f)[:-4]; sc = n[4]
        if sc not in Q.SPLIT[split]: continue
        R = pickle.load(open(f, 'rb')); X = Q.replay(R, cfg); virt = '@' in n
        for t, s in (list(enumerate(map(float, n.split('@')[1].split('+')), 90)) if virt else Q.FALSE.get(sc, {}).items()):
            for r, x in zip(R, X):
                z = s - r['odo']
                if z <= 0 or t not in x: continue
                if (200 <= z <= 700 and t in r.get('lost', [])) or any(h - r['odo'] < 800 and abs(Q.P.F_FOOT / (h - r['odo']) - Q.P.F_FOOT / z) <= Q.FrameView.row_tol(z) for h in (1142.3, 1167.2)): continue
                b = int(np.searchsorted([100, 200, 300, 450, 600], z)); a = H.setdefault((sc + ('v%.0f' % s if virt else 'lab')), np.zeros((6, 2))); a[b] += (x[t][0] >= .3, 1)
    print(c); [print('  ', k, ' '.join(f'{b}: {v[i, 0] * .2:.0f}/{v[i, 1] * .2:.0f}s' for i, b in enumerate(('<100', '100-200', '200-300', '300-450', '450-600', '>600')))) for k, v in sorted(H.items())]
