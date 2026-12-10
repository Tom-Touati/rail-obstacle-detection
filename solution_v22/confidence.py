"""Evidence accumulation: a sequential log-likelihood ratio per object (Wald SPRT / track existence style).

log-odds(object on track) = prior + radar evidence + camera evidence
  * radar evidence grows with the number of measured reports that agree with a still object, capped, and
    decays slowly while the radar no longer measures it (it may be hidden behind something);
  * camera evidence is a forgetting sum of per-frame log-likelihood ratios read from a cue table:
    llr(cue value) = log P(cue | object on track) / P(cue | clear track). The table is solution/cue_llr.json,
    produced by eval/fit_cue_llr.py from clear-track windows (H0) and synthetic pasted objects (H1); built-in
    defaults are used if it is missing.
The person/obstacle class uses its own forgetting sum of the person cue, only once a person would be at
least MIN_PERSON_PX tall (distance tiers, STRATEGY.md).
"""
import json
import math
import os

import numpy as np

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))

# Cue table (solution/cue_llr.json, written by eval/fit_cue_llr.py). Per pixel-size tier of a 1.7 m person (hp):
#   joint[tier][blob|gap]  llr of the joint (blob category, rail-gap bin) cell: blob in none/thing/person,
#                          gap in na/lo/mid/hi  (joint, because a body on the track also hides the rail band)
#   width[tier][bin]       llr of the extra-rail-width bin (na/normal/wide/very_wide): turnouts, crossings
#   kappa                  discount for correlated successive frames (effective independent share)
TIERS = [0.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 45.0]
ZERO_TABLE = {'tiers': TIERS, 'kappa': 0.5, 'joint': {}, 'width': {}}
LLR_FRAME_CAP = 2.0
GATE_MODE = os.environ.get('PERCEPTION_GATE_MODE', 'neutral')   # 'neutral' = the pre-registered v22; 'keepnone' / 'asnone' = post-hoc variants (reported, not judged)


def _load_table():
    path = os.environ.get('PERCEPTION_CUE_TABLE') or os.path.join(HERE, 'cue_llr.json')   # override: evaluation only
    if os.path.isfile(path):
        return json.load(open(path))
    return ZERO_TABLE


TABLE = _load_table()


def tier_of(hp):
    t = 0
    for k, edge in enumerate(TABLE['tiers']):
        if hp >= edge:
            t = k
    return str(t)


def cue_cells(cues):
    """Discrete cells of a cue dict: (blob, gap, width). Shared with eval/fit_cue_llr.py."""
    blob = 'person' if cues['person'] > 0 else ('thing' if cues['thing'] > 0 else 'none')
    g = cues['gap']
    gap = 'na' if g is None else ('lo' if g < 0.3 else ('mid' if g < 0.7 else 'hi'))
    w = cues['width_ratio']
    width = 'na' if w is None else ('normal' if w < 1.4 else ('wide' if w < 2.0 else 'very_wide'))
    return blob, gap, width


def frame_llr(cues):
    """Per-frame camera log-likelihood ratio for 'object on the track at this range', and its parts."""
    if cues is None or cues.get('occluded'):
        return 0.0, {}                    # nothing seen, or the view of that spot is blocked: no camera evidence
    t = tier_of(cues['hp'])
    blob, gap, width = cue_cells(cues)
    gate = cues.get('gate')                 # v22 D4 (railprofile.py): (blob above the local noise as thing, as person)
    joint_on = True
    if gate is not None:
        pass_t, pass_p = gate
        if blob == 'person' and pass_p:
            pass
        elif blob in ('person', 'thing') and pass_t:
            blob = 'thing'                  # a person blob that is not above the person noise is looked up as a thing
        elif blob == 'none' and (pass_t or GATE_MODE in ('keepnone', 'asnone')):
            pass
        elif blob != 'none' and GATE_MODE == 'asnone':
            blob = 'none'                   # post-hoc variant: a blob that is not above the noise counts as no blob
        else:
            joint_on = False                # the segmentation cannot tell an object from the local clutter here
    parts = {'joint': TABLE['joint'].get(t, {}).get(f'{blob}|{gap}', 0.0) if joint_on else 0.0,
             'width': TABLE['width'].get(t, {}).get(width, 0.0)}
    tot = TABLE['kappa'] * P.KAPPA_SCALE * sum(parts.values())
    return max(-LLR_FRAME_CAP, min(LLR_FRAME_CAP, tot)), parts


