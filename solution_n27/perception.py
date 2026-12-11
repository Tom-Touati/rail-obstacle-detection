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

import numpy as np
import sys

import params as P
from camera import FrameView, make_segmenter
from confidence import ObjectBelief, CameraOnly
from tracking import Ego, RadarTracks
from osm_map import InfraMap
import crop25
import bodies                                  # N27: the camera's own list of bodies over time
import shadow                                  # N1: a nearer body must not confirm a farther echo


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
        self.infra = InfraMap()                # v15: mapped structures on the track (OpenStreetMap)
        self.shadow = shadow.Shadow()          # N1
        self.bodies = bodies.Bodies() if bodies.ON and self.seg is not None else None      # N27
        self.debug = []                        # per-frame diagnostics (read by eval scripts, not by inject.py)
        self.drift_hist, self.drift_px = [], 0.0  # v16 camera-mount drift tracker

    def on_ins(self, sample):
        self.ego.add(sample)
        if self.far is not None:
            self.far.on_ins(sample)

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
        hidden = set()
        taken = set()
        pre = None
        if view is not None and self.bodies is not None:      # N27: follow the bodies of this frame before any echo is given one
            pre = self.bodies.begin(frame['image'], view, odo_exp, self.far.heading(t_exp) if self.far is not None else 0.0); self.bodies.whole(view)
        if view is not None:
            cands = {ob['tid']: view.candidates(ob['z_cam']) if ob['z_cam'] > 5 else [] for ob in objs}
            for ob in objs:
                for c in cands[ob['tid']]:
                    c['cost'] = c['score'] + 2.0 * abs(math.log(max(c['ratio'], 1e-3)))
            if self.bodies is not None:
                for ob in objs:
                    cands[ob['tid']] = [c for c in cands[ob['tid']] if self.bodies.may(self.bodies.byk.get(c['k']), ob, objs)]
            hidden = self.shadow.limit(view, objs, cands, self.cam_only, odo_exp, self.beliefs) if shadow.SHADOW or shadow.N9 else set()      # N1: blobs a nearer body explains are not offered to farther objects
            best = optimal_assignment([ob['tid'] for ob in objs], cands, P.UNMATCHED_COST)
            for tid, c in best.items():
                taken.add(c['k']); assigned[tid].append(c)
            rest = sorted(((c['cost'], tid, c) for tid, cs in cands.items() for c in cs), key=lambda x: x[0])
            for cost, tid, c in rest:
                if c['k'] not in taken and assigned[tid]:
                    taken.add(c['k']); assigned[tid].append(c)
            if shadow.SHADOW or shadow.N9:
                taken |= self.shadow.claimed        # a claimed body part must not start a camera-only person either
                self.shadow.learn(objs, assigned, view, odo_exp)

        far = self.far(frame['image'], view, objs, odo_exp, t_exp, {k: [c for c in v if c['person_frac'] >= 0.5] for k, v in assigned.items()}, self.shadow if shadow.SHADOW else None, self.bodies, pre) if (self.far is not None and view is not None) else {}
        for ob in objs:
            b = self.beliefs.get(ob['tid'])
            if b is None:
                b = self.beliefs[ob['tid']] = ObjectBelief(f"r{ob['tid']}")
            z_cam = ob['z_cam']
            cues = view.cues(z_cam, assigned[ob['tid']]) if (view is not None and z_cam > 5) else None
            if cues is not None and shadow.SHADOW and (ob['tid'] in hidden and not assigned[ob['tid']] or self.shadow.muted(ob['tid'])):
                cues.update(occluded=True, person=0.0, thing=0.0)      # N1: hidden behind a nearer body = no camera evidence either way
            if self.bodies is not None and cues is not None and not assigned[ob['tid']] and not cues['occluded'] and self.bodies.own(ob, objs) is not None:
                cues['occluded'] = True              # N27: its body was there a moment ago: a missed frame is no evidence against it
            b.update_radar(ob)
            lo0, pe0 = b.cam_lo, b.person_lo
            b.update_camera(cues, z_cam)
            if shadow.SHADOW:
                self.shadow.credit(ob['tid'], assigned[ob['tid']], b.cam_lo - P.CAM_FORGET * lo0, b.person_lo - P.CAM_FORGET * pe0)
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
            for row in self.cam_only.update(free, odo_exp, odo_now, radar_s):
                rows.append(row)
            if self.bodies is not None:
                rows += self.bodies.rows(objs, odo_now, [r for r in rows if r['sources'] == 'camera'])
            dbg['cam_only'] = self.cam_only.debug()

        rows.sort(key=lambda r: -r['confidence'])
        if self.bodies is not None and view is not None:
            dbg['bodies'] = self.bodies.debug(objs)
        self.debug.append(dbg)
        return rows[:10]
