"""Stored RailSem19 whole-frame outputs for the harness (v41j metrics, 14 Dec): exactly what rs19_seg.RS19Segmenter returns live in v41j
(RS19_HYBRID=1 RS19_NOHUMAN=1 RS19_KEEP=1, FAST einsum, fp16 on the GPU), per picture:
    OUT/labels/<stem>.png   RailSem19 argmax mapped to Mapillary ids, 'human' -> terrain (NOHUMAN), as the live labels
    OUT/rail/<stem>.png     (P(rail) + P(rail track)) * 255, as the live rail map
    OUT/human/<stem>.png    RailSem19 'human' argmax mask (0 / 255), as rs19_seg.LAST['human']
    OUT/railc/<stem>.png    rail-head class probability * 255, as rs19_seg.LAST['railc']
The picture is read and resized exactly as variants/base.read does (cv2.imread, resize to 1280 x 720 if needed). No labels are read.
    python rs19_store.py OUT PACKAGE...        (HARNESS_DATA, RS19_M2F as for the harness / live run)"""
import os, sys, time

os.environ['RS19_HYBRID'] = '1'; os.environ['RS19_NOHUMAN'] = '1'; os.environ['RS19_KEEP'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import cv2
import numpy as np
import rs19_seg
from common import package

if __name__ == '__main__':
    out = sys.argv[1]; S = rs19_seg.RS19Segmenter(); done = set(); T = []
    for k in ('labels', 'rail', 'human', 'railc'): os.makedirs(os.path.join(out, k), exist_ok=True)
    for pn in sys.argv[2:]:
        n0 = len(done)
        for fr in package(pn)['frames']:
            st = os.path.splitext(os.path.basename(fr['img']))[0]
            if st in done or os.path.exists(os.path.join(out, 'railc', st + '.png')): done.add(st); continue
            done.add(st); im = cv2.imread(fr['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
            a = time.perf_counter(); lab, rail = S(dict(image=im)); T.append(time.perf_counter() - a); L = rs19_seg.LAST
            for k, x in (('labels', lab), ('rail', rail), ('human', L['human'].astype(np.uint8) * 255), ('railc', L['railc'])):
                cv2.imwrite(os.path.join(out, k, st + '.png'), x)          # railc last: its file marks a finished picture
        print(pn, len(done) - n0, 'pictures', flush=True)
    print('total', len(done), 'pictures, median', round(1e3 * float(np.median(T)), 1) if T else None, 'ms per picture (model only)', flush=True)
