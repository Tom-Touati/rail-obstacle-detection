"""Image grid of the main turnout points (not committed). Rows are picked by fixed rules from the FINAL detection json (candidate = solution_v23c):
  1 real switch      : first HR frame (sorted by scenario, stem) labelled T that is flagged
  2 parallel, FALSE  : first HR frame labelled P that is flagged (a failure)
  3 parallel, ok     : first HR frame labelled P that is not flagged
  4 single track     : first HR frame labelled S that is not flagged
  5 ride turnout 2   : ride frame 638 (HV T-labelled frame in the middle of the README's 560-700 interval of the second turnout)
  6 tripod           : ride frame 737 (first HV frame from 737 on: the tripod is clearly visible from ~720)
    python eval/turnout_figure.py select | draw --out PNG
"""
import argparse, csv, json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnout_study as T
FINAL = os.path.join(T.PKG, 'eval/out/turnout_final/detect_solution_v23c.json')
RGRAW = os.environ.get('RG_FRAMES', os.path.join(T.MAIN, 'eval/external/railgoerl24/frames'))


def cases():
    d = json.load(open(FINAL))
    hr = sorted(d['HR'], key=lambda r: (r['scenario'], r['stem']))
    first = lambda f: next(r for r in hr if f(r))
    return [('Real switch (labelled T by eye)', 'HR', first(lambda r: r['label'] == 'T' and r['flag'])),
            ('Parallel track, FALSE turnout flag (failure)', 'HR', first(lambda r: r['label'] == 'P' and r['flag'])),
            ('Parallel track, correctly not flagged', 'HR', first(lambda r: r['label'] == 'P' and not r['flag'])),
            ('Plain single track', 'HR', first(lambda r: r['label'] == 'S' and not r['flag'])),
            ('Ride, turnout 2 (frame 638)', 'ride', dict(i=638)),
            ('Ride, tripod ahead (frame 737)', 'ride', dict(i=737))]


def overlays(v, im):
    """returns (v16 tile, overlap tile, decision tile) drawn on copies of im."""
    H, W = v.rail.shape
    return None


