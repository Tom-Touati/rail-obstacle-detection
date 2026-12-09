"""Audit check E7 (reviews/eval_audit.md): is RailGoerl24's under-range at 40/80 m a horizon-estimate bias of the
band-width fit (DECISIONS #9: the mask margin biases it high) or lens distortion?

Horizon from rail-line convergence instead: in each frame, straight line segments (Canny + probabilistic Hough)
inside the lower part of the segmented rail band; the left and right running rails are the longest segments with
negative / positive slope near the band edges; their intersection gives the vanishing row. Median per scenario.
f is re-calibrated on NSZ10_* with this horizon (same rule as railgoerl_e2e.py), then the static scenes
(NSZ40_*, NSZ80_*, NSZ2_40_*, NSZ2_80_*, Person-hockend_40/80) are ranged from the foot row of the on-track person.

    python eval/external/railgoerl_vp_check.py eval/external/railgoerl24
"""
import json, os, sys
import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import railgoerl_e2e as E                     # noqa: E402

ROOT = E.ROOT
STATIC = ('NSZ10_', 'NSZ40_', 'NSZ80_', 'NSZ2_10', 'NSZ2_40', 'NSZ2_80', 'Person-hockend')


def rail_vp(img, rail):
    m = (rail >= 128).astype(np.uint8)
    m[:360] = 0                                       # lower half only: long straight rail segments
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    ed = cv2.Canny(g, 60, 160) & (m * 255)
    L = cv2.HoughLinesP(ed, 1, np.pi / 720, 60, minLineLength=120, maxLineGap=15)
    if L is None:
        return None
    best = {}
    for x1, y1, x2, y2 in L.reshape(-1, 4):
        if y1 == y2:
            continue
        s = (x2 - x1) / (y2 - y1)                    # du/dv
        if abs(s) < 0.15 or abs(s) > 3:
            continue
        side = 'L' if s < 0 else 'R'                   # left rail: u falls as v grows (du/dv < 0)
        ln = np.hypot(x2 - x1, y2 - y1)
        if side not in best or ln > best[side][0]:
            best[side] = (ln, (x1, y1, x2, y2))
    if len(best) < 2:
        return None
    (a1, b1, a2, b2), (c1, d1, c2, d2) = best['L'][1], best['R'][1]
    # u = p + q v for each line
    q1 = (a2 - a1) / (b2 - b1); p1 = a1 - q1 * b1
    q2 = (c2 - c1) / (d2 - d1); p2 = c1 - q2 * d1
    if abs(q1 - q2) < 1e-6:
        return None
    v = (p2 - p1) / (q1 - q2)
    return float(v), float(p1 + q1 * v)


def main():
    out = sys.argv[1]
    truth = json.load(open(os.path.join(out, 'truth.json'), encoding='utf-8'))
    e2e = json.load(open(os.path.join(out, 'e2e.json'), encoding='utf-8'))
    by = {}
    for t in truth:
        if t['scenario'].startswith(STATIC):
            by.setdefault(t['scenario'], []).append(t)
    vp, bands = {}, {}
    for scen, ts in sorted(by.items()):
        vs = []
        for t in ts:
            img = cv2.imread(os.path.join(out, 'frames', t['stem'] + '.jpg'))
            rail = cv2.imread(os.path.join(out, 'seg', 'rail', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
            r = rail_vp(img, rail)
            if r is not None and 0 < r[0] < 360:
                vs.append(r[0])
            bands[t['stem']] = E.band(rail)
        if len(vs) >= 5:
            vp[scen] = float(np.median(vs))
    L = ['RailGoerl24 range re-check (audit E7): horizon from rail-line convergence vs band-width fit', '',
         '| scenario | horizon band-width fit | horizon rail convergence | frames |', '|---|---|---|---|']
    for scen in sorted(vp):
        L.append(f'| {scen} | {e2e["geo"][scen]["v_h"]:.1f} | {vp[scen]:.1f} | {len(by[scen])} |')
    # f on NSZ10_* with the convergence horizon (camera height still from the band slope; enters only via h+0.09)
    fs = []
    for scen in vp:
        if not scen.startswith('NSZ10_'):
            continue
        g = dict(e2e['geo'][scen]); g['v_h'] = vp[scen]
        for t in by[scen]:
            b = bands[t['stem']]
            cand = [min(E.H - 1, x['box'][3]) for x in t['boxes'] if x['cls'] == 'person' and not x['truncated']
                    and int(round(min(E.H - 1, x['box'][3]))) in b
                    and abs((x['box'][0] + x['box'][2]) / 2 - b[int(round(min(E.H - 1, x['box'][3])))][0])
                    < 0.6 * b[int(round(min(E.H - 1, x['box'][3])))][1]]
            if len(cand) == 1:
                fs.append(10.0 * (cand[0] - g['v_h']) / (g['h'] + 0.09))
    f = float(np.median(fs))
    L += ['', f'f re-calibrated on NSZ10_* with the convergence horizon: {f:.0f} px (band-width horizon gave '
              f'{e2e["f"]:.0f} px)', '', '| static scenes | nominal | n frames | median range, band-width horizon | '
              'median range, rail-convergence horizon |', '|---|---|---|---|---|']
    groups = [('NSZ40_*', 'NSZ40_', 40), ('NSZ2_40_*', 'NSZ2_40', 40), ('Person-hockend_40', 'Person-hockend_40', 40),
              ('NSZ80_*', 'NSZ80_', 80), ('NSZ2_80_*', 'NSZ2_80', 80), ('Person-hockend_80', 'Person-hockend_80', 80)]
    for name, pre, nom in groups:
        z0, z1 = [], []
        for scen in vp:
            if not scen.startswith(pre):
                continue
            g = e2e['geo'][scen]
            for t in by[scen]:
                ps = E.persons(t, bands[t['stem']], e2e['f'], g)
                on = [p for p in ps if abs(p['lat']) <= 1.0]
                if len(on) != 1:
                    continue
                vf = min(E.H - 1, on[0]['box'][3])
                z0.append(on[0]['Z'])
                if vf - vp[scen] > 3:
                    z1.append(f * (g['h'] + 0.09) / (vf - vp[scen]))
        if z0:
            L.append(f'| {name} | {nom} m | {len(z0)} | {np.median(z0):.1f} m | '
                     f'{np.median(z1) if z1 else float("nan"):.1f} m |')
    txt = '\n'.join(L) + '\n'
    open(os.path.join(ROOT, 'eval', 'out', 'railgoerl24_vp_check.md'), 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    main()
