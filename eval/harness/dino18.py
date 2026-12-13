"""Step 18 (night 2, agent D): the strip detector of step 16 with several strides and a strip memory, embeddings averaged over pictures,
the k-NN store rebuilt with provenance, two-step naming. Study driver; the importable parts are in variants/dino18.py.
Never reads evaluate.py. HELD packages are not read (every package list goes through SPLIT == 'DEV'); the ride is a report only.
    python dino18.py feat OUT PACKAGE...        (GPU, D16_MODEL=v2|v3) the strip's patch embeddings of every picture -> OUT/f_<model>_<package>.npy
                                                (N, rows, 15, 384 float16, unit length) + .json (picture numbers); the axis is step 16's stored one (D18_A = its folder)
    python dino18.py table OUT SPEC [pk=..]     detector table of step 16.2 for one detector spec (see variants/dino18.py SPECS) on the stored embeddings
    python dino18.py sweep OUT SPEC,SPEC,...    the same for several specs, one summary line each
    python dino18.py picture OUT OUT.jpg SPEC pn:i ...   strip | Z map per stride | regions
"""
import collections, glob, json, math, os, sys, time, zlib

import cv2
import numpy as np

cv2.setNumThreads(1)

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import package, load, save, DATA
import dino16 as S16
from variants import dino16 as D
from variants import dino18 as M

A_DIR = os.path.expanduser(os.environ.get('D18_A', '~/harness_dino/out_v3'))          # step 16's stored axis per picture (a_<package>.npz, read-only)


def dev_packages(od):
    have = sorted(os.path.basename(p)[len(f'f_{D.MODEL}_'):-4] for p in glob.glob(os.path.join(od, f'f_{D.MODEL}_*.npy')))
    return [n for n in have if S16.SPLIT(n) == 'DEV']


def smooth_axis(m, g, deg=2, delta=0.3):
    """D18_AXIS=smooth: our track's centre per picture row as a smooth curve instead of the mask's own centre line. The centre line of
    region.centre_line (rows where the mask shows one whole track) is turned into metres across at its distance, x(z) = (u - u_vp) z / F, and a
    polynomial of degree `deg` in z is fitted with Huber weights (delta metres); rows hidden by a thing or merged at a switch then follow the
    curve of the rows before and beyond them instead of jumping. None if fewer than 20 rows show the track."""
    from variants import region as RG
    vh, F, FF, uvp = g['V_H'], g['F_PX'], g['F_FOOT'], g['U_VP']; u = RG.centre_line(m, vh, uvp, F / FF); v = np.arange(len(u), dtype=np.float64); ok = np.isfinite(u) & (v > vh + 6)
    if ok.sum() < 20: return None
    z = FF / (v[ok] - vh); x = (u[ok] - uvp) * z / F; zn = z / 100.0; A = np.stack([zn ** k for k in range(deg + 1)], 1); w = np.ones(len(x))
    for _ in range(8): c = np.linalg.lstsq(A * w[:, None], x * w, rcond=None)[0]; r = np.abs(x - A @ c); w = np.sqrt(np.where(r <= delta, 1.0, delta / np.maximum(r, 1e-9)))
    out = np.full(len(u), np.nan); vv = v > vh + 6; zz = FF / (v[vv] - vh); far = z.max(); zc_ = np.minimum(zz, far) / 100.0; xs = sum(c[k] * zc_ ** k for k in range(deg + 1)); out[vv] = uvp + xs * F / zz      # beyond the farthest row that shows the track the curve is held (in metres across)
    idx = np.arange(len(out)); okk = np.isfinite(out); return np.interp(idx, idx[okk], out[okk]).astype(np.float32)


def gated_axis(m, g, win=1.6, gate_m=0.15, gate_px=2.0, lost=2.0):
    """D18_AXIS=gate: our track's centre followed from the train outward as a physical line. The mask's centre line (region.centre_line) in metres
    across, x(z); going from near to far every row is predicted by a straight line fitted to the ACCEPTED rows between z / win and z; a row
    whose own value lies within gate_m + gate_px pixels of that takes its own value and is accepted, any other row (hidden, merged at a switch,
    stepped aside where a thing hides a rail) takes the prediction. After `lost` x the distance without an accepted row the mask's value is
    taken again. A track cannot step sideways: a step in the centre line is the mask, not the track. None if fewer than 20 rows show it."""
    from variants import region as RG
    vh, F, FF, uvp = g['V_H'], g['F_PX'], g['F_FOOT'], g['U_VP']; u = RG.centre_line(m, vh, uvp, F / FF); H = len(u); v = np.arange(H, dtype=np.float64); ok = np.isfinite(u) & (v > vh + 6)
    if ok.sum() < 20: return None
    out = np.full(H, np.nan); az = []; ax_ = []; n_rep = 0
    for r in range(H - 1, int(vh) + 6, -1):
        z = FF / (r - vh); xm = (u[r] - uvp) * z / F if np.isfinite(u[r]) else None
        if len(az) < 12: xp = None
        else:
            a = np.array(az); b = np.array(ax_); k = a >= z / win
            if k.sum() < 8 or a[-1] < z / lost: xp = None                                  # too little behind, or nothing accepted for a long stretch: take the mask again
            else: c = np.polyfit(a[k], b[k], 1); xp = float(np.polyval(c, z))
        if xm is not None and (xp is None or abs(xm - xp) <= gate_m + gate_px * z / F): x = xm; az.append(z); ax_.append(xm)
        elif xp is not None: x = xp; n_rep += 1
        else: continue
        out[r] = uvp + x * F / z
    idx = np.arange(H); okk = np.isfinite(out)
    return np.interp(idx, idx[okk], out[okk]).astype(np.float32) if okk.sum() >= 20 else None


class AxisCarry:
    """D18_AXIS=carry: our track's centre carried through the rows where the mask does not show it, from the stretch seen before + the odometer.
    The centre line of every mask (region.centre_line) is kept as metres across by PLACE on the line (odometer + distance). Between two pictures
    the centre of a fixed place changes only by a + b x distance in the camera's frame (a sideways shift and a turn of the train: exact for a
    rigid track and small angles), so the stored line is fitted to the new mask's centre line with those two numbers (Huber), and a row whose
    own value is missing or more than TAU(z) = 0.25 m + 2 px off the fitted line takes the carried value. A switch where the mask's centre
    really steps stays as it was first seen. predict(odo) gives the axis for the NEXT picture from the masks so far (causal, as step 16 uses the
    previous picture's axis, here read at the places' new rows)."""
    def __init__(self, g): self.g = g; self.S = np.zeros(0); self.X = np.zeros(0); self.n = [0, 0]

    def update(self, m, odo):
        from variants import region as RG
        g = self.g; vh, F, FF, uvp = g['V_H'], g['F_PX'], g['F_FOOT'], g['U_VP']; u = RG.centre_line(m, vh, uvp, F / FF); v = np.arange(len(u), dtype=np.float64); rows = v > vh + 6
        z = FF / (v[rows] - vh); x = (u[rows] - uvp) * z / F; s_ = odo + z; ok = np.isfinite(x)
        if ok.sum() < 20: return False
        if len(self.S) >= 20:
            pred = np.where((s_ >= self.S[0]) & (s_ <= self.S[-1]), np.interp(s_, self.S, self.X), np.nan); both = ok & np.isfinite(pred)
            if both.sum() >= 20:
                A = np.stack([np.ones(both.sum()), z[both] / 100.0], 1); d = x[both] - pred[both]; w = np.ones(len(d))
                for _ in range(8): c = np.linalg.lstsq(A * w[:, None], d * w, rcond=None)[0]; r = np.abs(d - A @ c); w = np.sqrt(np.where(r <= 0.15, 1.0, 0.15 / np.maximum(r, 1e-9)))
                car = pred + c[0] + c[1] * z / 100.0; bad = np.isfinite(car) & (~ok | (np.abs(x - car) > 0.25 + 2.0 * z / F)); self.n[0] += int(bad.sum()); self.n[1] += int(np.isfinite(car).sum()); x = np.where(bad, car, x); ok = np.isfinite(x)
                far = self.S > s_[ok].max(); self.S, self.X = self.S[far], self.X[far] + c[0] + c[1] * (self.S[far] - odo) / 100.0          # what lies beyond this picture's farthest row is kept, in the new frame
            else: self.S, self.X = np.zeros(0), np.zeros(0)
        o = np.argsort(s_[ok]); self.S = np.concatenate([s_[ok][o], self.S]); self.X = np.concatenate([x[ok][o], self.X]); return True

    def predict(self, odo, H=720):
        if len(self.S) < 20: return None
        g = self.g; vh, F, FF, uvp = g['V_H'], g['F_PX'], g['F_FOOT'], g['U_VP']; v = np.arange(H, dtype=np.float64); rows = v > vh + 6; z = FF / (v[rows] - vh); s_ = odo + z
        x = np.interp(s_, self.S, self.X); out = np.full(H, np.nan); out[rows] = uvp + x * F / z; idx = np.arange(H); ok = np.isfinite(out); return np.interp(idx, idx[ok], out[ok]).astype(np.float32)      # nearer than the stored stretch / beyond it: the end values are held (np.interp)


