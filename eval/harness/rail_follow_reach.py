"""python rail_follow_reach.py OUT_DIR PACKAGE... : how far our two main rails are followed per picture (both rails seen in >= 40 % of every 5 m
window from the bottom up), percentiles over the pictures, and the share of pictures reaching 100 / 150 / 200 m."""
import json, os, sys
import numpy as np
for p in sys.argv[2:]:
    H = json.load(open(os.path.join(sys.argv[1], 'h_%s.json' % p), encoding='utf-8'))['H']; zb = np.array([h['reach']['z_both'] for h in H if h.get('reach')]); zo = np.array([h['reach']['z_one'] for h in H if h.get('reach')])
    print('%-10s n %4d | both rails: p10 %5.0f  median %5.0f  p90 %5.0f  >=100 m %3.0f%%  >=150 m %3.0f%%  >=200 m %3.0f%% | one rail median %5.0f' % (
        p, len(zb), np.percentile(zb, 10), np.median(zb), np.percentile(zb, 90), 100 * (zb >= 100).mean(), 100 * (zb >= 150).mean(), 100 * (zb >= 200).mean(), np.median(zo)))
