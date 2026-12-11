"""N30: run solution_n30/slope30.py over stored masks (ride or scene A / B / G) and judge it by eval/out/n30_plan.md.
    python eval/n30_run.py <package> [scene mask folder]"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); OUT = os.path.join(HERE, 'eval', 'out', 'n23'); PKG = os.path.abspath(sys.argv[1]); SC = os.path.join(OUT, 'scen')
sys.path.insert(0, os.path.join(HERE, 'solution_n30'))
import slope30 as S30, params as P
from camera import FrameView
ZQ = [50., 60., 80., 100., 130., 170., 220., 290., 400., 550., 700.]; OFF = 0                 # the scenes are ride frames 0-449 (the first judging run wrongly used 25; code of the version unchanged)


def stem(i, pk):
    import csv
    return [os.path.splitext(os.path.basename(r['file']))[0] for r in csv.DictReader(open(os.path.join(pk, 'frames.csv')))][i]


def run(job):
    tag, seg, pk, a, e = job; z = np.load(os.path.join(OUT, 'base.npz')); B, R = z['base'], z['rot']; odo = np.maximum.accumulate(B[:, 1]); import csv
    names = [os.path.splitext(os.path.basename(r['file']))[0] for r in csv.DictReader(open(os.path.join(pk, 'frames.csv')))]; first = a if pk == PKG else 0
    s = S30.BandSlope(); H = np.full((len(B), len(ZQ)), np.nan); why = np.zeros((len(B), 6), int); rows = []
    for i in range(a, e):
        n = names[i - a + first]; fv = FrameView(np.array(Image.open(os.path.join(seg, 'labels', n + '.png'))), np.array(Image.open(os.path.join(seg, 'rail', n + '.png'))), B[i, 2])
        s.update(fv, odo[i], B[i, 8], B[i, 3], B[i, 2], dy=0.0 if i == a or not np.isfinite(R[i, 0, 1]) else R[i, 0, 1]); H[i] = [s.horizon_row(q) for q in ZQ]; why[i] = np.bincount(s.used[2], minlength=6)
        rows.append((i, s.used[0], s.used[1], s.used[2]))
    np.savez(os.path.join(OUT, f'run_n30{tag}.npz'), H=H, Z=ZQ, why=why); np.save(os.path.join(OUT, f'n30rows{tag}.npy'), np.array(rows, object), allow_pickle=True)
    return tag, why[a:e].sum(0).tolist()


if __name__ == '__main__':
    ride = os.path.join(PKG, 'tools', 'rails', 'seg_m2f'); jobs = [('', ride, PKG, 0, 778), ('_clean', ride, PKG, OFF, OFF + 450)] + [(f'_{s}', os.path.join(SC, f'scen{s}', 'seg'), os.path.join(PKG, 'eval', 'synth', f'scen{s}'), OFF, OFF + 450) for s in 'ABG']
    with Pool(4) as p:
        for t, w in p.imap_unordered(run, jobs):
            print(t or 'ride', 'rows used / covered / neighbours / widened / far off / distance', w)
    from n23_score import N, B, report, OUT as _o
    odo = np.maximum.accumulate(B[:, 1]); get = lambda t: np.load(os.path.join(OUT, f'run_n30{t}.npz'))['H']
    report('INS (v25)', B[:, 2], True); report('N30', get('')[:, :9].T, True)
    D = []
    for s in 'ABG':
        d = np.abs(get(f'_{s}') - get('_clean')); ob = json.load(open(os.path.join(PKG, 'eval', 'synth', f'scen{s}', 'truth.json'), encoding='utf-8'))['objects']; e = []
        for o in ob:
            for i in range(OFF, OFF + 450):
                Z = o['s'] - odo[i]
                if 100 <= Z <= 400: e.append(np.interp(Z, ZQ, d[i]))
        D += e; print('scene', s, 'change by pasted bodies: median %.2f, 95 %% %.2f, max %.2f rows, n %d' % (np.median(e), np.percentile(e, 95), np.max(e), len(e)))
    print('all scenes: median %.2f, 95 %% %.2f' % (np.median(D), np.percentile(D, 95)))
