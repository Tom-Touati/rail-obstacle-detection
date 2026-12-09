#!/usr/bin/env python3
"""Score a rail-track segmentation (from segment_rails.py) against the train's own later path.

Reference ("where the rail really is"): for each frame, the GNSS/INS positions the train passes through *later*
(hindsight, offline only) are projected into the image with a pinhole camera model. That gives the centreline
of the train's own track at every distance s ahead (s = along-track distance, the same meaning as range_m).

The camera mounting (yaw, pitch, roll, lateral offset) and the width of the segmented track band are fitted
on the NEAR band only (rows showing 30-100 m ahead), and the model is scored on the FAR band (>= 100 m), so
the score at distance does not use the distance data it is scored on.

    python tools/rails/rail_eval.py --seg tools/rails/seg_m2f [--fit-every 10] [--ins-attitude auto|on|off]

Reads ins.csv, frames.csv and the segmentation PNGs. Never reads evaluate.py.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'dashboard'))
from build_data import load_ins  # noqa: E402

W, H = 1280, 720
F_NOMINAL = 18.5e-3 / 4.35e-6
H_CAM = 2.4
CAM = {'f': F_NOMINAL, 'h': H_CAM, 'roll': 0.0, 'source': 'nominal'}   # replaced by --calib
THR = 128                    # rail score >= 0.5
NEAR = (30.0, 100.0)         # fit band (m along track)
BANDS = [(30, 100), (100, 200), (200, 400), (400, 700), (700, 1200)]
TOL_M = (1.0, 2.0)           # a reference point counts as found if a rail run's centre is within this many metres


class Ride:
    def __init__(self):
        ins, _, _, _ = load_ins()
        self.t = np.array(ins['t'], float)
        for k in ('x', 'y', 'odo', 'alt', 'hdg', 'pitch', 'roll'):
            setattr(self, k, np.array(ins[k], float))
        # odometer strictly increasing for interpolation by distance
        keep = np.concatenate([[True], np.diff(self.odo) > 1e-3])
        self.o_u, self.x_u, self.y_u, self.a_u = self.odo[keep], self.x[keep], self.y[keep], self.alt[keep]
        self.pitch_mean, self.roll_mean = self.pitch.mean(), self.roll.mean()

    def at(self, tms):
        hd = np.radians(self.hdg)
        h = math.degrees(math.atan2(np.interp(tms, self.t, np.sin(hd)), np.interp(tms, self.t, np.cos(hd))))
        return dict(x=np.interp(tms, self.t, self.x), y=np.interp(tms, self.t, self.y), odo=np.interp(tms, self.t, self.odo),
                    alt=np.interp(tms, self.t, self.alt), hdg=h, pitch=np.interp(tms, self.t, self.pitch),
                    roll=np.interp(tms, self.t, self.roll))

    def path_ahead(self, st, s):
        """Vehicle-level coordinates (right, down-from-camera, forward) of the path s metres ahead."""
        o = st['odo'] + s
        ok = o <= self.o_u[-1]
        o = o[ok]; s = s[ok]
        px, py, pa = np.interp(o, self.o_u, self.x_u), np.interp(o, self.o_u, self.y_u), np.interp(o, self.o_u, self.a_u)
        dx, dy, da = px - st['x'], py - st['y'], pa - st['alt']
        h = math.radians(st['hdg'])
        fwd = dx * math.sin(h) + dy * math.cos(h)
        right = dx * math.cos(h) - dy * math.sin(h)
        return s, right, -da, fwd


def project(right, down, fwd, p, st, ins_att):
    """p = [yaw_deg, pitch_deg (down +), roll_deg, lat_off_m]. Returns u, v, depth."""
    yaw, pitch, roll, lat = p[:4]
    if ins_att:
        pitch = pitch - (st['pitch'] - RIDE.pitch_mean)    # body nose up -> camera looks up
        roll = roll + (st['roll'] - RIDE.roll_mean)
    f, hcam = CAM['f'], CAM['h']
    x, y, z = right - lat, hcam + down, fwd
    ps, pc = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    x1, z1 = pc * x - ps * z, ps * x + pc * z
    ts, tc = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))
    y2, z2 = tc * y - ts * z1, ts * y + tc * z1
    rs, rc = math.sin(math.radians(roll)), math.cos(math.radians(roll))
    x3, y3 = rc * x1 - rs * y2, rs * x1 + rc * y2
    z2 = np.where(z2 > 0.5, z2, np.nan)
    return W / 2 + f * x3 / z2, H / 2 + f * y3 / z2, z2


def runs(row):
    m = row >= THR
    if not m.any():
        return np.zeros((0, 2), int)
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    return np.stack([np.where(d == 1)[0], np.where(d == -1)[0] - 1], 1)


def nearest_run(rail, v, u):
    vi = int(round(v))
    if not (0 <= vi < H) or not np.isfinite(u):
        return None
    r = runs(rail[vi])
    if not len(r):
        return None
    c = r.mean(1)
    # distance from u to the run (0 if inside)
    d = np.maximum(0, np.maximum(r[:, 0] - u, u - r[:, 1]))
    k = int(np.argmin(d + 1e-3 * np.abs(c - u)))
    return r[k]


def load_seg(seg_dir, stem):
    p = os.path.join(seg_dir, 'rail', stem + '.png')
    return np.asarray(Image.open(p)) if os.path.isfile(p) else None


def fit_calibration(frames, seg_dir, ins_att, every, fit_roll=False):
    """Fit yaw, pitch, roll, lateral offset and the band half-width from near-band rows."""
    obs = []   # (frame state, v, u_left, u_right)
    s_dense = np.arange(5.0, 400.0, 0.5)
    p0 = np.array([0.0, 0.0, 0.0, 0.0])
    for fr in frames[::every]:
        rail = load_seg(seg_dir, fr['stem'])
        if rail is None:
            continue
        st = RIDE.at(fr['t'])
        s, right, down, fwd = RIDE.path_ahead(st, s_dense)
        if len(s) < 50:
            continue
        u, v, _ = project(right, down, fwd, p0, st, ins_att)
        sel = (s >= NEAR[0]) & (s <= NEAR[1]) & np.isfinite(v)
        for vi in np.unique(np.round(v[sel]).astype(int))[::4]:
            if not (0 <= vi < H):
                continue
            ui = np.interp(vi, v[sel][::-1], u[sel][::-1])
            r = nearest_run(rail, vi, ui)
            if r is not None and r[1] - r[0] >= 4:
                obs.append((st, s, right, down, fwd, vi, r[0], r[1]))
    if len(obs) < 50:
        raise SystemExit(f'only {len(obs)} near-band rail rows found: segmentation or geometry is off')

    def resid(p):
        out = []
        for st, s, right, down, fwd, vi, ul, ur in obs:
            u, v, _ = project(right, down, fwd, p[:4], st, ins_att)
            ok = np.isfinite(v)
            vv, uu, rr, dd, ff = v[ok][::-1], u[ok][::-1], right[ok][::-1], down[ok][::-1], fwd[ok][::-1]
            if len(vv) < 2 or not (vv[0] <= vi <= vv[-1]):
                out += [50.0, 50.0]; continue
            # depth at this row, then the band edges at +-half width
            fz = np.interp(vi, vv, ff); fr_ = np.interp(vi, vv, rr); fd = np.interp(vi, vv, dd)
            ul_p, _, _ = project(np.array([fr_ - p[4]]), np.array([fd]), np.array([fz]), p[:4], st, ins_att)
            ur_p, _, _ = project(np.array([fr_ + p[4]]), np.array([fd]), np.array([fz]), p[:4], st, ins_att)
            out += [ul - ul_p[0], ur - ur_p[0]]
        return np.array(out)

    # roll is near-degenerate with yaw + lateral offset on a straight track: fixed (0, or from --calib) unless --fit-roll.
    # Two stages: fit at roll 0 first, then start from there with the wanted roll. Started cold at a non-zero roll,
    # the solver can walk into a pitch where every row falls off the path (a flat 50 px penalty) and stay there.
    def solve(x0, lo_r, hi_r):
        return least_squares(resid, x0, loss='soft_l1', f_scale=3.0, bounds=([-8, -4, lo_r, -3, 0.5], [8, 4, hi_r, 3, 3.0]))
    sol = solve(np.array([0.0, 0.0, 0.0, 0.0, 1.0]), -1e-6, 1e-6)
    r0 = CAM['roll']
    if fit_roll or abs(r0) > 1e-9:
        x0 = sol.x.copy(); x0[2] = r0
        sol = solve(x0, *((-5.0, 5.0) if fit_roll else (r0 - 1e-6, r0 + 1e-6)))
    r = resid(sol.x)
    return sol.x, float(np.median(np.abs(r))), len(obs)


def evaluate(frames, seg_dir, p, ins_att, tol_m):
    s_grid = np.arange(30.0, 1200.0, 5.0)
    pts = []
    reach = []
    for fr in frames:
        rail = load_seg(seg_dir, fr['stem'])
        if rail is None:
            continue
        st = RIDE.at(fr['t'])
        s, right, down, fwd = RIDE.path_ahead(st, s_grid)
        u, v, z = project(right, down, fwd, p, st, ins_att)
        for si, ui, vi, zi in zip(s, u, v, z):
            if not (np.isfinite(vi) and 0 <= vi < H and 0 <= ui < W):
                continue
            r = nearest_run(rail, vi, ui)
            err_px = None if r is None else (r[0] + r[1]) / 2 - ui
            err_m = None if err_px is None else err_px * zi / CAM['f']
            found = err_m is not None and abs(err_m) <= tol_m
            pts.append((fr['index'], si, ui, vi, err_px, err_m, found, None if r is None else int(r[1] - r[0] + 1)))
        # furthest distance reached by a continuous run of found points (gaps of < 3 points allowed)
        fp = [(q[1], q[6]) for q in pts if q[0] == fr['index']]
        far, miss = None, 0
        for si, ok in fp:
            if ok:
                far, miss = si, 0
            else:
                miss += 1
                if miss >= 3:
                    break
        reach.append((fr['index'], far, fp[-1][0] if fp else None))
    return pts, reach


def summarize(pts, reach, tol_m):
    out = {'tolerance_m': tol_m, 'bands': {}}
    for a, b in BANDS:
        q = [x for x in pts if a <= x[1] < b]
        if not q:
            continue
        found = [x for x in q if x[6]]
        e = np.array([x[5] for x in found]) if found else np.array([])
        out['bands'][f'{a}-{b} m'] = {
            'reference_points': len(q), 'frames': len(set(x[0] for x in q)),
            'found_share': round(len(found) / len(q), 3),
            'lateral_err_median_m': round(float(np.median(e)), 2) if len(e) else None,
            'lateral_abs_err_p90_m': round(float(np.percentile(np.abs(e), 90)), 2) if len(e) else None,
            'lateral_abs_err_p90_px': round(float(np.percentile(np.abs([x[4] for x in found]), 90)), 1) if found else None,
        }
    far = np.array([r[1] for r in reach if r[1] is not None])
    vis = np.array([r[2] for r in reach if r[2] is not None])
    out['continuous_reach_m'] = {'p10': round(float(np.percentile(far, 10)), 0), 'median': round(float(np.median(far)), 0),
                                 'p90': round(float(np.percentile(far, 90)), 0)} if len(far) else None
    out['reference_reach_m_median'] = round(float(np.median(vis)), 0) if len(vis) else None
    return out


def main():
    global RIDE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seg', default=os.path.join(HERE, 'seg_m2f'))
    ap.add_argument('--fit-every', type=int, default=10)
    ap.add_argument('--ins-attitude', choices=['auto', 'on', 'off'], default='auto')
    ap.add_argument('--fit-roll', action='store_true', help='also fit camera roll (poorly constrained on a straight track)')
    ap.add_argument('--calib', default=None, help="calibration.json from tools/calib: use its f, h and roll instead of nominal")
    ap.add_argument('--roll-sign', type=float, default=-1.0,
                    help="calibration.json roll is + clockwise seen from behind; this projection's roll is + = image points rotated clockwise on screen, so -1 by default")
    ap.add_argument('--out', default=None, help='output folder (default: <seg>/eval)')
    a = ap.parse_args()
    RIDE = Ride()
    if a.calib:
        c = json.load(open(a.calib))
        CAM.update(f=c['f_px']['value'], h=c['h_m']['value'], roll=a.roll_sign * c['roll_deg']['value'], source=os.path.abspath(a.calib))
    print(f"camera: f {CAM['f']:.0f} px, h {CAM['h']:.3f} m, f*h {CAM['f'] * CAM['h']:.0f} px*m, roll {CAM['roll']:+.2f} deg ({CAM['source']})")
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        frames = [{'index': int(r['index']), 't': int(r['time_ms']), 'stem': os.path.splitext(os.path.basename(r['file']))[0]}
                  for r in csv.DictReader(f)]
    out_dir = a.out or os.path.join(a.seg, 'eval')
    os.makedirs(out_dir, exist_ok=True)

    fits = {}
    for att in ([False, True] if a.ins_attitude == 'auto' else [a.ins_attitude == 'on']):
        p, med, n = fit_calibration(frames, a.seg, att, a.fit_every, a.fit_roll)
        fits[att] = (p, med, n)
        print(f'fit (INS attitude {"on" if att else "off"}): yaw {p[0]:+.3f} deg, pitch {p[1]:+.3f} deg, roll {p[2]:+.3f} deg, '
              f'lateral offset {p[3]:+.2f} m, band half-width {p[4]:.2f} m; median |edge residual| {med:.2f} px over {n} rows')
    att = min(fits, key=lambda k: fits[k][1])
    p = fits[att][0]
    print(f'using INS attitude {"on" if att else "off"}')

    summary = {'calibration': {'yaw_deg': p[0], 'pitch_deg': p[1], 'roll_deg': p[2], 'lateral_offset_m': p[3],
                               'band_half_width_m': p[4], 'ins_attitude': att, 'focal_px': CAM['f'], 'height_m': CAM['h'], 'camera_source': CAM['source'],
                               'fit_band_m': NEAR, 'fits': {str(k): [list(map(float, v[0])), v[1], v[2]] for k, v in fits.items()}},
               'results': {}}
    for tol in TOL_M:
        pts, reach = evaluate(frames, a.seg, p[:4], att, tol)
        s = summarize(pts, reach, tol)
        summary['results'][f'tol_{tol:g}m'] = s
        print(f'\n== found = rail-band centre within {tol:g} m of the reference centreline')
        print(f'   continuous reach from 30 m (per frame): {s["continuous_reach_m"]}   reference reaches (median) {s["reference_reach_m_median"]} m')
        for k, v in s['bands'].items():
            print(f'   {k:>11}: found {v["found_share"]:6.1%}  of {v["reference_points"]:5d} pts / {v["frames"]:3d} frames   '
                  f'lateral err median {v["lateral_err_median_m"]} m, p90 |err| {v["lateral_abs_err_p90_m"]} m ({v["lateral_abs_err_p90_px"]} px)')
        if tol == TOL_M[0]:
            with open(os.path.join(out_dir, 'points.csv'), 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['frame', 's_m', 'u_ref', 'v_ref', 'err_px', 'err_m', 'found', 'run_px'])
                for q in pts:
                    w.writerow([q[0], q[1], round(q[2], 1), round(q[3], 1), '' if q[4] is None else round(q[4], 1),
                                '' if q[5] is None else round(q[5], 2), int(q[6]), '' if q[7] is None else q[7]])
            with open(os.path.join(out_dir, 'reach.csv'), 'w', newline='') as f:
                w = csv.writer(f); w.writerow(['frame', 'continuous_reach_m', 'reference_reach_m']); w.writerows(reach)
            # overlay for the ride explorer: per frame, the reference points and whether the model found each
            per = {}
            for q in pts:
                per.setdefault(q[0], []).append([q[1], round(q[2], 1), round(q[3], 1), int(q[6]) if q[4] is not None else 2,
                                                 None if q[5] is None else round(q[5], 2)])
            dash = os.path.join(HERE, '..', 'dashboard', 'rails.js')
            seg_rel = os.path.relpath(os.path.abspath(a.seg), os.path.join(HERE, '..', 'dashboard')).replace('\\', '/')
            with open(dash, 'w') as f:
                f.write('// generated by tools/rails/rail_eval.py: reference centreline (later INS path, projected) per frame\n')
                f.write('window.RAILS = ' + json.dumps({'seg_dir': seg_rel, 'tol_m': tol, 'calibration': summary['calibration'],
                                                         'point_fields': ['s_m', 'u', 'v', 'found(1)/missed(0)/no_run(2)', 'err_m'],
                                                         'frames': per, 'reach': {r[0]: r[1] for r in reach}},
                                                        separators=(',', ':'), default=float) + ';\n')
    json.dump(summary, open(os.path.join(out_dir, 'summary.json'), 'w'), indent=1, default=float)
    print(f'\nwrote {out_dir}')


if __name__ == '__main__':
    main()
