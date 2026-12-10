"""Dump per-frame, per-object v24 cue diagnostics (stab_A, stack_fill, good_reach, noise_pi, app_llr, hp, n_blobs) of a dev run.
    V24_DEBUG_OUT=runs/dbg.json V24_STAB=1 ... PERCEPTION_DEV=1 PERCEPTION_SEG=cache:... python inject.py --solution eval/v24_debug_dump.py"""
import atexit, json, os, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v24'))
from perception import Perception as Base  # noqa: E402


class Perception(Base):
    def __init__(self):
        super().__init__()
        atexit.register(self.dump)

    def dump(self):
        keep = ('stab_A', 'stab_n', 'stack_fill', 'stack_blob', 'good_reach', 'noise_pi', 'app_llr', 'hp', 'n_blobs', 'w24', 'person', 'thing')
        out = []
        for d in self.debug:
            for o in d['objects']:
                c = o.get('cues') or {}
                out.append(dict(index=d['index'], odo=d['odo'], s_obj=o['s_obj'], id=o['id'], range=o['range'], p=o['p'], **{k: c.get(k) for k in keep}))
        json.dump(out, open(os.environ['V24_DEBUG_OUT'], 'w'))
