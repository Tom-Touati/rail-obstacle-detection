"""Step 11: which radar echo owns a body of the far crop, decided in METRES through the camera of the recording, not by a row count set on the ride.
Per picture (bodies = the person-box peaks of each echo's crop map, as variants/order9.py finds them):
  range of a body   its foot row, minus BIAS x the body's height in rows (the box's lowest row sits below the feet), through the recording's own
                    calibration (FrameView.row_of: horizon, focal length x camera height of that camera)
  uncertainty       in rows, from that recording: sigma_h = the picture-to-picture shake of its horizon (robust SD of the change of the picture's
                    horizon over the last 50 pictures; where the horizon is not re-estimated per picture, the calibration's own figure
                    HORIZON_SD_PX), sigma_loc = LOC rows for where a foot is in a 96 px map
  smoothed          the shake is common to a picture and averages out: each echo keeps the residuals (body range row - its own row) of its nearest
                    body over the last HIST pictures; their median has an uncertainty of 1.25 sigma_h / sqrt(n) + sigma_loc
  ownership         an echo may own a body only if the body's range interval (K sigmas) contains the echo's range: with history, |median residual|
                    <= K (1.25 sigma_h / sqrt(n) + sigma_loc); without (fewer than MIN_N pictures), |residual| <= K sqrt(sigma_h^2 + sigma_loc^2).
                    Bodies are handed out by likelihood (smallest residual in sigmas first), one body per echo, one echo per body.
                    An echo with no body in its interval gets none. There is no 'above my row' test and no fixed row count.
  hold              as order9: an echo that owned a body in `hold` of the recent pictures keeps the term in a picture where the body is missed
K = 2 (two sigmas), HIST / MIN_N = order9's 15 / 5 pictures. BIAS and LOC: chosen on the ride and the external DEV packages together (RESULTS.md 11.7).
O11_LOG=file writes per picture and echo: range, own row, body height, nearest body's foot row and score (to measure BIAS)."""
import collections, json, os

import numpy as np

BIAS, LOC, K, HIST, MIN_N, REL, PEAKS, CLUSTER, EMA = float(os.environ.get('O11_BIAS', '0.0')), float(os.environ.get('O11_LOC', '1.0')), 2.0, 15, 5, 0.3, 3, 0.35, 0.8
SH = os.environ.get('O11_SH', 'online')
ANY, ANY_THR = os.environ.get('SW_ANY') == '1', float(os.environ.get('O11_ANY_THR', '0.25'))      # bodies from the any-object map of the crop (variants/cache10.py), with their own level


