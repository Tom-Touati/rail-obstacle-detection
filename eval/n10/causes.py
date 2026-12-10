"""(e), added on request: credit given, and the alarm would be on without the points of the rail-width rule.
N10 step 1: why is the alarm off after the first steady alarm? Rules: eval/out/n10_plan.md.
    python eval/n10/causes.py <pkl> <tid> <label range position s> [lo hi]  (several triples: pkl:tid:s)"""
import math, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replay import replay, steady, P  # noqa: E402
from confidence import TABLE  # noqa: E402
lg = lambda p: math.log(p / (1 - p)); lo, hi = float(os.environ.get('LO', 400)), float(os.environ.get('HI', 700)); tot = {}


def causes(f, tid, s):
    R = pickle.load(open(f, 'rb')); X = replay(R, None); q = [(s - r['odo'], x.get(tid, (0,))[0] >= .3, r) for r, x in zip(R, X) if 100 <= s - r['odo'] <= hi]; k = steady([a for _, a, _ in q]); C = dict(a=0, b=0, c=0, d=0, e=0, other=0); fix = dict(a=0, b=0, c=0, d=0, e=0, bcd=0); now = {}; nw = 0.0; n = on = 0; hist = []
    for r in R:                                            # the whole-frame sum without the rail-width points
        o = next((o for o in r['objects'] if o['id'] == f'r{tid}'), None)
        if o is not None: nw = max(P.CAM_LOGODDS_MIN, min(P.CAM_LOGODDS_MAX, P.CAM_FORGET * nw + max(-2.0, min(2.0, TABLE['kappa'] * o['parts'].get('joint', 0.0))))); now[r['time_ms']] = nw
    for i, (z, a, r) in enumerate(q):
        o = next((o for o in r['objects'] if o['id'] == f'r{tid}'), None); raw = r['raw'].get(tid); fired = raw is not None and raw['term'] > 0; hist.append(fired); ok = o is not None and raw is not None
        if k is None or i < k or z < lo: continue
        n += 1; on += a
        if a: continue
        if not ok: C['other'] += 1; continue
        given = o['far']['term'] > 0; seen = o['cues'] is not None and o['cues']['person'] > 0; held = any(hist[-11:-1]); base = P.PRIOR_LOGODDS + o['radar_lo'] + o['cam_lo']; free = P.PRIOR_LOGODDS + o['radar_lo'] + max(0, o['cam_lo'])
        T = 2. if z < 450 else 1.936 if z < 600 else 1.433; t = T if given else 0.; A = lg(.3)        # what one repair alone would switch on
        dry = P.PRIOR_LOGODDS + o['radar_lo'] + now[r['time_ms']]; C['d' if fired and not given and not seen else 'e' if fired and dry + T >= A else 'c' if fired else 'b' if held else 'a'] += 1; fix['e'] += dry + t >= A
        fix['a'] += base + (T if not fired else t) >= A; fix['b'] += base + (T if (given or (held and not fired)) else 0) >= A; fix['c'] += free + t >= A; fix['d'] += base + (T if fired else 0) >= A; fix['bcd'] += free + (T if (fired or held) else 0) >= A
    return n, on, C, fix


if __name__ == '__main__':
    for a in sys.argv[1:]:
        f, t, s = a.rsplit(':', 2); n, on, C, fix = causes(f, int(t), float(s)); off = max(1, n - on); G = tot.setdefault('all', [0, 0, {}, {}]); G[0] += n; G[1] += on
        for i, x in ((2, C), (3, fix)):
            for k, v in x.items(): G[i][k] = G[i].get(k, 0) + v
        print(f'{os.path.basename(f)[:-4]}:{t}  frames after first alarm {n}, on {on}, off {n - on}:', ' '.join(f'{k}={v} ({100 * v / off:.0f}%)' for k, v in C.items()), '| switched on by one repair:', ' '.join(f'{k}={v} ({100 * v / off:.0f}%)' for k, v in fix.items()))
    n, on, C, fix = tot['all']; off = max(1, n - on); print(f'ALL frames {n} on {on} off {n - on}:', ' '.join(f'{k}={100 * v / off:.0f}%' for k, v in C.items()), '| one repair:', ' '.join(f'{k}={100 * v / off:.0f}%' for k, v in fix.items()))
