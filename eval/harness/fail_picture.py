"""Step 7 picture of remaining failures: zoomed tiles around the truth object (or around an alarm row if the recording has no object there),
every row of the variant drawn at its range (green = alarm, grey = below), with class and confidence.
    python fail_picture.py VARIANT OUT.jpg package:frame[:words] ...      (real set, results of a --whole run)"""
import os, sys

import cv2
import numpy as np

os.environ.setdefault('HARNESS_SET', 'real')
from common import RES, load, package


def tile(v, pk, n, words, side=300):
    g = pk.get('geometry') or dict(F_PX=4655.0, V_H=355.3, U_VP=670.3, F_FOOT=10572.0); f = pk['frames'][n]       # the ride: tools/calib values
    im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
    rows = next((g_['rows'][n - g_['frames'][0]][0] for g_ in v['segments'] if g_['package'] == pk['name'] and g_['frames'][0] <= n <= g_['frames'][1]), [])
    objs = [(o['s'] - f['odo'], o.get('lat', 0.0), o['name']) for o in pk['objects'] if (o['frames'][0] <= n <= o['frames'][1] if o.get('frames') else 20 < o['s'] - f['odo'] < 600)]
    alarms = [r for r in rows if r['confidence'] >= 0.3]
    if words.startswith('!'):                                    # centre on the nearest alarm row not on a person, not on the object
        words = words[1:]; a = sorted([r for r in alarms if r['class'] != 'person'], key=lambda r: r['range_m']); objs_c = []
    else: a, objs_c = [], objs
    z0 = objs_c[0][0] if objs_c else (a[0]['range_m'] if a else alarms[0]['range_m'] if alarms else 60.0); lat0 = objs_c[0][1] if objs_c else float((a[0].get('lateral_m') or 0.0) if a else 0.0)
    vv = lambda z: g['V_H'] + g['F_FOOT'] / max(z, 1.0); uu = lambda z, lat: g['U_VP'] + g['F_PX'] * lat / max(z, 1.0)
    for r in rows:
        z = r['range_m']; y = int(vv(z)); x = int(uu(z, float(r.get('lateral_m') or 0.0))); c = (60, 190, 60) if r['confidence'] >= 0.3 else (190, 190, 190); w = int(max(6, g['F_PX'] * 1.6 / max(z, 1.0)))
        cv2.line(im, (x - w, y), (x + w, y), c, 1); cv2.putText(im, f"{r['class'][:12]} {100 * r['confidence']:.0f}%", (x + w + 2, y), cv2.FONT_HERSHEY_SIMPLEX, 0.35, c, 1, cv2.LINE_AA)
    for z, lat, nm in objs:
        y = int(vv(z)); x = int(uu(z, lat)); cv2.drawMarker(im, (x, y + 4), (60, 60, 235), cv2.MARKER_TRIANGLE_UP, 8, 1)
    cy, cx = int(vv(z0)) - side // 3, int(uu(z0, lat0)); s = int(max(90, min(side, 6 * g['F_PX'] * 2.0 / max(z0, 1.0))))
    y0, x0 = max(0, cy - s // 2), max(0, cx - s // 2); c = im[y0:y0 + s, x0:x0 + s]; c = cv2.resize(c, (side, side), interpolation=cv2.INTER_CUBIC)
    b = np.full((34, side, 3), 30, np.uint8); cv2.putText(b, f"{pk['name']} #{n} {z0:.0f} m", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(b, words[:44], (4, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (40, 170, 250), 1, cv2.LINE_AA); return np.vstack([b, c])


if __name__ == '__main__':
    v = load(f'{RES}/{sys.argv[1]}.json'); T = []
    for it in sys.argv[3:]:
        a = it.split(':', 2); T.append(tile(v, package(a[0]), int(a[1]), a[2] if len(a) > 2 else ''))
    while len(T) % 3: T.append(np.zeros_like(T[0]))
    cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
