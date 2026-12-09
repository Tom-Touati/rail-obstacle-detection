"""Foot-row helper for the camera-based labels: per frame, per-frame horizon from the rail band (solution/camera.py
FrameView) and the bottom rows of person-labelled blobs near the track. Rows are then checked by eye
(eval/foot_grid.py crops). Offline, labels only."""
import sys, os, csv, json
import numpy as np
from PIL import Image
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution'))
from camera import FrameView
import params as P
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC
SEG = os.path.join(PKG, 'tools/rails/seg_m2f')
def view(i):
    _, t, f = LC.frames[i]
    stem = os.path.splitext(os.path.basename(f))[0]
    lab = np.array(Image.open(os.path.join(SEG, 'labels', stem + '.png'))); rail = np.array(Image.open(os.path.join(SEG, 'rail', stem + '.png')))
    return FrameView(lab, rail), t
if __name__ == '__main__':
    for i in [int(x) for x in sys.argv[1].split(',')]:
        fv, t = view(i)
        odo = LC.ride.at(t - LC.LAT_MS)['odo']
        bl = [b for b in fv.person_blobs() if b['h'] >= 15]
        print(f'frame {i} odo_exp {odo:.2f} v_h(frame) {fv.v_h:.1f} reach {fv.reach_m:.0f}')
        for b in sorted(bl, key=lambda b: b['u']):
            for vh, tag in ((fv.v_h, 'frame-h'), (P.V_H, 'static-h')):
                Zb = 10994.0 / (b['v'] - vh)
                print(f"   blob u {b['u']:.0f} foot v {b['v']} h {b['h']}  [{tag}] Z_ballast {Zb:.1f}  s {Zb + odo:.1f}")
