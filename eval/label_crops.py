"""Hindsight labelling aid (offline only): for each radar track's still-object position (odometer metres),
crop the frames where the object is at chosen ranges, around its projected ground point, so a person can
say what the object is. Projection: calibrated camera (tools/calib) + mounting fit (tools/rails) + the
train's LATER INS path (hindsight). Uses frames, ins.csv, radar.json only."""
import sys, os, json, math, csv
import numpy as np, cv2
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'rails')); sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
import rail_eval as RE
cal = json.load(open(os.path.join(PKG, 'tools/calib/calibration.json')))
RE.CAM.update(f=cal['f_px']['value'], h=cal['h_m']['value'])
P = json.load(open(os.path.join(PKG, 'tools/rails/seg_m2f/eval/summary.json')))['calibration']
p = [P['yaw_deg'], P['pitch_deg'], P['roll_deg'], P['lateral_offset_m']]
ride = RE.Ride()
frames = [(int(r['index']), int(r['time_ms']), r['file']) for r in csv.DictReader(open(os.path.join(PKG, 'frames.csv')))]
LAT_MS = 175

def frame_at_range(s_obj, R):
    best = None
    for i, t, f in frames:
        rng = s_obj - ride.at(t - LAT_MS)['odo']
        if best is None or abs(rng - R) < abs(best[1] - R):
            best = (i, rng, t, f)
    return best

def project_s(t, s_ahead, lateral=0.0):
    st = ride.at(t - LAT_MS)
    s, right, down, fwd = ride.path_ahead(st, np.array([s_ahead]))
    if len(s) == 0:   # beyond the end of the recorded path: flat straight-track fallback
        F = cal['f_times_h']['value']; vp = cal['vanishing_point_px']
        return vp['u'], vp['v'] + F / s_ahead
    u, v, z = RE.project(right + lateral, down, fwd, p, st, False)
    if not np.isfinite(u[0]):
        return None
    return float(u[0]), float(v[0])

def crop(img, u, v, R, out=220):
    half = min(300, max(30, int(cal['f_px']['value'] * 4.0 / R)))       # +-4 m around the point
    x0, x1 = int(u - half), int(u + half); y0, y1 = int(v - 1.6 * half), int(v + 0.4 * half)
    P_ = 1200
    pad = cv2.copyMakeBorder(img, P_, P_, P_, P_, cv2.BORDER_CONSTANT)
    c = pad[max(0, y0 + P_):max(0, y1 + P_), max(0, x0 + P_):max(0, x1 + P_)]
    if c.size == 0:
        return np.zeros((out, out, 3), np.uint8)
    c = cv2.resize(c, (out, int(out * c.shape[0] / c.shape[1])), interpolation=cv2.INTER_NEAREST if half < 60 else cv2.INTER_LINEAR)
    gy = int((v - y0) * out / (x1 - x0))
    cv2.line(c, (0, gy), (out, gy), (0, 255, 255), 1)          # predicted ground row
    cv2.line(c, (out // 2, gy - 6), (out // 2, gy + 6), (0, 255, 255), 1)
    return c

if __name__ == '__main__':
    tracks = json.loads(sys.argv[1])   # {"T0": s_obj, ...}
    ranges = [float(x) for x in sys.argv[2].split(',')]
    rows = []
    for name, s_obj in tracks.items():
        tiles = []
        for R in ranges:
            i, rng, t, f = frame_at_range(s_obj, R)
            img = cv2.imread(os.path.join(PKG, f))
            uv = project_s(t, rng)
            tile = crop(img, *uv, max(rng, 5)) if uv else np.zeros((220, 220, 3), np.uint8)
            tile = cv2.resize(tile, (220, 220))
            cv2.putText(tile, f'{name} f{i} {rng:.0f}m', (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
            tiles.append(tile)
        rows.append(np.hstack(tiles))
    out = sys.argv[3]
    cv2.imwrite(out, np.vstack(rows)); print('wrote', out)
