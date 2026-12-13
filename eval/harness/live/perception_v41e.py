"""v41e = v38e with the Mapillary Mask2Former replaced by the RailSem19 Mask2Former (eval/rail_models/rs19_seg.py), live as perception_v30.
    V30_VARIANT=v38e python inject.py --solution eval/harness/live/perception_v41e.py --out <folder>/results.csv
Everything that read the Mapillary label map (track band, person pieces, far crop, holes) now reads RailSem19 classes mapped to Mapillary ids."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'rail_models'))
os.environ.setdefault('V30_VARIANT', 'v38e')
import importlib
import rs19_seg
import perception_v30 as P30
from variants import base

_load = base.Variant.load


def load(self, seg='none'):                     # after the solution's modules are imported, its camera.M2FSegmenter becomes the RailSem19 one
    r = _load(self, seg); sys.modules['camera'].M2FSegmenter = rs19_seg.RS19Segmenter; return r


base.Variant.load = load
Perception = P30.Perception
