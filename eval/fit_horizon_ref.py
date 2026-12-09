"""Reference for the v16 camera-mount drift tracker (DECISIONS #41) -> solution_v16/horizon_drift.json.

Per frame, the horizon is estimated from the rail band's width alone: with the calibrated width model
w(v) = k (v - v_h) + c (solution/band_width.json; k = f W / (f h)), each band row 30-150 m ahead gives
v_h = v - (w - c) / k, and the frame estimate is the median over rows. Its offset from the model horizon (calibration
+ INS pitch) is biased by the mask edges, but the bias is constant; the reference is that offset's median on the
clear block (frames 0-449) of the development ride, skipping frames with a radar object 20-170 m ahead (objects
and turnouts widen the band). No labels are used.
    python eval/fit_horizon_ref.py
"""
import csv, json, os, sys
import numpy as np
from PIL import Image
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v16')); sys.path.insert(0, PKG)
import params as P
from camera import FrameView
from tracking import Ego, RadarTracks


def main():
    ego = Ego(); radar = RadarTracks(ego)
    import inject
    seg = os.path.join(PKG, 'tools', 'rails', 'seg_m2f')
    offs = []
    for t, _, _, kind, msg in inject.load_events(PKG):
        if kind == 'ins':
            ego.add(msg)
        elif kind == 'radar':
            radar.update(msg)
        elif msg['index'] < 450 and ego.ready():
            stem = os.path.splitext(os.path.basename(msg['file'] if 'file' in msg else ''))[0]
            if not stem:
                continue
            t_exp = t - P.FRAME_LATENCY_MS; odo = ego.odo_at(t_exp)
            if any(20 <= ob['s_obj'] - odo <= 170 for ob in radar.objects(t)):
                continue
            pitch = ego.pitch_at(t_exp)
            vm = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if pitch is not None else P.V_H
            view = FrameView(np.array(Image.open(os.path.join(seg, 'labels', stem + '.png'))),
                             np.array(Image.open(os.path.join(seg, 'rail', stem + '.png'))), vm)
            e = view.horizon_from_width()
            if e is not None:
                offs.append(e - vm)
    ref = float(np.median(offs))
    out = dict(ref_px=round(ref, 2), mad_px=round(float(np.median(np.abs(np.array(offs) - ref))), 2), n_frames=len(offs),
               method=__doc__.strip().splitlines()[0] + ' Frames 0-449 of the development ride, clear track only.')
    json.dump(out, open(os.path.join(PKG, 'solution_v16', 'horizon_drift.json'), 'w', encoding='utf-8'), indent=1)
    print(out)


if __name__ == '__main__':
    main()
