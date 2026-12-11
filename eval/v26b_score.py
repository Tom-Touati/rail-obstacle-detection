"""Part B scoring (definitions: eval/out/v26_partB.md).  python eval/v26b_score.py TAG GROUP [--score area] [--thr X] [--v]"""
import argparse, collections, json, math, os
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); D = PKG + '/eval/out/v26/partB/'
F = dict(ride=4655.1, rg=912.87)
SCORES = dict(area=lambda b: b['area_m2'], rows=lambda b: b['rows'], depth=lambda b: b['depth'], share=lambda b: b['share'],
              score=lambda b: b.get('score', b['area_m2']))
CLEAR = ('rg_clear', 'rg_switch', 'ride_clear', 'ride_blade', 'osdar')


def wide(fr):
    return fr['src'].startswith(('rg', 'rec'))


def tol(fr, v):
    return (3 if (wide(fr) or fr['src'] == 'osdar') else 9) + .06 * (v - fr['v_h'])


def usable(fr, b):
    if b['r1'] < fr.get('y_min', 0) or b.get('kind') in ('mask ends', 'behind nearer body'):
        return False
    return b['z_foot'] <= (F['rg'] * 1.7 / 30 if wide(fr) else 200.0)


def width(fr, b):
    if 'lat0' in b:
        return b['lat0'], b['lat1']
    w = (b['x1'] - b['x0']) * b['z_foot'] / (F['rg'] if wide(fr) else F['ride'])
    return b['lat'] - w / 2, b['lat'] + w / 2


def hits(fr, b, o):
    v = min(o['v'], 719)
    if abs(b['r1'] - v) > tol(fr, v):
        return False
    a0, a1 = width(fr, b)
    return a0 <= o['lat'] + o['w'] / 2 + .2 and a1 >= o['lat'] - o['w'] / 2 - .2


def explained(fr, b):
    if any(hits(fr, b, o) for o in fr['objs']):
        return True
    for o in fr['objs']:                                    # a piece higher up on the same object
        h = {'beam': .15, 'branch': .6, 'block': .6, 'drum': .9, 'barrier': 1., 'tripod': 1.6, 'pole': 2., 'box': .5}.get(o['kind'], 1.8) * (F['rg'] if wide(fr) else F['ride']) / max(o['z'], 1)
        a0, a1 = width(fr, b)
        if o['v'] - 1.2 * h <= b['r1'] <= o['v'] + tol(fr, o['v']) and a0 <= o['lat'] + o['w'] / 2 + .3 and a1 >= o['lat'] - o['w'] / 2 - .3:
            return True
    for x in fr.get('other') or []:
        if x[0] - 6 <= b['x1'] and x[2] + 6 >= b['x0'] and x[1] - 4 <= b['r1'] <= x[3] + tol(fr, x[3]):
            return True
    return False


def false_rate(fs, get, thr, score):
    n = sum(1 for f in fs for b in get(f) if usable(f, b) and score(b) >= thr and not explained(f, b))
    return 100.0 * n / max(1, len(fs))


def found(fr, o, get, thr, score):
    return any(usable(fr, b) and score(b) >= thr and hits(fr, b, o) for b in get(fr))


