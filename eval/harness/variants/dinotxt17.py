"""Step 17: dino.txt (dinotxt16.py: DINOv2 ViT-L/14 + text tower, official torch.hub entry, Apache-2.0) as the NAMER of every non-person row, in place
of CLIP's class word. Nothing else changes: confidences, alarms and the rows themselves are the wrapped variant's.
  crop     today's box around the row's foot (naming.Namer.box), plain, 224 px; one batched call per picture
  scores   per row id the mean of the last WIN pictures' text scores (about 1.2 s): whole crop (class token + patch average); for a row of the strip
           detector (it carries its region's ellipse) the patches inside the ring against the patch-aligned half of the text
  name     log-odds 'any class prompt against any background prompt' (the model's temperature) > 0 and the best prompt is a class -> that class;
           < 0 and the best prompt is a background / switch prompt -> the class WORD 'infrastructure' for camera rows only (a radar row becomes
           'unknown obstacle': on a plain crop dino.txt does not see a far or thin thing, RESULTS 16.4); else 'unknown obstacle'
  left     the segmenter's persons, rows the core holds as 'infrastructure', rows smaller than MIN_S px per metre (CLIP's own limit)
The row keeps '_dt' = [log-odds, best prompt, the word before]."""
import collections, time

import numpy as np

WIN, MIN_S = 6, 8.0


def install(V):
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
                if lo > 0 and k < nc: r['class'] = NAMES[k]
                elif lo < 0 and k >= nc and 'radar' not in r['sources']: r['class'] = 'infrastructure'
                else: r['class'] = 'unknown obstacle'
                if r['class'] == 'person': r['_cp'] = True
                else: r.pop('_cp', None)
                r['_dt'] = [round(lo, 3), TEXT[k][11:], old]
        for r in rows: r.pop('_el', None)
        d = 1e3 * (time.perf_counter() - t0); ms['dinotxt'] = round(d, 2); ms['total'] = round(ms['total'] + d, 2); ms['dinotxt_crops'] = len(todo); return rows, ms
    V.frame = frame
