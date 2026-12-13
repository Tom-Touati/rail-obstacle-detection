"""Night 2, v38g2 = v38g with two changes after the first external read (x_rg11/12/13/46): (1) FOOT_HITONLY: only pictures in which some camera hit lies near
the echo count for the empty-switch word (a picture without any hit is no look: the real box / bicycles / lying person had no hit at 100-200 m and were worded
'switch (nothing seen)' by v38g); (2) FOOT_PI=False: a body whose foot fits (w >= 0.5) keeps its full ownership share (v38g scaled it by w, which cost the lying
person of 46 its lasting 0.68 from 217 to 75 m); weights below 0.5 still scale it. Evidence weights unchanged."""
from variants.v38g import Variant as V38g


class Variant(V38g):
    name = 'v38g2'
    all30 = {**V38g.all30, 'FOOT_HITONLY': True, 'FOOT_PI': False}
