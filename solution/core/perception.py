"""Obstacle reporting for the locomotive ride: radar-cued, camera-confirmed, causal.

    python inject.py --solution solution/perception.py

Pipeline per frame (details and reasons in STRATEGY.md and DECISIONS.md):
  1. Radar tracks -> still objects at an earth-fixed along-track position; range now = s_obj - odometer(now).
  2. If the object's ground point is inside the camera's view, read cues there from the segmentation:
     image blobs assigned to it by foot row and size (person / other object), rail band hidden behind it,
     extra rail width (turnout).
  3. Confidence = sequential log-likelihood ratio: radar evidence + forgetting sum of per-frame camera evidence
     (solution/confidence.py). Class by distance tier: 'obstacle' until a person is resolved, then 'person'.
  4. Camera-only objects (no radar track) need a long, consistent run of person detections on the track.
"""
import math
import os

import numpy as np
import sys

import params as P
from camera import FrameView, make_segmenter
from confidence import ObjectBelief, CameraOnly
from tracking import Ego, RadarTracks
from osm_map import InfraMap
import crop25

BLOB = os.environ.get('V26_BLOB', '0') == '1'            # v26: missing rail as evidence for a radar object
BLOB_ALONE = BLOB and os.environ.get('V26_ALONE', '1') == '1'      # v26: a steady blob without radar is an object of its own
BLOB_RADAR = BLOB and os.environ.get('V26_RADAR', '0') == '1'      # v26: blob evidence for radar objects (off in v26b)
if BLOB:
    import railblob
    from camera import _bg_lut, _person_lut
    from confidence import frame_llr


def optimal_assignment(tids, cands, unmatched_cost):
    """Minimum total cost one-to-one matching of objects to blobs (blob identity = c['k']); exhaustive search over
    the few objects in camera range, best-first pruned. Returns {tid: blob}."""
    tids = [t for t in tids if cands[t]]
    order = sorted(tids, key=lambda t: min(c['cost'] for c in cands[t]))
    best = [len(order) * unmatched_cost + 1e-9, {}]

    def rec(i, used, cost, cur):
        if cost >= best[0]:
            return
        if i == len(order):
            best[0], best[1] = cost, dict(cur); return
        t = order[i]
        for c in sorted(cands[t], key=lambda c: c['cost'])[:4]:
            if c['k'] not in used and c['cost'] < unmatched_cost:
                cur[t] = c; used.add(c['k'])
                rec(i + 1, used, cost + c['cost'], cur)
                used.discard(c['k']); del cur[t]
        rec(i + 1, used, cost + unmatched_cost, cur)

    rec(0, set(), 0.0, {})
    return best[1]


