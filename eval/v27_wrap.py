"""Development wrapper around a solution folder, so that one unchanged inject.py run also writes the debug output and reuses
far-crop network results. Not part of the solution; never for a submission (refuses to run without PERCEPTION_DEV=1).

    V27_SOLUTION=<folder> V27_DEBUG=<file.json> V27_MEMO=<folder> python inject.py --solution eval/v27_wrap.py ...

Memo: the far-crop network output, stored under the SHA-1 of the exact crop pixels it was computed from (same batch, same model),
so the result is what the network would return; only the GPU work is not repeated. Output of hits / misses: <V27_DEBUG>.gpu.json."""
import atexit, hashlib, json, os, sys, time
import numpy as np

SOL = os.path.abspath(os.environ['V27_SOLUTION']); MEMO = os.environ.get('V27_MEMO')
if os.environ.get('PERCEPTION_DEV') != '1':
    raise SystemExit('eval/v27_wrap.py is for development runs only')
sys.path.insert(0, SOL)
import perception  # noqa: E402
G = dict(hit=0, miss=0, gpu_s=0.0)

if MEMO and os.path.exists(os.path.join(SOL, 'crop25.py')):
    import crop25
    Real = crop25.CropNet
    os.makedirs(MEMO, exist_ok=True)

    class CropNet:
        def __init__(self, seg):
            self.seg, self.net = seg, None

        def __call__(self, crops):
            h = hashlib.sha1(np.stack(crops).tobytes()).hexdigest(); p = os.path.join(MEMO, h[:2], h + '.npy')
            if os.path.exists(p):
                G['hit'] += 1
                return np.load(p)
            if self.net is None:
                self.net = Real(self.seg)
            t = time.perf_counter(); m = self.net(crops); G['gpu_s'] += time.perf_counter() - t; G['miss'] += 1
            os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p[:-4] + f'.{os.getpid()}.tmp.npy'; np.save(tmp, m); os.replace(tmp, p)
            return m
    crop25.CropNet = CropNet


def clean(o):                                              # same rounding as eval/run_debug.py
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if k != 'track'}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (float, np.floating)): return round(float(o), 3)
    return int(o) if isinstance(o, np.integer) else o


class Perception(perception.Perception):
    def __init__(self):
        super().__init__()
        if os.environ.get('V27_DEBUG'):
            atexit.register(self.dump)

    def dump(self):
        out = os.environ['V27_DEBUG']
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(clean(self.debug), f)
        with open(out + '.gpu.json', 'w', encoding='utf-8') as f:
            json.dump(G, f)
