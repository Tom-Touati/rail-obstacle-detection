"""Step 9, idea B (IDEAS.md): hand the bodies of the zoomed second look to the radar echoes by ORDER, not by the row each echo expects.
Why: v25's far crop asks every echo 'is there a person near my foot row'. On the ride all four echoes ahead (switch 2, two workers, tripod)
find the SAME body with scores 0.5-0.9, and the one whose expected row happens to fit best takes it. The expected rows of the echoes are
3-7 rows apart, the horizon of a picture is off by up to 5 rows (the same for all echoes of the picture), so the switch echo 50 m in front
of the workers wins in some pictures and is named 'person'.
Here, per picture:
  bodies   in every echo's crop map (person probability per source pixel) the box mean of a person at that range; up to 3 peaks per map
           (the next peak at least half a body to the side, and at least REL of the best); peaks of different echoes at one column are one body
  order    bodies sorted near -> far by foot row, eligible echoes by range; the k-th body goes to the k-th eligible echo whose gate (v25's row
           tolerance, doubled) it lies in. An echo without a body gets no crop term.
  eligible mode 'median': an echo is out while the body nearest to its row has, over the last HIST pictures (at least MIN_N), a median foot row
           more than ABOVE rows above the echo's own row: evidence that starts beyond an echo is not its own (idea O, as a median over
           pictures because one picture's rows are off by more than the gap).
           mode 'oracle': echoes at the labelled switch places of the recording are out (what the order rule gives ONCE a switch class
           exists; uses the labels, so it is an upper bound, not a result).
  hold     (idea C, simplest form) an eligible echo that had its body in at least `hold` of the recent pictures (running mean over about 1 s) keeps
           the crop term in a picture where the body is missed
Only the term of the crop changes (which echo gets it); thresholds and the table are far25.json's."""
import collections

import numpy as np

import os
REL, HIST, MIN_N, ABOVE = 0.3, 15, 5, float(os.environ.get('O9_ABOVE', '2.0'))
PEAKS, GATE_K, EMA, CLUSTER = 3, 2.0, 0.8, 0.35      # step 11: the numbers that were written into the code below, named so that explain11.py can sweep them (values unchanged)
FOOT = os.environ.get('O9_FOOT', 'median')


def install(V, pk, mode='median', hold=0.0):
    import crop25 as C
    far = V.p.far; hist = collections.defaultdict(lambda: collections.deque(maxlen=HIST)); sw = list(pk.get('switches', [])); ema = collections.defaultdict(float)

    class Order:
        def __getattr__(s_, k): return getattr(far, k)

        def __call__(s_, image, view, objs, odo, t_exp, persons):
            out = far(image, view, objs, odo, t_exp, persons); V._body = {}; V._elig = set(); V._out = set()      # for variants/vest9.py: which echo holds which body in this picture
            if not out or not far.past: return out
            T = far.T['stack' if C.STACK else 'single']; rec = far.past[-1]; ob = {o['tid']: o for o in objs}; peaks = []; hps = []
            for tid, e in out.items():
                if tid not in rec['maps'] or rec['maps'][tid][1] is None: continue
                f, m = rec['maps'][tid]; Z = ob[tid]['z_cam']; hp = C.HK / Z; hps.append(hp); b = C.boxmean(m, hp).copy(); tu = C.P.CORRIDOR_HALF_M * C.P.F_PX / Z; x = np.arange(C.N)
                b[:, np.abs(x - C.FX) > tu + 1] = 0; b[np.abs(np.arange(C.N) - C.FY) > GATE_K * view.row_tol(Z) + 2] = 0; top = None
                for _ in range(PEAKS):
                    y_, x_ = np.unravel_index(int(np.argmax(b)), b.shape); s = float(b[y_, x_])
                    if s <= T['threshold'] or (top is not None and s < REL * top): break
                    top = s if top is None else top; peaks.append((f[0] + x_ - C.FX, f[1] + y_ - C.FY, s)); b[:, max(0, int(x_ - 0.5 * hp) - 1):int(x_ + 0.5 * hp) + 2] = 0
            if not peaks: return out
            w = CLUSTER * float(np.mean(hps)); bodies = []
            for u, v, s in sorted(peaks, key=lambda p: -p[2]):                    # peaks of several echoes at one column: one body (foot row = their median)
                c = next((c for c in bodies if abs(c['u'] - u) < max(w, 2.0)), None)
                if c is None: bodies.append(dict(u=u, vs=[v], s=s))
                else: c['vs'].append(v)
            for c in bodies: c['v'] = float(np.median(c['vs'])) if FOOT == 'median' else float(c['vs'][0])      # 'best': the foot row of the best-scoring box (each echo's box is searched near its own row, so the median leans towards the echoes)
            bodies.sort(key=lambda c: -c['v']); ech = sorted(out, key=lambda t: ob[t]['z_cam']); elig = []
            for t in ech:
                Z = ob[t]['z_cam']; row = view.row_of(Z); near = min(bodies, key=lambda c: abs(c['v'] - row)); hist[t].append(near['v'] - row)
                if mode == 'oracle': ok = not any(abs(ob[t]['s_obj'] - s_) <= 15.0 for s_ in sw)
                else: ok = not (len(hist[t]) >= MIN_N and float(np.median(hist[t])) < -ABOVE)
                ok = ok and t not in getattr(V, '_sw10_out', ())                 # step 10: an echo that variants/switch10.py explained as a switch in the last picture collects no body
                out[t]['term'] = 0.0
                if ok: elig.append(t)
                else: V._out.add(t)
            k = 0
            for c in bodies:
                while k < len(elig):
                    t = elig[k]; Z = ob[t]['z_cam']; k += 1
                    if abs(c['v'] - view.row_of(Z)) <= GATE_K * view.row_tol(Z) + 2:
                        j = next((i for i, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1); out[t].update(term=T['term'][j], u=float(c['u']), v=float(c['v']), score=c['s']); V._body[t] = (float(c['u']), float(c['v']), float(c['s'])); break
            V._elig = set(elig)
            if hold:                                                              # idea C in its simplest form: the answers of several pictures count together. An eligible echo that had its body in
                for t in ech:                                                     # at least `hold` of the recent pictures (running mean, 1 s memory) keeps the crop term in a picture where the body is missed
                    got = out[t]['term'] > 0; ema[t] = EMA * ema[t] + (1 - EMA) * got
                    if not got and t in elig and ema[t] >= hold:
                        Z = ob[t]['z_cam']; j = next((i for i, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1); out[t]['term'] = T['term'][j]; out[t]['held'] = True
            return out
    V.p.far = Order()
