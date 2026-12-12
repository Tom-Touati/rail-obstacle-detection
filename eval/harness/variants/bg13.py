"""Step 13: hook for the class-agnostic "something stands at the echo" cue of contrast13.py (expected background, contrast, segmentation,
general classifier). Two modes, both a wrapper around the variant's frame():
  dump   BG_DUMP=file: per picture the radar rows the system reports (id, range, class, confidence) with where each stands in the picture
         (latency-corrected range z, pixels per metre s, foot row v, track-centre column u, horizon row) -> the echo list contrast13.py works on.
         The rows are not changed.
  cue    BG_CUE=file of contrast13.py (per picture and row id: the accumulated evidence that something stands there, its general class and
         that class's accumulated evidence). The file is computed causally, picture by picture, from the pictures and this echo list alone, so
         reading it here equals running the cue inline. Rule (class-agnostic; 'person' is one class among the classifier's classes):
           a radar row farther than Z_MIN whose cue says "stands" (S >= level) gets the cue's class when that class's own sum is >= name
           (and the row is not 'switch' / 'infrastructure' and has no segmenter name); its log-odds rise by KAPPA * min(S, CAP).
         A row the cue calls "nothing standing" is not lowered (an extra route, never a veto)."""
import json, math, os

import numpy as np

Z_MIN, KAPPA, CAP = 150.0, 0.5, 4.0


def install(V, mode='dump', level=2.0, name=2.0, kappa=KAPPA, only=None):
    f0, s0 = V.frame, V.start; st = dict(n=0, out=[], cue=None); lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4))

    def start(pk):
        s0(pk); st['n'] = 0; st['out'] = []; st['pk'] = pk.get('name')
        if mode == 'cue': st['cue'] = json.load(open(os.environ['BG_CUE'], encoding='utf-8')) if pk.get('name') == 'ride' else {}

    def frame(f):
        rows, ms = f0(f); n = f.get('index', st['n']); st['n'] += 1; p = V.p; P = V.P; ax = getattr(getattr(p, 'blob', None), 'ax', None)
        if mode == 'dump':
            E = []
            if ax is not None:
                spd = p.ego.speed() if p.ego.ready() else 0.0
                for r in rows:
                    if 'radar' not in r['sources']: continue
                    z = max(r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0, 1.0); v = ax.v_h + P.F_FOOT / z
                    E.append(dict(id=r['id'], range=r['range_m'], z=round(z, 2), s=round(P.F_PX / z, 3), v=round(float(v), 2), u=round(float(ax.u[int(np.clip(v, 0, ax.H - 1))]), 2), vh=round(float(ax.v_h), 2), cls=r['class'], conf=r['confidence'], src=r['sources'],
                                  body=(lambda t: [round(float(x), 2) for x in V._body[t]] if t in getattr(V, '_body', {}) else None)(int(r['id'][1:]) if r['id'][1:].isdigit() else -1),      # the far crop's piece the order rule gave this echo: picture column, foot row, score
                                  elig=(int(r['id'][1:]) if r['id'][1:].isdigit() else -1) in getattr(V, '_elig', ()), out=(int(r['id'][1:]) if r['id'][1:].isdigit() else -1) in getattr(V, '_out', ())))
            st['out'].append(dict(i=n, t=f.get('time_ms'), speed=round(float(p.ego.speed()) if p.ego.ready() else 0.0, 3), echoes=E))
            if os.environ.get('BG_DUMP'): json.dump(st['out'], open(os.environ['BG_DUMP'], 'w', encoding='utf-8'))
            return rows, ms
        C = (st['cue'] or {}).get(str(n), {})
        for r in rows:
            c = C.get(r['id'])
            if c is None or 'radar' not in r['sources'] or r['range_m'] < Z_MIN: continue
            r['_b13'] = [c['S'], c['cls'], c['Sc']]
            if r['class'] in ('switch', 'infrastructure') or (r['class'] == 'person' and not r.get('_cp')): continue
            if c['S'] > 0 and kappa: r['confidence'] = round(1 / (1 + math.exp(-(lg(float(r['confidence'])) + kappa * min(c['S'], CAP)))), 3)
            if c['S'] >= level and c['Sc'] >= name and c['cls'] and (only is None or c['cls'] in only): r['class'] = c['cls']; r['_cp'] = True
        return rows, ms
    V.frame, V.start = frame, start