def steady_dist(frames, name, ok):
    """first distance at which the object was found in 8 of the last 10 frames"""
    h = []
    for f in frames:
        o = next((o for o in f['objs'] if o['name'] == name), None)
        if o is None or not 15 <= o['z'] <= 200:
            continue
        h.append(ok(f, o))
        if sum(h[-10:]) >= 8:
            return o['z']
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('tag'); ap.add_argument('group'); ap.add_argument('--score', default='area'); ap.add_argument('--thr', type=float); ap.add_argument('--v', action='store_true'); a = ap.parse_args()
    R = json.load(open(f'{D}{a.tag}_{a.group}.json')); sc = SCORES[a.score]; one = lambda b: 1.0
    v26, v25 = (lambda f: f['blobs']), (lambda f: f['v25'])
    clear = [f for f in R if f['src'] in CLEAR]
    fa25 = false_rate(clear, v25, 0, one); goal = max(2.0, fa25)
    if a.thr is None:
        vals = sorted({round(sc(b), 4) for f in clear for b in f['blobs'] if usable(f, b) and not explained(f, b)} | {0.0}); thr = next((t for t in [v + 1e-4 if v else 0.0 for v in vals] if false_rate(clear, v26, t, sc) <= goal), 9e9)
    else:
        thr = a.thr
    print(f'## {a.tag} {a.group}  score {a.score} >= {thr:.4f}')
    print('false blobs per 100 frames      v25    v26')
    grp = collections.OrderedDict([('all clear', clear)] + [(s, [f for f in clear if f['src'] == s]) for s in CLEAR] + [('label T', [f for f in clear if f.get('label') == 'T']), ('label P', [f for f in clear if f.get('label') == 'P']), ('label S', [f for f in clear if f.get('label') == 'S'])])
    for n, fs in grp.items():
        if fs:
            print(f'  {n:14s} n {len(fs):4d}   {false_rate(fs, v25, 0, one):6.1f} {false_rate(fs, v26, thr, sc):6.1f}')
    obj = collections.OrderedDict()
    for f in R:
        for o in f['objs']:
            if 15 <= o['z'] <= 200 if f['src'].startswith('scen') else True:
                obj.setdefault(o['name'] if f['src'].startswith('scen') else f"{f['src']} {o['kind']}", []).append((f, o))
    print('found share                      n   v25   v26  both |  hole<.5 <.8 <.9 | by distance (v25/v26), first steady v25 / v26 / both')
    ms = []
    for n, fo in obj.items():
        a25, a26 = [found(f, o, v25, 0, one) for f, o in fo], [found(f, o, v26, thr, sc) for f, o in fo]
        both = [x or y for x, y in zip(a25, a26)]
        hl = [o['hole'] for _, o in fo if o.get('hole')]; hs = ' '.join('%4.2f' % np.mean([h[k] > .25 for h in hl]) for k in ('lt50', 'lt80', 'lt90')) if hl else '-'
        line = f'  {n:30s}{len(fo):4d}  {np.mean(a25):.2f}  {np.mean(a26):.2f}  {np.mean(both):.2f} |  {hs} |'
        if fo[0][0]['src'].startswith('scen'):
            for lo, hi in ((15, 35), (35, 60), (60, 100), (100, 150), (150, 200)):
                s = [k for k, (f, o) in enumerate(fo) if lo <= o['z'] < hi]
                line += f' {lo}-{hi}: {np.mean([a25[k] for k in s]):.2f}/{np.mean([a26[k] for k in s]):.2f}' if s else ''
            fr = [f for f, _ in fo]; nm = fo[0][1]['name']
            d = [steady_dist(fr, nm, g) for g in (lambda f, o: found(f, o, v25, 0, one), lambda f, o: found(f, o, v26, thr, sc), lambda f, o: found(f, o, v25, 0, one) or found(f, o, v26, thr, sc))]
            line += '  steady ' + ' / '.join('-' if x is None else f'{x:.0f}' for x in d)
        print(line)
        if fo[0][1]['kind'] not in ('person', 'person_a', 'person_b') and abs(fo[0][1]['lat']) < 1:
            ms.append((np.mean(a25), np.mean(a26), np.mean(both)))
    print('  mean over low / non-person objects: v25 %.2f  v26 %.2f  both %.2f' % tuple(np.mean(ms, 0)))
    for src in sorted({f['src'] for f in R if f['src'].startswith('scen') or f['src'] == 'ride_stretch'}):
        fs = [f for f in R if f['src'] == src]; st = collections.defaultdict(list)
        for f in fs:
            for b in f['blobs']:
                if usable(f, b) and sc(b) >= thr and not explained(f, b) and not any(abs(o['z'] - b['z_foot']) < 30 for o in f['objs']):
                    st[b.get('tid')].append((f['i'], round(b.get('s', 0))))
        print(f'  {src}: false blobs per 100 frames {false_rate(fs, v26, thr, sc):.1f} (v25 {false_rate(fs, v25, 0, one):.1f}); steady false places (>= 8 frames):', [(v[0][0], v[0][1], len(v)) for v in st.values() if len(v) >= 8])
    if a.v:
        for f in clear:
            for b in f['blobs']:
                if usable(f, b) and sc(b) >= thr and not explained(f, b):
                    print('   FALSE', f['src'], f.get('stem', f.get('i')), {k: b[k] for k in ('z_foot', 'z_end', 'lat0', 'lat1', 'w_m', 'h_m', 'area_m2', 'share', 'depth', 'rows', 'open_top', 'body')})


if __name__ == '__main__':
    main()
