"""v42ph = v42p (variants/v42p.py; the harness form of v41jh below) in the HARNESS, with stored RailSem19 whole-frame outputs instead of the live RailSem19 network (v41j metrics, 14 Dec).
The live entry eval/harness/live/perception_v41j.py = the solution's Mapillary path with camera.M2FSegmenter replaced by rs19_seg.RS19Segmenter
(RS19_HYBRID=1 RS19_NOHUMAN=1 RS19_KEEP=1; the far crop keeps its own Mapillary network) + variant v41j + fix_v41i.Gate on the output rows.
Here the same pieces come from disk (eval/rail_models/rs19_store.py wrote them with that segmenter, same weights, same fp16 path):
    labels / rail   the segmenter's two outputs (read by base.read through `masks`, a path relative to DATA/masks)
    human / railc   rs19_seg.LAST['human'] / ['railc'] of the same picture (all30.Layer.human_bodies / cuts_rails read sys.modules['rs19_seg'].LAST)
and the camera-only output gate of the live entry (a camera-only id only after 5 pictures in a row, only at >= 28 m) is applied to the rows.
RS19_STORE = the store folder (default ~/night_metrics/rs19). Ablations: A30_<name>=<json> as for every all30 variant; V41J_GATE=0 drops the gate."""
import collections, os, sys, types

import cv2
import numpy as np

from common import DATA
from variants.v42p import Variant as V41j

STORE = os.path.expanduser(os.environ.get('RS19_STORE', '~/night_metrics/rs19'))


class Variant(V41j):
    name = 'v42ph'
    masks = os.path.relpath(STORE, os.path.join(DATA, 'masks'))

    def version(self):
        return super().version() + ('-nogate' if os.environ.get('V41J_GATE', '1') != '1' else '')

    def load(self, seg='none'):
        r = super().load(seg)
        if 'rs19_seg' not in sys.modules: sys.modules['rs19_seg'] = types.SimpleNamespace(LAST={})
        s0, f0 = self.start, self.frame

        def start(pk):
            s0(pk); self._run = collections.defaultdict(int); self._prev = set()

        def frame(f):
            g = lambda k: cv2.imread(os.path.join(STORE, k, f['key'] + '.png'), cv2.IMREAD_GRAYSCALE)
            hm, rc = g('human'), g('railc'); L = sys.modules['rs19_seg'].LAST
            L.update(human=None if hm is None else hm > 127, railc=rc, n=L.get('n', 0) + 1)
            rows, ms = f0(f)
            if os.environ.get('V41J_GATE', '1') == '1':                                    # fix_v41i.Gate on the harness rows
                cur = {x['id'] for x in rows if 'radar' not in x['sources']}
                for i in cur: self._run[i] = self._run[i] + 1 if i in self._prev else 1
                self._prev = cur; rows = [x for x in rows if 'radar' in x['sources'] or (self._run[x['id']] >= 5 and x['range_m'] >= 28.0)]
            return rows, ms
        self.start, self.frame = start, frame
        return r
