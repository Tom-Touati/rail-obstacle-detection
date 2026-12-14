"""Causal output gate on camera-only rows (sources without 'radar').
A camera-only row is reported only if (a) the same object_id had camera-only rows in the previous N-1 frames as well (N = 5 frames = 1 s at 5 fps,
the scoring's 1 s continuity gap: a track that cannot hold 1 s is not reported), and (b) its range is >= 28 m (the calibrated bottom image row:
the camera cannot see the track nearer than that). Both numbers come from the frame rate / scoring rule and the camera geometry, not from the ride."""
import collections
N, ZMIN = 5, 28.0


class Gate:
    def __init__(self): self.run = collections.defaultdict(int); self.prev = set()

    def __call__(self, rows):
        cur = {r['object_id'] for r in rows if 'radar' not in r['sources']}
        for i in cur: self.run[i] = self.run[i] + 1 if i in self.prev else 1
        self.prev = cur
        return [r for r in rows if 'radar' in r['sources'] or (self.run[r['object_id']] >= N and float(r['range_m']) >= ZMIN)]
