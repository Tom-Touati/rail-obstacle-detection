"""Sensitivity of our own metrics to hand-set parameters (audit M8; strategy: +-20 % check).
Each variant runs the full ride with the dev segmentation cache and is scored by eval/own_eval.py.
    python eval/sensitivity.py [--tag sens]
Writes eval/out/<tag>.md with one row per variant."""
import argparse, json, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution'))
VARIANTS = [('baseline', {})]
for k, base in [('PRIOR_LOGODDS', -2.0), ('RADAR_LLR_CAP', 1.0), ('RADAR_LLR_PER_MEAS', 0.35), ('CAM_FORGET', 0.97),
                ('CORRIDOR_HALF_M', 1.6), ('HORIZON_SD_PX', 3.7), ('REPORT_MIN_P', 0.15)]:
    for f in (0.8, 1.2):
        v = base * f
        if k == 'CAM_FORGET':
            v = 1 - (1 - base) * f          # vary the memory length, not the factor itself
        VARIANTS.append((f'{k} x{f:g}', {k: round(v, 4)}))
VARIANTS += [('kappa x0.17 (0.025; data value 0.013, audit KA1)', {'KAPPA_SCALE': 0.17}), ('kappa x0.5', {'KAPPA_SCALE': 0.5}), ('kappa x2', {'KAPPA_SCALE': 2.0}),
             ('RADAR_FLOOR_P 0 (camera may veto)', {'RADAR_FLOOR_P': 0.0}), ('no pitch horizon', {'USE_PITCH_ROW': False}),
             ('STALE_DROP_S 10', {'STALE_DROP_S': 10.0}), ('STALE_DROP_S 30', {'STALE_DROP_S': 30.0}),
             ('CONFIRM_N 2', {'CONFIRM_N': 2}), ('CONFIRM_N 4', {'CONFIRM_N': 4})]

def summarize(s):
    o = s['objects']; fa0 = s['false_alarms']['conf>=0']; fa5 = s['false_alarms']['conf>=0.5']
    def g(name, mode, key, thr='conf>=0'):
        return o[name][thr][mode].get(key)
    cov = lambda name, b, thr='conf>=0': o[name][thr]['any_class']['coverage_by_band'][b]['share']
    return [g('person_near', 'any_class', 'first_detection_range_m'), g('person_far', 'any_class', 'first_detection_range_m'),
            g('person_near', 'as_person', 'first_detection_range_m'), g('person_far', 'as_person', 'first_detection_range_m'),
            cov('person_near', '400-700'), cov('person_far', '400-700'),
            o['person_far']['conf>=0']['any_class'].get('continuity', {}).get('share'),
            fa0['frames_with_false_alarm'], s['false_alarms']['conf>=0.3']['frames_with_false_alarm'], fa5['person_rows_not_on_person'],
            s.get('confidence_auc_hazard_vs_other', {}).get('auc')]

def main():
    import shutil, hashlib, glob
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', default='sens'); a = ap.parse_args()
    snap = os.path.join(PKG, 'runs', f'{a.tag}_snapshot')          # audit M22: every variant runs the same frozen code
    shutil.rmtree(snap, ignore_errors=True); shutil.copytree(os.path.join(PKG, 'solution'), os.path.join(snap, 'solution'))
    h = hashlib.sha256(b''.join(open(f, 'rb').read() for f in sorted(glob.glob(os.path.join(snap, 'solution', '*'))) if os.path.isfile(f))).hexdigest()[:16]
    head = ['variant', 'near first m', 'far first m', 'near first as person m', 'far first as person m', 'near cov 400-700',
            'far cov 400-700', 'far continuity', 'FA frames', 'FA frames conf>=0.3', 'person rows not on person (>=0.5)', 'conf AUC']
    L = ['# Sensitivity of own metrics (in-sample: same ride; a robustness check, not validation)', '',
         f'Frozen solution snapshot hash {h} ({snap}). Metrics at conf >= 0 unless noted; FA frames = frames with a row on a non-hazard or on nothing.', '',
         '| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for name, ov in VARIANTS:
        env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(PKG, 'tools', 'rails', 'seg_m2f'),
                   PERCEPTION_OVERRIDE=json.dumps(ov))
        out = os.path.join(PKG, 'runs', f'{a.tag}.csv')
        subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(snap, 'solution', 'perception.py'),
                        '--out', out], env=env, check=True, capture_output=True)
        subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), out, '--tag', a.tag], check=True, capture_output=True)
        s = json.load(open(os.path.join(PKG, 'eval', 'out', a.tag, 'summary.json')))
        L.append('| ' + ' | '.join([name] + [str(x) for x in summarize(s)]) + ' |')
        print(L[-1], flush=True)
    open(os.path.join(PKG, 'eval', 'out', f'{a.tag}.md'), 'w').write('\n'.join(L) + '\n')

if __name__ == '__main__':
    main()
