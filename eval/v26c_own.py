"""v26b on our own camera (scenes, clear ride 60-340): blob objects only, no radar.  python eval/v26c_own.py OUT.json scenC ... ride [--set NAME=VALUE]
Scenes: the pasted objects stand on the rail-top plane (inject_synth.place), the solution reads foot rows on the ballast plane: 4 % too far by construction. 's' of a row is therefore also given divided by 1.04 ('sc')."""
import argparse
from multiprocessing import Pool
from v26b_common import *
K = P.F_FOOT / P.F_TIMES_H


def run(a):
    p, flags = a
    for kv in flags:
        k, v = kv.split('='); o = next((c for c in (B, B.BlobLayer, B.BlobTracks) if hasattr(c, k)), B); setattr(o, k, type(getattr(o, k))(float(v)))
    pk = Package(PK + ('/ride' if p == 'ride' else '/synth/' + p)); L = B.BlobLayer(THING, C._person_lut); out = []; g = lambda z: max(10.0, 0.05 * z, 2 * P.HORIZON_SD_PX * z * z / P.F_TIMES_H)
    i0, i1 = (30, 340) if p == 'ride' else (60, len(pk.fr) - 1)
    for i in range(i0, i1 + 1):
        j = int(np.searchsorted(pk._t, pk.t_exp(i), 'right')); L.ins = pk.ins[max(0, j - 400):j]; odo = pk.odo(i)
        bl = L.frame(pk.labels(i), pk.rail(i), pk.v_h(i), odo, pk.t_exp(i)); al = L.alone(odo, odo, [], [], P.PRIOR_LOGODDS, g)
        out.append(dict(seq=p, i=i, odo=odo, alone=al, nb=sum(b['score'] >= .01 for b in bl)))
    return out


WIDE = lambda z: max(15.0, .10 * z)                    # nearer than this to an object = the object itself, possibly misplaced; beyond = a false alarm
GATE = lambda z: max(5.0, .03 * z)                     # the assignment's rule


def table(R):
    import collections
    by = collections.defaultdict(list); res = {}; sec = collections.defaultdict(lambda: [0.0, 0.0, 0.0]); pl = collections.defaultdict(list); err = []
    for r in R: by[r['seq']].append(r)
    for p, rs in by.items():
        obs = [o for o in json.load(open(f'{PK}/synth/{p}/truth.json'))['objects'] if abs(o['lat']) < 1.5] if p != 'ride' else []; k = 1.0 if p == 'ride' else K
        h = {o['name']: [] for o in obs}
        for r in rs:
            hit, wide, bad, mis = set(), set(), False, False
            for a in r['alone']:
                z = a['range_m'] / k; d = sorted((abs(o['s'] - r['odo'] - z), o['name'], z - (o['s'] - r['odo'])) for o in obs if o['s'] - r['odo'] > -3)
                if d and d[0][0] <= WIDE(z):
                    err.append((d[0][1], z, d[0][2])); wide.add(d[0][1]); hit |= {n for e, n, _ in d if e <= GATE(z)}; mis |= d[0][0] > GATE(z)
                else:
                    bad = True; pl[(p, a['object_id'])].append((r['i'], round(r['odo'] + z), round(z)))
            t = sec[p]; t[0] += .2; t[1] += .2 * bad; t[2] += .2 * mis
            for o in obs:
                z = o['s'] - r['odo']
                if 0 < z < 260: h[o['name']].append((z, o['name'] in hit, o['name'] in wide))
        for o in obs:
            x = h[o['name']]; res[o['name']] = [next((x[q][0] for q in range(9, len(x)) if sum(b[w] for b in x[q - 9:q + 1]) >= 8), None) for w in (2, 1)]
    return res, sec, {k: (len(v), v[0], v[-1]) for k, v in pl.items()}, err


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('pk', nargs='+'); ap.add_argument('--set', nargs='*', default=[]); a = ap.parse_args()
    with Pool(4) as p: R = [x for s in p.imap(run, [(s, a.set) for s in a.pk], chunksize=1) for x in s]
    json.dump(R, open(a.out, 'w')); res, sec, pl, err = table(R)
    f = lambda v: '-' if v is None else f'{v:.0f}'
    print('  steady from, anywhere within 15 m or 10 % / within the 5 m or 3 % rule:', ', '.join(f"{k} {f(v[0])}/{f(v[1])}" for k, v in res.items() if v[0])); print('  never:', [k for k, v in res.items() if v[0] is None])
    T = np.sum([v for v in sec.values()], 0); print(f'  false alarm {T[1]:.1f} s, misplaced object {T[2]:.1f} s, in {T[0] / 60:.1f} min', pl)
    for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 260)):
        e = np.array([x[2] for x in err if lo <= x[1] < hi])
        if len(e): print(f'  place error {lo}-{hi} m: median {np.median(e):+.1f}, 90 % within {np.percentile(np.abs(e), 90):.1f} m (n {len(e)})')
