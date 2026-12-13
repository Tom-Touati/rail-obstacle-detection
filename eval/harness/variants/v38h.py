"""Night 2, v38h = v38s + foot='soft': each body's share for each echo is scaled by w_j / sum_k w_k over the visible echoes, w = exp(-0.5 (dZ / sigma)^2),
sigma = max(5 m, 2 Z^2 / F) as in v38g (proportional, not winner-takes-all); the person-naming evidence (pp) stays unweighted; holes and strip regions are
bound to one track, so their share is 1. Words of v38f (swword_foot off). Nothing fitted."""
from variants.v38s import Variant as V38s


class Variant(V38s):
    name = 'v38h'
    all30 = {**V38s.all30, 'foot': 'soft'}
