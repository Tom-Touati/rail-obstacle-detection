"""N1: run a solution folder over a package in one process (same event order as inject.py) and keep, per frame and
radar object, which image blobs it was given and which blobs were on offer. Development only (cached segmentation).
    python eval/n1/dbg.py <solution_dir> <package_dir> <out.json> [seg_dir]"""
import json, os, sys
import numpy as np


def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items() if k != 'track'}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return round(float(o), 4)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.bool_): return bool(o)
    return o


def run(sol, pkg, seg=None):
    os.environ.update(PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + (seg or os.path.join(pkg, 'seg')))
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    sys.path.insert(0, root); sys.path.insert(0, sol)
    import inject
    from perception import Perception
    import camera
    p = Perception(); rec = []; now = []
    orig_c, orig_f = camera.FrameView.cues, camera.FrameView.__init__

    def cues(self, Z, assigned=None, **kw):
        c = orig_c(self, Z, assigned, **kw)
        now.append(dict(Z=Z, blobs=[{k: v for k, v in b.items() if k != 'mask'} for b in (assigned or [])], occ=self.occluded(Z)))
        return c

    def init(self, *a, **k):
        orig_f(self, *a, **k); views[:] = [self]
    views = []
    camera.FrameView.cues, camera.FrameView.__init__ = cues, init
    for t, _, _, kind, msg in inject.load_events(pkg):
        if kind == 'ins': p.on_ins(msg)
        elif kind == 'radar': p.on_radar(msg)
        else:
            now.clear()
            rows = p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=None))
            d = p.debug[-1] if p.debug else {}
            rec.append(dict(index=msg['index'], time_ms=msg['time_ms'], odo=d.get('odo'), v_h=d.get('v_h'), rows=rows, objects=d.get('objects', []),
                            cue_calls=list(now), comps=[dict(c) for c in views[0]._components()] if views else []))
    return clean(rec)


if __name__ == '__main__':
    r = run(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[4] if len(sys.argv) > 4 else None)
    json.dump(r, open(sys.argv[3], 'w', encoding='utf-8'))
    print(sys.argv[3], len(r), 'frames')
