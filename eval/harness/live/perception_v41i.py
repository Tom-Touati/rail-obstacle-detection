"""v41i = v38i + the hybrid segmenter of v41h2: RailSem19 Mask2Former on the whole frame (RailSem19 'human' off, RS19_NOHUMAN=1),
the original Mapillary Mask2Former in the 4x far crop (RS19_HYBRID=1). Study only (RailSem19 weights CC BY-NC-SA, non-commercial).
    python inject.py --solution eval/harness/live/perception_v41i.py --package <ride> --out <folder>/results.csv
V41I_FIX=1 adds the camera-only persistence gate (see runs/night2/k_v41i.md)."""
import os
os.environ.setdefault('V30_VARIANT', 'v38i'); os.environ.setdefault('RS19_HYBRID', '1'); os.environ.setdefault('RS19_NOHUMAN', '1')
from perception_v41e import Perception  # noqa: E402,F401
