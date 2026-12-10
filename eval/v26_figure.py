"""v26 first picture: expected rail, missing-rail blobs and their persistence in rail coordinates (not committed as an image).
Rows: ride frames 630, 680, 715, 737, 760; a synthetic low object (scene H beam, first frame with the object <= 35 m ahead); a clear switch (RailGoerl24
'Random_Fahrt mit Zug_Umpositionierung' 54_00000690, the first by-eye T frame that v23c flags). Columns: camera | v16 mask + its centre and expected edges |
expected rail (blue) with the seen mask in it (green) | missing rail = blob (magenta) with its size | the blob seen from above over the last 8 frames.
    python eval/v26_figure.py --out PNG
"""
import argparse, csv, json, os, sys
import numpy as np, cv2

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v26'))
import params as P
import camera as C
from tracking import Ego
import railaxis as R
R.CFG['prior_shift'] = True      # F1 accepted in part A (not used by the anchored model)
ANCH = json.load(open(os.path.join(PKG, 'solution_v26/anchor.json')))
ANCHOR = (ANCH['x0_m'], ANCH['theta_rad'])
for _k in os.environ.get('V26_CFG', '').split(','):
    if _k:
        R.CFG[_k] = True               # post-hoc looks only

V = os.path.expanduser('~/v23/pk')
GEO0 = (P.F_PX, P.F_TIMES_H, P.F_FOOT, P.CAM_H, P.V_H, P.U_VP)
MAIN = os.path.expanduser('~/v23/main')
CROP = (300, 720, 340, 1000)       # rows, cols of the ride crop


def read(p, flags=cv2.IMREAD_COLOR):
    return cv2.imread(p, flags)


def load_ego(pkg):
    e = Ego()
    for r in csv.DictReader(open(os.path.join(pkg, 'ins.csv'))):
        e.add(r)
    return e


def load_ins_rows(pkg):
    return [(int(r['time_ms']), float(r['heading_deg']), float(r['speed_mps'])) for r in csv.DictReader(open(os.path.join(pkg, 'ins.csv')))]


def k_ins(rows, t, win=2000):
    """curvature (1/m, + = to the right) at the train from the INS heading change over the last 2 s."""
    sel = [r for r in rows if t - win <= r[0] <= t]
    if len(sel) < 5 or (sel[-1][0] - sel[0][0]) < 1000:
        return None
    h = np.unwrap(np.radians([r[1] for r in sel])); ts = np.array([r[0] for r in sel]) / 1000.0; sp = np.array([r[2] for r in sel])
    ds = float(np.sum(0.5 * (sp[1:] + sp[:-1]) * np.diff(ts)))
    return float((h[-1] - h[0]) / ds) if ds > 3.0 else None


def run_seq(pkg, i_end, warm=100, hist=8):
    ins_rows = load_ins_rows(pkg)
    fr = list(csv.DictReader(open(os.path.join(pkg, 'frames.csv'))))
    ego = load_ego(pkg)
    st = R.AxisState()
    res = []
    for i in range(max(0, i_end - warm), i_end + 1):
        stem = f"{int(fr[i]['index']):04d}_{fr[i]['time_ms']}"
        rail = read(f'{pkg}/seg/rail/{stem}.png', cv2.IMREAD_GRAYSCALE) >= 128
        odo = ego.odo_at(int(fr[i]['time_ms']) - P.FRAME_LATENCY_MS)
        ax = R.fit_anchor(rail, st, ANCHOR, odo=odo, k_ins=k_ins(ins_rows, int(fr[i]['time_ms']) - P.FRAME_LATENCY_MS))
        bl, reach = R.missing_blobs(rail, ax)
        odo = ego.odo_at(int(fr[i]['time_ms']) - P.FRAME_LATENCY_MS)
        res.append(dict(i=i, stem=stem, rail=rail, ax=ax, blobs=bl, reach=reach, odo=odo))
    return fr, res


def v16_view(rail):
    lab = np.zeros(rail.shape, np.uint8)
    return C.FrameView(lab, (rail * 255).astype(np.uint8))


