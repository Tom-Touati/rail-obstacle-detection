"""The same pictures under several versions: one row of tiles per situation, one column per version, every row of the version drawn at its range.
    . <env file>; $PY compare30.py OUT.jpg NAME=ROWS_DIR ... [sit=ride:411,ride:468,x_rg11_A@box:60,...] [scale=0.75]
ROWS_DIR = a version's folder of eval30.py's store (E30_STORE/rows/<key>, with ride.json and the package files). A situation is PACKAGE:PICTURE or
PACKAGE@THING:METRES (the picture in which that labelled thing is nearest to that range). Default situations: SITS. Never reads evaluate.py."""
import os, sys

os.environ.setdefault('HARNESS_SET', 'real')
import eval30 as E
from common import *

SITS = ['ride:411', 'ride:468', 'ride:560', 'ride:629', 'ride:690', 'ride:777', 'x_rg11_A@box:60', 'x_rg13_A@bicycle:80', 'x_rg46_A@person:80', 'x_rg48_A:128', 'x_rg05a_B@person:500', 'x_rg60_B~g@person:600']
NOTE = {'ride:411': 'workers at 469 / 494 m, tripod 549 m', 'ride:468': 'switch-2 echo 51 m in front of the near worker', 'ride:560': 'workers 273 / 298 m, switch-1 echo near', 'ride:629': 'motor cover at 42 m', 'ride:690': 'tripod at 150 m behind the workers',
        'ride:777': 'train stopped 12 m before the near worker', 'x_rg48_A:128': 'paved level crossing in view, lying person at 269 m'}

if __name__ == '__main__':
    import cv2, numpy as np
    out = sys.argv[1]; kw = dict(a.split('=', 1) for a in sys.argv[2:] if a.split('=')[0] in ('sit', 'scale')); V = [a.split('=', 1) for a in sys.argv[2:] if a.split('=')[0] not in ('sit', 'scale')]
    sits = kw['sit'].split(',') if 'sit' in kw else SITS; sc = float(kw.get('scale', '0.75')); rows = []; cache = {}

    def get(d, pn):
        if (d, pn) not in cache: p = os.path.join(d, pn + '.json'); cache[(d, pn)] = load(p)['rows'] if os.path.exists(p) else None
        return cache[(d, pn)]
    for s in sits:
        pn, sel = s.split(':'); thing = None
        if '@' in pn: pn, thing = pn.split('@')
        pk = package(pn); F = pk['frames']
        if thing:
            o = next(o for o in pk['objects'] if o['cls'] == thing); z = (lambda i: o['z'].get(str(i))) if 'z' in o else (lambda i: dist(pk, o, F[i])); i = min((i for i in range(len(F)) if z(i) is not None), key=lambda i: abs(z(i) - float(sel)))
        else: i = int(sel)
        f = F[i]; geo = E.RIDE_GEO if pn == 'ride' else pk['geometry']
        if pn == 'ride': tr = [(o['name'].replace('person_', '') + (' worker' if o['cls'] == 'person' else ''), dist(pk, o, f)) for o in pk['objects']] + [(nm, p - f['odo']) for nm, p, _ in E.PLACES[:3]]
        else: tr = [(o['cls'] + (' lying' if o['kind'] == 'object' and o['cls'] == 'person' else ''), o['z'].get(str(i))) for o in pk['objects']] + [(e['kind'] + ' echo', e['z'].get(str(i))) for e in pk.get('echoes', [])]
        tr = [(a, z) for a, z in tr if z and z > 5]; tiles = []
        zall = [z for _, z in tr if z > 20] + [r['range_m'] for _, d in V for r in ((get(d, pn) or [[]] * (i + 1))[i] if i < len(get(d, pn) or []) else []) if r['range_m'] > 12]; zfix = max(min(zall), 12.0) if zall else None      # one window for every version
        for name, d in V:
            R = get(d, pn)
            if R is None or i >= len(R): t = np.zeros((E.TH + 33, E.TW, 3), np.uint8); cv2.putText(t, f'{name}: {pn} not run', (8, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)
            else: t = E.tile(f['img'], geo, R[i], tr, f'{name}: {pn} picture {i}', [NOTE.get(s, s) + (f'; {len(R[i])} rows' if R[i] else '; NO ROW')], zmin_fixed=zfix)
            tiles.append(t)
        h = max(t.shape[0] for t in tiles); rows.append(np.concatenate([np.concatenate([np.concatenate([t, np.zeros((h - t.shape[0], E.TW, 3), np.uint8)], 0), np.zeros((h, 4, 3), np.uint8)], 1) for t in tiles], 1))
    im = np.concatenate([np.concatenate([r, np.zeros((4, r.shape[1], 3), np.uint8)], 0) for r in rows], 0)
    if sc != 1.0: im = cv2.resize(im, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 85]); print(out, im.shape)
