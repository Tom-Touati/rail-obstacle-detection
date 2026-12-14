"""Night 2, v38i = v38f + foot='soft' (soft foot sharing, no smoother): each body's share for each visible echo is scaled by w_j / sum_k w_k,
w = exp(-0.5 (dZ / sigma)^2), dZ = foot range of the body - echo range, sigma = max(5 m, 2 Z^2 / F) (dZ/dv = -Z^2 / F, 2 rows of foot-row error; floor = the
5 m scoring gate); proportional, not winner-takes-all. The person-naming evidence (pp) stays unweighted; holes and strip regions are bound to one track, so
their share is 1. With one echo in view the share is 1. Words of v38f (swword_foot off); stab off (= v38h without the smoother). Reasoned, not fitted.
A30_foot=false gives v38f's rows exactly."""
from variants.v38f import Variant as V38f


class Variant(V38f):
    name = 'v38i'
    all30 = {**V38f.all30, 'foot': 'soft', 'stab': False, 'swword_foot': False}
