"""Step 10 picture: each ride switch echo at a few ranges.   HARNESS_SET=real SW_CACHE=dir python switch10_picture.py OUT.jpg [BASE=v29_s9og] [NEW=v29_s10]
Per tile row: picture around the echo's foot (yellow line = the echo's foot row, cyan ticks = the other echoes' foot rows, red = person pieces with
the echo that owns each) | whole-frame rail mask (green; blue = edges of OUR piece; magenta bar = rows voting 'switch'; orange squares = the switch cells counted so far; white lines = the 3 crop
widths; brackets on the right = the 3 crop lengths) | the zoomed far crop's rail (green) and person (red) maps, same marks | the decision before
(BASE rows from the cache) and after (NEW, played here with the memo of variants/cache10.py). The ride is development data."""
import os, sys

import cv2
import numpy as np

import run as R
from common import *
from variants import base, cache10, switch10 as W
import ride_person_metric as M

T = 300                                                  # tile side
WANT = {k: tuple(float(x) for x in v.split(',')) for k, v in (a.split(':') for a in os.environ.get('WANT', 'r2:650,520,404,355,324,247 r4:95,60,30 b:40').split())}


def put(img, s, y, c=(255, 255, 255), x=6, sc=0.42, edge=True):
    if edge: cv2.putText(img, s, (x, y), 0, sc, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, s, (x, y), 0, sc, c, 1, cv2.LINE_AA)


