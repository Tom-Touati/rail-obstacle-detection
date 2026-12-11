"""All tunable numbers in one place. Each value has its reason; see DECISIONS.md.
Nothing here was fitted on evaluate.py or the positions it holds."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# --- v28 parts (DECISIONS #61): v28 = v25 (far crop on) + these parts, each behind its own switch. V28_PARTS='' gives v25 exactly.
#   n9     one body, two echoes: by foot row and size (credit28.py)
#   n10    crop evidence carried over frames; no rail-width points where a person is under 20 px (carry28.py)
#   n10own N10's own credit rule for the far crop instead of n9's (never both)
#   n18    the map's penalty ends once a body was credited to this echo in 3 of 5 frames (a person ON a mapped switch)
#   n21    one alarm per body and place; the other echoes stay cautions (credit28.py)
#   id     'person' only for the echo that owns the person body (credit28.py)
#   v19, v20, v20seg, v20rule   as in v27 (not used)
# Default = the combination chosen by the frozen rule (eval/out/v28_plan.md): n9, n18, id. n10, n10own, n21 are kept as tested, off.
# Slots for later: rail-axis blob and identity (perception.py, self.rail_blob), a steadier horizon (v_h in on_frame).
PARTS = tuple(x for x in os.environ.get('V28_PARTS', 'n9,n18,id').split(',') if x)
if set(PARTS) - {'n9', 'n10', 'n10own', 'n18', 'n21', 'id', 'v19', 'v20', 'v20seg', 'v20rule'} or {'n9', 'n10own'} <= set(PARTS):
    raise KeyError(f'V28_PARTS: unknown part, or two credit rules, in {PARTS}')
CREDIT_SIZE, CREDIT_N10, CARRY, MAP_BODY, ONE_ALARM, OWN_PERSON = (k in PARTS for k in ('n9', 'n10own', 'n10', 'n18', 'n21', 'id'))
WIDTH_OFF_PX = 20.0 if CARRY else 0.0            # n10: no rail-width points where a 1.7 m person would be smaller than this
_CAL = json.load(open(os.path.join(HERE, 'calibration.json')))

# --- camera (prepared artefact: solution/calibration.json, copied from tools/calib/calibration.json) ---
F_TIMES_H = _CAL['f_times_h']['value']          # px*m; ground point at depth Z is F/Z rows below the horizon
F_PX = _CAL['f_px']['value']                    # px
F_FOOT = _CAL['f_times_h_four_foot_ballast']['value']   # px*m for a foot on the ballast between the rails (9 cm below rail tops)
CAM_H = _CAL['h_m']['value']                    # m above rail tops
U_VP = _CAL['vanishing_point_px']['u']          # rail vanishing point (column)
V_H = _CAL['vanishing_point_px']['v']           # horizon row (static median)
ROLL_DEG = _CAL['roll_deg']['value']            # + = camera rolled clockwise seen from behind
FRAME_LATENCY_MS = 175                          # frames match the INS 150-200 ms before time_ms
IMG_W, IMG_H = 1280, 720
RAIL_BAND_W = 1.70                              # m: width of the "rail track" mask band (gauge 1.435 + heads + margin)

# --- radar ---
RADAR_CLOCK_OFFSET_MS = 0                       # residual minimum between -170 and -10 ms
CONFIRM_N = 3                                   # measured reports before a track is an object (M-of-N, literature a/c)
STILL_SD_MAX_M = 1.5                            # sd of range+odometer allowed for a still object (observed 0.26-0.40 m)
STALE_AFTER_S = 2.5                             # ~3 missed reports at 0.8 s
STALE_DROP_S = 60.0                             # forget a stale track after this long without measurement
DROP_BEHIND_M = 2.0                             # drop an object once it is this far behind the antenna

# --- confidence (log-odds; see solution/confidence.py and DECISIONS.md) ---
PRIOR_LOGODDS = -2.0                            # p = 0.12 before any evidence
RADAR_LLR_PER_MEAS = 0.35                       # per measured, still-consistent report
RADAR_LLR_CAP = 1.0                             # radar alone tops out at p ~ 0.27 above the prior... see DECISIONS
STALE_DECAY_PER_S = 0.01                        # log-odds lost per second while stale
CAM_LOGODDS_MIN, CAM_LOGODDS_MAX = -4.0, 5.0    # clamp of the accumulated camera evidence
CAM_FORGET = 0.97                               # per-frame forgetting of camera evidence (memory ~ 33 frames = 6.6 s)
INFRA_GATE_M = 8.0                              # radar object within this (or 3 % of range) of a mapped structure
INFRA_LLR = 1.0                                 # log-odds removed for a radar object explained by the map
KAPPA_SCALE = 1.0                               # multiplies the cue table's kappa (sensitivity only)
REPORT_MIN_P = 0.15                             # rows below this confidence are not reported
PERSON_MIN_P = 0.3                              # class 'person' only on rows at least this confident
RADAR_FLOOR_P = 0.16                            # floor for a radar-confirmed object while the radar still measures it
INFRA_KEEP_FLOOR = 'v19' in PARTS                       # v18: keep the 0.16 radar floor at a mapped structure (DECISIONS #56)

# --- camera cue windows ---
PERSON_H_M = 1.7
MIN_PERSON_PX_FOR_ID = 14                       # person height (px) from which the person label is trusted
CORRIDOR_HALF_M = 1.6                           # objects within +-1.6 m of the track centre (gauge/2 + margin)
HORIZON_SD_PX = _CAL['vanishing_point_px']['frame_to_frame_sd_px'][0]   # 3.7 px per-frame horizon jitter
GRADE_TOL_PX = 2.0                              # residual grade effect after the pitch model (sd ~2.4-2.9 px, absorbed with the jitter term)
_PRM = json.load(open(os.path.join(HERE, 'pitch_row_model.json')))
UNMATCHED_COST = 1.5                            # assignment: cost of leaving a radar object without a blob
USE_PITCH_ROW = True                            # shift the ground horizon by a + b * INS pitch (DECISIONS #19)
PITCH_ROW_A, PITCH_ROW_B = _PRM['a_px'], _PRM['b_px_per_deg']

# v16 latch (DECISIONS #40): an object confirmed by radar + camera at p >= LATCH_P keeps p >= LATCH_HOLD_P while its
# radar track lives (set by reasoning, not fitted: 0.9 = both sensors clearly agree; 0.5 = alarm level kept)
LATCH_P = 1.01                                  # latch OFF in v16 (v16L experiment used 0.9: it also locks in false confirmations, DECISIONS #40)
LATCH_HOLD_P = 0.5

# v16 camera-mount drift tracker (DECISIONS #41): shift the horizon by the change of the band-width horizon estimate
_BW = json.load(open(os.path.join(HERE, 'band_width.json')))
BW_SLOPE = F_PX * _BW['W_m'] / F_TIMES_H        # px of band width per image row
BW_C_PX = _BW['c_px']
DRIFT_REF_PX = json.load(open(os.path.join(HERE, 'horizon_drift.json')))['ref_px']   # clear-track offset on the dev ride, no labels
DRIFT_WINDOW = 100                              # valid frames in the rolling median (~20 s)
DRIFT_MIN_N = 30                                # valid frames before any correction
DRIFT_DEADBAND_PX = 6.0                         # corrections smaller than this are not applied (clean ride: |change| <= 2.5)
DRIFT_GATE_PX = 40.0                            # single-frame estimates farther than this from the reference are ignored
DRIFT_BUSY_M = (20.0, 170.0)                    # skip frames with a radar object in this range (it widens the band)

# --- v19: static-target fixes (issue #92 plan; DECISIONS #57). Each switch turns one item off for the ablation ---
# 1. Radar clock offset fitted causally online (A13, #92). Linearised model: a still object's s computed with offset 0
#    is s_obj - v*d, so over the still tracks d = -sum (s0 - s0_mean_track)(v - v_mean_track) / sum (v - v_mean_track)^2.
#    It is only observable once the speed has varied (ride total 1088 m^2/s^2, eval/out/q_sync_geometry.md section 1).
RADAR_OFFSET_ONLINE = False                     # off by default: failed M3 (eval/out/v19_static_fixes.md)
RADAR_OFFSET_MIN_SXX = 200.0                    # m^2/s^2 of within-track speed variance before the fit is used
RADAR_OFFSET_MAX_MS = 200.0                     # clamp: the offline window was -170 ... -10 ms
RADAR_OFFSET_GATE_M = 2.0                       # measurements this far from their track's median are left out
# 2. Exposure time from the 200 ms frame grid (A13, #92): t_exp = t0 + 200 k - latency, t0 = running minimum of
#    time_ms - 200 k. Removes receive jitter (sd 1.5 ms, worst 36 ms); affects only z_cam and the INS pitch lookup.
FRAME_GRID = False                              # off by default: failed M2/M5 (INS-sampling aliasing)
FRAME_PERIOD_MS = 200.0
FRAME_GRID_MAX_LAG_MS = 100.0                   # a frame later than this behind the grid uses its own time_ms
# 3. Lost (stale) still object, C2 (#125): a confirmed still object is no longer forgotten after STALE_DROP_S; it is
#    kept (at the 0.16 floor at least) until the train has passed it, or until the camera has saturated its
#    clear-track evidence at that range (camera log-odds <= STALE_CLEAR_CAM_LO). Unconfirmed tracks keep the time limit.
STALE_KEEP_UNTIL_PASSED = 'v19' in PARTS       # harmless on this data, untested where it acts (#125 outage test not built)
STALE_STOP_DROP_S = 60.0                        # bound for 3a: a stopped train never passes the object, so an object held
                                                # only by 3a is dropped once the train has stood still this long (value
                                                # = the old STALE_DROP_S, set before any test of the bound)
STOP_SPEED_MPS = 0.1                            # INS speed below this counts as stopped
STALE_CAMERA_CLEAR = False                      # off by default: dropped a pasted person's rows in scenario A
STALE_CLEAR_CAM_LO = -3.9                       # just above CAM_LOGODDS_MIN = -4: clear track seen over many frames
# 4. Odometer drift check (#92 item 4): log the gap between the INS odometer and the GNSS path length (GNSS path
#    sampled every ODO_CHECK_STEP_M of odometer). Log only; on this ride 0.03 m over 1129 m.
ODO_GNSS_CHECK = 'v19' in PARTS
ODO_CHECK_STEP_M = 20.0
ODO_WARN_FRAC = 0.01                            # warn once (stderr) when |gap| > 1 % of the distance and > ODO_WARN_MIN_M
ODO_WARN_MIN_M = 2.0

# --- v20: real-time segmentation and class evidence (DECISIONS #42, #58) ---
REALTIME_SEG = 'v20' in PARTS or 'v20seg' in PARTS   # False: v16's full-frame segmentation with the model's own image processor
# segment resized rows SEG_TOP_PX..704 only (512 rows; T4 forward+post 176 ms vs 246 ms)
SEG_TOP_PX = 192
EXPLAIN_AWAY = 'v20' in PARTS or 'v20rule' in PARTS  # person blobs that nearer resolved persons account for are no class evidence

# --- v25: radar-cued far crop (constants and evidence table: crop25.py, far25.json; eval/out/v25_prereg.md) ---
FAR_CROP = True                                 # False together with V28_PARTS='' gives v16 exactly
FAR_STACK = True                                # False: the newest crop only

# --- evaluation hook: PERCEPTION_OVERRIDE='{"STALE_DROP_S": 10}' replaces values (sensitivity runs only) ---
if os.environ.get('PERCEPTION_OVERRIDE'):
    for _k, _v in json.loads(os.environ['PERCEPTION_OVERRIDE']).items():
        if _k not in globals():
            raise KeyError(f'PERCEPTION_OVERRIDE: unknown parameter {_k}')
        globals()[_k] = _v
