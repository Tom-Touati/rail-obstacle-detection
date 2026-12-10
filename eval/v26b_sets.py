"""Builds eval/labels/v26_partB_sets.json: RailGoerl24 persons on our own track (data-set boxes + the straight anchored line; no detector output is used). Run once, before the freeze."""
import collections
from v26b_common import *
import railaxis as A
t = json.load(open(MAIN + '/eval/external/railgoerl24/truth.json')); lab = json.load(open(PKG + '/eval/labels/turnout_HR.json'))['labels']
S = json.load(open(PKG + '/eval/labels/turnout_iter_sets.json')); eye = json.load(open(PKG + '/eval/labels/turnout_iter_eye.json'))['labels']
by = collections.defaultdict(list)
for e in t:
    by[e['scenario']].append(e)
out = dict(anchor={}, persons=[], clear=[])
scn = {g: sorted({e['scenario'] for e in S['sets'][g]['RG']}) for g in ('DEV', 'CHECK')}
for g in scn:
    for s in scn[g] + (['Random_Fahrt', 'Random_Fahrt mit Zug_Umpositionierung'] if g == 'DEV' else []):
        rg_geom(s)
        rails = [gray(f"{RGS}/rail/{e['stem']}.png") >= 128 for e in lab if e['scenario'] == s and e['label'] in 'SP']
        x0, th, mad, n = A.calibrate_anchor(rails, v_h=P.V_H) if rails else (0, 0, 9, 0)
        out['anchor'][s] = dict(x0=x0, th=th, mad=mad, rows=n)
        if s.startswith('Random_F'):
            continue
        c = []
        for e in by[s]:
            for b in e['boxes']:
                x0_, y0, x1, y1 = b['box']; d = y1 - P.V_H
                if b['cls'] != 'person' or b['truncated'] or d < 10:
                    continue
                Z = P.F_FOOT / d; lat = ((x0_ + x1) / 2 - P.U_VP) * Z / P.F_PX - x0 - th * Z
                if 6 <= Z <= 52 and abs(lat) <= 0.6:
                    c.append(e['stem']); break
        out['persons'] += [dict(set=g, scenario=s, stem=c[int(k)]) for k in sorted(set(np.round(np.linspace(0, len(c) - 1, min(4, len(c)))).astype(int)))] if c else []
for g in ('DEV', 'CHECK'):
    out['clear'] += [dict(set=g, scenario=e['scenario'], stem=e['stem'], label=e['label']) for e in S['sets'][g]['RG']]
out['clear'] += [dict(set=e['set'], scenario=e['scenario'], stem=e['stem'], label=e['label']) for e in eye if e['label'] != 'U']
json.dump(out, open(PKG + '/eval/labels/v26_partB_sets.json', 'w'), indent=0)
print(collections.Counter((e['set']) for e in out['persons']), collections.Counter((e['set'], e['label']) for e in out['clear'])); print({k: {a: round(b, 3) for a, b in v.items()} for k, v in out['anchor'].items()})
