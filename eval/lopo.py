"""Leave-one-person-out check of the in-sample step (DECISIONS #18): the cue table's per-tier "blob seen" rate is
recalibrated on ONE labelled person, and the run is scored on the OTHER person.
    python eval/lopo.py   -> eval/out/lopo.md"""
import json, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def run(tag, table):
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(PKG, 'tools', 'rails', 'seg_m2f'))
    if table: env['PERCEPTION_CUE_TABLE'] = table
    out = os.path.join(PKG, 'runs', f'{tag}.csv')
    subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(PKG, 'solution', 'perception.py'), '--out', out], env=env, check=True, capture_output=True)
    subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), out, '--tag', tag], check=True, capture_output=True)
    return json.load(open(os.path.join(PKG, 'eval', 'out', tag, 'summary.json')))
def line(s, person, label):
    o = s['objects'][person]
    a0, p0, p3 = o['conf>=0']['any_class'], o['conf>=0']['as_person'], o['conf>=0.3']['any_class']
    cov = lambda d, b: f"{d['coverage_by_band'][b]['matched']}/{d['coverage_by_band'][b]['n_frames']}"
    fa = s['false_alarms']['conf>=0.3']
    return f"| {label} | {person} | {a0.get('first_detection_range_m')} | {p0.get('first_detection_range_m')} | {p3.get('first_detection_range_m')} | {cov(a0, '200-400')} | {cov(p3, '200-400')} | {cov(p3, '400-700')} | {fa['frames_with_false_alarm']} |"
def main():
    L = ['# Leave-one-person-out', '', 'Cue table recalibrated on one person, scored on the other (conf >= 0.3 unless noted).', '',
         '| table calibrated on | scored person | first det. m (any) | first as person m | first conf>=0.3 m | cov 200-400 (any) | cov 200-400 (>=0.3) | cov 400-700 (>=0.3) | FA frames >=0.3 |', '|---|---|---|---|---|---|---|---|---|']
    base = run('lopo_both', None)
    for who, other in (('near', 'person_far'), ('far', 'person_near')):
        tab = os.path.join(PKG, 'runs', f'cue_llr_{who}.json')
        subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'fit_cue_llr.py'), '--calibrate-on', who, '--out', tab], check=True, capture_output=True)
        s = run(f'lopo_{who}', tab)
        L.append(line(base, other, 'both (submitted)'))
        L.append(line(s, other, f'{who} person only'))
    open(os.path.join(PKG, 'eval', 'out', 'lopo.md'), 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
if __name__ == '__main__':
    main()
