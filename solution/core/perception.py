"""Core front end, run once per picture before the track layer (harness/variants/all30.py).

on_frame returns the state the track layer reads ({'odo', 'objects', 'view'}, or None until the INS is ready); no rows of its own:
  * ego motion and radar tracks (tracking.py);
  * the whole-frame segmentation (rail_models/rs19_seg.py) and its FrameView, with the horizon moved by the INS pitch
    and by the camera-mount drift tracker (DECISIONS #19, #41);
  * the far crop (crop25.py), cued by radar objects 200-700 m ahead;
  * the missing-rail blobs (railblob.py).
"""
import numpy as np

import crop25
import params as P
import railblob
from camera import FrameView, _bg_lut, _person_lut
from rs19_seg import RS19Segmenter
from tracking import Ego, RadarTracks


class Perception:
    def __init__(self):
        self.ego = Ego()
        self.radar = RadarTracks(self.ego)
        self.seg = RS19Segmenter()
        self.far = crop25.FarCrop()
        self.blob = railblob.BlobLayer(~_bg_lut, _person_lut)
        self.drift_hist, self.drift_px = [], 0.0

    def on_ins(self, sample):
        self.ego.add(sample)
        self.blob.on_ins(sample)

    def on_radar(self, report):
        self.radar.update(report)

    def on_frame(self, frame):
        t = int(frame['time_ms'])
        if not self.ego.ready():
            return None
        t_exp = t - P.FRAME_LATENCY_MS
        odo_now, odo_exp = self.ego.odo_at(t), self.ego.odo_at(t_exp)
        objs = self.radar.objects(t)
        labels, rail = frame['labels'], frame['rail'] = self.seg(frame)   # kept in the frame for the strip detector
        pitch = self.ego.pitch_at(t_exp)
        v_h = P.V_H if pitch is None else P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch
        view = FrameView(labels, rail, v_h)
        self.track_drift(view, v_h, [ob['s_obj'] - odo_exp for ob in objs])

        for ob in objs:
            ob['z_cam'] = ob['s_obj'] - odo_exp          # camera range at exposure (camera ~ antenna, see DECISIONS)
        self.far(frame['image'], view, objs)
        self.blob.frame(labels, rail, view.v_h, odo_exp, t_exp)

        return {'odo': odo_now, 'view': view, 'objects': [
            dict(id=f"r{ob['tid']}", s_obj=ob['s_obj'], n=ob['n'], stale_s=ob['stale_s'], confirmed=ob['confirmed'])
            for ob in objs]}

    def track_drift(self, view, v_h, z_objs):
        """A camera-mount change shows as a lasting shift of the band-width horizon against the model (DECISIONS #41).
        Pictures with a radar object 20-170 m ahead are skipped: it widens the band."""
        busy = any(P.DRIFT_BUSY_M[0] <= z <= P.DRIFT_BUSY_M[1] for z in z_objs)
        e = None if busy else view.horizon_from_width()
        if e is not None and abs(e - v_h - P.DRIFT_REF_PX) < P.DRIFT_GATE_PX:
            self.drift_hist.append(e - v_h)
        self.drift_px = 0.0
        if len(self.drift_hist) >= P.DRIFT_MIN_N:
            d = float(np.median(self.drift_hist[-P.DRIFT_WINDOW:])) - P.DRIFT_REF_PX
            self.drift_px = d if abs(d) >= P.DRIFT_DEADBAND_PX else 0.0
        if self.drift_px:
            view.set_horizon(v_h + self.drift_px)
