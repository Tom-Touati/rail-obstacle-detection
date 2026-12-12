"""Step 9: v29_s8r + v25's far crop (second, x4 zoomed segmenter look at the corridor of each radar track 200-700 m ahead; newest crop only)."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9g'
    env = {**S8R.env, 'V25_CROP': '1'}
    stages = {**S8R.stages, 'farcrop': ['crop25.FarCrop.__call__']}                 # timed as its own stage

