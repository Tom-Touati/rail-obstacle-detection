"""Obstacle reporting for the locomotive ride: radar-cued, camera-confirmed, causal.

    python inject.py --solution solution_v28/perception.py

Pipeline per frame (details and reasons in STRATEGY.md and DECISIONS.md):
  1. Radar tracks -> still objects at an earth-fixed along-track position; range now = s_obj - odometer(now).
  2. If the object's ground point is inside the camera's view, read cues there from the segmentation:
     image blobs assigned to it by foot row and size (person / other object), rail band hidden behind it,
     extra rail width (turnout).
  3. Confidence = sequential log-likelihood ratio: radar evidence + forgetting sum of per-frame camera evidence
     (solution/confidence.py). Class by distance tier: 'obstacle' until a person is resolved, then 'person'.
  4. Camera-only objects (no radar track) need a long, consistent run of person detections on the track.
v28 (candidate, DECISIONS #61) = v25 (radar-cued x4 far crop over 3 aligned frames) + parts that decide which radar echo a body belongs to, carry the crop evidence
over time and give one alarm per body. Switches: params.PARTS.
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
import carry28
import credit28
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
        print(f"[perception] v28 parts on top of v25: {','.join(P.PARTS) or 'none'}; far crop {'on' if P.FAR_CROP else 'OFF'}", file=sys.stderr)
        self.ego = Ego()
        self.radar = RadarTracks(self.ego)
        self.seg = make_segmenter()
        self.beliefs = {}                      # track id -> ObjectBelief
        self.cam_only = CameraOnly()
        self.far = crop25.FarCrop(self.seg) if crop25.CROP and self.seg is not None else None   # v25 far crop pass
        self.share, self.places = credit28.Share(), credit28.Places()      # v28: n9 / n21, id
        self.rail_blob = None                  # v26 slot: f(view, ob, cues) -> dict(blob=log-odds, identity=log-odds)
        self.blob = railblob.BlobLayer(~_bg_lut, _person_lut) if BLOB else None
        self.infra = InfraMap()                # v15: mapped structures on the track (OpenStreetMap)
        self.debug = []                        # per-frame diagnostics (read by eval scripts, not by inject.py)
        self.drift_hist, self.drift_px = [], 0.0  # v16 camera-mount drift tracker
        self.grid_t0 = None                    # v19 frame grid origin (A13, #92)

    def exposure_time(self, t):
        """v19 (A13, #92): frame time on the 200 ms grid (running minimum of time_ms - 200 k) minus the latency,
        which removes receive jitter. A frame far behind the grid uses its own time_ms; one ahead of it moves the grid."""
        if not P.FRAME_GRID:
            return t - P.FRAME_LATENCY_MS
        if self.grid_t0 is None:
            self.grid_t0 = t
        k = round((t - self.grid_t0) / P.FRAME_PERIOD_MS)
        lag = t - (self.grid_t0 + k * P.FRAME_PERIOD_MS)
        if lag < 0:
            self.grid_t0 += lag                # earliest arrival so far defines the grid
            lag = 0.0
        if lag > P.FRAME_GRID_MAX_LAG_MS:
            return t - P.FRAME_LATENCY_MS
        return int(round(t - lag)) - P.FRAME_LATENCY_MS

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
        t_exp = self.exposure_time(t)
        odo_now, odo_exp = self.ego.odo_at(t), self.ego.odo_at(t_exp)
        objs = self.radar.objects(t)                 # pure function of the state; computed once per frame (v17d)
        view = None
        if self.seg is not None:
            labels, rail = self.seg(frame)
            pitch = self.ego.pitch_at(t_exp)
            v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if (pitch is not None and P.USE_PITCH_ROW) else P.V_H
            view = FrameView(labels, rail, v_h)
            # v16 drift tracker (DECISIONS #41): a camera-mount change shows as a lasting shift of the band-width horizon
            # relative to the model; frames with a radar object 20-170 m ahead are skipped (it widens the band)
            busy = any(P.DRIFT_BUSY_M[0] <= ob['s_obj'] - odo_exp <= P.DRIFT_BUSY_M[1] for ob in objs)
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
                         'v_h': view.v_h if view else None, 'drift_px': self.drift_px, 'reach_m': view.reach_m if view else None, 'objects': [],
                         't_exp': t_exp, 'radar_offset_ms': self.radar.offset_ms, 'odo_gnss_gap_m': self.ego.odo_gap_m}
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
            if P.CREDIT_SIZE:
                self.share.share(view, objs, cands)
            best = optimal_assignment([ob['tid'] for ob in objs], cands, P.UNMATCHED_COST)
            for tid, c in best.items():
                taken.add(c['k']); assigned[tid].append(c)
            rest = sorted(((c['cost'], tid, c) for tid, cs in cands.items() for c in cs), key=lambda x: x[0])
            for cost, tid, c in rest:
                if c['k'] not in taken and assigned[tid]:
                    taken.add(c['k']); assigned[tid].append(c)
            if P.CREDIT_SIZE:
                self.share.learn(objs, assigned)

        # v20: reported class of every object at the previous frame (snapshot, so the order of objects does not matter)
        prev_cls = {tid: b.last_cls for tid, b in self.beliefs.items()}
        # v25 far crop: {track id: dict(score, term, ...)}; a place in the image is credited to one track only
        far = {}
        if self.far is not None and view is not None:
            persons = {tid: [c for c in cs if c['person_frac'] >= 0.5] for tid, cs in assigned.items()}
            far = self.far(frame['image'], view, objs, odo_exp, t_exp, persons)
        self.bodies = {f'r{ob["tid"]}': self.one_body(assigned[ob['tid']], view, ob['z_cam']) for ob in objs}      # v26c: the image body of each radar object
        hole = {}
        if self.blob is not None and view is not None:          # v26: where our own rail should be seen and is not
            rot = self.far.past[-1]['rot'] if (self.far is not None and len(self.far.past) > 1) else None
            self.blob.frame(labels, rail, view.v_h, odo_exp, t_exp, rot)
            hole = self.blob.match([ob for ob in objs if ob['confirmed']], view)
        done, credit = [], {}
        for ob in objs:
            b = self.beliefs.get(ob['tid'])
            if b is None:
                b = self.beliefs[ob['tid']] = ObjectBelief(f"r{ob['tid']}")
            z_cam = ob['z_cam']
            cues = view.cues(z_cam, assigned[ob['tid']]) if (view is not None and z_cam > 5) else None
            if P.EXPLAIN_AWAY and cues is not None and cues['person'] > 0:
                # v20 (DECISIONS #58): explaining away. The person blobs in this object's gate are evidence that THIS
                # object is a person only if nearer objects already resolved as persons cannot account for all of them:
                # at long range the foot row cannot separate a person from an object standing tens of metres behind it
                # (the tripod behind the two persons, eval/out/v20_realtime_prereg.md). Class evidence only.
                pb = {c['k'] for c in cands[ob['tid']] if c['person_frac'] >= 0.5}
                nearer = [n for n in objs if n['z_cam'] < z_cam and n['confirmed'] and prev_cls.get(n['tid']) == 'person'
                          and pb & {c['k'] for c in cands[n['tid']]}]
                if len(pb) <= len(nearer):
                    cues = dict(cues, person_explained=True, explained_by=[f"r{n['tid']}" for n in nearer])
            b.update_radar(ob)
            b.update_camera(cues, z_cam)
            # v19 C2 (#125): a stale object (radar lost it) is released once the camera has seen clear track at its
            # range for many frames (camera evidence saturated low); a new radar measurement brings it back
            if P.STALE_CAMERA_CLEAR and ob['stale_s'] > 0 and b.cam_lo <= P.STALE_CLEAR_CAM_LO:
                ob['track'].released_at = ob['track'].last_meas_ms()
                continue
            # evidence terms, kept apart: radar (b.radar_lo), blob (b.cam_lo), far crop, rail axis (v26 slot). The identity
            # (person or not) has its own sum, b.person_lo, and never raises the confidence.
            terms = dict(far=0.0, rail=0.0)
            fc = far.get(ob['tid'])                      # v25: extra log-odds, recomputed every frame, only if the whole frame shows no person here
            if fc is not None and fc['term'] > 0 and not (cues is not None and cues['person'] > 0):
                terms['far'] = 0.0 if P.CARRY else fc['term']
                b.person_lo = min(6.0, b.person_lo + fc['term'] / 3.0)          # class evidence of a crop person, scaled (prereg)
            if P.CARRY and self.far is not None:          # n10: the crop evidence as a running average instead of v25's yes / no per frame
                terms['far'] = carry28.carry(b, fc)
            rb = self.rail_blob(view, ob, cues) if self.rail_blob is not None else None
            if rb is not None:
                terms['rail'] = rb['blob']
                b.person_lo = max(-4.0, min(6.0, b.person_lo + rb['identity']))
            p = b.probability(terms['far'] + terms['rail'])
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
            # n18: a body credited to this echo in 3 of 5 frames ends the map's penalty for good (a person ON a mapped switch)
            got = cues is not None and cues['n_blobs'] > 0, cues is not None and cues['person'] > 0; crop = fc is not None and fc['term'] > 0
            b.body_hist = (b.body_hist + [got[0] or crop])[-5:]; b.body = b.body or sum(b.body_hist) >= 3
            credit[ob['tid']] = (got[0] or crop, got[1] or crop)
            mapped = ob['known_infra'] and not (P.MAP_BODY and b.body)
            if mapped:
                # a radar object at a mapped structure is ranked down by INFRA_LLR (DECISIONS #35-#36)
                p = 1.0 / (1.0 + math.exp(-(math.log(p / (1 - p)) - P.INFRA_LLR)))
                # v18: but a confirmed one keeps the radar floor, so a real still obstacle standing at a structure stays
                # in the output (below alarm level) instead of disappearing (DECISIONS #56)
                if ob['confirmed'] and P.INFRA_KEEP_FLOOR:
                    p = max(p, P.RADAR_FLOOR_P)
            elif ob['confirmed']:
                # the camera ranks a radar-confirmed, still-measured object down but never removes it: it may be thin,
                # hidden behind something, or outside what the segmenter sees (DECISIONS #22)
                p = max(p, P.RADAR_FLOOR_P)
            done.append((ob, b, cues, fc, terms, p, mapped))

        self.places.learn(credit)
        ps = self.places.alarms(objs, {ob['tid']: p for ob, _, _, _, _, p, _ in done}) if P.ONE_ALARM else None       # n21
        named = self.places.persons(objs) if P.OWN_PERSON else None                                                    # id
        for ob, b, cues, fc, terms, p, mapped in done:
            p0, p = p, ps[ob['tid']] if ps is not None else p
            cls = b.cls(p) if named is None or ob['tid'] in named else 'obstacle'
            b.last_cls = cls
            dbg['objects'].append(dict(id=b.oid, known_infra=ob['known_infra'], s_obj=ob['s_obj'], range=ob['range'], n=ob['n'], stale_s=ob['stale_s'],
                                       confirmed=ob['confirmed'], p=p, cls=cls, radar_lo=b.radar_lo, cam_lo=b.cam_lo,
                                       person_lo=b.person_lo, parts=b.last_parts, far=fc,
                                       terms=dict(start=P.PRIOR_LOGODDS, radar=b.radar_lo, camera=b.cam_lo, map=-P.INFRA_LLR if mapped else 0.0, **terms,
                                                  **({'place': math.log(p / (1 - p)) - math.log(p0 / (1 - p0))} if p != p0 else {})),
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
