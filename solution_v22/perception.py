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
import copy

from camera import FrameView, make_segmenter
from confidence import ObjectBelief, CameraOnly
from railprofile import RailProfile, usable, FILL_MAX_FRAMES
from tracking import Ego, RadarTracks
from osm_map import InfraMap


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
        self.infra = InfraMap()                # v15: mapped structures on the track (OpenStreetMap)
        self.debug = []                        # per-frame diagnostics (read by eval scripts, not by inject.py)
        self.drift_hist, self.drift_px = [], 0.0  # v16 camera-mount drift tracker
        self.profile = RailProfile()           # v22: fixed-length rail profile, local noise level (profile.py)
        self.last_good, self.fill_age = None, 0   # v22 D1: last frame with a usable band, frames since
        self.n_failed = self.n_filled = 0

    def on_ins(self, sample):
        self.ego.add(sample)

    def on_radar(self, report):
        self.radar.update(report)

    def on_frame(self, frame):
        t = int(frame['time_ms'])
        if not self.ego.ready():
            return []
        t_exp = t - P.FRAME_LATENCY_MS
        odo_now, odo_exp = self.ego.odo_at(t), self.ego.odo_at(t_exp)
        view = None
        filled = False
        if self.seg is not None:
            pitch = self.ego.pitch_at(t_exp)
            v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if (pitch is not None and P.USE_PITCH_ROW) else P.V_H
            try:
                labels, rail = self.seg(frame)
                view = FrameView(labels, rail, v_h)
                if not usable(view):
                    view = None
            except Exception as e:                       # v22 D1: a failed segmentation must not stop the run or leave a frame bare
                print(f'[perception] segmentation failed on frame {frame["index"]}: {e}', file=sys.stderr)
                view = None
            if view is None:
                self.n_failed += 1
                self.fill_age += 1
                if self.last_good is not None and self.fill_age <= FILL_MAX_FRAMES:
                    view = copy.copy(self.last_good)     # last good band for geometry; no blobs, no cue evidence
                    view._comps = []
                    view.set_horizon(v_h)
                    filled = True
                    self.n_filled += 1
            else:
                self.last_good, self.fill_age = view, 0
        if view is not None and not filled:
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

        if view is not None and not filled:
            self.profile.update(view, t)               # v22 D2-D3: fixed-length profile and the moving noise level
        rows, dbg = [], {'index': frame['index'], 'time_ms': t, 'odo': odo_now, 'filled': filled,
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

        for ob in objs:
            b = self.beliefs.get(ob['tid'])
            if b is None:
                b = self.beliefs[ob['tid']] = ObjectBelief(f"r{ob['tid']}")
            z_cam = ob['z_cam']
            cues = view.cues(z_cam, assigned[ob['tid']]) if (view is not None and not filled and z_cam > 5) else None
            if cues is not None:                          # v22 D4: is a blob here above the local noise?
                g = self.profile.flags(cues['hp'])
                cues['gate'] = (g[0], g[1]); cues['gate_pi'] = (round(g[2], 4), round(g[3], 4))
            b.update_radar(ob)
            b.update_camera(cues, z_cam)
            p, cls = b.probability(), b.cls()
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
                                       person_lo=b.person_lo, parts=b.last_parts,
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
            dbg['cam_only'] = self.cam_only.debug()

        rows.sort(key=lambda r: -r['confidence'])
        self.debug.append(dbg)
        return rows[:10]
