"""POST-HOC table after CHECK (not the verdict): OSDaR23 18 left out (its track line could not be calibrated), the real locomotive in two 'clear' frames labelled.
Found share and first steady distance per object for v25, v26 and both, at the same number of false blobs as v25.  python eval/v26b_posthoc.py TAG GROUP"""
import sys
from v26b_score import *
tag, group = sys.argv[1:3]; R = [f for f in json.load(open(f'{D}{tag}_{group}.json')) if f['src'] != 'osdar']
for f in R:
    if f.get('stem') == '54_00003660': f['other'] = f['other'] + [[650, 100, 722, 186]]
    if f.get('stem') == '54_00003990': f['other'] = f['other'] + [[675, 100, 702, 150]]
cl = [f for f in R if f['src'] in CLEAR]; v25, v26, one, sc = (lambda f: f['v25']), (lambda f: f['blobs']), (lambda b: 1.0), SCORES['score']
n25 = false_rate(cl, v25, 0, one); vals = sorted({round(sc(b) + 1e-4, 4) for f in cl for b in f['blobs']} | {0.024})
eq = next(t for t in vals if t >= 0.024 and false_rate(cl, v26, t, sc) <= n25 + 1e-9)
print(f'{group}: {len(cl)} clear frames; false per 100: v25 {n25:.1f}; v26 at 0.024: {false_rate(cl, v26, .024, sc):.1f}; at {eq:.3f}: {false_rate(cl, v26, eq, sc):.1f}')
obj = collections.OrderedDict()
for f in R:
    for o in f['objs']:
        if (28 <= o['z'] <= 350) if f['src'].startswith('scen') else True:
            obj.setdefault(o['name'] if f['src'].startswith('scen') else f"{f['src']} {o['kind']}", []).append((f, o))


def sd(fr, name, ok):
    h = []
    for f in fr:
        o = next((o for o in f['objs'] if o['name'] == name), None)
        if o is None or not 15 <= o['z'] <= 350: continue
        h.append(ok(f, o))
        if sum(h[-10:]) >= 8: return o['z']


def wide25(f, o):                                              # v25 bodies are not cut at 200 m here
    g = [b for b in f['v25'] if b['r1'] >= f.get('y_min', 0)]; return any(hits(f, b, o) for b in g)


print(f"{'share of frames found (first steady distance)':46s} {'v25':>12s} {'v26 0.024':>12s} {'both':>12s} | {'v26 equal':>12s} {'both equal':>12s}")
M = []
for n, fo in obj.items():
    if abs(fo[0][1]['lat']) > 1: continue
    seq = fo[0][0]['src'].startswith('scen'); nm = fo[0][1]['name']; fr = [f for f, _ in fo]; row = []
    for ok in (wide25, lambda f, o: found(f, o, v26, .024, sc), lambda f, o: wide25(f, o) or found(f, o, v26, .024, sc), lambda f, o: found(f, o, v26, eq, sc), lambda f, o: wide25(f, o) or found(f, o, v26, eq, sc)):
        row.append((float(np.mean([ok(f, o) for f, o in fo])), sd(fr, nm, ok) if seq else None))
    print(f'  {n:44s}' + ' '.join(f"{a:.2f} {('%4.0f m' % d) if d else '      '}" + (' |' if k == 2 else '') for k, (a, d) in enumerate(row)))
    if not fo[0][1]['kind'].startswith('person') or 'lying' in fo[0][1]['kind']: M.append([a for a, _ in row])
print('  mean, low and non-person objects              ' + ' '.join(f'{x:.2f}       ' for x in np.mean(M, 0)))
