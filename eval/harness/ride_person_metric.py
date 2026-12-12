"""The headline metric (the user's): from how far are the ride's two workers CLASSIFIED 'person', at a FIXED general false-alarm rate.
    HARNESS_SET=real python ride_person_metric.py VARIANT... [NAME=inject_results.csv ...]       (ALL=1: every ride picture, not only the scored segments)
  rows         the newest whole-package run of each variant (data/cache/rows/<variant>-*/<package>/0_<n>_w0.json, as run.py --whole writes them);
               NAME=results.csv reads an inject.py result of the ride instead (no RailGoerl24 reference for it)
  threshold    swept from 0.02 to 0.98; an alarm = a row at or above it
  false alarms alarm rows on nothing, of any class: score.near_real says 'nothing' (not on and not near a real object); on a switch (common.at_switch)
               or outside. Events per minute (the same row id again after more than 1 s is a new event) and seconds per minute, over the
               ride's scored segments of real.json; second reference: the same over the RailGoerl24 DEV segments. Alarms on the right object at
               the wrong distance ('misplaced') are listed beside, not counted.
  classified   a picture counts when the most confident row on the worker (within max(5 m, 3 %)) is at or above the threshold and named 'person'
               (common.identified with the threshold). Distance = the worker's range at the first picture that counts and from which at least
               90 % of all later pictures count; given as first hit - last miss (the picture before). Detection: the same without the name.
  wrong person rows named 'person' at or above the threshold with no person within max(15 m, 10 %): events per minute, ride and RailGoerl24 DEV
  VARIANT@L    step-9 rows re-read with the fused person evidence's level L (variants/person9.py) instead of the level they were run with
  board()      the robust reading used on the results board: matched on false-alarm SECONDS per minute (one event cannot flip it), at 0.5 x, 1 x and
               2 x the fixed version's figure, and matched on wrong-'person' seconds per minute pooled over the ride and DEV
  fixed point  the false-alarm events per minute AND seconds per minute of FIX (default v29_s8r) at the harness's alarm threshold (config.json).
               Every version is read at its LOWEST threshold from which on (that threshold and every higher one) neither ride figure is above
               the fixed point (events alone are not monotone: one long alarm can split in two); its own rate there is printed.
The ride is development data (two workers, one ride): a target metric, not a held-out proof. Never reads evaluate.py."""
import bisect, csv, glob, os, sys

import numpy as np

from common import *
from score import near_real

TH = [round(0.02 + 0.01 * k, 2) for k in range(97)]; FIX = os.environ.get('FIX', 'v29_s8r'); LAST = 0.9; FIXBY = os.environ.get('FIXBY', 'both')        # FIXBY=sec (step 10): the fixed point is the seconds per minute alone


def whole(v, pn, n):
    """rows per picture of the newest whole run of this package, or None"""
    f = sorted(glob.glob(os.path.join(CACHE, 'rows', v + '-*', pn, f'0_{n}_w0.json')), key=os.path.getmtime)
    return [fr[0] if isinstance(fr, list) else fr['rows'] for fr in load(f[-1])] if f else None


def from_csv(path, pk):
    t = [f['t'] for f in pk['frames']]; R = [[] for _ in t]
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            k = bisect.bisect_left(t, int(r['time_ms']))
            if k < len(t) and t[k] == int(r['time_ms']): R[k].append({'id': r['object_id'], 'class': r['class'], 'range_m': float(r['range_m']), 'confidence': float(r['confidence']), 'sources': r['sources']})
    return R


def relevel(R, L):
    """step 9 rows (variants/person9.py, key _p9 = [S, ...]): 'person' by the fused evidence at another level L (VARIANT@L on the command line)"""
    for rows in R or []:
        for r in rows:
            if '_p9' not in r or (r['class'] == 'person' and not r.get('_cp')): continue
            if r['_p9'][0] > L and r['class'] != 'infrastructure': r['class'] = 'person'
            elif r['class'] == 'person': r['class'] = 'unknown obstacle'
    return R


def wrong_person(pk, R, a, b):
    """[(picture, id, confidence)] of rows named 'person' that are on no person (within max(15 m, 10 %) of none)"""
    out = []
    for n in range(a, b + 1):
        f = pk['frames'][n]; zs = [z for z in (dist(pk, o, f) for o in pk['objects'] if o['cls'] == 'person') if z is not None] + list(f.get('people', []))
        out += [(n, r['id'], r['confidence']) for r in R[n] if r['class'] == 'person' and not any(abs(r['range_m'] - z) <= WIDE(z) for z in zs)]
    return out


def wp_rate(F, minutes, th):
    ev = 0; last = {}
    for seg, n, i, c in F:
        if c < th: continue
        if n - last.get((seg, i), -99) > 5: ev += 1
        last[(seg, i)] = n
    return ev / minutes if minutes else 0.0


