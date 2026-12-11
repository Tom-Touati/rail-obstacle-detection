"""N23: rail-mask band per frame (width, centre per row) and confirmed radar distances -> eval/out/n23/band.npz"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from n23_base import OUT, PKG, P
sys.path.insert(0, PKG)
import inject
from camera import FrameView
from tracking import Ego, RadarTracks
ego = Ego(); radar = RadarTracks(ego); W = []; C = []; O = []
seg = os.path.join(PKG, 'tools', 'rails', 'seg_m2f')
for t, _, _, kind, m in inject.load_events(PKG):
    if kind == 'ins': ego.add(m)
    elif kind == 'radar': radar.update(m)
    else:
        stem = os.path.splitext(os.path.basename(m['file']))[0]
        fv = FrameView(np.array(Image.open(os.path.join(seg, 'labels', stem + '.png'))), np.array(Image.open(os.path.join(seg, 'rail', stem + '.png'))))
        W.append(fv.width); C.append(fv.centre); odo = ego.odo_at(t - P.FRAME_LATENCY_MS)
        z = [o['s_obj'] - odo for o in radar.objects(t) if o['confirmed']][:12]; O.append(z + [np.nan] * (12 - len(z)))
np.savez_compressed(os.path.join(OUT, 'band.npz'), W=np.array(W, np.float32), C=np.array(C, np.float32), O=np.array(O))
