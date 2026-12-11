"""N1: do the far-crop maps computed on the CPU give v25's GPU rows?  python eval/n1/versus_gpu.py <run dir> <folder with v25__*.csv>"""
import csv, glob, json, os, sys
for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
    s = os.path.basename(f)[:-5]; g = sys.argv[2] + '/v25__%s.csv' % (s if s == 'ride' else 'scen' + s)
    if not os.path.exists(g): continue
    G = {(int(r['time_ms']), r['object_id']): float(r['confidence']) for r in csv.DictReader(open(g))}; C = {(q['time_ms'], r['object_id']): r['confidence'] for q in json.load(open(f)) for r in q['rows']}
    k = G.keys() & C.keys(); print(s, 'rows GPU %d CPU %d, same confidence (0.01) %.1f %%, alarm state differs in %d rows' % (len(G), len(C), 100 * sum(abs(G[x] - C[x]) < .011 for x in k) / len(k), sum((G[x] >= .3) != (C[x] >= .3) for x in k)))
