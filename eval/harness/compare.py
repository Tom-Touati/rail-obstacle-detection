"""Keep-or-drop sheet for one step: python compare.py BASE NEW   (HARNESS_SET=real, both scored by score.py)
Gain = the new distance range lies wholly beyond the old one (more than one search step); loss = wholly nearer. Persons that lose
confirmation within 200 m (our lens) are listed. The rule itself (DEV only) is applied by hand and written into RESULTS.md."""
import csv, sys

from common import *

a, b = sys.argv[1:3]; A, B = (load(f'{HERE}/out/{n}_{SET}_scores.json') for n in (a, b)); out = {}
for k in ('detect', 'identify'):
    for x, y in zip(A['sequences'], B['sequences']):
        (m0, h0), (m1, h1) = x[k][:2], y[k][:2]; m0, m1 = m0 or h0, m1 or h1        # ranges [hit, miss]: found from hit on, missed at miss
        if h1 and (not h0 or h1 >= m0 and h1 > h0): d = 'gain'
        elif h0 and (not h1 or m1 <= h0 and h1 < h0): d = 'loss'
        else: d = '='
        if d != '=': out.setdefault(x['split'], []).append(f"{k} {x['id']}: {h0}-{m0} -> {h1}-{m1} {d}")
        if k == 'detect' and x['class'] == 'person' and h0 and (not h1 or h1 < min(200, h0) - 5): out.setdefault('PERSON LOST', []).append(f"{x['id']} {h0} -> {h1}")
for s, L in out.items(): print(s, *L, sep='\n  ')
S = {(c['id']): c for c in A.get('static', [])}
print('standing (found share):', ', '.join(f"{c['id']}[{c['split'][0]}] {S[c['id']]['found']}->{c['found']}" for c in B.get('static', []) if c['found'] != S[c['id']]['found']) or 'no change')
T = {(r['variant'], r['split']): r for r in csv.DictReader(open(f'{HERE}/table_{SET}.csv', encoding='utf-8'))}
for sp in ('DEV', 'HELD', 'RIDE'):
    r0, r1 = T.get((a, sp)), T.get((b, sp))
    if r0 and r1: print(sp, *(f"{k}: {r0[k]} -> {r1[k]}" for k in ('persons_detected', 'persons_median_m', 'objects_detected', 'identified', 'false_alarms_per_min', 'false_alarm_s_per_min', 'switch_false_alarms_per_min', 'switch_false_alarm_s_per_min') if r0[k] != r1[k]))
