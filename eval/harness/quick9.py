"""Step 9: quick evaluator for ideas, on the headline metric only.   HARNESS_SET=real python quick9.py VARIANT... [NAME=ride.csv ...]   (QJOBS processes, default 4)
Plays the RIDE only (778 pictures; its two workers, three switch echoes and the tripod are all there), every picture in order: the pipeline is
causal with memory (tracks, forgetting sums), so pictures cannot be skipped without changing what it says. It is quick because nothing is
computed twice:
  masks        the stored masks (whole-frame pass 'own', band pass 'band')
  far crop     the second look's network output per crop, kept by the crop's content (QUICK_CACHE/crop/<md5>.npy)
  CLIP         the image embedding per crop, kept by content (QUICK_CACHE/clip/<md5>.npy)
A variant that only changes rules or fusion then runs on one CPU core in about a minute; a crop nobody has seen yet is computed with the
network (GPU if there is one, CPU otherwise) and kept. Rows go to the usual cache (data/cache/rows/<version>/ride/0_<n>_w0.json), so
ride_person_metric.py, step9_table.py and ride_person_picture.py read them; if rows of the same version exist already (a full run), the
quick rows are compared with them picture by picture and the number of identical pictures is printed (the check of the quick evaluator);
QSAVE=1 overwrites them instead (for a switch that is read from the environment and is not part of the version).
Output per variant (ride_person_metric.board): the workers' lasting classification distance (first hit, m) at thresholds matched on the ride's
false-alarm SECONDS per minute at 0.5 x, 1 x and 2 x the fixed version's figure; the same matched on wrong-'person' seconds per minute
(ride, + DEV if the DEV rows exist); false-alarm events and seconds per minute and wrong 'person' events at the harness threshold; alarm
rows on nothing at switches by track id (the switch echoes); seconds it took. DEV / HELD are not run here."""
import hashlib, json, os, subprocess, sys, time
from multiprocessing.pool import ThreadPool

import numpy as np

from common import *

QC = os.environ.get('QUICK_CACHE', os.path.join(CACHE, 'quick9'))


def cached(kind, fn_batch, keyer=lambda x: x.tobytes()):
    """fn_batch(list) -> list of arrays; wrapped so that each item is looked up by content first"""
    stat = dict(hit=0, miss=0)

    def f(items):
        keys = [hashlib.md5(keyer(np.ascontiguousarray(x))).hexdigest() for x in items]; paths = [os.path.join(QC, kind, k[:2], k + '.npy') for k in keys]; out = [np.load(p) if os.path.exists(p) else None for p in paths]
        todo = [i for i, o in enumerate(out) if o is None]; stat['hit'] += len(items) - len(todo); stat['miss'] += len(todo)
        if todo:
            for i, y in zip(todo, fn_batch([items[i] for i in todo])):
                y = np.asarray(y); os.makedirs(os.path.dirname(paths[i]), exist_ok=True); t = paths[i] + f'.{os.getpid()}.tmp.npy'; np.save(t, y.astype(np.float16)); os.replace(t, paths[i]); out[i] = y
        return [np.asarray(o, np.float32) for o in out]
    f.stat = stat; return f


