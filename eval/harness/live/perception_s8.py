"""Live entry point for inject.py: the step-8 configuration v29_s8r (clean LLR tables; rows with a hole are named from a crop with a thin red
ellipse fitted to the hole; confidences from the plain crop). Everything else is live/perception_s7.py (real segmenter and CLIP, no cache;
side file LIVE_SIDE). Another variant: S7_VARIANT=...
    python inject.py --solution eval/harness/live/perception_s8.py --package <ride package> --out results.csv"""
import os

os.environ.setdefault('S7_VARIANT', 'v29_s8r')
from perception_s7 import Perception  # noqa: E402,F401
