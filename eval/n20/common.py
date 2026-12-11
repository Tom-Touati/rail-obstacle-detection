"""N20: the split by recording / place, shared by the builders."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'n6')]
if not hasattr(np, '_core'):                                               # pickles written under numpy 2, read under numpy 1
    sys.modules['numpy._core'] = np.core; sys.modules['numpy._core.multiarray'] = np.core.multiarray; sys.modules['numpy._core.numeric'] = np.core.numeric
HK = 4655.0 * 1.7
RGP = {}
for pl, ids in (('yard', [*range(6, 17), *range(38, 43), 49, 50, 51, 52, 56, 58, 59]), ('crossing', [*range(0, 6), *range(17, 21), *range(31, 38), 53]), ('moving', [54, 57]), ('container', [*range(21, 31), 55, 60]), ('curve', [*range(43, 49)])):
    for i in ids:
        RGP[i] = pl
SPLIT_R = dict(yard='train', crossing='dev', moving='dev', container='check', curve='check')
HELD = (7, 9)                                                              # yard clips whose persons are in v25's FAR CHECK: not used at all
SPLIT_O = {'3': 'train', '14': 'train', '16': 'train', '7': 'dev', '18': 'dev', '1': 'check', '9': 'check', '13': 'check', '15': 'check', '19': 'check', '20': 'check'}
ROW, HPX = [200, 237, 262, 300, 362, 412, 512, 562, 612], [12, 36, 55, 95, 152, 180, 243, 279, 310]
rg_hp = lambda v: float(np.interp(v, ROW, HPX))
CENTRE = dict(yard=645, crossing=644, container=642, curve=632); TILT = (11, 12, 13, 14, 42, 54, 55, 57, 59)     # clips filmed from another place or moving: no fixed track centre
BADTAG = ('lying', 'crouching', 'costume')
# ride places along the track (m, our own odometer). TRAIN: frames 0-449 looking at places up to 850 m; DEV: frames 0-449, places 880-1150 m; CHECK: frames from 450 on, places from 1180 m
RIDE = dict(train=(0, 450, 0, 850), dev=(0, 450, 880, 1150), check=(450, 778, 1180, 9999))


def rg_flag(b, tags, hp_row=None):
    """1 standing person, 2 ignore, 3 object"""
    if b['cls'] != 'person':
        return 3
    x0, y0, x1, y1 = b['box']; h = y1 - y0
    return 1 if not b['truncated'] and not any(t in tags for t in BADTAG) and 1.7 < h / max(1, x1 - x0) < 5 and h > .55 * rg_hp(y1) else 2
