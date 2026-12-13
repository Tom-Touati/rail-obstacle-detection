"""Night 2, v38s = v38f + stab=True: stability smoother on the published confidence (log-odds). Rises as before (at most UP = 0.6 per picture);
falls at most DOWN / (1 + n_stable / STAB_N) per picture, n_stable = pictures the confidence stayed within +-0.05 of its anchor level (a larger change
resets it and sets a new anchor). STAB_N = 10 pictures (2 s): a person stepping off the track (1.5-2 m at walking pace) takes 1-2 s, so after 2 s of
steady confidence the fall halves, and a real departure (a change > 0.05) restores the full rate at once. Reasoned, not fitted."""
from variants.v38f import Variant as V38f


class Variant(V38f):
    name = 'v38s'
    all30 = {**V38f.all30, 'stab': True}
