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
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import inject
    from perception import Perception
    import camera
    cache = os.environ.get('N1_CROPS')        # far crop maps computed on the CPU and kept on disk (key = crop pixels)
    if cache:
        import hashlib, cv2, crop25
        net0 = crop25.CropNet; camera.MODEL = os.environ['N1_MODEL']

        class Net:
            def __init__(self, seg): self.seg, self.net = seg, None

            def __call__(self, crops):
                res = [None] * len(crops); miss = []
                for j, c in enumerate(crops):
                    g = gpu.get((key[0], key[1][j]))       # v25's own GPU map of this track and frame
                    if g is not None: res[j] = gmap[g].astype(np.float32); continue
                    k = os.path.join(cache, hashlib.sha1(c.tobytes()).hexdigest() + '.npy')
                    if os.path.exists(k): res[j] = np.load(k).astype(np.float32)
                    else: miss.append((j, k))
                if miss:
                    if self.net is None:
                        import torch; torch.set_num_threads(int(os.environ.get('N1_THREADS', '1'))); self.net = net0(self.seg)
                    for (j, k), m in zip(miss, self.net([crops[j] for j, _ in miss])):
                        res[j] = m; np.save(k + '.%d.tmp.npy' % os.getpid(), m.astype(np.float16)); os.replace(k + '.%d.tmp.npy' % os.getpid(), k)
                return res
        crop25.CropNet = Net; key = [0, []]; gpu, gmap = {}, None
        name = os.environ.get('N1_PKG', ''); from credits import SC
        f = os.path.join(os.environ.get('N1_GPU', ''), (name if name == 'ride' else 'scen' + SC.get(name, name)) + '.npz')
        if os.path.exists(f):
            G = np.load(f); gmap = G['map']; gone = {70, 71} | ({11, 13, 31, 32, 42, 56} if name[0] == 'S' else set())
            gpu = {(int(t), int(k)): i for i, (t, k) in enumerate(zip(G['time_ms'], G['track'])) if int(k) not in gone}
        fc = crop25.FarCrop.__call__

        def call(self, image, view, objs, odo, t_exp, *a, **kw):
            key[0] = int(t_exp) + crop25.P.FRAME_LATENCY_MS; key[1] = [o['tid'] for o in sorted((o for o in objs if o['confirmed'] and crop25.Z_MIN <= o['z_cam'] <= crop25.Z_MAX), key=lambda o: o['z_cam'])[:crop25.MAX_TRACKS]]
            return fc(self, image, view, objs, odo, t_exp, *a, **kw)
        crop25.FarCrop.__call__ = call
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
    if os.environ.get('N1_ORACLE'):           # reference: the perfect shadow check (true paste positions), evaluation only
        from credits import owner, SC
        n = os.environ['N1_PKG']; truth = json.load(open(os.environ['N1_ORACLE']))[SC.get(n, n)]; oc = camera.FrameView.candidates
        def cand(self, Z):
            out = []
            for c in oc(self, Z):
                w = owner(c, truth[cur[0]])
                if w is None or w['Z'] >= Z - max(5, .03 * Z): out.append(c)
            return out
        camera.FrameView.candidates = cand
    cur = [0]
    for t, _, _, kind, msg in inject.load_events(pkg):
        if kind == 'ins': p.on_ins(msg)
        elif kind == 'radar': p.on_radar(msg)
        else:
            now.clear(); cur[0] = msg['index']
            rows = p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=cv2.imread(os.path.join(pkg, msg['file'])) if cache else None))
            d = p.debug[-1] if p.debug else {}
            rec.append(dict(index=msg['index'], time_ms=msg['time_ms'], odo=d.get('odo'), v_h=d.get('v_h'), rows=rows, objects=d.get('objects', []),
                            cue_calls=list(now), comps=[dict(c) for c in views[0]._components()] if views else []))
    return clean(rec)


if __name__ == '__main__':
    r = run(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[4] if len(sys.argv) > 4 else None)
    json.dump(r, open(sys.argv[3], 'w', encoding='utf-8'))
    print(sys.argv[3], len(r), 'frames')
