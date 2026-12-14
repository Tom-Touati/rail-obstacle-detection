"""'Name verify': a thing name that dino.txt gives a track is checked against dino.txt's own PATCH-LEVEL map of that name in the namer's crop
(the patch tokens of the same crop; no other network).
  map      per patch: cosine with the name's prompt (patch-aligned half) minus the best cosine with a background prompt, 3 x 3 patch mean
  region   inside a connected set of >= 2 patches above the level: each part above half of the set's own peak over the level; foot = lower edge,
           height and width in metres at the track's range
  agrees   LOCATION: a region whose columns come within 0.6 m of the track's foot point and whose foot is within 1.5 patches + 2 picture rows of it;
           SHAPE: its height and width are plausible for the name (SHAPE: reasoned real sizes, each bound widened by one patch; a name
           without an entry needs the location only)
  level    out/step39/namemap_levels.json: per name, for places under / from 20 px per metre, the 95th percentile of the map's maximum around
           the place over pictures of EXTERNAL places with nothing on them (clear track of RailGoerl24 recordings 54 and 55, the empty switch
           echo of 54; 'r54' / 'r55' leave that recording out). Made offline by namemap.py levels (branch exp/name-verify, step 39); the ride
           never sets it.
  used     by all30.py (option nmap) for votes other than 'person' at NM_MIN_S px per metre and larger."""
import json, os

import cv2
import numpy as np

LOC_U, HALF = 0.6, 0.5
SHAPE = {'person': [(1.2, 2.2, 0.0, 1.2), (0.0, 0.9, 1.0, 2.2)], 'tripod': [(0.9, 2.0, 0.0, 1.4)], 'bicycle': [(0.3, 1.4, 0.8, 2.2)], 'box': [(0.0, 1.0, 0.0, 1.2)], 'gate': [(0.5, 2.5, 2.0, 99.0)],
         'ladder': [(0.0, 1.0, 1.5, 99.0), (1.5, 99.0, 0.0, 1.5)], 'wheelchair': [(0.6, 1.4, 0.4, 1.3)], 'branch': [(0.0, 1.0, 0.5, 3.0)]}      # (height low, high, width low, high) m


def regions(d, L, s):
    """regions of map d above level L in the crop of a foot s px per metre large: dv = foot below (+) / above (-) the expected foot row,
    gap = columns' distance from the foot point, h, w (all metres at the range), peak; and the foot-row tolerance (m)"""
    side = max(24.0, 2.8 * s); pp = side / d.shape[0]; mpp = pp / s; fx = (side / 2) / pp; fy = (s + side / 2) / pp; out = []
    nl, lab, st, _ = cv2.connectedComponentsWithStats((d > L).astype(np.uint8), connectivity=8)
    for j in range(1, nl):
        if st[j][4] < 2: continue
        pk = float(d[lab == j].max()); hm = (lab == j) & (d > L + HALF * (pk - L))
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(hm.astype(np.uint8), connectivity=8)
        for i in range(1, n2):
            x, y, w, h, a = st2[i]
            out.append(dict(dv=(y + h - fy) * mpp, gap=max(0.0, x - fx, fx - (x + w)) * mpp, h=h * mpp, w=w * mpp, peak=float(d[lab2 == i].max()), mpp=mpp))
    return out, 1.5 * pp / s + 2.0 / s


class NameMap:
    def __init__(self, names, src=None):
        L = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'step39', 'namemap_levels.json'), encoding='utf-8')); self.names = list(names)
        self.L = L['levels'].get({'rg54': 'r54', 'rg55': 'r55'}.get(src, 'all'), L['levels']['all'])

    def check(self, P, name, s):
        """P = the (16, 16, prompts) patch scores of dtxt30.cut's crop of a track whose foot is s px per metre large -> (agrees?, the located region or None)"""
        lv = self.L.get(name)
        if lv is None or lv[0 if s < 20 else 1] is None: return None, None
        nc = len(self.names); P = P.astype(np.float32); d = cv2.blur(P[..., self.names.index(name)] - P[..., nc:].max(-1), (3, 3), borderType=cv2.BORDER_REPLICATE)
        R, tol = regions(d, lv[0 if s < 20 else 1], s); near = [r for r in R if r['gap'] <= LOC_U and abs(r['dv']) <= tol]
        if not near: return False, None
        loc = max(near, key=lambda r: r['peak'])
        if name not in SHAPE: return True, loc
        e = loc['mpp']; return any(a - e <= loc['h'] <= b + e and c - e <= loc['w'] <= d_ + e for a, b, c, d_ in SHAPE[name]), loc

    def other(self, P, name, s):
        """the thing name other than `name` and 'person' whose map agrees at the place, the clearest one (peak over its level), or None"""
        best = None
        for q in self.names:
            if q in (name, 'person') or q not in SHAPE: continue
            ok, loc = self.check(P, q, s)
            if ok and (best is None or loc['peak'] - self.L[q][0 if s < 20 else 1] > best[0]): best = (loc['peak'] - self.L[q][0 if s < 20 else 1], q)
        return best[1] if best else None
