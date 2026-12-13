"""Night 2, v38g = v38f + foot=True + swword_foot=True. Every camera hit near an echo (segmenter / far-crop body, rail hole, strip-detector region) is
weighted by how far its FOOT range Z_foot = F / (v_foot - beta - v_h) lies from the echo's range: w = exp(-0.5 (dZ / sigma)^2), sigma = max(5 m, Z^2 / F * 2 px)
(2 rows of foot-row error, floored at the 5 m scoring gate; F = the calibration's f*h). A body counts only for the echo it fits best (0 for the others).
The camera term uses the weighted evidence; radar term and sw_safe as v38f. Word: an echo at 'object at switch' whose best foot weight stays below 0.5 on 4 of
the last 5 pictures in which the camera resolves the place (sigma <= 25 m, i.e. Z <= ~364 m) becomes 'switch (nothing seen)'; foot-matched evidence (w >= 0.5)
on 3 of the last 5 later moves it to 'object on switch'. 0.5, 4/5, 3/5, 25 m, 2 px, 5 m given or reasoned, not tuned."""
from variants.v38f import Variant as V38f


class Variant(V38f):
    name = 'v38g'
    all30 = {**V38f.all30, 'foot': True, 'swword_foot': True}
