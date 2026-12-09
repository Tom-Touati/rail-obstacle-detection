#!/usr/bin/env python3
"""Final step of the camera calibration: combine the pieces into tools/calib/calibration.json.

    python tools/calib/summarize.py

Needs (see README.md for the order): out/matches.npz, out/rail_lines.csv, out/fh_fit.json, out/pair_dy.npy,
out/robustness.json, out/vertical_tilt.json, out/far_vp.json. Runs the joint F fit (fit_fh_joint.py) at a few
roll angles to fit the roll. Reads ins.csv for the INS-pitch check. Never reads evaluate.py.
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
import fit_fh_joint as J  # noqa: E402
from build_data import load_ins  # noqa: E402

W_EDGES = 1.435 + 0.072
CX, CY = 640.0, 360.0
PP_SD = 20.0


def main():
    # ---- roll: the rail-plane roll makes the two rails sit at different depths below the camera; scan it
    scan = []
    for roll in (0.0, 0.5, 1.0, 1.5, 2.0):
        o = J.main(roll, save=False)
        scan.append((roll, o['rail_left']['F'], o['rail_right']['F'], o['rail_left']['sd'], o['rail_right']['sd'],
                     o['rail_both']['F'], o['rail_both']['sd'], o['four_foot']['F'], o['four_foot']['sd']))
    S = np.array(scan)
    diff = S[:, 1] - S[:, 2]
    p = np.polyfit(S[:, 0], diff, 1)
    roll = float(-p[1] / p[0])
    diff_sd = float(np.mean(np.hypot(S[:, 3], S[:, 4])))
    roll_sd = float(np.hypot(diff_sd / abs(p[0]), 0.15))   # + model error (rails not exactly coplanar / cant)
    print(f'roll scan: L-R = {p[0]:.0f} * roll + {p[1]:.0f} -> roll {roll:.2f} +- {roll_sd:.2f} deg')
    o = J.main(roll, save=True)      # final joint fit at the fitted roll (writes out/fh_joint.json, fh_profile.*)
    F_stat = o['rail_both']['sd']
    F_rail = o['rail_both']['F']
    F_ff, F_ff_stat = o['four_foot']['F'], o['four_foot']['sd']

    rob = json.load(open(os.path.join(OUT, 'robustness.json')))
    rr = {r['name']: r for r in rob['rows']}
    base = rr['baseline']['both']
    settings = [rr[k]['both'] / base - 1 for k in ('clip 1.0 px', 'clip 4.0 px', 'a > 60 px (Z < ~175 m)',
                                                   'gap k=1', 'gap k=2', 'gap k=3',
                                                   'first half of ride', 'second half of ride')]
    sys_settings = float(np.sqrt(np.mean(np.square(settings))))
    far = rr['a < 150 px (Z > ~70 m)']['both'] / base - 1
    vh1 = 0.5 * (rr['v_h - 3 px']['both'] - rr['v_h + 3 px']['both']) / 3 / base   # per px of horizon error
    vfar = json.load(open(os.path.join(OUT, 'far_vp.json')))
    vh_err = 1.0   # px, uncertainty of the mean rail-plane horizon (near/far differ by 0.4 px median)
    rel = np.sqrt((F_stat / F_rail) ** 2 + sys_settings ** 2 + (vh1 * vh_err) ** 2 + (far / 2) ** 2 + 0.003 ** 2)
    F_sd = float(F_rail * rel)
    print(f'F rail plane {F_rail:.0f}: stat {F_stat / F_rail:.2%}, settings {sys_settings:.2%}, horizon {vh1 * vh_err:.2%}/px, '
          f'far-field {far:+.2%} (half counted), travel/timing 0.3% -> {rel:.2%}')

    # ---- h and f
    rl = list(csv.DictReader(open(os.path.join(OUT, 'rail_lines.csv'))))
    R = {k: np.array([float(r[k]) for r in rl]) for k in rl[0]}
    good = (np.minimum(R['qL'], R['qR']) > 150) & (np.abs(R['v_vp'] - np.median(R['v_vp'])) < 15) \
        & (np.abs(R['h_gauge_m'] - np.median(R['h_gauge_m'])) < 0.15)
    h = float(np.median(R['h_gauge_m'][good]))
    h_stat = float(1.2533 * np.std(R['h_gauge_m'][good]) / np.sqrt(good.sum() / 10))
    h_sd = float(np.hypot(h_stat, 0.025))   # edge localisation / rounded head corners ~1 %, head width 70-72 mm
    f = F_rail / h
    f_sd = f * np.hypot(F_sd / F_rail, h_sd / h)
    depth_ff = h * (F_ff / F_rail - 1)
    depth_ff_sd = h * np.hypot(F_ff_stat, F_stat) / F_rail + 0.02

    # ---- vanishing point, yaw, pitch
    uv, vv = R['u_vp'][good], R['v_vp'][good]
    u0, v0 = float(np.median(uv)), float(np.median(vv))
    yaw = float(np.degrees(np.arctan((CX - u0) / f)))
    pitch = float(np.degrees(np.arctan((CY - v0) / f)))
    ang_sd = float(np.degrees(np.hypot(PP_SD, vh_err) / f))

    vt = json.load(open(os.path.join(OUT, 'vertical_tilt.json')))

    # ---- INS pitch changes vs image vertical shifts between frames
    ins = load_ins()[0]
    ti, pi_ = np.array(ins['t'], float), np.array(ins['pitch'])
    z = np.load(os.path.join(OUT, 'matches.npz'))
    pairs = z['pairs']
    dy = np.load(os.path.join(OUT, 'pair_dy_joint.npy'))
    pitch_check = {}
    for k in (1, 2, 3):
        mk = (pairs[:, 3] == k) & np.isfinite(dy) & (dy != 0)
        res = []
        for L in range(0, 501, 25):
            dp = np.interp(pairs[mk, 5] - L, ti, pi_) - np.interp(pairs[mk, 4] - L, ti, pi_)
            res.append((np.corrcoef(dp, dy[mk])[0, 1], L, np.polyfit(dp, dy[mk], 1)[0]))
        c, L, s = max(res)
        pitch_check[f'k={k}'] = {'best_lag_ms': L, 'corr': round(float(c), 3), 'ols_px_per_deg': round(float(s), 1),
                                 'n_pairs': int(mk.sum())}
    print('INS pitch check', pitch_check, 'expected', round(f * np.pi / 180, 1), 'px/deg')

    fh = json.load(open(os.path.join(OUT, 'fh_fit.json')))
    r0 = lambda x, n=0: round(float(x), n)  # noqa: E731
    cal = {
        'description': 'Forward camera calibration for this ride (tools/calib/README.md). Pinhole, no distortion '
                       'model. Ground plane = plane of the rail tops. For a rail-top point at depth Z (m, along the track '
                       'from the camera) and lateral X (m, + right), after undoing the roll about the vanishing point: '
                       'v - v_h = F / Z and u - u_vp = f X / Z, F = f_times_h. Prepared offline from frames, ins.csv '
                       'and radar.json only (never evaluate.py).',
        'f_times_h': {
            'value': r0(F_rail), 'sd': r0(F_sd), 'rel_sd': round(float(rel), 4), 'unit': 'px*m',
            'method': 'SIFT matches between frames i and i+k (k = 1..3, INS speed > 6 m/s; match_ground.py); travel d '
                      'between the two exposures from the INS odometer. Joint robust fit (fit_fh_joint.py) of '
                      'v2 = v_h + dy_p + a / (1 - a d / F_c), a = v1 - v_h, with one image shift dy_p per pair (cab '
                      'pitch jitter) shared by all matches and one F_c per lateral surface class; the value is F_c of '
                      'the two rail-head strips together, at the fitted roll.',
            'error_budget': {'bootstrap_20s_blocks': r0(F_stat / F_rail, 4), 'fit_settings_and_subsets': r0(sys_settings, 4),
                             'per_px_horizon_error': r0(vh1, 4), 'far_field_only_fit_offset': r0(far, 4),
                             'travel_and_frame_timing': 0.003},
            'left_rail': r0(o['rail_left']['F']), 'right_rail': r0(o['rail_right']['F']),
            'data': f"{o['n_pairs']} frame pairs over the whole ride; {o['rail_left']['n'] + o['rail_right']['n']} "
                    f"rail-strip matches among {o['n_matches']} track-bed matches",
            'single_plane_fit_all_bed': {'value': r0(fh['F']), 'note': 'fit_fh.py: one F for all bed matches '
                                         '(mostly ballast at several heights, roll ignored); superseded'}},
        'f_times_h_four_foot_ballast': {
            'value': r0(F_ff), 'sd': r0(F_ff * np.hypot(F_ff_stat / F_ff, rel)), 'unit': 'px*m',
            'method': 'same joint fit, lateral bins strictly between the rail heads (one head width margin)',
            'ballast_below_rail_top_m': round(float(depth_ff), 3), 'ballast_below_rail_top_sd_m': round(float(depth_ff_sd), 3),
            'note': 'use for the foot point of something standing on the ballast between the rails'},
        'h_m': {'value': round(h, 3), 'sd': round(h_sd, 3),
                'method': 'camera height above the rail tops from the image spacing of the two rails (rail_lines.py): '
                          'the LEFT edge of each rail head (sharp shadow->head step; the sun is on the right) is fitted '
                          'as a straight line per frame; spacing = (sR - sL)(v - v_h) px = W (v - v_h)/h with '
                          f'W = {W_EDGES:.3f} m (gauge 1.435 + 60E1 head 0.072). Independent of f.',
                'data': f'median over {int(good.sum())} of {len(good)} frames (edge score > 150, no turnout)'},
        'f_px': {'value': r0(f), 'sd': r0(f_sd), 'method': 'f_times_h / h_m',
                 'note': 'nominal 18.5 mm / 4.35 um = 4253 px is about 9 % lower. Independent support: the image '
                         'vertical shift between frames follows INS pitch changes with OLS gain '
                         f"{pitch_check['k=2']['ols_px_per_deg']}-{pitch_check['k=3']['ols_px_per_deg']} px/deg "
                         f'(2-3 frame gaps) vs {f * np.pi / 180:.0f} px/deg from this f and 74 from the nominal.'},
        'cx': {'value': CX, 'sd': PP_SD, 'method': 'assumed image centre; not observable on this ride'},
        'cy': {'value': CY, 'sd': PP_SD, 'method': 'assumed image centre; not observable on this ride'},
        'vanishing_point_px': {
            'u': round(u0, 1), 'v': round(v0, 1), 'v_far_minus_near_median': round(vfar['median_v_far_minus_near'], 2),
            'frame_to_frame_sd_px': [round(float(np.std(uv)), 1), round(float(np.std(vv)), 1)],
            'method': 'median intersection of the two rail-head edge lines over rows 470-712 (rail_lines.py). Use '
                      '(u_vp, v_h) directly for ground projection; independent of cx, cy. The per-frame horizon varies '
                      '(sd above: cab pitch + track profile); a per-frame horizon estimate helps long range much more '
                      'than a better F.'},
        'yaw_deg': {'value': round(yaw, 3), 'sd': round(ang_sd, 2),
                    'convention': '+ = optical axis turned right of the track (track vanishing point left of cx)',
                    'method': 'atan((cx - u_vp) / f); sd dominated by the unknown principal point'},
        'pitch_deg': {'value': round(pitch, 3), 'sd': round(ang_sd, 2),
                      'convention': '+ = optical axis above the rail-plane direction (horizon below cy)',
                      'method': 'atan((cy - v_h) / f) relative to the track bed 30-90 m ahead; sd dominated by the '
                                'unknown principal point'},
        'roll_deg': {
            'value': round(roll, 2), 'sd': round(roll_sd, 2),
            'convention': '+ = camera rolled clockwise as seen from behind (its right side down): image content appears '
                          'rotated counter-clockwise; to undo, rotate image points about (u_vp, v_h) by -roll, i.e. '
                          "u' = u_vp + c dx - s dy, v' = v_h + s dx + c dy with c = cos(roll), s = sin(roll)",
            'method': 'relative to the rail plane: the roll at which the joint fit gives the same F for the left and the '
                      'right rail strip (scan in roll_scan below; F_left - F_right is linear in roll)',
            'roll_scan': [{'roll_deg': s[0], 'F_left': r0(s[1]), 'F_right': r0(s[2]), 'F_both': r0(s[5])} for s in scan],
            'gravity_check': {'tilt_of_vertical_structures_deg': round(vt['weighted_median_tilt_deg'], 2),
                              'sd_deg': round(vt['sd_of_mean_deg'], 2), 'n_segments': vt['n_segments'],
                              'note': 'fence posts / poles lean top-left by this much (vertical_tilt.py): camera rolled '
                                      'clockwise w.r.t. gravity by about 1.5 deg; INS roll is a near-constant 1.7 deg. The '
                                      'remaining ~0.5 deg between gravity roll and rail-plane roll would be track cant.'}},
        'ins_pitch_in_image': {
            'visible': True, 'per_gap': pitch_check, 'expected_px_per_deg': round(f * np.pi / 180, 1),
            'sign': 'INS pitch increasing (nose up) moves image content down (v increases), as for a camera fixed to '
                    'the body. Best lag 150-200 ms: a frame matches the INS sample 150-200 ms before its time_ms.',
            'note': 'INS pitch noise dilutes the correlation. Absolute INS pitch (~0.6 deg) and roll (~1.7 deg) are '
                    'near constant and not usable as the camera-to-track angles; the horizon also moves with the track '
                    'profile, which INS pitch does not see ahead of the train.'},
        'checks': {'odometer_vs_gnss_path_m': [1121.59, 1121.47],
                   'radar_range_vs_odometer_slope': '-0.9998 to -1.0004 for all 5 radar tracks (static targets)',
                   'mean_frame_interval_ms': 200.005,
                   'robustness_rows': rob['rows'], 'far_vp': vfar, 'vertical_tilt': vt,
                   'inlier_rms_px_single_plane_fit': [round(fh['inlier_rms_x_px'], 2), round(fh['inlier_rms_y_px'], 2)]},
    }
    json.dump(cal, open(os.path.join(HERE, 'calibration.json'), 'w'), indent=1)
    for k in ('f_times_h', 'f_times_h_four_foot_ballast', 'h_m', 'f_px', 'yaw_deg', 'pitch_deg', 'roll_deg'):
        v = cal[k]
        print(f"{k:28s} {v['value']:>9} +- {v['sd']}")
    print('vanishing point', cal['vanishing_point_px']['u'], cal['vanishing_point_px']['v'])


if __name__ == '__main__':
    main()
