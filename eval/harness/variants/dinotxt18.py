"""Step 18: step 17's dino.txt namer (variants/dinotxt17.py, unchanged for every other row) with the name of a STRIP CANDIDATE in two steps:
a row of variants/dino18.install carries '_d18' (thing = the k-NN 'a thing' share of its region, mean of 5 regions, mean over the track so
far; infra = the store's best not-a-thing class). Its class word is
    dino.txt's own answer if that is a class (one softmax over things and backgrounds, mean of the last WIN pictures), else
    dino.txt's best THING prompt if thing >= LEVEL, else
    'infrastructure' (the sub-class goes to '_infra') if thing <= 0.1, else 'unknown obstacle'.
LEVEL 0.9 from RESULTS 18.5 (external DEV, place left out): persons 64 -> 96 %, box 5 -> 27 %, ladder 100, gate 98, a thing name on 3 % of the
false regions in switch / crossing zones. Confidences and alarms are not touched."""
import collections, time

import numpy as np

from variants.dino18 import two_step

WIN, MIN_S, LEVEL = 6, 8.0, 0.9


def install(V, level=LEVEL):
    from dinotxt16 import DinoTxt, TEXT, NAMES, ell_mask
    from variants import highlight as HL
    M = DinoTxt(); M.m.half(); f0 = V.frame; S = {}; nc = len(NAMES)

    def frame(f):
        rows, ms = f0(f); t0 = time.perf_counter(); P_ = V.P; img = f.get('image')
        if S.get('p') is not V.p: S.clear(); S.update(p=V.p, h={})
        if img is None or img.shape[0] < 100: return rows, ms
        ax = getattr(getattr(V.p, 'blob', None), 'ax', None); vh = ax.v_h if ax is not None else P_.V_H; spd = V.p.ego.speed() if V.p.ego.ready() else 0.0; todo = []
        for r in rows:
            if (r['class'] == 'person' and not r.get('_cp')) or r['class'] == 'infrastructure': continue
            z = r['range_m'] + spd * P_.FRAME_LATENCY_MS / 1000.0; s = P_.F_PX / max(z, 1.0)
            if s < MIN_S: continue
            v = vh + P_.F_FOOT / max(z, 1.0); u = (ax.u[int(np.clip(v, 0, ax.H - 1))] if ax is not None else P_.U_VP) + P_.F_PX * float(r.get('lateral_m') or 0.0) / max(z, 1.0); el = r.pop('_el', None)
            bx = (el[0][0] - max(24.0, 2.8 * s) / 2, el[3] - s - max(24.0, 2.8 * s) / 2, max(24.0, 2.8 * s)) if el else V.namer.box(u, v, z, P_.F_PX)
            todo.append((r, HL.cut(img, bx), ell_mask(bx, el) if el else np.ones((16, 16), bool), el is not None))
        if todo:
            _, _, sc, sr, _ = M([x[1] for x in todo], [x[2] for x in todo])
            for (r, _, _, reg), a, b in zip(todo, sc, sr):
                h = S['h'].setdefault(r['id'], collections.deque(maxlen=WIN)); h.append(b if reg else a); m = np.mean(h, 0); k = int(np.argmax(m))
                lo = float(np.logaddexp.reduce(M.scale * m[:nc]) - np.logaddexp.reduce(M.scale * m[nc:])); old = r['class']
                d18 = r.get('_d18')
                if d18 is not None:                                                        # a strip candidate: the name in two steps (RESULTS 18.5, the EITHER rule)
                    w = two_step(d18.get('thing'), NAMES[k] if k < nc else None, NAMES[int(np.argmax(m[:nc]))], level, d18.get('infra')); r['class'] = w.split(':')[0]
                    if ':' in w: r['_infra'] = w.split(': ', 1)[1]
                elif lo > 0 and k < nc: r['class'] = NAMES[k]
                elif lo < 0 and k >= nc and 'radar' not in r['sources']: r['class'] = 'infrastructure'
                else: r['class'] = 'unknown obstacle'
                if r['class'] == 'person': r['_cp'] = True
                else: r.pop('_cp', None)
                r['_dt'] = [round(lo, 3), TEXT[k][11:], old]
        for r in rows: r.pop('_el', None)
        d = 1e3 * (time.perf_counter() - t0); ms['dinotxt'] = round(d, 2); ms['total'] = round(ms['total'] + d, 2); ms['dinotxt_crops'] = len(todo); return rows, ms
    V.frame = frame
