"""python cmp_live.py results.csv ride.json: live rows vs harness rows, picture by picture (id, class, sources, range 0.01 m, confidence 0.001)"""
import csv, json, sys, collections
L = collections.OrderedDict()
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8')):
    L.setdefault(int(r['time_ms']), []).append((r['object_id'], r['class'], r['sources'], round(float(r['range_m']), 2), round(float(r['confidence']), 3)))
H = json.load(open(sys.argv[2]))['rows']
fr = [int(x['time_ms']) for x in csv.DictReader(open(sys.argv[3], encoding='utf-8'))] if len(sys.argv) > 3 else None
hs = [sorted((r['id'], r['class'], r['sources'], round(r['range_m'], 2), round(r['confidence'], 3)) for r in p) for p in H]
if fr is None: fr = list(L)  # only pictures with rows
same = 0; bad = []
for i, t in enumerate(fr):
    a = sorted(L.get(t, [])); b = hs[i]
    if a == b: same += 1
    else: bad.append((i, t, a[:3], b[:3]))
print('pictures', len(fr), 'identical', same, 'live rows', sum(len(v) for v in L.values()), 'harness rows', sum(len(p) for p in H))
for x in bad[:5]: print(x)
