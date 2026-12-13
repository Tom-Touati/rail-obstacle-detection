"""Camera-only tracks of two ride live runs: python cmp_v41i.py base.csv new.csv [out.json]
A track = object_id; camera-only row = sources has no 'radar'. Reports camera-only tracks (ever reported at >= 0.30) whose camera-only rows
fall at 45-125 m or nearer than 28 m, duplicate rows (two ids within 5 m in one picture), and per-id first range of 'person'."""
import csv, json, sys, collections

def load(p):
    R = list(csv.DictReader(open(p, encoding='utf-8'))); [r.update(range_m=float(r['range_m']), confidence=float(r['confidence']), time_ms=int(r['time_ms'])) for r in R]; return R

def stats(R):
    T = sorted(set(r['time_ms'] for r in R)); idx = {t: i for i, t in enumerate(sorted(set(r['time_ms'] for r in R)))}
    by = collections.defaultdict(list); [by[r['object_id']].append(r) for r in R]
    cam = {}
    for i, rr in by.items():
        co = [r for r in rr if 'radar' not in r['sources']]
        if co: cam[i] = dict(rows=len(co), rows30=sum(r['confidence'] >= 0.3 for r in co), mid=sum(45 <= r['range_m'] <= 125 for r in co),
                             mid30=sum(45 <= r['range_m'] <= 125 and r['confidence'] >= 0.3 for r in co), near=sum(r['range_m'] < 28 for r in co),
                             rng=[round(min(r['range_m'] for r in co)), round(max(r['range_m'] for r in co))], t=[co[0]['time_ms'], co[-1]['time_ms']],
                             cls=sorted(set(r['class'] for r in co)), cmax=round(max(r['confidence'] for r in co), 2))
    pf = collections.defaultdict(list); [pf[r['time_ms']].append(r) for r in R]
    dup = sum(1 for t, rr in pf.items() if any(abs(a['range_m'] - b['range_m']) < max(5, .03 * a['range_m']) for k, a in enumerate(rr) for b in rr[k + 1:]))
    return dict(rows=len(R), cam=cam, dup_pictures=dup)

A, B = load(sys.argv[1]), load(sys.argv[2]); sa, sb = stats(A), stats(B)
for n, s in (('base', sa), ('new', sb)):
    mid = {i: c for i, c in s['cam'].items() if c['mid']}
    print('==', n, s['rows'], 'rows; camera-only ids', len(s['cam']), '; with rows at 45-125 m', len(mid), 'rows', sum(c['mid'] for c in mid.values()), 'at>=0.3', sum(c['mid30'] for c in mid.values()),
          '; camera-only rows <28 m', sum(c['near'] for c in s['cam'].values()), '; duplicate pictures', s['dup_pictures'])
    for i, c in sorted(mid.items(), key=lambda x: x[1]['t'][0]): print('   ', i, c)
if len(sys.argv) > 3: json.dump(dict(base=sa, new=sb), open(sys.argv[3], 'w', encoding='utf-8'), indent=1)
