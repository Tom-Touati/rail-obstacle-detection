"""Per track id of two ride live runs: class words by range (range where each word starts), confidence span, seconds at >= 0.3, ms per stage.
python compare_live.py NAME=results.csv[,side.jsonl] ..."""
import csv, json, sys
import numpy as np

for a in sys.argv[1:]:
    name, files = a.split('='); fs = files.split(','); R = list(csv.DictReader(open(fs[0], encoding='utf-8'))); ids = sorted(set(r['object_id'] for r in R))
    print('==', name, len(R), 'rows', {c: sum(r['class'] == c for r in R) for c in sorted(set(r['class'] for r in R))})
    for i in ids:
        rr = [r for r in R if r['object_id'] == i]; seg = []
        for r in rr:
            if not seg or seg[-1][0] != r['class']: seg.append([r['class'], float(r['range_m']), float(r['range_m']), 0])
            seg[-1][2] = float(r['range_m']); seg[-1][3] += 1
        conf = [float(r['confidence']) for r in rr]; t = [int(r['time_ms']) for r in rr]
        hi = sum(1 for c in conf if c >= 0.3) * 0.2
        print('  %-4s %4d rows | %s | conf %.2f-%.2f | %.0f s >= 0.3' % (i, len(rr), '; '.join('%s %.0f-%.0f m (%d)' % tuple(s) for s in seg[:8]), min(conf), max(conf), hi))
    if len(fs) > 1:
        S = [json.loads(l) for l in open(fs[1], encoding='utf-8')]; keys = sorted(set(k for s in S for k in s['ms']))
        print('  ms median:', {k: round(float(np.median([s['ms'].get(k, 0) for s in S])), 1) for k in keys})
