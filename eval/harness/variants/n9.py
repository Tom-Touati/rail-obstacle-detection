"""Step 2b: one body, two echoes (N9 of the night run, branch exp/n1-shadow-check, solution_n1/shadow.py Shadow.share), with known switches last.
For two confirmed radar echoes, one behind the other, that both could take the same picture blob: misfit = foot-row error / tolerance + 2 ln(height /
person height) when the blob is taller than a person would be there. The mean difference over the last 15 pictures decides: above 0.1 the farther echo
owns the blob and the nearer one is not offered it. Known switches last: an echo standing where the rail mask forks (variants/forks.py map, 3 pictures)
is offered no blob that another echo could take. Numbers are N9's; nothing fitted here. Only the ride has radar, so only the ride can show an effect."""
import math
from collections import deque

OWN_N, OWN_MIN, NEAR_OK = 15, 5, 0.1


def install(V):
    import params as P
    from variants import forks
    mod, p = V.mod, V.p; orig = getattr(mod, '_oa0', mod.optimal_assignment); mod._oa0 = orig
    st = dict(pair={}, seen={}, objs=[], cells={}); objs0 = p.radar.objects

    def objects(t):
        st['objs'] = objs0(t); return st['objs']
    p.radar.objects = objects
    tol = lambda Z: 2 * P.HORIZON_SD_PX + P.GRADE_TOL_PX + P.F_TIMES_H * max(5.0, 0.03 * Z) / (Z * Z)
    behind = lambda zf, zn: zf > zn + max(5.0, 0.03 * zn)

    def misfit(c, Z):
        return abs(c['dv']) / tol(Z) + 2.0 * max(0.0, math.log(c['h'] * Z / (P.F_PX * P.PERSON_H_M)))

    def oa(tids, cands, cost):
        ok = [o for o in st['objs'] if o['confirmed'] and o.get('z_cam', 0) > 5 and o['tid'] in cands]; now = p.ego.odo_at(st.get('t', 0))
        sw = {o['tid'] for o in ok if any(c * forks.CELL - forks.NEAR <= o['s_obj'] <= c * forks.CELL + forks.CELL + forks.NEAR for c, n in st['cells'].items() if n >= forks.NEED)}
        for n in ok:
            for f in ok:
                if n is f: continue
                both = [c for c in cands[n['tid']] if any(c['k'] == d['k'] for d in cands[f['tid']])]
                if not both: continue
                if n['tid'] in sw and f['tid'] not in sw: cands[n['tid']][:] = [c for c in cands[n['tid']] if c not in both]; continue
                if not behind(f['z_cam'], n['z_cam']): continue
                fz = {d['k']: d for d in cands[f['tid']]}; c = min(both, key=lambda c: misfit(c, n['z_cam']) + misfit(fz[c['k']], f['z_cam']))
                d = st['pair'].setdefault((n['tid'], f['tid']), deque(maxlen=OWN_N)); d.append(misfit(c, n['z_cam']) - misfit(fz[c['k']], f['z_cam']))
                if len(d) >= OWN_MIN and sum(d) / len(d) > NEAR_OK and sum(st['seen'].get(f['tid'], ())) >= OWN_MIN:
                    cands[n['tid']][:] = [c for c in cands[n['tid']] if not any(c['k'] == b['k'] for b in both)]
        r = orig(tids, cands, cost)
        for o in ok: st['seen'].setdefault(o['tid'], deque(maxlen=OWN_N)).append(o['tid'] in r)
        return r
    mod.optimal_assignment = oa
    frame0 = getattr(V, '_n9_frame', None) or V.frame; V._n9_frame = frame0

    def frame(f):
        st['t'] = f['time_ms']; rows, ms = frame0(f); ax = getattr(p.blob, 'ax', None)
        if ax is not None and f['rail'] is not None:
            odo = p.ego.odo_at(f['time_ms'] - P.FRAME_LATENCY_MS)
            for s in set(int(x // forks.CELL) for x in forks.forks(f['rail'], ax, odo, P)): st['cells'][s] = st['cells'].get(s, 0) + 1
        return rows, ms
    V.frame = frame