class Perception:
    def __init__(self):
        self.ego = Ego()
        self.radar = RadarTracks(self.ego)
        self.seg = make_segmenter()
        self.beliefs = {}                      # track id -> ObjectBelief
        self.cam_only = CameraOnly()
        self.far = crop25.FarCrop(self.seg) if crop25.CROP and self.seg is not None else None   # v25 far crop pass
        self.blob = railblob.BlobLayer(~_bg_lut, _person_lut) if BLOB else None
        self.infra = InfraMap()                # v15: mapped structures on the track (OpenStreetMap)
        self.debug = []                        # per-frame diagnostics (read by eval scripts, not by inject.py)
        self.drift_hist, self.drift_px = [], 0.0  # v16 camera-mount drift tracker

    def on_ins(self, sample):
        self.ego.add(sample)
        if self.far is not None:
            self.far.on_ins(sample)
        if self.blob is not None:
            self.blob.on_ins(sample)

    def on_radar(self, report):
        self.radar.update(report)

    def on_frame(self, frame):
        t = int(frame['time_ms'])
        if not self.ego.ready():
            return []
        t_exp = t - P.FRAME_LATENCY_MS
        odo_now, odo_exp = self.ego.odo_at(t), self.ego.odo_at(t_exp)
        view = None
        if self.seg is not None:
            labels, rail = self.seg(frame)
            pitch = self.ego.pitch_at(t_exp)
            v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if (pitch is not None and P.USE_PITCH_ROW) else P.V_H
            view = FrameView(labels, rail, v_h)
            # v16 drift tracker (DECISIONS #41): a camera-mount change shows as a lasting shift of the band-width horizon
            # relative to the model; frames with a radar object 20-170 m ahead are skipped (it widens the band)
            busy = any(P.DRIFT_BUSY_M[0] <= ob['s_obj'] - odo_exp <= P.DRIFT_BUSY_M[1] for ob in self.radar.objects(t))
            e = None if busy else view.horizon_from_width()
            if e is not None and abs(e - v_h - P.DRIFT_REF_PX) < P.DRIFT_GATE_PX:
                self.drift_hist.append(e - v_h)
            self.drift_px = 0.0
            if len(self.drift_hist) >= P.DRIFT_MIN_N:
                d = float(np.median(self.drift_hist[-P.DRIFT_WINDOW:])) - P.DRIFT_REF_PX
                self.drift_px = d if abs(d) >= P.DRIFT_DEADBAND_PX else 0.0
            if self.drift_px:
                view.set_horizon(v_h + self.drift_px)

        rows, dbg = [], {'index': frame['index'], 'time_ms': t, 'odo': odo_now,
                         'v_h': view.v_h if view else None, 'drift_px': self.drift_px, 'reach_m': view.reach_m if view else None, 'objects': []}
        objs = self.radar.objects(t)
        known = self.infra.ahead(self.ego.lat, self.ego.lon, odo_now) if self.ego.lat is not None else []
        for ob in objs:
            ob['z_cam'] = ob['s_obj'] - odo_exp          # camera range at exposure (camera ~ antenna, see DECISIONS)
            # v15: a radar object at a mapped structure on the track is explained by the map (prior down, no floor);
            # the camera can still raise it (a person standing there)
            ob['known_infra'] = any(abs(ob['s_obj'] - k['s']) <= max(P.INFRA_GATE_M, 0.03 * max(ob['range'], 0.0))
                                    for k in known)
        # exclusive assignment of image blobs to radar objects: jointly optimal one-to-one matching (cost = foot-row
        # misfit / tolerance + height misfit vs a 1.7 m person at that range; an unmatched object costs UNMATCHED),
        # then leftover blobs go to the best-fitting object (parts of the same object). DECISIONS #20.
        assigned = {ob['tid']: [] for ob in objs}
        taken = set()
        if view is not None:
            cands = {ob['tid']: view.candidates(ob['z_cam']) if ob['z_cam'] > 5 else [] for ob in objs}
            for ob in objs:
                for c in cands[ob['tid']]:
                    c['cost'] = c['score'] + 2.0 * abs(math.log(max(c['ratio'], 1e-3)))
            best = optimal_assignment([ob['tid'] for ob in objs], cands, P.UNMATCHED_COST)
            for tid, c in best.items():
                taken.add(c['k']); assigned[tid].append(c)
            rest = sorted(((c['cost'], tid, c) for tid, cs in cands.items() for c in cs), key=lambda x: x[0])
            for cost, tid, c in rest:
                if c['k'] not in taken and assigned[tid]:
                    taken.add(c['k']); assigned[tid].append(c)

        far = self.far(frame['image'], view, objs, odo_exp, t_exp, {k: [c for c in v if c['person_frac'] >= 0.5] for k, v in assigned.items()}) if (self.far is not None and view is not None) else {}
        self.bodies = {f'r{ob["tid"]}': self.one_body(assigned[ob['tid']], view, ob['z_cam']) for ob in objs}      # v26c: the image body of each radar object
        hole = {}
        if self.blob is not None and view is not None:          # v26: where our own rail should be seen and is not
            rot = self.far.past[-1]['rot'] if (self.far is not None and len(self.far.past) > 1) else None
            self.blob.frame(labels, rail, view.v_h, odo_exp, t_exp, rot)
            hole = self.blob.match([ob for ob in objs if ob['confirmed']], view)
        for ob in objs:
            b = self.beliefs.get(ob['tid'])
            if b is None:
                b = self.beliefs[ob['tid']] = ObjectBelief(f"r{ob['tid']}")
            z_cam = ob['z_cam']
            cues = view.cues(z_cam, assigned[ob['tid']]) if (view is not None and z_cam > 5) else None
            b.update_radar(ob)
            b.update_camera(cues, z_cam)
            if BLOB_RADAR:
                self.add_blob(b, cues, hole.get(ob['tid']))
            p, cls = b.probability(), b.cls()
            fc = far.get(ob['tid'])                      # v25: extra log-odds, recomputed every frame, only if the whole frame shows no person here
            if fc is not None and fc['term'] > 0 and not (cues is not None and cues['person'] > 0):
                p = 1.0 / (1.0 + math.exp(-(math.log(p / (1 - p)) + fc['term'])))
                b.person_lo = min(6.0, b.person_lo + fc['term'] / 3.0)          # class evidence of a crop person, scaled (prereg)
            # v13: the floor also holds while the radar no longer measures the object (stale, up to STALE_DROP_S):
            # a still object does not disappear because the radar lost it (scenario P2; DECISIONS #32)
            # v16: a still object that radar and camera together confirmed (p >= LATCH_P) does not disappear: while
            # the radar track lives, the camera's 'nothing visible' evidence cannot demote it below LATCH_HOLD_P. The
            # segmenter can absorb an unknown object into the rail class at close range (DECISIONS #40)
            if ob['confirmed'] and not ob['known_infra']:
                if p >= P.LATCH_P:
                    b.latched = True
                if getattr(b, 'latched', False):
                    p = max(p, P.LATCH_HOLD_P)
            if ob['known_infra']:
                p = 1.0 / (1.0 + math.exp(-(math.log(p / (1 - p)) - P.INFRA_LLR)))
            elif ob['confirmed']:
                # the camera ranks a radar-confirmed, still-measured object down but never removes it: it may be thin,
                # hidden behind something, or outside what the segmenter sees (DECISIONS #22)
                p = max(p, P.RADAR_FLOOR_P)
            cls = b.cls(p)
            dbg['objects'].append(dict(id=b.oid, known_infra=ob['known_infra'], s_obj=ob['s_obj'], range=ob['range'], n=ob['n'], stale_s=ob['stale_s'],
                                       confirmed=ob['confirmed'], p=p, cls=cls, radar_lo=b.radar_lo, cam_lo=b.cam_lo,
                                       person_lo=b.person_lo, parts=b.last_parts, far=fc,
                                       **(dict(terms=dict(radar=b.radar_lo, blob=b.blob_lo, identity=b.id_lo + (fc['term'] if fc else 0.0)), blob=self.blob_dbg(hole.get(ob['tid']))) if BLOB_RADAR else {}),
                                       cues={k: v for k, v in cues.items()} if cues else None))
            if ob['confirmed'] and p >= P.REPORT_MIN_P and ob['range'] > 0:
                row = {'object_id': b.oid, 'class': cls, 'range_m': round(ob['range'], 2),
                       'confidence': round(p, 3), 'sources': b.sources()}
                if b.lateral is not None and cues is not None and cues['n_blobs'] > 0:
                    row['lateral_m'] = round(b.lateral, 2)
                rows.append(row)

        if view is not None:                           # camera-only: persons on the track that no radar track explains
            radar_s = [ob['s_obj'] for ob in objs if ob['confirmed']]
            # v12: a blob touching the image bottom has no visible foot row (its range is unknown), so it cannot
            # start or feed a camera-only object (near miss c1 in eval/out/camera_fp.md; DECISIONS #31)
            free = [c for c in view._components() if c['k'] not in taken and c['person_frac'] >= 0.5
                    and c['v'] < view.H - 2]
            self.bodies['c'] = free
            for row in self.cam_only.update(free, odo_exp, odo_now, radar_s):
                rows.append(row)
            dbg['cam_only'] = self.cam_only.debug()
            if self.blob is not None:
                dbg['blobs'] = [self.blob_dbg(x) for x in self.blob.blobs]
            if BLOB_ALONE:
                alone = self.blob_rows(rows, odo_exp, odo_now)
                dbg['alone'] = [dict(r, terms=dict(radar=0.0, blob=self.blob.obj[int(r['object_id'][1:])]['lo'], identity=0.0)) for r in alone]
                rows += alone

        rows.sort(key=lambda r: -r['confidence'])
        self.debug.append(dbg)
        return rows[:10]

    @staticmethod
    def one_body(parts, view, z):
        """v26c: v25 credits every left-over blob near a radar object to it, also a second person beside it. Here only the body whose foot fits the radar distance best, and pieces above or below it, count as that object."""
        if not parts or z <= 5:
            return []
        v0 = view.row_of(z); m = min(parts, key=lambda c: abs(c['v'] - v0)); over = lambda a, b: min(a['u'] + a['w'] / 2, b['u'] + b['w'] / 2) - max(a['u'] - a['w'] / 2, b['u'] - b['w'] / 2)
        return [c for c in parts if c is m or over(c, m) >= 0.5 * min(c['w'], m['w'])]

    def blob_rows(self, rows, odo_exp, odo_now):
        """v26b: objects seen only as a steady blob; rows = what v25 reports in this frame. Places that already raise an alarm keep their own row."""
        g = lambda z: max(10.0, 0.05 * z, 2 * P.HORIZON_SD_PX * z * z / P.F_TIMES_H)
        loud = [(r['range_m'] + odo_now, self.bodies.get(r['object_id']) or ([c for c in self.bodies.get('c', []) if abs(c['Z'] + odo_exp - r['range_m'] - odo_now) < g(r['range_m'])] if r['object_id'][0] == 'c' else []))
                for r in rows if r['confidence'] >= P.PERSON_MIN_P]
        return self.blob.alone(odo_exp, odo_now, loud, g)

    def add_blob(self, b, cues, x):
        """v26: the body (identity, v25's cue table) and the hole under it are one piece of evidence: the frame counts the larger of the two.
        A blob only ever adds; without one the camera evidence is v25's. Kept apart for the debug output: cam_lo = blob_lo + id_lo."""
        j = frame_llr(cues)[0]; e = 0.0 if x is None else self.blob.evidence(x)
        blob = e - max(j, 0.0) if e > max(j, 0.0) else 0.0
        ident = max(j, 0.0) if e > 0.0 else j
        b.blob_lo, b.id_lo = P.CAM_FORGET * getattr(b, 'blob_lo', 0.0) + blob, P.CAM_FORGET * getattr(b, 'id_lo', 0.0) + ident
        b.cam_lo = max(P.CAM_LOGODDS_MIN, min(P.CAM_LOGODDS_MAX, b.blob_lo + b.id_lo))
        if b.cam_lo != b.blob_lo + b.id_lo:
            b.id_lo = b.cam_lo - b.blob_lo if b.id_lo < 0 or b.blob_lo <= b.cam_lo else 0.0
            b.blob_lo = b.cam_lo - b.id_lo

    @staticmethod
    def blob_dbg(x):
        return None if x is None else {k: x.get(k) for k in ('z_foot', 'z_end', 'lat', 'w_m', 'h_m', 'score', 'depth', 'share', 'hits', 'steady', 'tid', 'body', 'person', 'r0', 'r1')}