def draw(a):
    sol = 'solution_v23c'
    T.setup(sol); P, C = T.P, T.C
    geo = json.load(open(os.path.join(T.PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    RG = T.MAIN + '/eval/external/railgoerl24/seg/'
    fr = list(csv.DictReader(open(os.path.join(T.MAIN, 'frames.csv'))))
    tiles = []
    ride_cache = {}
    # ride: run frames in order with a persistent OwnTrack up to the needed frame
    need = {c[2]['i'] for c in cases() if c[1] == 'ride'}
    T.set_geom(); tr = C.OwnTrack()
    for i, r_ in enumerate(fr):
        if i > max(need): break
        stem = f"{int(r_['index']):04d}_{r_['time_ms']}"
        lab = T.read_png(T.MAIN + '/tools/rails/seg_m2f/labels/' + stem + '.png'); rail = T.read_png(T.MAIN + '/tools/rails/seg_m2f/rail/' + stem + '.png')
        P.OT_ENABLE = False; v0 = C.FrameView(lab, rail, P.V_H)
        P.OT_ENABLE = True; v1 = C.FrameView(lab, rail, P.V_H, tr)
        if i in need:
            img = cv2.imread(os.path.join(T.MAIN, 'frames', stem + '.jpg'))
            ride_cache[i] = (img, v0, v1, 'ride frame %d' % i)
    for title, src, c in cases():
        if src == 'ride':
            img, v0, v1, name = ride_cache[c['i']]
            hv = {e['index']: e['label'] for e in json.load(open(os.path.join(T.PKG, 'eval/labels/turnout_HV.json')))['labels']}
            by = hv.get(c['i'], '?')
        else:
            g = geo['scenarios'][c['scenario']]
            T.set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'])
            lab = T.read_png(RG + 'labels/' + c['stem'] + '.png'); rail = T.read_png(RG + 'rail/' + c['stem'] + '.png')
            P.OT_ENABLE = False; v0 = C.FrameView(lab, rail, P.V_H)
            P.OT_ENABLE = True; v1 = C.FrameView(lab, rail, P.V_H, C.OwnTrack())
            img = cv2.resize(cv2.imread(os.path.join(RGRAW, c['stem'] + '.jpg')), (1280, 720))
            name = c['scenario'] + ' ' + c['stem']; by = c['label']
        tiles.append((title, name, by, img, v0, v1))
    TW, TH = 400, 225
    def tile(im, lines, col=(255, 255, 255)):
        t = cv2.resize(im, (TW, TH), interpolation=cv2.INTER_AREA)
        bar = np.full((44, TW, 3), 30, np.uint8)
        for k, s in enumerate(lines[:2]):
            cv2.putText(bar, s, (5, 17 + 19 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1, cv2.LINE_AA)
        return np.vstack([t, bar])
    rows = []
    for title, name, by, img, v0, v1 in tiles:
        H, W = v0.rail.shape
        # col 2: v16 rail mask + the width v16 believes the track has
        c2 = (img * 0.45).astype(np.uint8); c2[v0.rail] = (60, 60, 255)
        d = np.arange(H) - v0.v_h
        wexp = np.maximum(P.RAIL_BAND_W * np.maximum(d, 0) / P.CAM_H, 1.0)
        ok = np.isfinite(v0.corridor_px) & (d >= 8) & (P.F_TIMES_H / np.maximum(d, 1) <= 250)
        wide = ok & (v0.corridor_px / wexp >= 1.4)
        share16 = wide.sum() / max(1, ok.sum())
        for r in np.nonzero(ok)[0]:
            c = int(v0.centre[r]); hw = int(v0.corridor_px[r] / 2)
            cv2.line(c2, (c - hw, r), (c + hw, r), (0, 255, 255) if wide[r] else (255, 255, 0), 1)
        # col 3: own-track overlap (green) and contiguous excess (orange), fitted centre line (white)
        c3 = (img * 0.45).astype(np.uint8)
        if v1._uhat is not None:
            half = 0.5 * (1 + P.OT_MARGIN) * wexp + P.OT_EDGE_PX
            xs = np.arange(W)[None, :]
            band = np.abs(xs - v1._uhat[:, None]) <= half[:, None]
            ring = np.abs(xs - v1._uhat[:, None]) <= (P.OT_RING_W * wexp)[:, None]
            c3[v1.rail & band] = (60, 220, 60)
            exrows = (v1.excess_px > 0)[:, None]
            c3[v1.rail & ring & ~band & exrows] = (0, 140, 255)
            for r in range(int(v1.v_h) + 3, H, 3):
                cv2.circle(c3, (int(v1._uhat[r]), r), 1, (255, 255, 255), -1)
        # col 4: decision
        c4 = img.copy(); zs = [z for z in v1.turnout_zones if z[0] <= 250]
        for zn, zf in zs:
            ra, rb = int(v1.row_of(zf)), int(v1.row_of(max(zn, 1.0)))
            ov = c4.copy(); cv2.rectangle(ov, (0, ra), (W - 1, min(rb, H - 1)), (255, 0, 255), -1); c4 = cv2.addWeighted(ov, 0.35, c4, 0.65, 0)
        verdict = ('TURNOUT FLAGGED: %.0f-%.0f m' % (zs[0][0], zs[0][1])) if zs else 'no turnout flagged'
        right = (bool(zs) == (by == 'T')) if by in ('T', 'P', 'S') else None
        mark = {True: 'correct', False: 'WRONG', None: ''}[right]
        row = np.hstack([tile(img, [title, name[:52]], (0, 255, 255)),
                         tile(c2, ['v16 mask (red); bar = width v16 uses', 'wide (>1.4x) on %d%% of rows (yellow bars)' % round(100 * share16)]),
                         tile(c3, ['own track: green kept, orange = merged excess', 'white dots = fitted own centre line']),
                         tile(c4, [verdict, 'by-eye label: %s -> %s' % (by, mark)], (0, 255, 0) if right else (0, 0, 255))])
        rows.append(row)
    grid = np.vstack(rows)
    head = np.full((34, grid.shape[1], 3), 20, np.uint8)
    cv2.putText(head, 'v23c (v23 + narrow rows kept): camera | v16 rail mask | own-track overlap | decision.  Rows chosen by fixed rules, not by looks.', (6, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    grid = np.vstack([head, grid])
    from PIL import Image
    im = Image.fromarray(cv2.cvtColor(grid, cv2.COLOR_BGR2RGB)).quantize(colors=160, method=Image.Quantize.MEDIANCUT)
    im.save(a.out, optimize=True)
    print(a.out, os.path.getsize(a.out), grid.shape)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--out', default='/tmp/grid.png'); a = ap.parse_args()
    if a.cmd == 'select':
        for t, s, c in cases(): print(t, c.get('scenario'), c.get('stem'), c.get('i'))
    else:
        draw(a)
