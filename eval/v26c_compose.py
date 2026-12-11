"""v26b / v26c on top of a finished v25 result file: blob objects never change a v25 row, so they can be added to v25's stored rows (made with the far crop on the GPU). Everything else runs as live
(same perception.py, far crop off; only the small foot correction from the far crop's image alignment is missing).
    python eval/v26c_compose.py PKG V25.csv OUT.csv [--no-radar] [--debug JSON]   (--no-radar: the radar is empty and v25's radar rows are dropped, a look only)"""
import collections, csv, json, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); path, src, out = sys.argv[1:4]; noradar = '--no-radar' in sys.argv
os.environ.update(V26_BLOB='1', V26_ALONE='0', V25_CROP='0', PERCEPTION_DEV='1', PERCEPTION_SEG=f'cache:{path}/seg'); sys.path.insert(0, PKG + '/solution_v26')
import params as P
import perception as PC
S = PC.Perception(); J = json.load(open(path + '/radar.json')); J = [] if noradar else (J if isinstance(J, list) else J['reports'])
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(path + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in J] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(path + '/frames.csv'))]
rd = csv.DictReader(open(src)); head = rd.fieldnames; old = collections.defaultdict(list); img = np.zeros((720, 1280, 3), np.uint8); dbg = []
for r in rd:
    if not (noradar and r['object_id'][0] == 'r'): old[int(r['time_ms'])].append(r)
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, head); w.writeheader()
    for t, k, r in sorted(ev, key=lambda e: (e[0], e[1])):
        if k == 0: S.on_ins({**{x: (v if x == 'fix_quality' else float(v)) for x, v in r.items()}, 'time_ms': t})
        elif k == 1: S.on_radar(r)
        else:
            live = S.on_frame(dict(index=int(r['index']), time_ms=t, image=img)); rows = [dict(x, range_m=float(x['range_m']), confidence=float(x['confidence'])) for x in old[t]]
            if noradar: rows = [dict(x, time_ms=t) for x in live]
            odo, now = S.ego.odo_at(t - P.FRAME_LATENCY_MS), S.ego.odo_at(t); new = S.blob_rows(rows, odo, now); dbg.append(dict(i=int(r['index']), odo=now, blobs=[S.blob_dbg(b) for b in S.blob.blobs]))
            for x in sorted(rows + [dict(x, time_ms=t) for x in new], key=lambda x: -float(x['confidence']))[:10]: w.writerow({h: x.get(h, '') for h in head})
if '--debug' in sys.argv: json.dump(dbg, open(sys.argv[sys.argv.index('--debug') + 1], 'w'), default=float)
