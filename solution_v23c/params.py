"""All tunable numbers in one place. Each value has its reason; see DECISIONS.md.
Nothing here was fitted on evaluate.py or the positions it holds."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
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

# --- v23 turnout-aware rail handling (eval/out/turnout_prereg.md section 2; DECISIONS #58; every value set a priori, none tuned) ---
OT_FAR_MODEL = True                             # rows beyond the followed band take their centre from the fitted model (v23 as frozen); False = v16's line through the 40 farthest followed rows (v23b, post-hoc)
OT_ENABLE = True                                # own-track overlap on (False = v16 follower unchanged)
OT_W_MIN_RATIO, OT_W_MAX_RATIO = 0.6, 1.3       # a run is "one track" if its width is within these multiples of RAIL_BAND_W * d / CAM_H
OT_N_PRIOR, OT_N_PRIOR_FIRST = 40.0, 5.0        # ridge weight (rows per coefficient) towards the previous frame's centre-line coefficients
OT_REJECT_K, OT_REJECT_MIN_PX = 3.0, 3.0        # robust fit: reject rows beyond max(3 px, 3 MAD)
OT_MIN_INLIERS = 40                             # rows needed to update the centre-line model
OT_MARGIN, OT_EDGE_PX = 0.25, 3.0               # own band half width = 0.5 (1 + margin) w + edge px
OT_F_MIN = 0.5                                  # a row is own-track seen if the overlap is >= this share of w
OT_CONTIG_GAP = 0.3                             # a run within this many w of the own band is part of it (a merging branch)
OT_RING_W = 2.5                                 # excess is counted within +- this many w of the own centre line (v16's corridor)
TURNOUT_EXCESS = 0.5                            # a turnout row: contiguous excess >= this many w
TURNOUT_MIN_ROWS = 8                            # a turnout zone: this many consecutive turnout rows
TURNOUT_MEMORY_S = 5.0                          # a zone is remembered (earth-fixed) this long after it was last seen
TURNOUT_EXPLAIN = True                          # a radar object inside a turnout zone gets the mapped-structure penalty
MAP_PENALTY = True                              # the OpenStreetMap structure penalty of v15 (False only for the v23m variant)
# --- v23c iterations (eval/out/turnout_iter_amendment.md section 1); defaults = v23 behaviour ---
ZONE_SIDE_FRAC = 0.0                            # I1: a zone needs >= this share of its turnout rows with the excess on the same side (0 = off; 0.8 = on)
NARROW_KEEP = True                              # I2: rows whose v16 run is narrower than OT_W_MIN_RATIO x w and inside the own band keep v16's run
WEDGE_SLOPE_MIN = -1e9                          # I3: a zone needs a least-squares slope of excess / w on range >= this (per m; off = -1e9; on = 0.03)
ZONE_MIN_M = 0.0                                # I4: a zone needs Z_far - Z_near >= this many metres (off = 0; on = 6.0)
EMIT_TURNOUT_ROWS = False                       # v23r variant: report turnout zones as class 'turnout' rows
TURNOUT_ROW_CONF = 0.2                          # confidence of an emitted turnout row (below the 0.3 alarm level)

# --- evaluation hook: PERCEPTION_OVERRIDE='{"STALE_DROP_S": 10}' replaces values (sensitivity runs only) ---
if os.environ.get('PERCEPTION_OVERRIDE'):
    for _k, _v in json.loads(os.environ['PERCEPTION_OVERRIDE']).items():
        if _k not in globals():
            raise KeyError(f'PERCEPTION_OVERRIDE: unknown parameter {_k}')
        globals()[_k] = _v
