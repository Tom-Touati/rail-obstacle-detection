"""Step 9: v29_s9pc on the solution's own segmenter pass."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9opc'
    masks = 'own'
    person9 = dict(level=2.0, seg=True, clip=True)

