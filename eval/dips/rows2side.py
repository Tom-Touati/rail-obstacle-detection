"""harness ride rows (eval30 rows/<key>/ride.json) -> a side log like the live run's, and an object table keyed by picture with the true range
taken from the live v38e table (same pictures, same echoes; pictures the live run has no row for get the range interpolated by picture index).
    python eval/dips/rows2side.py ride.json LIVE_SIDE.jsonl LIVE_OBJECT_ROWS.csv OUT_SIDE.jsonl OUT_OBJECT_ROWS.csv"""
import csv, json, sys, collections
import numpy as np
ride, lside, lobj, oside, oobj = sys.argv[1:6]
rows = json.load(open(ride, encoding='utf-8'))['rows']
L = [json.loads(l) for l in open(lside, encoding='utf-8')]; O = list(csv.DictReader(open(lobj, encoding='utf-8')))
idx = collections.defaultdict(list)
for s in L:
    for r in s['rows']: idx[r['id']].append(s['index'])
tz = collections.defaultdict(list)
for r in O: tz[r['object_id']].append(float(r['true_range_m']))
ref = {o: (np.array(idx[o]), np.array(tz[o])) for o in idx}
with open(oside, 'w', encoding='utf-8') as fs, open(oobj, 'w', encoding='utf-8', newline='') as fo:
    w = csv.writer(fo); w.writerow(['object_id', 'true_range_m', 'index'])
    for k, rr in enumerate(rows):
        out = []
        for r in rr:
            if r['id'] not in ref: continue
            c = r.get('_ctx', {}); out.append(dict(id=r['id'], cls=r['class'], conf=r['confidence'], cam=c.get('cam'), radar=c.get('radar'), seen=c.get('seen', []), person=c.get('person')))
            i_, z_ = ref[r['id']]; w.writerow([r['id'], round(float(np.interp(k, i_, z_)), 1), k])
        fs.write(json.dumps(dict(index=k, rows=out)) + '\n')
