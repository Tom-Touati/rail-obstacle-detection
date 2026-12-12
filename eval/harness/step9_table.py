"""Step 9: one line per version, the headline first.   HARNESS_SET=real python step9_table.py VARIANT... [NAME=ride_results.csv]   (needs run.py --whole of each)
  1 workers      classification / detection distance of the ride's two workers at the fixed false-alarm rate (ride_person_metric.py)
  2 switches     ride: false-alarm events and seconds per minute at switches (of the scored minutes with a switch in view) and outside, at the
                 harness threshold; alarm rows at the motor cover of switch 2 (1031 m, +-6 m); rows named 'barrier' (the turnout echo's name)
                 RailGoerl24 DEV: false-alarm seconds and events per minute at switches / outside; things in switch yards found / named of 6
  3 the rest     wrong 'person' names per minute (ride, DEV); DEV persons found (median m) and things named right; tripod found from
HELD is not read here. Never reads evaluate.py."""
import statistics, sys

from common import *
import ride_person_metric as M
from score import false_alarms

YARD = ('rg11_branch', 'rg11_box_on_rail', 'rg12_wheelchair', 'rg12_bicycle', 'rg13_bicycle', 'rg14_ladder')

if __name__ == '__main__':
    names = sys.argv[1:]; V = {}
    for n in dict.fromkeys(['v29_s8r'] + names):
        v = M.version(n)
        if v is not None: V[n.split('=')[0]] = v
    r0 = M.at(V[M.FIX], CFG['alarm'])[0]; ride = package('ride'); S = subset(); segs = [tuple(g['frames']) for g in S['segments'] if g['package'] == 'ride']
    print(f"fixed point: {M.FIX} at {CFG['alarm']}: {r0[0]:.2f} events and {r0[1]:.2f} s per minute on the ride\n")
    print('| version | thr | near classified / detected | far classified / detected | ride switch FA ev, s /min; outside | motor cover alarm rows | barrier rows (alarms) | DEV switch s, ev /min; outside | yard things found / named | wrong person /min ride, DEV | DEV persons found, median | DEV named right | tripod from |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for n in names:
        n = n.split('=')[0]; v = V.get(n)
        if v is None: print(f'| {n} | not run |'); continue
        bad = [t for t in M.TH if (lambda r: r[0] > r0[0] + 1e-9 or r[1] > r0[1] + 1e-9)(M.rate(v['ride_F'], v['ride_min'], t))]; th = next((t for t in M.TH if not bad or t > bad[-1]), None); x = M.at(v, th); W = x[2]
        w = [f"{M.txt(W[k][0])} / {M.txt(W[k][1])}" for k in ('person_near', 'person_far')]; line = f"| {n} | {th:.2f} | {w[0]} | {w[1]} |"
        try: res = load(f'{RES}/{n.split("@")[0]}.json')
        except OSError: res = None
        if res is None or '@' in n: print(line + ' not in the harness |' if res is None else line + ' as the run it re-reads | | | | | ' + f"{x[3][0]:.2f}, {x[3][1]:.2f} | | | |"); continue
        T = false_alarms(res); R = M.whole(n, 'ride', len(ride['frames'])); mc = bar = bal = 0
        for a, b in segs:
            for i in range(a, b + 1):
                for r in R[i]:
                    s_ = ride['frames'][i]['odo'] + r['range_m']; mc += abs(s_ - 1031.0) <= 6 and r['confidence'] >= CFG['alarm'] and 'radar' not in r['sources']; bar += r['class'] == 'barrier'; bal += r['class'] == 'barrier' and r['confidence'] >= CFG['alarm']
        t = T.get('RIDE', {}); d = T.get('DEV', {}); pm = lambda t, k, j, m='min': t[k][j] / max(t[m], 1e-9) if t else float('nan')
        Q = {q['id']: q for q in res['sequences']}; split = {q['id']: q for q in S['sequences']}; got = lambda q, k: q[k].get('hit_m') is not None
        yd = [Q[i] for i in YARD if i in Q]; P = [q for i, q in Q.items() if split[i]['split'] == 'DEV' and split[i]['class'] == 'person']; D = [q for i, q in Q.items() if split[i]['split'] == 'DEV']
        med = statistics.median([q['detect'].get('hit_m') or 0 for q in P]) if P else 0; tr = Q.get('ride_tripod')
        print(line + f" {pm(t, 'switch', 1, 'sw_min'):.2f}, {pm(t, 'switch', 0, 'sw_min'):.2f}; {pm(t, 'outside', 1):.2f}, {pm(t, 'outside', 0):.2f} | {mc} | {bar} ({bal}) | {pm(d, 'switch', 0, 'sw_min'):.2f}, {pm(d, 'switch', 1, 'sw_min'):.2f}; {pm(d, 'outside', 0):.2f}, {pm(d, 'outside', 1):.2f} | {sum(got(q, 'detect') for q in yd)} / {sum(got(q, 'identify') for q in yd)} of {len(yd)} | {x[3][0]:.2f}, {x[3][1]:.2f} | {sum(got(q, 'detect') for q in P)}/{len(P)}, {med:.0f} m | {sum(got(q, 'identify') for q in D)}/{len(D)} | {(tr['detect'].get('hit_m') or 0) if tr else 0:.0f} m |")