def one(name):
    import run as R
    t0 = time.time(); R.init(name); V = R.VAR
    try: import crop25                                                                      # the solution folder is on the path after init (v16 has no far crop)
    except ImportError: crop25 = None
    C = getattr(crop25, 'CropNet', None); net = []

    class Net:                                                                              # the far crop's network, built only when a crop is new
        def __init__(self, seg): self.seg = seg; self.f = cached('crop', lambda xs: (net or net.append(C(self.seg)) or net)[0](xs))
        def __call__(self, crops): return np.stack(self.f(list(crops))) if len(crops) else np.zeros((0, crop25.N, crop25.N), np.float32)
    if crop25 is not None: crop25.CropNet = Net
    N = getattr(V, 'namer', None)
    if N is not None: enc = N.encode; ce = cached('clip', lambda xs: list(enc(xs))); N.encode = lambda crops: np.stack(ce(list(crops))) if len(crops) else np.zeros((0, N.T.shape[1]), np.float32)
    n = len(R.pkg('ride')['frames']); x = R.play('ride', 0, n, 0); p = os.path.join(CACHE, 'rows', V.version(), 'ride', f'0_{n}_w0.json'); same = None
    if os.path.exists(p) and not os.environ.get('QSAVE'): old = load(p); same = sum(json.dumps(a[0], sort_keys=True) == json.dumps(b[0], sort_keys=True) for a, b in zip(old, x))
    else: save(p, x)
    st = {k: f.stat for k, f in (('crop', getattr(getattr(V.p, 'far', None), 'net', None) and V.p.far.net.f), ('clip', N is not None and ce)) if f}
    print(json.dumps(dict(variant=name, seconds=round(time.time() - t0, 1), identical=same, pictures=n, cache=st)), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '--one': one(sys.argv[2]); sys.exit()
    import ride_person_metric as M
    names = sys.argv[1:]; n_ride = len(package('ride')['frames']); info = {}
    run = [n for n in names if '=' not in n and '@' not in n and (os.environ.get('QFORCE') or M.whole(n, 'ride', n_ride) is None)]      # rows that exist are read, not played again (QFORCE=1 plays and compares)

    def go(n):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--one', n], capture_output=True, text=True); l = [x for x in r.stdout.splitlines() if x.startswith('{')]
        info[n] = json.loads(l[-1]) if l else dict(error=(r.stderr.strip().splitlines() or ['?'])[-1][:200])
    with ThreadPool(int(os.environ.get('QJOBS', '4'))) as tp: tp.map(go, run)
    V = {}
    for n in dict.fromkeys([M.FIX] + names):
        v = M.version(n)
        if v is not None: V[n.split('=')[0]] = v
    B0 = M.board(V[M.FIX], V[M.FIX]); r0 = M.at(V[M.FIX], CFG['alarm'])[0]; d = lambda x, w: M.txt(x[2][w][0]).split('-')[0] if x else '-'
    print(f"fixed point: {M.FIX} at {CFG['alarm']}: {B0['s0']:.2f} false-alarm s per minute on the ride ({r0[0]:.2f} events); wrong 'person' {B0['w0']:.2f} s per minute (ride{' + DEV' if V[M.FIX].get('dev_min') else ' only'})")
    print("| version | near classified at 0.5x / 1x / 2x the fixed FA s/min (thr) | far classified at 0.5x / 1x / 2x | FA ev/min at the 1x thr | matched on wrong 'person' s/min: thr, near, far | FA ev, s /min at 0.30 | wrong person ev/min at 0.30 | switch-echo alarm rows at 0.30 (id: pictures) | s | check |"); print('|---|---|---|---|---|---|---|---|---|---|')
    for n in names:
        k = n.split('=')[0]; v = V.get(k); i = info.get(n, {})
        if v is None: print(f"| {k} | not run: {i.get('error', '')} |"); continue
        b = M.board(v, V[M.FIX]); a = M.at(v, CFG['alarm']); ech = {}; one_x = b['pts'][1]
        for seg, pic, kind, rid, c in v['ride_F']:
            if kind == 'switch' and c >= CFG['alarm']: ech[rid] = ech.get(rid, 0) + 1
        chk = '' if i.get('identical') is None else f"{i['identical']}/{i['pictures']} identical to the full run"; ths = ' / '.join('-' if t is None else f'{t:.2f}' for _, t, _ in b['pts'])
        print(f"| {k} | {' / '.join(d(x, 'person_near') for _, _, x in b['pts'])} ({ths}) | {' / '.join(d(x, 'person_far') for _, _, x in b['pts'])} | {one_x[2][0][0] if one_x[2] else float('nan'):.2f} | {b['wp'][0]}, {d(b['wp'][1], 'person_near')}, {d(b['wp'][1], 'person_far')} | {a[0][0]:.2f}, {a[0][1]:.2f} | {a[3][0]:.2f} | {', '.join(f'{r}: {c}' for r, c in sorted(ech.items())) or 'none'} | {i.get('seconds', '')} | {chk} |")
    for n, i in info.items():
        if 'error' in i: print(n, 'ERROR', i['error'])
        elif i.get('cache'): print(n, 'cache', i['cache'])
