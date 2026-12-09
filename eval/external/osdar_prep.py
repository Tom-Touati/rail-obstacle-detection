"""OSDaR23 sequence -> our-camera-like frames + per-frame 3D truth (held-out camera test; DECISIONS #43).

OSDaR23 (DZSF / DB Netz, Hamburg S-Bahn, CC BY-SA 3.0 de sensor data, CC0 labels) 'rgb_center' camera: 2464x1600,
f = 4609 px, 2.05 m above the rail tops, level (pose and intrinsics from the OpenLABEL file; calibration.txt v1.1.0 has
a cy 254 px off that does not reproduce the annotated boxes). That is close to our camera (f 4655 px, 2.27 m), so each
frame is undistorted, scaled by 4655/4609 and cropped to 1280x720 with the straight-ahead horizon point put at our
calibrated vanishing point (670.3, 355.3). The pixel scale of objects then equals our camera's; only the mounting
height differs (ground constant F = f*h = 4655*2.054 instead of 10572), which the evaluation passes to the solution
as a parameter override, the way a re-calibration for a new vehicle would.

Truth per frame: every lidar cuboid (person, vehicles, poles, ...) with its X (forward from the rail-top origin),
Y (left), lateral to the ego track centre (from the 3D track polylines, + = right like the solution) and occlusion.

    python eval/external/osdar_prep.py <osdar23 sequence dir> [<out dir>]
"""
import glob, json, math, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import osdar_geom as G

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAL = json.load(open(os.path.join(ROOT, 'solution', 'calibration.json')))
F_OUT = CAL['f_px']['value']
U_VP, V_H = CAL['vanishing_point_px']['u'], CAL['vanishing_point_px']['v']
W, H = 1280, 720
STREAM = 'rgb_center'


def ego_track(d, fr):
    """Centre line of the ego track (X, Y) from the lidar poly3d rails: the track whose rails pass closest to Y=0."""
    rails = {}
    for oid, o in d['frames'].get(fr, {}).get('objects', {}).items():
        if d['objects'][oid]['type'] != 'track':
            continue
        for e in o['object_data'].get('poly3d', []):
            at = {a['name']: a['val'] for a in e.get('attributes', {}).get('text', [])}
            p = np.array(e['val']).reshape(-1, 3)
            rails.setdefault(at.get('trackID', oid), {})[at.get('railSide', '?')] = p
    best = None
    for tid, rs in rails.items():
        if 'leftRail' not in rs or 'rightRail' not in rs:
            continue
        L, R = rs['leftRail'], rs['rightRail']
        L, R = L[np.argsort(L[:, 0])], R[np.argsort(R[:, 0])]
        x0 = max(L[0, 0], R[0, 0]); x1 = min(L[-1, 0], R[-1, 0])
        if x1 - x0 < 5:
            continue
        xs = np.linspace(x0, x1, 200)
        c = (np.interp(xs, L[:, 0], L[:, 1]) + np.interp(xs, R[:, 0], R[:, 1])) / 2
        score = abs(c[0]) + 0.1 * x0                    # near the origin and starting close
        if best is None or score < best[0]:
            best = (score, tid, xs, c)
    return None if best is None else (best[1], best[2], best[3])


def ins_curvature(seq):
    """Per OSDaR frame: (curvature 1/m, + = turning right, speed m/s) from the INSPVA azimuth and velocity, using only
    samples up to that frame (causal; the first frames of a sequence use the first three samples)."""
    rows = []
    for f in glob.glob(os.path.join(seq, 'novatel_oem7_inspva', '*.csv')):
        L = open(f, encoding='utf-8').read().strip().splitlines()
        h = L[0].split(','); v = dict(zip(h, map(float, L[1].split(','))))
        rows.append((int(v['frame_idx']), v['timestamp'], v['azimuth'], math.hypot(v['north_velocity'], v['east_velocity'])))
    rows.sort()
    out = {}
    for i, (fr, t, az, sp) in enumerate(rows):
        a = rows[:max(i + 1, 3)]
        if len(a) < 2:
            continue
        ds = sum(0.5 * (a[j][3] + a[j + 1][3]) * (a[j + 1][1] - a[j][1]) for j in range(len(a) - 1))
        daz = ((a[-1][2] - a[0][2] + 180) % 360) - 180
        out[str(fr)] = (math.radians(daz) / ds if ds > 2.0 else None, sp)
    # frames with < 2 m of travel behind them (start of a 1-s clip; a running train always has this history): the
    # whole clip's curvature
    ds = sum(0.5 * (rows[j][3] + rows[j + 1][3]) * (rows[j + 1][1] - rows[j][1]) for j in range(len(rows) - 1)) if rows else 0
    k_all = math.radians(((rows[-1][2] - rows[0][2] + 180) % 360) - 180) / ds if ds > 2.0 else 0.0
    return {k: (v[0] if v[0] is not None else k_all, v[1]) for k, v in out.items()}


