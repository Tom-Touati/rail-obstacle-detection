"""Run one v27 variant on packages through inject.py (dev cache masks, far crops on the GPU or from the memo) and score it with own_eval.py.

    python eval/v27_run.py --tag v25v19 --parts v19 --seg seg --memo <dir> [--jobs 4] [--solution solution_v27] <package> ...

--seg: where the masks are, first existing one is used: a name = folder inside the package ("seg" = v16's masks), a path = <path>/<package name>.
Writes runs/v27/<tag>__<pkg>.csv, .debug.json and eval/out/v27/<tag>__<pkg>/summary.json (git-ignored copies are not made)."""
import argparse, glob, hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def meta(a, sd):
    """what a result depends on; a stored result is reused only if this is the same, and eval/v27_score.py checks it"""
    f = sorted(glob.glob(os.path.join(PKG, a.solution, '*.py')) + glob.glob(os.path.join(PKG, a.solution, '*.json')))
    h = hashlib.sha256(b''.join(open(x, 'rb').read().replace(b'\r\n', b'\n') for x in f)).hexdigest()[:16]
    return dict(solution=a.solution, parts=a.parts, masks='own' if '/v27/seg/' in sd.replace(os.sep, '/') + '/' else 'v16', code=h)


def one(a, p):
    name = os.path.basename(os.path.normpath(p)); tag = f'{a.tag}__{name}'; out = os.path.join(PKG, 'runs', 'v27', tag + '.csv')
    summ = os.path.join(PKG, 'eval', 'out', 'v27', tag, 'summary.json')
    sd = next((d for s in a.seg.split(',') for d in [os.path.join(s, name) if '/' in s else os.path.join(p, s)] if os.path.exists(os.path.join(d, '.done'))), None)
    if sd is None:
        return f'NO MASKS {tag}'
    m, mf = meta(a, sd), out[:-4] + '.meta.json'
    if os.path.exists(summ) and os.path.exists(mf) and json.load(open(mf, encoding='utf-8')) == m:
        return f'{tag} exists'
    for x in (summ, mf):
        if os.path.exists(x):
            os.remove(x)
    e = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + sd, V27_PARTS=a.parts, V27_SOLUTION=os.path.join(PKG, a.solution),
             V27_DEBUG=out[:-4] + '.debug.json', V27_MEMO=a.memo, OMP_NUM_THREADS='1', V25_CROP='1', V25_STACK='1')
    r = subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(PKG, 'eval', 'v27_wrap.py'), '--package', p, '--out', out],
                       env=e, capture_output=True, text=True)
    if r.returncode:
        return f'RUN FAIL {tag} {r.stderr[-1200:]}'
    r = subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), out, '--tag', f'v27/{tag}', '--labels', os.path.join(p, 'labels.json'),
                        '--frames-csv', os.path.join(p, 'frames.csv'), '--solution-dir', os.path.join(PKG, a.solution)], capture_output=True, text=True)
    if r.returncode:
        return f'EVAL FAIL {tag} {r.stderr[-800:]}'
    with open(mf, 'w', encoding='utf-8') as f:
        json.dump(m, f)
    return f'{tag} ok ({m})'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', required=True); ap.add_argument('--parts', required=True); ap.add_argument('--seg', default='seg')
    ap.add_argument('--memo', required=True); ap.add_argument('--jobs', type=int, default=2); ap.add_argument('--solution', default='solution_v27'); ap.add_argument('pkgs', nargs='+')
    a = ap.parse_args(); os.makedirs(os.path.join(PKG, 'runs', 'v27'), exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for m in ex.map(lambda p: one(a, os.path.abspath(p)), a.pkgs):
            print(m, flush=True)


if __name__ == '__main__':
    main()
