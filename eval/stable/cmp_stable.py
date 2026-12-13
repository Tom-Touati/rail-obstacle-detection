"""per labelled thing, several variants (harness rows json). python cmp_stable.py out.json name=rowsdir,... pk..."""
import json, sys, os, collections
OUT = sys.argv[1]; VS = [a.split('=') for a in sys.argv[2].split(',')]
def dips(c, d=0.05):
    n = 0; hi = None; lo = None
    for x in c:
        if hi is None or x > hi: hi = x; lo = x
        lo = min(lo, x)
        if hi - lo >= d and x > lo: n += 1; hi = x; lo = x
    return n
out = {}
for p in sys.argv[3:]:
    P = json.load(open(os.path.expanduser('~/harness_dino/data/packages/' + p.split('~')[0] + '.json')))
    things = [(o["name"], o["cls"], o.get("z") or {}) for o in (P.get('objects') or []) + (P.get('echoes') or [])]
    def lab(k, r):
        for n, c, z in things:
            zz = z.get(str(k)) if isinstance(z, dict) else None
            if zz is not None and abs(r - zz) <= max(5.0, 0.03 * zz): return n.replace(p.split('~')[0] + '_', '') + ':' + c
        return 'none'
    out[p] = {}
    for v, D in VS:
        fn = os.path.join(D, p + '.json')
        if not os.path.exists(fn): print(p, v, 'MISSING'); continue
        R = json.load(open(fn))['rows']; T = collections.defaultdict(list)
        for k, rr in enumerate(R):
            for y in rr: T[y['id']].append((k, y['range_m'], y['confidence'], y['class']))
        res = {}
        for i, L in T.items():
            lc = collections.Counter(lab(t[0], t[1]) for t in L).most_common(1)[0][0]
            if lc == 'none' and len(L) < 10: continue
            c = [t[2] for t in L]; key = f'{i}|{lc}'
            first = lambda f: next((t[1] for t in L if f(t)), None)
            last68 = None
            for t in reversed(L):
                if t[2] >= 0.68: last68 = t[1]
                else: break
            res[key] = dict(n=len(L), peak=round(max(c), 3), peak_r=round(L[c.index(max(c))][1]), s30=round(0.2 * sum(x >= 0.3 for x in c), 1), s50=round(0.2 * sum(x >= 0.5 for x in c), 1), s68=round(0.2 * sum(x >= 0.68 for x in c), 1),
                            alarm=first(lambda t: t[2] >= 0.3), person=first(lambda t: t[3] == 'person'), last68=last68, swn=first(lambda t: t[3] == 'switch (nothing seen)'), onsw=first(lambda t: t[3] == 'object on switch'),
                            dips=dips(c), words=' > '.join(f'{w} {max(t[1] for t in L if t[3]==w):.0f}-{min(t[1] for t in L if t[3]==w):.0f}' for w in dict.fromkeys(t[3] for t in L)), curve=[[t[0], round(t[1], 1), t[2], t[3]] for t in L])
        out[p][v] = res
        for key, r in sorted(res.items()):
            print(p, v, key, {q: r[q] for q in r if q != 'curve'})
json.dump(out, open(OUT, 'w', encoding='utf-8'))
