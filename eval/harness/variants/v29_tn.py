"""Development twin (solution's own masks): track + naming, crops from the half-size frame."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_tn'
    track, naming = True, dict(res=0.5)
