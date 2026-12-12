"""Step 10: the strict-rule table.   HARNESS_SET=real [ALL=1] python step10_board.py VARIANT...   (whole ride rows of each and of v29_s8r in the cache)
Per version: the workers' lasting classification distance (ride_person_metric.lasting: 90 % of the later pictures AND no miss run over 1 s) at
thresholds matched on false-alarm SECONDS per minute at 0.5 x, 1 x and 2 x the fixed version's figure (ride_person_metric.board); false alarms at
the harness threshold; the near worker's share of pictures classified per 40 m of range (at the 1 x threshold) and from where every 40 m
holds 90 %; rows named 'switch' on the workers or the tripod; the switch echoes' names. The ride is development data."""
import collections, sys

from common import *
import ride_person_metric as M
from score import near_real

if __name__ == '__main__':
    ride = package('ride'); n = len(ride['frames']); fix = M.version(M.FIX); S = subset()
    segs = [(0, n - 1)] if os.environ.get('ALL') else [tuple(g['frames']) for g in S['segments'] if g['package'] == 'ride']
    print(f"{'every ride picture' if os.environ.get('ALL') else 'scored segments'}; fixed point {M.FIX} at {CFG['alarm']}: {M.rate(fix['ride_F'], fix['ride_min'], CFG['alarm'])[1]:.2f} s per minute\n")
    print('| version | 0.5 x: thr, near / far | 1 x: thr, near / far | 2 x: thr, near / far | FA at 0.30: events, s /min | wrong person /min | near worker solid (90 % per 40 m) from | switch on workers / tripod | switch-2 echo | turnout echo |'); print('|---|---|---|---|---|---|---|---|---|---|')
    for name in sys.argv[1:]:
        v = M.version(name)
        if v is None: print(f'| {name} | not run |'); continue
        b = M.board(v, fix); pts = []
        for k, th, x in b['pts']: pts.append('none' if th is None else f"{th:.2f}, {M.txt(x[2]['person_near'][0])} / {M.txt(x[2]['person_far'][0])}")
        th1 = b['pts'][1][1] or CFG['alarm']; z, best = v['workers']['person_near']; bins = collections.defaultdict(list)
        for zz, (c, p, _) in zip(z, best): bins[int(zz // 40)].append(c >= th1 and p)
        solid = None
        for k in sorted(bins):                                   # from near to far: the farthest bin up to which every 40 m holds 90 %
            if sum(bins[k]) < 0.9 * len(bins[k]): break
            solid = (k + 1) * 40
        r = M.rate(v['ride_F'], v['ride_min'], CFG['alarm']); x3 = M.at(v, CFG['alarm'])[3]; R = M.whole(name, 'ride', n); wrong = collections.Counter(); T = collections.defaultdict(list)
        for a, e in segs:
            for i in range(a, e + 1):
                f = ride['frames'][i]
                for r_ in R[i]:
                    kd = near_real(ride, f, r_)
                    if kd != 'nothing' and r_['class'] == 'switch': wrong[min(ride['objects'], key=lambda o: abs(dist(ride, o, f) - r_['range_m']))['name']] += 1
                    if kd == 'nothing' and r_['id'][0] == 'r': T[round((f['odo'] + r_['range_m']) / 20) * 20].append((r_['range_m'], r_['class'], r_['confidence']))
        def echo(s):
            v_ = [x for k, l in T.items() if abs(k - s) <= 20 for x in l]
            if not v_: return 'no row'
            sw = [x for x in v_ if x[1] == 'switch']; al = collections.Counter(x[1] for x in v_ if x[2] >= CFG['alarm']); h, m = M.lasting([x[1] == 'switch' for x in v_], [x[0] for x in v_])
            return f"{len(sw)} of {len(v_)} rows 'switch'" + (f", lasting from {M.txt((h, m))} m" if sw else '') + (f"; alarm rows {dict(al)}" if al else '; no alarm row')
        print(f"| {name} | {pts[0]} | {pts[1]} | {pts[2]} | {r[0]:.2f}, {r[1]:.2f} | {x3[0]:.2f} | {solid if solid else 'never'} m | {dict(wrong) or 0} | {echo(1091)} | {echo(933)} |")
