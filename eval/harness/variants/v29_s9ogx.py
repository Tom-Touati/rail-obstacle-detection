"""Step 9: v29_s9og + one crop person counts for one radar track by a wider 'same person' test (same column, any vertical overlap; the better foot fit keeps it)."""
from variants.v29_s9og import Variant as B


class Variant(B):
    name = 'v29_s9ogx'
    far_excl = True