def timeline(ride, runs, width, a=240, b=560):
    """one strip per run and lane: pictures a..b; near worker, far worker (green = classified 'person' at the alarm level, grey = a row, black = none),
    switch-2 echo (red = 'person' alarm, orange = 'switch', grey = another name, black = no row)"""
    px = max(1, (width - 230) // (b - a + 1)); lanes = []; objs = {o['name']: o for o in ride['objects']}
    for name, R in runs:
        for lane in ('person_near', 'person_far', 'switch 2'):
            im = np.full((16, width, 3), 25, np.uint8); put(im, f'{name}: {lane.replace("person_", "worker ")}', 12, x=4, sc=0.38, edge=False)
            for i in range(a, b + 1):
                f = ride['frames'][i]; c = (0, 0, 0)
                if lane == 'switch 2':
                    r = next((r for r in R[i] if r['id'][0] == 'r' and abs(f['odo'] + r['range_m'] - 1091.5) <= 8), None)
                    if r is not None: c = (0, 0, 255) if r['class'] == 'person' and r['confidence'] >= CFG['alarm'] else (0, 140, 255) if r['class'] == 'switch' else (110, 110, 110)
                else:
                    o = objs[lane]; z = dist(ride, o, f); rr = on(o, z, R[i], 0.0); m = max(rr, key=lambda x: x['confidence']) if rr else None
                    if m is not None: c = (0, 200, 0) if m['class'] == 'person' and m['confidence'] >= CFG['alarm'] else (0, 140, 255) if m['class'] == 'switch' else (110, 110, 110)
                im[2:15, 226 + (i - a) * px:226 + (i - a + 1) * px] = c
            lanes.append(im)
    ax = np.full((18, width, 3), 25, np.uint8)
    for i in range(a, b + 1, 40): put(ax, f"{objs['person_near']['s'] - ride['frames'][i]['odo']:.0f} m", 13, x=226 + (i - a) * px, sc=0.36, edge=False)
    put(ax, 'near worker at', 13, x=4, sc=0.38, edge=False); return np.vstack(lanes + [ax])


def title(img, s):
    cv2.rectangle(img, (0, 0), (img.shape[1], 18), (0, 0, 0), -1); put(img, s, 13, edge=False)


def window(img, u, v, side):
    """square window around (u, v - side / 6) -> (tile, scale, x0, y0)"""
    x0, y0 = u - side / 2, min(v - 2 * side / 3, 720 - side); Mx = np.array([[T / side, 0, -x0 * T / side], [0, T / side, -y0 * T / side]], float)
    return cv2.warpAffine(img, Mx, (T, T), flags=cv2.INTER_CUBIC if img.dtype == np.uint8 and img.ndim == 3 else cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT), T / side, x0, y0


def marks(tile, Rw, Vt, sc, x0, y0, ref, ue, ve, ke, ze, P, cells=(), vh=0.0):
    for zc in cells:                                                    # the switch cells counted so far, at their rows of this picture (orange squares)
        if zc > 20:
            y = int((vh + P.F_TIMES_H / zc - y0) * sc)
            if 0 <= y < T: cv2.rectangle(tile, (14, y - 1), (17, y + 1), (0, 140, 255), -1)
    for v, z, k, (a, b), others in Rw:
        y = int((v + 0.5 - y0) * sc)
        if not 0 <= y < T: continue
        for x in (a, b): cv2.circle(tile, (int((x - x0) * sc), y), 1, (255, 80, 0), -1)
        if Vt.get(v, 0) >= W.KV: cv2.rectangle(tile, (0, int((v - y0) * sc)), (9, int((v + 1 - y0) * sc)), (255, 0, 255), -1)
    y = int((ve - y0) * sc)
    for i, Wd in enumerate(W.WIDTHS):
        for s in (-1, 1): x = int((ue + s * ref * (1 + Wd) * ke - x0) * sc); cv2.line(tile, (x, y - 14), (x, y + 14), (255, 255, 255), 1)
    for i, L in enumerate(W.LENGTHS):
        va, vb = [ve - P.F_FOOT / ze + P.F_FOOT / max(ze + s * L / 2, 5.0) for s in (1, -1)]; x = T - 8 - 7 * i
        cv2.line(tile, (x, int((va - y0) * sc)), (x, int((vb - y0) * sc)), (200, 200, 200), 2)
    cv2.line(tile, (12, y), (T // 3, y), (0, 255, 255), 1)


if __name__ == '__main__':
    out = sys.argv[1]; kw = dict(a.split('=') for a in sys.argv[2:]); BASE, NEW = kw.get('BASE', 'v29_s9og'), kw.get('NEW', 'v29_s10')
    pk = package('ride'); n = len(pk['frames']); B = M.whole(BASE, 'ride', n); want = {}
    for key, zs in WANT.items():
        for z in zs:
            c = [(abs(r['range_m'] - z), i, r['id']) for i, rows in enumerate(B) for r in rows if (r['id'] == key if key != 'b' else r['id'][0] == 'b' and abs(pk['frames'][i]['odo'] + r['range_m'] - 1031) < 8)]
            if c: d, i, rid = min(c); want.setdefault(i, []).append(rid)
    R.init(NEW); cache10.install(); V = R.VAR; grab = {}; f1 = V.frame

    def frame(f):
        rows, ms = f1(f)
        if f['index'] in want:
            S = V.sw10s; ax = V.p.blob.ax
            grab[f['index']] = dict(img=f['image'].copy(), rail=f['rail'].copy(), lab=f['labels'].copy(), u=ax.u.copy(), Z=ax.Z.copy(), vh=float(ax.v_h), ax=ax, rows=[dict(r) for r in rows], zoom=list(S['zoom']), dbg=S['dbg'][-1] if S['dbg'] else None,
                                    cells={c: max(S['map'].n[k].get(c, 0) for k in S['map'].n) for c in S['map'].cells()}, spd=V.p.ego.speed(), last=S['map'].last.get('whole'))
        return rows, ms
    V.frame = frame; played = [o[0] for o in R.play('ride', 0, n, 0)]; P = V.P; lut = sys.modules['camera']._person_lut; tiles = []
    import crop25 as C
    for i in sorted(want, key=lambda i: (want[i][0][0] == 'b', want[i][0], i)):
        for rid in want[i]:
            g = grab[i]; r1 = next((r for r in g['rows'] if r['id'] == rid), None); r0 = next(r for r in B[i] if r['id'] == rid); odo = pk['frames'][i]['odo']
            z = r0['range_m'] + g['spd'] * P.FRAME_LATENCY_MS / 1000.0; ve = g['vh'] + P.F_FOOT / z; ke = P.F_PX / z; ue = float(g['u'][int(np.clip(ve, 0, 719))]); side = float(np.clip(9.0 * ke, 96, 330))
            Rw, Vt, _ = g['last']; ref = float(np.median([(b - a) / (2 * k) for _, _, k, (a, b), _ in Rw])) if Rw else 0.85
            a, sc, x0, y0 = window(g['img'], ue, ve, side); cv2.line(a, (12, int((ve - y0) * sc)), (T // 2, int((ve - y0) * sc)), (0, 255, 255), 1)
            pm = window(lut[g['lab']].astype(np.uint8) * 255, ue, ve, side)[0] > 0; cn, _ = cv2.findContours(pm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(a, cn, -1, (0, 0, 255), 1)
            for t, v, zc in (g['dbg'] or {}).get('T', []):
                if f'r{t}' != rid and 0 <= (v - y0) * sc < T: cv2.line(a, (T - 40, int((v - y0) * sc)), (T - 12, int((v - y0) * sc)), (255, 255, 0), 1); put(a, f'r{t}', int((v - y0) * sc) - 2, (255, 255, 0), T - 38, 0.36)
            for u, top, bot, t in (g['dbg'] or {}).get('whole', []):
                pass
            title(a, f'picture {i}: {rid} at {r0["range_m"]:.0f} m (line {odo + r0["range_m"]:.0f} m)')
            b, _, _, _ = window(g['img'], ue, ve, side); mk = window(g['rail'], ue, ve, side)[0] >= 128; b[mk] = (0.55 * b[mk] + 0.45 * np.array([0, 220, 0])).astype(np.uint8)
            cz = [c_ * W.CELL + W.CELL / 2 - odo for c_ in g['cells']]
            marks(b, Rw, Vt, sc, x0, y0, ref, ue, ve, ke, z, P, cz, g['vh']); title(b, 'whole-frame rail mask')
            zc = next((q for q in g['zoom'] if f'r{q[0]}' == rid), None); own = ''
            if zc is not None:
                tid, fz, rail, pers = zc; s4 = T / C.N; xz, yz = fz[0] - C.FX, int(round(fz[1])) - C.FY
                c = cv2.warpAffine(g['img'], np.array([[s4, 0, -xz * s4], [0, s4, -yz * s4]], float), (T, T), flags=cv2.INTER_CUBIC)
                rm = cv2.resize((rail >= 0.5).astype(np.uint8), (T, T), interpolation=cv2.INTER_NEAREST) > 0; c[rm] = (0.55 * c[rm] + 0.45 * np.array([0, 220, 0])).astype(np.uint8)
                pm = cv2.resize((pers >= 0.5).astype(np.uint8), (T, T), interpolation=cv2.INTER_NEAREST); cn, _ = cv2.findContours(pm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(c, cn, -1, (0, 0, 255), 1)
                za = W.ZoomAxis(g['ax'], fz, C.N, C.FX, C.FY); Rz = W.rows_of(rail >= 0.5, za, P, [y for y in range(C.N) if za.Z[y] < 1e8]); Vz = W.votes(Rz, P)
                refz = float(np.median([(b_ - a_) / (2 * k) for _, _, k, (a_, b_), _ in Rz])) if Rz else 0.85
                marks(c, Rz, Vz, s4, 0, 0, refz, C.FX, C.FY, ke, z, P, cz, g['vh'] - yz)
                for t, v, _ in (g['dbg'] or {}).get('T', []):
                    y = int((v - yz) * s4)
                    if f'r{t}' != rid and 0 <= y < T: cv2.line(c, (T - 40, y), (T - 12, y), (255, 255, 0), 1); put(c, f'r{t}', y - 2, (255, 255, 0), T - 38, 0.36)
                pcs = (g['dbg'] or {}).get('far', {}).get(tid, [])
                for u, top, bot, t, term in pcs:
                    put(c, f'->r{t}' if t is not None else '->none', int((top - yz) * s4) - 3, (0, 0, 255), int(np.clip((u - xz) * s4 - 12, 0, T - 50)), 0.36)
                own = ', '.join(f'r{t}' if t is not None else 'none' for *_, t, _ in pcs) or 'no piece'; title(c, 'zoomed far crop (x4): rail + person')
            else:
                c = np.full((T, T, 3), 40, np.uint8); put(c, 'no far crop: echo nearer than 200 m', T // 2, (180, 180, 180))
            d = np.full((T, 470, 3), 25, np.uint8); sw = (r1 or {}).get('_sw'); y = 22
            for s, col in ((f'before ({BASE}): {r0["class"]}  {r0["confidence"]:.2f}', (0, 0, 255) if r0['confidence'] >= CFG['alarm'] or r0['class'] in ('person', 'barrier') else (255, 255, 255)),
                           (f'after  ({NEW}): {r1["class"]}  {r1["confidence"]:.2f}' if r1 else f'after  ({NEW}): no row (below the report level)', (0, 255, 0) if r1 and r1['class'] == 'switch' else (255, 255, 255)),
                           (f'switch cell near the echo: {"line %.0f m (%d pictures)" % (sw[0], g["cells"].get(int(sw[0] // W.CELL), 0)) if sw and sw[0] is not None else "none yet"}' if sw else ('hole row: the rule does not touch it' if rid[0] == 'b' else ''), (255, 255, 255)),
                           (f'object with its foot in line: {", ".join(sw[1]) or "none"} now; in {W.OBJ_N} of its last {W.OBJ_WIN}: {"yes" if sw[2] else "no"}' if sw else '', (255, 255, 255)),
                           (f'person pieces in its far crop are owned by: {own}' if own else '', (255, 255, 255)),
                           (f'rows voting switch in this picture: whole {sum(v >= W.KV for v in Vt.values())}' + (f', zoom {sum(v >= W.KV for v in Vz.values())}' if zc is not None else ''), (200, 200, 200)),
                           (f'switch cells ahead (line m): {" ".join(str(int(c_ * W.CELL)) for c_ in sorted(g["cells"]) if c_ * W.CELL > odo)[:58]}', (200, 200, 200))):
                if s: put(d, s, y, col, 8, 0.44, False); y += 24
            tiles.append(np.hstack([a, b, c, d]))
    head = np.full((46, tiles[0].shape[1], 3), 25, np.uint8)
    put(head, f'Step 10, ride (development data): radar echoes at switches. {BASE} -> {NEW}.  yellow = the echo\'s foot row; cyan = other echoes\' foot rows; red = person pieces (-> owner);', 16, sc=0.45, edge=False)
    put(head, 'green = rail mask; blue dots = edges of our piece; magenta bar = rows voting switch now; orange squares = switch cells counted so far; white lines = crop widths 1x 2x 3x; grey brackets = crop lengths 20 / 40 / 80 m', 36, sc=0.45, edge=False)
    strip = timeline(pk, [(BASE, B), (NEW, played)], tiles[0].shape[1])
    cv2.imwrite(out, np.vstack([head, strip] + tiles), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(out, len(tiles), 'tiles', cache10.STAT)