def tiles_for(img, rail, ax, blobs, reach, crop):
    r0, r1, c0, c1 = crop
    H, W = rail.shape
    # 2: v16 mask, centre, expected edges
    v = v16_view(rail)
    t2 = (img * 0.5).astype(np.uint8); t2[rail] = (60, 60, 255)
    for r in range(int(P.V_H) + 8, H, 2):
        if np.isfinite(v.centre[r]):
            c = int(v.centre[r]); ew = P.RAIL_BAND_W * (r - P.V_H) / P.CAM_H
            cv2.circle(t2, (c, r), 1, (255, 255, 0), -1)
            cv2.circle(t2, (int(c - ew / 2), r), 1, (0, 255, 255), -1); cv2.circle(t2, (int(c + ew / 2), r), 1, (0, 255, 255), -1)
    # 3: expected rail
    band, seen = R.seen_in_band(rail, ax)
    t3 = (img * 0.5).astype(np.uint8)
    t3[band & ~seen] = (0.5 * t3[band & ~seen] + 0.5 * np.array([255, 120, 0])).astype(np.uint8)
    t3[seen] = (60, 220, 60)
    t3[rail & ~band] = (0.6 * t3[rail & ~band] + 0.4 * np.array([60, 60, 255])).astype(np.uint8)
    # 4: blobs
    t4 = (img * 0.5).astype(np.uint8)
    t4[seen] = (0.6 * t4[seen] + 0.4 * np.array([60, 220, 60])).astype(np.uint8)
    for b in blobs:
        m = band[b['r0']:b['r1'] + 1] & ~seen[b['r0']:b['r1'] + 1]
        col = (255, 0, 255) if b['kind'] == 'blob' else ((0, 200, 255) if b['kind'].startswith('hidden') else (160, 160, 160))
        sub = t4[b['r0']:b['r1'] + 1]; sub[m] = col
    cut = lambda t: t[r0:r1, c0:c1]
    return cut(img), cut(t2), cut(t3), cut(t4)