def feat(od, names):
    Dn = D.Dino()
    for pn in names:
        assert S16.SPLIT(pn) == 'DEV' or os.environ.get('D18_HELD') == '1', pn + ' is not a DEV package (HELD is read only when told to: D18_HELD=1)'
        pk = package(pn); g = pk.get('geometry') or S16.RIDE_G; geo = D.geometry(g); U = {q['i']: q['uc'] for q in np.load(os.path.join(A_DIR, f'a_{pn}.npz'), allow_pickle=True)['frames']}; X = []; C = []; I = []; t0 = time.perf_counter()
        if os.environ.get('D18_AXIS') == 'gate':                                           # the previous picture's mask as in step 16, its centre followed as a line that cannot step sideways
            prev = None; U2 = {}
            for f in pk['frames']:
                m = S16.mask(f); c = gated_axis(m, g) if m is not None else None
                if f['i'] in U: U2[f['i']] = prev if prev is not None else (c if c is not None else U[f['i']])
                prev = c if c is not None else prev
            U = U2; np.save(os.path.join(od, f'u_{D.MODEL}_{pn}.npy'), np.stack([U[i] for i in sorted(U)])); save(os.path.join(od, f'u_{D.MODEL}_{pn}.json'), sorted(U))
        if os.environ.get('D18_AXIS') == 'smooth':                                         # the previous picture's mask as in step 16, but its centre as a smooth curve
            prev = None; U2 = {}
            for f in pk['frames']:
                m = S16.mask(f); c = smooth_axis(m, g, int(os.environ.get('D18_DEG', '2'))) if m is not None else None
                if f['i'] in U: U2[f['i']] = prev if prev is not None else (c if c is not None else U[f['i']])
                prev = c if c is not None else prev
            U = U2; np.save(os.path.join(od, f'u_{D.MODEL}_{pn}.npy'), np.stack([U[i] for i in sorted(U)])); save(os.path.join(od, f'u_{D.MODEL}_{pn}.json'), sorted(U))
        if os.environ.get('D18_AXIS') == 'carry':
            ax = AxisCarry(g); U2 = {}
            for f in pk['frames']:
                if f['i'] in U: c = ax.predict(f['odo']); U2[f['i']] = c if c is not None else U[f['i']]
                m = S16.mask(f)
                if m is not None: ax.update(m, f['odo'])
            U = U2; np.save(os.path.join(od, f'u_{D.MODEL}_{pn}.npy'), np.stack([U[i] for i in sorted(U)])); save(os.path.join(od, f'u_{D.MODEL}_{pn}.json'), sorted(U)); print(pn, f'axis carried: {ax.n[0]} of {ax.n[1]} rows replaced', flush=True)
        for f in pk['frames']:
            if f['i'] not in U: continue
            im = cv2.imread(f['img'])
            if im is None: continue
            if im.shape[1] != 1280: im = cv2.resize(im, (1280, 720))
            Fq = Dn.feats(D.strip(im, U[f['i']], g, geo)); X.append(Fq.cpu().numpy().astype(np.float16)); c = Dn.cls.cpu().numpy(); C.append((c / max(np.linalg.norm(c), 1e-9)).astype(np.float16)); I.append(f['i'])
        np.save(os.path.join(od, f'f_{D.MODEL}_{pn}.npy'), np.stack(X)); np.save(os.path.join(od, f'c_{D.MODEL}_{pn}.npy'), np.stack(C)); save(os.path.join(od, f'f_{D.MODEL}_{pn}.json'), dict(i=I, g=g))
        print(pn, len(I), 'pictures', np.stack(X).shape, f'{time.perf_counter() - t0:.0f} s', flush=True)


def stored(od, pn):
    """(picture numbers, embeddings (N, rows, 15, 384) float16 memory-mapped, axis per picture, geometry)"""
    m = load(os.path.join(od, f'f_{D.MODEL}_{pn}.json')); pu = os.path.join(od, f'u_{D.MODEL}_{pn}.npy')
    U = dict(zip(load(pu[:-4] + '.json'), np.load(pu))) if os.path.exists(pu) else {q['i']: q['uc'] for q in np.load(os.path.join(A_DIR, f'a_{pn}.npz'), allow_pickle=True)['frames']}      # this folder's own axis (D18_AXIS=smooth) or step 16's
    return m['i'], np.load(os.path.join(od, f'f_{D.MODEL}_{pn}.npy'), mmap_mode='r'), U, m['g']


def tracks(od, pn, spec, keep=None):
    """dino16.tracks with the detector of a spec on the stored embeddings (same record per picture). keep = {i: ...} filled with the Z maps of those pictures"""
    I, X, U, g = stored(od, pn); pk = package(pn); F = {f['i']: f for f in pk['frames']}; det = M.Multi(g, spec); out = []; z0 = g['F_FOOT'] / (717.0 - g['V_H'])
    for n, i in enumerate(I):
        f = F[i]; uc = U[i]; th = S16.truth(pk, pn, f, g, uc); T = det.step_feats(X[n].astype(np.float32), f['odo']); rows = []
        if keep is not None and i in keep: keep[i] = dict(Z=det.Z.copy(), Zs=[z.copy() for z in det.Zs], tr=[dict(t, reg=t['reg'] and dict(t['reg'])) for t in T])
        for t in T:
            on = min((h for h in th if abs(h['z'] - t['z']) <= S16.tol(h['z'])), key=lambda h: (h['kind'] == 'people', abs(h['z'] - t['z'])), default=None); near = any(abs(h['z'] - t['z']) <= 2 * S16.tol(h['z']) for h in th)
            el = det.ellipse(t['reg'], uc) if t['reg'] is not None else None
            rows.append(dict(id=t['id'], z=round(t['z'], 1), lat=round(t['lat'], 2), zs=round(t['zs'], 2), s=round(t['s'], 1), n=t['n'], w_m=round(t['w_m'], 2), h_m=round(t['h_m'], 2), el=el, on=on and on['name'], near=near, zone=S16.zone(pn, pk, f, t['z']),
                             cells=t['reg']['cells'].tolist() if t['reg'] is not None else None, wide=t['reg'].get('wide') if t['reg'] is not None else None, deep=t['reg'].get('deep') if t['reg'] is not None else None))
        sc = f.get('scale', 1.0); zmin = z0 if sc >= 0.9 else 1.15 * z0 / sc
        for t in rows: t['sim'] = t['z'] < zmin
        out.append(dict(i=i, odo=f['odo'], kind=f.get('kind', 'real'), zone=S16.zone(pn, pk, f, 60.0), zmin=zmin, th=th, tr=rows))
    return dict(pn=pn, g=g, z0=z0, frames=out)


def table(od, spec, names, tag=None):
    """step 16.2's table for one spec; the tracks go to OD/<tag>/tr_<package>.json"""
    sub = os.path.join(od, tag or spec.replace(':', '_').replace(',', '-').replace('+', 'p')); os.makedirs(sub, exist_ok=True); orig = S16.tracks
    S16.tracks = lambda _od, pn: tracks(od, pn, spec)
    try: print(f'#### spec {spec}'); return S16.table(sub, names)
    finally: S16.tracks = orig


LAB = dict(c='both sides', b='before only', y='beyond only', m='memory, lag', n='before, same column')


