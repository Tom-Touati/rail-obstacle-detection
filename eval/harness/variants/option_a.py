"""Option A: at a recognised switch, rely on CLIP for what stands on the driving rail.
(1) A hole row (not a person) inside a switch zone alarms only if CLIP names it as a thing with probability >= TAU_A (as variant 2+3).
(2) In a switch zone CLIP also looks along our rail where there is no hole: square crops on our expected line (v29's anchored track), 1.3 track
widths wide (a first try with crops of a 2 m tall thing took in people and fences beside the track: v29_A6), one every 12 % of distance, at most 12 per picture, one batched call. A place named as the same thing (not background) with p >= TAU_A in 3 of the last 5
pictures becomes a row 'a<k>' (class = the name, confidence 0.6, sources camera), unless another row already stands there.
Background prompts: 'an empty railway track', 'a shadow on railway tracks', 'a railway switch', 'gravel between rails', 'rail points'."""
import time
from collections import deque

import numpy as np

STEP, MAXN, HITS, WIN, WIDTH = 1.12, 12, 3, 5, 1.3


def install(V, tau=0.6):
    from variants import forks
    st = V._oa_st = dict(c={}, nid=0); f0 = V.frame; N = V.namer

    def frame(f):
        rows, ms = f0(f); t0 = time.perf_counter(); p, P = V.p, V.P; ax = getattr(p.blob, 'ax', None)
        if ax is None or 'image' not in f or f['image'].shape[0] < 10: return rows, ms
        odo, now = p.ego.odo_at(f['time_ms'] - P.FRAME_LATENCY_MS), p.ego.odo_at(f['time_ms'])
        cells = [c * forks.CELL for c, n in V.fork_cells.items() if n >= forks.NEED]; zone = lambda s: any(c - forks.NEAR <= s <= c + forks.CELL + forks.NEAR for c in cells)
        for r in rows:                                            # (1) holes in a switch zone need a CLIP name
            if r['id'][0] == 'b' and r['class'] in ('obstacle', 'unknown obstacle') and zone(now + r['range_m']):
                r['confidence'] = min(r['confidence'], 0.29); r['class'] = 'infrastructure'
        zs = []; z = max(float(ax.Z[ax.H - 1]) * 1.15, 3.0); top = ax.z_judge or 0.0
        while z <= top and len(zs) < MAXN:
            if zone(odo + z): zs.append(z)
            z *= STEP
        seen = set()
        if zs:
            crops, ZZ = [], []
            for z in zs:
                v = ax.v_h + P.F_FOOT / z; u = float(np.interp(v, np.arange(ax.H), ax.u)); side = max(24.0, WIDTH * P.RAIL_BAND_W * P.F_PX / z)
                crops.append(N.cut(f['image'], (u - side / 2, v - side * 0.8, side))); ZZ.append(z)              # only our track: the square is 1.3 track widths wide, its foot on the rail
            E = N.encode(crops); pr = np.exp(100 * E @ N.T.T); pr /= pr.sum(1, keepdims=True)
            for z, q in zip(ZZ, pr):
                k = int(np.argmax(q)); name = N.names[k]
                if name.startswith('_') or q[k] < tau: continue
                s = odo + z; c = next((c for c in st['c'].values() if abs(c['s'] - s) <= max(3.0, 0.08 * z) and c['name'] == name), None)
                if c is None: c = st['c'][st['nid']] = dict(id=st['nid'], s=s, name=name, h=deque(maxlen=WIN)); st['nid'] += 1
                c['s'] = 0.7 * c['s'] + 0.3 * s; c['h'].append(True); seen.add(c['id'])
        for c in list(st['c'].values()):
            if c['id'] not in seen: c['h'].append(False)
            if not any(c['h']) or c['s'] - now < 0: del st['c'][c['id']]; continue
            rng = c['s'] - now
            if sum(c['h']) >= HITS and not any(abs(r['range_m'] - rng) <= max(5.0, 0.03 * rng) for r in rows):
                rows.append(dict(id=f"a{c['id']}", range_m=round(rng, 2), confidence=0.6, sources='camera', lateral_m=0.0, **{'class': c['name']}))
        ms['scan'] = round(1e3 * (time.perf_counter() - t0), 2); ms['total'] = round(ms['total'] + ms['scan'], 2); return rows, ms
    V.frame = frame
