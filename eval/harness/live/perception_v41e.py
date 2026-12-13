"""v41e = v38e with the Mapillary Mask2Former replaced by the RailSem19 Mask2Former (eval/rail_models/rs19_seg.py), live as perception_v30.
    V30_VARIANT=v38e python inject.py --solution eval/harness/live/perception_v41e.py --out <folder>/results.csv
RS19_HYBRID=1 (v41h): the far crop keeps the Mapillary network (its person map); only the whole-frame pass is RailSem19.
Everything that read the Mapillary label map (track band, person pieces, far crop, holes) now reads RailSem19 classes mapped to Mapillary ids."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'rail_models'))
os.environ.setdefault('V30_VARIANT', 'v38e')
import importlib
import rs19_seg
import perception_v30 as P30
from variants import base

_load = base.SolutionVariant.load


def load(self, seg='none'):                     # after the solution's modules are imported, its camera.M2FSegmenter becomes the RailSem19 one
    r = _load(self, seg); cam = sys.modules['camera']; cam.M2FSegmenter = rs19_seg.RS19Segmenter
    if os.environ.get('RS19_HYBRID') != '1': cam._person_lut[6] = True                     # the far crop's person weight of RailSem19 'human' (Mapillary 6 = Wall never occurs in the mapped labels)
    return r


base.SolutionVariant.load = load
Perception = P30.Perception
