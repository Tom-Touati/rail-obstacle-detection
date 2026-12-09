"""RailGoerl24 end-to-end camera check: does the solution's camera stage (solution/camera.py FrameView, unchanged)
range a person on the track from the foot row and see them on its corridor, on a different vehicle, lens and site?

Rule fixed before any RailGoerl24 segmentation was looked at (8 Dec):
  * Per scenario (each is one fixed camera setup), the track geometry is measured from the segmented rail band alone:
    band width w(v) = W (v - v_h) / h with W = RAIL_BAND_W (1.70 m, the solution's value) gives the horizon v_h and
    the camera height h; the band centre extrapolated to v_h gives the vanishing column. Median over the scenario.
  * The lens is unknown. The focal length is calibrated ONCE, on the NSZ10_* scenarios only (person standing on
    the track at a nominal 10 m): f = 10 m * (v_foot - v_h) / (h + 0.09). Everything else is a test.
  * Range test: Z = f (h + 0.09) / (v_foot - v_h) for the on-track person in scenarios named for one distance
    (10 / 40 / 80 m), against that nominal distance (the scenarios' distances are nominal markings, not surveyed).
  * The on-track person is the annotated person whose foot is within 1.0 m of the measured band centre; persons
    2.5-8 m from it are "beside". Both come from the segmented band, not from a manual label.
  * Solution test: FrameView with the scenario's geometry; a person is SEEN ON THE CORRIDOR when cues(Z).person
    >= 0.5 and |cues.lateral| <= CORRIDOR_HALF_M. For beside persons the same test at their range is a false
    corridor call.

    python eval/external/railgoerl_e2e.py <out dir>      (needs <out dir>/seg from segment_rails.py)
"""
import json, os, sys
import cv2, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'solution'))
import params as P                                   # noqa: E402
import camera                                        # noqa: E402

W = P.RAIL_BAND_W
H, WD = 720, 1280


def band(rail):
    """Ego band (centre, width) per row, followed up from the bottom row starting nearest the image centre."""
    m = rail >= 128
    out = {}
    prev = WD / 2.0
    for v in range(H - 1, int(H * 0.2), -1):
        row = m[v]
        if not row.any():
            continue
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        c = (s + e) / 2.0
        k = int(np.argmin(np.abs(c - prev)))
        if abs(c[k] - prev) > max(40, 0.5 * (e[k] - s[k])) and out:
            break
        out[v] = (float(c[k]), float(e[k] - s[k]))
        prev = c[k]
    return out


