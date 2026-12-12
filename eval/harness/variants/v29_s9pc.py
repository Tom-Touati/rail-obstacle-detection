"""Step 9: v29_s9p + CLIP's person-prompt ensemble on the row's averaged embedding as one more term."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9pc'
    person9 = dict(level=2.0, seg=True, clip=True)

