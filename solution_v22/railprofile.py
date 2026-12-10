"""v22: fixed-length rail profile, local noise level (spatial, then exponential moving statistic) and the significance test
that decides whether a blob is called (eval/out/blob_study_prereg.md section 4, D1-D4; DECISIONS #57).

Positions: N_POS = 24 pixel sizes hp_k = 8 * 20^(k / 23) px of a 1.7 m person (8-160 px, log-spaced). The profile is indexed
by pixel size, not by range, because that is what is comparable between cameras (the ride's camera sees ~1000 m, RailGoerl24's
~200 m). For every position and category c in {thing (any blob), person (person-labelled blob)}: occupancy (does a candidate
blob fit the window of that position), the clutter rate of the neighbourhood, and its exponential moving mean and variance.

Noise level of position k in one frame: n_c(k) = mean occupancy over positions j with 5 <= |j - k| <= 12 (positions within 4
are skipped: a gate window spans up to +-40 % of range at far ranges, so the query's own object would sit in them), shrunk to
the external clear-track rate pi0 of the tier of k by PSEUDO pseudo-positions. Over time the mean and the variance of that
value are updated with weight alpha = 1 - exp(-dt / TAU_S) (frame-rate independent); the upper noise level is
pi^ = mean + sqrt(variance + binomial variance of the frame).

A blob is called in category c iff ln(p1_c(tier) / pi^_c(k)) >= L_MIN, p1 the share of external real persons that show such
a blob at that pixel size (solution_v22/blob_gate.json, prepared by eval/make_blob_gate.py from external data only).
"""
import json
import math
import os

import numpy as np

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
N_POS = 24
HP_LO, HP_HI = 8.0, 160.0
J_NEAR, J_FAR = 5, 12            # neighbours used: 5 <= |j - k| <= 12
J_MIN = 4                        # at least this many neighbours, else the prior alone
PSEUDO = 4.0                     # pseudo-positions of the prior
TAU_S = 3.0                      # time constant of the moving statistic (s)
L_MIN = float(os.environ.get('PERCEPTION_GATE_LMIN', '1.0'))   # evidence a called blob must be worth (nats); env: variant runs only
FAIL_ROWS = 40                   # fewer valid band rows than this = failed mask
FILL_MAX_FRAMES = 10             # a failed frame reuses the last good band for at most this many frames

_G = json.load(open(os.path.join(HERE, 'blob_gate.json'), encoding='utf-8'))
_TIERS = _G['tiers']
HP_K = HP_LO * (HP_HI / HP_LO) ** (np.arange(N_POS) / (N_POS - 1))


def tier_of_hp(hp):
    t = 0
    for k, e in enumerate(_TIERS):
        if hp >= e:
            t = k
    return t


_TIER_K = np.array([tier_of_hp(h) for h in HP_K])
_PI0 = np.array([[_G['pi0_thing'][t] for t in _TIER_K], [_G['pi0_person'][t] for t in _TIER_K]])   # (2, N)
_NB = []                                                                                           # neighbour index lists
for _k in range(N_POS):
    _NB.append([j for j in range(N_POS) if J_NEAR <= abs(j - _k) <= J_FAR])


class RailProfile:
    def __init__(self, tau_s=TAU_S):
        self.tau = tau_s
        self.mu = None
        self.var = None
        self.t_prev = None
        self.occ = np.zeros((2, N_POS))
        self.pi_hat = _PI0.copy()
        self.updates = 0

    def occupancy(self, view):
        occ = np.zeros((2, N_POS))
        for k in range(N_POS):
            Z = P.F_PX * P.PERSON_H_M / HP_K[k]
            cs = view.candidates(Z)
            if cs:
                occ[0, k] = 1.0
                if any(c['person_frac'] >= 0.5 for c in cs):
                    occ[1, k] = 1.0
        return occ

    def update(self, view, t_ms):
        """Read the profile of this frame and move the noise statistic. Returns the profile occupancy (2, N_POS)."""
        occ = self.occupancy(view)
        pit = np.empty((2, N_POS)); vsp = np.empty((2, N_POS))
        for k in range(N_POS):
            nb = _NB[k]
            if len(nb) >= J_MIN:
                J = len(nb)
                n = occ[:, nb].mean(1)
                pit[:, k] = (J * n + PSEUDO * _PI0[:, k]) / (J + PSEUDO)
                vsp[:, k] = pit[:, k] * (1 - pit[:, k]) / (J + PSEUDO)
            else:
                pit[:, k] = _PI0[:, k]; vsp[:, k] = 0.0
        if self.mu is None or self.tau <= 0 or self.t_prev is None:
            self.mu, self.var = pit.copy(), np.zeros_like(pit)
        else:
            dt = max(0.0, (t_ms - self.t_prev) / 1000.0)
            a = 1.0 - math.exp(-min(dt, 10.0) / self.tau)
            d = pit - self.mu
            self.mu = self.mu + a * d
            self.var = (1 - a) * (self.var + a * d * d)
        self.t_prev = t_ms
        self.occ = occ
        self.pi_hat = np.clip(self.mu + np.sqrt(self.var + vsp), 0.0, 1.0)
        self.updates += 1
        return occ

    def position(self, hp):
        k = int(round(math.log(max(hp, 1e-6) / HP_LO) / math.log(HP_HI / HP_LO) * (N_POS - 1)))
        return max(0, min(N_POS - 1, k))

    def flags(self, hp):
        """(pass_thing, pass_person, pi_thing, pi_person) for a query whose person height is hp px."""
        k = self.position(hp)
        t = tier_of_hp(hp)
        pt, pp = float(self.pi_hat[0, k]), float(self.pi_hat[1, k])
        ok_t = pt <= 0.0 or math.log(_G['p1_thing'][t] / pt) >= L_MIN
        ok_p = pp <= 0.0 or math.log(_G['p1_person'][t] / pp) >= L_MIN
        return bool(ok_t), bool(ok_p), pt, pp


def usable(view):
    """D1: a band with at least FAIL_ROWS valid rows."""
    return int(np.isfinite(view.centre).sum()) >= FAIL_ROWS
