"""Step 9: v29_s9opc + v25's far crop (newest crop only)."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9opcg'
    masks = 'own'
    env = {**S8R.env, 'V25_CROP': '1'}
    stages = {**S8R.stages, 'farcrop': ['crop25.FarCrop.__call__']}                 # timed as its own stage
    person9 = dict(level=2.0, seg=True, clip=True)

