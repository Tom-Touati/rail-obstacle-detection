"""python spans_sam.py IN_DIR OUT_DIR PACKAGE... : switch spans from the per-picture SAM rail lines (f_<package>.jsonl of run_sam.py / run_video.py),
with the switch-rail logic of rails39.py (a line leaving one of our rails at 1:80-1:5, near end touching our rail; START = where it meets our rail,
END = where the outermost switch rail is D_END + gauge outside our track) and its accumulation over pictures (looks matched within 20 m, N_LOOKS
looks, each end = median of the nearest looks). Writes OUT_DIR/h_<package>.json in run39's format for score39.py. Env: R_NG (switch rails per picture),
R_NL (looks per switch). Never reads evaluate.py."""
import json, os, sys
import numpy as np
import rails39 as R

DS = 0.25; HG = R.GAUGE / 2


def picture_spans(fr):
    if not fr.get('lines'): return []
    L = [(np.array(l['ii']), np.array(l['x']), 1.0) for l in fr['lines']]; n = max(int(np.max(l[0])) for l in L) + 2
    xl = np.full(n, -HG); xr = np.full(n, HG); ev = sorted(R.switch_rails(L, xl, xr), key=lambda e: e['meet']); groups = []; out = []
    for e in ev:
        if groups and groups[-1][0]['opens'] == e['opens'] and (e['meet'] - groups[-1][-1]['meet']) * DS <= R.JOIN: groups[-1].append(e)
        else: groups.append([e])
    s_first = fr['odo'] + fr['z_near']
    for g in groups:
        if len(g) < R.NG: continue
        o = g[0]['opens']; meets = [e['meet'] for e in g]; tips = min(meets) if o > 0 else max(meets)
        e = max(g, key=lambda e: e['outd']); clear = e['i_far'] + o * max(0.0, R.D_END + R.GAUGE - max(e['outd'], 0.0)) / e['mf'] / DS
        if (clear - tips) * o * DS < 10 or tips < -2 / DS: continue
        a, b = sorted((tips, clear)); out.append(dict(s0=round(s_first + a * DS, 1), s1=round(s_first + b * DS, 1), points='s0' if o > 0 else 's1', n=len(g)))
    return out, s_first, s_first + n * DS


class Acc(R.RailSpans):
    def __init__(self): self.looks = []; self._sp = None

    def add(self, fr):
        r = picture_spans(fr); self._sp = None
        if not r: return
        sp, s_near, s_far = r; odo = fr['odo']
        for q in sp:
            tips = q[q['points']]; clear = q['s1' if q['points'] == 's0' else 's0']
            self.looks.append(dict(q, tips=tips, clear=clear, z=tips - odo, zc=clear - odo, s_far=s_far, s_near=s_near))


if __name__ == '__main__':
    ind, od = sys.argv[1:3]; os.makedirs(od, exist_ok=True)
    for pkn in sys.argv[3:]:
        F = [json.loads(l) for l in open(os.path.join(ind, 'f_%s.jsonl' % pkn), encoding='utf-8')]; A = Acc(); H = []
        for fr in F:
            A.add(fr); H.append(dict(k=fr['k'], odo=fr['odo'], spans=A.spans()))
        ms = [f['ms'] for f in F]; reach = [min(f.get('zL', 0), f.get('zR', 0)) for f in F]
        json.dump(dict(H=H, looks=A.looks, ms=float(np.median(ms)), ms_p95=float(np.percentile(ms, 95)), line_m=F[-1]['odo'] - F[0]['odo'], reach_med=float(np.median(reach))), open(os.path.join(od, 'h_%s.json' % pkn), 'w', encoding='utf-8'))
        print(pkn, len(F), 'reach median %.0f m (both rails)' % np.median(reach), 'final', [(s['s0'], s['s1'], s['points'], s['looks']) for s in A.spans()], flush=True)
