"""Camera-side held-out test on OSDaR23 sequences prepared by osdar_prep.py and segmented by
tools/rails/segment_rails.py (same model and settings as the solution). Nothing here is tuned; the solution's camera
code (solution/camera.py FrameView) runs unchanged with the new vehicle's ground constant passed as an override.

Per annotated 3D object (lidar cuboid) inside the 1280x720 view and >= 26 m ahead (the nearest visible ground row):
  corridor  |lateral to the ego-track centre| <= 1.6 m (the solution's CORRIDOR_HALF_M), 'near' <= 2.5 m, else 'beside'
  thing     the solution's cue: a blob whose foot row and size fit an object on the track at the true range
  person    the person cue (a person-labelled blob, >= 0.5 of the expected height)
  seg_pf    fraction of the projected cuboid box labelled person (segmenter recall, independent of the corridor gate)
  lat_cam   lateral the camera gives the best blob (m, + right) vs the truth
Rail band: for ranges 30-300 m, is the band followed there, and its centre vs the projected ego-track centre (m).

    python eval/external/osdar_eval.py eval/external/osdar23/<seq> [...]   -> <seq>/camera_eval.json + printed table
"""
import json, os, sys
import numpy as np
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOL = os.environ.get('OSDAR_SOLUTION', os.path.join(ROOT, 'solution'))
HAZARD = {'person', 'road_vehicle', 'animal', 'bicycle', 'motorcycle', 'wheelchair', 'drag_shoe', 'buffer_stop',
          'group_of_animals', 'group_of_bicycles', 'crowd', 'train', 'wagons'}


def setup(truth):
    f, h = truth['f_px'], truth['cam_h_m']
    os.environ['PERCEPTION_OVERRIDE'] = json.dumps({'F_TIMES_H': f * h, 'F_FOOT': f * (h + 0.09), 'CAM_H': h})
    sys.path.insert(0, SOL)
    import camera
    return camera


def project_ref(truth, X, Y, Z=0.0):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import osdar_geom as G
    uv, _ = G.project(np.array(truth['T_cam']), np.array(truth['K_out']), np.array([[X, Y, Z]]))
    return float(uv[0, 0]), float(uv[0, 1])


def eval_seq(d, camera, truth):
    P = camera.P
    out = dict(sequence=truth['sequence'], objects=[], band=[], persons2d=[], person_fp=[])
    for fr in truth['frames']:
        stem = fr['frame'][:-4]
        lab = cv2.imread(os.path.join(d, 'seg', 'labels', stem + '.png'), cv2.IMREAD_UNCHANGED)
        rail = cv2.imread(os.path.join(d, 'seg', 'rail', stem + '.png'), cv2.IMREAD_UNCHANGED)
        if lab is None:
            continue
        view = camera.FrameView(lab, rail)
        person_px = camera._person_lut[lab]
        for o in fr['objects']:
            Z = o['X'] - 0.07
            if not o['in_crop'] or Z < 26 or o['type'] in ('track', 'transition', 'switch', 'signal', 'flame', 'smoke'):
                continue
            lat = o['lat_track']
            zone = None if lat is None else ('corridor' if abs(lat) <= P.CORRIDOR_HALF_M else 'near' if abs(lat) <= 2.5 else 'beside')
            c = view.cues(Z)
            x0, y0, x1, y1 = [int(round(v)) for v in o['bbox']]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(1280, x1), min(720, y1)
            seg_pf = float(person_px[y0:y1, x0:x1].mean()) if x1 > x0 and y1 > y0 else None
            out['objects'].append(dict(frame=stem, id=o['id'], type=o['type'], Z=Z, lat=lat, zone=zone,
                                       occlusion=o['occlusion'], height_px=y1 - y0, seg_pf=seg_pf,
                                       thing=None if c is None else c['thing'], person=None if c is None else c['person'],
                                       lat_cam=None if c is None else c['lateral'], hazard=o['type'] in HAZARD))
        # segmenter person recall on the annotated 2D person boxes (independent of the track corridor)
        X_of = {o['id']: o['X'] for o in fr['objects']}
        n_cc, cc, st, _ = cv2.connectedComponentsWithStats(person_px.astype(np.uint8), 8)
        hit_cc = set()
        for b in fr.get('boxes2d', []):
            if b['type'] not in ('person', 'crowd'):
                continue
            x0, y0, x1, y1 = [int(round(v)) for v in b['box']]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(1280, x1), min(720, y1)
            if x1 - x0 < 1 or y1 - y0 < 2:
                continue
            sub = person_px[y0:y1, x0:x1]
            cover = float(sub.any(1).mean())                    # share of the box rows with person pixels
            hit_cc |= set(np.unique(cc[y0:y1, x0:x1][sub]).tolist())
            out['persons2d'].append(dict(frame=stem, id=b['id'], h_px=y1 - y0, clipped=b['clipped'], occlusion=b['occlusion'],
                                         pose=b['pose'], X=X_of.get(b['id']), cover=cover))
        for k in range(1, n_cc):
            x, y, w, h, a = st[k]
            if h >= 6 and k not in hit_cc and y + h > P.V_H - 40:
                out['person_fp'].append(dict(frame=stem, box=[int(x), int(y), int(x + w), int(y + h)], h_px=int(h)))
        # rail band vs the annotated ego track
        if fr['ego_track'] is not None:
            for Z in (30, 50, 75, 100, 150, 200, 300):
                if Z > fr['ego_reach_m']:
                    continue
                ec = np.array(fr['ego_centre'])
                u_true, _ = project_ref(truth, Z, float(np.interp(Z, ec[:, 0], ec[:, 1])))
                v = view.row_of(Z) - (P.F_FOOT - P.F_TIMES_H) / Z       # rail-top plane row
                ok = 0 <= int(round(v)) < 720 and np.isfinite(view.centre[int(round(v))])
                out['band'].append(dict(frame=stem, Z=Z, followed=bool(ok),
                                        u_band=float(view.centre[int(round(v))]) if ok else None, v=float(v),
                                        lat_err=float((view.centre[int(round(v))] - u_true) * Z / truth['f_px']) if ok else None))
    return out


