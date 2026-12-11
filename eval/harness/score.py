"""Step 3: the metrics of one or more variants and their rows in table.csv.   python score.py v29 v16
Distances are ranges (last miss .. first hit that lasts): nothing finer is claimed. 'm' of outside recordings = metres of OUR camera at the same pixel size."""
import csv, statistics, sys

from common import *


def eq(pk, z):
    """outside camera: the distance at which our camera shows the same size"""
    return None if z is None else round(z * 4655.0 / pk['f'], 1)


def near_real(pk, fr, r):
    """what the row is: on | misplaced (same object, wrong distance) | harmless thing beside the track | nothing"""
    best = 'nothing'
    for o in pk['objects']:
        z = dist(pk, o, fr)
        if z < -5: continue
        e = abs(row_error(o, z, r))
        if o['hazard'] and e <= TOL(z): return 'on'
        if o['hazard'] and e <= WIDE(z): best = 'misplaced'
    if any(abs(r['range_m'] - z) <= WIDE(z) for z in fr.get('people', [])): return 'on'
    return best


def false_alarms(v):
    """seconds and separate events (gaps up to 1 s are one event) of alarms with nothing there, per minute; switch = on a switch, see common.at_switch; its minutes = those with a switch in the next 400 m"""
    T = {}
    for g in v['segments']:
        pk = package(g['package']); fr = pk['frames'][g['frames'][0]:g['frames'][1] + 1]; t = T.setdefault(g['split'], dict(min=0., sw_min=0., outside=[0, 0], switch=[0, 0], misplaced=[0, 0])); last = {}
        t['min'] += len(fr) * .2 / 60
        for n, (f, (rows, _)) in enumerate(zip(fr, g['rows'])):
            t['sw_min'] += .2 / 60 * (pk.get('switch_yard', False) or any(-5 < s - f['odo'] < CFG['switch_view_m'] for s in pk['switches'])); seen = set()
            for r in rows:
                if r['confidence'] < CFG['alarm']: continue
                k = near_real(pk, f, r)
                if k == 'on': continue
                if k == 'nothing': k = 'switch' if at_switch(pk, f['odo'] + r['range_m']) else 'outside'
                seen.add((k, r['id']))
            for k in {k for k, _ in seen}: t[k][0] += .2
            for key in seen:
                if n - last.get(key, -99) > 5: t[key[0]][1] += 1
                last[key] = n
    return T


def calibration(v, split=None):
    """stated confidence against the share of rows that are on an object, from the bursts (each sequence counts its own bursts)"""
    Q = {q['id']: q for q in subset()['sequences']}; bins = [(.15, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)]; D = {b: [] for b in bins}; done = set()
    for s in v['sequences']:
        q = Q[s['id']]; pk = package(q['package'])
        if split and q['split'] not in split or q['split'] == 'ride' and not split: continue
        for i, b in s['bursts'].items():
            if (q['package'], i) in done: continue
            done.add((q['package'], i))
            for k, (rows, _) in enumerate(b):
                for r in rows: [D[c].append((r['confidence'], near_real(pk, pk['frames'][int(i) + k], r) == 'on')) for c in bins if c[0] <= r['confidence'] < c[1]]
    n = sum(map(len, D.values())); t = [dict(bin=c, n=len(x), stated=sum(a for a, _ in x) / len(x), right=sum(b for _, b in x) / len(x)) for c, x in D.items() if x]
    return dict(n=n, gap=sum(x['n'] * abs(x['stated'] - x['right']) for x in t) / max(n, 1), bins=t)


def rng(a):
    """'miss..hit' as text, nearest first"""
    m, h, vis, near = a; return f'not down to {near:.0f}' if h is None else f'from first sight ({h:.0f})' if m is None else f'{h:.0f}-{m:.0f}'


def rows_of(v):
    Q = {q['id']: q for q in subset()['sequences']}; out = []
    for s in v['sequences']:
        q = Q[s['id']]; pk = package(q['package']); d = dict(q)
        for k in ('detect', 'identify'): x = s[k]; d[k] = tuple(eq(pk, x[a]) for a in ('miss_m', 'hit_m', 'far', 'near'))
        h = [x[1] for x in s['detect']['samples'] if x[2]]; d['lost'] = [eq(pk, max(h)), eq(pk, min(h))] if h and s['detect']['hit_m'] is None else None      # found for a while, then lost again
        out.append(d)
    return out


def p95(x):
    x = sorted(x); return x[min(len(x) - 1, int(.95 * len(x)))] if x else None


def med(R, k):
    """median over sequences, as a range; a missed object counts as 0"""
    if not R: return ''
    lo = statistics.median(r[k][1] or 0 for r in R); hi = statistics.median(((r[k][0] or r[k][1]) if r[k][1] else 0) for r in R); return f'{lo:.0f}-{hi:.0f}' if hi else '0'


def by_type(full):
    for name, f in full.items():
        print(f'\n{name}: detection distance per type (m of our lens, without the ride)'); R = [r for r in f['sequences'] if r['split'] != 'ride']
        for c in dict.fromkeys(r['class'] for r in R): print(f"  {c:8s}", '; '.join(rng(r['detect']) + (' then lost' if r['lost'] else '') + {'night': ' (night)', 'dusk': ' (dusk)', 'underexposed': ' (dark)', 'fog': ' (fog)', 'rain': ' (rain)', 'glare': ' (glare)'}.get(r['light'], '') for r in R if r['class'] == c))


