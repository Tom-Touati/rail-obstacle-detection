import json, sys, collections
D = json.load(open(sys.argv[1])); ids = sys.argv[2].split(',') if len(sys.argv) > 2 else None
V = {'v38e': D['v38e'], 'cam': D['cam']['rows'], 'map': D['map']['rows'], 'both': D['both']['rows']}
def per_id(rows):
    T = collections.defaultdict(list)
    for k, R in enumerate(rows):
        for r in R: T[r['id']].append((k, r['range_m'], r['confidence'], r['class'], '_rule' in r))
    return T
B = per_id(V['v38e']); allids = sorted(B)
for v, rows in V.items():
    T = per_id(rows); line = []
    for i in (ids or allids):
        x = T.get(i, []); b = {k: c for k, _, c, _, _ in B.get(i, [])}; xc = {k: c for k, _, c, _, _ in x}
        al = [t for t in x if t[2] >= 0.30]; first = max((t[1] for t in al), default=None)
        lost = sum(1 for k, c in b.items() if c >= 0.30 and xc.get(k, 0) < 0.30) * 0.2
        near = sum(1 for t in al if t[1] < 28)
        nrule = sum(1 for t in x if t[4]); rr = [t[1] for t in x if t[4]]
        line.append('%s: alarm %.1f s, first>=0.30 %s m, lost vs v38e %.1f s, <28m alarm rows %d, rule rows %d%s' % (i, len(al) * 0.2, None if first is None else round(first), lost, near, nrule, (' (%.0f-%.0f m)' % (max(rr), min(rr))) if rr else ''))
    print(v, '|', ' ; '.join(line))
