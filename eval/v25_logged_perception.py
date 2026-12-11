"""Logging wrapper: the unchanged solution_v25 plus a cache of every far crop. Use: copy solution_v25 to a new folder, rename its perception.py to
perception25.py and put this file there as perception.py. V25_CACHE_DIR = output folder; one <package>.npz per run:
  time_ms, track, z_cam, foot_u, foot_v (expected foot point, full-image px), score, n, term (log-odds after the exclusive assignment), peak_u, peak_v, misfit,
  map [crop, 96, 96] float16 = person probability per source px, foot point at (48, 70)."""
import atexit, os, sys
import numpy as np
import crop25
import params as P
from perception25 import Perception  # noqa: F401

ROWS, _call = [], crop25.FarCrop.__call__


def logged(self, image, view, objs, odo, t_exp, persons):
    out = _call(self, image, view, objs, odo, t_exp, persons); z = {o['tid']: o['z_cam'] for o in objs}
    for tid, e in out.items():
        f, m = self.past[-1]['maps'][tid]; ROWS.append((t_exp + P.FRAME_LATENCY_MS, tid, z[tid], f[0], f[1], e['score'], e['n'], e['term'], e['u'], e['v'], e['misfit'], m.astype(np.float16)))
    return out


def save():
    if ROWS and os.environ.get('V25_CACHE_DIR'):
        pk = os.path.basename(os.path.normpath(sys.argv[sys.argv.index('--package') + 1])) if '--package' in sys.argv else 'ride'; k = ('time_ms', 'track', 'z_cam', 'foot_u', 'foot_v', 'score', 'n', 'term', 'peak_u', 'peak_v', 'misfit', 'map')
        os.makedirs(os.environ['V25_CACHE_DIR'], exist_ok=True); np.savez_compressed(os.path.join(os.environ['V25_CACHE_DIR'], pk + '.npz'), **{a: np.array([r[i] for r in ROWS]) for i, a in enumerate(k)})


crop25.FarCrop.__call__ = logged
atexit.register(save)