def wp_sec(v, th):
    """seconds per minute with a wrong 'person' row at or above th, pooled over the ride and (if run) the RailGoerl24 DEV segments"""
    n = len({(0, seg, pic) for seg, pic, i, c in v['ride_W'] if c >= th}) + len({(1, seg, pic) for seg, pic, i, c in v.get('dev_W', []) if c >= th})
    return 0.2 * n / (v['ride_min'] + v.get('dev_min', 0.0))


def matched(v, target, f):
    """the lowest threshold from which on (it and every higher one) f(v, threshold) is not above target"""
    bad = [t for t in TH if f(v, t) > target + 1e-9]; return next((t for t in TH if not bad or t > bad[-1]), None)


def board(v, fix):
    """the board's robust reading of one version against the fixed version `fix` (both from version()):
    thresholds matched on false-alarm SECONDS per minute of the ride at 0.5 x, 1 x and 2 x the fixed version's figure at the harness threshold, and
    one matched on wrong-'person' seconds per minute (ride + DEV); the workers' lasting classification distance at each"""
    fa = lambda v_, t: rate(v_['ride_F'], v_['ride_min'], t)[1]; s0 = fa(fix, CFG['alarm']); w0 = wp_sec(fix, CFG['alarm']); out = dict(s0=s0, w0=w0, pts=[])
    for k in (0.5, 1.0, 2.0):
        th = matched(v, k * s0, fa); x = at(v, th) if th is not None else None; out['pts'].append((k, th, x))
    th = matched(v, w0, wp_sec); out['wp'] = (th, at(v, th) if th is not None else None); return out


def false_rows(pk, R, a, b):
    """[(picture, kind, id, confidence)] of rows that are not on a real thing, pictures a..b"""
    out = []
    for n in range(a, b + 1):
        f = pk['frames'][n]
        for r in R[n]:
            k = near_real(pk, f, r)
            if k == 'on': continue
            out.append((n, ('switch' if at_switch(pk, f['odo'] + r['range_m']) else 'outside') if k == 'nothing' else k, r['id'], r['confidence']))
    return out


def rate(F, minutes, th):
    """(events per minute, seconds per minute, switch events, outside events, misplaced seconds) at this threshold"""
    ev = {'switch': 0, 'outside': 0}; sec = set(); mis = set(); last = {}
    for seg, n, k, i, c in F:
        if c < th: continue
        if k == 'misplaced': mis.add((seg, n)); continue
        sec.add((seg, n))
        if n - last.get((seg, k, i), -99) > 5: ev[k] += 1
        last[(seg, k, i)] = n
    return (ev['switch'] + ev['outside']) / minutes, 0.2 * len(sec) / minutes, ev['switch'], ev['outside'], 0.2 * len(mis)


GAP = int(os.environ.get('GAP', '5'))      # pictures: the longest run of misses allowed after the first hit (5 = 1 s, the assignment's continuity gap); 0 = the old rule (90 % only)


def lasting(flags, z):
    """(first hit m, last miss m or None = from first sight) or (None, None). A hit counts as the start when at least 90 % of ALL later pictures
    hit AND (GAP > 0) no run of misses after it is longer than GAP pictures. The 90 % alone lets a far, intermittent stretch pass because the
    many certain near pictures carry the share: found on the board's first leader (7 of 24 pictures named between 620 and 660 m)."""
    f = np.array(flags, float); n = len(f); suf = np.cumsum(f[::-1])[::-1] / (n - np.arange(n)); run = np.zeros(n, int); r = 0; worst = np.zeros(n, int); w = 0
    for i in range(n - 1, -1, -1):              # worst[i] = the longest run of misses at or after i
        r = 0 if f[i] > 0 else r + 1; w = max(w, r); worst[i] = w
    ok = np.nonzero((f > 0) & (suf >= LAST) & ((worst <= GAP) if GAP > 0 else True))[0]
    if not len(ok): return None, None
    h = int(ok[0]); return z[h], (z[h - 1] if h else None)


def txt(a):
    return 'never' if a[0] is None else f'{a[0]:.0f}' + (f'-{a[1]:.0f}' if a[1] is not None else ' (first sight)')