def main(seq, out=None):
    name = os.path.basename(os.path.normpath(seq))
    out = out or os.path.join(ROOT, 'eval', 'external', 'osdar23', name)
    os.makedirs(os.path.join(out, 'frames'), exist_ok=True)
    d = json.load(open(glob.glob(os.path.join(seq, '*_labels.json'))[0], encoding='utf-8'))['openlabel']
    T, K, D, (w0, h0) = G.read_json_calib(d, STREAM)
    (u_inf, v_inf), = G.project(T, K, np.array([[1e5, 0.0, 0.0]]))[0]
    s = F_OUT / K[0, 0]
    # undistort + scale + crop in one remap: output pixel -> undistorted pixel in the original K -> distorted pixel
    ox, oy = u_inf * s - U_VP, v_inf * s - V_H
    uu, vv = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(H, dtype=np.float64))
    xn = ((uu + ox) / s - K[0, 2]) / K[0, 0]; yn = ((vv + oy) / s - K[1, 2]) / K[1, 1]
    pts = cv2.projectPoints(np.stack([xn, yn, np.ones_like(xn)], -1).reshape(-1, 1, 3), np.zeros(3), np.zeros(3), K, D)[0]
    mapx = pts[:, 0, 0].reshape(H, W).astype(np.float32); mapy = pts[:, 0, 1].reshape(H, W).astype(np.float32)
    Kout = np.array([[F_OUT, 0, K[0, 2] * s - ox], [0, F_OUT, K[1, 2] * s - oy], [0, 0, 1]])
    cam_h = float(T[2, 3])
    curv = ins_curvature(seq)
    files = sorted(glob.glob(os.path.join(seq, STREAM, '*.png')), key=lambda f: int(os.path.basename(f).split('_')[0]))
    truth = dict(sequence=name, stream=STREAM, f_px=F_OUT, cam_h_m=cam_h, f_times_h=F_OUT * cam_h,
                 scale=s, crop_offset=[ox, oy], K_out=Kout.tolist(), T_cam=T.tolist(), frames=[])
    for f in files:
        fr = str(int(os.path.basename(f).split('_')[0]))
        ts = float(os.path.basename(f).split('_')[1][:-4])
        img = cv2.imread(f, cv2.IMREAD_COLOR)
        crop = cv2.remap(img, mapx, mapy, cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fn = f'{int(fr):04d}.jpg'
        cv2.imwrite(os.path.join(out, 'frames', fn), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
        ego = ego_track(d, fr)
        objs = []
        for oid, o in d['frames'].get(fr, {}).get('objects', {}).items():
            cub = [e for e in o['object_data'].get('cuboid', []) if e['name'].startswith('lidar')]
            if not cub:
                continue
            e = cub[0]; v = e['val']
            at = {a['name']: a['val'] for a in e.get('attributes', {}).get('text', [])}
            corners = G.cuboid_corners(v)
            X, Y = float(v[0]), float(v[1])
            foot = np.array([[X, Y, float(corners[:, 2].min())]])
            uvc, zc = G.project(T, Kout, corners)
            uvf, _ = G.project(T, Kout, foot)
            lat = None
            if ego is not None and ego[1][0] - 2 <= X <= ego[1][-1] + 2:
                lat = -(Y - float(np.interp(X, ego[1], ego[2])))       # + = right of the track centre
            objs.append(dict(id=d['objects'][oid]['name'], type=d['objects'][oid]['type'], X=X, Y=Y,
                             z_bot=float(corners[:, 2].min()), z_top=float(corners[:, 2].max()),
                             size=[float(x) for x in v[7:10]], occlusion=at.get('occlusion'),
                             lat_track=lat, lat_y=-Y,
                             u_foot=float(uvf[0, 0]), v_foot=float(uvf[0, 1]),
                             bbox=[float(uvc[:, 0].min()), float(uvc[:, 1].min()), float(uvc[:, 0].max()), float(uvc[:, 1].max())],
                             in_crop=bool(zc.min() > 0 and uvc[:, 0].max() > 0 and uvc[:, 0].min() < W and uvc[:, 1].max() > 0 and uvc[:, 1].min() < H)))
        # annotated 2D boxes of this camera (on the distorted original image) mapped into the crop
        boxes = []
        for oid, o in d['frames'].get(fr, {}).get('objects', {}).items():
            for e in o['object_data'].get('bbox', []):
                if not e['name'].startswith(STREAM + '__'):
                    continue
                cx, cy, bw, bh = e['val']
                at = {a['name']: a['val'] for a in e.get('attributes', {}).get('text', [])}
                pts = np.array([[cx - bw / 2, cy - bh / 2], [cx + bw / 2, cy + bh / 2], [cx, cy - bh / 2], [cx, cy + bh / 2]],
                               np.float64).reshape(-1, 1, 2)
                und = cv2.undistortPoints(pts, K, D, P=K).reshape(-1, 2) * s - [ox, oy]
                x0, x1 = und[0, 0], und[1, 0]; y0, y1 = und[2, 1], und[3, 1]
                if x1 < 0 or x0 >= W or y1 < 0 or y0 >= H:
                    continue
                boxes.append(dict(id=d['objects'][oid]['name'], type=d['objects'][oid]['type'], box=[float(x0), float(y0), float(x1), float(y1)],
                                  occlusion=at.get('occlusion'), pose=at.get('pose'), function=at.get('function'),
                                  clipped=bool(x0 < 0 or x1 > W or y0 < 0 or y1 > H)))
        truth['frames'].append(dict(frame=fn, osdar_frame=int(fr), t=ts, ego_track=None if ego is None else ego[0], boxes2d=boxes,
                                    ins_curv=curv.get(fr, (None, None))[0], ins_speed=curv.get(fr, (None, None))[1],
                                    ego_reach_m=None if ego is None else float(ego[1][-1]),
                                    ego_centre=None if ego is None else [[float(x), float(y)] for x, y in zip(ego[1][::4], ego[2][::4])],
                                    objects=objs))
    json.dump(truth, open(os.path.join(out, 'truth.json'), 'w', encoding='utf-8'), indent=1)
    n = sum(len(fr['objects']) for fr in truth['frames'])
    print(f'{name}: {len(files)} frames, {n} cuboids, F = {truth["f_times_h"]:.0f} px*m, h = {cam_h:.3f} m -> {out}')


if __name__ == '__main__':
    main(*sys.argv[1:])
