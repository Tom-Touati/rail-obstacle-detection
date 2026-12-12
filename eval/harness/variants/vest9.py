"""Step 9, idea A (IDEAS.md): a hi-vis vest over dark legs at the size the radar range dictates. CPU only; needs the picture, the radar range
and the track axis (the previous picture's would do), not this picture's mask: a branch beside the segmenter.
An EXTRA route to 'person' only: it can raise a radar row, never lower one. It names only people in hi-vis clothing.
Per radar row farther than Z_MIN (nearer, the segmenter sees the body):
  window   our band's column at the row's range +- 1.5 m, rows from the foot row - 2.2 m - SLACK to the foot row + SLACK, enlarged UP times
  colour   Lab; c = b* - a* (yellow-green) minus its local mean (21 picture pixels); L
  template vest box 0.5 m x 0.6 m with high c directly above a leg box 0.4 m x 0.8 m darker than the window's median L:
           score = mean c in the vest box + K_L * (median L - mean L in the leg box); z = (score - median) / (1.4826 MAD) over the window
  peaks    up to 2 per row's window (half a body apart), the foot of a peak = the leg box's lower edge
  order    as idea B: the peaks of all rows at one column are one body; bodies sorted by foot row, radar rows by range; the k-th body goes
           to the k-th eligible row whose window holds it; a row is out while its nearest body's foot lies more than ABOVE rows above its
           own foot row in the median of the last HIST pictures
  sum      per row a forgetting sum (the solution's CAM_FORGET) of llr = clip(GAIN * (z - Z0), -NEG, POS) of its body, 0 without a body;
           the body must stay within LAT m of its median lateral place over the last pictures, otherwise the picture counts at most 0
  'person' when the sum passes LEVEL; the row's log-odds + KAPPA * min(sum, CAP).
Z0 = 3.5: IDEAS.md measured the strongest OTHER peak of a corridor window at 3.0-3.3 (median) and the workers at 3.9-7.4; nothing was
fitted to the workers' classification distance. Every row carries _v9 = [sum, z of its body or None, lateral m or None]."""
import collections, math

import cv2
import numpy as np

Z_MIN, UP, SLACK, K_L, Z0, GAIN, NEG, POS, LAT, HIST, MIN_N, ABOVE, KAPPA, CAP = 250.0, 4, 6, 0.5, 3.5, 0.5, 0.3, 1.0, 0.5, 15, 5, 2.0, 0.5, 4.0


def peaks(img, u, v, s):
    """-> [(z, u of the body, foot row)] in picture coordinates, best first. The crude score that IDEAS.md measured on the ride: Lab (b* - a*),
    3 x 5 box minus 21 x 21 box, in units of its standard deviation over a 240 x 75 window around the place; the peak is the vest, the foot is
    taken 1.2 m below it. (A sized vest-over-legs template with a median / MAD z was tried first: the workers scored 2.0-2.5 against 1.4-2.0
    on the tripod's place, no separation, because the small window is mostly the body itself.)"""
    H, W = img.shape[:2]; X0, X1, Y0, Y1 = int(max(0, u - 120)), int(min(W, u + 120)), int(max(0, v - 45)), int(min(H, v + 30))
    if X1 - X0 < 60 or Y1 - Y0 < 30: return []
    lab = cv2.cvtColor(img[Y0:Y1, X0:X1], cv2.COLOR_BGR2LAB).astype(np.float32); c = lab[..., 2] - lab[..., 1]; sc = cv2.blur(c, (3, 5)) - cv2.blur(c, (21, 21)); sd = float(sc.std()) + 1e-3
    x0, x1 = int(max(0, u - 1.5 * s - 2 - X0)), int(min(X1 - X0, u + 1.5 * s + 3 - X0)); y0, y1 = int(max(0, v - 2.2 * s - SLACK - Y0)), int(min(Y1 - Y0, v - 0.6 * s + SLACK + 1 - Y0))
    if x1 - x0 < 3 or y1 - y0 < 3: return []
    z = sc[y0:y1, x0:x1] / sd; out = []
    for _ in range(2):
        y, x = np.unravel_index(int(np.argmax(z)), z.shape); val = float(z[y, x])
        if val <= 0: break
        out.append((val, X0 + x0 + x, Y0 + y0 + y + 1.2 * s)); z[:, max(0, int(x - 0.5 * s)):int(x + 0.5 * s) + 1] = -9.0
    return out