def install(V, pk, hold=0.0):
    import crop25 as C
    P = V.P; far = V.p.far; hist = collections.defaultdict(lambda: collections.deque(maxlen=HIST)); ema = collections.defaultdict(float); vh = collections.deque(maxlen=51); log = os.environ.get('O11_LOG'); n_pic = [0]

    class Metres:
        def __getattr__(s_, k): return getattr(far, k)

        def __call__(s_, image, view, objs, odo, t_exp, persons):
            out = far(image, view, objs, odo, t_exp, persons); V._body = {}; V._elig = set(); V._out = set(); n_pic[0] += 1; vh.append(float(view.v_h))
            V._lab = {t: bool(v) for t, v in persons.items()}; V._pers = {}                 # for a class-free name (v29_s11a): the whole-frame person label on the echo; the person map under its body
            d = np.diff(np.array(vh)); sh = 1.4826 * float(np.median(np.abs(d - np.median(d)))) / 2 ** 0.5 if len(d) >= 10 else 0.0
            sh = max(sh, float(P.HORIZON_SD_PX)) if SH == 'cal' else sh if sh > 0.05 else float(P.HORIZON_SD_PX)      # 'cal': never below the calibration's measured shake; a horizon that is not re-estimated per picture says nothing about it
            if not out or not far.past: return out
            T = far.T['stack' if C.STACK else 'single']; rec = far.past[-1]; ob = {o['tid']: o for o in objs}; peaks = []; hps = []
            for tid, e in out.items():
                if tid not in rec['maps'] or rec['maps'][tid][1] is None: continue
                f, m = rec['maps'][tid]; Z = ob[tid]['z_cam']; hp = C.HK / Z; hps.append(hp); b = C.boxmean(m, hp).copy(); tu = C.P.CORRIDOR_HALF_M * C.P.F_PX / Z; x = np.arange(C.N)
                b[:, np.abs(x - C.FX) > tu + 1] = 0; b[np.abs(np.arange(C.N) - C.FY) > K * (sh ** 2 + LOC ** 2) ** 0.5 + BIAS * hp + 2] = 0; top = None
                for _ in range(PEAKS):
                    y_, x_ = np.unravel_index(int(np.argmax(b)), b.shape); s = float(b[y_, x_])
                    if s <= (ANY_THR if ANY else T['threshold']) or (top is not None and s < REL * top): break
                    top = s if top is None else top; peaks.append((f[0] + x_ - C.FX, f[1] + y_ - C.FY, s)); b[:, max(0, int(x_ - 0.5 * hp) - 1):int(x_ + 0.5 * hp) + 2] = 0
            for t in out: out[t]['term'] = 0.0
            bodies = []
            if peaks:
                w = CLUSTER * float(np.mean(hps))
                for u, v, s in sorted(peaks, key=lambda p: -p[2]):
                    c = next((c for c in bodies if abs(c['u'] - u) < max(w, 2.0)), None)
                    if c is None: bodies.append(dict(u=u, vs=[v], s=s))
                    else: c['vs'].append(v)
                for c in bodies: c['v'] = float(np.median(c['vs']))
            ech = sorted(out, key=lambda t: ob[t]['z_cam']); cand = []
            for t in ech:
                Z = ob[t]['z_cam']; row = view.row_of(Z); hp = C.HK / Z
                if log:
                    nb = min(bodies, key=lambda c: abs(c['v'] - row)) if bodies else None
                    with open(log, 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=pk.get('name'), n=n_pic[0], tid=t, z=round(Z, 1), s_obj=round(ob[t]['s_obj'], 1), row=round(row, 2), hp=round(hp, 2), v=None if nb is None else round(nb['v'], 2), s=None if nb is None else round(nb['s'], 4), sh=round(sh, 2))) + '\n')
                if not bodies or t in getattr(V, '_sw10_out', ()): V._out.add(t); continue
                res = [(c['v'] - BIAS * hp) - row for c in bodies]; j = int(np.argmin(np.abs(res))); hist[t].append(res[j]); n = len(hist[t])
                if n >= MIN_N: tol = K * (1.25 * sh / n ** 0.5 + LOC); m = float(np.median(hist[t]))
                else: tol = K * (sh ** 2 + LOC ** 2) ** 0.5; m = res[j]
                for i, r in enumerate(res):
                    r_s = m + (r - res[j])                                                    # the smoothed residual of the nearest body, moved to this body by their distance in this picture
                    if abs(r_s) <= tol: cand.append((abs(r_s) / tol, t, i))
                if not any(c[1] == t for c in cand): V._out.add(t)
            got_e, got_b = set(), set()
            for _, t, i in sorted(cand):
                if t in got_e or i in got_b: continue
                got_e.add(t); got_b.add(i); c = bodies[i]; Z = ob[t]['z_cam']; j = next((q for q, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1)
                out[t].update(term=T['term'][j], u=float(c['u']), v=float(c['v']), score=c['s']); V._body[t] = (float(c['u']), float(c['v']), float(c['s']))
                per = getattr(far.net, 'per10', None); k_ = list(rec['maps']).index(t) if t in rec['maps'] else None
                if ANY and per is not None and k_ is not None and k_ < len(per):          # is the body a person by the person map of the same crop (v25's own threshold)?
                    f = rec['maps'][t][0]; bm = C.boxmean(per[k_], C.HK / Z); y0, x0 = int(round(c['v'] - f[1] + C.FY)), int(round(c['u'] - f[0] + C.FX))
                    V._pers[t] = bool(bm[max(0, y0 - 3):y0 + 4, max(0, x0 - 2):x0 + 3].max(initial=0.0) > T['threshold'])
            V._elig = set(ech) - V._out
            if hold:
                for t in ech:
                    got = out[t]['term'] > 0; ema[t] = EMA * ema[t] + (1 - EMA) * got
                    if not got and t in V._elig and ema[t] >= hold:
                        Z = ob[t]['z_cam']; j = next((q for q, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1); out[t]['term'] = T['term'][j]; out[t]['held'] = True
            return out
    V.p.far = Metres()
