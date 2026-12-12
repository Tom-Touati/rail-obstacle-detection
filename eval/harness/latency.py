"""Step 4: milliseconds per picture and stage with the real network, one process, on a quiet machine.   python latency.py --variant v29 --machine t4 --pictures 150
Plays the ride (real JPEGs decoded, all radar and INS) from --first on; the first 10 pictures warm the machine up and are not counted. -> latency.json"""
import argparse, sys

import numpy as np

import run as R
from run import *

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--variant', required=True); ap.add_argument('--machine', required=True); ap.add_argument('--pictures', type=int, default=150); ap.add_argument('--first', type=int, default=560); ap.add_argument('--skip', type=int, default=10); ap.add_argument('--package', default='ride'); ap.add_argument('--masks', action='store_true', help='stored masks: everything but the network'); a = ap.parse_args()
    from variants.base import read  # noqa: F401
    V = __import__(f'variants.{a.variant}', fromlist=['Variant']).Variant()
    if V.masks == 'own': V.masks = None            # step 9: 'own' = the stored masks of the solution's own whole-frame pass: timed live with the solution's segmenter
    if not a.masks: V.stages = dict(V.stages, segmenter=['camera.M2FSegmenter.__call__'])
    own = V.masks and not a.masks                  # the variant brings its own image model: time it in place of the solution's
    V.load('none' if (a.masks or own) else 'm2f'); V.needs_image = True; R.VAR = V
    if own:
        import segmenters as SG
        g = pkg(a.package).get('geometry', {}); S = SG.Seg(**SG.CFGS[V.masks], v_h=g.get('V_H', 355.3), u_vp=g.get('U_VP', 670.3)); start = V.start

        def start2(pk):
            start(pk); V.p.seg = lambda f: timed(f)
        def timed(f):
            t = time.perf_counter(); r = S(f); V.ms['segmenter'] = V.ms.get('segmenter', 0.0) + 1e3 * (time.perf_counter() - t); f['labels'], f['rail'] = r; return r      # steps that read the mask after the picture see the live one
        V.start = start2; V.masks = None
    x = play(a.package, a.first, a.pictures, 0)[a.skip:]
    T = {}
    for _, ms in x:
        for k, v in ms.items(): T.setdefault(k, []).append(v)
    q = lambda v, p: round(sorted(v)[min(len(v) - 1, int(p * len(v)))], 1); p = HERE + '/latency.json'; J = load(p) if os.path.exists(p) else {}
    T.pop('read'); np.save(f'/tmp/lat_{a.variant}.npy', np.array([[ms.get('naming', 0), ms['total']] for _, ms in x]))
    J.setdefault(a.variant, {})[a.machine] = dict(pictures=len(x), median={k: q(v, .5) for k, v in T.items()}, p95={k: q(v, .95) for k, v in T.items()}, over_budget=round(sum(v > CFG['budget_ms'] for v in T['total']) / len(x), 3)); save(p, J, indent=1); print(a.variant, a.machine, J[a.variant][a.machine])
