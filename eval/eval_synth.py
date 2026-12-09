"""End-to-end synthetic scenarios (eval/synth/scenA, scenB; see eval/inject_synth.py): run the solution through
inject.py on each package (segmentation from the re-segmented composites, the dev cache) and score it with
eval/own_eval.py against the scenario truth plus the real labelled objects.

    python eval/eval_synth.py [--tag v1]
"""
import argparse, json, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', default='synth'); ap.add_argument('--solution-dir', default=os.path.join(PKG, 'solution')); a = ap.parse_args()
    real = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
    for scen in ('scenA', 'scenB'):
        d = os.path.join(PKG, 'eval', 'synth', scen)
        truth = json.load(open(os.path.join(d, 'truth.json')))
        objs = [dict(name=o['name'], s_label_m=o['s'], **{'class': 'person'}, hazard=True) for o in truth['objects']]
        for t in truth['tracks']:
            if t.get('phantom'):
                objs.append(dict(name='phantom', s_label_m=t['s'], **{'class': 'phantom'}, hazard=False))
        objs += [dict(o) for o in real]
        lab = os.path.join(d, 'labels.json'); json.dump({'objects': objs}, open(lab, 'w', encoding='utf-8'), indent=1)
        out = os.path.join(PKG, 'runs', f'{a.tag}_{scen}.csv')
        env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(d, 'seg'))
        r = subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(a.solution_dir, 'perception.py'),
                            '--package', d, '--out', out], env=env, capture_output=True, text=True)
        print(r.stderr.strip().splitlines()[-1])
        r = subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), out, '--tag', f'{a.tag}_{scen}',
                            '--labels', lab, '--frames-csv', os.path.join(d, 'frames.csv'), '--solution-dir', a.solution_dir],
                           capture_output=True, text=True)
        print(r.stdout); print(r.stderr[-2000:])

if __name__ == '__main__':
    main()
