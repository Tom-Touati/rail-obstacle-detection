"""TD1-TD3, SY1-SY4, F1 of eval/out/turnout_prereg.md from eval/out/turnout_detect.json and turnout_synth.json -> json list for eval/turnout_score.py.
    python eval/turnout_extra.py [--detect eval/out/turnout_detect.json] [--synth eval/out/turnout_synth.json] [--out eval/out/turnout_extra.json]"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from turnout_study import metrics
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--detect', default=os.path.join(PKG, 'eval/out/turnout_detect.json')); ap.add_argument('--synth', default=os.path.join(PKG, 'eval/out/turnout_synth.json'))
ap.add_argument('--out', default=os.path.join(PKG, 'eval/out/turnout_extra.json'))
a = ap.parse_args()
d = json.load(open(a.detect)); s = json.load(open(a.synth))
pooled = [r for k in ('HR', 'HO') for r in d[k] if r['label'] in ('T', 'P', 'S')]
m = metrics(pooled)
f = lambda x: 'n/a' if x is None else f'{x:.2f}'
E = [dict(id='TD1', text='turnout recall on T frames (HR+HO, n=%d) >= 0.5' % m['nT'], value=f(m['recall']), **{'pass': (m['recall'] or 0) >= 0.5}),
     dict(id='TD2', text='precision of flagged frames (HR+HO, %d flagged) >= 0.8' % m['flagged'], value=f(m['precision']), **{'pass': (m['precision'] or 0) >= 0.8}),
     dict(id='TD3', text='P / S frames flagged (HR+HO, n=%d / %d) both <= 0.05' % (m['nP'], m['nS']), value=f'{f(m["fpP"])} / {f(m["fpS"])}', **{'pass': (m['fpP'] or 0) <= 0.05 and (m['fpS'] or 0) <= 0.05})]
sy1 = np.mean([r['branch_outside_own'] for r in s if 'branch_outside_own' in r]); sy1b = np.mean([r['own_retained'] for r in s if 'own_retained' in r])
E.append(dict(id='SY1', text='branch px outside the own overlap / own band retained (means) >= 0.9 both', value=f'{sy1:.3f} / {sy1b:.3f}', **{'pass': sy1 >= 0.9 and sy1b >= 0.9}))
sh = lambda k: np.mean([r[k] for r in s if k in r]) if any(k in r for r in s) else float('nan')
a16, a23 = sh('a_v16'), sh('a_v23')
E.append(dict(id='SY2', text='person on own track inside the zone found: v23 >= v16 and >= 0.9', ref=f'{a16:.3f}', value=f'{a23:.3f}', **{'pass': a23 >= a16 and a23 >= 0.9}))
b16, b23, c16, c23 = sh('b_v16'), sh('b_v23'), sh('c_v16'), sh('c_v23')
E.append(dict(id='SY3', text='persons on the branch / beside counted as on-track (false): v23 <= v16', ref=f'{b16:.3f} / {c16:.3f}', value=f'{b23:.3f} / {c23:.3f}', **{'pass': b23 <= b16 and c23 <= c16}))
rec = np.mean([r['zone_hit'] for r in s]); fz = np.mean([r['false_zones_unmodified'] > 0 for r in s])
E.append(dict(id='SY4', text='zone recall on synthetic turnouts >= 0.8 and false zones on unmodified frames <= 0.05', value=f'{rec:.2f} / {fz:.3f}', **{'pass': rec >= 0.8 and fz <= 0.05}))
hv = d['HV']; fb = sum(not r['own_ok'] for r in hv) / len(hv)
E.append(dict(id='F1', text='fallback frames (no own-track model) <= 2 % (ride)', value=f'{100 * fb:.1f} %', **{'pass': fb <= 0.02}))
E = [dict(e, **{'pass': bool(e['pass'])}) for e in E]
json.dump(E, open(a.out, 'w'), indent=1)
for e in E:
    print(e['id'], e['value'], e['pass'])
