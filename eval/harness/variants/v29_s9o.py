"""Step 9: v29_s8r on the solution's own segmenter pass (the stored whole-frame masks) instead of the band pass: does the band model cost the workers' classification distance?"""
from variants.v29_s8r import Variant as S8R


class Variant(S8R):
    name = 'v29_s9o'
    masks = 'own'

