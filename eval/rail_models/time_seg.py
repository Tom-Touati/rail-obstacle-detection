"""Milliseconds per picture of the whole-frame segmenters on ride frames (GPU): RailSem19 (fast / full einsum) and the solution's Mapillary one.
python time_seg.py FRAMES_DIR [N=100]"""
import os, sys, time
import cv2, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
fd = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 100; names = sorted(os.listdir(fd))[::max(1, len(os.listdir(fd)) // N)][:N]
ims = [cv2.imread(os.path.join(fd, n)) for n in names]


def bench(name, seg):
    for im in ims[:5]: seg(dict(image=im))
    T = []
    for im in ims:
        torch.cuda.synchronize(); t = time.perf_counter(); seg(dict(image=im)); torch.cuda.synchronize(); T.append(1e3 * (time.perf_counter() - t))
    print('%-28s median %.1f ms  p95 %.1f ms' % (name, np.median(T), np.percentile(T, 95)), flush=True)


import rs19_seg
S = rs19_seg.RS19Segmenter()
rs19_seg.FAST = True; bench('RailSem19 M2F fast einsum', S)
rs19_seg.FAST = False; bench('RailSem19 M2F full einsum', S)
del S; torch.cuda.empty_cache()
if len(sys.argv) > 3:
    sys.path.insert(0, sys.argv[3]); import camera; bench('Mapillary M2F (solution)', camera.M2FSegmenter())
