"""Step 9: v29_s8r + v25's far crop with the stack of 3 aligned past crops."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9gs'
    env = {**S8R.env, 'V25_CROP': '1', 'V25_STACK': '1'}
    stages = {**S8R.stages, 'farcrop': ['crop25.FarCrop.__call__']}                 # timed as its own stage