def picture(od, dst, spec, cases, hh=440, show=None):
    """one row per case 'package:thing@metres' (or 'package:#picture'): the strip with the thing's distance marked (green ticks) | the Z map of every
    term of the spec (hot patches outlined) | the strip with this picture's hot regions (yellow) and the confirmed tracks' regions (green on the
    labelled thing, red elsewhere)"""
    comb, terms, _ = M.parse(show or spec); rows = []                                  # show = a spec whose terms' maps are drawn (the regions and tracks stay the first spec's)
    for c in cases:
        pn, what = c.split(':'); pk = package(pn); I, X, U, g = stored(od, pn); F = {f['i']: f for f in pk['frames']}; zt = None
        if what[0] == '#': i = int(what[1:]); nm = None
        else:
            nm, zt = what.split('@'); zt = float(zt); o = next(o for o in list(pk['objects']) + S16.EXTRA.get(pn, []) if nm in o['name']); zof = lambda i: (o['z'].get(str(i)) if 'z' in o else o['s'] - F[i]['odo']) or 1e9
            i = min(I, key=lambda i: abs(zof(i) - zt)); zt = zof(i); nm = o['cls']
        keep = {i: None}; r = tracks(od, pn, spec, keep); k = keep[i]; fr = next(f for f in r['frames'] if f['i'] == i); det = M.Multi(g, spec)
        if show: k2 = {i: None}; tracks(od, pn, show, k2); k = dict(k, Zs=k2[i]['Zs'])
        zts = [t[3] or det.zt for t in terms]; im = cv2.imread(F[i]['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
        st = D.strip(im, U[i], g); sc = hh / st.shape[0]; P = D.P; up = lambda x, nearest=False: cv2.resize(x, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST if nearest else cv2.INTER_AREA)
        def mark(x):
            if zt is not None: it = int(np.argmin(np.abs(det.zc - zt)) * P * sc + P * sc / 2); cv2.line(x, (0, it), (9, it), (0, 255, 0), 2); cv2.line(x, (x.shape[1] - 10, it), (x.shape[1] - 1, it), (0, 255, 0), 2)
            return x
        def cells(x, cc, col, th=1):
            for ci, cj in cc: cv2.rectangle(x, (int(cj * P * sc), int(ci * P * sc)), (int((cj + 1) * P * sc) - 1, int((ci + 1) * P * sc) - 1), col, th)
        tiles = [mark(up(st))]
        for (kind, a, b, _), Z in zip(terms, k['Zs']):
            hm = up(cv2.applyColorMap(np.clip(np.kron(Z / (2 * det.zt), np.ones((P, P))) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO), True); cells(hm, np.argwhere(Z >= det.zt), (255, 255, 255))
            cv2.putText(hm, LAB.get(kind, kind) + f' {a:g}' + ('' if b is None else f'-{b}') + ' rows', (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (120, 255, 255), 1, cv2.LINE_AA); tiles.append(mark(hm))
        last = up(st)
        for bl in det.blobs(k['Z'] >= det.zt, k['Z']): cells(last, bl['cells'], (0, 255, 255))
        for t, q in zip(k['tr'], fr['tr']):
            if t['reg'] is not None: cells(last, t['reg']['cells'], (0, 255, 0) if q['on'] and not q['on'].startswith('bystander') else (0, 0, 255), 2)
        tiles.append(mark(last)); row = np.concatenate([np.pad(x, ((0, 0), (0, 4), (0, 0))) for x in tiles], 1); row = np.pad(row, ((20, 4), (0, 0), (0, 0)))
        cv2.putText(row, f"{pn} picture {i}: {nm or 'no label'}" + ('' if zt is None else f' at {zt:.0f} m') + f"; confirmed tracks: {', '.join(str(round(q['z'])) + ' m' + (' (on it)' if q['on'] else '') for q in fr['tr']) or 'none'}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA); rows.append(row)
    w = max(r.shape[1] for r in rows); h = max(r.shape[0] for r in rows); rows = [np.pad(r, ((0, h - r.shape[0]), (0, w - r.shape[1]), (0, 0))) for r in rows]; cols = 2 if len(rows) > 3 else 1; rows += [np.zeros_like(rows[0])] * (-len(rows) % cols)
    cv2.imwrite(dst, np.concatenate([np.concatenate(rows[k::cols], 0) for k in range(cols)], 1), [cv2.IMWRITE_JPEG_QUALITY, 88])


# ---------------------------------------------------------------- regions with their embeddings: single picture and averaged over pictures (parts b, c, d)
def ride_extra(pk):
    """the ride's harmless radar places as labelled 'things' of the tables: the motor cover and the switch echoes, each with a person-sized box so that the comparison with the workers is like for like"""
    return [dict(name=f'switch_echo_{k}', cls='switch echo', kind='infrastructure', s=float(s_), lat=0.0, h=1.8, w=0.55) for k, s_ in enumerate(pk.get('switches', []))]


def box_el(bx):
    """a label box as the ellipse record of a track (centre, semi-axes, angle, foot row, box)"""
    x0, y0, x1, y1 = bx; w, h = x1 - x0, y1 - y0
    return ((float((x0 + x1) / 2), float((y0 + y1) / 2)), (float(max(w, h) / 2), float(min(w, h) / 2)), 90.0 if h >= w else 0.0, float(y1), tuple(float(x) for x in bx))


NREG = (3, 5, 9); CLEAR_EVERY = 5


def regions(od, spec, names, tag, trfrom=None):
    """per package: the region-mean patch embedding of every confirmed track's region (kind 'track', every picture) and of the patches under every
    labelled thing's box (kind 'label'; things the detector need not mark), for this picture alone and averaged over the last N = 3 / 5 / 9 pictures
    with the region REGISTERED at its foot: the strip is locally isotropic, so a thing keeps its shape in patch rows at every distance and the same
    cells shifted by ln(distance then / distance now) / rho rows show the same thing (flat or upright); weights = its size then (1 / distance).
    trfrom = the tracks of another folder (the same regions with another model's embeddings).
    -> OD/<tag>/reg_<package>.npz: X (n, 4, 384) float16 = [single, reg 3, reg 5, reg 9], each the mean of unit patch vectors (not renormalised), recs"""
    sub = os.path.join(od, tag); os.makedirs(sub, exist_ok=True)
    for pn in names:
        r = load(os.path.join(trfrom, f'tr_{pn}.json')) if trfrom else tracks(od, pn, spec); save(os.path.join(sub, f'tr_{pn}.json'), r); I, X, U, g = stored(od, pn); geo = D.geometry(g); pk = package(pn); Fr = {f['i']: f for f in pk['frames']}; src = 'ride' if pn == 'ride' else pk['sim']['src']
        det = D.Detector(g); rho = D.P / (g['F_FOOT'] / g['F_PX'] * D.RES); nr = det.nr; hist = []; E = []; recs = []; ex = (ride_extra(pk) if pn == 'ride' else []) + places(pn); rng = np.random.default_rng(zlib.crc32(pn.encode()))
        for n, fr in enumerate(r['frames']):
            Fq = X[n].astype(np.float32); f = Fr[fr['i']]; uc = U[fr['i']]; it = []; ths = list(fr['th'])
            for o in ex:
                z = o['s'] - f['odo']; v = g['V_H'] + g['F_FOOT'] / max(z, 1e-3); s_ = g['F_PX'] / max(z, 1e-3)
                if z > 3 and v < 719: u = float(uc[int(v)]) + o['lat'] * s_; ths.append(dict(name=o['name'], cls=o['cls'], kind=o['kind'], z=float(z), box=(u - o['w'] * s_ / 2, v - o['h'] * s_, u + o['w'] * s_ / 2, v), flat=False))
            for t in fr['tr']:
                if t['cells'] is not None: it.append((np.array(t['cells']), dict(kind='track', id=t['id'], on=t['on'], near=t['near'], sim=t['sim'], zone=t['zone'], z=t['z'], s=t['s'], zs=t['zs'], n=t['n'], el=t['el'])))
            for h in ths:
                if h['box'] is not None and h['kind'] != 'people' and h['z'] >= fr['zmin'] and g['F_PX'] / h['z'] >= D.S_MIN:
                    it.append((S16.box_cells(h['box'], uc, g, geo), dict(kind='label', id=-1, on=h['name'], near=True, sim=False, zone=S16.zone(pn, pk, f, h['z']), z=h['z'], s=g['F_PX'] / h['z'], el=box_el(h['box']))))
            if fr['i'] % CLEAR_EVERY == 0 and (pn == 'ride' or pk['sim']['kind'] == 'drive'):   # person-sized boxes on clear places of our track (kind 'clear'): the far-size negatives no false track gives
                for z in np.exp(rng.uniform(math.log(max(fr['zmin'], 30.0)), math.log(g['F_PX'] / D.S_MIN), 2)):
                    v = g['V_H'] + g['F_FOOT'] / z; s_ = g['F_PX'] / z
                    if v >= 719 or any(abs(h['z'] - z) <= 3 * S16.tol(h['z']) for h in ths): continue
                    u = float(uc[int(v)]); bx = (u - 0.275 * s_, v - 1.8 * s_, u + 0.275 * s_, v); it.append((S16.box_cells(bx, uc, g, geo), dict(kind='clear', id=-2, on=None, near=False, sim=False, zone=S16.zone(pn, pk, f, z), z=float(z), s=float(s_), el=box_el(bx))))
            for cells, m in it:
                th = next((h for h in ths if h['name'] == m['on']), None); e = [Fq[cells[:, 0], cells[:, 1]].mean(0)]; acc = e[0] / m['z']; wsum = 1.0 / m['z']; k = 1
                for N in NREG:
                    while k < N and k <= len(hist):
                        o_, Fp = hist[-k]; zt = m['z'] + (f['odo'] - o_); q = cells[:, 0] - math.log(max(zt, 1e-3) / m['z']) / rho; k += 1
                        if zt <= 0 or q.min() < 0: continue
                        i0 = np.clip(np.floor(q).astype(int), 0, nr - 2); w1 = (q - i0)[:, None]; acc = acc + ((1 - w1) * Fp[i0, cells[:, 1]] + w1 * Fp[i0 + 1, cells[:, 1]]).mean(0) / zt; wsum += 1.0 / zt
                    e.append(acc / wsum)
                E.append(np.stack(e)); recs.append(dict(m, pn=pn, src=src, i=fr['i'], odo=f['odo'], pix=fr['kind'], cls=th and th['cls'], flat=bool(th and th['flat']), nc=int(len(cells))))
            hist.append((f['odo'], Fq)); hist = hist[-(max(NREG) - 1):]
        np.savez_compressed(os.path.join(sub, f'reg_{pn}.npz'), X=np.array(E, np.float16).reshape(-1, 1 + len(NREG), X.shape[-1]), recs=json.dumps(recs)); print(pn, len(recs), 'regions:', dict(collections.Counter(r_['kind'] for r_ in recs)), flush=True)


def load_regions(od, tag, names=None):
    """(X (n, 4, 384) float32, recs) of the packages' regions; each rec gets 'k' = its row"""
    X = []; R = []
    for p in sorted(glob.glob(os.path.join(od, tag, 'reg_*.npz'))):
        pn = os.path.basename(p)[4:-4]
        if names is not None and pn not in names: continue
        z = np.load(p); X.append(z['X'].astype(np.float32)); R += json.loads(str(z['recs']))
    sub = sublabels()
    for k, r in enumerate(R):
        r['k'] = k; r['key'] = (r['pn'], r['i'], r['kind'], r['id'], r['on'], round(r['z'], 1)); r['place'] = PLACE.get(r['src'], r['src']); e = sub.get((r['pn'], str(r['id']))) if r['kind'] == 'track' and not r['cls'] else None
        if e in THINGS: r['cls'] = e; r['on'] = 'by eye'; r['near'] = True               # a labelled thing seen where its label does not put it
        elif e == 'unlabelled thing': r['near'] = True                                   # a real thing without a label: neither a false track nor a store entry
    return np.concatenate(X), R


def dtx(od, tag, every_label=2, batch=8):
    """(GPU; TORCH_HOME and PYTHONPATH as for dinotxt16.py) dino.txt's own embeddings of every region of `regions`: the 224 px crop CLIP would get (a
    square 2.8 m wide, centre 1 m above the foot), plain -> (a) class token + patch average of the whole crop (2048), (b) mean of the patch tokens
    inside the region's ellipse (1024), both NOT normalised so that they can be averaged over pictures -> OD/<tag>/dtx.npz (+ the text matrices)"""
    import dinotxt16 as DT
    from variants import highlight as HL
    M_ = DT.DinoTxt(); t = M_.t; X, R = load_regions(od, tag); R = [r for r in R if r['el'] is not None and (r['kind'] == 'track' or r['i'] % every_label == 0)]; R.sort(key=lambda r: (r['pn'], r['i'])); E = []; Q = []; K = []; img = {}; t0 = time.perf_counter()
    def flush(B):
        if not B: return
        x = t.from_numpy(np.ascontiguousarray(np.stack([b[0] for b in B])[..., ::-1])).cuda().permute(0, 3, 1, 2).float() / 255.0; x = (x - M_.mean) / M_.std
        with t.no_grad(), t.autocast('cuda', dtype=t.float16): c, p = M_.m.get_visual_class_and_patch_tokens(x)
        c = c.float(); p = p.float(); mk = t.from_numpy(np.stack([b[1] for b in B]).reshape(len(B), -1)).cuda().float()
        E.append(t.cat([c, p.mean(1)], -1).cpu().numpy().astype(np.float16)); Q.append(((p * mk[..., None]).sum(1) / mk.sum(1, keepdim=True).clamp(min=1)).cpu().numpy().astype(np.float16)); K.extend(b[2] for b in B)
    B = []; PK = {}
    for r in R:
        key = (r['pn'], r['i'])
        if key not in img:
            if r['pn'] not in PK: PK.clear(); PK[r['pn']] = {f['i']: f['img'] for f in package(r['pn'])['frames']}
            img.clear(); im = cv2.imread(PK[r['pn']][r['i']]); img[key] = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
        el = r['el']; bx = D.crop_box(el, r['s']); B.append((HL.cut(img[key], bx), DT.ell_mask(bx, el), r['k']))
        if len(B) == batch: flush(B); B = []
    flush(B)
    np.savez_compressed(os.path.join(od, tag, 'dtx.npz'), E=np.concatenate(E), Q=np.concatenate(Q), k=np.array(K), Tc=M_.Tc.cpu().numpy(), Tp=M_.Tp.cpu().numpy(), Xc=M_.Xc.cpu().numpy(), Xp=M_.Xp.cpu().numpy(), scale=M_.scale,
                        text=json.dumps(dict(TEXT=DT.TEXT, NAMES=DT.NAMES, INFRA=DT.INFRA, SCENE=DT.SCENE)))
    print(len(K), 'crops', f'{time.perf_counter() - t0:.0f} s')


# ---------------------------------------------------------------- k-NN on the regions: store rules, leave-one-recording-out, averaged embeddings
THINGS = D.KCLS[:7]; INFRA18 = ['track furniture', 'clear track', 'crossing paving', 'switch points or blade', 'switch frog', 'point machine or cover', 'check rail', 'ballast or vegetation', 'switch closure rails']
K18 = THINGS + INFRA18; SB = ['4-8', '8-12', '12-20', '20-40', '40-80', '80+']
from variants.naming import sbin


PLACE = dict(rg11='yard track with the turnout (11-14)', rg12='yard track with the turnout (11-14)', rg13='yard track with the turnout (11-14)', rg14='yard track with the turnout (11-14)',
             rg46='track with the paved crossing (46, 48, 57a)', rg48='track with the paved crossing (46, 48, 57a)', rg57a='track with the paved crossing (46, 48, 57a)', rg05a='walk 05', rg05c='walk 05')      # recordings of the SAME stretch of track (seen in the pictures): they leave the store together


def sublabels():
    p = os.path.join(HERE, 'infra18_labels.json'); return {tuple(k.split('#')): v for k, v in load(p)['events'].items()} if os.path.exists(p) else {}


def places(pn):
    """the by-eye switch parts of a package as labelled places (infra18_labels.json)"""
    p = os.path.join(HERE, 'infra18_labels.json')
    return [dict(name=f'infra_{n}', cls=c, kind='infrastructure', s=float(s_), lat=float(lat), h=float(h), w=float(w)) for n, (s_, lat, c, w, h) in enumerate(load(p)['places'].get(pn, []))] if os.path.exists(p) else []


def klabel(r, sub={}):
    """the store's class of a region. A thing: its label's class. A false track (on nothing, drives and walks): 'crossing paving' where a paved
    crossing is in view, in a switch zone the by-eye sub-class of its event (infra18_labels.json) or else 'track furniture', elsewhere 'clear
    track'. A clear-place box outside switch zones: 'clear track'. Everything else (the ride's cover and echoes, boxes in switch zones): none."""
    if r['kind'] == 'clear': return None if 'switch' in r['zone'] or 'crossing' in r['zone'] else 'clear track'
    if r['cls']: return r['cls'] if r['cls'] in K18 else None
    if r['kind'] == 'track' and not r['near'] and not r['sim']:
        e = sub.get((r['pn'], str(r['id'])))
        return e if e in K18 else 'crossing paving' if 'crossing' in r['zone'] else 'track furniture' if 'switch' in r['zone'] else 'clear track'
    return None


def in_store(r):
    """which regions become store entries: external recordings only (never the ride; HELD packages are never loaded), every 3rd picture of a track, every 5th of a label box, every 10th clear box"""
    return r['src'] != 'ride' and ((r['kind'] == 'track' and (r['i'] + r['id']) % 3 == 0) or (r['kind'] == 'label' and r['i'] % 5 == 0) or (r['kind'] == 'clear' and r['i'] % 10 == 0))


def unit(X): return X / np.maximum(np.linalg.norm(X, axis=-1, keepdims=True), 1e-9)


def track_mean(X0, R, N):
    """the mean of a region's single-picture embeddings over its own last N pictures (same track / same labelled thing), weighted by size"""
    out = X0.copy(); G = collections.defaultdict(list)
    for r in R:
        if r['kind'] != 'clear': G[(r['pn'], r['kind'], r['id'], r['on'] if r['kind'] == 'label' else None)].append(r)
    for v in G.values():
        v.sort(key=lambda r: r['i'])
        for n, r in enumerate(v):
            q = [x for x in v[max(0, n - N + 1):n + 1] if r['i'] - x['i'] < 2 * N]; out[r['k']] = sum(X0[x['k']] * x['s'] for x in q) / sum(x['s'] for x in q)
    return out


def knn(Xt, Rt, Xs, ys, srcs, k=10, leave='src'):
    """similarity-weighted votes of the k nearest store entries; the test region's own recording (leave='src') or package ('pn') is left out.
    -> votes (n, classes)"""
    V = np.zeros((len(Rt), len(K18)), np.float32); key = np.array([r[leave] for r in Rt]); Y = np.eye(len(K18), dtype=np.float32)[ys]
    for q in sorted(set(key)):
        te = np.nonzero(key == q)[0]; tr = srcs[leave] != q; S = Xt[te] @ Xs[tr].T; o = np.argpartition(-S, k - 1, axis=1)[:, :k]; w = np.maximum(np.take_along_axis(S, o, 1), 0); V[te] = np.einsum('nk,nkc->nc', w, Y[tr][o])
    return V


def auc(p, n):
    if not len(p) or not len(n): return float('nan')
    s_ = np.concatenate([p, n]); o = np.argsort(s_, kind='stable'); rk = np.empty(len(s_)); rk[o] = np.arange(len(s_))
    for v in np.unique(s_[np.r_[False, np.diff(s_[o]) == 0]]): m = s_ == v; rk[m] = rk[m].mean()          # ties get their mean rank
    return float((rk[:len(p)].mean() - (len(p) - 1) / 2) / len(n))


def variants(X, R):
    V = collections.OrderedDict([('1 picture', X[:, 0])] + [(f'registered {N}', X[:, 1 + n]) for n, N in enumerate(NREG)] + [(f'own regions {N}', track_mean(X[:, 0], R, N)) for N in NREG]); return collections.OrderedDict((k, unit(v)) for k, v in V.items())


def store_of(V, R, sub, store=None):
    """(X, y, {src, pn, place}) of the k-NN store: the loaded regions' own store entries (study, leave-out by place), or a store FILE (for
    packages that are not in it, e.g. HELD: nothing is left out then)"""
    if store: z = np.load(store); assert [str(c) for c in z['classes']] == K18; return z['X'].astype(np.float32), z['y'], {q: z[q] for q in ('src', 'pn', 'place')}
    st = [r['k'] for r in R if in_store(r) and klabel(r, sub)]; return V['1 picture'][st], np.array([K18.index(klabel(R[k], sub)) for k in st]), {q: np.array([R[k][q] for k in st]) for q in ('src', 'pn', 'place')}


def avg(od, tag, store=None):
    """part b (ii): the k-NN 'a thing' share and the k-NN class on embeddings of one picture against embeddings averaged over 3 / 5 / 9 pictures
    (registered at the foot; or the mean of the track's own regions). Store = single-picture embeddings (what a run would load), leave one recording out."""
    X, R = load_regions(od, tag); sub = sublabels(); V = variants(X, R); Xs, ys, srcs = store_of(V, R, sub, store)
    print(f'== {tag}: {len(R)} regions; store {len(ys)} entries' + (f' (file {store}: no region of these packages is in it)' if store else '') + ': ' + ', '.join(f'{c} {n}' for c, n in collections.Counter(K18[y] for y in ys).most_common())); nt = len(THINGS)
    drive = {pn: pn != 'ride' and package(pn)['sim']['kind'] == 'drive' for pn in {r['pn'] for r in R}}
    T = {k: knn(v, R, Xs, ys, srcs, leave='place') for k, v in V.items()}; share = {k: v[:, :nt].sum(1) / np.maximum(v.sum(1), 1e-9) for k, v in T.items()}; cls = {k: v.argmax(1) for k, v in T.items()}
    TS = {k: knn(v, R, Xs, ys, srcs) for k, v in V.items()}; share_s = {k: v[:, :nt].sum(1) / np.maximum(v.sum(1), 1e-9) for k, v in TS.items()}
    TP = {k: knn(v, R, Xs, ys, srcs, leave='pn') for k, v in V.items()}; clsp = {k: v.argmax(1) for k, v in TP.items()}
    ext = [r for r in R if r['src'] != 'ride']; pos = [r for r in ext if r['kind'] == 'track' and r['cls'] in THINGS]; neg = [r for r in ext if r['kind'] == 'track' and not r['cls'] and not r['near'] and not r['sim'] and drive[r['pn']]]
    ks = lambda Q: np.array([r['k'] for r in Q], int); head = ' | '.join(V)
    print(f'-- confirmed tracks, external: AUC of the thing share, things ({len(pos)} track-pictures) against false tracks of drives ({len(neg)}); store without the test region\'s PLACE (recordings of the same stretch of track leave together); columns: {head}')
    print(f"   {'(leave one RECORDING out)':24s} n {len(pos):5d}: " + ' | '.join(f'{auc(share_s[k][ks(pos)], share_s[k][ks(neg)]):.3f}' for k in V) + '   <- step 16\'s rule; the same crossing and the same turnout are in several recordings')
    for nm, Q in [('all things', pos), ('persons', [r for r in pos if r['cls'] == 'person']), ('non-person objects', [r for r in pos if r['cls'] != 'person'])] + [(f'persons {SB[b]} px/m', [r for r in pos if r['cls'] == 'person' and sbin(r['s']) == b]) for b in range(6)] + [(f'objects {SB[b]} px/m', [r for r in pos if r['cls'] != 'person' and sbin(r['s']) == b]) for b in range(6)]:
        if len(Q) >= 10: print(f'   {nm:24s} n {len(Q):5d}: ' + ' | '.join(f'{auc(share[k][ks(Q)], share[k][ks(neg)]):.3f}' for k in V))
    print('   false tracks called a thing (share >= 0.5), %: ' + ' | '.join(f'{100 * np.mean(share[k][ks(neg)] >= 0.5):.1f}' for k in V) + '; things called a thing: ' + ' | '.join(f'{100 * np.mean(share[k][ks(pos)] >= 0.5):.1f}' for k in V))
    for lv, C in (('leave one place out', cls), ('leave one package out (the other-size copy and the other recordings of the place stay in the store)', clsp)):
        print(f'-- right class of the k-NN on confirmed tracks, % ({lv}); columns: {head}')
        for nm, Q in [(f'persons {SB[b]}', [r for r in pos if r['cls'] == 'person' and sbin(r['s']) == b]) for b in range(6)] + [(f'objects {SB[b]}', [r for r in pos if r['cls'] != 'person' and sbin(r['s']) == b]) for b in range(6)] + [(c, [r for r in pos if r['cls'] == c]) for c in THINGS]:
            if len(Q) >= 10: print(f'   {nm:24s} n {len(Q):5d}: ' + ' | '.join(f"{100 * np.mean([K18[C[k][r['k']]] == r['cls'] for r in Q]):3.0f}" for k in V))
    lab = [r for r in ext if r['kind'] == 'label' and r['cls'] in THINGS]; cl = [r for r in ext if r['kind'] == 'clear']
    print(f'-- label boxes (every labelled thing in view, found or not: {len(lab)}) against person-sized boxes on clear places of drives ({len(cl)}), by size; AUC, then right class % (leave one place out); columns: {head}')
    for nm, sel in (('persons', lambda r: r['cls'] == 'person'), ('objects', lambda r: r['cls'] != 'person')):
        for b in range(6):
            Q = [r for r in lab if sel(r) and sbin(r['s']) == b]; Nn = [r for r in cl if sbin(r['s']) == b]
            if len(Q) >= 10 and len(Nn) >= 10: print(f'   {nm:8s} {SB[b]:6s} n {len(Q):5d} / {len(Nn):4d}: ' + ' | '.join(f'{auc(share[k][ks(Q)], share[k][ks(Nn)]):.3f}' for k in V) + '   class: ' + ' | '.join(f"{100 * np.mean([K18[cls[k][r['k']]] == r['cls'] for r in Q]):3.0f}" for k in V))
    ride = [r for r in R if r['src'] == 'ride']; RB = [(35, 150), (150, 385), (385, 500), (500, 700), (700, 950)]
    if ride:
        print(f'-- the ride (report; whole store): label boxes of the workers against the boxes at the switch echoes, the motor cover and clear places, by distance; each cell: {head}')
        for a, b in RB:
            inb = lambda r: a <= r['z'] < b; W = [r for r in ride if r['kind'] == 'label' and r['cls'] == 'person' and inb(r)]; Tp = [r for r in ride if r['kind'] == 'label' and r['cls'] == 'tripod' and inb(r)]; Ec = [r for r in ride if r['kind'] == 'label' and r['cls'] in ('switch echo', 'motor cover') and inb(r)]; Cl = [r for r in ride if r['kind'] == 'clear' and inb(r)]
            f = lambda Q, k: f'{100 * np.mean(share[k][ks(Q)] >= 0.5):.0f}' if Q else '-'
            print(f"   {a:3d}-{b:3d} m (workers {len(W)}, tripod {len(Tp)}, echoes + cover {len(Ec)}, clear {len(Cl)}): AUC workers against echoes + cover + clear " + ' | '.join(f"{auc(share[k][ks(W)], share[k][ks(Ec + Cl)]):.3f}" for k in V))
            print('             called a thing %: workers ' + ' | '.join(f(W, k) for k in V) + '; tripod ' + ' | '.join(f(Tp, k) for k in V) + '; echoes + cover ' + ' | '.join(f(Ec, k) for k in V) + '; clear ' + ' | '.join(f(Cl, k) for k in V) + '; workers named person ' + ' | '.join(f"{100 * np.mean([K18[cls[k][r['k']]] == 'person' for r in W]):.0f}" for k in V))
    return X, R, V, share, cls


def store(od, tag, out):
    """part c: the k-NN store as a file with its provenance. Entries: in_store() / klabel() above; single-picture region means, unit length.
    Fields: X (n, 384 float16), y (index into classes), classes, n_things (the first n_things classes are things), src (recording), pn (package),
    pix ('real' = the recording's own pixels read as our lens, 'simulated' = the half-size copy or a simulated approach), kind (track / label / clear),
    i (picture), s (px per metre)."""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); X, R = load_regions(od, tag); sub = sublabels(); st = [r for r in R if in_store(r) and klabel(r, sub)]
    assert all(r['src'] != 'ride' and r['pn'] != 'ride' and S16.SPLIT(r['pn']) == 'DEV' for r in st), 'a store entry is not from an external DEV recording'
    y = np.array([K18.index(klabel(r, sub)) for r in st]); f = lambda k: np.array([str(r[k]) for r in st])
    np.savez_compressed(out, X=unit(X[[r['k'] for r in st], 0]).astype(np.float16), y=y, classes=np.array(K18), n_things=len(THINGS), src=f('src'), place=f('place'), pn=f('pn'), pix=f('pix'), kind=f('kind'), i=np.array([r['i'] for r in st]), s=np.array([r['s'] for r in st], np.float32))
    print(f'{out}: {len(st)} entries from {len(set(f("src")))} recordings ({", ".join(sorted(set(f("src"))))}); spec of the tracks: see {tag}')
    print('class | entries | real / simulated pixels | from tracks / label boxes / clear boxes | recordings (entries) | px per metre: 5 % - median - 95 %')
    for c in range(len(K18)):
        Q = [r for r, yy in zip(st, y) if yy == c]
        if Q: print(f"   {K18[c]:24s} | {len(Q):5d} | {sum(r['pix'] == 'real' for r in Q)} / {sum(r['pix'] != 'real' for r in Q)} | {sum(r['kind'] == 'track' for r in Q)} / {sum(r['kind'] == 'label' for r in Q)} / {sum(r['kind'] == 'clear' for r in Q)} | {', '.join(f'{a} ({b})' for a, b in sorted(collections.Counter(r['src'] for r in Q).items()))} | {np.percentile([r['s'] for r in Q], 5):.0f} - {np.median([r['s'] for r in Q]):.0f} - {np.percentile([r['s'] for r in Q], 95):.0f}")


def sheet(od, tag, dst, per=48, hw=150, only=None, n=8, anyzone=False):
    """contact sheets of the false confirmed tracks of external drives in switch zones and at crossings, one tile per event (its middle picture, 7 m
    around the region, the region's ellipse in red, 'package#track' as the key) -> for the by-eye sub-classes of infra18_labels.json"""
    X, R = load_regions(od, tag); ev = collections.OrderedDict()
    for r in R:
        if r['kind'] == 'track' and r['src'] != 'ride' and not r['cls'] and not r['near'] and not r['sim'] and (anyzone or 'switch' in r['zone'] or 'crossing' in r['zone']) and package(r['pn'])['sim']['kind'] == 'drive': ev.setdefault((r['pn'], r['id']), []).append(r)
    tiles = []
    for (pn, tid), v in ev.items():
        if only and f'{pn[2:]}#{tid}' not in only: continue
        r = v[len(v) // 2]; im = cv2.imread(next(f for f in package(pn)['frames'] if f['i'] == r['i'])['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
        (cu, cv_), (a, b), ang, _, _ = r['el']; sd = max(40.0, 7.0 * r['s']); k = hw / sd; C = cv2.warpAffine(im, np.float32([[k, 0, -(cu - sd / 2) * k], [0, k, -(cv_ - sd / 2) * k]]), (hw, hw), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        cv2.ellipse(C, (hw // 2, hw // 2), (int(max(3, a * k)), int(max(3, b * k))), ang, 0, 360, (0, 0, 255), 1, cv2.LINE_AA); C = np.pad(C, ((14, 2), (1, 1), (0, 0)))
        cv2.putText(C, f"{pn[2:]}#{tid} {r['z']:.0f}m {len(v)}p", (2, 11), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(C)
    print(len(tiles), 'events')
    for q in range(0, len(tiles), per):
        T = tiles[q:q + per]; T += [np.zeros_like(T[0])] * (-len(T) % n); cv2.imwrite(dst.replace('.jpg', f'_{q // per}.jpg'), np.concatenate([np.concatenate(T[k:k + n], 1) for k in range(0, len(T), n)], 0), [cv2.IMWRITE_JPEG_QUALITY, 90])


def own_mean(A, Q, N, R):
    """rows of A (one per region of Q, in Q's order) averaged over the same track's / thing's last N scored pictures, weighted by size"""
    out = A.copy(); G = collections.defaultdict(list)
    for n, r in enumerate(Q): G[(r['pn'], r['kind'], r['id'], r['on'] if r['kind'] == 'label' else r['k'] if r['kind'] == 'clear' else None)].append(n)
    for v in G.values():
        v.sort(key=lambda n: Q[n]['i'])
        for a, n in enumerate(v):
            q = [m for m in v[max(0, a - N + 1):a + 1] if Q[n]['i'] - Q[m]['i'] < 4 * N]; w = np.array([Q[m]['s'] for m in q]); out[n] = (A[q] * w[:, None]).sum(0) / w.sum()
    return out


def causal_mean(x, Q):
    """the mean of x over the track's pictures so far (persistence)"""
    out = x.copy(); G = collections.defaultdict(list)
    for n, r in enumerate(Q): G[(r['pn'], r['kind'], r['id'], r['on'] if r['kind'] == 'label' else r['k'] if r['kind'] == 'clear' else None)].append(n)
    for v in G.values():
        v.sort(key=lambda n: Q[n]['i']); out[v] = np.cumsum(x[v]) / np.arange(1, len(v) + 1)
    return out


def two(od, tag, thr=(0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99), dtag=None, pic=None, store=None):
    """parts b (iii, iv) and d on the regions that have a dino.txt embedding (dtx): names from one softmax over things + backgrounds against the name
    in two steps (thing or not from the k-NN share, then dino.txt among thing names or among infrastructure names), each with embeddings of one
    picture or averaged over the last 3 / 5 / 9 scored pictures; the trade-off of the thing-or-not rule."""
    X, R = load_regions(od, tag); sub = sublabels(); V = variants(X, R); Xs, ys, srcs = store_of(V, R, sub, store); nt = len(THINGS)
    z = np.load(os.path.join(od, dtag or tag, 'dtx.npz')); tx = json.loads(str(z['text'])); NM = tx['NAMES']; nc = len(NM); INF = tx['INFRA']; kq = np.array(z['k'], int)
    if dtag and dtag != tag: Ro = load_regions(od, dtag)[1]; byk = {r['key']: r['k'] for r in R}; ok = np.array([Ro[k]['key'] in byk for k in kq]); kq = np.array([byk[Ro[k]['key']] for k in kq[ok]], int)      # the embeddings were made on another tag's regions (same tracks): matched by package, picture, track; a few clear boxes of that tag are gone
    else: ok = np.ones(len(kq), bool)
    Q = [R[k] for k in kq]
    vote = {k: knn(V[k][kq], Q, Xs, ys, srcs, leave='place') for k in ('1 picture', 'registered 5', 'own regions 5')}; share = {k: v[:, :nt].sum(1) / np.maximum(v.sum(1), 1e-9) for k, v in vote.items()}
    kinf = [K18[nt + int(a)] for a in vote['own regions 5'][:, nt:].argmax(1)]
    Er = z['Q'].astype(np.float32)[ok]; Ec = z['E'].astype(np.float32)[ok]; AV = collections.OrderedDict([(1, (Er, Ec))] + [(N, (own_mean(Er, Q, N, R), own_mean(Ec, Q, N, R))) for N in NREG])
    SR = {N: unit(a) @ z['Tp'].T for N, (a, b) in AV.items()}; SC = {N: unit(b) @ z['Tc'].T for N, (a, b) in AV.items()}; XR = {N: unit(a) @ z['Xp'].T for N, (a, b) in AV.items()}
    one = lambda S: [NM[j] if j < nc else None for j in S.argmax(1)]; O_r = {N: one(SR[N]) for N in AV}; O_c = {N: one(SC[N]) for N in AV}; T_r = {N: [NM[j] for j in SR[N][:, :nc].argmax(1)] for N in AV}; I_r = {N: [INF[j] for j in XR[N][:, :len(INF)].argmax(1)] for N in AV}
    ext = [n for n, r in enumerate(Q) if r['src'] != 'ride']; drive = {pn: pn != 'ride' and package(pn)['sim']['kind'] == 'drive' for pn in {r['pn'] for r in Q}}
    pos = [n for n in ext if Q[n]['kind'] == 'track' and Q[n]['cls'] in THINGS and Q[n]['on'] != 'bystander']; fsw = [n for n in ext if Q[n]['kind'] == 'track' and not Q[n]['cls'] and not Q[n]['near'] and not Q[n]['sim'] and drive[Q[n]['pn']] and ('switch' in Q[n]['zone'] or 'crossing' in Q[n]['zone'])]
    fel = [n for n in ext if Q[n]['kind'] == 'track' and not Q[n]['cls'] and not Q[n]['near'] and not Q[n]['sim'] and drive[Q[n]['pn']] and n not in set(fsw)]
    rf = [n for n, r in enumerate(Q) if r['src'] == 'ride' and r['kind'] == 'track' and not r['near']]; rw = [n for n, r in enumerate(Q) if r['src'] == 'ride' and r['kind'] == 'track' and r['cls'] == 'person']
    pct = lambda L, f: f'{100 * np.mean([f(n) for n in L]):3.0f}' if L else '  -'
    print(f'== {tag}: {len(Q)} regions with a dino.txt embedding; confirmed tracks: {len(pos)} at things, {len(fsw)} false in switch / crossing zones, {len(fel)} false elsewhere (drives); ride: {len(rf)} on nothing, {len(rw)} on a worker')
    print('-- (b iii) dino.txt name, ONE softmax over things + backgrounds, embedding of 1 picture | mean of the last 3 | 5 | 9 scored pictures: right class %, patches inside the ring (whole crop)')
    for nm, L in [(f'persons {SB[b]} px/m', [n for n in pos if Q[n]['cls'] == 'person' and sbin(Q[n]['s']) == b]) for b in range(6)] + [(f'objects {SB[b]} px/m', [n for n in pos if Q[n]['cls'] != 'person' and sbin(Q[n]['s']) == b]) for b in range(6)] + [(c, [n for n in pos if Q[n]['cls'] == c]) for c in THINGS]:
        if len(L) >= 5: print(f'   {nm:22s} n {len(L):5d}: ' + ' | '.join(f"{pct(L, lambda n: O_r[N][n] == Q[n]['cls'])} ({pct(L, lambda n: O_c[N][n] == Q[n]['cls'])})" for N in AV))
    for nm, L in (('false, switch / crossing', fsw), ('false, elsewhere', fel), ('ride, on nothing', rf)):
        print(f'   {nm:22s} n {len(L):5d}, given a thing name: ' + ' | '.join(f'{pct(L, lambda n: O_r[N][n] is not None)} ({pct(L, lambda n: O_c[N][n] is not None)})' for N in AV))
    lab = [n for n in ext if Q[n]['kind'] == 'label' and Q[n]['cls'] in THINGS]; cl = [n for n in ext if Q[n]['kind'] == 'clear']
    print('-- (b iv) label boxes (found or not) and clear boxes, external: right class % ring patches (whole crop), 1 | 3 | 5 | 9 pictures')
    for nm, L in [(f'persons {SB[b]} px/m', [n for n in lab if Q[n]['cls'] == 'person' and sbin(Q[n]['s']) == b]) for b in range(6)] + [(f'objects {SB[b]} px/m', [n for n in lab if Q[n]['cls'] != 'person' and sbin(Q[n]['s']) == b]) for b in range(6)]:
        if len(L) >= 5: print(f'   {nm:22s} n {len(L):5d}: ' + ' | '.join(f"{pct(L, lambda n: O_r[N][n] == Q[n]['cls'])} ({pct(L, lambda n: O_c[N][n] == Q[n]['cls'])})" for N in AV))
    for b in range(6):
        L = [n for n in cl if sbin(Q[n]['s']) == b]
        if len(L) >= 5: print(f'   clear boxes {SB[b]:6s}     n {len(L):5d}, given a thing name: ' + ' | '.join(f'{pct(L, lambda n: O_r[N][n] is not None)} ({pct(L, lambda n: O_c[N][n] is not None)})' for N in AV))
    print('-- (b iv) the ride at its labelled places (report): named person % ring patches (whole crop) for the workers; tripod named tripod; echoes + cover and clear boxes given a thing name; 1 | 3 | 5 | 9 pictures')
    for a, b in [(35, 150), (150, 385), (385, 500), (500, 700), (700, 950)]:
        for nm, sel, f in (('workers', lambda r: r['kind'] == 'label' and r['cls'] == 'person', lambda N, n, O: O[N][n] == 'person'), ('tripod', lambda r: r['kind'] == 'label' and r['cls'] == 'tripod', lambda N, n, O: O[N][n] == 'tripod'),
                           ('echoes + cover', lambda r: r['kind'] == 'label' and r['cls'] in ('switch echo', 'motor cover'), lambda N, n, O: O[N][n] is not None), ('clear boxes', lambda r: r['kind'] == 'clear', lambda N, n, O: O[N][n] is not None)):
            L = [n for n, r in enumerate(Q) if r['src'] == 'ride' and sel(r) and a <= r['z'] < b]
            if L: print(f'   {a:3d}-{b:3d} m {nm:15s} n {len(L):4d}: ' + ' | '.join(f'{pct(L, lambda n: f(N, n, O_r))} ({pct(L, lambda n: f(N, n, O_c))})' for N in AV))
    print('-- (d) the name in two steps on confirmed tracks: thing-or-not rule x level -> right class % per class (two-step name, dino.txt region embedding mean of 5) | false regions given a THING name %: switch / crossing zones, elsewhere, ride on nothing | ride tracks on a worker named person %')
    cls_ = [c for c in THINGS if sum(Q[n]['cls'] == c for n in pos) >= 5]
    print('   rule                                    level | ' + ' '.join(f'{c[:6]:>6s}' for c in cls_) + ' | fsw   fel  ride | workers')
    print(f"   {'one softmax, 1 picture (step 17.3)':46s}| " + ' '.join(f"{pct([n for n in pos if Q[n]['cls'] == c], lambda n: O_r[1][n] == Q[n]['cls']):>6s}" for c in cls_) + f" | {pct(fsw, lambda n: O_r[1][n] is not None)}   {pct(fel, lambda n: O_r[1][n] is not None)}   {pct(rf, lambda n: O_r[1][n] is not None)} | {pct(rw, lambda n: O_r[1][n] == 'person')}")
    print(f"   {'one softmax, mean of 5':46s}| " + ' '.join(f"{pct([n for n in pos if Q[n]['cls'] == c], lambda n: O_r[5][n] == Q[n]['cls']):>6s}" for c in cls_) + f" | {pct(fsw, lambda n: O_r[5][n] is not None)}   {pct(fel, lambda n: O_r[5][n] is not None)}   {pct(rf, lambda n: O_r[5][n] is not None)} | {pct(rw, lambda n: O_r[5][n] == 'person')}")
    rules = collections.OrderedDict([('k-NN share, 1 picture', share['1 picture']), ('k-NN share, registered mean of 5', share['registered 5']), ('k-NN share, own regions mean of 5', share['own regions 5']),
                                     ('1 picture, mean over the track so far', causal_mean(share['1 picture'], Q)), ('registered 5, mean over the track so far', causal_mean(share['registered 5'], Q)), ('own regions 5, mean over the track so far', causal_mean(share['own regions 5'], Q))])
    for nm, sh in rules.items():
        for t in thr:
            th = sh >= t; two_ = lambda n: T_r[5][n] if th[n] else None
            print(f'   {nm:40s} {t:4.2f} | ' + ' '.join(f"{pct([n for n in pos if Q[n]['cls'] == c], lambda n: two_(n) == Q[n]['cls']):>6s}" for c in cls_) + f" | {pct(fsw, lambda n: th[n])}   {pct(fel, lambda n: th[n])}   {pct(rf, lambda n: th[n])} | {pct(rw, lambda n: two_(n) == 'person')}")
    print('   EITHER rule (variants/dino18.two_step): the one softmax (mean of 5) names a thing, or the k-NN rule says a thing at the level -> dino.txt\'s best thing name')
    for nm in ('1 picture, mean over the track so far', 'own regions 5, mean over the track so far'):
        for t in (0.7, 0.8, 0.9, 0.95):
            th = rules[nm] >= t; e_ = lambda n: O_r[5][n] or (T_r[5][n] if th[n] else None)
            print(f'   either: {nm:32s} {t:4.2f} | ' + ' '.join(f"{pct([n for n in pos if Q[n]['cls'] == c], lambda n: e_(n) == Q[n]['cls']):>6s}" for c in cls_) + f" | {pct(fsw, lambda n: e_(n) is not None)}   {pct(fel, lambda n: e_(n) is not None)}   {pct(rf, lambda n: e_(n) is not None)} | {pct(rw, lambda n: e_(n) == 'person')}")
    ru_ = rules['own regions 5, mean over the track so far']
    print('   the word for the rest (no thing name by the either rule at 0.9): \'infrastructure\' only if the persistent share is at most 0.1 / 0.2 / 0.3, else \'unknown obstacle\'; % called infrastructure:')
    for t in (0.1, 0.2, 0.3):
        inf = lambda n: not O_r[5][n] and ru_[n] <= t
        print(f'      share <= {t:.1f} | ' + ' '.join(f"{pct([n for n in pos if Q[n]['cls'] == c], inf):>6s}" for c in cls_) + f" | {pct(fsw, inf)}   {pct(fel, inf)}   {pct(rf, inf)} | {pct(rw, inf)}")
    th = rules['own regions 5, mean over the track so far'] >= 0.9; e_ = lambda n: O_r[5][n] or (T_r[5][n] if th[n] else None)
    print('   ride, tracks on nothing: names by the either rule at 0.9: ' + str(dict(collections.Counter(str(e_(n)) for n in rf).most_common(6))) + '; their distances m: ' + str(sorted(round(Q[n]['z']) for n in rf if e_(n))[:40]))
    if pic:                                                                             # the picture: one region per kind, its numbers and names beside it
        ru = rules['own regions 5, mean over the track so far']; kc = vote['own regions 5'].argmax(1); tiles = []; hw = 230; PKI = {}
        pick = lambda L, f=lambda n: True: (lambda v: v[len(v) // 2] if v else None)([n for n in L if f(n)])
        cases = [('walking person, far', pick(pos, lambda n: Q[n]['cls'] == 'person' and Q[n]['pn'] == 'x_rg60_A' and Q[n]['z'] > 150)), ('lying person', pick(pos, lambda n: Q[n]['cls'] == 'person' and Q[n]['pn'] == 'x_rg48_A')),
                 ('upright bicycle', pick(pos, lambda n: Q[n]['cls'] == 'bicycle' and Q[n]['pn'] == 'x_rg12_A')), ('wheelchair', pick(pos, lambda n: Q[n]['cls'] == 'wheelchair' and Q[n]['pn'] == 'x_rg12_A')), ('box', pick(pos, lambda n: Q[n]['cls'] == 'box' and Q[n]['pix'] == 'real')),
                 ('ladder', pick(pos, lambda n: Q[n]['cls'] == 'ladder')), ('gate', pick(pos, lambda n: Q[n]['cls'] == 'gate')), ('false: paved crossing', pick(fsw, lambda n: 'crossing' in Q[n]['zone'] and Q[n]['pix'] == 'real')), ('false: switch zone', pick(fsw, lambda n: 'crossing' not in Q[n]['zone'])),
                 ('false: plain track', pick(fel)), ('ride: on a worker', pick(rw)), ('ride: on nothing', pick(rf, lambda n: 'switch' in Q[n]['zone']) or pick(rf))]
        for nm, n in cases:
            if n is None: continue
            r = Q[n]
            if r['pn'] not in PKI: PKI[r['pn']] = {f['i']: f['img'] for f in package(r['pn'])['frames']}
            im = cv2.imread(PKI[r['pn']][r['i']]); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; (cu, cv_), (a, b), ang, _, _ = r['el']; sd = max(40.0, 6.0 * r['s']); k = hw / sd
            C = cv2.warpAffine(im, np.float32([[k, 0, -(cu - sd / 2) * k], [0, k, -(cv_ - sd / 2) * k]]), (hw, hw), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); cv2.ellipse(C, (hw // 2, hw // 2), (int(max(3, a * k)), int(max(3, b * k))), ang, 0, 360, (0, 0, 255), 1, cv2.LINE_AA)
            two5 = T_r[5][n] if share['1 picture'][n] >= 0.5 else 'infrastructure'; ei = O_r[5][n] or (T_r[5][n] if ru[n] >= 0.9 else 'infrastructure: ' + kinf[n])
            txt = [f"{nm}: {r['pn']} picture {r['i']}, {r['z']:.0f} m", f"k-NN 'a thing' share (place left out):", f"  1 picture {share['1 picture'][n]:.2f} | mean of 5 regions {share['own regions 5'][n]:.2f}", f"  mean over the track so far {ru[n]:.2f}; k-NN class: {K18[kc[n]]}",
                   f"dino.txt, one softmax: {O_r[1][n] or 'background'} (1 picture)", f"  {O_r[5][n] or 'background'} (mean of 5)", f"two steps at 0.5 (step 17.3): {two5}", f"either rule at 0.9: {ei}"]
            P_ = np.zeros((hw, 380, 3), np.uint8)
            for q, t_ in enumerate(txt): cv2.putText(P_, t_[:60], (5, 22 + 26 * q), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (120, 255, 255) if q in (0, 7) else (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(np.pad(np.concatenate([C, P_], 1), ((2, 2), (2, 2), (0, 0))))
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 3); cv2.imwrite(pic, np.concatenate([np.concatenate(tiles[q:q + 3], 1) for q in range(0, len(tiles), 3)], 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
    L = fsw + fel; print('   what the not-a-thing half is called at level 0.8 (own regions 5, mean over the track): dino.txt among infrastructure names: ' + str(dict(collections.Counter(I_r[5][n] for n in L if rules['own regions 5, mean over the track so far'][n] < 0.8).most_common(6))) + '; the k-NN store\'s own infrastructure class: ' + str(dict(collections.Counter(kinf[n] for n in L if rules['own regions 5, mean over the track so far'][n] < 0.8).most_common(8))))
    for c in cls_:
        L = [n for n in pos if Q[n]['cls'] == c]; print(f'   {c}: two-step answers at 0.8: ' + str(dict(collections.Counter(T_r[5][n] if rules['own regions 5, mean over the track so far'][n] >= 0.8 else 'infrastructure' for n in L).most_common(4))))


def grid(od, dst, names, per_pk=3, step_m=45.0):
    """labelling sheets for the by-eye switch parts: pictures in switch zones of external drives, one per step_m metres travelled, the track part
    of the picture with distance lines (m ahead) across +-2.5 m and marks at +-1 m; key 'package picture odometer'"""
    tiles = []
    for pn in names:
        pk = package(pn); I, X, U, g = stored(od, pn); last = -1e9; n = 0
        for f in pk['frames']:
            if f['i'] not in U or 'switch' not in str(f.get('zone')) or f['odo'] - last < step_m or n >= per_pk: continue
            last = f['odo']; n += 1; im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; uc = U[f['i']]
            for z in (30, 35, 40, 45, 50, 55, 60, 70, 80, 90, 100, 120, 150):
                v = g['V_H'] + g['F_FOOT'] / z; s_ = g['F_PX'] / z
                if v >= 715: continue
                u = float(uc[int(v)]); cv2.line(im, (int(u - 2.5 * s_), int(v)), (int(u + 2.5 * s_), int(v)), (0, 255, 255), 1)
                for x in (-1, 1): cv2.line(im, (int(u + x * s_), int(v) - 3), (int(u + x * s_), int(v) + 3), (0, 0, 255), 1)
                cv2.putText(im, str(z), (int(u + 2.5 * s_) + 3, int(v) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
            for o in places(pn):                                                           # the by-eye places as they are projected (a check of infra18_labels.json)
                z = o['s'] - f['odo']; v = g['V_H'] + g['F_FOOT'] / max(z, 1e-3); s_ = g['F_PX'] / max(z, 1e-3)
                if z > 25 and v < 719: u = float(uc[int(v)]) + o['lat'] * s_; cv2.rectangle(im, (int(u - o['w'] * s_ / 2), int(v - max(o['h'] * s_, 3))), (int(u + o['w'] * s_ / 2), int(v)), (255, 0, 255), 1); cv2.putText(im, o['cls'].split()[-1][:5], (int(u + o['w'] * s_ / 2) + 2, int(v)), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 0, 255), 1, cv2.LINE_AA)
            v0 = int(max(0, g['V_H'] + g['F_FOOT'] / 150.0 - 25)); uc0 = int(np.clip(uc[min(719, v0 + 200)], 400, 880)); C = im[v0:720, uc0 - 400:uc0 + 400]; C = cv2.resize(C, None, fx=1.25, fy=1.25, interpolation=cv2.INTER_CUBIC)
            cv2.putText(C, f"{pn} picture {f['i']} odo {f['odo']:.0f} m", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(C)
    h = max(t.shape[0] for t in tiles); tiles = [np.pad(t, ((0, h - t.shape[0]), (0, 4), (0, 0))) for t in tiles]
    for q in range(0, len(tiles), 4):
        T = tiles[q:q + 4]; T += [np.zeros_like(T[0])] * (-len(T) % 2); cv2.imwrite(dst.replace('.jpg', f'_{q // 4}.jpg'), np.concatenate([np.concatenate(T[k:k + 2], 1) for k in range(0, len(T), 2)], 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(len(tiles), 'pictures')


def fit_llr(od, tag, out, use=(2,)):
    """the evidence term of a confirmed track for dino18.install, refitted on the step-18 tracks and store (same form and file layout as step 16's
    dino16.py llr): LLR = w . (mean Z capped at 15, ln pictures seen capped at 100, k-NN 'a thing' share) + b; logistic, equal class weights,
    a number whose weight comes out negative is left out. The share is what install() uses: the k-NN on the mean of the track's last 5 region
    embeddings, averaged over the track so far, from a store WITHOUT the region's place. Positives: track-pictures at a labelled thing; negatives:
    false tracks of drives. Prints the leave-one-place-out AUC.
    use = which of the three numbers enter. All three: leave-one-place-out AUC 0.749 against 0.947 for the share alone (a paved crossing gives long,
    strong false tracks: what Z and the picture count say in one place is wrong in the next), so the default is the share alone."""
    X, R = load_regions(od, tag); sub = sublabels(); V = variants(X, R); st = [r['k'] for r in R if in_store(r) and klabel(r, sub)]; ys = np.array([K18.index(klabel(R[k], sub)) for k in st]); srcs = {q: np.array([R[k][q] for k in st]) for q in ('src', 'pn', 'place')}; nt = len(THINGS)
    T = [r for r in R if r['kind'] == 'track' and r['src'] != 'ride']; kt = np.array([r['k'] for r in T]); v = knn(V['own regions 5'][kt], T, V['1 picture'][st], ys, srcs, leave='place'); q = causal_mean(v[:, :nt].sum(1) / np.maximum(v.sum(1), 1e-9), T)
    drive = {pn: package(pn)['sim']['kind'] == 'drive' for pn in {r['pn'] for r in T}}; F = []; y = []; pl = []
    for r, qq in zip(T, q):
        if r['cls'] in THINGS: F.append(D.feats(r['zs'], r['n'], qq)); y.append(1); pl.append(r['place'])
        elif not r['cls'] and not r['near'] and not r['sim'] and drive[r['pn']]: F.append(D.feats(r['zs'], r['n'], qq)); y.append(0); pl.append(r['place'])
    F = np.array(F); y = np.array(y); pl = np.array(pl)
    def fit0(X_, y_):
        A = np.c_[X_, np.ones(len(X_))]; w = np.zeros(A.shape[1]); sw = np.where(y_ == 1, 0.5 / max(y_.sum(), 1), 0.5 / max((1 - y_).sum(), 1)) * len(y_)
        for _ in range(50):
            p_ = 1 / (1 + np.exp(-np.clip(A @ w, -30, 30))); H = (A * (sw * p_ * (1 - p_))[:, None]).T @ A + 1e-3 * np.eye(len(w)); w = w + np.linalg.solve(H, A.T @ (sw * (y_ - p_)) - 1e-3 * w)
        return w
    def fit(X_, y_):
        on = list(use); w = fit0(X_[:, on], y_)
        while len(on) and w[:-1].min() < 0: on.pop(int(np.argmin(w[:-1]))); w = fit0(X_[:, on], y_) if on else np.zeros(1)
        full = np.zeros(X_.shape[1] + 1); full[on] = w[:-1]; full[-1] = w[-1]; return full
    sc = np.zeros(len(y))
    for g_ in sorted(set(pl)): w = fit(F[pl != g_], y[pl != g_]); sc[pl == g_] = np.c_[F[pl == g_], np.ones((pl == g_).sum())] @ w
    w = fit(F, y); a_ = lambda x: round(auc(x[y == 1], x[y == 0]), 3)
    T_ = dict(note='variants/dino18.py install: evidence term of a confirmed track, LLR = w . (mean Z capped at 15, ln pictures seen capped at 100, k-NN share for a thing) + b; logistic fit, equal class weights, no negative weight; positives = every track-picture at a labelled thing, negatives = false tracks of drives; tracks of any:c2-8+b2-8 (Z 3) on the external DEV far packages (real and simulated pixels), no ride, no HELD; the share = k-NN on the mean of the track\'s last 5 region embeddings, mean over the track so far, store out/step18/store18_v3.npz without the region\'s place',
              model='v3', use=list(use), w=[round(float(x), 4) for x in w[:-1]], b=round(float(w[-1]), 4), n=[int(y.sum()), int((1 - y).sum())], auc_leave_one_place_out=a_(sc), auc_Z_alone=a_(F[:, 0]), auc_pictures_alone=a_(F[:, 1]), auc_knn_alone=a_(F[:, 2]))
    save(out, T_, indent=1); print(json.dumps(T_, indent=1))


def foot(od, tag, fracs=(0.3, 0.5, 0.7)):
    """does a pixel-precise foot (variants/dino18.refine_foot) bring a strip candidate's range inside the assignment's tolerance? Confirmed tracks at
    labelled things of the external packages (labels by eye), every 2nd picture: range error against the label with the patch-row foot (step 16's
    constant) and with the refined foot."""
    X, R = load_regions(od, tag); Q = [r for r in R if r['kind'] == 'track' and r['cls'] in THINGS and r['src'] != 'ride' and r['on'] and r['on'] not in ('by eye', 'bystander') and r['i'] % 2 == 0]
    res = collections.defaultdict(list); cur = None
    for r in sorted(Q, key=lambda r: (r['pn'], r['i'])):
        if cur != r['pn']:
            cur = r['pn']; pk = package(cur); Fr = {f['i']: f for f in pk['frames']}; I, _, U, g = stored(od, cur); det = D.Detector(g); TR = {(fr['i'], t['id']): (t, fr) for fr in load(os.path.join(od, tag, f'tr_{cur}.json'))['frames'] for t in fr['tr']}
        t, fr = TR[(r['i'], r['id'])]; th = next((h for h in fr['th'] if h['name'] == r['on']), None)
        if th is None or t['cells'] is None: continue
        c = np.array(t['cells']); reg = dict(i0=int(c[:, 0].min()), i1=int(c[:, 0].max()) + 1, j0=int(c[:, 1].min()), j1=int(c[:, 1].max()) + 1)
        im = cv2.imread(Fr[r['i']]['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; st = D.strip(im, U[r['i']], g, (det.v, det.s, det.nr)); zl = th['z']
        res['patch row'].append((t['z'] - zl) / zl)
        for fq in fracs:
            y = M.refine_foot(st, reg, frac=fq); z = g['F_FOOT'] / max(1e-3, float(det.v[int(np.clip(y, 0, len(det.v) - 1))]) - g['V_H']) if y is not None else t['z']
            res[f'refined, {fq}'].append((z - zl) / zl)
        res['cls'].append(r['cls']); res['zl'].append(zl)
    zl = np.array(res['zl']); cl = np.array(res['cls']); print(f'{len(zl)} track-pictures at labelled things; range against the label: median %, half within +- % of the median, share within max(5 m, 3 %) | the same beyond 60 m | by class: share within the tolerance')
    for k in ['patch row'] + [f'refined, {fq}' for fq in fracs]:
        e = np.array(res[k]); ok = np.abs(e) * zl <= np.maximum(5.0, 0.03 * zl); far = zl > 60
        print(f"   {k:14s}: {100 * np.median(e):+5.1f} %, {100 * np.median(np.abs(e - np.median(e))):4.1f} %, {100 * ok.mean():3.0f} % | {100 * np.median(e[far]):+5.1f} %, {100 * np.median(np.abs(e[far] - np.median(e[far]))):4.1f} %, {100 * ok[far].mean():3.0f} % (n {far.sum()}) | " + ', '.join(f'{c_} {100 * ok[cl == c_].mean():.0f}' for c_ in sorted(set(cl))))


if __name__ == '__main__':
    cmd, od = sys.argv[1], os.path.expanduser(sys.argv[2]); os.makedirs(od, exist_ok=True); kw = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a and a.split('=')[0].isidentifier()); rest = [a for a in sys.argv[3:] if not ('=' in a and a.split('=')[0].isidentifier())]
    if cmd == 'feat': feat(od, rest)
    elif cmd == 'table': table(od, rest[0], kw['pk'].split(',') if 'pk' in kw else dev_packages(od), kw.get('tag'))
    elif cmd == 'sweep':
        for sp in rest: table(od, sp, kw['pk'].split(',') if 'pk' in kw else dev_packages(od))
    elif cmd == 'picture': picture(od, rest[0], rest[1], rest[2:], show=kw.get('show'))
    elif cmd == 'dtx': dtx(od, kw['tag'], int(kw.get('every', 2)))
    elif cmd == 'avg': avg(od, kw['tag'], kw.get('store'))
    elif cmd == 'store': store(od, kw['tag'], rest[0])
    elif cmd == 'sheet': sheet(od, kw['tag'], rest[0], int(kw.get('per', 48)), int(kw.get('hw', 150)), kw['only'].split(',') if 'only' in kw else None, int(kw.get('n', 8)), kw.get('all') == '1')
    elif cmd == 'two': two(od, kw['tag'], dtag=kw.get('dtag'), pic=kw.get('pic'), store=kw.get('store'))
    elif cmd == 'grid': grid(od, rest[0], kw['pk'].split(','), int(kw.get('per', 3)), float(kw.get('step', 45)))
    elif cmd == 'llr': fit_llr(od, kw['tag'], rest[0], tuple(int(x) for x in kw.get('use', '2').split(',')))
    elif cmd == 'foot': foot(od, kw['tag'])
    elif cmd == 'regions': regions(od, rest[0], kw['pk'].split(',') if 'pk' in kw else dev_packages(od), kw['tag'], os.path.expanduser(kw['trfrom']) if 'trfrom' in kw else None)