def geometry(bands, wmin=40, wmax=10000):
    """Median band per row over a scenario's frames -> (v_h, h_m, u_vp) from a line fit on rows with width >= 40 px."""
    rows = {}
    for b in bands:
        for v, cw in b.items():
            rows.setdefault(v, []).append(cw)
    vs = np.array(sorted(v for v in rows if len(rows[v]) >= max(3, len(bands) // 3)))
    if len(vs) < 30:
        return None
    c = np.array([np.median([x[0] for x in rows[v]]) for v in vs])
    w = np.array([np.median([x[1] for x in rows[v]]) for v in vs])
    ok = (w >= wmin) & (w <= wmax)
    if ok.sum() < 30:
        return None
    a, b = np.polyfit(vs[ok], w[ok], 1)
    if a <= 0:
        return None
    v_h = -b / a
    p, q = np.polyfit(vs[ok], c[ok], 1)
    return dict(v_h=float(v_h), h=float(W / a), u_vp=float(p * v_h + q), rows=int(ok.sum()))


def persons(t, b, f, g):
    """Annotated persons with foot row, range and lateral offset from the measured band."""
    out = []
    for x in t['boxes']:
        if x['cls'] != 'person' or x['truncated']:
            continue
        x0, y0, x1, y1 = x['box']
        vf = min(H - 1, y1)
        dv = vf - g['v_h']
        if dv < 3:
            continue
        Z = f * (g['h'] + 0.09) / dv
        vi = int(round(vf))
        if vi not in b:                                   # no band at the foot row: on/beside unknown, skip
            continue
        uc = b[vi][0]
        lat = ((x0 + x1) / 2.0 - uc) * Z / f
        out.append(dict(Z=Z, lat=lat, h=y1 - y0, box=x['box']))
    return out


def nominal(tags):
    for d in ('d10', 'd40', 'd80'):
        if d in tags:
            return float(d[1:])
    return None


def main():
    out = sys.argv[1]
    truth = json.load(open(os.path.join(out, 'truth.json'), encoding='utf-8'))
    by = {}
    for t in truth:
        by.setdefault(t['scenario'], []).append(t)
    data, geo = {}, {}
    for scen, ts in sorted(by.items()):
        fr = []
        for t in ts:
            if not os.path.exists(os.path.join(out, 'seg', 'rail', t['stem'] + '.png')):
                continue
            lab = cv2.imread(os.path.join(out, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
            rail = cv2.imread(os.path.join(out, 'seg', 'rail', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
            if lab is None or rail is None:
                continue
            fr.append((t, band(rail)))
        g = geometry([b for _, b in fr])
        if g is not None:
            geo[scen] = g
            data[scen] = fr
    # focal length from NSZ10_* only
    fs = []
    for scen in data:
        if scen.startswith('NSZ10_'):
            g = geo[scen]
            for t, b in data[scen]:
                cand = []                                         # persons whose foot is inside the band
                for x in t['boxes']:
                    if x['cls'] != 'person' or x['truncated']:
                        continue
                    vf = min(H - 1, x['box'][3]); vi = int(round(vf))
                    if vi in b and abs((x['box'][0] + x['box'][2]) / 2 - b[vi][0]) < 0.6 * b[vi][1]:
                        cand.append(vf)
                if len(cand) == 1:
                    fs.append(10.0 * (cand[0] - g['v_h']) / (g['h'] + 0.09))
    f = float(np.median(fs))
    L = [f'RailGoerl24 end-to-end camera check: {len(data)} scenarios with a measurable band; '
         f'f calibrated on NSZ10_* = {f:.0f} px (n = {len(fs)}, IQR {np.percentile(fs, 25):.0f}-{np.percentile(fs, 75):.0f}) '
         f'at 1280x720', '']
    hs = [g['h'] for g in geo.values()]
    L.append(f'band-derived camera height per scenario: median {np.median(hs):.2f} m (range {min(hs):.2f}-{max(hs):.2f}); '
             f'horizon row median {np.median([g["v_h"] for g in geo.values()]):.0f}')
    h_med = float(np.median(hs))
    clean = {s_: abs(g_['h'] - h_med) <= 0.3 for s_, g_ in geo.items()}
    L.append('scenarios whose band-derived height is > 0.3 m from the median (band merged with a second track or a '
             'switch; geometry unusable): ' + ', '.join(sorted(s_ for s_ in clean if not clean[s_])))
    far = {}
    for s_ in data:
        gf = geometry([b for _, b in data[s_]], 15, 100)
        if gf is not None:
            far[s_] = gf
    rng, seen, beside = [], [], []
    for scen, fr in data.items():
        g = geo[scen]
        F = f * g['h']
        for k, v in dict(F_TIMES_H=F, F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], F_PX=f, V_H=g['v_h'],
                         U_VP=g['u_vp']).items():
            setattr(P, k, v)
        nom = nominal(fr[0][0]['tags'])
        for t, b in fr:
            ps = persons(t, b, f, g)
            if not ps:
                continue
            lab = cv2.imread(os.path.join(out, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
            rail = cv2.imread(os.path.join(out, 'seg', 'rail', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
            view = camera.FrameView(lab, rail, v_h=g['v_h'])
            near = [q['box'][3] for q in ps if abs(q['lat']) < 2.5]   # feet of anyone the +-1.6 m corridor may rightly hold
            for p in ps:
                # cues() tests a RANGE, not a person: a beside person with an on-track person at a similar range
                # within the cue's own foot-row tolerance (a group across the track, someone at 1-2.5 m) cannot be told
                # apart by this test; skip those
                if abs(p['lat']) >= 2.5 and any(abs(vq - p['box'][3]) <= view.row_tol(p['Z']) for vq in near):
                    continue
                al = abs(p['lat'])
                if al > 8 or 1.0 < al < 2.5:
                    continue
                c = view.cues(p['Z'])
                on_corr = bool(c is not None and c['person'] >= 0.5 and c['lateral'] is not None
                               and abs(c['lateral']) <= P.CORRIDOR_HALF_M)
                gf = far.get(scen)
                Zf = (f * (gf['h'] + 0.09) / (p['box'][3] - gf['v_h'])) if gf and p['box'][3] - gf['v_h'] > 3 else None
                rec = dict(scen=scen, clean=clean[scen], Zfar=Zf, tags=fr[0][0]['tags'], Z=p['Z'], h=p['h'], lat=p['lat'], corr=on_corr,
                           thing=bool(c is not None and c['thing'] >= 0.5))
                if al <= 1.0:
                    seen.append(rec)
                    if nom is not None and not scen.startswith('NSZ10_'):
                        rng.append(dict(rec, nom=nom))
                else:
                    beside.append(rec)
    for name, keep in (('all scenarios', lambda r: True), ('clean-geometry scenarios only', lambda r: r['clean'])):
        R = [r for r in rng if keep(r)]; S = [r for r in seen if keep(r)]; B = [r for r in beside if keep(r)]
        L += ['', f'### {name}', '', '| nominal distance (test) | n frames | median range from foot row | IQR | |error| <= 10 % | '
              'median with far-row horizon (post-hoc diagnostic) |', '|---|---|---|---|---|---|']
        for nom in (10.0, 40.0, 80.0):
            s_ = [r['Z'] for r in R if r['nom'] == nom]
            sf = [r['Zfar'] for r in R if r['nom'] == nom and r['Zfar']]
            if s_:
                L.append(f'| {nom:.0f} m | {len(s_)} | {np.median(s_):.1f} m | {np.percentile(s_, 25):.1f}-{np.percentile(s_, 75):.1f} | '
                         f'{np.mean(np.abs(np.array(s_) / nom - 1) <= 0.10):.2f} | {np.median(sf) if sf else float("nan"):.1f} m |')
        L += ['', '| on-track person, box height px | n | seen on the corridor as a person | as any object |', '|---|---|---|---|']
        for lo, hi in [(14, 30), (30, 60), (60, 120), (120, 2000)]:
            s_ = [r for r in S if lo <= r['h'] < hi]
            if s_:
                L.append(f'| {lo}-{hi} | {len(s_)} | {np.mean([r["corr"] for r in s_]):.2f} | {np.mean([r["thing"] or r["corr"] for r in s_]):.2f} |')
        L += ['', '| scenario tag (on-track persons >= 14 px) | n | seen on the corridor as a person |', '|---|---|---|']
        for tg in sorted({x for r in S for x in r['tags']}):
            s_ = [r for r in S if tg in r['tags'] and r['h'] >= 14]
            if s_:
                L.append(f'| {tg} | {len(s_)} | {np.mean([r["corr"] for r in s_]):.2f} |')
        b14 = [r for r in B if r['h'] >= 14]
        L += ['', f'persons 2.5-8 m beside the measured band (>= 14 px, nobody within 2.5 m of the band inside the cue foot-row tolerance): {len(b14)}; wrongly put on the corridor: '
                  f'{sum(r["corr"] for r in b14)} ({np.mean([r["corr"] for r in b14]) if b14 else 0:.3f})']
    txt = '\n'.join(L) + '\n'
    open(os.path.join(ROOT, 'eval', 'out', 'railgoerl24_e2e.md'), 'w', encoding='utf-8').write(txt)
    json.dump(dict(f=f, geo=geo, far=far, clean=clean, seen=seen, beside=beside, rng=rng),
              open(os.path.join(out, 'e2e.json'), 'w', encoding='utf-8'))
    print(txt)
    for scen, g in sorted(geo.items()):
        print(f'{scen[:40]:40s} v_h {g["v_h"]:6.1f} h {g["h"]:.2f} u_vp {g["u_vp"]:6.1f} rows {g["rows"]}')


if __name__ == '__main__':
    main()
