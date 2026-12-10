"""N10: real far crops (the network on the CPU, unchanged weights) for a few frames of one package, to see what it scores on one echo. v25's own crop code; for
the frames in NEAR the lower range limit of the crop pass is moved from 200 m to 125 m (v25 makes no crop there).
    python eval/n10/real_crops.py <package> <tid> <frames 334-338,348-350> <near frames 368-370,...>   (model dir: N10_MODEL)"""
import csv, json, os, sys
import cv2
import numpy as np
pkg, tid = sys.argv[1], int(sys.argv[2]); span = lambda a: {i for p in a.split(',') if p for i in range(int(p.split('-')[0]), int(p.split('-')[-1]) + 1)}; far, near = span(sys.argv[3]), span(sys.argv[4])
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); os.environ.update(V25_CROP='1', V25_STACK='1', PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + pkg + '/seg'); sys.path.insert(0, ROOT + '/solution_v25')
import torch  # noqa: E402
torch.set_num_threads(3); cv2.setNumThreads(1)
import camera, crop25  # noqa: E402
camera.MODEL = os.environ['N10_MODEL']; Net = crop25.CropNet; now = [0]


class Lazy:
    def __init__(self, seg): self.n = Net(seg)
    def __call__(self, c): return self.n(c) if now[0] in far | near else np.zeros((len(c), 96, 96), np.float32)


crop25.CropNet = Lazy; ex = crop25.FarCrop.exclusive


def show(self, o, persons):
    raw = {t: dict(v) for t, v in o.items()}; r = ex(self, o, persons)
    if now[0] in far | near:
        for t in o:
            m = self.past[-1]['maps'][t][1]; print(f"frame {now[0]} echo {t} {7913 / o[t]['hp']:.0f} m, {o[t]['hp']:.0f} px: newest crop map max {m.max():.2f}, mean of 3 score {raw[t]['score']:.4f}, row misfit {raw[t]['misfit']:.2f}, term {raw[t]['term']:.2f} -> after sharing {r[t]['term']:.2f}", '  <--' if t == tid else '', flush=True)
    return r


crop25.FarCrop.exclusive = show
from perception import Perception  # noqa: E402
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pkg + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in json.load(open(pkg + '/radar.json'))] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pkg + '/frames.csv'))]
ev.sort(key=lambda e: e[:2]); p = Perception()
for t, k, r in ev:
    if k == 0: p.on_ins({x: (y if x == 'fix_quality' else float(y)) for x, y in r.items()})
    elif k == 1: p.on_radar(r)
    else:
        now[0] = int(r['index']); crop25.Z_MIN = 125.0 if now[0] in near else 200.0; p.on_frame(dict(index=now[0], time_ms=t, image=cv2.imread(os.path.join(pkg, r['file']))))
        if now[0] in far | near:
            o = next((o for o in p.debug[-1]['objects'] if o['id'] == f'r{tid}'), None)
            if o: print(f"   => frame {now[0]} echo {tid}: whole-frame sum {o['cam_lo']:.2f}, confidence {o['p']:.2f} {o['cls']}", flush=True)
        if now[0] > max(far | near): break
