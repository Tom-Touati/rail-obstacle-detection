"""Step 10: the switch figures of the ride, one block per version.   HARNESS_SET=real python step10_table.py VARIANT...   (needs the whole ride rows of each)
  false alarms   events and seconds per minute at the harness threshold, at switches / outside (ride_person_metric.py's counting), and by row id
  switch echoes  every row that is on nothing: its names (rows, alarm rows), and from which range it is named 'switch' for good (90 % of its later rows)
  real objects   rows named 'switch' on the two workers and the tripod (must be 0); the names of the motor cover's rows (hole rows at 1031 m +- 8 m)
The ride is development data. Never reads evaluate.py."""
import collections, sys

from common import *
import ride_person_metric as M
from score import near_real

if __name__ == '__main__':
    ride = package('ride'); n = len(ride['frames']); S = subset(); segs = [tuple(g['frames']) for g in S['segments'] if g['package'] == 'ride'] if not os.environ.get('ALL') else [(0, n - 1)]
    for name in sys.argv[1:]:
        R = M.whole(name, 'ride', n)
        if R is None: print(name, 'not run'); continue
        F = [(k,) + x for k, (a, b) in enumerate(segs) for x in M.false_rows(ride, R, a, b)]; mn = sum(b - a + 1 for a, b in segs) * .2 / 60; r = M.rate(F, mn, CFG['alarm'])
        print(f"\n== {name}: false alarms at {CFG['alarm']}: {r[0]:.2f} events and {r[1]:.2f} s per minute ({r[2]} events at switches, {r[3]} outside; {mn:.2f} min)")
        by = collections.defaultdict(list)
        for seg, i, kind, rid, c in F:
            if c >= CFG['alarm'] and kind != 'misplaced': by[rid].append(i)
        for rid, fr in by.items(): print(f"   alarm rows on nothing: {rid}: {len(fr)} rows, pictures {min(fr)}-{max(fr)}")
        T = collections.defaultdict(list); wrong = collections.Counter(); cover = collections.Counter()
        for a, b in segs:
            for i in range(a, b + 1):
                f = ride['frames'][i]
                for r_ in R[i]:
                    k = near_real(ride, f, r_); s = f['odo'] + r_['range_m']
                    if r_['id'][0] == 'b' and abs(s - 1031.0) <= 8: cover[(r_['class'], r_['confidence'] >= CFG['alarm'])] += 1
                    if k == 'nothing' and r_['id'][0] == 'r': T[r_['id']].append((i, r_['range_m'], r_['class'], r_['confidence'], s))
                    if k != 'nothing' and r_['class'] == 'switch':
                        o = min(ride['objects'], key=lambda o: abs(dist(ride, o, f) - r_['range_m'])); wrong[o['name']] += 1
        for rid, v in sorted(T.items()):
            cl = collections.Counter(c for _, _, c, _, _ in v); al = collections.Counter(c for _, _, c, p, _ in v if p >= CFG['alarm']); sw = [c == 'switch' for _, _, c, _, _ in v]; z = [x[1] for x in v]
            h, m = M.lasting(sw, z); first = next((x[1] for x in v if x[2] == 'switch'), None)
            print(f"   echo {rid} at line {sum(x[4] for x in v) / len(v):.0f} m, {len(v)} rows from {z[0]:.0f} to {z[-1]:.0f} m: names {dict(cl)}; alarm rows {dict(al) or 0}; 'switch' first at {first and round(first)} m, lasting from {M.txt((h, m))} m")
        print(f"   rows named 'switch' on real objects: {dict(wrong) or 0}")
        print(f"   motor cover rows (class, alarm): {dict(cover) or 0}")
