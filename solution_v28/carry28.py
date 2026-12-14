"""Part n10 (experiment N10, branch exp/n10-steady-alarm, unchanged numbers far10.json): far-crop evidence carried over time, and N10's own credit rule.
v25 worked the crop evidence out anew in every frame, so the alarm came and went. Here it is a running average per echo (15 frames, score steps fitted on outside pictures)."""
import json
import math
import os

import params as P

T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'far10.json'), encoding='utf-8'))


def tier(hp):
    return sum(hp >= e for e in T['hp_edges'])


def llr(hp, one):
    """Evidence of one look (score of the newest crop) for "an object stands here"."""
    return T['llr'][tier(hp)][sum(one > e for e in T['score_edges'])]


def carry(b, fc):
    """One frame for one object: the running average, in log-odds."""
    g = 1.0 - 1.0 / T['memory']; a = b.crop_avg
    if fc is None:                                         # not looked at (nearer than 200 m, too many objects): fades to "unknown"
        a *= 1.0 - 1.0 / T['idle_memory']
    elif fc['denied']:                                     # a person is there, but the place belongs to another echo
        a = g * a
    else:
        a = g * a + (1 - g) * llr(fc['hp'], fc['one'])
    b.crop_avg = a
    return T['gain'] * a


class Fit:
    """N10's credit rule: the nearest echo whose expected height fits the body, averaged over the frames in which the crop saw one, gets it."""
    def __init__(self):
        self.s = {}

    def rank(self, tid, score, dv, height, hp):
        n, v, h = self.s.get(tid, (0.0, 0.0, 0.0))
        if score > T['fit_score']:
            g = 1.0 - 1.0 / T['fit_memory']; n, v, h = g * n + 1, g * v + dv, g * h + math.log(height / hp) - T['size_bias']; self.s[tid] = (n, v, h)
        return 9.0 if not n else -hp if abs(h / n) <= T['size_ok'] else abs(h / n)
