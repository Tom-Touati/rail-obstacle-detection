"""Tunable numbers of the core in one place. Each value has its reason; see DECISIONS.md.
Nothing here was fitted on evaluate.py or the positions it holds."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_load = lambda name: json.load(open(os.path.join(HERE, name)))
_CAL = _load('calibration.json')

# --- camera (prepared artefact: core/calibration.json, copied from tools/calib/calibration.json) ---
F_TIMES_H = _CAL['f_times_h']['value']          # px*m; ground point at depth Z is F/Z rows below the horizon
F_PX = _CAL['f_px']['value']                    # px
F_FOOT = _CAL['f_times_h_four_foot_ballast']['value']   # px*m for a foot on the ballast between the rails (9 cm below rail tops)
CAM_H = _CAL['h_m']['value']                    # m above rail tops
U_VP = _CAL['vanishing_point_px']['u']          # rail vanishing point (column)
V_H = _CAL['vanishing_point_px']['v']           # horizon row (static median)
FRAME_LATENCY_MS = 175                          # frames match the INS 150-200 ms before time_ms
RAIL_BAND_W = 1.70                              # m: width of the "rail track" mask band (gauge 1.435 + heads + margin)

# --- radar ---
RADAR_CLOCK_OFFSET_MS = 0                       # residual minimum between -170 and -10 ms
CONFIRM_N = 3                                   # measured reports before a track is an object (M-of-N, literature a/c)
STILL_SD_MAX_M = 1.5                            # sd of range+odometer allowed for a still object (observed 0.26-0.40 m)
STALE_AFTER_S = 2.5                             # ~3 missed reports at 0.8 s
DROP_BEHIND_M = 2.0                             # drop an object once it is this far behind the antenna

# --- camera cue windows ---
PERSON_H_M = 1.7
CORRIDOR_HALF_M = 1.6                           # objects within +-1.6 m of the track centre (gauge/2 + margin)
HORIZON_SD_PX = _CAL['vanishing_point_px']['frame_to_frame_sd_px'][0]   # 3.7 px per-frame horizon jitter
GRADE_TOL_PX = 2.0                              # residual grade effect after the pitch model (sd ~2.4-2.9 px, absorbed with the jitter term)
_PRM = _load('pitch_row_model.json')
# the ground horizon moves by a + b * INS pitch (DECISIONS #19)
PITCH_ROW_A, PITCH_ROW_B = _PRM['a_px'], _PRM['b_px_per_deg']

# camera-mount drift tracker (DECISIONS #41): shift the horizon by the change of the band-width horizon estimate
_BW = _load('band_width.json')
BW_SLOPE = F_PX * _BW['W_m'] / F_TIMES_H        # px of band width per image row
BW_C_PX = _BW['c_px']
DRIFT_REF_PX = _load('horizon_drift.json')['ref_px']   # clear-track offset on the dev ride, no labels
DRIFT_WINDOW = 100                              # valid frames in the rolling median (~20 s)
DRIFT_MIN_N = 30                                # valid frames before any correction
DRIFT_DEADBAND_PX = 6.0                         # corrections smaller than this are not applied (clean ride: |change| <= 2.5)
DRIFT_GATE_PX = 40.0                            # single-frame estimates farther than this from the reference are ignored
DRIFT_BUSY_M = (20.0, 170.0)                    # skip frames with a radar object in this range (it widens the band)
