"""Amendment 1: region dip (R, R+) against the doubt strip (S) and both, at equal false detections.  python eval/v26b_compare.py R_TAG RPLUS_TAG [GROUP] [ZMAX]"""
import sys
from v26b_score import *
import v26b_score as SC
group = sys.argv[3] if len(sys.argv) > 3 else 'DEV'; ZM = float(sys.argv[4]) if len(sys.argv) > 4 else 350.0
R = {t: json.load(open(f'{D}{t}_{group}.json')) for t in sys.argv[1:3]}
LINES = (.01, .02, .03, .05, .07, .1, .15, .2, .3, .5)


def strip(fr, line):
    rg = wide(fr); out = []
    for z, r1 in fr['strip'][str(line)]:
        out.append(dict(kind='strip', z_foot=z, r1=r1, lat0=-.5, lat1=.5, x0=600, x1=680, score=1.0))
    if ENDS:                                                  # variant S' (after the freeze, logged): the region's rule for the natural end of the mask also holds for the strip
        blob = [b for b in fr['blobs'] if b['kind'] == 'blob' and b['score'] >= .01]
        out = [b for b in out if b['z_foot'] < .85 * fr['reach'] or any(abs(b['r1'] - c['r1']) <= tol(fr, c['r1']) for c in blob)]
    return out


ENDS = False


def use(fr, b, zcap):
    if b['r1'] < fr.get('y_min', 0) or b.get('kind') in ('mask ends', 'behind nearer body'):
        return False
    return b['z_foot'] <= (F['rg'] / F['ride'] * zcap if wide(fr) else zcap)


def rate(fs, get, zcap):
    def ex(f, b):
        if b['kind'] == 'strip' and f.get('other'):           # no columns: compare rows only, boxes that reach the middle of the picture
            if any(x[0] - 6 <= 700 and x[2] + 6 >= 560 and x[1] - 4 <= b['r1'] <= x[3] + tol(f, x[3]) for x in f['other']):
                return True
        return explained(f, b)
    return 100.0 * sum(1 for f in fs for b in get(f) if use(f, b, zcap) and not ex(f, b)) / len(fs)


def objects(Rs):
    obj = collections.OrderedDict()
    for k, f in enumerate(Rs):
        for o in f['objs']:
            if (28 <= o['z'] <= ZM) if f['src'].startswith('scen') else True:
                obj.setdefault(o['name'] if f['src'].startswith('scen') else f"{f['src']} {o['kind']}", []).append((k, o))
    return collections.OrderedDict((n, v) for n, v in obj.items() if not v[0][1]['kind'].startswith('person') or 'lying' in v[0][1]['kind'])


def steady(Rs, name, get, zcap):
    h = []
    for f in Rs:
        o = next((o for o in f['objs'] if o['name'] == name), None)
        if o is None or not 15 <= o['z'] <= ZM:
            continue
        h.append(any(use(f, b, zcap) and hits(f, b, o) for b in get(f)))
        if sum(h[-10:]) >= 8:
            return o['z']


def report(name, Rs, get, zcap):
    cl = [f for f in Rs if f['src'] in CLEAR]; st = [f for f in Rs if f['src'] == 'ride_stretch']; res = {}
    for n, v in objects(Rs).items():
        if abs(v[0][1]['lat']) > 1 and n.startswith(('D_', 'G')):
            continue
        res[n] = (float(np.mean([any(use(Rs[k], b, zcap) and hits(Rs[k], b, o) for b in get(Rs[k])) for k, o in v])), steady(Rs, n, get, zcap) if Rs[v[0][0]]['src'].startswith('scen') else None)
    return dict(name=name, fp=rate(cl, get, zcap), fps=rate(st, get, zcap) if st else 0.0, res=res, mean=float(np.mean([x[0] for x in res.values()])))


def region(thr):
    return lambda f: [b for b in f['blobs'] if b['score'] >= thr]


def grid(Rs):
    return sorted({0.0} | {round(b['score'] + 1e-4, 4) for f in Rs if f['src'] in CLEAR + ('ride_stretch',) for b in f['blobs'] if b['kind'] == 'blob'})


if __name__ == '__main__':
    ENDS = 'ENDS' in os.environ
    Ra, Rp = R[sys.argv[1]], R[sys.argv[2]]; rows = [report('v25 bodies', Ra, lambda f: f['v25'], ZM)]
    lim = lambda r: r['fp'] <= 1.0 and r['fps'] <= 1.0
    best = {}
    for nm, Rs, cap in (('R', Ra, 200.0), ('R+', Rp, 350.0)):
        for t in grid(Rs):
            r = report(f'{nm} thr {t:.3f}', Rs, region(t), cap)
            if lim(r):
                best[nm] = (r, t); rows.append(r); break
    for l in LINES:
        r = report(f'S line {l}', Rp, lambda f: strip(f, l), 350.0); print(f"   S line {l}: false {r['fp']:.1f} / stretch {r['fps']:.1f}, found {r['mean']:.3f}")
        if lim(r) and 'S' not in best:
            best['S'] = (r, l); rows.append(r)
    for nm, Rs, cap in (('R', Ra, 200.0), ('R+', Rp, 350.0)):
        if nm in best and 'S' in best:
            cand = []
            for l in [x for x in LINES if x >= best['S'][1]]:
                for t in [x for x in grid(Rs) if x >= best[nm][1]][:12]:
                    g = lambda f, t=t, l=l: [b for b in f['blobs'] if b['score'] >= t and b['z_foot'] <= cap * (F['rg'] / F['ride'] if wide(f) else 1)] + strip(f, l)
                    r = report(f'{nm} u S ({t:.3f}, {l})', Rs, g, 350.0)
                    if lim(r):
                        cand.append(r); break
            if cand:
                rows.append(max(cand, key=lambda r: r['mean']))
    names = list(rows[0]['res'])
    print('\nfound share at <= 1 false per 100 clear frames (first steady distance, m)'); w = max(len(r['name']) for r in rows)
    print(' ' * 22 + ' | '.join(f"{r['name']:>18s}" for r in rows))
    for n in names:
        print(f'{n[:21]:22s}' + ' | '.join(f"{r['res'][n][0]:10.2f} {('(%3.0f m)' % r['res'][n][1]) if r['res'][n][1] else '       '}" for r in rows))
    print(f"{'mean':22s}" + ' | '.join(f"{r['mean']:10.3f}        " for r in rows)); print(f"{'false /100, stretch':22s}" + ' | '.join(f"{r['fp']:6.1f} {r['fps']:5.1f}      " for r in rows))