def version(name):
    S = subset(); ride = package('ride'); src = dict([name.split('=', 1)]) if '=' in name else None; name = name.split('=')[0]; out = dict(name=name)
    lev = float(name.split('@')[1]) if '@' in name else None; name = name.split('@')[0]; get = (lambda *a: relevel(whole(*a), lev)) if lev is not None else whole
    R = from_csv(src[name], ride) if src else get(name, 'ride', len(ride['frames']))
    if R is None: return None
    segs = [(0, len(ride['frames']) - 1)] if os.environ.get('ALL') else [tuple(g['frames']) for g in S['segments'] if g['package'] == 'ride']
    out['ride_F'] = [(k,) + x for k, (a, b) in enumerate(segs) for x in false_rows(ride, R, a, b)]; out['ride_min'] = sum(b - a + 1 for a, b in segs) * .2 / 60; out['ride_W'] = [(k,) + x for k, (a, b) in enumerate(segs) for x in wrong_person(ride, R, a, b)]
    out['workers'] = {}
    for q in S['sequences']:
        if q['package'] != 'ride' or q['class'] != 'person': continue
        o = next(x for x in ride['objects'] if x['name'] == q['object']); best = []; z = []
        for a, b in q['visible']:
            for i in range(a, b + 1):
                zz = dist(ride, o, ride['frames'][i]); r = on(o, zz, R[i], 0.0); m = max(r, key=lambda x: x['confidence']) if r else None
                z.append(zz); best.append((m['confidence'], m['class'] == 'person', 'radar' in m['sources']) if m else (0.0, False, False))
        out['workers'][q['object']] = (z, best)
    F = []; Wd = []; mn = 0.0; k = 0
    for g in ([] if src else S['segments']):
        if g['split'] != 'DEV': continue
        pk = package(g['package']); Rg = get(name, g['package'], len(pk['frames']))
        if Rg is None: continue
        a, b = g['frames']; F += [(k,) + x for x in false_rows(pk, Rg, a, b)]; Wd += [(k,) + x for x in wrong_person(pk, Rg, a, b)]; mn += (b - a + 1) * .2 / 60; k += 1
    out['dev_F'], out['dev_min'], out['dev_W'] = F, mn, Wd; return out


def at(v, th):
    r = rate(v['ride_F'], v['ride_min'], th); d = rate(v['dev_F'], v['dev_min'], th) if v['dev_min'] else None; w = {}
    for n, (z, best) in v['workers'].items():
        w[n] = (lasting([c >= th and p for c, p, _ in best], z), lasting([c >= th for c, p, _ in best], z))
    return r, d, w, (wp_rate(v['ride_W'], v['ride_min'], th), wp_rate(v['dev_W'], v['dev_min'], th) if v['dev_min'] else None)


if __name__ == '__main__':
    names = sys.argv[1:] or ['v16', 'v29', 'v29_s7k', 'v29_s8r']; V = {}
    for n in names:
        v = version(n)
        if v is not None and '@' in n: v['name'] = n
        if v is None: print(f'{n}: no whole-package rows of the ride in the cache (run.py --variant {n} --whole): not run')
        else: V[v['name']] = v
    if FIX not in V: sys.exit(f'{FIX} is needed for the fixed point')
    r0 = at(V[FIX], CFG['alarm'])[0]; W = list(V[FIX]['workers'])
    print(f"fixed point: {FIX} at threshold {CFG['alarm']}: {r0[0]:.2f} false-alarm events per minute on the ride ({r0[2]} at switches, {r0[3]} outside, {r0[1]:.2f} s per minute; {V[FIX]['ride_min']:.2f} min)")
    head = f"{'version':14s} {'thr':>5s}  " + '  '.join(f"{'classified ' + w:>26s} {'detected':>16s}" for w in W) + f"  {'ride FA/min':>11s} {'s/min':>6s} {'DEV FA/min':>10s} {'s/min':>6s}  {'wrong person/min ride':>21s} {'DEV':>5s}"
    line = lambda n, th, x: f"{n:14s} {th:5.2f}  " + '  '.join(f"{txt(x[2][w][0]):>26s} {txt(x[2][w][1]):>16s}" for w in W) + f"  {x[0][0]:11.2f} {x[0][1]:6.2f} " + (f"{x[1][0]:10.2f} {x[1][1]:6.2f}" if x[1] else f"{'not run':>10s} {'':6s}") + f"  {x[3][0]:21.2f} " + (f"{x[3][1]:5.2f}" if x[3][1] is not None else 'not run')
    print('\n== at the SAME false-alarm rate (lowest threshold from which on ride events and seconds per minute are not above the fixed point); m, first hit - last miss'); print(head)
    for n, v in V.items():
        bad = [t for t in TH if (lambda r: (FIXBY != 'sec' and r[0] > r0[0] + 1e-9) or r[1] > r0[1] + 1e-9)(rate(v['ride_F'], v['ride_min'], t))]; th = next((t for t in TH if not bad or t > bad[-1]), None)
        print(line(n, th, at(v, th)) if th is not None else f'{n}: no threshold reaches the fixed rate')
    print(f"\n== at the harness's own threshold {CFG['alarm']}"); print(head)
    for n, v in V.items(): print(line(n, CFG['alarm'], at(v, CFG['alarm'])))
    print('\n== the whole curve (a line whenever the rate or a distance changes)')
    for n, v in V.items():
        print(head); last = None
        for th in TH:
            x = at(v, th); key = (round(x[0][0], 3), round(x[0][1], 3), str(x[2]), x[3])
            if key != last: print(line(n, th, x)); last = key
