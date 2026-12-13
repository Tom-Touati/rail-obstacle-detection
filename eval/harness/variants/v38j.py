"""Night 2, v38j = v38i + asymmetric EMA on the published confidence (A30_ema): rises unchanged (follow the target, at most +0.6 log-odds per picture);
falls L <- L + a (target - L), a = 1 - exp(-dt / tau), dt = 0.2 s, tau = 2 s (a = 0.095 per picture), still at most the existing 0.12 per picture.
tau = 2 s because a person stepping off the track takes 1-2 s, so a real departure still shows within about 2 s. No counter, nothing fitted.
A30_ema=false gives v38i's rows exactly."""
from variants.v38i import Variant as V38i


class Variant(V38i):
    name = 'v38j'
    all30 = {**V38i.all30, 'ema': True}