def main(dirs):
    rows, allp = [], []
    for d in dirs:
        truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
        camera = setup(truth)
        res = eval_seq(d, camera, truth)
        json.dump(res, open(os.path.join(d, 'camera_eval.json'), 'w', encoding='utf-8'), indent=1)
        rows += [dict(o, seq=truth['sequence']) for o in res['objects']]
        b = res['band']
        if b:
            for Z in sorted({x['Z'] for x in b}):
                s = [x for x in b if x['Z'] == Z]
                e = [abs(x['lat_err']) for x in s if x['lat_err'] is not None]
                print(f"  {truth['sequence']} band at {Z:3d} m: followed {sum(x['followed'] for x in s)}/{len(s)}"
                      + (f", |centre error| median {np.median(e):.2f} m max {max(e):.2f} m" if e else ''))
        p2 = [x for x in res['persons2d'] if not x['clipped']]
        if p2:
            print(f"  {truth['sequence']} persons (2D boxes, unclipped): n={len(p2)}  detected (cover>=0.5) "
                  f"{sum(x['cover'] >= 0.5 for x in p2)}  any (>=0.2) {sum(x['cover'] >= 0.2 for x in p2)}  "
                  f"unmatched person blobs (h>=6 px) {len(res['person_fp'])}")
        allp += [dict(x, seq=truth['sequence']) for x in p2]
    bins = [(0, 14), (14, 30), (30, 60), (60, 120), (120, 1000)]
    print('\nperson recall by box height (all sequences, unclipped boxes):')
    for lo, hi in bins:
        s_ = [x for x in allp if lo <= x['h_px'] < hi]
        if s_:
            print(f"  {lo:3d}-{hi:<4d} px: n={len(s_):3d}  cover>=0.5 {np.mean([x['cover'] >= 0.5 for x in s_]):.2f}  "
                  f"cover>=0.2 {np.mean([x['cover'] >= 0.2 for x in s_]):.2f}")
    for occ in sorted({str(x['occlusion']) for x in allp}):
        s_ = [x for x in allp if str(x['occlusion']) == occ and x['h_px'] >= 14]
        if s_:
            print(f"  occlusion {occ:9s} (>=14 px): n={len(s_):3d}  cover>=0.5 {np.mean([x['cover'] >= 0.5 for x in s_]):.2f}")
    json.dump(allp, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'osdar23', 'persons2d_all.json'), 'w',
                         encoding='utf-8'), indent=0)
    if os.environ.get('OSDAR_QUIET'):
        return
    print('\nper object (camera cue at the TRUE range; solution camera.py unchanged):')
    print(f"{'seq':28s} {'type':14s} {'zone':8s} {'Z m':>6s} {'lat':>5s} {'h px':>5s} {'occl':>8s} {'seg_pf':>6s} {'thing':>5s} {'pers':>5s} {'lat_cam':>7s}")
    for r in sorted(rows, key=lambda r: (r['seq'], r['type'], r['id'], r['frame'])):
        f = lambda v, fmt: ('-' if v is None else format(v, fmt))
        print(f"{r['seq'][:28]:28s} {r['type'][:14]:14s} {str(r['zone']):8s} {r['Z']:6.1f} {f(r['lat'], '5.1f')} {r['height_px']:5d} "
              f"{str(r['occlusion'])[:8]:>8s} {f(r['seg_pf'], '6.2f')} {f(r['thing'], '5.2f')} {f(r['person'], '5.2f')} {f(r['lat_cam'], '7.2f')}")


if __name__ == '__main__':
    main(sys.argv[1:])