def birdseye(res, k, size=(330, 210), zmax=100.0):
    """The blobs of the last frames in rail coordinates (across x, ahead y), relative to the antenna of frame res[k]."""
    w, h = size
    im = np.full((h, w, 3), 245, np.uint8)
    x_of = lambda lat: int(w / 2 + lat * (w / 6.4))
    y_of = lambda z: int(h - 4 - z / zmax * (h - 22))
    cv2.rectangle(im, (x_of(-0.85), y_of(zmax)), (x_of(0.85), y_of(0)), (225, 225, 225), -1)
    for z in range(20, int(zmax) + 1, 20):
        cv2.line(im, (0, y_of(z)), (w, y_of(z)), (200, 200, 200), 1); cv2.putText(im, f'{z} m', (2, y_of(z) - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (120, 120, 120), 1)
    odo_now = res[k]['odo']
    for j in range(max(0, k - 7), k + 1):
        age = k - j
        a = 1.0 - age / 9.0
        col = (int(255 * (1 - a) + 160 * a), int(200 * (1 - a)), int(255 * (1 - a) + 0 * a)) if False else (int(255 - 90 * a), int(230 - 230 * a), int(255 - 0 * a))
        for b in res[j]['blobs']:
            if b['kind'] != 'blob':
                continue
            s0 = res[j]['odo'] + b['z_foot'] - odo_now; s1 = res[j]['odo'] + b['z_end'] - odo_now
            cv2.rectangle(im, (x_of(b['lat0']), y_of(min(s1, zmax))), (x_of(b['lat1']), y_of(max(s0, 0))), col, 1 if age else 2)
            cv2.line(im, (x_of(b['lat0']), y_of(max(s0, 0))), (x_of(b['lat1']), y_of(max(s0, 0))), (0, 0, 200) if age == 0 else col, 2)
    cv2.putText(im, 'ahead of the antenna (m), across (m)', (w - 200, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (80, 80, 80), 1)
    return im


def caption(lines, w, col=(255, 255, 255)):
    bar = np.full((17 * len(lines) + 6, w, 3), 30, np.uint8)
    for k, s in enumerate(lines):
        cv2.putText(bar, s, (4, 15 + 17 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1, cv2.LINE_AA)
    return bar


def blob_text(blobs, reach):
    out = []
    for b in blobs:
        if b['kind'] == 'blob':
            hh = f", height ~{b['h_est']:.1f} m" if b['h_est'] else ''
            hh += ' (foot cut)' if b.get('foot_cut') else ''
            out.append(f"blob foot {b['z_foot']:.0f} m, hides to {b['z_end']:.0f} m{hh}, across {b['lat0']:.1f}..{b['lat1']:.1f} m")
        else:
            out.append(f"{b['kind']}: {b['z_foot']:.0f}-{b['z_end']:.0f} m")
    return out[:3] or ['no missing rail']


def row_for(title, img_full, res, k, crop, hist=True):
    r = res[k]
    c1, c2, c3, c4 = tiles_for(img_full, r['rail'], r['ax'], r['blobs'], r['reach'], crop)
    h, w = c1.shape[:2]
    sc = 330.0 / w
    rs = lambda t: cv2.resize(t, (330, int(h * sc)), interpolation=cv2.INTER_AREA)
    c1, c2, c3, c4 = map(rs, (c1, c2, c3, c4))
    H_t = c1.shape[0]
    be = birdseye(res, k, (330, H_t)) if hist else np.full((H_t, 330, 3), 245, np.uint8)
    if not hist:
        cv2.putText(be, 'single image: no history', (60, H_t // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80, 80, 80), 1)
    n_used = r['ax'].n_used
    caps = [caption([title, f"{r['stem'][:12]}  judged to {getattr(r['ax'], 'z_sup', 0):.0f} m"], 330, (0, 255, 255)),
            caption(['v16: mask red, centre cyan,', 'expected edges yellow'], 330),
            caption(['expected rail: blue = missing,', 'green = seen inside it'], 330),
            caption(blob_text(r['blobs'], r['reach'])[:2] + ([] if len(r['blobs']) < 3 else ['...']) if r['blobs'] else ['no missing rail', ''], 330, (255, 0, 255)),
            caption(['from above, last 8 frames:', 'older = lighter; red = foot'], 330)]
    hmax = max(c.shape[0] for c in caps)
    caps = [np.vstack([c, np.full((hmax - c.shape[0], 330, 3), 30, np.uint8)]) for c in caps]
    return np.hstack([np.vstack([t, c]) for t, c in zip([c1, c2, c3, c4, be], caps)])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); a = ap.parse_args()
    rows = []
    pkg = V + '/ride'
    fr, _ = None, None
    for i in (630, 680, 715, 737, 760):
        fr, res = run_seq(pkg, i)
        img = read(f"{pkg}/frames/{res[-1]['stem']}.jpg")
        rows.append(row_for(f'Ride frame {i}', img, res, len(res) - 1, CROP))
    # synthetic low object: scene H beam (s = 680 m): first frame with the beam <= 35 m ahead
    sp = V + '/synth/scenH'
    sfr = list(csv.DictReader(open(sp + '/frames.csv'))); ego = load_ego(sp)
    s_beam = [o for o in json.load(open(sp + '/truth.json'))['objects'] if o['kind'] == 'beam'][0]['s']
    i_b = next(i for i, r_ in enumerate(sfr) if s_beam - ego.odo_at(int(r_['time_ms']) - P.FRAME_LATENCY_MS) <= 35.0)
    fr, res = run_seq(sp, i_b)
    img = read(f"{sp}/frames/{res[-1]['stem']}.jpg")
    rows.append(row_for(f'Synthetic beam, scene H frame {i_b}', img, res, len(res) - 1, CROP))
    # clear switch (RailGoerl24), single frame, scenario geometry
    geo = json.load(open(os.path.join(PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    g = geo['scenarios']['Random_Fahrt mit Zug_Umpositionierung']
    P.F_PX, P.F_TIMES_H, P.F_FOOT, P.CAM_H, P.V_H, P.U_VP = f, f * g['h'], f * (g['h'] + 0.09), g['h'], g['v_h'], g['u_vp']
    stem = '54_00000690'
    rail = read(f'{MAIN}/eval/external/railgoerl24/seg/rail/{stem}.png', cv2.IMREAD_GRAYSCALE) >= 128
    img = cv2.resize(read(os.path.expanduser('~/v23/rgraw/') + stem + '.jpg'), (1280, 720))
    lab_hr = json.load(open(os.path.join(PKG, 'eval/labels/turnout_HR.json')))['labels']
    cal = [read(f"{MAIN}/eval/external/railgoerl24/seg/rail/{e['stem']}.png", cv2.IMREAD_GRAYSCALE) >= 128 for e in lab_hr if e['scenario'] == 'Random_Fahrt mit Zug_Umpositionierung']
    anc_rg = R.calibrate_anchor(cal)[:2]
    st = R.AxisState(); ax = R.fit_anchor(rail, st, anc_rg); bl, reach = R.missing_blobs(rail, ax)
    res = [dict(i=0, stem='RG ' + stem, rail=rail, ax=ax, blobs=bl, reach=reach, odo=0.0)]
    u = int(g['u_vp']); rows.append(row_for('Clear switch (RailGoerl24, by-eye T)', img, res, 0, (300, 720, u - 330, u + 330), hist=False))
    P.F_PX, P.F_TIMES_H, P.F_FOOT, P.CAM_H, P.V_H, P.U_VP = GEO0
    fr, res = run_seq(pkg, 775)
    img = read(f"{pkg}/frames/{res[-1]['stem']}.jpg")
    rows.append(row_for('Ride frame 775: curve to the right (INS prior)', img, res, len(res) - 1, CROP))
    grid = np.vstack(rows)
    head = np.full((30, grid.shape[1], 3), 20, np.uint8)
    cv2.putText(head, 'v26 third look: expected rail anchored under the train (A1: constants x0, heading; free curvature near and far; INS prior), missing rail as blob. No turnout logic.', (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    grid = np.vstack([head, grid])
    from PIL import Image
    Image.fromarray(cv2.cvtColor(grid, cv2.COLOR_BGR2RGB)).quantize(colors=160, method=Image.Quantize.MEDIANCUT).save(a.out, optimize=True)
    print(a.out, os.path.getsize(a.out), grid.shape)


if __name__ == '__main__':
    main()
