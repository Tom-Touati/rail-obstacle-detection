"""Step 9: v29_s8r + person evidence fused over pictures (variants/person9.py): any segmenter person pixels of a consistent height at the row's distance."""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9p'
    person9 = dict(level=2.0, seg=True, clip=False)

