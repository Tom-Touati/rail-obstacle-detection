"""python spans_sam.py IN_DIR OUT_DIR PACKAGE... : switch spans from the per-picture SAM rail lines (f_<package>.jsonl of run_sam.py / run_video.py),
with the switch-rail logic of rails39.py (a line leaving one of our rails at 1:80-1:5, near end touching our rail; START = where it meets our rail,
END = where the outermost switch rail is D_END + gauge outside our track) and its accumulation over pictures (looks matched within 20 m, N_LOOKS
looks, each end = median of the nearest looks). Writes OUT_DIR/h_<package>.json in run39's format for score39.py. Env: R_NG (switch rails per picture),
R_NL (looks per switch). Never reads evaluate.py."""
import json, os, sys
import numpy as np
import rails39 as R

DS = 0.25; HG = R.GAUGE / 2
R.TOUCH = float(os.environ.get('R_TOUCH', R.TOUCH))   # frozen choice (tuning sweep on ride + x_rg13_A): 0.8


END_MODE = os.environ.get('END_MODE', 'r39')
END_D = float(os.environ.get('END_D', '3.5'))   # m outside our rail where a switch rail marks the clear end (3.5 = D_END + gauge: the other track's far rail)
END_MAX = 80.0    # m: the clear end at most this far from the tips (R: a 1:5-1:17 turnout's tips-to-fouling-point length is 20-70 m)


def quad_clear(e, tips, o, fallback):
    """clear end from a quadratic fit of the switch rail's offset outside our rail along the line (a closure rail is a curve), solved for D_END + gauge"""
    ii, xx = e['line']; ref = -HG if e['rail'] == 0 else HG; d = (xx - ref) * e['side']; k = d > 0.05
    if k.sum() < 10: return fallback
    p = np.polyfit(ii[k].astype(float), d[k], 2); target = R.D_END + R.GAUGE; rts = np.roots(p - np.array([0, 0, target]))
    rts = [r.real for r in rts if abs(r.imag) < 1e-9 and (r.real - tips) * o > 0 and abs(r.real - tips) * DS <= END_MAX]
    return min(rts, key=lambda r: abs(r - tips)) if rts else (tips + o * min(abs(fallback - tips), END_MAX / DS))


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
        if END_MODE in ('quad', 'obs'): clear = quad_clear(e, tips, o, clear)
        if END_MODE == 'obs':                                           # where a switch rail is SEEN to reach END_D outside our rail: that row
            obs = []
            for q in g:
                ii, xx = q['line']; ref = -HG if q['rail'] == 0 else HG; d = (xx - ref) * q['side']; k = np.nonzero(d >= END_D)[0]
                if len(k): obs.append(ii[k[np.argmin(np.abs(ii[k] - tips))]])
            obs = [v for v in obs if (v - tips) * o > 0 and abs(v - tips) * DS <= END_MAX]
            if obs: clear = min(obs, key=lambda v: abs(v - tips))
        if (clear - tips) * o * DS < 10 or tips < -2 / DS: continue
        a, b = sorted((tips, clear)); out.append(dict(s0=round(s_first + a * DS, 1), s1=round(s_first + b * DS, 1), points='s0' if o > 0 else 's1', n=len(g)))
    return out, s_first, s_first + n * DS


class Acc(R.RailSpans):
    N_LOOKS = int(os.environ.get('R_NL', '4'))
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
