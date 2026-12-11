"""n10: far-crop evidence that is carried over time (v25 recomputed it in every frame, so the alarm came and went).
Switches (environment, 0 / 1, default 0 = v25 exactly): N10_CARRY (running average of the crop evidence per object), N10_OWNER (when several echoes claim one body: the nearest
echo whose expected height fits the body, averaged over time, gets it; v25 took the best foot row of each single frame), N10_EYE (the better of the two camera
views counts, and a whole frame that cannot see a person of this size gives no "nothing there" evidence). Recommended: N10_CARRY=1 N10_OWNER=1 N10_WIDTH_OFF_PX=20 (confidence.py), N10_EYE=0.
All need V25_CROP=1 V25_STACK=1.
Numbers: far10.json (eval/n10/make_table.py; score steps and detection rates from the DEV half of v25's FAR windows). Protocol: eval/out/n10_plan.md."""
import json
import math
import os

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
CARRY, EYE, OWNER, ALARM, MAP = (os.environ.get(k, '0') == '1' for k in ('N10_CARRY', 'N10_EYE', 'N10_OWNER', 'N10_ALARM', 'N10_MAP'))
T = json.load(open(os.path.join(HERE, 'far10.json'), encoding='utf-8'))
T.update(json.loads(os.environ.get('N10_OVERRIDE', '{}')))            # evaluation only


def tier(hp):
    return sum(hp >= e for e in T['hp_edges'])


def llr(fc, z):
    """Evidence of one look for "an object stands here". Input curve T['curve']: 'steps' = own score steps per pixel height (DEV far windows);
    'n6' / 'n6m3' = the graded curve of experiment N6 (1000 new clear places) on the newest crop / on the mean of 3; 'v25' = v25's yes / no step."""
    c, hp = T['curve'], fc['hp']
    if c == 'steps':
        return T['llr'][tier(hp)][sum(fc['one'] > e for e in T['score_edges'])]
    if c == 'v25':
        return T['v25_yes'] if fc['score'] > T['v25_threshold'] else T['v25_no']
    q = T['n6']['3' if c == 'n6m3' else '1']['near' if z < 450 else 'far']; x = math.log(max(fc['score'] if c == 'n6m3' else fc['one'], 1e-9)); X, Y = q['ln_score'], q['llr']
    i = next((i for i, e in enumerate(X) if x < e), len(X)); v = Y[0] if i == 0 else Y[-1] if i == len(X) else Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1])
    return min(T['cap'], math.log(0.5 * math.exp(v) + 0.5))            # object = half person, half a thing that the crop scores like a clear place


class Fit:
    """How well the body seen at each echo fits that echo (foot row, height), averaged over the frames in which the crop saw one."""
    def __init__(self):
        self.s = {}

    def rank(self, tid, score, geo, hp, tol):
        """smaller = fits better. T['owner']: 'fit' = averaged foot row + size, 'size' = averaged size only, 'near' = the nearest echo (largest expected person),
        'nearfit' = the nearest echo whose averaged size fits within size_ok, else the best size"""
        n, v, h = self.s.get(tid, (0.0, 0.0, 0.0))
        if score > T['fit_score']:
            g = 1.0 - 1.0 / T['fit_memory']; n, v, h = g * n + 1, g * v + geo[0], g * h + math.log(geo[2] / hp) - T['size_bias']; self.s[tid] = (n, v, h)
        if T['owner'] == 'near':
            return -hp
        if T['owner'] == 'nearfit':
            return 9.0 if not n else -hp if abs(h / n) <= T['size_ok'] else abs(h / n)
        return (abs(v / n) / tol if T['owner'] == 'fit' else 0.0) + T['size_weight'] * abs(h / n) if n else 9.0


def update(b, fc, cues, z):
    """One frame for one object, after the radar and whole-frame updates; returns the probability (before floor and map rules)."""
    g = 1.0 - 1.0 / T['memory']; a = getattr(b, 'crop_avg', 0.0)
    if fc is None:                                         # not looked at (nearer than 200 m, too many objects): fades to "unknown"
        a *= 1.0 - 1.0 / T['idle_memory']
    elif fc['denied']:                                     # a person is there, but the place belongs to another echo
        a = {'hold': a, 'fade': g * a, 'low': g * a + (1 - g) * llr(dict(fc, one=0.0, score=0.0), z)}[T['denied']]
    else:
        a = g * a + (1 - g) * llr(fc, z)
    b.crop_avg = a; crop = T['gain'] * a
    if EYE:
        hp = P.F_PX * P.PERSON_H_M / max(z, 1.0)
        if hp <= T['blind_max_hp']:                        # sizes at which the detection rate of the whole frame was measured
            b.cam_lo = max(b.cam_lo, T['blind_floor'][tier(hp)])
        cam = max(b.cam_lo, crop) if max(b.cam_lo, crop) > 0 else b.cam_lo + min(0.0, crop)
    else:
        cam = b.cam_lo + crop
    if fc is not None and fc['term'] > 0 and not (cues is not None and cues['person'] > 0):
        b.person_lo = min(6.0, b.person_lo + fc['term'] / 3.0)       # class evidence, unchanged from v25
    return 1.0 / (1.0 + math.exp(-(P.PRIOR_LOGODDS + b.radar_lo + cam)))


def hold(b, p):
    """Hysteresis on the alarm (T['hold_off'] > 0): after 5 alarm frames in a row the alarm stays until the confidence falls under hold_off."""
    if not T['hold_off']:
        return p
    b.on_run = getattr(b, 'on_run', 0) + 1 if p >= 0.3 else 0
    if b.on_run >= 5:
        b.held = True
    if p < T['hold_off']:
        b.held = False
    return max(p, 0.3) if getattr(b, 'held', False) else p


def map_applies(b, cues, fc):
    """Idea N18 (N10_MAP): the map's penalty (a bridge or switch is known here) ends for good once a camera body was credited to this echo in 3 of 5 frames."""
    h = b.body_hist = (getattr(b, 'body_hist', []) + [(cues is not None and cues['n_blobs'] > 0) or (fc is not None and fc['term'] > 0)])[-5:]
    b.body = getattr(b, 'body', False) or sum(h) >= 3
    return not (MAP and b.body)


def alarm(b, p):
    """Idea N16 (N10_ALARM): the alarm starts when 3 of the last 5 frames are above 50 % and ends after 2 s below 20 %. Rows: alarm = confidence 0.5 or more,
    caution = 0.3 to 0.49 (may flicker)."""
    if not ALARM:
        return p
    h = b.p_hist = (getattr(b, 'p_hist', []) + [p])[-10:]; on = getattr(b, 'alarm', False)
    b.alarm = not (len(h) == 10 and max(h) < 0.2) if on else sum(x > 0.5 for x in h[-5:]) >= 3
    return max(p, 0.5) if b.alarm else min(p, 0.49)
