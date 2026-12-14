"""Night 2, v41j = v38i run with the hybrid segmenter (eval/harness/live/perception_v41j.py) + three reasoned changes, none fitted to the ride:
EDGE_PX   the infrastructure map converts the band width to metres after removing the band's constant mask-edge width c_px, measured label-free for
          the RailSem19 segmenter exactly as solution/band_width.json was for Mapillary (eval/rail_models/rs19_band_width.json, ride frames 0-449,
          no labels). Without it a 4-6 px far band (RailSem19 reaches 300-1000 m) reads > 1.35 track widths: a false 'wedge' everywhere far ahead.
foot_route a candidate (body or hole) whose foot range is within sigma = max(5 m, 2 Z^2 / F) of a listed echo never opens a camera-only track.
sw2       an echo at a switch gets exactly two words: 'object on switch' once a detection above its detector's external level (far peak 0.025;
          a segmenter piece / steady hole / strip region at their existing levels) is foot-matched (raw w >= 0.5) on 3 of the last 5 pictures, else
          'empty switch'. Words move forward only; the confidence is untouched (user rule, 14 Dec).
Round 2 (14 Dec, reasoned, none fitted; round 1 = A30_hconf=false A30_hole_rails=false A30_span_edge=false and RS19_KEEP=0):
hconf      RailSem19 'human' pieces of the whole frame are person bodies only where the far crop's Mapillary person map confirms them (all30.Layer.human_bodies:
           a far peak > 0.025 within the foot sigma and the seg/far column rule, this or the previous picture, or a far map value > 0.025 inside the piece).
           Nearer than 200 m (the far crop's lower limit) RailSem19 has no external-data level of its own (not measured): there a piece never counts.
hole_rails a camera-only hole must cut BOTH running rails: RailSem19 rail-head class < 0.5 at both rail lines (+-0.7535 m, standard gauge) on half of its foot rows.
span_edge  the switch span map (span38.SpanMap, span_shape, the source of 'at a switch' with the infra map tag) reads the band width after removing EDGE_PX."""
import json, os
from variants.v38i import Variant as V38i
_BW = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'rail_models', 'rs19_band_width.json'), encoding='utf-8'))


class Variant(V38i):
    name = 'v41j'
    all30 = {**V38i.all30, 'EDGE_PX': _BW['c_px'], 'foot_route': True, 'sw2': True, 'hconf': True, 'hole_rails': True, 'span_edge': True}
