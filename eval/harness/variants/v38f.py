"""Night 2, v38f = v38e + swword=True (wording only): an echo whose word is 'object at switch' becomes 'switch (nothing seen)' once the camera had a close, clear
look at its place and found nothing (reported range <= 150 m; the existing clear look of all30 step 6, as computed before sw_safe drops it, on 4 of the last 5
pictures; no camera support). Confidence, ids, ranges and sources are those of v38e. The numbers 150 m and 4 of 5 were given by the user, not tuned.
A30_swword=false gives v38e's rows exactly."""
from variants.v38e import Variant as V38e


class Variant(V38e):
    name = 'v38f'
    all30 = {**V38e.all30, 'swword': True}
