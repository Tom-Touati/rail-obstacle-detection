"""How much the track's grade (altitude change ahead) moves ground points in the image, compared with the
flat-ground model v = v_h + F/Z the solution uses. Hindsight (later INS path, offline only).
Prints, per range, the distribution over frames of (path row - flat row) in px and the equivalent range error."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC
F = LC.cal['f_times_h']['value']; VH = LC.cal['vanishing_point_px']['v']
out = {}
for i in range(0, len(LC.frames), 3):
    _, t, _ = LC.frames[i]
    for Z in (50, 100, 200, 300, 400, 600):
        uv = LC.project_s(t, Z)
        st = LC.ride.at(t - LC.LAT_MS)
        if uv is None or st['odo'] + Z > LC.ride.o_u[-1]:
            continue
        dv = uv[1] - (VH + F / Z)
        out.setdefault(Z, []).append((i, dv))
print('range  n   median dv px  p10  p90   |  range error of the flat model at median / p90 |dv|')
for Z, l in out.items():
    d = np.array([x[1] for x in l])
    zerr = lambda dvv: Z - F / (F / Z + dvv)
    print(f'{Z:5d} {len(d):4d}  {np.median(d):+6.1f}  {np.percentile(d,10):+6.1f} {np.percentile(d,90):+6.1f}  |  {zerr(np.median(d)):+6.1f} m  {abs(zerr(np.percentile(np.abs(d),90))):6.1f} m')
# by ride segment for 200 m
for lo, hi in ((0, 200), (200, 450), (450, 600), (600, 778)):
    d = np.array([x[1] for x in out[200] if lo <= x[0] < hi])
    if len(d): print(f'frames {lo}-{hi}: dv at 200 m median {np.median(d):+.1f} px')
