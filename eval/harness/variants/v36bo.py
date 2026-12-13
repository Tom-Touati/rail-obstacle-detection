"""v36b with the two camera-only detectors OFF (latency test of branch exp/switch-span-lat): no DINOv3 strip detector (all30 key dino: no strip regions, no k-NN
store, no 'a thing' share for the namer's second rule) and no rail-hole layer (V26_BLOB=0 and its Kalman tracker off: the layer is not computed at all, so the
second track axis that guards the opening of camera-only tracks is gone too). dino.txt names, the whole-frame pieces and the far crop stay."""
from variants import v36b


class Variant(v36b.Variant):
    name = 'v36bo'
    track = False
    env = {**v36b.Variant.env, 'V26_BLOB': '0'}
    all30 = dict(v36b.Variant.all30, dino=False, holes=False)