def main():
    L = []; full = {}
    for name in sys.argv[1:]:
        v = load(f'{DATA}/results/{name}.json'); R = rows_of(v); F = false_alarms(v); full[name] = dict(version=v['version'], warm=v['warm'], sequences=R, false_alarms=F, calibration={k: calibration(v, s) for k, s in (('tune', ('tune',)), ('heldout', ('heldout_reused', 'heldout_clean')))})
        print(f"\n== {name} ({v['version']}, {'whole packages' if v['warm'] < 0 else str(v['warm']) + ' pictures warm-up'}, {v['seconds']} s)"); print(f"{'sequence':20s} {'split':15s} {'class':8s} {'light':12s} {'zone':9s} {'seen from':>9s}  detected (m)           right class (m)")
        for r in R: print(f"{r['id']:20s} {r['split']:15s} {r['class']:8s} {r['light']:12s} {r['zone']:9s} {r['detect'][2]:9.0f}  {rng(r['detect']):22s} {rng(r['identify']) if r['class'] == 'person' or r['identify'][1] else 'class not in its words'}" + (f"   [found {r['lost'][0]:.0f} to {r['lost'][1]:.0f} m, then lost]" if r['lost'] else ''))
        N = [r for r in R if r['split'] != 'ride']
        for sp in ('all', 'tune', 'heldout_reused', 'heldout_clean'):
            S = [r for r in N if sp in ('all', r['split'])]; P = [r for r in S if r['class'] == 'person']; O = [r for r in S if r['class'] != 'person']; K = [sp] if sp != 'all' else [k for k in F if k != 'ride']
            fa = {k: (sum(F[s][k][0] for s in K if s in F), sum(F[s][k][1] for s in K if s in F)) for k in ('outside', 'switch', 'misplaced')}; mn = sum(F[s]['min'] for s in K if s in F); sw = sum(F[s]['sw_min'] for s in K if s in F); c = calibration(v, None if sp == 'all' else (sp,))
            x = dict(variant=name, version=v['version'].split('-')[1], split=sp, sequences=len(S), detected=sum(r['detect'][1] is not None for r in S), persons_detected=f"{sum(r['detect'][1] is not None for r in P)}/{len(P)}", persons_median_m=med(P, 'detect'), objects_detected=f"{sum(r['detect'][1] is not None for r in O)}/{len(O)}", objects_median_m=med(O, 'detect'), found_then_lost=sum(bool(r['lost']) for r in S), persons_warning_s_at_31kmh=round(statistics.median(r['detect'][1] or 0 for r in P) / (CFG['ride_speed_kmh'] / 3.6), 1) if P else '',
                     identified=f"{sum(r['identify'][1] is not None for r in S)}/{len(S)}", persons_identified=f"{sum(r['identify'][1] is not None for r in P)}/{len(P)}", persons_identified_median_m=med(P, 'identify'), minutes=round(mn, 2), false_alarm_s_per_min=round(fa['outside'][0] / mn, 2) if mn else '', false_alarms_per_min=round(fa['outside'][1] / mn, 2) if mn else '',
                     switch_minutes=round(sw, 2), switch_false_alarm_s_per_min=round(fa['switch'][0] / sw, 2) if sw else '', switch_false_alarms_per_min=round(fa['switch'][1] / sw, 2) if sw else '', misplaced_s_per_min=round(fa['misplaced'][0] / mn, 2) if mn else '', confidence_gap=round(c['gap'], 3), confidence_rows=c['n'])
            try: T = load(f'{HERE}/latency.json')[name]; x.update({f'{m}_{k}_p95_ms': t for m in T for k, t in T[m]['p95'].items()})
            except (OSError, KeyError): pass
            L.append(x)
        t = F.get('ride')
        if t: print(f"ride (report only): outside {t['outside'][0] / t['min']:.2f} s and {t['outside'][1] / t['min']:.2f} alarms per min ({t['min']:.1f} min); switch {t['switch'][0] / max(t['sw_min'], .01):.2f} s, {t['switch'][1] / max(t['sw_min'], .01):.2f} alarms per min ({t['sw_min']:.1f} min); misplaced {t['misplaced'][0]:.1f} s")
        for k, c in full[name]['calibration'].items(): print(f"confidence, {k}: gap {c['gap']:.2f} over {c['n']} rows;", '; '.join(f"{100 * b['stated']:.0f} % said, {100 * b['right']:.0f} % right (n {b['n']})" for b in c['bins']))
    by_type(full)
    keys = list(dict.fromkeys(k for x in L for k in x)); old = []
    if os.path.exists(HERE + '/table.csv'):
        with open(HERE + '/table.csv', encoding='utf-8', newline='') as f: old = [r for r in csv.DictReader(f) if r['variant'] not in sys.argv[1:]]
    keys += [k for r in old for k in r if k not in keys]; keys = list(dict.fromkeys(keys))
    with open(HERE + '/table.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, keys, lineterminator='\n'); w.writeheader(); [w.writerow(r) for r in old + L]
    for x in L: print({k: a for k, a in x.items() if 'p95' not in k})
    for name in full: save(f'{HERE}/out/{name}_scores.json', full[name], indent=0)


if __name__ == '__main__':
    main()