class ObjectBelief:
    def __init__(self, oid):
        self.oid = oid
        self.radar_lo = 0.0
        self.cam_lo = 0.0
        self.person_lo = 0.0
        self.cam_frames = 0
        self.lateral = None
        self.last_parts = {}

    def update_radar(self, ob):
        if not ob['confirmed']:
            self.radar_lo = 0.0
            return
        k = ob['n'] - P.CONFIRM_N + 1
        self.radar_lo = min(P.RADAR_LLR_CAP, P.RADAR_LLR_PER_MEAS * k) - P.STALE_DECAY_PER_S * ob['stale_s']

    def update_camera(self, cues, z):
        llr, parts = frame_llr(cues)
        self.last_parts = parts
        self.cam_lo = max(P.CAM_LOGODDS_MIN, min(P.CAM_LOGODDS_MAX, P.CAM_FORGET * self.cam_lo + llr))
        if parts:
            self.cam_frames += 1
        if cues is not None and cues['hp'] >= P.MIN_PERSON_PX_FOR_ID:
            # person vs other object, given an object: +1 per frame the assigned blob is person-labelled, -1 if a
            # non-person blob is there, 0 if nothing is seen (no information about the class)
            step = 1.0 if cues['person'] > 0 else (-1.0 if cues['thing'] > 0 else 0.0)
            self.person_lo = max(-4.0, min(6.0, P.CAM_FORGET * self.person_lo + step))
        if cues is not None and cues.get('lateral') is not None:
            self.lateral = cues['lateral']

    def probability(self):
        lo = P.PRIOR_LOGODDS + self.radar_lo + self.cam_lo
        return 1.0 / (1.0 + math.exp(-lo))

    def cls(self, p=1.0):
        # 'person' needs the accumulated person evidence AND a confident object; a low-confidence row stays 'obstacle'
        return 'person' if (self.person_lo > 2.0 and p >= P.PERSON_MIN_P) else 'obstacle'

    def sources(self):
        return 'radar+camera' if self.cam_frames > 0 else 'radar'


class CameraOnly:
    """Persons on the track that no confirmed radar track explains. Strict on purpose: the radar sees anything
    solid on the track within camera range, so a camera-only object must be seen consistently for a while."""
    MIN_H_PX = 20
    MAX_LAT_M = 1.5
    BIN_M = 6.0
    NEED_HITS = 10           # of the last 12 frames (~2.4 s)

    def __init__(self):
        self.cands = {}          # key -> dict(s, hits(list of bool), n)
        self.next_id = 0
        self._dbg = []

    def update(self, blobs, odo_exp, odo_now, radar_s):
        seen = set()
        for b in blobs:
            if b['h'] < self.MIN_H_PX or abs(b['lat']) > self.MAX_LAT_M:
                continue
            s = b['Z'] + odo_exp
            # a radar object explains the blob if it is within the range uncertainty of a foot-row range
            # (horizon jitter 2 sd -> 2*sd*Z^2/F metres) or the usual gate
            g = max(10.0, 0.05 * b['Z'], 2 * P.HORIZON_SD_PX * b['Z'] ** 2 / P.F_TIMES_H)
            if any(abs(s - rs) < g for rs in radar_s):
                continue
            key = None
            for k, c in self.cands.items():           # same candidate if within the foot-row range uncertainty
                if abs(c['s'] - s) < max(self.BIN_M, g):
                    key = k; break
            if key is None:
                key = self.next_id; self.next_id += 1
                self.cands[key] = dict(s=s, hits=[], lat=b['lat'])
            c = self.cands[key]
            c.setdefault('hist', []).append(s)
            c['hist'] = c['hist'][-15:]
            c['s'] = float(np.median(c['hist']))           # median of recent foot-row estimates (robust to outliers)
            c['lat'] = b['lat']
            seen.add(key)
        rows = []
        for k in list(self.cands):
            c = self.cands[k]
            c['hits'] = (c['hits'] + [k in seen])[-12:]
            if not any(c['hits'][-6:]):
                del self.cands[k]; continue
            if sum(c['hits']) >= self.NEED_HITS:
                rng = c['s'] - odo_now
                if rng > 0:
                    rows.append({'object_id': f'c{k}', 'class': 'person', 'range_m': round(rng, 2),
                                 'confidence': 0.6, 'sources': 'camera', 'lateral_m': round(c['lat'], 2)})
        self._dbg = [dict(id=f'c{k}', s=c['s'], hits=sum(c['hits'])) for k, c in self.cands.items()]
        return rows

    def debug(self):
        return self._dbg
