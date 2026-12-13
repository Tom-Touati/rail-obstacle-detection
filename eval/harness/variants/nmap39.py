"""Night 2, 'name verify' (the user's idea): a thing name that dino.txt gives a track is checked against dino.txt's own PATCH-LEVEL map of that name in
the namer's crop (the patch tokens of the forward pass the namer makes anyway: no further network call in a live run).
  map      per patch: cosine with the name's prompt (patch-aligned half) minus the best cosine with a background prompt, 3 x 3 patch mean
  region   a connected set above the level, cut at half of its own peak height; its foot = lower edge, height and width in metres at the track's range
  agrees   LOCATION: a region whose columns come within 0.6 m of the track's foot point and whose foot is within 1.5 patches + 2 picture rows of it;
           SHAPE: its height and width are plausible for the name (namemap_tables.SHAPE: reasoned real sizes, each bound widened by one patch; a name
           without an entry needs the location only)
  level    out/step39/namemap_levels.json (namemap.py levels): per name, for places smaller / larger than 20 px per metre, the 95th percentile of the
           map's maximum around the place over pictures of EXTERNAL places with nothing on them (clear track of recordings 54 and 55, the empty
           switch echo of 54); when one of these two recordings is played, the level comes from the other one. The ride never sets it.
  used     variants/all30.py, option nmap ('strict' / 'swap'), for votes other than 'person' at NM_MIN_S px per metre and larger (X: the offline tables
           runs/night2/v_namemap_tables.md: compact things are confirmed from 20-40 px per metre, nothing flat beyond; a standing worker is not
           confirmed at any size, so the person class is never asked)
Study and numbers: namemap.py, namemap_tables.py, namemap_report.py. Never reads evaluate.py."""
import json, os, sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import namemap_tables as T


class NameMap:
    def __init__(self, names, src=None):
        L = json.load(open(os.path.join(ROOT, 'out', 'step39', 'namemap_levels.json'), encoding='utf-8')); self.names = list(names)
        self.L = L['levels'].get({'rg54': 'r54', 'rg55': 'r55'}.get(src, 'all'), L['levels']['all'])

    def check(self, P, name, s):
        """P = the (16, 16, prompts) patch scores of dtxt30.cut's crop of a track whose foot is s px per metre large -> (agrees?, the located region or None)"""
        side = max(24.0, 2.8 * s); m = dict(forms={'n28': [0, (0.0, 0.0, side)]}, u=side / 2, v=s + side / 2, s=s); lv = self.L.get(name)
        if lv is None or lv[0 if s < 20 else 1] is None: return None, None
        R = T.regions(T.dmap(P, name, self.names), lv[0 if s < 20 else 1], m, 'n28', fh=(1.0, 0.0)); loc = T.located(R, m, 'n28')
        if loc is None: return False, None
        ok = T.shape_ok(loc, name); return (True if ok is None else bool(ok)), loc

    def other(self, P, name, s):
        """the thing name other than `name` and 'person' whose map agrees at the place, the clearest one (peak over its level), or None"""
        best = None
        for q in self.names:
            if q in (name, 'person') or q not in T.SHAPE: continue
            ok, loc = self.check(P, q, s)
            if ok and (best is None or loc['peak'] - self.L[q][0 if s < 20 else 1] > best[0]): best = (loc['peak'] - self.L[q][0 if s < 20 else 1], q)
        return best[1] if best else None
