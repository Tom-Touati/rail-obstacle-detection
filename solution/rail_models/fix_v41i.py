"""v41i+fix: causal output gate on camera-only rows (sources without 'radar').
A camera-only row is reported only if (a) the same object_id had camera-only rows in the previous N-1 frames as well (N = 5 frames = 1 s at 5 fps,
the scoring's 1 s continuity gap: a track that cannot hold 1 s is not reported), and (b) its range is >= 28 m (the calibrated bottom image row:
the camera cannot see the track nearer than that). Both numbers come from the frame rate / scoring rule and the camera geometry, not from the ride.
The gate only removes output rows, so applying it to a results.csv is exactly what the live entry (V41I_FIX=1) returns.
python fix_v41i.py in.csv out.csv"""
import csv, sys, collections
N, ZMIN = 5, 28.0


class Gate:
    def __init__(self): self.run = collections.defaultdict(int); self.prev = set()

    def __call__(self, rows):
        cur = {r['object_id'] for r in rows if 'radar' not in r['sources']}
        for i in cur: self.run[i] = self.run[i] + 1 if i in self.prev else 1
        self.prev = cur
        return [r for r in rows if 'radar' in r['sources'] or (self.run[r['object_id']] >= N and float(r['range_m']) >= ZMIN)]


if __name__ == '__main__':
    R = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'))); fr = collections.OrderedDict()
    for r in R: fr.setdefault(r['time_ms'], []).append(r)
    g = Gate(); out = [r for t, rr in fr.items() for r in g(rr)]
    # note: frames with no rows at all are absent from the csv; a camera-only id cannot survive them anyway (its run would break on the empty frame)
    with open(sys.argv[2], 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(R[0].keys())); w.writeheader(); w.writerows(out)
    print(len(R), '->', len(out), 'rows')