def install(V, level=2.0, low=0.5, gate=False):
    """gate=False: the vest route alone (its own order rule). gate=True: ONE sum per echo over pictures, fed only by what idea B's order rule
    (variants/order9.py) lets the echo collect: + C_LLR scaled by the crop's soft person score when the echo holds a body in this picture,
    - C_MISS when it is eligible and holds none, + the vest term when a vest peak lies at the body's column. The name is earned above
    `level` and kept until the sum falls below `low` (hysteresis)."""
    f0, s0 = V.frame, V.start; st = {}; lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4)); C_LLR, C_MISS = 1.0, 0.3

    def start(pk): s0(pk); st.clear(); V._body = {}; V._elig = set()

    def frame(f):
        V._body = {}; V._elig = set(); V._out = set(); rows, ms = f0(f); p = V.p; P = V.P; ax = getattr(getattr(p, 'blob', None), 'ax', None); img = f.get('image')
        if ax is None or img is None or img.shape[0] < 100: return rows, ms
        vh = ax.v_h; spd = p.ego.speed() if p.ego.ready() else 0.0; E = []; pk_ = []
        for r in rows:
            z = max(r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0, 1.0)
            if 'radar' not in r['sources'] or z < Z_MIN: continue
            s = P.F_PX / z; v = vh + P.F_FOOT / z; u = float(ax.u[int(np.clip(v, 0, ax.H - 1))]); q = st.setdefault(r['id'], dict(sum=0.0, on=False, res=collections.deque(maxlen=HIST), lat=collections.deque(maxlen=HIST)))
            pp = peaks(img, u, v, s); E.append((z, r, s, v, u, q, pp)); pk_ += [(zz, uu, vv, s) for zz, uu, vv in pp]
        got = {}
        if not gate:
            bodies = []
            for zz, uu, vv, s in sorted(pk_, key=lambda t: -t[0]):                # peaks of several rows at one column: one body
                c = next((c for c in bodies if abs(c['u'] - uu) < max(0.35 * 1.75 * s, 2.0)), None)
                if c is None: bodies.append(dict(u=uu, vs=[vv], z=zz))
                else: c['vs'].append(vv)
            for c in bodies: c['v'] = float(np.median(c['vs']))
            bodies.sort(key=lambda c: -c['v']); E.sort(key=lambda e: e[0]); k = 0; elig = []
            for e in E:
                z, r, s, v, u, q, pp = e
                if bodies: q['res'].append(min(bodies, key=lambda c: abs(c['v'] - v))['v'] - v)
                if not (len(q['res']) >= MIN_N and float(np.median(q['res'])) < -ABOVE): elig.append(e)
            for c in bodies:
                while k < len(elig):
                    z, r, s, v, u, q, pp = elig[k]; k += 1
                    if abs(c['v'] - v) <= SLACK + 1 and abs(c['u'] - u) <= 1.5 * s + 2: got[r['id']] = c; break
        for z, r, s, v, u, q, pp in E:
            zz = lat = None; llr = 0.0
            if gate:
                tid = int(r['id'][1:]) if r['id'][1:].isdigit() else None; b = V._body.get(tid)
                if b is not None:
                    llr = C_LLR * max(0.2, min(1.0, 2.0 * b[2])); near = [t for t in pp if abs(t[1] - b[0]) <= max(0.5 * 1.75 * s, 2.0)]
                    if near: zz = max(t[0] for t in near); lat = (b[0] - u) / s; llr += max(-NEG, min(POS, GAIN * (zz - Z0)))
                elif tid in V._elig: llr = -C_MISS
                elif tid in getattr(V, '_out', ()): q['sum'] = min(q['sum'], 0.0); q['on'] = False      # ruled out by the order rule: what it collected before was another echo's body
            else:
                c = got.get(r['id'])
                if c is not None:
                    zz = c['z']; lat = (c['u'] - u) / s; llr = max(-NEG, min(POS, GAIN * (zz - Z0)))
                    if len(q['lat']) >= 3 and abs(lat - float(np.median(q['lat']))) > LAT: llr = min(llr, 0.0)
                    q['lat'].append(lat)
            q['sum'] = max(-2.0, min(8.0, P.CAM_FORGET * q['sum'] + llr)); S = q['sum']; q['on'] = S > level or (q['on'] and S >= low)
            r['_v9'] = [round(S, 3), None if zz is None else round(zz, 2), None if lat is None else round(lat, 2)]
            if r['class'] == 'person' and not r.get('_cp'): continue
            if S > 0: r['confidence'] = round(1 / (1 + math.exp(-(lg(float(r['confidence'])) + KAPPA * min(S, CAP)))), 3)
            if q['on'] and r['class'] != 'infrastructure': r['class'] = 'person'; r['_cp'] = True
        return rows, ms
    V.frame, V.start = frame, start
