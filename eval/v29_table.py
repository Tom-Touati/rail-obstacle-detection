"""v29 against v16 over the 83-package suite: hazards alarmed, false-alarm seconds, persons, and what the new blob rows are, per stress type.
    python eval/v29_table.py V16_REPO(f16 results) OUT.json     env V26_DATA = data root"""
import collections, csv, glob, json, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, PKG + '/solution_v26')
from suite_table import per_label, REAL
from tracking import Ego
ref, out = sys.argv[1:3]; V = os.environ.get('V26_DATA', os.path.expanduser('~/v23')) + '/pk'; J = lambda p: json.load(open(p, encoding='utf-8'))
pk = [V + '/ride'] + sorted(glob.glob(V + '/synth/scen*')) + sorted(glob.glob(V + '/stress/*')); GATE = lambda z: max(5.0, .03 * z); WIDE = lambda z: max(15.0, .10 * z); R = {}; BAD = []
for p in pk:
    n = os.path.basename(p); a, b = J(f'{ref}/eval/out/suite/f16__{n}/summary.json'), J(f'{PKG}/eval/out/suite/v29__{n}/summary.json'); real = REAL if not n.startswith('ride') else set()
    L = {t: {k: per_label(o) for k, o in d['objects'].items() if o.get('hazard') and per_label(o)['near'] and k not in real} for t, d in (('v16', a), ('v29', b))}; fa = {t: d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm') or 0.0 for t, d in (('v16', a), ('v29', b))}
    ra, rb = list(csv.DictReader(open(f'{ref}/runs/suite/f16__{n}.csv'))), list(csv.DictReader(open(f'{PKG}/runs/suite/v29__{n}.csv'))); base = [x for x in rb if x['object_id'][0] != 'b']
    ego = Ego()
    for x in csv.DictReader(open(p + '/ins.csv')): ego.add(x)
    ob = [(o['s_label_m'], o['name']) for o in J(p + '/labels.json')['objects'] if o.get('hazard')]; by = collections.defaultdict(list); ix = {int(f['time_ms']): int(f['index']) for f in csv.DictReader(open(p + '/frames.csv'))}
    for x in rb: by[int(x['time_ms'])].append(x)
    sec = collections.Counter(); tracks = {}
    for t, rows in by.items():
        o = ego.odo_at(t); kinds = set()
        for x in rows:
            if x['object_id'][0] != 'b': continue
            z = float(x['range_m']); d, s, nm = min((abs(s - o - z), s, nm) for s, nm in ob); plane = min(abs(s - o - z / 1.0399) for s, _ in ob) <= GATE(z)
            k = 'right' if d <= GATE(z) else ('misplaced' if d <= WIDE(z) else 'nothing there'); dup = any(y['object_id'][0] != 'b' and float(y['confidence']) >= .3 and abs(s - o - float(y['range_m'])) <= GATE(s - o) for y in rows) and d <= WIDE(z)
            kinds.add(k); kinds |= {'second row'} if dup else set(); kinds |= {'misplaced only by the 4 % plane'} if k == 'misplaced' and plane else set()
            tr = tracks.setdefault(x['object_id'], dict(pkg=n, id=x['object_id'], rows=0, first=ix[t], z0=z, near=nm, off=[], kinds=collections.Counter())); tr['rows'] += 1; tr['off'].append(round(z - (s - o), 1)); tr['kinds'][k + ('+second' if dup else '')] += 1; tr['last'] = ix[t]
        for k in kinds: sec[k] += .2
    R[n] = dict(alarmed={t: sorted(k for k, v in L[t].items() if v['alarm'] is not None) for t in L}, n=len(L['v16']), alarm={t: {k: v['alarm'] for k, v in L[t].items()} for t in L}, person={t: {k: v['person'] for k, v in L[t].items() if v['cls'] == 'person'} for t in L}, cls={k: v['cls'] for k, v in L['v16'].items()},
                fa=fa, wrong={t: d['false_alarms']['conf>=0']['person_rows_not_on_person'] for t, d in (('v16', a), ('v29', b))}, same=ra == base, sec=dict(sec), minutes=b['minutes'])
    for tr in tracks.values(): tr['off'] = [min(tr['off']), float(np.median(tr['off'])), max(tr['off'])]; tr['kinds'] = dict(tr['kinds']); BAD.append(tr)
json.dump(dict(packages=R, tracks=BAD), open(out, 'w'), indent=0)
S = lambda t, f=lambda n: True: (sum(len(r['alarmed'][t]) for n, r in R.items() if f(n)), sum(r['fa'][t] for n, r in R.items() if f(n)))
print('packages', len(R), '; rows of v16 unchanged in', sum(r['same'] for r in R.values()), [n for n, r in R.items() if not r['same']][:9]); N = sum(r['n'] for r in R.values())
print(f"hazards alarmed of {N}: v16 {S('v16')[0]}, v29 {S('v29')[0]}; false alarm s: v16 {S('v16')[1]:.1f}, v29 {S('v29')[1]:.1f} ({100 * (S('v29')[1] / S('v16')[1] - 1):+.1f} %)")
late = [(n, k, v, r['alarm']['v29'][k]) for n, r in R.items() for k, v in r['alarm']['v16'].items() if r['cls'][k] == 'person' and v is not None and (r['alarm']['v29'][k] or 0) < v - .01]; print('persons alarmed later than v16:', late)
lost = [(n, k) for n, r in R.items() for k in r['alarmed']['v16'] if k not in r['alarmed']['v29']]; print('hazards lost:', lost)
print('wrong person rows: v16', sum(r['wrong']['v16'] for r in R.values()), 'v29', sum(r['wrong']['v29'] for r in R.values()), '; ride', R['ride']['wrong'], 'ride false alarm s', R['ride']['fa'])
print('\nnew hazards alarmed:'); [print('  ', n, [(k, round(r['alarm']['v29'][k])) for k in r['alarmed']['v29'] if k not in r['alarmed']['v16']]) for n, r in R.items() if set(r['alarmed']['v29']) - set(r['alarmed']['v16'])]
ty = lambda n: n.split('__')[1] if '__' in n else 'clean'
print(f"\n{'type':10s} {'pkgs':>4s} {'hazards':>7s} {'v16':>4s} {'v29':>4s} | {'fa v16':>7s} {'fa v29':>7s} | blob rows, s: right, misplaced (of it only the 4 % plane), nothing there, second row")
for t in ['clean'] + sorted({ty(n) for n in R} - {'clean'}):
    f = lambda n, t=t: ty(n) == t; q = collections.Counter()
    for n, r in R.items():
        if f(n): q.update(r['sec'])
    print(f"{t:10s} {sum(map(f, R)):4d} {sum(r['n'] for n, r in R.items() if f(n)):7d} {S('v16', f)[0]:4d} {S('v29', f)[0]:4d} | {S('v16', f)[1]:7.1f} {S('v29', f)[1]:7.1f} | {q['right']:6.1f} {q['misplaced']:6.1f} ({q['misplaced only by the 4 % plane']:.1f}) {q['nothing there']:6.1f} {q['second row']:6.1f}")
