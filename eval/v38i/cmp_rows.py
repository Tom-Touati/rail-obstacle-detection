"""python cmp_rows.py dirA dirB pk...: compare the scored row fields picture by picture"""
import json, sys, os
K = ('id', 'object_id', 'class', 'range_m', 'confidence', 'sources', 'lateral_m')
A, B = sys.argv[1], sys.argv[2]
for pk in sys.argv[3:]:
    ra = json.load(open(os.path.join(A, pk + '.json')))['rows']; rb = json.load(open(os.path.join(B, pk + '.json')))['rows']
    f = lambda rows: [[tuple(r.get(k) for k in K) for r in pic] for pic in rows]
    fa, fb = f(ra), f(rb); nd = sum(x != y for x, y in zip(fa, fb)); n = sum(len(p) for p in fa)
    full = sum(json.dumps(x, sort_keys=True) != json.dumps(y, sort_keys=True) for x, y in zip(ra, rb))
    print(pk, 'pictures', len(fa), len(fb), 'rows', n, sum(len(p) for p in fb), 'pictures differing (scored fields)', nd, '(all fields incl side data)', full)
